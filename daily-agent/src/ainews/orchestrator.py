"""End-to-end orchestrator. Stage-by-stage with Airtable as the control plane.

Morning routine: research (Stage 1) -> script (Stage 2) -> stop at `script_ready`.
The video itself is produced by Claude with this repo's engine, then handed back via
`attach_final_video()`. `ainews video` scaffolds the project for the route set in
config.yaml `video.route`:
  short-kit (default) -> the `shorts-video` skill: one HeyGen Avatar 6 take, cut out,
                         full-width over designed walls (short-kit/README.md)
  classic             -> the `social-media-video` skill: b-roll cutaways, PiP, CTA card

The legacy Stages 3-4 helpers (avatar.py / transcript.py / edit.py /
hyperframes_runner.py) remain for the `ainews stage <name>` debug command, but the
morning flow no longer calls them.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import traceback
from datetime import datetime, timezone
from pathlib import Path

from . import airtable_io, hyperframes_runner, runs
from .avatar import run_avatar
from .config import REPO_ROOT, get_settings, heygen_ids_configured
from .edit import build_spec, mux_audio, save_spec
from .log import get_logger, setup_logging
from .publisher import get_publisher
from .publisher.blotato import generate_captions
from .research import run_research
from .review import apply_script_patch, apply_spec_patch, make_patch, decide, now_iso
from .schemas import EditSpec, Script, Transcript
from .script import run_script
from .transcript import run_transcript


# ---------- video engine integration ----------

VIDEO_PROJECT_SLUG_PREFIX = "ainews"


def _engine_root() -> Path:
    """AINEWS_ENGINE_ROOT, else config.yaml video.engine_root, else the repo root above daily-agent/."""
    env = os.environ.get("AINEWS_ENGINE_ROOT", "").strip()
    if env:
        return Path(env)
    cfg = get_settings().video.engine_root.strip()
    return Path(cfg) if cfg else REPO_ROOT.parent


def _load_script(path: Path) -> Script:
    return Script.model_validate_json(path.read_text(encoding="utf-8"))


def _load_transcript(path: Path) -> Transcript:
    return Transcript.model_validate_json(path.read_text(encoding="utf-8"))


def _load_spec(path: Path) -> EditSpec:
    return EditSpec.model_validate_json(path.read_text(encoding="utf-8"))


def _airtable_field_summary(script: Script, freshness_fallback: bool, version: int = 1) -> dict:
    sources_text = "\n".join(script.chosen_story_source_urls)
    beats_json = json.dumps([b.model_dump() for b in script.beats], indent=2)
    return {
        "Version": version,
        "Headline": script.headline,
        "Ranking rationale": script.ranking_rationale,
        "Script": script.script_text,
        "Word count": script.word_count,
        "Estimated seconds": script.estimated_seconds,
        "Beats": beats_json,
        "Sources": sources_text,
        "Freshness fallback": freshness_fallback,
    }


def _set_status(base_id: str, record_id: str, status: str, **extra) -> None:
    airtable_io.update_fields(base_id, record_id, {"Status": status, **extra})


def _append_version_log(base_id: str, record_id: str, line: str) -> None:
    row = airtable_io.get_today_row(base_id, runs.today_iso())
    if not row:
        return
    existing = (row.get("fields", {}).get("Version log") or "").rstrip()
    new = f"{existing}\n{line}".strip() if existing else line
    airtable_io.update_fields(base_id, record_id, {"Version log": new})


# ---------- Public entry points ----------

def run_morning(date_str: str | None = None, no_video: bool = False) -> None:
    """Morning routine: research + script, then stop at status=script_ready.

    The video itself is produced by Claude with the engine's video skill (config.yaml video.route)
    (see `scaffold_video_project()` and `attach_final_video()`).
    `no_video` is kept for backwards compatibility — it's now the default behavior.
    """
    s = get_settings()
    date_str = date_str or runs.today_iso(s.schedule.timezone)
    run_path = runs.run_dir(date_str)
    log = setup_logging(run_path / runs.RUN_LOG_JSON)
    log.info(f"=== ainews morning: {date_str} ===")

    base_id = airtable_io.ensure_month_base(s)

    # Idempotency: skip if today's row exists with a busy/terminal status
    existing = airtable_io.get_today_row(base_id, date_str)
    if existing:
        cur_status = existing.get("fields", {}).get("Status", "")
        if cur_status in ("running", "script_ready", "awaiting_approval", "re_rendering",
                          "approved", "publishing", "published"):
            log.info(f"Row exists with status={cur_status}; morning is a no-op")
            return

    # Create / reset today's row to running
    rec = airtable_io.upsert_row(base_id, date_str, {
        "Status": "running",
        "Version": 1,
        "Approve": False,
        "Re-render": False,
        "Edit notes": "",
        "Error log": "",
    })
    rec_id = rec["id"]

    try:
        # --- Stage 1 ---
        research = run_research(run_path / runs.RESEARCH_JSON)

        # --- Stage 2 ---
        script = run_script(research, run_path / runs.SCRIPT_JSON)

        airtable_io.update_fields(base_id, rec_id, _airtable_field_summary(
            script, research.freshness_fallback, version=1
        ))
        airtable_io.attach_file(base_id, rec_id, "Research JSON",
                                run_path / runs.RESEARCH_JSON)

        _set_status(base_id, rec_id, "script_ready")
        _append_version_log(base_id, rec_id,
                            f"script_ready @ {now_iso()}: research+script done, "
                            f"awaiting video from the video skill")
        log.info("=== morning complete; status=script_ready "
                 "(run `ainews video <date>` to scaffold + invoke the skill) ===")

    except Exception as e:
        tb = traceback.format_exc()
        log.error(f"Morning failed: {e}\n{tb}")
        try:
            airtable_io.update_fields(base_id, rec_id, {
                "Status": "failed", "Error log": f"{e}\n\n{tb}"[:5000]
            })
        except Exception:
            pass
        raise


# ---------- Video creation handoff to the engine (shorts-video or social-media-video skill) ----------

def _slugify_date(date_str: str) -> str:
    return f"{VIDEO_PROJECT_SLUG_PREFIX}-{date_str}"


def _brand_json(s) -> dict:
    """Brand definition consumed by the classic route's brandlib.py."""
    return {
        "name": s.brand.wordmark_text,
        "wordmark": s.brand.wordmark_text.upper(),
        "logo": None,
        "colors": {
            "accent": s.brand.accent,
            "accent2": "#E5C24C",
            "dark_bg": "#0B1330",
            "card": s.brand.primary,
            "mist": "#E9ECF7",
            "text": s.brand.paper,
            "ink": s.brand.ink,
        },
        "font": "Arial",
        "cta": {
            "headline": s.voice.cta_headline,
            "sub": s.voice.cta_sub,
        },
    }


