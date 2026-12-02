// Snow and fire over the text (the owner's picks, 2026-12-02), on one canvas above the panel, never catching the pointer:
//  - snow settles ON THE LETTERS of the big titles, following each glyph's real outline seen from above (every serif,
//    the diagonal inside И, the crossbar of Ч): the glyph is drawn once off-screen and its top profile read per pixel;
//    the snow piles like sand - heaps and pyramids on the flats, sliding down slopes and spilling off the edges;
//    the fire hand melts it with a breath of vapour, and a letter that burns loses its snow;
//  - the hand sheds embers when it moves fast or clicks; an ember that meets a falling flake hisses out;
// Off with life tier 0 (js/life.js sets html[data-life]).
const TITLES = '.station.here :is(h1, h2).carve';

export function initFx() {
  const root = document.documentElement;
  const cv = document.createElement('canvas'); cv.className = 'fx-top'; cv.setAttribute('aria-hidden', 'true'); document.body.append(cv);
  const x = cv.getContext('2d');
  let W = 0, H = 0, hx = -1e4, hy = -1e4, px = 0, py = 0, last = 0, raf = 0;
  const fall = [], embers = [], puffs = [], caps = new Map();        // caps: letter -> snow heights (px) in 3 px bins across its top
  function size() { W = cv.width = innerWidth; H = cv.height = innerHeight; }
  let boost = 1;                                            // the test button: snow x25, falling 4x faster, landing 3x thicker; "clear" melts it all
  const tb = document.createElement('div'); tb.className = 'snow-test';
  tb.innerHTML = '<button type="button" data-b>сніг швидко</button><button type="button" data-c>очистити</button>'; document.body.append(tb);
  tb.querySelector('[data-b]').onclick = (e) => { boost = boost === 1 ? 25 : 1; e.target.textContent = boost === 1 ? 'сніг швидко' : 'сніг: звичайно'; };
  tb.querySelector('[data-c]').onclick = () => caps.clear();
  window.__snow = () => ({ max: Math.max(0, ...[...caps.values()].flatMap((c) => c.flatMap((col) => [...col]))), spilled: window.__spills || 0, fall: fall.length, caps: caps.size, total: [...caps.values()].reduce((s_, c) => s_ + c.reduce((t_, col) => t_ + col.reduce((u, v) => u + v, 0), 0), 0), surf: letters().slice(0, 3).map((q) => q.P.S.map((c) => c.length).join('')) });   // dev
  if (new URLSearchParams(location.search).has('snowtest')) tb.querySelector('[data-b]').click();   // ?snowtest: start fast (headless checks)
  addEventListener('resize', size); size();
  addEventListener('pointermove', (e) => {
    const sp = Math.hypot(e.clientX - px, e.clientY - py); px = hx = e.clientX; py = hy = e.clientY;
    if (sp > 18 && embers.length < 80) for (let i = 0; i < Math.min(3, sp / 18); i++) ember(hx, hy, .6);
  }, { passive: true });
  addEventListener('pointerdown', (e) => { for (let i = 0; i < 10; i++) ember(e.clientX, e.clientY, 1.4); });
  addEventListener('pointerleave', () => { hx = hy = -1e4; });
  function ember(ex, ey, k) { embers.push({ x: ex, y: ey, vx: (Math.random() - .5) * 70 * k, vy: -(30 + Math.random() * 70) * k, life: 0, max: .8 + Math.random() * 1.2 }); }
  const fsOf = new WeakMap();
  const prof = new Map();                                   // font + char -> the glyph's upward surfaces (all of them, not just the top)
  function profile(font, ch, fs) {
    const k = font + '|' + ch; if (prof.has(k)) return prof.get(k);
    const c = document.createElement('canvas'), w = Math.ceil(fs * 1.4) + 4, h = Math.ceil(fs * 1.6); c.width = w; c.height = h;
    const g = c.getContext('2d', { willReadFrequently: true }); g.font = font; g.textBaseline = 'alphabetic'; g.fillText(ch, 0, fs * 1.1);
    const m_ = g.measureText(ch), d = g.getImageData(0, 0, w, h).data, ink = (x_, y_) => d[(y_ * w + x_) * 4 + 3] > 140;
    // S[x] = surfaces in column x, top to bottom: {y (rel. to the baseline), L, R (index of the joined surface in the
    // neighbour column, -1 = an edge: snow spills off there)}. A surface = air above, ink below - the serif's top and
    // the diagonal inside И under it both count; snow reaches the lower one only by spilling off a ledge.
    const S = [];
    for (let x_ = 0; x_ < w; x_++) { const col = []; for (let y_ = 1; y_ < h; y_++) if (ink(x_, y_) && !ink(x_, y_ - 1)) col.push({ y: y_ - fs * 1.1, L: -1, R: -1 }); S.push(col); }
    for (let x_ = 0; x_ + 1 < w; x_++) for (let a_ = 0; a_ < S[x_].length; a_++) {
      let best = -1, bd = 2.6;                               // joined: the neighbour's surface within 2.6 px (a steeper step is an edge)
      S[x_ + 1].forEach((q, b_) => { const dd = Math.abs(q.y - S[x_][a_].y); if (dd < bd) { bd = dd; best = b_; } });
      if (best >= 0 && S[x_ + 1][best].L < 0) { S[x_][a_].R = best; S[x_ + 1][best].L = a_; }
    }
    const P = { S, w, asc: m_.fontBoundingBoxAscent, desc: m_.fontBoundingBoxDescent }; prof.set(k, P); return P;
  }
  function letters() {                                       // each visible title letter: its box and the y of its cap top
    const out = [];
    for (const h of document.querySelectorAll(TITLES)) {
      if (!h.offsetParent) continue;
      for (const c of h.querySelectorAll('.ch')) {
        if (!c.textContent.trim()) continue;
        let fs = fsOf.get(c); if (!fs) fsOf.set(c, fs = parseFloat(getComputedStyle(c).fontSize));
        const r = c.getBoundingClientRect(); if (!r.width) continue;
        let font = c._font, glyph = c._glyph; if (!font) { const cs = getComputedStyle(c); font = c._font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
          glyph = c._glyph = cs.textTransform === 'uppercase' ? c.textContent.toUpperCase() : cs.textTransform === 'lowercase' ? c.textContent.toLowerCase() : c.textContent; }   // the title is uppercase by CSS
        const P = profile(font, glyph, fs);
        const base = r.top + r.height * P.asc / (P.asc + P.desc);   // the span's box is the font's ascent + descent: its baseline sits there (as js/fire.js)
        out.push({ el: c, l: r.left, r: r.left + P.w, x0: r.left, base, fs, P, burnt: c.classList.contains('burning') });   // while it burns its snow melts; burnt to ash it takes snow again
      }
    }
    return out;
  }
  function frame(t) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(.05, last ? (t - last) / 1000 : 0); last = t;
    x.clearRect(0, 0, W, H);
    if (root.dataset.life === '0') return;
    const L = letters();
    // snow over the titles, a granular pile on every letter: a flake lands on the surface (the glyph's top + the snow
    // already there) and the pile relaxes like sand - wherever a column stands more than REPOSE px over its neighbour
    // the excess slides down to it; at the glyph's edge it spills off as a flake that falls on (to a lower stroke, the
    // next letter or away). So the snow builds rounded heaps and pyramids on the flat tops, thin on the slopes.
    for (let sp = dt * 30 * boost + Math.random(); L.length && sp >= 1 && fall.length < 70 * boost; sp--) { const a = L[(Math.random() * L.length) | 0];   // rate per second, any frame rate
      fall.push({ x: a.l + Math.random() * (a.r - a.l), y: a.base - a.fs * 1.1 - 20 - Math.random() * (boost > 1 ? 60 : 200), v: 24 + Math.random() * 22, r: .9 + Math.random() * 1.1, m: 1 }); }
    x.fillStyle = '#f4f8fd';
    const snowOf = (a) => { let c = caps.get(a.el); if (!c) caps.set(a.el, c = a.P.S.map((col) => new Float32Array(col.length))); return c; };
    for (let i = fall.length - 1; i >= 0; i--) {
      const f = fall[i], y0 = f.y; f.y += f.v * dt * (boost > 1 ? 3 : 1); f.x += (f.vx || Math.sin(t / 700 + i) * 6) * dt;
      if (Math.hypot(f.x - hx, f.y - hy) < 40) { puff(f.x, f.y); fall.splice(i, 1); continue; }
      let hit = null;                                       // the first surface (with its snow) the flake passed through this frame
      for (const q of L) { if (q.burnt || f.x < q.l || f.x >= q.r) continue; const b = (f.x - q.l) | 0, col = q.P.S[b]; if (!col || !col.length) continue;
        const c = caps.get(q.el);
        for (let k = 0; k < col.length; k++) { const sy = q.base + col[k].y - (c ? c[b][k] : 0); if (sy >= y0 - 1 && sy <= f.y + 1) { hit = [q, b, k]; break; } }
        if (hit) break; }
      if (hit) { snowOf(hit[0])[hit[1]][hit[2]] += .55 * f.m * (boost > 1 ? 2.5 : 1); fall.splice(i, 1); continue; }
      if (f.y > H) { fall.splice(i, 1); continue; }
      x.globalAlpha = .8; x.beginPath(); x.arc(f.x, f.y, f.r, 0, 6.283); x.fill();
    }
    const REPOSE = 2.1, LIP = 1.7;                           // snow is cohesive: it holds up to ~65 deg, and a 1.7 px lip at an edge before it spills
    for (const a of L) {                                      // relax the piles, draw them; the hand's heat or the letter's own fire melts them
      const c = caps.get(a.el); if (!c) continue;
      if (a.burnt) { puff((a.l + a.r) / 2, a.base - a.fs * .6); caps.delete(a.el); continue; }
      const S = a.P.S, n = S.length, lim = a.fs * .16;        // no heap taller than a sixth of the letter
      const top = (b, k) => a.base + S[b][k].y - c[b][k];
      for (let pass = 0; pass < 2; pass++) for (let b = 0; b < n; b++) for (let k = 0; k < S[b].length; k++) {
        if (c[b][k] <= 0) continue; if (c[b][k] > lim) c[b][k] = lim;
        for (const d of (b & 1 ? [1, -1] : [-1, 1])) {
          const nb = d > 0 ? S[b][k].R : S[b][k].L, q = b + d;
          if (nb < 0) {                                      // an edge: snow over the repose height there slides off and falls on
            if (c[b][k] > LIP) { const m = c[b][k] - LIP; c[b][k] -= m; spill(a.l + b + .5 + d * 1.5, top(b, k), m, d); }
            continue;
          }
          const dh = top(q, nb) - top(b, k) - REPOSE;
          if (dh > 0) { const m = Math.min(c[b][k], dh * .35); c[b][k] -= m; c[q][nb] += m; }
        }
      }
      const near = Math.abs((a.l + a.r) / 2 - hx) < 50 && Math.abs(a.base - a.fs * .6 - hy) < 60;
      x.globalAlpha = .96; x.beginPath();
      const seen_ = S.map((col) => new Uint8Array(col.length));
      for (let b = 0; b < n; b++) for (let k = 0; k < S[b].length; k++) {   // each snowy run along a surface: its snow line forward, the surface back
        if (near && c[b][k] > 0) { c[b][k] = Math.max(0, c[b][k] - 6 * dt); if (Math.random() < dt * 2) puff(a.l + b, a.base + S[b][k].y - 2); }
        if (seen_[b][k] || c[b][k] <= .12 || (S[b][k].L >= 0 && c[b - 1][S[b][k].L] > .12)) continue;   // start only at a run's left end
        const run = []; let bb = b, kk = k;
        while (kk >= 0 && c[bb][kk] > .12) { seen_[bb][kk] = 1; run.push([a.l + bb + .5, a.base + S[bb][kk].y + .6, a.base + S[bb][kk].y + .6 - c[bb][kk]]); kk = S[bb][kk].R; bb++; if (bb >= n) break; }
        if (run.length < 2) continue;
        x.moveTo(run[0][0], run[0][1]); for (const r_ of run) x.lineTo(r_[0], r_[2]); for (let q = run.length - 1; q >= 0; q--) x.lineTo(run[q][0], run[q][1]); x.closePath();
      }
      x.fill();
    }
    for (let i = embers.length - 1; i >= 0; i--) {             // embers: rise, cool, hiss out on a falling flake
      const p = embers[i]; p.life += dt; const k = p.life / p.max; if (k >= 1) { embers.splice(i, 1); continue; }
      p.vy += -20 * dt; p.vx *= .98; p.x += p.vx * dt; p.y += p.vy * dt;
      if (fall.some((f) => Math.abs(f.x - p.x) < 4 && Math.abs(f.y - p.y) < 4)) { puff(p.x, p.y); embers.splice(i, 1); continue; }
      x.globalAlpha = (1 - k) * .9; x.fillStyle = `rgb(255,${180 - k * 120 | 0},${80 - k * 60 | 0})`; x.beginPath(); x.arc(p.x, p.y, 1.6 * (1 - k * .5), 0, 6.283); x.fill();
    }
    for (let i = puffs.length - 1; i >= 0; i--) { const p = puffs[i]; p.y -= 24 * dt; p.r += 12 * dt; p.a -= .8 * dt; if (p.a <= 0) { puffs.splice(i, 1); continue; }
      const g = x.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r); g.addColorStop(0, 'rgba(236,241,247,.45)'); g.addColorStop(1, 'rgba(236,241,247,0)'); x.globalAlpha = p.a; x.fillStyle = g; x.beginPath(); x.arc(p.x, p.y, p.r, 0, 6.283); x.fill(); }
  }
  function spill(sx, sy, m, d) {                            // snow sliding off a ledge: gathers into a flake that drops on
    window.__spills = (window.__spills || 0) + m; spillAcc += m; if (spillAcc < .55) return; spillAcc = 0;
    if (fall.length < 160) fall.push({ x: sx + d * 1.5, y: sy + 1, v: 30 + Math.random() * 20, vx: d * (6 + Math.random() * 8), r: .9 + Math.random() * .6, m: 1 });
  }
  let spillAcc = 0;
  function puff(px_, py_) { if (puffs.length < 40) puffs.push({ x: px_, y: py_, r: 3, a: .6 }); }
  document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(raf); raf = 0; } else if (!raf) { last = 0; raf = requestAnimationFrame(frame); } });
  raf = requestAnimationFrame(frame);
}
