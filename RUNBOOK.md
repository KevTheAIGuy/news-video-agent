# Social Media Video Engine — Runbook

Drop in a script (+ optional brand guide / stage direction / b-roll notes) → get a finished,
branded **9:16 talking-head social video (~45-60s)**: your AI twin presenting to camera,
full-screen motion-graphic b-roll cutaways with a circular PiP of him, karaoke captions the
whole way through, an optional brand watermark, a CTA card to close, a **subtle background
music bed**, and **sound effects timed to the on-screen motion**. Works for ANY brand or
topic. Each video rotates to a different Avatar-V look.

**The operator docs are the Claude Code skills in `claude-skill/`** (`shorts-video` for a
topic, `social-media-video` for a finished script); they drive this engine end to end. This
runbook is the engine reference. The engine root is the repo root.
**All pipeline commands run from the engine root.**

Requires env vars `HEYGEN_API_KEY` and `ELEVENLABS_API_KEY` (and `APIFY_API_TOKEN` for the
reviews scraper), plus `ffmpeg`/`ffprobe`, Python (with `playwright` + `pillow`), and cached
Chromium. The presenter is always **your AI twin + voice** (HeyGen); the brand
only changes the on-screen styling (logo, colors, CTA), not who is on camera.

## Two routes

**Current default for new 9:16 shorts: the short kit (`short-kit/`).** One HeyGen Avatar 6
take, cut out locally, composited full-width over designed walls, every reveal landing on a
measured word. `short-kit/README.md` covers it end to end. It reuses this engine's
`gen_vo.py` (narration), `transcribe.py` (word timings) and `gen_sfx.py` / `gen_music.py`.

**Classic route (this runbook):** a talking head with HyperFrames template cutaways, a
circular PiP, karaoke ASS captions and a CTA card, composed by `make_final.py`. Still
supported, and still the quickest path from a supplied script.

## Branding
Each project has a `brand.json` (name, wordmark, logo, colors, font, cta) read by
`brandlib.py`; `make_captions.py` (accent active word), `make_final.py` (CTA card, accent
ring, watermark), and `render_hyperframes.py` (template colors + font) all use it. No `brand.json`
→ falls back to `config/brand_default.json`. No brand guide for a video → copy
`config/brand_default.json` (no logo/watermark, premium palette). A logo present → corner
watermark shown; absent → no watermark. Schema:
```json
{ "name": "Acme",                 // or null
  "wordmark": ["AC","ME"],        // 2 parts = two-tone (part0 accent, part1 text); string = one tone; null = none
  "logo": "projects/<slug>/logo.png",  // keyed PNG (white -> transparent); null = no logo + no watermark
  "colors": { "accent":"#3D7BC7","accent2":"#6EA9EC","dark_bg":"#0B0F17","card":"#24272E",
              "mist":"#EAF1FB","text":"#FFFFFF","ink":"#14161A" },
  "font": "Arial",
  "cta": { "headline":"BOOK YOUR FREE CALL", "sub":"Tap the link below" } }
```
Always set the CTA `headline`/`sub` from the script's closing call to action. Font only if it
is installed on the machine, else leave "Arial" (a real system font in the render Chrome).

## Folder layout
```
news-video-agent/
  RUNBOOK.md              <- this file (engine reference; the skill is the operator doc)
  brand/                  <- your own logo (optional) — shared
  lib/                    <- gsap.min.js, scene_template.html — shared (GSAP fallback path)
  hyperframes/            <- HyperFrames template project (DEFAULT b-roll + overlay engine)
    templates/*.html      <- cursor-demo, reviews, data-viz, kinetic-title, big-stat, quote,
                             avatar-overlay, social-feed, task-overload, content-calendar, lead-inbox
    lib/hf.js             <- brand binding, SAFE zone, countUp, deterministic rand
  config/
    settings.json         <- voice id, motion prompt, fallback avatar
    avatars.json          <- Avatar-V-eligible look pool (rotation)
    rotation_state.json   <- last avatar index used
    brand_default.json    <- no-logo premium preset (copy it to make your own preset)
  scripts/                <- the pipeline (below) + brandlib.py + build_avatar_pool.py
  projects/<slug>/        <- ONE folder per video (internal workspace)
    script.txt            <- INPUT: the spoken VO script (plain text, no on-screen text)
    broll-notes.md        <- INPUT: what each cutaway shows + which line
    brand.json            <- this video's brand
    spec.json             <- timeline (b-roll, overlay, music, sfx, cta_start, duration, crops)
    scenes/<scene>.json   <- per-cutaway content for HyperFrames templates
    assets/               <- screenshots/images a template references by basename
    vo.mp3 words.json talking_head.mp4 music.mp3 sfx/*.mp3
    broll/*.mp4 overlay.mov captions.ass final.mp4
```
The user-facing deliverable is a copy of `final.mp4` placed in the **launch directory** (step
9). `projects/<slug>/final.mp4` is only the engine-internal master.

