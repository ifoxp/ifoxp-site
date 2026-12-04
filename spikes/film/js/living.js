// The living still: one WebGL canvas exactly over the station still (same cover box as css/film.css), drawing the
// still again only where something lives, from the station's maps (js/maps.js) - everywhere else it is transparent,
// so rock, wood, buildings and text stay the real pixels. A living painting, never a warped image:
//   vegetation (ids 3) sways 2-5 px at 1080p: a slow wind field that travels across the frame with gusts, each tree its
//     own phase, near firs a fine flutter; scaled by height in the plant (the top moves, the foot doesn't) and by depth;
//   the falls (ids 2) stream down (a two-phase flow map with desynced cycles), the river (1) drifts in a faint ripple;
//   glow: fires flicker (and their light on the snow round them), runes, the portal and its mist breathe slowly;
//   the sky drifts very slowly (a soft domain warp that dies out a few px before any ridge or tree).
// Tier 2 everything, tier 1 (phones) glow and water at DPR 1 and 30 fps, tier 0 / reduced motion nothing. The tier
// follows life.js (html[data-life]). Hidden during a flight (the clip is shown), fades in on the new still.
//   ?alive=0 off (compare with the plain still), ?alive=1|2 forces a tier, ?alive=mask shows what moves (dev),
//   ?tune=1 (TEMPORARY) sliders for the sway's strength, reach, far share, wind speed and the falls' speed.
import { MW, MH, metres, loadMaps, cover } from './maps.js';

