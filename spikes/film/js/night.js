// Day and night by the visitor's clock (docs/INTERACTIVE.md, variant 3 - a test the owner may keep or drop): the frame
// is graded down to a blue night over the rendered day (day-for-night), and the sky gets stars and an aurora, the warm
// lights (windows, braziers, the forge, the portal) glow. The sky and the lights are guessed from a small map of the
// frame (sky: bright, cool, in the upper part; lights: bright and warm) until the final renders bring real masks.
// A clock widget (bottom left) sets the hour by hand or follows the computer's clock. ?clock=0 hides it, ?hour=22 sets it.
const root = document.documentElement;
let hour = new URLSearchParams(location.search).has('hour') ? +new URLSearchParams(location.search).get('hour') : null;   // null = the computer's clock; else 0..24 by hand (?hour=22)
export const nightness = () => {                             // 0 day .. 1 night: dusk 17-20, dawn 5-8
  const d = new Date(), h = hour ?? d.getHours() + d.getMinutes() / 60;
  if (h >= 8 && h < 17) return 0; if (h >= 20 || h < 5) return 1;
  return h >= 17 ? (h - 17) / 3 : 1 - (h - 5) / 3;
};

export function nightSky(x, dims) {
  let sky = null, lights = [], stars = [], n = nightness();
  const tint = document.createElement('div'); tint.className = 'night-tint'; tint.setAttribute('aria-hidden', 'true');
  x.canvas.parentElement.querySelector('.mist')?.before(tint);
  function apply() { n = nightness(); root.style.setProperty('--night', n.toFixed(3)); }
  apply(); setInterval(apply, 60000);
  if (new URLSearchParams(location.search).get('clock') !== '0') clock(apply);
  return {
    read(d) {                                              // the frame's small map (RGBA, LW x LH): where the sky and the lights are
      const [W, H, LW, LH] = dims(); sky = new Path2D(); lights = []; stars = [];
      const cw = W / LW, ch = H / LH;
      for (let j = 0; j < LH; j++) for (let i = 0; i < LW; i++) {
        const k = (j * LW + i) * 4, r = d[k] / 255, g = d[k + 1] / 255, b = d[k + 2] / 255, l = r * .3 + g * .59 + b * .11;
        if ((j < LH * .62 && l > .5 && b >= r - .03) || (j < LH * .3 && l > .3)) {   // a sunset sky is warm: the upper third counts too
          sky.rect(i * cw - .5, j * ch - .5, cw + 1, ch + 1);
          if (Math.random() < .5) stars.push({ x: (i + Math.random()) * cw, y: (j + Math.random()) * ch, r: Math.random() * 1.1 + .3, p: Math.random() * 6.28, s: .6 + Math.random() * 2 });
        } else if (l > .42 && r > .62 && r - b > .22 && lights.length < 80) lights.push({ x: (i + .5) * cw, y: (j + .5) * ch, r: 6 + 10 * l, p: Math.random() * 6.28 });
      }
    },
    draw(t) {
      if (n <= .01 || !sky) return;
      const [W, H] = dims();
      x.save(); x.clip(sky); x.globalCompositeOperation = 'lighter';
      for (const s of stars) { x.globalAlpha = n * (.45 + .45 * Math.sin(t / 600 * s.s + s.p)); x.fillStyle = '#e8f0ff'; x.fillRect(s.x, s.y, s.r, s.r); }
      for (let c = 0; c < 3; c++) {                           // the aurora: three curtains, each a ribbon of vertical rays that sways
        const base = H * (.02 + c * .05), hue = c === 2 ? 'rgba(190,120,255,' : 'rgba(90,255,170,';
        for (let px = 0; px < W; px += 3) {
          const w = Math.sin(px / W * 5 + t / 4000 + c * 2) * .5 + Math.sin(px / W * 13 - t / 2500 + c) * .25;
          const y0 = base + w * H * .04, len = Math.min(H * (.12 + .06 * Math.sin(px / W * 9 + t / 3000 + c)), H * .27 - y0), a = n * (.2 + .12 * Math.sin(px / 37 + t / 700 + c));
          const g = x.createLinearGradient(0, y0, 0, y0 + len); g.addColorStop(0, hue + '0)'); g.addColorStop(.7, hue + a + ')'); g.addColorStop(1, hue + '0)');
          if (len > 4) { x.globalAlpha = 1; x.fillStyle = g; x.fillRect(px, y0, 3, len); }
        }
      }
      x.restore();
      x.save(); x.globalCompositeOperation = 'lighter';
      for (const L of lights) {                               // the warm lights glow and flicker
        const a = n * (.5 + .25 * Math.sin(t / 180 + L.p) * Math.sin(t / 470 + L.p * 2));
        const g = x.createRadialGradient(L.x, L.y, 0, L.x, L.y, L.r); g.addColorStop(0, `rgba(255,170,80,${a})`); g.addColorStop(1, 'rgba(255,120,40,0)');
        x.fillStyle = g; x.beginPath(); x.arc(L.x, L.y, L.r, 0, 6.283); x.fill();
      }
      x.restore();
    },
  };
}

function clock(apply) {                                      // the test widget: the hour by hand, or the computer's clock
  const box = document.createElement('div'); box.className = 'clock-pick';
  box.innerHTML = '<span class="clk-t"></span><input type="range" min="0" max="24" step="0.25" aria-label="Година"><button type="button">авто</button>';
  const t = box.querySelector('.clk-t'), r = box.querySelector('input'), b = box.querySelector('button');
  const show = () => { const d = new Date(), h = hour ?? d.getHours() + d.getMinutes() / 60; r.value = h;
    t.textContent = `${String(Math.floor(h) % 24).padStart(2, '0')}:${String(Math.round(h % 1 * 60)).padStart(2, '0')}${hour == null ? ' · авто' : ''}`; b.disabled = hour == null; };
  r.addEventListener('input', () => { hour = +r.value; apply(); show(); });
  b.addEventListener('click', () => { hour = null; apply(); show(); });
  setInterval(show, 30000); show(); document.body.append(box);
}
