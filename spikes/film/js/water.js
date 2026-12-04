// Waterbending at the falls (the owner: «як в Аватарі»): hovering a game card, water leaves the big fall in a stream and
// draws the project's sign in the air in front of it - Leyfall a spell ring round a block, ai_racing a winding track with
// a drop racing round it, NFC-Console a cartridge and its pulsing NFC waves, QuickStack an arrow into a chest, the game
// jams a cup with a star turning in it. Another card: the water
// flows over into the new sign; leaving: it falls. The drops are simulated here (CPU, a few thousand), drawn as soft blobs
// into a field at half size, and the field is shaded as the fall's own water: its foam carried along the stream. On a phone a tap on the card does it. Off with reduced motion / ?water=0.
import { cover } from './maps.js';

const IW = 1920, IH = 1080;                       // the falls still, in whose pixels all of this lives
const C = [1180, 560], R = 215;                   // the sign: centre and size (still px) - in front of the big fall
const SPAWN = [1440, 330];                        // where the stream leaves the falling sheet, under its lip
const BLOB = 10;                                 // a drop's radius (still px)
const TAU = Math.PI * 2;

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
const track = (s) => { const a = s * TAU, r = 1 + .17 * Math.sin(3 * a + .3) + .09 * Math.cos(5 * a + .4); return [1.02 * r * Math.cos(a), .7 * r * Math.sin(a)]; };   // a circuit: three bends and a chicane
const offset = (f, d) => (s) => { const p = f(s), q = f((s + .002) % 1), tx = q[0] - p[0], ty = q[1] - p[1], l = Math.hypot(tx, ty) || 1; return [p[0] - ty / l * d, p[1] + tx / l * d]; };

// stroke: { at(s, t), closed, flow (turns a second along itself) } or { car: path, flow } (a blob running round a path)
const SIGNS = {
  leyfall: [
    { at: ring(1), closed: true, flow: .035 },
    { at: ring(.86), closed: true, flow: -.05 },
    ...[...Array(8)].map((_, k) => ({ at: (s, t) => { const a = (k / 8 + t * .035) * TAU, r = .88 + s * .1; return [r * Math.cos(a), r * Math.sin(a)]; } })),   // the rune ticks ride the ring
    { at: (s, t) => { const h = hex(.52, .03 * Math.sin(t * 1.6)); return poly(h, true)(s); }, closed: true, flow: .06 },   // the block, bobbing
    ...[0, 1, 2].map((k) => ({ at: (s, t) => { const h = hex(.52, .03 * Math.sin(t * 1.6)), e = h[[5, 1, 3][k]]; return [e[0] * s, h[0][1] - h[0][1] + .03 * Math.sin(t * 1.6) + (e[1] - .03 * Math.sin(t * 1.6)) * s]; } })),
  ],
  race: [
    { at: offset(track, .11), closed: true, flow: .02 },
    { at: offset(track, -.11), closed: true, flow: .02 },
    { at: (s) => { const p = offset(track, .11)(0), q = offset(track, -.11)(0); return [p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s]; } },   // the start line
    { car: track, flow: .32 },
  ],
  nfc: [
    { at: poly([[-1, -.78], [-.08, -.78], [.12, -.58], [.12, .82], [-1, .82]], true), closed: true, flow: .03 },
    { at: poly([[-.84, .06], [-.04, .06], [-.04, .64], [-.84, .64]], true), closed: true, flow: -.05 },   // the label
    ...[-.6, -.47, -.34].map((y) => ({ at: (s) => [-.84 + s * .5, y] })),                                  // the grip
    ...[0, 1, 2].map((k) => ({ at: (s, t) => { const r = (.3 + k * .2) * (1 + .07 * Math.sin(t * 4 - k * 1.1)); return ring(r, .22, .02, -.13, .13)(s); } })),   // the waves, pulsing out
  ],
  quick: [                                       // QuickStack: the stack goes into the chest
    { at: poly([[-.8, -.1], [.8, -.1], [.8, .75], [-.8, .75]], true), closed: true, flow: .03 },
    { at: poly([[-.86, -.42], [.86, -.42], [.86, -.1], [-.86, -.1]], true), closed: true, flow: -.04 },
    { at: poly([[-.11, -.24], [.11, -.24], [.11, .06], [-.11, .06]], true), closed: true, flow: .1 },
    { at: (s, t) => { const b = .08 * Math.sin(t * 3); return [0, -1.12 + b + s * .5]; } },
    { at: (s, t) => { const b = .08 * Math.sin(t * 3); return poly([[-.2, -.8 + b], [0, -.58 + b], [.2, -.8 + b]], false)(s); } },
  ],
  jams: [                                        // the game jams: a cup with a star turning in it
    { at: poly([[-.55, -.85], [.55, -.85], [.5, -.45], [.3, -.13], [.1, 0], [-.1, 0], [-.3, -.13], [-.5, -.45]], true), closed: true, flow: .04 },
    { at: ring(.2, -.56, -.62, .25, .75) }, { at: ring(.2, .56, -.62, -.25, .25) },
    { at: (s) => [0, s * .45] },
    { at: poly([[-.42, .45], [.42, .45], [.42, .66], [-.42, .66]], true), closed: true, flow: -.05 },
    { at: (s, t) => { const a0 = t * .25; return poly([...Array(10)].map((_, k) => { const r = k % 2 ? .08 : .2, a = (k / 10 + a0) * TAU - TAU / 4; return [r * Math.cos(a), -.45 + r * Math.sin(a)]; }), true)(s); }, closed: true, flow: .05 },
  ],
};

