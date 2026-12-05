// Things in the frame that answer the pointer (the owner, 2026-12-05). Pixel-true: the station's ids map (stations/maps)
// says what is under the pointer, so only the thing itself reacts, not a box round it.
//   portal (ids 30): pointing at it, its runes and ring flare up (its own lit pixels, brighter, with a halo); a click (or the
//   panel's «Увійти в портал») opens it: the light surges, the frame flies into the ring, a flash, and the portal page loads.
//   rune stones (ids 100+): a wave of light runs along the rune lines in the snow now and then (they can be pointed at);
//   pointing at a stone lights its edge with the lines' cold light and its card in the text; pointing at a card, its stone.
// Later the Blender clips (the portal assembling and opening, the runes crumbling) take over the in-between frames.
import { loadMaps, cover, MW, MH } from './maps.js';

const PORTAL = 30;
const UI = '.sheet, .hud, .rail, .marker, .lang, a, button, input, label, [role="button"]';
// the stones big enough to point at, and the card each one stands for (ids.json: runeagents, runeplanning, runevolumes, runelep)
const STONES = [100, 101, 102, 103, 107, 108, 110, 111, 112];
const CARD_STONE = [111, 103, 110, 108, 107];                     // stones.c1 .. c5 (runeagents 101 stands behind the panel on most screens)
const LINES = [104, 105, 106];                                   // the rune lines glowing in the snow between the stones

