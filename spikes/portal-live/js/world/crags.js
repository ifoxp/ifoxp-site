// The great walls round the lake and the white peaks behind them (geo/crag*.bin, sculpted by tools/crags.py, served packed): one mesh,
// already thinned by how big it looks from here, cut in chunks to cull by; stone from two scans at three sizes; snow by
// the finest normal; their own shadow map, drawn once, which the land reads too.
import { T, G, LIGHT, dress, tex } from '../common.js'; import { pack } from '../loader.js'; import { B } from '../bake.js';
const blank = () => { const d = new T.DepthTexture(1, 1, T.UnsignedIntType); d.compareFunction = T.LessEqualCompare; d.minFilter = d.magFilter = T.LinearFilter; const t = new T.WebGLRenderTarget(1, 1, { depthTexture: d }); return t; };
const rt0 = blank(); export const SHU = { tCs: { value: rt0.depthTexture }, uCs: { value: new T.Matrix4().makeTranslation(0, 0, -9) }, uCt: { value: 1 / 4096 } };
export const SHG = `uniform highp sampler2DShadow tCs; uniform mat4 uCs; uniform float uCt;
  float cragSun(vec3 p, float b){ vec3 q = (uCs * vec4(p, 1.)).xyz; if(q.z < 0. || min(q.x, q.y) < .002 || max(q.x, q.y) > .998) return 1.; q.z -= b; float a = 0.; for(int i = 0; i < 4; i++){ vec2 o = vec2(i < 2 ? -.7 : .7, (i & 1) == 0 ? -.7 : .7); a += texture(tCs, vec3(q.xy + o * uCt, q.z)); } return a * .25; }`;
