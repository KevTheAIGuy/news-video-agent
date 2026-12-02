---
name: social-media-video
description: Turn a supplied script into a finished branded 9:16 talking-head social video (your HeyGen AI twin, HyperFrames b-roll cutaways and overlays, karaoke captions, CTA card, music and timed SFX, about 45-60 seconds) with this repo's classic engine route; use when someone drops in a script, ad copy or VO and wants a social video, reel or short. For a topic with no script, or for the current full-width cutout look, use the shorts-video skill instead.
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, Agent
---

# Social media video (classic route, from a script)

Turn a script into a finished **9:16 talking-head video, about 45-60 s**: your AI twin to camera, HyperFrames
template cutaways with a circular PiP of the presenter, transparent overlay graphics on talking beats, karaoke
captions, a brand CTA card, a quiet music bed and SFX that land on the motion. Works for any brand or topic.

Two routes live in this repo. For new shorts from a topic, or when you want the newest look (one Avatar 6 take cut
out and composited full-width over designed walls), use `shorts-video` and `short-kit/`. This skill is the
classic route: quicker from a ready script, and the right one for branded client ads with a CTA card.

**Run every command from the repo root.** Requires `HEYGEN_API_KEY` and `ELEVENLABS_API_KEY` (in `.env`), ffmpeg
and ffprobe, Python with `pillow` and `playwright` (plus `python -m playwright install chromium`), and Node 18+
for `npx hyperframes`. Details: `SETUP.md`. Engine reference: `RUNBOOK.md`.

## Safe zone and legibility (every scene, overlay, caption and the CTA)

All text and key content stays at least 150 px from the top, 170 px from the bottom and 60 px from the sides.
Minimum sizes: headlines 56 px, body 36 px, labels 28 px. The templates, captions and CTA card are built to these
bounds; keep any custom scene inside them. Checked in step 9.

## Inputs

- **Script** (required): the spoken VO. About 110-150 words for 45-60 s; trim or flag if far off.
- **Brand guide** (optional): logo, hex colors, font, name, as a file, URL or pasted text.
- **Stage direction** and **b-roll notes** (optional). With no notes, design 3-4 cutaways from the script beats.

## Pipeline

### 0. Scaffold, brand, clean the script
- Pick a kebab-case `<slug>`. Create `projects/<slug>/` with `script.txt` (spoken words only) and any
  `broll-notes.md`. Make `projects/<slug>/broll/` and copy `lib/gsap.min.js` into it.
- Write `projects/<slug>/brand.json` from the brand guide, or copy `config/brand_default.json` (no logo, no
  watermark). Set the CTA `headline`/`sub` from the script's closing call to action ("book a free call" ->
  "BOOK YOUR FREE CALL" / "Tap the link below").
- Clean the script into tight spoken copy: outcome first, short active sentences, no invented numbers, no em dashes.
  If the user supplied the script, keep their words; only flag a missing hook or a missing closing line.

### 1. VO: `python scripts/gen_vo.py <slug>` -> `vo.mp3`
Uses `config/settings.json` (voice id, model, `post_atempo`). If the printed duration is outside about 45-60 s,
adjust `script.txt` and re-run.

### 2. Transcribe: `python scripts/transcribe.py <slug>` -> `words.json` (word timings from the real audio)

