"""Stage 1 — Aggregate AI news from FREE sources, then Claude ranks.

Sources (all free, no API key required):
  - Hacker News Algolia API: front-page AI stories with points + comment counts
  - Google News RSS: AI-related stories from many publications

We aggregate, dedupe, then ask Claude to pick the top items and write
the structured ResearchItem fields (summary, why_it_matters, etc.).
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from .llm import call_claude_json
from .log import get_logger
from .schemas import ResearchItem, ResearchOut

log = get_logger(__name__)


# ---------- Source 1: Hacker News (Algolia API, free, no auth) ----------

HN_SEARCH_URL = "https://hn.algolia.com/api/v1/search_by_date"
# Algolia search by relevance per-query — combining many OR terms confuses it,
# so we issue one request per keyword and merge.
HN_QUERIES = ["AI", "LLM", "OpenAI", "Anthropic", "GPT", "Claude", "Gemini",
              "DeepMind", "model release"]
HN_MIN_POINTS = 25  # filter out low-signal posts


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=15))
def _fetch_hn_one(query: str, since_ts: int) -> list[dict]:
    params = {
        "tags": "story",
        "query": query,
        "numericFilters": f"created_at_i>{since_ts}",
        "hitsPerPage": 30,
    }
    with httpx.Client(timeout=20.0) as c:
        r = c.get(HN_SEARCH_URL, params=params,
                  headers={"User-Agent": "ainews/0.1 (+https://github.com/KevTheAIGuy/news-video-agent)"})
        r.raise_for_status()
        return r.json().get("hits", [])


def _fetch_hn(hours: int) -> list[dict]:
    """Fetch from HN via multiple per-keyword Algolia queries, then merge by URL."""
    since_ts = int(time.time()) - hours * 3600
    by_url: dict[str, dict] = {}
    for q in HN_QUERIES:
        try:
            hits = _fetch_hn_one(q, since_ts)
        except Exception as e:
            log.warning(f"HN query '{q}' failed: {e}")
            continue
        for h in hits:
            pts = int(h.get("points") or 0)
            if pts < HN_MIN_POINTS:
                continue
            title = (h.get("title") or "").strip()
            url = (h.get("url") or "").strip()
            if not title or not url:
                continue
            existing = by_url.get(url)
            if existing and existing["score"] >= pts:
                continue
            by_url[url] = {
                "source": "hackernews",
                "source_name": "Hacker News",
                "headline": title,
                "url": url,
                "snippet": (h.get("story_text") or "")[:500],
                "score": pts,
                "comments": int(h.get("num_comments") or 0),
                "created_at": h.get("created_at"),
                "matched_keyword": q,
            }
    out = sorted(by_url.values(), key=lambda x: x["score"], reverse=True)
    return out[:25]


# ---------- Source 2: Google News RSS (free, no auth) ----------

GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"
GN_QUERIES = [
    "artificial intelligence",
    "OpenAI",
    "Anthropic",
    "Google DeepMind",
    "AI model release",
    "AI regulation",
    "AI funding",
]


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=15))
def _fetch_google_news(query: str, hours: int) -> list[dict]:
    when = "1d" if hours <= 24 else "2d" if hours <= 48 else "7d"
    q = f"{query} when:{when}"
    params = {
        "q": q,
        "hl": "en-US",
        "gl": "US",
        "ceid": "US:en",
    }
    url = f"{GOOGLE_NEWS_RSS}?{urllib.parse.urlencode(params)}"
    with httpx.Client(timeout=30.0,
                      headers={"User-Agent": "Mozilla/5.0 ainews/0.1"}) as c:
        r = c.get(url)
        r.raise_for_status()
        xml_text = r.text

    out: list[dict] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        log.warning(f"Google News RSS parse error for '{query}': {e}")
        return out
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link:
            continue
        description = (item.findtext("description") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        # Source name is in <source> child or extractable from " - Source" suffix in title
        source_name = ""
        src_el = item.find("source")
        if src_el is not None:
            source_name = (src_el.text or "").strip()
        if not source_name and " - " in title:
            parts = title.rsplit(" - ", 1)
            if len(parts) == 2:
                source_name = parts[1].strip()
                title = parts[0].strip()
        out.append({
            "source": "google_news",
            "source_name": source_name or "Google News",
            "headline": title,
            "url": link,
            "snippet": _strip_html(description)[:500],
            "score": 0,
            "comments": 0,
            "created_at": pub,
        })
    return out[:10]


def _strip_html(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


# ---------- Dedupe ----------

_PUNCT_RE = re.compile(r"[^\w\s]")
_STOPWORDS = {"the", "a", "an", "and", "or", "of", "in", "on", "to", "for",
              "with", "is", "are", "by"}


def _normalize_title(t: str) -> str:
    t = _PUNCT_RE.sub(" ", t.lower())
    words = [w for w in t.split() if w not in _STOPWORDS and len(w) > 2]
    return " ".join(words)


def _dedupe(items: list[dict]) -> list[dict]:
    """Remove near-duplicates by normalized title prefix match."""
    out: list[dict] = []
    seen_titles: list[str] = []
    for it in items:
        nt = _normalize_title(it["headline"])
        if not nt:
            continue
        dup = False
        for prior in seen_titles:
            # If one is a substring of the other with >70% overlap, treat as dup
            short, long = sorted([nt, prior], key=len)
            if short and short in long:
                dup = True
                break
            # Token-overlap heuristic
            a, b = set(nt.split()), set(prior.split())
            if a and b:
                jaccard = len(a & b) / len(a | b)
                if jaccard > 0.65:
                    dup = True
                    break
        if not dup:
            out.append(it)
            seen_titles.append(nt)
    return out


# ---------- Claude ranking + enrichment ----------

RANK_SYSTEM = """You are an AI news editor. From the raw list of candidate stories below, surface the 6-10 most important AI-specific stories.

