#!/usr/bin/env python
"""Step 6 - Karaoke captions (brand-accent active word, Arial) for <project>.
Captions run the ENTIRE video (every spoken word), in one consistent style.
They are anchored just ABOVE the bottom-left speaker PiP so the PiP never covers
a word; during the CTA window they lift above the CTA card for the same reason.
Usage: python make_captions.py <project>"""
import os, sys, json
from brandlib import load_brand, hex2ass
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1])
words = json.load(open(os.path.join(PROJ, "words.json"), encoding="utf-8"))["words"]
spec = json.load(open(os.path.join(PROJ, "spec.json")))
BRAND = load_brand(PROJ, SYS); C = BRAND["colors"]
FONT = BRAND.get("font") or "Arial"
CTA = spec["cta_start"]
DUR = spec["duration"]

# Bottom-center anchor (an2). NORMAL_Y sits above the PiP (PiP top ~y1470);
# CTA_Y lifts captions above the CTA card (card top ~y1068) for the close.
CENTER_X = 540
NORMAL_Y = 1420
CTA_Y = 1030

BLUE = r"{\1c" + hex2ass(C["accent"]) + "}"; WHITE = r"{\1c" + hex2ass(C["text"]) + "}"   # brand accent active word
def tc(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
    return f"{h:d}:{m:02d}:{s:05.2f}"

# Group every word into karaoke chunks (<=3 words or sentence end) across the
# whole timeline so captions are continuous from the first word to the last.
chunks, cur = [], []
for w in words:
    cur.append(w)
    if w["text"].strip()[-1:] in ".?!" or len(cur) >= 3:
        chunks.append(cur); cur = []
if cur: chunks.append(cur)

events = []
for ci, ch in enumerate(chunks):
    nxt = chunks[ci + 1][0]["start"] if ci + 1 < len(chunks) else None
    # keep each chunk on screen until the next one starts (continuous, readable)
    chunk_end = nxt if nxt is not None else ch[-1]["end"] + 0.6
    chunk_end = min(chunk_end, DUR)
    for j, w in enumerate(ch):
        start = w["start"]; end = ch[j + 1]["start"] if j + 1 < len(ch) else chunk_end
        if end <= start: end = start + 0.12
        parts = []
        for k, ww in enumerate(ch):
            t = ww["text"].strip().strip(",.!?;:\"'")
            parts.append((BLUE + t + WHITE) if k == j else t)
        y = CTA_Y if start >= CTA else NORMAL_Y
        pos = r"{\an2\pos(%d,%d)}" % (CENTER_X, y)
        events.append((start, end, pos + " ".join(parts)))

header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},66,&H00FFFFFF,&H00FFFFFF,&H001A1614,&H99000000,-1,0,0,0,100,100,0.6,0,1,5,3,2,90,90,360,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
out = os.path.join(PROJ, "captions.ass")
with open(out, "w", encoding="utf-8") as f:
    f.write(header)
    for s, e, line in events:
        f.write(f"Dialogue: 0,{tc(s)},{tc(e)},Cap,,0,0,0,,{line}\n")
print(f"OK {out}  events={len(events)}  (full-timeline, PiP-safe)")
