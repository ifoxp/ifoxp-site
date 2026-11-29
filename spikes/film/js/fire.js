// Fire under the hand (the owner's request). The mouse pointer is an arrow made of fire (hotspot at its tip), and every
// letter it touches burns through three stages, each letter on its own clock (2-4 s):
//   a) ignite - a small real flame stands on the letter (canvas: flickering tongues, sparks), the glyph glows hot;
//   b) coal   - the glyph turns to charcoal with ember cracks that pulse (background-clip: text textures, css/film.css);
//   c) ash    - the ember dies to white-hot, then pale grainy ash, and the letter returns to its own colour.
// Fire spreads: a burning letter may light its neighbour on the same line when the gap is small, 1-3 letters away from
// where the hand lit it, 150-400 ms later. Text never moves: only colour, background (clipped to the glyph), text-shadow
// and filter are animated, on per-letter spans made once at load (and again for text a language switch or the counter
// rewrote). Dark text on gold (the primary buttons, the active language) burns dark - coal, never white - so it stays
// readable. One canvas (pointer-events: none) carries the cursor, the letter flames and the sparks; its rAF runs only
// while something burns or the pointer is in. Mouse only: touch, pen and reduced motion keep the system cursor.

const fine = matchMedia('(hover: hover) and (pointer: fine)');
const still = matchMedia('(prefers-reduced-motion: reduce)');
export const fireOn = () => fine.matches && !still.matches;

const ROOTS = '#panel, .hud, .places';                        // all visible text can burn
const SKIP = '.sr, .spark, script, style, title';
const MAX_FLAMES = 60;                                        // letter flames drawn at once (the CSS burn itself is never capped)
const MAX_BURN = 220;                                         // letters whose cracks the canvas follows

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

// ---------- the burn of one letter (Web Animations; textures in css/film.css «.ch.burning») ----------
const sh = (...l) => l.join(', ');
const lum = (c) => { const m = c.match(/[\d.]+/g); if (!m) return 1; if (m.length > 3 && +m[3] < 0.1) return 1;   // transparent (gold leaf): light
  return (0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]) / 255; };

function burnFrames(dark, small) {
  const q = Array.from({ length: 5 }, () => 0.55 + Math.random() * 0.45);   // its own ember pulse
  const zero = sh('0 0 1px rgb(0 0 0 / 0)', '0 0 1px rgb(0 0 0 / 0)', '0 0 1px rgb(0 0 0 / 0)');
  const coal = (v, base) => ({ color: base,
    textShadow: sh(`0 0 1px rgb(255 150 50 / ${v})`, `0 0 3px rgb(255 100 25 / ${0.85 * v})`, `0 0 9px rgb(200 55 12 / ${0.5 * v})`) });
  if (dark) return [                                          // dark text on gold: chars and embers, never white
    { offset: 0, color: '#4a1000', textShadow: sh('0 0 3px rgb(255 244 210 / .95)', '0 0 8px rgb(255 130 30 / .9)', '0 -3px 12px rgb(255 90 20 / .5)') },
    { offset: 0.18, ...coal(1, '#2a140a') }, { offset: 0.28, ...coal(q[0], '#2a140a') }, { offset: 0.36, ...coal(1, '#2a140a') },
    { offset: 0.44, ...coal(q[1], '#2a140a') }, { offset: 0.52, ...coal(1, '#2a140a') },
    { offset: 0.7, color: '#2a1a0c', textShadow: zero },
    { offset: 1 },
  ];
  const C = small ? ['#9a5a34', '#8e522f', '#a8643a'] : ['#5a3322', '#52301f', '#603624'];   // small text: a lighter coal, still readable
  return [
    { offset: 0, color: '#fffbea', textShadow: sh('0 0 3px rgb(255 236 170 / .95)', '0 0 10px rgb(255 140 40 / .85)', '0 -4px 16px rgb(255 80 20 / .6)') },
    { offset: 0.08, color: '#ffd47a', textShadow: sh('0 0 2px rgb(255 210 120 / .9)', '0 0 9px rgb(255 120 30 / .8)', '0 -5px 18px rgb(230 70 15 / .5)') },
    { offset: 0.2, ...coal(1, C[0]) },                        // charcoal: dark glyph, ember rim (the cracks are on the canvas)
    { offset: 0.28, ...coal(q[0], C[1]) }, { offset: 0.36, ...coal(1, C[2]) },
    { offset: 0.44, ...coal(q[1], C[1]) }, { offset: 0.52, ...coal(1, C[2]) }, { offset: 0.58, ...coal(q[2], C[0]) },
    { offset: 0.66, color: '#ffe4b8', backgroundColor: 'rgb(217 210 199 / 0)',      // white coal
      textShadow: sh('0 0 3px rgb(255 230 180 / .85)', '0 0 9px rgb(255 160 70 / .45)', '0 0 1px rgb(0 0 0 / 0)') },
    { offset: 0.74, color: '#efe6d8', backgroundColor: '#d9d2c7', textShadow: zero },
    { offset: 0.8, color: 'rgb(217 210 199 / 0)' },           // ash: the grain shows through (css: background-clip: text)
    { offset: 0.92, color: 'rgb(236 230 218 / 0)', backgroundColor: '#ebe5da' },
    { offset: 1 },                                            // back to the letter's own colour
  ];
}

