// Off the main thread: the land (terrain-gen.js), then the layout of the 39 projects on it, the parcels and the town
// sites. Everything goes back in one message; the line work travels in one transferable buffer.
import * as G from './terrain-gen.js';
import { adoptGen } from './terrain.js';
const pool = []; let size = 0;
const pack = (v) => {
  if (v instanceof Float32Array) { const o = size; pool.push(v); size += v.length; return { __f: o, n: v.length }; }
  if (Array.isArray(v)) return v.map(pack);
  if (v && typeof v === 'object') { const o = {}; for (const k in v) o[k] = pack(v[k]); return o; }
  return v;
};
const meta = pack({ contours: G.contours, borders: G.borders, hachures: G.hachures, rose: G.rose, soundings: G.soundings, seaHatch: G.seaHatch,
  summits: G.summits, fields: G.fields, powerline: G.powerline, forest: G.forest });
const buf = new Float32Array(size); { let o = 0; for (const a of pool) { buf.set(a, o); o += a.length; } }
const relief = G.reliefPixels();
// the layout on that land (same code and seed as on the main thread, so the result is identical)
let site = null;
try {
  adoptGen(G);
  const [{ loadData }, { gridRef }, { placeAll, loadPins }, { townFor }, { siteFor }] = await Promise.all([import('./data.js'), import('./layout.js'), import('./stable.js'), import('./towns/index.js'), import('./town.js')]);
  const data = await loadData('uk');   // the layout always on the Ukrainian texts (same geometry in both languages)
  const placed = placeAll(data, await loadPins()), regions = placed.regions, parcels = placed.parcels, pins = placed.pins();
  const sites = {};
  for (const p of data.projects) {   // every project's settlement site (siteFor: its size from the data, parcel-aware)
    const k = data.projects.indexOf(p), st = siteFor(p, townFor(p), parcels, k);
    if (st) { sites[p.id] = { C: st.C, cells: st.cells, area: st.area, hc: st.hc, size: st.size, loose: !!st.loose }; if (st.size === 'town') { p.x = st.C[0]; p.y = st.C[1]; p.grid = gridRef(p.x, p.y); } }
  }
  const pos = {}; for (const p of data.projects) pos[p.id] = { x: p.x, y: p.y, side: p.side, grid: p.grid, layer: placed.layerOf(p) };
  site = { regions, pos, sites, own: parcels.own, segs: parcels.segs, pins, newIds: placed.newIds };
} catch (e) { site = { error: String(e && e.message || e) }; }
const tr = [buf.buffer, G.field.buffer, G.owner.buffer, G.bAll.buffer, relief.buffer];
if (site && site.own) tr.push(site.own.buffer, site.segs.buffer);
postMessage({ meta, buf, field: G.field, owner: G.owner, bAll: G.bAll, maxH: G.maxH, relief, site }, tr);
