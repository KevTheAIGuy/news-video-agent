"""Scaffold a new short at projects/<slug>/ from short-kit/template (scenes, styles, fonts, plan, design doc).
  --script FILE   use this narration instead of the example script.txt
  --example NAME  start from a worked example in examples/ instead of the template (code and plan only; no media)
Then: scripts/gen_vo.py -> scripts/transcribe.py -> short-kit/narration.py -> short-kit/presenter.py --plan ...
(the full order is in short-kit/README.md).
Usage: python short-kit/new_short.py <slug> [--script FILE] [--example NAME]"""
import argparse, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument("slug"); ap.add_argument("--script"); ap.add_argument("--example")
a = ap.parse_args()
if not a.slug.replace("-", "").replace("_", "").isalnum():
    sys.exit("use a short kebab-case slug, e.g. new-model-launch")
dst = os.path.join(ROOT, "projects", a.slug)
if os.path.exists(dst):
    sys.exit(f"{dst} already exists; pick another slug (nothing was changed)")
src = os.path.join(ROOT, "examples", a.example) if a.example else os.path.join(ROOT, "short-kit", "template")
if not os.path.isdir(src):
    sys.exit(f"no such example: {src}")
tmpl = os.path.join(ROOT, "short-kit", "template")
shutil.copytree(tmpl, dst)
if a.example:                                   # the example's own scenes, plan and script over the template's
    for f in os.listdir(src):
        p = os.path.join(src, f)
        if os.path.isfile(p):
            shutil.copy2(p, os.path.join(dst, f))
shutil.copy2(os.path.join(ROOT, "lib", "gsap.min.js"), os.path.join(dst, "gsap.min.js"))
for d in ("media", "renders", "evidence", "qa", "sfx"):
    os.makedirs(os.path.join(dst, d), exist_ok=True)
if a.script:
    shutil.copy2(a.script, os.path.join(dst, "script.txt"))
print(f"OK {dst}")
print("next: edit script.txt, then")
print(f"  python scripts/gen_vo.py {a.slug} && python scripts/transcribe.py {a.slug} && python short-kit/narration.py {a.slug}")
print(f"  python scripts/gen_sfx.py {a.slug} impact click success swipe air")
print(f"  python scripts/gen_music.py {a.slug}    (uses music_prompt.txt; or drop your own music-bed.m4a in the folder)")
print(f"  python short-kit/presenter.py {a.slug} --plan   -> HeyGen MCP create -> --fetch <video_id>")
print(f"  python short-kit/matte.py {a.slug} && python short-kit/build.py {a.slug}")
