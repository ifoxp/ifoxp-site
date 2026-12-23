// terrain-gen.js — the heavy generator. It runs in a Web Worker (terrain-worker.js); the main thread imports the light
// mirror in terrain.js, which receives the results. The generated land: one deterministic height field (seeded simplex noise, domain-warped, three massifs cut apart
// by fjords), traced into engraved lines once at start-up. Everything is in world units (W x H); the renderer only
// transforms. Nothing here is data about projects: heights and depths are decoration (the legend says so).

// the sheet and the islands come from the data (world.js): the three first are pinned, any other group adds an island
import { W, W0, H, CELL, GW, GH, REGIONS, NREG, KINDS } from './world.js';
export { W, H, CELL, GW, GH, REGIONS };
const NPIN = (() => { let n = 0; for (const r of REGIONS) { if (r.x < W0 && n === REGIONS.indexOf(r)) n++; } return n; })();   // the leading pinned islands
const K = REGIONS.map((r) => KINDS[r.terrain]);   // each island's character
const KN = (f) => K.map((k) => k[f]);
const C_NOISE = KN('noise'), C_ISLET = KN('islet'), C_FJORD = KN('fjord'), C_BASE = KN('base'), C_RG = KN('rg'), C_RANGE = KN('range'), C_EX = KN('ex');

