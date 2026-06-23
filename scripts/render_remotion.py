#!/usr/bin/env python
"""Render Remotion templates to b-roll cutaway mp4s or a transparent avatar-overlay.

Single:   python scripts/render_remotion.py <slug> <scene> --dur N --template cursor-demo
            -> projects/<slug>/broll/<scene>.mp4   (opaque, 1080x1920@30, exact length)
Overlay:  python scripts/render_remotion.py <slug> overlay --transparent [--dur N]
            -> projects/<slug>/overlay.mov         (alpha; --dur defaults to talking_head length)
Batch:    python scripts/render_remotion.py <slug> --all
            -> renders EVERY spec.json broll tagged "engine":"remotion" in one shot,
               bundling the Remotion project ONCE (much faster than re-bundling per scene).

Reads brand from projects/<slug>/brand.json (via brandlib) and per-scene content from
projects/<slug>/remotion/<scene>.json. On Windows-on-ARM (no Remotion arm64 build) it
renders via a portable x64 Node + the engine-local remotion project; elsewhere via npx.

After rendering, leftover HEADLESS Chrome spawned by Remotion is killed (never the user's
interactive browser, which is not headless) so the later ffmpeg compose is never starved.
"""
import os, sys, json, platform, shutil, subprocess, argparse
from brandlib import load_brand

SYS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REMOTION = os.path.join(SYS, "remotion")
FPS = 30

TEMPLATE_TO_COMP = {
    "cursor-demo": "cursor-demo", "reviews": "reviews", "data-viz": "data-viz",
    "avatar-overlay": "avatar-overlay", "kinetic-title": "kinetic-title",
    "big-stat": "big-stat", "quote": "quote",
    "social-feed": "social-feed", "task-overload": "task-overload",
    "content-calendar": "content-calendar", "lead-inbox": "lead-inbox",
}


def proj(p):
    return p if os.path.isabs(p) else os.path.join(SYS, "projects", p)


def ffprobe_dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def node_base():
    """Return the argv prefix that runs the Remotion CLI for this platform."""
    is_win_arm = sys.platform == "win32" and platform.machine().lower() in ("arm64", "aarch64")
    if is_win_arm:
        node = os.environ.get("REMOTION_NODE_X64", r"C:\node-x64\node.exe")
        cli = os.path.join(REMOTION, "node_modules", "@remotion", "cli", "remotion-cli.js")
        if not os.path.exists(node):
            sys.exit(f"x64 Node not found at {node} (set REMOTION_NODE_X64). Required to render Remotion on Windows-ARM.")
        if not os.path.exists(cli):
            sys.exit(f"Remotion CLI not found at {cli}. Run npm install in {REMOTION} first.")
        return [node, cli]
    return ["npx", "remotion"]


def cleanup_render_chrome():
    """Kill leftover HEADLESS Chrome from Remotion renders so the ffmpeg compose isn't
    starved. Targets only chrome-headless-shell and chrome.exe launched with --headless;
    the user's interactive browser is never --headless, so it is left untouched."""
    if sys.platform != "win32":
        return
    ps = (
        "Get-CimInstance Win32_Process -Filter "
        "\"Name='chrome.exe' or Name='chrome-headless-shell.exe'\" | "
        "Where-Object { $_.Name -eq 'chrome-headless-shell.exe' -or "
        "($_.CommandLine -match '--headless') } | "
        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                       capture_output=True, timeout=40)
    except Exception:
        pass


def stage_public(PROJ, scene):
    """Per-scene public dir holding the project's assets for staticFile() (single-render
    path, which bundles from the entry point)."""
    rdir = os.path.join(PROJ, "remotion"); os.makedirs(rdir, exist_ok=True)
    public_dir = os.path.join(rdir, f"public_{scene}")
    shutil.rmtree(public_dir, ignore_errors=True)
    os.makedirs(public_dir, exist_ok=True)
    assets = os.path.join(PROJ, "assets")
    if os.path.isdir(assets):
        for f in os.listdir(assets):
            src = os.path.join(assets, f)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(public_dir, f))
    return public_dir


