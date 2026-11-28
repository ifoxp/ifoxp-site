// The world's places on frame 900 and how to find them on screen.
// Positions are fractions of the 2560x1440 still; the frame is shown with object-fit: cover and
// object-position: 50% 30%, so the same crop is applied here. Every [data-place] element gets --x/--y (px).
(() => {
  const PLACES = {
    stones: [0.575, 0.80],   // the rune stones by the way to the bridge
    tower: [0.715, 0.585],   // the tower-forge
    falls: [0.755, 0.48],    // the two-tier waterfall
    portal: [0.91, 0.707],   // the fallen planks that become the portal
    house: [0.32, 0.46],     // the hut in the clearing
  };
  const IW = 2560, IH = 1440;
  const root = document.documentElement;

  // read the frame's own object-position (pages shift it on tall phone screens to keep the tower in view)
  // positions are relative to the frame image's own box (the viewport on most pages; wider when a page pans)
  function crop() {
    const img = document.querySelector('[data-frame]') || document.querySelector('img');
    const [px, py] = (img ? getComputedStyle(img).objectPosition : '50% 30%').split(' ').map((v) => parseFloat(v) / 100);
    return [isNaN(px) ? .5 : px, isNaN(py) ? .3 : py, img ? img.clientWidth : innerWidth, img ? img.clientHeight : innerHeight];
  }
  function toScreen([fx, fy]) {
    const [PX, PY, W, H] = crop(), s = Math.max(W / IW, H / IH);
    return { x: (W - IW * s) * PX + fx * IW * s, y: (H - IH * s) * PY + fy * IH * s };
  }
  function place() {
    document.querySelectorAll('[data-place]').forEach((el) => {
      const p = PLACES[el.dataset.place];
      if (!p) return;
      const { x, y } = toScreen(p);
      el.style.setProperty('--x', `${x.toFixed(1)}px`);
      el.style.setProperty('--y', `${y.toFixed(1)}px`);
    });
  }
  // one place in focus at a time: html[data-focus] + .on on every element bound to it
  function focus(id) {
    if (id) root.dataset.focus = id; else delete root.dataset.focus;
    document.querySelectorAll('[data-place], [data-ref], [data-go]').forEach((el) => {
      const ref = el.dataset.place || el.dataset.ref || el.dataset.go;
      el.classList.toggle('on', !!id && ref === id);
    });
  }
  window.WORLD = { PLACES, toScreen, place, focus };
  addEventListener('resize', place);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', place); else place();
})();
