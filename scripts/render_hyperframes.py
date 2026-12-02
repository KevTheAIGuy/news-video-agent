#!/usr/bin/env python
"""Render HyperFrames templates to b-roll cutaway mp4s or a transparent avatar-overlay.

Single:   python scripts/render_hyperframes.py <slug> <scene> --dur N --template cursor-demo
            -> projects/<slug>/broll/<scene>.mp4   (opaque, 1080x1920@30, exact length)
Overlay:  python scripts/render_hyperframes.py <slug> overlay --transparent [--dur N]
            -> projects/<slug>/overlay.webm        (alpha; --dur defaults to talking_head length)
Batch:    python scripts/render_hyperframes.py <slug> --all
            -> renders EVERY spec.json broll that names a template.

Replaces the retired Remotion path. Templates are HyperFrames HTML compositions in
<engine>/hyperframes/templates/<id>.html; this wrapper stages one throwaway HyperFrames
project per scene at projects/<slug>/hf/<scene>/, injecting window.__DATA = {brand,
content, dur, fps} for the template to read synchronously at load.

Brand comes from projects/<slug>/brand.json (via brandlib); per-scene content from
projects/<slug>/scenes/<scene>.json (legacy projects/<slug>/remotion/<scene>.json is
still read if that is where the content lives).

Node is native arm64 here, so there is no x64-Node shim like Remotion needed.
"""
import os, sys, json, shutil, subprocess, argparse
from brandlib import load_brand
import ratios

SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES = os.path.join(SYS, "hyperframes", "templates")
GSAP = os.path.join(SYS, "lib", "gsap.min.js")
FPS = 30

TEMPLATE_IDS = [
    "cursor-demo", "reviews", "data-viz", "avatar-overlay", "kinetic-title",
    "big-stat", "quote", "social-feed", "task-overload", "content-calendar",
    "lead-inbox",
    # news / explainer beats
    "headline-source", "bullet-list", "versus", "timeline", "stat-compare",
    "term-define",
]

# A template that links a stylesheet, script, or font from outside its staging dir
# renders unstyled (default serif on white) and still exits 0, because verify() only
# checks duration. Fail loudly instead. Staging is a flat throwaway dir: there is no
# parent to reach and no network.
BAD_REFS = ('href="../', "href='../", 'src="../', "src='../",
            "cdn.", "//unpkg", "fonts.googleapis", "fonts.gstatic", "@import url(")

DATA_MARKER = "<!--__HF_DATA__-->"


def proj(p):
    return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)


def ffprobe_dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def scene_content(PROJ, scene):
    """Per-scene content JSON. scenes/ is canonical; remotion/ is read for old projects."""
    for d in ("scenes", "remotion"):
        p = os.path.join(PROJ, d, f"{scene}.json")
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    return {}


def overlay_segments(PROJ, content):
    """The avatar overlay's segments live in spec.json (single source of truth shared with
    check_overlay + make_final); fall back to them if no scenes/overlay.json was written."""
    if content.get("segments"):
        return content
    sp = os.path.join(PROJ, "spec.json")
    if os.path.exists(sp):
        ov = (json.load(open(sp, encoding="utf-8")).get("overlay") or {})
        if ov.get("segments"):
            return {"segments": ov["segments"]}
    return content


