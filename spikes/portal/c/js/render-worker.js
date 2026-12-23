// The 2D map painter off the main thread (OffscreenCanvas). It computes the land itself (terrain-gen.js), lays out the
// projects and sends the page what it needs for interaction (the grids, the layout, the parcels, the town sites);
// then it paints every frame the page asks for: the sheet, the drafts and bands, the loupe, the towns, the packets.
// The page only sends the view state and shows the canvas.
self.window = self;   // town.js reads window.__cardBox for the hover card's space
const inbox = []; let handle = null;
self.onmessage = (e) => (handle ? handle(e.data) : inbox.push(e.data));

import * as G from './terrain-gen.js';
import { LANG } from './lang.js';
import { adoptGen, adoptLines } from './terrain.js';

const wb = { gen: Math.round(performance.now()) };   // worker boot marks (ms since the worker started)
adoptGen(G); adoptLines(G);
const [{ MapRenderer }, { loadData }, { gridRef }, { placeAll, loadPins }, { townFor }, { siteFor, makeTown }, { hAt }] = await Promise.all([
  import('./render.js'), import('./data.js'), import('./layout.js'), import('./stable.js'), import('./towns/index.js'), import('./town.js'), import('./terrain.js')]);
const pinsP = loadPins();

// the layout on this land (same code and seed as on the page → identical result)
let site = null, parcelsSegs = null, liveData = null, liveParcels = null, ukIndex = null; const liveSites = new Map();
try {
  const data = await loadData('uk');   // the layout always on the Ukrainian texts (same geometry in both languages)
  const pins = await pinsP; wb.data = Math.round(performance.now());
  const placed = placeAll(data, pins), regions = placed.regions, parcels = placed.parcels; wb.layout = Math.round(performance.now());
  wb.parcels = Math.round(performance.now()); const sites = {};
  for (const p of data.projects) {   // every project's settlement site (siteFor: its size from the data, parcel-aware)
    const k = data.projects.indexOf(p), st = siteFor(p, townFor(p), parcels, k);
    if (st) { liveSites.set(p.id, st); sites[p.id] = { C: st.C, cells: st.cells, area: st.area, hc: st.hc, size: st.size, loose: !!st.loose }; if (st.size === 'town') { p.x = st.C[0]; p.y = st.C[1]; p.grid = gridRef(p.x, p.y); } }
  }
  wb.sites = Math.round(performance.now()); const pos = {}; for (const p of data.projects) pos[p.id] = { x: p.x, y: p.y, side: p.side, grid: p.grid, layer: placed.layerOf(p) };
  parcelsSegs = parcels.segs; liveParcels = parcels; ukIndex = new Map(data.projects.map((p, i) => [p.id, i]));
  // the settlements speak the page's language: its texts, the Ukrainian layout's positions
  liveData = LANG === 'uk' ? data : await loadData(LANG);
  if (liveData !== data) for (const p of liveData.projects) { const q = data.byId.get(p.id); Object.assign(p, { x: q.x, y: q.y, side: q.side, grid: q.grid }); }
  site = { regions, pos, sites, own: parcels.own.slice(), segs: parcels.segs.slice(), pins: placed.pins(), pinned: !!pins, newIds: placed.newIds };
} catch (e) { site = { error: String((e && e.message) || e) }; }
wb.post = Math.round(performance.now()); postMessage({ type: 'terrain', wb, field: G.field, owner: G.owner, bAll: G.bAll, maxH: G.maxH, site });

// ---- every project's settlement is built here too (the page gets them as plain data), towns first ----
function plainData(v, seen = new Map()) {
  if (typeof v === 'function') return undefined;
  if (v === null || typeof v !== 'object' || ArrayBuffer.isView(v)) return v;
  if (seen.has(v)) return seen.get(v);
  if (v instanceof Map) { const m = new Map(); seen.set(v, m); for (const [k, x] of v) m.set(k, plainData(x, seen)); return m; }
  if (Array.isArray(v)) { const a = []; seen.set(v, a); for (const x of v) a.push(plainData(x, seen)); return a; }
  const o = {}; seen.set(v, o); for (const k in v) { const x = v[k]; if (typeof x !== 'function') o[k] = plainData(x, seen); } return o;
}
let townsStarted = false;
async function buildTowns() {
  if (townsStarted || !liveData) return; townsStarted = true;
  const order = liveData.projects.slice().sort((a, b) => (liveSites.get(b.id)?.size === 'town') - (liveSites.get(a.id)?.size === 'town'));
  for (const p of order) {
    await new Promise((r) => setTimeout(r, 0));
    try {
      const k = ukIndex.get(p.id), T = makeTown(p, townFor(p), (x, y) => hAt(x, y) > 0.02, liveSites.get(p.id), { inParcel: (x, y) => liveParcels.at(x, y) === k });
      towns.set(p.id, T); dirty = true; schedule();
      const { hits, ...rest } = T; postMessage({ type: 'town', id: p.id, T: plainData(rest) });
    } catch (e) { postMessage({ type: 'town', id: p.id, error: String((e && e.message) || e) }); }
  }
  postMessage({ type: 'towns-done' });
}

