// «Мапа»: the whole archive as one engraved survey sheet with semantic zoom.
// Overview (three groups + the strongest projects) → a group (every project with a line) → a project (reading panel).
import { T } from './strings.js';
import { loadData } from './data.js';
import { W, H, field, GW, GH, CELL, ownerAt, hAt, REGIONS, loadTerrain, adoptGrids } from './terrain.js';
import { S0, S1, gridRef } from './layout.js';
import { placeAll, loadPins } from './stable.js';
import { DATA_Q } from './world.js';
import { MapRenderer, SOFT, drawNeatline } from './render.js';
import { List } from './list.js';
import { renderProject, wirePanel, setGroups } from './panel.js';
import { symSVG, legendHTML } from './sym.js';
import { makeTown, siteFor, whysFor, inPoly, RT, TERR, Z } from './town.js';
import { townSite, parcelsFrom, siteFrom } from './parcels.js';
import { TOWNS, townFor } from './towns/index.js';
import { distName } from './districts.js';
import { LANG } from './lang.js';

const $ = (s) => document.querySelector(s);
const perf = (window.__perf = { prep: [], t0: Math.round(performance.now()) });
const root = document.documentElement;
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
const phoneMQ = matchMedia('(max-width: 820px)');
if (fine) root.classList.add('fine');
const canvasOK = (() => { try { return !!document.createElement('canvas').getContext('2d'); } catch { return false; } })();
const noMap = new URLSearchParams(location.search).get('map') === '0' || !canvasOK;
if (noMap) root.classList.add('nomap');

perf.mainStart = Math.round(performance.now());
// The map is painted in a worker (OffscreenCanvas) when the browser allows it: that worker also computes the land
// and the layout. Otherwise the terrain worker computes them and this thread paints (render.js).
const sheetEl = $('#sheet');
const OW = !noMap && !!sheetEl.transferControlToOffscreen && typeof OffscreenCanvas !== 'undefined' && new URLSearchParams(location.search).get('ow') !== '0';
let rworker = null, terrainFromWorker = null;
const early = window.__early;
if (OW && early) { rworker = early.w; terrainFromWorker = early.terrain; perf.workerAt = early.at;   // started by index.html
  try { const oc = sheetEl.transferControlToOffscreen(); rworker.postMessage({ type: 'init', canvas: oc }, [oc]); } catch (e) { console.info('canvas transfer failed:', e.message); } }
else if (OW) {
  try {
    rworker = new Worker(new URL('./render-worker.js?lang=' + LANG + DATA_Q, import.meta.url), { type: 'module' });
    const oc = sheetEl.transferControlToOffscreen(); rworker.postMessage({ type: 'init', canvas: oc }, [oc]);
    terrainFromWorker = new Promise((res, rej) => { rworker.addEventListener('message', function on(e) { if (e.data.type === 'terrain') { rworker.removeEventListener('message', on); res(e.data); } });
      rworker.addEventListener('error', (e) => rej(e)); });
  } catch (e) { console.info('OffscreenCanvas worker unavailable:', e.message); rworker = null; }
}
const terrainP = rworker ? terrainFromWorker.then((m) => { perf.terrain = Math.round(performance.now()); perf.workerBoot = m.wb; adoptGrids(m); return m.site; }) : loadTerrain();
// ---- language: static words, the toggle; switching keeps the view (the map's geometry is the same in both) ----
{
  document.documentElement.lang = LANG; document.title = T.docTitle;
  const set = (sel, prop, v) => { const el = document.querySelector(sel); if (el) el[prop] = v; };
  set('.skip', 'textContent', T.skip); set('.who', 'textContent', T.name); set('.back', 'textContent', T.back);
  set('.crumbs', 'ariaLabel', T.crumbsLabel); set('#list', 'ariaLabel', T.listTitle); set('#map', 'ariaLabel', T.mapLabel); set('#panel', 'ariaLabel', T.projectLabel);
  set('.sketch-t', 'textContent', T.mapDrawing); set('#lang', 'ariaLabel', T.langLabel);
  for (const b of document.querySelectorAll('#lang [data-lang]')) {
    b.setAttribute('aria-pressed', String(b.dataset.lang === LANG));
    b.addEventListener('click', () => { if (b.dataset.lang === LANG) return;
      try { localStorage.setItem('lang', b.dataset.lang); } catch {}
      try { if (typeof view !== 'undefined') sessionStorage.setItem('mapView', JSON.stringify({ cx: view.cx, cy: view.cy, s: view.s, hash: location.hash })); } catch {}
      const u = new URL(location.href); u.searchParams.set('lang', b.dataset.lang); location.replace(u.href); });
  }
}
// the fonts the map draws with start loading now (not when the first labels ask for them), and the painter worker gets
// the same files: only the families the canvas uses, Latin and Cyrillic subsets (it cannot see the page's fonts)
const CANVAS_FONTS = ['600 15px Cormorant', 'italic 500 14px Cormorant', '500 12px "Alegreya SC"', '700 12px "Alegreya SC"', '400 12px "Alegreya SC"', '400 12px Onest'];
if (document.fonts) for (const f of CANVAS_FONTS) document.fonts.load(f, 'Аа Zz').catch(() => {});
if (rworker) (async () => { try {
  const href = document.querySelector('link[href*="fonts.googleapis.com/css2"]')?.href; if (!href) throw new Error('no font css');
  const css = await (await fetch(href)).text(), faces = [];
  for (const b of css.match(/@font-face\s*{[^}]+}/g) || []) {
    const g = (k) => (b.match(new RegExp(k + ':\\s*([^;]+);')) || [])[1];
    const src = (b.match(/src:\s*(url\([^)]+\)[^;]*);/) || [])[1]; if (!src) continue;
    const family = g('font-family').replace(/['"]/g, ''), range = g('unicode-range') || 'U+0-10FFFF';
    if (!/^(Cormorant|Alegreya SC|Onest)$/.test(family) || !/U\+0000-00FF|U\+0400-045F|U\+0-10FFFF/i.test(range)) continue;
    faces.push({ family, src, style: g('font-style') || 'normal', weight: g('font-weight') || '400', unicodeRange: range });
  }
  perf.fontFaces = faces.length; rworker.postMessage({ type: 'fonts', faces });
} catch (e) { rworker.postMessage({ type: 'fonts', faces: [] }); } })();
const [data, pre] = await Promise.all([loadData(), terrainP]); perf.data = Math.round(performance.now()); perf.painter = rworker ? 'worker' : 'page';
$('#map').classList.add('drawn');
setGroups(data.groups);
// the layout, the parcels and the town sites usually come ready from the terrain worker; otherwise they are made here.
// Parcels: each island shared among its projects by the terrain (borders on ridges and shores); a town project then
// moves its marker to the best terrace inside its parcel, so the marker and the town are one place.
let regions, parcels; const sites = new Map();
if (pre && pre.regions) {
  regions = pre.regions;
  for (const p of data.projects) Object.assign(p, pre.pos[p.id]); perf.pins = pre.pins; perf.newIds = pre.newIds;
  parcels = parcelsFrom(pre.own, pre.segs);
  for (const [id, d] of Object.entries(pre.sites)) sites.set(id, Object.assign(siteFrom(d), { size: d.size, loose: d.loose }));
  perf.layout = perf.parcels = Math.round(performance.now()); perf.layoutIn = 'worker';
} else {
  if (pre?.error) console.info('layout in the worker failed, laying out here:', pre.error);
  // the layout runs on the Ukrainian texts in either language (same geometry), positions copied by id
  const ldata = LANG === 'uk' ? data : await loadData('uk');
  const placed = placeAll(ldata, await loadPins()); regions = placed.regions; perf.layout = Math.round(performance.now());
  for (const p of ldata.projects) p.layer = placed.layerOf(p); perf.pins = placed.pins();
  if (ldata !== data) for (const p of data.projects) { const q = ldata.byId.get(p.id); Object.assign(p, { x: q.x, y: q.y, side: q.side, grid: q.grid, layer: q.layer }); }
  // the parcels' indices are the data's order: the same in both languages (both sorted by rank)
  parcels = placed.parcels;
  perf.parcels = Math.round(performance.now());
  for (const p of data.projects) {   // every project's settlement site (siteFor: its size from the data, parcel-aware)
    const k = data.projects.indexOf(p), site = siteFor(p, townFor(p), parcels, k);
    if (site) { sites.set(p.id, site); if (site.size === 'town') { p.x = site.C[0]; p.y = site.C[1]; p.grid = gridRef(p.x, p.y); } }
  }
}
const gById = new Map(data.groups.map((g) => [g.id, g]));

// Kness roads: a minimum spanning tree over the work projects, each leg a gentle curve (an estate's road network)
const roads = (() => {
  // layer by layer (data/pins.json): the pinned projects' tree first, then each later project joins its nearest
  // neighbour, so a new project adds one road and never changes the others
  const ps = data.projects.filter((p) => p.group === 'work').sort((a, b) => (a.layer || 0) - (b.layer || 0)), inT = [ps[0]], out = ps.slice(1), legs = [];
  while (out.length) {
    let best = null; const L = Math.min(...out.map((p) => p.layer || 0));
    for (const a of inT) for (const b of out) { if ((b.layer || 0) !== L) continue; const d = Math.hypot(a.x - b.x, a.y - b.y); if (!best || d < best.d) best = { a, b, d }; }
    inT.push(best.b); out.splice(out.indexOf(best.b), 1);
    const { a, b: c } = best, mx = (a.x + c.x) / 2, my = (a.y + c.y) / 2, nx = -(c.y - a.y) * 0.12, ny = (c.x - a.x) * 0.12, pts = [];
    for (let t = 0; t <= 1.001; t += 0.1) pts.push([(1 - t) ** 2 * a.x + 2 * (1 - t) * t * (mx + nx) + t * t * c.x, (1 - t) ** 2 * a.y + 2 * (1 - t) * t * (my + ny) + t * t * c.y]);
    legs.push(pts);
  }
  return legs;
})();
rworker?.postMessage({ type: 'static', roads });

// ---------- DOM ----------
const mapEl = $('#map'), canvas = $('#sheet'), labelsEl = $('#labels'), platesEl = $('#regions');
const panel = $('#panel'), panelScroll = $('#panel-scroll'), crumbs = $('#crumbs'), cart = $('#cartouche'), hint = $('#hint');
const loupe = $('#loupe'), loupeTag = $('#loupe-tag');
labelsEl.classList.add('main');