export function initSpots(filmEl) {
  const root = document.documentElement;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const canvas = (cls) => {
    const c = document.createElement('canvas'); c.width = MW; c.height = MH; c.className = `spot-glow ${cls}`; c.setAttribute('aria-hidden', 'true');
    filmEl.querySelector('.clip').before(c); return c;
  };
  const glow = ['spill', 'sharp', 'halo'].map((k) => canvas(`portal-${k}`));
  const stoneCv = canvas('stone'), linesCv = canvas('lines');
  const flash = document.createElement('div'); flash.className = 'spot-flash'; flash.setAttribute('aria-hidden', 'true'); filmEl.after(flash);
  const maps = {}, ready = {};
  let centre = [.5, .5], over = 0, armed = 0, entering = false, stoneOn = 0, stonePx = {}, stoneImg = null;
  const still = (id) => { const im = new Image(); im.src = `stations/${id}.jpg`; return im.decode().then(() => im, () => im); };
  const clamp01 = (v) => Math.min(1, Math.max(0, v));

  // the portal's own lit pixels (its runes, the ring) from the still, where the glow map says it shines
  async function preparePortal() {
    const m = await loadMaps('portal'); if (!m) return;
    const im = await still('portal');
    const x = glow[1].getContext('2d'); x.drawImage(im, 0, 0, MW, MH);
    const d = x.getImageData(0, 0, MW, MH), p = d.data; let sx = 0, sy = 0, sw = 0;
    const sm = new Float32Array(MW * MH);                        // the glow averaged over 5x5: lone specks in the fog at its foot drop out, the lines stay
    for (let yy = 2; yy < MH - 2; yy++) for (let xx = 2; xx < MW - 2; xx++) {
      let t = 0; for (let j = -2; j <= 2; j++) for (let k = -2; k <= 2; k++) { const q = (yy + j) * MW + xx + k; t += m.ids[q] === PORTAL ? m.glow[q] : 0; }
      sm[yy * MW + xx] = t / 25;
    }
    for (let i = 0; i < MW * MH; i++) {
      const yf = (i / MW | 0) / MH, foot = clamp01((yf - .85) / .07);   // the glowing mist at its foot: noisy, it stays as rendered
      const g = m.ids[i] === PORTAL ? Math.min(m.glow[i], sm[i] * 2.2) : 0, a = clamp01((g - 10) / 40) * (1 - foot);
      p[i * 4 + 3] = a * 255;
      if (a) { const w = a * a; sx += (i % MW) * w; sy += ((i / MW) | 0) * w; sw += w; }
    }
    x.putImageData(d, 0, 0); glow[2].getContext('2d').drawImage(glow[1], 0, 0);
    if (sw) centre = [sx / sw / MW, sy / sw / MH];
    const y = glow[0].getContext('2d'), cx = centre[0] * MW, cy = centre[1] * MH, R = MH * .55;   // its light falls on the stones and the snow round it
    const gr = y.createRadialGradient(cx, cy, 0, cx, cy, R); gr.addColorStop(0, 'rgba(120,200,255,.55)'); gr.addColorStop(.45, 'rgba(70,150,235,.22)'); gr.addColorStop(1, 'rgba(40,110,220,0)');
    y.fillStyle = gr; y.fillRect(0, 0, MW, MH);
    maps.portal = m;
  }

  // the stones: each one's pixels (for its lit edge) and the rune lines' lit pixels (for the wave)
  async function prepareStones() {
    const m = await loadMaps('stones'); if (!m) return;
    const im = await still('stones');
    const x = linesCv.getContext('2d'); x.drawImage(im, 0, 0, MW, MH);
    const d = x.getImageData(0, 0, MW, MH), p = d.data;
    for (let i = 0; i < MW * MH; i++) {
      const id = m.ids[i];
      p[i * 4 + 3] = LINES.includes(id) || (id === 0 && m.glow[i] > 12) ? 255 * clamp01((m.glow[i] - 6) / 30) : 0;
      if (STONES.includes(id)) (stonePx[id] ??= []).push(i);
    }
    x.putImageData(d, 0, 0);
    stoneImg = im; maps.stones = m;
  }
  function drawStone(id) {
    const x = stoneCv.getContext('2d'); x.clearRect(0, 0, MW, MH);
    if (!id || !stonePx[id]) return;
    x.drawImage(stoneImg, 0, 0, MW, MH);
    const d = x.getImageData(0, 0, MW, MH), p = d.data;
    const R = 3, px = stonePx[id]; let x0 = MW, x1 = 0, y0 = MH, y1 = 0;   // only round the stone itself: the whole frame took ~1 s
    for (const i of px) { const xx = i % MW, yy = i / MW | 0; x0 = Math.min(x0, xx); x1 = Math.max(x1, xx); y0 = Math.min(y0, yy); y1 = Math.max(y1, yy); }
    x0 = Math.max(R, x0 - 2 * R); x1 = Math.min(MW - R - 1, x1 + 2 * R); y0 = Math.max(R, y0 - 2 * R); y1 = Math.min(MH - R - 1, y1 + 2 * R);
    let keep = new Uint8Array(MW * MH); for (const i of px) keep[i] = 1;
    const grow = (src, on) => { const o = new Uint8Array(MW * MH);   // closing (grow, then shrink): the grass in front no longer pricks holes in it
      for (let yy = y0; yy <= y1; yy++) for (let xx = x0; xx <= x1; xx++) {
        let hit = !on; for (let j = -R; j <= R && hit !== on; j++) for (let k = -R; k <= R; k++) if (!!src[(yy + j) * MW + xx + k] === on) { hit = on; break; }
        o[yy * MW + xx] = hit ? 1 : 0; }
      return o; };
    keep = grow(grow(keep, true), false);
    for (let i = 0; i < MW * MH; i++) if (!keep[i]) p[i * 4 + 3] = 0;
    x.putImageData(d, 0, 0);
  }

  // the still pixel under a client point (0 off the frame), the frame box from the same cover maths as the stills
  function idAt(st, cx, cy) {
    const m = maps[st]; if (!m) return 0;
    const r = filmEl.getBoundingClientRect(), b = cover(r.width, r.height);
    const u = (cx - r.left - b.x) / b.w, v = (cy - r.top - b.y) / b.h;
    if (u < 0 || v < 0 || u >= 1 || v >= 1) return 0;
    return m.ids[((v * MH) | 0) * MW + ((u * MW) | 0)];
  }
  const setPortal = (on) => { if (on === over) return; over = on; root.classList.toggle('spot-portal', !!on); };
  const cards = () => [...document.querySelectorAll('.station[data-id="stones"] .cards > .card')];
  let swap = 0;
  function setStone(id, from) {                                  // from: 'frame' lights the card too, 'card' only the stone
    if (id === stoneOn) return;
    stoneOn = id; clearTimeout(swap);
    cards().forEach((c, k) => c.classList.toggle('rune-lit', !!id && from === 'frame' && CARD_STONE[k] === id));
    root.classList.remove('spot-stone');
    if (!id) return;
    swap = setTimeout(() => { drawStone(id); root.classList.add('spot-stone'); }, 90);
  }

  document.addEventListener('pointermove', (e) => {
    const at = root.dataset.at, off = entering || root.classList.contains('flying');
    if (at !== 'portal' || off) setPortal(0); else setPortal(!e.target.closest?.(UI) && idAt('portal', e.clientX, e.clientY) === PORTAL ? 1 : 0);
    if (at !== 'stones' || off) return setStone(0);
    const card = e.target.closest?.('.station[data-id="stones"] .cards > .card');
    if (card) return setStone(CARD_STONE[cards().indexOf(card)] || 0, 'card');
    const id = e.target.closest?.(UI) ? 0 : idAt('stones', e.clientX, e.clientY);
    setStone(STONES.includes(id) ? id : 0, 'frame');
  }, { passive: true });
  document.addEventListener('pointerleave', () => { setPortal(0); setStone(0); });

  // a click on the portal (a touch: the first tap lights it, the second goes in) or on the panel's button
  document.addEventListener('click', (e) => {
    if (entering || root.dataset.at !== 'portal') return;
    const btn = e.target.closest?.('.portal-btn');
    if (btn) { e.preventDefault(); enter(btn.href); return; }
    if (e.target.closest?.(UI) || idAt('portal', e.clientX, e.clientY) !== PORTAL) { armed = 0; return; }
    if (e.pointerType === 'touch' && performance.now() - armed > 3000) { armed = performance.now(); setPortal(1); return; }
    enter(document.querySelector('.portal-btn')?.href || '../portal/c/index.html');
  });

  async function enter(href) {
    if (reduced.matches) { location.href = href; return; }
    entering = true; setPortal(1);
    const r = filmEl.getBoundingClientRect(), b = cover(r.width, r.height);
    filmEl.style.transformOrigin = `${b.x + centre[0] * b.w}px ${b.y + centre[1] * b.h}px`;
    root.classList.add('entering');                              // css: the panel and the HUD go, the light surges, the frame flies in
    await new Promise((ok) => setTimeout(ok, 1250));
    location.href = href;
  }
  addEventListener('pageshow', () => { entering = false; root.classList.remove('entering', 'spot-portal'); over = 0; filmEl.style.transformOrigin = ''; });   // back from the portal page (bfcache)

  // ready a station's spots on arrival
  const arrive = () => {
    const at = root.dataset.at;
    if (at === 'portal') ready.portal ??= preparePortal(); else setPortal(0);
    if (at === 'stones') ready.stones ??= prepareStones(); else setStone(0);
  };
  new MutationObserver(arrive).observe(root, { attributes: true, attributeFilter: ['data-at'] });
  arrive();
}
