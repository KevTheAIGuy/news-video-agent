#!/usr/bin/env python
"""Optional audio step - generate a SUBTLE tense background music bed for <project>.
Writes <project>/music.mp3 (length auto-matched to vo.mp3). make_final.py mixes it in
quietly under the VO whenever music.mp3 (or spec["music"]) is present.

Keep it BACKGROUND: melodic but smooth/understated, never a driving trailer cue. Drop a
custom prompt in <project>/music_prompt.txt to override. make_final mixes at ~0.13 by
default (set spec["music"]={"file":"music.mp3","vol":0.13} to tune).
Usage: python gen_music.py <project> [length_seconds]"""
import os, sys, json, urllib.request, urllib.error, ssl, subprocess
import _env; _env.load()  # auto-load repo-root .env if present
ctx = ssl.create_default_context()
EL = os.environ["ELEVENLABS_API_KEY"]
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1])

def vo_dur():
    vo = os.path.join(PROJ, "vo.mp3")
    if os.path.exists(vo):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "csv=p=0", vo], capture_output=True, text=True)
        try: return float(r.stdout.strip())
        except Exception: return 48.0
    return 48.0

length = float(sys.argv[2]) if len(sys.argv) > 2 else vo_dur() + 0.2
PROMPT = ("A subtle, understated background music bed with a quietly tense, suspenseful mood. "
          "A soft minor-key melodic line on mellow synth and muted piano over warm ambient pads, "
          "with a light, slow steady pulse. Smooth and restrained, clearly melodic but never busy "
          "or aggressive, made to sit quietly under a spoken voiceover. Instrumental, no vocals, "
          "gentle consistent low energy, loopable.")
pf = os.path.join(PROJ, "music_prompt.txt")
if os.path.exists(pf): PROMPT = open(pf, encoding="utf-8").read().strip()

body = {"prompt": PROMPT, "music_length_ms": int(round(length * 1000)), "model_id": "music_v1"}
req = urllib.request.Request("https://api.elevenlabs.io/v1/music", data=json.dumps(body).encode(),
        headers={"xi-api-key": EL, "Content-Type": "application/json", "Accept": "audio/mpeg"},
        method="POST")
try:
    with urllib.request.urlopen(req, context=ctx, timeout=300) as r: data = r.read()
except urllib.error.HTTPError as e:
    print("ERROR", e.code, e.read().decode()[:500]); sys.exit(1)
out = os.path.join(PROJ, "music.mp3"); open(out, "wb").write(data)
d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
                   capture_output=True, text=True)
print(f"OK {out}  dur={d.stdout.strip()}s  (make_final mixes it in subtly under the VO)")
