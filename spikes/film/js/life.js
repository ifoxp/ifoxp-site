// The living frame (docs/INTERACTIVE.md): falling snow and drifting mist over the station still, in quality tiers so
// a weak machine gets the still alone. Snow everywhere reads by: flakes from sub-pixel (500 m off) to out-of-focus
// crystals, speed and drift falling with distance, gusts travelling across the valley, flakes fading where the frame
// is bright (snow, sky) and showing on dark wood and rock, and the pointer leaning the view (near snow moves more).
// Tier 2: real flakes - each one its own six-armed crystal (drawn once, 40 of
// them), tumbling as it falls (it turns edge-on and glints), the near ones big and out of focus; tier 1: soft dots;
// 0 nothing (reduced motion,
// data saver, few cores or little memory, or a frame rate that can't hold 45 fps in the first 2 s). The canvas draws
// at device pixel ratio 1 and stops while the tab is hidden. Every flake has a distance (near 0.8-3 m, mid 3-9, far
// 25-60, the valley's motes 60-500 m) and hides where the station's depth map (js/maps.js) says something nearer stands
// there: snow falls behind the trees and the rock, not over them; the mist likewise (a CSS mask from the same map).
// Water flow, wind in the plants and glow are js/living.js.
//   ?life=0|1|2 forces a tier (dev).
import { MW, MH, depthV, loadMaps, cover } from './maps.js';

const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const forced = new URLSearchParams(location.search).get('life');
const weak = (navigator.connection && navigator.connection.saveData) || (navigator.deviceMemory && navigator.deviceMemory < 4)
  || (navigator.hardwareConcurrency && navigator.hardwareConcurrency < 4);
// a phone (touch, small screen) starts at tier 1: soft dots read the same at its size and spare the battery
const phone = matchMedia('(pointer: coarse) and (hover: none) and (max-width: 760px), (pointer: coarse) and (hover: none) and (max-height: 500px)').matches;
// per station: how thick the snow is and how much mist hangs (the falls breathe spray, the summit is clear air)
const LOOK = { summit: [.6, .15], stones: [1, .35], tower: [.8, .3], falls: [.7, .8], portal: [1, .45], house: [1.2, .3] };

