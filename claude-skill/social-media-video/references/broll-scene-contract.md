# B-roll scene contract (FALLBACK engine — HTML/GSAP)

> **The default b-roll engine is HyperFrames — see `hyperframes-scene-contract.md`.** Use this
> GSAP/Playwright path only as a fallback for a bespoke one-off scene that no HyperFrames
> template fits. The output mp4 plugs into `spec.brolls[]` identically (omit `engine` or set
> `"engine":"gsap"`).

Spawn ONE subagent per cutaway. Paste this whole contract into the prompt, then append
the scene-specific block (output path, exact `dur`, the visual direction, the headline
label).

---

You are authoring ONE vertical (9:16) b-roll scene as a self-contained HTML+GSAP
file, then capturing it to MP4. Follow this contract EXACTLY.

OUTPUT HTML: `<repo>/projects/<slug>/broll/<scene>.html`
CAPTURE: from the repo root run (Bash tool):
`python scripts/capture_scene.py projects/<slug>/broll/<scene>.html projects/<slug>/broll/<scene>.mp4 --dur <DUR>`
`gsap.min.js` is ALREADY in that broll/ folder. Load it as `<script src="gsap.min.js"></script>` (relative path).

## HARD CONTRACT (the renderer plays window.__tl ONCE and screen-records it)
- One `<div id="stage">` exactly 1080x1920, position:relative, overflow:hidden, dark background. Everything lives inside it.
- `<script src="gsap.min.js"></script>` in `<head>`. NO other remote resources, NO web fonts, NO external images.
- Build ALL motion into ONE paused GSAP timeline assigned to `window.__tl`. After building it, call `gsap.ticker.lagSmoothing(0)`. Pad the timeline so total duration == DUR exactly:
  `const DUR = <DUR>; const pad = DUR - tl.duration(); if (pad>0) tl.to({},{duration:pad});`
- Deterministic ONLY: NO `Math.random()`, NO `Date.now()`, NO CSS `@keyframes`, NO `requestAnimationFrame`. All animation through the single GSAP timeline.
- Use `gsap.set()` for initial states and `gsap.fromTo()` (NOT `.from()`) for entrances, so the very first recorded frame already looks intentional.
- Fonts: Arial only -> `font-family:Arial,"Segoe UI",system-ui,sans-serif`.
- Icons: draw with CSS or inline SVG only. NO emoji (headless renders tofu boxes).
- Keep key content in the safe band y in [140,1580]; side margins >= 60px.
- IMPORTANT: the bottom-left corner (x < 430 AND y > 1450) is covered by the circular speaker PiP, AND karaoke captions sit centered along the bottom (~y1340-1440). Keep critical scene content (the headline, the focal mockup) in the upper/middle so nothing important lands under the PiP or behind the captions.
- NO em dashes anywhere. Plain, outcome-first language.

## BRAND PALETTE (use THIS project's brand colors)
Use the brand colors passed in the scene block below (from the project's `brand.json`), so
the scene matches the video's brand. The roles:
- `accent` = the primary punch color (headline keyword, accent shapes, chips, key UI). Use it
  as the ACCENT, not the body.
- `accent2` = highlight/gradient partner to accent.
- `dark_bg` = the stage background (dark). `card` = surfaces/cards on the dark bg.
- `text` = white/near-white body text on dark. `mist` = soft light fills. `ink` = dark text on
  light fills.
- On dark backgrounds use `text`/`mist` for copy with `accent` for emphasis.
- A restrained alarm red (#E0564B) is OK for a single "problem" alert; a tasteful green
  (#36C28B) is OK for a single "success/scheduled" check. Use sparingly.

Default palette if none is passed: accent #3D7BC7, accent2 #6EA9EC, dark_bg #0B0F17,
card #24272E, mist #EAF1FB, text #FFFFFF, ink #14161A.

## STYLE
Premium, clean, high-contrast, cinematic. Large bold type. Smooth eases
(power2/power3.out, back.out). Must read instantly at thumbnail size. A bold UPPERCASE
headline label (per the scene direction) should be on-screen for most of the duration,
pinned near the top (clear of the captions at the bottom).

## End on a clean held frame
Pad the timeline so the LAST frame is the settled final look (you already pad to DUR). If this
cutaway is immediately followed by another, `make_final.py` holds this last frame and
cross-dissolves the next scene in over it (so the full-screen avatar never flashes between
back-to-back cutaways) — make sure that held final frame reads well on its own.

## After capturing
Run ffprobe to confirm the mp4 exists and its duration matches DUR (~exact). If capture
fails or the timeline errors, fix the HTML and retry until the mp4 is produced. Do NOT
touch any files outside the project's `broll/` folder. Report the final mp4 path +
measured duration.

---

## Scene-specific block to append (fill in per cutaway)

```
=== BRAND COLORS for this video (use these everywhere) ===
accent <#hex>  accent2 <#hex>  dark_bg <#hex>  card <#hex>  mist <#hex>  text <#hex>  ink <#hex>

=== SCENE: <scene_name>  (DUR = <DUR>s) ===
Theme: <one line — what this beat is about>. Covers the VO line "<the spoken line>".
HEADLINE LABEL (pinned near the top the whole scene): <UPPERCASE LABEL>  (text color, with a
key word or two in the brand accent). Big and bold.
VISUAL: <concrete, shot-by-shot direction: the central mockup/figure, what enters and
when, the staggered motion, the end state. Reference real UI where it helps — phone
mockups, calendars, notification cards, task chips, etc. Keep it premium and on-brand.>
END (last ~0.8s): <the held final frame>.
```

## Scene patterns that work (from shipped cuts)
- **Problem / silent feed:** phone mockup, feed scrolls and lands on a stale post with a
  "6 WEEKS AGO" timestamp, red alert tag slams on. Slightly somber, on-brand palette.
- **Overwhelm / no time:** owner-at-desk CSS figure, task chips (INVOICES, CUSTOMERS,
  CALLS...) fly in and pile up, a "POST TODAY" card gets snoozed/buried. Energetic.
- **Solution / calendar fills:** clean content-calendar UI, post tiles drop into cells in
  a satisfying stagger, each stamps a green "SCHEDULED" check, a couple "Posted" toasts.
- **Payoff / leads rolling in:** phone "inbox", like/comment pills pop, then blue
  "New Lead" DM cards (named, with a message + badge) slide in and stack, a counter ticks
  up. Calm, premium, rewarding.
- **Dated vs modern site:** an ugly off-brand 2005 site (intentionally bad) vs a sleek
  on-brand site auto-scrolling with chips popping and a faux cursor clicking a CTA.
