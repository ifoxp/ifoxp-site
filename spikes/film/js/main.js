// The film page: one wheel notch / key / swipe = one step between stations; text only at rest.
// Data: site.json (order, titles, place coordinates, hop lengths). Media: stations/<id>.jpg, hops/<a>-<b>.mp4.
import { createFilm, route } from './film.js';
import { initLife } from './life.js';
import { initLiving } from './living.js';
import { initWater } from './water.js';
import { initFx } from './fx.js';
import { initSound } from './sound.js';
import { initUI, frost } from './ui.js';
import { initTorch } from './torch.js';
import { initFire, splitLetters } from './fire.js';
import { initI18n, onChange, t } from './i18n.js';
import { watchLayoutShift } from './dev.js';

const root = document.documentElement;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const phone = matchMedia('(max-width: 760px) and (max-aspect-ratio: 4 / 3)');   // the bottom-sheet layout (css/film.css §5); a phone on its side keeps the side panel

const FALLBACK = {
  fps: 30, order: ['summit', 'stones', 'tower', 'falls', 'portal', 'house'],
  minimap: { stones: [0.581, 0.806], tower: [0.7, 0.581], falls: [0.735, 0.477], portal: [0.913, 0.685], house: [0.323, 0.456] },
  hops: {}, clips: false,
};

async function loadSite() {
  try {
    const r = await fetch('site.json', { cache: 'no-cache' });
    if (r.ok) return { ...FALLBACK, ...(await r.json()) };
  } catch { /* opened without a server: built-in values */ }
  return FALLBACK;
}

const [site] = await Promise.all([loadSite(), initI18n()]);   // the chosen language is in before any text shows
const ORDER = site.order;
const spot = (id) => site.spots?.[id] ?? [0.66, 0.55];   // where the place stands in its own station still

const filmEl = document.querySelector('.film');
const film = createFilm(filmEl, site);
const life = initLife(filmEl);                            // snow and mist over the frame, in quality tiers (js/life.js)
const living = initLiving(filmEl);                        // the still itself alive: sway, water, glow, sky (js/living.js)
initWater(filmEl);                                        // the falls draw each game card's sign in water (js/water.js)
const sections = Object.fromEntries([...document.querySelectorAll('.station')].map((s) => [s.dataset.id, s]));
const markers = [...document.querySelectorAll('.marker')];
const hots = [...document.querySelectorAll('.hot')];
const railBtns = [...document.querySelectorAll('.rail button')];
const countNow = document.querySelector('.count .now');

// place coordinates from site.json (frame fractions)
for (const m of markers) {
  const p = site.minimap?.[m.dataset.go]; if (p) { m.style.setProperty('--x', p[0]); m.style.setProperty('--y', p[1]); }
}
for (const h of hots) { const [x, y] = spot(h.dataset.for); h.style.setProperty('--x', x); h.style.setProperty('--y', y); }

// frame aspect for the places stage (cover maths in CSS) — from the real still
const first = filmEl.querySelector('.still.on');
const setAspect = () => { if (first.naturalWidth) root.style.setProperty('--ar', (first.naturalWidth / first.naturalHeight).toFixed(4)); };
first.complete ? setAspect() : first.addEventListener('load', setAspect, { once: true });

// on phones the frame is narrow: keep the station's place in view (object-position follows the place).
// The summit fills the whole screen on every device (its text lies in the frame's sky and foreground bands); when the
// screen is much narrower than the frame (portrait, phones) the visible strip is aimed at the stones / tower / falls.
function framePos(id) {
  const summit = id === ORDER[0];
  let x = 0.5;
  if (summit) {
    const ar = parseFloat(getComputedStyle(root).getPropertyValue('--ar')) || 16 / 9;
    const f = Math.min(1, innerWidth / innerHeight / ar);           // the part of the frame's width on screen
    if (f < 0.75) x = Math.max(0, Math.min(1, (0.64 - f / 2) / (1 - f)));
  } else if (phone.matches) x = spot(id)[0];
  root.style.setProperty('--opx', x.toFixed(4)); root.style.setProperty('--opy', 0.5);
  root.classList.toggle('summit-frame', summit);
}

// ---------- state ----------
let cur = ORDER.includes(location.hash.slice(1)) ? location.hash.slice(1) : ORDER[0];
let busy = true, lockUntil = 0;   // input waits until the first station is shown
const scroller = () => sections[cur];

// the clips a click from <id> may play, the likeliest first: its neighbours (the wheel), then the rest by the summit
const exits = (id) => { const i = ORDER.indexOf(id); const to = [ORDER[i + 1], ORDER[i - 1], ...ORDER].filter((t, k, a) => t && t !== id && a.indexOf(t) === k);
  return [...new Set(to.flatMap((t) => route(ORDER, id, t).map(([a, b]) => `${a}-${b}`)))]; };

