"""Stage 5 — Airtable checkbox watcher + Claude patch loop.

Reads today's row, evaluates Approve / Re-render checkboxes:
  - Approve checked + status awaiting_approval -> trigger Stage 6 (caller does this)
  - Re-render checked + Edit notes non-empty + status awaiting_approval -> apply patches

The publish gate is a literal boolean field read. No LLM involvement in the gate decision.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Literal, Optional, TypedDict

from .llm import call_claude_json
from .log import get_logger
from .schemas import EditSpec, Script

log = get_logger(__name__)


class Decision(TypedDict, total=False):
    action: Literal["publish", "rerender", "wait", "expire", "noop"]
    record_id: str
    reason: str


def decide(row: dict, now_hour_local: int, expire_at_hour: int) -> Decision:
    """Pure function — given a row, return the next action."""
    fields = row.get("fields", {})
    status = fields.get("Status", "")
    approve = bool(fields.get("Approve"))
    rerender = bool(fields.get("Re-render"))
    notes = (fields.get("Edit notes") or "").strip()

    rid = row["id"]

    if status == "published":
        return {"action": "noop", "record_id": rid, "reason": "already published"}

    if approve and status == "awaiting_approval":
        return {"action": "publish", "record_id": rid, "reason": "Approve checked"}

    if rerender and notes and status == "awaiting_approval":
        return {"action": "rerender", "record_id": rid, "reason": "Re-render + notes"}

    if status == "awaiting_approval" and now_hour_local >= expire_at_hour:
        return {"action": "expire", "record_id": rid, "reason": "past expire hour"}

    return {"action": "wait", "record_id": rid, "reason": f"status={status}, "
                                                          f"approve={approve}, rerender={rerender}"}


# ---------- Patch application via Claude ----------

PATCH_SYSTEM = """You patch a video script and/or its edit spec based on free-text edit notes from the creator.

Return ONLY a JSON object with this shape:

{
  "script_patch": null OR { "script_text": "new script text", "rationale": "what changed" },
  "spec_patch":   null OR { "beat_overrides": [ { "id": int, "layout": "FULL|SHRINK_BOTTOM|GRAPHIC_ONLY", "graphic_hint": "...", "graphic_payload": {} } ], "caption_size_pct": 100, "rationale": "what changed" },
  "summary": "one-line description of the change made"
}

Rules:
- If the edit notes are about wording, story, hook, or length, return a script_patch (full new script_text staying within 125-135 words). spec_patch can be null.
- If the edit notes are about visual layout, captions, motion graphics — return a spec_patch only.
- Edit notes about both — return both.
- Preserve the chosen story and overall structure unless the notes explicitly ask to change it.
- NEVER include forbidden words: "demystify", "solopreneurs".

No markdown, no commentary, JSON only.
"""


class Patch(TypedDict, total=False):
    script_patch: Optional[dict]
    spec_patch: Optional[dict]
    summary: str


def make_patch(edit_notes: str, current_script: Script, current_spec: Optional[EditSpec]) -> Patch:
    """Ask Claude for a structured patch."""
    user = (
        f"Edit notes from creator:\n---\n{edit_notes}\n---\n\n"
        f"Current script (word_count={current_script.word_count}, "
        f"~{current_script.estimated_seconds}s):\n---\n{current_script.script_text}\n---\n\n"
        f"Current beats:\n{json.dumps([b.model_dump() for b in current_script.beats], indent=2)}\n"
    )
    if current_spec:
        user += f"\nCurrent edit spec layouts:\n{json.dumps([{'id': b.id, 'layout': b.layout} for b in current_spec.beats])}\n"
    payload = call_claude_json(PATCH_SYSTEM, user, max_tokens=2500, temperature=0.4)
    return payload  # type: ignore


def apply_script_patch(script: Script, patch: dict) -> Script:
    """Replace script text + recompute word_count/estimated_seconds. Beats are re-requested
    in the patch flow by calling Stage 2 fresh with the patched text as a constraint."""
    from .config import get_settings
    from .script import count_words, estimate_seconds

    new_text = patch["script_text"].strip()
    s_cfg = get_settings().script
    new = script.model_copy(update={
        "script_text": new_text,
        "word_count": count_words(new_text),
        "estimated_seconds": estimate_seconds(new_text, s_cfg.words_per_second),
    })
    return new


def apply_spec_patch(spec: EditSpec, patch: dict) -> EditSpec:
    """Apply layout/graphic overrides per beat."""
    overrides = {o["id"]: o for o in patch.get("beat_overrides", [])}
    new_beats = []
    for b in spec.beats:
        if b.id in overrides:
            o = overrides[b.id]
            new_beats.append(b.model_copy(update={
                "layout": o.get("layout", b.layout),
                "graphic_hint": o.get("graphic_hint", b.graphic_hint),
                "graphic_payload": o.get("graphic_payload", b.graphic_payload),
            }))
        else:
            new_beats.append(b)
    return spec.model_copy(update={"beats": new_beats})


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
