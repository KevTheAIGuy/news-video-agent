"""Stage 4 — build EditSpec from script + transcript, render via Hyperframes.

EditSpec is the JSON we pass into the Hyperframes HTML composition (read at render time).
It contains per-beat layout, exact ms timings, caption chunks, and graphic payloads.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from .config import get_settings
from .log import get_logger
from .schemas import (
    CaptionChunk, EditBeat, EditSpec, Layout, Script, Transcript, TranscriptWord
)

log = get_logger(__name__)


# ---------- Word-level beat alignment ----------

_WORD_RE = re.compile(r"\b[\w'-]+\b")


def _norm(w: str) -> str:
    return re.sub(r"[^\w']+", "", w).lower()


def _align_beats_to_words(script: Script, transcript: Transcript) -> list[tuple[int, int]]:
    """For each beat, return (first_word_idx, last_word_idx) into transcript.words.

    Strategy: tokenize the script into words, build a beat -> contiguous word-range map
    by counting words per beat (assuming text_spans concatenate to script_text),
    then map onto transcript word indices in order. This is robust when transcript
    word counts differ slightly from script word counts (which they often do).
    """
    script_words = _WORD_RE.findall(script.script_text)
    beat_word_counts = [len(_WORD_RE.findall(b.text_span)) for b in script.beats]
    total_in_beats = sum(beat_word_counts)
    if total_in_beats == 0:
        raise RuntimeError("Beats had no extractable words")

    # If transcript word count differs from script, proportionally scale beat
    # word counts onto transcript indices.
    n_transcript = len(transcript.words)
    if n_transcript == 0:
        raise RuntimeError("Transcript empty")

    if total_in_beats == n_transcript:
        # 1:1 mapping
        ranges = []
        cursor = 0
        for cnt in beat_word_counts:
            ranges.append((cursor, cursor + cnt - 1))
            cursor += cnt
        return ranges

    # Proportional scaling — preserve beat boundaries proportionally
    boundaries: list[int] = [0]
    running = 0
    for cnt in beat_word_counts[:-1]:
        running += cnt
        idx = int(round(running / total_in_beats * n_transcript))
        idx = max(boundaries[-1] + 1, min(idx, n_transcript - 1))
        boundaries.append(idx)
    boundaries.append(n_transcript)

    ranges = []
    for i in range(len(beat_word_counts)):
        start = boundaries[i]
        end = boundaries[i + 1] - 1
        if end < start:
            end = start
        ranges.append((start, end))
    log.info(f"Stage 4: proportional alignment — {n_transcript} transcript words "
             f"across {len(beat_word_counts)} beats")
    return ranges


# ---------- Layout variety enforcement ----------

def _enforce_layout_variety(beats: list[EditBeat]) -> list[EditBeat]:
    """First/last = FULL; no >2 consecutive same layout; ensure ≥1 SHRINK_BOTTOM and ≥1 GRAPHIC_ONLY."""
    if not beats:
        return beats

    layouts: list[Layout] = [b.layout for b in beats]

    # First + last beats forced FULL
    layouts[0] = "FULL"
    layouts[-1] = "FULL"

    # No more than 2 consecutive identical
    for i in range(2, len(layouts)):
        if layouts[i] == layouts[i - 1] == layouts[i - 2]:
            # Swap to a different layout
            for alt in ("SHRINK_BOTTOM", "GRAPHIC_ONLY", "FULL"):
                if alt != layouts[i]:
                    layouts[i] = alt
                    break

    # Force at least one SHRINK_BOTTOM and one GRAPHIC_ONLY among middle beats
    middle = list(range(1, len(layouts) - 1))
    if middle:
        if "SHRINK_BOTTOM" not in layouts:
            layouts[middle[len(middle) // 2]] = "SHRINK_BOTTOM"
        if "GRAPHIC_ONLY" not in layouts:
            # put it on a middle beat that isn't the SHRINK_BOTTOM
            for idx in middle:
                if layouts[idx] != "SHRINK_BOTTOM":
                    layouts[idx] = "GRAPHIC_ONLY"
                    break

    for b, lay in zip(beats, layouts):
        b.layout = lay
    return beats


# ---------- Caption chunking ----------

def _chunk_words_to_captions(
    words: list[TranscriptWord], start_idx: int, end_idx: int,
    chunk_min: int, chunk_max: int
) -> list[CaptionChunk]:
    """Group consecutive transcript words into 2-3 word caption chunks."""
    chunks: list[CaptionChunk] = []
    i = start_idx
    while i <= end_idx:
        # Aim for chunk_max words but never exceed end_idx
        size = chunk_max if (i + chunk_max - 1) <= end_idx else max(chunk_min, end_idx - i + 1)
        size = max(1, size)
        group = words[i:i + size]
        text = " ".join(w.word for w in group).strip()
        chunks.append(CaptionChunk(
            text=text,
            start_ms=group[0].start_ms,
            end_ms=group[-1].end_ms,
        ))
        i += size
    return chunks


# ---------- Build EditSpec ----------

def build_spec(
    date_str: str, version: int, script: Script, transcript: Transcript
) -> EditSpec:
    s = get_settings()
    cap_cfg = s.captions

    beat_ranges = _align_beats_to_words(script, transcript)
    edit_beats: list[EditBeat] = []
    for beat, (start_w, end_w) in zip(script.beats, beat_ranges):
        start_ms = transcript.words[start_w].start_ms
        end_ms = transcript.words[end_w].end_ms
        captions = _chunk_words_to_captions(
            transcript.words, start_w, end_w,
            cap_cfg.words_per_chunk_min, cap_cfg.words_per_chunk_max
        )
        edit_beats.append(EditBeat(
            id=beat.id,
            layout=beat.suggested_layout,
            start_ms=start_ms,
            end_ms=end_ms,
            text=beat.text_span,
            graphic_hint=beat.graphic_hint,
            graphic_payload=beat.graphic_payload,
            captions=captions,
        ))

    edit_beats = _enforce_layout_variety(edit_beats)

    spec = EditSpec(
        date=date_str,
        version=version,
        duration_ms=transcript.words[-1].end_ms,
        brand={
            "primary": s.brand.primary,
            "accent": s.brand.accent,
            "ink": s.brand.ink,
            "paper": s.brand.paper,
            "caption_highlight": s.brand.caption_highlight,
            "font_display": s.brand.font_display,
            "font_body": s.brand.font_body,
            "wordmark_text": s.brand.wordmark_text,
            "logo_path": s.brand.logo_path,
        },
        beats=edit_beats,
    )
    return spec


def save_spec(spec: EditSpec, path: Path) -> None:
    path.write_text(spec.model_dump_json(indent=2), encoding="utf-8")
    log.info(f"Stage 4: saved edit_spec ({len(spec.beats)} beats, {spec.duration_ms}ms)")


# ---------- ffmpeg mux of audio + Hyperframes video ----------

def mux_audio(silent_video: Path, audio_wav: Path, final_out: Path,
              bitrate_kbps: int) -> None:
    """Mux the original avatar audio onto the Hyperframes-rendered visual.

    Re-encode video at target bitrate to keep file size under Airtable's 5MB cap.
    """
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-i", str(silent_video),
        "-i", str(audio_wav),
        "-c:v", "libx264", "-b:v", f"{bitrate_kbps}k",
        "-preset", "fast", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-map", "0:v:0", "-map", "1:a:0",
        "-shortest",
        "-movflags", "+faststart",
        str(final_out),
    ]
    subprocess.run(cmd, check=True)
    log.info(f"Stage 4: muxed final video -> {final_out.name}")
