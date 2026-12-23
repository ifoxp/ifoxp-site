// The water of the place. The fall: sheets that leave the lip and fall as water falls (every thread keeps the moment it
// left the edge, so it speeds up, stretches and tears by itself), and part under the pointer. The pool: a real flow on
// the GPU (velocity, pressure, foam carried by it, ripples), glass below, the mirrored gorge above.
import { T, G, NOISE, dress, noise, ss, rng } from '../common.js';
import { F, at, shore } from './place.js';
const g_ = 9.81;
const VS = 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }';
export class Gpu {                                          // full-screen passes
  constructor(ren) { this.r = ren; this.s = new T.Scene(); this.c = new T.OrthographicCamera(); this.q = new T.Mesh(new T.PlaneGeometry(2, 2)); this.q.frustumCulled = false; this.s.add(this.q); }
  rt(w, h, o = {}) { return new T.WebGLRenderTarget(w, h, { type: T.HalfFloatType, format: T.RGBAFormat, depthBuffer: false, minFilter: T.LinearFilter, magFilter: T.LinearFilter, ...o }); }
  mat(f, u = {}, o = {}) { const m = new T.ShaderMaterial({ vertexShader: VS, fragmentShader: 'varying vec2 v;\n' + f, uniforms: Object.fromEntries(Object.entries(u).map(([k, x]) => [k, x && x.isU ? x : { value: x }])), depthTest: false, depthWrite: false, ...o }); if (!o.blending) m.blending = T.NoBlending; (this.all ||= []).push(m); return m; }
  go(m, t, set) { for (const k in set) m.uniforms[k].value = set[k]; this.q.material = m; this.r.setRenderTarget(t); this.r.render(this.s, this.c); }
}

const PER = `float hp(vec2 i, float n){ i = mod(i, n); return h1(i + n * 1.7); }
  float pn(vec2 p, float n){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hp(i, n), hp(i+vec2(1,0), n), f.x), mix(hp(i+vec2(0,1), n), hp(i+vec2(1,1), n), f.x), f.y); }
  float pf(vec2 u, float n, int o){ float a = 0., s = .5, w = 0.; for(int i = 0; i < 6; i++){ if(i >= o) break; a += pn(u * n, n) * s; w += s; n *= 2.; s *= .55; } return a / w; }`;
export const bake = (gpu) => bakery(gpu).go();
/** the two sheets of water marks: their programs asked for early, drawn when they are ready */
export function bakery(gpu) {
  const o = { type: T.UnsignedByteType, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, wrapS: T.RepeatWrapping, wrapT: T.RepeatWrapping, anisotropy: 8 }, a = gpu.rt(1024, 1024, o), b = gpu.rt(1024, 1024, o);
  // broad unrest | fine unrest | clots with a blunt head and a drawn-out tail | threads
  const m1 = gpu.mat(`${NOISE}${PER} float clot(vec2 u, vec2 n, float sd){ vec2 p = u * n, c = floor(p); float r = 0.; for(int j = -2; j <= 1; j++) for(int i = -1; i <= 1; i++){ vec2 k = c + vec2(i, j), w = mod(k, n) + sd; vec2 o = k + vec2(h1(w + 3.1), h1(w + 7.7)); float a = p.y - o.y; if(a < 0.) continue;
        float s = .35 + .65 * h1(w + 1.3), wd = (.12 + .4 * s) * (1. - exp(-a * 7.)) * (1. - .35 * a); r = max(r, s * exp(-a * 1.7) * smoothstep(0., .05, a) * smoothstep(1., .25, abs(p.x - o.x + sin(a * 3. + w.x) * .06) / max(wd, .01))); } return r; }
      void main(){ vec2 w = v + (vec2(pf(v + .3, 8., 4), pf(v.yx + .7, 8., 4)) - .5) * .05; gl_FragColor = vec4(pf(w, 6., 6), pf(w + .5, 40., 4), max(clot(w, vec2(16., 6.), 0.), .8 * clot(w + .37, vec2(37., 13.), 40.)), pf(vec2(v.x, v.y * .12 + pf(v, 8., 3) * .05), 64., 3)); }`);
  // lace of foam | bubbles | small waves (slope x, slope z)
  const m2 = gpu.mat(`${NOISE}${PER} vec2 vo(vec2 u, float n){ vec2 p = u * n, c = floor(p); float a = 9., b = 9.; for(int j = -1; j <= 1; j++) for(int i = -1; i <= 1; i++){ vec2 k = c + vec2(i, j), w = mod(k, n); vec2 o = k + .15 + .7 * vec2(h1(w + 2.1), h1(w + 5.7)); float d = length(p - o); if(d < a){ b = a; a = d; } else b = min(b, d); } return vec2(a, b); }
      float hw(vec2 u){ return pf(u, 9., 5) * .7 + .3 * (1. - abs(pf(u + .3, 13., 4) * 2. - 1.)); }
      void main(){ vec2 w = v + (vec2(pf(v, 7., 4), pf(v.yx + .4, 7., 4)) - .5) * .11; vec2 a = vo(w, 14.), b = vo(w + .2, 37.), c = vo(w * 1. + .6, 90.); float l = smoothstep(.20, .0, a.y - a.x) * .9 + smoothstep(.24, .0, b.y - b.x) * .55 + smoothstep(.3, 0., c.y - c.x) * .3; l *= .35 + 1.1 * pf(v + .1, 6., 5);
        float e = 1. / 1024.; vec2 s = vec2(hw(v + vec2(e, 0.)) - hw(v - vec2(e, 0.)), hw(v + vec2(0., e)) - hw(v - vec2(0., e))) / e * .5; gl_FragColor = vec4(l, smoothstep(.5, .1, c.x) * .6 + smoothstep(.45, .1, b.x) * .4, s * .055 + .5); }`);
  return { list: [m1, m2], go() { gpu.go(m1, a); gpu.go(m2, b); return [a.texture, b.texture]; } };
}