function arrive(id) {
  cur = id; life.setStation(id); living.setStation(id);
  film.want(exits(id));                          // the ways out of here download first
  for (const [k, s] of Object.entries(sections)) {
    const on = k === id;
    s.classList.toggle('here', on); s.classList.remove('leaving'); s.inert = !on;
    if (on) s.scrollTop = 0;
  }
  markers.forEach((m) => m.classList.toggle('here', id === ORDER[0]));
  hots.forEach((h) => h.classList.toggle('here', h.dataset.for === id));
  railBtns.forEach((b) => (b.dataset.go === id ? b.setAttribute('aria-current', 'step') : b.removeAttribute('aria-current')));
  countNow.textContent = String(ORDER.indexOf(id) + 1).padStart(2, '0'); splitLetters(countNow);   // the counter burns too
  root.classList.remove('arrived'); void countNow.offsetWidth; root.classList.add('arrived');
  root.dataset.at = id;
  history.replaceState(null, '', id === ORDER[0] ? location.pathname + location.search : `#${id}`);
  setTitle();
}
const setTitle = () => { document.title = cur === ORDER[0] ? t('meta.title') : `${t(`nav.${cur}`)} — ${t('hud.brand')}`; };

async function go(to) {
  if (busy || to === cur || !ORDER.includes(to)) return;
  busy = true;
  const from = cur, keepFocus = document.activeElement?.closest?.('.hud');   // rail users keep their place
  root.classList.add('flying'); delete root.dataset.at;
  living.leave(to); life.leave();                // the moving still and the snow's depth belong to the station we leave
  sections[from].classList.replace('here', 'leaving');
  markers.forEach((m) => m.classList.remove('here')); hots.forEach((h) => h.classList.remove('here'));
  film.preload([to, ORDER[0]]);
  if (reduced.matches) {                       // no flights: a cut
    framePos(to); await film.still(to, 0);
  } else {
    await sleep(380);                          // the panel leaves before the flight (A11 frost-over)
    framePos(to);
    for (const [a, b, rate] of route(ORDER, from, to)) await film.leg(a, b, rate);
  }
  arrive(to);
  if (!keepFocus) sections[to].querySelector('h1, h2')?.focus({ preventScroll: true });
  root.classList.remove('flying');
  busy = false; lockUntil = performance.now() + 220;  // eats trackpad inertia after landing
}
const step = (dir) => go(ORDER[Math.max(0, Math.min(ORDER.length - 1, ORDER.indexOf(cur) + dir))]);

// ---------- input ----------
// the summit is a fixed full-screen layer (overflow hidden): it never scrolls, the wheel always flies from it
const canScroll = (sc, dir) => sc.dataset.id !== ORDER[0] && (dir > 0 ? sc.scrollTop + sc.clientHeight < sc.scrollHeight - 2 : sc.scrollTop > 1);
let acc = 0, lastWheel = 0, fresh = true;
addEventListener('wheel', (e) => {
  if (e.ctrlKey) return;                        // pinch-zoom
  const now = performance.now(), gap = now - lastWheel; lastWheel = now;
  if (gap > 160) { fresh = true; acc = 0; }     // a pause starts a new gesture
  const dy = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? innerHeight : 1);
  if (!dy) return;
  const dir = Math.sign(dy), sc = scroller();
  if (!busy && now >= lockUntil && canScroll(sc, dir)) {
    // the panel scrolls first; the frame holds still. Over the frame we scroll the panel for the visitor.
    if (!sc.contains(e.target)) { e.preventDefault(); sc.scrollBy({ top: dy, behavior: Math.abs(dy) >= 50 ? 'smooth' : 'instant' }); }
    fresh = false;                              // reaching the end needs a fresh notch to fly
    return;
  }
  e.preventDefault();
  if (busy || now < lockUntil) { fresh = false; acc = 0; return; }
  if (!fresh) return;
  acc += dy;
  if (Math.abs(acc) >= 25) { fresh = false; acc = 0; step(dir); }
}, { passive: false });

addEventListener('keydown', (e) => {
  if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest?.('input, textarea, select, [contenteditable]')) return;
  const onControl = e.target.closest?.('button, a');
  const k = e.key === ' ' ? (onControl ? 0 : e.shiftKey ? -1 : 1)
    : { ArrowDown: 1, PageDown: 1, ArrowUp: -1, PageUp: -1, Home: 'home', End: 'end' }[e.key];
  if (!k) return;
  e.preventDefault();
  if (busy || performance.now() < lockUntil) return;
  if (k === 'home') return go(ORDER[0]);
  if (k === 'end') return go(ORDER[ORDER.length - 1]);
  const sc = scroller();
  if (canScroll(sc, k)) {
    const page = e.key.startsWith('Page') || e.key === ' ';
    sc.scrollBy({ top: k * (page ? sc.clientHeight * 0.85 : 90), behavior: reduced.matches ? 'instant' : 'smooth' });
  } else step(k);
});

