// The map's places that never move (round 15). Positions, parcels and settlement sites used to follow the order of
// the data; now what exists is pinned in data/pins.json and a new project only takes free land:
//   • pinned projects, group names and district names come back exactly where they were;
//   • a new project on an existing island goes into that island's reserve (land no pinned parcel took), at a spot
//     chosen from its id; its parcel is grown from the reserve only, so no other parcel changes by a single cell;
//   • a new group gets an island of its own (world.js) and is laid out there from scratch, seeded by its id.
// Without pins.json (or with ?pins=0) the original layout runs as before. tools/stable/pins.sh rewrites pins.json.
import { layout } from './layout.js';
import { layeredParcels } from './parcels.js';
import { hAt } from './terrain.js';
import { dataURL, NO_PINS } from './world.js';
import { townFor } from './towns/index.js';
import { sizeOf, SIZES, RT } from './town.js';
// the radius a project's parcel always keeps: its settlement's site search, plus its scenery's reach (scarps and fields
// lie out to ~2.6 settlement radii)
const PROT = (() => { const q = +new URLSearchParams(self.location.search).get('prot'); return q > 0 ? q : 1; })();   // chosen in round 15: reserve 13 / 7 / 27 % of the islands' land; the five towns unchanged
export const protectOf = (p) => { const Z = SIZES[sizeOf(p, townFor(p))]; return Z.search + PROT * RT * Z.k + 60; };

export const weightOf = (p) => (p.full ? 3 : p.tier === 'S' ? 1.4 : p.tier === 'A' ? 1.15 : 1);
export async function loadPins() {
  if (NO_PINS) return null;
  try { const r = await fetch(dataURL('pins.json')); return r.ok ? await r.json() : null; } catch { return null; }
}
// data: the Ukrainian data (the layout runs on its label lengths). Returns the regions, the parcels and pins() — this
// layout as the content of a new pins.json (positions as laid out, before town markers move to their terraces).
export function placeAll(data, pins) {
  const P = pins?.projects || {}, maxL = Math.max(-1, ...Object.values(P).map((v) => v[3] || 0));
  const layerOf = (p) => (P[p.id] ? P[p.id][3] || 0 : pins ? maxL + 1 : 0);
  const order = pins ? [...(pins.order || []).filter((id) => data.byId.has(id) && P[id]), ...data.projects.filter((p) => !P[p.id]).map((p) => p.id).sort()] : data.projects.map((p) => p.id);
  let pinned = null;
  const reserveAt = (x, y) => { if (!pinned) pinned = layeredParcels(data.projects, weightOf, order.filter((id) => P[id]), layerOf, undefined, protectOf); return pinned.at(x, y) < 0 && hAt(x, y) > 0.02; };
  const regions = layout(data.groups, { pins, reserveAt });
  const pos = Object.fromEntries(data.projects.map((p) => [p.id, [p.x, p.y, p.side, layerOf(p)]]));
  const parcels = layeredParcels(data.projects, weightOf, order, layerOf, undefined, protectOf);
  const pinsOut = () => ({
    note: 'Pinned places of the map (round 15). Written by tools/stable/pins.sh; edit only to move something on purpose.',
    version: 1, order,
    projects: pos,
    groups: Object.fromEntries(data.groups.map((g) => [g.id, { label: [regions[g.id].label.x, regions[g.id].label.y], districts: Object.fromEntries(regions[g.id].districts.map((d) => [d.id, [d.x, d.y]])) }])),
  });
  return { regions, parcels, layerOf, pins: pinsOut, newIds: data.projects.filter((p) => pins && !P[p.id]).map((p) => p.id) };
}
