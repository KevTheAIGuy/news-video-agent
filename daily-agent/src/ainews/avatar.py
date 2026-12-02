"""Stage 3 — HeyGen Avatar V render (v3 API).

Single MP4 render per script using HeyGen's Avatar V engine for lifelike motion.
The avatar's natural setting (e.g. podcast scene) is preserved; Hyperframes overlays
captions on top in Stage 4.

Avatar V is only available via `POST /v3/videos` with engine: {type: "avatar_v"}.
The avatar look must have "avatar_v" in supported_api_engines.
"""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import get_settings
from .log import get_logger

log = get_logger(__name__)

HEYGEN_API = "https://api.heygen.com"


def _headers() -> dict[str, str]:
    return {
        "X-Api-Key": os.environ["HEYGEN_API_KEY"],
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=15))
def _submit_video(script_text: str) -> str:
    """POST /v3/videos with Avatar V engine. Returns video_id."""
    s = get_settings()
    body = {
        "type": "avatar",
        "avatar_id": s.heygen.avatar_id,
        "script": script_text,
        "voice_id": s.heygen.voice_id,
        "title": "ainews daily",
        "resolution": "1080p",
        "aspect_ratio": "16:9",
        "engine": {"type": "avatar_v"},
        "output_format": "mp4",
    }
    url = f"{HEYGEN_API}/v3/videos"
    with httpx.Client(timeout=60.0) as c:
        r = c.post(url, headers=_headers(), json=body)
        if r.status_code >= 400:
            raise RuntimeError(f"HeyGen v3 submit error {r.status_code}: {r.text[:500]}")
        data = r.json()
    # v3 response shape: { "video_id": "...", ... } at top level OR inside "data"
    vid = data.get("video_id") or (data.get("data") or {}).get("video_id")
    if not vid:
        raise RuntimeError(f"HeyGen v3 response missing video_id: {data}")
    return vid


def _poll_until_done(video_id: str, label: str = "main") -> dict:
    """GET /v3/videos/{video_id} until status=completed."""
    s = get_settings()
    url = f"{HEYGEN_API}/v3/videos/{video_id}"
    poll_interval = s.behavior.heygen_poll_interval_s
    timeout = s.behavior.heygen_timeout_s
    deadline = time.time() + timeout

    with httpx.Client(timeout=30.0) as c:
        while time.time() < deadline:
            r = c.get(url, headers=_headers())
            if r.status_code >= 400:
                log.warning(f"[{label}] poll {r.status_code}: {r.text[:200]}")
                time.sleep(poll_interval)
                continue
            payload = r.json()
            data = payload.get("data") or payload
            status = data.get("status") or data.get("state")
            if status in ("completed", "succeeded", "success"):
                log.info(f"[{label}] HeyGen v3 completed video_id={video_id}")
                return data
            if status in ("failed", "error"):
                err = data.get("error") or {}
                raise RuntimeError(f"[{label}] HeyGen v3 render failed: "
                                   f"{err.get('detail') or err.get('message') or 'unknown'}")
            log.info(f"[{label}] HeyGen v3 status={status} (waiting {poll_interval}s)")
            time.sleep(poll_interval)
    raise TimeoutError(f"[{label}] HeyGen v3 timed out after {timeout}s")


def _download(url: str, dest: Path) -> None:
    with httpx.Client(timeout=180.0, follow_redirects=True) as c:
        with c.stream("GET", url) as r:
            r.raise_for_status()
            with dest.open("wb") as f:
                for chunk in r.iter_bytes(chunk_size=64 * 1024):
                    f.write(chunk)


def _extract_audio(video_path: Path, wav_out: Path) -> None:
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", "16000", "-acodec", "pcm_s16le",
        str(wav_out),
    ]
    subprocess.run(cmd, check=True)


def run_avatar(
    script_text: str,
    out_mp4: Path,
    out_alpha_webm: Path,   # kept for orchestrator compat; we just copy mp4 path here
    out_audio_wav: Path,
) -> dict:
    """Submit one Avatar V render, download, extract audio. Returns metadata."""
    s = get_settings()
    if not s.heygen.avatar_id or not s.heygen.voice_id:
        raise RuntimeError(
            "config.yaml heygen.avatar_id and heygen.voice_id must be set. "
            "Run `ainews heygen list` to find your IDs."
        )

    # Crash-resume: skip re-render if the avatar artifacts already exist
    if (out_mp4.exists() and out_audio_wav.exists()
            and out_mp4.stat().st_size > 0):
        log.info(f"Stage 3: artifacts exist on disk; skipping HeyGen "
                 f"({out_mp4.name}, {out_audio_wav.name})")
        return {
            "video_id": "resumed-from-disk",
            "video_url": None,
            "duration_s": None,
            "engine": "resumed",
        }

    log.info("Stage 3: submitting Avatar V render (v3 API, 16:9 source -> cropped to 9:16 in Stage 4)")
    vid = _submit_video(script_text)
    log.info(f"Stage 3: video_id={vid}; polling /v3/videos/{vid}...")

    data = _poll_until_done(vid)
    video_url = data.get("video_url") or data.get("output_url") or data.get("url")
    if not video_url:
        # Try nested 'video.url' or 'output.video_url'
        video_url = ((data.get("video") or {}).get("url")
                     or (data.get("output") or {}).get("video_url"))
    if not video_url:
        raise RuntimeError(f"v3 completed payload has no video_url: {data}")

    log.info(f"Stage 3: downloading {video_url[:80]}...")
    _download(video_url, out_mp4)
    log.info("Stage 3: extracting audio")
    _extract_audio(out_mp4, out_audio_wav)

    # We no longer produce an alpha WebM (the avatar has its own scene).
    # Touch the alpha path so downstream code that checks existence doesn't blow up,
    # but mark it as the same MP4 — Hyperframes will treat it as the avatar layer.
    if not out_alpha_webm.exists():
        try:
            import shutil as _sh
            _sh.copy2(out_mp4, out_alpha_webm.with_suffix(".mp4"))
        except Exception:
            pass

    return {
        "video_id": vid,
        "video_url": video_url,
        "duration_s": data.get("duration") or data.get("duration_s"),
        "engine": "avatar_v",
    }
