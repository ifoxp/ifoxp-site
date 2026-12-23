// Water that is there: up to a million drops that leave the lip, fall through the air, break on the rocks they meet, throw
// spray from the pool and shade one another. All of it is counted by the card (WebGPU compute); nothing here could be
// drawn by WebGL. The drops are strewn straight into a sheet of numbers the size of the picture, and shaded from it.
import { T, G, LIGHT } from '../common.js'; import { F } from '../falls/place.js'; import { BOX } from '../falls/water.js';
const GX = 72, GY = 72, GZ = 48, LO = [-11, -.5, -3], SZ = [22, 24, 18], IM = 256, HM = { x: -12, z: -4, w: 24, top: 9.6, deep: 12 };
const COMMON = /* wgsl */`
struct U { vp : mat4x4f, sun : vec4f, hand : vec4f, hv : vec4f, res : vec2f, dt : f32, t : f32, n : f32, k : f32, shut : f32, frame : u32, eye : vec4f, sh : mat4x4f, burst : vec4f, px : vec4f };
const GR = vec3i(${GX}, ${GY}, ${GZ}); const LO = vec3f(${LO.map((v) => v.toFixed(2))}); const SZ = vec3f(${SZ.map((v) => v.toFixed(2))});
fn pcg(v : u32) -> u32 { let s = v * 747796405u + 2891336453u; let w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
var<private> seed : u32; fn rnd() -> f32 { seed = pcg(seed); return f32(seed >> 8u) / 16777216.; }
fn cell(p : vec3f) -> i32 { let c = vec3i(floor((p - LO) / SZ * vec3f(GR))); if (any(c < vec3i(0)) || any(c >= GR)) { return -1; } return c.x + GR.x * (c.y + GR.y * c.z); }
fn h31(p : vec3i) -> f32 { return f32(pcg(u32(p.x) + pcg(u32(p.y) + pcg(u32(p.z)))) >> 8u) / 16777216.; }
fn vn(p : vec3f) -> f32 { let i = vec3i(floor(p)); var f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h31(i), h31(i + vec3i(1, 0, 0)), f.x), mix(h31(i + vec3i(0, 1, 0)), h31(i + vec3i(1, 1, 0)), f.x), f.y), mix(mix(h31(i + vec3i(0, 0, 1)), h31(i + vec3i(1, 0, 1)), f.x), mix(h31(i + vec3i(0, 1, 1)), h31(i + vec3i(1, 1, 1)), f.x), f.y), f.z); }
`;
const SIM = COMMON + /* wgsl */`
@group(0) @binding(0) var<uniform> u : U; @group(0) @binding(1) var<storage, read_write> P : array<vec4f>; @group(0) @binding(2) var<storage, read_write> D : array<atomic<u32>>; @group(0) @binding(3) var<storage, read> Q : array<vec2f>; @group(0) @binding(4) var<storage, read_write> I : array<atomic<u32>>; @group(0) @binding(5) var tH : texture_depth_2d;
fn high(p : vec2f) -> f32 { let q = (p - vec2f(${HM.x}., ${HM.z}.)) / ${HM.w}.; if (any(q < vec2f(0.)) || any(q >= vec2f(1.))) { return -9.; } let d = textureLoad(tH, vec2i(vec2f(1. - q.x, q.y) * 511.99), 0); return select(${HM.top} - d * ${HM.deep}., -9., d > .9999); }
struct Fall { a : f32, b : f32, y : f32, v : f32, o : f32, s : f32 };
fn born(late : f32) -> array<vec4f, 2> {
  // which lip, and where along it; the river comes in pulses, some places give more than others
  let r = rnd(); var f = Fall(-5.2, 2.7, 19., 2.5, .15, .0); if (r > .62) { f = Fall(3.3, 6.7, 18.7, 1.7, .2, 7.); } if (r > .93) { f = Fall(-7.4, -5.7, 18.9, 1.5, .1, 13.); }
  var x = 0.; var c = 0.; for (var i = 0; i < 6; i++) { x = mix(f.a, f.b, rnd()); let s = u.t - late; c = vn(vec3f(x * 1.15, s * 1.5, f.s)) * .5 + vn(vec3f(x * 3.1, s * 3.3, f.s + 4.)) * .32 + vn(vec3f(x * 8., s * 6.5, f.s + 9.)) * .18; let e = min(x - f.a, f.b - x); if (rnd() < smoothstep(.33, .66, c) * smoothstep(-.05, .35, e + (c - .5)) + .03) { break; } }
  let lip = (vn(vec3f(x * .8 + 40., f.s, 2.)) - .5) * .56; let sp = f.v * (1. + (vn(vec3f(x * .45, f.s, 5.)) - .5) * .7) * (.86 + .28 * c); let size = .35 + .65 * rnd() * rnd() + .5 * smoothstep(.5, .7, c);
  var p = vec3f(x, f.y - .06 - rnd() * .16 - lip, f.o + lip + rnd() * .22); var v = vec3f((rnd() - .5) * .35, -.2 * rnd(), sp * (.94 + .12 * rnd())); p += v * late; p.y -= 4.9 * late * late; v.y -= 9.81 * late; return array<vec4f, 2>(vec4f(p, 9.), vec4f(v, size));
}
@compute @workgroup_size(128) fn main(@builtin(global_invocation_id) g : vec3u) {
  let i = g.x; if (i >= u32(u.n)) { return; } seed = pcg(i * 1973u + u.frame * 9277u); var p = P[i * 2u]; var b = P[i * 2u + 1u]; let dt = u.dt;
  if (u.frame == 1u) { p.w = -.001 - rnd() * 3.6; } if (p.w < 0.) { P[i * 2u] = vec4f(0., 0., 0., min(0., p.w + dt)); return; }
  if (p.w == 0.) { let q = born(rnd() * max(dt, .001)); p = q[0]; b = q[1]; }
  var x = p.xyz; var v = b.xyz; let spray = b.w < 0.; let size = abs(b.w); let c = cell(x); var rho = 0.; if (c >= 0) { rho = Q[c].x; }
  // the air: gusts it is torn by, and what the falling water drives before it
  let fell = clamp((19. - x.y) / 19., 0., 1.); let s = x * .55 + vec3f(0., u.t * 1.4, u.t * .35); let w = (vec3f(vn(s), vn(s + 31.), vn(s + 67.)) - .5) * (1.2 + 5. * fell) + (vec3f(vn(s * 2.9 + 11.), vn(s * 2.9 + 47.), vn(s * 2.9 + 83.)) - .5) * (.6 + 3.2 * fell);
  let foot = exp(-max(x.y, 0.) * .32); var air = w + vec3f(-.5, 0., .3) + vec3f(clamp(x.x + 1.2, -6., 6.) * .30, 1.9, 2.6) * foot * step(-1., x.z) * exp(-max(x.z - 4., 0.) * .12); if (!spray) { air.y -= 7. * smoothstep(.0, .5, rho) * (1. - foot); }
  // big clots hold together and fall fast, what is torn from them is held back
  let drag = select(mix(.15, .010, smoothstep(.02, .45, rho)) / (.5 + size), 1.25 / (.35 + size), spray); let r = air - v; v += (r * min(length(r) * drag, 1. / max(dt, 1e-4) * .8) + vec3f(0., -9.81, 0.)) * dt;
  // a hand in the stream
  if (u.hand.w > 0.) { let d = x - u.hand.xyz; let q = vec3f(d.x, d.y, d.z * .55); let l = length(q); if (l < u.hand.w) { let n = normalize(q + vec3f(1e-4, 1e-3, 0.)); let vn_ = dot(v - u.hv.xyz, n); if (vn_ < 0.) { v -= n * vn_ * (1.12 + .25 * rnd()); v += (vec3f(rnd(), rnd(), rnd()) - .5) * abs(vn_) * .28; } x += n * (u.hand.w - l) * .5; } }
  if (u.burst.w > 0.) { let d = x - u.burst.xyz; let l = length(d); v += normalize(d + vec3f(0., .01, .2)) * u.burst.w * exp(-l * l * .16) * (.5 + rnd()); }
  x += v * dt; p.w -= dt; var sp = spray;
  // rock
  let h = high(x.xz); if (x.y < h && x.y > h - 2.2 && h > .06) { let e = .12; let n = normalize(vec3f(high(x.xz - vec2f(e, 0.)) - high(x.xz + vec2f(e, 0.)), 2. * e, high(x.xz - vec2f(0., e)) - high(x.xz + vec2f(0., e))) + vec3f(0., 0., .05)); let vn_ = dot(v, n); if (vn_ < 0.) { let hit = -vn_; v -= n * vn_ * (1.08 + .30 * rnd()); v *= .80; v += (vec3f(rnd(), rnd(), rnd()) * vec3f(2., 1.3, 2.) - vec3f(1., .15, .75)) * hit * .30; if (hit > 3. && rnd() < .34) { sp = true; p.w = min(p.w, .9 + 1.8 * rnd()); } else { p.w = min(p.w, 3.2); } } x.y = h + .015; }
  if (x.z < -1.1) { x.z = -1.1; v.z = abs(v.z) * .4; }
  // the pool: what strikes it leaves a mark there, and throws up some of itself
  if (x.y < .0) { let q = vec2i((x.xz - vec2f(${HM.x}., -2.)) / ${HM.w}. * ${IM}.); if (all(q >= vec2i(0)) && all(q < vec2i(${IM}))) { atomicAdd(&I[q.x + q.y * ${IM}], u32(size * clamp(-v.y, 0., 20.) * select(12., 2., sp))); }
    let e = rnd(); if (!sp && e < .62) { let k = rnd(); let a = rnd() * 6.2832; let up = (1.2 + 7.5 * k * k * k) * clamp(-v.y / 15., .15, 1.15); let o = (.4 + 2.8 * rnd()) * (.4 + k); v = vec3f(cos(a) * o + v.x * .1, up, sin(a) * o * .8 + 1.1 * rnd() + v.z * .15); x.y = .02; sp = e < .40; p.w = select(up / 4.9 + .1, .8 + 2.6 * rnd(), sp); } else { p.w = 0.; } }
  if (any(x < LO - 1.) || any(x > LO + SZ + 2.)) { p.w = 0.; }
  if (p.w <= 0.) { p.w = -.001 - .25 * rnd(); }
  if (p.w > 0.) { let c2 = cell(x); if (c2 >= 0) { atomicAdd(&D[c2], u32(64. * size * select(1., .5, sp))); } }
  P[i * 2u] = vec4f(x, p.w); P[i * 2u + 1u] = vec4f(v, select(size, -size, sp));
}`;
// how thick the water stands in each part of the air, and how much of the sun is left when it gets there
const LIT = COMMON + /* wgsl */`
@group(0) @binding(0) var<uniform> u : U; @group(0) @binding(1) var<storage, read> D : array<u32>; @group(0) @binding(2) var<storage, read_write> Q : array<vec2f>;
fn at(c : vec3i) -> f32 { if (any(c < vec3i(0)) || any(c >= GR)) { return 0.; } return f32(D[c.x + GR.x * (c.y + GR.y * c.z)]); }
@compute @workgroup_size(4, 4, 4) fn main(@builtin(global_invocation_id) g : vec3u) { let c = vec3i(g); if (any(c >= GR)) { return; } let k = u.k / 64.; var a = at(c) * .4; a += (at(c + vec3i(1, 0, 0)) + at(c - vec3i(1, 0, 0)) + at(c + vec3i(0, 1, 0)) + at(c - vec3i(0, 1, 0)) + at(c + vec3i(0, 0, 1)) + at(c - vec3i(0, 0, 1))) * .1; a *= k;
  let p = (vec3f(c) + .5) / vec3f(GR) * SZ + LO; var s = 0.; for (var i = 1; i < 9; i++) { let q = p + u.sun.xyz * f32(i) * f32(i + 1) * .12; s += at(vec3i(floor((q - LO) / SZ * vec3f(GR)))) * (.16 + .10 * f32(i)); } let i = c.x + GR.x * (c.y + GR.y * c.z); let o = Q[i]; Q[i] = vec2f(mix(o.x, a, .5), mix(o.y, exp(-s * k * 1.7), .35)); }`;
