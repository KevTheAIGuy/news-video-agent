"""Build a short from its plan: scene cuts, word anchors, captions (data.js), the sound mix (media/mix.wav),
timeline.json, captions.srt and index.html. No provider call; everything comes from local files.

Inputs, all inside projects/<slug>/:
  plan.json        scene cuts, word anchors, SFX cues, music level (see short-kit/README.md)
  script.txt       the narration text (the build checks the transcript still matches it)
  words.json       word timings from scripts/transcribe.py, run on vo.mp3
  narration.wav    vo.mp3 + a quiet tail (short-kit/narration.py); the presenter was rendered to it
  renders/presenter.mp4   the HeyGen take (short-kit/presenter.py)
  media/kev.json   written by short-kit/matte.py (frame count of the cutout)
  media/*.png      evidence stills (optional); media/media.json may list their sizes
  sfx/<name>.mp3   every SFX named in plan.json
  music file       plan.json "music.file" (default music-bed.m4a, falls back to music.mp3)

Usage: python short-kit/build.py <slug|project-dir> [--no-audio]"""
import json, os, re, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    raise SystemExit(__doc__)
HERE = args[0] if os.path.isdir(args[0]) else os.path.join(ROOT, "projects", args[0])
HERE = os.path.abspath(HERE)
PLAN = json.load(open(os.path.join(HERE, "plan.json"), encoding="utf-8"))
FPS, SR = int(PLAN.get("fps", 30)), 48000
KEV = json.load(open(os.path.join(HERE, "media", "kev.json")))
q = lambda t: round(round(t * FPS) / FPS - 1e-4, 6) if t > 0 else 0.0     # a hair before the frame, so the switch lands ON frame n
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())

WORDS = json.load(open(os.path.join(HERE, "words.json"), encoding="utf-8"))["words"]
TOK = [norm(x["text"]) for x in WORDS]
_s = open(os.path.join(HERE, "script.txt"), encoding="utf-8").read().lower()
for k, v in PLAN.get("number_words", []):          # how the script spells a number vs how the transcript writes it
    _s = _s.replace(k, v)
SCRIPT = norm(_s)
SPOKEN = "".join(TOK)
if SPOKEN != SCRIPT:
    i = next((n for n, (a, b) in enumerate(zip(SPOKEN, SCRIPT)) if a != b), min(len(SPOKEN), len(SCRIPT)))
    raise SystemExit(f"the narration no longer matches script.txt near ...{SPOKEN[max(0, i - 30):i + 30]}... vs ...{SCRIPT[max(0, i - 30):i + 30]}...\n"
                     "add the spelling to plan.json number_words, or regenerate words.json")
TAKE = KEV["frames"] / KEV["fps"]
DUR = round(min(WORDS[-1]["end"] + float(PLAN.get("tail", .78)), TAKE - .06) * FPS) / FPS
assert DUR <= TAKE - .04, "the presenter take is shorter than the video"


def _find(phrase):
    p = [norm(w) for w in phrase.split()]
    return [i for i in range(len(TOK) - len(p) + 1) if TOK[i: i + len(p)] == p]


def at(phrase, k=0, end=False):
    """Time of the k-th word of a phrase that occurs exactly once in the narration."""
    hits = _find(phrase)
    if len(hits) != 1:
        raise SystemExit(f"anchor phrase must occur once, found {len(hits)}: {phrase!r}")
    w = WORDS[hits[0] + k]
    return round(w["end" if end else "start"], 3)


def cut_before(phrase):
    """A scene cut in the middle of the silence before a phrase."""
    hits = _find(phrase)
    if len(hits) != 1:
        raise SystemExit(f"cut phrase must occur once, found {len(hits)}: {phrase!r}")
    i = hits[0]
    return q((WORDS[i - 1]["end"] + WORDS[i]["start"]) / 2)