const markers = new Map();   // id → { p, el, lensEl, lbW, lbH }
// the whole map names only the strongest few of each island (tier S, best rank first); the rest are bare markers there
const TOP = new Set(data.groups.flatMap((g) => data.projects.filter((p) => p.group === g.id && p.tier === 'S').sort((a, b) => a.rank - b.rank).slice(0, 2).map((p) => p.id)));
for (const p of data.projects) {
  const inner = `${symSVG(p.tier, 0, p.kindK, { full: !!TOWNS[p.id] })}<span class="lb"><span class="t">${esc(p.title)}</span>${p.proof ? `<span class="pf"><b>${esc(p.proof.num)}</b>${esc(p.proof.label)}</span>` : ''}<span class="ln">${esc(p.short)}</span><span class="yr">${esc(p.year)}${LANG === 'en' ? '' : ` · ${esc(p.grid)}`}</span></span>`;
  const a = document.createElement('a');
  a.className = `mk t${p.tier}${p.side < 0 ? ' left' : ''}${TOP.has(p.id) ? ' star' : ''}`; a.href = '#' + p.id; a.dataset.id = p.id; a.innerHTML = inner;
  a.setAttribute('aria-label', `${p.title} — ${p.line}`);
  labelsEl.append(a);
  markers.set(p.id, { p, el: a, size: [0, 0], nsize: [0, 0], near: false });
}
for (const g of data.groups) for (const d of regions[g.id].districts) {
  const el = document.createElement('span'); el.className = 'district'; el.textContent = distName(d); el.setAttribute('aria-hidden', 'true');
  platesEl.append(el); d.el = el;
}
for (const g of data.groups) {
  const b = document.createElement('button');
  b.type = 'button'; b.className = 'plate'; b.dataset.g = g.id;
  b.innerHTML = `<span class="nm">${esc(g.title)}</span><span class="ct" data-n>${T.projects(g.projects.length)}</span><span class="go">${T.zoomHere} +</span>`;
  platesEl.append(b); regions[g.id].plate = b;
}
$('#controls').innerHTML = `<button type="button" class="sq" data-z="in" aria-label="${T.zoomIn}">+</button><button type="button" class="sq" data-z="out" aria-label="${T.zoomOut}">−</button><button type="button" class="fit" data-z="fit">${T.fit}</button>`;
$('#legend').innerHTML = `<button type="button" class="lg-t" aria-expanded="false" aria-controls="legend-b">${T.legendTitle}</button><div class="lg-b" id="legend-b">${legendHTML()}</div>`;
$('#legend').querySelectorAll('.sym').forEach((s) => s.classList.add('lg'));
// the legend is a small button; it opens on click (and while the pointer is over it)
{ const lg = $('#legend'), bt = lg.querySelector('.lg-t'), set = (on) => { lg.classList.toggle('open', on); bt.setAttribute('aria-expanded', String(on)); uiCache = null; dirty = true; kick(); };
  bt.addEventListener('click', () => set(!lg.classList.contains('open')));
  lg.addEventListener('pointerenter', (e) => { if (e.pointerType === 'mouse') { uiCache = null; dirty = true; kick(); } });
  lg.addEventListener('keydown', (e) => { if (e.key === 'Escape') set(false); }); }
{ // loupe ticks
  let d = ''; for (let k = 0; k < 72; k++) { const a = (k / 72) * Math.PI * 2, r0 = k % 18 === 0 ? 79 : k % 6 === 0 ? 81.5 : 83;
    d += `<line x1="${(Math.cos(a) * r0).toFixed(2)}" y1="${(Math.sin(a) * r0).toFixed(2)}" x2="${(Math.cos(a) * 84.5).toFixed(2)}" y2="${(Math.sin(a) * 84.5).toFixed(2)}"/>`; }
  $('#loupe-ticks').innerHTML = d; $('#loupe-ticks').classList.add('ticks');
}
hint.textContent = fine ? T.hint : T.hintTouch;
const toggle = $('#map-toggle'); toggle.hidden = false; toggle.textContent = T.expandMap;

// ---------- towns («місто проєкту»): engraved into the sheet, revealed by zoom ----------
// zoom caps: a little past the project scale everywhere; inside a town's territory you may go much deeper
const S_CAP = 1.35, S_TOWN = 5.4;
let sMax = S_CAP;
const towns = new Map();   // id -> generated town plan (world coordinates)
// town plans are built after the first frame, one per idle slice (or at once when a route needs them)
const townQueue = data.projects.map((p) => [p.id, townFor(p)]);   // a town, a village or a hamlet for every project
function buildTown([id, table]) { if (rworker) return; const p = data.byId.get(id); const k = data.projects.indexOf(p); towns.set(id, Object.assign(makeTown(p, table, (x, y) => hAt(x, y) > 0.02, sites.get(id), { inParcel: (x, y) => parcels.at(x, y) === k }), { table })); dirty = true; if (R) { R.dirty = true; R.setTowns?.([towns.get(id)]); } }
let pendingRoute = null;
function ensureTowns() { if (rworker) return; while (townQueue.length) buildTown(townQueue.shift()); }
async function townsInIdle() { if (rworker) return; while (townQueue.length) { await idle(); if (!townQueue.length) break; buildTown(townQueue.shift()); kick(); } }
const sMaxAt0 = (x, y) => { for (const t of towns.values()) if (Math.hypot(x - t.C[0], y - t.C[1]) < (t.R || RT) * TERR * 1.15) return S_TOWN; return S_CAP; };
// once past the project scale, the deep zoom stays open anywhere (panning between towns never pushes the view out)
const sMaxAt = (x, y) => (view.s > S_CAP + 0.02 ? S_TOWN : sMaxAt0(x, y));
let townNow = null, townHot = null, lastTown = null;   // the town being read, and the landmark under the hand
const tcard = document.createElement('div'); tcard.className = 'tcard'; tcard.hidden = true; tcard.setAttribute('role', 'tooltip'); mapEl.append(tcard);
function placeTowns() {
  townNow = null; let bestD = Infinity;
  for (const [id, T0] of towns) {
    const m = markers.get(id), [sx, sy] = toScreen(T0.C[0], T0.C[1]);
    // from afar the project is only its marker; once the streets show, the town itself is the marker
    const own = view.s >= (T0.Z || Z).streets;
    if (m.townHide !== own) { m.townHide = own; m.el.classList.toggle('town-own', own); dirty = true; }   // sizes don't change: declutter skips it
    let inView = sx > area.x && sx < area.x + area.w && sy > area.y && sy < area.y + area.h;
    if (closeOn && world) { const t = world.tiltAt(view.s) * (world.tiltK ?? 1), hw = area.w / 2 / view.s, hh = area.h / 2 / view.s, dx = T0.C[0] - view.cx, dy = T0.C[1] - view.cy;   // under the tilt the far side shows more ground
      inView = Math.abs(dx) < hw * (1 + 0.5 * t) && dy > -hh * (1 + 1.2 * t) && dy < hh * (1 + 0.2 * t); }
    const dC = Math.hypot(view.cx - T0.C[0], view.cy - T0.C[1]); if (view.s >= (T0.Z || Z).streets && (inView || dC < (T0.R || RT)) && dC < bestD) { townNow = id; bestD = dC; }
  }
  // (the 3D world streams its own settlements: see streamTowns)
  if (townNow !== lastTown) { lastTown = townNow; if (!townNow) setTownHot(null); updateChrome(); }
  if (townNow && view.s >= 2 && !state.project && location.hash.slice(1) !== `${townNow}/${T.townSlug}`) history.replaceState(null, '', `#${townNow}/${T.townSlug}`);
  if ((!townNow || view.s < 2) && location.hash.endsWith('/' + T.townSlug)) history.replaceState(null, '', '#' + location.hash.slice(1).split('/')[0]);
}
// a landmark (or a stall) under the hand: its streets and neighbours light up, a card tells what it is
let hoverOff = 0;
function nearPoly(x, y, P, m) { if (inPoly(x, y, P)) return true; for (let i = 0; i < P.length; i++) { const a = P[i], b = P[(i + 1) % P.length], dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy || 1, t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / L)); if (Math.hypot(x - a[0] - dx * t, y - a[1] - dy * t) < m) return true; } return false; }
function townHitAt(sx, sy) {
  const T0 = townNow && towns.get(townNow); if (!T0 || view.s < Z.plan) return null;
  for (const h of T0.hits) {
    if (h.type === 'sign' && sx >= h.box[0] && sx <= h.box[2] && sy >= h.box[1] && sy <= h.box[3]) return h;
    if (h.type === 'lm' && inPoly(sx, sy, h.poly)) return h;
  }
  return null;
}
let cardHit = null; window.__cardBox = null; rworker?.postMessage({ type: 'card', box: window.__cardBox });
function setTownHot(h, sx, sy) {
  const key = h ? (h.type === 'sign' ? 'sign:' + h.name : h.id) : null;
  const changed = key !== townHot;
  if (changed) { townHot = key; if (R) R.dirty = true; dirty = true; kick(); }
  if (!h) { tcard.hidden = true; cardHit = null; window.__cardBox = null; rworker?.postMessage({ type: 'card', box: window.__cardBox }); return; }
  cardHit = h;
  if (!changed && !tcard.hidden) return;   // same building: the card stays put (no jitter)
  const T0 = towns.get(townNow), f = { architecture: { edges: T0.edges }, stack: T0.stack };
  if (h.type === 'sign') tcard.innerHTML = `<b>${esc(h.name)}</b><span class="tt">${esc(h.why)}</span>`;
  else {
    const n = T0.lm.get(h.id).n, rows = [];
    for (const e of f.architecture.edges) if (e.from === h.id || e.to === h.id) { const o = T0.lm.get(e.from === h.id ? e.to : e.from).n; rows.push(`<li>${e.from === h.id ? '→' : '←'} ${esc(o.label)}${e.label ? ` <em>${esc(e.label)}</em>` : ''}</li>`); }
    const why = whysFor(n.tech, f.stack);
    tcard.innerHTML = `<b>${esc(n.label)}</b><span class="tt">${esc(n.tech)}</span>${n.role ? `<span class="tt">${esc(n.role)}</span>` : ''}${rows.length ? `<ul>${rows.join('')}</ul>` : ''}${why.length ? `<dl>${why.map((w) => `<dt>${esc(w.name)}</dt><dd>${esc(w.why)}</dd>`).join('')}</dl>` : ''}<button type="button" class="tgo" data-id="${esc(h.id)}">${fine ? T.townClick : T.townRead + ' →'}</button>`;
  }
  tcard.hidden = false;
  placeCard();
}
// the card stands beside its building, on the side with the most free room, away from the streets it links to,
// never over the building, always inside the frame; it is re-placed only when the map moves
function placeCard() {
  const h = cardHit; if (!h || tcard.hidden) return;
  const T0 = towns.get(townNow); if (!T0) return;
  const hh = T0.hits.find((q) => (h.type === 'lm' ? q.id === h.id : q.name === h.name)) || h;
  const pts = hh.poly || [[hh.box[0], hh.box[1]], [hh.box[2], hh.box[3]]];
  const bx0 = Math.min(...pts.map((q) => q[0])), bx1 = Math.max(...pts.map((q) => q[0])), by0 = Math.min(...pts.map((q) => q[1])), by1 = Math.max(...pts.map((q) => q[1]));
  const avoid = [[bx0 - 6, by0 - 6, bx1 + 6, by1 + 6]];
  let nx = 0, ny = 0;
  if (h.type === 'lm') for (const e of T0.edges) if (e.from === h.id || e.to === h.id) {
    const o = T0.hits.find((q) => q.id === (e.from === h.id ? e.to : e.from)); if (!o) continue;
    const ox = o.poly.reduce((a, q) => a + q[0], 0) / o.poly.length, oy = o.poly.reduce((a, q) => a + q[1], 0) / o.poly.length;
    nx += ox - (bx0 + bx1) / 2; ny += oy - (by0 + by1) / 2;
    avoid.push([Math.min(ox, bx0) , Math.min(oy, by0), Math.max(ox, bx1), Math.max(oy, by1)].map((v, i) => v + (i < 2 ? -4 : 4)));
  }
  const cw = tcard.offsetWidth, ch = tcard.offsetHeight, g = 22, cy = (by0 + by1) / 2 - ch / 2, cx = (bx0 + bx1) / 2 - cw / 2;
  const fx0 = area.x + 14, fy0 = area.y + 14, fx1 = area.x + area.w - 14, fy1 = area.y + area.h - 14;
  const cand = [[bx1 + g, cy, 1, 0], [bx0 - g - cw, cy, -1, 0], [cx, by1 + g, 0, 1], [cx, by0 - g - ch, 0, -1]];
  let best = null;
  for (const [x0, y0, dx, dy] of cand) {
    const x = Math.min(fx1 - cw, Math.max(fx0, x0)), y = Math.min(fy1 - ch, Math.max(fy0, y0)), b = [x, y, x + cw, y + ch];
    const ov = (a) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
    const sc = ov(avoid[0]) * 20 + avoid.slice(1).reduce((t, a) => t + ov(a), 0) * 0.6 + (Math.abs(x - x0) + Math.abs(y - y0)) * 30 + (dx * nx + dy * ny) * 2;
    if (!best || sc < best.sc) best = { x, y, sc };
  }
  tcard.style.transform = `translate(${Math.round(best.x)}px, ${Math.round(best.y)}px)`;
  window.__cardBox = [best.x, best.y, best.x + cw, best.y + ch]; rworker?.postMessage({ type: 'card', box: window.__cardBox });
}
tcard.addEventListener('click', (e) => { const b = e.target.closest('.tgo'); if (b && townNow) openFromTown(townNow, b.dataset.id); });
// fit the town's walls in the free map area
// a project opens on its flat plan with every building (beside the panel); «Показати на мапі» goes on into the tilt
// (any settlement: a town, a village or a hamlet; before its plan has arrived, its site from the layout)
function townView(id, deep) {
  const T0 = towns.get(id), st = sites.get(id), p = data.byId.get(id), C = T0 ? T0.C : st ? st.C : [p.x, p.y], R = T0 ? T0.R || RT : RT * 0.62;
  return { cx: C[0], cy: C[1], s: deep ? 3.4 : Math.min(R < RT * 0.8 ? 3.1 : 2.55, Math.max(Z.lots + 0.1, Math.min(area.w, area.h) / (R * 2.2))) };   // a small settlement a little closer (a first tilt)
}
function openTown(id, instant) {
  if (!towns.has(id) && !sites.has(id)) return;
  if (state.project) closePanel();
  if (phoneMQ.matches && !mapEl.classList.contains('expanded')) toggle.click();
  measure(); flyTo(townView(id, true), instant);
}
// a landmark's click: the panel opens on the matching section; the town stays in view beside it
function openFromTown(id, bid) {
  const sec = towns.get(id).table.sections?.[bid];
  const show = openProject(id, false, { noFly: true });
  show(sec ? 3 : 2, false);
  setTownHot(null);
  requestAnimationFrame(() => {
    const art = panelScroll.firstElementChild;
    const target = sec ? art.querySelectorAll('.deep article')[sec.deep] : art.querySelector('.arch');
    if (target) { panelScroll.scrollTo({ top: target.getBoundingClientRect().top - panelScroll.getBoundingClientRect().top + panelScroll.scrollTop - 70, behavior: 'instant' }); target.classList.add('flash'); setTimeout(() => target.classList.remove('flash'), 1600); }
    art.querySelector(`.arch g.n[data-n="${CSS.escape(bid)}"]`)?.classList.add('hot');
    if (!phoneMQ.matches) { const L = towns.get(id).lm.get(bid); flyTo({ cx: L.b.c[0], cy: L.b.c[1], s: Math.max(view.s, 2.2) }); }
  });
}

