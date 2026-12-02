"""Per-date scratch dir helpers (sandbox-local, ephemeral)."""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from .config import REPO_ROOT


def today_iso(tz_name: str | None = None) -> str:
    """ISO date string. Note: cron runs in routine-side TZ; this is process-local."""
    if tz_name:
        try:
            from zoneinfo import ZoneInfo
            return datetime.now(ZoneInfo(tz_name)).date().isoformat()
        except Exception:
            pass
    return date.today().isoformat()


def run_dir(date_str: str) -> Path:
    p = REPO_ROOT / "runs" / date_str
    p.mkdir(parents=True, exist_ok=True)
    return p


def artifact_path(date_str: str, name: str) -> Path:
    return run_dir(date_str) / name


# Standard artifact names
RESEARCH_JSON      = "01_research.json"
SCRIPT_JSON        = "02_script.json"
AVATAR_MP4         = "03_avatar.mp4"
AVATAR_ALPHA_WEBM  = "03_avatar_alpha.webm"
AVATAR_AUDIO_WAV   = "03_avatar_audio.wav"
TRANSCRIPT_JSON    = "03_transcript.json"
EDIT_SPEC_JSON     = "04_edit_spec.json"

def preview_mp4(version: int) -> str:
    return f"04_preview_v{version}.mp4"

RECEIPTS_JSON      = "06_post_receipts.json"
RUN_LOG_JSON       = "run.log"
