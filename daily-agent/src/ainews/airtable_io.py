"""Airtable monthly base lifecycle, schema scaffolding, row upsert, attachment uploads.

Uses Airtable Meta API to:
  - list/create bases in the configured workspace
  - create the `Episodes` table on first run of the month
  - upload attachments via the upload-attachment endpoint (Airtable handles hosting)

PAT must include: data.records:read, data.records:write, schema.bases:read, schema.bases:write.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import get_settings, Settings
from .log import get_logger

log = get_logger(__name__)

META_BASES_URL = "https://api.airtable.com/v0/meta/bases"
META_BASE_TABLES_URL = "https://api.airtable.com/v0/meta/bases/{base_id}/tables"
RECORDS_URL = "https://api.airtable.com/v0/{base_id}/{table}"
RECORDS_BY_ID_URL = "https://api.airtable.com/v0/{base_id}/{table}/{record_id}"
# Content upload (file < 5MB)
CONTENT_UPLOAD_URL = (
    "https://content.airtable.com/v0/{base_id}/{record_id}/{field}/uploadAttachment"
)


# ---------- HTTP helpers ----------

def _auth_headers(s: Settings) -> dict[str, str]:
    return {"Authorization": f"Bearer {s.env['AIRTABLE_API_KEY']}"}


def _check(r: httpx.Response) -> dict:
    if r.status_code >= 400:
        raise RuntimeError(f"Airtable error {r.status_code}: {r.text[:500]}")
    return r.json()


# ---------- Base + schema lifecycle ----------

def month_base_name(s: Settings, when: Optional[date] = None) -> str:
    when = when or date.today()
    return s.airtable.base_name_format.format(year=when.year, month=when.month)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2))
def _list_bases(s: Settings) -> list[dict]:
    out: list[dict] = []
    offset: str | None = None
    with httpx.Client(timeout=30.0) as c:
        while True:
            params = {"offset": offset} if offset else None
            r = c.get(META_BASES_URL, headers=_auth_headers(s), params=params)
            data = _check(r)
            out.extend(data.get("bases", []))
            offset = data.get("offset")
            if not offset:
                break
    return out


def _find_base(s: Settings, name: str) -> Optional[dict]:
    for b in _list_bases(s):
        if b.get("name") == name:
            return b
    return None


def _episodes_table_schema() -> dict:
    """The canonical schema Airtable will accept on table-create."""
    return {
        "name": "Episodes",
        "description": "One row per day per episode of the AI News avatar pipeline.",
        "fields": [
            {"name": "Date", "type": "date", "options": {"dateFormat": {"name": "iso"}}},
            {"name": "Status", "type": "singleSelect", "options": {"choices": [
                {"name": s} for s in [
                    "running", "awaiting_approval", "re_rendering",
                    "approved", "publishing", "published",
                    "skipped", "failed", "expired"
                ]
            ]}},
            {"name": "Version", "type": "number", "options": {"precision": 0}},
            {"name": "Headline", "type": "singleLineText"},
            {"name": "Ranking rationale", "type": "multilineText"},
            {"name": "Script", "type": "multilineText"},
            {"name": "Word count", "type": "number", "options": {"precision": 0}},
            {"name": "Estimated seconds", "type": "number", "options": {"precision": 1}},
            {"name": "Beats", "type": "multilineText"},
            {"name": "Freshness fallback", "type": "checkbox", "options": {"icon": "check", "color": "yellowBright"}},
            {"name": "Approve", "type": "checkbox", "options": {"icon": "check", "color": "greenBright"}},
            {"name": "Re-render", "type": "checkbox", "options": {"icon": "star", "color": "blueBright"}},
            {"name": "Edit notes", "type": "multilineText"},
            {"name": "Preview MP4", "type": "multipleAttachments"},
            {"name": "Final video", "type": "multipleAttachments"},
            {"name": "Avatar MP4", "type": "multipleAttachments"},
            {"name": "Research JSON", "type": "multipleAttachments"},
            {"name": "Transcript JSON", "type": "multipleAttachments"},
            {"name": "Edit spec JSON", "type": "multipleAttachments"},
            {"name": "Post receipts", "type": "multilineText"},
            {"name": "Sources", "type": "multilineText"},
            {"name": "Version log", "type": "multilineText"},
            {"name": "Error log", "type": "multilineText"},
            {"name": "Run log", "type": "multipleAttachments"},
        ],
    }


def ensure_month_base(s: Settings | None = None) -> str:
    """Find or create the `AINews YYYY-MM` base and ensure the Episodes table exists.

    Returns base_id.
    """
    s = s or get_settings()
    workspace_id = s.env.get("AIRTABLE_WORKSPACE_ID")
    if not workspace_id:
        raise RuntimeError("AIRTABLE_WORKSPACE_ID not set in env")

    name = month_base_name(s)
    existing = _find_base(s, name)
    if existing:
        base_id = existing["id"]
        log.info(f"Airtable: reusing existing base '{name}' ({base_id})")
        _ensure_episodes_table(s, base_id)
        return base_id

    # Create the base with the Episodes table inline
    body = {
        "name": name,
        "workspaceId": workspace_id,
        "tables": [_episodes_table_schema()],
    }
    with httpx.Client(timeout=60.0) as c:
        r = c.post(META_BASES_URL, headers={**_auth_headers(s),
                                            "Content-Type": "application/json"},
                   json=body)
        if r.status_code == 403:
            raise RuntimeError(
                "Airtable PAT lacks `schema.bases:write` scope. "
                "Regenerate at https://airtable.com/create/tokens with that scope, "
                "or create base manually named '" + name + "' in workspace " + workspace_id +
                " and re-run."
            )
        data = _check(r)
    base_id = data["id"]
    log.info(f"Airtable: created base '{name}' ({base_id})")
    return base_id


def _ensure_episodes_table(s: Settings, base_id: str) -> None:
    """If Episodes table doesn't exist in an existing base, create it.
    Also backfill any missing fields onto an existing table (handles schema additions
    like `Final video` to bases created before the field was part of the canonical schema).
    """
    url = META_BASE_TABLES_URL.format(base_id=base_id)
    with httpx.Client(timeout=30.0) as c:
        r = c.post(url, headers={**_auth_headers(s), "Content-Type": "application/json"},
                   json=_episodes_table_schema())
        if r.status_code in (200, 201):
            log.info(f"Airtable: created Episodes table in {base_id}")
            return
        if r.status_code == 422 and ("DUPLICATE_OR_EMPTY_FIELD_NAME" in r.text
                                     or "TABLE_NAME_ALREADY_EXISTS" in r.text
                                     or "DUPLICATE_TABLE_NAME" in r.text):
            _backfill_missing_fields(s, base_id)
            return
        log.warning(f"Airtable: ensure_table got {r.status_code} {r.text[:200]}")


def _list_tables(s: Settings, base_id: str) -> list[dict]:
    url = META_BASE_TABLES_URL.format(base_id=base_id)
    with httpx.Client(timeout=30.0) as c:
        r = c.get(url, headers=_auth_headers(s))
        return _check(r).get("tables", [])


def _backfill_missing_fields(s: Settings, base_id: str) -> None:
    """Add any fields from the canonical schema that aren't already on the live table."""
    schema = _episodes_table_schema()
    tables = _list_tables(s, base_id)
    table = next((t for t in tables if t.get("name") == schema["name"]), None)
    if not table:
        return
    existing_field_names = {f.get("name") for f in table.get("fields", [])}
    table_id = table["id"]
    fields_url = f"{META_BASE_TABLES_URL.format(base_id=base_id)}/{table_id}/fields"
    for fdef in schema["fields"]:
        if fdef["name"] in existing_field_names:
            continue
        with httpx.Client(timeout=30.0) as c:
            r = c.post(fields_url,
                       headers={**_auth_headers(s), "Content-Type": "application/json"},
                       json=fdef)
            if r.status_code in (200, 201):
                log.info(f"Airtable: added field '{fdef['name']}' to Episodes")
            else:
                log.warning(f"Airtable: failed to add field '{fdef['name']}': "
                            f"{r.status_code} {r.text[:200]}")


