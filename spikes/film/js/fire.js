// Fire under the hand (the owner's request): the mouse pointer becomes a small living flame, and the letters it
// touches catch fire - each heats to a gold-white glow, then cools through ember and a scorched warm tone back to its
// own colour over ~1.2 s, so a stroke leaves a fading burnt trail. Text never moves and never fades out: only colour
// and text-shadow are animated (Web Animations on per-letter spans made once at load, and again for text a language
// switch rewrote; dark-on-gold primary buttons keep their own forge sparks instead). The flame is a canvas overlay (pointer-events: none) that also carries the embers and the sparks.
// Mouse only: touch, pen and reduced motion keep the system cursor and static text.

const fine = matchMedia('(hover: hover) and (pointer: fine)');
const still = matchMedia('(prefers-reduced-motion: reduce)');
export const fireOn = () => fine.matches && !still.matches;

const ROOTS = '#panel, .hud .brand';                          // text that can burn
const SKIP = '.runes, .sr, .torchlight, .spark, .btn.primary, [aria-hidden="true"]:not(.l2), script, style';

// ---------- per-letter spans (once per text node; whitespace stays plain text, so line breaking is unchanged) ----------
export function splitLetters(el) {
  if (!fireOn() || !el || !el.closest(ROOTS)) return;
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

// ---------- a letter catches fire ----------
const sh = (...l) => l.join(', ');
function burn(ch, now, spark) {
  if (ch._lit && now - ch._lit < 180) return;                // still burning hot: let it be
  ch._lit = now;
  ch._fx?.cancel();
  const f = 0.8 + Math.random() * 0.4;                        // every letter flickers its own way
  const keep = '0 1px 2px rgb(0 0 0 / .65)';                  // the dark under-shadow keeps it readable on any frame
  ch._fx = ch.animate([
    { color: '#fff7e0', textShadow: sh(keep, `0 0 ${3 * f}px rgb(255 236 180 / .95)`, `0 0 ${9 * f}px rgb(255 150 50 / .85)`, `0 -3px ${15 * f}px rgb(255 90 20 / .55)`) },
    { offset: 0.09, color: '#ffd77e', textShadow: sh(keep, `0 0 ${2 * f}px rgb(255 205 110 / .8)`, `0 0 ${7 * f}px rgb(255 120 30 / .7)`, `0 -4px ${17 * f}px rgb(230 70 15 / .45)`) },
    { offset: 0.17, color: '#ffeab0', textShadow: sh(keep, `0 0 ${3 * f}px rgb(255 225 150 / .9)`, `0 0 ${10 * f}px rgb(255 140 40 / .8)`, `0 -5px ${16 * f}px rgb(255 90 20 / .5)`) },
    { offset: 0.32, color: '#ffa94d', textShadow: sh(keep, '0 0 3px rgb(255 120 35 / .65)', '0 0 8px rgb(200 60 15 / .45)', '0 -4px 12px rgb(150 40 10 / .25)') },
    { offset: 0.55, color: '#d58a4e', textShadow: sh(keep, '0 0 2px rgb(150 55 15 / .5)', '0 0 5px rgb(90 30 10 / .35)', '0 -2px 6px rgb(60 20 5 / .15)') },
    { offset: 0.78, color: '#c9a17c', textShadow: sh(keep, '0 0 1px rgb(80 30 10 / .25)', '0 0 2px rgb(0 0 0 / 0)', '0 0 2px rgb(0 0 0 / 0)') },
    {},                                                       // back to the letter's own colour and shadow
  ], { duration: 1100 + Math.random() * 300, easing: 'linear' });
  if (spark && Math.random() < 0.22) {
    const r = ch.getBoundingClientRect();
    spark(r.left + Math.random() * r.width, r.top + r.height * (0.2 + Math.random() * 0.4));
  }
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

  // soft round sprites in fire colours (drawn once; particles just stamp them)
  const sprite = (a, b) => {
    const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
    const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, a); gr.addColorStop(0.42, b); gr.addColorStop(1, 'rgb(0 0 0 / 0)');
    g.fillStyle = gr; g.fillRect(0, 0, 64, 64); return c;
  };
  const SPR = [
    sprite('rgb(255 252 236)', 'rgb(255 226 160 / .55)'),    // white-gold core
    sprite('rgb(255 214 120)', 'rgb(255 160 60 / .5)'),      // gold
    sprite('rgb(255 140 50 / .95)', 'rgb(235 85 20 / .42)'),  // ember
    sprite('rgb(190 55 20 / .8)', 'rgb(110 28 10 / .3)'),     // deep red tip
  ];
  const SPARK = sprite('rgb(255 244 210)', 'rgb(255 170 70 / .6)');

  const flames = [], embers = [];
  let mx = -99, my = -99, px = -99, py = -99, vx = 0, present = false, hot = 0, hotWant = 0, raf = 0, last = 0, t = 0;

  const spark = (x, y, k = 1) => embers.push({ x, y, vx: (Math.random() - 0.5) * 0.9 * k, vy: -(0.6 + Math.random() * 1.1) * k,
    life: 0, max: 45 + Math.random() * 55, s: 1 + Math.random() * 1.1, seed: Math.random() * 6.28 });

  // smooth flicker noise (a few incommensurate sines: never repeats visibly)
  const nz = (x) => Math.sin(x * 0.37) * 0.5 + Math.sin(x * 0.91 + 1.3) * 0.3 + Math.sin(x * 1.73 + 2.1) * 0.2;

  // the flame body: a teardrop standing on the hotspot, its tip swaying and trailing behind the motion
  function body(x, y, k) {
    const h = (24 + 5 * nz(t * 0.9)) * k * (1 + Math.min(0.35, Math.abs(lean) * 0.012));
    const w = (6.2 + 0.8 * nz(t * 1.3 + 4)) * k;
    const tip = lean + 2.2 * nz(t * 0.7 + 9) * k;               // the tip's x offset
    const layer = (sc, hs, stops, alpha) => {
      const H = h * hs, Wd = w * sc, tx = x + tip * hs;
      const g = ctx.createLinearGradient(x, y + Wd * 0.4, tx, y - H);
      for (const [o, c] of stops) g.addColorStop(o, c);
      ctx.globalAlpha = alpha; ctx.fillStyle = g; ctx.beginPath();
      ctx.moveTo(tx, y - H);
      ctx.bezierCurveTo(x + Wd * 0.25 + tip * hs * 0.55, y - H * 0.5, x + Wd, y - H * 0.22, x + Wd * 0.7, y - Wd * 0.05);
      ctx.quadraticCurveTo(x, y + Wd * 0.75, x - Wd * 0.7, y - Wd * 0.05);
      ctx.bezierCurveTo(x - Wd, y - H * 0.22, x - Wd * 0.25 + tip * hs * 0.55, y - H * 0.5, tx, y - H);
      ctx.fill();
    };
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = 0.28; const r = 20 * k; ctx.drawImage(SPR[2], x - r, y - r * 1.25, r * 2, r * 2);   // warm light on the page
    layer(1.25, 1.12, [[0, 'rgb(255 120 30 / .0)'], [0.15, 'rgb(255 110 30 / .55)'], [0.6, 'rgb(220 60 15 / .4)'], [1, 'rgb(150 30 10 / 0)']], 0.9);
    layer(0.95, 0.92, [[0, 'rgb(255 236 170 / .95)'], [0.35, 'rgb(255 190 80 / .9)'], [0.75, 'rgb(255 120 35 / .55)'], [1, 'rgb(230 70 20 / 0)']], 1);
    layer(0.5, 0.45, [[0, 'rgb(255 255 245 / 1)'], [0.6, 'rgb(255 240 190 / .85)'], [1, 'rgb(255 210 120 / 0)']], 1);
  }

  let lean = 0;
  function tick(now) {
    raf = 0;
    const dt = Math.min(3, last ? (now - last) / 16.67 : 1); last = now; t += dt;
    hot += (hotWant - hot) * Math.min(1, 0.18 * dt);
    lean += (Math.max(-14, Math.min(14, -vx * 0.9)) - lean) * Math.min(1, 0.25 * dt);
    const k = 1 + hot * 0.35;                                 // over a link or button the flame grows: "you can click"
    if (present) {
      if (Math.random() < 0.55 * dt) {                        // loose tongues licking off the tip
        flames.push({ x: mx + lean * 0.6 + (Math.random() - 0.5) * 4 * k, y: my - 16 * k, vx: (Math.random() - 0.5) * 0.3 - vx * 0.05,
          vy: -(0.6 + Math.random() * 0.8) * k, life: 0, max: 10 + Math.random() * 10, s: (2.4 + Math.random() * 2) * k, seed: Math.random() * 6.28 });
      }
      if (Math.random() < (0.04 + Math.min(0.25, Math.abs(vx) * 0.02)) * dt) spark(mx + lean * 0.5, my - 14 * k, 0.9);
    }
    ctx.clearRect(0, 0, W, H);
    ctx.globalCompositeOperation = 'lighter';
    for (let i = flames.length - 1; i >= 0; i--) {
      const p = flames[i]; p.life += dt;
      const a = p.life / p.max; if (a >= 1) { flames.splice(i, 1); continue; }
      p.vx += Math.sin(t * 0.25 + p.seed) * 0.045 * dt;        // flicker: the tongue sways
      p.x += p.vx * dt; p.y += p.vy * dt; p.vy *= 0.985;
      const s = p.s * (1 - a * 0.6);
      ctx.globalAlpha = Math.pow(1 - a, 1.4) * 0.7;
      ctx.drawImage(SPR[Math.min(3, 1 + Math.floor(a * 3))], p.x - s, p.y - s, s * 2, s * 2);
    }
    for (let i = embers.length - 1; i >= 0; i--) {
      const p = embers[i]; p.life += dt;
      const a = p.life / p.max; if (a >= 1) { embers.splice(i, 1); continue; }
      p.vx += Math.sin(t * 0.12 + p.seed) * 0.03 * dt; p.vx *= 0.99;
      p.x += p.vx * dt; p.y += p.vy * dt; p.vy *= 0.993;
      const s = p.s * 2.4 * (1 - a * 0.6);
      ctx.globalAlpha = (1 - a) * (0.65 + 0.35 * Math.sin(t * 0.9 + p.seed * 5));   // embers twinkle as they rise
      ctx.drawImage(SPARK, p.x - s, p.y - s, s * 2, s * 2);
    }
    if (present) {
      body(mx, my, k);
      ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1;   // the hotspot: a white-hot point exactly at the pointer
      ctx.fillStyle = '#fffaf0'; ctx.beginPath(); ctx.arc(mx, my, 1.4, 0, 6.2832); ctx.fill();
    }
    ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
    vx *= Math.pow(0.82, dt);
    if (present || flames.length || embers.length) raf = requestAnimationFrame(tick); else last = 0;
  }
  const wake = () => { if (!raf) raf = requestAnimationFrame(tick); };

  // letters along the stroke catch fire (sampled every few px, so a fast flick still burns the whole path)
  function scorch(x0, y0, x1, y1) {
    const now = performance.now();
    const d = Math.hypot(x1 - x0, y1 - y0), n = Math.min(60, Math.max(1, Math.ceil(d / 5)));
    const seen = new Set();
    for (let i = 1; i <= n; i++) {
      const x = x0 + ((x1 - x0) * i) / n, y = y0 + ((y1 - y0) * i) / n;
      for (const [ox, oy] of [[0, 0], [0, -6]]) {             // the flame's foot and its first tongue
        const el = document.elementFromPoint(x + ox, y + oy);
        if (el && el.classList.contains('ch') && !seen.has(el)) { seen.add(el); burn(el, now, spark); }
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
    for (let i = 0; i < 5; i++) spark(e.clientX, e.clientY - 4, 1.3);
    wake();
  });
}
