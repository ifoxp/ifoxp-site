// Cards that answer the hand: the panel's cards tilt a few degrees toward the pointer, and the hovered card lifts
// (transform only - never a line moved). The text itself burns under the hand: js/fire.js. (The A4 torchlight overlay,
// a copy of each title laid over it, was removed in v15: it fought the per-letter burn and doubled the titles.)
// Pointer only: touch and reduced motion get the static text.
const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const on = fine && !still;

export function initTorch(panel) {
  if (!on) return;
  let raf = 0, ev = null;
  panel.addEventListener('pointermove', (e) => { ev = e; if (!raf) raf = requestAnimationFrame(frame); }, { passive: true });
  panel.addEventListener('pointerleave', () => {
    for (const c of panel.querySelectorAll('.card, .stats li')) c.style.removeProperty('--lean');
  });
  function frame() {
    raf = 0; const e = ev; if (!e) return;
    for (const c of panel.querySelectorAll('.station.here .card, .station.here .stats li')) {
      const r = c.getBoundingClientRect(); const nx = (e.clientX - (r.left + r.width / 2)) / r.width, ny = (e.clientY - (r.top + r.height / 2)) / r.height;
      const near = Math.max(0, 1 - Math.hypot(nx, ny) / 1.6);
      c.style.setProperty('--lean', `perspective(900px) rotateY(${(nx * 4 * near).toFixed(2)}deg) rotateX(${(-ny * 3 * near).toFixed(2)}deg)`);
    }
  }
}