# ---------- Row CRUD ----------

def get_today_row(base_id: str, date_str: str, s: Settings | None = None) -> Optional[dict]:
    s = s or get_settings()
    url = RECORDS_URL.format(base_id=base_id, table=s.airtable.table_name)
    # {Date} is a date field; comparing it to a string literal with `=` does not match
    # in Airtable. Format the field to an ISO day string and compare that instead.
    params = {
        "filterByFormula": f"DATETIME_FORMAT({{Date}}, 'YYYY-MM-DD') = '{date_str}'",
        "maxRecords": 1,
    }
    with httpx.Client(timeout=30.0) as c:
        r = c.get(url, headers=_auth_headers(s), params=params)
        data = _check(r)
    records = data.get("records", [])
    return records[0] if records else None


def upsert_row(
    base_id: str, date_str: str, fields: dict[str, Any], s: Settings | None = None
) -> dict:
    s = s or get_settings()
    existing = get_today_row(base_id, date_str, s)
    body_fields = {"Date": date_str, **fields}
    if existing:
        url = RECORDS_BY_ID_URL.format(
            base_id=base_id, table=s.airtable.table_name, record_id=existing["id"]
        )
        with httpx.Client(timeout=30.0) as c:
            r = c.patch(url,
                        headers={**_auth_headers(s), "Content-Type": "application/json"},
                        json={"fields": body_fields})
            return _check(r)
    url = RECORDS_URL.format(base_id=base_id, table=s.airtable.table_name)
    with httpx.Client(timeout=30.0) as c:
        r = c.post(url,
                   headers={**_auth_headers(s), "Content-Type": "application/json"},
                   json={"fields": body_fields, "typecast": True})
        return _check(r)