def stage(PROJ, scene, template, dur, transparent, R):
    """Write a throwaway single-composition HyperFrames project for this scene."""
    WIDTH, HEIGHT = ratios.wh(R)
    tpl_path = os.path.join(TEMPLATES, f"{template}.html")
    if not os.path.exists(tpl_path):
        sys.exit(f"no HyperFrames template at {tpl_path}")
    html = open(tpl_path, encoding="utf-8").read()
    if DATA_MARKER not in html:
        sys.exit(f"template {template} is missing the {DATA_MARKER} injection point")
    bad = [r for r in BAD_REFS if r in html]
    if bad:
        sys.exit(f"template {template} references files outside its staging dir ({', '.join(bad)}); "
                 "inline the CSS and use the staged gsap.min.js / hf.js instead")

    b = load_brand(PROJ, SYS)
    brand = {"name": b.get("name"), "colors": b["colors"],
             "font": b.get("font") or "Arial", "cta": b.get("cta", {})}
    content = scene_content(PROJ, scene)
    if template == "avatar-overlay":
        content = overlay_segments(PROJ, content)

    data = {"brand": brand, "content": content, "dur": round(dur, 3), "fps": FPS,
            "width": WIDTH, "height": HEIGHT, "transparent": bool(transparent),
            # The ratio block templates read as HF.R. One card, two anchor sets.
            "R": ratios.for_template(R)}
    inject = ("<script>window.__DATA = "
              + json.dumps(data, ensure_ascii=False) + ";</script>")
    html = (html.replace(DATA_MARKER, inject)
                .replace("__HF_DURATION__", f"{dur:.3f}")
                .replace("__HF_WIDTH__", str(WIDTH))
                .replace("__HF_HEIGHT__", str(HEIGHT)))

    d = os.path.join(PROJ, "hf", scene)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(html)
    if os.path.exists(GSAP):
        shutil.copy2(GSAP, os.path.join(d, "gsap.min.js"))
    shutil.copy2(os.path.join(SYS, "hyperframes", "lib", "hf.js"), os.path.join(d, "hf.js"))
    json.dump({"name": scene, "width": WIDTH, "height": HEIGHT, "fps": FPS},
              open(os.path.join(d, "meta.json"), "w", encoding="utf-8"), indent=2)
    json.dump({"paths": {"compositions": "compositions", "assets": "assets",
                         "renders": "renders"}},
              open(os.path.join(d, "hyperframes.json"), "w", encoding="utf-8"), indent=2)
    # scenes reference project images by basename
    assets = os.path.join(PROJ, "assets")
    if os.path.isdir(assets):
        for f in os.listdir(assets):
            src = os.path.join(assets, f)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(d, f))
    return d


def out_path(PROJ, scene, transparent):
    if transparent:
        # .mov (alpha) keeps the filename make_final.py / check_overlay.py / every
        # existing spec.json already expects from the retired Remotion path.
        return os.path.join(PROJ, "overlay.mov" if scene == "overlay" else f"{scene}.mov")
    os.makedirs(os.path.join(PROJ, "broll"), exist_ok=True)
    return os.path.join(PROJ, "broll", f"{scene}.mp4")


def render_scene(PROJ, scene, template, dur, R, transparent=False, quality="standard"):
    d = stage(PROJ, scene, template, dur, transparent, R)
    out = out_path(PROJ, scene, transparent)
    cmd = ["npx", "hyperframes", "render", "--output", out,
           "--fps", str(FPS), "--quality", quality]
    if transparent:
        cmd += ["--format", "mov"]
    print(f"render {template} -> {os.path.basename(out)}  ({dur:.2f}s)")
    r = subprocess.run(cmd, cwd=d, shell=(sys.platform == "win32"))
    if r.returncode != 0 or not os.path.exists(out):
        return None
    return out


def verify(out, dur, R=None):
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                           "-show_entries", "stream=width,height,r_frame_rate,pix_fmt",
                           "-show_entries", "format=duration", "-of", "default=nw=1", out],
                          capture_output=True, text=True)
    got = ffprobe_dur(out)
    drift = abs(got - dur) if got else None
    print("OK", out)
    print(info.stdout.strip())
    # A render that comes out the wrong size composites into the wrong frame and is
    # only obvious once it is stretched in the final cut, so say it here.
    if R is not None:
        got_wh = dict(
            line.split("=", 1) for line in info.stdout.split() if "=" in line
        )
        if (got_wh.get("width"), got_wh.get("height")) != (str(R["width"]), str(R["height"])):
            print(f"WARNING: expected {R['width']}x{R['height']} for ratio {R['name']}, "
                  f"got {got_wh.get('width')}x{got_wh.get('height')}")
    # a render that is not the length spec.json promised desyncs every downstream cut
    if drift is not None and drift > 0.15:
        print(f"WARNING: duration {got:.2f}s differs from requested {dur:.2f}s by {drift:.2f}s")
    return out


