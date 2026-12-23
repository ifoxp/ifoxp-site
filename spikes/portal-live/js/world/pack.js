// Single stones put together: all that share a shader and stand in one place become one mesh and one draw. The old meshes
// leave the scene but stay the handles: whoever moves one or changes its uniforms goes on doing so, and sync() writes the
// change into the stone's row of a small table, a uniform of the whole, read in place of matrices and uniforms of its own.
import { T } from '../common.js';
const W = 7, SEG = 5, ROWS = 16, OWN = 'uOff|uRc|uDoor|uGlow|uSeam|uSnow|uPl|uHalf|uSeg\\[\\d+\\]', all = [];
const HEAD = `attribute float pkI; uniform vec4 uPk[${ROWS * W}]; mat4 pkM_; mat3 pkN_;
#define modelMatrix pkM_
#define modelViewMatrix (viewMatrix * pkM_)
#define normalMatrix pkN_
vec4 pk_(int i){ return uPk[int(pkI + .5) * ${W} + i]; }\n`, MAT = 'void main() {\n{ vec4 a = pk_(0), b = pk_(1), c = pk_(2); pkM_ = mat4(a.x, b.x, c.x, 0., a.y, b.y, c.y, 0., a.z, b.z, c.z, 0., a.w, b.w, c.w, 1.); pkN_ = mat3(viewMatrix) * mat3(pkM_); }\n';
// all three corners say the same, so nothing is asked to be flat: on Windows a flat varying puts a geometry shader in the way (2.5 ms on a weak card)
const SAME = 'varying vec3 uOff, uRc; varying vec2 pkD_; varying float uGlow, uSeam, uSnow, uPl, uHalf, pkS_;';
const less = (s) => s.replace(/uniform\s+(\w+)\s+([^;]+);/g, (m, t, l) => { const k = l.split(',').filter((n) => !new RegExp(`^(${OWN})$`).test(n.trim())); return k.length ? `uniform ${t} ${k.join(',')};` : ''; });
const depthMat = (tab) => { const m = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking }); m.onBeforeCompile = (s) => { s.uniforms.uPk = tab; s.vertexShader = HEAD + s.vertexShader.replace('void main() {', MAT); }; m.customProgramCacheKey = () => 'pack'; return m; };
function stones(l, key) {
  const src = l[0].material, N = l.length, a = new Float32Array(ROWS * W * 4), t = { value: a }, m = new T.MeshStandardMaterial({ roughness: src.roughness, metalness: src.metalness }), runes = !!src.defines?.RUNES; m.fog = true; m.defines = { ...src.defines };
  const sg = { value: Array.from({ length: ROWS * SEG }, (_, i) => l[i / SEG | 0]?.material.userData.u.uSeg.value[i % SEG] || new T.Vector4(0, 99, 0, 99)) }; 
  m.onBeforeCompile = (s, r) => { src.onBeforeCompile(s, r); s.uniforms.uPk = t; if (runes) s.uniforms.uSegs = sg;
    s.vertexShader = `${HEAD}${SAME}\n${less(s.vertexShader).replace('void main() {', `${MAT}{ vec4 a = pk_(3), b = pk_(4), c = pk_(5); uOff = a.xyz; uSnow = a.w; uRc = b.xyz; uGlow = b.w; pkD_ = c.xy; uPl = c.z; uHalf = c.w; uSeam = pk_(6).x; pkS_ = pkI * ${SEG}.; }\n`)}`;
    s.fragmentShader = `${SAME}\nvarying mat3 pkR_;\n#define normalMatrix pkR_\n#define uDoor vec3(pkD_, 0.)\n${runes ? `uniform vec4 uSegs[${ROWS * SEG}];` : ''}\n${less(s.fragmentShader.replace(/uniform\s+mat3\s+normalMatrix;/, '')).replace(/uSeg\[\s*i\s*\]/g, 'uSegs[int(pkS_ + .5) + i]')}`; s.vertexShader = s.vertexShader.replace(SAME, `${SAME} varying mat3 pkR_;`).replace('pkS_ = pkI', 'pkR_ = pkN_; pkS_ = pkI'); };
  const k = key + ' pack'; m.customProgramCacheKey = () => k; return { m, a, d: depthMat(t) };
}
export function join(l, world) {                                     // world: the turn and the place of each are worked into its points
  let V = 0, I = 0; for (const e of l) { V += e.geometry.attributes.position.count; I += e.geometry.index.count; } const P = new Float32Array(V * 3), N = new Int16Array(V * 4), E = new Float32Array(V), K = new Float32Array(V), X = V > 65535 ? new Uint32Array(I) : new Uint16Array(I), p = new T.Vector3(), nm = new T.Matrix3(); let v = 0, i = 0;
  l.forEach((e, j) => { const g = e.geometry, q = g.attributes, n = q.position.count, x = g.index.array; if (world) nm.getNormalMatrix(e.matrixWorld); for (let o = 0; o < g.index.count; o++) X[i++] = x[o] + v; for (let o = 0; o < n; o++, v++) { p.fromBufferAttribute(q.position, o); if (world) p.applyMatrix4(e.matrixWorld); p.toArray(P, v * 3); p.fromBufferAttribute(q.normal, o); if (world) p.applyMatrix3(nm); p.normalize(); N[v * 4] = p.x * 32767; N[v * 4 + 1] = p.y * 32767; N[v * 4 + 2] = p.z * 32767; E[v] = q.edge ? q.edge.getX(o) : 0; K[v] = j; } });
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setAttribute('normal', new T.InterleavedBufferAttribute(new T.InterleavedBuffer(N, 4), 3, 0, true)); if (!world) { g.setAttribute('edge', new T.BufferAttribute(E, 1)); g.setAttribute('pkI', new T.BufferAttribute(K, 1)); } g.setIndex(new T.BufferAttribute(X, 1)); return g;
}
/** takes every single stone found under roots; ball: the sphere they never leave, if they move */
export function pack(scene, roots, ball) {
  const by = new Map(), sp = new T.Sphere(), out = []; scene.updateMatrixWorld();
  for (const r of roots) r.traverse((e) => { if (!e.isMesh || e.isInstancedMesh || !e.frustumCulled) return; const u = e.material.userData.u, k = String(e.material.customProgramCacheKey()), s = u && k.startsWith('stone'), w = k === 'cliffw'; if (!s && !w) return; const id = s ? k : e.material; (by.get(id) || by.set(id, { k, s, l: [] }).get(id)).l.push(e); });
  const lots = [...by.values()].flatMap((e) => e.s ? Array.from({ length: Math.ceil(e.l.length / ROWS) }, (_, i) => ({ ...e, l: e.l.slice(i * ROWS, (i + 1) * ROWS) })) : e); for (const { k, s, l } of lots) { if (l.length < 2 && !s) continue; let q = null, m = l[0].material; if (s) { q = stones(l, k); m = q.m; } const o = new T.Mesh(join(l, !s), m); o.castShadow = o.receiveShadow = true; o.matrixAutoUpdate = false; if (q) o.customDepthMaterial = q.d;
    let small = true; const box = new T.Box3(); for (const e of l) { e.geometry.computeBoundingSphere(); sp.copy(e.geometry.boundingSphere).applyMatrix4(e.matrixWorld); if (sp.radius >= 7) small = false; box.union(sp.getBoundingBox(new T.Box3())); e.userData.up = e.parent.matrixWorld.clone(); } for (const e of l) e.removeFromParent();
    o.geometry.boundingSphere = ball ? ball.clone() : box.getBoundingSphere(new T.Sphere()); o.userData.small = small; o.userData.pack = { l, world: !s }; scene.add(o); if (q) { const p = { l, q, o }; all.push(p); write(p, true); } out.push(o); }
  return out;
}
function write({ l, q }, move) {
  const a = q.a, put = (i, v) => { a[i] = v; };
  for (let j = 0, i = 0; j < l.length; j++, i += W * 4) { const e = l[j], u = e.material.userData.u; if (move) { e.updateMatrix(); const m = e.matrixWorld.multiplyMatrices(e.userData.up, e.matrix).elements; for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) put(i + r * 4 + c, m[c * 4 + r]); const o = u.uOff.value, c = u.uRc.value, d = u.uDoor.value; put(i + 12, o.x); put(i + 13, o.y); put(i + 14, o.z); put(i + 16, c.x); put(i + 17, c.y); put(i + 18, c.z); put(i + 20, d.x); put(i + 21, d.y); put(i + 22, u.uPl.value); put(i + 23, u.uHalf.value); }
    put(i + 15, u.uSnow.value); put(i + 19, u.uGlow.value); put(i + 24, u.uSeam.value); }
}
/** once a frame: what glows, and, if they move, where they are */
export const sync = (move) => { for (const p of all) write(p, move); };