// ---------- the 3D layer: lazy, only near a town past s 2.6; falls back to the 2.5D sheet ----------
const g3Host = $('#town3d');
// quality tiers: picked from the GPU (an office laptop's integrated graphics → low), forced with ?tier=low|mid|high,
// and stepped down at run time when the 3D frame time stays high
const TIERS = { high: { dpr: 2, ground: 2048, snow: 260, smoke: true, sparks: true, embers: true }, mid: { dpr: 1.5, ground: 2048, snow: 120, smoke: true, sparks: true, embers: false },
  low: { dpr: 1, ground: 1024, snow: 0, smoke: false, sparks: false, embers: false } };
const TIER_NAME = (() => { const q = new URLSearchParams(location.search).get('tier'); if (TIERS[q]) return q;
  let r = ''; try { const g = document.createElement('canvas').getContext('webgl2') || document.createElement('canvas').getContext('webgl'); const e = g && g.getExtension('WEBGL_debug_renderer_info'); r = e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : ''; } catch {}
  if (!r || /SwiftShader|llvmpipe|Basic Render|Intel|UHD|Iris|Mali|Adreno|PowerVR|Apple GPU/i.test(r)) return 'low';
  if ((navigator.deviceMemory || 8) <= 4 || (navigator.hardwareConcurrency || 8) <= 4) return 'mid';
  return 'high'; })();
let tier = TIER_NAME; const Q = () => ({ ...TIERS[tier] });
perf.tier = tier;
const GL_OK = (() => { const q = new URLSearchParams(location.search).get('gl'); if (q === '0') return false; if (q === '1') return true;
  if (SOFT || navigator.connection?.saveData) return false; try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } })();
let world = null, worldLoading = false, g3Failed = false, g3ShownAt = 0, closeOn = false, lastBuild = 0;
// The town mode is decided once, at load: «3d» (WebGL2, not emulated, or ?gl=1) or «25d». It changes only if the GL
// context is lost (then 2.5D for the rest of the session). In «3d» the 2.5D extrusion is never drawn.
let TOWN_MODE = GL_OK ? '3d' : '25d'; perf.townMode = TOWN_MODE;
// Round 14 — one continuous close-zoom world (like a map app): past W_IN the GL layer covers the whole map area. Its
// ground is the engraved sheet in streamed tiles (painted in the render worker), the settlements round the view are
// built nearest first and dropped when far. The flat plan at pitch 0 and the tilted town are the same GL scene, the
// view pans from town to town without leaving, and only zooming out below W_OUT gives the view back to the sheet.
const W_IN = Z.lots, W_OUT = Z.lots - 0.12;
perf.tiles = { painted: 0, ms: 0, first: 0 }; perf.townBuild = [];
// background work waits for a quiet moment: an idle slot, and no input for 0.6 s (so it never lands inside a pan or zoom)
const idle = () => new Promise((r) => { const go = () => { if (performance.now() - lastInput < 600) { setTimeout(go, 200); return; } (window.requestIdleCallback ? requestIdleCallback(() => r(), { timeout: 400 }) : setTimeout(r, 16)); }; go(); });
const tilesPending = new Map(); let tileSeq = 0;
function paintTile(cx, cy, size, N) {
  if (rworker) return new Promise((r) => { const id = ++tileSeq; tilesPending.set(id, r); rworker.postMessage({ type: 'tile', id, cx, cy, size, N }); });
  return new Promise((r) => setTimeout(() => { const c = document.createElement('canvas'), m = new MapRenderer(c); m.M = 0; m.resize(N, N, 1);   // no worker: on this thread
    m.paint(m.bctx, { cx, cy, s: N / size, ox: N / 2, oy: N / 2, area: { x: -200, y: -200, w: N + 400, h: N + 400 }, lens: null, route: null, sel: null, knock: [], intro: 1, roads, towns: null, tile: true }, null); r(m.base); }, 0));
}
async function ensureWorld() {
  if (world || worldLoading || TOWN_MODE !== '3d' || g3Failed) return world;
  worldLoading = true; const t0 = performance.now();
  try {
    const mod = await import('./world3d.js'); perf.prep.push(['three loaded', Math.round(performance.now() - t0)]);
    world = mod.createWorld(g3Host, { paintTile, tileN: tier === 'low' ? 256 : 512, maxLevel: tier === 'high' ? 3 : 2, budget: tier === 'low' ? 48 : tier === 'mid' ? 64 : 80,
      slice: tier === 'high' ? 6 : 4, onBuilt: (id, ms, wall, max) => { perf.townBuild.push([id, Math.round(ms), Math.round(wall), max]); kick(); }, onWarm: (id, c, d) => { (perf.warm = perf.warm || []).push([id, c, d]); },
      onTile: (ms) => { perf.tiles.painted++; perf.tiles.ms += ms || 0; kick(); } });
  } catch (err) { console.info('3D world unavailable, staying 2.5D:', err.message); g3Failed = true; }
  worldLoading = false; kick(); return world;
}
function buildIn(id) {   // one settlement into the world (synchronous; timed)
  const T0 = towns.get(id); if (!T0 || world.towns.has(id)) return;
  if (world.addTown(T0, Q())) lastBuild = performance.now();
}
// in «3d» mode, right after the first frame: three.js and the world, then the nearest settlement and its shaders
async function preload3D() {
  if (TOWN_MODE !== '3d') return;
  await idle(); const t0 = performance.now();
  if (!(await ensureWorld())) return;
  world.resize(area, TIERS[tier].dpr);
  for (let k = 0; k < 200 && !towns.size; k++) await new Promise((r) => setTimeout(r, 100));   // the worker sends the towns
  const near = [...towns.values()].filter((T0) => T0.size === 'town').sort((a, b) => Math.hypot(a.C[0] - view.cx, a.C[1] - view.cy) - Math.hypot(b.C[0] - view.cx, b.C[1] - view.cy))[0];
  if (near && !world.towns.has(near.id)) { await idle(); buildIn(near.id); while (world.building || world.warming) { world.pump(6); await new Promise((r) => requestAnimationFrame(r)); } }
  await idle(); const t1 = performance.now(); await world.compile(); perf.prep.push(['shaders compiled (ms)', Math.round(performance.now() - t1)]);
  perf.prep.push(['ready', Math.round(performance.now() - t0)]); perf.worldReady = Math.round(performance.now());
}
// settlements round the view: wanted nearest first; one built per frame at most (a big town only when the hand rests
// or when it is right under the view), far ones dropped
function streamTowns(now, stream) {
  const reach = Math.hypot(area.w, area.h) / view.s * 0.7 + 80, cand = [];
  for (const [id, T0] of towns) { const d = Math.hypot(T0.C[0] - view.cx, T0.C[1] - view.cy) - (T0.R || RT) * TERR; if (d < reach) cand.push([d, id, T0]); }
  cand.sort((a, b) => a[0] - b[0]);
  // before the close zoom only the settlement under the view centre is built ahead; inside it, everything round the view
  const next = cand.find(([d, id]) => !world.towns.has(id) && (closeOn || view.s >= W_IN - 0.2 || d < 0));
  if (next && !world.building && now - lastBuild > 60) buildIn(next[1]);   // sliced: a few ms per frame, never a long task
  for (const id of [...world.towns.keys()]) { const T0 = towns.get(id), d = Math.hypot(T0.C[0] - view.cx, T0.C[1] - view.cy) - (T0.R || RT) * TERR; if (d > reach * 2.5 + 200) world.dropTown(id); }
  return !next;
}
function update3D(now) {
  if ((g3Failed || world?.lost) && TOWN_MODE === '3d') { TOWN_MODE = '25d'; perf.townMode = '25d (context lost)'; if (world) { world.dispose(); world = null; } closeOn = false; root.classList.remove('g3'); return false; }
  if (TOWN_MODE !== '3d') return false;
  const want = view.s >= W_IN || (closeOn && view.s >= W_OUT);
  if (!world) { if (want || view.s >= Z.plan) ensureWorld(); return false; }
  if (view.s >= Z.plan) { const st = world.stream(view, view.s, world.tiltAt(view.s), area); streamTowns(now); world.cover = st; }
  if (want && !closeOn) {   // enter: once the ground under the view is there and the settlement in the middle is built
    const st = world.cover, ready = st && st.coarse && (!townNow || world.towns.has(townNow));
    if (ready) { closeOn = true; g3ShownAt = now; world.tiltFrom = view.s > Z.tilt0 + 0.05 ? now : 0; world.show(true); perf.closeAt = perf.closeAt || Math.round(now);
      magnet = null; if (hoverId) setHot(null, false); loupeTag.textContent = ''; loupe.classList.remove('open', 'zoom', 'zoom-hint'); }
  } else if (!want && closeOn) { closeOn = false; world.show(false); if (R) R.dirty = true; dirty = true; }
  root.classList.toggle('g3', closeOn && now - g3ShownAt > 180);
  if (!closeOn) return !!world.busy && view.s >= Z.plan;   // tiles and settlements still arriving ahead of the close zoom
  // the tilt was held while the town was still flat: it eases in now (0.7 s), then follows the zoom again
  let tiltK = 1; if (world.tiltFrom) { const u = Math.min(1, (now - world.tiltFrom) / 700); tiltK = reduced ? 1 : u * u * (3 - 2 * u); if (u >= 1) world.tiltFrom = 0; }
  world.tiltK = tiltK;
  const t0 = performance.now(), anim = world.render({ view, area, s: view.s, tiltK, hot: townHot, hotTown: townNow, now, reduced, dpr: TIERS[tier].dpr, animate: now - lastInput < 8000 && !document.hidden }) || tiltK < 1;
  // auto step-down: if GL frames keep taking long while the view moves, lower the pixel ratio and the ambient effects
  const dt3 = now - (world.lastNow || now); world.lastNow = now;
  if (dt3 > 0 && dt3 < 500 && wasMoving) { world.ft = (world.ft || 16) * 0.95 + dt3 * 0.05; if (world.ft > 45 && tier !== 'low' && now - (world.stepAt || 0) > 3000) { tier = tier === 'high' ? 'mid' : 'low'; world.stepAt = now; world.setQuality(Q()); perf.stepDown = (perf.stepDown || []).concat(tier); } }
  perf.render3d = performance.now() - t0;
  return anim || now - g3ShownAt < 200 || world.busy;
}
const g3On = () => !!(world && closeOn && performance.now() - g3ShownAt > 190);

perf.towns = Math.round(performance.now());
// ---------- the list ----------
let filterSet = null, hoverId = null;
const list = new List(data, $('#list'), {
  hover: (id) => setHot(id, true),
  filter: (set) => { filterSet = set; applyFilter(); },
  region: (g) => go(g),
});

