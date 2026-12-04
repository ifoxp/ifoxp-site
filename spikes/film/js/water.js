// Waterbending at the falls (the owner: «як в Аватарі», «щоб я в це вірив»): hovering a game card, the big fall gives up
// some of its water - at four places across the sheet streams peel off, first falling with the fall at its own speed,
// then swinging out and over to draw the project's sign in front of the rock: Leyfall a ring round a block, ai_racing a
// circuit with a drop racing round it, NFC-Console a cartridge and its waves, QuickStack an arrow into a chest, the game
// jams a cup and a star. While it holds, the streams keep feeding it (thin at the fall, fuller on the way), it drips
// and the drips go back to the fall; spray and mist where the water tears off the sheet. Another card: the water flows
// over into the new sign; leaving: it all falls.
// Drawn as liquid the way games do it (screen-space fluid rendering, NVIDIA GDC 2010 / Babylon.js): the drops as spheres
// into a height field (max) and a thickness field (sum), the height smoothed edge-aware into one surface, its normal
// lighting it - the fall behind refracted through it by the thickness, Beer-Lambert absorption, the sky by fresnel, the
// sun's glint, the fall's own foam where it runs fast or tears off. Simulation on the CPU (a few thousand drops).
// On a phone a tap on the card does it. Off with reduced motion / ?water=0.
import { cover } from './maps.js';

const IW = 1920, IH = 1080;                       // the falls still, in whose pixels all of this lives
const C = [1010, 560], R = 185;                   // the sign: in front of the rock just left of the big fall (still px)
const SRC = [[1235, 335], [1360, 305], [1480, 325], [1590, 370]];   // where streams tear off the big sheet, under its lip
const FALL_V = 520;                               // the sheet's speed (still px / s): a stream leaves it falling this fast
const BODY = 11, TAU = Math.PI * 2;               // a drop's radius in the sign (still px)

