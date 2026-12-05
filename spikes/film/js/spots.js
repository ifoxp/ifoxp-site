// Things in the frame that answer the pointer (the owner, 2026-12-05). Pixel-true: the station's ids map (stations/maps)
// says what is under the pointer, so only the thing itself reacts, not a box round it.
//   portal (ids 30): pointing at it, its runes and ring flare up (its own lit pixels, brighter, with a halo); a click (or the
//   panel's «Увійти в портал») opens it: the light surges, the frame flies into the ring, a flash, and the portal page loads.
// Later the Blender clips (the portal assembling and opening, the runes crumbling) take over the in-between frames.
import { loadMaps, cover, MW, MH } from './maps.js';

const PORTAL = 30;
const UI = '.sheet, .hud, .rail, .marker, .lang, a, button, input, label, [role="button"]';

export function initSpots(filmEl) {
  const root = document.documentElement;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const glow = ['spill', 'sharp', 'halo'].map((k) => {
    const c = document.createElement('canvas'); c.width = MW; c.height = MH; c.className = `spot-glow ${k}`; c.setAttribute('aria-hidden', 'true');
    filmEl.querySelector('.clip').before(c); return c;
  });
  const flash = document.createElement('div'); flash.className = 'spot-flash'; flash.setAttribute('aria-hidden', 'true'); filmEl.after(flash);
  let maps = null, centre = [.5, .5], over = 0, armed = 0, entering = false;

  // the portal's own lit pixels (its runes, the ring) from the still, where the glow map says it shines
  async function prepare() {
    const m = await loadMaps('portal'); if (!m || root.dataset.at !== 'portal') return;
    const im = new Image(); im.src = 'stations/portal.jpg'; await im.decode().catch(() => {});
    const x = glow[1].getContext('2d'); x.drawImage(im, 0, 0, MW, MH);
    const d = x.getImageData(0, 0, MW, MH), p = d.data; let sx = 0, sy = 0, sw = 0;
    const sm = new Float32Array(MW * MH);                        // the glow averaged over 5x5: lone specks in the fog at its foot drop out, the lines stay
    for (let yy = 2; yy < MH - 2; yy++) for (let xx = 2; xx < MW - 2; xx++) {
      let t = 0; for (let j = -2; j <= 2; j++) for (let k = -2; k <= 2; k++) { const q = (yy + j) * MW + xx + k; t += m.ids[q] === PORTAL ? m.glow[q] : 0; }
      sm[yy * MW + xx] = t / 25;
    }
    for (let i = 0; i < MW * MH; i++) {
      const yf = (i / MW | 0) / MH, foot = Math.min(1, Math.max(0, (yf - .85) / .07));   // the glowing mist at its foot: noisy, it stays as rendered
      const g = m.ids[i] === PORTAL ? Math.min(m.glow[i], sm[i] * 2.2) : 0, a = Math.min(1, Math.max(0, (g - 10) / 40)) * (1 - foot);
      p[i * 4 + 3] = a * 255;
      if (a) { const w = a * a; sx += (i % MW) * w; sy += ((i / MW) | 0) * w; sw += w; }
    }
    x.putImageData(d, 0, 0); glow[2].getContext('2d').drawImage(glow[1], 0, 0);
    if (sw) centre = [sx / sw / MW, sy / sw / MH];
    const y = glow[0].getContext('2d'), cx = centre[0] * MW, cy = centre[1] * MH, R = MH * .55;   // its light falls on the stones and the snow round it
    const gr = y.createRadialGradient(cx, cy, 0, cx, cy, R); gr.addColorStop(0, 'rgba(120,200,255,.55)'); gr.addColorStop(.45, 'rgba(70,150,235,.22)'); gr.addColorStop(1, 'rgba(40,110,220,0)');
    y.fillStyle = gr; y.fillRect(0, 0, MW, MH);
    maps = m;
  }

  // the still pixel under a client point (null off the frame), the frame box from the same cover maths as the stills
  function idAt(cx, cy) {
    if (!maps) return 0;
    const r = filmEl.getBoundingClientRect(), b = cover(r.width, r.height);
    const u = (cx - r.left - b.x) / b.w, v = (cy - r.top - b.y) / b.h;
    if (u < 0 || v < 0 || u >= 1 || v >= 1) return 0;
    return maps.ids[((v * MH) | 0) * MW + ((u * MW) | 0)];
  }
  const set = (on) => { if (on === over) return; over = on; root.classList.toggle('spot-portal', !!on); };

  document.addEventListener('pointermove', (e) => {
    if (entering || root.dataset.at !== 'portal' || root.classList.contains('flying')) return set(0);
    set(!e.target.closest?.(UI) && idAt(e.clientX, e.clientY) === PORTAL ? 1 : 0);
  }, { passive: true });
  document.addEventListener('pointerleave', () => set(0));

  // a click on the portal (a touch: the first tap lights it, the second goes in) or on the panel's button
  document.addEventListener('click', (e) => {
    if (entering || root.dataset.at !== 'portal') return;
    const btn = e.target.closest?.('.portal-btn');
    if (btn) { e.preventDefault(); enter(btn.href); return; }
    if (e.target.closest?.(UI) || idAt(e.clientX, e.clientY) !== PORTAL) { armed = 0; return; }
    if (e.pointerType === 'touch' && performance.now() - armed > 3000) { armed = performance.now(); set(1); return; }
    enter(document.querySelector('.portal-btn')?.href || '../portal/c/index.html');
  });

  async function enter(href) {
    if (reduced.matches) { location.href = href; return; }
    entering = true; set(1);
    const r = filmEl.getBoundingClientRect(), b = cover(r.width, r.height);
    filmEl.style.transformOrigin = `${b.x + centre[0] * b.w}px ${b.y + centre[1] * b.h}px`;
    root.classList.add('entering');                              // css: the panel and the HUD go, the light surges, the frame flies in
    await new Promise((ok) => setTimeout(ok, 1250));
    location.href = href;
  }
  addEventListener('pageshow', () => { entering = false; root.classList.remove('entering', 'spot-portal'); over = 0; filmEl.style.transformOrigin = ''; });   // back from the portal page (bfcache)

  // ready the glow on each arrival at the portal
  new MutationObserver(() => { if (root.dataset.at === 'portal' && !maps) prepare(); else if (root.dataset.at !== 'portal') set(0); })
    .observe(root, { attributes: true, attributeFilter: ['data-at'] });
  if (root.dataset.at === 'portal') prepare();
}