// swipe: outside the panel always steps; inside, only once the panel was already at its edge
let touch = null;
addEventListener('touchstart', (e) => {
  const sc = scroller(), t = e.touches[0];
  touch = { x: t.clientX, y: t.clientY, inPanel: sc.contains(e.target), top: !canScroll(sc, -1), end: !canScroll(sc, 1) };
}, { passive: true });
addEventListener('touchend', (e) => {
  if (!touch || busy || performance.now() < lockUntil) return (touch = null);
  const t = e.changedTouches[0], dx = t.clientX - touch.x, dy = t.clientY - touch.y;
  const vertical = Math.abs(dy) > Math.abs(dx);
  const d = vertical ? dy : dx;
  if (Math.abs(d) > 48) {
    const dir = d < 0 ? 1 : -1;
    if (!touch.inPanel || (vertical && (dir > 0 ? touch.end : touch.top))) step(dir);
  }
  touch = null;
}, { passive: true });

// pointing at a way out (or tabbing to it): its first clip waits decoded in the video element, the click plays it at once
const primeFor = (e) => {
  const g = e.target.closest?.('[data-go]'); if (!g || busy || g.dataset.go === cur || !ORDER.includes(g.dataset.go)) return;
  const [a, b] = route(ORDER, cur, g.dataset.go)[0]; film.prime(`${a}-${b}`);
};
document.addEventListener('pointerover', primeFor); document.addEventListener('focusin', primeFor);

// clicks: anything with data-go flies there (rail, minimap markers, hero buttons, brand)
document.addEventListener('click', (e) => {
  const g = e.target.closest('[data-go]');
  if (g) { e.preventDefault(); if (!busy) go(g.dataset.go); return; }
  const h = e.target.closest('.hot[data-cards]');
  if (h) {                                       // a place in the frame: bring its cards into the panel
    const sc = scroller(), target = sc.querySelector('.cards');
    if (target) sc.scrollTo({ top: target.getBoundingClientRect().top - sc.getBoundingClientRect().top + sc.scrollTop - 24, behavior: reduced.matches ? 'instant' : 'smooth' });
  }
});
addEventListener('hashchange', () => { const id = location.hash.slice(1) || ORDER[0]; if (ORDER.includes(id)) go(id); });
phone.addEventListener('change', () => framePos(cur));
let rz = 0; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (!busy) framePos(cur); }, 120); });

// ---------- start ----------
framePos(cur);
if (cur !== ORDER[0]) await film.still(cur, 0);
// text appears once the fonts are in (or after 2.5 s): a late font swap would shift the text
const fonts = ['650 40px Cormorant', '700 30px Cormorant', '400 16px Onest', '600 16px Onest', '500 13px "Alegreya SC"', '16px "Noto Sans Runic"'];
await Promise.race([Promise.all(fonts.map((f) => document.fonts?.load(f, 'Аa ᚱ').catch(() => {}))), sleep(2500)]);
initUI();
initTorch(document.getElementById('panel'));
initFire();
initFx(); initSound();                                      // snow on the text, frost, embers, glints; sound (off by default)
for (const r of document.querySelectorAll('#panel, .hud, .places')) splitLetters(r);   // once, while the text is still hidden
// a language switch rewrites strings in place: re-lay what was built on them (frost copy, letters, title)
onChange((changed) => {
  for (const el of changed) { frost(el); splitLetters(el); }
  setTitle();
});
arrive(cur);
root.classList.add('ready');
busy = false;
{ const t = new URLSearchParams(location.search).get('go'); if (t) setTimeout(() => go(t), 2500); }   // dev: ?go=<id> flies there by itself (headless checks)
watchLayoutShift();
('requestIdleCallback' in window ? requestIdleCallback : (f) => setTimeout(f, 1500))(() => {
  film.preload(ORDER);
  const legs = [];                                                   // every clip into memory: neighbours first, then the hub
  for (let i = 0; i < ORDER.length - 1; i++) legs.push(`${ORDER[i]}-${ORDER[i + 1]}`, `${ORDER[i + 1]}-${ORDER[i]}`);
  for (const id of ORDER.slice(1)) legs.push(`${id}-${ORDER[0]}`, `${ORDER[0]}-${id}`);
  film.preloadClips([...new Set(legs)]);
});
