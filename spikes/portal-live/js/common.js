// Shared by everything: the sun, the clock, noise (JS and GLSL), the air (fog coloured by the sky behind it), and
// dress(), which patches three's standard material without losing its shadows, sky light and lamps.
import * as T from '../lib/three.module.min.js';
import { picture } from './loader.js';
export { T };
const D = Math.PI / 180;
export const dir = (yaw, el) => new T.Vector3(Math.sin(yaw * D) * Math.cos(el * D), Math.sin(el * D), -Math.cos(yaw * D) * Math.cos(el * D));
export const SUN = dir(-32, 9);                      // where the photographed sun stands
export const LIGHT = dir(-47, 14);                   // the lamp: a little higher and more from the side, so the light rakes
export const PORTAL = { x: 3.1, y: .12, z: -17.5, turn: -.2 };
export const G = {                                   // uniforms every material shares
  uT: { value: 0 }, uSun: { value: SUN }, uGust: { value: 1 }, uWave: { value: new T.Vector4(PORTAL.x, PORTAL.z, -1, 0) },
  uHit: { value: new T.Vector3(0, -99, 0) }, uH: { value: null }, uPow: { value: 0 }, uOpen: { value: 0 }, uMound: { value: 1 },
  uGp: { value: new T.Vector4(0, 0, 9, 0) }, uGr: { value: new T.Vector4(0, 0, 0, 0) }, uFb: { value: new T.Vector4(0, -999, 0, 0) }, uFr: { value: 1 }, uHm: { value: 1 },   // the hand's gust, the ring of wind a click sends out, the fires that flare, the light of the house
  uPool: { value: -99 }, uRot: { value: 0 }, uAir: { value: 1 }, uFg: { value: new T.Vector4(0, 9, 0, 0) }, uHB: { value: new T.Vector3(-34, -46, 68) },   // water level, the sky's turn, how thick the air is, the height map's square
};

export function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const h3 = (x, y, z) => { let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(z, 2147483647 ^ 0x5bd1e995) | 0; n = Math.imul(n ^ n >>> 13, 1274126177); return ((n ^ n >>> 16) >>> 0) / 4294967296; };
const sm = (t) => t * t * (3 - 2 * t), mix = (a, b, t) => a + (b - a) * t;
export function noise(x, y, z = 0) {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), u = sm(x - i), v = sm(y - j), w = sm(z - k);
  const q = (dz) => mix(mix(h3(i, j, k + dz), h3(i + 1, j, k + dz), u), mix(h3(i, j + 1, k + dz), h3(i + 1, j + 1, k + dz), u), v);
  return mix(q(0), q(1), w) * 2 - 1;
}
export const fbm = (x, y, o = 4) => { let a = 0, s = .5; for (let i = 0; i < o; i++) { a += noise(x, y, i * 7.3) * s; x = x * 2.03 + 11; y = y * 2.03 - 7; s *= .5; } return a; };
export const ss = (a, b, x) => sm(Math.min(1, Math.max(0, (x - a) / (b - a))));

