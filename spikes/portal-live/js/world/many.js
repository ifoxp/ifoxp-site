// Everything that stands in the world in numbers (trees, dead wood, stones, props): each piece is weighed whenever the eye
// has moved and drawn as finely as its size on the screen deserves; what is too small to see is not drawn at all.
// Pieces are kept in small clusters, so that a glance settles a dozen at a time. All that share a material are drawn as one
// herd: three.js sets up the first of them, the rest follow with a bind and a draw each, for nothing else differs.
import { T, LIGHT } from '../common.js';
const Q = new T.Quaternion(), E = new T.Euler(), V = new T.Vector3(), W = new T.Vector3(), VAO = 34229, BUF = 34975;
class Part {
  constructor(o, small) { this.o = o; this.n = 0; this.small = small; this.vao = new Map(); this.buf = null; this.count(); }
  count() { const g = this.o.geometry, x = g.index; this.c = x ? x.count : g.attributes.position.count; this.t = x ? x.array instanceof Uint32Array ? 5125 : 5123 : 0; }
}
class Herd {
  constructor() { this.parts = []; this.rest = []; this.lead = null; }
  add(p) { this.parts.push(p); p.o.onAfterRender = (r, s, c, g, m) => this.after(p, r, c, s, m); p.o.onAfterShadow = (r, o, c, sc, g, m) => this.after(p, r, sc, null, m); }
  /** who is drawn in this pass: the new ones by three.js, one that it knows already, and the rest after that one */
  pick(out, small, w) { this.lead = null; this.rest.length = 0; for (const p of this.parts) { if (small && p.small) continue; if (!p.n) { if (w.warm > 0 && !p.vao.size) { w.warm--; p.o.count = 1; out.push(p.o); } continue; } if (!p.vao.size) out.push(p.o); else if (this.lead) this.rest.push(p); else out.push((this.lead = p).o); } }
  after(p, r, cam, scene, m) {
    const gl = r.getContext(), P = r.properties.get(m).currentProgram; let v = p.vao.get(P.id);
    const learn = (q) => { q.vao.set(P.id, gl.getParameter(VAO)); q.buf ||= gl.getVertexAttrib(P.getAttributes().instanceMatrix.location, BUF); return q.vao.get(P.id); }; if (!v) v = learn(p); p.o.count = p.n; if (p !== this.lead) return;
    let on = v; for (const q of this.rest) { const w = q.vao.get(P.id), o = q.o; if (!w) { o.modelViewMatrix.copy(p.o.modelViewMatrix); o.normalMatrix.copy(p.o.normalMatrix); gl.bindVertexArray(v); r.renderBufferDirect(cam, scene, o.geometry, m, o, null); v = on = learn(q); continue; }
      gl.bindVertexArray(on = w); if (q.t) gl.drawElementsInstanced(4, q.c, q.t, 0, q.n); else gl.drawArraysInstanced(4, 0, q.c, q.n); r.info.update(q.c, 4, q.n); }
    if (on !== v) gl.bindVertexArray(v);
  }
}
export class Many {
  /** kinds: { name: { H|R, lod: [[{geo, mat}], ...], cast } }; list: [{ k: name, x, y, z, s, r, a, b, t }] */
  constructor(scene, kinds, list, { at = [4.4, 9.5, 21], cull = 700, edge = 1 } = {}) {
    this.fr = new T.Frustum(); this.pm = new T.Matrix4(); this.last = new T.Vector3(1e9); this.ld = new T.Vector3(); this.at = at; this.cull = cull; this.edge = edge; this.sets = []; const by = {}; for (const t of list) (by[t.k] ||= []).push(t);
    this.g = new T.Group(); this.gc = new T.Group(); for (const g of [this.g, this.gc]) { g.updateMatrixWorld = () => {}; scene.add(g); } this.herds = new Map(); this.shades = new Map(); const far = new T.Sphere(new T.Vector3(), 800); this.casts = [];
    // the sun's own right and up: where on its map a thing falls
    const sz = LIGHT.clone().normalize(), sx = this.sx = new T.Vector3(0, 1, 0).cross(sz).normalize(), sy = this.sy = sz.clone().cross(sx);
    for (const name in by) { const K = kinds[name], l = by[name]; if (!K) { console.warn('no kind', name); continue; } const S = K.H || Math.max(.6, K.R * 1.2), n = l.length, R = K.R || S * .3, small = S < 3.2;
      const mk = (g, m, lay, im, count = 0) => { const o = new T.InstancedMesh(g, m, im ? 0 : n); if (im) o.instanceMatrix = im; else o.instanceMatrix.setUsage(T.DynamicDrawUsage).array.fill(0); o.count = count; o.frustumCulled = false; o.castShadow = lay === 2; o.receiveShadow = true; o.layers.set(lay); o.userData.many = 1; o.matrixAutoUpdate = false; (lay === 2 ? this.gc : this.g).add(o); const p = new Part(o, small), H = lay === 2 ? this.shades : this.herds; if (!H.has(m)) H.set(m, new Herd()); H.get(m).add(p); return p; };
      for (const t of l) { t.H = S * t.s; } const ends = [], CL = n > 2000 ? 40 : 14; { const cut = (a, b) => { if (b - a <= CL) return ends.push(b); let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (let i = a; i < b; i++) { const t = l[i]; x0 = Math.min(x0, t.x); x1 = Math.max(x1, t.x); z0 = Math.min(z0, t.z); z1 = Math.max(z1, t.z); } const k = x1 - x0 > z1 - z0 ? 'x' : 'z', p = l.slice(a, b).sort((u, v) => u[k] - v[k]); for (let i = a; i < b; i++) l[i] = p[i - a]; const m = a + b >> 1; cut(a, m); cut(m, b); }; cut(0, n); }
      const M = new Float32Array(n * 16), B = new Float32Array(n * 6), C = new Float32Array(ends.length * 7), m4 = new T.Matrix4(); l.forEach((t, i) => { m4.compose(V.set(t.x, t.y, t.z), Q.setFromEuler(E.set(t.a || 0, t.r || 0, t.b || 0, 'YXZ')), W.set(t.s, t.s * (t.t || 1), t.s)).toArray(M, i * 16); B.set([t.x, t.y + t.H * .45, t.z, t.H * .6 + R * t.s, t.y + t.H * .4, t.H], i * 6); });
      ends.forEach((b, c) => { const a = c ? ends[c - 1] : 0, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; let H = 0, r = 0; for (let i = a; i < b; i++) { for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], B[i * 6 + k]); hi[k] = Math.max(hi[k], B[i * 6 + k]); } H = Math.max(H, B[i * 6 + 5]); } const m = lo.map((v, k) => (v + hi[k]) / 2); for (let i = a; i < b; i++) r = Math.max(r, Math.hypot(B[i * 6] - m[0], B[i * 6 + 1] - m[1], B[i * 6 + 2] - m[2]) + B[i * 6 + 3]); C.set([...m, r, H, a, b], c * 7); });
      const lod = K.lod.map((ps, lv) => { let im = null; return ps.map((p) => { const q = mk(p.geo, p.mat, 0, im); q.lv = lv; im = q.o.instanceMatrix; return q; }); }); const s = { name, l, n, lod, S, at: K.at || at, cull: K.cull || cull, R, M, B, C, nc: ends.length, L: new Int8Array(n).fill(-1), ids: lod.map(() => new Int32Array(n).fill(-1)), k: new Int32Array(lod.length), a: new Int32Array(lod.length), b: new Int32Array(lod.length), ord: Uint16Array.from({ length: ends.length }, (_, i) => i), q: new Float32Array(ends.length) }; this.sets.push(s);
      if (K.cast) { const p = mk(K.cast, K.castMat || K.lod[0][0].mat, 2, null, n); p.n = n; p.o.instanceMatrix.array.set(M); p.o.frustumCulled = true; p.o.boundingSphere = far; this.casts.push([p, s]); } }
    for (const h of this.herds.values()) h.parts.sort((a, b) => a.lv - b.lv);   // the nearest first
  }
  each(f) { this.sets.forEach((s) => s.lod.forEach((ps) => ps.forEach((p) => f(p.o)))); }
  /** a shape that came late in place of its coarser sister: counted anew, bound anew */
  renew(g) { for (const l of [this.herds, this.shades]) for (const h of l.values()) for (const p of h.parts) if (p.o.geometry === g) { p.count(); p.vao.clear(); } }
  /** warm: how many of those not yet seen may go to the card with this pass (they are drawn as nothing), so that no flight has to wait for them
   *  what the next pass is to see: 0 the eye, 1 the water, 2 the sun, 3 nothing of this */
  pass(k) { this.g.visible = k < 2; this.gc.visible = k === 2; if (k > 2) return; const g = k === 2 ? this.gc : this.g, out = g.children; out.length = 0; for (const h of (k === 2 ? this.shades : this.herds).values()) h.pick(out, k === 1, this); this.warm = 0; }
  send(p, a, b, gl) { const i = p.o.instanceMatrix; if (p.buf) { gl.bindBuffer(34962, p.buf); gl.bufferSubData(34962, a * 64, i.array, a * 16, (b - a) * 16); } else { i.clearUpdateRanges(); i.addUpdateRange(0, p.n * 16); i.needsUpdate = true; } }
  /** only what can throw a shadow into the box is given to the sun: x y z its middle, half sides w h across the sun */
  castIn(x, y, z, w, h) {
    const q_ = [x, y, z, w, h].join(); if (this.cq === q_) return; this.cq = q_; const X = this.sx, Y = this.sy, a0 = x * X.x + y * X.y + z * X.z, b0 = x * Y.x + y * Y.y + z * Y.z, off = (B, i) => { const r = B[i + 3] * 1.15 + .5; return Math.abs(B[i] * X.x + B[i + 1] * X.y + B[i + 2] * X.z - a0) > w + r || Math.abs(B[i] * Y.x + B[i + 1] * Y.y + B[i + 2] * Y.z - b0) > h + r; };
    for (const [p, s] of this.casts) { const { B, C, M } = s, A = p.o.instanceMatrix.array; let n = 0; for (let c = 0; c < s.nc * 7; c += 7) { if (off(C, c)) continue; for (let i = C[c + 5]; i < C[c + 6]; i++) if (!off(B, i * 6)) { for (let k = 0, f = i * 16, g = n * 16; k < 16; k++) A[g + k] = M[f + k]; n++; } } p.n = p.o.count = n; if (n) this.send(p, 0, n, this.gl); }
  }
  update(cam, force, parts = 1) {
    cam.getWorldDirection(V); const go_ = force || !(this.last.distanceToSquared(cam.position) < .8 && this.ld.dot(V) > .9995 && this.f0 === cam.fov); if (go_) this.due = parts; else if (!(this.due > 0)) return; this.due--; this.turn = ((this.turn || 0) + 1) % parts; this.last.copy(cam.position); this.ld.copy(V); this.f0 = cam.fov; this.pj ||= new T.Matrix4(); this.pj.copy(cam.projectionMatrix); if (parts > 1) { this.pj.elements[0] *= .84; this.pj.elements[5] *= .84; } this.pm.multiplyMatrices(this.pj, cam.matrixWorldInverse); this.fr.setFromProjectionMatrix(this.pm);
    const cx = cam.position.x, cy = cam.position.y, cz = cam.position.z, z = Math.tan(21.25 * Math.PI / 180) / Math.tan(cam.fov * Math.PI / 360) * this.edge, F = this.F ||= new Float64Array(20); for (let i = 0; i < 5; i++) { const p = this.fr.planes[i === 4 ? 5 : i]; F[i * 4] = p.normal.x; F[i * 4 + 1] = p.normal.y; F[i * 4 + 2] = p.normal.z; F[i * 4 + 3] = p.constant; }   // four sides and the near plane; the far one lies behind everything
    const see = (B, i) => { const x = B[i], y = B[i + 1], q = B[i + 2], r = B[i + 3]; let k = 1; for (let f = 0; f < 20; f += 4) { const d = F[f] * x + F[f + 1] * y + F[f + 2] * q + F[f + 3]; if (d < -r) return 0; if (d < r) k = 2; } return k; };   // 0 out, 1 all in, 2 on the edge
    const key = this.key ||= new Float64Array(Math.max(...this.sets.map((s) => s.n)));
    for (let si = this.turn % parts; si < this.sets.length; si += parts) { const s = this.sets[si], { B, C, M, L, ids, k: n, a: lo, b: hi, ord, q: D, at: A, nc } = s, top = s.lod.length - 1; n.fill(0); lo.fill(1e9); hi.fill(0);
      for (let c = 0; c < nc; c++) D[c] = Math.sqrt((C[c * 7] - cx) ** 2 + (C[c * 7 + 1] - cy) ** 2 + (C[c * 7 + 2] - cz) ** 2) - C[c * 7 + 3]; const fine = s.n < 1500; let m = 0; if (!fine) for (let i = 1; i < nc; i++) { const o = ord[i], d = D[o]; let j = i - 1; while (j >= 0 && D[ord[j]] > d) { ord[j + 1] = ord[j]; j--; } ord[j + 1] = o; }
      for (let ci = 0; ci < nc; ci++) { const c = ord[ci] * 7; if (D[ord[ci]] / z / C[c + 4] > s.cull) continue; const w = see(C, c); if (!w) continue;
        for (let i = C[c + 5], e = C[c + 6]; i < e; i++) { const b = i * 6; if (w === 2 && !see(B, b)) continue; const dx = B[b] - cx, dy = B[b + 4] - cy, dz = B[b + 2] - cz, d = Math.sqrt(dx * dx + dy * dy + dz * dz), q = d / z / B[b + 5]; if (q > s.cull) continue; let k = 0; const l = L[i]; while (k < top && q > A[k] * (l > k ? .93 : 1.04)) k++; L[i] = k; key[m++] = fine ? (d * .5 | 0) * 65536 + i : i; } }
      if (fine && m > 1) key.subarray(0, m).sort();   // the nearest first: they hide what stands behind
      for (let e = 0; e < m; e++) { const i = key[e] % 65536, k = L[i], j = n[k]++; if (ids[k][j] === i) continue; ids[k][j] = i; if (j < lo[k]) lo[k] = j; hi[k] = j + 1; const to = s.lod[k][0].o.instanceMatrix.array; for (let c = 0, f = i * 16, g = j * 16; c < 16; c++) to[g + c] = M[f + c]; }
      for (let k = 0; k <= top; k++) { const ps = s.lod[k]; for (const p of ps) p.n = p.o.count = n[k]; if (hi[k]) this.send(ps[0], lo[k], hi[k], this.gl); } }
  }
}
