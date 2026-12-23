// Where everything grows and lies: groves with their own character, thin edges, dead trees by the water, wind-bent pines
// on the rims. A place asks for a kind; what would stand in the way of a view gives way to something lower.
import { T, ground, noise, fbm, rng, ss } from '../common.js';
import { S, GATE } from './land.js'; import { V0, HOUSE, STONES } from './place.js'; import { CLEAR } from './things.js';
const seg = (x, z, ax, az, bx, bz) => { const ex = bx - ax, ez = bz - az, k = Math.max(0, Math.min(1, ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez))); return Math.hypot(x - ax - ex * k, z - az - ez * k); };
const fromS = (x, z) => Math.hypot(x - S.x, z - S.z);
export const river = (x, z) => Math.min(seg(x, z, 11, -31, 26.6, -74), seg(x, z, 26.6, -74, 40, -125), seg(x, z, 40, -125, 41, -210));
export const free = (x, z, m = 0) => fromS(x, z) > 15 && Math.hypot(x - GATE.x, z - GATE.z) > 22 - m && !CLEAR.some(([a, b, r]) => Math.hypot(x - a, z - b) < r) && Math.hypot(x + 117, z - 66) > 20 - m && seg(x, z, 0, 14, 8, -31) > 27 - m && Math.hypot(x - STONES.x, z - STONES.z) > 17 - m && Math.hypot(x - HOUSE.x, z - HOUSE.z) > 13 - m * .5 && river(x, z) > 9 - m * .3;
const views = (x, z) => { const d = fromS(x, z); return d < 45 || seg(x, z, S.x, S.z, GATE.x, GATE.z) > 11 && (d > 125 || seg(x, z, S.x, S.z, STONES.x, STONES.z) > 7) && seg(x, z, S.x, S.z, 11, -31) > 8 && seg(x, z, S.x, S.z, HOUSE.x, HOUSE.z) > 6 && seg(x, z, S.x, S.z, -66, 58) > 6; };
export const slope = (x, z, e = 2.2) => Math.hypot(ground(x + e, z) - ground(x - e, z), ground(x, z + e) - ground(x, z - e)) / (2 * e);
// how high a top may reach here without covering the lake, the temple and the falls
const cap = (x, z) => { const eye = ground(S.x, S.z) + 2.1, d = fromS(x, z), a = Math.atan2(x - S.x, S.z - z) - V0.yaw; if (Math.abs(a) > .56 && d > 15 && d < 60) return eye + 12; if (Math.abs(a) > .8) return 1e3; const k = d < 60 ? .5 : d < 112 ? .35 : d < 150 ? .255 : a < -.16 && d < 260 ? .18 : d < 170 ? .20 : .115; if (a > .14 && z < -36 && Math.abs(a - .385) > .035) return eye + 14; return eye - d * k; };
export function wood(kinds, tops, low) {
  const R = rng(4242), rr = (a, b) => a + (b - a) * R(), L = [], has = (k) => kinds[k] || kinds[k + 'A'], full = (k) => kinds[k] ? k : k + (R() < .5 && kinds[k + 'B'] ? 'B' : 'A');
  const put = (k, x, z, s, o = {}) => { if (!has(k)) return false; k = full(k); const K = kinds[k], y = o.y ?? ground(x, z), H = K.H || K.R; if (!o.any && y + H * s > cap(x, z)) return false; L.push({ k, x, y: y - .12 - (o.sink || 0), z, s, r: o.r ?? R() * 6.28, a: o.a ?? rr(-.03, .03), b: o.b ?? rr(-.03, .03), t: o.t ?? rr(.93, 1.12) }); return true; };
  const pick = (w) => { let t = 0; for (const k in w) if (has(k)) t += w[k]; let q = R() * t; for (const k in w) if (has(k) && (q -= w[k]) <= 0) return k; };
  const MIX = {
    spruce: { spruce: 6, laden: 4, ragged: 4, halfdead: 1.4, snapped: .8, snag: .5, young: 1.5 },
    pine: { oldpine: 6, leanpine: 2.5, ragged: 2, spruce: 1.5, 'fork pine': .7, snag: .6, young: 1.2 },
    old: { ragged: 4, halfdead: 4, snag: 2, 'fork pine': 1.6, snapped: 1.4, 'hollow trunk': .8, oldpine: 1.6, 'leaning dead': 1.2, 'old oak': .5 },
    larch: { larch: 3.5, ragged: 2.6, spruce: 3, young: 1, 'bare birch': 1 },
    gold: { 'gold birch': 5, 'birch clump': 2.4, 'bare birch': 1.6, larch: .8, young: 1, spruce: 1.6, ragged: 1.2, snag: .4 },
    red: { 'red maple': 5, 'bare birch': 1.5, 'old oak': .8, 'birch clump': .7 },
    edge: { young: 6, 'bare birch': 1.6, spruce: 1.2, snapped: .6, 'hollow trunk': .3 } };
  const GOLD = [[-92, 104, 30], [-28, 66, 15], [96, -70, 26], [-150, 90, 34], [-4, 118, 10]], RED = [[-34, 78, 8], [12, 92, 9], [-78, 80, 9], [72, -40, 12]];   // chosen groves
  const inn = (G, x, z) => G.some(([a, b, r]) => Math.hypot(x - a, z - b) < r * (1 + .5 * noise(x * .09, z * .09, 5)));
  const cell = new Map(), key = (x, z) => (x >> 2) * 73856093 ^ (z >> 2) * 19349663, near = (x, z, r) => { for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const [a, b, q] of cell.get(key(x + i * 4, z + j * 4)) || []) if (Math.hypot(a - x, b - z) < Math.max(r, q)) return true; return false; }, mark = (x, z, r) => { const k = key(x, z); cell.has(k) || cell.set(k, []); cell.get(k).push([x, z, r]); };
  for (let i = 0; i < 90000 && L.length < (low ? 3000 : 6000); i++) {
    const a = rr(-2.0, .8), d = 18 + Math.pow(R(), 1.3) * 760, x = S.x + Math.sin(a) * d, z = S.z - Math.cos(a) * d, y = ground(x, z); if (y < 1.1 || !free(x, z) || !views(x, z) || d < 62 && Math.abs(a - V0.yaw) < .66 || d < 34 && Math.abs(a - V0.yaw) < 1.3) continue; const sl = slope(x, z); if (sl > .85) continue;
    const g = inn(GOLD, x, z), r = !g && inn(RED, x, z), n = fbm(x * .017 + 4, z * .017, 4), lim = -.03 + ss(70, 130, y) * .4; if (!g && !r && n < lim + rr(-.05, .05)) continue; if (near(x, z, g || r ? 3.2 : 2 + 2 * R())) continue;
    const f = noise(x * .011 + 9, z * .011, 6), shore = y < 5.5, b = g ? 'gold' : r ? 'red' : n < lim + .05 ? 'edge' : shore && R() < .6 ? 'old' : f > .28 ? 'pine' : f < -.38 ? 'old' : f < -.2 && f > -.27 ? 'larch' : 'spruce', big = .82 + .4 * ss(0, .3, n);
    let k = pick(MIX[b]); if (!k) continue; const s = rr(1.05, 1.5) * big; if (put(k, x, z, s) || put(k, x, z, s * .72) || put(k, x, z, s * .55) || put(pick(MIX[b]) || 'spruce', x, z, rr(.62, .8)) || put('young', x, z, rr(.6, 1.1))) mark(x, z, 1.6);
  }
  for (const [x, y, z] of tops) if (R() < .75) put(R() < .5 ? 'flagged' : R() < .5 ? 'halfdead' : 'spruce', x, z, rr(.45, .8), { y, any: 1, r: rr(-.5, .3), a: rr(-.06, .06), b: rr(-.06, .06) });
  // the frame: two old pines at the sides of the view, a dead one
  const at = (a, d) => [S.x + Math.sin(V0.yaw + a) * d, S.z - Math.cos(V0.yaw + a) * d]; [[-.80, 26, 'oldpine', 1], [-.92, 30, 'ragged', 1], [.78, 26, 'leanpine', .95]].forEach(([a, d, k, s]) => { const [x, z] = at(a, d); put(k, x, z, s, { any: 1, r: k === 'leanpine' ? 2.6 : 1 }); });
  return L;
}

