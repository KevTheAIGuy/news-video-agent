"""Word-level transcript: try HeyGen captions first, fall back to ElevenLabs Scribe STT."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

import httpx

from .log import get_logger
from .schemas import Transcript, TranscriptWord

log = get_logger(__name__)


HEYGEN_API = "https://api.heygen.com"
ELEVENLABS_STT_URL = "https://api.elevenlabs.io/v1/speech-to-text"


def _try_heygen_captions(video_id: str) -> Optional[Transcript]:
    """Some HeyGen plans expose word-timed captions; attempt and gracefully fail."""
    key = os.environ["HEYGEN_API_KEY"]
    url = f"{HEYGEN_API}/v1/video/transcript"
    try:
        with httpx.Client(timeout=30.0) as c:
            r = c.get(url, headers={"X-Api-Key": key}, params={"video_id": video_id})
            if r.status_code >= 400:
                log.info(f"HeyGen transcript endpoint returned {r.status_code}; falling back")
                return None
            data = r.json().get("data") or r.json()
    except Exception as e:
        log.info(f"HeyGen transcript fetch failed ({e}); falling back to ElevenLabs")
        return None

    # Different plans return different shapes; accept any with word-level timing
    words_raw = data.get("words") or data.get("word_segments") or []
    if not words_raw:
        return None

    out = []
    for w in words_raw:
        try:
            text = w.get("word") or w.get("text") or ""
            start = w.get("start") or w.get("start_ms") or 0
            end = w.get("end") or w.get("end_ms") or 0
            # Heuristic: HeyGen sometimes returns seconds as floats
            if isinstance(start, float) and start < 100:
                start = int(start * 1000)
            if isinstance(end, float) and end < 100:
                end = int(end * 1000)
            out.append(TranscriptWord(word=text, start_ms=int(start), end_ms=int(end)))
        except Exception:
            continue
    if not out:
        return None
    return Transcript(words=out, source="heygen")


def _elevenlabs_scribe(audio_wav: Path) -> Transcript:
    key = os.environ["ELEVENLABS_API_KEY"]
    headers = {"xi-api-key": key}
    files = {"file": (audio_wav.name, audio_wav.open("rb"), "audio/wav")}
    data = {
        "model_id": "scribe_v1",
        "timestamps_granularity": "word",
        "language_code": "en",
    }
    with httpx.Client(timeout=180.0) as c:
        r = c.post(ELEVENLABS_STT_URL, headers=headers, data=data, files=files)
        if r.status_code >= 400:
            raise RuntimeError(f"ElevenLabs Scribe {r.status_code}: {r.text[:400]}")
        payload = r.json()

    words: list[TranscriptWord] = []
    for w in payload.get("words", []):
        # ElevenLabs returns seconds (floats). Convert to ms ints.
        text = (w.get("text") or w.get("word") or "").strip()
        if not text:
            continue
        s = w.get("start")
        e = w.get("end")
        if s is None or e is None:
            continue
        words.append(TranscriptWord(
            word=text,
            start_ms=int(round(float(s) * 1000)),
            end_ms=int(round(float(e) * 1000)),
        ))
    if not words:
        raise RuntimeError("ElevenLabs Scribe returned no words")
    return Transcript(words=words, source="elevenlabs")


def run_transcript(
    video_id: str | None,
    audio_wav: Path,
    output_path: Path,
) -> Transcript:
    """Try HeyGen first if we have a video_id, then ElevenLabs as fallback."""
    log.info("Stage 3b: fetching word-level transcript")
    t: Optional[Transcript] = None
    if video_id:
        t = _try_heygen_captions(video_id)
    if t is None:
        log.info("Using ElevenLabs Scribe for transcript")
        t = _elevenlabs_scribe(audio_wav)
    output_path.write_text(t.model_dump_json(indent=2), encoding="utf-8")
    log.info(f"Stage 3b: saved {len(t.words)} words ({t.source})")
    return t
