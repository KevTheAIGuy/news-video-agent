# AI News Video Agent 🎙️📈

Turn any script into a **finished, branded 9:16 vertical talking-head video** — an AI
presenter on camera, motion-graphic b-roll cutaways, karaoke captions, a CTA card, a
subtle music bed, and sound effects timed to the on-screen motion. ~45–60 seconds, ready
to post to TikTok / Reels / Shorts / YouTube.

It's driven by **[Claude Code](https://www.claude.com/product/claude-code)** (an AI agent
that runs in your terminal). You give it a script — or just say *"find today's AI news and
make a video"* — and it does the research, writes the script in your voice, generates the
narration and the AI avatar, builds the graphics, and composites the final video.

> **New to all of this?** Follow **[SETUP.md](SETUP.md)** — it walks you through everything
> step by step, assuming zero prior experience with Claude Code or API keys.

---

## What it makes

- **AI presenter** (your own talking-head avatar) via **HeyGen**
- **Voice-over** in your chosen/cloned voice via **ElevenLabs**
- **Motion-graphic b-roll** (big stats, kinetic titles, charts) rendered with **Remotion**
- **Karaoke captions**, a **CTA card**, **background music**, and **timed sound effects**
- A locked, premium, on-brand look — change colors/logo per video via a small `brand.json`

## How it works (the short version)

```
your script ──▶ ElevenLabs voice-over ──▶ word-level timings
                                   │
                  HeyGen avatar ◀──┘        Remotion b-roll + overlays
                                   │              │
                                   └──▶ ffmpeg composite ──▶ final.mp4 (1080×1920)
```

A **Claude Code skill** (`claude-skill/social-media-video/`) is the brain that orchestrates
these steps; the Python scripts in `scripts/` are the hands that do each step.

## Repo structure

| Path | What it is |
|------|------------|
| `scripts/` | The pipeline (voice, transcribe, avatar, b-roll, captions, audio, composite) |
| `remotion/` | The motion-graphics engine (b-roll + overlay templates). Run `npm install` here. |
| `config/` | Voice + avatar settings, brand presets. **Put your IDs here.** |
| `lib/`, `brand/` | Shared assets (GSAP fallback, your optional logo) |
| `projects/example/` | A worked example so you can see the input format |
| `claude-skill/` | The Claude Code skill that drives everything — **install this** (see SETUP.md) |
| `RUNBOOK.md` | Deep reference for how the pipeline works |
| `.env.example` | The API keys you need (copy to `.env`) |

## Quick start

1. **[SETUP.md](SETUP.md)** → install the tools + get your API keys (~20–30 min, one time).
2. Open this folder in Claude Code.
3. Say: *"Make a video from this script: &lt;paste your script&gt;"* — or *"Find today's
   top AI news and make a news video."*
4. Your finished `final.mp4` lands in the folder you're working in.

## 🔒 Security

This repo ships with **no API keys and no personal data**. Keys are read from your local
`.env` (which is git-ignored and never committed). The included config files use
placeholders like `YOUR_ELEVENLABS_VOICE_ID`. Always keep your real `.env` private.

## License

Provided as-is for you to use and adapt. Add whatever license you prefer before publishing.