const N = MW * MH;
const VS = `attribute vec2 p; uniform vec4 r; varying vec2 v; void main() { v = p; gl_Position = vec4(r.xy + p * r.zw, 0., 1.); }`;
const FS = `#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
varying vec2 v; uniform sampler2D S, A, B; uniform float t, full, dbg, fallsK, fallsL, riverK, amp, wspd; uniform vec3 fireC, runeC;
const vec2 PX = vec2(1. / 1920., 1. / 1080.);                    // displacements are in still pixels (1080p)
float h(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }   // no sin(): stable at large t
float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
vec3 S0(vec2 u) { return texture2D(S, u, -.8).rgb; }               // as sharp as the browser's own still (mips only for phones)
void main() {
  vec4 a = texture2D(A, v), b = texture2D(B, v);
  float sw = a.r * full, sky = a.a * full;
  vec2 d = vec2(0.); float shim = 0.;
  if (sw > .002) {                                                  // wind: a gust front crosses the frame every ~13 s, a slow
    float tw = t * wspd;
    float gust = .5 + .5 * sin(tw * .48 - v.x * 3.5); gust = .3 + .7 * gust * gust;   // field rides on it, each tree its own phase
    float ph = n(v * vec2(9., 5.)) * 6.283;
    float wv = n(v * vec2(5., 3.) + vec2(-tw * .22, tw * .03)) - .5;
    float sway = gust * (.55 * sin(tw * 1.7 + ph) + 1.1 * wv);
    float fl = (n(v * vec2(110., 62.) + vec2(tw * 1.6, tw * .5)) - .5) * smoothstep(.5, 1., a.r);   // near firs: needles flutter
    d.x += sw * amp * clamp(sway + fl * .5, -1., 1.); d.y += sw * fl * amp * .24;
  }
  if (a.g > .004) {                                                 // the river: a slow ripple drifting along
    float r1 = n(v * vec2(70., 160.) + vec2(t * .5, 0.)) - .5, r2 = n(v * vec2(90., 220.) + vec2(-t * .3, t * .4) + 9.) - .5;
    d += a.g * riverK * vec2(r1 * 1.6, r2 * 2.); shim += a.g * (r1 + r2) * .07;
  }
  if (sky > .004) {                                                 // clouds: a soft warp whose pattern travels with the wind
    vec2 q = v * vec2(3., 1.7);
    d += sky * vec2(n(q + vec2(-t * .03, t * .008)) - .5, (n(q * 1.3 + vec2(5.2 - t * .024, 1.3)) - .5) * .5) * vec2(18., 8.);
  }
  if (b.r > .02) d.x += b.r * (n(v * vec2(500., 160.) + vec2(0., t * 6.)) - .5) * 1.6;   // a flame licks: a little sideways shiver rising
  vec2 u = v - d * PX;
  vec4 su = texture2D(A, u);                                       // only take colour from where the same life is (never a roof
  float ok = max(max(smoothstep(0., .02, su.r * full) * step(.002, sw), step(.004, a.g) * smoothstep(0., .1, su.g)),   // into a pine,
                 max(step(.004, sky) * smoothstep(0., .02, su.a * full), step(.02, b.r)));                                                   // a ridge into the sky)
  vec3 c0 = S0(v), c = mix(c0, S0(u), ok);
  if (a.b > .004) {                                                 // the falls: the sheet creeps down (two phases of a short flow,
    float cyc = t * fallsK * 1.4 + n(v * vec2(6., 3.)) * 2.;       // cycles desynced only in broad patches), foam streaks race down
    float p0 = fract(cyc), p1 = fract(cyc + .5), L = fallsL * a.b;  // a.b grows from each fall's lip: the lip itself holds
    float wx = (n(vec2(v.x * 60., v.y * 8. - t * fallsK * 1.5)) - .5) * .8 * fallsK * a.b;
    vec2 s0 = v - vec2(wx, p0 * L) * PX, s1 = v - vec2(wx, p1 * L) * PX;
    float w0 = (1. - abs(2. * p0 - 1.)) * step(.004, texture2D(A, s0).b), w1 = (1. - abs(2. * p1 - 1.)) * step(.004, texture2D(A, s1).b);
    vec3 f = (S0(s0) * w0 + S0(s1) * w1 + c * .001) / (w0 + w1 + .001);
    float fs = n(vec2(v.x * 420., v.y * 14. - t * fallsK * 4.)) * n(vec2(v.x * 160. + 3., v.y * 9. - t * fallsK * 3.));
    shim += a.b * (fs - .25) * .12;
    c = mix(c, f, a.b);
  }
  c *= 1. + shim;
  // glow: fires flicker (the flame and its light round it), runes and the portal breathe
  float fire = (n(vec2(t * 7. + v.x * 30., v.y * 30.)) * .65 + n(vec2(t * 17. + 3., v.x * 50. + v.y * 40.)) * .35 - .5) * 2.;
  float slow = sin(t * 1.05 + v.x * 3. + v.y * 2.) * .7 + sin(t * .41 + 1.3) * .3;
  c *= 1. + b.r * fire * .22 + b.g * slow * .16;
  c += fireC * b.b * fire * .07 + runeC * b.a * slow * .06;
  float al = clamp(max(max(sw, sky) * 40., max(a.g, a.b) * 20.) + (b.r + b.g + b.b + b.a) * 40., 0., 1.);
  if (dbg > .5) { gl_FragColor = vec4(sw, max(a.g, a.b), sky, 1.) * .8 + vec4(b.r + b.b, b.g + b.a, b.g + b.a, 0.) * .8; return; }
  gl_FragColor = vec4(clamp(c, 0., 1.) * al, al);
}`;

// ---------- the maps -> two RGBA textures (A: sway, river, falls, sky; B: fire, slow glow, fire light, slow light) ----------
const cl = (x) => Math.max(0, Math.min(1, x));
function blur(a, r) {                                               // separable box blur, edges clamped
  const t = new Float32Array(N), o = new Float32Array(N), k = 1 / (2 * r + 1);
  for (let y = 0; y < MH; y++) { const R = y * MW; let s = 0;
    for (let x = -r; x <= r; x++) s += a[R + Math.min(MW - 1, Math.max(0, x))];
    for (let x = 0; x < MW; x++) { t[R + x] = s * k; s += a[R + Math.min(MW - 1, x + r + 1)] - a[R + Math.max(0, x - r)]; } }
  for (let x = 0; x < MW; x++) { let s = 0;
    for (let y = -r; y <= r; y++) s += t[Math.min(MH - 1, Math.max(0, y)) * MW + x];
    for (let y = 0; y < MH; y++) { o[y * MW + x] = s * k; s += t[Math.min(MH - 1, y + r + 1) * MW + x] - t[Math.max(0, y - r) * MW + x]; } }
  return o;
}
function dilate(a, r) {                                             // separable max filter
  const t = new Float32Array(N), o = new Float32Array(N);
  for (let y = 0; y < MH; y++) for (let x = 0; x < MW; x++) { let m = 0; for (let j = Math.max(0, x - r); j <= Math.min(MW - 1, x + r); j++) m = Math.max(m, a[y * MW + j]); t[y * MW + x] = m; }
  for (let y = 0; y < MH; y++) for (let x = 0; x < MW; x++) { let m = 0; for (let j = Math.max(0, y - r); j <= Math.min(MH - 1, y + r); j++) m = Math.max(m, t[j * MW + x]); o[y * MW + x] = m; }
  return o;
}
const median = (arr) => { if (!arr.length) return 0; arr.sort((p, q) => p - q); return arr[arr.length >> 1]; };

