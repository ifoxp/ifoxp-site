// Everything that stands in the world in numbers (trees, dead wood, stones, props): each piece is weighed whenever the eye
// has moved and drawn as finely as its size on the screen deserves; what is too small to see is not drawn at all.
import { T } from '../common.js';
const Q = new T.Quaternion(), E = new T.Euler(), V = new T.Vector3(), W = new T.Vector3();
export class Many {
  /** kinds: { name: { H|R, lod: [[{geo, mat}], ...], cast } }; list: [{ k: name, x, y, z, s, r, a, b, t }] */
  constructor(scene, kinds, list, { at = [4.4, 9.5, 21], cull = 700, edge = 1 } = {}) {
    this.fr = new T.Frustum(); this.pm = new T.Matrix4(); this.last = new T.Vector3(1e9); this.ld = new T.Vector3(); this.at = at; this.cull = cull; this.edge = edge; this.sets = []; const by = {}; for (const t of list) (by[t.k] ||= []).push(t);
    for (const name in by) { const K = kinds[name], l = by[name]; if (!K) { console.warn('no kind', name); continue; } const S = K.H || Math.max(.6, K.R * 1.2), n = l.length;
      const mk = (g, m, lay, count = 0) => { const o = new T.InstancedMesh(g, m, n); o.count = count; o.frustumCulled = false; o.castShadow = lay === 2; o.receiveShadow = true; o.layers.set(lay); o.userData.many = 1; if (!count) o.instanceMatrix.setUsage(T.DynamicDrawUsage); scene.add(o); return o; };
      for (const t of l) { t.m = new T.Matrix4().compose(V.set(t.x, t.y, t.z), Q.setFromEuler(E.set(t.a || 0, t.r || 0, t.b || 0, 'YXZ')), W.set(t.s, t.s * (t.t || 1), t.s)); t.H = S * t.s; t.l = -1; }
      const lod = K.lod.map((ps) => ps.map((p) => mk(p.geo, p.mat, 0))); if (K.cast) { const c = mk(K.cast, K.castMat || lod[0][0].material, 2, n); l.forEach((t, j) => c.setMatrixAt(j, t.m)); (this.casts ||= []).push([c, l]); }
      this.sets.push({ name, l, lod, S, at: K.at || at, cull: K.cull || cull, R: K.R || S * .3 }); }
  }
  each(f) { this.sets.forEach((s) => s.lod.forEach((ps) => ps.forEach(f))); }
  /** only what can throw a shadow into the box is given to the sun */
  castIn(x, z, r) { const q_ = [x, z, r].join(); if (this.cq === q_) return; this.cq = q_; const R = r * 1.5 + 30; for (const [c, l] of this.casts || []) { let n = 0; for (const t of l) if (Math.abs(t.x - x) < R && Math.abs(t.z - z) < R) t.m.toArray(c.instanceMatrix.array, n++ * 16); c.count = n; c.visible = n > 0; c.instanceMatrix.needsUpdate = true; } }
  update(cam, force, parts = 1) {
    cam.getWorldDirection(V); this.sort = force || this.last.distanceToSquared(cam.position) > 100 && (this.n_ = (this.n_ || 0) + 1) % 8 === 0; const go_ = force || !(this.last.distanceToSquared(cam.position) < .8 && this.ld.dot(V) > .9995 && this.f0 === cam.fov); if (go_) this.due = parts; else if (!(this.due > 0)) return; this.due--; this.turn = ((this.turn || 0) + 1) % parts; this.last.copy(cam.position); this.ld.copy(V); this.f0 = cam.fov; this.pj ||= new T.Matrix4(); this.pj.copy(cam.projectionMatrix); if (parts > 1) { this.pj.elements[0] *= .84; this.pj.elements[5] *= .84; } this.pm.multiplyMatrices(this.pj, cam.matrixWorldInverse); this.fr.setFromProjectionMatrix(this.pm);
    const c = cam.position, sp = new T.Sphere(), z = Math.tan(21.25 * Math.PI / 180) / Math.tan(cam.fov * Math.PI / 360);
    let si = 0; for (const s of this.sets) { if (si++ % parts !== this.turn % parts) continue; const L = s.lod.length, n = new Array(L).fill(0); for (const t of s.l) { if (this.sort) t.q = Math.hypot(t.x - c.x, t.z - c.z); } if (this.sort && s.l.length < 1500) s.l.sort((a, b) => a.q - b.q); for (const t of s.l) { sp.center.set(t.x, t.y + t.H * .45, t.z); sp.radius = t.H * .6 + s.R * t.s; if (!this.fr.intersectsSphere(sp)) continue; const q = Math.hypot(t.x - c.x, t.y + t.H * .4 - c.y, t.z - c.z) / z / t.H / this.edge; if (q > s.cull) continue; const A = s.at; let k = 0; while (k < L - 1 && q > A[k] * (t.l > k ? .93 : 1.04)) k++; t.l = k; const i = n[k]++ * 16; for (const o of s.lod[k]) t.m.toArray(o.instanceMatrix.array, i); }
      s.lod.forEach((ps, k) => ps.forEach((o) => { o.count = n[k]; o.visible = n[k] > 0; o.instanceMatrix.clearUpdateRanges(); if (n[k]) { o.instanceMatrix.addUpdateRange(0, n[k] * 16); o.instanceMatrix.needsUpdate = true; } })); }
  }
}
