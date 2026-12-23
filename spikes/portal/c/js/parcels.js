// Parcels: every island is split among its projects by the terrain itself — a weighted geodesic Voronoi on the height
// grid. Walking costs distance plus a lot for every change of height, water is impassable, and each project's distance
// is divided by its weight (projects with a full write-up get large parcels). So borders settle on ridges and shores.
// Then, inside a town project's parcel, the buildable zone: land, gentle slope, one height band around the best site.
import { field, GW, GH, CELL } from './terrain.js';

const LAND = 0.02, CLIMB = 1000;      // CLIMB: world units of walking that one unit of height change costs
const idx = (x, y) => Math.min(GH - 1, Math.max(0, Math.round(y / CELL))) * GW + Math.min(GW - 1, Math.max(0, Math.round(x / CELL)));

export function makeParcels(projects, weightOf) {
  const N = GW * GH, cost = new Float32Array(N).fill(Infinity), own = new Int16Array(N).fill(-1);
  // a binary heap of (cost, cell)
  let hk = new Float32Array(1 << 16), hv = new Int32Array(1 << 16), n = 0;
  const push = (k, v) => { if (n === hk.length) { const a = new Float32Array(n * 2), b = new Int32Array(n * 2); a.set(hk); b.set(hv); hk = a; hv = b; }
    let i = n++; while (i > 0) { const p = (i - 1) >> 1; if (hk[p] <= k) break; hk[i] = hk[p]; hv[i] = hv[p]; i = p; } hk[i] = k; hv[i] = v; };
  const pop = () => { const v = hv[0], k = hk[0], lk = hk[--n], lv = hv[n]; let i = 0;
    for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && hk[c + 1] < hk[c]) c++; if (hk[c] >= lk) break; hk[i] = hk[c]; hv[i] = hv[c]; i = c; }
    hk[i] = lk; hv[i] = lv; return [k, v]; };
  const w = projects.map(weightOf);
  projects.forEach((p, k) => { const i = idx(p.x, p.y); if (field[i] > LAND && cost[i] > 0) { cost[i] = 0; own[i] = k; push(0, i); } });
  const NB = [[1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1], [1, 1, 1.414], [1, -1, 1.414], [-1, 1, 1.414], [-1, -1, 1.414]];
  while (n) {
    const [c, i] = pop(); if (c > cost[i]) continue;
    const x = i % GW, y = (i / GW) | 0, k = own[i], hi = field[i];
    for (const [dx, dy, dd] of NB) {
      const a = x + dx, b = y + dy; if (a < 0 || b < 0 || a >= GW || b >= GH) continue;
      const j = b * GW + a, hj = field[j]; if (hj <= LAND) continue;
      const nc = c + (dd * CELL + CLIMB * Math.abs(hj - hi)) / w[k];
      if (nc < cost[j]) { cost[j] = nc; own[j] = k; push(nc, j); }
    }
  }
  // borders between parcels, as short survey segments along the cell edges
  const seg = [];
  for (let y = 0; y < GH - 1; y++) for (let x = 0; x < GW - 1; x++) {
    const i = y * GW + x, o = own[i]; if (o < 0) continue;
    const r = own[i + 1], d = own[i + GW];
    if (r >= 0 && r !== o) seg.push((x + 0.5) * CELL, (y - 0.5) * CELL, (x + 0.5) * CELL, (y + 0.5) * CELL);
    if (d >= 0 && d !== o) seg.push((x - 0.5) * CELL, (y + 0.5) * CELL, (x + 0.5) * CELL, (y + 0.5) * CELL);
  }
  return { own, segs: new Float32Array(seg), at: (x, y) => own[idx(x, y)] };
}

