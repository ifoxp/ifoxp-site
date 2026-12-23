// Reads the packed world (geo/p/*.bin, written by tools/pack.mjs): whole numbers in an rANS stream, each told as its difference
// from what the triangle next door foretells. No imports: it runs in the loading workers, on the page and in node alike.
export const M = 12, SYM = 64;
/** eight levels of unrest, by what the last two numbers of the row came to */
export const LV = new Uint8Array(256).map((_, m) => m === 0 ? 0 : m <= 3 ? 1 : m <= 8 ? 2 : m <= 16 ? 3 : m <= 27 ? 4 : m <= 42 ? 5 : m <= 60 ? 6 : 7);
class Rd {
  constructor(b, at) { this.u = b; this.p = at; }
  b() { return this.u[this.p++]; }
  v() { let r = 0, q = 0, x; do { x = this.u[this.p++]; r += (x & 127) * 2 ** q; q += 7; } while (x & 128); return r; }
}
/** one file: its header, and next() that gives the numbers in the order they were written */
export class Unpack {
  constructor(buf) {
    const u = this.u8 = new Uint8Array(buf), d = new DataView(u.buffer, u.byteOffset, u.byteLength); if (d.getUint32(0, true) !== 0x3150474d) throw new Error('not a pack');
    const [nh, nt, nw, nr] = [4, 8, 12, 16].map((o) => d.getUint32(o, true)); let o = 20; this.h = JSON.parse(new TextDecoder().decode(u.subarray(o, o + nh))); o += nh;
    const r = new Rd(u, o), K = r.v(), T = this.T = new Uint32Array(K << M); for (let k = 0; k < K; k++) { let c = 0, s = -1; for (let n = r.v(); n > 0; n--) { s += 1 + r.v(); const f = r.v(), b = (k << M) + c; for (let i = 0; i < f; i++) T[b + i] = (s | f << 6 | i << 19) >>> 0; c += f; } }
    this.map = u.subarray(r.p, o + nt); o += nt; this.w = new Uint16Array(u.slice(o, o + nw * 2).buffer); o += nw * 2; this.r = u.subarray(o, o + nr); o += nr; this.blob = o;
    this.x = this.w[0] << 16 | this.w[1]; this.wp = 2; this.rb = 0; this.rn = 0; this.rp = 0; this.c = 0; this.of = {};
  }
  /** n contexts of eight for a kind of number; the same name brings the same ones again */
  ctx(k, n = 1) { if (k in this.of) return this.of[k]; const c = this.of[k] = this.c; this.c += n * 8; return c; }
  tok(c) { const e = this.T[(this.map[c] << M) + (this.x & 4095)]; let x = Math.imul(e >>> 6 & 8191, this.x >>> M) + (e >>> 19); if (x < 32768) x = x << 16 | this.w[this.wp++]; this.x = x; return e & 63; }
  bits(n) { while (this.rn < n) { this.rb |= this.r[this.rp++] << this.rn; this.rn += 8; } const v = this.rb & (1 << n) - 1; this.rb >>>= n; this.rn -= n; return v; }
  num(t) { if (t < 16) return t; const n = (t - 16 >> 1) + 4, lo = n - 1; return ((2 | t & 1) << lo | (lo > 16 ? this.bits(16) | this.bits(lo - 16) << 16 : this.bits(lo))) >>> 0; }
  /** a plain row of n signed numbers, each told as the step from the last (d) or by itself */
  row(n, d, k) { const c = this.ctx(k), o = new Int32Array(n); let a = 0, b = 0, l = 0; for (let i = 0; i < n; i++) { const t = this.tok(c + LV[a * 2 + b]), z = this.num(t); b = a; a = t; const v = z >>> 1 ^ -(z & 1); l = o[i] = d ? l + v : v; } return o; }
}

