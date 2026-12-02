---
name: shorts-video
description: Turn one prompt such as "make a short about X", "do a reel on Y" or "find today's top AI news and make a short" into a finished 9:16 talking-head short presented by your HeyGen AI twin, researched, scripted, voiced, rendered, cut out, composed and delivered, using this repo's short kit; use whenever someone asks for a short, reel or vertical video about a topic.
---

# Shorts video (one prompt, topic to finished short)

You get a topic. You deliver a finished 45-60 second 9:16 short in the delivery folder, built with the short kit
(`short-kit/README.md`): one HeyGen Avatar 6 take of the presenter, cut out locally, placed full-width over designed
color walls, every graphic landing on its word. Read `short-kit/README.md` before the first run. All commands run
from the repo root.

## What the prompt authorizes, and what it does not

- The request to make the short is the go for **one** HeyGen presenter render on the user's subscription credits
  (through the HeyGen MCP), plus the small ElevenLabs calls (voice, transcription, SFX, music). Quote what it cost
  at the end, read from the HeyGen account balance before and after.
- Re-render only to fix a defective take (letterboxed, wrong aspect, broken look). Anything else that would spend
  again, ask first.
- **Never post, schedule or send** unless the prompt says to. Without those words, deliver the file and stop.
- Stop and tell the user if: the HeyGen MCP is not connected or not signed in (do not fall back to creating with the
  raw API key, which bills a smaller, pricier pool); a step fails twice; or the render would cost far more than the
  usual for its length.

## Steps

1. **Parse the prompt.** Topic; any angle, length, call to action or link; whether it says to post.
2. **Research.** For news, check the primary source (the company's own post, the filing, the paper) and at least
   two independent reports, on the day. Write `projects/<slug>/research.md` with what is confirmed and what is not.
   The script only states confirmed facts, and attributes reporting to whoever reported it. For "today's AI news",
   pick the one story with the most impact for the audience and say why in `research.md`.
3. **Scaffold.** `python short-kit/new_short.py <slug>`.
4. **Script** `script.txt`, 110-170 words:
   - the hook in the first sentence, as a stake or an unresolved question, not a greeting;
   - one idea carried through the whole short (`DESIGN.md` "The one idea");
   - a turn toward the viewer: what this means for them;
   - close on a question they can answer in the comments, then "follow for more".
   Plain spoken sentences, numbers as the audience would say them, no em dashes.
5. **Voice and timing.** `python scripts/gen_vo.py <slug>`, `python scripts/transcribe.py <slug>`,
   `python short-kit/narration.py <slug>`. Check `vo.mp3` lands between about 45 and 60 seconds; trim the script
   and redo this step if not.
6. **Presenter (the paid step).** Read the HeyGen balance. `python short-kit/presenter.py <slug> --plan`, then call
   the HeyGen MCP `create_video_from_avatar` with exactly the printed args. Put a gesture cue for one or two key
   words in `plan.json` `motion_prompt` before `--plan` if the hook needs one. Then
   `python short-kit/presenter.py <slug> --fetch <video_id>` in the background.
7. **While it renders:** `python scripts/gen_sfx.py <slug> impact click success swipe air`,
   `python scripts/gen_music.py <slug>`, capture evidence (`python scripts/shoot_url.py <url> projects/<slug>/media/s_<name>.png`;
   crop to the line you will ring), and write `DESIGN.md`, `plan.json` and `short.js`:
   - 8-14 scenes, alternating BIG and GRID, a new wall color each time;
   - every scene's reveals keyed to anchors from `words.json`, nothing static for more than about 4 seconds;
   - the hook title on frame one; real captures on the evidence beats; sources on screen for numbers;
   - the last scene shows the comment question and FOLLOW FOR MORE.
8. **Cut out and build.** When the take is down, look at a frame strip of it (does the gesture land where you built
   around it?), then `python short-kit/matte.py <slug>` and `python short-kit/build.py <slug>`. Fix whatever the
   build refuses (a missing or repeated anchor phrase, a motion gap).
9. **Check before rendering.** In the project folder: `npx hyperframes lint`, then
   `npx hyperframes check --at <one time per scene> --snapshots`. Look at every still: text inside the frame
   (60 px sides, 150 px top, 170 px bottom), nothing covering the face or the captions, no empty panel after a cut.
   Fix and re-check until clean.
10. **Render and finish.** `npx hyperframes render --workers 2 -o render1.mp4`, then from the repo root
    `python short-kit/qa_frames.py <slug> render1.mp4 r1 cuts` and `... mids`, look at both sheets, fix and
    re-render if needed, then `python short-kit/finish.py <slug> render1.mp4 "<Title> - final.mp4"`.
11. **Post (only if the prompt asked).** Write each platform's caption (open with a true hook, credit the sources,
    disclose that an AI avatar presents it, set the platform's AI-content flag where there is one), upload, post once
    per platform, and record every post id and link in `projects/<slug>/post-receipts.json`. Never post twice.
12. **Report.** The delivered path, duration, credits spent, what was checked (lint/check results, the sheets you
    looked at, loudness from `check.json`), and what posted where, or "not posted".

## Record as you go

Keep `projects/<slug>/STATUS.md` current: what is done, the HeyGen video id, what it cost, what is left. If the run
stops halfway, the next run reads it and reuses the take instead of paying again.
