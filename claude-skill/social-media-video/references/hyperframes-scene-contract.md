# HyperFrames scene contract (DEFAULT b-roll engine)

HyperFrames is the **default** engine for b-roll cutaways and for the transparent
avatar-overlay layer. (The old `broll-scene-contract.md` HTML/GSAP + Playwright path is a
fallback for bespoke one-off scenes.) You do **not** hand-write animation code per scene —
you pick a **template**, write a small **content JSON**, and render it. Branding (colors +
font) comes from the project's `brand.json` automatically; never hardcode a palette.

Templates live at `<engine>/hyperframes/templates/<id>.html` and share
`<engine>/hyperframes/lib/hf.js`. Everything renders headlessly via
`scripts/render_hyperframes.py`. HyperFrames runs on native Node on every platform, including
Windows on ARM; no x64-Node shim is needed.

## How to author one cutaway

1. Write `projects/<slug>/scenes/<scene>.json` = the chosen template's `content` (schemas
   below). Put any images it needs in `projects/<slug>/assets/` and reference them by
   basename.
2. Render it:
   ```
   python scripts/render_hyperframes.py <slug> <scene> --dur <seconds> --template <template-id>
   ```
   → `projects/<slug>/broll/<scene>.mp4` (opaque, 1080x1920@30, exact length).
3. Add it to `spec.json` `brolls[]` with the engine tag:
   ```json
   {"file":"<scene>.mp4","start":12.0,"dur":7.0,"engine":"hyperframes","template":"cursor-demo"}
   ```
   `make_final.py` reads it like any cutaway; `engine`/`template` are just so the orchestrator
   knows how to re-render it.

**Render ALL scenes at once (the fast default once spec.json `brolls` are written):**
```
python scripts/render_hyperframes.py <slug> --all
```
Renders every `brolls[]` entry that names a `template`. Legacy specs still tagged
`"engine":"remotion"` are accepted and rendered through HyperFrames, so old projects
re-render without editing them; `"engine":"gsap"` is skipped (that is the `capture_scene.py`
fallback path).

Add `--quality draft` while iterating (much faster) and re-render at the default `standard`
before composing. `npx hyperframes preview` inside `projects/<slug>/hf/<scene>/` gives a live
scrubbable Studio on localhost:3002 if a scene needs interactive iteration.

## Templates + `content` schemas

- **cursor-demo** — animated cursor types into a field, clicks, then crossfades real
  screenshots. `{ title, fieldLabel, typedText, buttonLabel, screenshots:[basename,...], headlines:[per-shot] }`
- **reviews** — star-fill rating + sliding review cards (real reviews).
  `{ business:{name,rating,count,cityState?}, reviews:[{name,text,stars}] }`
- **data-viz** — count-up KPI + bar + donut + line (render only the keys you provide).
  `{ title, source?, kpi:{countTo,prefix,suffix,decimals,label,yoy}, bars:[{label,value}], donut:[{label,value,color?}], line:{labels:[],values:[]} }`
- **kinetic-title** — `{ kicker?, title, subtitle? }`
- **big-stat** — `{ value, prefix, suffix, decimals, label, sub? }`
- **quote** — `{ text, attribution }`
- **avatar-overlay** — transparent graphics over the talking head (see below).

Scene-style templates (richer animated b-roll; all brand-driven, safe-zone clean — key
content stays above y~1300 so the PiP + captions never collide). Good for "social
consistency / done-for-you content" pitches, reusable for any brand:
- **social-feed** — a phone feed that has gone quiet; posts dim under a dormant wash, the
  latest gets a stamp, a red alert slams in (key beat ~2.95s). `{ headline:[l1,l2],
  business:{name,handle,posts,followers,following}, stamp, alertTitle, alertSub, alertAt? }`
- **task-overload** — task chips fly in around a busy owner; a reminder card gets a stamp
  and is buried (key beat ~3.9s). `{ headlineTop, headlineMid, headlineEnd, chips:[...],
  reminderKicker, reminderTitle, stamp, stampAt? }`
- **content-calendar** — a calendar auto-fills with scheduled-post tiles + green checks, then
  a summary pill snaps up (key beat ~3.94s). `{ headlineTop, headlineEnd, calTitle, calSub,
  postCount, summary, summarySub, summaryAt? }`