def _broll_notes_from_script(script: Script) -> str:
    """Convert script beats into starter b-roll notes for the skill operator."""
    lines = [
        "# B-roll notes (auto-generated from the script beats)",
        "",
        "Pick the 3-4 strongest beats below for full-screen motion-graphic cutaways.",
        "Each cutaway should land on or just before the spoken line cited.",
        "",
    ]
    for beat in script.beats:
        hint = beat.graphic_hint or "NONE"
        payload = beat.graphic_payload or {}
        line = beat.text_span.strip()
        lines.append(f"## Beat {beat.id} — {hint}")
        lines.append(f"- **Line:** \"{line}\"")
        if payload:
            payload_str = ", ".join(f"{k}={v}" for k, v in payload.items())
            lines.append(f"- **Payload:** {payload_str}")
        lines.append(f"- **Suggested cutaway:** "
                     f"{_cutaway_suggestion_for(hint, payload)}")
        lines.append("")
    return "\n".join(lines)


def _cutaway_suggestion_for(hint: str, payload: dict) -> str:
    if hint == "BIG_STAT":
        v = payload.get("value", "the number")
        return f"animated big-number card showing {v}, with the supporting label"
    if hint == "LOGO_DROP":
        e = payload.get("entity", "the entity")
        return f"wordmark/logo of {e} drops in with tagline"
    if hint == "BULLET_REVEAL":
        return "bullet list reveals one item at a time with brand-accent markers"
    if hint == "COMPARE_TWO":
        return "two side-by-side cards with a VS chip in the middle"
    if hint == "HEADLINE_CARD":
        return "large headline card with source attribution"
    return "stylized quote card — text appears in segments, accent on the key phrase"