// Round 15 — parcels that never change when a project is added. Projects come in layers (data/pins.json: the 39 of
// round 14 are layer 0, each later batch one layer more). Each layer's Voronoi grows only over land no earlier layer
// took, and only as far as REACH (weighted cost), so a reserve of free land stays on every island for later projects.
// A new project therefore takes land from the reserve only: everyone else's parcel stays the same, cell for cell.
export const REACH = (() => { const q = +new URLSearchParams(self.location.search).get('reach'); return q > 0 ? q : 150; })();
// protectOf(p): a radius round the project's point that its parcel always gets (its settlement's site search and its
// scenery's reach), so the cap never cuts into what a settlement needs
export function layeredParcels(projects, weightOf, order, layerOf, reach = REACH, protectOf = () => 0) {
  const N = GW * GH, own = new Int16Array(N).fill(-1), fixed = new Uint8Array(N), index = new Map(projects.map((p, k) => [p.id, k]));
  const ids = order.filter((id) => index.has(id)), layers = [...new Set(ids.map((id) => layerOf(projects[index.get(id)])))].sort((a, b) => a - b);
  const w = projects.map(weightOf), G2 = projects.map((p) => protectOf(p) ** 2);
  const NB = [[1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1], [1, 1, 1.414], [1, -1, 1.414], [-1, 1, 1.414], [-1, -1, 1.414]];
  for (const L of layers) {
    const cost = new Float32Array(N).fill(Infinity);
    let hk = new Float32Array(1 << 16), hv = new Int32Array(1 << 16), n = 0;
    const push = (k, v) => { if (n === hk.length) { const a = new Float32Array(n * 2), b = new Int32Array(n * 2); a.set(hk); b.set(hv); hk = a; hv = b; }
      let i = n++; while (i > 0) { const p = (i - 1) >> 1; if (hk[p] <= k) break; hk[i] = hk[p]; hv[i] = hv[p]; i = p; } hk[i] = k; hv[i] = v; };
    const pop = () => { const v = hv[0], k = hk[0], lk = hk[--n], lv = hv[n]; let i = 0;
      for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && hk[c + 1] < hk[c]) c++; if (hk[c] >= lk) break; hk[i] = hk[c]; hv[i] = hv[c]; i = c; }
      hk[i] = lk; hv[i] = lv; return [k, v]; };
    for (const id of ids) { const k = index.get(id), p = projects[k]; if (layerOf(p) !== L) continue; const i = idx(p.x, p.y); if (field[i] > LAND && !fixed[i] && cost[i] > 0) { cost[i] = 0; own[i] = k; push(0, i); } }
    while (n) {
      const [c, i] = pop(); if (c > cost[i]) continue;
      const x = i % GW, y = (i / GW) | 0, k = own[i], hi = field[i];
      for (const [dx, dy, dd] of NB) {
        const a = x + dx, b = y + dy; if (a < 0 || b < 0 || a >= GW || b >= GH) continue;
        const j = b * GW + a, hj = field[j]; if (hj <= LAND || fixed[j]) continue;
        const nc = c + (dd * CELL + CLIMB * Math.abs(hj - hi)) / w[k];
        if (nc < cost[j] && (nc <= reach || (a * CELL - projects[k].x) ** 2 + (b * CELL - projects[k].y) ** 2 <= G2[k])) { cost[j] = nc; own[j] = k; push(nc, j); }
      }
    }
    for (let i = 0; i < N; i++) if (own[i] >= 0) fixed[i] = 1;
  }
  return { own, segs: segsOf(own), at: (x, y) => own[idx(x, y)] };
}
function segsOf(own) {
  const seg = [];
  for (let y = 0; y < GH - 1; y++) for (let x = 0; x < GW - 1; x++) {
    const i = y * GW + x, o = own[i]; if (o < 0) continue;
    const r = own[i + 1], d = own[i + GW];
    if (r >= 0 && r !== o) seg.push((x + 0.5) * CELL, (y - 0.5) * CELL, (x + 0.5) * CELL, (y + 0.5) * CELL);
    if (d >= 0 && d !== o) seg.push((x - 0.5) * CELL, (y + 0.5) * CELL, (x + 0.5) * CELL, (y + 0.5) * CELL);
  }
  return new Float32Array(seg);
}

const hC = (x, y) => field[idx(x, y)];
export const slopeAt = (x, y) => Math.hypot(hC(x + CELL, y) - hC(x - CELL, y), hC(x, y + CELL) - hC(x, y - CELL)) / (2 * CELL);
// the contour direction (perpendicular to the steepest slope), averaged over a neighbourhood with angle doubling
export function contourAngle(x, y, r) {
  let sx = 0, sy = 0;
  for (let v = -r; v <= r; v += CELL * 2) for (let u = -r; u <= r; u += CELL * 2) {
    const gx = hC(x + u + CELL, y + v) - hC(x + u - CELL, y + v), gy = hC(x + u, y + v + CELL) - hC(x + u, y + v - CELL), m = gx * gx + gy * gy;
    const a = Math.atan2(gy, gx) + Math.PI / 2; sx += Math.cos(2 * a) * m; sy += Math.sin(2 * a) * m;
  }
  return { a: Math.atan2(sy, sx) / 2, strength: Math.hypot(sx, sy) };
}

