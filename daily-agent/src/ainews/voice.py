"""Voice rules: system prompt for script generation + forbidden-words linter.

Who speaks, the brand, the optional opener and the banned last word come from config.yaml `voice:`."""
from __future__ import annotations

import re
from typing import Iterable


# Applied as the Claude system prompt; filled from config by system_prompt().
SYSTEM_PROMPT_TEMPLATE = """You write 45-60 second video scripts in {presenter}'s voice for a daily AI news short{brand_clause}.

VOICE RULES — apply strictly:
- Conversational and direct, like a smart friend who happens to be an expert. Not a lecture.
- Short sentences. Active voice. No adverbs. No filler.
- No jargon unless it's immediately explained in plain language in the next sentence.
- NEVER use the word "demystify".
- Prefer "entrepreneurs" over "solopreneurs".
{opener_rule}
- Anchor the story back to a tangible outcome for someone building or running a business — saving time, making money, shipping faster — but ONLY when that anchor lands naturally. If the story is purely technical and the business angle feels forced, skip it.
- Close clean with a short sign-off and a forward pull (e.g., "{signoff}").{banned_clause} Keep it tight — it's a 55-second clip, not a full training.

LENGTH:
- Target 125–135 words for roughly 55 seconds of spoken delivery.
- Hard ceiling: 140 words / 60 seconds. NEVER exceed this.

ACCURACY:
- Deliver the actual facts of the story (what happened, who, the key number or capability, why it matters).
- Do not invent stats or quotes.
"""


SCRIPT_USER_PROMPT_TEMPLATE = """Today's AI news, ranked by importance to AI specifically (model releases, major company moves, capability jumps, regulation, big funding/acquisitions, safety news). Down-rank thin PR fluff and "AI in [random industry]" filler.

Here are the candidate stories from the last {window}:

{stories_json}

Pick the SINGLE most important story.

Return ONLY a JSON object with this exact shape:

{{
  "ranking_rationale": "one short sentence on why this story won today",
  "headline": "the chosen story's headline (max 90 chars)",
  "chosen_story_source_urls": ["url1", "url2"],
  "script_text": "the 125-135 word script in the presenter's voice",
  "beats": [
    {{
      "id": 1,
      "text_span": "exact substring from script_text — sequential, non-overlapping, covering the entire script",
      "intent": "hook | stat | context | outcome | signoff",
      "suggested_layout": "FULL | SHRINK_BOTTOM | GRAPHIC_ONLY",
      "graphic_hint": "BIG_STAT | LOGO_DROP | BULLET_REVEAL | COMPARE_TWO | HEADLINE_CARD | NONE",
      "graphic_payload": {{"key": "value"}}
    }}
  ]
}}

BEAT RULES:
- 4 to 8 beats.
- text_spans must concatenate (in order, with single-space joins) back to the full script_text — every word covered exactly once.
- First beat = hook = FULL layout.
- Last beat = signoff = FULL layout.
- Include at least one SHRINK_BOTTOM (where graphic appears above me) and at least one GRAPHIC_ONLY (I'm hidden, graphic carries it).
- graphic_payload examples:
   - BIG_STAT: {{"value": "30%", "label": "of new code"}}
   - LOGO_DROP: {{"entity": "OpenAI", "tagline": "ships GPT-X"}}
   - BULLET_REVEAL: {{"bullets": ["a", "b", "c"]}}
   - COMPARE_TWO: {{"left": "old", "right": "new"}}
   - HEADLINE_CARD: {{"headline": "...", "source": "TechCrunch"}}

Output JSON only — no markdown fences, no commentary.
"""


_FORBIDDEN_RE = re.compile(r"\b(demystify|solopreneurs?)\b", re.IGNORECASE)


def find_forbidden(text: str, extra: Iterable[str] = ()) -> list[str]:
    hits = set(m.group(0) for m in _FORBIDDEN_RE.finditer(text))
    for w in extra:
        pattern = rf"\b{re.escape(w)}\b"
        for m in re.finditer(pattern, text, re.IGNORECASE):
            hits.add(m.group(0))
    return sorted(hits)


def system_prompt(voice) -> str:
    """Fill the template from config.yaml `voice:` (a VoiceCfg)."""
    opener_rule = (
        f'- Open EVERY script with these exact first words, verbatim: "{voice.opener}" — then flow straight '
        f'into the biggest thing in AI today. Keep the opener to ~1 sentence and do NOT reword it.'
        if voice.opener else
        '- Open with the stake of the story in the first sentence (no greeting), then flow straight into it.'
    )
    banned = (f' NEVER end the script on the word "{voice.banned_last_word}".'
              if voice.banned_last_word else "")
    return SYSTEM_PROMPT_TEMPLATE.format(
        presenter=voice.presenter_name,
        brand_clause=f' on the brand "{voice.brand_name}"' if voice.brand_name else "",
        opener_rule=opener_rule, signoff=voice.signoff_example, banned_clause=banned)


def _norm(text: str) -> str:
    t = re.sub(r"[^a-z0-9 ]+", " ", text.strip().lower())
    return re.sub(r"\s+", " ", t).strip()


def opens_with_required(text: str, opener: str) -> bool:
    """True if there is no required opener, or the script opens with it (punctuation-insensitive)."""
    return not opener or _norm(text).startswith(_norm(opener))


def ends_with_word(text: str, word: str) -> bool:
    """True if the script's last spoken word is `word` (only the ending is checked)."""
    words = re.findall(r"[a-z']+", text.lower())
    return bool(word) and bool(words) and words[-1] == word.lower()