### 3. Render the avatar, in the background now (the long pole, about 5 min)
Default, through the HeyGen MCP (bills your plan's subscription credits):
```
python scripts/render_avatar.py <slug> --mcp-plan            # uploads the VO, prints the create args
# call the HeyGen MCP create_video_from_avatar with exactly those args, then:
python scripts/render_avatar.py <slug> --fetch <video_id>     # run in the background
```
Fallback when the MCP is unavailable: `python scripts/render_avatar.py <slug>` creates with the API key, which bills
the separate, smaller API credit pool. Say which pool paid. `--look <id>` forces a look; otherwise the pool in
`config/avatars.json` rotates (build it with `python scripts/build_avatar_pool.py`).

For a transparent presenter instead of full-frame footage, add `outputFormat: "webm"` to the create and prepare it
with `python scripts/prep_cutout.py <slug> main <video_id>` (it refuses a render without alpha).

### 4. Plan the timeline: `projects/<slug>/spec.json`
Map each cutaway to the moment its line is spoken in `words.json`:
```json
{ "duration": 46.38, "cta_start": 38.98, "avatar_crop_x": 1420,
  "brolls": [ {"file":"scene1.mp4","start":11.9,"dur":6.4,"engine":"hyperframes","template":"cursor-demo"} ],
  "overlay": {"file":"overlay.mov","segments":[{"fromMs":0,"toMs":2600,"kind":"hook","step":"NEW","title":"Hook line"}]},
  "music": {"file":"music.mp3","vol":0.13},
  "sfx": [ {"file":"sfx/whoosh_impact.mp3","t":14.4,"vol":0.30} ] }
```
- **The hook is on screen from 0.0 s:** overlay segment 0 has `"kind":"hook"`, `fromMs: 0`, 3-6 words of the stake
  for about 2-3 s, so the opening reads with the sound off.
- **Never more than 4 s without a new motion event** (a cutaway, an overlay segment, a transition; captions do not
  count). Every overlay matches the words spoken under it. Machine check: `python scripts/check_motion.py <slug>`
  (`--strict` to fail on a gap; mark an intended hold with `"hold_reason"`).
- Contiguous cutaways must be exactly contiguous (`start[i+1] == start[i] + dur[i]`); `make_final.py` then
  cross-dissolves scene to scene. A tiny gap flashes the avatar for a few frames.

### 5. Author and render the cutaways (HyperFrames templates)
For each cutaway pick a template and write its content to `projects/<slug>/scenes/<scene>.json`; schemas and rules
are in `references/hyperframes-scene-contract.md`. Templates: `cursor-demo`, `reviews`, `data-viz`,
`kinetic-title`, `big-stat`, `quote`, `social-feed`, `task-overload`, `content-calendar`, `lead-inbox`,
`headline-source`, `bullet-list`, `versus`, `timeline`, `stat-compare`, `term-define`.
```
python scripts/render_hyperframes.py <slug> --all                     # every templated broll in spec.json
python scripts/render_hyperframes.py <slug> <scene> --dur <dur> --template <id>
```
`--quality draft` while iterating. Real content first: `scripts/shoot_url.py` for screenshots,
`scripts/fetch_reviews.py` for reviews; files you drop in `projects/<slug>/assets/` win. Extract a frame from each
render and look at it. If no template fits, author an HTML/GSAP scene per `references/broll-scene-contract.md` and
capture it with `scripts/capture_scene.py`.

### 5b. Overlays on talking beats
```
python scripts/render_hyperframes.py <slug> overlay --transparent   # -> overlay.mov (alpha)
python scripts/check_overlay.py <slug>                            # must PASS
```
Segments must not overlap a cutaway (0.2 s gap) and carry no captions. `hookTop` (px) moves the hook block down
when it would cover the face.

### 6. Frame the avatar (after the render)
- `avatar_crop_x`: the 1080-wide crop of a 16:9 render, chosen by looking at a frame
  (`ffmpeg -y -ss 2 -i projects/<slug>/talking_head.mp4 -vf "scale=-2:1920,crop=1080:1920:<x>:0" -frames:v 1 crop.png`).
  Native 9:16 renders use 0.
- The PiP: `python scripts/preview_pip.py <slug> [--cx --cy --size]`; look at `_pip/preview.png` until the
  presenter is head-and-shoulders and centered.

### 7. Captions: `python scripts/make_captions.py <slug>` -> `captions.ass`

### 7b. Music and SFX
`python scripts/gen_music.py <slug>` (a quiet bed matched to the VO; `music_prompt.txt` overrides the prompt) and
`python scripts/gen_sfx.py <slug>` (a small library). Place an SFX only on a real motion beat, timed from the
scene's GSAP timeline position plus the scene `start`, never guessed. Verify with
`python scripts/check_sfx.py <slug>`. Music around 0.13; above about 0.16 it competes with the voice.

### 8. Compose: `python scripts/make_final.py <slug>` -> `projects/<slug>/final.mp4`

### 9. QC and deliver
- Extract frames across the timeline and look: the open, each cutaway (PiP clear of the words), the CTA card.
  Confirm 1080x1920, 30 fps and audio with `ffprobe`. Work through `references/quality-gates.md`.
- Safe-zone check on those frames (top of this file). `python scripts/check_transitions.py <slug>` must PASS when
  cutaways are contiguous.
- Copy the master to the delivery folder as `<Title> - final.mp4` (a human title, not the slug):
  `Final Videos/` in the repo, or wherever the user keeps finished videos. Never overwrite; add `(v2)`.
- Report the delivered path, duration, which avatar look ran and which credit pool paid.

## Brand (`projects/<slug>/brand.json`)
```json
{ "name": "Acme", "wordmark": ["AC","ME"], "logo": "projects/<slug>/logo.png",
  "colors": { "accent":"#3D7BC7","accent2":"#6EA9EC","dark_bg":"#0B0F17","card":"#24272E",
              "mist":"#EAF1FB","text":"#FFFFFF","ink":"#14161A" },
  "font": "Arial", "cta": { "headline":"BOOK YOUR FREE CALL", "sub":"Tap the link below" } }
```
`wordmark`: two parts = two-tone, a string = one tone, null = none. `logo`: a keyed PNG, or null for no logo and no
watermark. Keep dark `dark_bg`/`card` so white captions read. Font only if installed, else Arial. No `brand.json`
falls back to `config/brand_default.json`.

## Notes
- Start the avatar render early; author b-roll and write `spec.json` while it runs.
- Re-timing or re-branding is editing `spec.json` / `brand.json` and re-running `make_captions.py` and
  `make_final.py`; no re-render of VO, avatar or b-roll.
- `npx hyperframes preview` inside `projects/<slug>/hf/<scene>/` gives a live, scrubbable studio for one scene.
