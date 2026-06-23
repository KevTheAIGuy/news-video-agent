#!/usr/bin/env python
"""Robust capture: play the GSAP timeline ONCE (single early evaluate) and record
the page via Playwright's browser-side screencast. Avoids the per-frame evaluate
loop that freezes when the owning shell is backgrounded.
Usage: python capture_play.py <scene.html> <out.mp4> --dur N [--fps 30]"""
import os, sys, glob, argparse, subprocess, shutil
from playwright.sync_api import sync_playwright

def log(*x): print(*x, flush=True)
ap = argparse.ArgumentParser()
ap.add_argument("html"); ap.add_argument("out")
ap.add_argument("--dur", type=float, required=True)
ap.add_argument("--fps", type=int, default=30)
a = ap.parse_args()

html = os.path.abspath(a.html)
url = "file:///" + html.replace("\\", "/")
vdir = os.path.join(os.path.dirname(html), "_vid_" + os.path.splitext(os.path.basename(html))[0])
shutil.rmtree(vdir, ignore_errors=True); os.makedirs(vdir, exist_ok=True)

with sync_playwright() as p:
    br = p.chromium.launch(headless=True, timeout=30000,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--force-color-profile=srgb",
              "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows",
              "--disable-renderer-backgrounding",
              "--disable-features=CalculateNativeWinOcclusion,IntensiveWakeUpThrottling"])
    log("launched")
    ctx = br.new_context(viewport={"width": 1080, "height": 1920},
                         record_video_dir=vdir, record_video_size={"width": 1080, "height": 1920})
    page = ctx.new_page()
    page.goto(url, wait_until="domcontentloaded", timeout=20000)
    log("goto ok")
    page.wait_for_timeout(400)
    page.evaluate("() => { if (window.gsap) gsap.ticker.lagSmoothing(0); "
                  "window.__tl.seek(0); window.__tl.play(); }")
    log("playing")
    page.wait_for_timeout(int(a.dur * 1000) + 500)
    ctx.close()          # flush the webm
    br.close()
    log("recorded")

webm = sorted(glob.glob(os.path.join(vdir, "*.webm")))
if not webm:
    log("NO WEBM"); sys.exit(1)
cmd = ["ffmpeg", "-y", "-i", webm[-1],
       "-vf", f"fps={a.fps},scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1",
       "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
       "-t", str(a.dur), a.out]
r = subprocess.run(cmd, capture_output=True, text=True)
log("OK ->", a.out if r.returncode == 0 else "FFMPEG ERR\n" + r.stderr[-1500:])
