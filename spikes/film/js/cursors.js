// Five fire-cursor designs for the owner to pick from (v21). Each is a NATIVE cursor: a few canvas frames drawn at 2x
// and swapped on a timer through a CSS var - it moves with the hardware pointer, so it never lags or doubles.
// cursorFrames(n) -> CSS cursor values; CURSORS[n].name is the label on the picker page (cursors.html).
const S = 2, CW = 32, CH = 32, N = 10;
const ARROW = [[0, 0], [0, 17], [4.1, 13.2], [6.9, 19.6], [9.6, 18.4], [6.8, 12.2], [12, 12.2]];
const poly = (x, pts, k, ox, oy) => { x.beginPath(); pts.forEach(([a, b], i) => (i ? x.lineTo : x.moveTo).call(x, ox + a * k, oy + b * k)); x.closePath(); };
const tongue = (x, bx, by, h, w, lean, a) => {                       // one flame: an orange body with a hot core
  for (const [kh, kw, c0, c1] of [[1, 1, 'rgba(255,110,20,', 'rgba(200,30,0,'], [.62, .55, 'rgba(255,225,140,', 'rgba(255,150,40,']]) {
    const H = h * kh, Wd = w * kw, g = x.createLinearGradient(0, by, 0, by - H);
    g.addColorStop(0, c0 + a + ')'); g.addColorStop(.6, c1 + (.6 * a) + ')'); g.addColorStop(1, c1 + '0)');
    x.beginPath(); x.moveTo(bx - Wd, by); x.bezierCurveTo(bx - Wd, by - H * .45, bx + lean * .4 - Wd * .3, by - H * .75, bx + lean, by - H);
    x.bezierCurveTo(bx + lean * .4 + Wd * .3, by - H * .75, bx + Wd, by - H * .45, bx + Wd, by); x.closePath(); x.fillStyle = g; x.fill();
  }
};
const spark = (x, sx, sy, r, a) => { x.fillStyle = `rgba(255,190,90,${a})`; x.beginPath(); x.arc(sx, sy, r, 0, 6.29); x.fill(); };