export const TUNE = { amp: 5, dist: 20, floor: .45, wspd: 1, fspd: 1 };   // the defaults; ?tune=1 shows sliders for them
export function build({ depth, ids, glow }, px, P = TUNE) {
  const A = new Uint8Array(N * 4), B = new Uint8Array(N * 4);
  const m = new Float32Array(N); for (let i = 0; i < N; i++) m[i] = metres(depth[i]);
  // vegetation: a clean mask (the pass is one sample a pixel: speckled), then per column the height in each plant
  const vb = new Float32Array(N); for (let i = 0; i < N; i++) vb[i] = ids[i] === 3 ? 1 : 0;
  const vs = blur(vb, 2), veg = new Uint8Array(N); for (let i = 0; i < N; i++) veg[i] = vs[i] > .35 ? 1 : 0;
  const hgt = new Float32Array(N);
  for (let x = 0; x < MW; x++) {
    let y = MH - 1;
    while (y >= 0) {
      if (!veg[y * MW + x]) { y--; continue; }
      const y0 = y, below = y0 + 1 < MH ? (y0 + 1) * MW + x : -1;   // a run from its foot up
      const footHidden = below < 0 || veg[below] || depth[below] > depth[y0 * MW + x] + 6;   // the frame's edge, or something nearer
      let y1 = y; while (y1 - 1 >= 0 && veg[(y1 - 1) * MW + x] && depth[(y1 - 1) * MW + x] >= depth[y1 * MW + x] - 6) y1--;   // a farther tree starts a new run
      const len = y0 - y1 + 1;
      for (let yy = y0; yy >= y1; yy--) {
        const i = yy * MW + x, H0 = Math.max(6, Math.min(220, 6 * 1000 / m[i]));   // ~6 m of tree in map pixels at this depth
        const dist = y0 - yy + (footHidden ? H0 * .5 : 0);
        hgt[i] = cl(Math.max(dist / H0, (y0 - yy) / len * .8)) ** 1.3;
      }
      y = y1 - 1;
    }
  }
  const sw0 = new Float32Array(N); for (let i = 0; i < N; i++) sw0[i] = veg[i] ? hgt[i] * Math.min(1, Math.max(P.dist / m[i], P.floor)) : 0;   // full up to 20 m, never under .45: a far forest still waves
  const sw = blur(dilate(blur(sw0, 1), 2 + Math.ceil(P.amp / 4)), 2);   // (as far as the sway reaches)                      // smooth, and reaching a few px past the plant (it swings into the air)
  const vd = new Float32Array(N); for (let i = 0; i < N; i++) vd[i] = veg[i] ? depth[i] : 0;
  const vdn = dilate(vd, 5);
  const hard = (k) => k === 20 || k === 30 || k === 40 || k === 50 || k >= 100;   // tower, portal, house, bridge, rune stones
  // the sky: depth 0 reached from the top row (the falls' spray is depth 0 too, but not open sky)
  const sky = new Float32Array(N), st = [];
  for (let x = 0; x < MW; x++) if (!depth[x] && !ids[x]) { sky[x] = 1; st.push(x); }
  while (st.length) { const i = st.pop(), x = i % MW;
    for (const j of [i - 1, i + 1, i - MW, i + MW]) if (j >= 0 && j < N && !sky[j] && !depth[j] && !ids[j] && Math.abs((j % MW) - x) <= 1) { sky[j] = 1; st.push(j); } }
  // ...and the far mountains are depth 0 too: keep the warp to soft cloud, away from anything sharp (ridges, peaks, rock)
  const lum = new Float32Array(N); for (let i = 0; i < N; i++) lum[i] = (px[i * 4] * .3 + px[i * 4 + 1] * .59 + px[i * 4 + 2] * .11) / 255;
  const edge = new Float32Array(N);
  for (let y = 1; y < MH - 1; y++) for (let x = 1; x < MW - 1; x++) { const i = y * MW + x; edge[i] = Math.abs(lum[i + 1] - lum[i - 1]) + Math.abs(lum[i + MW] - lum[i - MW]); }
  const eS = dilate(blur(edge, 2), 6);
  for (let i = 0; i < N; i++) sky[i] *= 1 - cl((eS[i] - .035) / .04);
  const skyS = blur(blur(sky, 6), 6);
  const river = blur(Float32Array.from(ids, (k) => (k === 1 ? 1 : 0)), 2);
  // the falls: a clean mask (the spray speckles it), and how far below each fall's lip a pixel is (the lip holds, the sheet flows)
  const fs0 = blur(Float32Array.from(ids, (k) => (k === 2 ? 1 : 0)), 2), fcl = new Float32Array(N);
  const fm = [], rm = []; for (let i = 0; i < N; i += 7) { if (ids[i] === 2 && depth[i]) fm.push(m[i]); else if (ids[i] === 1 && depth[i]) rm.push(m[i]); }
  const fallsK = Math.max(.35, Math.min(1, 60 / (median(fm) || 1e9))), ramp = 25 * fallsK + 3;
  for (let x = 0; x < MW; x++) { let top = -1; for (let y = 0; y < MH; y++) { const i = y * MW + x;
    if (fs0[i] > .35) { if (top < 0) top = y; fcl[i] = Math.min(1, fs0[i] * 1.5) * Math.sqrt(cl((y - top) / ramp)); } else top = -1; } }
  const falls = blur(fcl, 1);
  // glow: only what really burns or shines - not the emissive falls water, not sun-lit snow on the peaks
  const gf = new Float32Array(N), gs = new Float32Array(N), cf = [0, 0, 0, 0], cs = [0, 0, 0, 0];
  const wet = dilate(Float32Array.from(ids, (k) => (k === 1 || k === 2 ? 1 : 0)), 6);   // and not the falls' light spilt on the rock by them
  for (let i = 0; i < N; i++) {
    const g = glow[i] / 255, k = ids[i]; if (g < .06 || wet[i] || !depth[i]) continue;   // depth 0: the sky and the sunset-lit far peaks
    const r = px[i * 4], gg = px[i * 4 + 1], bb = px[i * 4 + 2], mx = Math.max(r, gg, bb), sat = mx ? (mx - Math.min(r, gg, bb)) / mx : 0;
    if (k === 30 || k >= 100 || (bb > r * 1.1 && sat > .25)) { gs[i] = g; cs[0] += r * g; cs[1] += gg * g; cs[2] += bb * g; cs[3] += g; }   // runes, the portal: cold light
    else if (r > bb && sat > .35) { gf[i] = g; cf[0] += r * g; cf[1] += gg * g; cf[2] += bb * g; cf[3] += g; }                            // fires, lamps, windows
  }
  const halo = (g) => { const o = blur(blur(g, 10), 10); let mx = 0; for (let i = 0; i < N; i++) mx = Math.max(mx, o[i]); if (mx) for (let i = 0; i < N; i++) o[i] = Math.min(1, o[i] / mx); return o; };
  const hf = halo(gf), hs = halo(gs);
  for (let i = 0; i < N; i++) if (ids[i] === 40 && !gf[i]) {        // the hut: its hearth's warm light in the door and on the logs breathes
    const r = px[i * 4] / 255, gg = px[i * 4 + 1] / 255, bb = px[i * 4 + 2] / 255, mx = Math.max(r, gg, bb), sat = mx ? (mx - Math.min(r, gg, bb)) / mx : 0;
    if (r > bb * 1.4) gf[i] = cl((sat - .4) / .2) * cl((r - .15) / .2) * .5;   // with the fire (no halo of its own: it is the light already)
  }
  const gfs = blur(gf, 1), gss = blur(gs, 1);
  for (let i = 0; i < N; i++) {
    const front = !veg[i] && depth[i] > vdn[i] + 6;                 // a rock or bank in front of the plants stays put
    A[i * 4] = hard(ids[i]) || front ? 0 : Math.round(cl(sw[i]) * 255);
    A[i * 4 + 1] = Math.round(cl(river[i]) * 255); A[i * 4 + 2] = Math.round(cl(falls[i]) * 255);
    A[i * 4 + 3] = Math.round(cl((skyS[i] - .5) * 2) * 255);        // dies out ~6 map px before any edge
    B[i * 4] = Math.round(cl(gfs[i]) * 255); B[i * 4 + 1] = Math.round(cl(gss[i]) * 255);
    B[i * 4 + 2] = Math.round(hf[i] * 255); B[i * 4 + 3] = Math.round(hs[i] * 255);
  }
  // per station: the falls' speed and the river's ripple by their distance; the light colours
  const col = (c, def) => (c[3] ? [c[0] / c[3] / 255, c[1] / c[3] / 255, c[2] / c[3] / 255] : def);
  return { A, B, fallsK, riverK: Math.max(.2, Math.min(1, 40 / (median(rm) || 1e9))),
    fireC: col(cf, [1, .55, .25]), runeC: col(cs, [.5, .75, 1]) };
}

