---
name: social-media-video
description: Turn any script into a finished, branded 9:16 vertical talking-head social media video (your AI twin presenting + motion-graphic b-roll cutaways + karaoke captions + a CTA card + a subtle background music bed + sound effects timed to the motion), about 45-60 seconds long. Use this WHENEVER the user drops in a script / ad copy / VO and wants a social media video, reel, short, vertical video, talking-head video, or says "make this into a video" / "turn this script into a reel" / "make a video from this" — for ANY brand or topic, not just one brand, and even if they do not name a pipeline. Optionally accepts a brand guide (logo + colors + font), stage direction, and b-roll notes and uses them; with no brand guide it skips the logo but keeps the same premium look. Drives the spec-driven engine at "<ENGINE_ROOT>": ElevenLabs VO, HeyGen Avatar V (auto-rotated look), Remotion-rendered motion-graphic b-roll + transparent avatar overlays (HTML/GSAP fallback), ffmpeg compositing. Trigger on "make this video", "turn this script into a reel/short/vertical video", "make a social video from this script", "video from this script for <brand>".
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, Agent, TodoWrite
---

# Social Media Video (vertical talking-head)

Turn a script into a finished **9:16 talking-head social video, ~45-60s**: your AI twin
presenting to camera, full-screen motion-graphic b-roll cutaways with a circular PiP of
him, karaoke captions the whole way through, an optional brand watermark, a CTA card to
close, a **subtle tense background music bed**, and **sound effects timed to the on-screen
motion**. It works for ANY brand or topic. See `projects/example/` for the input format
(script + brand + b-roll content).

This skill is the operator. The reusable machinery is a spec-driven engine; your job is to
scaffold one project, set the brand, plan the timeline, fan out the b-roll authoring,
generate the audio (a subtle music bed + well-timed SFX), and compose. **Read this whole
file before starting**, then work the steps.

## Safe zone & legibility (NON-NEGOTIABLE — every scene, overlay, caption, and the CTA)

SAFE ZONE: All text and key content must stay within the safe zone — at least 150px from the top (platform search bars, status bar) and 170px from the bottom (navigation buttons, swipe-up UI). Side margins: 60px minimum. Nothing important should touch the edges. MINIMUM FONT SIZES: Headlines 56px+, body/subtitles 36px+, labels/small text 28px absolute minimum. Nothing under 28px — it’s unreadable on mobile.

The Remotion templates, captions, and CTA card are built to these bounds; if you author a
custom scene or change any text size, keep it inside these limits. This is verified as a final
quality check in step 9.

## Where the engine lives