// ---------- seeded noise ----------
function mulberry32(a) { return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const rng = mulberry32(0x5eed1a);
const perm = new Uint8Array(512), grad = [[1,1],[-1,1],[1,-1],[-1,-1],[1,0],[-1,0],[0,1],[0,-1]];
{ const p = [...Array(256).keys()]; const r = mulberry32(20261130);
  for (let i = 255; i > 0; i--) { const j = (r() * (i + 1)) | 0; [p[i], p[j]] = [p[j], p[i]]; }
  for (let i = 0; i < 512; i++) perm[i] = p[i & 255]; }
const F2 = 0.5 * (Math.sqrt(3) - 1), G2 = (3 - Math.sqrt(3)) / 6;
export function simplex(x, y) {
  const s = (x + y) * F2, i = Math.floor(x + s), j = Math.floor(y + s), t = (i + j) * G2;
  const x0 = x - i + t, y0 = y - j + t, i1 = x0 > y0 ? 1 : 0, j1 = 1 - i1;
  const x1 = x0 - i1 + G2, y1 = y0 - j1 + G2, x2 = x0 - 1 + 2 * G2, y2 = y0 - 1 + 2 * G2;
  const ii = i & 255, jj = j & 255; let n = 0, g, q;
  q = 0.5 - x0 * x0 - y0 * y0; if (q > 0) { g = grad[perm[ii + perm[jj]] & 7]; q *= q; n += q * q * (g[0] * x0 + g[1] * y0); }
  q = 0.5 - x1 * x1 - y1 * y1; if (q > 0) { g = grad[perm[ii + i1 + perm[jj + j1]] & 7]; q *= q; n += q * q * (g[0] * x1 + g[1] * y1); }
  q = 0.5 - x2 * x2 - y2 * y2; if (q > 0) { g = grad[perm[ii + 1 + perm[jj + 1]] & 7]; q *= q; n += q * q * (g[0] * x2 + g[1] * y2); }
  return 70 * n;
}
function fbm(x, y, oct) { let a = 0.5, f = 1, s = 0; for (let o = 0; o < oct; o++) { s += a * simplex(x * f, y * f); f *= 2.03; a *= 0.5; } return s; }
function ridged(x, y, oct) { let a = 0.5, f = 1, s = 0; for (let o = 0; o < oct; o++) { const n = 1 - Math.abs(simplex(x * f + 31.7, y * f - 12.3)); s += a * n * n; f *= 2.1; a *= 0.5; } return s; }
const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// ---------- the height field ----------
const blobs = new Float32Array(NREG), wgt = new Float32Array(NREG);
function heightAt(x, y) {
  // large, slow warp: the islands get lobes and peninsulas instead of ellipses
  const wx = x + 240 * fbm(x / 1000 + 3.1, y / 1000 - 1.7, 3), wy = y + 240 * fbm(x / 1000 - 5.2, y / 1000 + 2.3, 3);
  // on the pinned sheet (x ≤ W0) only the pinned islands count: the same arithmetic as before, bit for bit
  const NB = x <= W0 ? NPIN : NREG;
  let b = 0;
  for (let k = 0; k < NB; k++) { const r = REGIONS[k], dx = (wx - r.x) / r.rx, dy = (wy - r.y) / r.ry;
    blobs[k] = Math.exp(-(dx * dx + dy * dy) * 1.35); if (blobs[k] > b) b = blobs[k]; }
  for (let k = NB; k < NREG; k++) blobs[k] = 0;
  // each island has its own character: Kness = gentle surveyed lowland, systems = sharp high ranges,
  // games = a ragged forested coast with islets
  let ws = 0; for (let k = 0; k < NB; k++) { wgt[k] = blobs[k] ** 4; ws += wgt[k]; }
  for (let k = 0; k < NB; k++) wgt[k] /= ws || 1;
  const mix = (a) => { let m = 0; for (let k = 0; k < NB; k++) m += a[k] * wgt[k]; return m; };
  let base = b - 0.42 + mix(C_NOISE) * fbm(wx / 280, wy / 280, 4);
  base += mix(C_ISLET) * Math.max(0, simplex(wx / 95 + 5, wy / 95 - 3) - 0.42) * (base < 0.05 && base > -0.22 ? 1 : 0);   // islets
  // fjords: a network of narrow valleys, drowned near the coast, fading inland
  const v = 1 - Math.abs(simplex(wx / 430 + 11, wy / 430 - 7)), fj = v ** 14;
  const coastal = 1 - sstep(0.12, 0.5, base);
  base -= mix(C_FJORD) * fj * coastal;
  // relief: ranges where a slow mask allows them, lowland elsewhere
  const up = sstep(-0.02, 0.3, base);
  const range = sstep(-0.15, 0.35, fbm(wx / 760 + 40, wy / 760 - 9, 2));
  const rg = ridged(wx / 480, wy / 480, 4);
  let h = base * mix(C_BASE) + up * (mix(C_RG) * rg + mix(C_RANGE) * range * rg ** mix(C_EX)) * (1 - 0.8 * fj);
  // open sea at the edges of the sheet
  let e = Math.min(x, W0 - x, y, H - y) / 230;
  if (W > W0 && x > W0 - 230) e = Math.max(e, Math.min(x - W0, W - x, y, H - y) / 230);   // the added islands' sheet, past a strait
  h -= (1 - sstep(0, 1, e)) * 0.8;
  return h;
}

export const field = new Float32Array(GW * GH);   // heights
export const owner = new Uint8Array(GW * GH);     // which massif dominates (region index)
export const margin = new Float32Array(GW * GH);  // top blob - second blob (signed per pair later)
const bAll = new Float32Array(GW * GH * NREG);
export let maxH = 0;
{
  for (let j = 0; j < GH; j++) for (let i = 0; i < GW; i++) {
    const k = j * GW + i, h = heightAt(i * CELL, j * CELL); field[k] = h; if (h > maxH) maxH = h;
    let t = 0; for (let r = 0; r < NREG; r++) { bAll[k * NREG + r] = blobs[r]; if (blobs[r] > blobs[t]) t = r; }
    owner[k] = t;
  }
}

// bilinear sample of the field
export function hAt(x, y) {
  const fx = Math.min(GW - 1.001, Math.max(0, x / CELL)), fy = Math.min(GH - 1.001, Math.max(0, y / CELL));
  const i = fx | 0, j = fy | 0, tx = fx - i, ty = fy - j, k = j * GW + i;
  return (field[k] * (1 - tx) + field[k + 1] * tx) * (1 - ty) + (field[k + GW] * (1 - tx) + field[k + GW + 1] * tx) * ty;
}
export function ownerAt(x, y) { const i = Math.round(x / CELL), j = Math.round(y / CELL); return owner[Math.min(GH - 1, Math.max(0, j)) * GW + Math.min(GW - 1, Math.max(0, i))]; }
export function blobAt(x, y, r) { const i = Math.round(x / CELL), j = Math.round(y / CELL); return bAll[(Math.min(GH - 1, Math.max(0, j)) * GW + Math.min(GW - 1, Math.max(0, i))) * NREG + r]; }

// ---------- marching squares → chained, chunked polylines ----------
const segA = new Int32Array(GW * GH * 2), segB = new Int32Array(GW * GH * 2);
function trace(get, level, mask) {
  segA.fill(-1); segB.fill(-1);
  const ex = [], ey = [], sA = [], sB = [];   // segment endpoints as edge ids, with coordinates stored per edge
  const pos = new Map();
  const edgePoint = (id) => {
    let p = pos.get(id); if (p) return p;
    const e = id >> 1, i = e % GW, j = (e / GW) | 0;
    if ((id & 1) === 0) { const a = get(i, j), b = get(i + 1, j), t = (level - a) / (b - a); p = [(i + t) * CELL, j * CELL]; }
    else { const a = get(i, j), b = get(i, j + 1), t = (level - a) / (b - a); p = [i * CELL, (j + t) * CELL]; }
    pos.set(id, p); return p;
  };
  const add = (e1, e2) => { const s = sA.length; sA.push(e1); sB.push(e2);
    for (const e of [e1, e2]) { if (segA[e] < 0) segA[e] = s; else segB[e] = s; } };
  for (let j = 0; j < GH - 1; j++) for (let i = 0; i < GW - 1; i++) {
    if (mask && !mask(i, j)) continue;
    const a = get(i, j), b = get(i + 1, j), c = get(i + 1, j + 1), d = get(i, j + 1);
    const idx = (a > level ? 8 : 0) | (b > level ? 4 : 0) | (c > level ? 2 : 0) | (d > level ? 1 : 0);
    if (idx === 0 || idx === 15) continue;
    const T = (j * GW + i) * 2, B = ((j + 1) * GW + i) * 2, L = (j * GW + i) * 2 + 1, R = (j * GW + i + 1) * 2 + 1;
    switch (idx) {
      case 1: case 14: add(L, B); break;
      case 2: case 13: add(B, R); break;
      case 3: case 12: add(L, R); break;
      case 4: case 11: add(T, R); break;
      case 6: case 9: add(T, B); break;
      case 7: case 8: add(L, T); break;
      case 5: case 10: { const ctr = (a + b + c + d) / 4 > level;
        if ((idx === 5) === ctr) { add(L, T); add(B, R); } else { add(L, B); add(T, R); } break; }
    }
  }
  // chain
  const used = new Uint8Array(sA.length), lines = [];
  const other = (s, e) => (sA[s] === e ? sB[s] : sA[s]);
  const nextSeg = (e, s) => (segA[e] === s ? segB[e] : segA[e]);
  for (let s0 = 0; s0 < sA.length; s0++) {
    if (used[s0]) continue;
    used[s0] = 1;
    const fwd = [sA[s0], sB[s0]];
    // walk forward from sB, then backward from sA
    for (let dir = 0; dir < 2; dir++) {
      let s = s0, e = dir === 0 ? sB[s0] : sA[s0];
      const out = [];
      for (;;) { const n = nextSeg(e, s); if (n < 0 || used[n]) break; used[n] = 1; e = other(n, e); s = n; out.push(e); }
      if (dir === 0) fwd.push(...out); else fwd.unshift(...out.reverse());
    }
    const pts = new Float32Array(fwd.length * 2);
    fwd.forEach((id, k) => { const p = edgePoint(id); pts[k * 2] = p[0]; pts[k * 2 + 1] = p[1]; });
    lines.push(pts);
  }
  return lines;
}
// split long lines into culling chunks with bounding boxes
function chunk(lines, size = 56) {
  const out = [];
  for (const L of lines) {
    const n = L.length / 2; if (n < 3) continue;
    for (let s = 0; s < n - 1; s += size) {
      const e = Math.min(n, s + size + 1), pts = L.slice(s * 2, e * 2);
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (let k = 0; k < pts.length; k += 2) { x0 = Math.min(x0, pts[k]); x1 = Math.max(x1, pts[k]); y0 = Math.min(y0, pts[k + 1]); y1 = Math.max(y1, pts[k + 1]); }
      out.push({ pts, x0, y0, x1, y1, len: n });
    }
  }
  return out;
}

const get = (i, j) => field[j * GW + i];
export const STEP = 0.06;                       // contour interval
export const contours = [];                      // {level, k, kind: 'coast'|'major'|'minor'|'fine'|'water', chunks}
const landLines = [];
contours.push({ level: 0, k: 0, kind: 'coast', chunks: chunk(trace(get, 0)) });
for (let k = 1; k * STEP < maxH; k++) {
  const L = trace(get, k * STEP); landLines.push(L);
  contours.push({ level: k * STEP, k, kind: k % 5 === 0 ? 'major' : 'minor', chunks: chunk(L) });
  const half = (k - 0.5) * STEP;
  contours.push({ level: half, k: k - 0.5, kind: 'fine', chunks: chunk(trace(get, half)) });
}
// water-lining: lines that follow the coast out to sea, closer near the shore (the old engraved-chart habit)
[-0.07, -0.11, -0.16, -0.23].forEach((lv, k) => contours.push({ level: lv, k, kind: 'water', chunks: chunk(trace(get, lv)) }));

// region boundaries: zero line of (blob a - blob b) where a and b are the two strongest, on land only
export const borders = [];
{
  const pairs = [[0, 1], [0, 2], [1, 2]];
  for (const [a, b] of pairs) {
    const g = (i, j) => { const k = j * GW + i; return bAll[k * 3 + a] - bAll[k * 3 + b]; };
    const mask = (i, j) => { for (const [di, dj] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { const k = (j + dj) * GW + i + di;
      if (field[k] < 0.02) return false; const o = owner[k]; if (o !== a && o !== b) return false; } return true; };
    borders.push(...chunk(trace(g, 0, mask), 80));
  }
}

// hachures: strokes that run from each contour down to the next one, spaced evenly along it — the engraver's way of
// shading a slope. Lit from the north-west: slopes that face the light get brighter ink.
export const hachures = [];   // bucketed by 200-unit squares: {x0,y0, data: Float32Array [x,y,dx,dy,a]*}
{
  const B = 200, cols = W / B, rows = H / B, buckets = Array.from({ length: cols * rows }, () => []);
  const D = 6.5;
  for (const lines of landLines) for (const L of lines) {
    let acc = D * 0.5;
    for (let k = 2; k < L.length; k += 2) {
      const x0 = L[k - 2], y0 = L[k - 1], x1 = L[k], y1 = L[k + 1], seg = Math.hypot(x1 - x0, y1 - y0);
      let t = acc;
      while (t < seg) {
        const px = x0 + (x1 - x0) * t / seg, py = y0 + (y1 - y0) * t / seg;
        const gx = (hAt(px + 2, py) - hAt(px - 2, py)) / 4, gy = (hAt(px, py + 2) - hAt(px, py - 2)) / 4, g = Math.hypot(gx, gy);
        if (g > 0.0017) {
          const len = Math.min(30, (STEP / g) * 0.86), nx = -gx / g, ny = -gy / g;
          const lit = -(nx * 0.7071 + ny * 0.7071) * 0.5 + 0.5;     // 1 = faces the north-west light
          const a = sstep(0.0017, 0.006, g) * (0.25 + 0.75 * lit);
          if (a > 0.05) buckets[Math.min(rows - 1, (py / B) | 0) * cols + Math.min(cols - 1, (px / B) | 0)].push(px, py, nx * len, ny * len, a);
        }
        t += D;
      }
      acc = t - seg;
    }
  }
  buckets.forEach((arr, k) => { if (arr.length) hachures.push({ x0: (k % cols) * B, y0: ((k / cols) | 0) * B, data: new Float32Array(arr) }); });
}

// a compass rose in the open sea between the islands, and soundings (decoration: the legend says depths are notional)
export const rose = (() => {
  let best = null;
  for (let y = 900; y <= 1250; y += 10) for (let x = 1550; x <= 1900; x += 10) {
    let d = 0; for (let a = 0; a < 6.28; a += 0.5) d = Math.max(d, hAt(x + Math.cos(a) * 110, y + Math.sin(a) * 110));
    const v = d + hAt(x, y) * 0.3; if (!best || v < best.v) best = { x, y, v };
  }
  return { x: best.x, y: best.y, r: 92 };
})();
export const soundings = [];
{
  // the pinned sheet with its own stream (as always), then the added sheet with another
  for (const [r, xa, xb] of [[mulberry32(9), 40, W0 - 40], [mulberry32(19), W0 + 40, W - 40]]) for (let y = 40; y < H - 40; y += 64) for (let x = xa; x < xb; x += 64) {
    const px = x + (r() - 0.5) * 40, py = y + (r() - 0.5) * 40, h = hAt(px, py);
    if (h > -0.04 || Math.hypot(px - rose.x, py - rose.y) < rose.r + 40) continue;
    soundings.push({ x: px, y: py, d: Math.round(-h * 60) });
  }
}

// shallows: horizontal rules in the sea near the shore, bucketed by squares; [x0, x1, y, band] (band 0 = at the edge)
export const seaHatch = [];
{
  const B = 200, cols = W / B, rows = H / B, buckets = Array.from({ length: cols * rows }, () => []);
  for (let y = 7; y < H; y += 7) {
    let start = -1, band = 0;
    const flush = (x) => { if (start >= 0 && x - start > 3) buckets[Math.min(rows - 1, (y / B) | 0) * cols + Math.min(cols - 1, (start / B) | 0)].push(start, x, y, band); start = -1; };
    for (let x = 0; x <= W; x += 2.5) {
      const h = hAt(x, y), bd = h > -0.022 ? 0 : 1;
      if (h < 0 && h > -0.055) { if (start >= 0 && bd !== band) flush(x); if (start < 0) { start = x; band = bd; } }
      else flush(x);
    }
    flush(W);
  }
  buckets.forEach((arr, k) => { if (arr.length) seaHatch.push({ x0: (k % cols) * B, y0: ((k / cols) | 0) * B, data: new Float32Array(arr) }); });
}

// summits: local maxima, marked with the survey cross (decoration)
export const summits = [];
{
  const R = 26;
  for (let j = R; j < GH - R; j += 3) for (let i = R; i < GW - R; i += 3) {
    const hi = REGIONS[owner[j * GW + i]].terrain === 'highland', v = field[j * GW + i]; if (v < (hi ? 0.42 : 0.6)) continue;
    let top = true;
    for (let dj = -R; dj <= R && top; dj += 2) for (let di = -R; di <= R; di += 2) if (field[(j + dj) * GW + i + di] > v) { top = false; break; }
    if (top) summits.push({ x: i * CELL, y: j * CELL, h: v, crag: hi });
  }
}

// ---------- the islands' own map signs ----------
const bucketize = (items, stride, xi, yi) => {   // items: flat array, stride per item; buckets by 200-unit squares
  const B = 200, cols = W / B, rows = H / B, out = Array.from({ length: cols * rows }, () => []);
  for (let k = 0; k < items.length; k += stride) { const b = Math.min(rows - 1, (items[k + yi] / B) | 0) * cols + Math.min(cols - 1, (items[k + xi] / B) | 0); for (let q = 0; q < stride; q++) out[b].push(items[k + q]); }
  return out.map((a, k) => ({ x0: (k % cols) * B, y0: ((k / cols) | 0) * B, data: new Float32Array(a) })).filter((b) => b.data.length);
};
const ownerIs = (x, y, k) => owner[Math.min(GH - 1, Math.max(0, Math.round(y / CELL))) * GW + Math.min(GW - 1, Math.max(0, Math.round(x / CELL)))] === k;
// Kness: a surveyed field grid on the lowland, slightly turned, like an engineering estate
export const fields = (() => {
  const segs = [];
  // Kness's grid as always; every added lowland island gets its own, turned a little differently
  const grids = [[0, 900, 1010, 0.21, 2400], ...REGIONS.map((r, k) => [k, r.x, r.y, 0.21 + k * 0.17, Math.max(r.rx, r.ry) * 1.3]).filter(([k]) => k >= NPIN && REGIONS[k].terrain === 'lowland')];
  for (const [gk, gx, gy, a, ext] of grids) {
  const ca = Math.cos(a), sa = Math.sin(a), C = 46;
  const ok = (x, y) => { const h = hAt(x, y); return h > 0.035 && h < 0.3 && ownerIs(x, y, gk); };
  for (const dir of [0, 1]) for (let u = -ext; u <= ext; u += C) {
    let prev = null;
    for (let v = -ext; v <= ext; v += 9) {
      const lx = dir ? u : v, ly = dir ? v : u, x = gx + lx * ca - ly * sa, y = gy + lx * sa + ly * ca;
      const cur = x > 0 && x < W && y > 0 && y < H && ok(x, y) ? [x, y] : null;
      if (prev && cur) segs.push(prev[0], prev[1], cur[0], cur[1]);
      prev = cur;
    }
  }
  }
  return bucketize(segs, 4, 0, 1);
})();
// Kness: a power line on pylons across the plain
export const powerline = (() => {
  const pts = []; const A = [300, 1480], Bp = [1560, 560];
  for (let t = 0; t <= 1; t += 0.004) { const x = A[0] + (Bp[0] - A[0]) * t + 60 * Math.sin(t * 7), y = A[1] + (Bp[1] - A[1]) * t; pts.push([x, y, hAt(x, y) > 0.02 && ownerIs(x, y, 0)]); }
  return pts;
})();
// games: forest, drawn as small tree marks in patches on the lowland
export const forest = (() => {
  const out = [], wooded = (x, y) => { const o = REGIONS[ownerAt(x, y)].terrain; return o === 'coast' || o === 'archipelago'; };
  for (const [r, xa, xb] of [[mulberry32(31), 10, W0], [mulberry32(41), W0 + 10, W]]) for (let y = 10; y < H; y += 17) for (let x = xa; x < xb; x += 17) {
    const px = x + (r() - 0.5) * 12, py = y + (r() - 0.5) * 12, h = hAt(px, py);
    if (h < 0.025 || h > 0.42 || (xa < W0 ? !ownerIs(px, py, 2) : !wooded(px, py)) || simplex(px / 210 + 9, py / 210 + 4) < -0.15) continue;
    out.push(px, py);
  }
  return bucketize(out, 2, 0, 1);
})();

// land tone per island (r, g, b offsets, hillshade strength): pale surveyed plain, cold slate ranges, sea-green forest
const TINT = REGIONS.map((r) => KINDS[r.terrain].tint);   // the pinned three: [9, 8, 3, .8], [-4, -2, 6, 1.5], [-7, 6, 0, 1]
// relief raster: a quiet tonal underlay (sea darker with depth, land lifted by hillshade)
// the relief's RGBA pixels (the main thread only puts them into a canvas)
export function reliefPixels() {
  const d = new Uint8ClampedArray(GW * GH * 4);
  for (let j = 0; j < GH; j++) for (let i = 0; i < GW; i++) {
    const k = j * GW + i, h = field[k], o = k * 4;
    const grain = (((i * 73856093) ^ (j * 19349663)) & 255) / 255 - 0.5;   // a faint paper grain
    if (h < 0) {
      const t = Math.min(1, -h / 0.35);
      d[o] = 13 - 7 * t + grain * 2; d[o + 1] = 21 - 10 * t + grain * 2; d[o + 2] = 33 - 14 * t + grain * 2;
    } else {
      const gx = field[k + (i < GW - 1 ? 1 : 0)] - field[k - (i > 0 ? 1 : 0)], gy = field[k + (j < GH - 1 ? GW : 0)] - field[k - (j > 0 ? GW : 0)];
      const shade = Math.max(-1, Math.min(1, (-gx - gy) * 6));            // lit from the north-west
      const lift = Math.min(1, h / maxH) ** 1.3, snow = lift * lift;
      const T = TINT[owner[k]], sh = shade * T[3];
      d[o] = 22 + T[0] + 30 * lift + 22 * snow + 13 * sh + grain * 3; d[o + 1] = 31 + T[1] + 36 * lift + 26 * snow + 14 * sh + grain * 3; d[o + 2] = 43 + T[2] + 42 * lift + 28 * snow + 15 * sh + grain * 3;
    }
    d[o + 3] = 255;
  }
  return d;
}
export { bAll };