// boulders: x z width height depth
export const ROCKS = [[-4.9,-6.1,1.9,1.1,1.5],[-6.3,-7.2,1.1,.7,.9],[6.9,-7.3,1.7,1.0,1.4],[8.3,-8.5,2.4,1.5,1.8],[-4.3,-12.9,1.6,.75,1.3],[-8.6,-13.2,2.6,1.5,2],[9.8,-15.4,2.8,2,2.2],[-2.4,-21.8,1.9,1.4,1.6],[-13,-18,3.4,2,2.6],[-18,-26,4.6,3,3.6],[12.6,-12.4,2.2,1.3,1.7],[14.5,-31,4.2,2.8,3.2],[10.2,-34,3,2,2.6]];
let gf = null; export const setGround = (f) => { gf = f; }; export const GF = { get f() { return gf; } };   // another place brings its own land
export function ground(x, z) {
  if (gf) return gf(x, z);
  const r = Math.hypot(x, z), px = x - PORTAL.x, pz = z - PORTAL.z, pr = Math.hypot(px * .9, pz);
  let h = noise(x * .11, z * .11, 3) * .55 + noise(x * .31 + 4, z * .27, 1) * .17 + noise(x * .8, z * .5, 5) * .045;
  h += ss(5, 26, x + Math.max(0, -z - 14) * .25) * 4.2;                              // the slope behind the right shoulder
  h -= ss(-3, -30, x + (z + 18) * .3) * ss(-6, -34, z) * 3.6;                        // the left falls to the valley
  h -= ss(-24, -70, z) * 5;
  const far = ss(70, 210, r), toSun = Math.exp(-Math.pow((Math.atan2(x, -z) + .56) / .2, 2));
  h += far * (9 + 15 * fbm(x * .0085 + 3, z * .0085, 4) + 9 * ss(.1, .7, Math.atan2(x, -z))) * (1 - .62 * toSun);
  h = mix(h, 0, 1 - ss(3.4, 8, pr));
  if (r < 34) for (const k of ROCKS) { const dx = x - k[0], dz = z - k[1], q = (dx * dx + dz * dz) / (k[2] * k[4] * .42); if (q < 6) h += k[3] * .2 * Math.exp(-q); }   // snow banks up against the boulders
  return h;
}