**Keep the engine lean (`scripts/slim_projects.py`).** Each run leaves heavy, fully
regenerable intermediates in its project folder. To reclaim space without losing anything,
run `python scripts/slim_projects.py` (dry-run) then `--apply`. It drops ONLY the
regenerable AV (`talking_head.mp4`, `vo.mp3`, `music.mp3`, `overlay.mov`, `captions.ass`,
`broll/*.mp4`, `sfx/`, render scratch) and ALWAYS keeps `final.mp4` plus every authored
source (`script.txt`, `spec.json`, `brand.json`, `broll-notes.md`, `words.json`,
`scenes/*.json`). It never deletes a project folder or a source file, and it skips
source-only projects (no `final.mp4`). Use `--keep <slug>` to leave the current build
untouched. `projects/*/hf/` (staged scene projects) and `scripts/__pycache__/` are caches — safe to delete anytime,
they regenerate on the next render.

## The pipeline (run every step from the engine root; each script takes `<slug>`)

**0. Scaffold + set brand + clean script.** Record the **launch directory** first (where the
skill was invoked — that is where the deliverable goes in step 9). Create `projects/<slug>/`,
save the spoken VO to `script.txt` and any notes to `broll-notes.md`. Make
`projects/<slug>/broll/` and copy `lib/gsap.min.js` into it. Write `projects/<slug>/brand.json`
(from the brand guide, or copy `config/brand_default.json` for no-logo); set its `cta` from the script's closing CTA. Clean
`script.txt` to tight, outcome-first ad copy, **no em dashes**, no fabricated stats, ~110-150
words ≈ 45-60s. Only spoken words go in `script.txt`.

**1. VO:** `python scripts/gen_vo.py <slug>` → `vo.mp3` (voice from `settings.json`). Note the
printed duration; if outside ~45-60s, adjust `script.txt` and re-run.

**2. Transcribe:** `python scripts/transcribe.py <slug>` → `words.json` (word timings).

**3. Render avatar — START IN BACKGROUND NOW (long pole, ~5 min).**
Two paths to the same `talking_head.mp4` (HeyGen Avatar V, auto-rotating look pool, falls back to
the configured fallback look (`fallback_look_id`) if one is ineligible; `--look <id>` forces one). **They bill
different credit pools.**

*Default — the HeyGen MCP (subscription credits):*
`python scripts/render_avatar.py <slug> --mcp-plan` uploads the VO and prints the create args.
Call `mcp__heygen__create_video_from_avatar` with exactly those args — never substitute your own
avatar, engine, or motion prompt — then `python scripts/render_avatar.py <slug> --fetch <video_id>`.

*Fallback — the API key (separate, smaller API bucket):* `python scripts/render_avatar.py <slug>`.
Use it when the `heygen` MCP is unauthenticated (headless runs) or the MCP create errors. Same
look, same engine, same output file.

Kick it off right after step 2 so it renders while you write `spec.json`, author b-roll, and
generate audio.

**4. Plan the timeline → write `spec.json`.** Read `words.json` and map each b-roll cutaway to
the moment its line is spoken (this drives captions, PiP, cutaways, and the CTA together).
```json
{ "duration": 46.38, "cta_start": 38.98, "avatar_crop_x": 1420,
  "pip": {"size":680,"x":360,"y":0},
  "brolls": [ {"file":"scene1.mp4","start":11.9,"dur":6.4,"engine":"hyperframes","template":"cursor-demo"}, ... ],
  "overlay": {"file":"overlay.mov","segments":[{"fromMs":2000,"toMs":8000,"step":"01","title":"Hook line","badge":"Why it matters"}]},
  "music": {"file":"music.mp3","vol":0.13},
  "sfx": [ {"file":"sfx/alarm_boom.mp3","t":14.4,"vol":0.30}, ... ] }
```
- `duration` = total VO length (last word end); `cta_start` ≈ when the closing CTA line begins.
- Rhythm: open ~10-12s on the avatar (hook on his face), then alternate avatar/b-roll;
  problem-beats early, solution-beats late. For contiguous cutaways make one end exactly where
  the next begins (avoids a <0.3s avatar flash). 3-4 cutaways is the sweet spot for ~45-60s.
