#!/usr/bin/env python
"""Step 1 - Generate VO. Reads <project>/script.txt, writes <project>/vo.mp3
using the configured ElevenLabs voice (config/settings.json).
Usage: python gen_vo.py <project>   |   python gen_vo.py --selftest

Timings are NOT produced here. transcribe.py runs Scribe over the finished
vo.mp3, so a post_atempo speed change is measured off the real audio and
captions stay in sync automatically."""
import os, re, sys, json, subprocess, tempfile, urllib.request, urllib.error, ssl
import _env; _env.load()  # auto-load repo-root .env if present

ACCT_ENV = {"secondary": "ELEVENLABS_API_KEY_2", "shared": "ELEVENLABS_API_KEY"}
BREAK_RE = re.compile(r'<break\s+time="([\d.]+)s"\s*/>')


def split_breaks(text):
    """v3 silently drops SSML <break> tags (measured 2026-07-27: a 0.8s break moved
    a 4.80s render to 4.96s). Turbo v2 honours them. So on v3 we cut the script at
    each tag, render the pieces, and splice real silence back in at the exact length.
    Returns [(text, silence_after_seconds), ...]."""
    parts, pos = [], 0
    for m in BREAK_RE.finditer(text):
        chunk = text[pos:m.start()].strip()
        if chunk:
            parts.append((chunk, float(m.group(1))))
        elif parts:                      # back-to-back tags: add to the previous gap
            parts[-1] = (parts[-1][0], parts[-1][1] + float(m.group(1)))
        pos = m.end()
    tail = text[pos:].strip()
    if tail:
        parts.append((tail, 0.0))
    return parts or [(text.strip(), 0.0)]


def pick_key_name(cfg):
    """A voice only exists on the account that created it. The wrong key 404s on
    a voice you can see in the dashboard, so this is explicit, never a fallback."""
    acct = cfg.get("voice_account", "shared")
    if acct not in ACCT_ENV:
        raise SystemExit(f"ERROR settings.json voice_account={acct!r}, expected one of {sorted(ACCT_ENV)}")
    return ACCT_ENV[acct]


def voice_settings(cfg):
    """v3 takes stability only. It accepts `speed` and silently ignores it
    (measured 2026-07-27: speed 1.10 moved a 7.12s render to 7.20s), which is
    why speed is applied with ffmpeg atempo after the render instead."""
    if cfg["model"] == "eleven_v3":
        return {"stability": cfg["stability"], "use_speaker_boost": True}
    if cfg["model"] == "eleven_v4":
        # v4 dropped the Style and Speed controls (docs, 2026-09-28): stability + similarity only.
        return {"stability": cfg["stability"], "similarity_boost": cfg["similarity"],
                "use_speaker_boost": True}
    return {"stability": cfg["stability"], "similarity_boost": cfg["similarity"],
            "style": cfg.get("style", 0.0), "use_speaker_boost": True,
            "speed": cfg.get("speed", 1.0)}


def _selftest():
    assert split_breaks('a <break time="0.8s" /> b') == [("a", 0.8), ("b", 0.0)]
    assert split_breaks("no tags here") == [("no tags here", 0.0)]
    assert split_breaks('a <break time="0.5s" /><break time="0.3s" /> b') == [("a", 0.8), ("b", 0.0)]
    assert sum(1 for _ in split_breaks('x <break time="1s" /> y <break time="2s" /> z')) == 3
    assert pick_key_name({"voice_account": "shared"}) == "ELEVENLABS_API_KEY"
    assert pick_key_name({}) == "ELEVENLABS_API_KEY"
    assert pick_key_name({"voice_account": "secondary"}) == "ELEVENLABS_API_KEY_2"
    assert voice_settings({"model": "eleven_v3", "stability": 0.0}) == {
        "stability": 0.0, "use_speaker_boost": True}
    assert voice_settings({"model": "eleven_v4", "stability": .5, "similarity": .85}) == {
        "stability": .5, "similarity_boost": .85, "use_speaker_boost": True}
    v2 = voice_settings({"model": "eleven_turbo_v2", "stability": .35,
                         "similarity": .85, "style": .4, "speed": .9})
    assert v2["speed"] == .9 and v2["similarity_boost"] == .85 and "style" in v2
    try:
        pick_key_name({"voice_account": "nope"})
        raise AssertionError("bad voice_account should have exited")
    except SystemExit:
        pass
    print("selftest OK")


if "--selftest" in sys.argv:
    _selftest(); sys.exit(0)

ctx = ssl.create_default_context()
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1])
cfg = json.load(open(os.path.join(SYS, "config", "settings.json")))
key_name = pick_key_name(cfg)
EL = os.environ.get(key_name)
if not EL:
    raise SystemExit(f"ERROR {key_name} not set (voice_account={cfg.get('voice_account', 'shared')})")
text = open(os.path.join(PROJ, "script.txt"), encoding="utf-8").read().strip()
out = os.path.join(PROJ, "vo.mp3")
url = f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voice_id']}?output_format=mp3_44100_192"


def tts(chunk):
    body = {"text": chunk, "model_id": cfg["model"], "voice_settings": voice_settings(cfg)}
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
            headers={"xi-api-key": EL, "Content-Type": "application/json",
                     "Accept": "audio/mpeg"}, method="POST")
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=300) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        print("ERROR", e.code, e.read().decode()[:500]); sys.exit(1)


# v3 and v4 both ignore SSML <break>, so both get the splice-in-silence path.
segments = split_breaks(text) if cfg["model"] in ("eleven_v3", "eleven_v4") else [(text, 0.0)]
if len(segments) == 1:
    open(out, "wb").write(tts(segments[0][0]))
else:
    tmp = tempfile.mkdtemp(prefix="vo_seg_")
    listfile = os.path.join(tmp, "concat.txt")
    with open(listfile, "w", encoding="utf-8") as lf:
        for i, (chunk, gap) in enumerate(segments):
            seg = os.path.join(tmp, f"{i:03d}.mp3")
            open(seg, "wb").write(tts(chunk))
            lf.write(f"file '{seg}'\n")
            if gap > 0:
                sil = os.path.join(tmp, f"{i:03d}_sil.mp3")
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-t", str(gap),
                                "-i", "anullsrc=r=44100:cl=mono", "-b:a", "192k", sil], check=True)
                lf.write(f"file '{sil}'\n")
    # Re-encode rather than -c copy. Stream-copying separately encoded mp3s carries each
    # segment's encoder delay into the join and ffmpeg reports non-monotonic DTS, which
    # lands as a click on every splice. One clean 192k pass costs nothing on a voice track.
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", listfile, "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "44100", out],
                   check=True)
    print(f"   spliced {len(segments)} segments, "
          f"{sum(g for _, g in segments):.1f}s of scripted silence restored")

# ponytail: atempo is valid 0.5-2.0 in one pass. Chain filters if a config ever needs more.
tempo = float(cfg.get("post_atempo", 1.0))
if tempo != 1.0:
    raw = out + ".raw"
    os.replace(out, raw)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-filter:a",
                    f"atempo={tempo}", "-b:a", "192k", out], check=True)
    os.remove(raw)

d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=nw=1:nk=1", out], capture_output=True, text=True)
print(f"OK {out}  voice={cfg['voice_name']}  model={cfg['model']}  atempo={tempo}  dur={d.stdout.strip()}s")
