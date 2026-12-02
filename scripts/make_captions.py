#!/usr/bin/env python
"""Step 6 - Karaoke captions (brand accent active word, Arial) for <project>.
Captions run the ENTIRE video (every spoken word), in one consistent style.
They are anchored just ABOVE the bottom-left speaker PiP so the PiP never covers
a word; during the CTA window they lift above the CTA card for the same reason.
Usage: python make_captions.py <project>"""
import os, re, sys, json
import ratios
from brandlib import load_brand, hex2ass
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1])
words = json.load(open(os.path.join(PROJ, "words.json"), encoding="utf-8"))["words"]
spec = json.load(open(os.path.join(PROJ, "spec.json")))
R = ratios.from_spec(spec)
CAP = R["caption"]
BRAND = load_brand(PROJ, SYS); C = BRAND["colors"]
FONT = BRAND.get("font") or "Arial"
CTA = spec["cta_start"]
DUR = spec["duration"]

# Bottom-center anchor (an2). Every number below is the ratio's, from ratios.py:
# NORMAL_Y sits above the PiP, CTA_Y lifts captions above the CTA card for the close.
CENTER_X = CAP["center_x"]
NORMAL_Y = CAP["normal_y"]
CTA_Y = CAP["cta_y"]

# Karaoke look toggles (flip either off for a run without touching the logic).
CAP_POP = True          # active word scale-pops (hard cut in, no fade)
CAP_POP_SCALE = 116     # active word scaled to this %
CAP_EMPHASIZE = True    # persistent tint on numbers + a small set of emphatic words
# Measured, factual set: units of time/amount plus a few genuinely emphatic words.
EMPH_WORDS = {"never", "always", "every", "only", "first", "free",
              "seconds", "minutes", "hours", "days", "weeks", "months",
              "percent", "dollars", "half", "double", "twice"}

BLUE = r"{\1c" + hex2ass(C["accent"]) + "}"; WHITE = r"{\1c" + hex2ass(C["text"]) + "}"   # brand accent active word
EMPH = r"{\1c" + hex2ass(C["accent2"]) + "}"   # brand accent2 for emphasised words
POP_IN = (r"{\fscx%d\fscy%d}" % (CAP_POP_SCALE, CAP_POP_SCALE)) if CAP_POP else ""
POP_OUT = r"{\fscx100\fscy100}" if CAP_POP else ""

def is_emph(word):
    lw = word.lower()
    return bool(re.match(r"^\$?\d", lw)) or lw in EMPH_WORDS

def styled(text, active):
    core = text.strip().strip(",.!?;:\"'")
    if active:                                   # active word always wins: accent + pop
        return POP_IN + BLUE + core + WHITE + POP_OUT
    if CAP_EMPHASIZE and is_emph(core):
        return EMPH + core + WHITE
    return core

def tc(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
    return f"{h:d}:{m:02d}:{s:05.2f}"

# Group every word into karaoke chunks (<=max_words words or sentence end) across the
# whole timeline so captions are continuous from the first word to the last.
chunks, cur = [], []
for w in words:
    cur.append(w)
    if w["text"].strip()[-1:] in ".?!" or len(cur) >= CAP["max_words"]:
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
        parts = [styled(ww["text"], k == j) for k, ww in enumerate(ch)]
        y = CTA_Y if start >= CTA else NORMAL_Y
        pos = r"{\an2\pos(%d,%d)}" % (CENTER_X, y)
        events.append((start, end, pos + " ".join(parts)))

header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {R['width']}
PlayResY: {R['height']}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},{CAP['size']},&H00FFFFFF,&H00FFFFFF,&H001A1614,&H99000000,-1,0,0,0,100,100,0.6,0,1,{CAP['outline']},{CAP['shadow']},2,{CAP['margin_l']},{CAP['margin_r']},{CAP['margin_v']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
out = os.path.join(PROJ, "captions.ass")
with open(out, "w", encoding="utf-8") as f:
    f.write(header)
    for s, e, line in events:
        f.write(f"Dialogue: 0,{tc(s)},{tc(e)},Cap,,0,0,0,,{line}\n")
print(f"OK {out}  events={len(events)}  (full-timeline, PiP-safe)")