def jobs_from_spec(PROJ):
    """Every broll that names a template renders through HyperFrames. Legacy specs tagged
    "engine":"remotion" are accepted so old projects still re-render; "gsap" is the
    hand-authored capture_scene.py path and is skipped."""
    spec = json.load(open(os.path.join(PROJ, "spec.json"), encoding="utf-8"))
    jobs = []
    for b in spec.get("brolls", []):
        if b.get("engine") == "gsap":
            continue
        tmpl = b.get("template")
        if not tmpl:
            continue
        if tmpl not in TEMPLATE_IDS:
            sys.exit(f"broll {b['file']} has unknown template {tmpl!r}")
        jobs.append((os.path.splitext(b["file"])[0], tmpl, float(b["dur"])))
    return jobs


def run_all(PROJ, quality, R):
    jobs = jobs_from_spec(PROJ)
    if not jobs:
        sys.exit("no spec.json brolls name a template")
    print(f"rendering {len(jobs)} scene(s) at {R['name']} ({R['width']}x{R['height']}) ...")
    ok = []
    for scene, tmpl, dur in jobs:
        out = render_scene(PROJ, scene, tmpl, dur, R, quality=quality)
        if out:
            verify(out, dur, R); ok.append(scene)
        else:
            print(f"FAILED: {scene}")
    print(f"DONE batch: {len(ok)}/{len(jobs)} ok -> {', '.join(ok)}")
    if len(ok) != len(jobs):
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("scene", nargs="?", default=None)
    ap.add_argument("--all", action="store_true", help="render every templated broll in spec.json")
    ap.add_argument("--dur", type=float, default=None)
    ap.add_argument("--template", default=None)
    ap.add_argument("--transparent", action="store_true")
    ap.add_argument("--quality", choices=["draft", "standard", "high"], default="standard")
    ap.add_argument("--ratio", default=None,
                    help=f"{ratios.names()}; default comes from spec.json \"ratio\", else 9x16")
    a = ap.parse_args()
    PROJ = proj(a.slug)

    # The ratio is the project's unless overridden, so a spec written before ratios
    # existed still renders vertical.
    if a.ratio:
        R = ratios.get(a.ratio)
    else:
        sp = os.path.join(PROJ, "spec.json")
        R = ratios.from_spec(json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {})

    if a.all:
        run_all(PROJ, a.quality, R)
        return

    if not a.scene:
        sys.exit("scene is required (or pass --all)")
    # --transparent still defaults to avatar-overlay (every existing call relies on it),
    # but an explicit --template wins (any template can render with alpha).
    template = a.template or ("avatar-overlay" if a.transparent else None)
    if template not in TEMPLATE_IDS:
        sys.exit(f"Unknown/missing --template (got {template!r}); one of {TEMPLATE_IDS}")

    dur = a.dur
    if dur is None:
        if a.transparent:
            th = os.path.join(PROJ, "talking_head.mp4")
            dur = ffprobe_dur(th) if os.path.exists(th) else None
            if dur is None:
                wj = os.path.join(PROJ, "words.json")
                if os.path.exists(wj):
                    w = json.load(open(wj, encoding="utf-8")).get("words", [])
                    dur = (w[-1]["end"] + 0.4) if w else None
        if dur is None:
            sys.exit("--dur is required (could not infer duration)")

    out = render_scene(PROJ, a.scene, template, dur, R, transparent=a.transparent,
                       quality=a.quality)
    if not out:
        sys.exit("hyperframes render failed")
    verify(out, dur, R)


if __name__ == "__main__":
    main()