cut = {k: (0.0 if v is None else cut_before(v)) for k, v in PLAN["cuts"].items()}
order = list(cut)
assert cut[order[0]] == 0.0, "the first scene starts at 0 (give it null in plan.json cuts)"
assert all(cut[a] < cut[b] for a, b in zip(order, order[1:])), "scene cuts must be in narration order"
scenes = [{"id": k, "start": cut[k], "end": cut[order[i + 1]] if i + 1 < len(order) else DUR} for i, k in enumerate(order)]
SC = {s["id"]: s for s in scenes}
for s in scenes[1:]:                                   # every cut sits in a silence: no word may straddle it
    for w in WORDS:
        assert not (w["start"] - .02 < s["start"] < w["end"] - .02), f'cut {s["id"]} at {s["start"]} lands inside "{w["text"]}"'

A = {}
for key, spec in PLAN["anchors"].items():
    if isinstance(spec, str):
        A[key] = at(spec)
    else:
        A[key] = at(spec[0], spec[1] if len(spec) > 1 else 0, len(spec) > 2 and spec[2] in (True, "end"))
A["end"] = round(WORDS[-1]["end"], 3)


def when(spec):
    """An SFX time: a number, an anchor key, a scene id ("scene:<id>"), optionally +/- an offset ("hk_gone+0.1")."""
    if isinstance(spec, (int, float)):
        return float(spec)
    m = re.fullmatch(r"\s*([A-Za-z0-9_:]+)\s*(?:([+-])\s*([0-9.]+))?\s*", spec)
    if not m:
        raise SystemExit(f"bad SFX time {spec!r}")
    name, sign, off = m.groups()
    base = SC[name[6:]]["start"] if name.startswith("scene:") else A[name]
    return base + (float(off) * (1 if sign == "+" else -1) if sign else 0.0)


# ---- captions: short groups, broken at punctuation
cw = [{"w": x["text"], "t0": round(x["start"], 3), "t1": round(x["end"], 3)} for x in WORDS]


def groups(ws):
    out, cur = [], []
    for i, x in enumerate(ws):
        gap = cur and x["t0"] - cur[-1]["t1"] > .45
        chars = sum(len(y["w"]) for y in cur) + len(cur) + len(x["w"])
        closes = bool(re.search(r"[.?!,]$", x["w"])) or i == len(ws) - 1   # a word that ends its clause may ride along, so no orphans
        too_long = len(cur) >= (4 if closes else 3) or chars > (22 if closes else 17)
        if cur and (gap or too_long):
            out.append(cur); cur = []
        cur.append(x)
        if re.search(r"[.?!,]$", x["w"]):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


caps = groups(cw)
cap_out = []
for i, g in enumerate(caps):
    t0 = max(0, g[0]["t0"] - .04)
    t1 = g[-1]["t1"] + .30
    if i + 1 < len(caps):
        t1 = min(t1, caps[i + 1][0]["t0"] - .04)
    for s in scenes[1:]:                                # a caption never rides across a scene cut
        if g[-1]["t1"] <= s["start"] < t1:
            t1 = s["start"]
    cap_out.append({"t0": round(t0, 3), "t1": round(min(t1, DUR), 3),
                    "words": [{"w": re.sub(r"[.,]$", "", x["w"]).upper(), "t0": x["t0"], "t1": x["t1"]} for x in g]})

# ---- sound (also measures the presenter's lip-sync lag, which sets the cutout's media offset)
mixj = os.path.join(HERE, "media", "mix.json")
lag = json.load(open(mixj))["presenter_lag_ms"] if os.path.exists(mixj) else 0


def dec(path, ss=None, t=None, ch=1):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + (["-t", str(t)] if t is not None else []) + \
          ["-i", path, "-vn", "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"]
    a = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype="<f4")
    return a.reshape(-1, ch) if ch > 1 else a


