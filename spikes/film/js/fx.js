// Snow and fire over the text (the owner's picks, 2026-12-02), on one canvas above the panel, never catching the pointer:
//  - snow settles on the top edges of the titles and cards in a thin ridge; the fire hand melts it (a breath of vapour);
//  - frost creeps in from the screen's corners while the visitor is idle; the hand's heat clears it where it passes;
//  - the hand sheds embers when it moves fast or clicks; an ember that meets a flake hisses out;
//  - a cold glint runs along the big titles' letters now and then (CSS, the .glint class, letters --i).
// Off with life tier 0 (js/life.js sets html[data-life]).
const EDGES = '.station.here :is(h1, h2, .ct, .card), .hud .brand';

export function initFx() {
  const root = document.documentElement;
  const cv = document.createElement('canvas'); cv.className = 'fx-top'; cv.setAttribute('aria-hidden', 'true'); document.body.append(cv);
  const x = cv.getContext('2d');
  let W = 0, H = 0, hx = -1e4, hy = -1e4, px = 0, py = 0, idle = 0, last = 0, raf = 0;
  const fall = [], embers = [], puffs = [], ridge = new Map();          // ridge: element -> heights (px) in 6 px bins along its top
  const frost = document.createElement('canvas'), fm = document.createElement('canvas');   // the frost pattern, and how far it has grown
  function size() {
    W = cv.width = innerWidth; H = cv.height = innerHeight; frost.width = fm.width = W; frost.height = fm.height = H;
    drawFrost();
  }
  function drawFrost() {                                      // feathery ice from the four corners: branching strokes, finer outwards
    const g = frost.getContext('2d'); g.clearRect(0, 0, W, H); g.strokeStyle = 'rgba(225,238,255,.55)'; g.lineCap = 'round';
    const arm = (x0, y0, a, len, w, depth) => {
      if (depth > 5 || len < 4) return;
      const x1 = x0 + Math.cos(a) * len, y1 = y0 + Math.sin(a) * len; g.lineWidth = w; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
      for (let i = 1; i <= 3; i++) { const t = i / 4, bx = x0 + (x1 - x0) * t, by = y0 + (y1 - y0) * t;
        arm(bx, by, a + 1.05 * (Math.random() < .5 ? 1 : -1) * (.7 + Math.random() * .5), len * (.3 + Math.random() * .25), w * .6, depth + 1); }
      arm(x1, y1, a + (Math.random() - .5) * .5, len * .7, w * .8, depth + 1);
    };
    for (const [cx, cy, a] of [[0, 0, .78], [W, 0, 2.36], [0, H, -.78], [W, H, -2.36]])
      for (let k = 0; k < 9; k++) arm(cx, cy, a + (Math.random() - .5) * 1.6, 60 + Math.random() * 90, 1.6, 0);
  }
  addEventListener('resize', size); size();
  addEventListener('pointermove', (e) => {
    const sp = Math.hypot(e.clientX - px, e.clientY - py); px = hx = e.clientX; py = hy = e.clientY; idle = 0;
    if (sp > 18 && embers.length < 80) for (let i = 0; i < Math.min(3, sp / 18); i++) ember(hx, hy, .6);
  }, { passive: true });
  addEventListener('pointerdown', (e) => { idle = 0; for (let i = 0; i < 10; i++) ember(e.clientX, e.clientY, 1.4); });
  addEventListener('pointerleave', () => { hx = hy = -1e4; });
  function ember(ex, ey, k) { embers.push({ x: ex, y: ey, vx: (Math.random() - .5) * 70 * k, vy: -(30 + Math.random() * 70) * k, life: 0, max: .8 + Math.random() * 1.2 }); }
  for (const h of document.querySelectorAll('h1.carve, h2.carve')) [...h.querySelectorAll('.ch')].forEach((c, i) => c.style.setProperty('--i', i));   // the glint's order
  function frame(t) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(.05, last ? (t - last) / 1000 : 0); last = t; idle += dt;
    x.clearRect(0, 0, W, H);
    if (root.dataset.life === '0') return;
    // frost: grows from the corners after 6 s idle, the hand's heat erases it
    const m = fm.getContext('2d');
    if (idle > 6) { m.globalCompositeOperation = 'source-over'; const r = Math.min(1, (idle - 6) / 40) * Math.hypot(W, H) * .32;
      for (const [cx, cy] of [[0, 0], [W, 0], [0, H], [W, H]]) { const g = m.createRadialGradient(cx, cy, 0, cx, cy, r + 1); g.addColorStop(0, 'rgba(0,0,0,.05)'); g.addColorStop(1, 'rgba(0,0,0,0)'); m.fillStyle = g; m.fillRect(0, 0, W, H); } }
    if (hx > -1e3) { m.globalCompositeOperation = 'destination-out'; const g = m.createRadialGradient(hx, hy, 0, hx, hy, 90); g.addColorStop(0, 'rgba(0,0,0,.35)'); g.addColorStop(1, 'rgba(0,0,0,0)'); m.fillStyle = g; m.fillRect(hx - 90, hy - 90, 180, 180); }
    x.save(); x.drawImage(fm, 0, 0); x.globalCompositeOperation = 'source-in'; x.drawImage(frost, 0, 0); x.restore();
    // snow settling on the text: a few flakes fall over the panel and land on the nearest top edge below them
    const els = [...document.querySelectorAll(EDGES)].filter((e) => e.offsetParent); const rects = els.map((e) => e.getBoundingClientRect());
    if (fall.length < 26 && Math.random() < dt * 9) { const e = rects[(Math.random() * rects.length) | 0]; if (e) fall.push({ x: e.left + Math.random() * e.width, y: e.top - 60 - Math.random() * 120, v: 22 + Math.random() * 20, r: 1 + Math.random() * 1.2 }); }
    x.fillStyle = '#f4f8fd';
    for (let i = fall.length - 1; i >= 0; i--) {
      const f = fall[i]; f.y += f.v * dt; f.x += Math.sin(t / 700 + i) * 8 * dt;
      const j = rects.findIndex((r) => f.x > r.left && f.x < r.right && f.y >= r.top - 1 && f.y < r.top + 6);
      if (j >= 0) { const r = rects[j], key = els[j]; let a = ridge.get(key); if (!a) ridge.set(key, a = new Float32Array(Math.ceil(r.width / 6) + 1));
        const b = Math.min(a.length - 1, Math.max(0, ((f.x - r.left) / 6) | 0)); a[b] = Math.min(4, a[b] + .9); if (b) a[b - 1] = Math.min(4, a[b - 1] + .4); if (b + 1 < a.length) a[b + 1] = Math.min(4, a[b + 1] + .4); fall.splice(i, 1); continue; }
      if (f.y > H) { fall.splice(i, 1); continue; }
      if (Math.hypot(f.x - hx, f.y - hy) < 40) { puff(f.x, f.y); fall.splice(i, 1); continue; }
      x.globalAlpha = .8; x.beginPath(); x.arc(f.x, f.y, f.r, 0, 6.283); x.fill();
    }
    els.forEach((e, j) => { const a = ridge.get(e); if (!a) return; const r = rects[j];       // the ridges, and the hand melting them
      x.globalAlpha = .9; x.beginPath(); x.moveTo(r.left, r.top);
      for (let b = 0; b < a.length; b++) { const bx = r.left + b * 6;
        if (Math.abs(bx - hx) < 46 && Math.abs(r.top - hy) < 46 && a[b] > .2) { a[b] -= 6 * dt; if (Math.random() < dt * 4) puff(bx, r.top - 2); }
        x.lineTo(bx, r.top - Math.max(0, a[b])); }
      x.lineTo(r.right, r.top); x.closePath(); x.fill(); });
    // embers: rise, cool, hiss out on a falling flake
    for (let i = embers.length - 1; i >= 0; i--) {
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