// ---------- view ----------
// the painter: in the worker (a thin proxy here) or on this thread
function plainData(v, seen = new Map()) {
  if (typeof v === 'function') return undefined;
  if (v === null || typeof v !== 'object' || ArrayBuffer.isView(v)) return v;
  if (seen.has(v)) return seen.get(v);
  if (v instanceof Map) { const m = new Map(); seen.set(v, m); for (const [k, x] of v) m.set(k, plainData(x, seen)); return m; }
  if (Array.isArray(v)) { const a = []; seen.set(v, a); for (const x of v) a.push(plainData(x, seen)); return a; }
  const o = {}; seen.set(v, o); for (const k in v) { const x = v[k]; if (typeof x !== 'function') o[k] = plainData(x, seen); } return o;
}
class WorkerPainter {
  constructor(w) { this.w = w; this._dirty = false; this.grounds = new Map();
    w.addEventListener('message', (e) => { const m = e.data;
      if (m.type === 'hits') { if (g3On()) return;   // in 3D the hit shapes come from the 3D labels pass, not from the sheet
        for (const [id, h] of Object.entries(m.hits)) { const T0 = towns.get(id); if (T0 && h.length) T0.hits = h; } }
      else if (m.type === 'first') { if (!perf.firstFrame) perf.firstFrame = Math.round(performance.now()); }
      else if (m.type === 'town') { if (m.error) { console.info('settlement', m.id, 'failed:', m.error); return; } const p = data.byId.get(m.id);
        towns.set(m.id, Object.assign(m.T, { table: townFor(p), hits: [] })); const qi = townQueue.findIndex(([id]) => id === m.id); if (qi >= 0) townQueue.splice(qi, 1);
        dirty = true; kick(); if (pendingRoute !== null && (towns.has(pendingRoute.split('/')[0]))) { const h = pendingRoute; pendingRoute = null; route_(h, true); } }
      else if (m.type === 'tile') { const r = tilesPending.get(m.id); if (r) { tilesPending.delete(m.id); perf.tiles.wms = (perf.tiles.wms || 0) + m.ms; r(m.bmp); } else m.bmp.close?.(); }
      else if (m.type === 'ground') { const r = this.grounds.get(m.id); if (r) { this.grounds.delete(m.id); const c = document.createElement('canvas'); c.width = m.bmp.width; c.height = m.bmp.height; c.getContext('2d').drawImage(m.bmp, 0, 0); m.bmp.close?.(); r(c); } } }); }
  set dirty(v) { if (v) this._dirty = true; } get dirty() { return this._dirty; }
  resize(w, h, dpr) { sheetEl.style.width = w + 'px'; sheetEl.style.height = h + 'px'; this.w.postMessage({ type: 'resize', w, h, dpr }); }
  frame(st) {
    const { towns: _t, roads: _r, parcels: _p, sel, ...rest } = st;
    this.w.postMessage({ type: 'frame', st: { ...rest, sel: sel ? { x: sel.x, y: sel.y } : null }, dirty: this._dirty }); this._dirty = false;
    return false;   // the worker finishes its banded paintings by itself
  }
  // town plans go to the painter as plain data (helper functions inside them are dropped; the painter only draws)
  setTowns(list) { try { this.w.postMessage({ type: 'towns', towns: list.map(({ hits, ...T0 }) => plainData(T0)) }); } catch (e) { console.info('town not cloneable for the painter:', e.message); } }
  ground(T0, N, Lg) { return new Promise((r) => { const id = T0.id + ':' + N; this.grounds.set(id, r); this.w.postMessage({ type: 'ground', id, C: T0.C, N, Lg }); }); }
}
// the map's frame (double rule, survey ticks and letters) on its own fixed canvas: it never swims with the map while it
// is dragged; only the ticks and letters follow the view, redrawn when the view changes (cheap)
const frameCv = document.createElement('canvas'); frameCv.className = 'frame'; frameCv.setAttribute('aria-hidden', 'true'); sheetEl.after(frameCv);
const fctx = frameCv.getContext('2d'); let frameKey = '';
function drawFrame() {
  const dp = Math.min(2, devicePixelRatio || 1), w = mapW, h = mapH, [ox, oy] = O();
  const key = `${view.cx.toFixed(2)}|${view.cy.toFixed(2)}|${view.s.toFixed(4)}|${area.x}|${area.y}|${area.w}|${area.h}|${w}|${h}`; if (key === frameKey) return; frameKey = key;
  if (frameCv.width !== Math.round(w * dp) || frameCv.height !== Math.round(h * dp)) { frameCv.width = Math.round(w * dp); frameCv.height = Math.round(h * dp); frameCv.style.width = w + 'px'; frameCv.style.height = h + 'px'; }
  fctx.setTransform(1, 0, 0, 1, 0, 0); fctx.clearRect(0, 0, frameCv.width, frameCv.height); fctx.setTransform(dp, 0, 0, dp, 0, 0);
  drawNeatline(fctx, { area, cx: view.cx, cy: view.cy, s: view.s, ox, oy });
}
const R = noMap ? null : rworker ? new WorkerPainter(rworker) : new MapRenderer(canvas);
const view = { cx: W / 2, cy: H / 2, s: 0.3 };
let area = { x: 0, y: 0, w: 1, h: 1 }, mapW = 1, mapH = 1;
let flight = null, wheel = null, vel = null, dirty = true, lens = null, lensT = null, magnet = null;   // magnet = id of the marker under the loupe
const state = { project: null, region: null };
const land = (() => { let x0 = W, y0 = H, x1 = 0, y1 = 0;
  for (let j = 0; j < GH; j++) for (let i = 0; i < GW; i++) if (field[j * GW + i] > 0) { x0 = Math.min(x0, i * CELL); x1 = Math.max(x1, i * CELL); y0 = Math.min(y0, j * CELL); y1 = Math.max(y1, j * CELL); }
  return { x0: x0 - 40, y0: y0 - 40, x1: x1 + 40, y1: y1 + 40 }; })();
const tA = S1 * 0.74, tB = S1 * 0.97, tC = S1 * 1.34, RAIL = 60;   // overview | group | closer (descriptions for all) — then the towns
let sMin = 0.1;


function measure() {
  const r = mapEl.getBoundingClientRect(); mapW = r.width; mapH = r.height;
  const phone = phoneMQ.matches;
  let x = 0, y = 0, w = mapW, h = mapH;
  if (!phone) {
    const top = $('.top').getBoundingClientRect().bottom;
    const lw = state.project ? RAIL : parseFloat(getComputedStyle(root).getPropertyValue('--list-w')) || 348;
    x = lw; y = top; w = mapW - lw; h = mapH - top;
    if (state.project) w -= Math.min(760, innerWidth * 0.53);
  }
  const old = area; area = { x, y, w, h };
  // keep the picture still when the free area changes (the panel slides in, the window resizes)
  const oox = old.x + old.w / 2, ooy = old.y + old.h / 2, nox = x + w / 2, noy = y + h / 2;
  if (old.w > 1) { view.cx += (nox - oox) / view.s; view.cy += (noy - ooy) / view.s; }
  mapEl.style.setProperty('--ax', x + 'px'); mapEl.style.setProperty('--ar', (mapW - x - w) + 'px');
  // labels and markers never leave the sheet's frame
  const cl = `inset(${y + 15}px ${mapW - x - w + 15}px ${mapH - y - h + 15}px ${x + 15}px)`;
  $('#lclip').style.clipPath = cl; $('#rclip').style.clipPath = cl; uiCache = null;
  sMin = Math.min(fitBox(land).s * 0.8, 0.3);
}
// the whole map: room kept for the overlays (zoom buttons on the right, the hint at the bottom), so the group names fit
function fitLand() {
  const L = 30, Rr = phoneMQ.matches ? 30 : 86, Tp = 30, B = phoneMQ.matches ? 30 : 54;
  const s = Math.min((area.w - L - Rr) / (land.x1 - land.x0), (area.h - Tp - B) / (land.y1 - land.y0));
  return { cx: (land.x0 + land.x1) / 2 + (Rr - L) / 2 / s, cy: (land.y0 + land.y1) / 2 + (B - Tp) / 2 / s, s };
}
function fitBox(b, pad = 40, padTop = 0) {
  const s = Math.min((area.w - pad * 2) / (b.x1 - b.x0), (area.h - pad * 2 - padTop) / (b.y1 - b.y0));
  return { cx: (b.x0 + b.x1) / 2, cy: (b.y0 + b.y1) / 2 - padTop / 2 / s, s };
}
const O = () => [area.x + area.w / 2, area.y + area.h / 2];
const toScreen = (x, y) => { const [ox, oy] = O(); return [(x - view.cx) * view.s + ox, (y - view.cy) * view.s + oy]; };
const toWorld = (sx, sy) => { const [ox, oy] = O(); return [(sx - ox) / view.s + view.cx, (sy - oy) / view.s + view.cy]; };

// smooth zoom-and-pan (van Wijk & Nuij): zooms out a little on long glides, so you see where you are going
function flyTo(t, instant) {
  wheel = null; vel = null; magnet = null;
  if (lensT) { lensT = null; lens = null; loupe.classList.remove('on'); }
  if (instant || reduced) { flight = null; Object.assign(view, t); dirty = true; kick(); return; }
  const rho = 1.25, w0 = area.w / view.s, w1 = area.w / t.s, ux0 = view.cx, uy0 = view.cy, dx = t.cx - ux0, dy = t.cy - uy0, d2 = dx * dx + dy * dy;
  let S, at;
  if (d2 < 1e-6) { S = Math.log(w1 / w0) / rho; at = (u) => [ux0, uy0, w0 * Math.exp(rho * u * S)]; }
  else {
    const d1 = Math.sqrt(d2), b0 = (w1 * w1 - w0 * w0 + rho ** 4 * d2) / (2 * w0 * rho * rho * d1), b1 = (w1 * w1 - w0 * w0 - rho ** 4 * d2) / (2 * w1 * rho * rho * d1);
    const r0 = Math.log(Math.sqrt(b0 * b0 + 1) - b0), r1 = Math.log(Math.sqrt(b1 * b1 + 1) - b1); S = (r1 - r0) / rho;
    at = (u) => { const s = u * S, c = Math.cosh(r0), q = w0 / (rho * rho * d1) * (c * Math.tanh(rho * s + r0) - Math.sinh(r0)); return [ux0 + q * dx, uy0 + q * dy, w0 * c / Math.cosh(rho * s + r0)]; };
  }
  const dur = Math.min(1500, Math.max(550, Math.abs(S) * 520));
  flight = { at, t0: performance.now(), dur };
  kick();
}
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