Focus on: model releases, major company moves, capability jumps, regulation, big funding/acquisitions, safety news, infrastructure shifts.
Down-rank thin PR fluff, generic "AI in [industry]" filler, and clickbait-style takes that aren't grounded in concrete news.

When two or more candidates cover the same underlying event, merge them and cite the strongest source.

Return ONLY valid JSON matching:

{
  "items": [
    {
      "headline": "concise factual headline (max 100 chars)",
      "summary": "2-3 sentence factual summary based on the candidate snippets",
      "why_it_matters": "1-2 sentence so-what",
      "source_name": "publication name",
      "source_url": "the strongest URL among matching candidates",
      "published_at": "ISO date or null"
    }
  ]
}

Provide 6 to 10 items. If fewer than 3 strong items exist in the raw list, still return what you found.
No markdown, no commentary.
"""


def _claude_rank(candidates: list[dict], window_label: str) -> list[ResearchItem]:
    if not candidates:
        return []
    user = (
        f"Today is the daily AI news ranking pass. Window: last {window_label}.\n\n"
        f"Raw candidates (from Hacker News + Google News, deduped):\n\n"
        f"{json.dumps(candidates, indent=2, default=str)}\n\n"
        f"Return the JSON object specified in the system prompt."
    )
    try:
        payload = call_claude_json(RANK_SYSTEM, user, max_tokens=3500, temperature=0.2)
    except Exception as e:
        log.warning(f"Claude ranking failed ({e}); falling back to raw top items")
        return _raw_fallback(candidates)

    items: list[ResearchItem] = []
    for raw in payload.get("items", []):
        try:
            items.append(ResearchItem(**raw))
        except Exception as ex:
            log.warning(f"Skipping malformed ranked item: {ex}")
    if not items:
        return _raw_fallback(candidates)
    return items


def _raw_fallback(candidates: list[dict]) -> list[ResearchItem]:
    """If Claude ranking fails, return top-scored raw candidates as ResearchItems."""
    out: list[ResearchItem] = []
    for c in candidates[:8]:
        try:
            out.append(ResearchItem(
                headline=c["headline"],
                summary=c.get("snippet") or "(no snippet)",
                why_it_matters="(unranked — Claude pass failed)",
                source_name=c.get("source_name") or "Unknown",
                source_url=c["url"],
                published_at=c.get("created_at"),
            ))
        except Exception:
            continue
    return out


# ---------- Top-level entry ----------

def _gather(hours: int) -> list[dict]:
    """Fetch from all free sources, dedupe."""
    candidates: list[dict] = []
    log.info(f"Stage 1: fetching Hacker News (last {hours}h)")
    try:
        candidates.extend(_fetch_hn(hours))
    except Exception as e:
        log.warning(f"HN fetch failed: {e}")

    log.info(f"Stage 1: fetching Google News RSS (last {hours}h, {len(GN_QUERIES)} queries)")
    for q in GN_QUERIES:
        try:
            candidates.extend(_fetch_google_news(q, hours))
        except Exception as e:
            log.warning(f"Google News '{q}' failed: {e}")

    log.info(f"Stage 1: {len(candidates)} raw candidates before dedupe")
    deduped = _dedupe(candidates)
    log.info(f"Stage 1: {len(deduped)} after dedupe")
    return deduped


def run_research(output_path: Path) -> ResearchOut:
    """Run Stage 1. Saves raw + ranked JSON to output_path."""
    if output_path.exists() and output_path.stat().st_size > 0:
        log.info(f"Stage 1: artifact exists at {output_path.name}; reusing (resume)")
        return ResearchOut.model_validate_json(output_path.read_text(encoding="utf-8"))
    log.info("Stage 1: aggregating free AI news sources (24h)")
    candidates = _gather(24)
    items = _claude_rank(candidates, "24 hours")
    freshness_fallback = False

    if len(items) < 3:
        log.warning(f"Only {len(items)} items from 24h; falling back to 48h")
        candidates_48 = _gather(48)
        items_48 = _claude_rank(candidates_48, "48 hours")
        if len(items_48) > len(items):
            items = items_48
            candidates = candidates_48
            freshness_fallback = True

    raw_snapshot = {
        "candidates_count": len(candidates),
        "candidates": candidates[:50],
        "sources_used": ["hackernews", "google_news_rss"],
    }
    out = ResearchOut(items=items, freshness_fallback=freshness_fallback, raw=raw_snapshot)
    output_path.write_text(out.model_dump_json(indent=2), encoding="utf-8")
    log.info(f"Stage 1: saved {len(items)} ranked items to {output_path.name} "
             f"(fallback={freshness_fallback})")
    return out