// ---- painting ----
let R = null, latest = null, scheduled = false, dirty = false, roads = null, firstSent = false, painted = 0, fontsReady = false;
setTimeout(() => { if (!fontsReady) { fontsReady = true; schedule(); } }, 1500);   // never wait longer than this for the fonts
const towns = new Map();
const raf = self.requestAnimationFrame ? (f) => self.requestAnimationFrame(f) : (f) => setTimeout(f, 0);
function schedule() { if (!scheduled) { scheduled = true; raf(run); } }
function run() {
  scheduled = false; if (!R || !latest || !fontsReady) return;
  if (dirty) { R.dirty = true; dirty = false; }
  const more = R.frame({ ...latest, towns, roads, parcels: parcelsSegs });
  if (R.painted !== painted) {   // a full painting happened: the towns' hit shapes changed with it
    painted = R.painted; const hits = {}; for (const [id, T] of towns) hits[id] = T.hits || [];
    postMessage({ type: 'hits', hits });
  }
  if (!firstSent) { firstSent = true; postMessage({ type: 'first' }); setTimeout(buildTowns, 50); }
  if (more) schedule();
}
// the ground texture for a 3D town, painted here in tiles and handed over as a bitmap
async function paintGround({ C, N, Lg, id }) {
  const T0 = towns.get(String(id).split(':')[0]), stub = T0 && T0.island ? islandStub(T0) : null;
  const big = new OffscreenCanvas(N, N), bx = big.getContext('2d'), TS = 256, n = N / TS, r = new MapRenderer(new OffscreenCanvas(TS, TS)); r.M = 0; r.resize(TS, TS, 1);
  const h = N / 2;
  for (let ty = 0; ty < n; ty++) for (let tx = 0; tx < n; tx++) {
    await new Promise((res) => setTimeout(res, 0));
    r.paint(r.bctx, { cx: C[0], cy: C[1], s: N / Lg, ox: h - tx * TS, oy: h - ty * TS, area: { x: -40 * N / 2048 - tx * TS, y: -40 * N / 2048 - ty * TS, w: N * 1.04, h: N * 1.04 }, lens: null, route: null, sel: null, knock: [], intro: 1, roads, towns: stub ? new Map([['ground', stub]]) : null }, null);
    bx.drawImage(r.base, tx * TS, ty * TS);
  }
  const bmp = big.transferToImageBitmap();
  postMessage({ type: 'ground', id, bmp }, [bmp]);
}
// round 14: one tile of the close-zoom world's ground (the engraved sheet with the islands' scenery, no town plans),
// N×N px for a square of `size` world units centred at (cx, cy); flipped for WebGL and handed over as a bitmap
let tileR = null; const stubs = new Map();
async function paintTile({ id, cx, cy, size, N }) {
  if (!tileR || tileR.w !== N) { tileR = new MapRenderer(new OffscreenCanvas(N, N)); tileR.M = 0; tileR.resize(N, N, 1); }
  for (const [tid, T] of towns) if (T.island && !stubs.has(tid)) stubs.set(tid, islandStub(T));
  const near = new Map(); for (const [tid, S] of stubs) if (Math.abs(S.C[0] - cx) < size / 2 + 400 && Math.abs(S.C[1] - cy) < size / 2 + 400) near.set(tid, S);
  const t0 = performance.now();
  tileR.paint(tileR.bctx, { cx, cy, s: N / size, ox: N / 2, oy: N / 2, area: { x: -200, y: -200, w: N + 400, h: N + 400 }, lens: null, route: null, sel: null, knock: [], intro: 1, roads, towns: near.size ? near : null, tile: true }, null);
  const bmp = await createImageBitmap(tileR.base, { imageOrientation: 'flipY' });
  postMessage({ type: 'tile', id, bmp, ms: performance.now() - t0 }, [bmp]);
}
// the 3D ground shows the island's scenery round a town (fields, hedges, scarps): a town with only that part
function islandStub(T) {
  const e = [];
  return { id: 'ground', C: T.C, R: T.R, Z: T.Z, size: T.size, island: T.island, outline: [], cells: e, landmarks: e, houses: e, streets: e, squares: e, wards: e, trees: e, rocks: e,
    fields: e, gates: e, road: e, yards: e, paths: e, walls: e, spokes: e, hits: [], lm: new Map(), zoneCells: null, fire: null, stone: null, shore: null, signature: null, plaza: null, edges: e, stack: e };
}
handle = (m) => {
  switch (m.type) {
    case 'init': R = new MapRenderer(m.canvas); break;
    case 'resize': if (R) { R.c.width = Math.round(m.w * m.dpr); R.c.height = Math.round(m.h * m.dpr); R.resize(m.w, m.h, m.dpr); } dirty = true; schedule(); break;
    case 'static': roads = m.roads; dirty = true; break;
    case 'towns': for (const T of m.towns) towns.set(T.id, T); dirty = true; schedule(); break;
    case 'card': self.__cardBox = m.box; break;
    case 'frame': latest = m.st; if (m.dirty) dirty = true; schedule(); break;
    case 'ground': paintGround(m); break;
    case 'tile': paintTile(m); break;
    case 'fonts': (async () => {   // the page's fonts, so canvas text looks the same as on the page
      try { const fs = m.faces.map((f) => new FontFace(f.family, f.src, { style: f.style, weight: f.weight, unicodeRange: f.unicodeRange }));
        for (const f of fs) self.fonts.add(f);
        await Promise.all(fs.map((f) => f.load().catch(() => {}))); } catch {}
      fontsReady = true; dirty = true; schedule(); })(); break;
  }
};
for (const m of inbox.splice(0)) handle(m);
