// The baked world. Everything that code once shaped (cliffs, stones, trees, props, where each of them stands, the height
// of the land) is shaped once, by tools/bake.mjs, and kept in geo/world*.bk; the page only unpacks it. Open with ?make to
// shape it all anew, as the baker does.
import { T } from './common.js'; import { MeshoptDecoder as D } from './lib/meshopt_decoder.js';
export const B = { data: null, rec: null, n: {}, blobs: [] };
const TA = { Float32Array, Uint32Array, Uint16Array, Uint8Array, Int8Array, Int16Array, Int32Array };
export async function open(url) {
  if (new URLSearchParams(location.search).has('make')) { B.rec = { items: {}, geos: [], bufs: [new Uint8Array(0)] }; return false; }
  try { const r = await fetch(url); if (!r.ok) throw 0; const b = await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); await D.ready; const n = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))); B.data = h; B.buf = b; B.at = 4 + n + (8 - (4 + n) % 8) % 8; B.geo = []; return true; } catch (e) { console.warn('not baked', url); return false; }
}
const raw = B.raw = (i) => { const [o, l] = B.data.bufs[i]; return new Uint8Array(B.buf, B.at + o, l); };
function geom(i) {
  if (B.geo[i]) return B.geo[i]; const q = B.data.geos[i], g = B.geo[i] = new T.BufferGeometry();
  for (const a of q.a) { const n = q.n, c = a.c, u = new Uint8Array(n * a.z); D.decodeVertexBuffer(u, n, a.z, raw(a.b));
    if (a.k === 'n') g.setAttribute(a.name, new T.InterleavedBufferAttribute(new T.InterleavedBuffer(new Int8Array(u.buffer), 4), 3, 0, true));
    else if (a.k === 'q') { const s = new Uint16Array(u.buffer), st = a.z / 2, f = new Float32Array(n * c); for (let j = 0; j < c; j++) { const lo = a.lo[j], m = a.m[j]; for (let v = 0, p = j, o = j; v < n; v++, p += st, o += c) f[o] = lo + s[p] * m; } g.setAttribute(a.name, new T.BufferAttribute(f, c)); }
    else { const s = new TA[a.k](u.buffer), st = a.z / s.BYTES_PER_ELEMENT; let f = s; if (st !== c) { f = new TA[a.k](n * c); for (let v = 0; v < n; v++) for (let j = 0; j < c; j++) f[v * c + j] = s[v * st + j]; } g.setAttribute(a.name, new T.BufferAttribute(f, c, a.nm)); } }
  if (q.i) { const w = q.n > 65535 ? 4 : 2, u = new Uint8Array(q.ic * w); D.decodeIndexBuffer(u, q.ic, w, raw(q.i)); g.setIndex(new T.BufferAttribute(w === 4 ? new Uint32Array(u.buffer) : new Uint16Array(u.buffer), 1)); }
  g.boundingSphere = new T.Sphere(new T.Vector3(q.s[0], q.s[1], q.s[2]), q.s[3]); return g;
}
function revive(v, ids) {
  if (v === null || typeof v !== 'object') return v; if (Array.isArray(v)) return v.map((x) => revive(x, ids));
  if ('$g' in v) return geom(v.$g); if ('$m' in v) return ids[v.$m](); if ('$v' in v) return new T.Vector3(...v.$v); if ('$t' in v) { const u = raw(v.b); return new TA[v.$t](u.slice().buffer); }
  const o = {}; for (const k in v) o[k] = revive(v[k], ids); return o;
}
/** what make() returns, from the file if it is there. ids: { name: () => material } for the materials it speaks of */
export function baked(key, make, ids = {}) {
  const k = key + '#' + (B.n[key] = (B.n[key] || 0) + 1); if (B.data?.items[k] !== undefined) return revive(B.data.items[k], ids);
  if (B.data) console.warn('not in the bake', k); const v = make(); if (B.rec) B.rec.items[k] = dump(v, ids); return v;
}
// ---- the baker's side
const keep = (u8) => B.rec.bufs.push(u8) - 1, seen = new Map();
function dump(v, ids) {
  if (v === undefined) return null; if (typeof v === 'number') return Number.isInteger(v) ? v : +v.toPrecision(6); if (v === null || typeof v !== 'object') return v; if (Array.isArray(v)) return v.map((x) => dump(x, ids));
  if (v.isBufferGeometry) { if (!seen.has(v)) seen.set(v, B.rec.geos.push(v) - 1); return { $g: seen.get(v) }; } if (v.isMaterial) { for (const k in ids) if (ids[k]() === v) return { $m: k }; throw new Error('a material without a name'); }
  if (v.isVector3) return { $v: v.toArray() }; if (ArrayBuffer.isView(v)) return { $t: v.constructor.name, b: keep(new Uint8Array(v.buffer.slice(v.byteOffset, v.byteOffset + v.byteLength))) };
  const o = {}; for (const k in v) if (typeof v[k] !== 'function') o[k] = dump(v[k], ids); return o;
}
export async function seal() {
  const { MeshoptEncoder: E } = await import('./lib/meshopt_encoder.js'); await E.ready; const R = B.rec, geos = [];
  for (const g of R.geos) { const at = [], n0 = g.attributes.position.count; g.computeBoundingSphere(); const s = g.boundingSphere;
    for (const name in g.attributes) { const a = g.attributes[name], c = a.itemSize, get = ['getX', 'getY', 'getZ', 'getW'];
      if (name === 'normal') { const u = new Int8Array(n0 * 4); for (let v = 0; v < n0; v++) { const x = a.getX(v), y = a.getY(v), z = a.getZ(v), l = Math.hypot(x, y, z) || 1; u[v * 4] = Math.round(x / l * 127); u[v * 4 + 1] = Math.round(y / l * 127); u[v * 4 + 2] = Math.round(z / l * 127); } at.push({ name, k: 'n', c: 3, z: 4, u: new Uint8Array(u.buffer) }); continue; }
      const arr = a.array; if (arr instanceof Float32Array) { const z = c * 2 + (c % 2) * 2, u = new Uint16Array(n0 * z / 2), lo = [], m = []; for (let j = 0; j < c; j++) { let p = 1e30, q = -1e30; for (let v = 0; v < n0; v++) { const x = a[get[j]](v); if (x < p) p = x; if (x > q) q = x; } const w = (q - p) / 65535 || 1; lo.push(p); m.push(w); for (let v = 0; v < n0; v++) u[v * z / 2 + j] = Math.round((a[get[j]](v) - p) / w); } at.push({ name, k: 'q', c, z, lo, m, u: new Uint8Array(u.buffer) }); continue; }
      const K = arr.constructor, bs = arr.BYTES_PER_ELEMENT, z = Math.ceil(c * bs / 4) * 4, u = new K(n0 * z / bs); for (let v = 0; v < n0; v++) for (let j = 0; j < c; j++) { const i = a.isInterleavedBufferAttribute ? v * a.data.stride + a.offset + j : v * c + j; u[v * z / bs + j] = (a.isInterleavedBufferAttribute ? a.data.array : arr)[i]; } at.push({ name, k: K.name, c, z, nm: a.normalized, u: new Uint8Array(u.buffer) }); }
    // weld what is the same, put in the order the card likes
    const key = new Map(), of = new Uint32Array(n0), first = []; const dv = at.map((a) => [a, new Uint32Array(a.u.buffer), a.z / 4]); for (let v = 0; v < n0; v++) { let k = ''; for (const [, w, z] of dv) for (let j = 0; j < z; j++) k += w[v * z + j] + ','; let i = key.get(k); if (i === undefined) { i = first.length; key.set(k, i); first.push(v); } of[v] = i; }
    const src = g.index ? Array.from(g.index.array) : Array.from({ length: n0 }, (_, i) => i), ix = new Uint32Array(src.length); src.forEach((v, i) => { ix[i] = of[v]; }); const [re, un] = E.reorderMesh(ix, true, true); const n = un, old = new Uint32Array(n); re.forEach((to, from) => { if (to < n) old[to] = first[from]; });
    const a = at.map(({ u, ...q }) => { const w = new Uint8Array(n * q.z); for (let v = 0; v < n; v++) w.set(u.subarray(old[v] * q.z, old[v] * q.z + q.z), v * q.z); return { ...q, b: keep(E.encodeVertexBuffer(w, n, q.z)) }; }); const w = n > 65535 ? 4 : 2, iu = w === 4 ? ix : new Uint16Array(ix); if (!R.bufs.length) keep(new Uint8Array(0));
    geos.push({ n, a, ic: ix.length, i: keep(E.encodeIndexBuffer(new Uint8Array(iu.buffer), ix.length, w)), s: [s.center.x, s.center.y, s.center.z, s.radius] }); }
  let o = 0; const bufs = R.bufs.map((u) => { const r = [o, u.length]; o += Math.ceil(u.length / 8) * 8; return r; }), h = new TextEncoder().encode(JSON.stringify({ items: R.items, geos, bufs })), at = 4 + h.length + (8 - (4 + h.length) % 8) % 8, out = new Uint8Array(at + o); new DataView(out.buffer).setUint32(0, h.length, true); out.set(h, 4); R.bufs.forEach((u, i) => out.set(u, at + bufs[i][0]));
  window.__sizes = { big: R.bufs.map((u, i) => [i, u.length]).sort((a, b) => b[1] - a[1]).slice(0, 14).join(' '),  json: h.length, bufs: o, geos: geos.length }; const z = new Uint8Array(await new Response(new Blob([out]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer()); let s = ''; for (let i = 0; i < z.length; i += 32768) s += String.fromCharCode(...z.subarray(i, i + 32768)); return btoa(s);
}
