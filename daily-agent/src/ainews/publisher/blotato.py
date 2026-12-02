"""Blotato publisher — uploads video once, posts to every connected account."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config import get_settings
from ..llm import call_claude_json
from ..log import get_logger
from ..schemas import PlatformReceipt, Script

log = get_logger(__name__)

BLOTATO_BASE = "https://backend.blotato.com/v2"


def _headers() -> dict[str, str]:
    return {
        "blotato-api-key": os.environ["BLOTATO_API_KEY"],
        "Content-Type": "application/json",
    }


CAPTION_SYSTEM_TEMPLATE = """You write per-platform social media captions in {presenter}'s voice{brand_clause}.

Voice rules:
- Conversational, direct, smart-friend tone. Short sentences.
- No adverbs. No filler.
- Never use these words: {forbidden}.
- Anchor to a real outcome for entrepreneurs only when natural.
- No clickbait. No "you won't believe".

Return ONLY a JSON object mapping platform name -> caption string. Respect per-platform char limits and hashtag counts strictly.
"""


def _build_caption_user(script: Script, platform_specs: dict[str, dict],
                        brand_hashtags: list[str]) -> str:
    return (
        f"Script for today's clip:\n---\n{script.script_text}\n---\n\n"
        f"Headline: {script.headline}\n\n"
        f"For each platform below, write one caption. "
        f"Brand hashtags to include (no '#'): {brand_hashtags}.\n"
        f"You may add 2-4 additional topic hashtags per platform derived from the script's entities/topics.\n\n"
        f"Per-platform rules:\n{json.dumps(platform_specs, indent=2)}\n\n"
        f"Return JSON: {{ \"twitter\": \"...\", \"linkedin\": \"...\", ... }} — keys exactly as above."
    )


def generate_captions(script: Script) -> dict[str, str]:
    s = get_settings()
    specs = {p: c.model_dump() for p, c in s.blotato.captions.items()}
    user = _build_caption_user(script, specs, s.blotato.brand_hashtags)
    s_all = get_settings()
    caption_system = CAPTION_SYSTEM_TEMPLATE.format(
        presenter=s_all.voice.presenter_name,
        brand_clause=f' ("{s_all.voice.brand_name}")' if s_all.voice.brand_name else "",
        forbidden=", ".join(f'"{w}"' for w in s_all.script.forbidden_words) or "none")
    payload = call_claude_json(caption_system, user, max_tokens=2000, temperature=0.5)
    return payload


# Platform name mapping: blotato platform string per known platform key
PLATFORM_KEY_MAP = {
    "twitter": "twitter",
    "linkedin": "linkedin",
    "instagram": "instagram",
    "facebook": "facebook",
    "tiktok": "tiktok",
    "youtube_shorts": "youtube",
    "threads": "threads",
    "bluesky": "bluesky",
}


def _platform_key_for_account(platform: str) -> str:
    """Map Blotato's account platform string to our caption key."""
    p = platform.lower()
    if p in ("youtube",):
        return "youtube_shorts"
    return p


class BlotatoPublisher:
    """Default publisher. Lists accounts, uploads video once, creates posts."""

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=10))
    def list_accounts(self) -> list[dict]:
        with httpx.Client(timeout=30.0) as c:
            r = c.get(f"{BLOTATO_BASE}/accounts", headers=_headers())
            if r.status_code >= 400:
                raise RuntimeError(f"Blotato list_accounts {r.status_code}: {r.text[:400]}")
            data = r.json()
        # API has been seen to return {data:[...]} or [...]
        accts = data.get("accounts") or data.get("data") or data
        if isinstance(accts, dict) and "items" in accts:
            accts = accts["items"]
        return accts if isinstance(accts, list) else []

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=10))
    def _create_media(self, video_path: Path) -> str:
        """Upload via the Blotato media endpoint; returns a media URL/id usable in create_post."""
        # Blotato accepts media as a URL or via presigned upload. We use multipart upload.
        with httpx.Client(timeout=300.0) as c:
            with video_path.open("rb") as f:
                r = c.post(
                    f"{BLOTATO_BASE}/media",
                    headers={"blotato-api-key": os.environ["BLOTATO_API_KEY"]},
                    files={"file": (video_path.name, f, "video/mp4")},
                )
            if r.status_code >= 400:
                raise RuntimeError(f"Blotato media upload {r.status_code}: {r.text[:400]}")
            data = r.json()
        # response often: { "url": "..." } or { "data": { "url": "..." } }
        if isinstance(data, dict):
            if "url" in data:
                return data["url"]
            if data.get("data") and isinstance(data["data"], dict) and "url" in data["data"]:
                return data["data"]["url"]
        raise RuntimeError(f"Blotato media upload returned unexpected shape: {data}")

    def _create_post(self, account: dict, caption: str, media_url: str) -> dict:
        platform = (account.get("platform") or account.get("type") or "").lower()
        account_id = account.get("id") or account.get("accountId") or ""
        body: dict[str, Any] = {
            "post": {
                "accountId": account_id,
                "content": {
                    "text": caption,
                    "platform": platform,
                    "mediaUrls": [media_url],
                },
                "target": {"targetType": platform},
            }
        }
        with httpx.Client(timeout=60.0) as c:
            r = c.post(f"{BLOTATO_BASE}/posts", headers=_headers(), json=body)
            if r.status_code >= 400:
                raise RuntimeError(f"Blotato create_post {platform} "
                                   f"{r.status_code}: {r.text[:400]}")
            return r.json()

    def publish(
        self, video_path: Path, script: Script, per_platform_captions: dict[str, str]
    ) -> list[PlatformReceipt]:
        log.info("Stage 6: uploading video to Blotato")
        media_url = self._create_media(video_path)
        accounts = self.list_accounts()
        log.info(f"Stage 6: publishing to {len(accounts)} Blotato accounts")
        receipts: list[PlatformReceipt] = []
        for acct in accounts:
            platform = (acct.get("platform") or acct.get("type") or "unknown").lower()
            account_id = str(acct.get("id") or acct.get("accountId") or "")
            cap_key = _platform_key_for_account(platform)
            caption = per_platform_captions.get(cap_key) or per_platform_captions.get(platform, "")
            if not caption:
                receipts.append(PlatformReceipt(
                    platform=platform, account_id=account_id, success=False,
                    error=f"no caption for platform key '{cap_key}'",
                    ts=datetime.now(timezone.utc).isoformat(),
                ))
                continue
            try:
                resp = self._create_post(acct, caption, media_url)
                post_id = (resp.get("id")
                           or resp.get("postId")
                           or (resp.get("data") or {}).get("id"))
                url = (resp.get("url") or (resp.get("data") or {}).get("url"))
                receipts.append(PlatformReceipt(
                    platform=platform, account_id=account_id, success=True,
                    post_id=str(post_id) if post_id else None, url=url,
                    ts=datetime.now(timezone.utc).isoformat(),
                ))
                log.info(f"Stage 6: posted to {platform} ({account_id})")
            except Exception as e:
                receipts.append(PlatformReceipt(
                    platform=platform, account_id=account_id, success=False,
                    error=str(e)[:400],
                    ts=datetime.now(timezone.utc).isoformat(),
                ))
                log.error(f"Stage 6: post to {platform} failed: {e}")
        return receipts
