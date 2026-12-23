// What hangs and flies in the air of the gorge: the cloud the falls beat out of the pool (marched through, with the
// sun's shadows in it, so the light stands in beams), the drops thrown from every place the water strikes, and snow.
import { T, G, NOISE, rng } from '../common.js';
import { F, at } from './place.js';

function cloud3() {                                         // a small block of cloud that repeats without a seam
  const n = 48, a = new Uint8Array(n ** 3), R = rng(5), lat = [6, 12, 24].map((m) => ({ m, v: Float32Array.from({ length: m ** 3 }, () => R()) })), sm = (t) => t * t * (3 - 2 * t);
  const s = ({ m, v }, x, y, z) => { const X = x * m, Y = y * m, Z = z * m, i = X | 0, j = Y | 0, k = Z | 0, u = sm(X - i), w = sm(Y - j), q = sm(Z - k), at_ = (a, b, c) => v[(a % m) + m * ((b % m) + m * (c % m))], l = (p, r, t) => p + (r - p) * t; return l(l(l(at_(i, j, k), at_(i + 1, j, k), u), l(at_(i, j + 1, k), at_(i + 1, j + 1, k), u), w), l(l(at_(i, j, k + 1), at_(i + 1, j, k + 1), u), l(at_(i, j + 1, k + 1), at_(i + 1, j + 1, k + 1), u), w), q); };
  for (let z = 0, o = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++, o++) { const p = [x / n, y / n, z / n]; a[o] = 255 * (s(lat[0], ...p) * .55 + s(lat[1], ...p) * .29 + s(lat[2], ...p) * .16); }
  const t = new T.Data3DTexture(a, n, n, n); t.format = T.RedFormat; t.minFilter = t.magFilter = T.LinearFilter; t.wrapS = t.wrapT = t.wrapR = T.RepeatWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}