export const NOISE = /* glsl */`
float h1(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float h1(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h1(i), h1(i+vec2(1,0)), f.x), mix(h1(i+vec2(0,1)), h1(i+vec2(1,1)), f.x), f.y); }
float vn(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
  return mix(mix(mix(h1(i), h1(i+vec3(1,0,0)), f.x), mix(h1(i+vec3(0,1,0)), h1(i+vec3(1,1,0)), f.x), f.y),
             mix(mix(h1(i+vec3(0,0,1)), h1(i+vec3(1,0,1)), f.x), mix(h1(i+vec3(0,1,1)), h1(i+vec3(1,1,1)), f.x), f.y), f.z); }
float fb(vec2 p){ float a = 0., s = .5; for(int i=0;i<4;i++){ a += vn(p)*s; p = p*2.03+17.; s *= .5; } return a; }
float fb(vec3 p){ float a = 0., s = .5; for(int i=0;i<3;i++){ a += vn(p)*s; p = p*2.03+17.; s *= .5; } return a; }
`;
// The same noise read from two small textures instead of being worked out: one fetch in place of eight hashes. What is
// looked at from close by (drifts, their slopes) keeps the exact one: vx, fx.
const NOISET = /* glsl */`
uniform sampler2D uN2; uniform highp sampler3D uN3;
float h1(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float h1(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float vx(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h1(i), h1(i+vec2(1,0)), f.x), mix(h1(i+vec2(0,1)), h1(i+vec2(1,1)), f.x), f.y); }
float fx(vec2 p){ float a = 0., s = .5; for(int i=0;i<4;i++){ a += vx(p)*s; p = p*2.03+17.; s *= .5; } return a; }
float vn(vec2 p){ vec2 i = floor(p), f = p - i; f = f*f*(3.-2.*f); return textureLod(uN2, (i + f + .5) / 256., 0.).r; }
float vn(vec3 p){ vec3 i = floor(p), f = p - i; f = f*f*(3.-2.*f); return textureLod(uN3, (i + f + .5) / 32., 0.).r; }
float fb(vec2 p){ vec4 a = vec4(vn(p), vn(p*2.03+17.), vn(p*4.1209+51.51), vn(p*8.365+121.57)); return dot(a, vec4(.5,.25,.125,.0625)); }
float fb(vec3 p){ return dot(vec3(vn(p), vn(p*2.03+17.), vn(p*4.1209+51.51)), vec3(.5,.25,.125)); }
`;
{ const R = rng(20), a = new Uint8Array(65536).map(() => R() * 256), b = new Uint8Array(32768).map(() => R() * 256), s = (t) => { t.wrapS = t.wrapT = t.wrapR = T.RepeatWrapping; t.minFilter = t.magFilter = T.LinearFilter; t.format = T.RedFormat; t.unpackAlignment = 1; t.needsUpdate = true; return t; }; G.uN2 = { value: s(new T.DataTexture(a, 256, 256)) }; G.uN3 = { value: s(new T.Data3DTexture(b, 32, 32, 32)) }; }
const SHARED = /* glsl */`
uniform float uT, uGust, uPow, uOpen, uMound, uPool, uAir; uniform vec3 uSun, uHit, uHB; uniform vec4 uWave, uFg, uGp, uGr; uniform sampler2D uH;
const vec3 RUNE = vec3(.16, .52, 1.);
float gh(vec2 p){ return texture2D(uH, (p - uHB.xy) / uHB.z).r; }
// wind: slow gusts that travel over the field (you can watch them pass), and a quick flutter on top
vec2 wind(vec2 p, float ph){ float g = vn(p * .09 + vec2(-uT * .55, uT * .12)); g = g * g * 1.7; { vec2 d = p - uGp.xy; g += uGp.w * exp(-dot(d, d) / (uGp.z * uGp.z)); float e = (length(p - uGr.xy) - uGr.z) * .16; g += uGr.w * exp(-e * e); }
  float a = g * .9 + .16 + .12 * sin(uT * 2.6 + ph + p.x * .7) * (g + .3); return vec2(a, .35 * a * sin(uT * 1.3 + ph * 2. + p.y * .5)) * uGust; }
vec2 push(vec3 p){ vec2 d = p.xz - uHit.xz; float a = exp(-dot(d, d) * .9) * step(-50., uHit.y); vec2 o = normalize(d + 1e-4) * a * .8;
  vec2 e = p.xz - uWave.xy; float r = length(e); return o + normalize(e + 1e-4) * uWave.w * exp(-pow((r - uWave.z) * .8, 2.)) * 1.5; }
vec3 airS(float s){ float a = s * s, b = a * a, e = b * b; if(uFg.w > 0.){ float p = e * e * s; return mix(vec3(.135,.225,.30), vec3(.47,.35,.28), p * .85) + vec3(.8,.36,.12) * (p * p * .35); } return mix(vec3(.105,.185,.235), vec3(.46,.33,.25), b * s * .9) + vec3(.8,.36,.12) * (e * e * e * b * .35); }
vec3 airCol(vec3 d){ return airS(max(dot(normalize(d), uSun), 0.)); }
vec3 air(vec3 c, vec3 wp){ vec3 v = wp - cameraPosition; float d = length(v), s = max(dot(v, uSun) / d, 0.); float low = exp(-max(wp.y + 3.5, 0.) * .16); vec3 A = airS(s);
  float f = 1. - exp(-max(d - 9., 0.) * (.0036 + .0105 * low) * uAir); c = mix(c, A, clamp(f, 0., d > 450. ? .60 : .97));
  // mist that lies on the water: thick at the bottom, thin above, in drifting banks
  if(uFg.x > 0. && d > uFg.z){ float a = max(cameraPosition.y, 0.) / uFg.y, b = max(wp.y, 0.) / uFg.y, e = b - a; float k = abs(e) < .01 ? exp(-a) : (exp(-a) - exp(-b)) / e; float n = .35 + 1.3 * smoothstep(.3, .75, fb(vec3(wp.xz * .009 + vec2(uT * .012, 0.), wp.y * .03 + uT * .01))); float m = 1. - exp(-uFg.x * max(d - uFg.z, 0.) * k * n); float s2 = s * s, s4 = s2 * s2; vec3 mc = A * 1.15 + vec3(.05,.065,.08) + vec3(1.,.55,.26) * (s4 * s4 * s * .55); c = mix(c, mc, clamp(m, 0., .96)); } return c; }
`;
T.ShaderChunk.fog_pars_vertex = 'varying vec3 vWP;';
T.ShaderChunk.fog_vertex = `{ vec4 wp_ = vec4(transformed, 1.);
#ifdef USE_INSTANCING
  wp_ = instanceMatrix * wp_;
#endif
  vWP = (modelMatrix * wp_).xyz; }`;