// ---------- the layer ----------
export function initLiving(filmEl) {
  const q = new URLSearchParams(location.search).get('alive');
  const tune = new URLSearchParams(location.search).has('tune');   // TEMPORARY (the owner tunes the sway by eye): sliders
  const P = { ...TUNE };
  if (tune) try { Object.assign(P, JSON.parse(localStorage.getItem('alive-tune') || '{}')); } catch { /* private window */ }
  const off = { setStation() {}, leave() {} };
  if (q === '0') return off;
  const root = document.documentElement, reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const cv = document.createElement('canvas'); cv.className = 'alive'; cv.setAttribute('aria-hidden', 'true');
  const o = { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false, powerPreference: 'low-power' };
  const gl = cv.getContext('webgl2', o) || cv.getContext('webgl', o);
  if (!gl) return off;
  filmEl.querySelector('.clip').before(cv);                         // over the stills, under the hop clip (it covers us in flight)
  const gl2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext;
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.warn('[living]', gl.getShaderInfoLog(s)); return s; };
  const pr = gl.createProgram(); gl.attachShader(pr, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr);
  if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) { cv.remove(); return off; }
  gl.useProgram(pr);
  const U = {}; for (const k of ['r', 't', 'full', 'dbg', 'fallsK', 'fallsL', 'riverK', 'amp', 'wspd', 'fireC', 'runeC', 'S', 'A', 'B']) U[k] = gl.getUniformLocation(pr, k);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  const ap = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(ap); gl.vertexAttribPointer(ap, 2, gl.FLOAT, false, 0, 0);
  const tex = (unit) => { const t_ = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t_);
    for (const [k, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    return t_; };
  const tS = tex(0), tA = tex(1), tB = tex(2);
  gl.uniform1i(U.S, 0); gl.uniform1i(U.A, 1); gl.uniform1i(U.B, 2); gl.uniform1f(U.dbg, q === 'mask' ? 1 : 0);
  gl.clearColor(0, 0, 0, 0);

  const stills = {}, built = {}, waiting = {};
  const still = (id) => (stills[id] ??= new Promise((ok) => { const i = new Image(); i.decoding = 'async'; i.onload = () => ok(i); i.onerror = () => { delete stills[id]; ok(null); }; i.src = `stations/${id}.jpg`; }));
  let worker = null;                                                // the maps -> textures work (0.1-0.4 s) runs off the main thread
  try { worker = new Worker(new URL('./living.js', import.meta.url), { type: 'module' });
    worker.onmessage = (e) => { waiting[e.data.id]?.(e.data.b); delete waiting[e.data.id]; };
    worker.onerror = () => { worker = null; for (const k in waiting) { waiting[k](null); delete waiting[k]; } }; } catch { worker = null; }
  const prepare = (id) => built[id] || (Object.keys(built).length >= 3 && delete built[Object.keys(built)[0]], built[id] = Promise.all([loadMaps(id), still(id)]).then(async ([mp, im]) => {   // per station, once
    if (!mp || !im) return null;
    const c = document.createElement('canvas'); c.width = MW; c.height = MH; const x = c.getContext('2d', { willReadFrequently: true });
    x.drawImage(im, 0, 0, MW, MH); const px = x.getImageData(0, 0, MW, MH).data;   // the still's colours at map size: which glow is fire
    const b = worker && await new Promise((ok) => { waiting[id] = ok; worker.postMessage({ id, maps: mp, px, P }, [px.buffer]); });
    return { b: b || build(mp, px.buffer.byteLength ? px : x.getImageData(0, 0, MW, MH).data, P), im };
  }).then((r) => r || (delete built[id], null)));   // (the last three kept: 4 MB each)
  let want = null, shown = null, raf = 0, last = 0, t0 = performance.now(), iw = 1920, ih = 1080, lost = false, hideT = 0;
  const tierOf = () => (tune ? 2 : reduced.matches ? 0 : q === '1' || q === '2' ? +q : q === 'mask' ? 2 : +(root.dataset.life ?? 2));
  let tier = tierOf();

  function size() {                                                 // the canvas = the film box; the quad = the still's cover box
    const W = filmEl.clientWidth, H = filmEl.clientHeight, k = Math.min(devicePixelRatio || 1, tier >= 2 ? 1.5 : 1);
    const w = Math.max(1, Math.round(W * k)), h = Math.max(1, Math.round(H * k));
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    const c = cover(W, H, iw, ih);
    gl.viewport(0, 0, w, h); gl.uniform4f(U.r, -1 + 2 * c.x / W, 1 - 2 * c.y / H, 2 * c.w / W, -2 * c.h / H);
    gl.uniform1f(U.full, tier >= 2 ? 1 : 0);
  }
  function frame(now) {
    raf = requestAnimationFrame(frame);
    if (tier < 2 && now - last < 30) return;                         // phones: 30 fps is plenty for water and glow
    last = now;
    gl.uniform1f(U.t, ((now - t0) % 3.6e6) / 1000);
    gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  const run = (on) => { if (on && !raf && !lost && shown && tier > 0 && !document.hidden) raf = requestAnimationFrame(frame); else if (!on && raf) { cancelAnimationFrame(raf); raf = 0; } };

  async function setStation(id) {
    want = id; clearTimeout(hideT);
    if (tier === 0 || lost) return;
    if (shown === id) { cv.classList.add('on'); run(true); return; }
    const r = await prepare(id);
    if (want !== id || !r || tier === 0 || lost) return;
    const { b, im } = r;
    iw = im.naturalWidth; ih = im.naturalHeight;
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tS); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
    if (gl2) { gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); }
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tA); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, MW, MH, 0, gl.RGBA, gl.UNSIGNED_BYTE, b.A);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, tB); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, MW, MH, 0, gl.RGBA, gl.UNSIGNED_BYTE, b.B);
    gl.uniform1f(U.fallsK, b.fallsK * P.fspd); gl.uniform1f(U.fallsL, 16 * b.fallsK);
    gl.uniform1f(U.amp, P.amp); gl.uniform1f(U.wspd, P.wspd); gl.uniform1f(U.riverK, b.riverK);
    gl.uniform3fv(U.fireC, b.fireC); gl.uniform3fv(U.runeC, b.runeC);
    shown = id; size(); run(true);
    requestAnimationFrame(() => { if (want === id) cv.classList.add('on'); });   // after the first frame is drawn: fade in
  }
  function leave(to) {                                              // a flight starts: fade out (the still under us is the same picture)
    want = null; cv.classList.remove('on'); clearTimeout(hideT); hideT = setTimeout(() => run(false), 400);
    if (to && tier > 0) prepare(to);                                // the next station is made ready during the flight
  }
  function retier() {
    const t_ = tierOf(); if (t_ === tier) return; tier = t_;
    if (tier === 0) { cv.classList.remove('on'); run(false); return; }
    if (shown) size();
    if (want) setStation(want);
  }
  new MutationObserver(retier).observe(root, { attributes: true, attributeFilter: ['data-life'] });
  reduced.addEventListener?.('change', retier);
  let rz = 0; new ResizeObserver(() => { if (!shown) return; size(); clearTimeout(rz); rz = setTimeout(size, 250); }).observe(filmEl);   // main.js moves --opx 120 ms after a resize
  document.addEventListener('visibilitychange', () => run(!document.hidden && !!want));
  cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); lost = true; run(false); cv.classList.remove('on'); });
  if (tune) {                                                       // TEMPORARY: the sliders (?tune=1), values kept in this browser
    const F = [['amp', 'Сила, px', 0, 60, .5], ['dist', 'Повна сила до, м', 0, 10000, 1], ['floor', 'Далекі, частка сили', 0, 1, .01],
      ['wspd', 'Швидкість вітру', 0, 5, .05], ['fspd', 'Швидкість водоспаду', 0, 5, .05]];
    const box = document.createElement('div'); box.className = 'alive-tune';
    box.style.cssText = 'position:fixed;left:12px;bottom:12px;z-index:9999;width:min(340px,calc(100vw - 24px));padding:10px 12px;border-radius:10px;'
      + 'background:rgb(8 12 18/.82);color:#e9e4d8;font:13px/1.3 system-ui,sans-serif;backdrop-filter:blur(6px);box-shadow:0 4px 20px rgb(0 0 0/.4)';
    box.innerHTML = F.map(([k, l, a, b_, st]) => `<label style="display:block;margin:4px 0">${l}: <input data-n="${k}" type="number" min="${a}" max="${b_}" step="${st}" style="width:76px;background:#111;color:inherit;border:1px solid #444;border-radius:4px"><input data-k="${k}" type="range" min="${a}" max="${b_}" step="${st}" style="width:100%"></label>`).join('')
      + '<button type="button" data-reset style="margin-top:6px;padding:4px 10px;background:#2a2f38;color:inherit;border:1px solid #555;border-radius:6px;cursor:pointer">Скинути</button> <span data-out style="opacity:.7;font-size:12px"></span>';
    const show = () => { for (const [k] of F) { box.querySelector(`[data-k=${k}]`).value = P[k]; box.querySelector(`[data-n=${k}]`).value = P[k]; }
      box.querySelector('[data-out]').textContent = F.map(([k]) => `${k} ${P[k]}`).join(' · '); };
    let rb = 0;
    const apply = (k, v) => { P[k] = +v; show(); try { localStorage.setItem('alive-tune', JSON.stringify(P)); } catch { /* private window */ }
      gl.uniform1f(U.amp, P.amp); gl.uniform1f(U.wspd, P.wspd);
      clearTimeout(rb); rb = setTimeout(() => { for (const id in built) delete built[id]; const id = want || shown; shown = null; if (id) setStation(id); }, 250); };   // dist, floor, falls: the maps again
    box.addEventListener('input', (e) => { const k = e.target.dataset.k || e.target.dataset.n; if (k && e.target.value !== '') apply(k, e.target.value); });
    box.querySelector('[data-reset]').addEventListener('click', () => { Object.assign(P, TUNE); apply('amp', TUNE.amp); });
    for (const ev of ['wheel', 'keydown', 'pointerdown', 'touchstart', 'touchmove', 'click']) box.addEventListener(ev, (e) => e.stopPropagation(), { passive: true });
    show(); document.body.append(box);
  }
  return { setStation, leave };
}

// in the worker: build the textures' bytes and hand them back (transferred, not copied)
if (typeof window === 'undefined' && typeof self !== 'undefined') self.onmessage = (e) => {
  const b = build(e.data.maps, e.data.px, e.data.P); self.postMessage({ id: e.data.id, b }, [b.A.buffer, b.B.buffer]);
};
