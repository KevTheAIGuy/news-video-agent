#!/usr/bin/env python
"""Machine check for the 4-SECOND MOTION RULE: the video must never go more than 4s
without a new motion event. Onsets = video start (0.0), every b-roll start, every b-roll
end (start+dur), every overlay.segments[].fromMs, and cta_start.

Usage: python scripts/check_motion.py <slug> [--strict]
  default   warn only, always exits 0 (existing projects hold on purpose)
  --strict  exit 1 if any gap > 4.0s that is not a declared hold

A deliberate hold: put "hold_reason": "<why>" on the b-roll or overlay segment whose onset
OPENS the gap (for a b-roll that is its end onset, i.e. the talking-head beat after it).
That gap prints HOLD and never fails, even under --strict.
"""
import os, sys, json

SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
args = [a for a in sys.argv[1:] if not a.startswith("-")]
STRICT = "--strict" in sys.argv
PROJ = proj(args[0])
spec = json.load(open(os.path.join(PROJ, "spec.json")))

MAX = 4.0
DUR = float(spec.get("duration", 0))

# (time, label, hold_reason) - hold_reason travels with the onset that opens the next gap
onsets = [(0.0, "video start", None)]
for i, b in enumerate(spec.get("brolls") or []):
    s, d, hr = float(b["start"]), float(b["dur"]), b.get("hold_reason")
    onsets.append((s, f"broll{i+1} start", hr))
    onsets.append((s + d, f"broll{i+1} end", hr))
for i, s in enumerate((spec.get("overlay") or {}).get("segments") or []):
    onsets.append((s["fromMs"] / 1000.0, f"seg{i+1} '{s.get('title','')}'", s.get("hold_reason")))
if spec.get("cta_start") is not None:
    onsets.append((float(spec["cta_start"]), "cta_start", None))
onsets.sort(key=lambda o: o[0])

print(f"onsets={len(onsets)}  duration={DUR:.2f}s  limit={MAX:.1f}s")
print(f"{'from':>7} {'to':>7} {'gap':>6}  what")
worst = 0.0
over = holds = 0
for (t0, l0, hr), (t1, l1, _) in zip(onsets, onsets[1:]):
    gap = t1 - t0
    worst = max(worst, gap)
    if gap <= MAX:
        verdict = "OK  "
    elif hr:
        verdict, holds = "HOLD", holds + 1
    else:
        verdict, over = "GAP ", over + 1
    note = f" ({hr})" if verdict == "HOLD" else ""
    print(f"{t0:7.2f} {t1:7.2f} {gap:6.2f}  {verdict}  {l0} -> {l1}{note}")

print(f"longest gap {worst:.2f}s  over-{MAX:.0f}s: {over}" + (f"  (+{holds} declared hold(s))" if holds else ""))
if over:
    print(("FAIL: " if STRICT else "WARN: ") + f"{over} gap(s) over {MAX:.0f}s - fill with an "
          "overlay segment or a cutaway, or mark the entry with a hold_reason.")
    sys.exit(1 if STRICT else 0)
print(f"PASS: no motion gap over {MAX:.0f}s.")