T.ShaderChunk.fog_pars_fragment = '';
T.ShaderChunk.fog_fragment = '#ifdef USE_FOG\n gl_FragColor.rgb = air(gl_FragColor.rgb, vWP);\n#endif';

// ---- the light build: what a card that is not strong is spared (it must be asked for before anything is compiled) ----
export const LITE = { on: false }, TX = [];
export function lite(best) {
  LITE.on = true; LITE.a = best ? 6 : 2; TX.forEach((t) => { t.anisotropy = LITE.a; }); if (best) return; const C = T.ShaderChunk;
  C.shadowmap_pars_fragment = C.shadowmap_pars_fragment.replace('#if defined( SHADOWMAP_TYPE_PCF )', `#if 1
  { vec2 t_ = shadowCoord.xy * shadowMapSize - .5, f_ = fract(t_), b_ = (floor(t_) + .5) / shadowMapSize, e_ = vec2(1. / shadowMapSize.x, 0.); shadow = mix(mix(texture2DCompare(shadowMap, b_, shadowCoord.z), texture2DCompare(shadowMap, b_ + e_.xy, shadowCoord.z), f_.x), mix(texture2DCompare(shadowMap, b_ + e_.yx, shadowCoord.z), texture2DCompare(shadowMap, b_ + e_.xx, shadowCoord.z), f_.x), f_.y); }
  #elif defined( SHADOWMAP_TYPE_PCF )`);
  C.lights_fragment_maps = C.lights_fragment_maps.replace('radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );', 'radiance += material.roughness > .5 ? iblIrradiance * RECIPROCAL_PI : getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );');
}
/** how long this card takes over a fixed piece of work, in ms: known before a single shader of the world is asked for */
export function rate(ren) {
  const t = new T.WebGLRenderTarget(512, 512, { type: T.HalfFloatType, depthBuffer: false }), n = new Uint8Array(65536 * 4).map(() => Math.random() * 256), d = new T.DataTexture(n, 256, 256); d.wrapS = d.wrapT = T.RepeatWrapping; d.minFilter = d.magFilter = T.LinearFilter; d.needsUpdate = true;
  const m = new T.ShaderMaterial({ uniforms: { tN: { value: d } }, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'varying vec2 v; uniform sampler2D tN; void main(){ vec2 p = v; vec4 a = vec4(0.); for(int i = 0; i < 96; i++){ vec4 c = textureLod(tN, p, 0.); a += c * c.yzxw; p = p * 1.03 + sin(a.xy * .1 + c.zw) * .02; a = a * .99 + pow(c, vec4(1.3)) * .01; } gl_FragColor = a; }' }), s = new T.Scene(), c = new T.OrthographicCamera(), q = new T.Mesh(new T.PlaneGeometry(2, 2), m), px = new Uint16Array(4); q.frustumCulled = false; s.add(q);
  const go = (k) => { const a = performance.now(); ren.setRenderTarget(t); for (let i = 0; i < k; i++) ren.render(s, c); ren.readRenderTargetPixels(t, 0, 0, 1, 1, px); return (performance.now() - a) / k; }; go(1); let b = go(2); const n_ = Math.max(2, Math.min(40, Math.round(12 / b))); const e = performance.now(); do b = Math.min(b, go(n_)); while (performance.now() - e < 45); ren.setRenderTarget(null); [t, d, m].forEach((x) => x.dispose()); return b;
}

