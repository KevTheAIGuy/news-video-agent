#!/usr/bin/env python
"""Validate that avatar-overlay segments are disjoint from every b-roll cutaway window
(so the transparent overlay never draws on top of a cutaway) and sit within the video.
Usage: python scripts/check_overlay.py <slug>"""
import os, sys, json

SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1])
spec = json.load(open(os.path.join(PROJ, "spec.json")))

GAP = 0.2  # required clearance (seconds) between an overlay beat and a cutaway
DUR = float(spec.get("duration", 0))
windows = [(float(b["start"]), float(b["start"]) + float(b["dur"])) for b in spec.get("brolls", [])]
segs = (spec.get("overlay") or {}).get("segments", [])

problems = []
for i, s in enumerate(segs):
    a, b = s["fromMs"] / 1000.0, s["toMs"] / 1000.0
    if b <= a:
        problems.append(f"segment {i} ('{s.get('title','')}'): toMs <= fromMs")
    if a < 0 or (DUR and b > DUR + 0.05):
        problems.append(f"segment {i} ('{s.get('title','')}'): {a:.2f}-{b:.2f}s is outside the video (0-{DUR:.2f}s)")
    for (ws, we) in windows:
        if a < we + GAP and ws - GAP < b:  # overlap within the gap clearance
            problems.append(f"segment {i} ('{s.get('title','')}') {a:.2f}-{b:.2f}s collides with cutaway {ws:.2f}-{we:.2f}s")

print(f"segments={len(segs)}  cutaways={len(windows)}  duration={DUR:.2f}s")
if problems:
    print("FAIL:")
    for p in problems:
        print("  -", p)
    sys.exit(1)
print("PASS: all overlay segments are clear of cutaways and within the video.")
