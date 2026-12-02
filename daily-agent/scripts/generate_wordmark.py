"""Generate a brand wordmark PNG using Pillow. Run once at setup time."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def generate(
    text: str = "Your Brand",
    out_path: Path = Path("hyperframes_project/assets/logo.png"),
    color: str = "#C9A227",
    width: int = 1200,
    height: int = 240,
) -> Path:
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Try a bold display font; fall back to default
    font_paths = [
        "C:/Windows/Fonts/Inter-Bold.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    font = None
    for p in font_paths:
        try:
            font = ImageFont.truetype(p, size=140)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = (width - text_w) // 2
    y = (height - text_h) // 2 - bbox[1]
    draw.text((x, y), text, fill=color, font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


if __name__ == "__main__":
    text = sys.argv[1] if len(sys.argv) > 1 else "Your Brand"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("hyperframes_project/assets/logo.png")
    p = generate(text=text, out_path=out)
    print(f"Wrote {p}")
