#!/usr/bin/env python
"""Step 2 - Transcribe. ElevenLabs Scribe on <project>/vo.mp3 -> <project>/words.json
(word-level timings used for captions + b-roll/avatar timing).
Usage: python transcribe.py <project>"""
import os, sys, json, uuid, urllib.request, ssl
import _env; _env.load()  # auto-load repo-root .env if present
ctx = ssl.create_default_context()
EL = os.environ["ELEVENLABS_API_KEY"]
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1]); path = os.path.join(PROJ, "vo.mp3")
boundary = "----el" + uuid.uuid4().hex
fields = {"model_id": "scribe_v1", "timestamps_granularity": "word",
          "diarize": "false", "tag_audio_events": "false"}
body = b""
for k, v in fields.items():
    body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
         f"filename=\"vo.mp3\"\r\nContent-Type: audio/mpeg\r\n\r\n").encode()
body += open(path, "rb").read() + f"\r\n--{boundary}--\r\n".encode()
req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body,
        headers={"xi-api-key": EL, "Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
with urllib.request.urlopen(req, context=ctx, timeout=300) as r:
    j = json.loads(r.read().decode())
words = [{"text": w["text"], "start": w["start"], "end": w["end"]}
         for w in j.get("words", []) if w.get("type", "word") == "word"]
out = os.path.join(PROJ, "words.json")
json.dump({"text": j.get("text", ""), "words": words}, open(out, "w", encoding="utf-8"),
          indent=2, ensure_ascii=False)
print(f"OK {out}  words={len(words)}  total={words[-1]['end'] if words else 0:.2f}s")
