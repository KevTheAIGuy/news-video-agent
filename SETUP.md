# Setup Guide — from zero to your first video

This guide assumes you've **never used Claude Code or API keys before**. Take it slow;
it's a one-time setup of about 30 minutes. By the end you'll be able to say *"make a short
about &lt;topic&gt;"* and get a finished vertical video presented by your AI twin.

If you get stuck on any step, you can literally paste the error into Claude Code and ask it
to help — that's part of the point.

---

## Table of contents
1. [What you're building](#1-what-youre-building)
2. [Install the tools](#2-install-the-tools)
3. [Get the code](#3-get-the-code)
4. [Get your API keys](#4-get-your-api-keys)
5. [Create your voice and your avatar](#5-create-your-voice-and-your-avatar)
6. [Put your keys and IDs in place](#6-put-your-keys-and-ids-in-place)
7. [Install dependencies](#7-install-dependencies)
8. [Install the Claude Code skills and connect HeyGen](#8-install-the-claude-code-skills-and-connect-heygen)
9. [Make your first video](#9-make-your-first-video)
10. [Optional: the daily AI-news agent](#10-optional-the-daily-ai-news-agent)
11. [Troubleshooting](#11-troubleshooting)
12. [What this costs](#12-what-this-costs)

---

## 1. What you're building

A small studio in a folder. Claude Code takes a topic (or your script) and runs the steps: research, script,
voice-over (ElevenLabs), one presenter take of your AI twin (HeyGen Avatar 6), a local cutout of that take,
word-timed scenes and captions (HyperFrames), the audio mix, checks, and the finished file. You talk to Claude Code
in plain English; it runs the tools.

You need accounts at **two paid services**: **ElevenLabs** (voice) and **HeyGen** (your AI twin).
**Apify** is optional (only for a Google-reviews scene on the classic route). The daily agent adds Airtable,
Blotato and an Anthropic or OpenRouter key (see section 10).

---

## 2. Install the tools

Install these five things. Pick your operating system.

### a) Claude Code (the agent that runs everything)
- Go to **https://www.claude.com/product/claude-code** and follow the install steps.
- It needs a Claude account (Pro/Max or API billing). Sign in when prompted.
- Verify it works: open a terminal and run `claude` — you should get an interactive prompt.

### b) Python 3.10+ (runs the pipeline scripts)
- **Windows:** install from **https://www.python.org/downloads/** — on the first screen,
  **check "Add Python to PATH"**.
- **macOS:** `brew install python` (or python.org). 
- Verify: `python --version` (Windows) or `python3 --version` (macOS) shows 3.10 or higher.

### c) Node.js 18+ (runs HyperFrames, the scene renderer)
- Install the **LTS** version from **https://nodejs.org**.
- Verify: `node --version` shows v18 or higher. HyperFrames runs through `npx`, so there is nothing else to
  install; the first `npx hyperframes` call downloads it and a headless browser.

### d) ffmpeg (assembles the final video)
- **Windows:** easiest is `winget install Gyan.FFmpeg` in a terminal, or download from
  **https://www.gyan.dev/ffmpeg/builds/** and add its `bin` folder to your PATH.
- **macOS:** `brew install ffmpeg`
- **Linux:** `sudo apt install ffmpeg`
- Verify: `ffmpeg -version` prints version info.

### e) Git (to download the code) — optional
- If you don't have it, you can also just **download this repo as a ZIP** from GitHub and
  unzip it. Otherwise install from **https://git-scm.com**.

> **Tip:** after installing, close and reopen your terminal so the new commands are found.

---

## 3. Get the code

Clone (or download + unzip) this repository to a folder you'll remember, e.g. your Desktop:

```bash
git clone https://github.com/KevTheAIGuy/news-video-agent.git
cd news-video-agent
```

Everything below is run **from inside that folder**.

---

## 4. Get your API keys

An "API key" is just a long secret password that lets the scripts use your account. You'll
collect two (or three) of them.

### ElevenLabs (voice + transcription) — required
1. Sign up at **https://elevenlabs.io**.
2. Click your **profile icon (top-right) → "API Keys"** (or go to Settings → API Keys).
3. Click **Create API Key**, copy the value. It looks like a long random string.

### HeyGen (the talking-head avatar) — required
1. Sign up at **https://www.heygen.com**.
2. Open **https://app.heygen.com**, click the **gear / Settings → "API"**.
3. Copy your **API key**. (HeyGen's avatar + API features need a paid plan — check their
   current pricing.)

### Apify (optional — only for the Google-reviews b-roll)
1. Sign up at **https://console.apify.com**.
2. **Settings → Integrations → API token**, copy it. Skip this if you don't need reviews.

> Keep these keys somewhere safe for the next steps. **Never share them or commit them to
> GitHub** — this repo is set up to keep them out of git automatically.

---

## 5. Create your voice and your avatar

You need **one ElevenLabs voice** and **one HeyGen avatar of you**. You only do this once.

### Your voice (ElevenLabs)
- **Your own voice:** use **Instant Voice Clone** (or Professional Voice Clone) with a few minutes of clean
  audio. Any Voice Library voice also works.
- Open the voice and copy its **Voice ID**. It goes into `config/settings.json` in step 6.

### Your avatar (HeyGen)
- Create your **digital twin** in HeyGen (record the short training video it asks for).
- For the short kit, pick one **look** that renders well at 9:16 with **Avatar 6**: seated, facing the camera,
  at desk height works best, because the layouts line up on the desk edge. Copy its look ID; it goes into
  `config/settings.json` as `short_look_id`.
- For the classic route you can let the agent collect your looks into a rotating pool:
  ```bash
  python scripts/build_avatar_pool.py
  ```
  (Run it after step 6 sets your key.) It writes `config/avatars.json`.

---

## 6. Put your keys and IDs in place

### a) Your API keys → `.env`
Copy the example file and fill in your keys:

```bash
# macOS / Linux / Git-Bash:
cp .env.example .env

# Windows PowerShell:
Copy-Item .env.example .env
```

Open `.env` in any text editor and paste your keys after the `=` signs:

```
ELEVENLABS_API_KEY=sk_your_elevenlabs_key_here
HEYGEN_API_KEY=your_heygen_key_here
APIFY_API_TOKEN=        # optional, leave blank if unused
```

That's it — the scripts **auto-load this `.env`** when they run. (It's git-ignored, so it
will never be uploaded to GitHub.)

### b) Your voice + avatar IDs → `config/settings.json`
Open `config/settings.json` and replace the placeholders:

| Key | What to put there |
|---|---|
| `voice_id` | your ElevenLabs voice ID |
| `model` | `eleven_v4` (default) or another ElevenLabs model |
| `post_atempo` | speed-up applied after generation; `1.12` gives a brisk short |
| `voice_account` | `shared` uses `ELEVENLABS_API_KEY`; `secondary` uses `ELEVENLABS_API_KEY_2` |
| `short_look_id` | the HeyGen look for the short kit (step 5) |
| `short_engine` | `heygen-avatar-6` (Pro) or `heygen-avatar-6-turbo` (about half the credits) |
| `short_motion_prompt` | how you move on camera |
| `fallback_look_id`, `motion_prompt` | the classic route's look and motion |

---

## 7. Install dependencies

```bash
# Python libraries used by the scripts (pillow, playwright, numpy, onnxruntime):
pip install -r requirements.txt

# the headless browser used for screenshots and the GSAP fallback:
python -m playwright install chromium
```

Then download the matte model the short kit uses to cut you out of the HeyGen take:
`rvm_mobilenetv3_fp32.onnx` from the
[Robust Video Matting v1.0.0 release](https://github.com/PeterL1n/RobustVideoMatting/releases/tag/v1.0.0), into
`short-kit/models/` (or set `RVM_MODEL` in `.env` to its path). It runs on the CPU; onnxruntime has wheels for
Windows on ARM too.

HyperFrames needs no install step; `npx hyperframes` fetches it on first use. Optional: add its Claude Code skills
with `npx skills add heygen-com/hyperframes` for scene-authoring help.

---

## 8. Install the Claude Code skills and connect HeyGen

Copy both skills into Claude Code's skills folder:

```bash
# macOS / Linux:
mkdir -p ~/.claude/skills
cp -r claude-skill/shorts-video claude-skill/social-media-video ~/.claude/skills/

# Windows PowerShell:
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse "claude-skill\shorts-video","claude-skill\social-media-video" "$HOME\.claude\skills\"
```

Both skills run every command from the repo root, so start Claude Code inside this folder.

**Connect the HeyGen MCP server** in Claude Code (see HeyGen's MCP docs) and sign in. The paid presenter render
goes through it so it bills your plan's subscription credits. The scripts use `HEYGEN_API_KEY` only for the free
upload, status and download calls. If the MCP is not connected, the `shorts-video` skill stops and tells you
instead of spending from the smaller API credit pool.

Restart Claude Code so it picks up the skills.

---

## 9. Make your first video

From inside the repo folder, start Claude Code (`claude`) and ask:

> **"Make a short about &lt;a topic you know well&gt;."**

The `shorts-video` skill researches it, writes `projects/<slug>/research.md` and the script, makes the voice,
renders your presenter take (the slow part, a few minutes), cuts it out, builds the scenes, checks stills before
rendering, renders, checks frame sheets after, and delivers `<Title> - final.mp4` to `Final Videos/`. It reports
what it cost and does not post anything unless you asked it to.

Already have a script? *"Make a short from this script: ..."* uses the same kit. For the classic look with a CTA
card, ask for the `social-media-video` skill. `projects/example/` is a classic-route sample, and
`examples/nvidia-news-short/` is a full short-kit example.

---

## 10. Optional: the daily AI-news agent

For a quick one-off, just ask Claude Code: *"Find the top AI news from the last 24 hours and make a short."*

For a scheduled daily run with an approval step, use `daily-agent/` (setup in
[daily-agent/README.md](daily-agent/README.md)). Each morning it picks the story and writes the script; Claude
Code makes the short with the `shorts-video` skill; the file goes to an Airtable row; and it posts through
Blotato only after you tick **Approve** on that row.

---

## 11. Troubleshooting

| Problem | Fix |
|--------|-----|
| `ELEVENLABS_API_KEY is not set` / `HEYGEN_API_KEY is not set` | Your `.env` is missing or the line is blank. Check step 6a. |
| `ffmpeg: command not found` | ffmpeg isn't on your PATH. Re-do step 2d and reopen the terminal. |
| `matte.py` says the model is missing | Download `rvm_mobilenetv3_fp32.onnx` into `short-kit/models/` (step 7) or set `RVM_MODEL`. |
| `presenter.py --plan` refuses | `jobs.json` already holds a HeyGen job for this project. Use `--fetch <video_id>`; a second create is a second charge. |
| `build.py` stops on an anchor | The phrase is missing from, or appears twice in, `words.json`. Pick a phrase that occurs once, or use `[phrase, k]`. |
| `build.py` stops on a motion gap | Add a reveal in the stretch it names, or raise `max_motion_gap` on purpose. |
| `npx hyperframes` fails on Windows on ARM with an esbuild platform error | Delete `node_modules` in that folder and run it again so it fetches the arm64 binary. |
| HeyGen render looks letterboxed | The look is not 9:16-friendly. Pick another look or check `aspectRatio` and `fit` in the printed create args. |
| Wrong voice | Check `voice_id` and `voice_account` in `config/settings.json`. |
| Anything else | Paste the full error into Claude Code and ask it to diagnose. |

---

## 12. What this costs

This uses **paid third-party services** that bill you directly:
- **HeyGen**: one presenter render per short (the biggest cost). Avatar 6 Turbo uses about half the credits of Pro.
- **ElevenLabs**: voice, transcription, music and SFX (small per short).
- **Apify**: only for the reviews scene on the classic route.
- **Claude Code**: your Claude plan or API usage.

Nothing here spends money on its own: it runs when you ask Claude Code for a video, or when you schedule the
daily agent. Check each service's current pricing before running many videos.

---

Once setup is done, a short is one sentence to Claude Code.
