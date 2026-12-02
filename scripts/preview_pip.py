#!/usr/bin/env python
"""Preview + set the circular PiP framing for <slug>.

The PiP must show the presenter head-and-shoulders, centered, at a consistent zoom on EVERY
video, no matter how the rotated HeyGen look framed him. This tool decouples the PiP
from avatar_crop_x: you give it the face center (cx,cy) and a square side (size) in the
RAW talking_head.mp4 coordinate space, it writes spec["pip"]={size,x,y}, and renders two
images to check:
  _pip/grid.png    - the raw avatar frame with a labeled 100px grid, the crop square,
                     and a crosshair at (cx,cy). Use it to read off the face center.
  _pip/preview.png - exactly what the circular PiP will look like (mask + blue ring).

Framing rule of thumb: put the crosshair on the bridge of the nose; pick `size` so the
square runs from a little above the hair to mid-chest (head + shoulders, not a tight
face crop and not a tiny floating head). Re-run with adjusted --cx/--cy/--size until the
preview is centered and reads as head-and-shoulders.

Usage:
  python preview_pip.py <slug>                       # propose a default, render previews
  python preview_pip.py <slug> --cx 640 --cy 300 --size 520
"""
import os, sys, json, argparse, subprocess
from PIL import Image, ImageDraw
import ratios
from brandlib import load_brand, hex2rgb

SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
ap = argparse.ArgumentParser()
ap.add_argument("slug"); ap.add_argument("--cx", type=int); ap.add_argument("--cy", type=int); ap.add_argument("--size", type=int)
a = ap.parse_args(); PROJ = proj(a.slug)
spec = json.load(open(os.path.join(PROJ, "spec.json")))
R = ratios.from_spec(spec)
RINGC = hex2rgb(load_brand(PROJ, SYS)["colors"]["accent"])   # the real PiP ring is the brand accent
TH = os.path.join(PROJ, "talking_head.mp4")

wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
    "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", TH],
    capture_output=True, text=True).stdout.strip()
W, H = [int(x) for x in wh.split("x")]

GEN = os.path.join(PROJ, "_pip"); os.makedirs(GEN, exist_ok=True)
raw = os.path.join(GEN, "raw.png")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "2", "-i", TH, "-frames:v", "1", raw], check=True)

pip = spec.get("pip", {})
prev_cx = pip.get("x", 0) + pip.get("size", 0) // 2 if pip else None
prev_cy = pip.get("y", 0) + pip.get("size", 0) // 2 if pip else None
# Default face centre when nothing is set yet. Vertical maps the avatar_crop_x window
# back into raw coords; landscape has no crop at all, so the frame centre is the guess.
if R["vertical"]:
    guess_cx = int(round((spec.get("avatar_crop_x", 1166) + R["width"] / 2.0) / (R["height"] / float(H))))
else:
    guess_cx = W // 2
cx = a.cx if a.cx is not None else (prev_cx if prev_cx is not None else guess_cx)
cy = a.cy if a.cy is not None else (prev_cy if prev_cy is not None else int(round(0.42 * H)))
size = a.size if a.size is not None else (pip.get("size") if pip else int(round(0.72 * H)))

size = max(80, min(size, H))                      # square cannot exceed the frame height
X = max(0, min(cx - size // 2, W - size))
Y = max(0, min(cy - size // 2, H - size))

img = Image.open(raw).convert("RGB")

g = img.copy(); d = ImageDraw.Draw(g)
for x in range(0, W, 100):
    d.line([(x, 0), (x, H)], fill=(70, 75, 90), width=1); d.text((x + 3, 3), str(x), fill=(120, 190, 255))
for y in range(0, H, 100):
    d.line([(0, y), (W, y)], fill=(70, 75, 90), width=1); d.text((3, y + 3), str(y), fill=(120, 190, 255))
d.rectangle([X, Y, X + size, Y + size], outline=RINGC, width=4)
d.line([(cx - 16, cy), (cx + 16, cy)], fill=(255, 70, 70), width=3)
d.line([(cx, cy - 16), (cx, cy + 16)], fill=(255, 70, 70), width=3)
g.save(os.path.join(GEN, "grid.png"))

D = 720
crop = img.crop((X, Y, X + size, Y + size)).resize((D, D))
mask = Image.new("L", (D, D), 0); ImageDraw.Draw(mask).ellipse([10, 10, D - 10, D - 10], fill=255)
bg = Image.new("RGB", (D, D), (11, 15, 23)); bg.paste(crop, (0, 0), mask)
ImageDraw.Draw(bg).ellipse([8, 8, D - 8, D - 8], outline=RINGC, width=20)
bg.save(os.path.join(GEN, "preview.png"))

spec["pip"] = {**spec.get("pip", {}), "size": int(size), "x": int(X), "y": int(Y)}  # keep "src" (multicam main angle)
json.dump(spec, open(os.path.join(PROJ, "spec.json"), "w"), indent=2)
print(f"raw={W}x{H}  cx={cx} cy={cy} size={size}  -> crop={size}:{size}:{X}:{Y}")
print("LOOK AT:", os.path.join(GEN, "preview.png"), "and", os.path.join(GEN, "grid.png"))