/** dress(material, { key, u, vPars, v, fPars, color, rough, normal, glow, end }): GLSL put at the material's own places. */
export function dress(m, o) {
  m.fog = true;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, G, o.u);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${NOISET}${SHARED}\n${o.vPars || ''}`);
    if (o.vn) s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\n${o.vn}`);
    if (o.v) s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\n${o.v}`);
    let f = s.fragmentShader.replace('#include <common>', `#include <common>\n${LITE.on ? '#undef texture2D\n#define texture2D(a_, b_) texture(a_, b_, -.6)\n' : ''}varying vec3 vWP;\n${NOISET}${SHARED}\n${o.fPars || ''}`);
    const at = (k, c) => { if (c) f = f.replace(`#include <${k}>`, `#include <${k}>\n${c}`); };
    at('map_fragment', o.color); at('roughnessmap_fragment', o.rough); at('metalnessmap_fragment', o.metal); at('normal_fragment_maps', o.normal); at('emissivemap_fragment', o.glow); at('opaque_fragment', o.end);
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => o.key; return m;
}
// Light seen through a leaf or a blade when the sun stands behind it
export const THROUGH = (k) => `{ vec3 v_ = normalize(vWP - cameraPosition); float b_ = max(dot(v_, uSun), 0.); b_ *= b_; totalEmissiveRadiance += diffuseColor.rgb * vec3(1., .62, .3) * (b_ * b_ * ${k}); }`;

export const man = new T.LoadingManager(); const BL = new T.ImageBitmapLoader(man); BL.setOptions({ imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });   // unpacked off the main thread
// The page of the world wears the packed pictures (tex/p): each is sent for once it is known what the card is (dressUp), the
// great ones at half their size first and whole when there is time (finer). A picture lives on the card alone.
const PACKED = typeof document !== 'undefined' && 'packed' in document.documentElement.dataset, asked = []; let ren_ = null;
const wear = (t, b) => { const { width, height } = b; t.image = b; t.onUpdate = () => { t.onUpdate = null; b.close?.(); t.source.data = { width, height }; }; t.needsUpdate = true; ren_.initTexture(t); };
const send = (e) => e.p = picture(e.n).then((b) => wear(e.t, b)), late_ = (n) => { const t = new T.Texture(); t.flipY = false; if (n === 'stone_h') t.format = T.RedFormat; const e = { n, t }; asked.push(e); if (ren_) send(e); return t; };
export function dressUp(ren) { ren_ = ren; asked.forEach(send); }
/** when every picture asked for so far has come */
export const dressed = () => Promise.all(asked.map((e) => e.p));
/** the whole size of these, one after another, whenever ok() lets */
export async function finer(names, ok) { for (const n of names) for (const e of asked.filter((a) => a.n === n)) { const b = await picture(n + '+', true); await ok(); e.t.dispose(); wear(e.t, b); } }
export function pic(url) { if (PACKED) return late_(url.replace(/^tex\/|\.webp$/g, '')); const t = new T.Texture(); t.flipY = false; BL.load(url, (b) => { t.image = b; t.needsUpdate = true; }); return t; }
const TC = {};   // one copy of a picture, however many materials ask for it
export function tex(name, srgb) { const k_ = name + (srgb ? '+' : ''); if (TC[k_]) return TC[k_]; const t = TC[k_] = pic(`tex/${name}.webp`); t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = LITE.on ? LITE.a : 16; TX.push(t); if (srgb) t.colorSpace = T.SRGBColorSpace; return t; }
export function heightMap() {
  const b = G.uHB.value, n = 512, a = new Uint16Array(n * n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) a[j * n + i] = T.DataUtils.toHalfFloat(ground(b.x + (i + .5) / n * b.z, b.y + (j + .5) / n * b.z));
  const t = new T.DataTexture(a, n, n, T.RedFormat, T.HalfFloatType); t.minFilter = t.magFilter = T.LinearFilter; t.needsUpdate = true; G.uH.value = t;
}
