# Changelog

## v2 — 2026-12-01

The repo now matches the current way the shorts are made.

### Added
- **`short-kit/`**: the current 9:16 method. One HeyGen Avatar 6 take of the whole narration (created through the
  HeyGen MCP on subscription credits), cut out locally with Robust Video Matting on the CPU, composed full-width
  over designed walls with HyperFrames. Scripts: `new_short.py`, `narration.py`, `presenter.py` (records the job in
  `jobs.json` and refuses a second create), `matte.py`, `build.py` (word anchors, cuts in silences, captions,
  music + SFX mix to -16 LUFS, lip-sync lag, a hard 4-second motion-gap check), `qa_frames.py`, `finish.py`
  (fixes mixed frames on scene cuts, measures the file, delivers it).
- **`short-kit/template/`**: the shared scene framework (BIG and GRID poses, evidence panels with rings,
  counters, captions) with three example scenes, fonts (SIL OFL) and a plan.
- **`examples/nvidia-news-short/`**: a full 14-scene news short to copy from.
- **`claude-skill/shorts-video/`**: topic to finished short from one prompt. It never posts unless asked.
- **`daily-agent/`**: the scheduled news agent (research, script, engine hand-off, Airtable approval, Blotato
  posting after approval). Voice, brand and route are set in its `config.yaml`.
- **`hyperframes/`**: 17 HTML scene templates for the classic route, rendered by `scripts/render_hyperframes.py`.
- New scripts: `check_motion.py`, `check_transitions.py`, `prep_cutout.py`, `ratios.py`, `render_hyperframes.py`.
- Skill references: `hyperframes-scene-contract.md`, `quality-gates.md`.
- `gen_sfx.py` gained `impact` and `air`.

### Changed
- **HyperFrames replaces Remotion.** The `remotion/` project, `render_remotion.py` and the Remotion scene contract
  are gone. Classic-route scene content moved from `projects/<slug>/remotion/*.json` to `projects/<slug>/scenes/`
  (old paths are still read).
- `gen_vo.py`: ElevenLabs `eleven_v4` support, `post_atempo` speed-up, optional second ElevenLabs account.
- `render_avatar.py`: an MCP-first flow (`--mcp-plan`, then `--fetch`) so renders bill subscription credits.
- `make_final.py`, `make_captions.py`, `transcribe.py` and the other shared scripts updated to the current engine.
- `config/settings.json` gained `model`, `post_atempo`, `voice_account`, `short_look_id`, `short_engine`,
  `short_motion_prompt` (placeholders).
- `requirements.txt` adds `numpy` and `onnxruntime`. Node 18+ is enough; there is no `npm install` step.
- `README.md`, `SETUP.md`, `RUNBOOK.md` and the `social-media-video` skill rewritten for both routes.
- `.gitignore`: all of `projects/` except the example, finished videos, models and render scratch.

### Removed
- `remotion/`, `scripts/render_remotion.py`, `REMOTION_NODE_X64`.

## v1 — 2026-06-22

First public version: script to 9:16 talking-head video with HeyGen, ElevenLabs, Remotion b-roll and ffmpeg.