// the best town site in parcel k near (x0, y0) within radius R, and its buildable zone (a cell mask)
export function townSite(P, k, x0, y0, R, want) {
  let keep = null;
  for (let relax = 1; relax <= 2.6; relax *= 1.3) {
    const sMax = 0.005 * relax, band = 0.12 * relax;
    const ok = (x, y, hc) => P.at(x, y) === k && hC(x, y) > 0.04 && slopeAt(x, y) < sMax && Math.abs(hC(x, y) - hc) < band;
    // candidates: the centre whose terrace (cells in its height band, gently sloped, in the parcel) is largest
    let best = null;
    for (let y = y0 - R; y <= y0 + R; y += 10) for (let x = x0 - R; x <= x0 + R; x += 10) {
      if (Math.hypot(x - x0, y - y0) > R || P.at(x, y) !== k || hC(x, y) < 0.05 || slopeAt(x, y) > sMax) continue;
      const hc = hC(x, y); let c = 0;
      for (let v = -want; v <= want; v += 12) for (let u = -want; u <= want; u += 12) if (u * u + v * v < want * want && ok(x + u, y + v, hc)) c++;
      const sc = c - Math.hypot(x - x0, y - y0) * 0.02;
      if (!best || sc > best.sc) best = { x, y, hc, sc, c };
    }
    if (!best) continue;
    // the zone: the connected terrace around the site, within the town radius, smoothed once
    const R2 = want * 1.12, x0c = best.x - R2, y0c = best.y - R2, n = Math.ceil((2 * R2) / CELL) + 1;
    const m = new Uint8Array(n * n), q = [[Math.round((best.x - x0c) / CELL), Math.round((best.y - y0c) / CELL)]];
    const W2 = (i, j) => [x0c + i * CELL, y0c + j * CELL];
    m[q[0][1] * n + q[0][0]] = 1;
    while (q.length) { const [i, j] = q.pop(); for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = i + di, b = j + dj; if (a < 0 || b < 0 || a >= n || b >= n || m[b * n + a]) continue;
      const [x, y] = W2(a, b); if (Math.hypot(x - best.x, y - best.y) > R2 || !ok(x, y, best.hc)) continue; m[b * n + a] = 1; q.push([a, b]); } }
    const sm = new Uint8Array(n * n);   // close small holes, trim lone spurs
    for (let j = 1; j < n - 1; j++) for (let i = 1; i < n - 1; i++) { let c = 0; for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) c += m[(j + dj) * n + i + di]; sm[j * n + i] = c >= 5 ? 1 : 0; }
    let area = 0; for (const v of sm) area += v;
    area *= CELL * CELL;
    const zoneAt = (x, y) => { const i = Math.round((x - x0c) / CELL), j = Math.round((y - y0c) / CELL); return i >= 0 && j >= 0 && i < n && j < n && sm[j * n + i] === 1; };
    const cells = []; for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) if (sm[j * n + i]) cells.push(W2(i, j));
    const res = { C: [best.x, best.y], zoneAt, cells, area, hc: best.hc, slopeAt, contourAngle };
    if (area >= Math.PI * (want * 0.7) ** 2) return res;      // big enough: take the strictest terrace that fits the town
    if (!keep || area > keep.area) keep = res;
  }
  return keep;
}

// rebuild what the worker computed (plain data) into the live objects the page uses
export function parcelsFrom(own, segs) { return { own, segs, at: (x, y) => own[idx(x, y)] }; }
export function siteFrom(d) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of d.cells) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
  const nx = Math.round((x1 - x0) / CELL) + 1, ny = Math.round((y1 - y0) / CELL) + 1, m = new Uint8Array(nx * ny);
  for (const [x, y] of d.cells) m[Math.round((y - y0) / CELL) * nx + Math.round((x - x0) / CELL)] = 1;
  const zoneAt = (x, y) => { const i = Math.round((x - x0) / CELL), j = Math.round((y - y0) / CELL); return i >= 0 && j >= 0 && i < nx && j < ny && m[j * nx + i] === 1; };
  return { C: d.C, cells: d.cells, area: d.area, hc: d.hc, zoneAt, slopeAt, contourAngle };
}