`<ENGINE_ROOT>\` (call it the engine root). If
that path is missing, find it: `Glob` for `**/scripts/render_avatar.py`. **All pipeline
commands run from the engine root.** It holds `RUNBOOK.md`, `scripts/` (the pipeline +
`brandlib.py`), `brand/` (your brand logo assets (optional)), `lib/` (gsap + scene template),
`remotion/` (the Remotion template project — default b-roll engine), `config/`
(`settings.json` voice/motion, `avatars.json` look pool, `rotation_state.json`,
`brand_default.json`, `brand_default.json`), and `projects/<slug>/` (one per video).

Requires env vars `HEYGEN_API_KEY` and `ELEVENLABS_API_KEY`, plus `ffmpeg`/`ffprobe`,
Python with `playwright` + `pillow`, and cached Chromium. Verify quickly; don't reinstall.

The presenter is **your AI twin + voice** (HeyGen Avatar V, auto-rotated look; voice from
`config/settings.json`) on every video by default, regardless of brand. The brand only
changes the on-screen styling (logo, colors, CTA), not who is on camera.

## Inputs the user gives you

- **Script** (required): the spoken VO, any topic/brand. Aim for ~110-150 words ≈ 45-60s;
  if much longer/shorter, trim or flag it so the video lands in range.
- **Brand guide** (optional): a logo, hex colors, font, brand name — as a file (png/svg/
  docx/pdf), a URL, or pasted text. If given, the video uses it (see Brand below).
- **Stage direction** (optional): tone/pacing/what to emphasize. Fold into VO cleanup,
  spec timing, and b-roll direction.
- **B-roll notes** (optional): what each cutaway shows. If absent, design 3-4 cutaways
  yourself from the script beats (3-4 is the sweet spot for a ~45-60s video).

## The pipeline (run every step from the engine root)

Track these with TodoWrite. Each script takes `<slug>`.

### 0. Scaffold + set the brand + clean the script
- **Record the launch directory FIRST** = the folder the skill was invoked from (your
  working directory at invocation, i.e. wherever the user is working). Capture it now,
  before any `cd` into the engine, because that is where the finished video is delivered in
  step 9. The engine's `projects/<slug>/` is only the internal workspace; the deliverable
  belongs to the launch folder and is NEVER left only inside the engine. If the skill was
  launched from inside the engine root itself, then the launch directory simply IS the
  engine root, and that is fine, deliver there.
- Pick a short kebab-case `<slug>`. Create `projects/<slug>/`, save the spoken VO to
  `script.txt` and any b-roll notes to `broll-notes.md`. Make `projects/<slug>/broll/` and
  copy `lib/gsap.min.js` into it.
- **Write `projects/<slug>/brand.json`** (see Brand below): from the brand guide if given,
  else the no-logo default. Always set the CTA `headline`/`sub` from the script's closing
  call to action (e.g. "book a free call" -> headline "BOOK YOUR FREE CALL", sub "Tap the
  link below"; "DM me" -> "SEND ME A DM", "Link in bio").
- **Clean `script.txt` to tight ad copy:** outcome-first, short active sentences, **NO em
  dashes** (use commas/periods), no fabricated stats. Honor any brand voice rules from the
  guide. Only the spoken words go in `script.txt` (no on-screen-text or b-roll bullets).

### 1. VO  →  `python scripts/gen_vo.py <slug>`  → `vo.mp3`. Note the printed duration; if it
is outside ~45-60s, adjust `script.txt` and re-run.

### 2. Transcribe  →  `python scripts/transcribe.py <slug>`  → `words.json` (word timings).

### 3. Render the avatar — START IT NOW, IN THE BACKGROUND (long pole, ~5 min)
`python scripts/render_avatar.py <slug>` → `talking_head.mp4` via HeyGen Avatar V. It
auto-rotates the look pool (each video a different look) and falls back to the configured
default look if one is ineligible. Run it with `run_in_background: true` right after
step 2 so it renders while you write `spec.json` and author the b-roll. (`--look <id>`
forces one.)

### 4. Plan the timeline → write `projects/<slug>/spec.json`
Read `words.json` and map each b-roll cutaway to the moment its line is spoken (the creative
core; it drives captions, PiP, cutaways, and the CTA together).
```json
{ "duration": 46.38, "cta_start": 38.98, "avatar_crop_x": 1420,
  "brolls": [ {"file":"scene1.mp4","start":11.9,"dur":6.4,"engine":"remotion","template":"cursor-demo"}, ... ],
  "overlay": {"file":"overlay.mov","segments":[{"fromMs":2000,"toMs":8000,"step":"01","title":"Hook line","badge":"Why it matters"}]},
  "music": {"file":"music.mp3","vol":0.13},
  "sfx": [ {"file":"sfx/alarm_boom.mp3","t":14.4,"vol":0.30}, ... ] }