def scaffold_video_project(date_str: str | None = None) -> dict:
    """Scaffold today's video project in the engine (the repo root).

    short-kit route: `python short-kit/new_short.py ainews-<date> --script <script>` then writes
      research.md (sources + ranking rationale) and beat-notes.md (the script beats as scene ideas).
    classic route: projects/ainews-<date>/ with script.txt, broll-notes.md, brand.json, broll/gsap.min.js.

    Returns a dict with paths + instructions for the skill that makes the video.
    """
    s = get_settings()
    date_str = date_str or runs.today_iso(s.schedule.timezone)
    run_path = runs.run_dir(date_str)
    log = get_logger("ainews.video")

    script_path = run_path / runs.SCRIPT_JSON
    if not script_path.exists():
        raise RuntimeError(
            f"Script artifact missing at {script_path}. "
            f"Run `python -m ainews run --date {date_str}` first to generate it."
        )
    script = _load_script(script_path)

    engine = _engine_root()
    if not (engine / "scripts" / "gen_vo.py").exists():
        raise RuntimeError(
            f"Video engine not found at {engine}. Set AINEWS_ENGINE_ROOT or config.yaml video.engine_root "
            f"to the news-video-agent repo root."
        )
    slug = _slugify_date(date_str)
    project_dir = engine / "projects" / slug
    route = (s.video.route or "short-kit").strip().lower()

    if route == "short-kit":
        if project_dir.exists():
            log.info(f"Project already exists, reusing: {project_dir}")
        else:
            tmp_script = run_path / "script.txt"
            tmp_script.write_text(script.script_text.strip() + "\n", encoding="utf-8")
            subprocess.run(
                ["python", str(engine / "short-kit" / "new_short.py"), slug, "--script", str(tmp_script)],
                cwd=str(engine), check=True,
            )
        sources = "\n".join(f"- {u}" for u in script.chosen_story_source_urls) or "- (none recorded)"
        (project_dir / "research.md").write_text(
            f"# {script.headline}\n\nWhy this story: {script.ranking_rationale}\n\n"
            f"## Sources found by the daily agent\n{sources}\n\n"
            f"Confirm every claim against the primary source on the day before rendering.\n",
            encoding="utf-8",
        )
        (project_dir / "beat-notes.md").write_text(
            _broll_notes_from_script(script), encoding="utf-8"
        )
        skill = "shorts-video"
        instructions = (
            f"Invoke the `shorts-video` skill on project slug `{slug}`: the research and script are done, so start\n"
            f"at its step 5 (voice and timing). Read research.md and beat-notes.md before designing scenes.\n"
            f"All commands run from: {engine}\n"
            f"Finish writes projects/{slug}/<Title> - final.mp4 and copies it to the delivery folder.\n"
            f"When done, run: python -m ainews attach-video --date {date_str}"
        )
    else:
        gsap_src = engine / "lib" / "gsap.min.js"
        broll_dir = project_dir / "broll"
        broll_dir.mkdir(parents=True, exist_ok=True)
        (project_dir / "script.txt").write_text(script.script_text.strip() + "\n", encoding="utf-8")
        (project_dir / "broll-notes.md").write_text(_broll_notes_from_script(script), encoding="utf-8")
        (project_dir / "brand.json").write_text(json.dumps(_brand_json(s), indent=2), encoding="utf-8")
        shutil.copy2(gsap_src, broll_dir / "gsap.min.js")
        skill = "social-media-video"
        instructions = (
            f"Invoke the `social-media-video` skill on project slug `{slug}`.\n"
            f"All pipeline steps run from: {engine}\n"
            f"Output: {project_dir / 'final.mp4'}\n"
            f"When done, run: python -m ainews attach-video --date {date_str}"
        )

    log.info(f"Scaffolded video project ({route}): {project_dir}")
    return {
        "slug": slug,
        "route": route,
        "skill": skill,
        "project_dir": str(project_dir),
        "engine_root": str(engine),
        "script_words": script.word_count,
        "estimated_seconds": script.estimated_seconds,
        "beats": len(script.beats),
        "instructions": instructions,
    }


def _default_final(project_dir: Path) -> Path:
    """classic: final.mp4; short-kit: the newest '<Title> - final.mp4' written by finish.py."""
    classic = project_dir / "final.mp4"
    if classic.exists():
        return classic
    finals = sorted(project_dir.glob("* - final*.mp4"), key=lambda q: q.stat().st_mtime, reverse=True)
    return finals[0] if finals else classic


