#!/usr/bin/env python
"""QC - catch a full-screen avatar 'flash' at back-to-back b-roll boundaries in final.mp4.

When two cutaways are contiguous (next.start ~= current.end), make_final.py holds the
outgoing scene's last frame and cross-dissolves the next scene in ON TOP of it, so the
transition reads scene -> scene. If that ever regresses, the avatar briefly shows
full-screen between the two cutaways. This check detects exactly that: for every
contiguous boundary it samples final.mp4 across the transition window and measures how
close each frame is to the bare avatar crop at that instant (ignoring the bottom band,
where the PiP + captions legitimately show the avatar/text). A frame that looks like the
avatar = a flash.

Usage: python check_transitions.py <project> [threshold]
  threshold = mean-abs-diff (0..255) below which a final frame is judged "= the avatar".
              default 26. A clean scene-to-scene transition is far above this (brand
              scenes differ a lot from the kitchen/skin avatar); a flash drops near 0.
Exit 0 = PASS (no flash), 1 = FAIL.
"""
import os, sys, json, subprocess, tempfile
from PIL import Image, ImageChops

SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1])
THRESH = float(sys.argv[2]) if len(sys.argv) > 2 else 26.0
spec = json.load(open(os.path.join(PROJ, "spec.json")))
brolls = spec.get("brolls", [])
CROPX = spec.get("avatar_crop_x", 1166)
FINAL = os.path.join(PROJ, "final.mp4")
AV = os.path.join(PROJ, "talking_head.mp4")
BASE_VF = f"scale=-2:1920,crop=1080:1920:{CROPX}:0,setsar=1"   # same crop make_final uses

def grab(src, t, vf=None):
    pre = max(0.0, t - 0.5)
    fd, png = tempfile.mkstemp(suffix=".png"); os.close(fd)
    cmd = ["ffmpeg", "-y", "-ss", f"{pre}", "-i", src, "-ss", f"{t - pre}"]
    if vf: cmd += ["-vf", vf]
    cmd += ["-frames:v", "1", png]
    subprocess.run(cmd, capture_output=True)
    im = Image.open(png).convert("RGB"); im.load(); os.remove(png)
    return im

def region(im):  # compare only the top region; the bottom band has the PiP + captions
    return im.crop((0, 0, 1080, 1330))

def mad(a, b):
    h = ImageChops.difference(region(a), region(b)).histogram()
    total = count = 0
    for ch in range(3):
        for v, n in enumerate(h[ch*256:(ch+1)*256]):
            total += v * n; count += n
    return total / max(1, count)

boundaries = [brolls[i]["start"] + brolls[i]["dur"]
              for i in range(len(brolls) - 1)
              if abs(brolls[i+1]["start"] - (brolls[i]["start"] + brolls[i]["dur"])) < 0.30]

if not boundaries:
    print("no contiguous boundaries to check."); sys.exit(0)

fails = []
print(f"{'boundary(s)':>12}  {'min MAD->avatar':>16}  verdict")
for tb in boundaries:
    mn = min(mad(grab(FINAL, tb + off), grab(AV, tb + off, BASE_VF))
             for off in (-0.05, 0.0, 0.05, 0.10, 0.15, 0.20, 0.25) if tb + off >= 0)
    ok = mn >= THRESH
    if not ok: fails.append(round(tb, 2))
    print(f"{tb:12.2f}  {mn:16.1f}  {'PASS' if ok else 'FAIL (avatar flash)'}")

print("PASS: no avatar flash at contiguous boundaries." if not fails
      else f"FAIL: avatar flashes through at {fails} - re-run make_final.py (contiguous "
           f"cutaways must cross-dissolve scene-to-scene, not via the avatar).")
sys.exit(1 if fails else 0)
