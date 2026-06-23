# Remotion scene contract (DEFAULT b-roll engine)

Remotion is the **default** engine for b-roll cutaways and for the transparent
avatar-overlay layer. (The old `broll-scene-contract.md` HTML/GSAP path is a fallback for
bespoke one-off scenes.) You do **not** hand-write animation code per scene — you pick a
**template**, write a small **content JSON**, and render it. Branding (colors + font) comes
from the project's `brand.json` automatically; never hardcode a palette.

The engine-local Remotion project lives at `<engine>/remotion/`. **Never launch Remotion
Studio** — everything renders headlessly via `scripts/render_remotion.py`.

## How to author one cutaway

1. Write `projects/<slug>/remotion/<scene>.json` = the chosen template's `content` (schemas
   below). Put any images it needs in `projects/<slug>/assets/` and reference them by
   basename.
2. Render it:
   ```
   python scripts/render_remotion.py <slug> <scene> --dur <seconds> --template <template-id>
   ```
   → `projects/<slug>/broll/<scene>.mp4` (opaque, 1080x1920@30, exact length).
3. Add it to `spec.json` `brolls[]` with the engine tag:
   ```json
   {"file":"<scene>.mp4","start":12.0,"dur":7.0,"engine":"remotion","template":"cursor-demo"}
   ```
   `make_final.py` reads it like any cutaway; `engine`/`template` are just so the orchestrator
   knows to re-render via Remotion vs GSAP.

**Render ALL scenes at once (the fast default once spec.json `brolls` are written):**
```
python scripts/render_remotion.py <slug> --all
```
This bundles the Remotion project **once** and renders every `"engine":"remotion"` broll in
`spec.json` against that warm bundle — much faster than calling the single-scene command N
times (each of those re-bundles). Prefer `--all` over fanning out one render per scene.

`render_remotion.py` auto-handles the Windows-on-ARM render (portable x64 Node + system
Chrome); on other machines it uses `npx remotion`. After every render (single or `--all`) it
kills only the leftover **headless** Chrome it spawned (never your interactive browser), so
the later ffmpeg compose is never starved/stalled.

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
  (scene `start` + `*At`). All four fall back to sensible sensible defaults if `content`
  is empty.

## Avatar-overlay layer (graphics over the talking head)

Use this to keep the presenter on screen while step titles / keyword badges / a progress bar animate
on top — instead of cutting away. Author it in `spec.json`:
```json
"overlay": { "file":"overlay.mov", "segments":[
  {"fromMs":3340,"toMs":8640,"step":"01","title":"Start tiny","badge":"One boring task"}
]}
```
Then:
```
python scripts/render_remotion.py <slug> overlay --transparent   # --dur defaults to talking_head length
python scripts/check_overlay.py <slug>                            # must PASS
```
Rules:
- Each segment shows ONLY within `[fromMs,toMs)`; the layer is fully transparent elsewhere.
- Segments MUST be **disjoint from every cutaway window** (the overlay sits above cutaways) —
  `check_overlay.py` enforces a ≥0.2s gap. Put overlays on talking beats, not over b-roll.
- The overlay renders **no captions** — captions stay ASS-only (`make_captions.py`), so they
  never duplicate.
- `step` can be a number ("01" → big faded number) or a short word ("WHY" → accent kicker).
- `make_final.py` composites `overlay.mov` automatically when `spec.overlay.file` is present.

## Hard rules (every template)

- **Brand:** colors come from `brand.json` (`accent, accent2, dark_bg, card, mist, text, ink`)
  and font from `brand.font` (Arial by default — a real system font in Remotion's Chrome).
  Don't hardcode hex except the fixed semantic green/red.
- **Determinism:** no `Math.random()` / `Date.now()`; animation is a pure function of the
  frame (`lib/anim.ts rand(seed)` for any "random" look). Same props → same output.
- **Dimensions/fps:** 1080x1920 @ 30fps; duration is set exactly from `--dur`.
- **Safe zones + min fonts:** keep key content ≥150px from the top, ≥170px from the bottom,
  ≥60px side margins (nothing touching the edges). Min font sizes: headlines 56px+,
  body/subtitles 36px+, labels 28px (never under 28px). During a cutaway the circular PiP sits
  bottom-left — keep important content out of x<430 & y>1450 and out of the caption band
  (~y 1340–1440).

## Content sourcing (auto, but your assets win)

- Screenshots: `python scripts/shoot_url.py <url> projects/<slug>/assets/<name>.png [--scroll N] [--full]`.
  If the file already exists it is kept (drop your own screenshot there to override).
- Reviews: `python scripts/fetch_reviews.py <slug> "<google-maps-url>" [--max 3]` writes the
  `reviews` content JSON (needs `APIFY_API_TOKEN`). If `remotion/<scene>.json` already exists
  it is kept (provide your own to override).

## Adding a brand-new template

Add `remotion/src/templates/<Name>.tsx` (param on `{brand, content}`, use `withBrand`,
`fontStack`, `lib/*`), register it in `remotion/src/Root.tsx` with a kebab-case id, and add
the id to `TEMPLATE_TO_COMP` in `scripts/render_remotion.py`.