// frame pacing: on an emulated or very slow GPU (frames over ~150 ms) the map draws at most ~3 times a second,
// so the browser never queues frames it cannot show; easing is time-based, so motion still lands on time
let raf = 0, lastT = 0, fresh = true, slow = SOFT, slowRun = 0;
function kick() { if (!raf) raf = slow ? setTimeout(() => requestAnimationFrame(tick), 300) : requestAnimationFrame(tick); }
let lastLod = -1, lastLensLod = -1;
let wantLife = false, wasMoving = false, lifeTimer = 0, lastInput = performance.now();
for (const ev of ['pointermove', 'pointerdown', 'wheel', 'keydown', 'touchstart']) addEventListener(ev, () => { lastInput = performance.now(); }, { passive: true, capture: true });
function tick(now) {
  perf.ticks = (perf.ticks || 0) + 1;
  raf = 0;
  let active = false;
  // time-based easing: motion settles in wall-clock time even when frames are slow
  const raw = (now - lastT) / 1000;
  if (!fresh && !slow) { slowRun = raw > 0.15 ? slowRun + 1 : 0; if (slowRun > 4) slow = true; }
  const dt = fresh ? 1 / 60 : Math.min(slow ? 0.5 : 0.25, raw); lastT = now; fresh = false;
  const k = (rate) => 1 - Math.exp(-dt * rate);
  if (flight) {
    const u = Math.min(1, (now - flight.t0) / flight.dur), [x, y, w] = flight.at(ease(u));
    view.cx = x; view.cy = y; view.s = area.w / w; dirty = true;
    if (u >= 1) flight = null; else active = true;
  }
  if (wheel) {
    const ns = view.s + (wheel.s - view.s) * k(15);
    view.s = Math.abs(ns - wheel.s) < wheel.s * 0.002 ? wheel.s : ns;
    const [ox, oy] = O(); view.cx = wheel.wx - (wheel.mx - ox) / view.s; view.cy = wheel.wy - (wheel.my - oy) / view.s;
    if (closeOn && world) for (let it = 0; it < 3; it++) {   // under the tilt: the ground point under the hand stays under it
      const g = world.groundAt(view, view.s, wheel.mx - area.x, wheel.my - area.y, area, world.tiltK ?? 1); if (!g) break; view.cx += wheel.wx - g[0]; view.cy += wheel.wy - g[1]; }
    dirty = true; if (view.s === wheel.s) wheel = null; else active = true;
  }
  if (vel) {
    const f = dt * 60; view.cx -= vel.x * f / view.s; view.cy -= vel.y * f / view.s; const dec = Math.exp(-dt * 6.3); vel.x *= dec; vel.y *= dec; dirty = true;
    if (Math.hypot(vel.x, vel.y) < 0.2) vel = null; else active = true;
  }
  clampView();
  if (lensT) {   // the loupe follows the pointer, and snaps onto a marker under it
    // a gentle pull: only within ~24 px of a marker, and only a third of the way; the lens never jumps
    const fineCur = townNow && view.s >= Z.plan; loupe.classList.toggle('small', !!fineCur);
    const mg = magnet && markers.get(magnet); let tx = lensT.x, ty = lensT.y, tr = fineCur ? 22 : mg ? 74 : 86;
    if (mg) { const mx = mg.sx + mapRectX, my = mg.sy + mapRectY, dd = Math.hypot(mx - tx, my - ty); if (dd < 24) { const f = (1 - dd / 24) * 0.33; tx += (mx - tx) * f; ty += (my - ty) * f; } }
    if (!lens) lens = { x: tx, y: ty, r: tr };
    const kp = reduced ? 1 : k(26), kr = reduced ? 1 : k(17);
    lens.x += (tx - lens.x) * kp; lens.y += (ty - lens.y) * kp; lens.r += (tr - lens.r) * kr;
    if (Math.abs(tx - lens.x) + Math.abs(ty - lens.y) + Math.abs(tr - lens.r) > 0.3) active = true;
    loupe.style.transform = `translate(${lens.x}px, ${lens.y}px)`;
    loupe.firstElementChild.style.transform = `scale(${lens.r / 88})`;
  }
  if (R) {   // markers under the loupe open up to the next level of detail
    const lx = lens && lensT && fine ? lens.x - mapRectX : -1e4, ly = lens && lensT && fine ? lens.y - mapRectY : -1e4, lr = lens ? lens.r : 0;
    for (const m of markers.values()) {
      const n = Math.hypot(m.sx - lx, m.sy - ly) < lr - 4;
      if (n !== m.near) { m.near = n; m.el.classList.toggle('near', n); dirty = true; }
    }
  }
  if (dirty) { if (R) R.dirty = true; placeTowns(); if (!g3On()) placeLabels(); if (cardHit) requestAnimationFrame(placeCard); }
  if (R) {
    const [ox, oy] = O();
    const L = lens && lensT && fine && !(townNow && view.s >= Z.plan) && !drag?.moved ? { x: lens.x - mapRectX, y: lens.y - mapRectY, r: lens.r } : null;
    let intro = 1;
    if (introT0) { intro = Math.min(1, (now - introT0) / 1900); R.dirty = true; if (intro < 1) active = true; else { introT0 = 0; root.classList.remove('intro'); } }
    if (!perf.firstFrame && !rworker) perf.firstFrame = Math.round(performance.now());
    if (!g3On() && R.frame({ cx: view.cx, cy: view.cy, s: view.s, ox, oy, area, lens: L, route: route, sel: state.project ? markers.get(state.project).p : null, knock: knockMain, intro, roads, towns, townHot, now, gl: g3On(), flat: TOWN_MODE === '3d' && !g3On(), townFocus: townNow, parcels: parcels.segs, moving: !!(flight || wheel || vel || drag?.moved || pinch), zooming: !!(flight || wheel || pinch), noFrame: true })) active = true;   // a full-quality repaint is still arriving in bands
    if (update3D(now)) wantLife = true;
    drawFrame();
  }
  dirty = false;
  if (townHot && !townHot.startsWith('sign:') && now - lastInput < 8000) wantLife = true;   // packets drift along the lit streets
  const moving = !!(flight || wheel || vel || drag?.moved || pinch);
  if (wasMoving && !moving && R) { R.dirty = true; dirty = true; active = true; }   // motion ended: one full-quality repaint
  wasMoving = moving;
  if (active) kick(); else { fresh = true; if (wantLife && !lifeTimer) lifeTimer = setTimeout(() => { lifeTimer = 0; kick(); }, 33); }   // ambient life: ~30 fps
  wantLife = false;
}
let mapRectX = 0, mapRectY = 0, introT0 = 0, restoredView = false;

function clampView() {
  sMax = wheel ? wheel.cap : flight ? S_TOWN : sMaxAt(view.cx, view.cy);
  view.s = Math.min(sMax, Math.max(sMin, view.s));
  const mx = 200;
  view.cx = Math.min(land.x1 + mx, Math.max(land.x0 - mx, view.cx));
  view.cy = Math.min(land.y1 + mx, Math.max(land.y0 - mx, view.cy));
}