// ---------- the signs: strokes in unit coords (y down), each at(s, t) with s along it in 0..1 ----------
function poly(pts, closed) {                      // a polyline by arc length
  const P = closed ? [...pts, pts[0]] : pts, L = [0];
  for (let i = 1; i < P.length; i++) L.push(L[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
  const tot = L[L.length - 1];
  return (s) => { const d = s * tot; let i = 1; while (i < L.length - 1 && L[i] < d) i++;
    const u = (d - L[i - 1]) / (L[i] - L[i - 1] || 1); return [P[i - 1][0] + (P[i][0] - P[i - 1][0]) * u, P[i - 1][1] + (P[i][1] - P[i - 1][1]) * u]; };
}
const ring = (r, cx = 0, cy = 0, a0 = 0, a1 = 1) => (s) => [cx + r * Math.cos((a0 + (a1 - a0) * s) * TAU), cy + r * Math.sin((a0 + (a1 - a0) * s) * TAU)];
const hex = (r, dy) => [...Array(6)].map((_, k) => [r * Math.cos((k / 6 - .25) * TAU), dy + r * Math.sin((k / 6 - .25) * TAU)]);   // pointy top
const track = (s) => { const a = s * TAU, r = 1 + .2 * Math.sin(3 * a + .3) + .1 * Math.cos(5 * a + .4); return [1.05 * r * Math.cos(a), .72 * r * Math.sin(a)]; };   // a circuit: bends and a chicane
const bob = (t) => .03 * Math.sin(t * 1.6);

// stroke: { at(s, t), closed, flow (turns a second along itself) } or { car: path, flow } (a blob running round a path)
const SIGNS = {
  leyfall: [
    { at: ring(1), closed: true, flow: .05 },
    { at: (s, t) => poly(hex(.5, bob(t)), true)(s), closed: true, flow: .07 },
    ...[5, 1, 3].map((e) => ({ at: (s, t) => { const h = hex(.5, bob(t)); return [h[e][0] * s, bob(t) + (h[e][1] - bob(t)) * s]; } })),
  ],
  race: [
    { at: track, closed: true, flow: .025 },
    { car: track, flow: .3 },
  ],
  nfc: [
    { at: poly([[-1, -.8], [-.1, -.8], [.12, -.58], [.12, .82], [-1, .82]], true), closed: true, flow: .04 },
    { at: poly([[-.8, .08], [-.08, .08], [-.08, .6], [-.8, .6]], true), closed: true, flow: -.06 },
    ...[0, 1, 2].map((k) => ({ at: (s, t) => { const r = (.36 + k * .24) * (1 + .06 * Math.sin(t * 4 - k * 1.1)); return ring(r, .28, .02, -.12, .12)(s); } })),
  ],
  quick: [
    { at: poly([[-.85, -.12], [.85, -.12], [.85, .78], [-.85, .78]], true), closed: true, flow: .04 },
    { at: poly([[-.92, -.46], [.92, -.46], [.92, -.12], [-.92, -.12]], true), closed: true, flow: -.05 },
    { at: (s, t) => [0, -1.2 + .08 * Math.sin(t * 3) + s * .55] },
    { at: (s, t) => { const b = .08 * Math.sin(t * 3); return poly([[-.24, -.86 + b], [0, -.62 + b], [.24, -.86 + b]], false)(s); } },
  ],
  jams: [
    { at: poly([[-.6, -.9], [.6, -.9], [.54, -.45], [.32, -.12], [.1, 0], [-.1, 0], [-.32, -.12], [-.54, -.45]], true), closed: true, flow: .05 },
    { at: ring(.22, -.62, -.64, .25, .75) }, { at: ring(.22, .62, -.64, -.25, .25) },
    { at: (s) => [0, s * .48] },
    { at: poly([[-.46, .48], [.46, .48], [.46, .72], [-.46, .72]], true), closed: true, flow: -.05 },
  ],
};

// a sign -> N drops along its strokes in drawing order (stroke k, place s, offset across O / along P), then cut into one
// run per source: each stream draws its own part of the sign, all at once
function lay(sign, N) {
  const len = sign.map((st) => { if (st.car) return 0; let l = 0, p = st.at(0, 0); for (let i = 1; i <= 160; i++) { const q = st.at(i / 160, 0); l += Math.hypot(q[0] - p[0], q[1] - p[1]); p = q; } return l; });
  const cars = sign.some((st) => st.car) ? Math.round(N * .12) : 0, tot = len.reduce((a, b) => a + b, 0), rest = N - cars;
  const K = new Uint8Array(N), S = new Float32Array(N), O = new Float32Array(N), P = new Float32Array(N), J = new Uint8Array(N), Q = new Float32Array(N);
  let i = 0, lastBody = 0;
  sign.forEach((st, k) => { if (!st.car) lastBody = k; });
  sign.forEach((st, k) => {
    const n = st.car ? cars : k === lastBody ? rest - i : Math.round(rest * len[k] / tot);
    for (let j = 0; j < n && i < N; j++, i++) { K[i] = k; S[i] = st.car ? Math.random() : (j + Math.random() * .6) / n;
      O[i] = (Math.random() - .5) * (st.car ? .12 : .06); P[i] = st.car ? (Math.random() - .5) * .26 : 0; }
  });
  for (; i < N; i++) { K[i] = 0; S[i] = Math.random(); O[i] = (Math.random() - .5) * .06; }
  for (let i = 0; i < N; i++) { const r = i / N * SRC.length; J[i] = Math.min(SRC.length - 1, r | 0); Q[i] = r % 1; }   // its stream, its turn in it
  return { sign, K, S, O, P, J, Q };
}

// a stream's path: leaves the sheet falling with it (its tangent straight down at the fall's speed), swings over to the end
function hermite(p0, p1, u, dur, out) {
  const h00 = 2 * u ** 3 - 3 * u * u + 1, h10 = u ** 3 - 2 * u * u + u, h01 = -2 * u ** 3 + 3 * u * u, h11 = u ** 3 - u * u;
  const dx = p1[0] - p0[0], dy = p1[1] - p0[1], d = Math.hypot(dx, dy);
  const t0x = 0, t0y = FALL_V * dur;              // straight down, as fast as the sheet
  const t1x = dx * 1.1 - d * .25, t1y = dy * .4 - d * .55;   // arriving from out and above
  out[0] = h00 * p0[0] + h10 * t0x + h01 * p1[0] + h11 * t1x; out[1] = h00 * p0[1] + h10 * t0y + h01 * p1[1] + h11 * t1y;
  return out;
}

// ---------- shaders ----------
// drops -> height (max: the nearest surface) and thickness (sum), both in field px
const VS_P = `attribute vec4 a; attribute float fo; uniform vec4 box; uniform vec2 view; uniform float k; varying float rr, an, fm;
void main() { vec2 css = box.xy + a.xy / vec2(${IW}., ${IH}.) * box.zw; gl_Position = vec4(css / view * 2. - 1., 0., 1.); gl_Position.y = -gl_Position.y;
  rr = a.z * box.z / ${IW}. * k; gl_PointSize = 2. * rr + 1.; an = a.w; fm = fo; }`;
const FS_H = `precision mediump float; varying float rr, an, fm; uniform float HS;
void main() { vec2 q = gl_PointCoord * 2. - 1.; float r = dot(q, q); if (r > 1.) discard; gl_FragColor = vec4(sqrt(1. - r) * rr / HS, 0., 0., 1.); }`;
const FS_T = `precision mediump float; varying float rr, an, fm; uniform float TS;
void main() { vec2 q = gl_PointCoord * 2. - 1.; float r = dot(q, q); if (r > 1.) discard; float c = 2. * sqrt(1. - r) * rr / TS;
  gl_FragColor = vec4(c, c * (.5 + .5 * cos(2. * an)), c * (.5 + .5 * sin(2. * an)), c * fm); }`;
const VS_Q = `attribute vec2 p; varying vec2 v; void main() { v = p; gl_Position = vec4(p * 2. - 1., 0., 1.); }`;
// the height smoothed into one surface, edge-aware (a separable bilateral: no melting across a silhouette)
const FS_B = `precision mediump float; varying vec2 v; uniform sampler2D H; uniform vec2 dir; uniform float HS;
void main() { float h0 = texture2D(H, v).r * HS, s = 0., w = 0.;
  for (int i = -6; i <= 6; i++) { float h = texture2D(H, v + dir * float(i)).r * HS; float g = exp(-float(i * i) / 18.) * (h0 > 0. ? exp(-(h - h0) * (h - h0) / 18.) : 1.); s += h * g; w += g; }
  gl_FragColor = vec4(s / w / HS, 0., 0., 1.); }`;
const FS_Q = `precision mediump float; varying vec2 v; uniform sampler2D H, T, S; uniform vec2 px; uniform vec4 box; uniform vec2 view; uniform float t, kpx, HS, TS;
const vec4 FOAM = vec4(1150., 340., 380., 440.);                        // a patch of the big sheet's foam (still px)
float vh(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(vh(i), vh(i + vec2(1, 0)), f.x), mix(vh(i + vec2(0, 1)), vh(i + vec2(1, 1)), f.x), f.y); }
float mir(float x, float L) { return L * abs(fract(x / (2. * L)) * 2. - 1.); }
vec3 st(vec2 p) { return texture2D(S, clamp(p, vec2(1.), vec2(${IW - 1}., ${IH - 1}.)) / vec2(${IW}., ${IH}.)).rgb; }
vec3 foam(vec2 p, vec2 d) { vec3 c = vec3(0.);
  for (int k = -3; k <= 3; k++) { vec2 q = p + d * float(k) * 10.; c += st(FOAM.xy + vec2(mir(q.x, FOAM.z), mir(q.y, FOAM.w))); }
  return c / 7.; }
void main() {
  float h = texture2D(H, v).r * HS;
  float a = smoothstep(.35, 1.6, h); if (a < .002) { gl_FragColor = vec4(0.); return; }
  vec4 T0 = texture2D(T, v); float th = 2. * h * kpx;                    // a rope is as thick as it is tall (still px)
  float hx = (texture2D(H, v + vec2(px.x, 0.)).r - texture2D(H, v - vec2(px.x, 0.)).r) * HS * .5;
  float hy = (texture2D(H, v + vec2(0., px.y)).r - texture2D(H, v - vec2(0., px.y)).r) * HS * .5;
  vec3 n = normalize(vec3(-hx, -hy, 1.));                               // screen frame, y up
  vec2 ns = vec2(n.x, -n.y);                                            // ... on the still, y down
  vec2 css = vec2(v.x, 1. - v.y) * view, sp = (css - box.xy) / box.zw * vec2(${IW}., ${IH}.);
  vec3 bg = st(sp + ns * (th * .3 + 3.));                               // the world behind, bent through the water
  vec3 ab = exp(-th * vec3(.0095, .0042, .0032));                       // Beer-Lambert: deeper water goes green-blue
  float fr = .02 + .98 * pow(1. - n.z, 5.);
  vec3 sky = mix(vec3(.5, .56, .6), vec3(.9, .93, .96), clamp(n.y * .6 + .55, 0., 1.));
  vec3 env = mix((st(sp + ns * 90.) + st(sp + ns * 140. + 9.)) * .5, sky, .3 * max(n.y, 0.));          // what it mirrors: the rock and the fall round it, the sky above
  vec3 L = normalize(vec3(-.45, .55, .7)), hv = normalize(L + vec3(0., 0., 1.));
  float sp1 = pow(max(dot(n, hv), 0.), 260.) * 2.4 + pow(max(dot(n, hv), 0.), 36.) * .16;
  vec3 c = mix(bg * ab, env * .85, clamp(fr * 1.6, 0., 1.)) + vec3(1., .98, .95) * sp1;
  c *= mix(.62, 1., smoothstep(.12, .55, n.z));                         // the rim: light bends away from us there
  vec2 ax = T0.gb / max(T0.r, 1e-4) * 2. - 1.; float an = .5 * atan(ax.y, ax.x); vec2 d = vec2(cos(an), sin(an));
  float fw = T0.a / max(T0.r, 1e-4);                                     // how much of it is torn, fast, aerated water
  float p0 = fract(t * .9), p1 = fract(t * .9 + .5);
  vec3 fo = mix(foam(sp - d * p0 * 80., d), foam(sp - d * p1 * 80. + 31., d), abs(2. * p0 - 1.));
  float nz_ = vn(sp / 22. - d * t * 3.);                                // aerated patches riding along
  c = mix(c, fo * (.82 + .18 * n.z), clamp(smoothstep(.15, .8, fw) * .9 + smoothstep(.55, 1., nz_) * .25 * a, 0., .95));
  gl_FragColor = vec4(c * a, a);
}`;
// mist: soft puffs straight onto the frame
const VS_M = `attribute vec4 a; uniform vec4 box; uniform vec2 view; varying float al;
void main() { vec2 css = box.xy + a.xy / vec2(${IW}., ${IH}.) * box.zw; gl_Position = vec4(css / view * 2. - 1., 0., 1.); gl_Position.y = -gl_Position.y;
  gl_PointSize = a.z * box.z / ${IW}. * 2.; al = a.w; }`;
const FS_M = `precision mediump float; varying float al;
void main() { vec2 q = gl_PointCoord * 2. - 1.; float r = dot(q, q); if (r > 1.) discard; float g = exp(-r * 3.) * al; gl_FragColor = vec4(vec3(.9, .93, .95) * g, g); }`;

export function initWater(filmEl) {
  const root = document.documentElement;
  const cards = [...document.querySelectorAll('.station[data-id="falls"] .card')];
  if (new URLSearchParams(location.search).get('water') === '0' || !cards.length) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const cv = document.createElement('canvas'); cv.className = 'water'; cv.setAttribute('aria-hidden', 'true');
  cv.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none';
  const o = { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false };
  const gl = cv.getContext('webgl2', o) || cv.getContext('webgl', o);
  if (!gl) return;
  const gl2 = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext;
  const flt = gl2 && gl.getExtension('EXT_color_buffer_float');         // the fields in floats; else 8 bits, scaled
  const mm = gl2 ? gl.MAX : gl.getExtension('EXT_blend_minmax')?.MAX_EXT;
  const HS = flt ? 1 : 24, TS = flt ? 1 : 96;
  filmEl.querySelector('.clip').before(cv);
  const prog = (vs, fs) => { const p = gl.createProgram();
    for (const [t_, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const s = gl.createShader(t_); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.warn('[water]', gl.getShaderInfoLog(s)); gl.attachShader(p, s); }
    gl.linkProgram(p); const U = {}; return { p, u: (k) => (U[k] ??= gl.getUniformLocation(p, k)), a: (k) => gl.getAttribLocation(p, k) }; };
  const PH = prog(VS_P, FS_H), PT = prog(VS_P, FS_T), PB = prog(VS_Q, FS_B), PQ = prog(VS_Q, FS_Q), PM = prog(VS_M, FS_M);
  const quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  const pbuf = gl.createBuffer(), mbuf = gl.createBuffer();
  const tex = () => { const t_ = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t_);
    for (const [k, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    return t_; };
  const tS = tex(), F = [tex(), tex(), tex(), tex()].map((t_) => ({ t: t_, fb: gl.createFramebuffer() }));   // height, thickness, blur, smooth height
  const [fH, fT, fB, fS] = F;
  let stillOk = false; const im = new Image(); im.onload = () => { gl.bindTexture(gl.TEXTURE_2D, tS); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im); stillOk = true; }; im.src = 'stations/falls.jpg';

  // the drops: the sign's body (N), the feeding streams (NF), spray (NS); mist puffs apart (NM)
  const coarse = matchMedia('(pointer: coarse)').matches;
  const N = coarse ? 1400 : 2400, NF = coarse ? 260 : 440, NS = coarse ? 160 : 320, NA = N + NF + NS, NM = 48;
  const X = new Float32Array(NA), Y = new Float32Array(NA), VX = new Float32Array(NA), VY = new Float32Array(NA), SX = new Float32Array(NA), SY = new Float32Array(NA);
  const T0 = new Float32Array(NA), DUR = new Float32Array(NA), LIFE = new Float32Array(NA), RAD = new Float32Array(NA), ST = new Uint8Array(NA);   // 0 none, 1 in a stream, 2 held, 3 falling
  const JIT = Float32Array.from({ length: NA }, () => Math.random() * TAU), FEEDU = Float32Array.from({ length: NF }, (_, i) => (i / NF * SRC.length) % 1);
  const attr = new Float32Array(NA * 5), MX = new Float32Array(NM * 4), MV = new Float32Array(NM * 3);   // mist: x y r alpha / vx vy life
  const laid = {}; let cur = null, sign = null, raf = 0, W = 0, H = 0, fw = 0, fh = 0, t1 = 0, feed = 0, mi = 0, si = N + NF;
  const now = () => performance.now() / 1000;
  const tmp = [0, 0];

  function target(i, t) {                        // drop i's place in the sign now (still px) and the stroke's direction there
    const st = sign.sign[sign.K[i]], s = sign.S[i];
    let u, w, tx, ty;
    if (st.car) { const a = (s * .02 + t * st.flow) % 1; [u, w] = st.car(a); const q = st.car((a + .003) % 1); tx = q[0] - u; ty = q[1] - w; const l = Math.hypot(tx, ty) || 1;
      u += tx / l * sign.P[i] - ty / l * sign.O[i]; w += ty / l * sign.P[i] + tx / l * sign.O[i]; }
    else { const a = st.closed ? (s + t * (st.flow || 0) + 1e3) % 1 : s; [u, w] = st.at(a, t);
      const q = st.at(Math.min(1, a + .004), t), p = a + .004 > 1 ? st.at(a - .004, t) : [u, w]; tx = q[0] - p[0]; ty = q[1] - p[1]; const l = Math.hypot(tx, ty) || 1;
      const d = sign.O[i] + .012 * Math.sin(a * 41 - t * 5 + sign.K[i]) + .004 * Math.sin(t * 3.1 + JIT[i]);   // a wave runs along the rope
      u -= ty / l * d; w += tx / l * d; }
    return [C[0] + u * R, C[1] + w * R, Math.atan2(ty, tx)];
  }
  const ropeR = (i, t) => BODY * (1 + .28 * Math.sin(sign.S[i] * 23 - t * 2.4 + sign.K[i] * 2));   // the rope fuller and thinner along it
  function launch(i, t, delay) {                  // drop i leaves its source on the sheet for its place in the sign
    const j = sign.J[i]; SX[i] = SRC[j][0] + (Math.random() - .5) * 34; SY[i] = SRC[j][1] + (Math.random() - .5) * 20;
    T0[i] = t + delay; DUR[i] = .85 + Math.random() * .2; ST[i] = 1; LIFE[i] = 1;
  }
  function spray(x, y, vx, vy, n) {               // fine drops thrown off where water tears or lands
    for (let k = 0; k < n; k++) { const i = si; si = si + 1 >= NA ? N + NF : si + 1;
      X[i] = x; Y[i] = y; VX[i] = vx + (Math.random() - .5) * 260; VY[i] = vy - Math.random() * 220; LIFE[i] = .4 + Math.random() * .4; RAD[i] = 1.5 + Math.random() * 2; ST[i] = 3; }
  }
  function mist(x, y) { const k = mi; mi = (mi + 1) % NM; MX[k * 4] = x; MX[k * 4 + 1] = y; MX[k * 4 + 2] = 30 + Math.random() * 40; MX[k * 4 + 3] = 0;
    MV[k * 3] = -20 - Math.random() * 40; MV[k * 3 + 1] = 30 + Math.random() * 50; MV[k * 3 + 2] = 2.6; }
  function show(key) {                            // a card: the water draws its sign (or flows over from the last one)
    if (key === cur) return;
    const t = now(), morph = !!cur; cur = key; sign = laid[key] ??= lay(SIGNS[key], N); t1 = t;
    for (let i = 0; i < N; i++) {
      if (morph && (ST[i] === 1 || ST[i] === 2)) { SX[i] = X[i]; SY[i] = Y[i]; T0[i] = t + Math.random() * .35; DUR[i] = .55 + Math.random() * .2; ST[i] = 1; LIFE[i] = 0; }   // LIFE 0: a reshape, not from the sheet
      else launch(i, t, sign.Q[i] * 1.5);
    }
    start();
  }
  function drop() {                               // the card left: what is in the air falls
    if (!cur) return; cur = null;
    for (let i = 0; i < N + NF; i++) {
      if (ST[i] === 1 && now() < T0[i]) { ST[i] = 0; continue; }
      if (ST[i]) { ST[i] = 3; LIFE[i] = 1.3; VX[i] *= .5; VY[i] = VY[i] * .5 - Math.random() * 60; }
    }
  }
  function size() {
    W = filmEl.clientWidth; H = filmEl.clientHeight; const dpr = Math.min(devicePixelRatio || 1, 1.5);
    const w = Math.round(W * dpr), h = Math.round(H * dpr); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    fw = Math.max(1, Math.round(w * .6)); fh = Math.max(1, Math.round(h * .6));
    for (const f of F) {
      gl.bindTexture(gl.TEXTURE_2D, f.t);
      if (flt) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, fw, fh, 0, gl.RGBA, gl.HALF_FLOAT, null); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, fw, fh, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      gl.bindFramebuffer(gl.FRAMEBUFFER, f.fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, f.t, 0);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  let last = 0;
  function step(t, dt) {
    let live = 0;
    const hold = !!cur, feeding = hold && t - t1 > .9;
    feed = Math.max(0, Math.min(1, feed + (feeding ? dt * 1.5 : -dt * 3)));
    for (let i = 0; i < N; i++) {                 // the sign's body
      const s = ST[i]; if (!s) { RAD[i] = 0; continue; } live++;
      const ox = X[i], oy = Y[i];
      if (s === 1) {
        if (t < T0[i]) { RAD[i] = LIFE[i] ? 0 : RAD[i]; continue; }
        const u = Math.min(1, (t - T0[i]) / DUR[i]), [tx, ty, ta] = target(i, t);
        if (LIFE[i]) { hermite([SX[i], SY[i]], [tx, ty], u, DUR[i], tmp); X[i] = tmp[0]; Y[i] = tmp[1]; RAD[i] = ropeR(i, t) * (.55 + .45 * u); }   // from the sheet: thin, then full
        else { const e = u * u * (3 - 2 * u); X[i] = SX[i] + (tx - SX[i]) * e; Y[i] = SY[i] + (ty - SY[i]) * e - Math.sin(e * Math.PI) * 40; RAD[i] = ropeR(i, t); }
        if (dt > 0) { VX[i] = (X[i] - ox) / dt; VY[i] = (Y[i] - oy) / dt; }
        attr[i * 5 + 3] = Math.atan2(VY[i], VX[i]); attr[i * 5 + 4] = LIFE[i] ? Math.max(0, 1 - u * 1.6) + Math.min(1, Math.hypot(VX[i], VY[i]) / 1400) * .5 : .2;
        if (u >= 1) ST[i] = 2;
      } else if (s === 2) {                       // held: a spring to its place, so it sloshes and wobbles like liquid
        const [tx, ty, ta] = target(i, t);
        VX[i] += ((tx - X[i]) * 160 - VX[i] * 15) * dt; VY[i] += ((ty - Y[i]) * 160 - VY[i] * 15) * dt;
        X[i] += VX[i] * dt; Y[i] += VY[i] * dt; RAD[i] = ropeR(i, t); attr[i * 5 + 3] = ta; attr[i * 5 + 4] = .3 + .25 * Math.sin(sign.S[i] * 31 - t * 4);
        if (hold && Math.random() < dt * .003 && ty > C[1] - R * .2) { ST[i] = 3; LIFE[i] = 2.2; VY[i] = 30; }   // a drip now and then (~5 a second in all)
      } else {                                    // falling: under gravity, thinning; while the sign holds it goes back into a stream
        VY[i] += 1400 * dt; VX[i] *= 1 - dt * .4; X[i] += VX[i] * dt; Y[i] += VY[i] * dt; LIFE[i] -= dt;
        RAD[i] = ropeR(i, t) * Math.max(.25, Math.min(1, LIFE[i])) * .8; attr[i * 5 + 3] = Math.atan2(VY[i], VX[i]); attr[i * 5 + 4] = .55;
        if (LIFE[i] <= 0 || Y[i] > IH + 30) { if (Y[i] > IH - 120 && Math.random() < .4) spray(X[i], IH - 60, 0, -120, 2);
          if (hold) launch(i, t, Math.random() * .3); else { ST[i] = 0; RAD[i] = 0; } }
      }
    }
    for (let k = 0; k < NF; k++) {                // the feeding streams: off the sheet, down with it, over into the sign
      const i = N + k; if (!sign || feed <= 0) { if (ST[i] !== 3) { ST[i] = 0; RAD[i] = 0; } }
      if (ST[i] === 3) { VY[i] += 1400 * dt; X[i] += VX[i] * dt; Y[i] += VY[i] * dt; LIFE[i] -= dt; RAD[i] *= .99; live++; if (LIFE[i] <= 0) { ST[i] = 0; RAD[i] = 0; } continue; }
      if (!sign || feed <= 0) continue;
      const j = Math.floor(k / NF * SRC.length), u = (FEEDU[k] + t * .75) % 1;
      const end = target(Math.floor((j + .02) / SRC.length * N), t);   // where this stream's run of the sign begins
      const ox = X[i], oy = Y[i]; hermite(SRC[j], end, u, 1.2, tmp);
      X[i] = tmp[0] + Math.sin(u * 19 - t * 7 + j) * 3; Y[i] = tmp[1]; ST[i] = 1; live++;
      RAD[i] = BODY * (.4 + .5 * Math.sin(Math.PI * Math.min(1, u * 1.3))) * feed * (u > .96 ? (1 - u) * 25 : 1);
      if (dt > 0) { VX[i] = (X[i] - ox) / dt; VY[i] = (Y[i] - oy) / dt; }
      attr[i * 5 + 3] = Math.atan2(VY[i], VX[i]); attr[i * 5 + 4] = Math.max(0, 1 - u * 1.8) + .15;
    }
    for (let i = N + NF; i < NA; i++) {           // spray
      if (ST[i] !== 3) { RAD[i] = 0; continue; } live++;
      VY[i] += 1300 * dt; VX[i] *= 1 - dt * 1.5; X[i] += VX[i] * dt; Y[i] += VY[i] * dt; LIFE[i] -= dt;
      attr[i * 5 + 3] = Math.atan2(VY[i], VX[i]); attr[i * 5 + 4] = 1; if (LIFE[i] <= 0) { ST[i] = 0; RAD[i] = 0; }
    }
    if (feed > 0) for (const [x, y] of SRC) {     // where the streams tear off: spray and mist
      if (Math.random() < dt * 14) spray(x + (Math.random() - .5) * 30, y + Math.random() * 30, (Math.random() - .5) * 80, FALL_V * .5, 1);
      if (Math.random() < dt * 2.2) mist(x + (Math.random() - .5) * 40, y + 20);
    }
    for (let k = 0; k < NM; k++) {
      if (MV[k * 3 + 2] <= 0) { MX[k * 4 + 3] = 0; continue; } live++;
      const l = (MV[k * 3 + 2] -= dt), age = 2.6 - l;
      MX[k * 4] += MV[k * 3] * dt; MX[k * 4 + 1] += MV[k * 3 + 1] * dt; MX[k * 4 + 2] += 18 * dt;
      MX[k * 4 + 3] = Math.min(1, age * 2) * Math.max(0, l / 2.6) * .14;
    }
    for (let i = 0; i < NA; i++) { attr[i * 5] = X[i]; attr[i * 5 + 1] = Y[i]; attr[i * 5 + 2] = RAD[i]; }
    return live;
  }

  const bindP = (P) => { gl.bindBuffer(gl.ARRAY_BUFFER, pbuf);
    const a = P.a('a'), f = P.a('fo'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 4, gl.FLOAT, false, 20, 0);
    if (f >= 0) { gl.enableVertexAttribArray(f); gl.vertexAttribPointer(f, 1, gl.FLOAT, false, 20, 16); } return [a, f]; };
  const unbind = (l) => l.forEach((x) => x >= 0 && gl.disableVertexAttribArray(x));
  const bindQ = (P) => { gl.bindBuffer(gl.ARRAY_BUFFER, quad); const a = P.a('p'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0); return [a]; };
  function frame() {
    raf = 0; const t = now(), dt = Math.min(.033, t - (last || t)); last = t;
    const live = step(t, dt), b = cover(W, H, IW, IH), k = fw / W;
    gl.bindBuffer(gl.ARRAY_BUFFER, pbuf); gl.bufferData(gl.ARRAY_BUFFER, attr, gl.DYNAMIC_DRAW);
    const pass = (P, f, eq) => {
      gl.bindFramebuffer(gl.FRAMEBUFFER, f.fb); gl.viewport(0, 0, fw, fh); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(P.p); gl.enable(gl.BLEND); if (eq) gl.blendEquation(eq); gl.blendFunc(gl.ONE, gl.ONE);
      gl.uniform4f(P.u('box'), b.x, b.y, b.w, b.h); gl.uniform2f(P.u('view'), W, H); gl.uniform1f(P.u('k'), k); gl.uniform1f(P.u('HS'), HS); gl.uniform1f(P.u('TS'), TS);
      const l = bindP(P); gl.drawArrays(gl.POINTS, 0, NA); unbind(l); gl.blendEquation(gl.FUNC_ADD);
    };
    pass(PH, fH, mm || gl.FUNC_ADD); pass(PT, fT, gl.FUNC_ADD);
    gl.disable(gl.BLEND); gl.useProgram(PB.p); let l = bindQ(PB); gl.activeTexture(gl.TEXTURE0); gl.uniform1i(PB.u('H'), 0); gl.uniform1f(PB.u('HS'), HS);
    for (const [src, dst, dx, dy] of [[fH, fB, 1, 0], [fB, fS, 0, 1]]) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, dst.fb); gl.bindTexture(gl.TEXTURE_2D, src.t); gl.uniform2f(PB.u('dir'), dx / fw * 1.5, dy / fh * 1.5); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
    unbind(l);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.useProgram(PQ.p); l = bindQ(PQ);
    [[fS.t, 'H'], [fT.t, 'T'], [tS, 'S']].forEach(([t_, n], u) => { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, t_); gl.uniform1i(PQ.u(n), u); });
    gl.uniform2f(PQ.u('px'), 1 / fw, 1 / fh); gl.uniform4f(PQ.u('box'), b.x, b.y, b.w, b.h); gl.uniform2f(PQ.u('view'), W, H);
    gl.uniform1f(PQ.u('t'), t % 3600); gl.uniform1f(PQ.u('kpx'), IW / b.w / k); gl.uniform1f(PQ.u('HS'), HS); gl.uniform1f(PQ.u('TS'), TS);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); unbind(l);
    gl.useProgram(PM.p); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);   // mist over it
    gl.bindBuffer(gl.ARRAY_BUFFER, mbuf); gl.bufferData(gl.ARRAY_BUFFER, MX, gl.DYNAMIC_DRAW);
    const am = PM.a('a'); gl.enableVertexAttribArray(am); gl.vertexAttribPointer(am, 4, gl.FLOAT, false, 0, 0);
    gl.uniform4f(PM.u('box'), b.x, b.y, b.w, b.h); gl.uniform2f(PM.u('view'), W, H); gl.drawArrays(gl.POINTS, 0, NM); gl.disableVertexAttribArray(am); gl.disable(gl.BLEND);
    if (live) raf = requestAnimationFrame(frame); else { gl.clear(gl.COLOR_BUFFER_BIT); last = 0; }
  }
  function start() { if (!stillOk) { im.addEventListener('load', start, { once: true }); return; } if (!raf) { size(); raf = requestAnimationFrame(frame); } }

  const can = () => root.dataset.at === 'falls' && !reduced.matches;   // asked for by a hover: even at the lowest tier
  const KEYS = ['leyfall', 'race', 'nfc', 'quick', 'jams'];
  let grace = 0;                                  // card to card: the water reshapes, it doesn't fall in between
  const leave = () => { clearTimeout(grace); grace = setTimeout(drop, 220); }, enter = (k) => { clearTimeout(grace); show(KEYS[k]); };
  cards.forEach((c, k) => { if (!KEYS[k]) return;
    c.addEventListener('pointerenter', (e) => { if (e.pointerType !== 'touch' && can()) enter(k); });
    c.addEventListener('pointerleave', (e) => { if (e.pointerType !== 'touch' && cur === KEYS[k]) leave(); });
    c.addEventListener('click', (e) => { if (e.pointerType === 'touch' || coarse) { if (cur === KEYS[k]) drop(); else if (can()) show(KEYS[k]); } });
  });
  new MutationObserver(() => { if (root.dataset.at !== 'falls') drop(); }).observe(root, { attributes: true, attributeFilter: ['data-at'] });
  addEventListener('resize', () => raf && size());
}