sw = PLAN.get("scene_swipe", {"name": "swipe", "gain": .30, "lead": .06})
swipes = [(SC[k]["start"] - sw["lead"], sw["name"], sw["gain"]) for k in order[1:]] if sw else []
ev = swipes + [(when(t), n, g) for t, n, g in PLAN.get("sfx", [])]
LUFS = float(PLAN.get("lufs", -16.0))
if "--no-audio" not in sys.argv:
    def speech_rms(a):
        fr = a[: len(a) // 480 * 480].reshape(-1, 480); r = np.sqrt((fr ** 2).mean(1))
        return float(np.sqrt((r[r > r.max() * .1] ** 2).mean()))

    N = int(DUR * SR)
    voice = np.zeros(N, np.float32)
    nar = dec(os.path.join(HERE, "narration.wav"))[:N]
    voice[: len(nar)] += nar
    ref = speech_rms(nar)

    def lag_ms(want, got):                                     # 1 kHz envelopes are enough for a lag in ms
        a, b = want[::48], got[::48]; n = min(len(a), len(b)) - 160
        return max(range(-80, 81), key=lambda L: float(np.dot(np.abs(a[80: 80 + n]), np.abs(b[80 + L: 80 + L + n]))))

    take = dec(os.path.join(HERE, "renders", "presenter.mp4"), t=30)
    lag = lag_ms(nar[: SR * 20], take[: SR * 20])
    print("presenter audio lag vs narration:", lag, "ms")
    mus = PLAN.get("music", {})
    mfile = os.path.join(HERE, mus.get("file", "music-bed.m4a"))
    if not os.path.exists(mfile) and os.path.exists(os.path.join(HERE, "music.mp3")):
        mfile = os.path.join(HERE, "music.mp3")
    mix = np.zeros((N, 2), np.float32)
    if os.path.exists(mfile) and mus.get("level_db", -19) is not None:
        bed = dec(mfile, ch=2)
        xf = int(1.5 * SR)
        loop = bed.copy(); ramp = np.linspace(0, 1, xf)[:, None]
        loop[:xf] = bed[:xf] * ramp + bed[-xf:] * (1 - ramp); loop = loop[: len(bed) - xf]
        music = np.concatenate([bed[: len(bed) - xf]] + [loop] * (2 + N // len(loop)))[:N].copy()
        music *= (ref * 10 ** (float(mus.get("level_db", -19)) / 20)) / float(np.sqrt((music ** 2).mean()))   # bed sits this many dB under the speech
        fo = int(1.2 * SR); music[-fo:] *= np.linspace(1, 0, fo)[:, None]; fi = int(.2 * SR); music[:fi] *= np.linspace(0, 1, fi)[:, None]
        mix += music
    else:
        print("no music bed found; mixing voice and SFX only")
    mix += voice[:, None]
    sfx = {n: dec(os.path.join(HERE, "sfx", n + ".mp3")) for n in sorted({n for _, n, _ in ev})}
    for t, n, g in ev:
        i0 = max(0, int(t * SR)); x = sfx[n] * (g * ref / max(1e-6, float(np.abs(sfx[n]).max())) * 3.2)
        if i0 < N:
            mix[i0: i0 + len(x)] += x[: N - i0, None]
    pre = os.path.join(HERE, "media", "premix.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", pre],
                   input=mix.astype("<f4").tobytes(), check=True)
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", pre, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"): m.rindex("}") + 1])
    gain = LUFS - float(j["input_i"]) + 0.4               # one static gain to about -16 LUFS, then a peak limiter
    out_wav = os.path.join(HERE, "media", "mix.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", pre, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.72:attack=4:release=60:level=disabled",
                    "-ar", str(SR), "-c:a", "pcm_s16le", out_wav], check=True)
    os.remove(pre)
    m2 = subprocess.run(["ffmpeg", "-hide_banner", "-i", out_wav, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    j2 = json.loads(m2[m2.rindex("{"): m2.rindex("}") + 1])
    json.dump({"premix_lufs": j["input_i"], "premix_tp": j["input_tp"], "gain_db": round(gain, 2), "mix_lufs": j2["input_i"], "mix_tp": j2["input_tp"],
               "presenter_lag_ms": lag, "sfx_events": len(ev)}, open(mixj, "w"), indent=1)
    print("mix:", j2["input_i"], "LUFS, TP", j2["input_tp"])

# ---- media: one presenter take for the whole video
vids = [{"id": "k1", "src": "media/kev.webm", "start": 0.0, "dur": round(DUR, 6), "mstart": round(max(0, lag / 1000), 6), "track": 7}]
assert vids[0]["mstart"] + vids[0]["dur"] <= TAKE - .02, "the take is shorter than the video"

# longest stretch with no motion onset (scene cuts + every anchor)
on = sorted(set([s["start"] for s in scenes] + [v for v in A.values() if isinstance(v, (int, float))] + [DUR]))
gaps = sorted(((b - a, a) for a, b in zip(on, on[1:])), reverse=True)
MAXGAP = float(PLAN.get("max_motion_gap", 4.0))
assert gaps[0][0] <= MAXGAP, f"motion gap of {gaps[0][0]:.2f} s at {gaps[0][1]:.2f}: add an anchor (a reveal) inside it"

mj = os.path.join(HERE, "media", "media.json")
if os.path.exists(mj):
    stills = json.load(open(mj, encoding="utf-8")).get("stills", {})
    dims = {k: [v["w"], v["h"]] for k, v in stills.items()}
else:
    from PIL import Image
    dims = {}
    for f in sorted(os.listdir(os.path.join(HERE, "media"))):
        if f.lower().endswith(".png"):
            with Image.open(os.path.join(HERE, "media", f)) as im:
                dims[f[:-4]] = list(im.size)
data = {"dur": DUR, "fps": FPS, "scenes": scenes, "A": A, "caps": cap_out, "dims": dims}
open(os.path.join(HERE, "data.js"), "w", encoding="utf-8").write("window.REEL=" + json.dumps(data) + ";\n")
json.dump({"scenes": scenes, "anchors": A, "videos": vids, "longest_motion_gap": round(gaps[0][0], 3)}, open(os.path.join(HERE, "timeline.json"), "w"), indent=1)


def ts(t):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)) % 1000:03d}"


