"""Stage 4 compositor.

Originally wrapped Hyperframes' CLI render — but Hyperframes' Puppeteer-based
<video> scrubber proved unreliable (intermittently captured the wrong frame,
producing a "frozen avatar" output). We replaced it with a single ffmpeg pass
that draws captions + wordmark over the cropped avatar via the drawtext filter,
then muxes audio. Deterministic, no browser engine, no GSAP scrubbing quirks.

The module name + render() signature are preserved so orchestrator imports
don't need to change.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from .config import REPO_ROOT
from .log import get_logger
from .schemas import EditSpec

log = get_logger(__name__)

HYPERFRAMES_DIR = REPO_ROOT / "hyperframes_project"
HF_DATA_DIR = HYPERFRAMES_DIR / "data"
HF_ASSETS_DIR = HYPERFRAMES_DIR / "assets"


def _ensure_dirs() -> None:
    HF_DATA_DIR.mkdir(parents=True, exist_ok=True)
    HF_ASSETS_DIR.mkdir(parents=True, exist_ok=True)


def _crop_to_portrait(src: Path, dst: Path) -> None:
    """Center-crop a 16:9 landscape MP4 into a 9:16 portrait MP4 at 1080x1920."""
    vf = "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1080:1920:flags=lanczos"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
         "-i", str(src),
         "-vf", vf,
         "-c:v", "libx264", "-preset", "fast", "-crf", "20",
         "-pix_fmt", "yuv420p",
         "-an",
         str(dst)],
        check=True,
    )


def _stage_assets(date_str: str, avatar_video: Path, audio_wav: Path) -> dict[str, str]:
    """Crop avatar to portrait and copy audio into the staging dir."""
    run_dir = HF_ASSETS_DIR / f"run-{date_str}"
    run_dir.mkdir(parents=True, exist_ok=True)
    avatar_dest = run_dir / "avatar.mp4"
    audio_dest = run_dir / "avatar_audio.wav"

    log.info(f"Stage 4: center-cropping landscape avatar -> portrait {avatar_dest.name}")
    _crop_to_portrait(avatar_video, avatar_dest)
    shutil.copy2(audio_wav, audio_dest)

    return {
        "avatar_video": str(avatar_dest),
        "audio_wav": str(audio_dest),
    }


# ---- ffmpeg drawtext composition ----

# drawtext requires special-char escaping inside its text= value. ffmpeg treats
# these specially: backslash, colon, single-quote, percent. We backslash-escape
# them. Apostrophes need to be terminated/concatenated within single-quoted text.
def _escape_drawtext(s: str) -> str:
    # Per ffmpeg docs: \\ -> single backslash, \: -> literal colon, \' breaks the
    # single-quoted string. Easiest reliable form: backslash-escape \ : ' %
    return (s
            .replace("\\", "\\\\")
            .replace(":", "\\:")
            .replace("'", "’")  # curly apostrophe — renders fine, avoids quote war
            .replace("%", "\\%"))


def _font_path() -> str:
    """Return a TTF that ffmpeg can read for drawtext."""
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/HelveticaNeue.ttc",
    ]
    for p in candidates:
        if Path(p).exists():
            return p
    raise RuntimeError("No drawtext-compatible font found on system")


def _build_filtergraph(spec: EditSpec, brand: dict, date_str: str) -> str:
    """Build the ffmpeg drawtext filtergraph: wordmark + lower-third + per-caption boxes."""
    font = _font_path().replace("\\", "/").replace(":", "\\:")
    gold = (brand.get("accent") or "#C9A227").lstrip("#")
    paper = (brand.get("paper") or "#FFFFFF").lstrip("#")
    wordmark = (brand.get("wordmark_text") or "Your Brand").upper()

    # ffmpeg color is 0xRRGGBB
    gold_c = f"0x{gold}@0.95"
    paper_c = f"0x{paper}"
    bg_c = "black@0.45"

    filters = []

    # Top wordmark — visible the whole video
    filters.append(
        f"drawtext=fontfile='{font}':"
        f"text='{_escape_drawtext(wordmark)}':"
        f"fontsize=46:fontcolor={gold_c}:"
        f"x=(w-text_w)/2:y=60:"
        f"shadowcolor=black@0.6:shadowx=2:shadowy=2"
    )

    # Bottom lower-third: brand left, date right
    filters.append(
        f"drawtext=fontfile='{font}':"
        f"text='{_escape_drawtext(wordmark)}':"
        f"fontsize=30:fontcolor={gold_c}:"
        f"x=60:y=h-60:"
        f"shadowcolor=black@0.6:shadowx=2:shadowy=2"
    )
    filters.append(
        f"drawtext=fontfile='{font}':"
        f"text='{_escape_drawtext(date_str)}':"
        f"fontsize=26:fontcolor={paper_c}@0.85:"
        f"x=w-text_w-60:y=h-60:"
        f"shadowcolor=black@0.6:shadowx=2:shadowy=2"
    )

    # Per-caption chunks — gold text on translucent black box, sitting above lower-third
    for beat in spec.beats:
        for cap in beat.captions:
            start_s = cap.start_ms / 1000.0
            end_s = cap.end_ms / 1000.0
            txt = _escape_drawtext(cap.text)
            filters.append(
                f"drawtext=fontfile='{font}':"
                f"text='{txt}':"
                f"fontsize=72:fontcolor={gold_c}:"
                f"box=1:boxcolor={bg_c}:boxborderw=28:"
                f"x=(w-text_w)/2:y=h-280:"
                f"shadowcolor=black@0.7:shadowx=3:shadowy=3:"
                f"enable='between(t,{start_s:.3f},{end_s:.3f})'"
            )

    return ",".join(filters)


def _render_with_ffmpeg(spec: EditSpec, avatar_mp4: Path, out_silent: Path,
                        brand: dict, date_str: str) -> None:
    """Composite the avatar + wordmark + captions into a silent MP4 via ffmpeg."""
    filtergraph = _build_filtergraph(spec, brand, date_str)
    # Pass filter via -filter_complex_script to dodge Windows command-length limits
    script_path = out_silent.parent / f"{out_silent.stem}.filter.txt"
    script_path.write_text(filtergraph, encoding="utf-8")
    log.info(f"Stage 4: rendering composition via ffmpeg ({len(spec.beats)} beats, "
             f"{sum(len(b.captions) for b in spec.beats)} caption chunks)")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
         "-i", str(avatar_mp4),
         "-filter_complex_script", str(script_path),
         "-c:v", "libx264", "-preset", "fast", "-crf", "20",
         "-pix_fmt", "yuv420p",
         "-an",
         str(out_silent)],
        check=True,
    )


def render(date_str: str, version: int, spec: EditSpec,
           avatar_video: Path, audio_wav: Path, out_path: Path) -> Path:
    """Compose captions + brand chrome over the cropped avatar. Returns the silent visual MP4 path.

    The orchestrator muxes audio after this returns.
    """
    from .config import get_settings

    _ensure_dirs()
    asset_paths = _stage_assets(date_str, avatar_video, audio_wav)
    cropped_avatar = Path(asset_paths["avatar_video"])

    s = get_settings()
    brand = s.brand.model_dump()

    # Keep a record of variables on disk for parity with the old Hyperframes flow
    props = {**spec.model_dump(), "assets": asset_paths, "brand": brand}
    props_path = HF_DATA_DIR / f"{date_str}_v{version}.json"
    props_path.write_text(json.dumps(props, indent=2), encoding="utf-8")

    silent_out = out_path.parent / f"{out_path.stem}_silent.mp4"
    _render_with_ffmpeg(spec, cropped_avatar, silent_out, brand, date_str)
    log.info(f"Stage 4: ffmpeg composition -> {silent_out.name}")
    return silent_out


def is_initialized() -> bool:
    """Hyperframes is no longer required; always return True so the orchestrator runs Stage 4."""
    return True