def write_props(PROJ, scene, frames):
    """Build + persist the {brand, content, durationInFrames, fps} props for a scene."""
    b = load_brand(PROJ, SYS)
    brand = {"name": b.get("name"), "colors": b["colors"],
             "font": b.get("font") or "Arial", "cta": b.get("cta", {})}
    rdir = os.path.join(PROJ, "remotion"); os.makedirs(rdir, exist_ok=True)
    content_path = os.path.join(rdir, f"{scene}.json")
    content = json.load(open(content_path, encoding="utf-8")) if os.path.exists(content_path) else {}
    # The avatar overlay's segments live in spec.json (single source of truth shared with
    # check_overlay + make_final); fall back to them if no remotion/overlay.json was written.
    if scene == "overlay" and not content.get("segments"):
        sp = os.path.join(PROJ, "spec.json")
        if os.path.exists(sp):
            ov = (json.load(open(sp, encoding="utf-8")).get("overlay") or {})
            if ov.get("segments"):
                content = {"segments": ov["segments"]}
    props = {"brand": brand, "content": content, "durationInFrames": frames, "fps": FPS}
    props_path = os.path.join(rdir, f"_props_{scene}.json")
    json.dump(props, open(props_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return props_path


def out_path(PROJ, scene, transparent, fmt):
    if transparent:
        ext = "mov" if fmt == "mov" else "webm"
        return os.path.join(PROJ, f"overlay.{ext}" if scene == "overlay" else f"{scene}.{ext}")
    os.makedirs(os.path.join(PROJ, "broll"), exist_ok=True)
    return os.path.join(PROJ, "broll", f"{scene}.mp4")


def render_scene(PROJ, scene, template, dur, transparent=False, fmt="mov", serve_url=None):
    """Render one scene. If serve_url (a pre-built bundle dir) is given, Remotion serves it
    instead of re-bundling — the key speedup for batch renders."""
    comp = TEMPLATE_TO_COMP[template]
    frames = max(1, round(dur * FPS))
    props_path = write_props(PROJ, scene, frames)
    out = out_path(PROJ, scene, transparent, fmt)

    entry = serve_url if serve_url else "src/index.ts"
    cmd = node_base() + ["render", entry, comp, out,
                         f"--props={props_path}", f"--frames=0-{frames - 1}", "--log=error"]
    if not serve_url:
        # bundling from the entry point: stage + point at this scene's public dir
        cmd.append(f"--public-dir={stage_public(PROJ, scene)}")
    if transparent:
        if fmt == "mov":
            cmd += ["--codec=prores", "--prores-profile=4444", "--pixel-format=yuva444p10le", "--image-format=png"]
        else:
            cmd += ["--codec=vp8", "--pixel-format=yuva420p", "--image-format=png"]

    print(f"render {comp} -> {os.path.basename(out)}  ({dur:.2f}s / {frames}f)")
    r = subprocess.run(cmd, cwd=REMOTION)
    if r.returncode != 0:
        return None
    return out


def verify(out):
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                           "-show_entries", "stream=width,height,r_frame_rate,pix_fmt",
                           "-show_entries", "format=duration", "-of", "default=nw=1", out],
                          capture_output=True, text=True)
    print("OK", out)
    print(info.stdout.strip())


def bundle_once():
    """Bundle the Remotion project once to a reusable serve dir; returns its path. This
    Remotion CLI writes the bundle to <remotion>/build, so we use that default."""
    bundle_dir = os.path.join(REMOTION, "build")
    shutil.rmtree(bundle_dir, ignore_errors=True)
    print("bundling Remotion project once ...")
    r = subprocess.run(node_base() + ["bundle", "src/index.ts"], cwd=REMOTION)
    if r.returncode != 0 or not os.path.isdir(bundle_dir):
        sys.exit("remotion bundle failed")
    return bundle_dir


def run_all(PROJ):
    """Batch-render every spec.json broll tagged engine=remotion against ONE warm bundle."""
    spec = json.load(open(os.path.join(PROJ, "spec.json"), encoding="utf-8"))
    jobs = []
    for b in spec.get("brolls", []):
        if b.get("engine") == "remotion":
            scene = os.path.splitext(b["file"])[0]
            tmpl = b.get("template")
            if tmpl not in TEMPLATE_TO_COMP:
                sys.exit(f"broll {b['file']} has unknown template {tmpl!r}")
            jobs.append((scene, tmpl, float(b["dur"])))
    if not jobs:
        sys.exit("no spec.json brolls tagged \"engine\":\"remotion\"")

    # assets shared across all scenes baked into the bundle's public dir
    serve = bundle_once()
    print(f"rendering {len(jobs)} scene(s) against the warm bundle ...")
    ok = []
    for scene, tmpl, dur in jobs:
        out = render_scene(PROJ, scene, tmpl, dur, serve_url=serve)
        if out:
            verify(out); ok.append(scene)
        else:
            print(f"FAILED: {scene}")
    cleanup_render_chrome()
    print(f"DONE batch: {len(ok)}/{len(jobs)} ok -> {', '.join(ok)}")
    if len(ok) != len(jobs):
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("scene", nargs="?", default=None)
    ap.add_argument("--all", action="store_true", help="render all remotion brolls from spec.json (bundle once)")
    ap.add_argument("--dur", type=float, default=None)
    ap.add_argument("--template", default=None)
    ap.add_argument("--transparent", action="store_true")
    ap.add_argument("--format", choices=["mov", "webm"], default="mov")
    a = ap.parse_args()
    PROJ = proj(a.slug)

    if a.all:
        run_all(PROJ)
        return

    if not a.scene:
        sys.exit("scene is required (or pass --all)")
    template = "avatar-overlay" if a.transparent else a.template
    if template not in TEMPLATE_TO_COMP:
        sys.exit(f"Unknown/missing --template (got {template!r}); one of {list(TEMPLATE_TO_COMP)}")

    # duration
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

    out = render_scene(PROJ, a.scene, template, dur, transparent=a.transparent, fmt=a.format)
    if not out:
        cleanup_render_chrome()
        sys.exit("remotion render failed")
    verify(out)
    cleanup_render_chrome()


if __name__ == "__main__":
    main()
