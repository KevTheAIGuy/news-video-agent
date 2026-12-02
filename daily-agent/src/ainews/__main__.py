"""ainews CLI."""
from __future__ import annotations

import sys
from pathlib import Path

import click
from rich.console import Console

from . import orchestrator, runs
from .config import get_settings
from .log import setup_logging

console = Console()


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Verbose logging")
def cli(verbose: bool) -> None:
    """ainews — daily AI news avatar pipeline."""
    setup_logging(None, verbose=verbose)


# ---------- Setup ----------

@cli.command()
def setup() -> None:
    """Ensure Airtable base + Hyperframes project + wordmark logo."""
    orchestrator.setup_environment()
    console.print("[green]Setup complete.[/green]")


@cli.command("setup-routines")
def setup_routines() -> None:
    """Print instructions for registering /schedule routines (Claude Code creates them)."""
    import yaml

    from .config import CONFIG_PATH, REPO_ROOT

    raw = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    sched = raw.get("schedule", {})
    repo_path = str(REPO_ROOT)
    console.print("[bold]Register these two /schedule routines in Claude Code:[/bold]\n")
    console.print(f"""1. Morning runner:
   /schedule create \\
     name="ainews-morning" \\
     cron="{sched.get('morning_cron')}" \\
     tz="{sched.get('timezone')}" \\
     prompt="cd {repo_path} && python -m ainews run"

2. Approval watcher (every 10 min, 7am-8pm in your TZ):
   /schedule create \\
     name="ainews-approval-watcher" \\
     cron="{sched.get('watcher_cron')}" \\
     tz="{sched.get('timezone')}" \\
     prompt="cd {repo_path} && python -m ainews watch"

After registering, run `/schedule list` to confirm both appear.
""")


# ---------- Main pipeline ----------

@cli.command()
@click.option("--today", "today_flag", is_flag=True, help="Run for today (default)")
@click.option("--date", "date_str", help="Override date as YYYY-MM-DD")
@click.option("--no-video", is_flag=True, help="(deprecated — same as default behavior)")
@click.option("--dry-run", is_flag=True, help="Skip publish (default true now)")
def run(today_flag: bool, date_str: str | None, no_video: bool, dry_run: bool) -> None:
    """Run the morning pipeline: research + script -> Airtable, status=script_ready.

    Video generation is then handled by Claude with the engine's video skill
    (config.yaml video.route). See `ainews video --help`.
    """
    orchestrator.run_morning(date_str=date_str, no_video=(no_video or dry_run))


@cli.command()
@click.option("--date", "date_str", help="Date YYYY-MM-DD (default today)")
def video(date_str: str | None) -> None:
    """Scaffold the day's video project in the engine (route from config.yaml video.route).

    Creates `<engine_root>/projects/ainews-<date>/` and prints the slug + paths.
    Then ask Claude to run the printed skill (shorts-video or social-media-video) on that slug.
    """
    info = orchestrator.scaffold_video_project(date_str=date_str)
    console.print(f"[green]Scaffolded ({info['route']}):[/green] {info['project_dir']}")
    console.print(f"[bold]slug:[/bold] {info['slug']}")
    console.print(f"[bold]script:[/bold] {info['script_words']} words, "
                  f"~{info['estimated_seconds']:.1f}s, {info['beats']} beats")
    console.print(f"\n[cyan]Next:[/cyan] tell Claude:")
    console.print(f"  > Run the {info['skill']} skill on project [b]{info['slug']}[/b]")
    console.print(info["instructions"])
    console.print(f"\n[cyan]After the final video is written:[/cyan]")
    console.print(f"  {info['instructions'].splitlines()[-1]}")


@cli.command("attach-video")
@click.option("--date", "date_str", help="Date YYYY-MM-DD (default today)")
@click.option("--path", "video_path", help="Path to the final video (default: the project final.mp4 or newest '* - final.mp4')")
def attach_video(date_str: str | None, video_path: str | None) -> None:
    """Upload the skill's final.mp4 to Airtable and flip to awaiting_approval."""
    info = orchestrator.attach_final_video(date_str=date_str, video_path=video_path)
    console.print(f"[green]Uploaded.[/green] Record: {info['record_id']}")
    console.print(f"Mirrored to: {info['preview_path']}")
    console.print(f"Status now: [bold]awaiting_approval[/bold] — open Airtable to approve.")


@cli.command()
@click.option("--today", "today_flag", is_flag=True)
@click.option("--date", "date_str", help="Override date as YYYY-MM-DD")
def watch(today_flag: bool, date_str: str | None) -> None:
    """Run one tick of the approval watcher: read row, dispatch action."""
    action = orchestrator.run_watch(date_str=date_str)
    console.print(f"[cyan]watcher action:[/cyan] {action}")