// ---------- labels ----------
const lodOf = (s) => (s < tA ? 0 : s < tC ? 1 : 2);
let lab0 = null;
function placeLabels() {
  // while the map moves, the labels layer follows it with one transform (like the map's own snapshot); the full
  // per-label placing and decluttering happens when it rests, or when the zoom has drifted too far
  const mv = !!(flight || wheel || vel || drag?.moved || pinch);
  if (mv && lab0 && !sizesStale) {
    const k = view.s / lab0.s;
    if (k > 0.62 && k < 1.7) {
      if (!labelsEl.style.willChange) labelsEl.style.willChange = platesEl.style.willChange = 'transform';   // composited while it moves (no repaint per frame)
      const [ox, oy] = O(), tx = ox - k * lab0.ox + (lab0.cx - view.cx) * view.s, ty = oy - k * lab0.oy + (lab0.cy - view.cy) * view.s;
      const tr = `translate(${tx.toFixed(1)}px, ${ty.toFixed(1)}px) scale(${k.toFixed(4)})`; labelsEl.style.transform = tr; platesEl.style.transform = tr;
      return;
    }
  }
  if (labelsEl.style.transform) { labelsEl.style.transform = ''; platesEl.style.transform = ''; }
  if (!mv && labelsEl.style.willChange) labelsEl.style.willChange = platesEl.style.willChange = '';   // at rest: crisp text again
  { const [ox, oy] = O(); lab0 = { cx: view.cx, cy: view.cy, s: view.s, ox, oy }; }
  const lod = lodOf(view.s);
  if (lod !== lastLod) {
    prevLabelsClass = labelsEl.className;
    for (const el of [labelsEl, platesEl]) { el.classList.remove('lod0', 'lod1', 'lod2'); el.classList.add('lod' + lod); }
    lastLod = lod; sizesStale = true;
  }
  updateChrome();
  for (const m of markers.values()) {
    const [x, y] = toScreen(m.p.x, m.p.y);
    m.sx = x; m.sy = y;
    const off = x < -300 || x > mapW + 300 || y < -100 || y > mapH + 100;
    const tr = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    if (tr !== m.tr) { m.el.style.transform = tr; m.tr = tr; }
    if (off !== m.off) { m.el.style.visibility = off ? 'hidden' : ''; m.off = off; }
  }
  // fixed things labels must keep clear of: group plates, district names, the legend, controls, the group card, the hint
  const obstacles = uiObstacles().slice(), knockExtra = [];
  for (const g of data.groups) {
    const r = regions[g.id], off = view.s > tA * 0.92 || !!state.project; let [x, y] = toScreen(r.label.x, r.label.y);
    r.plate.classList.toggle('off', off);
    if (!off) {
      if (!r.pw) { const o = r.plate.getBoundingClientRect(); r.pw = 1; r.rects = [...r.plate.querySelectorAll('.nm, .ct')].map((c) => { const q = c.getBoundingClientRect();
        return [q.left - o.left - o.width / 2 - 4, q.top - o.top - o.height / 2 - 2, q.right - o.left - o.width / 2 + 4, q.bottom - o.top - o.height / 2 + 2]; }); }
      // a long group name (English) stays inside the frame, clear of the zoom buttons
      const l0 = Math.min(...r.rects.map((q) => q[0])), r0 = Math.max(...r.rects.map((q) => q[2])), t0 = Math.min(...r.rects.map((q) => q[1])), b0 = Math.max(...r.rects.map((q) => q[3]));
      // kept inside the frame only when its anchor is (a plate of an island off screen stays off screen)
      if (x > area.x && x < area.x + area.w && y > area.y && y < area.y + area.h) {
        x = Math.max(area.x + 18 - l0, Math.min(x, area.x + area.w - 84 - r0));
        y = Math.max(area.y + 18 - t0, Math.min(y, area.y + area.h - 18 - b0)); }
      // the group's name and count keep clear of the overlays (legend, zoom buttons, hint, group card, other plates):
      // the smallest move that clears them all, staying inside the frame
      const hits = (px, py) => obstacles.some((o) => px + l0 < o[2] && px + r0 > o[0] && py + t0 < o[3] && py + b0 > o[1]);
      if (x > area.x && x < area.x + area.w && hits(x, y)) {
        let best = null;
        for (const o of obstacles) for (const [nx, ny] of [[x, o[1] - b0 - 4], [x, o[3] - t0 + 4], [o[0] - r0 - 4, y], [o[2] - l0 + 4, y]]) {
          if (nx + l0 < area.x + 10 || nx + r0 > area.x + area.w - 10 || ny + t0 < area.y + 10 || ny + b0 > area.y + area.h - 10 || hits(nx, ny)) continue;
          const d = Math.hypot(nx - x, ny - y); if (!best || d < best[2]) best = [nx, ny, d]; }
        if (best) [x, y] = best;
      }
    }
    r.plate.style.transform = `translate(${x}px, ${y}px)`;
    if (!off) {
      for (const q of r.rects) { const b = [x + q[0], y + q[1], x + q[2], y + q[3]]; knockExtra.push(b); obstacles.push(b); }
    }
    for (const d of r.districts) {
      const [dx, dy] = toScreen(d.x, d.y), hide = !!state.project;
      d.el.style.transform = `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px)`;
      if (hide) d.el.classList.add('off');
      if (!hide) { if (!d.w) { d.w = d.el.offsetWidth; d.h = d.el.offsetHeight; }
        d.box = [dx - d.w / 2, dy - d.h / 2, dx + d.w / 2, dy + d.h / 2]; }
    }
  }
  // a town's walls are its own: other labels keep out (approximated by four boxes round the circle)
  if (view.s >= Z.streets) for (const [id, T0] of towns) { const [x, y] = toScreen(T0.C[0], T0.C[1]), r = (T0.R || RT) * 1.04 * view.s;
    for (const [a, b] of [[0.92, 0.38], [0.38, 0.92], [0.7, 0.7]]) { const o = [x - r * a, y - r * b, x + r * a, y + r * b]; o.own = id; obstacles.push(o); } }
  // district names are soft: a strong project (S, A) wins over them and the name steps aside; weaker labels give way
  const dists = state.project || lodOf(view.s) === 0 ? [] : data.groups.flatMap((g) => regions[g.id].districts);   // no district names on the whole map
  const nowD = performance.now();
  if (!mv || nowD - lastDeclutter > 100 || sizesStale) { lastDeclutter = nowD; declutter(obstacles, dists); }
  for (const d of dists) { d.el.classList.toggle('off', !!d.clash); if (!d.clash) knockExtra.push(d.box); }
  knockMain.push(...knockExtra);
}
// screen rectangles (map coordinates) of the fixed chrome; refreshed when the layout or the group card changes
let uiCache = null, uiQueued = false, uiLast = [];
function uiObstacles() {
  if (uiCache) return uiCache;
  if (measuredOnce) { if (!uiQueued) { uiQueued = true; requestAnimationFrame(() => { uiQueued = false; uiCache = null; uiLast = computeUi(); uiCache = uiLast; dirty = true; kick(); }); } return uiLast; }
  return (uiCache = uiLast = computeUi());
}
// the overlays change size by themselves (the legend opens on hover, the hint hides after first use, the group card
// changes): their rects are read again whenever one of them resizes
if (window.ResizeObserver) { const ro = new ResizeObserver(() => { uiCache = null; dirty = true; kick(); }); for (const el of [$('#legend'), $('#controls'), cart, hint]) if (el) ro.observe(el); }
function computeUi() {
  uiCache = [];
  for (const el of [$('#legend'), $('#controls'), cart, hint]) {
    if (!el || el.hidden || !el.offsetWidth || el.style.opacity === '0') continue;
    const r = el.getBoundingClientRect(); uiCache.push([r.left - mapRectX - 6, r.top - mapRectY - 6, r.right - mapRectX + 6, r.bottom - mapRectY + 6]);
  }
  return uiCache;
}
let sizesStale = true;
// each visible text line of a label, relative to its marker: these are the knockouts in the linework
function lineRects(m) {
  const o = m.el.getBoundingClientRect(), out = [];
  for (const c of m.el.querySelector('.lb').children) {
    if (!c.offsetWidth) continue;
    const r = c.getBoundingClientRect(); out.push([r.left - o.left - 4, r.top - o.top - 2, r.right - o.left + 4, r.bottom - o.top + 2]);
  }
  return out;
}
// label sizes depend on the zoom band's classes (lod), the reading mode and the filter: cached per such state, so a
// wheel across a band boundary reuses what was measured before instead of forcing three layouts
const sizeCache = new Map();
const sizeKey = () => labelsEl.className + '|' + root.classList.contains('reading') + '|' + (filterSet ? [...filterSet].join(',') : '');
function measureSizes() {
  const key = sizeKey(), hit = sizeCache.get(key);
  if (hit) {
    for (const m of markers.values()) { const c = hit.get(m.p.id); if (!c) { sizeCache.delete(key); return measureSizes(); } Object.assign(m, c); m.hid = false; m.comp = false; m.cur = String(m.p.side);
      m.el.classList.remove('hide-lb', 'below', 'above', 'compact'); m.el.classList.toggle('left', m.p.side < 0); }
    for (const g of data.groups) { const r = regions[g.id]; r.pw = 0; for (const d of r.districts) d.w = 0; }
    uiCache = null; sizesStale = false; return;
  }
  measureSizesNow();
  const c = new Map(); for (const m of markers.values()) c.set(m.p.id, { size: m.size, rects: m.rects, csize: m.csize, nsize: m.nsize, nrects: m.nrects, osize: m.osize, orects: m.orects });
  sizeCache.set(key, c);
}
let prevLabelsClass = null;
function measureSizesNow() {
  // sizes are read with the fades off (a fading-out line still takes room); then the change is replayed with them on
  const cls = labelsEl.className; labelsEl.classList.add('measuring');
  // batched: write all classes, then read all (three layouts in total instead of three per label)
  const ms = [...markers.values()], lb = (m) => m.lbEl || (m.lbEl = m.el.querySelector('.lb'));
  for (const m of ms) { m.el.classList.remove('hide-lb', 'near', 'below', 'above', 'compact', 'other'); m.hid = false; m.el.classList.toggle('left', m.p.side < 0); m.cur = String(m.p.side); }
  for (const m of ms) { const a = lb(m); m.size = [a.offsetWidth, a.offsetHeight]; m.rects = lineRects(m); }
  for (const m of ms) m.el.classList.add('compact');
  for (const m of ms) { const a = lb(m); m.csize = [a.offsetWidth, a.offsetHeight]; }
  for (const m of ms) { m.el.classList.remove('compact'); m.comp = false; m.el.classList.add('near'); }
  for (const m of ms) { const a = lb(m); m.nsize = [a.offsetWidth, a.offsetHeight]; m.nrects = lineRects(m); }
  for (const m of ms) { m.el.classList.remove('near'); m.el.classList.add('other'); }
  for (const m of ms) { const a = lb(m); m.osize = [a.offsetWidth, a.offsetHeight]; m.orects = lineRects(m); }
  for (const m of ms) { m.el.classList.toggle('other', !!m.other); m.el.classList.toggle('near', m.near); }
  for (const g of data.groups) { const r = regions[g.id]; r.pw = 0; for (const d of r.districts) d.w = 0; }
  if (prevLabelsClass && prevLabelsClass !== cls) { labelsEl.className = prevLabelsClass + ' measuring'; void labelsEl.offsetWidth; labelsEl.className = prevLabelsClass; void labelsEl.offsetWidth; labelsEl.className = cls; }
  else labelsEl.classList.remove('measuring');
  prevLabelsClass = null;
  uiCache = null; sizesStale = false;
}
// screen-space label collision: higher priority labels win; a hidden label still has its marker
let knockMain = [];
let lastDeclutter = 0;
let measureQueued = false, measuredOnce = false;
function declutter(obstacles = [], dists = []) {
  if (sizesStale) {
    if (!measuredOnce) { measureSizes(); measuredOnce = true; }
    else if (!measureQueued) { measureQueued = true; requestAnimationFrame(() => { measureQueued = false; if (sizesStale) { measureSizes(); dirty = true; kick(); } }); }
  }
  const order = [...markers.values()].sort((a, b) => prio(b) - prio(a));
  const boxes = obstacles.slice(), knock = [];
  // every marker's symbol is an obstacle for the other labels (a name never runs over another project's mark)
  for (const m of order) if (!m.townHide && m.sx !== undefined) { const b = [m.sx - 8, m.sy - 8, m.sx + 8, m.sy + 8]; b.own = m.p.id; boxes.push(b); }
  const ov = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];
  for (const d of dists) d.clash = false;
  let distsIn = false;   // district names join the obstacles once the strong labels are placed
  const fx0 = area.x + 15, fy0 = area.y + 15, fx1 = area.x + area.w - 15, fy1 = area.y + area.h - 15;   // inside the neatline
  knockMain = knock;
  let me = null;
  const clash = (box) => box[0] < fx0 || box[2] > fx1 || box[1] < fy0 || box[3] > fy1 || boxes.some((b) => b.own !== me && box[0] < b[2] && box[2] > b[0] && box[1] < b[3] && box[3] > b[1]);
  for (const m of order) {
    const el = m.el, [w, h] = m.other && m.osize ? m.osize : m.near ? m.nsize : m.size;
    if (state.project === m.p.id) boxes.push([m.sx - 30, m.sy - 30, m.sx + 30, m.sy + 30]);   // the arrival point stays clear
    const strong = m.p.tier === 'S' || m.near || hoverId === m.p.id || state.project === m.p.id;
    if (!strong && !distsIn) { distsIn = true; for (const d of dists) if (d.box && !d.clash) boxes.push([d.box[0] + 8, d.box[1] + 2, d.box[2] - 8, d.box[3] - 2]); }
    if (!w || el.classList.contains('dim') || m.townHide) continue;
    const off = m.lo || (m.p.tier === 'S' ? 18 : 15), top = m.sy - 11;
    // candidate positions: preferred side, other side, below, above; then the same with the title only
    const ps = m.p.side, spots = (w, h) => [
      [ps, '', ps > 0 ? [m.sx + off - 2, top, m.sx + off + w + 2, top + h] : [m.sx - off - w - 2, top, m.sx - off + 2, top + h]],
      [-ps, '', ps < 0 ? [m.sx + off - 2, top, m.sx + off + w + 2, top + h] : [m.sx - off - w - 2, top, m.sx - off + 2, top + h]],
      [ps, 'below', ps > 0 ? [m.sx - 12, m.sy + 14, m.sx - 12 + w + 4, m.sy + 14 + h] : [m.sx + 12 - w - 4, m.sy + 14, m.sx + 12, m.sy + 14 + h]],
      [ps, 'above', ps > 0 ? [m.sx - 12, m.sy - 12 - h, m.sx - 12 + w + 4, m.sy - 12] : [m.sx + 12 - w - 4, m.sy - 12 - h, m.sx + 12, m.sy - 12]],
    ];
    const full = m.lo ? spots(w, h).slice(0, 2) : spots(w, h), comp = m.lo ? [] : m.csize[1] < h - 4 ? spots(m.csize[0], m.csize[1]).map((c) => [...c, 1]) : [];
    me = m.p.id;
    let pick = full.find((c) => !clash(c[2])) || comp.find((c) => !clash(c[2])), hit = !pick; if (!pick) pick = full[0];
    const [side, vert, box, isComp] = pick, key = side + vert;
    if (m.comp !== !!isComp) { el.classList.toggle('compact', !!isComp); m.comp = !!isComp; }
    if (m.hid !== hit) { el.classList.toggle('hide-lb', hit); m.hid = hit; }
    if (m.cur !== key) { el.classList.toggle('left', side < 0); el.classList.toggle('below', vert === 'below'); el.classList.toggle('above', vert === 'above'); m.cur = key; }
    if (!hit && !distsIn) for (const d of dists) if (d.box && ov(box, d.box)) d.clash = true;
    if (!hit) { boxes.push(box);
      if (side === ps && !vert && !isComp && !m.lo) for (const q of (m.other && m.orects ? m.orects : m.near ? m.nrects : m.rects)) knock.push([m.sx + q[0], m.sy + q[1], m.sx + q[2], m.sy + q[3]]);
      else knock.push(box); }
  }
}
function prio(m) {
  const p = m.p; let v = 100 - p.rank;
  if (p.tier === 'S') v += 200; else if (p.tier === 'A') v += 120;
  if (state.region && view.s >= tA) v += p.group === state.region ? 300 : -300;
  if (filterSet && filterSet.has(p.id)) v += 400;
  if (state.project === p.id) v += 2000;
  if (hoverId === p.id) v += 1000;
  if (m.near) v += 600;
  return v;
}

// ---------- chrome: breadcrumbs, cartouche, hint ----------
function regionAtView() {
  if (state.project) return markers.get(state.project).p.group;
  if (view.s < tA) return null;
  let best = null, bd = Infinity;
  for (const g of data.groups) { const r = regions[g.id], d = Math.hypot((view.cx - r.x) / r.rx, (view.cy - r.y) / r.ry); if (d < bd) { bd = d; best = g.id; } }
  return best;
}
let lastChrome = '';
function updateChrome() {
  const town = townNow, g = town ? data.byId.get(town).group : regionAtView(), p = state.project ? markers.get(state.project).p : town ? data.byId.get(town) : null;
  const key = `${g}|${p && p.id}|${filterSet ? filterSet.size : -1}|${view.s < tA}|${town}`;
  if (key === lastChrome) return; lastChrome = key;
  uiCache = null; mapEl.classList.toggle('ov', view.s < tA && !state.project);
  state.region = g;
  for (const m of markers.values()) { const o = !!g && !state.project && view.s >= tA && m.p.group !== g; if (m.other !== o) { m.other = o; m.el.classList.toggle('other', o); } }
  // («other» label sizes are measured up front, so crossing into another group does not force a new measuring pass)
  const items = [`<li>${g || p ? `<a href="#" data-go="">${T.listTitle}</a>` : `<span aria-current="page">${T.listTitle}</span>`}</li>`];
  if (g) items.push(`<li>${p ? `<a href="#${g}">${esc(gById.get(g).title)}</a>` : `<span aria-current="page">${esc(gById.get(g).title)}</span>`}</li>`);
  if (p && town) items.push(`<li><a href="#${p.id}">${esc(p.title)}</a></li><li><span aria-current="page">${T.townCrumb}</span></li>`);
  else if (p) items.push(`<li><span aria-current="page">${esc(p.title)}</span></li>`);
  mapEl.classList.toggle('in-town', !!town);
  hint.textContent = town ? (fine ? T.townHint : T.townTouch) : fine ? T.hint : T.hintTouch;
  crumbs.innerHTML = items.join('');
  if (p || town) cart.hidden = true;
  else if (g) {
    const G = gById.get(g), n = filterSet ? G.projects.filter((q) => filterSet.has(q.id)).length : G.projects.length;
    cart.hidden = false;
    cart.innerHTML = `<span class="k">${T.inGroup.toUpperCase()} · ${filterSet ? T.ofProjects(n, G.projects.length).toUpperCase() : T.projects(n).toUpperCase()}</span><h2>${esc(G.title)}</h2><p>${esc(G.line)}</p>`;
  } else {
    cart.hidden = true;
    cart.innerHTML = `<span class="k">${T.overviewK} · ${T.projects(data.projects.length).toUpperCase()} · 2023–2026</span><h2>${T.overviewH}</h2><p>${T.overviewP}</p>`;
  }
  hint.style.opacity = p && !town ? 0 : 1;
}