// what lies and grows low: hero windfalls at chosen places, logs and stumps in the wood, brush at its edges, grass by the water
export function floor(kinds, low) {
  const R = rng(777), rr = (a, b) => a + (b - a) * R(), L = [], put = (k, x, z, s = 1, o = {}) => { const y = ground(x, z), e = 1.2; if (y < .35) return; L.push({ k, x, y: y - (o.sink ?? .06), z, s, r: o.r ?? R() * 6.28, a: o.flat ? 0 : Math.atan2(ground(x, z + e) - ground(x, z - e), 2 * e) * -.6, b: 0 }); };
  for (const [k, x, z, s, r] of [['arch', 10, 74, 1.5, .5], ['arch', -66, 70, 1.35, 2.2], ['arch', 58, -96, 1.5, 1.1], ['windfall', -86, 92, 1.2, 4], ['crossed trunks', -46, 72, 1.2, 1.9], ['crossed trunks', 70, 128, 1, 2.7], ['windfall', 24, 44, 1, 5]]) put(k, x, z, s, { r, sink: .3 });
  const near = Math.PI, n = low ? .45 : 1;
  for (let i = 0; i < 26000 * n; i++) { const a = V0.yaw + rr(-1.1, 1.1), d = 3.5 + Math.pow(R(), 1.6) * 330, x = S.x + Math.sin(a) * d, z = S.z - Math.cos(a) * d, y = ground(x, z); if (y < .4 || river(x, z) < 8 || Math.hypot(x - GATE.x, z - GATE.z) < 9 || CLEAR.some(([a, b, r]) => Math.hypot(x - a, z - b) < r * .8) || Math.hypot(x - HOUSE.x, z - HOUSE.z) < 7) continue; const c = fbm(x * .06 + 2, z * .06, 4), w = fbm(x * .017 + 4, z * .017, 4), sl = slope(x, z, 1); if (sl > .8) continue; let q = R(); if (d < 13) continue; if (d < 34 && Math.abs(a - V0.yaw) < .7) { if (d < 12 || c < .1) continue; q = .3 + q; if (q > .5) continue; }
    if (c > .10 && q < .55 * (1 - ss(60, 300, d) * .6)) { const m = y < 3.2 ? 'reeds' : 'grass'; for (let j = 0; j < 3; j++) put(m, x + rr(-1.3, 1.3), z + rr(-1.3, 1.3), rr(.7, 1.35)); }
    else if (Math.abs(w + .05) < .09 && q < .17) put(R() < .5 ? 'bush, round' : 'bush, tall', x, z, rr(.45, 1.35));
    else if (w > .0 && q < .16) put(['logs', 'stump, cut', 'stump, rotten', 'fallen branches', 'fallen branches'][R() * 5 | 0], x, z, rr(.8, 1.3), { sink: .1 });
    else if (q < .012) put('bush, tall', x, z, rr(.6, 1.1)); }
  for (const [a, d, k, s] of [[-.42, 4.6, 'grass', .8], [-.30, 5.2, 'grass', 1.1], [-.27, 5, 'grass', .9], [.05, 5.2, 'grass', 1], [.09, 5.4, 'grass', .8], [.36, 4.8, 'grass', 1.1], [-.50, 4.4, 'grass', 1.2]]) put(k, S.x + Math.sin(V0.yaw + a) * d, S.z - Math.cos(V0.yaw + a) * d, s);
  return L;
}