// x from, x to, height, foot, push off the edge, base distance out, breaking from the start, streams, layers
export const FALLS = [
  { a: -5.2, b: 2.7, y0: 19, y1: -.1, v: 2.5, o: .15, br: 0, thin: 0, L: 3 },
  { a: 3.3, b: 6.7, y0: 18.7, y1: 7.0, v: 1.7, o: .2, br: 0, thin: .06, L: 2 },
  { a: 2.7, b: 7.3, y0: 7.35, y1: -.1, v: 1.5, o: 4.0, br: .75, thin: .10, L: 2 },
  { a: -7.4, b: -5.7, y0: 18.9, y1: 3.4, v: 1.5, o: .1, br: .25, thin: .16, L: 1 },
  { a: -8.6, b: -5.5, y0: 3.7, y1: -.1, v: 1.2, o: 4.0, br: .9, thin: .16, L: 1 },
];
export class Curtains {
  constructor(scene, nt) {
    this.n = 512; this.sp = 5; this.d = new Uint8Array(this.n * this.n); this.t = new T.DataTexture(this.d, this.n, this.n, T.RedFormat); this.t.wrapT = T.RepeatWrapping; this.t.minFilter = this.t.magFilter = T.LinearFilter; this.t.needsUpdate = true; this.row = null;
    this.m = []; this.u = { tN: { value: nt }, tM: { value: this.t }, uKeep: { value: 0 }, uReal: { value: 0 }, tK_: { value: null }, uRs: { value: new T.Vector2(1, 1) } };
    FALLS.forEach((f, fi) => { for (let l = 0; l < f.L; l++) this.sheet(scene, f, fi, l); });
  }
  sheet(scene, f, fi, l) {
    const Tm = Math.sqrt(2 * (f.y0 - f.y1) / g_), t0 = -.16, NX = Math.round((f.b - f.a) * 7), NY = 84, P = [], U = [], E = [], I = [], off = (l - (f.L - 1) / 2) * .55, w = f.b - f.a; this.dur = Math.max(this.dur || 0, Tm);
    for (let j = 0; j <= NY; j++) for (let i = 0; i <= NX; i++) { const k = i / NX, x = f.a + w * k, tau = t0 + (Tm - t0) * j / NY, tp = Math.max(0, tau), lip = noise(x * .8, fi * 7.7, 2) * .28 + noise(x * 2.3, fi, 5) * .1, v = f.v * (1 + noise(x * .45, fi * 3.1 + 9) * .35) , grow = 1 + tp * .05, xx = (x - (f.a + f.b) / 2) * grow + (f.a + f.b) / 2;
      const p = at(xx, f.o + v * tau + off * ss(0, .5, tau) + lip, f.y0 - g_ * tp * tp / 2 - lip * 1.1 - (tau < 0 ? tau * .1 : 0)); P.push(p.x, p.y, p.z); U.push(x, tau); E.push(k); }
    for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) { const a = j * (NX + 1) + i, b = a + NX + 1; I.push(a, b, a + 1, a + 1, b, b + 1); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setAttribute('ed', new T.Float32BufferAttribute(E, 1)); g.setIndex(I); g.computeVertexNormals();
    const own = { uS: { value: new T.Vector4(fi * 3.7 + l * 1.31, l / Math.max(1, f.L - 1), f.br, f.thin) }, uTm: { value: Tm }, uTop: { value: f.y0 }, uW: { value: w } }, m = dress(new T.MeshStandardMaterial({ roughness: .5, side: T.DoubleSide, transparent: true, depthWrite: false }), { key: 'curtain', u: { ...this.u, ...own },
      vPars: 'attribute float ed; varying vec2 vU; varying float vEd;', v: 'vU = uv; vEd = ed;',
      fPars: `varying vec2 vU; varying float vEd; uniform sampler2D tN, tM, tK_; uniform vec2 uRs; uniform vec4 uS; uniform float uTm, uTop, uW, uKeep, uReal; float d_, f_, br_, gap_;
        // how much water stands at x, for a thread that left the edge at time s and has been falling for tau
        float body(float x, float s, float tau, float br){ vec2 q = vec2(x, s); float w = (texture2D(tN, vec2(x * .06 + uS.x, s * .11)).r - .5) * (.25 + .5 * tau); x += w;
          vec4 a = texture2D(tN, vec2(x * .050 + uS.x * .37, s * .17 + uS.x)), b = texture2D(tN, vec2(x * .11 + uS.x * .71, s * .30)), c = texture2D(tN, vec2(x * .33 + w * .3, s * .70 + uS.x));
          float broad = a.r * .6 + b.r * .4, clot = max(a.b, b.b * .8) ; float smooth_ = .72 + (broad - .5) * .9 + (b.a - .5) * .5; float torn = broad * .85 + clot * .62 - .10 + (c.r - .5) * .42 + (c.g - .5) * .16 + (b.a - .5) * .22; return mix(smooth_, torn, br); }`,
      color: `{ float tau = max(vU.y, 0.), s = uT - vU.y, k = tau / uTm; br_ = clamp(smoothstep(.04, .85, tau) + uS.z, 0., 1.); d_ = body(vU.x, s, tau, br_);
        // the part that something stopped on its way down is missing below that place
        float mk = texture2D(tM, vec2((vU.x + 12.) / 24. + (texture2D(tN, vec2(vU.x * .2, s * .5)).r - .5) * .03 * (1. + tau), s / 5.)).r; gap_ = 4. * mk * (1. - mk); d_ += gap_ * .22;
        float ed = min(vEd, 1. - vEd) * uW; float edge = smoothstep(.0, .5 + .5 * tau, ed + (texture2D(tN, vec2(vU.x * .1, s * .3)).r - .5) * .9 * min(1., tau + .3)); float thr = mix(.10, .27 + uS.y * .07 + uS.w + k * .05, br_) + (1. - edge) * .55 + mk * 1.3; if(uKeep > .5){ vec2 ku = gl_FragCoord.xy / uRs + vec2(0., (texture2D(tN, vec2(vU.x * .13, s * .4)).r - .5) * .05); vec2 kv = texture2D(tK_, ku).rg; thr += smoothstep(.3, .7, kv.g) * 1.15 + smoothstep(.15, .8, kv.r) * .27; }
        float al = smoothstep(thr - .05, thr + mix(.05, .20, br_), d_); f_ = clamp(smoothstep(.02, .5, tau + (texture2D(tN, vec2(vU.x * .3, s * .1)).a - .5) * .5) + uS.z, 0., 1.); f_ *= smoothstep(thr, thr + .3, d_) * .5 + .5;
        al *= smoothstep(-.16, -.05, vU.y) * mix(.62, .97, f_); al *= smoothstep(.02, .55, vWP.y + (texture2D(tN, vec2(vU.x * .4, s * .3)).r - .5) * .6 + step(1., uTop - 19. + 12. * step(uTm, 1.7)) * 0.); al *= 1. - uReal * smoothstep(.02, .75, tau) * .86; if(al < .006) discard;
        diffuseColor.a = al; float deep = smoothstep(thr, thr + .5, d_); diffuseColor.rgb = mix(vec3(.05,.13,.13), mix(vec3(.30,.41,.46), vec3(.93,.95,.96), deep), f_); }`,
      rough: 'roughnessFactor = mix(.08, .65, f_);',
      normal: `{ float s = uT - vU.y, tau = max(vU.y, 0.); float ex = .07, es = .045; float dx = body(vU.x + ex, s, tau, br_) - d_, ds = body(vU.x, s + es, tau, br_) - d_; vec3 tx = vec3(${F.t.x.toFixed(3)}, 0., ${F.t.z.toFixed(3)}), n0 = vec3(${F.n.x.toFixed(3)}, .12, ${F.n.z.toFixed(3)}); float k = mix(1.2, 2.6, br_); vec3 n = normalize(n0 - tx * dx * k * 2.2 - vec3(0., 1., 0.) * ds * k * .9); normal = normalize((viewMatrix * vec4(n, 0.)).xyz); }`,
      glow: `{ vec3 v_ = normalize(vWP - cameraPosition); float th = 1. - smoothstep(.2, .95, d_); vec3 warm = vec3(1.,.70,.42), cold = vec3(.20,.31,.36);
        float sunk = clamp(vWP.y / 19., 0., 1.); totalEmissiveRadiance += diffuseColor.rgb * f_ * (warm * (.22 + .5 * th) * pow(sunk, .7) * .7 + cold * .34);           // light that comes through from behind and scatters inside
        totalEmissiveRadiance += (1. - f_) * vec3(.05,.16,.15) * .5; }` });
    m.envMapIntensity = 1.2; const o = new T.Mesh(g, m); o.receiveShadow = true; o.renderOrder = 2 + (fi === 2 || fi === 4 ? .5 : 0) + l * .1; o.layers.set(1); scene.add(o); this.m.push(o);
  }
  thin() { this.m.forEach((o, i) => { if (i === 1 || i === 4 || i === 6) o.visible = false; }); }
  // something stands in the falling water: list of [x, half width, height]. What passes there now will be missing below.
  update(t, list) {
    const n = this.n, row = Math.floor((t + .4) / this.sp * n); if (this.row === null) this.row = row - 1; const clear = (r) => { r = ((r % n) + n) % n; this.d.fill(0, r * n, r * n + n); };
    for (let r = Math.max(this.row + 1, row - n); r <= row; r++) clear(r + 1); this.row = row; 
    // each stands like the ridge of a roof: the water strikes its top and runs off to both sides
    for (const e of list) { const was = e.s; e.s = e.s || new Float32Array(n).fill(NaN); if (!was) e.s.fill(NaN); for (let i = 0; i < n; i++) { const x = (i + .5) / n * 24 - 12, dx = Math.abs(x - e[0]), k = dx / e[1]; if (k > 1.25) { e.s[i] = NaN; continue; }
        const H = F.H - e[2] + dx * (e[4] ?? 1.5) + noise(x * 2.1, t * 2.4, 3) * .5 + noise(x * 6, t * 5, 8) * .22; if (H < .15 || H > 19) { e.s[i] = NaN; continue; } const s1 = t - Math.sqrt(2 * H / g_), s0 = isNaN(e.s[i]) ? s1 - .02 : e.s[i], vv = 255 * ss(1.25, .85, k) * (e[3] ?? 1); for (let r = Math.floor(Math.min(s0, s1) / this.sp * n), z = Math.floor(Math.max(s0, s1) / this.sp * n) + 1; r <= z; r++) { const q = ((r % n) + n) % n * n + i; if (vv > this.d[q]) this.d[q] = vv; } e.s[i] = s1; } }
    this.t.needsUpdate = true;
  }
}

