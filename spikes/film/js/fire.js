// Fire under the hand (the owner's request). The mouse pointer is an arrow made of fire (hotspot at its tip), and every
// letter it touches catches fire and burns slowly, the way paper burns (6-10 s, each letter its own clock):
//   - small soft flames (thin licking tongues, blue root, orange-yellow body) grow out of the glyph itself: each burning
//     glyph is rendered once offscreen with the same font, its edge pixels are found, and the tongues rise from the
//     upward-facing edges near the moving char front, hugging the strokes - never hovering in the air above the letter;
//     they lean with the hand's motion and flicker in slow noise; a few embers drift up, a faint grey smoke wisp rises;
//   - a char front creeps across the glyph (left-right, right-left or bottom-up): ahead of it the letter is untouched,
//     on it a thin glowing ember edge, behind it charred ash;
//   - then the flame dies and the letter stays BURNT for good: pale ash with fine dark char grain, no glow.
// Text has exactly two looks: normal and burnt (a reload or a language switch re-renders it normal).
// Fire creeps on: a burning letter may light its close neighbour on the same line 0.6-1.5 s later, 1-3 letters away from
// where the hand lit it. Text never moves: the burn is a background clipped to the glyph (css «.ch.burning/.burnt»),
// driven by one registered number (--f) per letter; flames, glow, embers and smoke live on one canvas
// (pointer-events: none) whose rAF runs only while something burns or the pointer is in. Dark text on gold (primary
// buttons, the active language) chars dark instead of turning to pale ash, so it stays readable.
// Mouse only: touch, pen and reduced motion keep the system cursor and plain text.

const fine = matchMedia('(hover: hover) and (pointer: fine)');
const still = matchMedia('(prefers-reduced-motion: reduce)');
export const fireOn = () => fine.matches && !still.matches;

const ROOTS = '#panel, .hud, .places';                        // all visible text can burn
const SKIP = '.sr, .spark, script, style, title';
const MAX_FLAMES = 60;                                        // letter flames drawn at once
const MAX_BURN = 300;                                         // burning letters the canvas follows (the burn itself always completes)
const MAX_SMOKE = 90;

// ---------- per-letter spans (once per text node; whitespace stays plain text, so line breaking is unchanged) ----------
export function splitLetters(el) {
  if (!fireOn() || !el || !el.closest?.(ROOTS)) return;
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const nodes = []; while (walk.nextNode()) nodes.push(walk.currentNode);
  for (const n of nodes) {
    const p = n.parentElement;
    if (!n.nodeValue.trim() || p.classList.contains('ch') || p.closest(SKIP)) continue;
    const frag = document.createDocumentFragment();
    for (const part of n.nodeValue.split(/(\s+)/)) {
      if (!part) continue;
      if (/^\s+$/.test(part)) { frag.append(part); continue; }
      for (const c of part) { const s = document.createElement('span'); s.className = 'ch'; s.textContent = c; frag.append(s); }
    }
    n.replaceWith(frag);
  }
}

const lum = (c) => { const m = c.match(/[\d.]+/g); if (!m) return 1; if (m.length > 3 && +m[3] < 0.1) return 1;   // transparent (gold leaf): light
  return (0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]) / 255; };
const ease = (x) => x * x * (3 - 2 * x);