open(os.path.join(HERE, "captions.srt"), "w", encoding="utf-8").write(
    "\n".join(f"{i}\n{ts(g['t0'])} --> {ts(g['t1'])}\n{' '.join(w['w'] for w in g['words'])}\n" for i, g in enumerate(cap_out, 1)))

tags = "".join(
    f'<video id="{v["id"]}" class="clip" src="{v["src"]}" data-start="{v["start"]:.6f}" data-duration="{v["dur"]:.6f}" '
    f'data-track-index="{v["track"]}" data-media-start="{v["mstart"]:.6f}" data-volume="0" muted playsinline preload="metadata"></video>' for v in vids)
title = PLAN.get("title", "Short")
html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<link rel="stylesheet" href="short.css"></head><body>
<main id="stage" data-composition-id="reel" data-width="1080" data-height="1920" data-duration="{DUR:.6f}" data-fps="{FPS}" style="width:1080px;height:1920px">
<div id="wall" data-layout-allow-overflow></div><div id="wall-light" data-layout-allow-overflow></div>
<div id="media-bin">{tags}</div>
<audio id="sound" class="clip" src="media/mix.wav" data-start="0" data-duration="{DUR:.6f}" data-media-start="0.000000" data-track-index="0"></audio>
<div id="kwin" data-layout-allow-overflow><div id="kpos"><div id="kanim"></div></div></div>
<div id="caps" data-layout-allow-overflow></div>
</main><script src="gsap.min.js"></script><script src="data.js"></script><script src="short.js"></script>
<script>window.__timelines=window.__timelines||{{}};window.__timelines["reel"]=window.__reelTimeline;</script></body></html>
"""
open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(html)
print("scenes:", [(s["id"], s["start"], round(s["end"], 3)) for s in scenes])
print("captions:", len(cap_out), "| duration", DUR, "s =", round(DUR * FPS), "frames | longest motion gap", round(gaps[0][0], 2), "s at", round(gaps[0][1], 2))
print("caption groups:", " | ".join(" ".join(w["w"] for w in g["words"]) for g in cap_out))
