// Text that answers the hand. Two layers here, none of them moves a line (the burning letters live in js/fire.js):
//  1. Torchlight (A4): over titles and numbers a warm light pools where the pointer is - a gradient clipped to a copy of
//     the text laid exactly over it (a span.torchlight: the pseudo-elements are the chisel's and the frost's), at --tx/--ty.
//  2. Lean: the panel's cards tilt a few degrees toward the pointer, and the hovered card lifts (transform only).
// Pointer only: touch and reduced motion get the static text.
const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const on = fine && !still;

// (re)lay the light's copy of the text; called again after a language switch rewrote the element
export function torchlight(t) {
  if (!on || !t.matches('#panel :is(h1, h2, .num)')) return;
  t.querySelector(':scope > .torchlight')?.remove();
  t.classList.add('torch');
  const o = document.createElement('span'); o.className = 'torchlight'; o.setAttribute('aria-hidden', 'true');
  o.textContent = t.textContent; t.append(o);
}

export function initTorch(panel) {
  if (!on) return;
  for (const t of panel.querySelectorAll('h1, h2, .num')) torchlight(t);
  let raf = 0, ev = null;
  panel.addEventListener('pointermove', (e) => { ev = e; if (!raf) raf = requestAnimationFrame(frame); }, { passive: true });
  panel.addEventListener('pointerleave', () => {
    for (const t of panel.querySelectorAll('.torch')) t.style.setProperty('--tl', '0');
    for (const c of panel.querySelectorAll('.card, .stats li')) c.style.removeProperty('--lean');
  });
  function frame() {
    raf = 0; const e = ev; if (!e) return;
    for (const t of panel.querySelectorAll('.station.here .torch')) {
      const r = t.getBoundingClientRect(); const x = e.clientX - r.left, y = e.clientY - r.top;
      const d = Math.hypot(Math.max(0, Math.abs(x - r.width / 2) - r.width / 2), Math.max(0, Math.abs(y - r.height / 2) - r.height / 2));
      t.style.setProperty('--tx', `${x}px`); t.style.setProperty('--ty', `${y}px`); t.style.setProperty('--tl', `${Math.max(0, 1 - d / 160)}`);
    }
    for (const c of panel.querySelectorAll('.station.here .card, .station.here .stats li')) {
      const r = c.getBoundingClientRect(); const nx = (e.clientX - (r.left + r.width / 2)) / r.width, ny = (e.clientY - (r.top + r.height / 2)) / r.height;
      const near = Math.max(0, 1 - Math.hypot(nx, ny) / 1.6);
      c.style.setProperty('--lean', `perspective(900px) rotateY(${(nx * 4 * near).toFixed(2)}deg) rotateX(${(-ny * 3 * near).toFixed(2)}deg)`);
    }
  }
}
