#!/usr/bin/env python
"""Step 1 - Generate VO. Reads <project>/script.txt, writes <project>/vo.mp3
using the configured ElevenLabs voice (config/settings.json).
Usage: python gen_vo.py <project>"""
import os, sys, json, subprocess, urllib.request, urllib.error, ssl
ctx = ssl.create_default_context()
import _env; _env.load()  # auto-load repo-root .env if present
EL = os.environ["ELEVENLABS_API_KEY"]
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1])
cfg = json.load(open(os.path.join(SYS, "config", "settings.json")))
text = open(os.path.join(PROJ, "script.txt"), encoding="utf-8").read().strip()
out = os.path.join(PROJ, "vo.mp3")
url = f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voice_id']}?output_format=mp3_44100_192"
body = {"text": text, "model_id": cfg["model"],
        "voice_settings": {"stability": cfg["stability"], "similarity_boost": cfg["similarity"],
                           "style": 0.0, "use_speaker_boost": True, "speed": 1.0}}
req = urllib.request.Request(url, data=json.dumps(body).encode(),
        headers={"xi-api-key": EL, "Content-Type": "application/json", "Accept": "audio/mpeg"}, method="POST")
try:
    with urllib.request.urlopen(req, context=ctx, timeout=300) as r:
        data = r.read()
except urllib.error.HTTPError as e:
    print("ERROR", e.code, e.read().decode()[:500]); sys.exit(1)
open(out, "wb").write(data)
d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=nw=1:nk=1", out], capture_output=True, text=True)
print(f"OK {out}  voice={cfg['voice_name']}  dur={d.stdout.strip()}s")
