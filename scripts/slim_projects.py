#!/usr/bin/env python3
"""Slim old project folders to keep the engine lean — SAFELY.

Each `projects/<slug>/` run accumulates heavy, fully-regenerable intermediates
(the HeyGen avatar render, ElevenLabs VO, music, b-roll renders, SFX, caption
files, render scratch). This drops ONLY those, and ALWAYS keeps:
  - final.mp4            (the deliverable; not byte-reproducible)
  - every authored source: script.txt, spec.json, brand.json, broll-notes.md,
    words.json, broll/*.html, remotion/scene*.json, assets/*

It NEVER deletes a whole project folder and NEVER touches a source file, so it
can't destroy authored work. Dry-run by default; pass --apply to act.

Usage:
  python scripts/slim_projects.py                 # dry-run: show what would free
  python scripts/slim_projects.py --apply         # slim every project
  python scripts/slim_projects.py --apply --keep ai-news-0622   # skip slug(s)
"""
import argparse, fnmatch, shutil, sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
PROJECTS = ENGINE / "projects"

# Heavy, regenerable intermediates that are safe to drop. final.mp4 and any
# source/text/json (except the render-scratch globs below) are always kept.
DROP_FILES = ["talking_head.mp4", "vo.mp3", "music.mp3", "overlay.mov", "captions.ass"]
DROP_GLOBS = ["broll/*.mp4", "broll/gsap.min.js", "remotion/_props_*.json"]
DROP_DIRS = ["sfx", "_assets", "remotion/public_overlay"]
DROP_DIR_GLOBS = ["remotion/public_*"]


def targets(proj: Path):
    for name in DROP_FILES:
        p = proj / name
        if p.is_file():
            yield p
    for g in DROP_GLOBS:
        for p in proj.glob(g):
            if p.is_file():
                yield p
    for name in DROP_DIRS:
        p = proj / name
        if p.is_dir():
            yield p
    for g in DROP_DIR_GLOBS:
        for p in proj.glob(g):
            if p.is_dir():
                yield p


def size_mb(p: Path) -> float:
    if p.is_file():
        return p.stat().st_size / 1e6
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / 1e6


def main():
    ap = argparse.ArgumentParser(description="Safely slim old project folders.")
    ap.add_argument("--apply", action="store_true", help="actually delete (default: dry-run)")
    ap.add_argument("--keep", nargs="*", default=[], help="project slug(s) to skip entirely")
    args = ap.parse_args()

    if not PROJECTS.is_dir():
        print(f"no projects/ dir at {PROJECTS}"); sys.exit(1)

    total = 0.0
    for proj in sorted(p for p in PROJECTS.iterdir() if p.is_dir()):
        if proj.name in args.keep:
            continue
        if not (proj / "final.mp4").is_file():
            # source-only project (e.g. an unrendered episode) — never strip it
            continue
        items = list(targets(proj))
        if not items:
            continue
        freed = sum(size_mb(p) for p in items)
        total += freed
        print(f"{proj.name}: {'drop' if args.apply else 'would free'} {freed:.0f} MB ({len(items)} items)")
        if args.apply:
            for p in items:
                shutil.rmtree(p) if p.is_dir() else p.unlink()

    verb = "Freed" if args.apply else "Would free"
    print(f"\n{verb} {total:.0f} MB total." + ("" if args.apply else "  Re-run with --apply to act."))


if __name__ == "__main__":
    main()
