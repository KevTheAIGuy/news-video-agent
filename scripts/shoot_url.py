#!/usr/bin/env python
"""Capture a real screenshot of a web page for the cursor-demo / showcase templates.
Reuses the same headless Chromium setup as capture_scene.py.
Usage: python scripts/shoot_url.py <url> <out.png> [--scroll N] [--width 1280] [--height 800] [--full] [--force]
If <out.png> already exists, it is kept (a user-provided asset wins) unless --force.
"""
import os, sys, argparse
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("url"); ap.add_argument("out")
ap.add_argument("--scroll", type=int, default=0)
ap.add_argument("--width", type=int, default=1280)
ap.add_argument("--height", type=int, default=800)
ap.add_argument("--full", action="store_true")
ap.add_argument("--force", action="store_true")
a = ap.parse_args()

if os.path.exists(a.out) and not a.force:
    print("KEEP (exists, user asset wins):", a.out); sys.exit(0)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")

with sync_playwright() as p:
    br = p.chromium.launch(headless=True, timeout=30000,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--force-color-profile=srgb"])
    page = br.new_context(viewport={"width": a.width, "height": a.height},
                          device_scale_factor=2, user_agent=UA).new_page()
    try:
        page.goto(a.url, wait_until="networkidle", timeout=45000)
    except Exception as e:
        print("goto warn:", e)
        try:
            page.goto(a.url, wait_until="domcontentloaded", timeout=20000)
        except Exception:
            pass
    for sel in ["button:has-text('Accept all')", "button:has-text('Accept additional cookies')",
                "button:has-text('Reject additional cookies')", "button:has-text('Accept')",
                "text=Accept all", "text=I agree"]:
        try:
            el = page.query_selector(sel)
            if el:
                el.click(timeout=1500); break
        except Exception:
            pass
    page.wait_for_timeout(1500)
    if a.scroll:
        page.evaluate(f"window.scrollTo(0, {a.scroll})")
        page.wait_for_timeout(1000)
    page.screenshot(path=a.out, full_page=a.full)
    br.close()
print("OK", a.out)