// a sign -> N drops along its strokes, in drawing order: stroke k, place s, offset across it
function lay(sign, N) {
  const len = sign.map((st) => { if (st.car) return 0; let l = 0, p = st.at(0, 0); for (let i = 1; i <= 120; i++) { const q = st.at(i / 120, 0); l += Math.hypot(q[0] - p[0], q[1] - p[1]); p = q; } return l; });
  const cars = sign.some((st) => st.car) ? Math.round(N * .13) : 0, tot = len.reduce((a, b) => a + b, 0), rest = N - cars;
  const K = new Uint8Array(N), S = new Float32Array(N), O = new Float32Array(N), P = new Float32Array(N);
  let i = 0;
  sign.forEach((st, k) => {
    const n = st.car ? cars : k === sign.length - 1 ? rest - i + (sign.at(-1).car ? 0 : 0) : Math.round(rest * len[k] / tot);
    for (let j = 0; j < n && i < N; j++, i++) { K[i] = k; S[i] = st.car ? Math.random() : (j + Math.random() * .5) / n;
      O[i] = st.car ? (Math.random() - .5) * .1 : (Math.random() - .5) * .05; P[i] = st.car ? (Math.random() - .5) * .24 : 0; }
  });
  for (; i < N; i++) { K[i] = 0; S[i] = Math.random(); O[i] = (Math.random() - .5) * .05; }
  return { sign, K, S, O, P };
}

// the drops -> a field: thickness, and the stream's direction there (as the doubled angle, so opposite ways don't cancel)
const VS_P = `attribute vec4 a; uniform vec4 box; uniform vec2 view; uniform float k; varying float th;
void main() { vec2 css = box.xy + a.xy / vec2(${IW}., ${IH}.) * box.zw; gl_Position = vec4(css / view * 2. - 1., 0., 1.); gl_Position.y = -gl_Position.y;
  gl_PointSize = a.z * box.z / ${IW}. * k * 2.; th = a.w; }`;
const FS_P = `precision mediump float; varying float th;
void main() { vec2 q = gl_PointCoord * 2. - 1.; float r = dot(q, q); if (r > 1.) discard; float g = exp(-r * 3.2) * .34;
  gl_FragColor = vec4(g, g * (.5 + .5 * cos(2. * th)), g * (.5 + .5 * sin(2. * th)), g); }`;