- Captions auto-cover the whole timeline (step 7); PiP auto-shows during b-roll.
- `avatar_crop_x` set in 6a, `pip` set in 6b. `overlay`/`music`/`sfx` are optional (steps 5b/7b).

**5. Author + render each b-roll cutaway — HyperFrames is the DEFAULT.** For each cutaway pick a
**template** (`cursor-demo`, `reviews`, `data-viz`, `kinetic-title`, `big-stat`, `quote`, plus
the richer scene templates `social-feed`, `task-overload`, `content-calendar`, `lead-inbox`),
write its content to `projects/<slug>/scenes/<scene>.json` and tag it in `spec.brolls[]` with
`"engine":"hyperframes","template":"<id>"`. Then render — **batch is the fast default once the
brolls are in spec.json:**
```
python scripts/render_hyperframes.py <slug> --all                                   # all brolls at once
python scripts/render_hyperframes.py <slug> <scene> --dur <dur> --template <id>     # or one scene
```
→ `broll/<scene>.mp4` (opaque, 1080x1920@30, exact length, on-brand from `brand.json`). Add
`--quality draft` while iterating, then re-render at the default `standard` before composing.
Template content schemas + rules live in the skill's `references/hyperframes-scene-contract.md`.
Auto-source content first (`scripts/shoot_url.py <url>
projects/<slug>/assets/<name>.png [--scroll N] [--full]` for screenshots; `scripts/fetch_reviews.py
<slug> "<maps-url>" [--max 3]` for reviews) — but anything you drop in `assets/` or
`scenes/<scene>.json` wins. Extract a frame from each scene and LOOK at it for quality +
on-brand styling.
- **Fallback (bespoke scene only):** if no template fits, author an HTML/GSAP scene per the
  skill's `references/broll-scene-contract.md` (one paused `window.__tl`, deterministic) and
  capture with `python scripts/capture_scene.py projects/<slug>/broll/<scene>.html projects/<slug>/broll/<scene>.mp4 --dur <dur>`
  (omit `engine` in spec, or set `"engine":"gsap"`).

**5b. Avatar overlays — transparent motion graphics over the talking head (optional).** When a
talking beat is better kept on the presenter's face than cut away (a hook, a key point, a step
01/02/03 structure), add overlay graphics. Author `spec["overlay"].segments` (each
`{fromMs,toMs,step,title,badge}`; `step` = "01" big number or a short word), then:
```
python scripts/render_hyperframes.py <slug> overlay --transparent   # → overlay.mov (alpha; --dur defaults to talking_head length)
python scripts/check_overlay.py <slug>                            # must PASS
```
Segments MUST be disjoint from every cutaway window (the checker enforces a ≥0.2s gap) and the
overlay carries **no captions** (those stay ASS-only — no duplication). `make_final.py`
composites `overlay.mov` automatically when `spec.overlay.file` is present.

**6. Frame the avatar — main crop AND the PiP (after the render finishes).** Two INDEPENDENT
framings, both set by LOOKING at a frame (each look frames the presenter differently).
- **6a. Main crop (`avatar_crop_x`):** the 16:9 avatar becomes a 1080-wide vertical crop. Pick
  the x where the face is centered with headroom and gesture/shoulders at the bottom:
  `ffmpeg -y -ss 2 -i talking_head.mp4 -vf "scale=-2:1920,crop=1080:1920:1420:0" -frames:v 1 _qc/crop.png`.
  Typical values: 1166 = center; a presenter framed off-center needs a few hundred px either way. Update `spec.json`.