def attach_final_video(date_str: str | None = None,
                       video_path: str | Path | None = None) -> dict:
    """Upload the skill's `final.mp4` to Airtable and flip status to awaiting_approval."""
    s = get_settings()
    date_str = date_str or runs.today_iso(s.schedule.timezone)
    log = get_logger("ainews.video")

    slug = _slugify_date(date_str)
    default_path = _default_final(_engine_root() / "projects" / slug)
    path = Path(video_path) if video_path else default_path
    if not path.exists():
        raise RuntimeError(
            f"Final video not found at {path}. "
            f"Make the video for slug `{slug}` first (see `ainews video`)."
        )

    base_id = airtable_io.ensure_month_base(s)
    row = airtable_io.get_today_row(base_id, date_str)
    if not row:
        raise RuntimeError(f"No Airtable row for {date_str}; "
                           f"run `ainews run --date {date_str}` first.")
    rec_id = row["id"]

    log.info(f"Uploading {path.name} ({path.stat().st_size/1e6:.1f}MB) to Airtable")
    airtable_io.attach_file(base_id, rec_id, "Preview MP4", path)
    airtable_io.attach_file(base_id, rec_id, "Final video", path)

    # Mirror a copy into the run dir for parity with the legacy flow
    run_path = runs.run_dir(date_str)
    mirror = run_path / runs.preview_mp4(1)
    if path.resolve() != mirror.resolve():
        shutil.copy2(path, mirror)

    _set_status(base_id, rec_id, "awaiting_approval")
    _append_version_log(base_id, rec_id,
                        f"v1 @ {now_iso()}: video uploaded from "
                        f"video engine ({path.name})")
    log.info(f"=== video attached; status=awaiting_approval ===")
    return {"record_id": rec_id, "preview_path": str(mirror)}


def run_watch(date_str: str | None = None) -> str:
    """The 10-minute watcher: read row, dispatch action. Returns the action taken."""
    s = get_settings()
    date_str = date_str or runs.today_iso(s.schedule.timezone)
    run_path = runs.run_dir(date_str)
    log = setup_logging(run_path / runs.RUN_LOG_JSON)

    base_id = airtable_io.ensure_month_base(s)
    row = airtable_io.get_today_row(base_id, date_str)
    if not row:
        log.info("No row for today yet; nothing to watch")
        return "noop"

    # Compute current hour in the configured TZ
    from datetime import datetime
    try:
        from zoneinfo import ZoneInfo
        now_local = datetime.now(ZoneInfo(s.schedule.timezone))
    except Exception:
        now_local = datetime.now()
    hour = now_local.hour

    decision = decide(row, now_hour_local=hour, expire_at_hour=s.schedule.expire_at_hour)
    log.info(f"Watch decision: {decision}")
    action = decision["action"]
    rec_id = decision["record_id"]

    if action == "publish":
        _do_publish(base_id, rec_id, date_str, run_path)
    elif action == "rerender":
        _do_rerender(base_id, rec_id, date_str, run_path, row)
    elif action == "expire":
        _set_status(base_id, rec_id, "expired")
    return action


def _do_publish(base_id: str, rec_id: str, date_str: str, run_path: Path) -> None:
    log = get_logger("ainews.publish")
    s = get_settings()
    _set_status(base_id, rec_id, "publishing")
    try:
        script_path = run_path / runs.SCRIPT_JSON
        if not script_path.exists():
            raise RuntimeError(
                f"Script artifact missing at {script_path}. "
                f"Sandbox storage may have been lost — re-run morning first."
            )
        script = _load_script(script_path)
        # Find the latest preview
        previews = sorted(run_path.glob("04_preview_v*.mp4"))
        if not previews:
            raise RuntimeError("No preview MP4 found to publish")
        preview = previews[-1]

        captions = generate_captions(script)
        pub = get_publisher(s.publisher)
        accounts = pub.list_accounts()
        if not accounts:
            raise RuntimeError(
                "Blotato has no connected social accounts. "
                "Connect them at https://my.blotato.com and re-run."
            )
        receipts = pub.publish(preview, script, captions)
        airtable_io.update_fields(base_id, rec_id, {
            "Status": "published",
            "Post receipts": json.dumps([r.model_dump() for r in receipts], indent=2),
        })
        _append_version_log(base_id, rec_id, f"published @ {now_iso()} "
                                             f"({sum(1 for r in receipts if r.success)} ok / "
                                             f"{sum(1 for r in receipts if not r.success)} fail)")
        log.info("=== publish complete ===")
    except Exception as e:
        tb = traceback.format_exc()
        airtable_io.update_fields(base_id, rec_id, {
            "Status": "failed",
            "Error log": f"publish: {e}\n\n{tb}"[:5000],
        })
        raise


