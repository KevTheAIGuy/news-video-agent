# Short kit: the current way to make a 9:16 AI-twin short

This is the method behind the creator's latest posted shorts (late 2026). One HeyGen **Avatar 6** take of the
whole narration, cut out locally so there is no studio and no desk, placed full-width over designed color walls,
with every graphic landing on the exact word it belongs to. A typical short: 45 to 60 seconds, 10 to 14 scenes,
80 to 100 word-timed reveals, real screenshots as evidence, one paid render.

```
topic ─▶ research ─▶ script.txt ─▶ gen_vo.py ─▶ vo.mp3 ─▶ transcribe.py ─▶ words.json
                                                 │
                                    narration.py ─▶ narration.wav / .mp3
                                                 │
                           presenter.py --plan ─▶ HeyGen MCP create (Avatar 6, 9:16) ─▶ --fetch ─▶ renders/presenter.mp4
                                                 │
                                         matte.py ─▶ media/kev.webm (transparent cutout)
                                                 │
     plan.json + short.js (your scenes) ─▶ build.py ─▶ index.html, data.js, media/mix.wav, captions.srt
                                                 │
                       npx hyperframes check / render ─▶ render1.mp4 ─▶ finish.py ─▶ Final Videos/<Title> - final.mp4
```

The `shorts-video` Claude Code skill (`claude-skill/shorts-video/SKILL.md`) runs all of this from one prompt like
*"make a short about <topic>"*. This page is the reference for what each step does.

## The look

- **BIG scenes:** the presenter fills the width from about y 700 down. Graphics sit in y 280 to 800 above him.
- **GRID scenes:** a white evidence panel on top (y 350 to 890), a card bottom-left, the presenter in a colored
  card bottom-right. Real screenshots go in the panel, with a ring on the line the narration reads.
- BIG and GRID alternate. A new wall color with every scene, from one palette, one meaning per color.
- A condensed display font (Barlow Condensed) for headlines, Outfit for body text. Both are SIL OFL; the
  license files ship next to them in `template/`.
- Captions: white uppercase with a navy outline at y 1420, two to four words at a time, the spoken word in yellow.
- The hook text is on screen on frame one, so the short makes sense with the sound off.
- Nothing goes more than about 4 seconds without a new reveal. `build.py` refuses to build if it does.
- The motion family is small on purpose: `pop`, `slide`, `slam`, `pulse`, counters and rings. Every scene
  moves the same way, which is what makes the short feel designed rather than assembled.

## One-time setup