@cli.command()
@click.argument("stage", type=click.Choice(
    ["research", "script", "avatar", "transcript", "edit", "publish"]
))
@click.option("--date", "date_str", help="Date YYYY-MM-DD (default today)")
def stage(stage: str, date_str: str | None) -> None:
    """Run a single stage in isolation (useful for resuming)."""
    from . import airtable_io
    from .avatar import run_avatar
    from .edit import build_spec, mux_audio, save_spec
    from .publisher import get_publisher
    from .publisher.blotato import generate_captions
    from .research import run_research
    from .script import run_script
    from .transcript import run_transcript
    from . import hyperframes_runner
    from .schemas import Script, Transcript, EditSpec

    s = get_settings()
    date_str = date_str or runs.today_iso(s.schedule.timezone)
    p = runs.run_dir(date_str)
    setup_logging(p / runs.RUN_LOG_JSON)

    if stage == "research":
        run_research(p / runs.RESEARCH_JSON)
    elif stage == "script":
        from .schemas import ResearchOut
        research = ResearchOut.model_validate_json(
            (p / runs.RESEARCH_JSON).read_text(encoding="utf-8")
        )
        run_script(research, p / runs.SCRIPT_JSON)
    elif stage == "avatar":
        script = Script.model_validate_json((p / runs.SCRIPT_JSON).read_text(encoding="utf-8"))
        run_avatar(
            script.script_text,
            p / runs.AVATAR_MP4, p / runs.AVATAR_ALPHA_WEBM, p / runs.AVATAR_AUDIO_WAV,
        )
    elif stage == "transcript":
        run_transcript(None, p / runs.AVATAR_AUDIO_WAV, p / runs.TRANSCRIPT_JSON)
    elif stage == "edit":
        script = Script.model_validate_json((p / runs.SCRIPT_JSON).read_text(encoding="utf-8"))
        transcript = Transcript.model_validate_json(
            (p / runs.TRANSCRIPT_JSON).read_text(encoding="utf-8")
        )
        spec = build_spec(date_str, 1, script, transcript)
        save_spec(spec, p / runs.EDIT_SPEC_JSON)
        silent = hyperframes_runner.render(
            date_str, 1, spec,
            p / runs.AVATAR_ALPHA_WEBM, p / runs.AVATAR_AUDIO_WAV,
            p / runs.preview_mp4(1),
        )
        mux_audio(silent, p / runs.AVATAR_AUDIO_WAV,
                  p / runs.preview_mp4(1), s.behavior.final_bitrate_kbps)
    elif stage == "publish":
        script = Script.model_validate_json((p / runs.SCRIPT_JSON).read_text(encoding="utf-8"))
        previews = sorted(p.glob("04_preview_v*.mp4"))
        if not previews:
            raise click.ClickException("No preview MP4 found.")
        captions = generate_captions(script)
        pub = get_publisher(s.publisher)
        receipts = pub.publish(previews[-1], script, captions)
        import json as _json
        (p / runs.RECEIPTS_JSON).write_text(_json.dumps(
            [r.model_dump() for r in receipts], indent=2), encoding="utf-8")
        console.print(f"[green]Posted to {sum(1 for r in receipts if r.success)} accounts.[/green]")


# ---------- Helpers ----------

@cli.group()
def heygen() -> None:
    """HeyGen helpers."""


@heygen.command("list")
def heygen_list_cmd() -> None:
    """List your private HeyGen avatars and voices with IDs."""
    from .heygen_list import print_all
    print_all()


@cli.command()
def doctor() -> None:
    """Sanity-check env + config + tooling. Tolerant — reports what's missing."""
    import os
    import shutil

    from dotenv import load_dotenv

    from .config import CONFIG_PATH, ENV_PATH, LLM_KEY_ALTERNATIVES, REQUIRED_ENV_KEYS

    if ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=False)
        console.print(f"[dim]Loaded {ENV_PATH}[/dim]")
    else:
        console.print(f"[yellow]No .env at {ENV_PATH} — copy .env.example to .env[/yellow]")

    console.print("[bold]Environment[/bold]")
    for k in REQUIRED_ENV_KEYS:
        ok = bool(os.getenv(k, "").strip())
        console.print(f"  {k}: {'[green]ok[/green]' if ok else '[red]missing[/red]'}")
    has_llm = any(os.getenv(k, "").strip() for k in LLM_KEY_ALTERNATIVES)
    console.print(f"  LLM key ({' or '.join(LLM_KEY_ALTERNATIVES)}): "
                  f"{'[green]ok[/green]' if has_llm else '[red]missing[/red]'}")

    console.print("[bold]Tooling[/bold]")
    for t in ["ffmpeg", "npx", "node"]:
        console.print(f"  {t}: "
                      f"{'[green]found[/green]' if shutil.which(t) else '[red]missing[/red]'}")

    console.print("[bold]Config[/bold]")
    console.print(f"  config.yaml: "
                  f"{'[green]ok[/green]' if CONFIG_PATH.exists() else '[red]missing[/red]'}")
    if CONFIG_PATH.exists():
        try:
            from .config import get_settings, heygen_ids_configured
            s = get_settings()
            console.print(f"  HeyGen IDs set: "
                          f"{'[green]yes[/green]' if heygen_ids_configured(s) else '[yellow]no — run `ainews heygen list`[/yellow]'}")
            console.print(f"  Publisher: {s.publisher}")
            console.print(f"  Timezone: {s.schedule.timezone}")
        except Exception as e:
            console.print(f"  [red]config load failed: {e}[/red]")


if __name__ == "__main__":
    cli()