def update_fields(base_id: str, record_id: str, fields: dict[str, Any],
                  s: Settings | None = None) -> dict:
    s = s or get_settings()
    url = RECORDS_BY_ID_URL.format(
        base_id=base_id, table=s.airtable.table_name, record_id=record_id
    )
    with httpx.Client(timeout=30.0) as c:
        r = c.patch(url,
                    headers={**_auth_headers(s), "Content-Type": "application/json"},
                    json={"fields": fields, "typecast": True})
        return _check(r)


# ---------- Attachment upload ----------

MAX_DIRECT_UPLOAD_BYTES = 5 * 1024 * 1024  # Airtable content upload limit
COMPRESS_TARGET_BYTES = int(4.5 * 1024 * 1024)  # leave headroom


def _compress_video_under_cap(src: Path) -> Path:
    """Re-encode a video at progressively lower bitrate until it fits Airtable's cap.

    Returns a path to the compressed copy (in the same dir, .compressed.mp4 suffix).
    Raises if even the lowest bitrate can't get under cap.
    """
    import subprocess

    duration_s = max(1.0, _probe_duration_s(src))
    headroom_bps = (COMPRESS_TARGET_BYTES * 8) / duration_s  # bits per second
    # Reserve ~96 kbps for audio
    target_video_bps = max(400_000, int(headroom_bps - 96_000))

    out = src.with_suffix(".compressed.mp4")
    for attempt, scale in enumerate([1.0, 0.85, 0.7]):
        vbps = int(target_video_bps * scale)
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
            "-i", str(src),
            "-c:v", "libx264", "-preset", "fast",
            "-b:v", f"{vbps}", "-maxrate", f"{int(vbps * 1.2)}",
            "-bufsize", f"{int(vbps * 2)}",
            "-c:a", "aac", "-b:a", "96k",
            "-movflags", "+faststart",
            str(out),
        ]
        subprocess.run(cmd, check=True)
        if out.stat().st_size <= MAX_DIRECT_UPLOAD_BYTES:
            log.info(f"Attachment auto-compress: {src.name} "
                     f"{src.stat().st_size} -> {out.stat().st_size} bytes "
                     f"(attempt {attempt + 1}, vbps={vbps})")
            return out
    raise RuntimeError(
        f"Could not compress {src.name} under {MAX_DIRECT_UPLOAD_BYTES} bytes "
        f"even at lowest bitrate (last size: {out.stat().st_size})."
    )


def _probe_duration_s(src: Path) -> float:
    """ffprobe duration in seconds; returns 0.0 if unavailable."""
    import subprocess

    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(src)],
            capture_output=True, text=True, check=True,
        )
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def attach_file(base_id: str, record_id: str, field_name: str, file_path: Path,
                s: Settings | None = None) -> dict:
    """Upload a local file to an attachment field on a record.

    Uses Airtable's content-upload endpoint (5MB cap). For oversized video files,
    transparently re-encodes with ffmpeg to fit before uploading.
    """
    s = s or get_settings()
    if not file_path.exists():
        raise FileNotFoundError(file_path)

    upload_path = file_path
    size = file_path.stat().st_size
    if size > MAX_DIRECT_UPLOAD_BYTES:
        ext = file_path.suffix.lower()
        if ext in (".mp4", ".mov", ".webm", ".mkv"):
            upload_path = _compress_video_under_cap(file_path)
        else:
            raise RuntimeError(
                f"{file_path.name} is {size} bytes > {MAX_DIRECT_UPLOAD_BYTES} "
                f"Airtable cap and not a video (can't auto-compress)."
            )

    content_type = mimetypes.guess_type(upload_path.name)[0] or "application/octet-stream"
    with upload_path.open("rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")

    url = CONTENT_UPLOAD_URL.format(base_id=base_id, record_id=record_id, field=field_name)
    body = {
        "contentType": content_type,
        "file": b64,
        # Keep the original filename in Airtable even if we compressed
        "filename": file_path.name,
    }
    with httpx.Client(timeout=120.0) as c:
        r = c.post(url,
                   headers={**_auth_headers(s), "Content-Type": "application/json"},
                   json=body)
        return _check(r)