- **6b. PiP framing (`pip`) — DO NOT SKIP:** the circular PiP during b-roll must read as the presenter
  head-and-shoulders, CENTERED, at a consistent zoom on every video — its own face-centered
  crop of the RAW avatar (independent of `avatar_crop_x`).
  `python scripts/preview_pip.py <slug> [--cx <px> --cy <px> --size <px>]`. LOOK at
  `_pip/preview.png` (the actual circle) and `_pip/grid.png` (raw frame + 100px grid +
  crosshair). Put `cx,cy` on the bridge of the nose; pick `size` so the square runs from a
  little above the hair to mid-chest. Close-up looks need a LARGE `size` (~680-715, max 720);
  wider looks ~520-560. Re-run until centered.

**7. Captions:** `python scripts/make_captions.py <slug>` → `captions.ass`. Karaoke over the
ENTIRE video (every word, active word in the **brand accent color**), anchored above the
bottom-left PiP and lifted above the CTA card so neither covers a word. Automatic; reads colors
from `brand.json`.

**7b. Audio — subtle background music + timed SFX (DEFAULT; `make_final` mixes them).** Both ON
by default; skip only if the user asks for no music/SFX.
- **Music:** `python scripts/gen_music.py <slug>` → `music.mp3` (length auto-matched to the VO).
  An UNDERSTATED, melodic-but-smooth background bed (drop a custom prompt in
  `<slug>/music_prompt.txt` to override). `make_final` mixes it at `spec["music"].vol` (default
  **0.13**) under the VO with a fade in/out. Above ~0.16 it competes with the voice. If "too
  loud" lower the vol; if "doesn't sound like music" re-run `gen_music` (don't just raise it).
- **SFX library:** `python scripts/gen_sfx.py <slug>` → `sfx/*.mp3` (`whoosh_impact`,
  `deep_boom`, `alarm_boom`, `drain_whoosh`, `swipe`, `click`, `success`, `notif`, `pop`).
- **Place only where it MAKES SENSE** — one SFX per real motion/meaning beat, never on every
  frame (mockup/alarm reveal → `alarm_boom`; things draining away → `drain_whoosh`; a
  before→after wipe → `swipe`; a cursor click → `click`; a success/lead toast → `success`; a
  phone notification → `notif`; the CTA card appearing → `whoosh_impact`/`swipe`). Add each as
  `{file,t,vol}` to `spec["sfx"]`, SFX vol ~**0.26-0.36**.