```
- `duration` = total VO length; `cta_start` ≈ when the closing CTA line begins.
- Rhythm: open ~10-12s on the avatar (hook on his face), then alternate avatar/b-roll;
  problem-beats early, solution-beats late. For contiguous cutaways, make one end exactly
  where the next begins to avoid a <0.3s avatar flash. `avatar_crop_x` is set in step 6a.
- **4-SECOND MOTION RULE (NON-NEGOTIABLE).** The video must NEVER go more than 4 seconds
  without a new motion event — a b-roll cutaway, a transparent avatar-overlay segment (step
  5b), or a transition. Karaoke captions alone do NOT count. After you set `brolls`, list
  every motion onset (each cutaway `start`, each cutaway end, each `overlay.segments[].fromMs`,
  and `cta_start`); if any two consecutive onsets are >4s apart, fill the gap with an
  avatar-overlay segment (or a cutaway) until no gap exceeds 4s. Talking-head stretches —
  especially the opening before the first cutaway and any avatar beat between cutaways — are
  where this is violated; cover them. Every overlay/graphic you add MUST be relevant to the
  exact words being spoken under it (pull the phrase from `words.json` for that window).
- Captions auto-cover the whole timeline (step 7); the PiP auto-shows during b-roll.
- Each cutaway is a **Remotion template** (tag it `"engine":"remotion","template":"<id>"`,
  step 5). `overlay` (optional) layers transparent motion graphics over the talking head on
  beats that are NOT cutaways (step 5b); omit it for a plain video.
- `music` + `sfx` are optional and authored in step 7b (`make_final` mixes them under the
  VO). You set the b-roll `start` times now; the SFX `t` times are derived in step 7b from
  each scene's GSAP timeline.

### 5. Author + render each b-roll cutaway — Remotion is the DEFAULT
For each cutaway pick a **template** (`cursor-demo`, `reviews`, `data-viz`, `kinetic-title`,
`big-stat`, `quote`, or the richer scene templates `social-feed`, `task-overload`,
`content-calendar`, `lead-inbox`), write its content to `projects/<slug>/remotion/<scene>.json`
and tag it in `spec.brolls[]`. Then render — **`--all` is the fast default: it bundles the
Remotion project ONCE and renders every remotion broll, instead of re-bundling per scene:**
```
python scripts/render_remotion.py <slug> --all                                # all remotion brolls (fast)
python scripts/render_remotion.py <slug> <scene> --dur <dur> --template <id>  # or one scene
```
→ `broll/<scene>.mp4` (exact-length, on-brand). After rendering it auto-kills only its leftover
**headless** Chrome (never your real browser) so the compose never stalls. **Read
`references/remotion-scene-contract.md`**
for each template's content schema + rules — brand colors/font come from `brand.json`
automatically (no hardcoded palette). Tag each in `spec.brolls[]` with
`"engine":"remotion","template":"<id>"`. Auto-source content first: `scripts/shoot_url.py`
for screenshots, `scripts/fetch_reviews.py` for reviews — but anything you drop in
`projects/<slug>/assets/` or `remotion/<scene>.json` wins. Fan out one subagent per scene;
each renders itself, then extract a frame and LOOK at it for quality + on-brand styling.
- **Fallback (bespoke scene only):** if no template fits, author an HTML/GSAP scene per
  `references/broll-scene-contract.md` and capture with
  `python scripts/capture_scene.py projects/<slug>/broll/<scene>.html projects/<slug>/broll/<scene>.mp4 --dur <dur>`
  (omit `engine` in spec, or set `"engine":"gsap"`).

### 5b. Avatar overlays — transparent motion graphics over the talking head (auto when it fits)
When a talking beat is better kept on the presenter's face than cut away (a hook, a key point, a
"step 01/02/03" structure), add overlay graphics instead of a cutaway. Author
`spec["overlay"].segments` (each `{fromMs,toMs,step,title,badge}`; `step` = "01" big number or
a short word), then:
```
python scripts/render_remotion.py <slug> overlay --transparent   # → overlay.mov (alpha)
python scripts/check_overlay.py <slug>                            # must PASS
```
Segments MUST be disjoint from every cutaway (the checker enforces a ≥0.2s gap) and the
overlay carries **no captions** (those stay ASS-only, no duplication). `make_final`
composites `overlay.mov` automatically. Overlays are optional — skip for a plain video.

### 6. Frame the avatar — main crop AND the PiP (after the render finishes)
Two INDEPENDENT framings, both set by LOOKING at a frame (each look frames the presenter
differently — verify, don't trust defaults).

**6a. Main crop (`avatar_crop_x`).** The 16:9 avatar becomes a 1080-wide vertical crop.
Pick the x where the face is centered with headroom and gesture/shoulders at the bottom:
```
ffmpeg -y -ss 2 -i talking_head.mp4 -vf "scale=-2:1920,crop=1080:1920:1420:0" -frames:v 1 _qc/crop.png
```
Reference: a tight close-up look may need ~1420; a wider/desk look ~1030; 1166 = center. Update `spec.json`.

**6b. PiP framing (`pip` in spec.json) — DO NOT SKIP.** The circular PiP during b-roll must
read as the presenter head-and-shoulders, CENTERED, at a consistent zoom on every video. It is its
own face-centered crop of the raw avatar (independent of `avatar_crop_x`):
```
python scripts/preview_pip.py <slug>                        # proposes a default
python scripts/preview_pip.py <slug> --cx <px> --cy <px> --size <px>
```
LOOK at `projects/<slug>/_pip/preview.png` (the actual circle) and `_pip/grid.png` (raw
frame + 100px grid + crosshair). Put `cx,cy` on the bridge of the nose; pick `size` so the
square runs from a little above the hair to mid-chest. Re-run until centered. Close-up looks
need a LARGE `size` (~680-715, capped at 720); wider looks ~520-560. Always eyeball it.

### 7. Captions  →  `python scripts/make_captions.py <slug>`  → `captions.ass`
Karaoke captions over the ENTIRE video (every word, the active word in the **brand accent
color**), anchored above the bottom-left PiP and lifted above the CTA card so neither covers
a word. Automatic; reads colors from `brand.json`.

### 7b. Audio — subtle background music + timed SFX (DEFAULT; `make_final` mixes them)
The finished video carries a quiet music bed plus sound effects that hit on the on-screen
motion. Both are ON by default; skip only if the user asks for no music/SFX.
- **Music** (run any time after the VO; quick): `python scripts/gen_music.py <slug>` →
  `music.mp3`, length auto-matched to the VO. It is an UNDERSTATED, melodic-but-smooth
  background bed (drop a custom prompt in `<slug>/music_prompt.txt` to override). Keep it
  quiet: `make_final` mixes it at `spec["music"].vol` (default **0.13**) under the VO with a
  fade in/out. Above ~0.16 it starts competing with the voice. If the user says "too loud"
  lower the vol; if "doesn't sound like music" re-run `gen_music` (a new track), don't just
  raise the level.
- **SFX library:** `python scripts/gen_sfx.py <slug>` → `sfx/*.mp3` (whoosh_impact,
  deep_boom, alarm_boom, drain_whoosh, swipe, click, success, notif, pop).
- **Place only where it MAKES SENSE** — one SFX per real motion/meaning beat, never on every
  frame: a mockup/alarm reveal (alarm_boom), visitors/things draining away (drain_whoosh), a
  before→after or transition wipe (swipe), a cursor click (click), a success/lead/“scheduled”
  toast (success), a phone notification (notif), the CTA card appearing (whoosh_impact or
  swipe). Add each as `{file,t,vol}` to `spec["sfx"]`, SFX vol ~**0.26-0.36**.
- **Timing comes from the b-roll, not guesses.** For each cutaway, READ its
  `broll/<scene>.html` GSAP timeline, take the event's position-in-scene, and add the scene's
  `start` from `spec` → that is the SFX `t` (e.g. a headline swap at +3.45s in a scene
  starting at 11.0 → `t`=14.45).
- **ALWAYS verify timing:** `python scripts/check_sfx.py <slug>` prints the peak level in a
  window at each placement (should be clearly audible) and silence (~ -90 dB) in the gaps, so
  every effect provably hits on time and nothing fires early/late. Fix any `t` and re-check
  before composing.

### 8. Compose  →  `python scripts/make_final.py <slug>`  → `projects/<slug>/final.mp4`
Full-bleed avatar + cutaways + circular PiP (accent ring) + optional transparent avatar
overlay (`spec.overlay`) + brand CTA card + brand watermark (only if the brand has a logo) +
burned captions, and it **mixes the audio**: VO + the
subtle `music` bed + the timed `sfx` from `spec.json` (limiter on the master; falls back to
VO-only if neither is set). 1080x1920, 30fps, ~14-22 MB. It prints the brand, logo, and the
`music=`/`sfx=` counts. This `projects/<slug>/final.mp4` is the engine-internal working
master; the user-facing deliverable is the copy placed in the launch directory in step 9.

### 9. QC, then report
Extract frames across the timeline and LOOK: open (avatar + caption), each cutaway (PiP not
covering words, on-brand), the CTA card (correct logo/wordmark or none, accent pill,
chevron, caption above it). Confirm 1080x1920 + audio (`ffprobe`).
- **Safe-zone + legibility check (REQUIRED).** On those frames confirm EVERY headline, label,
  caption, and the CTA stays inside the safe zone — ≥150px from top, ≥170px from bottom, ≥60px
  side margins, nothing touching the edges — and that no text is under 28px (headlines 56px+,
  body/subtitles 36px+). Fix any scene/overlay that violates it (edit the content/scene and
  re-render that piece) and re-run `make_final.py` before delivering. If you added SFX, confirm
timing once more with `scripts/check_sfx.py`, and that the music sits quietly under the VO
(`volumedetect` mean should rise only a few dB vs the VO-only level). Clean up temp QC
frames, `_pip/`, the Playwright `broll/_vid_*` dirs, and any `_gen*.py` / `_*.txt` scratch.
- **Deliver the video to the launch directory (REQUIRED).** Copy the master out to the
  folder the skill was launched from (recorded in step 0), naming it `<slug>.mp4`:
  `cp "projects/<slug>/final.mp4" "<launch-dir>/<slug>.mp4"`. That copy in the launch folder
  is THE deliverable; `projects/<slug>/final.mp4` stays in the engine as the internal master.
  Always do this, even when the launch directory happens to be the engine root. Never send
  the deliverable to, or leave it only inside, an engine `projects/` folder when the skill
  was not launched there.
- Report the **launch-directory path** (`<launch-dir>/<slug>.mp4`) as the output, plus the
  duration and which avatar look ran.

## Brand (`projects/<slug>/brand.json`)

Drives accent color (captions active word, PiP ring, CTA pill + chevron), the CTA card
(wordmark / logo / button text / colors), and the corner watermark (shown ONLY if a logo is
present). Schema:
```json
{ "name": "Acme",                 // or null
  "wordmark": ["AC","ME"],        // 2 parts = two-tone (part0 accent, part1 text); a string = one tone; null = none
  "logo": "projects/<slug>/logo.png",  // keyed PNG (white -> transparent); null = no logo + no watermark
  "colors": { "accent":"#3D7BC7","accent2":"#6EA9EC","dark_bg":"#0B0F17","card":"#24272E",
              "mist":"#EAF1FB","text":"#FFFFFF","ink":"#14161A" },
  "font": "Arial",
  "cta": { "headline":"BOOK YOUR FREE CALL", "sub":"Tap the link below" } }
```
- **Brand guide given:** pull the primary/accent hex colors, the logo, the font, and the
  brand name into `brand.json`. For the logo, save a clean mark to `projects/<slug>/logo.png`
  (if it sits on a white box, key white to transparent like a keyed PNG mark)
  and point `logo` at it. Pick `accent` as the brand's primary punch color; keep a dark
  `dark_bg`/`card` for contrast (a brand's light palette still needs dark cards so white
  captions read). Font only if it is installed on the machine, else leave "Arial".
- **No brand guide:** copy `config/brand_default.json` to the project (no logo, no wordmark,
  the premium default palette) and just set the `cta` from the script. The result has
  the same look, minus any logo/watermark.
- **your brand videos:** copy `config/brand_default.json` (logo + YOUR·BRAND wordmark + blue
  palette + "BOOK YOUR FREE CALL").
- If a project has no `brand.json`, the pipeline falls back to the default brand.

## Locked style — keep every video consistent
- 9:16 1080x1920, 30fps, ~14 Mbps, ~45-60s.
- Full-bleed avatar base; b-roll = full cutaways with a circular ring PiP, bottom-left,
  always head-and-shoulders and CENTERED on the face (step 6b); 0.25s cross dissolves.
- Karaoke captions throughout, brand accent active word, positioned so the PiP and CTA card
  never cover them.
- **Never >4s without motion:** a new motion event (cutaway, avatar-overlay segment, or
  transition) lands at least every 4 seconds — no bare talking-head stretch longer than that.
  Captions don't count. Fill gaps (esp. the opening and avatar beats between cutaways) with
  relevant avatar-overlays whose text matches the words spoken under them (see step 4).
- CTA card to close (~7s): brand logo/wordmark (or none) + accent CTA pill + sub + chevron.
  Brand watermark top-left only when the brand has a logo.
- Audio: VO on top, a **subtle** tense music bed underneath (~0.13, never competing with the
  voice), and **sparse SFX** that hit exactly on the on-screen motion (verified, ~0.26-0.36).
- Colors, logo, font all come from `brand.json`. No em dashes. Outcome-first voice.

## Avatars & voice
Looks rotate automatically (`config/avatars.json` + `rotation_state.json`). Voice + motion
prompt from `config/settings.json`. Refresh the look pool with
`python scripts/build_avatar_pool.py` if HeyGen looks change.

## Notes & gotchas
- Render the avatar in the background early; author b-roll + write spec.json while it runs.
  Generate `music.mp3` and the `sfx/` library in parallel too (both are quick ElevenLabs calls).
- B-roll + avatar overlays are **Remotion** (`scripts/render_remotion.py`; templates + rules
  in `references/remotion-scene-contract.md`); the GSAP `capture_scene.py` path is the
  fallback (deterministic scene, single paused `window.__tl`). **Never launch Remotion
  Studio** — the skill renders headlessly. On this Windows-on-ARM machine the wrapper renders
  via a portable x64 Node (`<x64-node-dir>`) + system Chrome automatically.
- SFX timing MUST come from the scene's GSAP `window.__tl` positions (+ the scene `start`),
  never eyeballed; always confirm with `check_sfx.py`. Re-timing or re-leveling music/SFX is
  just editing `spec.json` and re-running `make_final.py` (no re-gen needed).
- To re-time or re-brand, edit `spec.json` / `brand.json` and re-run `make_captions.py` +
  `make_final.py` (fast; no re-render of VO/avatar/b-roll).
- OPTIONAL "punch-in" intro (not default): a fast face→full-frame zoom-out in the first
  ~0.5s with a radial speed-blur on the borders + a `deep_boom`/`whoosh_impact` hit. It's a
  ffmpeg post-effect on `final.mp4` (`zoompan` ease-out from ~2x to 1x centered on the face,
  a blurred + radial-alpha-masked overlay that fades by ~0.45s, and an extra boom in the
  audio mix). Add only when the user asks for a zoom/punch intro.