1. The repo setup in `SETUP.md` (Python, Node, ffmpeg, API keys).
2. `pip install onnxruntime numpy pillow` (onnxruntime has wheels for Windows on ARM too).
3. Download `rvm_mobilenetv3_fp32.onnx` from the
   [Robust Video Matting v1.0.0 release](https://github.com/PeterL1n/RobustVideoMatting/releases/tag/v1.0.0) into
   `short-kit/models/` (or set `RVM_MODEL` to its path). Check its license fits your use.
4. In `config/settings.json` set:
   - `short_look_id`: a HeyGen look of you that renders well at 9:16. A seated, head-on, desk-height look works
     best; its desk edge is what the layouts line up on (`DESK` in `short.js`, `band_y` in `plan.json`).
   - `short_engine`: `heygen-avatar-6` (Pro) or `heygen-avatar-6-turbo` (Turbo, about half the credits).
   - `short_motion_prompt`: how you move. You can cue one or two gestures on words per video in `plan.json`.
5. Connect the HeyGen MCP server in Claude Code. The paid create goes through it so it bills your plan's
   credits; the scripts only use `HEYGEN_API_KEY` for the free upload, status and download calls.

## Making one

From the repo root:

```bash
python short-kit/new_short.py my-topic                 # projects/my-topic/ from the template
# write projects/my-topic/script.txt (110-170 words, hook first, a question at the end)
python scripts/gen_vo.py my-topic                      # vo.mp3 in your ElevenLabs voice
python scripts/transcribe.py my-topic                  # words.json, word timings from the real audio
python short-kit/narration.py my-topic                 # narration.wav + narration.mp3 (+1 s tail)
python short-kit/presenter.py my-topic --plan          # uploads, prints the create args
#   -> HeyGen MCP: create_video_from_avatar with exactly those args (the one paid step)
python short-kit/presenter.py my-topic --fetch <video_id>
python scripts/gen_sfx.py my-topic impact click success swipe air
python scripts/gen_music.py my-topic                   # or drop your own music-bed.m4a in the folder
python short-kit/matte.py my-topic                     # ~6 frames a second on a laptop CPU
# write plan.json (cuts + anchors + sfx) and the scenes in short.js, capture evidence into media/s_*.png
python short-kit/build.py my-topic
cd projects/my-topic
npx hyperframes lint
npx hyperframes check --at 0.5,3,8,15,25,40 --snapshots   # look at every still before rendering
npx hyperframes render --workers 2 -o render1.mp4
cd ../..
python short-kit/qa_frames.py my-topic render1.mp4 r1 cuts
python short-kit/qa_frames.py my-topic render1.mp4 r1 mids
python short-kit/finish.py my-topic render1.mp4 "My Topic - final.mp4"
```

While the presenter renders (a few minutes), write `plan.json` and `short.js`; they only need `words.json`.

## plan.json

```jsonc
{
  "title": "My Topic Short",
  "number_words": [["thirty-three", "33"]],   // script spelling -> transcript spelling, so the build can
                                              // check the transcript still matches script.txt
  "presenter": {"band_y": [380, 1540]},       // rows of the 1080x1920 take that hold the presenter
  "motion_prompt": "",                         // optional per-video override, e.g. a gesture on a word
  "cuts": {                                    // scenes in narration order; each cuts in the silence
    "hook": null,                              //   before its phrase (null = starts at 0)
    "proof": "the new release",
    "ask": "so what would"
  },
  "anchors": {                                 // word times your scenes key reveals to (REEL.A in short.js)
    "hk_five": "five",                         //   a phrase that occurs exactly once -> its first word
    "hk_week": ["every week", 1],              //   [phrase, word index]
    "pf_done": ["is done", 1, "end"]           //   [phrase, word index, "end"] -> that word's end time
  },
  "scene_swipe": {"name": "swipe", "gain": 0.30, "lead": 0.06},   // a swipe on every cut
  "sfx": [                                     // [time, sfx/<name>.mp3, gain]; time = seconds, an anchor,
    [0.02, "impact", 0.45],                    //   "anchor+0.1", or "scene:<id>"
    ["hk_five", "impact", 0.55]
  ],
  "music": {"file": "music-bed.m4a", "level_db": -19},   // the bed sits 19 dB under the speech
  "lufs": -16.0,
  "max_motion_gap": 4.0
}
```

`build.py` stops with a clear message if an anchor phrase is missing or appears twice, if a cut would land inside
a word, if the transcript no longer matches `script.txt`, or if any stretch has no reveal for longer than
`max_motion_gap`. It also measures the presenter's lip-sync lag against the narration and offsets the cutout.

## short.js

`template/short.js` holds the shared framework (helpers, the two presenter poses, evidence helpers, captions)
and three example scenes that match the example `script.txt` and `plan.json`. Replace the scenes between the
`per-video scenes` markers with your own: one block per scene id in `plan.json`, each one setting its wall,
its pose (`P.big` or `P.cell4`) and its reveals on `A.<anchor>` times. `examples/nvidia-news-short/` is a full
14-scene news short to copy patterns from (`python short-kit/new_short.py my-copy --example nvidia-news-short`).

## Rules that keep it honest

- Every claim in the script is confirmed on the day, from a primary source where one exists. Evidence on screen is
  a real capture of the source, dated in `DESIGN.md`; anything built rather than captured is labelled as such, and
  every number shows its source on screen.
- Check the presenter take before building the hook around a gesture: Avatar 6 follows a gesture cue on a word most
  of the time, not every time.
- `jobs.json` records the HeyGen job. Fetch again instead of creating again: a second create is a second charge.
- Look at the stills (`check --snapshots`) before the full render, and at `qa_frames.py` sheets after it. The finish
  step fixes the one known render defect (a mixed frame exactly on a scene cut).

## Tested

`build.py`, `narration.py`, `matte.py` and `finish.py` were checked against a real posted short (the Nvidia
example): with that short's inputs they reproduce its timeline, captions, audio mix, cutout frames and final
file byte for byte. The template passes `hyperframes lint` and `hyperframes check` with zero findings.