export function initLife(filmEl) {
  let tier = forced != null ? +forced : still || weak ? 0 : phone ? 1 : 2;
  const cv = document.createElement('canvas'); cv.className = 'life'; cv.setAttribute('aria-hidden', 'true');
  const mist = document.createElement('div'); mist.className = 'mist'; mist.setAttribute('aria-hidden', 'true');
  filmEl.querySelector('.scrim').before(mist, cv);
  const x = cv.getContext('2d', { alpha: true });
  let W = 0, H = 0, flakes = [], dust = [], raf = 0, last = 0, look = LOOK.summit, wind = 0;
  let lum = null, LW = 96, LH = 54, mx = 0, my = 0, ox = 0, oy = 0;   // the frame's brightness (small map) and the pointer's pull
  let hx = -1e4, hy = -1e4;                                 // the fire hand (js/fire.js): its heat melts and lifts the snow round it
  addEventListener('pointermove', (e) => { if (e.pointerType === 'touch') return;   // a finger is no hand: no lean, no heat left behind
    mx = e.clientX / innerWidth - .5; my = e.clientY / innerHeight - .5; const r = cv.getBoundingClientRect(); hx = e.clientX - r.left; hy = e.clientY - r.top; }, { passive: true });
  addEventListener('pointerleave', () => { hx = hy = -1e4; });
  let dep = null, box = null, sid = null;                   // the station's depth map and the still's cover box on the canvas
  const occ = (sx, sy, fv) => { if (!dep || !box) return 1;           // 1 = in clear air, 0 = behind something nearer than the flake
    const u = ((sx - box.x) / box.w * MW) | 0, v = ((sy - box.y) / box.h * MH) | 0; if (u < 0 || v < 0 || u >= MW || v >= MH) return 1;
    return Math.max(0, Math.min(1, 1 - (dep[v * MW + u] - fv) / 6)); };   // a soft edge of ~6 levels (~20 % in distance)
  const steam = [];                                        // where a flake melted: a breath of vapour rising
  let pull = null;                                          // hovering a place's marker on the summit: a gust runs to it {x, y, until}
  let dwell = 0;                                            // only after the pointer rests on a marker for 0.4 s (a pass over it is not a wish)
  document.addEventListener('pointerover', (e) => { const m = e.target.closest?.('.marker'); clearTimeout(dwell); if (!m) return;
    dwell = setTimeout(() => { const a = m.getBoundingClientRect(), r = cv.getBoundingClientRect();
      pull = { x: a.left + a.width / 2 - r.left, y: a.top + a.height / 2 - r.top, until: performance.now() + 1400 }; }, 400); });

  function readFrame() {                                   // where the frame is bright a flake hardly shows, on dark wood and rock it does
    const im = filmEl.querySelector('.still.on'); if (!im || !im.naturalWidth) return;
    const c = document.createElement('canvas'); c.width = LW; c.height = LH; const g = c.getContext('2d', { willReadFrequently: true });
    const b = box = cover(W, H, im.naturalWidth, im.naturalHeight);   // object-fit: cover at --opx/--opy
    g.drawImage(im, b.x * LW / W, b.y * LH / H, b.w * LW / W, b.h * LH / H);
    try { const d = g.getImageData(0, 0, LW, LH).data; lum = new Float32Array(LW * LH); for (let i = 0; i < lum.length; i++) lum[i] = (d[i * 4] * .3 + d[i * 4 + 1] * .59 + d[i * 4 + 2] * .11) / 255; } catch { lum = null; }
  }
  const seen = (fx, fy) => { if (!lum) return 1; const i = Math.min(LH - 1, Math.max(0, (fy / H * LH) | 0)) * LW + Math.min(LW - 1, Math.max(0, (fx / W * LW) | 0)); return Math.max(.12, 1.3 - 1.15 * lum[i]); };
  const gust = (t, fx) => 16 * Math.sin(t / 2900 - fx / W * 2.6) + 7 * Math.sin(t / 1150 - fx / W * 6.5 + 1.3);   // gusts travel across the valley
  const CRYSTALS = Array.from({ length: 40 }, (_, i) => crystal(i));
  function size() {
    W = cv.width = filmEl.clientWidth; H = cv.height = filmEl.clientHeight; readFrame();
    const n = Math.round(W * H / 9000 * look[0] * (tier === 2 ? .8 : 1));
    while (flakes.length < n) flakes.push(flake(true));
    flakes.length = n;
    const m = Math.round(W * H / 700 * look[0] * (tier === 2 ? 1 : .5));   // the valley's snow: fine and far, all the way to the ridges
    while (dust.length < m) dust.push(mote(true));
    dust.length = m;
  }
  function flake(anywhere) {                                // three depths: near ones big, fast and soft; far ones fine and slow
    const z = Math.random(); const d = z < .15 ? 2 : z < .5 ? 1 : 0;
    const fv = depthV([25, 3, .8][d] * (1 + Math.random() * [1.4, 2, 2.75][d]));   // its distance: far 25-60 m, mid 3-9, near 0.8-3
    return { fv, x: Math.random() * W, y: anywhere ? Math.random() * H : -10, d, r: [.7, 1.3, 2.6][d] * (.7 + Math.random() * .6),
      v: [18, 34, 70][d] * (.8 + Math.random() * .4), ph: Math.random() * 6.28, a: [.35, .55, .4][d],
      c: (Math.random() * CRYSTALS.length) | 0, s: [5, 10, 24][d] * (.7 + Math.random() * .7),   // its crystal and size (px)
      rot: Math.random() * 6.28, spin: (Math.random() - .5) * 2.4, tilt: Math.random() * 6.28, tumble: .8 + Math.random() * 2.2 };
  }
  function mote(anywhere) {                                 // a flake 50-500 m off: under a pixel to two, slow on screen, half lost in the air
    const far = Math.random();
    return { fv: depthV(60 + far * 440), x: Math.random() * W, y: anywhere ? Math.random() * H : -4, r: .35 + (1 - far) * .75, v: 5 + (1 - far) * 16,
      a: .12 + (1 - far) * .38, ph: Math.random() * 6.28 };
  }
  function frame(t) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(.05, last ? (t - last) / 1000 : 0); last = t;
    wind += (Math.sin(t / 3700) * 8 - wind) * dt;           // the slow drift of the whole air
    ox += (mx * 22 - ox) * dt * 2; oy += (my * 10 - oy) * dt * 2;   // the pointer leans the view: near snow moves more than far (parallax)
    x.clearRect(0, 0, W, H);
    x.fillStyle = '#eef3fa';
    for (const f of dust) {                                  // the far snow first: it is behind everything near
      f.y += f.v * dt; f.x += ((wind + gust(t, f.x)) * f.v / 40 + Math.sin(t / 1300 + f.ph) * 1.5) * dt;   // far flakes drift less on screen
      if (f.y > H + 4) Object.assign(f, mote(false));
      if (f.x > W + 4) f.x -= W + 8; else if (f.x < -4) f.x += W + 8;
      const sx = f.x + ox * f.v / 60, sy = f.y + oy * f.v / 60;
      const o_ = occ(sx, sy, f.fv); if (!o_) continue;
      x.globalAlpha = f.a * o_ * seen(sx, sy); x.fillRect(sx, sy, f.r * 2, f.r * 2);
    }
    for (let i = steam.length - 1; i >= 0; i--) {             // the vapour of melted flakes: a soft puff that rises and fades in a second
      const p_ = steam[i]; p_.y -= 28 * dt; p_.r += 14 * dt; p_.a -= .6 * dt;
      if (p_.a <= 0) { steam.splice(i, 1); continue; }
      const g_ = x.createRadialGradient(p_.x, p_.y, 0, p_.x, p_.y, p_.r); g_.addColorStop(0, 'rgba(236,240,246,.5)'); g_.addColorStop(1, 'rgba(236,240,246,0)');
      x.globalAlpha = p_.a; x.fillStyle = g_; x.beginPath(); x.arc(p_.x, p_.y, p_.r, 0, 6.283); x.fill();
    }
    for (const f of flakes) {
      f.y += f.v * dt; f.x += ((wind + gust(t, f.x)) * (f.d + 1) * .45 + Math.sin(t / 900 + f.ph) * 6) * dt;
      if (f.y > H + 10) Object.assign(f, flake(false));
      if (f.x > W + 10) f.x -= W + 20; else if (f.x < -10) f.x += W + 20;
      if (pull && t < pull.until) {                         // the gust carries the near snow toward the hovered place
        const ax = pull.x - f.x, ay = pull.y - f.y, al = Math.hypot(ax, ay) + 1, k_ = (pull.until - t) / 1400 * (f.d + 1);
        f.x += ax / al * 40 * k_ * dt; f.y += ay / al * 20 * k_ * dt;   // a breath, not a storm
      }
      let sx = f.x + ox * (f.d + 1), sy = f.y + oy * (f.d + 1);
      const ddx = sx - hx, ddy = sy - hy, dd = Math.hypot(ddx, ddy), R = 70 + f.d * 25;   // the hand's heat: the warm air rises and pushes
      if (dd < R) {
        const k_ = 1 - dd / R; f.x += ddx / (dd + 1) * k_ * 160 * dt; f.y -= k_ * (f.v + 90) * dt;   // flakes swerve out and up round it
        if (dd < R * .35) { if (tier === 2 && steam.length < 60) steam.push({ x: sx, y: sy, a: .5, r: f.s * .6 + 2 }); Object.assign(f, flake(false)); continue; }   // too close: it melts
        sx = f.x + ox * (f.d + 1); sy = f.y + oy * (f.d + 1);
      }
      const vis = seen(sx, sy) * occ(sx, sy, f.fv); if (!vis) continue;
      if (tier < 2) { x.globalAlpha = f.a * vis; x.beginPath(); x.arc(sx, sy, f.r, 0, 6.283); x.fillStyle = '#f4f7fb'; x.fill(); continue; }
      f.rot += f.spin * dt; f.tilt += f.tumble * dt;            // it spins in its plane and tumbles about an axis across it
      const face = Math.cos(f.tilt), k = CRYSTALS[f.c][f.d];       // edge-on it thins to a line; flat to the eye it glints
      x.setTransform(1, 0, 0, 1, sx, sy); x.rotate(f.rot); x.scale(1, Math.max(.08, Math.abs(face)));
      x.globalAlpha = f.a * vis * (.55 + .45 * Math.abs(face)) * (1 + .6 * Math.max(0, face) ** 12);
      x.drawImage(k, -f.s, -f.s, 2 * f.s, 2 * f.s);
      if (f.d === 2) {                                       // the nearest flakes smear a little along their fall (1/50 s shutter): a faint trail,
        x.setTransform(1, 0, 0, 1, sx, sy - f.v * .02); x.rotate(f.rot); x.scale(1, Math.max(.08, Math.abs(face)));   // never a streak (that reads as rain)
        x.globalAlpha *= .35; x.drawImage(k, -f.s, -f.s, 2 * f.s, 2 * f.s);
      }
      x.setTransform(1, 0, 0, 1, 0, 0);
    }
  }
  // a snow crystal: six arms with side branches (dendrite) or a hexagonal plate with ribs, each one different; drawn
  // three times - sharp (far), sharp (mid), out of focus (near, the lens is focused on the place, not on the air)
  function crystal(seed) {
    let q = seed * 9301 + 49297; const rnd = () => ((q = (q * 9301 + 49297) % 233280) / 233280);
    const plate = rnd() < .3, br = [], nb = 2 + ((rnd() * 4) | 0);
    for (let i = 0; i < nb; i++) br.push([.25 + rnd() * .6, .12 + rnd() * .35 * (1 - i / nb), 45 + rnd() * 25]);
    return [0, .6, 3.5].map((blur) => {
      const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
      g.translate(32, 32); g.filter = blur ? `blur(${blur}px)` : 'none';
      g.strokeStyle = '#f6f9ff'; g.fillStyle = 'rgba(246,249,255,.35)'; g.lineCap = 'round';
      if (plate) { g.beginPath(); for (let a = 0; a < 6; a++) g.lineTo(Math.cos(a * Math.PI / 3) * 13, Math.sin(a * Math.PI / 3) * 13); g.closePath(); g.fill(); }
      for (let a = 0; a < 6; a++) {
        g.save(); g.rotate(a * Math.PI / 3); g.lineWidth = 2.2; g.beginPath(); g.moveTo(0, 0); g.lineTo(28, 0); g.stroke(); g.lineWidth = 1.4;
        for (const [at, len, ang] of br) {
          const px = at * 28, l = len * 28, an = ang * Math.PI / 180;
          g.beginPath(); g.moveTo(px, 0); g.lineTo(px + Math.cos(an) * l, Math.sin(an) * l); g.moveTo(px, 0); g.lineTo(px + Math.cos(an) * l, -Math.sin(an) * l); g.stroke();
        }
        g.restore();
      }
      return c;
    });
  }
  // the mist hangs in the distance: nothing of it over what stands nearer than ~15-35 m (a small mask, cover-fitted in CSS)
  function mistMask(d) {
    const c = document.createElement('canvas'), w = 240, h = 135; c.width = w; c.height = h; const g = c.getContext('2d'), o = g.createImageData(w, h);
    const a = depthV(35), b = depthV(15);
    for (let y = 0; y < h; y++) for (let x_ = 0; x_ < w; x_++) {
      let s = 0; for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) s += d[(y * 4 + j) * MW + x_ * 4 + i];   // 4x4 average of the map
      o.data[(y * w + x_) * 4 + 3] = Math.round(255 * Math.max(0, Math.min(1, (b - s / 16) / (b - a))));
    }
    g.putImageData(o, 0, 0); mist.style.setProperty('--mask', `url(${c.toDataURL()})`);
  }
  function run(on) { if (on && !raf && tier > 0) { last = 0; raf = requestAnimationFrame(frame); } else if (!on && raf) { cancelAnimationFrame(raf); raf = 0; } }
  function apply() {
    document.documentElement.dataset.life = tier;
    if (tier === 0) { run(false); x.clearRect(0, 0, W, H); return; }
    size(); run(!document.hidden);
  }
  // the first 2 s decide: below 45 fps one tier down, below 25 none
  if (forced == null && tier > 0) {
    let n = 0, t0 = 0;
    const probe = (t) => { if (!t0) t0 = t; n++; if (t - t0 < 2000) return requestAnimationFrame(probe);
      const fps = n * 1000 / (t - t0); if (fps < 25) tier = 0; else if (fps < 45) tier = 1; apply(); };
    requestAnimationFrame(probe);
  }
  addEventListener('resize', () => tier > 0 && size());
  document.addEventListener('visibilitychange', () => run(!document.hidden));
  apply();
  return {
    setStation(id) {
      look = LOOK[id] || LOOK.summit; mist.style.setProperty('--mist', look[1]); sid = id;
      if (tier > 0) { size(); setTimeout(readFrame, 900); }      // after the new still has faded in
      loadMaps(id).then((m) => { if (sid !== id || !m) return; dep = m.depth; mistMask(m.depth); });
    },
    leave() { sid = dep = null; mist.style.removeProperty('--mask'); },   // in flight the clip is not this station's picture
  };
}