const SPLAT = COMMON + /* wgsl */`
@group(0) @binding(0) var<uniform> u : U; @group(0) @binding(1) var<storage, read> P : array<vec4f>; @group(0) @binding(2) var<storage, read> Q : array<vec2f>; @group(0) @binding(3) var<storage, read_write> S : array<atomic<u32>>; @group(0) @binding(4) var tZ : texture_depth_2d; @group(0) @binding(5) var tS : texture_2d<f32>;
override STEPS : i32 = 5;
fn put(q : vec2i, w : f32, l : f32) { let R = vec2i(u.res); if (any(q < vec2i(0)) || any(q >= R)) { return; } let k = u32(q.x + q.y * R.x) * 2u; atomicAdd(&S[k], u32(w)); atomicAdd(&S[k + 1u], u32(w * l)); }
@compute @workgroup_size(128) fn main(@builtin(global_invocation_id) g : vec3u) {
  let i = g.x; if (i >= u32(u.n)) { return; } let p = P[i * 2u]; if (p.w <= 0.) { return; } let b = P[i * 2u + 1u]; seed = pcg(i * 7919u + u.frame * 104729u); let spray = b.w < 0.; let size = abs(b.w); let c = u.vp * vec4f(p.xyz, 1.); if (c.w < .5 || abs(c.x) > c.w * 1.05 || abs(c.y) > c.w * 1.05) { return; }
  let k = cell(p.xyz + (vec3f(rnd(), rnd(), rnd()) - .5) * .7); var lit = 1.; var rho = 0.; if (k >= 0) { lit = Q[k].y; rho = Q[k].x; } let sc = u.sh * vec4f(p.xyz, 1.); let sq = sc.xyz; if (all(sq > vec3f(0.)) && all(sq < vec3f(1.))) { let d = textureLoad(tS, vec2i(sq.xy * vec2f(textureDimensions(tS))), 0); lit *= mix(.10, 1., step(sq.z - .002, dot(d, vec4f(1., 1. / 256., 1. / 65536., 1. / 16777216.) * (255. / 256.)))); }
  // a drop thinner than a pixel covers a part of it
  let pm = u.px.x / c.w; let r = select(.020, .0105, spray) * (.45 + size); let cov = r * r * pm * pm * 3.1416 * u.px.y; let glint = select(1. + 2.4 * step(.985, rnd()), 1., spray); let fade = select(1., smoothstep(0., .5, p.w), spray); let w = cov * fade * select(.30, .34, spray) * 256. / f32(STEPS); let R = u.res;
  for (var s = 0; s < STEPS; s++) { let q = p.xyz - b.xyz * u.shut * (f32(s) + rnd()) / f32(STEPS) + (vec3f(rnd(), rnd(), rnd()) - .5) * select(.03, .10, spray); let e = u.vp * vec4f(q, 1.); let n = e.xyz / e.w; let f = (n.xy * .5 + .5) * R; let o = vec2i(floor(f)); if (any(o < vec2i(0)) || any(o >= vec2i(R))) { continue; } let z = textureLoad(tZ, o, 0); if (n.z * .5 + .5 > z) { continue; } let ww = floor(w * glint) + step(rnd(), fract(w * glint));
    if (ww > 0.) { put(o, ww, lit); } }
}`;
const SHOW = /* wgsl */`${COMMON}
@group(0) @binding(0) var<uniform> u : U; @group(0) @binding(1) var<storage, read> S : array<u32>;
@vertex fn v(@builtin(vertex_index) i : u32) -> @builtin(position) vec4f { return vec4f(f32(i32(i & 1u) * 4 - 1), f32(i32(i >> 1u) * 4 - 1), .5, 1.); }
fn at(q : vec2i) -> vec2f { let R = vec2i(u.res); let c = clamp(q, vec2i(0), R - 1); let k = u32(c.x + c.y * R.x) * 2u; return vec2f(f32(S[k]), f32(S[k + 1u])); }
@fragment fn f(@builtin(position) p : vec4f) -> @location(0) vec4f { let q = vec2i(p.xy); var a = at(q) * 8.; a += (at(q + vec2i(1, 0)) + at(q - vec2i(1, 0)) + at(q + vec2i(0, 1)) + at(q - vec2i(0, 1))) * 1.5; a += (at(q + vec2i(1, 1)) + at(q - vec2i(1, 1)) + at(q + vec2i(1, -1)) + at(q + vec2i(-1, 1))) * .5; a /= 16.; if (a.x < .5) { discard; }
  let d = a.x / 256.; let l = a.y / a.x; let al = 1. - exp(-d * 1.35); let thick = 1. - exp(-d * .55); let cold = mix(vec3f(.20, .30, .36), vec3f(.44, .56, .62), thick); let q2 = l * l * (1.6 - .6 * l); let warm = vec3f(1.02, .80, .60) * q2 * (.45 + .55 * thick); return vec4f((cold * (.42 + .40 * l) + warm) * al, al) * .96; }`;