const VS_Q = `attribute vec2 p; varying vec2 v; void main() { v = p; gl_Position = vec4(p * 2. - 1., 0., 1.); }`;
// the field -> water made of the fall itself: its foam (a patch of the big sheet, mirrored round) carried along the stream
// (a two-phase flow map) and smeared along it into streaks; a rope's volume by its edges going darker, a glint, and a soft
// shade round it so white water reads on the white fall
const FS_Q = `precision mediump float; varying vec2 v; uniform sampler2D F, S; uniform vec2 px; uniform vec4 box; uniform vec2 view; uniform float t;
const vec4 FOAM = vec4(1150., 320., 380., 460.);                        // the patch of the big sheet (still px)
float hgt(float f) { return smoothstep(.12, .9, f); }               // the rope's height for its light (the field itself grows without end)
float mir(float x, float L) { return L * abs(fract(x / (2. * L)) * 2. - 1.); }
vec3 foam(vec2 p, vec2 d) { vec3 c = vec3(0.);
  for (int k = -3; k <= 3; k++) { vec2 q = p + d * float(k) * 11.; c += texture2D(S, (FOAM.xy + vec2(mir(q.x, FOAM.z), mir(q.y, FOAM.w))) / vec2(${IW}., ${IH}.)).rgb; }
  return c / 7.; }
void main() {
  vec4 F0 = texture2D(F, v); float f = F0.r;
  if (f < .04) { gl_FragColor = vec4(0.); return; }
  float m = smoothstep(.17, .26, f), sh = smoothstep(.04, .17, f) * (1. - m) * .26;
  float fx = hgt(texture2D(F, v + vec2(px.x, 0.)).r) - hgt(texture2D(F, v - vec2(px.x, 0.)).r), fy = hgt(texture2D(F, v + vec2(0., px.y)).r) - hgt(texture2D(F, v - vec2(0., px.y)).r);
  vec3 n = normalize(vec3(-fx * 2.2, -fy * 2.2, 1.));
  vec2 ax = F0.gb / f * 2. - 1.; float an = .5 * atan(ax.y, ax.x); vec2 d = vec2(cos(an), sin(an));   // the stream's way here
  vec2 css = vec2(v.x, 1. - v.y) * view, sp = (css - box.xy) / box.zw * vec2(${IW}., ${IH}.);      // this pixel on the still
  float p0 = fract(t * .9), p1 = fract(t * .9 + .5);
  vec3 c0 = foam(sp - d * p0 * 70., d), c1 = foam(sp - d * p1 * 70. + 23., d);
  vec3 c = mix(c0, c1, abs(2. * p0 - 1.));
  c *= .72 + .28 * n.z;                                                 // the rope's sides in shadow
  c += vec3(.95, .97, 1.) * pow(max(dot(n, normalize(vec3(-.35, .55, 1.))), 0.), 60.) * .45;   // the sun's glint
  vec3 shc = vec3(.08, .13, .17);                                      // the fall's own blue-grey shadow
  gl_FragColor = vec4(c * m + shc * sh, m + sh);
}`;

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
  const half = typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext && gl.getExtension('EXT_color_buffer_float');   // the field in floats: no clipping where drops pile up
  filmEl.querySelector('.clip').before(cv);
  const prog = (vs, fs) => { const p = gl.createProgram();
    for (const [t_, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const s = gl.createShader(t_); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.warn('[water]', gl.getShaderInfoLog(s)); gl.attachShader(p, s); }
    gl.linkProgram(p); const U = {}; return { p, u: (k) => (U[k] ??= gl.getUniformLocation(p, k)) }; };
  const PP = prog(VS_P, FS_P), PQ = prog(VS_Q, FS_Q);
  const quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  const pbuf = gl.createBuffer();
  const tex = () => { const t_ = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t_);
    for (const [k, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    return t_; };
  const tF = tex(), tS = tex(), fb = gl.createFramebuffer();
  let stillOk = false; const im = new Image(); im.onload = () => { gl.bindTexture(gl.TEXTURE_2D, tS); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im); stillOk = true; }; im.src = 'stations/falls.jpg';

  const N = matchMedia('(pointer: coarse)').matches ? 1500 : 2600;
  const X = new Float32Array(N), Y = new Float32Array(N), VX = new Float32Array(N), VY = new Float32Array(N), SX = new Float32Array(N), SY = new Float32Array(N);
  const T0 = new Float32Array(N), DUR = new Float32Array(N), LIFE = new Float32Array(N), ST = new Uint8Array(N);   // 0 none, 1 flying in, 2 held, 3 falling
  const VIS = new Uint8Array(N), JIT = Float32Array.from({ length: N }, () => Math.random() * TAU);
  const attr = new Float32Array(N * 4);
  const laid = {}; let cur = null, sign = null, raf = 0, W = 0, H = 0, dpr = 1, fw = 0, fh = 0;
  const now = () => performance.now() / 1000;

  function target(i, t) {                        // drop i's place in the sign now (still px)
    const st = sign.sign[sign.K[i]], s = sign.S[i];
    let u, w, d, ang = 0;
    if (st.car) { const a = (s * .02 + t * st.flow) % 1; [u, w] = st.car(a); const q = st.car((a + .003) % 1); const tx = q[0] - u, ty = q[1] - w, l = Math.hypot(tx, ty) || 1;
      u += tx / l * sign.P[i] - ty / l * sign.O[i]; w += ty / l * sign.P[i] + tx / l * sign.O[i]; ang = Math.atan2(ty, tx); }
    else { const a = st.closed ? (s + t * (st.flow || 0) + 1e3) % 1 : s; [u, w] = st.at(a, t);
      const q = st.at(Math.min(1, a + .004), t), p = a + .004 > 1 ? st.at(a - .004, t) : [u, w]; const tx = q[0] - p[0], ty = q[1] - p[1], l = Math.hypot(tx, ty) || 1;
      d = sign.O[i] + .006 * Math.sin(t * 3.1 + JIT[i]); u -= ty / l * d; w += tx / l * d; ang = Math.atan2(ty, tx); }
    return [C[0] + u * R, C[1] + w * R, ang];
  }
  function show(key) {                           // a card: the water draws its sign (or flows over from the last one)
    if (key === cur) return;
    const t = now(); cur = key; sign = laid[key] ??= lay(SIGNS[key], N);
    for (let i = 0; i < N; i++) {
      if (ST[i] === 1 || ST[i] === 2 || (ST[i] === 3 && LIFE[i] > .5)) { SX[i] = X[i]; SY[i] = Y[i]; T0[i] = t + (i / N) * .5; DUR[i] = .5 + Math.random() * .25; VIS[i] = 1; }
      else { SX[i] = SPAWN[0] + (Math.random() - .5) * 26; SY[i] = SPAWN[1] + (Math.random() - .5) * 26; T0[i] = t + (i / N) * 1.5; DUR[i] = .6 + Math.random() * .25; VIS[i] = 0; }
      ST[i] = 1; LIFE[i] = 1;
    }
    start();
  }
  function drop() {                              // the card left: what is in the air falls
    if (!cur) return; cur = null;
    for (let i = 0; i < N; i++) {
      if (ST[i] === 1 && !VIS[i]) { ST[i] = 0; continue; }
      if (ST[i]) { ST[i] = 3; LIFE[i] = 1; VX[i] = VX[i] * .6 + (Math.random() - .5) * 60; VY[i] = VY[i] * .6 - Math.random() * 40; }
    }
  }
  function size() {
    W = filmEl.clientWidth; H = filmEl.clientHeight; dpr = Math.min(devicePixelRatio || 1, 1.5);
    const w = Math.round(W * dpr), h = Math.round(H * dpr); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    fw = Math.max(1, w >> 1); fh = Math.max(1, h >> 1);
    gl.bindTexture(gl.TEXTURE_2D, tF);
    if (half) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, fw, fh, 0, gl.RGBA, gl.HALF_FLOAT, null); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, fw, fh, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tF, 0); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }
  let last = 0;
  function frame() {
    raf = 0; const t = now(), dt = Math.min(.05, t - (last || t)); last = t;
    let live = 0;
    for (let i = 0; i < N; i++) {
      const s = ST[i]; if (!s) { attr[i * 4 + 2] = 0; continue; }
      const ox = X[i], oy = Y[i]; let sz = 1, an = null;
      if (s === 1) {
        if (t < T0[i]) { if (!VIS[i]) { attr[i * 4 + 2] = 0; live++; continue; } }
        else {
          VIS[i] = 1; const u = Math.min(1, (t - T0[i]) / DUR[i]), e = u * u * (3 - 2 * u), [tx, ty] = target(i, t);
          const mx = (SX[i] + tx) / 2, my = (SY[i] + ty) / 2, dx = tx - SX[i], dy = ty - SY[i], dl = Math.hypot(dx, dy);
          const cx = mx - dy * .35 - dl * .05, cy = my + dx * .35 - dl * .25;   // the stream arcs out and up
          X[i] = (1 - e) * (1 - e) * SX[i] + 2 * (1 - e) * e * cx + e * e * tx; Y[i] = (1 - e) * (1 - e) * SY[i] + 2 * (1 - e) * e * cy + e * e * ty;
          sz = .75 + .25 * e; if (u >= 1) ST[i] = 2;
        }
      } else if (s === 2) { const [tx, ty, ta] = target(i, t), k = Math.min(1, dt * 14); X[i] += (tx - X[i]) * k; Y[i] += (ty - Y[i]) * k; an = ta; }
      else { VY[i] += 1500 * dt; X[i] += VX[i] * dt; Y[i] += VY[i] * dt; LIFE[i] -= dt / 1.3; sz = Math.max(0, LIFE[i]) * .9; if (LIFE[i] <= 0 || Y[i] > IH + 40) { ST[i] = 0; sz = 0; } }
      if (s !== 3 && dt > 0) { VX[i] = (X[i] - ox) / dt; VY[i] = (Y[i] - oy) / dt; }
      if (an === null) an = Math.hypot(VX[i], VY[i]) > 1 ? Math.atan2(VY[i], VX[i]) : attr[i * 4 + 3];   // in flight and falling: the way it moves
      attr[i * 4] = X[i]; attr[i * 4 + 1] = Y[i]; attr[i * 4 + 2] = BLOB * sz; attr[i * 4 + 3] = an; live++;
    }
    const b = cover(W, H, IW, IH);
    // the field
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.viewport(0, 0, fw, fh); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.useProgram(PP.p); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    gl.bindBuffer(gl.ARRAY_BUFFER, pbuf); gl.bufferData(gl.ARRAY_BUFFER, attr, gl.DYNAMIC_DRAW);
    const ap = gl.getAttribLocation(PP.p, 'a'); gl.enableVertexAttribArray(ap); gl.vertexAttribPointer(ap, 4, gl.FLOAT, false, 0, 0);
    gl.uniform4f(PP.u('box'), b.x, b.y, b.w, b.h); gl.uniform2f(PP.u('view'), W, H); gl.uniform1f(PP.u('k'), fw / W);
    gl.drawArrays(gl.POINTS, 0, N); gl.disableVertexAttribArray(ap);
    // the water
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, cv.width, cv.height); gl.clear(gl.COLOR_BUFFER_BIT); gl.disable(gl.BLEND);
    gl.useProgram(PQ.p); gl.bindBuffer(gl.ARRAY_BUFFER, quad); const aq = gl.getAttribLocation(PQ.p, 'p'); gl.enableVertexAttribArray(aq); gl.vertexAttribPointer(aq, 2, gl.FLOAT, false, 0, 0);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tF); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tS);
    gl.uniform1i(PQ.u('F'), 0); gl.uniform1i(PQ.u('S'), 1); gl.uniform2f(PQ.u('px'), 1 / fw, 1 / fh);
    gl.uniform4f(PQ.u('box'), b.x, b.y, b.w, b.h); gl.uniform2f(PQ.u('view'), W, H); gl.uniform1f(PQ.u('t'), t % 3600);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.disableVertexAttribArray(aq);
    if (live) raf = requestAnimationFrame(frame); else { gl.clear(gl.COLOR_BUFFER_BIT); last = 0; }
  }
  function start() { if (!raf && stillOk) { size(); raf = requestAnimationFrame(frame); } else if (!stillOk) im.addEventListener('load', start, { once: true }); }

  const can = () => root.dataset.at === 'falls' && !reduced.matches;   // asked for by a hover: even at the lowest tier
  const KEYS = ['leyfall', 'race', 'nfc', 'quick', 'jams'];
  cards.forEach((c, k) => { if (!KEYS[k]) return;
    c.addEventListener('pointerenter', (e) => { if (e.pointerType !== 'touch' && can()) show(KEYS[k]); });
    c.addEventListener('pointerleave', (e) => { if (e.pointerType !== 'touch' && cur === KEYS[k]) drop(); });
    c.addEventListener('click', (e) => { if (e.pointerType === 'touch' || matchMedia('(pointer: coarse)').matches) { if (cur === KEYS[k]) drop(); else if (can()) show(KEYS[k]); } });
  });
  new MutationObserver(() => { if (root.dataset.at !== 'falls') drop(); }).observe(root, { attributes: true, attributeFilter: ['data-at'] });
  addEventListener('resize', () => raf && size());
}