export async function load(name) {
  const q = (await pack(name)).geos[0], at = {}, gone = function () { this.array = null; }, on = (e) => { B.bytes += e.array.byteLength; e.onUpload(gone); return e; }; for (const k in q.at) { const [a, w, n] = q.at[k]; at[k] = on(new T.BufferAttribute(a, w, !!n)); }
  const ix = on(new T.BufferAttribute(q.i, 1)), S = q.st.map((v) => v * 65535), v3 = (p) => new T.Vector3(...p).divideScalar(65535), parts = q.parts.map(([s, n, a, z]) => { const g = new T.BufferGeometry(); for (const k in at) g.setAttribute(k, at[k]); g.setIndex(ix); g.setDrawRange(s, n); g.boundingBox = new T.Box3(v3(a), v3(z)); g.boundingSphere = g.boundingBox.getBoundingSphere(new T.Sphere()); return g; });
  return { parts, w: q.i.BYTES_PER_ELEMENT, lo: q.lo, S, tris: q.i.length / 3 };
}
let tA, tB; export function cragMat(o = {}) {
  tA ??= tex('crag_a'); tB ??= tex('crag_b');
  const m = dress(new T.MeshStandardMaterial({ roughness: .86, metalness: 0 }), { key: 'crag', u: { ...SHU, tA: { value: tA }, tB: { value: tB }, uSz: { value: o.size || 1 }, uFar: { value: o.far || 0 } },
    vPars: 'attribute vec2 on; attribute vec4 ga; varying vec3 vNo; varying vec4 vGA;', vn: '{ vec3 q = vec3(on.x, 1. - abs(on.x) - abs(on.y), on.y); if(q.y < 0.) q.xz = (1. - abs(q.zx)) * vec2(q.x < 0. ? -1. : 1., q.z < 0. ? -1. : 1.); objectNormal = normalize(q); vNo = objectNormal; vGA = ga; }',
    fPars: `${SHG} varying vec3 vNo; varying vec4 vGA; uniform sampler2D tA, tB; uniform float uSz, uFar; vec3 cn_, dn_; float sn_, wt_; vec2 wp_;
      vec3 two(sampler2D t, vec3 p, float s){ return mix(texture2D(t, p.xy * s).rgb, texture2D(t, p.zy * s + .37).rgb, wp_.x); }`,
    color: `{ vec3 P = vWP / uSz; float D = distance(vWP, cameraPosition); vec3 g = normalize(vNo), f = normalize(cross(dFdx(vWP), dFdy(vWP))); f *= sign(dot(f, g) + 1e-5); cn_ = normalize(g + f * .55);
      wp_.x = smoothstep(.35, .65, abs(cn_.x) / (abs(cn_.x) + abs(cn_.z) + 1e-4)); vec3 q = P + vec3(P.y * .09, dot(P.xz, vec2(.05, -.035)), -P.y * .06);
      vec3 a = two(tA, q, 1. / 121.), b = two(tB, q, 1. / 43.), c = two(tB, q, 1. / 13.7);
      vec2 na = a.xz * 2. - 1., nb = b.xz * 2. - 1., nc = c.xz * 2. - 1.; vec2 d = na * 1.0 + nb * 1.15 + nc * .8; dn_ = normalize(cn_ + vec3(d.x * (1. - wp_.x), d.y, d.x * wp_.x));
      float L = a.y * b.y * mix(.62, c.y, .8) / .245, big = fb(P * .011 + 3.), mid = fb(P * vec3(.045, .02, .045) + 9.);
      wt_ = uFar > 0. ? 0. : vGA.w * smoothstep(.2, .6, vGA.w + (mid - .5)); vec3 ro = vec3(0.);
      float e = cn_.y * .9 + (dn_.y - cn_.y) * .95 + (fb(P * .19) - .45) * .42 + (vGA.y - .7) * .30 - wt_ * .25 + uFar * .28; float w = max(fwidth(e) * .7, .035); sn_ = smoothstep(.50 - w, .50 + w, e);
      if(sn_ < .995){
      ro = mix(vec3(.105,.120,.142), vec3(.215,.222,.232), smoothstep(.3, .62, big + (mid - .45) * .5)); ro = mix(ro, vec3(.23,.165,.112), smoothstep(.50, .70, fb(vec3(P.xz * .06, P.y * .012) + 21.)) * .55);
      ro *= .62 + .76 * fb(vec3(P.xz * .004, dot(P, vec3(.05, 1., -.035)) * .085)); ro *= mix(1., .5, smoothstep(.52, .72, fb(vec3(P.xz * .16, P.y * .009) + 5.)));                    // beds of darker and paler rock, and the marks of old water
      ro *= .82 * pow(max(L, .02), 1.3); ro *= .45 + 1.1 * vGA.z;  ro *= 1. - .70 * wt_;
      float ic = uFar > 0. || vGA.w < .1 || vGA.w > .86 || cn_.y > .75 ? 0. : smoothstep(.10, .24, vGA.w) * smoothstep(.86, .5, vGA.w) * smoothstep(.47, .60, fb(vec3(P.xz * .55, P.y * .06) + 2.)) * step(cn_.y, .75); ro = mix(ro, vec3(.42,.56,.64) * (.6 + .6 * c.y), ic * .85); wt_ = max(wt_, ic);      // ice hung along the chute
      }
      vec3 sc = mix(vec3(.60,.68,.76), vec3(.80,.83,.86), .35 + .6 * fb(P.xz * .11)); diffuseColor.rgb = mix(ro, sc, sn_); diffuseColor.rgb *= mix(.22, 1.08, smoothstep(.04, .92, vGA.x)); }`,
    normal: `{ vec3 n = normalize(mix(dn_, normalize(cn_ + (dn_ - cn_) * .22 + vec3(0., .25, 0.)), sn_)); normal = normalize((viewMatrix * vec4(n, 0.)).xyz); diffuseColor.rgb *= .68 + .68 * smoothstep(-.6, .85, dot(n, vec3(-.55, .45, .45))); }`,
    rough: 'roughnessFactor = mix(roughnessFactor, .35, wt_ * (1. - sn_));',
    end: 'if(uFar >= 0.){ vec3 v_ = vWP - cameraPosition; float d_ = length(v_); gl_FragColor.rgb = mix(gl_FragColor.rgb, airCol(v_), (1. - exp(-max(d_ - 330., 0.) * (.00055 + .0008 * exp(-max(vWP.y, 0.) / 70.)))) * (1. - uFar)); }' });
  const was = m.onBeforeCompile; m.onBeforeCompile = (s) => { was(s); s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_begin>', T.ShaderChunk.lights_fragment_begin.replace('getDirectionalLightInfo( directionalLight, directLight );', 'getDirectionalLightInfo( directionalLight, directLight ); directLight.color *= uFar > 0. ? vGA.w : cragSun(vWP + normalize(vNo) * 1.1, .0006);')); }; return m;
}
function shade(ren, crag, N) {                              // the walls' own shadow, once
  const box = new T.Box3(), v = new T.Vector3(), cam = new T.OrthographicCamera(), up = new T.Vector3(0, 1, 0); cam.up.copy(up); cam.position.copy(LIGHT).multiplyScalar(3000); cam.lookAt(0, 0, 0); cam.updateMatrixWorld(); const inv = cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
  for (const { b } of crag.ch) { for (let i = 0; i < 8; i++) box.expandByPoint(v.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).applyMatrix4(inv)); }
  Object.assign(cam, { left: box.min.x, right: box.max.x, bottom: box.min.y, top: box.max.y, near: -box.max.z - 5, far: -box.min.z + 400 }); cam.updateProjectionMatrix(); const d = new T.DepthTexture(N, N, T.UnsignedShortType); d.compareFunction = T.LessEqualCompare; d.minFilter = d.magFilter = T.LinearFilter;
  const t = new T.WebGLRenderTarget(N, N, { depthTexture: d, format: T.RedFormat }), s = new T.Scene(), m = new T.MeshBasicMaterial({ side: T.DoubleSide, colorWrite: false }); { const e = new T.Mesh(crag.geometry, m); e.frustumCulled = false; e.matrixAutoUpdate = false; e.matrix.copy(crag.matrixWorld); s.add(e); crag.geometry.setDrawRange(0, Infinity); }
  const au = ren.shadowMap.autoUpdate, nu = ren.shadowMap.needsUpdate; ren.shadowMap.autoUpdate = false; ren.shadowMap.needsUpdate = false; ren.setRenderTarget(t); ren.clear(); ren.render(s, cam); ren.setRenderTarget(null); ren.shadowMap.autoUpdate = au; ren.shadowMap.needsUpdate = nu;
  SHU.tCs.value = d; SHU.uCt.value = 1 / N; SHU.uCs.value.makeTranslation(.5, .5, .5).multiply(new T.Matrix4().makeScale(.5, .5, .5)).multiply(cam.projectionMatrix).multiply(inv);
}
/** all the chunks of one file as one mesh: before a pass the chunks in sight are found, the nearest first; three.js draws the first run of them, the rest follow */
class Crag extends T.Mesh {
  constructor(q, m) {
    super(q.parts[0], m); this.w = q.w; this.position.set(...q.lo); this.scale.set(...q.S); this.updateMatrixWorld(); this.matrixAutoUpdate = false; this.frustumCulled = false; this.fr = new T.Frustum(); this.m4 = new T.Matrix4(); this.runs = []; this.geometry.boundingSphere = new T.Sphere(new T.Vector3(.5, .5, .5), 1);
    this.ch = q.parts.map((g) => { const b = g.boundingBox.clone().applyMatrix4(this.matrixWorld); return { b, s: b.getBoundingSphere(new T.Sphere()), a: g.drawRange.start, n: g.drawRange.count, d: 0 }; });
  }
  onBeforeRender(r, s, cam) {
    this.fr.setFromProjectionMatrix(this.m4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); const l = this.runs, p = cam.position; l.length = 0; for (const c of this.ch) if (this.fr.intersectsSphere(c.s) && this.fr.intersectsBox(c.b)) { c.d = c.s.center.distanceTo(p) - c.s.radius; l.push(c); } l.sort((a, b) => a.d - b.d); this.geometry.setDrawRange(l[0]?.a || 0, l[0]?.n || 0);
  }
  onAfterRender(r) { const l = this.runs, n = l.length - 1; if (n < 1) return; const gl = r.getContext(), x = r.extensions.has('WEBGL_multi_draw') && r.extensions.get('WEBGL_multi_draw'), C = this.C ||= new Int32Array(this.ch.length), O = this.O ||= new Int32Array(this.ch.length); const ty = this.w > 2 ? 5125 : 5123; let t = 0; for (let i = 0; i < n; i++) { t += C[i] = l[i + 1].n; O[i] = l[i + 1].a * this.w; } if (x) x.multiDrawElementsWEBGL(4, C, 0, ty, O, 0, n); else for (let i = 0; i < n; i++) gl.drawElements(4, C[i], ty, O[i]); r.info.update(t, 4, 1); }
}
export async function crags(scene, ren, low) {
  const put = async (name, o) => { const q = await load(name), e = new Crag(q, cragMat(o)); e.renderOrder = o.far ? .7 : .5; scene.add(e); return e; };
  const out = await Promise.all([put(low ? 'crag_lo' : 'crag', {}), put(low ? 'crag_far_lo' : 'crag_far', { size: 5.7, far: .66 })]); if (ren) shade(ren, out[0], low ? 2048 : 4096); return out;
}
