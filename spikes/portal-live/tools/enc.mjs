// The writing half of js/unpack.js: numbers to an rANS stream whose tables are shared between the kinds of number that behave alike.
import { M, LV, near, unrest, foretell, lie } from '../js/unpack.js';
const token = (z) => { if (z < 16) return [z, 0, 0]; const n = 31 - Math.clz32(z), lo = n - 1; return [16 + (n - 4) * 2 + (z >>> lo & 1), lo, z & (2 ** lo - 1)]; };
const zig = (v) => v < 0 ? -v * 2 - 1 : v * 2;
export class Pack {
  constructor() { this.t = []; this.k = []; this.c = 0; this.rb = 0n; this.rn = 0; this.r = []; this.cur = 0; this.of = {}; }
  ctx(k, n = 1) { if (k in this.of) return this.of[k]; const c = this.of[k] = this.c; this.c += n * 8; return c; }
  bits(v, n) { for (let i = 0; i < n; i++) { this.cur |= (v >>> i & 1) << this.rn; if (++this.rn === 8) { this.r.push(this.cur); this.cur = 0; this.rn = 0; } } }
  sym(c, t) { this.k.push(c); this.t.push(t); return t; }
  num(c, z) { const [t, n, v] = token(z); this.sym(c, t); if (n) this.bits(v, n); return t; }
  row(a, d, k) { const c = this.ctx(k); let x = 0, y = 0, l = 0; for (const v of a) { const t = this.num(c + LV[x * 2 + y], zig(d ? v - l : v)); l = v; y = x; x = t; } }
  field(v, n, q) {
    const c = this.ctx('field' + q, 3), at = (i, j) => v[j * n + i]; let e = new Int32Array(n + 4), f = new Int32Array(n + 4);
    for (let j = 0; j < n; j++) { for (let i = 0; i < n; i++) { const x = i + 2; let p; if (!j) p = i ? at(i - 1, 0) : 0; else if (!i) p = at(0, j - 1); else { const l = at(i - 1, j), t = at(i, j - 1); p = near(l, t, at(i - 1, j - 1), i < n - 1 ? at(i + 1, j - 1) : t, i > 1 ? at(i - 2, j) : l, j > 1 ? at(i, j - 2) : t); }
      const z = zig(at(i, j) - p); this.num(c + Math.min(23, unrest(2 * e[x - 1] + 2 * f[x] + f[x - 1] + f[x + 1] + e[x - 2])), z); e[x] = Math.min(z + 1 >> 1, 255); } const g = f; f = e; e = g; e[0] = e[1] = 0; f[n + 2] = 0; }
  }
  /** I: the triangles, renamed here so that every vertex comes first in the order it is met. gives { I, old, P } */
  weave(I0, nv0, u) {
    const nt = I0.length / 3, name = new Int32Array(nv0).fill(-1), old = [], I = new Uint32Array(nt * 3), ea = new Int32Array(16), eb = new Int32Array(16), eo = new Int32Array(16), vf = new Int32Array(16).fill(-1), P = []; let en = 0, vn = 0, hi = 0, kind = 0, xa = 0; const ce = this.ctx(u + 'e'), cv = this.ctx(u + 'v', 2), cx = this.ctx(u + 'x');
    const vert = (k, v) => { if (name[v] < 0) { name[v] = hi; old.push(v); P.push(-1, -1, -1); this.sym(cv + k, 0); vf[vn++ & 15] = hi; return hi++; } const w = name[v]; for (let t = 1; t < 17 && t <= vn; t++) if (vf[vn - t & 15] === w) { this.sym(cv + k, t); return w; } this.sym(cv + k, 17); xa = this.num(cx + LV[xa * 3], hi - 1 - w); vf[vn++ & 15] = w; return w; };
    const edge = (a, b, o) => { const e = en++ & 15; ea[e] = a; eb[e] = b; eo[e] = o; };
    for (let i = 0; i < nt; i++) {
      const q = [I0[i * 3], I0[i * 3 + 1], I0[i * 3 + 2]], m = q.map((v) => name[v]); let bt = 16, br = 0; for (let r = 0; r < 3; r++) { const a = m[r], b = m[(r + 1) % 3]; if (a < 0 || b < 0) continue; for (let t = 0; t < Math.min(16, en); t++) { const e = en - 1 - t & 15; if (ea[e] === a && eb[e] === b) { if (t < bt) { bt = t; br = r; } break; } } }
      this.sym(ce + kind, bt); let a, b, c; if (bt < 16) { const e = en - 1 - bt & 15; a = ea[e]; b = eb[e]; const h = hi; c = vert(bt === 0 ? 0 : bt < 3 ? 1 : 2, q[(br + 2) % 3]); if (c === h) { P[c * 3] = a; P[c * 3 + 1] = b; P[c * 3 + 2] = eo[e]; } kind = bt === 0 ? 0 : bt === 1 ? 1 : bt < 4 ? 2 : 3; if (c === h) kind += 4; }
      else { let h = hi; a = vert(8, q[0]); if (a === h) P[a * 3] = a - 1; h = hi; b = vert(9, q[1]); if (b === h) P[b * 3] = a; h = hi; c = vert(10, q[2]); if (c === h) { P[c * 3] = b; P[c * 3 + 1] = a; } edge(b, a, c); kind = 3; }
      edge(c, b, a); edge(a, c, b); I.set([a, b, c], i * 3);
    }
    return { I, old, P: Int32Array.from(P), n: hi };
  }
  /** o: whole numbers in the order of weave; the way of foretelling that costs least is found by trying */
  numbers(o, n, c, P, ways, g, u) {
    const C = []; let still = 0; for (let j = 0; j < c; j++) { let k = 1; for (let i = 0; i < n && k; i++) if (o[i * c + j]) k = 0; if (k) still |= 8 << j; else C.push(j); }       // a part that is the same all over is told by its low corner alone
    let best = 1e18, way = 0; for (const w of ways) { let s = 0; const H = new Map(); for (let i = 0; i < n; i++) { const k = P[i * 3 + 2] >= 0 ? 0 : P[i * 3 + 1] >= 0 ? 1 : 2; for (let j = 0; j < c; j++) { const [t, b] = token(zig(o[i * c + j] - foretell(w, P, i, o, c, j, g))); s += b; const q = (j * 3 + k) * 64 + t; H.set(q, (H.get(q) || 0) + 1); } } const T = {}; for (const [q, v] of H) T[q >> 6] = (T[q >> 6] || 0) + v; for (const [q, v] of H) s -= v * Math.log2(v / T[q >> 6]); if (s < best) { best = s; way = w; } }
    const cs = this.ctx(u, c * 3), A = new Int32Array(c), B = new Int32Array(c); for (let i = 0; i < n; i++) { const k = P[i * 3 + 2] >= 0 ? 0 : P[i * 3 + 1] >= 0 ? 8 : 16; for (const j of C) { const t = this.num(cs + j * 24 + k + LV[A[j] * 2 + B[j]], zig(o[i * c + j] - foretell(way, P, i, o, c, j, g))); B[j] = A[j]; A[j] = t; } } this.cost = best / 8; return way | still;
  }
  seal(head, blobs = []) {
    if (this.rn) this.r.push(this.cur); this.r.push(0, 0, 0, 0); const C = this.c, H = new Float64Array(C * 64); for (let i = 0; i < this.t.length; i++) H[this.k[i] * 64 + this.t[i]]++;
    // the kinds of number that behave alike share a table: begin with the busiest apart, then let each go where it costs least
    const tot = new Float64Array(C); for (let c = 0; c < C; c++) for (let s = 0; s < 64; s++) tot[c] += H[c * 64 + s]; const ord = [...tot.keys()].filter((c) => tot[c]).sort((a, b) => tot[b] - tot[a]); let K = Math.min(ord.length, +process.env.K || 40), map = new Uint8Array(C), D; const lg = () => { D = Array.from({ length: K }, () => new Float64Array(64)); for (const c of ord) for (let s = 0; s < 64; s++) D[map[c]][s] += H[c * 64 + s]; return D.map((d) => { const t = d.reduce((a, b) => a + b, 0); return d.map((v) => -Math.log2((v + .02) / (t + 1.28))); }); };
    // seeds: those worst served so far
    let L = []; const cost = (c, l) => { let r = 0; for (let s = 0; s < 64; s++) if (H[c * 64 + s]) r += H[c * 64 + s] * l[s]; return r; }, own = (c) => Array.from({ length: 64 }, (_, s) => -Math.log2((H[c * 64 + s] + .02) / (tot[c] + 1.28))); const bc = new Float64Array(C).fill(1e18); let nx = ord[0]; for (let k = 0; k < K; k++) { L.push(own(nx)); let w = -1, wi = nx; for (const c of ord) { const v = cost(c, L[k]); if (v < bc[c]) { bc[c] = v; map[c] = k; } const e = bc[c] - cost(c, own(c)); if (e > w) { w = e; wi = c; } } if (w < 120) { K = k + 1; break; } nx = wi; }
    for (let it = 0; it < 12; it++) { L = lg(); for (const c of ord) { let b = 1e18; for (let k = 0; k < K; k++) { const v = cost(c, L[k]); if (v < b) { b = v; map[c] = k; } } } } lg();
    const F = D.map((d) => { const t = d.reduce((a, b) => a + b, 0), N = 1 << M; if (!t) return Array.from({ length: 64 }, (_, i) => i ? 0 : N); const f = Array.from(d, (v) => v ? Math.max(1, Math.round(v / t * N)) : 0); let s = f.reduce((a, b) => a + b, 0); while (s !== N) { let b = -1, bv = 1e18; for (let i = 0; i < 64; i++) if (d[i] && (s < N || f[i] > 1)) { const v = s > N ? d[i] * Math.log2(f[i] / (f[i] - 1)) : -d[i] * Math.log2((f[i] + 1) / f[i]); if (v < bv) { bv = v; b = i; } } f[b] += s > N ? -1 : 1; s += s > N ? -1 : 1; } return f; }), U = F.map((f) => { let c = 0; return f.map((v) => { const r = c; c += v; return r; }); });
    const w = []; let x = 32768; for (let i = this.t.length - 1; i >= 0; i--) { const k = map[this.k[i]], f = F[k][this.t[i]], c = U[k][this.t[i]]; if (x >= f * 2 ** (31 - M)) { w.push(x & 65535); x >>>= 16; } x = (Math.floor(x / f) << M) + (x % f) + c; } w.push(x & 65535, x >>> 16); w.reverse();
    const tb = [], vi = (v) => { while (v > 127) { tb.push(v & 127 | 128); v >>>= 7; } tb.push(v); }; vi(K); for (const f of F) { vi(f.filter((v) => v).length); let s = -1; f.forEach((v, i) => { if (v) { vi(i - s - 1); vi(v); s = i; } }); }
    const T = [...tb, ...map.subarray(0, C)], h = new TextEncoder().encode(JSON.stringify({ ...head, ...(blobs.length ? { blobs: blobs.map((b) => b.length) } : {}) })), W = Uint16Array.from(w), n = 20 + h.length + T.length + W.length * 2 + this.r.length, u = new Uint8Array(n + blobs.reduce((a, b) => a + b.length, 0)), d = new DataView(u.buffer); [0x3150474d, h.length, T.length, W.length, this.r.length].forEach((v, i) => d.setUint32(i * 4, v, true)); let o = 20; u.set(h, o); o += h.length; u.set(T, o); o += T.length; u.set(new Uint8Array(W.buffer), o); o += W.length * 2; u.set(this.r, o); o += this.r.length; for (const b of blobs) { u.set(b, o); o += b.length; }
    this.info = { head: h.length, tables: T.length, words: W.length * 2, bits: this.r.length, K }; return u;
  }
}
/** a shape for the pack. a: [{ name, c, how, step, get(v, j) }] (normals come with fold); gives its line in the header */
export function putShape(E, I0, nv0, a, id, fam, u) {
  // whole numbers first; what has become the same is made one, triangles that fell flat are left out
  const V = a.map((q) => { const two = q.how === 'n' || q.how === 'o', c = two ? 2 : q.c, o = new Int32Array(nv0 * c); if (two) for (let i = 0; i < nv0; i++) q.fold(i, q.step, o, i * 2); else for (let j = 0; j < c; j++) { const s = q.step[j] ?? q.step; for (let i = 0; i < nv0; i++) o[i * c + j] = Math.round(q.get(i, j) / s); } return { ...q, c0: c, o }; });
  const same = new Map(), of = new Int32Array(nv0); for (let i = 0; i < nv0; i++) { let k = ''; for (const q of V) for (let j = 0; j < q.c0; j++) k += String.fromCharCode(q.o[i * q.c0 + j] & 65535, q.o[i * q.c0 + j] >> 16 & 65535); const w = same.get(k); if (w === undefined) { same.set(k, i); of[i] = i; } else of[i] = w; }
  const J = []; for (let i = 0; i < I0.length; i += 3) { const x = of[I0[i]], y = of[I0[i + 1]], z = of[I0[i + 2]]; if (x !== y && y !== z && x !== z) J.push(x, y, z); }
  const { I, old, P, n } = E.weave(J, nv0, u), los = []; let pos = null; const cost = {}; if (!n) return { q: [id, fam, 0, 0, a.map(() => [0, 0, 0, 0])], cost };
  for (const q of V) { const c = q.c0, o = new Int32Array(n * c), two = c !== q.c || q.how === 'o', lo = new Array(c).fill(0); for (let i = 0; i < n; i++) for (let j = 0; j < c; j++) o[i * c + j] = q.o[old[i] * c + j]; if (!two) { for (let j = 0; j < c; j++) { let m = 1e9; for (let i = 0; i < n; i++) m = Math.min(m, o[i * c + j]); lo[j] = m; for (let i = 0; i < n; i++) o[i * c + j] -= m; } } if (q.name === 'position') pos = o;
    los.push([E.numbers(o, n, c, P, two ? [1, 2, 0, 3] : [0, 1, 2], two ? lie(I, pos, 3, n, q.step) : null, u + q.name), ...(two ? [] : lo)]); cost[q.name] = E.cost; }
  return { q: [id, fam, n, I.length / 3, los], cost };
}