export const CURSORS = [
  { name: 'Жарина', note: 'класична стрілка з темного заліза, по краю тліє жар', hot: [3, 3],
    draw(x, f) {
      const p = .5 + .5 * Math.sin(f / N * 6.283), k = 1.15, [ox, oy] = this.hot;
      x.save(); x.shadowColor = `rgba(255,110,25,${.55 + .35 * p})`; x.shadowBlur = 3 + 3 * p; poly(x, ARROW, k, ox, oy); x.fillStyle = '#ff7a1e'; x.fill(); x.restore();
      const g = x.createLinearGradient(ox, oy, ox + 10, oy + 22); g.addColorStop(0, '#3a2418'); g.addColorStop(1, '#120b08');
      poly(x, ARROW, k * .86, ox + 1.1, oy + 2.1); x.fillStyle = g; x.fill();                      // iron body inside a glowing rim
      x.fillStyle = `rgba(255,240,200,${.7 + .3 * p})`; x.beginPath(); x.arc(ox + .9, oy + 1.2, 1.1, 0, 6.29); x.fill();   // white-hot tip
    } },
  { name: 'Наконечник списа', note: 'бронзове лезо з рунічною рискою, на вістрі жарина', hot: [3, 3],
    draw(x, f) {
      const p = .5 + .5 * Math.sin(f / N * 6.283), [ox, oy] = this.hot;
      x.save(); x.translate(ox, oy); x.rotate(-Math.PI / 4);                                         // the blade points up-left
      const blade = () => { x.beginPath(); x.moveTo(0, 0); x.bezierCurveTo(3.4, 5, 3.9, 13, 1.6, 20); x.lineTo(1.6, 26); x.lineTo(-1.6, 26); x.lineTo(-1.6, 20); x.bezierCurveTo(-3.9, 13, -3.4, 5, 0, 0); x.closePath(); };
      x.save(); x.shadowColor = 'rgba(0,0,0,.9)'; x.shadowBlur = 2; blade(); x.fillStyle = '#1a120c'; x.fill(); x.restore();
      const g = x.createLinearGradient(-3.6, 0, 3.6, 0); g.addColorStop(0, '#6b4a22'); g.addColorStop(.48, '#ffd58a'); g.addColorStop(.52, '#b8873a'); g.addColorStop(1, '#4a3014');
      blade(); x.fillStyle = g; x.fill(); x.lineWidth = .9; x.strokeStyle = '#1a0f06'; x.stroke();
      x.strokeStyle = 'rgba(30,16,6,.8)'; x.lineWidth = .7; x.beginPath(); x.moveTo(0, 5); x.lineTo(0, 18); x.moveTo(-1.7, 11); x.lineTo(0, 8); x.lineTo(1.7, 11); x.stroke();   // ridge + Tiwaz (ᛏ), the spear rune
      x.fillStyle = '#2b1b0e'; x.fillRect(-2.2, 20.5, 4.4, 1.6);                                     // the binding
      x.restore();
      x.save(); x.shadowColor = '#ff8a3d'; x.shadowBlur = 4 + 3 * p; x.fillStyle = `rgba(255,${200 + 40 * p | 0},140,1)`; x.beginPath(); x.arc(ox + .6, oy + .6, 1.3 + .4 * p, 0, 6.29); x.fill(); x.restore();
    } },
  { name: 'Факел', note: 'вугільна стрілка, над вістрям — живий язик полум\'я', hot: [6, 13],
    draw(x, f) {
      const ph = f / N * 6.283, [ox, oy] = this.hot, k = .95;
      x.save(); x.filter = 'blur(.5px)';
      tongue(x, ox + 1.6, oy + 3, 11 + 2.5 * Math.sin(ph) + Math.sin(ph * 2 + 1), 3, 1.3 * Math.sin(ph * .9) - .3, .95);
      tongue(x, ox + 4.2, oy + 6.5, 6 + 2 * Math.sin(ph + 2), 2, 1.1 * Math.sin(ph + 1), .8);
      x.restore();
      const g = x.createLinearGradient(ox, oy, ox + 9, oy + 19); g.addColorStop(0, '#ffcf7a'); g.addColorStop(.25, '#c2410c'); g.addColorStop(.6, '#3b1508'); g.addColorStop(1, '#140806');
      poly(x, ARROW, k, ox, oy); x.fillStyle = g; x.fill(); x.lineJoin = 'round'; x.lineWidth = 1.1; x.strokeStyle = 'rgba(15,6,2,.95)'; x.stroke();
      const t = (f / N) % 1; spark(x, ox + 3 + 2 * Math.sin(t * 7), oy - 4 - t * 9, .5 + (1 - t) * .5, (1 - t) * .9);
    } },
  { name: 'Іскра', note: 'без стрілки: жарина-точка з теплим ореолом та іскрами', hot: [16, 18],
    draw(x, f) {
      const ph = f / N * 6.283, [cx, cy] = this.hot, p = .5 + .5 * Math.sin(ph);
      const h = x.createRadialGradient(cx, cy, 0, cx, cy, 9); h.addColorStop(0, `rgba(255,140,50,${.45 + .2 * p})`); h.addColorStop(1, 'rgba(255,90,20,0)');
      x.fillStyle = h; x.beginPath(); x.arc(cx, cy, 9, 0, 6.29); x.fill();
      x.lineWidth = 1; x.strokeStyle = `rgba(255,196,107,${.35 + .25 * p})`; x.beginPath(); x.arc(cx, cy, 6 + p, 0, 6.29); x.stroke();
      const c = x.createRadialGradient(cx, cy, 0, cx, cy, 2.8); c.addColorStop(0, '#fffbe8'); c.addColorStop(.5, '#ffc46b'); c.addColorStop(1, '#d9480f');
      x.fillStyle = c; x.beginPath(); x.arc(cx, cy, 2.6, 0, 6.29); x.fill();
      for (let k = 0; k < 3; k++) { const t = (f / N + k / 3) % 1; spark(x, cx - 3 + k * 3 + 1.5 * Math.sin(t * 6 + k), cy - 4 - t * 12, .4 + (1 - t) * .5, (1 - t) * .9); }
    } },
  { name: 'Морозна сталь', note: 'сріблясто-крижана стрілка (як руни сайту), всередині — розпечена жилка', hot: [3, 3],
    draw(x, f) {
      const p = .5 + .5 * Math.sin(f / N * 6.283), k = 1.15, [ox, oy] = this.hot;
      x.save(); x.shadowColor = 'rgba(0,0,0,.85)'; x.shadowBlur = 2.5; x.shadowOffsetY = 1; poly(x, ARROW, k, ox, oy); x.fillStyle = '#000'; x.fill(); x.restore();
      const g = x.createLinearGradient(ox, oy, ox + 12, oy + 20); g.addColorStop(0, '#f4f8fb'); g.addColorStop(.5, '#bcd3e6'); g.addColorStop(1, '#6f8ba3');
      poly(x, ARROW, k, ox, oy); x.fillStyle = g; x.fill(); x.lineJoin = 'round'; x.lineWidth = 1; x.strokeStyle = '#0b1118'; x.stroke();
      x.save(); poly(x, ARROW, k, ox, oy); x.clip(); x.shadowColor = '#ff6a1a'; x.shadowBlur = 2 + 2 * p;            // the molten vein
      x.strokeStyle = `rgb(255 ${150 + 70 * p | 0} 70)`; x.lineWidth = 1.1; x.lineCap = 'round';
      x.beginPath(); x.moveTo(ox + 1.6, oy + 3.5); x.lineTo(ox + 3.4, oy + 8); x.lineTo(ox + 2.6, oy + 12); x.lineTo(ox + 5.4, oy + 14.5); x.lineTo(ox + 7.6, oy + 20); x.stroke(); x.restore();
    } },
];

