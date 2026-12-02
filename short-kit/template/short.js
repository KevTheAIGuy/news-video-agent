/* The short's scenes. One paused GSAP timeline; every reveal lands on a measured word (REEL.A, from plan.json
   "anchors"); the presenter is one cutout take (media/kev.webm) that moves between two layouts:
     BIG   he fills the width from about y 700; graphics sit in y 280 to 800 above him
     GRID  a white evidence panel on top (y 350 to 890), a card bottom-left, him in a colored card bottom-right
   build.py writes data.js (window.REEL) from plan.json + words.json; this file reads it.
   The framework (helpers, presenter, captions) is shared; the numbered scene blocks are written per video.
   The three example scenes match the example script.txt and plan.json; replace them with your own. */
(function () {
  const S = window.REEL, A = S.A, stage = document.getElementById('stage');
  const tl = gsap.timeline({ paused: true }); window.__reelTimeline = tl;
  /* palette: walls rotate through these; keep one meaning per color for the whole video */
  const C = { navy: '#010914', cy: '#18BFEA', yl: '#FACC15', lt: '#E6F0F3', mg: '#ec4899', rd: '#ff3b4e', gn: '#22c55e', am: '#f59e0b', ink: '#05070d', dg: '#15803d', dr: '#b91c1c' };
  const el = (cls, parent, html) => { const e = document.createElement('div'); if (cls) e.className = cls; if (html != null) e.innerHTML = html; parent.appendChild(e); return e; };
  const box = (e, x, y, w, h) => { e.style.left = x + 'px'; e.style.top = y + 'px'; if (w != null) e.style.width = w + 'px'; if (h != null) e.style.height = h + 'px'; return e; };
  const vid = id => document.getElementById(id);
  const CHECK = '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const DOWN = '<svg viewBox="0 0 24 24"><path d="M12 20L3 6h18z" fill="currentColor"/></svg>';
  const ARROW = '<svg viewBox="0 0 24 24"><path d="M12 21V4M5 11l7-7 7 7" fill="none" stroke="currentColor" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  /* the motion family: pop, slide, slam, pulse. Use these, so every scene moves the same way */
  const pop = (e, t, o) => tl.fromTo(e, { opacity: 0, scale: (o && o.from) || .5 }, { opacity: 1, scale: 1, duration: (o && o.d) || .26, ease: 'back.out(2.2)' }, t);
  const slide = (e, t, dx, dy) => tl.fromTo(e, { opacity: 0, x: dx, y: dy }, { opacity: 1, x: 0, y: 0, duration: .32, ease: 'power3.out' }, t);
  const slam = (e, t) => tl.fromTo(e, { opacity: 0, scale: 1.9 }, { opacity: 1, scale: 1, duration: .2, ease: 'power4.in' }, t);
  const hide = (e, t) => tl.to(e, { opacity: 0, duration: .14, ease: 'power1.in' }, t);
  const big = (parent, html, y, size, color) => { const e = el('display bigt', parent, html); e.style.top = y + 'px'; e.style.fontSize = size + 'px'; e.style.color = color || '#fff'; return e; };
  const pulse = (e, t) => tl.to(e, { scale: 1.04, duration: .13, yoyo: true, repeat: 1, ease: 'power2.out' }, t);

  /* scenes: a back layer (under the presenter) and a front layer (over him), shown only inside their cut window */
  const sc = {};
  S.scenes.forEach((s, i) => {
    const B = el('scene back', stage), F = el('scene front', stage);
    sc[s.id] = { B, F, t0: s.start, t1: s.end };
    if (i === 0) { B.style.opacity = 1; F.style.opacity = 1; } else tl.set([B, F], { opacity: 1 }, s.start);
    if (i < S.scenes.length - 1) tl.set([B, F], { opacity: 0 }, s.end);
  });
  const wallEl = document.getElementById('wall');
  const wall = (t, c) => { if (t === 0) wallEl.style.backgroundColor = c; else tl.set(wallEl, { backgroundColor: c }, t); };
  tl.fromTo('#wall-light', { x: -130 }, { x: 130, duration: S.dur, ease: 'none' }, 0);

  /* presenter: a clipping window (kwin), the placed cutout band (kpos), an animated holder (kanim) */
  const kwin = document.getElementById('kwin'), kpos = document.getElementById('kpos'), kanim = document.getElementById('kanim');
  kanim.appendChild(vid('k1'));
  const BAND = { w: 1080, h: 1160, y0: 380 }, DESK = 1488;      // source row (in the 1080x1920 take) that sits on a window's bottom edge
  const P = {
    big: { x: 0, y: 700, w: 1080, h: 1220, s: 1, cx: 540, r: 0 },
    cell4: { x: 556, y: 830, w: 498, h: 564, s: 498 / 1080, cx: 805, r: 24 }
  };
  function pose(t, p) {
    const win = { left: p.x, top: p.y, width: p.w, height: p.h, borderRadius: '0 0 ' + p.r + 'px ' + p.r + 'px' };
    const pos = { left: (p.cx - 540 * p.s) - p.x, top: (p.y + p.h) - (DESK - BAND.y0) * p.s - p.y, width: BAND.w * p.s, height: BAND.h * p.s };
    if (t === 0) { gsap.set(kwin, win); gsap.set(kpos, pos); } else { tl.set(kwin, win, t); tl.set(kpos, pos, t); }
  }
  const rise = t => tl.fromTo(kanim, { yPercent: 100 }, { yPercent: 0, duration: .36, ease: 'power3.out', immediateRender: false }, t);
  const bump = t => tl.fromTo(kanim, { scale: 1.05 }, { scale: 1, duration: .32, ease: 'power2.out', immediateRender: false }, t);
  pose(0, P.big);     // he fills the frame on frame one
  const kc = (parent, color) => { const c = box(el('kcard', parent), 550, 930, 510, 470); c.style.background = color; return c; };

  /* evidence helpers: real screenshots go in media/<name>.png and are placed with shot() */
  function shot(parent, name, x, y, w, cls) {
    const d = S.dims[name], h = Math.round(w * d[1] / d[0]);
    const s = box(el('shot' + (cls ? ' ' + cls : ''), parent), x, y, w + 8, h + 8);
    const im = document.createElement('img'); im.src = 'media/' + name + '.png'; im.alt = ''; s.appendChild(im);
    return s;
  }
  const panel = (parent, y, h) => box(el('epanel', parent), 20, y || 350, 1040, h || 540);
  const ring = (parent, x, y, w, h, t) => { const r = box(el('hlring', parent), x, y, w, h); tl.fromTo(r, { opacity: 0, scale: 1.12 }, { opacity: 1, scale: 1, duration: .2, ease: 'power3.out' }, t); return r; };
  const counter = (n, to, t, d, fmt) => { const o = { v: 0 }; tl.fromTo(o, { v: 0 }, { v: to, duration: d, ease: 'power1.out', immediateRender: false, onUpdate: () => { n.textContent = fmt(o.v); } }, t); };

  /* captions: white uppercase with a navy outline at y 1420; the spoken word turns yellow */
  const caps = document.getElementById('caps');
  const OUTLINE = (() => { const a = []; for (let i = 0; i < 16; i++) { const th = i / 16 * 2 * Math.PI; a.push((Math.cos(th) * 6).toFixed(1) + 'px ' + (Math.sin(th) * 6).toFixed(1) + 'px 0 ' + C.navy); } a.push('0 10px 14px rgba(1,9,20,.5)'); return a.join(','); })();
  S.caps.forEach(g => {
    const d = el('cap', caps);
    g.words.forEach(w => {
      const s = document.createElement('span'); s.textContent = w.w; s.style.textShadow = OUTLINE; d.appendChild(s);
      tl.set(s, { color: C.yl }, w.t0); tl.set(s, { color: '#fff' }, Math.min(w.t1 + .02, g.t1));
    });
    tl.fromTo(d, { opacity: 0, scale: .92 }, { opacity: 1, scale: 1, duration: .07, ease: 'power2.out' }, g.t0);
    tl.set(d, { opacity: 0 }, g.t1);
  });

  /* ======================= per-video scenes start here ======================= */

  /* 1. HOOK (BIG, navy): the title is on frame one, so the video reads with the sound off */
  (function () {
    const { F } = sc.hook; wall(0, C.navy);
    box(el('chip', F, '<b>THIS WEEK IN AI</b>'), 0, 196);
    const t = box(el('display hooktitle', F, 'ONE <span>AI UPDATE</span>'), 0, 286, 1080);
    tl.fromTo(t, { scale: 1.12 }, { scale: 1, duration: .3, ease: 'power3.out' }, 0);
    const n = box(el('stamp display xl grn', F, '5 HOURS'), 250, 452); gsap.set(n, { rotation: -4 }); slam(n, A.hk_five - .04); bump(A.hk_five);
    const w = box(el('display hook11', F, 'EVERY WEEK'), 0, 632); slam(w, A.hk_week - .06);
    pulse(w, A.hk_changed);
  })();

  /* 2. PROOF (GRID, ink): the evidence. With a real capture, swap the rows for shot(p, 's_name', 14, 82, 1004) and ring() the line you read */
  (function () {
    const { B, F, t0 } = sc.proof; wall(t0, C.ink); pose(t0, P.cell4);
    el('chip', F, '<b>THE COMPANY’S OWN ANNOUNCEMENT</b>');
    const p = panel(B, 350, 540);
    el('estep', p, 'WHAT CHANGED');
    const mk = (n, label, y) => box(el('grow', p, '<div class="gn">' + n + '</div><div class="display gt">' + label + '</div>'), 22, y, 984, 124);
    const r1 = mk(1, 'RUNS TASKS', 96), r2 = mk(2, 'WHILE YOU’RE AWAY', 240), r3 = mk(3, 'IN EVERY APP', 384);
    slide(r1, A.pf_run - .06, -90, 0); slide(r2, A.pf_away - .06, 90, 0); slide(r3, A.pf_every - .06, -90, 0);
    const a = box(el('lcard note', B, '<div class="nh">SOURCE</div><div class="display nd">THEIR<br>WORDS</div>'), 20, 930, 510, 470);
    tl.fromTo(a, { opacity: 0, scale: .8 }, { opacity: 1, scale: 1, duration: .22, ease: 'back.out(2)', immediateRender: false }, A.pf_announce - .04);
    pulse(a, A.pf_already);
    kc(B, C.cy); rise(t0);
  })();

  /* 3. ASK (BIG, yellow): the comment question, then follow */
  (function () {
    const { F, t0 } = sc.ask; wall(t0, C.yl); pose(t0, P.big); bump(t0);
    el('chip', F, '<b class="nv">YOUR TURN</b>');
    const ttl = box(el('display asktitle', F, 'WHAT WOULD YOU<br>HAND OFF FIRST?'), 0, 380, 1080); slam(ttl, A.ak_hand - .04); bump(A.ak_hand);
    tl.to(ttl, { opacity: 0, duration: .12 }, A.ak_comment - .14);
    const q = big(F, 'COMMENT BELOW', 350, 150, C.navy); slam(q, A.ak_comment - .02);
    const cm = box(el('cmt', F, '<b>' + DOWN + 'WHAT GOES FIRST?' + DOWN + '</b>'), 0, 520); pop(cm.firstChild, A.ak_below);
    const st = box(el('stamp display wht', F, 'FOLLOW FOR MORE'), 234, 650); gsap.set(st, { rotation: -3 }); slam(st, A.ak_follow - .06);
    tl.to(cm, { y: 8, duration: .26, yoyo: true, repeat: 3, ease: 'sine.inOut' }, A.ak_below + .2);
  })();

  /* ======================= per-video scenes end here ======================= */

  /* tight display leading is intentional: headline line boxes may touch by design */
  document.querySelectorAll('.display,.chip b,.zl,.p2,.evbar,.trow,.trow i,.bill,.pill b,.cmt b,.h2,.estep,.quote,.quote span,.attr,.o2,.ptag,.conn,.pivot,.arw').forEach(e => e.setAttribute('data-layout-allow-overlap', ''));
})();
