// The living frame (docs/INTERACTIVE.md): falling snow and drifting mist over the station still, in quality tiers so
// a weak machine gets the still alone. Tier 2 full, 1 half the snow and no mist drift, 0 nothing (reduced motion,
// data saver, few cores or little memory, or a frame rate that can't hold 45 fps in the first 2 s). The canvas draws
// at device pixel ratio 1 and stops while the tab is hidden. Water flow and wind on the grass come later from the
// final renders' masks (stations/<id>.mask.webp): setStation() is where they plug in.
//   ?life=0|1|2 forces a tier (dev).
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const forced = new URLSearchParams(location.search).get('life');
const weak = (navigator.connection && navigator.connection.saveData) || (navigator.deviceMemory && navigator.deviceMemory < 4)
  || (navigator.hardwareConcurrency && navigator.hardwareConcurrency < 4);
// per station: how thick the snow is and how much mist hangs (the falls breathe spray, the summit is clear air)
const LOOK = { summit: [.6, .15], stones: [1, .35], tower: [.8, .3], falls: [.7, .8], portal: [1, .45], house: [1.2, .3] };

export function initLife(filmEl) {
  let tier = forced != null ? +forced : still || weak ? 0 : 2;
  const cv = document.createElement('canvas'); cv.className = 'life'; cv.setAttribute('aria-hidden', 'true');
  const mist = document.createElement('div'); mist.className = 'mist'; mist.setAttribute('aria-hidden', 'true');
  filmEl.querySelector('.scrim').before(mist, cv);
  const x = cv.getContext('2d', { alpha: true });
  let W = 0, H = 0, flakes = [], raf = 0, last = 0, look = LOOK.summit, wind = 0;
  function size() {
    W = cv.width = filmEl.clientWidth; H = cv.height = filmEl.clientHeight;
    const n = Math.round(W * H / 9000 * look[0] * (tier === 2 ? 1 : .5));
    while (flakes.length < n) flakes.push(flake(true));
    flakes.length = n;
  }
  function flake(anywhere) {                                // three depths: near ones big, fast and soft; far ones fine and slow
    const z = Math.random(); const d = z < .15 ? 2 : z < .5 ? 1 : 0;
    return { x: Math.random() * W, y: anywhere ? Math.random() * H : -10, d, r: [.7, 1.3, 2.6][d] * (.7 + Math.random() * .6),
      v: [18, 34, 70][d] * (.8 + Math.random() * .4), ph: Math.random() * 6.28, a: [.35, .55, .4][d] };
  }
  function frame(t) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(.05, last ? (t - last) / 1000 : 0); last = t;
    wind += (Math.sin(t / 3700) * 14 - wind) * dt;          // a slow gust
    x.clearRect(0, 0, W, H);
    for (const f of flakes) {
      f.y += f.v * dt; f.x += (wind * (f.d + 1) * .5 + Math.sin(t / 900 + f.ph) * 6) * dt;
      if (f.y > H + 10) Object.assign(f, flake(false));
      if (f.x > W + 10) f.x -= W + 20; else if (f.x < -10) f.x += W + 20;
      x.globalAlpha = f.a; x.beginPath(); x.arc(f.x, f.y, f.r, 0, 6.283); x.fillStyle = '#f4f7fb'; x.fill();
    }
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
      look = LOOK[id] || LOOK.summit; mist.style.setProperty('--mist', look[1]);
      if (tier > 0) size();
    },
  };
}
