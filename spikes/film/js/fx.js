// Snow and fire over the text (the owner's picks, 2026-12-02), on one canvas above the panel, never catching the pointer:
//  - snow settles ON THE LETTERS of the big titles, following each glyph's real outline seen from above (every serif,
//    the diagonal inside И, the crossbar of Ч): the glyph is drawn once off-screen and its top profile read per pixel;
//    steep stretches hold less snow (it slides);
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
  const prof = new Map();                                   // font + char -> {top: Float32Array per px column (NaN = no ink), max: per column}
  function profile(font, ch, fs) {
    const k = font + '|' + ch; if (prof.has(k)) return prof.get(k);
    const c = document.createElement('canvas'), w = Math.ceil(fs * 1.4) + 4, h = Math.ceil(fs * 1.6); c.width = w; c.height = h;
    const g = c.getContext('2d', { willReadFrequently: true }); g.font = font; g.textBaseline = 'alphabetic'; g.fillText(ch, 0, fs * 1.1);
    const m_ = g.measureText(ch);
    const d = g.getImageData(0, 0, w, h).data, top = new Float32Array(w).fill(NaN), max = new Float32Array(w);
    for (let x_ = 0; x_ < w; x_++) for (let y_ = 0; y_ < h; y_++) if (d[(y_ * w + x_) * 4 + 3] > 140) { top[x_] = y_ - fs * 1.1; break; }   // relative to the baseline
    for (let x_ = 0; x_ < w; x_++) { if (isNaN(top[x_])) continue;
      const l = isNaN(top[x_ - 1]) ? top[x_] - 9 : top[x_ - 1], r = isNaN(top[x_ + 1]) ? top[x_] - 9 : top[x_ + 1];
      const slope = Math.max(Math.abs(top[x_] - l), Math.abs(top[x_] - r)); max[x_] = 3.4 / (1 + slope * 1.3); }   // flat tops hold 3 px, slopes little, edges none
    const P = { top, max, w, asc: m_.fontBoundingBoxAscent, desc: m_.fontBoundingBoxDescent }; prof.set(k, P); return P;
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
        out.push({ el: c, l: r.left, r: r.left + P.w, x0: r.left, base, fs, P, burnt: c.classList.contains('burning') || c.classList.contains('burnt') });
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
    // a few flakes fall over the titles and land on the letter under them
    if (L.length && fall.length < 30 * boost && Math.random() < dt * 10 * boost) { const a = L[(Math.random() * L.length) | 0];
      fall.push({ x: a.l + Math.random() * (a.r - a.l), y: a.base - a.fs - 20 - Math.random() * (boost > 1 ? 60 : 160), v: 20 + Math.random() * 18, r: .9 + Math.random() * 1.1 }); }
    x.fillStyle = '#f4f8fd';
    for (let i = fall.length - 1; i >= 0; i--) {
      const f = fall[i]; f.y += f.v * dt * (boost > 1 ? 4 : 1); f.x += Math.sin(t / 700 + i) * 6 * dt;
      if (Math.hypot(f.x - hx, f.y - hy) < 40) { puff(f.x, f.y); fall.splice(i, 1); continue; }
      const a = L.find((q) => { if (f.x < q.l || f.x >= q.r) return false; const tp = q.P.top[(f.x - q.l) | 0]; return !isNaN(tp) && f.y >= q.base + tp - 1 && f.y < q.base + tp + 4; });
      if (a && !a.burnt) { let c = caps.get(a.el); if (!c || c.length !== a.P.w) caps.set(a.el, c = new Float32Array(a.P.w));
        const b = (f.x - a.l) | 0;                             // the flake spreads over 3-5 px of the surface it hit, never past its edge
        for (let o = -2; o <= 2; o++) { const q = b + o; if (q < 0 || q >= c.length || isNaN(a.P.top[q])) continue; c[q] = Math.min(a.P.max[q], c[q] + (o ? .35 : .7) * (boost > 1 ? 3 : 1)); }
        fall.splice(i, 1); continue; }
      if (f.y > H) { fall.splice(i, 1); continue; }
      x.globalAlpha = .8; x.beginPath(); x.arc(f.x, f.y, f.r, 0, 6.283); x.fill();
    }
    for (const a of L) {                                      // the caps of snow; the hand's heat or the letter's own fire melts them
      const c = caps.get(a.el); if (!c) continue;
      if (a.burnt) { if (c.some((v) => v > .3)) puff((a.l + a.r) / 2, a.base - a.fs * .6); caps.delete(a.el); continue; }
      const near = Math.abs((a.l + a.r) / 2 - hx) < 50 && Math.abs(a.base - a.fs * .6 - hy) < 60;
      x.globalAlpha = .95; x.beginPath(); let run = [];
      const flush = () => { if (run.length < 2) { run = []; return; }   // the snow's top edge forward, the glyph's own top line back
        x.moveTo(run[0][0], run[0][1]); for (const [px_, , ys] of run) x.lineTo(px_, ys);
        for (let q = run.length - 1; q >= 0; q--) x.lineTo(run[q][0], run[q][1]); x.closePath(); run = []; };
      for (let b = 0; b < c.length; b++) {
        const tp = a.P.top[b];
        if (near && c[b] > 0) { c[b] -= 5 * dt; if (Math.random() < dt * 2) puff(a.l + b, a.base + tp - 2); }
        if (isNaN(tp) || c[b] <= .15) { flush(); continue; }
        const y_ = a.base + tp + .6; run.push([a.l + b + .5, y_, y_ - c[b]]);
      }
      flush(); x.fill();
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
  function puff(px_, py_) { if (puffs.length < 40) puffs.push({ x: px_, y: py_, r: 3, a: .6 }); }
  document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(raf); raf = 0; } else if (!raf) { last = 0; raf = requestAnimationFrame(frame); } });
  raf = requestAnimationFrame(frame);
}