export class Mist {
  constructor(gpu, scene, cam, sun) {
    this.g = gpu; this.a = gpu.rt(4, 4); this.b = gpu.rt(4, 4); const c3 = cloud3();
    const B = [[-1.2, 5.8, .8, 5.0, 3.6, 1.6], [5.0, 6.4, .8, 4.0, 3.2, 1.2], [5.0, 3.4, 7.6, 2.4, 2.0, .9], [-7.0, 5.0, 1.0, 3.2, 2.8, .4], [-3.5, 13, .4, 9, 2.6, .30], [-1.2, 3.0, 9.0, 5.0, 8.0, .22]].map(([x, o, y, r, h, k]) => { const p = at(x, o, y); return [new T.Vector4(p.x, p.y, p.z, r), new T.Vector2(h, k)]; });
    this.on = { value: new T.Vector4(0, -50, 0, 0) };
    this.m = gpu.mat(`precision highp sampler3D; uniform sampler2D tZ, tS; uniform sampler3D tC; uniform mat4 iP, iV, uL; uniform vec3 uEye, uSun; uniform float uT, uK; uniform vec4 uB[6]; uniform vec2 uC[6]; uniform vec4 uOn; ${NOISE} float unp(vec4 c){ return dot(c, vec4(1., 1./256., 1./65536., 1./16777216.) * (255./256.)); }
      float bay(vec2 f){ ivec2 p = ivec2(mod(f, 4.)); int x = p.x ^ p.y, y = p.y; return (float(((x & 1) << 3) | ((y & 1) << 2) | (x & 2) | ((y & 2) >> 1)) + .5) / 16.; }
      float dens(vec3 p){ float a = 0.; for(int i = 0; i < 6; i++){ vec3 q = p - uB[i].xyz; float y = q.y > 0. ? q.y / uC[i].x : q.y / 1.5; a += uC[i].y * exp(-dot(q.xz, q.xz) / (uB[i].w * uB[i].w) - y * y); } a += .055 * exp(-max(p.y, 0.) * .55) * smoothstep(-6., -16., p.z) + .004; vec3 e = p - uOn.xyz; a += uOn.w * exp(-dot(e, e) * .12); if(a < .004) return 0.;
        vec3 s = p * .062 + vec3(uT * .012, -uT * .040, -uT * .010); float n = texture(tC, s).r * .62 + texture(tC, s * 2.7 + vec3(0., -uT * .045, uT * .02)).r * .38; return a * smoothstep(.30, .72, n + a * .10) * 1.45; }
      void main(){ vec4 q = iP * vec4(v * 2. - 1., texture2D(tZ, v).r * 2. - 1., 1.); q /= q.w; vec3 d = mat3(iV) * q.xyz; float L = length(d); d /= L; vec3 oc = uEye - vec3(6., 4., -22.); float bq = dot(oc, d), cq = dot(oc, oc) - 58. * 58., dq = bq * bq - cq; if(dq < 0.){ gl_FragColor = vec4(0.); return; } dq = sqrt(dq); float t0 = max(7., -bq - dq); L = min(L, min(-bq + dq, t0 + 71.)); float n = 38., st = (L - t0) / n; vec3 c = vec3(0.); float T = 1.; if(st <= 0.){ gl_FragColor = vec4(0.); return; }
        float mu = dot(d, uSun), ph = .55 + 1.5 * pow(max(mu * .5 + .5, 0.), 5.); float t = t0 + st * bay(gl_FragCoord.xy);
        for(int i = 0; i < 38; i++){ vec3 p = uEye + d * t; t += st; if(p.y < -.3) break; float a = dens(p); if(a < .002) continue; vec4 s = uL * vec4(p, 1.); s.xyz = s.xyz / s.w * .5 + .5; s.xyz = s.xyz; float lit = 1.; if(s.x > 0. && s.x < 1. && s.y > 0. && s.y < 1.) lit = step(s.z - .002, unp(texture2D(tS, s.xy)));
          float al = 1. - exp(-a * st * .095 * uK); vec3 l = vec3(.33,.45,.53) * (.40 + .4 * clamp(p.y / 14., 0., 1.)) + vec3(1.05,.80,.62) * lit * ph * .62; c += T * al * l; T *= 1. - al; if(T < .02) break; } gl_FragColor = vec4(c, 1. - T); }`,
      { tZ: null, tS: null, tC: c3, iP: cam.projectionMatrixInverse, iV: cam.matrixWorld, uL: sun.shadow.matrix, uEye: cam.position, uSun: G.uSun.value, uT: 0, uK: 1, uB: B.map((b) => b[0]), uC: B.map((b) => b[1]), uOn: this.on.value });
    { const f = this.m.fragmentShader; this.m.fragmentShader = f.replace('s.xyz = s.xyz / s.w * .5 + .5;', 's.xyz /= s.w;'); }
    this.bl = gpu.mat(`uniform sampler2D tA; uniform vec2 px; void main(){ vec4 s = vec4(0.); for(int y = -2; y < 2; y++) for(int x = -2; x < 2; x++) s += texture2D(tA, v + (vec2(x, y) + .5) * px); gl_FragColor = s / 16.; }`, { tA: null, px: new T.Vector2() });
    const q = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, uniforms: { tA: { value: this.b.texture }, uRes: { value: new T.Vector2() } }, vertexShader: VS_, fragmentShader: 'varying vec2 v; uniform sampler2D tA; void main(){ gl_FragColor = texture2D(tA, v); }' })); q.frustumCulled = false; q.renderOrder = 5; q.layers.set(1); scene.add(q); this.q = q;
    this.spray(scene);
  }
  size(w, h, k) { this.a.setSize(w / k | 0, h / k | 0); this.b.setSize(w / k | 0, h / k | 0); this.bl.uniforms.px.value.set(k / w, k / h); }
  march(t, z, sun) { if (!sun.shadow.map) return; const u = this.m.uniforms; u.uT.value = t; this.g.go(this.m, this.a, { tZ: z, tS: sun.shadow.map.texture }); this.g.go(this.bl, this.b, { tA: this.a.texture }); }
  spray(scene) {
    const R = rng(41), rr = (a, b) => a + (b - a) * R(), n = 15000, A = new Float32Array(n * 4), B = new Float32Array(n * 4); this.n = n;
    for (let i = 0; i < n; i++) { const c = R(); let p, v, life; const j = (s) => (R() + R() + R() - 1.5) * s;
      if (c < .36) { p = at(rr(-5.4, 3), 5.4 + j(1.4), .1); const k = R() ** 2; v = at(j(4), j(5) + 2.2, 2 + 8.5 * k).sub(at(0, 0, 0)); life = v.y / 4.9 + .1; }                              // thrown up from the pool
      else if (c < .52) { p = at(rr(2.8, 7.2), 5.8 + j(1), .1); const k = R() ** 2; v = at(j(3), j(4) + 1.6, 1.5 + 6 * k).sub(at(0, 0, 0)); life = v.y / 4.9 + .1; }
      else if (c < .70) { p = at(rr(3.2, 6.8), 2.9 + j(1.1), 7.35); v = at(j(4), 1.6 + j(4), .6 + 4.2 * R() ** 2).sub(at(0, 0, 0)); life = 1.5; }                                             // off the ledge
      else if (c < .76) { p = at(rr(-7.6, -5.6), 2.4 + j(.8), 3.7); v = at(j(2.4), 1.2 + j(2), .5 + 2.6 * R() ** 2).sub(at(0, 0, 0)); life = 1.1; }
      else { const x = R() < .6 ? (R() < .5 ? rr(-6.3, -4.6) : rr(2.2, 3.4)) : rr(-5.2, 6.6), tau = rr(.3, 1.2); p = at(x, .5 + 2.5 * tau, 19 - 4.9 * tau * tau); v = at(j(1.6), 2.6 + j(1.4), -9.81 * tau).sub(at(0, 0, 0)); life = rr(.5, .9); }     // torn from the sheets' edges
      A.set([p.x, p.y, p.z, life], i * 4); B.set([v.x, v.y, v.z, R()], i * 4); }
    const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('ia', new T.InstancedBufferAttribute(A, 4)); g.setAttribute('ib', new T.InstancedBufferAttribute(B, 4)); g.instanceCount = n; this.sg = g;
    const m = new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: G, vertexShader: `attribute vec4 ia, ib; uniform float uT; varying vec2 u; varying float a, lt; void main(){ float r = fract(uT / ia.w + ib.w), t = r * ia.w; float dr = 1. - .18 * t; vec3 p = ia.xyz + ib.xyz * t * dr + vec3(-.25, 0., .1) * t * t - vec3(0., 4.905 * t * t, 0.), w = ib.xyz * dr - vec3(0., 9.81 * t, 0.); vec4 c = viewMatrix * vec4(p, 1.); vec3 e = (viewMatrix * vec4(w, 0.)).xyz; vec2 d = normalize(e.xy + vec2(1e-4)); float s = .010 + .030 * fract(ib.w * 57.); float l = s + length(e.xy) * .011; s = max(s, -c.z * .00045); c.xy += d * position.y * l + vec2(-d.y, d.x) * position.x * s; u = position.xy; a = smoothstep(0., .08, r) * smoothstep(1., .75, r) * (.25 + .6 * fract(ib.w * 31.)); lt = clamp(p.y / 19., 0., 1.); gl_Position = projectionMatrix * c; }`,
      fragmentShader: 'varying vec2 u; varying float a, lt; void main(){ float r = dot(u, u); gl_FragColor = vec4(mix(vec3(.50,.60,.66), vec3(1.25,1.0,.80), .25 + .6 * lt), a * smoothstep(1., .15, r)); }' });
    const o = new T.Mesh(g, m); o.frustumCulled = false; o.renderOrder = 6; o.layers.set(1); scene.add(o);
    const sn = 1300, a = new Float32Array(sn * 3).map(() => Math.random()), sg = new T.BufferGeometry(); sg.setAttribute('position', new T.BufferAttribute(a, 3)); this.px = { value: 1 };
    const s = new T.Points(sg, new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...G, uPx: this.px }, vertexShader: 'uniform float uT, uPx; varying float a; void main(){ vec3 p = position; float k = fract(p.x * 91.7); p.y = fract(p.y - uT * (.024 + .025 * k)); p.x = fract(p.x + uT * (.02 + .02 * k) + sin(uT * .7 + k * 40.) * .006); vec3 w = vec3(-14., 0., -18.) + p * vec3(30., 13., 23.); vec4 m = viewMatrix * vec4(w, 1.); a = smoothstep(.0, .1, p.y) * smoothstep(1., .85, p.y) * smoothstep(.8, 2.8, -m.z) * smoothstep(22., 12., -m.z); gl_PointSize = a > .01 ? uPx * (9. + 13. * k) / -m.z : 0.; gl_Position = projectionMatrix * m; }', fragmentShader: 'varying float a; void main(){ float r = length(gl_PointCoord - .5); gl_FragColor = vec4(vec3(1.05,1.,.98), a * smoothstep(.5, .12, r) * .75); }' })); s.frustumCulled = false; s.renderOrder = 8; s.layers.set(1); scene.add(s);
  }
}
const VS_ = 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }';
