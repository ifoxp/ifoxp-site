// Text that answers the hand (the owner: the text must react to the mouse). Three layers, none of them moves a line:
//  1. Torchlight (A4): over titles and numbers a warm light pools where the pointer is - a gradient clipped to a copy of
//     the text laid exactly over it (a span.torchlight: the pseudo-elements are the chisel's and the frost's), at --tx/--ty.
//  2. Warm words: every word of a paragraph is a span; under the pointer it thaws from bone to gold with an ember
//     glow and keeps it a moment after the hand moves on, so a passing cursor leaves a fading trail (colour and
//     text-shadow only).
//  3. Lean: the panel's cards tilt a few degrees toward the pointer, and the hovered card lifts (transform only).
// Pointer only: touch and reduced motion get the static text.
const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

function wrapWords(el) {
  if (el.dataset.words) return; el.dataset.words = '1';
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const nodes = []; while (walk.nextNode()) nodes.push(walk.currentNode);
  for (const n of nodes) {
    if (!n.nodeValue.trim()) continue;
    const frag = document.createDocumentFragment();
    for (const part of n.nodeValue.split(/(\s+)/)) {
      if (!part) continue;
      if (/^\s+$/.test(part)) { frag.append(part); continue; }
      const s = document.createElement('span'); s.className = 'w'; s.textContent = part; frag.append(s);
    }
    n.replaceWith(frag);
  }
}

export function initTorch(panel) {
  if (!fine || still) return;
  for (const t of panel.querySelectorAll('h1, h2, .num')) {                      // the light rides a copy of the text laid over it
    t.classList.add('torch'); const o = document.createElement('span'); o.className = 'torchlight'; o.setAttribute('aria-hidden', 'true'); o.textContent = t.textContent; t.append(o);
  }
  for (const p of panel.querySelectorAll('.lede, .cards p, .stats span, .more, .stack li')) wrapWords(p);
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
    const w = document.elementFromPoint(e.clientX, e.clientY);
    if (w && w.classList.contains('w')) { w.classList.add('warm'); clearTimeout(w._t); w._t = setTimeout(() => w.classList.remove('warm'), 900); }
  }
}
