# Daily agent (`ainews`): today's AI news to a short, with an approval gate

The daily agent finds the day's biggest AI story, writes the script, and hands it to the video engine in this repo.
Claude Code makes the short with the `shorts-video` skill (or the classic `social-media-video` skill). The
finished file goes to an Airtable row for review. It posts only after you tick **Approve**.

```
07:30 cron ─▶ ainews run ─▶ research (Hacker News + Google News RSS, free)
                         ─▶ script (Claude, your voice rules, ≤60 s enforced in code)
                         ─▶ Airtable row: status script_ready
           ─▶ ainews video ─▶ projects/ainews-<date>/ scaffolded in the engine (short-kit route by default)
           ─▶ Claude: "run the shorts-video skill on ainews-<date>" ─▶ <Title> - final.mp4
           ─▶ ainews attach-video ─▶ Airtable preview, status awaiting_approval
watcher (every 10 min) ─▶ Approve ticked ─▶ Blotato posts to your connected accounts
                       ─▶ Edit notes + Re-render ─▶ script patched, video made again
```

## Setup

Do the repo setup in `../SETUP.md` first (Python, Node, ffmpeg, the engine's keys, the HeyGen MCP). Then, from
this folder:

```bash
pip install -e .
cp .env.example .env          # Windows: Copy-Item .env.example .env
#   fill in the keys; or keep them outside synced folders in ~/.secrets/ainews.env, or point
#   AINEWS_ENV_FILE at your own file (that file wins over .env)
ainews doctor                 # checks keys, tools and config
ainews setup                  # creates this month's Airtable base and the wordmark
ainews setup-routines         # prints the two /schedule commands for Claude Code
```

Then edit `config.yaml`:

- `voice:` who presents, the brand, an optional exact opener (`"Hey, it's Sam here"`), an optional word the
  script must never end on, and the CTA lines. These fill the script prompt and are checked in code.
- `script.forbidden_words`: words the script and captions must never use.
- `video.route`: `short-kit` (the current look: one Avatar 6 take cut out over designed walls) or `classic`.
- `video.engine_root`: leave blank to use the repo root above this folder; `AINEWS_ENGINE_ROOT` overrides it.
- `blotato.brand_hashtags` and the per-platform caption limits.

The `heygen:` block is only used by the legacy `ainews stage avatar` path. The short-kit route takes the look,
engine and motion prompt from `../config/settings.json` (`short_look_id`, `short_engine`, `short_motion_prompt`).

Airtable token scopes: `data.records:read`, `data.records:write`, `schema.bases:read`, `schema.bases:write`.

## Daily use

1. The morning routine runs `ainews run`; the row in **AINews YYYY-MM → Episodes** shows the script.
2. `ainews video` scaffolds `projects/ainews-<date>/` with `script.txt`, `research.md` (sources and why this
   story won) and `beat-notes.md` (the script's beats as scene ideas). Ask Claude Code to run the printed skill
   on that slug. The presenter render is the one paid step and goes through the HeyGen MCP.
3. `ainews attach-video` uploads the newest `* - final.mp4` (or `final.mp4` on the classic route) to the row and
   sets it to `awaiting_approval`.
4. Tick **Approve** to post, or write **Edit notes** and tick **Re-render**. Untouched rows expire at 23:00.

## Guarantees, enforced in code

- Posting happens only when `Approve` is true **and** status is `awaiting_approval`. A published row is never
  posted again.
- The script never exceeds 140 words or 60 seconds (up to three trim retries).
- Forbidden words, the opener and the banned last word are checked after every draft.
- Logs redact every known key value.

## CLI

```text
ainews doctor | setup | setup-routines
ainews heygen list                 # your HeyGen avatars and voices
ainews run [--date YYYY-MM-DD]     # research + script -> Airtable (script_ready)
ainews video [--date ...]          # scaffold the video project in the engine
ainews attach-video [--path FILE]  # upload the final video, status awaiting_approval
ainews watch                       # one watcher tick
ainews stage research|script|avatar|transcript|edit|publish   # run or resume one stage
```

## Layout

```text
daily-agent/
  config.yaml              voice, brand, video route, captions, schedule
  src/ainews/
    research.py            Stage 1: Hacker News + Google News RSS
    script.py, voice.py    Stage 2: Claude + voice rules + length guard
    orchestrator.py        the glue, including the engine hand-off
    airtable_io.py         monthly base, schema, attachments
    review.py              approval decider and edit-note patcher
    publisher/blotato.py   per-platform captions and posting
    avatar.py, transcript.py, edit.py, hyperframes_runner.py   legacy in-agent render path (debug only)
  hyperframes_project/     legacy composition used by the stage commands
  scripts/                 smoke tests and the wordmark generator
  runs/                    per-day artifacts (git-ignored)
```

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ainews setup` gets a 403 creating the base | The Airtable token lacks `schema.bases:write`. |
| `ainews video` says the engine was not found | Set `AINEWS_ENGINE_ROOT` or `video.engine_root` to the repo root. |
| Preview will not attach (Airtable 5 MB cap) | Lower `behavior.final_bitrate_kbps` or attach a smaller copy with `--path`. |
| `watch` says the script artifact is missing | The routine's sandbox lost `runs/`. Re-run `ainews run` on the same machine. |
| Blotato reports no connected accounts | Connect them in Blotato, then tick Approve again. |