- **Timing comes from the b-roll, not guesses:** for each cutaway READ its scene timeline (GSAP
  `broll/<scene>.html` `window.__tl`, or the HyperFrames template's `*At` beat keys), take the event's
  position-in-scene, and add the scene's `start` from `spec` → that is the SFX `t`.
- **ALWAYS verify:** `python scripts/check_sfx.py <slug>` prints the peak level in a window at
  each placement (should be clearly audible) and silence (~-90 dB) in the gaps, so every effect
  provably hits on time. Fix any `t` and re-check before composing. Re-timing/re-leveling
  music/SFX is just editing `spec.json` and re-running `make_final.py` (no re-gen needed).

**8. Compose:** `python scripts/make_final.py <slug>` → `projects/<slug>/final.mp4`. Full-bleed
avatar + cutaways (0.25s cross dissolves) + circular accent-ring PiP + optional transparent
avatar overlay (`spec.overlay`) + brand CTA card + brand watermark (only if the brand has a
logo) + burned captions, and it **mixes the audio**: VO + the subtle `music` bed + the timed
`sfx` from `spec.json` (limiter on the master; falls back to VO-only if neither is set).
1080x1920, 30fps, ~14 Mbps, ~14-22 MB. Prints the brand, logo, and `music=`/`sfx=` counts.

**9. QC, then report.** Extract frames across the timeline and LOOK: open (avatar + caption),
each cutaway (PiP not covering words, on-brand), the CTA card (correct logo/wordmark or none,
accent pill, chevron, caption above it). Confirm 1080x1920 + audio (`ffprobe`).
- **Safe-zone + legibility check (REQUIRED):** on those frames confirm EVERY headline, label,
  caption, and the CTA stays inside the safe zone (≥150px top, ≥170px bottom, ≥60px sides,
  nothing touching the edges) and no text is under 28px (headlines 56px+, body 36px+). Fix any
  violating scene/overlay (edit content + re-render that piece) and re-run `make_final.py`. If
  you added SFX, confirm timing once more with `check_sfx.py`, and that the music sits quietly
  under the VO. Clean up temp QC frames, `_pip/`, the Playwright `broll/_vid_*` dirs, and any
  `_gen*.py` / `_*.txt` scratch.
- **Deliver to the `Final Videos/` folder (REQUIRED):** every finished video goes in ONE place
  — a `Final Videos/` folder in the launch directory (step 0; create if missing) — named
  **`<Title> - final.mp4`**, where `<Title>` is a short human-readable Title-Case name from the
  video's topic/hook (e.g. "Out of Sight, Out of Business"), NOT the kebab slug:
  `mkdir -p "<launch-dir>/Final Videos" && cp "projects/<slug>/final.mp4" "<launch-dir>/Final Videos/<Title> - final.mp4"`.
  That copy IS the deliverable; `projects/<slug>/final.mp4` stays in the engine as the internal
  master. Always do this, even when the launch directory is the engine root. If that title file
  already exists (a new version of the same topic), add a distinguisher (`<Title> (v2) - final.mp4`)
  so nothing is overwritten.
- Report the delivered path (`<launch-dir>/Final Videos/<Title> - final.mp4`), the duration, and
  which avatar look ran.

## Locked style (keep every video consistent)
- 9:16 1080x1920, 30fps, ~14 Mbps, ~45-60s.
- Full-bleed avatar base; b-roll = full cutaways with a circular accent-ring PiP, bottom-left,
  always head-and-shoulders + face-CENTERED (set via `preview_pip`); 0.25s cross dissolves.
- Karaoke captions over the whole video (brand-accent active word), positioned so the PiP and
  CTA card never cover them.
- CTA card to close (~7s): brand logo/wordmark (or none) + accent CTA pill + sub + chevron.
  Brand watermark top-left only when the brand has a logo.
- Audio: VO on top, a **subtle** music bed underneath (~0.13, never competing with the voice),
  and **sparse SFX** that hit exactly on the on-screen motion (verified, ~0.26-0.36).
- Colors / logo / font / CTA all from `brand.json`. No em dashes. Outcome-first voice.

## Avatars & voice
`config/avatars.json` holds your Avatar-V-eligible looks (motion looks only; non-motion
groups are excluded because Avatar V needs a motion cross-reference). Rotation advances every
render (`rotation_state.json`). Voice + `motion_prompt` come from `config/settings.json`.
Refresh the pool with `python scripts/build_avatar_pool.py` if HeyGen looks change.

## Notes & gotchas
- Render the avatar in the background early; author b-roll + write `spec.json` while it runs.
  Generate `music.mp3` and the `sfx/` library in parallel too (both quick ElevenLabs calls).
- B-roll + avatar overlays are **HyperFrames** (`scripts/render_hyperframes.py`; templates +
  rules in the skill's `references/hyperframes-scene-contract.md`); the GSAP `capture_scene.py`
  path is the fallback. It renders headlessly and runs **native arm64** — no x64-Node shim
  (that was a Remotion constraint; Remotion is retired). `npx hyperframes preview` inside
  `projects/<slug>/hf/<scene>/` gives a live scrubbable Studio for one-scene iteration.
- SFX timing MUST come from the scene timeline (+ the scene `start`), never eyeballed; always
  confirm with `check_sfx.py`.
- To re-time or re-brand, edit `spec.json` / `brand.json` and re-run `make_captions.py` +
  `make_final.py` (fast; no re-render of VO/avatar/b-roll).
- New HyperFrames template: add `hyperframes/templates/<id>.html` (copy `big-stat.html` as the
  reference) and add the id to `TEMPLATE_IDS` in `scripts/render_hyperframes.py`. Two rules that
  bite: read `HF` only from your own inline build script (external scripts run BEFORE the
  injected data block, so eager reads silently get template defaults), and register the timeline
  with the literal `window.__timelines["scene"] = tl;` (lint is static and rejects a helper).
- OPTIONAL "punch-in" intro (not default): a fast face→full-frame zoom-out in the first ~0.5s
  with a radial speed-blur on the borders + a `deep_boom`/`whoosh_impact` hit — a ffmpeg
  post-effect on `final.mp4`. Add only when the user asks for a zoom/punch intro.