// ---------- the pool ----------
export const BOX = { x: -36, z: -44, w: 66, d: 53 };
export class Pool {
  constructor(gpu, scene, nt, ft, q = 1) {
    this.g = gpu; const V = [320 * q | 0, 256 * q | 0], D = [1280 * q | 0, 1024 * q | 0], W = [660 * q | 0, 530 * q | 0]; const mk = (s, o) => [gpu.rt(...s, o), gpu.rt(...s, o)]; this.vel = mk(V); this.pr = mk(V); this.div = gpu.rt(...V); this.foam = mk(D); this.wav = mk(W);
    const n = 256, a = new Uint8Array(n * n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) a[j * n + i] = 255 * ss(.3, -.7, shore(BOX.x + (i + .5) / n * BOX.w, BOX.z + (j + .5) / n * BOX.d)); const mask = this.mask = new T.DataTexture(a, n, n, T.RedFormat); mask.minFilter = mask.magFilter = T.LinearFilter; mask.needsUpdate = true;
    // where the falls strike the pool: from x z to x z, strength
    this.hit = [[-4.8, 2.4, 5.4, 1], [3.0, 7.0, 6.0, .55], [-8.2, -5.8, 5.2, .25]].map(([a, b, o, k]) => { const p = at(a, o), q = at(b, o); return { v: new T.Vector4(p.x, p.z, q.x, q.z), k }; });
    const C = { tK: mask, uT: Object.assign(G.uT, { isU: true }), uH_: this.hit.map((h) => h.v), uHk: this.hit.map((h) => h.k), dt: .016 };
    const pre = `uniform sampler2D tK; uniform vec4 uH_[3]; uniform float uHk[3], uT, dt; const vec2 B0 = vec2(${BOX.x}., ${BOX.z}.), BS = vec2(${BOX.w}., ${BOX.d}.); ${NOISE}
      float hit(vec2 p, float r){ float a = 0.; for(int i = 0; i < 3; i++){ vec2 e = uH_[i].zw - uH_[i].xy, q = p - uH_[i].xy; float d = length(q - e * clamp(dot(q, e) / dot(e, e), 0., 1.)); a += uHk[i] * exp(-d * d / (r * r)); } return a; }`;
    this.mV = gpu.mat(`${pre} uniform sampler2D tV; uniform vec4 uP; void main(){ vec2 p = B0 + v * BS; vec2 q = v - texture2D(tV, v).xy * dt / BS; vec2 u = texture2D(tV, q).xy; float h = hit(p, 3.2);
        float a = (vn(vec3(p * .33, uT * .35)) + .5 * vn(vec3(p * .8, uT * .6))) * 12.; u += vec2(cos(a), sin(a)) * h * 16. * dt; float b = vn(vec3(p * .22 + 9., uT * .12)) * 12.6; u += vec2(cos(b), sin(b)) * .5 * dt;
        vec2 e = p - uP.xy; u += uP.zw * exp(-dot(e, e) * 1.2); u *= 1. - .10 * dt; gl_FragColor = vec4(u * texture2D(tK, v).r, 0., 1.); }`, { ...C, tV: null, uP: new T.Vector4() });
    this.mD = gpu.mat(`${pre} uniform sampler2D tV; uniform vec2 px; void main(){ vec2 p = B0 + v * BS; float d = (texture2D(tV, v + vec2(px.x, 0.)).x - texture2D(tV, v - vec2(px.x, 0.)).x) * .5 + (texture2D(tV, v + vec2(0., px.y)).y - texture2D(tV, v - vec2(0., px.y)).y) * .5; gl_FragColor = vec4(d - hit(p, 1.9) * .16 * (.75 + .5 * vn(vec2(uT * 2., p.x))), 0., 0., 1.); }`, { ...C, tV: null, px: new T.Vector2(1 / V[0], 1 / V[1]) });
    this.mP = gpu.mat(`uniform sampler2D tP, tD, tK; uniform vec2 px; float c; float s(vec2 o){ vec2 u = v + o * px; if(u.x < 0. || u.y < 0.) return 0.; float k = texture2D(tK, u).r; return mix(c, texture2D(tP, u).r, step(.3, k)); } void main(){ c = texture2D(tP, v).r; gl_FragColor = vec4((s(vec2(1,0)) + s(vec2(-1,0)) + s(vec2(0,1)) + s(vec2(0,-1)) - texture2D(tD, v).r) * .25, 0., 0., 1.); }`, { tP: null, tD: null, tK: mask, px: new T.Vector2(1 / V[0], 1 / V[1]) });
    this.mG = gpu.mat(`uniform sampler2D tP, tV, tK; uniform vec2 px; void main(){ vec2 g = vec2(texture2D(tP, v + vec2(px.x, 0.)).r - texture2D(tP, v - vec2(px.x, 0.)).r, texture2D(tP, v + vec2(0., px.y)).r - texture2D(tP, v - vec2(0., px.y)).r) * .5; vec2 u = texture2D(tV, v).xy - g; gl_FragColor = vec4(clamp(u, -9., 9.) * texture2D(tK, v).r, 0., 1.); }`, { tP: null, tV: null, tK: mask, px: new T.Vector2(1 / V[0], 1 / V[1]) });
    this.mF = gpu.mat(`${pre} uniform sampler2D tV, tF, tN; uniform vec4 uDrop[4]; void main(){ vec2 p = B0 + v * BS; vec2 q = v - texture2D(tV, v).xy * dt / BS; vec2 q2 = v - texture2D(tV, (v + q) * .5).xy * dt / BS; float f = texture2D(tF, q2).r; float n = texture2D(tN, p * .11 + uT * vec2(.05, .02)).r * .6 + texture2D(tN, p * .37 - uT * .07).g * .5;
        f += hit(p, 1.7) * 5. * dt * smoothstep(.35, .75, n); for(int i = 0; i < 4; i++){ vec2 e = p - uDrop[i].xy; f += uDrop[i].w * exp(-dot(e, e) / (uDrop[i].z * uDrop[i].z)) * dt * 6.; } f *= exp(-dt * mix(.42, .13, smoothstep(.1, .8, f))); gl_FragColor = vec4(clamp(f, 0., 1.6) * step(.02, texture2D(tK, v).r), 0., 0., 1.); }`, { ...C, tV: null, tF: null, tN: nt, uDrop: [0, 1, 2, 3].map(() => new T.Vector4(0, 0, 1, 0)) });
    this.mW = gpu.mat(`${pre} uniform sampler2D tW; uniform vec2 px; uniform vec4 uDrop[4]; void main(){ vec4 c = texture2D(tW, v); vec2 p = B0 + v * BS; float k = texture2D(tK, v).r; float a = texture2D(tW, v + vec2(px.x, 0.)).r + texture2D(tW, v - vec2(px.x, 0.)).r + texture2D(tW, v + vec2(0., px.y)).r + texture2D(tW, v - vec2(0., px.y)).r; float h = c.r + (c.r - c.g) * .992 + (a * .25 - c.r) * .62;
        float r = h1(floor(p * 2.6) + floor(uT * 26.)); h += hit(p, 1.8) * step(.9, r) * .06 * (h1(floor(p * 2.6) + 7. + floor(uT * 26.)) - .4); for(int i = 0; i < 4; i++){ vec2 e = p - uDrop[i].xy; h -= uDrop[i].w * exp(-dot(e, e) / (uDrop[i].z * uDrop[i].z)) * .05; } h *= .997 * mix(.8, 1., step(.25, k)); gl_FragColor = vec4(clamp(h, -.6, .6), c.r, 0., 1.); }`, { ...C, tW: null, px: new T.Vector2(1 / W[0], 1 / W[1]), uDrop: this.mF.uniforms.uDrop.value });
    this.drops = this.mF.uniforms.uDrop.value; this.push = this.mV.uniforms.uP.value; this.it = 14; this.wq = W;
    // the surface
    this.mir = gpu.rt(4, 4, { depthBuffer: true, samples: 0 }); this.cam = new T.PerspectiveCamera(); this.uM = { value: new T.Matrix4() };
    const N = 90, geom = new T.PlaneGeometry(1, 1, 1, 1); geom.rotateX(-Math.PI / 2); geom.scale(240, 1, 260); geom.translate(-60, 0, -120);
    const u = this.u = { tN: { value: nt }, tFo: { value: ft }, tV: { value: null }, tF: { value: null }, tW: { value: null }, tC: { value: null }, tZ: { value: null }, tR: { value: this.mir.texture }, uM: this.uM, uRes: { value: new T.Vector2() }, iP: { value: null }, uWp: { value: new T.Vector2(1 / W[0], 1 / W[1]) }, uIce: { value: mask }, uLk: { value: 0 } };
    const m = dress(new T.MeshStandardMaterial({ roughness: .1, transparent: true }), { key: 'pool', u, vPars: '', 
      fPars: `uniform sampler2D tN, tFo, tV, tF, tW, tC, tZ, tR, uIce; uniform mat4 uM, iP; uniform vec2 uRes, uWp; uniform float uLk; float fo_, wd_; vec3 floe(vec2 p, float s){ p /= s; vec2 c = floor(p); float a = 9., b = 9.; vec2 id = c; for(int j = -1; j <= 1; j++) for(int i = -1; i <= 1; i++){ vec2 k = c + vec2(i, j), o = k + .12 + .76 * vec2(h1(k + 2.1), h1(k + 5.7)); float d = length(p - o); if(d < a){ b = a; a = d; id = k; } else b = min(b, d); } return vec3((b - a) * s, h1(id + 3.3), h1(id + 8.1)); } vec3 wn_; const vec2 B0 = vec2(${BOX.x}., ${BOX.z}.), BS = vec2(${BOX.w}., ${BOX.d}.);
        float vz(vec2 u){ vec4 q = iP * vec4(0., 0., texture2D(tZ, u).r * 2. - 1., 1.); return -q.z / q.w; }`,
      color: `{ vec2 p = vWP.xz, b = (p - B0) / BS; float in_ = step(0., b.x) * step(b.x, 1.) * step(0., b.y) * step(b.y, 1.); vec2 vel = mix(vec2(-.35, -.8), texture2D(tV, b).xy, in_ * smoothstep(0., .08, min(b.x, b.y))); float dist = distance(vWP, cameraPosition);
        // small waves carried by the flow: two copies that take turns, so they never smear
        float c0 = fract(uT * .34), c1 = fract(uT * .34 + .5), wt = abs(c0 * 2. - 1.); vec2 o = vel * 2.9; vec2 a0 = p - o * c0, a1 = p - o * c1 + 3.7; float sp = clamp(length(vel) * .55, 0., 1.);
        #define TW(s) mix(texture2D(tFo, a0 * s), texture2D(tFo, a1 * s), wt)
        vec4 f1 = TW(.10), f2 = TW(.27), f3 = TW(.71); vec2 sl = (f1.ba - .5) * 1.0 + (f2.ba - .5) * .9 + (f3.ba - .5) * .28; vec2 q = p * .045 + vec2(uT * .011, -uT * .016); sl += (texture2D(tFo, q).ba - .5) * .7; sl *= mix(.16, .85, sp) * mix(1., .45, smoothstep(12., 60., dist));
        vec2 hx = vec2(texture2D(tW, b + vec2(uWp.x, 0.)).r - texture2D(tW, b - vec2(uWp.x, 0.)).r, texture2D(tW, b + vec2(0., uWp.y)).r - texture2D(tW, b - vec2(0., uWp.y)).r) * 4.2 * in_; sl += hx; wn_ = normalize(vec3(-sl.x, 1., -sl.y));
        vec2 su = gl_FragCoord.xy / uRes; float me = -(viewMatrix * vec4(vWP, 1.)).z; wd_ = max(vz(su) - me, 0.);
        float cov = texture2D(tF, b + sl * .004).r * in_; float lace = f1.r * .5 + f2.r * .55 + f3.r * .35; fo_ = smoothstep(1.02 - cov * .95, 1.5 - cov * .75, lace * .75 + .28) ; fo_ = max(fo_, smoothstep(.75, 1.25, cov + (f3.g - .5) * .5)); 
        // the edge of the ice, where the water stands still
        float sh = texture2D(uIce, b).r; float ice = smoothstep(.45, .40, sh + (fb(p * 1.1) - .5) * .5 + (vn(p * 6.) - .5) * .06) * in_ * step(-15., p.y + p.x * .4); fo_ = max(fo_ * (1. - ice), 0.);
        if(uLk > .5){ sl *= mix(1., .35, smoothstep(60., 320., dist)); wn_ = normalize(vec3(-sl.x, 1., -sl.y)); float out_ = 1. - smoothstep(-52., -72., -(-p.y)) ; out_ = smoothstep(46., 74., distance(p, vec2(2., -21.))); vec2 w_ = p + (vec2(fb(p * .07), fb(p.yx * .07 + 5.)) - .5) * 9.; vec3 A_ = floe(w_, 17.), B_ = floe(w_ + 40., 6.); float cov_ = smoothstep(.42, .66, fb(p * .011 + 1.3) + .30 * smoothstep(14., 1., wd_) + .10 * (fb(p * .06) - .5)); 
          float g_ = max(1. - smoothstep(.25, .25 + dist * .004, .9 - A_.x), 0.); float fa = smoothstep(.35, .35 + .3 + dist * .003, A_.x) * step(A_.y, cov_ * 1.02), fb_ = smoothstep(.22, .4 + dist * .003, B_.x) * step(B_.y, cov_ * .75) * (1. - fa); ice = max(ice, max(fa, fb_) * out_); }
        float rim = smoothstep(.30, .0, wd_) * smoothstep(.2, .6, f3.r + f2.g * .5) * .6; fo_ = max(fo_, rim);
        diffuseColor.rgb = mix(vec3(.80,.85,.87) * fo_, mix(vec3(.55,.66,.71) * (.7 + .5 * fb(p * 3.)), vec3(.70,.76,.83) * (.72 + .4 * fb(p * .5)), uLk), ice); diffuseColor.a = smoothstep(.0, .05, wd_); fo_ = max(fo_, ice * .92); }`,
      rough: 'roughnessFactor = mix(mix(.28, .55, smoothstep(8., 40., distance(vWP, cameraPosition))), .75, fo_);',
      normal: 'normal = normalize((viewMatrix * vec4(normalize(mix(wn_, vec3(0.,1.,0.), fo_ * .3)), 0.)).xyz);',
      glow: `{ vec3 v_ = normalize(vWP - cameraPosition); float nv = max(dot(-v_, wn_), .02); vec2 su = gl_FragCoord.xy / uRes; float me = -(viewMatrix * vec4(vWP, 1.)).z; vec2 of = wn_.xz * min(wd_, 1.5) * .22 / max(me * .12, 1.); vec2 ru = clamp(su + of, .001, .999); if(vz(ru) < me) ru = su; float th = max(vz(ru) - me, 0.);
        vec3 un = texture2D(tC, ru).rgb * exp(-th * vec3(.62, .22, .20)) ; un = mix(vec3(.010,.052,.058) * (1. + 1.8 * texture2D(tF, (vWP.xz - B0) / BS).r), un, exp(-th * .42));
        vec4 mp = uM * vec4(vWP + vec3(wn_.x * 2.4, 0., wn_.z * 2.4) * clamp(me * .06, .25, 1.6), 1.); vec3 rf = texture2D(tR, clamp(mp.xy / mp.w * .5 + .5, .002, .998)).rgb; float fr = .02 + .98 * pow(1. - nv, 5.); fr = mix(fr, .55, smoothstep(.8, 1., fr) * .5);
        totalEmissiveRadiance += mix(un, rf, fr) * (1. - fo_) ; }` });
    m.envMapIntensity = .35; const o = this.mesh = new T.Mesh(geom, m); o.position.y = 0; o.receiveShadow = true; o.frustumCulled = false; o.renderOrder = 1; o.layers.set(1); scene.add(o);
    // the card is asked whether any water was seen; while none is, there is nothing to mirror
    this.wet = 1; this.need = false; const gl = gpu.r.getContext(); let oq = null, st = 0; o.onBeforeRender = () => { if (st === 2 && gl.getQueryParameter(oq, gl.QUERY_RESULT_AVAILABLE)) { const w = gl.getQueryParameter(oq, gl.QUERY_RESULT) ? 1 : 0; if (w && !this.wet) this.need = true; this.wet = w; st = 0; } if (st) return; oq ||= gl.createQuery(); gl.beginQuery(gl.ANY_SAMPLES_PASSED_CONSERVATIVE, oq); st = 1; }; o.onAfterRender = () => { if (st === 1) { gl.endQuery(gl.ANY_SAMPLES_PASSED_CONSERVATIVE); st = 2; } };
  }
  sim(dt) {
    const g = this.g, sw = (a) => { const t = a[0]; a[0] = a[1]; a[1] = t; };
    g.go(this.mV, this.vel[1], { tV: this.vel[0].texture, dt }); sw(this.vel); g.go(this.mD, this.div, { tV: this.vel[0].texture }); for (let i = 0; i < this.it; i++) { g.go(this.mP, this.pr[1], { tP: this.pr[0].texture, tD: this.div.texture }); sw(this.pr); } g.go(this.mG, this.vel[1], { tP: this.pr[0].texture, tV: this.vel[0].texture }); sw(this.vel);
    g.go(this.mF, this.foam[1], { tV: this.vel[0].texture, tF: this.foam[0].texture, dt }); sw(this.foam); g.go(this.mW, this.wav[1], { tW: this.wav[0].texture }); sw(this.wav);
    Object.assign(this.u.tV, { value: this.vel[0].texture }); this.u.tF.value = this.foam[0].texture; this.u.tW.value = this.wav[0].texture;
  }
  // the gorge as the water sees it: the eye put under the surface, everything below cut away
  mirror(ren, scene, cam, hide = []) {
    if (!this.wet) return; this.need = false;
    const c = this.cam; c.fov = cam.fov; c.aspect = cam.aspect; c.near = cam.near; c.far = cam.far; const p = cam.position, d = new T.Vector3(); cam.getWorldDirection(d); c.position.set(p.x, -p.y, p.z); c.up.set(0, -1, 0); c.lookAt(p.x + d.x, -(p.y + d.y), p.z + d.z); c.updateMatrixWorld(); c.projectionMatrix.copy(cam.projectionMatrix); c.projectionMatrixInverse.copy(cam.projectionMatrixInverse);
    this.uM.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); const pl = new T.Plane(new T.Vector3(0, 1, 0), .02).applyMatrix4(c.matrixWorldInverse), cp = new T.Vector4(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant), e = c.projectionMatrix.elements, q = new T.Vector4((Math.sign(cp.x) + e[8]) / e[0], (Math.sign(cp.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]); cp.multiplyScalar(2 / cp.dot(q)); e[2] = cp.x; e[6] = cp.y; e[10] = cp.z + 1; e[14] = cp.w;
    const v = hide.map((o) => o.visible); hide.forEach((o) => { o.visible = false; }); this.mesh.visible = false; c.layers.enable(1); ren.setRenderTarget(this.mir); ren.clear(); ren.render(scene, c); this.mesh.visible = true; hide.forEach((o, i) => { o.visible = v[i]; });
  }
}
