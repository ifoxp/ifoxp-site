// The sheet and its islands, from the data (round 15). Every group in index.uk.json is an island. The three first
// islands are pinned (their place, size and character exactly as drawn since round 1); any other group gets an
// island of its own east of them, sized by its number of projects, with the character named by its optional
// `terrain` field: lowland | highland | coast | archipelago. Nothing else in the code needs to change for a new group.
// ?data=<dir> (a sibling of data/, e.g. data-test) loads another data folder (used by the stability checks).
const q = new URLSearchParams(self.location.search);
export const DATA_DIR = /^data[\w-]*$/.test(q.get('data') || '') ? q.get('data') : 'data';
export const DATA_Q = (DATA_DIR !== 'data' ? '&data=' + DATA_DIR : '') + (q.get('pins') ? '&pins=' + encodeURIComponent(q.get('pins')) : '') + (q.get('reach') ? '&reach=' + (+q.get('reach')) : '') + (q.get('prot') ? '&prot=' + (+q.get('prot')) : '');   // passed on to workers
export const NO_PINS = q.get('pins') === '0';
export const dataURL = (name) => new URL(`../../${DATA_DIR}/${name}`, import.meta.url);

// the character of each kind of island (the terms of the height field, see terrain-gen.js heightAt)
export const KINDS = {
  lowland:     { noise: 0.08, islet: 0,    fjord: 0.45, base: 0.75, rg: 0.12, range: 0.18, ex: 2, tint: [9, 8, 3, 0.8] },
  highland:    { noise: 0.1,  islet: 0,    fjord: 0.65, base: 0.95, rg: 0.38, range: 1.35, ex: 3, tint: [-4, -2, 6, 1.5] },
  coast:       { noise: 0.15, islet: 0.2,  fjord: 0.55, base: 0.9,  rg: 0.3,  range: 0.5,  ex: 2, tint: [-7, 6, 0, 1] },
  archipelago: { noise: 0.2,  islet: 0.45, fjord: 0.75, base: 0.85, rg: 0.22, range: 0.4,  ex: 2, tint: [-9, 4, 9, 1.05] },
};
// the pinned islands (by group id): unchanged since the first round
const PINNED = {
  work:    { x: 900,  y: 1010, rx: 800, ry: 720, terrain: 'lowland' },
  systems: { x: 2370, y: 590,  rx: 760, ry: 500, terrain: 'highland' },
  games:   { x: 2330, y: 1500, rx: 760, ry: 470, terrain: 'coast' },
};
export const W0 = 3200, H = 2000, CELL = 5, GRID = 200;

let groups = [];
try { const idx = await (await fetch(dataURL('index.uk.json'))).json(); groups = idx.groups.map((g) => ({ ...g, n: idx.projects.filter((p) => p.group === g.id).length })); } catch {}
if (!groups.length) groups = Object.keys(PINNED).map((id) => ({ id, n: 10 }));

// new islands: packed in columns east of the pinned sheet, each sized by its number of projects (the pinned
// islands hold about 34 000 square units per project); a strait of open sea between columns
const regions = [], extra = [];
for (const g of groups) { const P = PINNED[g.id]; if (P) regions.push({ id: g.id, ...P }); else { const r = { id: g.id, terrain: KINDS[g.terrain] ? g.terrain : 'coast', n: g.n }; regions.push(r); extra.push(r); } }
let W = W0;
{
  const cols = []; let col = null;
  for (const r of extra) {
    const area = 34000 * Math.max(3, r.n), rx = Math.round(Math.max(300, Math.min(780, Math.sqrt(area * 1.3)))), ry = Math.round(Math.max(240, Math.min(720, area / rx)));
    Object.assign(r, { rx, ry });
    if (!col || col.used + 2 * ry + 260 > H - 120) { col = { items: [], used: 140, w: 0 }; cols.push(col); }
    col.items.push(r); col.used += 2 * ry + 260; col.w = Math.max(col.w, 2 * rx + 520);
  }
  for (const c of cols) {   // each column's islands spread evenly down the sheet
    c.w = Math.ceil(c.w / GRID) * GRID; const x0 = W; W += c.w;
    const gap = (H - c.items.reduce((t, r) => t + 2 * r.ry, 0)) / (c.items.length + 1); let y = 0;
    for (const r of c.items) { y += gap; r.x = x0 + c.w / 2; r.y = Math.round(y + r.ry); y += 2 * r.ry; }
  }
}
export const REGIONS = regions;
export { W };
export const GW = W / CELL + 1, GH = H / CELL + 1;
export const NREG = regions.length;
export const kindOf = (k) => KINDS[regions[k]?.terrain] || KINDS.coast;
