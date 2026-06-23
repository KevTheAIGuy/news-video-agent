#!/usr/bin/env python
"""Verify SFX TIMING. Builds an SFX-only bus from spec["sfx"] and prints the peak level
in a short window at each placement (should be clearly audible) plus a couple of gap
windows (should be ~silent, around -90 dB). Use this every time you place SFX so each one
provably hits on time and nothing bleeds early/late.
Usage: python check_sfx.py <project>"""
import os, sys, json, subprocess
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1]); spec = json.load(open(os.path.join(PROJ, "spec.json")))
sfx = spec.get("sfx", [])
if not sfx:
    print("no sfx in spec.json"); sys.exit(0)

def maxvol(f, ss, t):
    r = subprocess.run(["ffmpeg", "-ss", str(ss), "-t", str(t), "-i", f, "-af", "volumedetect",
                        "-f", "null", "-"], cwd=PROJ, capture_output=True, text=True)
    for ln in r.stderr.splitlines():
        if "max_volume" in ln: return ln.split("max_volume:")[1].strip()
    return "n/a"

inputs = []; parts = []; labels = []
for j, s in enumerate(sfx):
    inputs += ["-i", os.path.join(PROJ, s["file"])]
    ms = int(round(float(s["t"]) * 1000)); vol = s.get("vol", 0.3)
    parts.append(f"[{j}:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay={ms}:all=1,volume={vol}[s{j}]")
    labels.append(f"s{j}")
parts.append("".join(f"[{l}]" for l in labels) + f"amix=inputs={len(labels)}:duration=longest:normalize=0[a]")
bus = os.path.join(PROJ, "_sfxbus.wav")
subprocess.run(["ffmpeg", "-y"] + inputs + ["-filter_complex", ";".join(parts), "-map", "[a]", bus],
               cwd=PROJ, capture_output=True, text=True)

print(f"{'SFX':18}{'t (s)':>8}   peak in +/-window  (gaps should be ~ -90 dB)")
items = sorted(sfx, key=lambda x: float(x["t"]))
for s in items:
    t = float(s["t"]); print(f"{os.path.basename(s['file']):18}{t:8.2f}   {maxvol(bus, max(0, t - 0.05), 0.6)}")
# a couple of gap probes between placements
ts = [float(s["t"]) for s in items]
for a, b in zip(ts, ts[1:]):
    if b - a > 2.0:
        g = (a + b) / 2; print(f"{'(gap)':18}{g:8.2f}   {maxvol(bus, g, 0.8)}")
os.remove(bus)
