# AI News Video Agent

Give it a topic and get back a finished **9:16 short presented by your HeyGen AI twin**: researched, scripted,
voiced in your cloned voice, rendered, cut out, composed with word-timed graphics and captions, mixed, checked and
delivered. About 45 to 60 seconds, ready for TikTok, Reels, Shorts and YouTube.

It runs inside **[Claude Code](https://www.claude.com/product/claude-code)**. Say *"make a short about the new
open-source model"* or *"find today's top AI news and make a short"* and the `shorts-video` skill does the rest.
A daily agent can also do the news pick on a schedule and hold the video for your approval before anything posts.

> New to this? **[SETUP.md](SETUP.md)** walks through everything once, step by step.

## What changed in v2 (December 2026)

- **New look, new route: the short kit.** One HeyGen **Avatar 6** take of the whole narration, cut out locally (no
  studio, no desk), placed full-width over designed color walls. Every graphic lands on the exact word it belongs
  to. 10 to 14 scenes, 80 to 100 word-timed reveals, real screenshots as evidence, one paid render.
- **HyperFrames replaces Remotion** everywhere. Scenes are HTML + GSAP, checked with `npx hyperframes lint/check`
  and rendered with `npx hyperframes render`. No Remotion project to install.
- **Topic to finished short in one prompt** with the new `shorts-video` skill.
- **The daily agent is in the repo** (`daily-agent/`): news pick, script, hand-off to the engine, Airtable
  approval gate, Blotato posting only after you approve.
- The classic route (b-roll cutaways, circular PiP, CTA card) is still here for script-to-video and client ads.

Full list: [CHANGELOG.md](CHANGELOG.md).

## Two routes

| | Short kit (current) | Classic |
|---|---|---|
| Start from | a topic, or a script | a script |
| Skill | `shorts-video` | `social-media-video` |
| Look | presenter cut out, full-width over designed walls; BIG and GRID scenes | full-frame presenter, full-screen cutaways with a circular PiP, CTA card |
| Graphics | per-video scenes in `short.js`, keyed to word anchors in `plan.json` | 16 HyperFrames templates filled from JSON |
| Reference | [short-kit/README.md](short-kit/README.md) | [RUNBOOK.md](RUNBOOK.md) |

## How the short kit works

```
topic ─▶ research.md ─▶ script.txt ─▶ ElevenLabs voice ─▶ words.json (word timings)
                                         │
                 HeyGen MCP: Avatar 6, 9:16 ◀── narration
                                         │
                       local matte (Robust Video Matting, ONNX, CPU) ─▶ transparent presenter
                                         │
          plan.json + short.js ─▶ build.py ─▶ timeline, captions, music + SFX mix at -16 LUFS
                                         │
             npx hyperframes check / render ─▶ finish.py ─▶ Final Videos/<Title> - final.mp4
```

`build.py` refuses to build if an anchor phrase is missing or repeated, if a cut would land inside a word, if the
transcript no longer matches the script, or if anything sits still longer than about 4 seconds.

## Repo layout

| Path | What it is |
|---|---|
| `short-kit/` | The current method: scaffold, narration, presenter render, matte, build, QA sheets, finish, plus the template |
| `examples/nvidia-news-short/` | A full 14-scene news short (scenes, plan, script, timings) to copy patterns from |
| `scripts/` | Shared steps (voice, transcription, music, SFX, screenshots) and the classic route |
| `hyperframes/` | Classic-route scene templates (`templates/*.html`) and their runtime |
| `claude-skill/` | The two Claude Code skills: `shorts-video` and `social-media-video` |
| `daily-agent/` | The scheduled news agent with the Airtable approval gate |
| `config/` | Voice, avatar look and brand settings. Put your IDs here. |
| `projects/example/` | A classic-route sample project |
| `SETUP.md`, `RUNBOOK.md` | Setup, and the engine reference |

## Quick start

1. Follow [SETUP.md](SETUP.md) once (about 30 minutes).
2. Open this folder in Claude Code.
3. Say *"make a short about &lt;topic&gt;"*. The finished file lands in `Final Videos/` (or `SHORTS_DELIVERY_DIR`).

## What it costs, and what it will not do on its own

- One HeyGen presenter render per short, on your plan's subscription credits through the HeyGen MCP, plus small
  ElevenLabs charges for voice, transcription, music and SFX. The skill reports what each short cost.
- `presenter.py` records every HeyGen job in `jobs.json` and refuses to create a second one for the same project;
  fetching again is free.
- **Nothing posts unless you ask.** The skill delivers the file and stops. The daily agent posts only after you
  tick Approve on its Airtable row.

## Security

No keys or personal IDs are in this repo. Keys live in your local `.env` (git-ignored); `config/settings.json`
ships with placeholders such as `YOUR_ELEVENLABS_VOICE_ID`. Your projects, renders and finished videos are
git-ignored too.

## Third-party pieces

HyperFrames (HeyGen, open source) renders the scenes. The short kit's fonts are Barlow Condensed and Outfit (SIL
OFL; licenses in `short-kit/template/`). The matte model is Robust Video Matting, downloaded separately; check
its license fits your use. GSAP ships in `lib/` under its own license.

## License

Provided as-is for you to use and adapt.