def _do_rerender(base_id: str, rec_id: str, date_str: str, run_path: Path, row: dict) -> None:
    """Apply Edit notes as a script patch, then drop back to `script_ready`.

    With the new video pipeline the actual re-render is done by the
    video skill — this function only patches the script and asks the
    operator (Claude) to re-run `ainews video` + `ainews attach-video`. Spec-only
    patches are no longer supported because there's no Stage-4 edit spec to patch.
    """
    log = get_logger("ainews.rerender")
    notes = row.get("fields", {}).get("Edit notes", "").strip()
    version = int(row.get("fields", {}).get("Version") or 1)
    _set_status(base_id, rec_id, "re_rendering")
    try:
        script = _load_script(run_path / runs.SCRIPT_JSON)
        patch = make_patch(notes, script, None)
        new_version = version + 1
        summary = patch.get("summary", "(no summary)")
        log.info(f"Patch summary: {summary}")

        if not patch.get("script_patch"):
            raise RuntimeError(
                "Edit notes did not produce a script_patch. "
                "Visual-only re-renders are not supported in the skill-driven flow — "
                "rephrase the notes to describe a script change."
            )

        new_script = apply_script_patch(script, patch["script_patch"])
        (run_path / runs.SCRIPT_JSON).write_text(new_script.model_dump_json(indent=2),
                                                encoding="utf-8")
        airtable_io.update_fields(base_id, rec_id, _airtable_field_summary(
            new_script, False, version=new_version
        ))

        _set_status(base_id, rec_id, "script_ready")
        airtable_io.update_fields(base_id, rec_id, {
            "Re-render": False,
            "Edit notes": "",
        })
        _append_version_log(base_id, rec_id,
                            f"v{new_version} @ {now_iso()}: {summary} "
                            f"(script patched; re-run `ainews video --date {date_str}`)")
        log.info(f"=== script patched (v{new_version}); status=script_ready ===")
    except Exception as e:
        tb = traceback.format_exc()
        airtable_io.update_fields(base_id, rec_id, {
            "Status": "failed",
            "Error log": f"rerender: {e}\n\n{tb}"[:5000],
        })
        raise


# ---------- Setup ----------

def setup_environment() -> None:
    """One-time setup: ensure Airtable base + Hyperframes project + wordmark logo."""
    log = setup_logging(None)
    s = get_settings()

    log.info("Setup: ensuring Airtable base")
    base_id = airtable_io.ensure_month_base(s)
    log.info(f"Setup: base_id={base_id}")

    log.info("Setup: ensuring Hyperframes project")
    hf_dir = REPO_ROOT / "hyperframes_project"
    hf_dir.mkdir(parents=True, exist_ok=True)
    if not hyperframes_runner.is_initialized():
        if (hf_dir / "package.json").exists():
            log.info("Setup: running npm install in hyperframes_project")
            npm_exe = shutil.which("npm") or shutil.which("npm.cmd") or "npm"
            r = subprocess.run([npm_exe, "install"], cwd=hf_dir,
                               capture_output=True, text=True,
                               shell=(os.name == "nt"))
            if r.returncode != 0:
                log.warning(f"npm install failed:\n{r.stderr[:1000]}")
            else:
                log.info("Setup: npm install complete")
        else:
            log.warning("hyperframes_project/package.json missing; "
                        "the repo ships one — make sure your install is complete.")
    else:
        log.info("Setup: hyperframes_project already initialized")

    log.info("Setup: generating wordmark logo")
    logo_path = REPO_ROOT / s.brand.logo_path
    if not logo_path.exists():
        sys_path_script = REPO_ROOT / "scripts" / "generate_wordmark.py"
        subprocess.run(
            ["python", str(sys_path_script), s.brand.wordmark_text, str(logo_path)],
            check=False,
        )
    log.info("Setup complete.")
