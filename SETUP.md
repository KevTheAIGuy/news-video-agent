# Setup Guide — from zero to your first video

This guide assumes you've **never used Claude Code or API keys before**. Take it slow;
it's a one-time setup of about 20–30 minutes. By the end you'll be able to say *"make a
video from this script"* and get a finished, branded vertical video.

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
8. [Install the Claude Code skill](#8-install-the-claude-code-skill)
9. [Make your first video](#9-make-your-first-video)
10. [Optional: the daily AI-news agent](#10-optional-the-daily-ai-news-agent)
11. [Troubleshooting](#11-troubleshooting)
12. [What this costs](#12-what-this-costs)

---

## 1. What you're building

A small "studio in a folder." Claude Code reads your script, then runs a series of steps —
voice-over (ElevenLabs), talking-head avatar (HeyGen), motion graphics (Remotion), and final
assembly (ffmpeg) — to produce a `final.mp4`. You mostly just **talk to Claude Code in plain
English**; it runs the tools for you.

You need accounts at **two paid services**: **ElevenLabs** (voice) and **HeyGen** (avatar).
A third, **Apify**, is optional (only for a Google-reviews b-roll style).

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

### c) Node.js 20+ (runs the Remotion motion-graphics engine)
- Install the **LTS** version from **https://nodejs.org**.
- Verify: `node --version` shows v20 or higher.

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
git clone <your-repo-url> "ai-news-agent"
cd "ai-news-agent"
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

The pipeline needs **one ElevenLabs voice** and **one HeyGen avatar** that represent your
presenter. You only do this once.

### Your voice (ElevenLabs)
- **Easiest:** open the **Voice Library** in ElevenLabs and pick any voice you like.
- **Your own voice:** use **"Instant Voice Clone"** to upload a minute of clean audio (may
  require a paid tier).
- Open the voice and copy its **Voice ID** (a ~20-character string). You'll paste it into
  `config/settings.json` in the next step.

### Your avatar (HeyGen)
- In HeyGen, create an **Avatar** — a **Photo Avatar** or **Instant Avatar** works. Follow
  HeyGen's on-screen steps (upload a photo/video, let it process).
- This agent uses HeyGen **"Avatar V"** looks (the ones that support motion). After your
  avatar exists, you can let the agent find your looks automatically:
  ```bash
  python scripts/build_avatar_pool.py
  ```
  (Run this **after** step 6 sets your key.) It writes your look pool into
  `config/avatars.json`. Or, paste look IDs into that file by hand using the placeholders
  there as a template.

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

```json
{
  "voice_id": "PASTE_YOUR_ELEVENLABS_VOICE_ID",
  "voice_name": "My Voice",
  "fallback_look_id": "PASTE_A_HEYGEN_LOOK_ID"
}
```

`fallback_look_id` is the avatar look used if rotation can't pick one — use any of your
look IDs (from `config/avatars.json` after running `build_avatar_pool.py`).

---

## 7. Install dependencies

Two installs: Python packages, and the Remotion (Node) packages.

```bash
# Python libraries used by the scripts:
pip install -r requirements.txt

# the headless browser the graphics fallback uses:
python -m playwright install chromium

# the motion-graphics engine (run inside the remotion/ folder):
cd remotion
npm install
cd ..
```

> The `npm install` downloads a lot the first time (a few hundred MB) — that's normal.

---

## 8. Install the Claude Code skill

The "skill" is the instruction set that tells Claude Code how to drive this engine. Copy it
into Claude Code's skills folder:

```bash
# macOS / Linux:
mkdir -p ~/.claude/skills
cp -r claude-skill/social-media-video ~/.claude/skills/

# Windows PowerShell:
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse "claude-skill\social-media-video" "$HOME\.claude\skills\"
```

Then open `~/.claude/skills/social-media-video/SKILL.md` and set the **engine path** near
the top (where it says `<ENGINE_ROOT>`) to the full path of *this* repo folder, e.g.
`C:\Users\you\Desktop\ai-news-agent` or `/Users/you/Desktop/ai-news-agent`.

(Restart Claude Code so it picks up the new skill.)

---

## 9. Make your first video

From inside the repo folder, start Claude Code:

```bash
claude
```

Then just tell it what you want, in plain English. For example:

> **"Make a 9:16 vertical video from this script: &lt;paste a short 110–150 word script&gt;"**

Claude Code will recognize the request, run the `social-media-video` skill, and walk through
every step (voice → avatar → graphics → captions → audio → final). The avatar render is the
slow part (~5 minutes). When it's done you'll have a `final.mp4` — about 45–60 seconds,
1080×1920.

Want to see the input format first? Look at **`projects/example/`** — that's a complete
worked example (script + brand + b-roll content).

To change the look, edit a `brand.json` (colors, optional logo, CTA text). See
`brand/README.md` and `config/brand_default.json`.

---

## 10. Optional: the daily AI-news agent

To make a **daily AI-news video** instead of supplying your own script, just ask:

> **"Find the top AI news from the last 24 hours and make a news video about it."**

Claude Code will research the news (web search), write a tight script in your voice, then run
the same video pipeline. To run it **automatically every morning**, use Claude Code's
scheduling (ask it: *"schedule this to run every day at 7:30am"*) — it can set up a recurring
job for you.

You can also wire in publishing (e.g., posting to your socials) if you connect those tools,
but that's beyond the core video pipeline.

---

## 11. Troubleshooting

| Problem | Fix |
|--------|-----|
| `KeyError: 'ELEVENLABS_API_KEY'` | Your `.env` is missing or the key line is blank. Check step 6a. |
| `ffmpeg: command not found` | ffmpeg isn't on your PATH. Re-do step 2d, reopen the terminal. |
| Remotion render fails / `npx remotion` errors | Run `npm install` inside `remotion/` (step 7). |
| HeyGen avatar render rejected | The look isn't "Avatar V"–eligible. Run `build_avatar_pool.py` to list motion-enabled looks, or pick a different look. |
| Voice sounds wrong / wrong voice | Double-check `voice_id` in `config/settings.json`. |
| Windows-on-ARM Remotion error about x64 Node | Install a portable x64 Node and set `REMOTION_NODE_X64` in `.env` to its `node.exe` path. Most users can ignore this. |
| Anything else | Paste the full error into Claude Code and ask it to diagnose. |

---

## 12. What this costs

This uses **paid third-party services** that bill you directly:
- **ElevenLabs** — per character of voice-over (cheap per video).
- **HeyGen** — avatar video minutes (the biggest cost; check your plan).
- **Apify** — only if you use the reviews feature.
- **Claude Code** — your Claude plan or API usage.

A single ~50-second video is typically a small amount, but **check each service's current
pricing** before running many videos. Nothing here spends money on its own — it only runs
when you ask Claude Code to make a video.

---

Happy creating. Once setup is done, making a video is as easy as one sentence to Claude Code.