- **lead-inbox** — engagement pills pop, then New-Lead DMs slide into an inbox while a
  counter ticks up (first-lead beat ~2.18s). `{ headlineAccent, headlineRest,
  counterLabel:[a,b], leads:[{initial,name,msg}], pills:[...], firstLeadAt? }`
  The `*At` keys set when the key motion lands (in seconds) — use them to drive the SFX `t`
  (scene `start` + `*At`). All four fall back to sensible default-palette defaults if `content`
  is empty.

News / explainer set (the beats a news short or a teach-y explainer needs). Same contract as
everything above: brand-driven, entrances only, safe-zone clean, and every one of them merges
your `content` over a full default object, so a missing key still renders something good.
- **headline-source** (the "here is what happened" beat). Accent kicker pill, hero headline
  rising line by line, optional dek, an accent rule that draws, then the source strip stamping
  in last. `{ kicker?, headline, dek?, source?, date? }`, kicker defaults to `BREAKING`. The
  headline auto-fits at 84 / 78 / 72px until it lands in 3 lines or fewer. The dot between
  source and date hides itself unless both are present.
- **bullet-list** (the "here are the parts" beat, revealed in sequence so nobody reads ahead).
  `{ title?, items:[string], numbered? }`. 3 to 5 items, extras are dropped. `numbered:true`
  swaps the accent squares for index numbers. Each marker snaps in 0.12s ahead of its own text,
  the last marker lands hot on accent2 and settles to accent, and a left spine keeps drawing
  down through the back half of the card.
- **versus** (the "old way against new way" beat). `{ title?, left:{label,points:[]},
  right:{label,points:[]}, verdict? }`. Left is the losing side (mist, 0.55 opacity, dash
  bullets), right is the winner (accent label, full brightness, green ticks), 2 to 4 points a
  side. Each tick lands 0.5s after its own line has finished arriving, then a winner-side glow
  rises and the verdict pill snaps in under both columns.
- **timeline** (the "where we are in this" beat). `{ title?, beats:[{label,sub?}], hereIndex? }`,
  up to 5 beats. `hereIndex` is 0-based: give it one and that node goes big with a glow ring
  expanding, the spine fills accent up to it, and every other row sits back at 0.55 opacity.
  Leave it out (or point it off the end) and you get a plain rail with every row at full
  brightness.
- **stat-compare** (the "it went from this to this" beat). `{ title?, before:{value,label,
  prefix?,suffix?}, after:{value,label,prefix?,suffix?}, delta?, decimals? }`. Dim before-number
  at 120px, a chevron that draws down, hero accent after-number at 170px, then the delta pill.
  Both numbers run through `HF.countUp` and share one `decimals`. The pill fires at 3.6s, a
  quarter-second after the after-number stops counting.
- **term-define** (the "what that word actually means" beat, for any jargon the VO drops).
  `{ kicker?, term, definition, example? }`, kicker defaults to `WHAT IT MEANS`. The term blurs
  in over an accent glow, its rule draws only after the term settles, the definition follows
  (clamped to 3 lines), and the optional example bar wipes down late so the card is still
  resolving at the end.

The four with late beats (versus, timeline, stat-compare, and term-define when you give it an
`example`) need at least 5s of `--dur` or their last move gets cut off mid-motion.

## Avatar-overlay layer (graphics over the talking head)

Use this to keep the presenter on screen while step titles / keyword badges animate on top — instead
of cutting away. Author it in `spec.json`:
```json
"overlay": { "file":"overlay.mov", "segments":[
  {"fromMs":3340,"toMs":8640,"step":"01","title":"Start tiny","badge":"One boring task"}
]}
```
Then:
```
python scripts/render_hyperframes.py <slug> overlay --transparent   # --dur defaults to talking_head length
python scripts/check_overlay.py <slug>                              # must PASS
```
Rules:
- Renders to `overlay.mov` — ProRes with a real alpha channel (`yuva444p12le`). The filename
  and format are unchanged from the old engine, so `make_final.py` needed no changes. **Use
  `mov`, not `webm`:** `--format webm` did not carry an alpha channel in testing (it came out
  `yuv420p`, which would black out the talking head).
- Each segment shows ONLY within `[fromMs,toMs)`; the layer is fully transparent elsewhere
  (verified by compositing over a solid color — the gaps are untouched).
