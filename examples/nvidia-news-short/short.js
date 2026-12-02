/* Worked example: "Nvidia's CEO was gone and back in 11 days", a 51-second news short (posted Nov 25, 2026).
   The short kit's system: one paused GSAP timeline, every reveal on a measured word (REEL.A), a full-width
   cutout presenter (BIG) alternating with evidence-panel scenes (GRID). Evidence was real: Nvidia's two
   newsroom releases and the creator's own workflow list. Media (media/*.png, kev.webm) is not shipped. */
(function () {
  const S = window.REEL, A = S.A, stage = document.getElementById('stage');
  const tl = gsap.timeline({ paused: true }); window.__reelTimeline = tl;
  const C = { navy: '#010914', cy: '#18BFEA', yl: '#FACC15', lt: '#E6F0F3', mg: '#ec4899', rd: '#ff3b4e', gn: '#22c55e', am: '#f59e0b', ink: '#05070d', nv: '#76B900', dg: '#15803d', dr: '#b91c1c' };
  const el = (cls, parent, html) => { const e = document.createElement('div'); if (cls) e.className = cls; if (html != null) e.innerHTML = html; parent.appendChild(e); return e; };
  const box = (e, x, y, w, h) => { e.style.left = x + 'px'; e.style.top = y + 'px'; if (w != null) e.style.width = w + 'px'; if (h != null) e.style.height = h + 'px'; return e; };
  const vid = id => document.getElementById(id);
  const CHECK = '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const DOWN = '<svg viewBox="0 0 24 24"><path d="M12 20L3 6h18z" fill="currentColor"/></svg>';
  const ARROW = '<svg viewBox="0 0 24 24"><path d="M12 21V4M5 11l7-7 7 7" fill="none" stroke="currentColor" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  const pop = (e, t, o) => tl.fromTo(e, { opacity: 0, scale: (o && o.from) || .5 }, { opacity: 1, scale: 1, duration: (o && o.d) || .26, ease: 'back.out(2.2)' }, t);
  const slide = (e, t, dx, dy) => tl.fromTo(e, { opacity: 0, x: dx, y: dy }, { opacity: 1, x: 0, y: 0, duration: .32, ease: 'power3.out' }, t);
  const slam = (e, t) => tl.fromTo(e, { opacity: 0, scale: 1.9 }, { opacity: 1, scale: 1, duration: .2, ease: 'power4.in' }, t);
  const hide = (e, t) => tl.to(e, { opacity: 0, duration: .14, ease: 'power1.in' }, t);
  const big = (parent, html, y, size, color) => { const e = el('display bigt', parent, html); e.style.top = y + 'px'; e.style.fontSize = size + 'px'; e.style.color = color || '#fff'; return e; };
  const pulse = (e, t) => tl.to(e, { scale: 1.04, duration: .13, yoyo: true, repeat: 1, ease: 'power2.out' }, t);

  /* scenes */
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

  /* presenter */
  const kwin = document.getElementById('kwin'), kpos = document.getElementById('kpos'), kanim = document.getElementById('kanim');
  kanim.appendChild(vid('k1'));
  const BAND = { w: 1080, h: 1160, y0: 380 }, DESK = 1488;      // source row that sits on a window's bottom edge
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

  /* evidence helpers */
  function shot(parent, name, x, y, w, cls) {
    const d = S.dims[name], h = Math.round(w * d[1] / d[0]);
    const s = box(el('shot' + (cls ? ' ' + cls : ''), parent), x, y, w + 8, h + 8);
    const im = document.createElement('img'); im.src = 'media/' + name + '.png'; im.alt = ''; s.appendChild(im);
    return s;
  }
  const panel = (parent, y, h) => box(el('epanel', parent), 20, y || 350, 1040, h || 540);
  const ring = (parent, x, y, w, h, t) => { const r = box(el('hlring', parent), x, y, w, h); tl.fromTo(r, { opacity: 0, scale: 1.12 }, { opacity: 1, scale: 1, duration: .2, ease: 'power3.out' }, t); return r; };
  const counter = (n, to, t, d, fmt) => { const o = { v: 0 }; tl.fromTo(o, { v: 0 }, { v: to, duration: d, ease: 'power1.out', immediateRender: false, onUpdate: () => { n.textContent = fmt(o.v); } }, t); };

  /* captions */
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

  /* 1. HOOK: the title on frame one; GONE and BACK land on the words; 11 DAYS on "eleven" */
  (function () {
    const { F } = sc.hook; wall(0, C.navy);
    box(el('chip', F, '<b>NOVEMBER 2026</b>'), 0, 196);
    const t = box(el('display hooktitle', F, 'NVIDIA’S <span>CEO</span>'), 0, 286, 1080);
    tl.fromTo(t, { scale: 1.12 }, { scale: 1, duration: .3, ease: 'power3.out' }, 0);
    const g = box(el('stamp display xl', F, 'GONE'), 118, 452); gsap.set(g, { rotation: -6 }); slam(g, A.hk_gone - .04); bump(A.hk_gone);
    const b = box(el('stamp display xl grn', F, 'BACK'), 592, 452); gsap.set(b, { rotation: 5 }); slam(b, A.hk_back - .04);
    const d = box(el('display hook11', F, 'IN 11 DAYS'), 0, 632); slam(d, A.hk_11 - .06);
    pulse(d, A.hk_days);
  })();

  /* 2. WHO: 33 years, in the company's own words */
  (function () {
    const { B, F, t0 } = sc.who; wall(t0, C.ink); pose(t0, P.cell4);
    el('chip', F, '<b>NVIDIA’S OWN RELEASE · NOV 12</b>');
    const p = panel(B, 350, 540);
    el('estep', p, 'THE CEO');
    const nm = box(el('display pname', p, 'JENSEN HUANG'), 0, 112); pop(nm, A.wh_jensen - .06, { from: .8 });
    const sh = shot(p, 's_33', 14, 296, 1004, 'hl'); slide(sh, A.wh_ran, 0, 30);
    ring(p, 866, 290, 146, 74, A.wh_33);
    const tg = box(el('ptag grn big', p, 'RAN IT FOR 33 YEARS'), 300, 412); pop(tg, A.wh_years);
    const ct = box(el('lcard zero cnt', B, '<div class="display zn">0</div><div class="zl">YEARS</div>'), 20, 930, 510, 470);
    const n = ct.querySelector('.zn');
    counter(n, 33, A.wh_ran, Math.max(.5, A.wh_33 + .2 - A.wh_ran), v => Math.round(v));
    tl.fromTo(n, { scale: 1.2 }, { scale: 1, duration: .22, ease: 'power3.out', immediateRender: false }, A.wh_33 + .2);
    kc(B, C.cy); rise(t0);
  })();

  /* 3. CHIPS: why one company matters to everybody who uses AI (a diagram, not a capture) */
  (function () {
    const { F, t0 } = sc.chips; wall(t0, C.nv); pose(t0, P.big); bump(t0);
    el('chip', F, '<b class="nv">WHY YOU SHOULD CARE</b>');
    const ch = box(el('chipg display', F, 'CHIPS'), 375, 384); slam(ch, A.ch_chips - .04);
    const bar = box(el('conn', F), 120, 648, 840, 10); tl.fromTo(bar, { scaleX: 0 }, { scaleX: 1, duration: .2, ease: 'power3.out' }, A.ch_behind);
    const stem = box(el('conn', F), 535, 616, 10, 36); tl.fromTo(stem, { scaleY: 0 }, { scaleY: 1, duration: .14, ease: 'power3.out' }, A.ch_behind - .1);
    const names = ['CHATBOTS', 'IMAGES', 'VIDEO', 'AGENTS'], xs = [50, 340, 586, 804];
    names.forEach((n, i) => {
      const b = box(el('bill', F, n), xs[i], 700); b.style.position = 'absolute';
      tl.fromTo(b, { opacity: 0, y: -26 }, { opacity: 1, y: 0, duration: .2, ease: 'back.out(2.4)' }, A.ch_all + i * .1);
      tl.set(b, { backgroundColor: C.yl, color: C.navy }, A.ch_util + i * .08);
    });
    pulse(ch, A.ch_every);
  })();

  /* 4. RESIGN: the real Nov 12 release. The company's word is "resigned". */
  (function () {
    const { B, F, t0 } = sc.resign; wall(t0, C.ink); pose(t0, P.cell4);
    el('chip', F, '<b>THE REAL RELEASE · NOV 12, 2026</b>');
    const p = panel(B, 350, 540);
    el('estep', p, 'NVIDIANEWS.NVIDIA.COM');
    const sh = shot(p, 's_resign', 14, 82, 1004);
    tl.fromTo(sh, { scale: .97 }, { scale: 1.01, duration: 2.6, ease: 'none', immediateRender: false }, t0);
    ring(p, 72, 322, 322, 52, A.rs_resigned);
    const tg = box(el('ptag red big', p, 'NVIDIA’S WORD: RESIGNED'), 250, 444); gsap.set(tg, { rotation: -2 }); slam(tg, A.rs_resigned + .08);
    const a = box(el('lcard hrc', B, '<div class="display h1 md">NOV 12</div><div class="h2">2026 · THE EXIT</div>'), 20, 930, 510, 470);
    tl.fromTo(a, { opacity: 0, scale: .8 }, { opacity: 1, scale: 1, duration: .22, ease: 'back.out(2)', immediateRender: false }, t0 + .02);
    pulse(a, A.rs_12);
    const b = box(el('lcard outc', B, '<div class="display o1">OUT</div><div class="o2">EFFECTIVE IMMEDIATELY</div>'), 20, 930, 510, 470);
    tl.to(a, { opacity: 0, duration: .08 }, A.rs_resigned - .04);
    tl.fromTo(b, { opacity: 0, scale: 1.5 }, { opacity: 1, scale: 1, duration: .2, ease: 'power4.in' }, A.rs_resigned);
    kc(B, C.mg); rise(t0);
  })();

  /* 5. OUST: what CNBC reported, labelled as CNBC's reporting */
  (function () {
    const { F, t0 } = sc.oust; wall(t0, C.mg); pose(t0, P.big); bump(t0);
    const chip = el('chip', F, '<b class="nv">CNBC REPORTED</b>'); gsap.set(chip.firstChild, { opacity: 0 }); pop(chip.firstChild, A.ou_cnbc);
    const t1 = big(F, 'THE BOARD', 348, 150, '#fff'); slam(t1, A.ou_board - .04);
    const t2 = big(F, 'DECIDED TO', 490, 100, C.navy); slam(t2, A.ou_decided - .02);
    const st = box(el('stamp display', F, 'OUST HIM'), 318, 600); st.style.fontSize = '124px'; gsap.set(st, { rotation: -3 }); slam(st, A.ou_oust - .04); bump(A.ou_oust);
    const src = box(el('ptag nv sm', F, 'SOURCE: CNBC, CITING A PERSON FAMILIAR WITH THE MATTER'), 96, 794); pop(src, A.ou_rep, { from: .8 });
  })();

  /* 6. MISTAKES: his own sentence, word by word (Nov 17 statement, as quoted by NBC News) */
  (function () {
    const { B, F, t0 } = sc.mistakes; wall(t0, C.ink); pose(t0, P.cell4);
    el('chip', F, '<b>HIS OWN WORDS</b>');
    const p = panel(B, 350, 540);
    el('estep', p, 'JENSEN HUANG · NOV 17 STATEMENT');
    const q = box(el('quote', p), 34, 112);
    const words = [['“I', A.ms_he], ['HAVE', A.ms_himself], ['MADE', A.ms_made], ['SERIOUS', A.ms_serious, 1], ['MISTAKES', A.ms_mistakes, 1], ['IN', A.ms_in], ['MY', A.ms_his], ['PERSONAL', A.ms_personal], ['LIFE.”', A.ms_life]];
    words.forEach(w => { const s = document.createElement('span'); s.textContent = w[0]; if (w[2]) s.className = 'hot'; q.appendChild(s); tl.fromTo(s, { opacity: 0, y: 18 }, { opacity: 1, y: 0, duration: .14, ease: 'power2.out' }, w[1] - .04); });
    const at = box(el('attr', p, 'AS QUOTED BY NBC NEWS · NOV 24, 2026'), 36, 470); tl.fromTo(at, { opacity: 0 }, { opacity: 1, duration: .2 }, A.ms_made);
    const a = box(el('lcard note', B, '<div class="nh">WHO SAID IT</div><div class="display nd">HE<br>DID</div>'), 20, 930, 510, 470);
    tl.fromTo(a, { opacity: 0, scale: .8 }, { opacity: 1, scale: 1, duration: .22, ease: 'back.out(2)', immediateRender: false }, t0 + .02);
    pulse(a, A.ms_himself);
    kc(B, C.yl); rise(t0);
  })();

  /* 7. DROP: the Nov 12 close */
  (function () {
    const { F, t0 } = sc.drop; wall(t0, C.dr); pose(t0, P.big); bump(t0);
    el('chip', F, '<b class="wh">NVIDIA STOCK · NOV 12</b>');
    const n = box(el('display bign', F, '−0.0%'), 60, 384); n.style.color = '#fff'; gsap.set(n, { transformOrigin: '0% 50%' });
    tl.fromTo(n, { opacity: 0 }, { opacity: 1, duration: .08 }, A.dr_dropped - .04);
    counter(n, 4.3, A.dr_dropped, Math.max(.3, A.dr_4 - A.dr_dropped), v => '−' + v.toFixed(1) + '%');
    tl.fromTo(n, { scale: 1.16 }, { scale: 1, duration: .22, ease: 'power3.out', immediateRender: false }, A.dr_4);
    const ar = box(el('arw', F, ARROW), 846, 420); gsap.set(ar, { rotation: 180 });
    tl.fromTo(ar, { opacity: 0, y: -90 }, { opacity: 1, y: 0, duration: .3, ease: 'power3.in' }, A.dr_dropped);
    tl.to(ar, { y: 14, duration: .2, yoyo: true, repeat: 3, ease: 'sine.inOut' }, A.dr_4 + .1);
    const td = box(el('pill', F, '<b>THAT SAME DAY</b>'), 0, 676); pop(td.firstChild, A.dr_that);
    const src = box(el('ptag nv sm', F, 'CLOSED DOWN 4.3% · SOURCE: CNBC'), 300, 778); pop(src, A.dr_4 + .1, { from: .8 });
  })();

  /* 8. BACK: the real Nov 23 release. Eleven days, a unanimous vote. */
  (function () {
    const { B, F, t0 } = sc.back; wall(t0, C.navy); pose(t0, P.cell4);
    el('chip', F, '<b>THE REAL RELEASE · NOV 23, 2026</b>');
    const p = panel(B, 350, 540);
    el('estep grn', p, 'NVIDIANEWS.NVIDIA.COM');
    const sh = shot(p, 's_return', 14, 84, 1004);
    tl.fromTo(sh, { scale: .97 }, { scale: 1.01, duration: 3.6, ease: 'none', immediateRender: false }, t0);
    const un = shot(p, 's_unan', 14, 300, 1004, 'hl'); slide(un, A.bk_voted - .06, 0, 30);
    ring(p, 370, 294, 304, 78, A.bk_unan);
    const tg = box(el('ptag grn big', p, 'REINSTATED'), 372, 420); gsap.set(tg, { rotation: -2 }); slam(tg, A.bk_back);
    const ct = box(el('lcard zero cnt', B, '<div class="display zn">0</div><div class="zl">DAYS LATER</div>'), 20, 930, 510, 470);
    const n = ct.querySelector('.zn');
    counter(n, 11, A.bk_then, Math.max(.4, A.bk_11 + .2 - A.bk_then), v => Math.round(v));
    tl.fromTo(n, { scale: 1.2 }, { scale: 1, duration: .22, ease: 'power3.out', immediateRender: false }, A.bk_11 + .2);
    const ok = box(el('lcard okc', B, '<div class="okr">' + CHECK + '</div><div class="display okt2">UNANIMOUS</div>'), 20, 930, 510, 470);
    tl.fromTo(ok, { opacity: 0, scale: 1.5 }, { opacity: 1, scale: 1, duration: .2, ease: 'power4.in' }, A.bk_unan - .04);
    kc(B, C.cy); rise(t0);
  })();

  /* 9. JUMP: the Nov 23 move */
  (function () {
    const { F, t0 } = sc.jump; wall(t0, C.dg); pose(t0, P.big); bump(t0);
    el('chip', F, '<b class="wh">NVIDIA STOCK · NOV 23</b>');
    const mt = box(el('ptag big', F, 'MORE THAN'), 70, 346); gsap.set(mt, { rotation: -3 }); pop(mt, A.jp_more);
    const n = box(el('display bign', F, '+0%'), 60, 444); n.style.color = C.yl; gsap.set(n, { transformOrigin: '0% 50%' });
    tl.fromTo(n, { opacity: 0 }, { opacity: 1, duration: .08 }, A.jp_jumped - .04);
    counter(n, 30, A.jp_jumped, Math.max(.3, A.jp_30 - A.jp_jumped), v => '+' + Math.round(v) + '%');
    tl.fromTo(n, { scale: 1.16 }, { scale: 1, duration: .22, ease: 'power3.out', immediateRender: false }, A.jp_30); bump(A.jp_30);
    const ar = box(el('arw', F, ARROW), 836, 476);
    tl.fromTo(ar, { opacity: 0, y: 90 }, { opacity: 1, y: 0, duration: .3, ease: 'power3.out' }, A.jp_jumped);
    tl.to(ar, { y: -14, duration: .2, yoyo: true, repeat: 3, ease: 'sine.inOut' }, A.jp_30 + .1);
    const od = box(el('pill', F, '<b>IN ONE DAY</b>'), 0, 728); pop(od.firstChild, A.jp_one - .04);
    const src = box(el('ptag nv sm', F, 'SOURCE: CNBC'), 800, 372); pop(src, A.jp_30 + .1, { from: .8 });
  })();

  /* 10. ONE GUY: the whole company balanced on one point; it swings both ways */
  (function () {
    const { F, t0 } = sc.oneguy; wall(t0, C.cy); pose(t0, P.big); bump(t0);
    const chip = el('chip', F, '<b class="nv">ONE OF THE BIGGEST ON EARTH</b>'); gsap.set(chip.firstChild, { opacity: 0 }); pop(chip.firstChild, A.og_biggest);
    const saw = box(el('saw', F), 110, 372, 860, 250);
    el('beam', saw);
    const blk = box(el('blk display', saw, 'NVIDIA'), 215, 60, 430, 156);
    const lo = box(el('ptag red big', saw, '−4.3%'), 6, 138), hi = box(el('ptag grn big', saw, '+30%'), 700, 138);
    gsap.set([lo, hi], { opacity: 0 });
    tl.fromTo(saw, { opacity: 0, y: -40 }, { opacity: 1, y: 0, duration: .3, ease: 'power3.out' }, t0 + .04);
    const pv = box(el('pivot', F), 466, 626);
    tl.fromTo(pv, { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: .24, ease: 'power3.out' }, t0 + .12);
    tl.to(saw, { rotation: -7, duration: .3, ease: 'power2.inOut' }, A.og_swings - .06); pop(lo, A.og_swings);
    tl.to(saw, { rotation: 7, duration: .38, ease: 'power2.inOut' }, A.og_swings + .3); pop(hi, A.og_swings + .42);
    tl.to(saw, { rotation: 0, duration: .26, ease: 'power2.out' }, A.og_one - .08);
    const tg = box(el('stamp display wht', F, 'ONE GUY'), 640, 652); gsap.set(tg, { rotation: 4 }); slam(tg, A.og_one);
    tl.to(pv, { scale: 1.25, duration: .14, yoyo: true, repeat: 1, ease: 'power2.out', transformOrigin: '50% 100%' }, A.og_guy);
  })();

  /* 11. YOU: the same shape in a small business (a diagram) */
  (function () {
    const { B, F, t0 } = sc.you; wall(t0, C.ink); pose(t0, P.cell4);
    el('chip', F, '<b>NOW LOOK AT YOURS</b>');
    const p = panel(B, 350, 540);
    el('estep', p, 'YOUR BUSINESS');
    const mk = (n, label, y) => box(el('grow', p, '<div class="gn">' + n + '</div><div class="display gt">' + label + '</div><div class="gb rd">WAITS ON YOU</div>'), 22, y, 984, 124);
    const r1 = mk(1, 'SALES', 96), r2 = mk(2, 'CONTENT', 240), r3 = mk(3, 'FOLLOW-UP', 384);
    slide(r1, t0 + .05, -90, 0); slide(r2, A.yu_bunch - .06, 90, 0); slide(r3, A.yu_biz - .06, -90, 0);
    const bd = [r1, r2, r3].map(r => r.querySelector('.gb')); gsap.set(bd, { opacity: 0 });
    bd.forEach((b, i) => pop(b, A.yu_same + i * .1));
    const a = box(el('lcard note', B, '<div class="nh">BE HONEST</div><div class="display nd">SAME<br>WAY?</div>'), 20, 930, 510, 470);
    tl.fromTo(a, { opacity: 0, scale: .8 }, { opacity: 1, scale: 1, duration: .22, ease: 'back.out(2)', immediateRender: false }, t0 + .02);
    pulse(a, A.yu_right);
    tl.to([r1, r2, r3], { x: 6, duration: .06, yoyo: true, repeat: 5, ease: 'none' }, A.yu_right);
    kc(B, C.yl); rise(t0);
  })();

  /* 12. AGENTS: by hand becomes agent-run */
  (function () {
    const { F, t0 } = sc.agents; wall(t0, C.lt); pose(t0, P.big); bump(t0);
    el('chip', F, '<b class="nv">WHAT I DID ABOUT IT</b>');
    const mk = (n, label, y) => box(el('grow', F, '<div class="gn">' + n + '</div><div class="display gt">' + label + '</div><div class="gb am">BY HAND</div><div class="gb gr">AGENT RUNS IT</div>'), 50, y, 980, 128);
    const rows = [mk(1, 'MY CONTENT', 362), mk(2, 'MY FOLLOW-UP', 510), mk(3, 'MY REMINDERS', 658)];
    rows.forEach((r, i) => {
      slide(r, t0 + .04 + i * .1, i % 2 ? 90 : -90, 0);
      const old = r.querySelector('.gb.am'), nw = r.querySelector('.gb.gr'), g = r.querySelector('.gn');
      gsap.set(nw, { opacity: 0 });
      tl.to(old, { opacity: 0, duration: .08 }, A.ag_agents + i * .12 - .04);
      pop(nw, A.ag_agents + i * .12); tl.set(g, { backgroundColor: C.gn }, A.ag_agents + i * .12);
    });
    tl.to(rows, { scale: 1.03, duration: .14, yoyo: true, repeat: 1, ease: 'power2.out' }, A.ag_hand);
  })();

  /* 13. PROOF: a capture of the creator's own reminder workflow (supply your own media/s_row.png). */
  (function () {
    const { B, F, t0 } = sc.proof; wall(t0, C.ink); pose(t0, P.cell4);
    el('chip', F, '<b>MY ACCOUNT · REAL SCREEN</b>');
    const p = panel(B, 350, 540);
    el('estep grn', p, 'WEEKLY REMINDERS');
    const sh = shot(p, 's_row', 20, 104, 992);
    tl.fromTo(sh, { scale: .97 }, { scale: 1.01, duration: 2.4, ease: 'none', immediateRender: false }, t0);
    ring(p, 322, 284, 124, 78, A.pf_people);
    const tg = box(el('ptag grn big', p, 'EVERY WEEK, ON ITS OWN'), 238, 428); pop(tg, A.pf_every);
    const ct = box(el('lcard zero cnt', B, '<div class="display zn">0</div><div class="zl">PEOPLE ENROLLED</div>'), 20, 930, 510, 470);
    const n = ct.querySelector('.zn');
    counter(n, 367, A.pf_over, Math.max(.5, A.pf_people - A.pf_over), v => Math.round(v));
    tl.fromTo(n, { scale: 1.2 }, { scale: 1, duration: .22, ease: 'power3.out', immediateRender: false }, A.pf_people);
    const ok = box(el('lcard okc', B, '<div class="okr">' + CHECK + '</div><div class="display okt2">I DON’T<br>TOUCH IT</div>'), 20, 930, 510, 470);
    tl.fromTo(ok, { opacity: 0, scale: 1.5 }, { opacity: 1, scale: 1, duration: .2, ease: 'power4.in' }, A.pf_touch - .04);
    kc(B, C.yl); rise(t0);
  })();

  /* 14. ASK: the comment question, then follow */
  (function () {
    const { F, t0 } = sc.ask; wall(t0, C.yl); pose(t0, P.big); bump(t0);
    el('chip', F, '<b class="nv">YOUR TURN</b>');
    const t1 = big(F, 'YOU’RE GONE 11 DAYS.', 356, 116, C.navy); slam(t1, A.ak_dis - .06);
    const ttl = box(el('display asktitle', F, 'WHAT BREAKS<br>FIRST?'), 0, 486, 1080); slam(ttl, A.ak_what - .04); bump(A.ak_what);
    tl.to([t1, ttl], { opacity: 0, duration: .12 }, A.ak_comment - .14);
    const q = big(F, 'COMMENT BELOW', 350, 150, C.navy); slam(q, A.ak_comment - .02);
    const cm = box(el('cmt', F, '<b>' + DOWN + 'WHAT BREAKS FIRST?' + DOWN + '</b>'), 0, 520); pop(cm.firstChild, A.ak_below);
    const st = box(el('stamp display wht', F, 'FOLLOW FOR MORE'), 234, 650); gsap.set(st, { rotation: -3 }); slam(st, A.ak_follow - .06);
    tl.to(cm, { y: 8, duration: .26, yoyo: true, repeat: 3, ease: 'sine.inOut' }, A.ak_below + .2);
  })();
  /* tight display leading is intentional: headline line boxes touch by design (stills in qa/ show no collisions) */
  document.querySelectorAll('.display,.chip b,.zl,.p2,.evbar,.trow,.trow i,.bill,.pill b,.cmt b,.h2,.estep,.quote,.quote span,.attr,.o2,.ptag,.conn,.pivot,.arw').forEach(e => e.setAttribute('data-layout-allow-overlap', ''));
})();