// what fell into the pool this frame, handed to its waves and its foam
const FEED = /* wgsl */`
struct V { a : vec4f, b : vec4f, c : vec4f }; @group(0) @binding(0) var<uniform> u : V; @group(0) @binding(1) var<storage, read> I : array<u32>;
@vertex fn v(@builtin(vertex_index) i : u32) -> @builtin(position) vec4f { return vec4f(f32(i32(i & 1u) * 4 - 1), f32(i32(i >> 1u) * 4 - 1), .5, 1.); }
@fragment fn f(@builtin(position) p : vec4f) -> @location(0) vec4f { let w = u.a.xy + p.xy / u.c.xy * u.a.zw - u.b.xy; let q = vec2f(dot(w, vec2f(${F.t.x}, ${F.t.z})) - ${HM.x}., dot(w, vec2f(${F.n.x}, ${F.n.z})) + 2.) / ${HM.w}. * ${IM}.; let i = vec2i(floor(q)); if (any(i < vec2i(0)) || any(i >= vec2i(${IM}))) { discard; } let n = f32(I[i.x + i.y * ${IM}]) * u.b.z; if (n <= 0.) { discard; } return vec4f(clamp(n, 0., u.b.w) * sign(u.c.z), 0., 0., 0.); }`;
export class Torrent {
  constructor(gl, ren, scene, { n, steps, sun, pool, mist, cam }) {
    Object.assign(this, { gl, d: gl.d, n, sun, pool, cam, ren, on: true, fr: 0, k: 7000 * (2.4e5 / n) / 2.4e5 }); const d = this.d, buf = (s, u) => d.createBuffer({ size: s, usage: u | 8 }); this.u = buf(320, 0x40); this.P = buf(n * 32, 0x80); this.D = buf(GX * GY * GZ * 4, 0x80); this.Q = buf(GX * GY * GZ * 8, 0x80); this.I = buf(IM * IM * 4, 0x80); this.ua = new ArrayBuffer(320); this.f = new Float32Array(this.ua); this.ui = new Uint32Array(this.ua);
    const pipe = (code, c) => d.createComputePipeline({ layout: 'auto', compute: { module: d.createShaderModule({ code }), entryPoint: 'main', constants: c } }); this.ps = pipe(SIM); this.pl = pipe(LIT); this.pp = pipe(SPLAT, { STEPS: steps }); this.sm = d.createShaderModule({ code: SHOW }); this.fm = d.createShaderModule({ code: FEED }); this.shows = new Map();
    this.L = new T.Matrix4().makeBasis(F.t, new T.Vector3(0, 1, 0), F.n).setPosition(F.p.x, 0, F.p.z); this.Li = this.L.clone().invert(); this.hand = new T.Vector4(0, 0, 0, 0); this.hv = new T.Vector3(); this.burst = new T.Vector4(); this.sl = LIGHT.clone().transformDirection(this.Li); this.m4 = new T.Matrix4();
    // the shape of the ground under the falls, looked at from above
    const rt = new T.WebGLRenderTarget(512, 512), s = new T.Scene(), mt = new T.MeshBasicMaterial({ fog: false }), c = new T.OrthographicCamera(-12, 12, 12, -12, 0, HM.deep); rt.depthTexture = new T.DepthTexture(512, 512, T.UnsignedIntType); scene.traverse((o) => { if (o.isMesh && !o.isInstancedMesh && (o.name === 'gorge' || o.userData.pack?.world)) { const e = new T.Mesh(o.geometry, mt); e.matrixAutoUpdate = false; e.matrix.copy(o.matrixWorld); e.frustumCulled = false; s.add(e); } });
    mt.side = T.DoubleSide; c.position.copy(F.p).addScaledVector(F.n, HM.z + 12); c.position.y = HM.top; c.up.copy(F.n); c.lookAt(c.position.x, -99, c.position.z); c.updateMatrixWorld(); const o = ren.getRenderTarget(); ren.setRenderTarget(rt); ren.clear(); ren.render(s, c); ren.setRenderTarget(o); this.top = rt; this.tz = ren.properties.get(rt.depthTexture).__webglTexture;
    const q = this.q = mist.so; q.onAfterRender = () => { if (this.live && gl.fbD === this.fb) this.lay(); }; mist.sg.instanceCount = 1; q.material = new T.MeshBasicMaterial({ fog: false, colorWrite: false, depthWrite: false }); q.renderOrder = 4; mist.sg.instanceCount = 0;
  }
  group(p, l) { return this.d.createBindGroup({ layout: p.getBindGroupLayout(0), entries: l.map((r, i) => ({ binding: i, resource: r instanceof GPUBuffer ? { buffer: r } : r })) }); }
  /** where the pointer goes through the falling water */
  point(m, cam, dt, on) {
    const h = this.hand; if (!on) { h.w = Math.max(0, h.w - dt * 4); this.hv.set(0, 0, 0); return; } const o = this.a_ ||= new T.Vector3(), v = this.b_ ||= new T.Vector3(); v.set(m.x, m.y, .5).unproject(cam).applyMatrix4(this.Li); o.copy(cam.position).applyMatrix4(this.Li); v.sub(o).normalize(); let z = 2.5, x = 0, y = 0;
    for (let i = 0; i < 4; i++) { const k = (z - o.z) / v.z; x = o.x + v.x * k; y = o.y + v.y * k; z = (x > 3 ? 1.8 : 2.5) * Math.sqrt(Math.max(0, 19 - y) / 4.905) + .25; } const ok = v.z < 0 && y > -1 && y < 19.5 && x > -8.5 && x < 8; if (!ok) { h.w = Math.max(0, h.w - dt * 4); return; }
    const k = h.w > .05 ? Math.min(1, dt * 14) : 1, X = h.x, Y = h.y, Z = h.z; h.x += (x - X) * k; h.y += (y - Y) * k; h.z += (z - Z) * k; h.w += (1.25 - h.w) * Math.min(1, dt * 6); if (dt > 0 && k < 1) this.hv.set(h.x - X, h.y - Y, h.z - Z).divideScalar(dt).clampLength(0, 14);
  }
  /** a step of time; z: the depth of the world without water */
  step(t, dt, tz, w, h, vp, near) {
    const { gl, d, f } = this, p = this.ren.properties, zt = p.get(tz).__webglTexture, st = this.sun.shadow.map && p.get(this.sun.shadow.map.texture).__webglTexture; this.live = near && zt?.g && st?.g; if (!this.live) return; this.fb = p.get(this.main).__webglMultisampledFramebuffer || p.get(this.main).__webglFramebuffer;
    if (this.w !== w || this.h !== h) { this.w = w; this.h = h; this.S?.destroy(); this.S = d.createBuffer({ size: w * h * 8, usage: 0x88 }); this.g3 = null; } this.fr++;
    const sub = this.fr < 3 ? 1 : 1; f.set(this.m4.multiplyMatrices(vp, this.L).elements, 0); f.set([this.sl.x, this.sl.y, this.sl.z, 0], 16); f.set(this.hand.toArray(), 20); f.set([this.hv.x, this.hv.y, this.hv.z, 0], 24); f[28] = w; f[29] = h; f[30] = dt; f[31] = t; f[32] = this.n; f[33] = this.k; f[34] = Math.min(1 / 40, Math.max(dt * 1.2, .017)); this.ui[35] = this.fr; f.set([0, 0, 0, 0], 36); f.set(this.m4.multiplyMatrices(this.sun.shadow.matrix, this.L).elements, 40); f.set(this.burst.toArray(), 56); this.burst.w = 0; f.set([h * .5 * this.cam.projectionMatrix.elements[5], 1e6 / this.n * (this.gain || 1), 0, 0], 60); gl.q.writeBuffer(this.u, 0, this.ua);
    gl.end(); const e = gl.enc(), wg = Math.ceil(this.n / 128); zt.used = st.used = this.tz.used = gl.gen; e.clearBuffer(this.D); e.clearBuffer(this.S);
    this.g1 ||= this.group(this.ps, [this.u, this.P, this.D, this.Q, this.I, this.tz.v]); this.g2 ||= this.group(this.pl, [this.u, this.D, this.Q]); const k = zt.id + '/' + st.id; if (!this.g3 || this.gk !== k) { this.gk = k; this.g3 = this.group(this.pp, [this.u, this.P, this.Q, this.S, zt.v, st.v]); this.g4 = null; }
    const m = gl.tm?.on && gl.tm.n < 255 ? { timestampWrites: { querySet: gl.tm.q, beginningOfPassWriteIndex: gl.tm.n * 2, endOfPassWriteIndex: gl.tm.n * 2 + 1 } } : {}; if (m.timestampWrites) gl.tm.l[gl.tm.n++] = 'torrent'; const c = e.beginComputePass(m);
    c.setPipeline(this.ps); c.setBindGroup(0, this.g1); c.dispatchWorkgroups(wg); c.setPipeline(this.pl); c.setBindGroup(0, this.g2); c.dispatchWorkgroups(GX / 4, GY / 4, GZ / 4); c.setPipeline(this.pp); c.setBindGroup(0, this.g3); c.dispatchWorkgroups(wg); c.end(); this.feed(e);
  }
  feed(e) {
    this.fp ||= this.d.createRenderPipeline({ layout: 'auto', vertex: { module: this.fm, entryPoint: 'v' }, fragment: { module: this.fm, entryPoint: 'f', targets: [{ format: 'rgba16float', writeMask: 1, blend: { color: { srcFactor: 'one', dstFactor: 'one', operation: 'add' }, alpha: { srcFactor: 'one', dstFactor: 'one', operation: 'add' } } }] } }); this.fu ||= [0, 1].map(() => this.d.createBuffer({ size: 48, usage: 0x48 })); const P = this.ren.properties;
    [[this.pool.wav[0], .000010 * 1e6 / this.n, .10, -1], [this.pool.foam[0], .000022 * 1e6 / this.n, .16, 1]].forEach(([rt, k, mx, s], i) => { const x = P.get(rt.texture).__webglTexture; if (!x?.g) return; this.gl.q.writeBuffer(this.fu[i], 0, new Float32Array([BOX.x, BOX.z, BOX.w, BOX.d, F.p.x, F.p.z, k, mx, x.w, x.h, s, 0])); x.used = this.gl.gen; const p = e.beginRenderPass({ colorAttachments: [{ view: this.gl.rvw(x), loadOp: 'load', storeOp: 'store' }] }); p.setPipeline(this.fp); p.setBindGroup(0, (this.fg ||= [])[i] ||= this.group(this.fp, [this.fu[i], this.I])); p.draw(3); p.end(); }); e.clearBuffer(this.I);
  }
  lay() {
    const gl = this.gl, p = gl.begin(), f = gl.ff_, zf = f.z?.x.f, ms = f.c[0].x.ms || 1, k = `${f.c[0].x.f}/${zf}/${ms}`; let pl = this.shows.get(k); if (!pl) { pl = this.d.createRenderPipeline({ layout: 'auto', vertex: { module: this.sm, entryPoint: 'v' }, fragment: { module: this.sm, entryPoint: 'f', targets: [{ format: f.c[0].x.f, blend: { color: { srcFactor: 'one', dstFactor: 'one-minus-src-alpha', operation: 'add' }, alpha: { srcFactor: 'one', dstFactor: 'one-minus-src-alpha', operation: 'add' } } }] }, ...(zf ? { depthStencil: { format: zf, depthWriteEnabled: false, depthCompare: 'always' } } : {}), multisample: { count: ms } }); this.shows.set(k, pl); this.g4 = null; }
    if (!this.g4 || this.g4p !== pl) { this.g4p = pl; this.g4 = this.group(pl, [this.u, this.S]); } p.setPipeline(pl); p.setBindGroup(0, this.g4); p.setViewport(0, 0, gl.pw, gl.ph, 0, 1); p.setScissorRect(0, 0, gl.pw, gl.ph); p.draw(3); gl.ps = {};
  }
}