// ---------- filter + hover sync ----------
let route = null;
function applyFilter() {
  for (const m of markers.values()) { const d = !!filterSet && !filterSet.has(m.p.id); m.el.classList.toggle('dim', d); }
  labelsEl.classList.toggle('filtering', !!filterSet);
  for (const g of data.groups) {
    const n = filterSet ? g.projects.filter((p) => filterSet.has(p.id)).length : g.projects.length;
    regions[g.id].plate.querySelector('[data-n]').textContent = filterSet ? T.ofProjects(n, g.projects.length) : T.projects(n);
  }
  route = null;
  if (filterSet && filterSet.size > 1 && filterSet.size < data.projects.length) {
    // nearest-neighbour traverse from the strongest match
    const pts = data.projects.filter((p) => filterSet.has(p.id)); const out = [pts.shift()];
    while (pts.length) { const l = out[out.length - 1]; let bi = 0, bd = Infinity; pts.forEach((p, i) => { const d = Math.hypot(p.x - l.x, p.y - l.y); if (d < bd) { bd = d; bi = i; } }); out.push(pts.splice(bi, 1)[0]); }
    route = out.map((p) => [p.x, p.y]);
  }
  sizesStale = true; lastChrome = ''; dirty = true; updateChrome(); kick();
}
function setHot(id, fromList) {
  if (hoverId === id) return;
  if (hoverId) { const m = markers.get(hoverId); m.el.classList.remove('pulse', 'hot'); }
  hoverId = id;
  if (id) { const m = markers.get(id); m.el.classList.add('hot'); if (fromList) m.el.classList.add('pulse'); }
  if (!fromList) list.hot(id);
  dirty = true; kick();
}

const rail = $('#rail'); $('#rail-t').textContent = `${T.listTitle} · ${data.projects.length}`; rail.setAttribute('aria-label', T.listOpen);
rail.addEventListener('click', () => { $('#list').classList.add('peek'); $('#q').focus({ preventScroll: true }); });
document.addEventListener('pointerdown', (e) => { const L = $('#list'); if (L.classList.contains('peek') && !L.contains(e.target)) L.classList.remove('peek'); });

// ---------- routing ----------
function go(hash) {
  if (hash) { if (location.hash === '#' + hash) route_(hash); else location.hash = hash; }
  else { history.pushState(null, '', location.pathname + location.search); route_(''); }
}
window.addEventListener('hashchange', () => route_(location.hash.slice(1)));
let first = true;
function route_(h, instant = false) {
  h = decodeURIComponent(h || '');
  if (h) ensureTowns();
  if (rworker && h && data.byId.has(h.split('/')[0]) && !towns.has(h.split('/')[0]) && (h.includes('/') || TOWNS[h])) pendingRoute = h;   // settles once its plan arrives from the painter
  const [hid, sub] = h.split('/');
  if (sub === T.townSlug && towns.has(hid)) openTown(hid, instant);
  else if (markers.has(h)) openProject(h, instant);
  else {
    if (state.project) closePanel();
    if (gById.has(h)) zoomRegion(h, instant);
    else flyTo(fitLand(), instant);
  }
  lastChrome = ''; updateChrome();
}
function zoomRegion(id, instant) {
  const b = regions[id].box, f = fitBox({ x0: b.x0 - 30, y0: b.y0 - 30, x1: b.x1 + 30, y1: b.y1 + 30 }, 24, phoneMQ.matches ? 0 : 96);
  f.s = Math.min(Math.max(f.s, tB * 1.02), tC * 0.97);   // a group opens at the group level of detail
  flyTo(f, instant);
}
let lastFocus = null;
function openProject(id, instant, opt = {}) {
  const m = markers.get(id), p = m.p;
  if (state.project && state.project !== id) markers.get(state.project).el.classList.remove('sel');
  const wasOpen = !!state.project;
  state.project = id; m.el.classList.add('sel');
  const order = list.visibleOrder().length ? list.visibleOrder() : data.projects.map((q) => q.id);
  const i = order.indexOf(id), nav = { prev: data.byId.get(order[i - 1]), next: data.byId.get(order[i + 1]) };
  panelScroll.innerHTML = renderProject(p, nav);
  const show = wirePanel(panelScroll.firstElementChild, panelScroll, reduced);
  panelScroll.scrollTop = 0;
  if (!wasOpen) { lastFocus = document.activeElement; panel.classList.remove('closed'); panel.inert = false; $('#legend').hidden = true; }
  root.classList.add('reading'); $('#list').classList.remove('peek'); sizesStale = true;
  if (phoneMQ.matches) document.body.style.overflow = 'hidden';
  measure();
  // every project opens on its settlement (town, village or hamlet) at close zoom beside the panel, in the same world
  // as zooming in by wheel; on a phone the panel covers the map and «Показати на мапі» goes there
  if (opt.noFly || !R) { /* the settlement stays in view */ }
  else if (!phoneMQ.matches) flyTo(townView(id), instant);
  list.setCurrent(id);
  panelScroll.querySelector('h2.title')?.focus({ preventScroll: true });
  document.title = `${p.title} — ${T.listTitle} — ${T.name}`;
  dirty = true; kick();
  return show;
}
// closing the panel keeps the view where it is (the settlement stays on screen); the address follows what is shown
function closeKeepView(id) { closePanel(); history.replaceState(null, '', townNow ? `#${townNow}/${T.townSlug}` : '#' + data.byId.get(id).group); lastChrome = ''; updateChrome(); }
function closePanel() {
  if (!state.project) return;
  markers.get(state.project).el.classList.remove('sel');
  const id = state.project; state.project = null;
  panel.classList.add('closed'); panel.inert = true; $('#legend').hidden = false; document.body.style.overflow = '';
  root.classList.remove('reading'); sizesStale = true;
  measure(); list.setCurrent(null);
  document.title = `${T.listTitle} — ${T.name}`;
  const back = markers.get(id).el; if (lastFocus && document.contains(lastFocus) && !phoneMQ.matches) (lastFocus.closest?.('#list') ? lastFocus : back).focus({ preventScroll: true });
  dirty = true; kick();
}
panel.addEventListener('click', (e) => {
  const id = panelScroll.firstElementChild?.dataset.id;
  if (e.target.closest('[data-act="town"]')) { go(id + '/' + T.townSlug); return; }
  if (e.target.closest('[data-act="close"]')) { closeKeepView(id); }
});
crumbs.addEventListener('click', (e) => { const a = e.target.closest('[data-go]'); if (a) { e.preventDefault(); go(''); } });

// ---------- input on the map ----------
const pointers = new Map(); let drag = null, pinch = null;
mapEl.addEventListener('pointerdown', (e) => {
  if (e.target.closest('.controls, .legend, .cartouche, .map-toggle, .tcard')) return;
  if (phoneMQ.matches && !mapEl.classList.contains('expanded') && e.pointerType !== 'mouse') return;   // the folded phone header only takes taps
  pointers.set(e.pointerId, [e.clientX, e.clientY]);
  flight = null; wheel = null; vel = null;
  if (pointers.size === 2) {
    const [a, b] = [...pointers.values()]; pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]), s: view.s, w: toWorld((a[0] + b[0]) / 2 - mapRectX, (a[1] + b[1]) / 2 - mapRectY) };
    drag = null; return;
  }
  drag = { x: e.clientX, y: e.clientY, lx: e.clientX, ly: e.clientY, t: performance.now(), moved: false, onLink: !!e.target.closest('.mk, .plate, .tcard'), vx: 0, vy: 0 };
});
addEventListener('pointermove', (e) => {
  if (pointers.has(e.pointerId)) pointers.set(e.pointerId, [e.clientX, e.clientY]);
  if (pinch && pointers.size === 2) {
    const [a, b] = [...pointers.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
    const mx = (a[0] + b[0]) / 2 - mapRectX, my = (a[1] + b[1]) / 2 - mapRectY, [ox, oy] = O();
    view.s = Math.min(sMaxAt(pinch.w[0], pinch.w[1]), Math.max(sMin, pinch.s * d / pinch.d)); view.cx = pinch.w[0] - (mx - ox) / view.s; view.cy = pinch.w[1] - (my - oy) / view.s;
    dirty = true; kick(); return;
  }
  if (drag) {
    const dx = e.clientX - drag.lx, dy = e.clientY - drag.ly;
    if (!drag.moved && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) > 5) { drag.moved = true; root.classList.add('panning'); getSelection()?.removeAllRanges(); mapEl.setPointerCapture?.(e.pointerId); loupe.classList.add('drag'); }
    if (drag.moved) {
      if (g3On()) { const t = world.tiltAt(view.s), b = t * world.BEAR, dy2 = dy / Math.cos(t * world.PITCH);
        view.cx -= (Math.cos(b) * dx + Math.sin(b) * dy2) / view.s; view.cy -= (-Math.sin(b) * dx + Math.cos(b) * dy2) / view.s; }
      else { view.cx -= dx / view.s; view.cy -= dy / view.s; }
      drag.vx = dx; drag.vy = dy; dirty = true; kick();
    }
    drag.lx = e.clientX; drag.ly = e.clientY;
  }
});
const endPointer = (e) => {
  pointers.delete(e.pointerId);
  if (pinch) { if (pointers.size < 2) pinch = null; drag = null; return; }
  if (!drag) return;
  const d = drag; drag = null; loupe.classList.remove('drag'); root.classList.remove('panning');
  if (d.moved) { if (!reduced) { vel = { x: d.vx, y: d.vy }; kick(); } suppressClick = true; setTimeout(() => (suppressClick = false), 0); return; }
  if (e.type === 'pointercancel' || d.onLink) return;
  // in a town: a landmark opens its section; a click on the town before its names show opens the project
  const th = townHitAt(e.clientX - mapRectX, e.clientY - mapRectY);
  if (th) { if (th.type === 'lm') openFromTown(townNow, th.id); return; }
  // a plain click on the land: zoom in there (into the group at the overview)
  const [wx, wy] = toWorld(e.clientX - mapRectX, e.clientY - mapRectY);
  if (view.s < tA) { const g = data.groups[hAt(wx, wy) > 0 ? ownerAt(wx, wy) : nearestRegion(wx, wy)].id; go(g); }
  else if (view.s < sMax * 0.98) zoomAt(e.clientX - mapRectX, e.clientY - mapRectY, 1.8);
};
addEventListener('pointerup', endPointer); addEventListener('pointercancel', endPointer);
let suppressClick = false;
mapEl.addEventListener('click', (e) => { if (suppressClick && e.target.closest('.mk, .plate')) { e.preventDefault(); e.stopPropagation(); } }, true);
function nearestRegion(x, y) { let bi = 0, bd = Infinity; REGIONS.forEach((r, i) => { const d = Math.hypot(x - r.x, y - r.y); if (d < bd) { bd = d; bi = i; } }); return bi; }
function zoomAt(mx, my, f) {
  if (TOWN_MODE !== '3d' && townNow && view.s >= Z.tilt0 - 0.2) { const [ox, oy] = O(); mx = ox; my = oy; }   // 2.5D: under the rise, zoom about the centre
  let [wx, wy] = toWorld(mx, my); flight = null; vel = null;
  if (closeOn && world) { const g = world.groundAt(view, view.s, mx - area.x, my - area.y, area, world.tiltK ?? 1); if (g) [wx, wy] = g; }   // 3D: the ground point under the hand
  const base = wheel ? wheel.s : view.s;
  const cap = Math.max(sMaxAt(wx, wy), sMaxAt(view.cx, view.cy));
  wheel = { wx, wy, mx, my, cap, s: Math.min(cap, Math.max(sMin, base * f)) };
  if (reduced) { view.s = wheel.s; const [ox, oy] = O(); view.cx = wx - (mx - ox) / view.s; view.cy = wy - (my - oy) / view.s; wheel = null; dirty = true; }
  kick();
}
mapEl.addEventListener('wheel', (e) => {
  if (phoneMQ.matches && !mapEl.classList.contains('expanded')) return;
  e.preventDefault();
  const dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
  zoomAt(e.clientX - mapRectX, e.clientY - mapRectY, Math.exp(-dy * 0.0016));
}, { passive: false });
platesEl.addEventListener('click', (e) => { const b = e.target.closest('.plate'); if (b && !suppressClick) go(b.dataset.g); });
$('#controls').addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  const [ox, oy] = O();
  if (b.dataset.z === 'in') zoomAt(ox, oy, 1.6);
  if (b.dataset.z === 'out') zoomAt(ox, oy, 1 / 1.6);
  if (b.dataset.z === 'fit') go(state.project ? '' : '');
});
toggle.addEventListener('click', () => {
  const on = mapEl.classList.toggle('expanded'); toggle.textContent = on ? T.collapseMap : T.expandMap;
  document.body.style.overflow = on ? 'hidden' : '';
  mapEl.style.touchAction = on ? 'none' : 'pan-y';
  onResize(); if (!state.project) route_(location.hash.slice(1), true);
  if (on && !location.hash.slice(1)) { const b = regions.work.box; flyTo(fitBox({ x0: b.x0 - 60, y0: b.y0 - 200, x1: b.x1, y1: b.y1 }, 12), true); }
});

