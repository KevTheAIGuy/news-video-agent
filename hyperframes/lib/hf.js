/* Shared helpers for every HyperFrames b-roll template.
   Staged next to index.html by scripts/render_hyperframes.py, alongside gsap.min.js.
   Mirrors the old remotion/src/brand/brand.ts so brand.json drives colors + font
   identically across the b-roll, the ffmpeg CTA card, and the captions.

   window.__DATA is read LAZILY (on first property access), never at load time: the
   HyperFrames compiler may run external <script src> tags before the inline data block,
   so reading it eagerly here silently yields template defaults. Templates touch HF only
   from their own inline build script, which always runs after the injected data. */
(function (w) {
  var DEFAULT_COLORS = {
    accent: "#3D7BC7", accent2: "#6EA9EC", dark_bg: "#0B0F17",
    card: "#24272E", mist: "#EAF1FB", text: "#FFFFFF", ink: "#14161A"
  };

  /* Fallback ratio block, used only if __DATA carries no R (an old staged project
     re-rendered from cache). scripts/ratios.py is the real source of these numbers;
     this mirror exists so a template never crashes reading HF.R. */
  var FALLBACK_R = {
    name: "9x16", width: 1080, height: 1920, vertical: true,
    safe: { top: 150, bottom: 170, side: 60 },
    fonts: { headline_min: 56, body_min: 36, label_min: 28 },
    exclude: { pip_x_max: 430, pip_y_min: 1450, caption_band: [1340, 1440] }
  };

  var _s = null;
  function state() {
    if (_s) return _s;
    var D = w.__DATA || {};
    var brand = D.brand || {};
    var R = D.R || FALLBACK_R;
    _s = {
      data: D,
      brand: brand,
      C: Object.assign({}, DEFAULT_COLORS, brand.colors || {}),
      content: D.content || {},
      dur: D.dur || 5,
      fps: D.fps || 30,
      // Frame size follows the ratio, so a template that reads HF.width/height is
      // correct in both without knowing which one it is in.
      width: D.width || R.width,
      height: D.height || R.height,
      R: R,
      vertical: R.vertical !== false,
      transparent: !!D.transparent,
      font: (brand.font || "Arial") + ', Arial, "Segoe UI", system-ui, sans-serif'
    };
    return _s;
  }

  function rgba(hex, a) {
    var h = (hex || "#000000").replace("#", "");
    return "rgba(" + parseInt(h.slice(0, 2), 16) + "," + parseInt(h.slice(2, 4), 16) +
      "," + parseInt(h.slice(4, 6), 16) + "," + a + ")";
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
    });
  }

  // Deterministic PRNG — templates must never call Math.random().
  function rand(seed) {
    var t = seed + 0x6d2b79f5;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }

  function fmt(n, decimals, separator) {
    var s = Number(n).toFixed(decimals || 0);
    if (separator) {
      var p = s.split(".");
      p[0] = p[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
      s = p.join(".");
    }
    return s;
  }

  /* Count a number up on the timeline. Tweens a proxy and writes textContent, so the
     value is a pure function of timeline position — fully seekable by the renderer. */
  function countUp(tl, el, opts, at) {
    var o = opts || {};
    var to = Number(o.to || 0), decimals = o.decimals || 0;
    var prefix = o.prefix || "", suffix = o.suffix || "";
    var sep = o.separator !== false && decimals === 0;
    var proxy = { v: o.from == null ? 0 : Number(o.from) };
    var write = function () { el.textContent = prefix + fmt(proxy.v, decimals, sep) + suffix; };
    write();
    tl.to(proxy, {
      v: to, duration: o.duration == null ? 1.4 : o.duration,
      ease: o.ease || "power2.out", onUpdate: write
    }, at == null ? 0.2 : at);
    return proxy;
  }

  // Build an element without innerHTML string-stitching.
  function el(tag, cls, css, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (css) Object.assign(n.style, css);
    if (text != null) n.textContent = String(text);
    return n;
  }

  /* ---- ratio helpers -----------------------------------------------------
     One card, two anchor sets. A template writes the vertical value first and
     the landscape value second, and never asks which frame it is in:

       fontSize: HF.px(84, 72)          -> "84px" vertical, "72px" landscape
       padding:  HF.safePad()           -> the safe zone as a CSS padding string
       maxWidth: HF.px(900, 1400)

     Anything a template does NOT branch stays identical in both ratios, which is
     the point: only the handful of numbers that actually differ get two values. */

  // Pick between a vertical value and a landscape one.
  function pick(vertical, landscape) {
    return state().vertical ? vertical : (landscape === undefined ? vertical : landscape);
  }

  // Same, returned as a px string.
  function px(vertical, landscape) { return pick(vertical, landscape) + "px"; }

  // The safe zone as "top side bottom side", ready for a CSS padding shorthand.
  function safePad(extra) {
    var s = state().R.safe, e = extra || 0;
    return (s.top + e) + "px " + (s.side + e) + "px " + (s.bottom + e) + "px";
  }

  // Usable content box inside the safe zone.
  function safeBox() {
    var st = state(), s = st.R.safe;
    return {
      x: s.side, y: s.top,
      w: st.width - s.side * 2,
      h: st.height - s.top - s.bottom,
      right: st.width - s.side, bottom: st.height - s.bottom
    };
  }

  /* True when a box would land under the speaker PiP or inside the burned-caption
     band. Templates use it to assert their own layout rather than trusting a
     comment, since both regions differ per ratio. */
  function collides(x, y, wid, hei) {
    var ex = state().R.exclude, b = ex.caption_band;
    var x2 = x + (wid || 0), y2 = y + (hei || 0);
    var inPip = x < ex.pip_x_max && y2 > ex.pip_y_min;
    var inCap = y < b[1] && y2 > b[0];
    return inPip || inCap;
  }

  var HF = {
    // Fixed semantic colors — never brand-tinted (matches the old scene contract).
    SEMANTIC: { green: "#36C28B", red: "#E0564B", gold: "#F5A623" },
    rgba: rgba, esc: esc, rand: rand, fmt: fmt, countUp: countUp, el: el,
    pick: pick, px: px, safePad: safePad, safeBox: safeBox, collides: collides,
    fontStack: function () { return state().font; }
    // NOTE: no register() helper on purpose. `hyperframes lint` finds timelines by
    // static analysis, so every template must register with the literal pattern:
    //   window.__timelines = window.__timelines || {};
    //   window.__timelines["scene"] = tl;
    // Registering through a helper renders fine but fails lint as unregistered.
  };

  ["data", "brand", "C", "content", "dur", "fps", "width", "height", "transparent",
   "font", "R", "vertical"]
    .forEach(function (k) {
      Object.defineProperty(HF, k, { get: function () { return state()[k]; }, enumerable: true });
    });

  /* HF.SAFE used to be a frozen 9x16 literal. It is now the active ratio's safe
     zone, so every template that already read it becomes ratio-correct with no
     edit at all. Same for the minimum type sizes and the exclusion regions. */
  Object.defineProperty(HF, "SAFE", {
    get: function () { return state().R.safe; }, enumerable: true
  });
  Object.defineProperty(HF, "MINFONT", {
    get: function () { return state().R.fonts; }, enumerable: true
  });
  Object.defineProperty(HF, "EXCLUDE", {
    get: function () { return state().R.exclude; }, enumerable: true
  });

  w.HF = HF;
})(window);