const cache = new Map();
// the frames of cursor n as CSS cursor values (1x falls back to the 2x image at double size)
export function cursorFrames(n) {
  if (cache.has(n)) return cache.get(n);
  const C = CURSORS[n], [hx, hy] = C.hot, out = [];
  for (let f = 0; f < N; f++) {
    const c = document.createElement('canvas'); c.width = CW * S; c.height = CH * S; const x = c.getContext('2d'); x.scale(S, S);
    C.draw(x, f); const u = c.toDataURL('image/png');
    out.push(`image-set(url(${u}) 2x) ${hx} ${hy}, url(${u}) ${hx * S} ${hy * S}, auto`);
  }
  cache.set(n, out); return out;
}
// play cursor n as the page's pointer through --fire-cur (85 ms a frame, only while html.fire-hand); replaces the last one
let stop = null, now = 0;
export function useCursor(n) {
  const root = document.documentElement, fr = cursorFrames(n); let i = 0;
  if (stop) stop(); now = n; root.style.setProperty('--fire-cur', fr[0]);
  const id = setInterval(() => { if (root.classList.contains('fire-hand')) root.style.setProperty('--fire-cur', fr[i = (i + 1) % fr.length]); }, 85);
  stop = () => clearInterval(id);
}
// the test build's chooser (bottom left): five buttons, each with its cursor drawn 3x and animated; a click switches live
export function mountPicker() {
  const box = document.createElement('div'); box.className = 'cur-pick'; box.setAttribute('aria-label', 'Курсор');
  const tip = document.createElement('p'); tip.className = 'cur-note';
  CURSORS.forEach((C, n) => {
    const b = document.createElement('button'); b.type = 'button'; b.title = C.name;
    const img = document.createElement('img'); img.alt = ''; img.width = 64; img.height = 64; b.append(img, Object.assign(document.createElement('span'), { textContent: `${n + 1}` }));
    const fr = cursorFrames(n).map((v) => v.match(/url\((.*?)\)/)[1]); let i = n * 3;
    setInterval(() => { img.src = fr[i = (i + 1) % fr.length]; }, 85); img.src = fr[0];
    b.onclick = () => { useCursor(n); mark(); };
    b.onpointerenter = () => { tip.textContent = `${n + 1}. ${C.name} — ${C.note}`; };
    b.onpointerleave = () => mark();
    box.append(b);
  });
  const mark = () => { [...box.querySelectorAll('button')].forEach((b, k) => b.toggleAttribute('aria-pressed', k === now)); tip.textContent = `${now + 1}. ${CURSORS[now].name} — ${CURSORS[now].note}`; };
  box.append(tip); document.body.append(box); mark();
}
