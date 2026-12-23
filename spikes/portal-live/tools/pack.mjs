// node tools/pack.mjs : from what the baker left (geo/world*.bk, geo/crag*.bin) to what the page is served (geo/p/*.bin and
// js/files.js, the list of names with the mark of their contents, so that every file may be kept for ever). Needs nothing but node.
import { readFileSync, writeFileSync, mkdirSync, readdirSync, unlinkSync, existsSync } from 'node:fs'; import { gunzipSync } from 'node:zlib'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url'; import { setPriority } from 'node:os';
import { MeshoptDecoder as D } from '../js/lib/meshopt_decoder.js'; import { Pack, putShape } from './enc.mjs'; import { unpack, fold } from '../js/unpack.js'; import { mark, files } from './files.mjs'; setPriority(10); await D.ready;
const R = join(dirname(fileURLToPath(import.meta.url)), '..'), G = join(R, 'geo'), O = join(G, 'p'); mkdirSync(O, { recursive: true });
const TA = { Float32Array, Uint32Array, Uint16Array, Uint8Array, Int8Array, Int16Array, Int32Array };
/** the baker's file, laid open */
function bk(f) {
  const b = gunzipSync(readFileSync(join(G, f))), n = b.readUInt32LE(0), h = JSON.parse(b.subarray(4, 4 + n)), at = 4 + n + (8 - (4 + n) % 8) % 8, raw = (i) => { const [o, l] = h.bufs[i], s = b.byteOffset + at + o; return new Uint8Array(b.buffer.slice(s, s + l)); };
  const geo = (i) => { const q = h.geos[i], g = { n: q.n, a: {} };
    for (const a of q.a) { const u = new Uint8Array(q.n * a.z); D.decodeVertexBuffer(u, q.n, a.z, raw(a.b)); let get; if (a.k === 'n') { const s = new Int8Array(u.buffer); get = (v, j) => s[v * 4 + j] / 127; } else if (a.k === 'q') { const s = new Uint16Array(u.buffer), st = a.z / 2; get = (v, j) => a.lo[j] + s[v * st + j] * a.m[j]; } else { const s = new TA[a.k](u.buffer), st = a.z / s.BYTES_PER_ELEMENT, k = a.nm ? 1 / (2 ** (8 * s.BYTES_PER_ELEMENT) - 1) : 1; get = (v, j) => s[v * st + j] * k; } g.a[a.name] = { c: a.c, nm: a.nm, get }; }
    const w = q.n > 65535 ? 4 : 2, u = new Uint8Array(q.ic * w); D.decodeIndexBuffer(u, q.ic, w, raw(q.i)); g.i = w === 4 ? new Uint32Array(u.buffer) : new Uint16Array(u.buffer); return g; };
  return { h, raw, geo };
}
const span = (get, n, c) => { let a = 1e30, b = -1e30, w = 0; for (let j = 0; j < c; j++) { let p = 1e30, q = -1e30; for (let v = 0; v < n; v++) { const x = get(v, j); if (x < p) p = x; if (x > q) q = x; } a = Math.min(a, p); b = Math.max(b, q); w = Math.max(w, q - p); } return [a, b, w]; };
// how finely each thing is told. Places: a part of the size of the thing, a millimetre at the least; what is one of a kind and great stays in whole floats
const GREAT = /^(gorge|cliff|giant_)/; const place = (u, w) => { let s = .001; while (s < .008 && s * 2048 < w) s *= 2; return GREAT.test(u) ? Math.max(s, .008) : s; };
function kinds(g, u, low) {
  const [, , w] = span(g.a.position.get, g.n, 3), P = [], first = (a) => a === 'position' ? 0 : 1;
  for (const name of Object.keys(g.a).sort((a, b) => first(a) - first(b))) { const a = g.a[name], [lo, hi, wd] = span(a.get, g.n, a.c), s = { name, c: a.c, get: a.get };
    if (name === 'normal') P.push({ ...s, how: 'n', step: 63, fold: (v, st, o, i) => fold(a.get(v, 0), a.get(v, 1), a.get(v, 2), st, o, i) });
    else if (name === 'position') P.push({ ...s, how: GREAT.test(u) || w > 40 ? 'f' : 'h', step: place(u, w) * (low ? 2 : 1) });
    else if (name === 'uv') { const S = 2 ** Math.max(0, Math.ceil(Math.log2(Math.max(hi, -lo) / 1.0001))); P.push({ ...s, how: lo >= 0 && hi <= 1 ? 's' : S > 8 ? 'f' : 'h', step: 1 / 2048 }); }
    else if (name === 'box') P.push({ ...s, how: 'f', step: 1 / 4096 });
    else if (lo >= 0 && hi <= 1) P.push({ ...s, how: 'b', step: 1 / (name === 'ex' ? 85 : 51) }); else P.push({ ...s, how: 'h', step: wd > 30 ? 1 / 128 : 1 / 64 }); }
  return P;
}
class File {
  constructor() { this.E = new Pack(); this.h = { kin: [], geos: [], lists: [], fields: [] }; this.kin = new Map(); this.blobs = []; this.cost = {}; }
  geo(g, id, u, P) { const sig = u + JSON.stringify(P.map((p) => [p.name, p.c, p.how, p.step])); let f = this.kin.get(sig); if (f === undefined) { f = this.h.kin.push([u + '.', P.map((p) => [p.name, p.c, p.how, p.step])]) - 1; this.kin.set(sig, f); } const { q, cost } = putShape(this.E, g.i, g.n, P, id, f, u + '.'); this.h.geos.push(q); for (const k in cost) this.cost[u + ' ' + k] = (this.cost[u + ' ' + k] || 0) + cost[k]; return q; }
  seal() { const u = this.E.seal(this.h, this.blobs); return u; }
}
// ---- lists of like things: every measure becomes a row
const STEP = { x: .01, y: .01, z: .01, r: .002, a: .002, b: .002, s: .002, t: .002 };
function shapeOf(v, path, cols) { if (typeof v === 'number' || typeof v === 'string') { cols.push(path); return cols.length - 1; } if (Array.isArray(v)) return v.map((e, i) => shapeOf(e, [...path, i], cols)); if (v && typeof v === 'object') { if ('$g' in v || '$t' in v || '$v' in v || '$m' in v) throw 0; return Object.fromEntries(Object.keys(v).map((k) => [k, shapeOf(v[k], [...path, k], cols)])); } throw 0; }
const sig = (v) => typeof v === 'number' ? '#' : typeof v === 'string' ? '$' : Array.isArray(v) ? '[' + v.map(sig) + ']' : v && typeof v === 'object' ? '{' + Object.keys(v).map((k) => k + sig(v[k])) + '}' : '?';
function lists(v, F, id, path = '') {
  if (Array.isArray(v)) { if (v.length > 24 && v.every((e) => typeof e === 'object' && e && sig(e) === sig(v[0]))) try { const c = [], t = shapeOf(v[0], [], c), at = (e, p) => p.reduce((a, k) => a[k], e); const cols = c.map((p) => v.map((e) => at(e, p))), q = { id: F.h.lists.length, n: v.length, t, c: [] }; cols.forEach((l, i) => { let ints, s = 0, w; if (typeof l[0] === 'string') { w = [...new Set(l)]; ints = l.map((e) => w.indexOf(e)); } else { const k = c[i].at(-1); s = STEP[k] ?? (l.every(Number.isInteger) ? 1 : .005); ints = l.map((e) => Math.round(e / s)); } const cost = (d) => { let r = 0, p = 0; for (const e of ints) { r += Math.log2(1 + Math.abs(d ? e - p : e)); p = e; } return r; }, d = cost(1) < cost(0) ? 1 : 0; F.E.row(ints, d, q.id + '.' + i); q.c.push(w ? [d, 0, w] : [d, s]); }); F.h.lists.push(q); return { $l: q.id }; } catch (e) { if (e !== 0) throw e; } return v.map((e, i) => lists(e, F, id, path)); }
  if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, e]) => [k, lists(e, F, id, path + '.' + k)])); return typeof v === 'number' ? +v.toPrecision(5) : v;
}
const made = {}, note = (name, u, F) => { const h = mark(u), f = `${name}.${h}.bin`; writeFileSync(join(O, f), u); made[name] = [`geo/p/${f}`, u.length]; console.log(name.padEnd(12), String(u.length).padStart(9), JSON.stringify(F.E.info)); if (process.argv.includes('-v')) console.log('   ', Object.entries(F.cost).sort((a, b) => b[1] - a[1]).slice(0, 16).map(([k, v]) => `${k}:${Math.round(v / 1000)}k`).join(' ')); };
/** the late set: shapes that are not drawn from the summit are told by geo/first.json, written by a visit to the page */
const first = (() => { try { return JSON.parse(readFileSync(join(G, 'first.json'), 'utf8')); } catch { return {}; } })();
for (const [tier, src] of [['', 'world.bk'], ['_low', 'world_low.bk']]) {
  const B = bk(src), low = !!tier, who = {}; const walk = (v, k) => { if (Array.isArray(v)) v.forEach((x) => walk(x, k)); else if (v && typeof v === 'object') { if ('$g' in v) who[v.$g] ??= k.split('#')[0]; else for (const e in v) walk(v[e], k); } }; for (const k in B.h.items) walk(B.h.items[k], k);
  // the land by itself, a map to a file
  B.h.items['land#1'].forEach(({ q, u }, i) => { const a = B.raw(u.$t && u.b), N = a.length / 2, n = Math.sqrt(N), v = new Int32Array(N); for (let j = 0, k = 0; j < n; j++) for (let e = 0; e < n; e++, k++) { const z = a[k] | a[k + N] << 8, d = z & 1 ? -(z + 1 >> 1) : z >> 1; v[k] = d + (j && e ? v[k - 1] + v[k - n] - v[k - n - 1] : e ? v[k - 1] : j ? v[k - n] : 0); } const F = new File(); F.E.field(v, n, q); F.h.fields.push([n, q]); note('land' + i + tier, F.seal(), F); });
  const it = { ...B.h.items }; delete it['land#1']; for (const k of ['gorge#1', 'cliff#1']) it[k] = { ...it[k], tops: [] };          // only the baker asks where the trees may stand
  const F = [new File(), new File(), new File(), new File()], far = it['far#1']; delete it['far#1']; if (far) far.$p.slice(0, 1).concat(far.$p[2]).forEach((i, k) => writeFileSync(join(G, `far${tier}_${'ca'[k]}.webp`), B.raw(i)));     // the pictures of the far trees: tex.mjs makes one of them
  const late = {}, kin = (v) => { if (Array.isArray(v)) v.forEach(kin); else if (v && typeof v === 'object') { if (Array.isArray(v.lod)) v.lod.forEach((l, k) => l.forEach((p, j) => { const o = (v.lod[k + 1] || [])[j]; if (o && p.geo?.$g !== undefined && o.geo && o.mat?.$m === p.mat?.$m) if (o.geo.$g !== p.geo.$g) late[p.geo.$g] ??= o.geo.$g; })); else for (const e in v) kin(v[e]); } }; kin(it); const set = new Set(first[src] || []), n = B.h.geos.length, there = (i) => { for (let k = 0, j = late[i]; k < 6 && j !== undefined; k++, j = late[j]) if (set.has(j) || !(j in late)) return j; }, stand = {}, big = (i) => /^(ever|leaf|litter)$/.test(who[i]);
  for (let i = 0; i < n; i++) { const g = B.geo(i), u = who[i], L = set.size && !set.has(i) && there(i) !== undefined; if (L) stand[i] = there(i); F[L ? 3 : big(i) ? 1 : /^(props|hall)$/.test(u) ? 2 : 0].geo(g, i, u, kinds(g, u, low)); }
F[0].h.items = Object.fromEntries(Object.entries(it).map(([k, v]) => [k, lists(v, F[0], k)])); F[0].h.late = stand;
  F.forEach((f, i) => { if (f.h.geos.length) note(['stone', 'wood', 'props', 'late'][i] + tier, f.seal(), f); });
}
for (const name of ['crag', 'crag_far', 'crag_lo', 'crag_far_lo']) {
  const b = new Uint8Array(readFileSync(join(G, name + '.bin'))).buffer, h = new DataView(b), [nv, ni, nc, nb] = [0, 4, 8, 12].map((o) => h.getUint32(o, true)), f = (o) => h.getFloat32(o, true), lo = [16, 20, 24].map(f), sc = [28, 32, 36].map(f); let o = 40 + nc * 32;
  const u = new Uint16Array(b.slice(o, o + nv * 6)); o += nv * 6; const m = new Int16Array(b.slice(o, o + nv * 4)); o += nv * 4; const e = new Uint8Array(b, o, nv * 4); o += nv * 4; const s = new Uint8Array(b, o, nb), I = new Uint32Array(ni); for (let i = 0, k = 0, hi = 0; i < ni; i++) { let v = s[k++], r = v & 127, q = 7; while (v & 128) { v = s[k++]; r |= (v & 127) << q; q += 7; } const x = hi - r; I[i] = x; if (r === 0) hi++; }
  const far = /far/.test(name), st = far ? [.16, .08, .16] : [.05, .025, .05], F = new File(); F.h.parts = Array.from({ length: nc }, (_, c) => [h.getUint32(40 + c * 32, true), h.getUint32(44 + c * 32, true)]);
  F.geo({ i: I, n: nv }, 0, 'crag', [{ name: 'position', c: 3, how: 'u', step: st, get: (v, j) => lo[j] + u[v * 3 + j] * sc[j] }, { name: 'on', c: 2, how: 'o', step: 127, fold: (v, q, a, i) => { a[i] = Math.round(m[v * 2] / 32767 * q); a[i + 1] = Math.round(m[v * 2 + 1] / 32767 * q); } }, { name: 'ga', c: 4, how: 'b', step: 1 / 51, get: (v, j) => e[v * 4 + j] / 255 }]); if (F.h.geos[0][3] * 3 !== ni) console.log('  dropped', ni / 3 - F.h.geos[0][3], 'flat triangles'); note(name, F.seal(), F);
}
// the thin shapes for what stands far away (tools/far.html, js/world/lod.js) go as they are, only under a name of their own
if (existsSync(join(G, 'far.bk'))) { const u = readFileSync(join(G, 'far.bk')), f = `far.${mark(u)}.bin`; writeFileSync(join(O, f), u); made.far = [`geo/p/${f}`, u.length]; }
const keep = new Set(Object.values(made).map(([f]) => f.split('/').pop())); for (const f of readdirSync(O)) if (!keep.has(f)) unlinkSync(join(O, f));
writeFileSync(join(G, 'p.json'), JSON.stringify(made)); files(R); let t = 0; for (const f of keep) { const b = readFileSync(join(O, f)), a = performance.now(); if (f.startsWith('far.')) continue; unpack(new Uint8Array(b).buffer); const d = performance.now() - a; t += d; console.log('  unpacked', f, Math.round(d), 'ms'); }
