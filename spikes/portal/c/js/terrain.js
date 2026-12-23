// The land as the main thread sees it: constants, the lookups, and live arrays that loadTerrain() fills from the
// worker (terrain-worker.js → terrain-gen.js). Nothing heavy runs here, so the page can draw its frame at once.
import { W, H, CELL, GW, GH, REGIONS, NREG, DATA_Q } from './world.js';
export { W, H, CELL, GW, GH, REGIONS };
function mulberry32(a) { return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const rng = mulberry32(0x5eed1a);
export const STEP = 0.06;
export const field = new Float32Array(GW * GH), owner = new Uint8Array(GW * GH);
const bAll = new Float32Array(GW * GH * NREG);
export let maxH = 0, rose = null, fields = [], powerline = [], forest = [];
export const contours = [], borders = [], hachures = [], soundings = [], seaHatch = [], summits = [];
let relief = null;

export function hAt(x, y) {
  const fx = Math.min(GW - 1.001, Math.max(0, x / CELL)), fy = Math.min(GH - 1.001, Math.max(0, y / CELL));
  const i = fx | 0, j = fy | 0, tx = fx - i, ty = fy - j, k = j * GW + i;
  return (field[k] * (1 - tx) + field[k + 1] * tx) * (1 - ty) + (field[k + GW] * (1 - tx) + field[k + GW + 1] * tx) * ty;
}
export function ownerAt(x, y) { const i = Math.round(x / CELL), j = Math.round(y / CELL); return owner[Math.min(GH - 1, Math.max(0, j)) * GW + Math.min(GW - 1, Math.max(0, i))]; }
export function blobAt(x, y, r) { const i = Math.round(x / CELL), j = Math.round(y / CELL); return bAll[(Math.min(GH - 1, Math.max(0, j)) * GW + Math.min(GW - 1, Math.max(0, i))) * NREG + r]; }

// inside the worker: point the mirror at the generator's arrays (no copy of the line work)
export function adoptGen(G) { field.set(G.field); owner.set(G.owner); bAll.set(G.bAll); maxH = G.maxH; }
// inside the render worker: the line work too (it paints the sheet there)
export function adoptLines(G) { contours.push(...G.contours); borders.push(...G.borders); hachures.push(...G.hachures); soundings.push(...G.soundings); seaHatch.push(...G.seaHatch); summits.push(...G.summits);
  rose = G.rose; fields = G.fields; powerline = G.powerline; forest = G.forest; relief = G.reliefPixels(); }
// on the page, when the render worker computed the land: only the grids (the line work stays in the worker)
export function adoptGrids(m) { field.set(m.field); owner.set(m.owner); bAll.set(m.bAll); maxH = m.maxH; }
function adopt(m) {
  field.set(m.field); owner.set(m.owner); bAll.set(m.bAll); maxH = m.maxH; relief = m.relief;
  const buf = m.buf, un = (v) => (ArrayBuffer.isView(v) ? v : v && typeof v === 'object' ? ('__f' in v ? buf.subarray(v.__f, v.__f + v.n) : Array.isArray(v) ? v.map(un) : Object.fromEntries(Object.entries(v).map(([k, x]) => [k, un(x)]))) : v);
  const d = un(m.meta);
  contours.push(...d.contours); borders.push(...d.borders); hachures.push(...d.hachures); soundings.push(...d.soundings); seaHatch.push(...d.seaHatch); summits.push(...d.summits);
  rose = d.rose; fields = d.fields; powerline = d.powerline; forest = d.forest;
}
// compute the land in a worker; if workers are unavailable, in this thread (same result)
export async function loadTerrain() {
  try {
    const m = await new Promise((res, rej) => {
      const w = new Worker(new URL('./terrain-worker.js?lang=' + (globalThis.__LANG || 'uk') + DATA_Q, import.meta.url), { type: 'module' });
      w.onmessage = (e) => { res(e.data); w.terminate(); }; w.onerror = (e) => { rej(e); w.terminate(); };
    });
    adopt(m); return m.site || null;
  } catch {
    const G = await import('./terrain-gen.js');
    adopt({ field: G.field, owner: G.owner, bAll: G.bAll, maxH: G.maxH, relief: G.reliefPixels(), buf: new Float32Array(0),
      meta: { contours: G.contours, borders: G.borders, hachures: G.hachures, rose: G.rose, soundings: G.soundings, seaHatch: G.seaHatch, summits: G.summits, fields: G.fields, powerline: G.powerline, forest: G.forest } });
    return null;
  }
}
export function reliefCanvas() {
  const c = typeof document !== 'undefined' ? document.createElement('canvas') : new OffscreenCanvas(GW, GH); c.width = GW; c.height = GH;
  c.getContext('2d').putImageData(new ImageData(relief, GW, GH), 0, 0);
  return c;
}