- Segments MUST be **disjoint from every cutaway window** (the overlay sits above cutaways) —
  `check_overlay.py` enforces a ≥0.2s gap. Put overlays on talking beats, not over b-roll.
- The overlay renders **no captions** — captions stay ASS-only (`make_captions.py`), so they
  never duplicate.
- `step` can be a number ("01" → big faded number) or a short word ("WHY" → accent kicker).
- `kind:"hook"` (optional) renders that segment as a HOOK instead of a lower third: one big
  centred line at 84px in the upper middle (y 380 to 820), sitting above the face and clear of
  both the caption band and the PiP corner. `step` becomes a small accent kicker chip above it,
  an accent rule draws under it, `badge` still works below that, and the readability scrim
  becomes a soft radial pool behind the block instead of the lower-third band. It lands fast
  (fully in about 0.35s after `fromMs`), so it belongs at `fromMs: 0`, which is what stops the
  video opening on a bare talking head. A segment with **no** `kind` renders the lower third
  exactly as before, so nothing in an existing spec changes.
- `make_final.py` composites `overlay.mov` automatically when `spec.overlay.file` is present.

## Hard rules (every template)

- **Brand:** colors come from `brand.json` via `HF.C` (`accent, accent2, dark_bg, card, mist,
  text, ink`) and font from `HF.font`. Don't hardcode hex except `HF.SEMANTIC` green/red/gold.
- **Determinism:** no `Math.random()` / `Date.now()`; animation is a pure function of timeline
  position (`HF.rand(seed)` for any "random" look). Same content → same output. No `repeat: -1`.
- **Dimensions/fps:** 1080x1920 @ 30fps; duration is set exactly from `--dur` (the wrapper
  writes it into the root `data-duration`, which wins over GSAP timeline length).
- **End on a clean held state:** the scene's LAST frame should be its settled final look (no
  mid-animation pose), and templates use entrance tweens only — **no exit animations**. When
  this cutaway is immediately followed by another, `make_final.py` holds this last frame and
  cross-dissolves the next scene in over it (so the avatar never flashes between back-to-back
  cutaways) — a messy or faded-out last frame would show during that dissolve. `avatar-overlay`
  is the one legitimate exception: it must fade back to fully transparent between segments.
- **Safe zones + min fonts:** keep key content ≥150px from the top, ≥170px from the bottom,
  ≥60px side margins (nothing touching the edges). Min font sizes: headlines 56px+,
  body/subtitles 36px+, labels 28px (never under 28px). During a cutaway the circular PiP sits
  bottom-left — keep important content out of x<430 & y>1450 and out of the caption band
  (~y 1340–1440).

## Scene craft

Every one of these came out of an autopsy on a card that shipped and did not work. The reason is
the part worth keeping, so it is attached to each rule.

- **A stamp, badge, verdict word or slam lands 0.10 to 0.25s AFTER the text it refers to has
  finished appearing.** Never on the spoken word. The eye reads in reveal order, so a stamp
  fired on the audio hits while the viewer is still taking in the line it is stamping, and it
  reads as a glitch instead of a punchline. Visual reveal order beats word sync.
- **The middle of a short, roughly seconds 12 to 30 of a 45-60s piece, is where people leave.**
  Cards in that stretch have to read as evidence: a number ticking up, a bar filling, a grid
  lighting in sequence, a marker arriving on a timeline. Typography plus an icon does not hold
  that stretch, because there is nothing in it for the eye to follow.
- **Do not settle and freeze.** Something small still resolves in the last third of the card (a
  spine finishing its draw, a glow rising behind the winner). `make_final.py` holds that last
  frame while the next scene dissolves in over it, and a card that finished all its motion at
  60% reads as dead footage for the rest of its length.
- **One element at full brightness per beat.** Everything else sits quieter and never drops
  below readable (0.5 to 0.6 opacity is the floor that still holds on a phone). Two hot elements
  make the viewer pick one, and picking costs the beat.
- **No shape that does not get a word.** A divider, a chip, a ring or a glow carrying no meaning
  is decoration, and decoration is exactly what makes a card look generated.
- **Lock the token set per project:** a handful of stroke weights, five type sizes, three corner
  radii. Cards drift into looking machine-made when every decision is made locally and
  correctly, and no decision is made globally.
