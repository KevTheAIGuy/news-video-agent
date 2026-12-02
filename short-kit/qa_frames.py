"""Review sheets from an encoded file, by exact frame index (seek 12 frames early, then select the 13th).
  mids  three frames per scene (just after the cut, the middle, just before the end) on two sheets
  cuts  the two frames before and after every scene cut (the place a native render goes wrong)
  t1,t2,...  frames at chosen seconds, large
Look at every sheet before you call a render done.
Usage: python short-kit/qa_frames.py <slug|project-dir> "<mp4>" <tag> mids|cuts|t1,t2,...   -> qa/<tag>/*.jpg"""
import io, json, os, subprocess, sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) != 5:
    raise SystemExit(__doc__)
proj, src, tag, mode = sys.argv[1:5]
HERE = proj if os.path.isdir(proj) else os.path.join(ROOT, "projects", proj)
src = src if os.path.isabs(src) else os.path.join(HERE, src)
out = os.path.join(HERE, "qa", tag); os.makedirs(out, exist_ok=True)
FPS = 30
tl = json.load(open(os.path.join(HERE, "timeline.json")))


def frame(n, w=360):
    back = min(n, 12)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{(n - back) / FPS:.6f}", "-i", src, "-vf", f"select=eq(n\\,{back}),scale={w}:-1",
                          "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True).stdout
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    d = ImageDraw.Draw(im); d.rectangle([0, 0, 118, 20], fill="black"); d.text((4, 4), f"f{n} {n / FPS:.2f}s", fill="yellow")
    return im


def sheet(frames, cols, name, w=360):
    ims = [frame(n, w) for n in frames]
    W, H = ims[0].size; rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGB", (W * cols, H * rows))
    for i, im in enumerate(ims):
        s.paste(im, ((i % cols) * W, (i // cols) * H))
    s.save(os.path.join(out, name), quality=84); print(os.path.join(out, name), s.size)


if mode == "cuts":
    cuts = [round(s["start"] * FPS) for s in tl["scenes"]][1:]
    sheet([f for c in cuts for f in (c - 2, c - 1, c, c + 1)], 8, "cuts.jpg", 270)
elif mode == "mids":
    ts = [t for sc in tl["scenes"] for t in (sc["start"] + .3, (sc["start"] + sc["end"]) / 2, sc["end"] - .15)]
    half = len(ts) // 2
    sheet([round(t * FPS) for t in ts[:half]], 9, "mids1.jpg", 280)
    sheet([round(t * FPS) for t in ts[half:]], 9, "mids2.jpg", 280)
else:
    sheet([round(float(t) * FPS) for t in mode.split(",")], 4, "at.jpg", 540)
