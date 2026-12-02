"""Stage 2 — pick #1 story, write 45-60s script in the presenter's voice, with hard duration guard."""
from __future__ import annotations

import json
import re
from pathlib import Path

from pydantic import ValidationError

from .config import get_settings
from .llm import call_claude_json
from .log import get_logger
from .schemas import Beat, ResearchOut, Script
from .voice import (
    SCRIPT_USER_PROMPT_TEMPLATE,
    ends_with_word,
    find_forbidden,
    opens_with_required,
    system_prompt,
)

log = get_logger(__name__)


_WORD_RE = re.compile(r"\b[\w'-]+\b")


def count_words(text: str) -> int:
    return len(_WORD_RE.findall(text))


def estimate_seconds(text: str, wps: float) -> float:
    return round(count_words(text) / wps, 1)


def _build_user(research: ResearchOut) -> str:
    window = "48 hours" if research.freshness_fallback else "24 hours"
    stories_json = json.dumps([item.model_dump() for item in research.items], indent=2)
    return SCRIPT_USER_PROMPT_TEMPLATE.format(window=window, stories_json=stories_json)


def _parse_script(payload: dict) -> Script:
    beats = []
    for b in payload.get("beats", []):
        try:
            beats.append(Beat(**b))
        except ValidationError as e:
            raise RuntimeError(f"Invalid beat in script response: {e}")
    script_text = payload["script_text"].strip()
    s_cfg = get_settings().script
    return Script(
        headline=payload["headline"].strip(),
        ranking_rationale=payload["ranking_rationale"].strip(),
        script_text=script_text,
        word_count=count_words(script_text),
        estimated_seconds=estimate_seconds(script_text, s_cfg.words_per_second),
        beats=beats,
        chosen_story_source_urls=payload.get("chosen_story_source_urls", []),
    )


def run_script(research: ResearchOut, output_path: Path) -> Script:
    """Generate script with retry on (over-length, forbidden words, invalid JSON)."""
    if output_path.exists() and output_path.stat().st_size > 0:
        log.info(f"Stage 2: artifact exists at {output_path.name}; reusing (resume)")
        return Script.model_validate_json(output_path.read_text(encoding="utf-8"))
    s_cfg = get_settings().script
    v_cfg = get_settings().voice
    system = system_prompt(v_cfg)
    user = _build_user(research)

    last_err: str = ""
    for attempt in range(1, 4):
        log.info(f"Stage 2: drafting script (attempt {attempt})")
        try:
            payload = call_claude_json(system, user, max_tokens=2500, temperature=0.6)
        except json.JSONDecodeError as e:
            last_err = f"invalid JSON: {e}"
            user = _build_user(research) + (
                f"\n\nYour previous response was not valid JSON ({e}). "
                f"Return ONLY a JSON object, no markdown."
            )
            continue

        try:
            script = _parse_script(payload)
        except (KeyError, RuntimeError, ValidationError) as e:
            last_err = f"shape error: {e}"
            user = _build_user(research) + (
                f"\n\nYour previous response did not match the schema ({e}). "
                f"Return the exact JSON structure specified."
            )
            continue

        # Duration enforcement
        if script.word_count > 140 or script.estimated_seconds > s_cfg.max_seconds:
            last_err = (
                f"too long ({script.word_count} words / ~{script.estimated_seconds}s); "
                f"trim to <={s_cfg.target_seconds}s (<=135 words)."
            )
            log.warning(f"Stage 2: {last_err}")
            user = _build_user(research) + (
                f"\n\nYour previous attempt was {script.word_count} words "
                f"(~{script.estimated_seconds}s). Trim to 125-135 words "
                f"(<={s_cfg.target_seconds}s). Preserve the same story and beat structure."
            )
            continue

        # Forbidden-words enforcement
        hits = find_forbidden(script.script_text, extra=s_cfg.forbidden_words)
        if hits:
            last_err = f"forbidden words present: {hits}"
            log.warning(f"Stage 2: {last_err}")
            user = _build_user(research) + (
                f"\n\nYour previous attempt used forbidden word(s): {hits}. "
                f"Rewrite without them and stay within 125-135 words."
            )
            continue

        # Opener enforcement — when config.yaml voice.opener is set
        if not opens_with_required(script.script_text, v_cfg.opener):
            last_err = f"script must open with '{v_cfg.opener}'"
            log.warning(f"Stage 2: {last_err}")
            user = _build_user(research) + (
                f"\n\nStart the script with these exact first words: \"{v_cfg.opener}\". "
                "Keep the same story and stay within 125-135 words."
            )
            continue

        # Signoff enforcement — when config.yaml voice.banned_last_word is set
        if ends_with_word(script.script_text, v_cfg.banned_last_word):
            last_err = f"script must not end on '{v_cfg.banned_last_word}'"
            log.warning(f"Stage 2: {last_err}")
            user = _build_user(research) + (
                f"\n\nDo NOT end the script on the word \"{v_cfg.banned_last_word}\". Close on a different "
                f"forward-pull line such as \"{v_cfg.signoff_example}\" Stay within 125-135 words."
            )
            continue

        # Success
        output_path.write_text(script.model_dump_json(indent=2), encoding="utf-8")
        log.info(f"Stage 2: saved script — \"{script.headline}\" "
                 f"({script.word_count} words / ~{script.estimated_seconds}s)")
        return script

    raise RuntimeError(f"Stage 2: failed after 3 attempts. Last error: {last_err}")