- **Roughly twenty on-screen words per card, labels of one or two words.** The VO carries the
  sentence, the card carries the proof, and a card that tries to carry the sentence gets read
  instead of watched.

### Transition variety

Scope, read this first: everything in this subsection is about **changes between beats INSIDE
one card**, how a card moves from its own first state to its own second state. It says nothing
about scene boundaries.

- There is already a 13-family CSS transition catalog at
  the HyperFrames skills' `references/transitions/` folder (install: `npx skills add heygen-com/hyperframes`) (3d, blur, cover, destruction,
  dissolve, distortion, grid, light, mechanical, other, push, radial, scale). Start at
  `catalog.md` and open only the family file you need. Nothing in this pipeline has ever
  referenced it, which is the whole reason every card moves the same way.
- Rotate the flavour. No two consecutive beat changes inside a card use the same one.
- Never cross-fade inside a card. A pixel is graphic or it is not, and a half-opacity pixel
  sitting between two states reads as a render fault.
- Merge a reframe and a wipe into ONE gesture on a shared symmetric ease rather than running two
  sequential moves. Two moves take twice as long and read as hesitation.
- The kit's shader transitions need an npm package that is not installed here, so stay in the
  CSS families.

**None of this touches the scene boundaries.** The 0.25s cross dissolve at the avatar-to-cutaway
boundary and the last-frame hold between contiguous cutaways are engine behaviour in
`make_final.py`. They are correct, they are not a card author's business, and they do not change.

## Content sourcing (auto, but your assets win)

- Screenshots: `python scripts/shoot_url.py <url> projects/<slug>/assets/<name>.png [--scroll N] [--full]`.
  If the file already exists it is kept (drop your own screenshot there to override).
- Reviews: `python scripts/fetch_reviews.py <slug> "<google-maps-url>" [--max 3]` writes the
  `reviews` content JSON (needs `APIFY_API_TOKEN`). If `scenes/<scene>.json` already exists
  it is kept (provide your own to override).

## Adding a brand-new template

Write `<engine>/hyperframes/templates/<id>.html` and add the id to `TEMPLATE_IDS` in
`scripts/render_hyperframes.py`. Copy `big-stat.html` as the reference implementation. The
authoring contract the wrapper depends on:

- A complete standalone HTML doc (no `<template>` wrapper) with the root div directly in
  `<body>`:
  `<div id="root" data-composition-id="scene" data-start="0" data-duration="__HF_DURATION__"
   data-width="__HF_WIDTH__" data-height="__HF_HEIGHT__" data-track-index="0">`
- The literal marker `<!--__HF_DATA__-->` in `<body>` **before** the script tags — the wrapper
  replaces it with `<script>window.__DATA = {brand, content, dur, fps, ...}</script>`.
- `<script src="gsap.min.js">` then `<script src="hf.js">` (both staged by the wrapper; never
  a CDN), then your own inline build script.
- **Read `HF` only from inside your inline build script.** The HyperFrames compiler runs
  external `<script src>` tags BEFORE the inline data block, so anything that reads
  `window.__DATA` at load time silently gets template defaults instead of your content.
  `hf.js` resolves lazily on first property access precisely to survive this.
- Register with the **literal** pattern — `hyperframes lint` finds timelines by static
  analysis, so a helper indirection renders fine but fails lint as unregistered:
  ```js
  window.__timelines = window.__timelines || {};
  window.__timelines["scene"] = tl;
  ```
- Merge `HF.content` over a full default object so empty content still renders a good scene.
- **No external references, this is a hard fail.** `render_hyperframes.py` rejects any template
  containing `../` in an `href` or `src`, `cdn.`, `//unpkg`, `fonts.googleapis`, `fonts.gstatic`
  or `@import url(`. Staging is a flat throwaway dir with no parent to reach and no network, so
  a linked stylesheet renders the card unstyled (default serif on white) while `verify()` still
  passes, because `verify()` only checks duration. That combination used to fail silently and
  ship. Fonts come from `HF.font`, and the scripts it needs are staged for it.
- Verify before shipping: `npx hyperframes lint` (0 errors) inside `projects/<slug>/hf/<scene>/`,
  then extract frames from the render and actually LOOK at them.
