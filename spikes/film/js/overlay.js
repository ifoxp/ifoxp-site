// Clips laid over the still where something in it moves (the rune stones crumbling, ...): an H.264 video holding the colour
// on top and its alpha below (stacked - one file that plays everywhere; Safari has no common alpha video), drawn into a
// canvas over its own box of the frame (meta.box: x0, y0, x1, y1 as fractions of the still, top-left origin).
// Forward and backward are two files (a video cannot play backwards smoothly): turning mid-way starts the other at the
// mirrored time, so a stone half fallen rises from where it is.
import { cover } from './maps.js';

export function createOverlay(filmEl) {
  const cv = document.createElement('canvas'); cv.className = 'overlay-clip'; cv.setAttribute('aria-hidden', 'true');
  filmEl.querySelector('.clip').before(cv);
  const x = cv.getContext('2d'), tmp = document.createElement('canvas'), tx = tmp.getContext('2d', { willReadFrequently: true });
  const vids = {}; let cur = null, meta = null, raf = 0, gone = null;
  const vid = (src) => (vids[src] ??= Object.assign(document.createElement('video'), { muted: true, playsInline: true, preload: 'auto', src }));

  function place() {
    const r = filmEl.getBoundingClientRect(), b = cover(r.width, r.height), [x0, y0, x1, y1] = meta.box;
    Object.assign(cv.style, { left: `${b.x + x0 * b.w}px`, top: `${b.y + y0 * b.h}px`, width: `${(x1 - x0) * b.w}px`, height: `${(y1 - y0) * b.h}px` });
  }
  function draw() {
    raf = 0; const v = cur; if (!v) return;
    const w = v.videoWidth, h = v.videoHeight / 2;
    if (w && h) {
      if (cv.width !== w || cv.height !== h) { cv.width = tmp.width = w; cv.height = tmp.height = h; }
      tx.drawImage(v, 0, 0, w, h, 0, 0, w, h); const c = tx.getImageData(0, 0, w, h);
      tx.drawImage(v, 0, h, w, h, 0, 0, w, h); const a = tx.getImageData(0, 0, w, h).data, p = c.data;
      for (let i = 3; i < p.length; i += 4) p[i] = a[i - 3];
      x.putImageData(c, 0, 0);
    }
    if (!v.paused && !v.ended) raf = v.requestVideoFrameCallback ? v.requestVideoFrameCallback(draw) : requestAnimationFrame(draw);
  }
  // play one clip of meta ({box, fwd, back}) forwards (dir 1, it stays on its last frame) or backwards (dir -1, then gone)
  async function play(m, dir) {
    const v = vid(dir > 0 ? m.fwd : m.back);
    let t = 0;
    if (cur && meta === m && cur !== v && cur.duration) t = Math.max(0, cur.duration - cur.currentTime);   // turning mid-way: the mirrored time
    else if (cur === v) return;
    meta = m; place(); clearTimeout(gone);
    if (v.readyState < 1) await new Promise((r) => v.addEventListener('loadedmetadata', r, { once: true }));
    v.currentTime = t;
    try { await v.play(); } catch { return; }
    const was = cur; cur = v; if (was && was !== v) was.pause();
    cv.classList.add('on'); if (!raf) draw();
    v.onended = () => { draw(); if (dir < 0 && cur === v) gone = setTimeout(() => { cv.classList.remove('on'); cur = null; }, 30); };
  }
  function preload(m) { vid(m.fwd).load(); vid(m.back).load(); }
  function reset() { cur?.pause(); cur = null; cv.classList.remove('on'); }
  addEventListener('resize', () => { if (meta && cur) place(); });
  return { play, preload, reset };
}