// the loupe: follows the pointer over the map, opens onto markers, says what a click will do
mapEl.addEventListener('pointermove', (e) => {
  if (!fine || e.pointerType !== 'mouse') return;
  const overUI = e.target.closest('.controls, .legend, .cartouche, .map-toggle, .tcard');
  if (overUI) { loupeOff(); return; }
  lensT = { x: e.clientX, y: e.clientY }; loupe.classList.add('on');
  const mk = !drag?.moved && e.target.closest('.mk'), plate = !drag?.moved && e.target.closest('.plate');
  let th = !drag?.moved && !mk && townHitAt(e.clientX - mapRectX, e.clientY - mapRectY);
  // sticky hover: keep the building while the pointer stays within its shape + 10 px; a miss hides only after 150 ms
  if (!th && cardHit && cardHit.type === 'lm' && !drag?.moved) { const T0 = towns.get(townNow), h = T0?.hits.find((q) => q.id === cardHit.id);
    if (h && nearPoly(e.clientX - mapRectX, e.clientY - mapRectY, h.poly, 10)) th = h; }
  clearTimeout(hoverOff);
  if (th) setTownHot(th, e.clientX - mapRectX, e.clientY - mapRectY);
  else if (cardHit) hoverOff = setTimeout(() => setTownHot(null), 150);
  if (th) { magnet = null; loupe.className = 'loupe on open small'; loupeTag.textContent = ''; kick(); return; }
  if (mk) {
    const m = markers.get(mk.dataset.id); magnet = m.p.id;
    loupe.className = 'loupe on open'; loupeTag.textContent = `${T.open} →`;
    if (hoverId !== m.p.id) setHot(m.p.id, false);
  } else {
    magnet = null;
    if (hoverId) setHot(null, false);
    loupe.className = 'loupe on' + (drag?.moved ? ' drag' : '') + (plate ? ' zoom' : view.s < sMax * 0.98 ? ' zoom-hint' : '');
    loupeTag.textContent = plate ? `${T.zoomHere} +` : '';
    loupe.classList.toggle('zoom', !!plate || view.s < tA);
    if (!plate && view.s < tA) { const [wx, wy] = toWorld(e.clientX - mapRectX, e.clientY - mapRectY); loupeTag.textContent = `${T.zoomHere}: ${gById.get(data.groups[hAt(wx, wy) > 0 ? ownerAt(wx, wy) : nearestRegion(wx, wy)].id).title}`; }
  }
  kick();
});
function loupeOff() { lensT = null; lens = null; magnet = null; loupe.classList.remove('on'); if (hoverId && !list) setHot(null); dirty = true; kick(); }
mapEl.addEventListener('pointerleave', () => { if (!drag) loupeOff(); });
labelsEl.addEventListener('focusin', (e) => { const mk = e.target.closest('.mk'); if (mk) { setHot(mk.dataset.id, false); const m = markers.get(mk.dataset.id);
  if (m.sx < area.x + 20 || m.sx > area.x + area.w - 20 || m.sy < area.y + 20 || m.sy > area.y + area.h - 20) flyTo({ cx: m.p.x, cy: m.p.y, s: Math.max(view.s, tA) }); } });
labelsEl.addEventListener('focusout', () => setHot(null, false));

// ---------- the needle cursor (everywhere off the map) ----------
if (fine) {
  const nd = $('#needle'); let nx = 0, ny = 0, queued = false;
  const CLICK = 'a, button, .row, .chip, [role="button"], summary, label, video, .bld, .sign';
  addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse') return;
    const t = e.target, onMap = t.closest?.('#map') && !t.closest('.controls, .legend, .cartouche, .map-toggle, .tcard');
    const typing = t.closest?.('input, textarea');
    nd.classList.toggle('on', !onMap && !typing);
    nd.classList.toggle('hot', !!t.closest?.(CLICK));
    nx = e.clientX; ny = e.clientY;
    if (!queued) { queued = true; requestAnimationFrame(() => { nd.style.transform = `translate(${nx}px, ${ny}px)`; queued = false; }); }
  }, { passive: true });
  document.addEventListener('pointerleave', () => nd.classList.remove('on'));
}

// ---------- keyboard ----------
addEventListener('keydown', (e) => {
  const typing = e.target.closest?.('input, textarea');
  if (e.key === '/' && !typing) { e.preventDefault(); $('#q').focus(); return; }
  if (e.key === 'Escape') {
    if ($('#list').classList.contains('peek')) { $('#list').classList.remove('peek'); return; }
    if (state.project) { closeKeepView(state.project); return; }
    if (townNow) { go(data.byId.get(townNow).group); return; }
    if (mapEl.classList.contains('expanded')) { toggle.click(); return; }
    if (state.region || view.s >= tA) { go(''); return; }
  }
  if (typing || e.target.closest?.('#panel') || e.altKey || e.ctrlKey || e.metaKey) return;
  const [ox, oy] = O(), step = 120;
  if (e.key === '+' || e.key === '=') zoomAt(ox, oy, 1.5);
  else if (e.key === '-' || e.key === '_') zoomAt(ox, oy, 1 / 1.5);
  else if (e.key === '0') go('');
  else if (e.target.closest?.('#list')) return;
  else if (e.key === 'ArrowLeft') { vel = { x: -step / 10 * 1.5, y: 0 }; kick(); }
  else if (e.key === 'ArrowRight') { vel = { x: step / 10 * 1.5, y: 0 }; kick(); }
  else if (e.key === 'ArrowUp') { vel = { x: 0, y: -step / 10 * 1.5 }; kick(); }
  else if (e.key === 'ArrowDown') { vel = { x: 0, y: step / 10 * 1.5 }; kick(); }
  else return;
  e.preventDefault();
});

// ---------- size + visibility ----------
function onResize() {
  if (!R) return;
  const r = mapEl.getBoundingClientRect(); mapRectX = r.left; mapRectY = r.top;
  R.resize(r.width, r.height, Math.min(TIERS[tier].dpr, window.devicePixelRatio || 1)); measure(); sizesStale = true; dirty = true; kick();
}
addEventListener('resize', onResize);
addEventListener('scroll', () => { const r = mapEl.getBoundingClientRect(); mapRectX = r.left; mapRectY = r.top; }, { passive: true });
phoneMQ.addEventListener('change', () => { onResize(); route_(location.hash.slice(1), true); });
document.addEventListener('visibilitychange', () => { if (!document.hidden) { dirty = true; kick(); } });
if (phoneMQ.matches) mapEl.style.touchAction = 'pan-y';

if (R) {
  onResize();
  const f = fitLand(); Object.assign(view, f);
  await document.fonts?.ready;

  try { await Promise.all(['600 15px Cormorant', 'italic 500 16px Cormorant', '500 13px "Alegreya SC"', '400 12px Onest', '600 19px Cormorant'].map((f) => document.fonts.load(f))); } catch {}
  sizesStale = true;
  route_(location.hash.slice(1), true);
  try { const v = JSON.parse(sessionStorage.getItem('mapView') || 'null'); sessionStorage.removeItem('mapView');
    if (v && v.hash === location.hash && !location.hash.includes('/')) { flyTo({ cx: v.cx, cy: v.cy, s: v.s }, true); restoredView = true; } } catch {}
  if (!reduced && !SOFT && !location.hash.slice(1) && !restoredView) { introT0 = performance.now(); root.classList.add('intro'); }
  dirty = true; kick();
  setTimeout(townsInIdle, 300); preload3D();
} else {
  route_(location.hash.slice(1), true);
}
window.__markers = markers;
// stability checks (tools/stable/check.mjs): a fingerprint of every project's place, parcel, site and settlement plan
window.__stable = async () => {
  for (let k = 0; k < 400 && towns.size < data.projects.length; k++) await new Promise((r) => setTimeout(r, 100));
  const fnv = (str) => { let h = 2166136261; for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); };
  const cells = new Map(), own = parcels.own, land = [0, 0];
  const isl = REGIONS.map(() => [0, 0]);
  for (let i = 0; i < own.length; i++) { const o = own[i]; if (field[i] > 0.02) { land[0]++; const r = isl[ownerAt((i % GW) * CELL, ((i / GW) | 0) * CELL)]; r[0]++; if (o < 0) { land[1]++; r[1]++; } } if (o < 0) continue; const id = data.projects[o].id; let c = cells.get(id); if (!c) cells.set(id, (c = { n: 0, h: 2166136261 }));
    c.n++; c.h = Math.imul(c.h ^ ((i % GW) * 65536 + ((i / GW) | 0)), 16777619); }   // by grid coordinates (a wider sheet keeps them)
  const rnd = (k, v) => (typeof v === 'number' ? Math.round(v * 1000) / 1000 : k === 'hits' || k === 'table' ? undefined : v instanceof Map ? undefined : v);
  const out = {};
  for (const p of data.projects) { const st = sites.get(p.id), T = towns.get(p.id), c = cells.get(p.id);
    out[p.id] = { pos: [Math.round(p.x * 1000) / 1000, Math.round(p.y * 1000) / 1000, p.side], layer: p.layer ?? null, parcel: c ? c.n + ':' + (c.h >>> 0).toString(36) : null,
      site: st ? fnv(JSON.stringify([st.C, st.area, st.size, st.cells.length])) : null, town: T ? fnv(JSON.stringify(T, rnd)) : null }; }
  return { projects: out, reserve: +(land[1] / land[0]).toFixed(3), reserveByIsland: isl.map(([a, b]) => +(b / a).toFixed(3)), W, regions: REGIONS.map((r) => [r.id, r.terrain, Math.round(r.x), Math.round(r.y), r.rx, r.ry]), pins: perf.pins, newIds: perf.newIds || [] };
};
window.__hitsFor = () => { const T0 = towns.get(townNow); if (!T0) return null; const c = (id) => { const h = T0.hits.find((q) => q.id === id); return h ? [h.poly.reduce((a, q) => a + q[0], 0) / h.poly.length + mapRectX, h.poly.reduce((a, q) => a + q[1], 0) / h.poly.length + mapRectY] : null; }; return ['tests', 'workers', 'server'].map(c).filter(Boolean); };
window.__map = { view, go, list, state, zoomAt,
  panTo: (cx, cy, s) => { view.cx = cx; view.cy = cy; if (s) view.s = s; lastInput = performance.now(); dirty = true; kick(); }, world: () => world, towns: () => towns, townNow: () => townNow, mode: () => ({ mode: TOWN_MODE, close: closeOn, g3: g3On(), flat: TOWN_MODE === '3d' && !g3On(), s: view.s }),
  townAt: async (id, s) => { ensureTowns(); for (let k = 0; k < 300 && !towns.has(id); k++) await new Promise((r) => setTimeout(r, 50)); const T0 = towns.get(id); if (T0) flyTo({ cx: T0.C[0], cy: T0.C[1], s }, true); },
  hoverLm: (id) => { const T0 = towns.get(townNow || id), L = T0.lm.get(id), h = T0.hits.find((q) => q.id === id), [x, y] = h ? h.poly.reduce((a, q) => [a[0] + q[0] / h.poly.length, a[1] + q[1] / h.poly.length], [0, 0]) : toScreen(L.b.c[0], L.b.c[1]);
    mapEl.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, clientX: x + mapRectX, clientY: y + mapRectY, pointerType: 'mouse' })); } };

function esc(s) { return String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
