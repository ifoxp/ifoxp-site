// Snow and fire over the text (the owner's picks, 2026-12-02), on one canvas above the panel, never catching the pointer:
//  - snow settles ON THE LETTERS of the big titles: a small cap of snow on each letter's top (not on the box above it);
//    the fire hand melts it with a breath of vapour, and a letter that burns loses its snow;
//  - the hand sheds embers when it moves fast or clicks; an ember that meets a falling flake hisses out;
//  - a cold glint sweeps along the big titles every 9 s: their letters redrawn on the canvas with a moving light band
//    (a CSS filter on the letters dropped their clipped fill - the title vanished).
// Off with life tier 0 (js/life.js sets html[data-life]).
const TITLES = '.station.here :is(h1, h2).carve';
const CAP = .64, ASC = .924, DESC = .287;                 // Cormorant: cap height, ascent, descent (em): where a letter's top is

export function initFx() {
  const root = document.documentElement;
  const cv = document.createElement('canvas'); cv.className = 'fx-top'; cv.setAttribute('aria-hidden', 'true'); document.body.append(cv);
  const x = cv.getContext('2d');
  let W = 0, H = 0, hx = -1e4, hy = -1e4, px = 0, py = 0, last = 0, raf = 0;
  const fall = [], embers = [], puffs = [], caps = new Map();        // caps: letter -> snow heights (px) in 3 px bins across its top
  function size() { W = cv.width = innerWidth; H = cv.height = innerHeight; }
  addEventListener('resize', size); size();
  addEventListener('pointermove', (e) => {
    const sp = Math.hypot(e.clientX - px, e.clientY - py); px = hx = e.clientX; py = hy = e.clientY;
    if (sp > 18 && embers.length < 80) for (let i = 0; i < Math.min(3, sp / 18); i++) ember(hx, hy, .6);
  }, { passive: true });
  addEventListener('pointerdown', (e) => { for (let i = 0; i < 10; i++) ember(e.clientX, e.clientY, 1.4); });
  addEventListener('pointerleave', () => { hx = hy = -1e4; });
  function ember(ex, ey, k) { embers.push({ x: ex, y: ey, vx: (Math.random() - .5) * 70 * k, vy: -(30 + Math.random() * 70) * k, life: 0, max: .8 + Math.random() * 1.2 }); }
  const fsOf = new WeakMap();
  function letters() {                                       // each visible title letter: its box and the y of its cap top
    const out = [];
    for (const h of document.querySelectorAll(TITLES)) {
      if (!h.offsetParent) continue;
      for (const c of h.querySelectorAll('.ch')) {
        if (!c.textContent.trim()) continue;
        let fs = fsOf.get(c); if (!fs) fsOf.set(c, fs = parseFloat(getComputedStyle(c).fontSize));
        const r = c.getBoundingClientRect(); if (!r.width) continue;
        const base = r.top + (r.height - fs * (ASC + DESC)) / 2 + fs * ASC;
        out.push({ el: c, l: r.left + r.width * .12, r: r.right - r.width * .12, x0: r.left, base, fs, top: base - fs * CAP, burnt: c.classList.contains('burning') || c.classList.contains('burnt') });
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
    if (L.length && fall.length < 30 && Math.random() < dt * 10) { const a = L[(Math.random() * L.length) | 0];
      fall.push({ x: a.l + Math.random() * (a.r - a.l), y: a.top - 40 - Math.random() * 160, v: 20 + Math.random() * 18, r: .9 + Math.random() * 1.1 }); }
    x.fillStyle = '#f4f8fd';
    for (let i = fall.length - 1; i >= 0; i--) {
      const f = fall[i]; f.y += f.v * dt; f.x += Math.sin(t / 700 + i) * 6 * dt;
      if (Math.hypot(f.x - hx, f.y - hy) < 40) { puff(f.x, f.y); fall.splice(i, 1); continue; }
      const a = L.find((q) => f.x > q.l && f.x < q.r && f.y >= q.top - 1 && f.y < q.top + 5);
      if (a && !a.burnt) { let c = caps.get(a.el); const n = Math.max(2, Math.ceil((a.r - a.l) / 3));
        if (!c || c.length !== n) caps.set(a.el, c = new Float32Array(n));
        const b = Math.min(n - 1, Math.max(0, ((f.x - a.l) / 3) | 0)); c[b] = Math.min(3.2, c[b] + .8); if (b) c[b - 1] = Math.min(3.2, c[b - 1] + .35); if (b + 1 < n) c[b + 1] = Math.min(3.2, c[b + 1] + .35);
        fall.splice(i, 1); continue; }
      if (f.y > H) { fall.splice(i, 1); continue; }
      x.globalAlpha = .8; x.beginPath(); x.arc(f.x, f.y, f.r, 0, 6.283); x.fill();
    }
    for (const a of L) {                                      // the caps of snow; the hand's heat or the letter's own fire melts them
      const c = caps.get(a.el); if (!c) continue;
      if (a.burnt) { if (c.some((v) => v > .3)) puff((a.l + a.r) / 2, a.top - 2); caps.delete(a.el); continue; }
      const near = Math.abs((a.l + a.r) / 2 - hx) < 50 && Math.abs(a.top - hy) < 50;
      x.globalAlpha = .92; x.beginPath(); x.moveTo(a.l, a.top + .5);
      for (let b = 0; b < c.length; b++) { if (near && c[b] > 0) { c[b] -= 5 * dt; if (Math.random() < dt * 3) puff(a.l + b * 3, a.top - 2); }
        x.lineTo(a.l + b * 3 + 1.5, a.top + .5 - Math.max(0, c[b])); }
      x.lineTo(a.r, a.top + .5); x.closePath(); x.fill();
    }
    const ph = (t / 1000 % 9) / .9;                          // the glint: 0.9 s of every 9 s, a cold band running left to right
    if (ph < 1 && L.length) {
      const x0 = Math.min(...L.map((a) => a.x0)), x1 = Math.max(...L.map((a) => a.r)), bx = x0 + (x1 - x0 + 200) * ph - 100;
      const g = x.createLinearGradient(bx - 90, 0, bx + 90, 0); g.addColorStop(0, 'rgba(210,230,255,0)'); g.addColorStop(.5, 'rgba(225,240,255,.75)'); g.addColorStop(1, 'rgba(210,230,255,0)');
      x.save(); x.globalCompositeOperation = 'lighter'; x.fillStyle = g; x.globalAlpha = .55; x.textBaseline = 'alphabetic';
      for (const a of L) { if (a.burnt || a.r < bx - 120 || a.x0 > bx + 120) continue;
        if (!a.font) a.font = (({ fontStyle: s_, fontWeight: w_, fontSize: z_, fontFamily: f_ }) => `${s_} ${w_} ${z_} ${f_}`)(getComputedStyle(a.el));
        x.font = a.font; x.fillText(a.el.textContent, a.x0, a.base); }
      x.restore();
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
