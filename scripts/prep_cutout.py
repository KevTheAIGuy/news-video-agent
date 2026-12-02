#!/usr/bin/env python
"""Prepare a transparent HeyGen twin render (created via MCP with outputFormat "webm") for the
cutout presenter: download it, prove the alpha channel survived, re-encode a seekable 30fps
VP9+alpha clip with a 1.2s held end frame, save an alpha still, and measure the figure so the
composition presets start from real numbers instead of guesses. For the current full-width
cutout look, use short-kit/ instead (short-kit/README.md).
Usage: python prep_cutout.py <project> <main|side> <video_id | video_url | local .webm>
Writes angle_<angle>.webm, cam_<angle>.webm, assets/<angle>-still.png, cutout_<angle>.json.
Polling and downloading are free, so a video_id resolves through the API key like render_avatar.py --fetch."""
import os, sys, json, time, subprocess, urllib.request, ssl
from PIL import Image
import _env; _env.load()  # auto-load repo-root .env if present
ctx = ssl.create_default_context()
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
if len(sys.argv) != 4 or sys.argv[2] not in ("main", "side"):
    sys.exit(__doc__)
PROJ, ANGLE, SRC = proj(sys.argv[1]), sys.argv[2], sys.argv[3]
os.makedirs(os.path.join(PROJ, "assets"), exist_ok=True)
raw = os.path.join(PROJ, f"angle_{ANGLE}.webm")
cam = os.path.join(PROJ, f"cam_{ANGLE}.webm")
still = os.path.join(PROJ, "assets", f"{ANGLE}-still.png")


def get(url):
    rq = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(rq, context=ctx, timeout=600) as r:
        return r.read()


def resolve(video_id):
    hdr = {"X-Api-Key": os.environ["HEYGEN_API_KEY"], "User-Agent": "Mozilla/5.0"}
    for i in range(150):
        rq = urllib.request.Request(f"https://api.heygen.com/v1/video_status.get?video_id={video_id}", headers=hdr)
        with urllib.request.urlopen(rq, context=ctx, timeout=60) as r:
            d = json.loads(r.read())["data"]
        print(f"[{i * 8}s] {d.get('status')} {d.get('error') or ''}")
        if d.get("status") == "completed":
            return d["video_url"]
        if d.get("status") in ("failed", "error"):
            sys.exit(f"FAILED {json.dumps(d)[:400]}")
        time.sleep(8)
    sys.exit("TIMED OUT waiting for the render")


# stage the incoming file and check it before it can replace an existing angle
local = os.path.exists(SRC)
staged = SRC if local else raw + ".part"
if not local:
    open(staged, "wb").write(get(SRC if SRC.startswith("http") else resolve(SRC)))
probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams",
                                            "-show_format", "-of", "json", staged], text=True))
v = probe["streams"][0]
tags = {k.lower(): val for k, val in (v.get("tags") or {}).items()}
if v.get("codec_name") != "vp9" or tags.get("alpha_mode") != "1":
    sys.exit(f"NO ALPHA: {v.get('codec_name')} tags={tags}. Re-create with outputFormat webm; an mp4 has no cutout.")
W, H, dur = v["width"], v["height"], float(probe["format"]["duration"])
if not local:
    os.replace(staged, raw)
elif os.path.abspath(SRC) != os.path.abspath(raw):
    open(raw, "wb").write(open(SRC, "rb").read())

# libvpx-vp9 must do the decoding: ffmpeg's native vp9 decoder silently drops the alpha plane.
subprocess.run(["ffmpeg", "-y", "-v", "error", "-c:v", "libvpx-vp9", "-i", raw, "-an",
                "-vf", "fps=30,tpad=stop_mode=clone:stop_duration=1.2", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
                "-crf", "24", "-b:v", "0", "-g", "15", "-auto-alt-ref", "0", "-row-mt", "1",
                "-deadline", "good", "-cpu-used", "4", cam], check=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-c:v", "libvpx-vp9", "-ss", f"{min(20.0, dur / 2):.2f}", "-i", raw,
                "-frames:v", "1", "-pix_fmt", "rgba", still], check=True)

# figure geometry from the still's alpha: head top, head centre, and the first row where the figure
# (arms or desk) spans the frame, which is where unmasked side edges would show once it is scaled down
a = Image.open(still).getchannel("A").point(lambda x: 255 if x > 128 else 0)
px, bbox = a.load(), a.getbbox()
if not bbox:
    sys.exit("EMPTY MATTE: the still has no opaque pixels")
def row(y): return [x for x in range(0, W, 2) if px[x, y]]
head_top = bbox[1]
head_xs = [x for y in range(head_top, min(H, head_top + 120)) for x in row(y)]
head_cx = round(sum(head_xs) / len(head_xs)) if head_xs else W // 2
full_width_from = next((y for y in range(head_top + 200, H) if len(row(y)) * 2 >= .95 * W), None)
info = {"angle": ANGLE, "source": SRC, "width": W, "height": H, "duration": round(dur, 3),
        "bbox": bbox, "head_top": head_top, "head_cx": head_cx, "full_width_from": full_width_from,
        "preset_formula": "x = target_cx - head_cx*scale; y = 1920 - height*scale  (wrapper transform-origin 0 0, bottom edge on the frame bottom)"}
json.dump(info, open(os.path.join(PROJ, f"cutout_{ANGLE}.json"), "w"), indent=2)
print("OK", cam)
print(json.dumps({k: info[k] for k in ("width", "height", "duration", "head_top", "head_cx", "full_width_from")}))