// ---------- the fire ----------
export function initFire() {
  if (!fireOn()) return;
  const root = document.documentElement;
  const cv = document.createElement('canvas'); cv.className = 'fire-cursor'; cv.setAttribute('aria-hidden', 'true');
  document.body.append(cv);
  const ctx = cv.getContext('2d');
  let W = 0, H = 0;
  const size = () => {
    const dpr = Math.min(2, devicePixelRatio || 1); W = innerWidth; H = innerHeight;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  size(); addEventListener('resize', size);

  const sprite = (a, b) => {
    const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
    const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, a); gr.addColorStop(0.42, b); gr.addColorStop(1, 'rgb(0 0 0 / 0)');
    g.fillStyle = gr; g.fillRect(0, 0, 64, 64); return c;
  };
  const SPR = [
    sprite('rgb(255 248 220)', 'rgb(255 214 140 / .55)'),    // white-gold
    sprite('rgb(255 200 100)', 'rgb(255 150 50 / .5)'),      // gold
    sprite('rgb(255 130 40 / .95)', 'rgb(230 80 20 / .42)'),  // ember
    sprite('rgb(190 55 20 / .8)', 'rgb(110 28 10 / .3)'),     // deep red
  ];
  const SPARK = sprite('rgb(255 236 190)', 'rgb(255 150 60 / .55)');
  const SMOKE = sprite('rgb(150 150 150 / .55)', 'rgb(120 120 125 / .25)');

  const tongues = [], embers = [], smoke = [], burning = [];
  let mx = -99, my = -99, px = -99, py = -99, vx = 0, wind = 0, present = false, hot = 0, hotWant = 0, raf = 0, last = 0, t = 0;
  // smooth flicker noise (incommensurate sines: slow, never repeats visibly)
  const nz = (x) => Math.sin(x * 0.37) * 0.5 + Math.sin(x * 0.91 + 1.3) * 0.3 + Math.sin(x * 1.73 + 2.1) * 0.2;

  const ember = (x, y, k = 1) => embers.push({ x, y, vx: (Math.random() - 0.5) * 0.5 * k, vy: -(0.35 + Math.random() * 0.6) * k,
    life: 0, max: 70 + Math.random() * 90, s: 0.6 + Math.random() * 0.7, seed: Math.random() * 6.28 });
  const tongue = (x, y, k) => tongues.push({ x, y, vx: (Math.random() - 0.5) * 0.3, vy: -(0.5 + Math.random() * 0.8) * k,
    life: 0, max: 9 + Math.random() * 10, s: (1.6 + Math.random() * 1.6) * k, seed: Math.random() * 6.28 });
  const puff = (x, y, s) => { if (smoke.length < MAX_SMOKE) smoke.push({ x, y, s, vx: (Math.random() - 0.5) * 0.15, vy: -(0.18 + Math.random() * 0.2),
    life: 0, max: 150 + Math.random() * 120, seed: Math.random() * 6.28 }); };

  // a teardrop flame standing at (x, y): h tall, w half-wide, tip swayed by `tip` (used by the cursor)
  function teardrop(x, y, h, w, tip, a, core = 1) {
    const layer = (sc, hs, stops, al) => {
      const Hh = h * hs, Wd = w * sc, tx = x + tip * hs;
      const g = ctx.createLinearGradient(x, y + Wd * 0.4, tx, y - Hh);
      for (const [o, c] of stops) g.addColorStop(o, c);
      ctx.globalAlpha = al * a; ctx.fillStyle = g; shape(x, y, Hh, Wd, tx, tip * hs); ctx.fill();
    };
    layer(1.25, 1.1, [[0, 'rgb(255 120 30 / 0)'], [0.15, 'rgb(255 110 30 / .55)'], [0.6, 'rgb(220 60 15 / .4)'], [1, 'rgb(150 30 10 / 0)']], 0.9);
    layer(0.95, 0.92, [[0, 'rgb(255 236 170 / .95)'], [0.35, 'rgb(255 190 80 / .9)'], [0.75, 'rgb(255 120 35 / .55)'], [1, 'rgb(230 70 20 / 0)']], 1);
    layer(0.5, 0.45, [[0, 'rgb(255 255 240 / 1)'], [0.6, 'rgb(255 240 190 / .85)'], [1, 'rgb(255 210 120 / 0)']], core);
  }
  function shape(x, y, Hh, Wd, tx, tip) {
    ctx.beginPath(); ctx.moveTo(tx, y - Hh);
    ctx.bezierCurveTo(x + Wd * 0.25 + tip * 0.55, y - Hh * 0.5, x + Wd, y - Hh * 0.22, x + Wd * 0.7, y - Wd * 0.05);
    ctx.quadraticCurveTo(x, y + Wd * 0.75, x - Wd * 0.7, y - Wd * 0.05);
    ctx.bezierCurveTo(x - Wd, y - Hh * 0.22, x - Wd * 0.25 + tip * 0.55, y - Hh * 0.5, tx, y - Hh);
  }
  // a thin licking tongue for the letters: blue at the root, orange-yellow body, soft and dim, never a cartoon blob
  function lick(x, y, h, w, tip, a) {
    if (h < 1.5) return;
    let g = ctx.createLinearGradient(x, y + w, x + tip, y - h);
    g.addColorStop(0, 'rgb(90 130 255 / .0)'); g.addColorStop(0.1, 'rgb(110 150 255 / .5)'); g.addColorStop(0.24, 'rgb(255 170 80 / .55)');
    g.addColorStop(0.55, 'rgb(255 130 40 / .42)'); g.addColorStop(1, 'rgb(190 60 15 / 0)');
    ctx.globalAlpha = a; ctx.fillStyle = g; shape(x, y, h, w, x + tip, tip); ctx.fill();
    g = ctx.createLinearGradient(x, y + w, x + tip * 0.6, y - h * 0.6);
    g.addColorStop(0, 'rgb(140 170 255 / .0)'); g.addColorStop(0.15, 'rgb(150 180 255 / .45)'); g.addColorStop(0.35, 'rgb(255 236 190 / .7)');
    g.addColorStop(1, 'rgb(255 200 110 / 0)');
    ctx.globalAlpha = a * 0.9; ctx.fillStyle = g; shape(x, y, h * 0.6, w * 0.45, x + tip * 0.6, tip * 0.6); ctx.fill();
  }

  // ---- the cursor: a classic arrow (tip = hotspot) whose body glows like coal and whose edges burn ----
  const ARROW = [[0, 0], [0, 17], [4.1, 13.2], [6.9, 19.6], [9.6, 18.4], [6.8, 12.2], [12, 12.2]];
  const FLAMES_ON_ARROW = [[0.6, 5, 12], [0.6, 11, 11], [3.5, 14.5, 9], [9.5, 12.6, 12], [8.6, 18.4, 8]];   // x, y on the outline, height
  const edges = ARROW.map((p, i) => [p, ARROW[(i + 1) % ARROW.length]]);
  const perim = edges.reduce((s, [a, b]) => s + Math.hypot(b[0] - a[0], b[1] - a[1]), 0);
  function onEdge(r) {                                        // a point at fraction r along the outline
    let d = r * perim;
    for (const [a, b] of edges) { const l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (d <= l) return [a[0] + (b[0] - a[0]) * d / l, a[1] + (b[1] - a[1]) * d / l]; d -= l; }
    return ARROW[0];
  }
  function arrowPath(x, y, k) { ctx.beginPath(); ARROW.forEach(([ax, ay], i) => (i ? ctx.lineTo : ctx.moveTo).call(ctx, x + ax * k, y + ay * k)); ctx.closePath(); }
  function drawArrow(x, y, k) {
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = 0.3 + 0.08 * nz(t * 1.1); const r = 18 * k; ctx.drawImage(SPR[2], x + 6 * k - r, y + 9 * k - r, r * 2, r * 2);   // warm light on the page
    const lean = Math.max(-6, Math.min(6, -vx * 0.5));        // the flames trail behind the motion
    FLAMES_ON_ARROW.forEach(([ax, ay, hh], i) => {             // little flames standing on the outline, each flickering its own way
      const h = hh * k * (0.75 + 0.35 * nz(t * (1.1 + i * 0.17) + i * 7));
      teardrop(x + ax * k, y + ay * k, h, 2.6 * k, lean + 1.2 * nz(t * 0.8 + i * 3), 0.95, 0.5);
    });
    ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1;
    const f = 0.85 + 0.15 * nz(t * 1.7 + 3);                  // the coal breathes
    const g = ctx.createLinearGradient(x, y, x + 8 * k, y + 19 * k);
    g.addColorStop(0, '#fffbe6'); g.addColorStop(0.3, `rgb(255 ${(200 * f) | 0} ${(90 * f) | 0})`);
    g.addColorStop(0.7, `rgb(${(240 * f) | 0} ${(100 * f) | 0} 25)`); g.addColorStop(1, '#8a2208');
    arrowPath(x, y, k); ctx.fillStyle = g; ctx.fill();
    ctx.lineJoin = 'round'; ctx.lineWidth = 1.3; ctx.strokeStyle = 'rgb(30 8 2 / .95)'; ctx.stroke();   // crisp dark rim: aimable on snow too
    arrowPath(x + 0.9, y + 1.6, k * 0.86); ctx.lineWidth = 0.7; ctx.strokeStyle = 'rgb(255 236 180 / .55)'; ctx.stroke();
  }

  // ---- letters ----
  // the glyph's outline: render it once offscreen (same font, size, baseline) and keep its edge pixels, the
  // upward-facing ones apart - tongues rise from those, so the fire grows out of the strokes themselves
  const off = document.createElement('canvas'), octx = off.getContext('2d', { willReadFrequently: true });
  function glyphEdges(glyph, font, w, h) {
    const PAD = 3, W2 = Math.ceil(w) + PAD * 2, H2 = Math.ceil(h) + 2;
    off.width = W2; off.height = H2;
    octx.font = font; const m = octx.measureText(glyph);
    const asc = m.fontBoundingBoxAscent, desc = m.fontBoundingBoxDescent;
    octx.fillStyle = '#fff'; octx.fillText(glyph, PAD, h * asc / (asc + desc || 1));
    const d = octx.getImageData(0, 0, W2, H2).data, A = (x, y) => (x < 0 || y < 0 || x >= W2 || y >= H2 ? 0 : d[(y * W2 + x) * 4 + 3]);
    const step = h > 40 ? 2 : 1, up = [], side = [];
    for (let y = 0; y < H2; y += step) for (let x = 0; x < W2; x += step) {
      if (A(x, y) < 128) continue;
      if (A(x, y - step) < 60) up.push([x - PAD, y]);
      else if (A(x - step, y) < 60 || A(x + step, y) < 60) side.push([x - PAD, y]);
    }
    return { up, side };
  }
  // edge points near the char front (local px); upward edges first, the stroke sides when none are close
  function rootsNear(e, way, pos, band) {
    const near = (p) => Math.abs((way === 'bu' ? p[1] : p[0]) - pos) < band;
    let list = e.up.filter(near);
    if (list.length < 2) list = list.concat(e.side.filter(near));
    return list;
  }
  // timeline of one letter (fractions of its 6-10 s): flame grows 0-.1, char front creeps .1-.82, flame dies .78-.92
  const FRONT0 = 0.1, FRONT1 = 0.82;
  const DIRS = [['90deg', 'lr'], ['270deg', 'rl'], ['0deg', 'bu']];
  function ignite(ch, hop = 0, maxHop = 0, dir = 0) {
    if (ch._fire || ch.classList.contains('burnt')) return;  // burning or already burnt: burnt stays burnt
    const r = ch.getBoundingClientRect(); if (!r.width) return;
    const now = performance.now(), dur = 6000 + Math.random() * 4000;
    const cs = getComputedStyle(ch), dark = lum(cs.color) < 0.35;
    // the front comes from where the fire came from: spread → from that side; the hand → any of three ways
    const [deg, way] = dir > 0 ? DIRS[0] : dir < 0 ? DIRS[1] : DIRS[(Math.random() * 3) | 0];
    const st = ch.style;
    st.setProperty('--w', `${r.width.toFixed(1)}px`); st.setProperty('--h', `${r.height.toFixed(1)}px`);
    st.setProperty('--dir', deg); st.setProperty('--norm', cs.color);
    const tt = cs.textTransform, c = ch.textContent;
    const glyph = tt === 'uppercase' ? c.toUpperCase() : tt === 'lowercase' ? c.toLowerCase() : c;
    const edge = glyphEdges(glyph, `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`, r.width, r.height);
    ch.classList.add('burning'); ch.classList.toggle('dark', dark); ch.classList.toggle('sm', parseFloat(cs.fontSize) < 22);
    ch._fire = ch.animate([{ '--f': 0 }, { '--f': 0, offset: FRONT0 }, { '--f': 1, offset: FRONT1 }, { '--f': 1 }],
      { duration: dur, easing: 'linear', fill: 'forwards' });
    // once the front has crossed the glyph it is burnt for good: ash with fine char grain (the flame dies on above it)
    ch._fire.onfinish = () => { ch._fire = null; };
    setTimeout(() => { ch.classList.replace('burning', 'burnt'); ch._fire?.cancel(); ch._fire = 'done'; }, dur * (FRONT1 + 0.01));
    if (burning.length >= MAX_BURN) burning.shift();
    const n = Math.max(2, Math.min(10, Math.round(r.height / 10)));   // many thin tongues on a big title, 2-3 on body text
    const tongues = Array.from({ length: n }, () => ({ hk: 0.1 + Math.random() * 0.22, ph: Math.random() * 60, a: 0.5 + Math.random() * 0.4 }));
    burning.push({ ch, t0: now, dur, way, edge, seed: Math.random() * 50, n, tongues,
      fade: ch.closest('.label, .rail .name, .hint-next'), station: ch.closest('.station'), lastPuff: 0 });
    wake();
    if (hop < maxHop) for (const d of dir ? [dir] : [-1, 1]) {   // the flame creeps on to a close neighbour
      if (Math.random() > 0.75) continue;
      setTimeout(() => { const n = neighbour(ch, d); if (n) ignite(n, hop + 1, maxHop, d); }, 600 + Math.random() * 900);
    }
  }
  function neighbour(ch, d) {
    const n = d > 0 ? ch.nextElementSibling : ch.previousElementSibling;
    if (!n || !n.classList.contains('ch')) return null;
    const a = ch.getBoundingClientRect(), b = n.getBoundingClientRect();
    if (Math.abs(a.top - b.top) > a.height * 0.5) return null;           // another line
    const gap = d > 0 ? b.left - a.right : a.left - b.right;
    return gap < a.height * 0.35 ? n : null;                             // a letter gap or one space: it creeps over
  }

  function tick(now) {
    raf = 0;
    const dt = Math.min(3, last ? (now - last) / 16.67 : 1); last = now; t += dt;
    hot += (hotWant - hot) * Math.min(1, 0.18 * dt);
    wind = wind * Math.pow(0.96, dt) + vx * 0.04 * dt;         // the air the hand stirs: the letter flames lean in it
    const k = 1.2 + hot * 0.2;                                // the arrow: a touch larger than a system one; swells over links
    ctx.clearRect(0, 0, W, H);

    // smoke first (under the flames): faint grey wisps that rise, spread and dissolve
    ctx.globalCompositeOperation = 'source-over';
    for (let i = smoke.length - 1; i >= 0; i--) {
      const p = smoke[i]; p.life += dt;
      const a = p.life / p.max; if (a >= 1) { smoke.splice(i, 1); continue; }
      p.vx += (Math.sin(t * 0.05 + p.seed) * 0.006 + wind * 0.0015) * dt;
      p.x += p.vx * dt; p.y += p.vy * dt;
      const s = p.s * (0.6 + a * 2.2);
      ctx.globalAlpha = 0.13 * Math.sin(Math.PI * Math.min(1, a * 1.15));
      ctx.drawImage(SMOKE, p.x - s, p.y - s, s * 2, s * 2);
    }

    ctx.globalCompositeOperation = 'lighter';
    let flames = 0;
    for (let i = burning.length - 1; i >= 0; i--) {
      const b = burning[i], ph = (now - b.t0) / b.dur;
      if (ph >= 1 || !b.ch.isConnected) { burning.splice(i, 1); continue; }
      if (b.station && !b.station.classList.contains('here')) continue;            // its station flew away: burns on unseen
      if (b.fade && +getComputedStyle(b.fade).opacity < 0.5) continue;              // a label that closed
      const r = b.ch.getBoundingClientRect(); if (!r.width) continue;
      // the ember line, as css draws it: --F = f * 136% - 6% (f runs linearly from FRONT0 to FRONT1)
      const f = Math.min(1, Math.max(0, (ph - FRONT0) / (FRONT1 - FRONT0)));
      const len = b.way === 'bu' ? r.height : r.width, along = Math.min(len, Math.max(0, (f * 1.36 - 0.06) * len));
      const pos = b.way === 'lr' ? along : b.way === 'rl' ? r.width - along : r.height - along;   // local px
      const env = Math.min(1, ph / 0.1) * (1 - ease(Math.min(1, Math.max(0, (ph - 0.78) / 0.14))));
      const s = r.height, band = Math.max(2.5, len * 0.16);
      const roots = rootsNear(b.edge, b.way, pos, band);
      if (!roots.length) continue;
      const mid = roots[(roots.length / 2) | 0], gx = r.left + mid[0], gy = r.top + mid[1];
      if (f > 0 && f < 1) { ctx.globalAlpha = 0.2 * env; const g = s * 0.32; ctx.drawImage(SPR[2], gx - g, gy - g, g * 2, g * 2); }   // ember glow on the stroke
      if (env > 0.02 && ++flames <= MAX_FLAMES) {
        const lean = Math.max(-0.55, Math.min(0.55, -wind * 0.06));                 // tip offset as a share of the tongue's height
        b.tongues.forEach((tg, j) => {                                               // thin tongues from the outline: own size, phase, opacity
          const p = roots[Math.max(0, Math.min(roots.length - 1, Math.floor(((j + 0.5) / b.n + 0.1 * nz(t * 0.04 + tg.ph)) * roots.length)))];
          const h = s * tg.hk * (0.6 + 0.4 * nz(t * 0.2 + tg.ph)) * env;
          const tip = h * (lean + 0.25 * nz(t * 0.16 + tg.ph * 3));                  // leans with the air, never lies flat
          lick(r.left + p[0], r.top + p[1] + Math.min(2, s * 0.02), h, Math.max(0.9, s * 0.03), tip, tg.a);
        });
        if (Math.random() < 0.012 * env * dt) ember(gx, gy, Math.max(0.5, s / 30));
      }
      if (ph > 0.18 && now - b.lastPuff > 450 + Math.random() * 500) { b.lastPuff = now; puff(gx, gy - s * 0.1, s * 0.3); }
    }
    // the cursor's edges burn: tongues lick up from random points of the outline
    if (present) {
      const n = (3 + hot * 2) * dt;
      for (let i = 0; i < n; i++) { const [ex, ey] = onEdge(Math.random() * 0.75); tongue(mx + ex * k, my + ey * k, 1.25 + hot * 0.35); }
      if (Math.random() < (0.03 + Math.min(0.2, Math.abs(vx) * 0.015)) * dt) ember(mx + 5, my + 8, 1);
    }
    for (let i = tongues.length - 1; i >= 0; i--) {
      const p = tongues[i]; p.life += dt;
      const a = p.life / p.max; if (a >= 1) { tongues.splice(i, 1); continue; }
      p.vx += Math.sin(t * 0.3 + p.seed) * 0.05 * dt;
      p.x += p.vx * dt; p.y += p.vy * dt; p.vy *= 0.98;
      const s = p.s * (1 - a * 0.5);
      ctx.globalAlpha = Math.pow(1 - a, 1.2) * 0.8;
      ctx.drawImage(SPR[Math.min(3, Math.floor(a * 3.6))], p.x - s, p.y - s * 1.4, s * 2, s * 2.8);
    }
    for (let i = embers.length - 1; i >= 0; i--) {                                   // embers drift up, waver, fade
      const p = embers[i]; p.life += dt;
      const a = p.life / p.max; if (a >= 1) { embers.splice(i, 1); continue; }
      p.vx += (Math.sin(t * 0.08 + p.seed) * 0.02 + wind * 0.002) * dt; p.vx *= 0.99;
      p.x += p.vx * dt; p.y += p.vy * dt; p.vy *= 0.995;
      const s = p.s * 2.2 * (1 - a * 0.5);
      ctx.globalAlpha = (1 - a) * (0.6 + 0.4 * Math.sin(t * 0.4 + p.seed * 5));
      ctx.drawImage(SPARK, p.x - s, p.y - s, s * 2, s * 2);
    }
    if (present) drawArrow(mx, my, k);
    ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
    vx *= Math.pow(0.82, dt);
    if (present || tongues.length || embers.length || smoke.length || burning.length) raf = requestAnimationFrame(tick); else last = 0;
  }
  function wake() { if (!raf) raf = requestAnimationFrame(tick); }

  // letters along the stroke catch fire (sampled every few px, so a fast flick still lights the whole path)
  function scorch(x0, y0, x1, y1) {
    const d = Math.hypot(x1 - x0, y1 - y0), n = Math.min(60, Math.max(1, Math.ceil(d / 5)));
    for (let i = 1; i <= n; i++) {
      const x = x0 + ((x1 - x0) * i) / n, y = y0 + ((y1 - y0) * i) / n;
      for (const [ox, oy] of [[0, 0], [3, 7]]) {              // the arrow's tip and its body just below
        const el = document.elementFromPoint(x + ox, y + oy);
        if (el && el.classList.contains('ch')) ignite(el, 0, 1 + Math.floor(Math.random() * 3));
      }
    }
  }

  let mraf = 0, pend = null;
  addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse') { present = false; root.classList.remove('fire-hand'); return; }
    pend = e;
    if (!present) { present = true; root.classList.add('fire-hand'); px = e.clientX; py = e.clientY; }
    mx = e.clientX; my = e.clientY;
    if (!mraf) mraf = requestAnimationFrame(() => {
      mraf = 0; const ev = pend;
      vx = vx * 0.5 + (ev.clientX - px) * 0.5;
      hotWant = ev.target.closest?.('a, button, [role="button"], [data-go], [data-copy]') ? 1 : 0;
      scorch(px, py, ev.clientX, ev.clientY);
      px = ev.clientX; py = ev.clientY;
    });
    wake();
  }, { passive: true });
  const away = () => { present = false; root.classList.remove('fire-hand'); };
  document.documentElement.addEventListener('pointerleave', away);
  document.addEventListener('pointerout', (e) => { if (!e.relatedTarget) away(); });
  addEventListener('blur', away);
  document.addEventListener('pointerdown', (e) => {          // a click throws a few embers
    if (e.pointerType !== 'mouse') return;
    for (let i = 0; i < 4; i++) ember(e.clientX, e.clientY, 1.4);
    wake();
  });
}