// ---- which vertex follows which: the triangles, each hung on an edge of one of the last sixteen
/** walks the triangles; gives the index list and, for every vertex, the three it is foretold from (or -1) */
export function weave(R, nt, nv, u) {
  const I = nv > 65535 ? new Uint32Array(nt * 3) : new Uint16Array(nt * 3), P = new Int32Array(nv * 3).fill(-1), ea = new Int32Array(16), eb = new Int32Array(16), eo = new Int32Array(16), vf = new Int32Array(16); let en = 0, vn = 0, hi = 0, last = 0, kind = 0;
  const ce = R.ctx(u + 'e'), cv = R.ctx(u + 'v', 2), cx = R.ctx(u + 'x'); let xa = 0;
  const vert = (k) => { const t = R.tok(cv + k); if (t === 0) { vf[vn++ & 15] = hi; return hi++; } if (t < 17) return vf[vn - t & 15]; const q = R.tok(cx + LV[xa * 3]), v = hi - 1 - R.num(q); xa = q; vf[vn++ & 15] = v; return v; };
  const edge = (a, b, o) => { const e = en++ & 15; ea[e] = a; eb[e] = b; eo[e] = o; };
  for (let i = 0, k = 0; i < nt; i++, k += 3) {
    const t = R.tok(ce + kind); let a, b, c;
    if (t < 16) { const e = en - 1 - t & 15; a = ea[e]; b = eb[e]; const h = hi; c = vert(t === 0 ? 0 : t < 3 ? 1 : 2); if (c === h) { P[c * 3] = a; P[c * 3 + 1] = b; P[c * 3 + 2] = eo[e]; } kind = t === 0 ? 0 : t === 1 ? 1 : t < 4 ? 2 : 3; if (c === h) kind += 4; }
    else { let h = hi; a = vert(8); if (a === h) P[a * 3] = a - 1; h = hi; b = vert(9); if (b === h) P[b * 3] = a; h = hi; c = vert(10); if (c === h) { P[c * 3] = b; P[c * 3 + 1] = a; } edge(b, a, c); kind = 3; }
    edge(c, b, a); edge(a, c, b); I[k] = a; I[k + 1] = b; I[k + 2] = c;
  }
  return { I, P };
}
const S0 = (x) => x < 0 ? -1 : 1;
/** the way the ground lies at each vertex by the triangles round it, folded flat, in steps of 1/s */
export function lie(I, p, st, n, s) {
  const v = new Float64Array(n * 3), o = new Int32Array(n * 2); for (let i = 0; i < I.length; i += 3) { const a = I[i] * st, b = I[i + 1] * st, c = I[i + 2] * st, ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2], wx = p[c] - p[a], wy = p[c + 1] - p[a + 1], wz = p[c + 2] - p[a + 2], x = uy * wz - uz * wy, y = uz * wx - ux * wz, z = ux * wy - uy * wx; for (let k = 0; k < 3; k++) { const q = I[i + k] * 3; v[q] += x; v[q + 1] += y; v[q + 2] += z; } }
  for (let i = 0; i < n; i++) fold(v[i * 3], v[i * 3 + 1], v[i * 3 + 2], s, o, i * 2); return o;
}
export function fold(x, y, z, s, o, i) { const l = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; let u = x / l, w = z / l; if (y < 0) { const q = (1 - Math.abs(w)) * S0(u); w = (1 - Math.abs(u)) * S0(w); u = q; } o[i] = Math.round(u * s); o[i + 1] = Math.round(w * s); }
/** foretelling: 0 the fourth corner of the leaf, 1 between the two of the edge, 2 as the first of them, 3 the way the triangles lie */
export function foretell(way, P, i, o, c, j, g) {
  if (way === 3) return g[i * 2 + j]; const a = P[i * 3]; if (a < 0) return 0; const b = P[i * 3 + 1], x = o[a * c + j]; if (b < 0 || way === 2) return x; const d = P[i * 3 + 2]; if (d < 0) return way === 1 ? x + o[b * c + j] >> 1 : x; return way === 0 ? x + o[b * c + j] - o[d * c + j] : x + o[b * c + j] >> 1;
}
export function numbers(R, n, c, way, P, g, u, C) {                 // the busiest loop of all: everything it touches is held in its own hands
  const o = new Int32Array(n * c), A = new Int32Array(c), B = new Int32Array(c), cs = R.ctx(u, c * 3), T = R.T, map = R.map, W = R.w, r8 = R.r; let x = R.x, wp = R.wp, rb = R.rb, rn = R.rn, rp = R.rp;
  const nc = C.length; for (let i = 0, q = 0; i < n; i++, q += 3) {
    const a = P[q], b = P[q + 1], d = P[q + 2], k = cs + (d >= 0 ? 0 : b >= 0 ? 8 : 16), m = way === 3 ? 4 : a < 0 ? 0 : b < 0 || way === 2 ? 1 : d < 0 ? way === 1 ? 2 : 1 : way === 0 ? 3 : 2, ka = a * c, kb = b * c, kd = d * c;
    for (let f = 0; f < nc; f++) {
      const j = C[f], p = i * c + j, e = T[(map[k + j * 24 + LV[A[j] * 2 + B[j]]] << M) + (x & 4095)], t = e & 63; x = Math.imul(e >>> 6 & 8191, x >>> M) + (e >>> 19); if (x < 32768) x = x << 16 | W[wp++]; let z = t;
      if (t > 15) { const lo = (t - 16 >> 1) + 3; let l = lo, v = 0, h = 0; if (l > 16) { while (rn < 16) { rb |= r8[rp++] << rn; rn += 8; } v = rb & 65535; rb >>>= 16; rn -= 16; l -= 16; h = 16; } while (rn < l) { rb |= r8[rp++] << rn; rn += 8; } v |= (rb & (1 << l) - 1) << h; rb >>>= l; rn -= l; z = ((2 | t & 1) << lo | v) >>> 0; }
      B[j] = A[j]; A[j] = t; const w = z >>> 1 ^ -(z & 1);
      o[p] = w + (m === 3 ? o[ka + j] + o[kb + j] - o[kd + j] : m === 1 ? o[ka + j] : m === 2 ? o[ka + j] + o[kb + j] >> 1 : m === 4 ? g[i * 2 + j] : 0);
    }
  }
  R.x = x; R.wp = wp; R.rb = rb; R.rn = rn; R.rp = rp; return o;
}
const HALF = {}, F1 = new Float32Array(1), U1 = new Uint32Array(F1.buffer), half = (v) => { F1[0] = v; const x = U1[0], e = (x >>> 23 & 255) - 112; return x >>> 16 & 32768 | (e <= 0 ? Math.round(Math.abs(F1[0]) * 16777216) : (x & 8388607) + 4096 + (e << 23) >>> 13); };
/** every way a normal can face, laid out once */
const UN = {}; function unfold(st) { const N = 2 * st + 1, a = new Int8Array(N * N * 4); for (let i = 0; i < N * N; i++) { let x = ((i / N | 0) - st) / st, z = (i % N - st) / st, y = 1 - Math.abs(x) - Math.abs(z); if (y < 0) { const t = (1 - Math.abs(z)) * S0(x); z = (1 - Math.abs(x)) * S0(z); x = t; } const l = 127 / Math.sqrt(x * x + y * y + z * z); a[i * 4] = Math.round(x * l); a[i * 4 + 1] = Math.round(y * l); a[i * 4 + 2] = Math.round(z * l); } return new Int32Array(a.buffer); }
/** a shape: q = [id, family, vertices, triangles, [low corners in steps]], a = what the family's vertices carry: [[name, parts, way of foretelling, how it is kept, step(s)]] */
export function shape(R, q, kin, u) {
  const [id, , n, nt, los] = q, { I, P } = weave(R, nt, n, u), at = {}, out = { id, i: I, at }; let pos = null;
  for (let ai = 0; ai < kin.length; ai++) { const [name, c, how, st] = kin[ai], [w0, ...lo] = los[ai], way = w0 & 7, two = how === 'n' || how === 'o';
    const o = numbers(R, n, two ? 2 : c, way, P, way === 3 ? lie(I, pos, 3, n, st) : null, u + name, Array.from({ length: two ? 2 : c }, (_, j) => j).filter((j) => !(w0 >> 3 + j & 1))); if (name === 'position') pos = o;
    if (how === 'n') { const N = 2 * st + 1, r = new Int32Array(n), L = UN[st] ||= unfold(st); for (let i = 0; i < n; i++) r[i] = L[(o[i * 2] + st) * N + o[i * 2 + 1] + st]; at[name] = [new Int8Array(r.buffer), 4, 1]; continue; }
    if (how === 'o') { const a = new Int16Array(n * 2), k = 32767 / st; for (let i = 0; i < n * 2; i++) a[i] = Math.round(o[i] * k); at[name] = [a, 2, 1]; continue; }
    const w = how === 'f' ? c : how === 'h' || how === 's' ? c + (c & 1) : 4, a = new (how === 'f' ? Float32Array : how === 'b' ? Uint8Array : Uint16Array)(n * w), k = how === 'b' ? 255 : how === 's' ? 65535 : 1; if (name === 'position') { [out.s, out.b] = ball(o, n, lo, st); }
    for (let j = 0; j < c; j++) {
      const s = (st[j] ?? st) * k, l = lo[j]; if (how === 'u') { for (let i = 0; i < n; i++) a[i * w + j] = o[i * c + j]; continue; } if (how === 'f') { for (let i = 0; i < n; i++) a[i * w + j] = (o[i * c + j] + l) * s; continue; }
      if (how === 'h') { const L = HALF[s] ||= new Int32Array(65536); for (let i = 0, p = j, r = j; i < n; i++, p += c, r += w) { const v = o[p] + l, k = v + 32768 & 65535; let h = L[k]; if (h === 0 || k !== v + 32768) h = L[k] = half(v * s) + 1; a[r] = h - 1; } }          // the same few steps come again and again: each is worked out once
      else for (let i = 0, p = j, r = j; i < n; i++, p += c, r += w) a[r] = (o[p] + l) * s + .5;
    }
    if (how === 'u') { out.lo = lo.map((l, j) => l * (st[j] ?? st)); out.st = lo.map((_, j) => st[j] ?? st); } at[name] = [a, w, how === 'h' || how === 'f' ? 0 : 1, how === 'h' ? 1 : 0]; }
  return out;
}
/** the ball round a shape, middle and radius, and its box */
function ball(o, n, lo, st) { const a = [1e9, 1e9, 1e9], b = [-1e9, -1e9, -1e9]; for (let i = 0; i < n * 3; i++) { const j = i % 3, v = o[i]; if (v < a[j]) a[j] = v; if (v > b[j]) b[j] = v; } const m = a.map((v, j) => (v + b[j]) / 2), s = m.map((_, j) => st[j] ?? st); let r = 0; for (let i = 0; i < n; i++) { const x = (o[i * 3] - m[0]) * s[0], y = (o[i * 3 + 1] - m[1]) * s[1], z = (o[i * 3 + 2] - m[2]) * s[2]; r = Math.max(r, x * x + y * y + z * z); } return [[...m.map((v, j) => (v + lo[j]) * s[j]), Math.sqrt(r)], [...a, ...b].map((v, i) => (v + lo[i % 3]) * s[i % 3])]; }
// ---- the height of the land: a square of numbers, each foretold from the ones to the left and above
export const near = (l, t, d, r, ll, tt) => { const e = l + t - d, f = l + (r - t) , g = (Math.abs(l - ll) + Math.abs(l - d) + Math.abs(t - r)) , h = (Math.abs(t - tt) + Math.abs(t - d) + Math.abs(l - d)); return Math.abs(l - d) + Math.abs(t - d) < 3 ? e : (e * 2 + f + (g < h ? 2 * l - ll : 2 * t - tt)) >> 2; };
export const unrest = (a) => 31 - Math.clz32(a * a + (a >> 1) + 1 | 0);
export function field(R, n, q) {
  const o = new Float32Array(n * n), cs = R.ctx('field' + q, 3), m = n + 4, T = R.T, map = R.map, W = R.w; let v = new Int32Array(m), t = new Int32Array(m), tt = new Int32Array(m), e = new Int32Array(m), f = new Int32Array(m), y = R.x, wp = R.wp;
  for (let j = 0, k = 0; j < n; j++) {
    for (let i = 0; i < n; i++, k++) {
      const x = i + 2; let p; if (!j) p = i ? v[x - 1] : 0; else if (!i) p = t[x]; else { const l = v[x - 1], u = t[x], d = t[x - 1], b = l + u - d; p = Math.abs(l - d) + Math.abs(u - d) < 3 ? b : near(l, u, d, i < n - 1 ? t[x + 1] : u, i > 1 ? v[x - 2] : l, j > 1 ? tt[x] : u); }
      const h = T[(map[cs + Math.min(23, unrest(2 * e[x - 1] + 2 * f[x] + f[x - 1] + f[x + 1] + e[x - 2]))] << M) + (y & 4095)], s = h & 63; y = Math.imul(h >>> 6 & 8191, y >>> M) + (h >>> 19); if (y < 32768) y = y << 16 | W[wp++]; const z = R.num(s); e[x] = z > 509 ? 255 : z + 1 >> 1; v[x] = p + (z >>> 1 ^ -(z & 1)); o[k] = v[x] * q;
    }
    const w = tt; tt = t; t = v; v = w; const g = f; f = e; e = g; e[0] = e[1] = 0; f[n + 2] = 0;
  }
  R.x = y; R.wp = wp; return o;
}
// ---- lists of things: every measure of them a row of its own
export function list(R, q) { const id = q.id;
  const cols = q.c.map(([d, s, w], i_) => { const r = R.row(q.n, d, id + '.' + i_); return w ? Array.from(r, (i) => w[i]) : Array.from(r, (i) => +(i * s).toFixed(5)); }), out = new Array(q.n);
  const put = (t, i) => typeof t === 'number' ? cols[t][i] : Array.isArray(t) ? t.map((e) => put(e, i)) : Object.fromEntries(Object.entries(t).map(([k, e]) => [k, put(e, i)]));
  for (let i = 0; i < q.n; i++) out[i] = put(q.t, i); return out;
}
/** everything in the file, and what of it must be handed over rather than copied */
export function unpack(buf) {
  const R = new Unpack(buf), h = R.h, give = [], res = { h, geos: [], lists: {}, fields: [], blobs: [] };
  for (const q of h.geos || []) { const f = h.kin[q[1]], g = shape(R, q, f[1], f[0]); res.geos.push(g); give.push(g.i.buffer); for (const k in g.at) give.push(g.at[k][0].buffer); }
  for (const q of h.lists || []) res.lists[q.id] = list(R, q); for (const [n, q] of h.fields || []) { const f = field(R, n, q); res.fields.push(f); give.push(f.buffer); }
  if (h.parts) { const g = res.geos[0], p = g.at.position[0]; g.parts = h.parts.map(([s, n]) => { const a = [65535, 65535, 65535], b = [0, 0, 0]; for (let i = s; i < s + n; i++) for (let j = 0, v = g.i[i] * 4; j < 3; j++) { const x = p[v + j]; if (x < a[j]) a[j] = x; if (x > b[j]) b[j] = x; } return [s, n, a, b]; }); }       // the boxes the pieces are culled by
  let o = R.blob; for (const l of h.blobs || []) { const b = R.u8.slice(o, o + l); res.blobs.push(b); give.push(b.buffer); o += l; } delete h.geos; delete h.lists; return [res, give];
}
