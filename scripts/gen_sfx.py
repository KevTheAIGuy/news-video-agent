#!/usr/bin/env python
"""Optional audio step - generate a small LIBRARY of common SFX into <project>/sfx/.
The operator then places the ones that MAKE SENSE in spec.json's "sfx" list at exact
timestamps (derived from each b-roll scene's GSAP timeline + the VO), and make_final.py
mixes + times them. ALWAYS verify with `python scripts/check_sfx.py <project>` so every
effect hits on time.

Place SFX only on real moments: graphic movement in a cutaway (a mockup slamming in, a
counter alarm, a wipe/transition, a cursor click, a success/lead toast, a notification),
the CTA card appearing, and (if you added the optional zoom intro) the opening punch.
Usage: python gen_sfx.py <project> [name1 name2 ...]   (no names = whole library)"""
import os, sys, json, urllib.request, urllib.error, ssl
import _env; _env.load()  # auto-load repo-root .env if present
ctx = ssl.create_default_context()
EL = os.environ["ELEVENLABS_API_KEY"]
SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(p): return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)
PROJ = proj(sys.argv[1]); SFX_DIR = os.path.join(PROJ, "sfx"); os.makedirs(SFX_DIR, exist_ok=True)

# name -> (prompt, duration_seconds).  These prompts are tuned and reusable.
LIB = {
 "whoosh_impact": ("Fast cinematic whoosh swoosh that ends in a deep punchy low-frequency boom impact, tense and clean, no music", 1.4),
 "deep_boom":     ("A deep powerful cinematic boom impact: a single low sub-bass thud hit with a short punchy tail, like a trailer impact drop, weighty and abrupt, no music, no whoosh", 1.6),
 "alarm_boom":    ("Ominous tense alert hit: a low dramatic boom with a subtle digital error buzz, a warning sting, short", 1.5),
 "drain_whoosh":  ("A downward draining whoosh, like liquid water draining away down a pipe with the pitch falling, eerie, short", 1.6),
 "swipe":         ("Clean modern UI swipe transition whoosh, a quick smooth crisp swoosh, short", 0.9),
 "click":         ("A single crisp UI mouse click and soft button press, clean, very short", 0.6),
 "success":       ("A bright positive success chime, a pleasant uplifting notification ding that confirms success, short", 1.2),
 "notif":         ("A phone notification alert ding with a short subtle buzz vibration, modern message arrival sound, short", 1.2),
 "pop":           ("A soft modern UI pop for a small element or chip appearing on screen, clean, very short", 0.5),
 # the short kit's five (short-kit/template/plan.json): impact, air, click, success, swipe
 "impact":        ("A short punchy cinematic hit for a word slamming onto the screen: a tight low thump with a crisp transient, no music, no whoosh", 0.7),
 "air":           ("A quick soft airy whoosh as a graphic moves fast across the screen, light and clean, no impact", 0.6),
}
names = sys.argv[2:] or list(LIB.keys())
for name in names:
    if name not in LIB:
        print("skip unknown:", name); continue
    prompt, dur = LIB[name]
    body = {"text": prompt, "duration_seconds": dur, "prompt_influence": 0.45}
    req = urllib.request.Request("https://api.elevenlabs.io/v1/sound-generation", data=json.dumps(body).encode(),
            headers={"xi-api-key": EL, "Content-Type": "application/json", "Accept": "audio/mpeg"}, method="POST")
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=120) as r: data = r.read()
    except urllib.error.HTTPError as e:
        print("ERROR", name, e.code, e.read().decode()[:300]); sys.exit(1)
    open(os.path.join(SFX_DIR, name + ".mp3"), "wb").write(data); print("OK", name)
print("DONE ->", SFX_DIR, "| now place chosen SFX in spec.json[\"sfx\"] and run check_sfx.py")