// ---------- the flame ----------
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
  const SPARK = sprite('rgb(255 244 210)', 'rgb(255 170 70 / .6)');
  // ember cracks: a turbulence vein tile, painted into the glyph with fillText while the letter is coal
  let CRACKS = null;
  const crackImg = new Image();
  crackImg.onload = () => { CRACKS = ctx.createPattern(crackImg, 'repeat'); };
  crackImg.src = getComputedStyle(root).getPropertyValue('--cracks').trim().replace(/^url\(["']?|["']?\)$/g, '');

  const tongues = [], embers = [], burning = [];   // loose flame bits, sparks, letters with a flame on them
  let mx = -99, my = -99, px = -99, py = -99, vx = 0, present = false, hot = 0, hotWant = 0, raf = 0, last = 0, t = 0;
  const nz = (x) => Math.sin(x * 0.37) * 0.5 + Math.sin(x * 0.91 + 1.3) * 0.3 + Math.sin(x * 1.73 + 2.1) * 0.2;

  const spark = (x, y, k = 1) => embers.push({ x, y, vx: (Math.random() - 0.5) * 0.9 * k, vy: -(0.6 + Math.random() * 1.1) * k,
    life: 0, max: 40 + Math.random() * 50, s: 0.9 + Math.random(), seed: Math.random() * 6.28 });
  const tongue = (x, y, k) => tongues.push({ x, y, vx: (Math.random() - 0.5) * 0.3, vy: -(0.5 + Math.random() * 0.8) * k,
    life: 0, max: 9 + Math.random() * 10, s: (1.6 + Math.random() * 1.6) * k, seed: Math.random() * 6.28 });

  // a teardrop flame standing at (x, y): h tall, w half-wide, tip swayed by `tip`
  function teardrop(x, y, h, w, tip, a, core = 1) {
    const layer = (sc, hs, stops, al) => {
      const Hh = h * hs, Wd = w * sc, tx = x + tip * hs;
      const g = ctx.createLinearGradient(x, y + Wd * 0.4, tx, y - Hh);
      for (const [o, c] of stops) g.addColorStop(o, c);
      ctx.globalAlpha = al * a; ctx.fillStyle = g; ctx.beginPath();
      ctx.moveTo(tx, y - Hh);
      ctx.bezierCurveTo(x + Wd * 0.25 + tip * hs * 0.55, y - Hh * 0.5, x + Wd, y - Hh * 0.22, x + Wd * 0.7, y - Wd * 0.05);
      ctx.quadraticCurveTo(x, y + Wd * 0.75, x - Wd * 0.7, y - Wd * 0.05);
      ctx.bezierCurveTo(x - Wd, y - Hh * 0.22, x - Wd * 0.25 + tip * hs * 0.55, y - Hh * 0.5, tx, y - Hh);
      ctx.fill();
    };
    layer(1.25, 1.1, [[0, 'rgb(255 120 30 / 0)'], [0.15, 'rgb(255 110 30 / .55)'], [0.6, 'rgb(220 60 15 / .4)'], [1, 'rgb(150 30 10 / 0)']], 0.9);
    layer(0.95, 0.92, [[0, 'rgb(255 236 170 / .95)'], [0.35, 'rgb(255 190 80 / .9)'], [0.75, 'rgb(255 120 35 / .55)'], [1, 'rgb(230 70 20 / 0)']], 1);
    layer(0.5, 0.45, [[0, 'rgb(255 255 240 / 1)'], [0.6, 'rgb(255 240 190 / .85)'], [1, 'rgb(255 210 120 / 0)']], core);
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
  function ignite(ch, hop = 0, maxHop = 0, dir = 0) {
    const now = performance.now();
    if (ch._until > now) return;                              // already burning
    const r = ch.getBoundingClientRect(); if (!r.width) return;
    const dur = 2000 + Math.random() * 2000;
    ch._until = now + dur;
    ch._fx?.cancel();
    ch.classList.add('burning');
    const cs = getComputedStyle(ch), dark = lum(cs.color) < 0.35;
    ch._fx = ch.animate(burnFrames(dark, parseFloat(cs.fontSize) < 22), { duration: dur, easing: 'linear' });
    ch._fx.onfinish = () => { ch.classList.remove('burning'); ch._fx = null; };
    const tt = cs.textTransform, c = ch.textContent;
    const glyph = tt === 'uppercase' ? c.toUpperCase() : tt === 'lowercase' ? c.toLowerCase() : c;
    const font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    ctx.font = font; const m = ctx.measureText(glyph);
    const asc = m.fontBoundingBoxAscent, desc = m.fontBoundingBoxDescent;
    for (let i = burning.length - 1; i >= 0; i--) if (burning[i].ch === ch) burning.splice(i, 1);
    if (burning.length >= MAX_BURN) burning.shift();
    burning.push({ ch, t0: now, dur, flame: dur * (0.3 + Math.random() * 0.1), seed: Math.random() * 50,
      ox: 0.25 + Math.random() * 0.5, k: 0.35 + Math.random() * 0.65, ox2: Math.random(), k2: 0.3 + Math.random() * 0.5,   // its own size and seat
      glyph, font, base: asc / (asc + desc || 1), px: parseFloat(cs.fontSize) });
    wake();
    if (hop < maxHop) for (const d of dir ? [dir] : [-1, 1]) {   // the fire walks to a close neighbour on the same line
      if (Math.random() > 0.75) continue;
      setTimeout(() => { const n = neighbour(ch, d); if (n) ignite(n, hop + 1, maxHop, d); }, 150 + Math.random() * 250);
    }
  }
  function neighbour(ch, d) {
    const n = d > 0 ? ch.nextElementSibling : ch.previousElementSibling;
    if (!n || !n.classList.contains('ch')) return null;
    const a = ch.getBoundingClientRect(), b = n.getBoundingClientRect();
    if (Math.abs(a.top - b.top) > a.height * 0.5) return null;           // another line
    const gap = d > 0 ? b.left - a.right : a.left - b.right;
    return gap < a.height * 0.35 ? n : null;                             // a letter gap or one space: it jumps
  }

  function tick(now) {
    raf = 0;
    const dt = Math.min(3, last ? (now - last) / 16.67 : 1); last = now; t += dt;
    hot += (hotWant - hot) * Math.min(1, 0.18 * dt);
    const k = 1.2 + hot * 0.2;                                // a touch larger than a system arrow; over a link it swells a little
    ctx.clearRect(0, 0, W, H);

    // letter flames: born with the ignite, die down as the letter turns to coal
    ctx.globalCompositeOperation = 'lighter';
    let flames = 0;
    for (let i = burning.length - 1; i >= 0; i--) {
      const b = burning[i], el = now - b.t0;
      if (el >= b.dur * 0.62 || !b.ch.isConnected) { burning.splice(i, 1); continue; }
      const r = b.ch.getBoundingClientRect(); if (!r.width) continue;
      const ph = el / b.dur;
      if (CRACKS && ph > 0.15) {                              // coal: glowing cracks inside the glyph, pulsing
        const env2 = Math.min(1, (ph - 0.15) / 0.08) * Math.min(1, (0.62 - ph) / 0.1);
        const sc = Math.max(0.35, b.px / 70); CRACKS.setTransform(new DOMMatrix([sc, 0, 0, sc, b.seed * 7, b.seed * 3]));
        ctx.fillStyle = CRACKS; ctx.font = b.font;
        const pulse = 0.7 + 0.3 * nz(t * 0.55 + b.seed), gy = r.top + r.height * b.base;
        ctx.globalAlpha = env2; ctx.fillText(b.glyph, r.left, gy);                        // two passes: the veins glow
        ctx.globalAlpha = env2 * pulse; ctx.fillText(b.glyph, r.left, gy);
      }
      const age = el / b.flame;
      if (age >= 1 || ++flames > MAX_FLAMES) continue;
      const env = Math.min(1, age / 0.08) * Math.pow(1 - age, 0.8);
      const x = r.left + r.width * b.ox, y = r.top + r.height * 0.22, s = r.height;   // seated on the letter, rising above it
      const h = s * b.k * (0.7 + 0.3 * nz(t * 0.8 + b.seed)) * env, w = Math.max(2, r.width * 0.36) * (0.75 + 0.25 * env);
      teardrop(x, y, h, w, s * 0.1 * nz(t * 0.6 + b.seed * 2), 0.8, 0.3);
      teardrop(x + r.width * (b.ox2 - 0.5), y + s * 0.08, h * b.k2, w * 0.7, s * 0.12 * nz(t * 0.9 + b.seed * 3), 0.7, 0.15);   // a second, ragged tongue
      if (Math.random() < 0.45 * env * dt) tongue(x + (Math.random() - 0.5) * r.width * 0.6, y - h * 0.7, s / 22);
      if (Math.random() < 0.035 * env * dt) spark(x, y - h * 0.6, 0.8);
    }
    // the cursor's edges burn: tongues lick up from random points of the outline
    if (present) {
      const n = (3 + hot * 2) * dt;
      for (let i = 0; i < n; i++) { const [ex, ey] = onEdge(Math.random() * 0.75); tongue(mx + ex * k, my + ey * k, 1.25 + hot * 0.35); }
      if (Math.random() < (0.04 + Math.min(0.25, Math.abs(vx) * 0.02)) * dt) spark(mx + 5, my + 8, 0.9);
    }
    for (let i = tongues.length - 1; i >= 0; i--) {
      const p = tongues[i]; p.life += dt;
      const a = p.life / p.max; if (a >= 1) { tongues.splice(i, 1); continue; }
      p.vx += Math.sin(t * 0.3 + p.seed) * 0.05 * dt;          // flicker: each tongue sways
      p.x += p.vx * dt; p.y += p.vy * dt; p.vy *= 0.98;
      const s = p.s * (1 - a * 0.5);
      ctx.globalAlpha = Math.pow(1 - a, 1.2) * 0.8;
      ctx.drawImage(SPR[Math.min(3, Math.floor(a * 3.6))], p.x - s, p.y - s * 1.4, s * 2, s * 2.8);   // tall: tongues, not balls
    }
    for (let i = embers.length - 1; i >= 0; i--) {
      const p = embers[i]; p.life += dt;
      const a = p.life / p.max; if (a >= 1) { embers.splice(i, 1); continue; }
      p.vx += Math.sin(t * 0.12 + p.seed) * 0.03 * dt; p.vx *= 0.99;
      p.x += p.vx * dt; p.y += p.vy * dt; p.vy *= 0.993;
      const s = p.s * 2.4 * (1 - a * 0.6);
      ctx.globalAlpha = (1 - a) * (0.65 + 0.35 * Math.sin(t * 0.9 + p.seed * 5));
      ctx.drawImage(SPARK, p.x - s, p.y - s, s * 2, s * 2);
    }
    if (present) drawArrow(mx, my, k);
    ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
    vx *= Math.pow(0.82, dt);
    if (present || tongues.length || embers.length || burning.length) raf = requestAnimationFrame(tick); else last = 0;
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
  document.addEventListener('pointerdown', (e) => {          // a click throws a few sparks
    if (e.pointerType !== 'mouse') return;
    for (let i = 0; i < 5; i++) spark(e.clientX, e.clientY, 1.3);
    wake();
  });
}
