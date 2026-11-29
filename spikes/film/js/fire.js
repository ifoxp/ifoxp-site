// Fire under the hand (the owner's request), v4: a real GPU burn, like lit paper.
// The mouse pointer is an arrow made of fire (hotspot at its tip); every letter it touches catches fire at once, right
// where it was touched, and burns slowly (a letter takes several seconds):
//   - per pixel of the glyph a burn time = when the front reaches it (distance from the ignition points at a speed that
//     scales with the font, faster upward, a ragged edge from two octaves of noise). The age behind the front runs a
//     colour ramp: ink -> scorched -> a thin white-yellow hot edge -> orange/red glow -> char with flickering ember
//     specks -> pale ash with dark char grain. So what the front has passed turns to char and ash at once, per pixel,
//     while the rest of the letter keeps its normal look;
//   - flames are a small buoyant fluid sim (WebGL2, ~1/3 screen): the burning front pixels of every glyph inject heat and
//     smoke, heat rises by buoyancy, curls (vorticity confinement) and cools into grey smoke, so licking flames grow out
//     of the actual strokes and get bigger on big letters; the render adds fine rising noise, a soft glow and embers;
//   - fire creeps on only as far as it physically reaches: a letter lights its neighbour on the same line when its
//     front gets to the facing ink edge, plus the time to cross the gap; ink gaps up to ~1/4 em (letter gaps) can be
//     crossed, word gaps and other lines cannot, and the creep stops 1-3 letters from where the hand lit it.
// Exactly two looks: normal and BURNT (pale ash with dark char grain); burnt stays until a reload or a language switch.
// While a letter burns the DOM glyph is transparent (.ch.burning) and the overlay draws it; when every pixel is ash the
// DOM takes over with the identical CSS look (.ch.burnt: same ash gradient and the same grain tile), the overlay lets
// go. Text never moves (classes change colour/background only). The canvas runs only while something burns, smokes
// or the pointer is in. Mouse only: touch, pen, reduced motion or no WebGL2 keep the system cursor and plain text.

const fine = matchMedia('(hover: hover) and (pointer: fine)');
const still = matchMedia('(prefers-reduced-motion: reduce)');
let glOK = null;
function glSupport() {
  if (glOK === null) {
    try {
      const g = document.createElement('canvas').getContext('webgl2');
      glOK = !!(g && g.getExtension('EXT_color_buffer_float'));
      g?.getExtension('WEBGL_lose_context')?.loseContext();
    } catch { glOK = false; }
  }
  return glOK;
}
export const fireOn = () => fine.matches && !still.matches && glSupport();

const ROOTS = '#panel, .hud, .places';                        // all visible text can burn
const SKIP = '.sr, .spark, script, style, title';
const FADERS = '.label, .rail .name, .hint-next, .brand, .btn.copy .l1, .btn.copy .l2';

// ---------- per-letter spans (once per text node; whitespace stays plain text, so line breaking is unchanged) ----------
export function splitLetters(el) {
  if (!fireOn() || !el || !el.closest?.(ROOTS)) return;
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const nodes = []; while (walk.nextNode()) nodes.push(walk.currentNode);
  for (const n of nodes) {
    const p = n.parentElement;
    if (!n.nodeValue.trim() || p.classList.contains('ch') || p.closest(SKIP)) continue;
    const frag = document.createDocumentFragment();
    for (const part of n.nodeValue.split(/(\s+)/)) {
      if (!part) continue;
      if (/^\s+$/.test(part)) { frag.append(part); continue; }
      for (const c of part) { const s = document.createElement('span'); s.className = 'ch'; s.textContent = c; frag.append(s); }
    }
    n.replaceWith(frag);
  }
}

// ---------- tuning ----------
const SPEED_EM = 0.075;    // the front crawls 0.075 em a second (titles over 40 px x0.22 in light(): the name slower than the body)
const GAP_EM = 0.24;       // ink gaps the fire can jump (letter gaps yes, a word space no)
const PAD_EM = 0.22;       // glyph tile margin (overhangs)
const ASH_END = 6.0;       // s after the front: the pixel is final ash (keep in step with the shader ramp)
const JIT_EM = 0.27;       // the most the ragged edge lags the clean front, em
const SIM = 0.24;          // fluid cells per CSS px (0.36 lagged)
const ATLAS = 2048;
// the arrow: tip = hotspot
const ARROW = [[0, 0], [0, 17], [4.1, 13.2], [6.9, 19.6], [9.6, 18.4], [6.8, 12.2], [12, 12.2]];

const lum = (c) => { const m = c.match(/[\d.]+/g); if (!m) return 1; if (m.length > 3 && +m[3] < 0.1) return -1;
  return (0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]) / 255; };
const rgb = (c) => { const m = c.match(/[\d.]+/g) || [255, 255, 255]; return [m[0] / 255, m[1] / 255, m[2] / 255]; };
const devOn = () => /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname) || new URLSearchParams(location.search).has('dev');

// ---------- GLSL ----------
const NOISE = `
float hash(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x*p.y); }
float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f*f*(3.0 - 2.0*f);
  return mix(mix(hash(i), hash(i + vec2(1,0)), u.x), mix(hash(i + vec2(0,1)), hash(i + vec2(1,1)), u.x), u.y); }
float fbm(vec2 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 4; i++){ s += a*vnoise(p); p = p*2.03 + 17.1; a *= 0.5; } return s; }
`;
const V_LETTER = `#version 300 es
layout(location=0) in vec2 aPos;
layout(location=1) in vec4 iBox; layout(location=2) in vec4 iTile; layout(location=3) in vec4 iMisc;
layout(location=4) in vec4 iE0; layout(location=5) in vec4 iE1; layout(location=6) in vec4 iE2; layout(location=7) in vec4 iE3;
layout(location=8) in vec4 iInk; layout(location=9) in vec4 iClip; layout(location=10) in vec4 iExtra;
uniform vec2 uView, uAtlas;
out vec2 vLp, vUv, vScr;
flat out vec4 fMisc, fE0, fE1, fE2, fE3, fInk, fClip, fExtra, fBox;
void main(){
  vec2 c = aPos*0.5 + 0.5;
  float pad = iMisc.x;
  vLp = -pad + c*(iBox.zw + 2.0*pad);
  vScr = iBox.xy + vLp;
  vUv = (iTile.xy + c*iTile.zw)/uAtlas;
  fMisc = iMisc; fE0 = iE0; fE1 = iE1; fE2 = iE2; fE3 = iE3; fInk = iInk; fClip = iClip; fExtra = iExtra; fBox = iBox;
  gl_Position = vec4(vScr.x/uView.x*2.0 - 1.0, 1.0 - vScr.y/uView.y*2.0, 0.0, 1.0);
}`;
const BURN = `
in vec2 vLp, vUv, vScr;
flat in vec4 fMisc, fE0, fE1, fE2, fE3, fInk, fClip, fExtra, fBox;
uniform float uTime;
float aniso(vec2 d){ return length(vec2(d.x, d.y < 0.0 ? d.y*0.78 : d.y*1.25)); }   // fire climbs faster than it sinks
float tE(vec4 e, vec2 lp, float sp, float r0){ return e.z + max(0.0, aniso(lp - e.xy) - r0)/sp; }
float flare(vec4 e, vec2 lp, float fs){ vec2 d = (lp - e.xy)/(0.32*fs); float a = uTime - e.z;
  return exp(-dot(d, d))*smoothstep(0.0, 0.04, a)*(1.0 - smoothstep(0.25, 1.3, a)); }
float tBurn(vec2 lp){
  float sp = fMisc.z, fs = fMisc.y, r0 = 0.07*fs;          // the match: a small patch is alight at once
  float tb = min(min(tE(fE0, lp, sp, r0), tE(fE1, lp, sp, r0)), min(tE(fE2, lp, sp, r0), tE(fE3, lp, sp, r0)));
  vec2 q = lp/fs + fExtra.x;
  float n1 = fbm(q*2.2), n2 = vnoise(q*10.0 + 3.1);      // broad ragged edge + fine fray
  return tb + (n1*0.22 + n2*0.05)*fs/sp;                 // only ever later than the clean front: lit = lit now
}`;
const F_LETTER = `#version 300 es
precision highp float;
${NOISE}${BURN}
uniform sampler2D uAtlasT, uGrain;
out vec4 o;
vec3 ashCol(vec2 lp){
  float fl = fMisc.w; bool dark = mod(fl, 2.0) > 0.5; bool sm = mod(floor(fl/2.0), 2.0) > 0.5;
  vec3 hi = dark ? vec3(.165,.110,.078) : sm ? vec3(.749,.722,.678) : vec3(.851,.827,.788);
  vec3 lo = dark ? vec3(.078,.047,.031) : sm ? vec3(.561,.529,.486) : vec3(.647,.616,.573);
  vec3 c = mix(hi, lo, clamp((lp.y/fBox.w - 0.4)/0.6, 0.0, 1.0));      // = css linear-gradient(ash 40%, ash-low)
  float g = texture(uGrain, lp/(sm ? 15.0 : 22.0)).a;                   // = css grain tile, from the box corner
  return mix(c, vec3(.14,.11,.09), g);
}
void main(){
  if (vScr.x < fClip.x || vScr.y < fClip.y || vScr.x > fClip.z || vScr.y > fClip.w) discard;
  float m = texture(uAtlasT, vUv).a;
  if (m < 0.004) discard;
  float fs = fMisc.y; bool dark = mod(fMisc.w, 2.0) > 0.5;
  float a = uTime - tBurn(vLp);
  vec3 col;
  if (a < 0.0) {                                                         // ahead of the front: ink, scorching brown as it nears
    col = mix(fInk.rgb, dark ? vec3(.30,.16,.07) : vec3(.62,.36,.16), 0.45*smoothstep(-0.8, 0.0, a));
  } else {
    vec2 ec = vLp/fs*15.0 + fExtra.x*3.0;
    float sp = vnoise(ec), hh = hash(floor(ec*0.5));
    float fl = 0.55 + 0.45*sin(uTime*(3.0 + hh*7.0) + hh*30.0);         // each ember cell flickers on its own clock
    col = mix(vec3(1.0,.97,.84), vec3(1.0,.62,.18), smoothstep(0.02, 0.2, a));     // hot white-yellow edge -> orange
    col = mix(col, vec3(.78,.20,.04), smoothstep(0.2, 0.65, a));                    // -> red glow
    col = mix(col, dark ? vec3(.06,.03,.02) : vec3(.20,.10,.07), smoothstep(0.55, 1.25, a));   // -> char
    float glow = smoothstep(0.5, 1.0, a)*(1.0 - smoothstep(1.4, 2.8, a));          // char still glows a little: readable
    float emb = smoothstep(0.6, 0.82, sp)*smoothstep(0.5, 0.9, a)*(1.0 - smoothstep(1.6, 3.0, a))*fl;
    col += vec3(.55,.16,.04)*glow*0.55 + vec3(1.0,.5,.12)*emb;
    col = mix(col, ashCol(vLp), smoothstep(2.8, ${ASH_END.toFixed(1)}, a));          // -> pale ash with char grain
  }
  // the DOM's burnt look paints only inside the letter box: so does the final ash
  float inBox = step(0.0, vLp.x)*step(0.0, vLp.y)*step(vLp.x, fBox.z)*step(vLp.y, fBox.w);
  float al = m*fInk.a*mix(1.0, inBox, smoothstep(4.0, ${ASH_END.toFixed(1)}, a));
  o = vec4(col*al, al);
}`;
const F_EMIT = `#version 300 es
precision highp float;
${NOISE}${BURN}
uniform sampler2D uAtlasT; uniform vec2 uTap; uniform float uHeat;
out vec4 o;
void main(){
  if (vScr.x < fClip.x || vScr.y < fClip.y || vScr.x > fClip.z || vScr.y > fClip.w) discard;
  float m = max(max(texture(uAtlasT, vUv + uTap).a, texture(uAtlasT, vUv - uTap).a),
                max(texture(uAtlasT, vUv + vec2(uTap.x, -uTap.y)).a, texture(uAtlasT, vUv + vec2(-uTap.x, uTap.y)).a));
  m = max(m, texture(uAtlasT, vUv).a);
  if (m < 0.02) discard;
  float a = uTime - tBurn(vLp);
  float fl = max(max(flare(fE0, vLp, fMisc.y), flare(fE1, vLp, fMisc.y)), max(flare(fE2, vLp, fMisc.y), flare(fE3, vLp, fMisc.y)));
  float heat = fl*1.1 + smoothstep(-0.06, 0.04, a)*(1.0 - 0.75*smoothstep(0.15, 0.6, a))*(1.0 - smoothstep(0.9, 1.8, a));
  float smoke = smoothstep(0.5, 1.1, a)*(1.0 - smoothstep(1.6, 3.2, a));
  float k = clamp(fMisc.y/34.0, 0.8, 1.5);
  o = vec4(heat*k*uHeat, smoke*0.55, 0.0, 0.0)*m*fInk.a;
}`;
const V_QUAD = `#version 300 es
layout(location=0) in vec2 aPos;
uniform vec2 uTexel; out vec2 vUv, vL, vR, vT, vB;
void main(){ vUv = aPos*0.5 + 0.5; vL = vUv - vec2(uTexel.x, 0); vR = vUv + vec2(uTexel.x, 0); vT = vUv + vec2(0, uTexel.y); vB = vUv - vec2(0, uTexel.y);
  gl_Position = vec4(aPos, 0, 1); }`;
const V_SPRITE = `#version 300 es
layout(location=0) in vec2 aPos;
uniform vec4 uRect; uniform vec2 uView; out vec2 vUv;
void main(){ vec2 c = aPos*0.5 + 0.5; vUv = c; vec2 s = uRect.xy + c*uRect.zw;
  gl_Position = vec4(s.x/uView.x*2.0 - 1.0, 1.0 - s.y/uView.y*2.0, 0, 1); }`;
const FS = (body, extra = '') => `#version 300 es
precision highp float; in vec2 vUv, vL, vR, vT, vB; out vec4 o; ${extra}
void main(){ ${body} }`;
const F_ADVECT = FS(`vec2 c = vUv - uDt*texture(uVel, vUv).xy*uInv; vec4 r = texture(uSrc, c)/(1.0 + uDiss*uDt);
  r.g += uConv*r.r*uDt; o = r;`, 'uniform sampler2D uVel, uSrc; uniform vec2 uInv; uniform float uDt, uConv; uniform vec4 uDiss;');
const F_BUOY = FS(`vec2 v = texture(uVel, vUv).xy; vec4 d = texture(uDye, vUv);
  vec2 p = vUv/uInv;
  float n = vnoise(p/26.0 + vec2(0.0, -uTime*1.7)) - 0.5;
  v.y += (d.r*uBuoy - d.g*24.0)*uDt; v.x += n*d.r*uTurb*uDt;
  float l = length(v); if (l > 520.0) v *= 520.0/l;
  o = vec4(v, 0, 1);`, `uniform sampler2D uVel, uDye; uniform float uDt, uBuoy, uTurb, uTime; uniform vec2 uInv; ${NOISE}`);
const F_CURL = FS(`float L = texture(uVel, vL).y, R = texture(uVel, vR).y, T = texture(uVel, vT).x, B = texture(uVel, vB).x;
  o = vec4(0.5*(R - L - T + B), 0, 0, 1);`, 'uniform sampler2D uVel;');
const F_VORT = FS(`float L = texture(uCurl, vL).x, R = texture(uCurl, vR).x, T = texture(uCurl, vT).x, B = texture(uCurl, vB).x, C = texture(uCurl, vUv).x;
  vec2 f = 0.5*vec2(abs(T) - abs(B), abs(R) - abs(L)); f /= length(f) + 1e-4; f *= uK*C; f.y = -f.y;
  o = vec4(texture(uVel, vUv).xy + f*uDt, 0, 1);`, 'uniform sampler2D uVel, uCurl; uniform float uK, uDt;');
const F_DIV = FS(`float L = texture(uVel, vL).x, R = texture(uVel, vR).x, T = texture(uVel, vT).y, B = texture(uVel, vB).y;
  o = vec4(0.5*(R - L + T - B), 0, 0, 1);`, 'uniform sampler2D uVel;');
const F_PRESS = FS(`float L = texture(uP, vL).x, R = texture(uP, vR).x, T = texture(uP, vT).x, B = texture(uP, vB).x;
  o = vec4((L + R + B + T - texture(uDiv, vUv).x)*0.25, 0, 0, 1);`, 'uniform sampler2D uP, uDiv;');
const F_GRAD = FS(`float L = texture(uP, vL).x, R = texture(uP, vR).x, T = texture(uP, vT).x, B = texture(uP, vB).x;
  o = vec4(texture(uVel, vUv).xy - vec2(R - L, T - B), 0, 1);`, 'uniform sampler2D uP, uVel;');
const F_SCALE = FS('o = texture(uSrc, vUv)*uK;', 'uniform sampler2D uSrc; uniform float uK;');
// the flames and smoke over the page: sim heat, warped by fine rising noise, through a fire ramp; a soft glow around
const F_FIRE = FS(`
  vec2 px = vUv/uInv;
  vec2 q = px/vec2(11.0, 17.0) - vec2(0.0, uTime*2.6);
  vec2 off = (vec2(fbm(q), fbm(q + vec2(5.2, 1.3))) - 0.47)*vec2(9.0, 13.0);
  float T = texture(uDye, (px + off)*uInv).r;
  float det = fbm(px/vec2(6.0, 10.0) - vec2(0.0, uTime*4.0));
  float Tf = T*(0.3 + 1.35*det);
  vec3 c = mix(vec3(.55,.06,.01), vec3(1.0,.36,.04), smoothstep(0.12, 0.5, Tf));
  c = mix(c, vec3(1.0,.70,.26), smoothstep(0.5, 1.0, Tf));
  c = mix(c, vec3(1.0,.93,.74), smoothstep(1.1, 1.9, Tf));
  vec3 fire = c*smoothstep(0.1, 0.6, Tf);
  float g = 0.0;
  for (int i = 0; i < 8; i++){ float an = float(i)*0.785 + 0.3; g += texture(uDye, (px + vec2(cos(an), sin(an))*uGlowR)*uInv).r; }
  fire += vec3(1.0,.42,.10)*smoothstep(0.0, 1.6, g/8.0)*0.32;
  float S = texture(uDye, vUv).g;
  float sa = clamp(S*0.6, 0.0, 0.42)*(0.55 + 0.7*fbm(px/22.0 - vec2(0.0, uTime*0.6)));
  o = vec4(vec3(.34,.32,.30)*sa + min(fire, vec3(1.4)), sa);`, `uniform sampler2D uDye; uniform vec2 uInv; uniform float uTime, uGlowR; ${NOISE}`);
const F_SPLAT = FS('vec2 d = (vUv - 0.5)*2.0; o = vec4(uF*exp(-dot(d, d)*3.0), 0, 0);', 'uniform vec2 uF;');
const F_ARROW_EMIT = FS('float a = texture(uTex, vUv).a; o = vec4(a*uHeat, a*0.06, 0, 0);', 'uniform sampler2D uTex; uniform float uHeat;');
const F_ARROW = FS('vec4 c = texture(uTex, vUv); o = vec4(c.rgb*uGlow, c.a);', 'uniform sampler2D uTex; uniform float uGlow;');
const V_EMBER = `#version 300 es
layout(location=0) in vec4 aP; uniform vec2 uView; uniform float uDpr; out float vA;
void main(){ vA = aP.w; gl_PointSize = aP.z*uDpr; gl_Position = vec4(aP.x/uView.x*2.0 - 1.0, 1.0 - aP.y/uView.y*2.0, 0, 1); }`;
const F_EMBER = `#version 300 es
precision highp float; in float vA; out vec4 o;
void main(){ vec2 d = gl_PointCoord*2.0 - 1.0; float r = dot(d, d); if (r > 1.0) discard;
  float k = exp(-r*3.5)*vA; o = vec4(mix(vec3(1.0,.35,.06), vec3(1.0,.9,.6), exp(-r*8.0))*k, 0.0); }`;

// ---------- the fire ----------
export function initFire() {
  if (!fireOn()) return;
  const root = document.documentElement;
  const cv = document.createElement('canvas'); cv.className = 'fire-cursor'; cv.setAttribute('aria-hidden', 'true');
  document.body.append(cv);
  const gl = cv.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false });
  if (!gl || !gl.getExtension('EXT_color_buffer_float')) { cv.remove(); return; }

  // lining digits: canvas text cannot set font-variant-numeric, so Cormorant's digits come from a copy with lnum on
  let lnum = false;
  fetch('https://fonts.googleapis.com/css2?family=Cormorant:wght@300..700&text=0123456789').then((r) => r.text()).then((css) => {
    const u = css.match(/url\(([^)]+)\)/)?.[1]; if (!u) return;
    const f = new FontFace('FireLnum', `url(${u})`, { weight: '300 700', featureSettings: '"lnum" 1, "tnum" 1' });
    return f.load().then(() => { document.fonts.add(f); lnum = true; });
  }).catch(() => {});

  // ---- GL helpers ----
  function prog(vs, fs) {
    const p = gl.createProgram();
    for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const sh = gl.createShader(t); gl.shaderSource(sh, s); gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error('[fire] shader: ' + gl.getShaderInfoLog(sh));
      gl.attachShader(p, sh);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('[fire] link: ' + gl.getProgramInfoLog(p));
    const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (let i = 0; i < n; i++) { const nm = gl.getActiveUniform(p, i).name; u[nm] = gl.getUniformLocation(p, nm); }
    return { p, u };
  }
  let units = 0;
  function use(P, uni = {}) {
    gl.useProgram(P.p); units = 0;
    for (const [k, v] of Object.entries(uni)) {
      const l = P.u[k]; if (l == null) continue;
      if (v && v.tex) { gl.activeTexture(gl.TEXTURE0 + units); gl.bindTexture(gl.TEXTURE_2D, v.tex); gl.uniform1i(l, units++); }
      else if (typeof v === 'number') gl.uniform1f(l, v);
      else if (v.length === 2) gl.uniform2fv(l, v); else if (v.length === 4) gl.uniform4fv(l, v);
    }
  }
  function tex(w, h, ifmt, fmt, type, filter, wrap = gl.CLAMP_TO_EDGE) {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap);
    gl.texImage2D(gl.TEXTURE_2D, 0, ifmt, w, h, 0, fmt, type, null);
    return t;
  }
  function fbo(w, h, ifmt, fmt, filter) {
    const t = tex(w, h, ifmt, fmt, gl.HALF_FLOAT, filter);
    const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    return { tex: t, fb: f, w, h };
  }
  function double(w, h, ifmt, fmt, filter) {
    const d = { a: fbo(w, h, ifmt, fmt, filter), b: fbo(w, h, ifmt, fmt, filter) };
    d.swap = () => { [d.a, d.b] = [d.b, d.a]; };
    return d;
  }
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);

  const P = {
    letter: prog(V_LETTER, F_LETTER), emit: prog(V_LETTER, F_EMIT),
    advect: prog(V_QUAD, F_ADVECT), buoy: prog(V_QUAD, F_BUOY), curl: prog(V_QUAD, F_CURL), vort: prog(V_QUAD, F_VORT),
    div: prog(V_QUAD, F_DIV), press: prog(V_QUAD, F_PRESS), grad: prog(V_QUAD, F_GRAD), scale: prog(V_QUAD, F_SCALE),
    fire: prog(V_QUAD, F_FIRE), splat: prog(V_SPRITE, F_SPLAT), arrowEmit: prog(V_SPRITE, F_ARROW_EMIT),
    arrow: prog(V_SPRITE, F_ARROW), ember: prog(V_EMBER, F_EMBER),
  };

  const quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const vaoQuad = gl.createVertexArray(); gl.bindVertexArray(vaoQuad);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const STRIDE = 40;                                          // floats per letter instance
  const MAXL = 1024;
  const inst = new Float32Array(MAXL * STRIDE);
  const instBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, instBuf); gl.bufferData(gl.ARRAY_BUFFER, inst.byteLength, gl.DYNAMIC_DRAW);
  const vaoL = gl.createVertexArray(); gl.bindVertexArray(vaoL);
  gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, instBuf);
  for (let i = 1; i <= 10; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, STRIDE * 4, (i - 1) * 16); gl.vertexAttribDivisor(i, 1); }
  const emBufData = new Float32Array(400 * 4);
  const emBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, emBuf); gl.bufferData(gl.ARRAY_BUFFER, emBufData.byteLength, gl.DYNAMIC_DRAW);
  const vaoE = gl.createVertexArray(); gl.bindVertexArray(vaoE);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
  gl.bindVertexArray(null);

  // glyph atlas (white glyphs, alpha = coverage), filled as letters catch fire
  const atlas = { tex: tex(ATLAS, ATLAS, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, gl.LINEAR) };
  let shelfX = 0, shelfY = 0, shelfH = 0;
  const gcv = document.createElement('canvas'), gx = gcv.getContext('2d', { willReadFrequently: true });
  function alloc(w, h) {
    if (shelfX + w > ATLAS) { shelfX = 0; shelfY += shelfH + 1; shelfH = 0; }
    if (shelfY + h > ATLAS) return null;
    const r = [shelfX, shelfY]; shelfX += w + 1; shelfH = Math.max(shelfH, h); return r;
  }
  // the css grain tile (same svg as --grain), so the overlay's ash is the DOM's burnt look pixel for pixel
  const grain = { tex: tex(44, 44, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, gl.LINEAR, gl.REPEAT) };
  {
    const m = getComputedStyle(root).getPropertyValue('--grain').match(/url\("?(.*?)"?\)$/);
    if (m) {
      const im = new Image(); im.src = m[1].replace(/\\"/g, '"');
      im.decode().then(() => {
        const c = document.createElement('canvas'); c.width = c.height = 44; c.getContext('2d').drawImage(im, 0, 0, 44, 44);
        gl.bindTexture(gl.TEXTURE_2D, grain.tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, c);
      }).catch(() => {});
    }
  }

  // ---- sizes ----
  let W = 0, H = 0, dpr = 1, sw = 0, sh = 0, vel, dye, pres, divT, curlT;
  function size() {
    dpr = Math.min(1.5, devicePixelRatio || 1); W = innerWidth; H = innerHeight;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    sw = Math.max(32, Math.round(W * SIM)); sh = Math.max(32, Math.round(H * SIM));
    vel = double(sw, sh, gl.RG16F, gl.RG, gl.LINEAR); dye = double(sw, sh, gl.RGBA16F, gl.RGBA, gl.LINEAR);
    pres = double(sw, sh, gl.R16F, gl.RED, gl.NEAREST);
    divT = fbo(sw, sh, gl.R16F, gl.RED, gl.NEAREST); curlT = fbo(sw, sh, gl.R16F, gl.RED, gl.NEAREST);
  }
  size(); addEventListener('resize', () => { size(); wake(); });

  // the frame step is capped (no jumps after a stall); dev ?fdt= raises the cap so slow headless checks get through time
  const DT_MAX = devOn() && +new URLSearchParams(location.search).get('fdt') || 1 / 30;

  // ---- the arrow sprite: coal body, dark rim (aimable on snow), a hot inner line ----
  const AK = 1.25, AW = 18, AH = 25;                          // sprite box in css px (arrow 12x20 + margin)
  const arrowTex = { tex: tex(4, 4, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, gl.LINEAR) };
  function drawArrowSprite() {
    const c = document.createElement('canvas'), d = dpr * 2; c.width = Math.ceil(AW * AK * d); c.height = Math.ceil(AH * AK * d);
    const x = c.getContext('2d'); x.scale(d * AK, d * AK); x.translate(1.5, 1.5);
    const path = (k = 1, ox = 0, oy = 0) => { x.beginPath(); ARROW.forEach(([a, b], i) => (i ? x.lineTo : x.moveTo).call(x, ox + a * k, oy + b * k)); x.closePath(); };
    const g = x.createLinearGradient(0, 0, 8, 19);
    g.addColorStop(0, '#fffbe6'); g.addColorStop(0.3, '#ffc85a'); g.addColorStop(0.7, '#f06419'); g.addColorStop(1, '#8a2208');
    path(); x.fillStyle = g; x.fill();
    x.lineJoin = 'round'; x.lineWidth = 1.3; x.strokeStyle = 'rgb(30 8 2 / .95)'; x.stroke();
    path(0.86, 0.9, 1.6); x.lineWidth = 0.7; x.strokeStyle = 'rgb(255 236 180 / .6)'; x.stroke();
    gl.bindTexture(gl.TEXTURE_2D, arrowTex.tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, c);
  }
  drawArrowSprite();
  // the pointer itself: a native cursor image (moves with the hardware cursor, never lags a frame), a few frames of
  // a burning arrow - flames licking up from its outline, no trail - swapped on a timer
  { // the pointer: a NATIVE animated cursor (never lags, never doubles): a coal-bodied arrow with fire licking up from
    // its back edges and a few sparks, 10 frames swapped on a timer; drawn at 2x for sharpness
    const S = 2, CW = 30, CH = 34, ox = 5, oy = 10, frames = [];
    const path = (x, k = 1, dx = 0, dy = 0) => { x.beginPath(); ARROW.forEach(([a, b], i) => (i ? x.lineTo : x.moveTo).call(x, ox + dx + a * k, oy + dy + b * k)); x.closePath(); };
    const tongue = (x, bx, by, h, w, lean, a) => {                    // one flame: hot core inside a softer orange body
      for (const [kh, kw, c0, c1] of [[1, 1, 'rgba(255,110,20,', 'rgba(200,30,0,'], [.62, .55, 'rgba(255,215,120,', 'rgba(255,140,40,']]) {
        const H = h * kh, Wd = w * kw, g = x.createLinearGradient(0, by, 0, by - H);
        g.addColorStop(0, c0 + (.95 * a) + ')'); g.addColorStop(.6, c1 + (.55 * a) + ')'); g.addColorStop(1, c1 + '0)');
        x.beginPath(); x.moveTo(bx - Wd, by); x.bezierCurveTo(bx - Wd, by - H * .45, bx + lean * .4 - Wd * .3, by - H * .75, bx + lean, by - H);
        x.bezierCurveTo(bx + lean * .4 + Wd * .3, by - H * .75, bx + Wd, by - H * .45, bx + Wd, by); x.closePath(); x.fillStyle = g; x.fill();
      }
    };
    const seats = [[0, 1, 7], [0, 6, 6], [0, 11, 5], [2, 14, 5], [6, 12, 6], [9, 12.2, 5], [11.5, 12.2, 4], [4, 7, 4]];   // points on the arrow's upper/back outline
    for (let f = 0; f < 10; f++) {
      const c = document.createElement('canvas'); c.width = CW * S; c.height = CH * S; const x = c.getContext('2d'); x.scale(S, S);
      x.save(); x.filter = 'blur(0.6px)';
      seats.forEach(([ex, ey, h], k) => {
        const ph = f / 10 * 6.283 + k * 1.9, hh = h * (0.75 + 0.35 * Math.sin(ph) + 0.15 * Math.sin(ph * 2.3 + k));
        tongue(x, ox + ex, oy + ey + 1, hh, 2.1 + 0.5 * Math.sin(ph + 1), 1.6 * Math.sin(ph * 0.7 + k) - 0.6, 0.9);
      });
      x.restore();
      x.save(); x.shadowColor = 'rgba(255,120,30,.9)'; x.shadowBlur = 4; path(x); x.fillStyle = 'rgba(255,140,50,.6)'; x.fill(); x.restore();   // heat round the body
      const g = x.createLinearGradient(ox, oy, ox + 9, oy + 19); g.addColorStop(0, '#fff1c8'); g.addColorStop(.3, '#ffb347'); g.addColorStop(.7, '#d9480f'); g.addColorStop(1, '#5a1404');
      path(x); x.fillStyle = g; x.fill();                                                        // the coal: white-hot tip cooling to deep red
      x.save(); path(x); x.clip(); x.globalAlpha = .35 + .25 * Math.sin(f * .63); x.strokeStyle = '#ffe08a'; x.lineWidth = .6;   // cracks of light in the coal
      x.beginPath(); x.moveTo(ox + 1.5, oy + 5); x.lineTo(ox + 3.5, oy + 9); x.lineTo(ox + 2.5, oy + 13); x.moveTo(ox + 4, oy + 11); x.lineTo(ox + 7, oy + 12); x.stroke(); x.restore();
      x.lineJoin = 'round'; x.lineWidth = 1.2; x.strokeStyle = 'rgba(25,8,2,.95)'; path(x); x.stroke();
      for (let k = 0; k < 3; k++) {                                                              // sparks drifting up
        const t = ((f / 10) + k / 3) % 1, sx = ox + 2 + k * 3 + 2 * Math.sin(t * 6 + k), sy = oy + 4 - t * 14;
        x.fillStyle = `rgba(255,${200 - k * 30},90,${(1 - t) * .9})`; x.beginPath(); x.arc(sx, sy, .7 + (1 - t) * .5, 0, 6.29); x.fill();
      }
      const u = c.toDataURL('image/png'); frames.push(`image-set(url(${u}) 2x) ${ox} ${oy}, url(${u}) ${ox * S} ${oy * S}, auto`);
    }
    let fi = 0; const root_ = document.documentElement; root_.style.setProperty('--fire-cur', frames[0]);
    setInterval(() => { if (root_.classList.contains('fire-hand')) root_.style.setProperty('--fire-cur', frames[fi = (fi + 1) % frames.length]); }, 85);
  }

  // ---- letters ----
  let clock = 0;                                              // fire time, s (advances with the frames, capped: no jumps)
  const lit = new Map();                                      // span -> letter state (burning, drawn by the overlay)
  const pending = [];                                         // creeping fire on its way to a neighbour
  const embers = [];
  const meas = new WeakMap();
  function measure(el) {
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) return null;
    let M = meas.get(el);
    if (!M) {
      const cs = getComputedStyle(el), fs = parseFloat(cs.fontSize);
      const tt = cs.textTransform, c = el.textContent;
      const glyph = tt === 'uppercase' ? c.toUpperCase() : tt === 'lowercase' ? c.toLowerCase() : c;
      const fam = lnum && /\d/.test(glyph) && /lining/.test(cs.fontVariantNumeric) && /Cormorant/.test(cs.fontFamily) ? `FireLnum, ${cs.fontFamily}` : cs.fontFamily;
      const font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${fam}`;
      gx.font = font; const m = gx.measureText(glyph);
      const asc = m.fontBoundingBoxAscent, desc = m.fontBoundingBoxDescent;
      const L = lum(cs.color);
      M = { fs, font, glyph, asc, desc, m, L,
        ink: L < 0 ? rgb(getComputedStyle(root).getPropertyValue('--gold').trim().replace(/^#(..)(..)(..)$/, (_, a, b, c2) => `${parseInt(a, 16)} ${parseInt(b, 16)} ${parseInt(c2, 16)}`)) : rgb(cs.color),
        dark: L >= 0 && L < 0.35, sm: fs < 22 };
      meas.set(el, M);
    }
    const base = r.height * M.asc / (M.asc + M.desc || 1);
    const ink = [-M.m.actualBoundingBoxLeft, base - M.m.actualBoundingBoxAscent, M.m.actualBoundingBoxRight, base + M.m.actualBoundingBoxDescent];
    if (!(ink[2] > ink[0])) ink.splice(0, 4, 0, 0, r.width, r.height);
    return { M, r, base, ink };
  }
  const aniso = (dx, dy) => Math.hypot(dx, dy < 0 ? dy * 0.78 : dy * 1.25);
  const tAt = (L, x, y) => L.e.reduce((t, e) => Math.min(t, e[2] + Math.max(0, aniso(x - e[0], y - e[1]) - 0.07 * L.M.fs) / L.speed), Infinity);

  function makeLetter(el) {
    const q = measure(el); if (!q) return null;
    const { M, r, base, ink } = q;
    const pad = Math.ceil(M.fs * PAD_EM), cw = r.width + pad * 2, ch = r.height + pad * 2;
    const tw = Math.ceil(cw * dpr) + 1, th = Math.ceil(ch * dpr) + 1;
    const at = alloc(tw, th); if (!at) return null;
    gcv.width = tw; gcv.height = th;
    gx.setTransform(dpr, 0, 0, dpr, 0, 0); gx.clearRect(0, 0, cw, ch);
    gx.font = M.font; gx.fillStyle = '#fff'; gx.textBaseline = 'alphabetic';
    gx.fillText(M.glyph, pad, pad + base);
    gl.bindTexture(gl.TEXTURE_2D, atlas.tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, at[0], at[1], gl.RGBA, gl.UNSIGNED_BYTE, gcv);
    // a coarse ink map (1 css px): the fire starts on the nearest stroke, not in the air between strokes
    const id = gx.getImageData(0, 0, tw, th).data, bw = Math.ceil(cw), bh = Math.ceil(ch), bm = new Uint8Array(bw * bh);
    for (let y = 0; y < bh; y++) for (let x = 0; x < bw; x++) {
      const sx = Math.min(tw - 1, Math.round((x + 0.5) * dpr)), sy = Math.min(th - 1, Math.round((y + 0.5) * dpr));
      bm[y * bw + x] = id[(sy * tw + sx) * 4 + 3] > 90 ? 1 : 0;
    }
    const L = { el, M, pad, bm, bw, bh, tile: [at[0], at[1], cw * dpr, ch * dpr], ink, e: [], hop: 0, tEnd: 0, done: 0,
      speed: M.fs * SPEED_EM * (M.fs > 40 ? 0.22 : 1), seed: Math.random() * 40, box: [r.left, r.top, r.width, r.height], alpha: 1,
      station: el.closest('.station'), fader: el.closest(FADERS), clipEl: el.closest('.station:not(.summit)') };
    el.classList.add('burning');                               // the DOM glyph goes transparent; the overlay draws it this frame
    el.classList.toggle('dark', M.dark); el.classList.toggle('sm', M.sm);
    lit.set(el, L);
    return L;
  }
  function snap(L, lx, ly) {                                 // nearest ink pixel to a local point
    let best = Infinity, bx = lx, by = ly;
    for (let y = 0; y < L.bh; y++) for (let x = 0; x < L.bw; x++) {
      if (!L.bm[y * L.bw + x]) continue;
      const d = (x + 0.5 - L.pad - lx) ** 2 + (y + 0.5 - L.pad - ly) ** 2;
      if (d < best) { best = d; bx = x + 0.5 - L.pad; by = y + 0.5 - L.pad; }
    }
    return [bx, by];
  }
  // set a letter alight at a point (css px, local to its box) at time t; `hop` = how many more letters it may creep
  function light(el, lx, ly, t, hop) {
    if (el.classList.contains('burnt') || !el.isConnected) return;
    let L = lit.get(el);
    if (!L) { L = makeLetter(el); if (!L) return; }
    if (L.done) return;
    const [x0, y0, x1, y1] = L.ink;
    [lx, ly] = snap(L, lx, ly);
    const was = tAt(L, lx, ly);
    if (was <= t + 0.25) { if (hop <= L.hop) return; }      // already burning there: only a bigger creep budget matters
    else {
      if (L.e.length < 4) L.e.push([lx, ly, t]);
      else { let j = 0; L.e.forEach((e, i) => { if (e[2] > L.e[j][2]) j = i; }); if (L.e[j][2] > t) L.e[j] = [lx, ly, t]; }
    }
    L.hop = Math.max(L.hop, hop);
    // when is every pixel ash? the latest point of the ink box (a 6x6 grid) + the ragged-edge lag + the ash ramp
    let tl = 0;
    for (let i = 0; i <= 5; i++) for (let j = 0; j <= 5; j++) tl = Math.max(tl, tAt(L, x0 + (x1 - x0) * i / 5, y0 + (y1 - y0) * j / 5));
    L.tEnd = tl + JIT_EM / SPEED_EM + ASH_END + 0.15;
    if (L.hop > 0) for (const d of [-1, 1]) creep(L, d);
    wake();
  }
  // the fire reaches the neighbour only when its front gets to the facing ink edge, then crosses the gap
  function creep(L, d) {
    const n = d > 0 ? L.el.nextElementSibling : L.el.previousElementSibling;
    if (!n || !n.classList.contains('ch') || n.classList.contains('burnt') || lit.get(n)?.done) return;
    const qa = measure(L.el), qb = measure(n); if (!qa || !qb) return;
    const a = qa.r, b = qb.r;
    if (Math.abs(a.top - b.top) > a.height * 0.5) return;                       // another line
    const ax = d > 0 ? a.left + qa.ink[2] : a.left + qa.ink[0];                 // ink edges, screen
    const bx = d > 0 ? b.left + qb.ink[0] : b.left + qb.ink[2];
    const gap = Math.max(0, (bx - ax) * d);
    if (gap > L.M.fs * GAP_EM) return;                                          // a word gap: the fire stops
    const yTop = Math.max(a.top + qa.ink[1], b.top + qb.ink[1]), yBot = Math.min(a.top + qa.ink[3], b.top + qb.ink[3]);
    const y = yBot > yTop ? (yTop + yBot) / 2 : (a.top + b.top + a.height) / 2;
    const q = snap(L, ax - a.left, y - a.top), tEdge = tAt(L, q[0], q[1]);
    if (!isFinite(tEdge)) return;
    pending.push({ el: n, at: tEdge + (JIT_EM * 0.8 * L.M.fs + gap + 1) / L.speed + 0.3, lx: bx - b.left, ly: y - b.top, hop: L.hop - 1 });
  }

  // ---- pointer ----
  let mx = -99, my = -99, px = -99, py = -99, pvx = 0, pvy = 0, present = false, hot = 0, hotWant = 0;
  const path = [];
  let raf = 0, last = 0, lastHeat = -99;
  function scorch(x0, y0, x1, y1) {                          // letters along the stroke catch fire, every few px
    const d = Math.hypot(x1 - x0, y1 - y0), n = Math.min(24, Math.max(1, Math.ceil(d / 7)));   // (every 4 px, two probes: up to 160 hit tests a move)
    for (let i = 1; i <= n; i++) {
      const x = x0 + ((x1 - x0) * i) / n, y = y0 + ((y1 - y0) * i) / n;
      for (const [ox, oy] of [[0, 0]]) {                       // the arrow's tip
        const el = document.elementFromPoint(x + ox, y + oy);
        if (el && el.classList.contains('ch') && !lit.has(el)) {   // the hand lights a letter once, at one point: the fire spreads from there (the stroke kept adding points - the letter flashed through in a second)
          const r = el.getBoundingClientRect(), roll = Math.random();   // the creep budget is rolled once per letter
          light(el, x + ox - r.left, y + oy - r.top, clock, lit.has(el) ? 0 : roll < 0.4 ? 1 : roll < 0.8 ? 2 : 3);
        }
      }
    }
  }

  // ---- one frame ----
  const opCache = new Map(), rectCache = new Map();
  function opacityOf(el) {
    if (!opCache.has(el)) { const cs = getComputedStyle(el); opCache.set(el, cs.visibility === 'hidden' ? 0 : +cs.opacity); }
    return opCache.get(el);
  }
  function rectOf(el) { if (!rectCache.has(el)) rectCache.set(el, el.getBoundingClientRect()); return rectCache.get(el); }
  function pass(target, P0, uni) {
    use(P0, uni);
    gl.bindFramebuffer(gl.FRAMEBUFFER, target ? target.fb : null);
    gl.viewport(0, 0, target ? target.w : cv.width, target ? target.h : cv.height);
    gl.bindVertexArray(vaoQuad); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  function tick(now) {
    raf = 0;
    const real = last ? (now - last) / 1000 : 1 / 60; last = now;
    const dt = Math.min(DT_MAX, Math.max(1 / 240, real)); clock += dt;
    opCache.clear(); rectCache.clear();
    hot += (hotWant - hot) * Math.min(1, dt * 10);

    // pointer path since the last frame: ignition first, so a lit letter is already drawn in this frame
    if (path.length) {
      for (const [x, y] of path) { scorch(px, py, x, y); pvx = pvx * 0.6 + (x - px) / dt * 0.4; pvy = pvy * 0.6 + (y - py) / dt * 0.4; px = x; py = y; }
      path.length = 0;
    } else { pvx *= 0.85; pvy *= 0.85; }
    for (let i = pending.length - 1; i >= 0; i--) {
      const c = pending[i]; if (c.at > clock) continue;
      pending.splice(i, 1); if (c.el.isConnected) light(c.el, c.lx, c.ly, c.at, c.hop);
    }

    // letters: follow their boxes (scroll, transforms), hand over to the DOM when all ash
    let n = 0, heatOn = false;
    for (const L of lit.values()) {
      if (!L.el.isConnected) { lit.delete(L.el); continue; }
      if (!L.done && clock >= L.tEnd) { L.el.classList.replace('burning', 'burnt'); L.done = clock; }
      if (L.done && clock > L.done + 0.2) { lit.delete(L.el); continue; }
      const r = L.el.getBoundingClientRect();
      L.box = [r.left, r.top, r.width, r.height];
      let al = 1;
      if (L.station && !L.station.classList.contains('here')) al = 0;
      else if (L.fader) al = opacityOf(L.fader);
      L.alpha = al;
      if (!L.done && clock < L.tEnd - ASH_END + 2.6) heatOn = true;
      if (n >= MAXL) continue;
      const o = n++ * STRIDE;
      inst.set(L.box, o); inst.set(L.tile, o + 4);
      inst[o + 8] = L.pad; inst[o + 9] = L.M.fs; inst[o + 10] = L.speed; inst[o + 11] = (L.M.dark ? 1 : 0) + (L.M.sm ? 2 : 0);
      for (let k = 0; k < 4; k++) { const e = L.e[k]; inst[o + 12 + k * 4] = e ? e[0] : 0; inst[o + 13 + k * 4] = e ? e[1] : 0; inst[o + 14 + k * 4] = e ? e[2] : 1e6; inst[o + 15 + k * 4] = 0; }
      inst[o + 28] = L.M.ink[0]; inst[o + 29] = L.M.ink[1]; inst[o + 30] = L.M.ink[2]; inst[o + 31] = al;
      if (L.clipEl) { const c = rectOf(L.clipEl); inst[o + 32] = c.left; inst[o + 33] = c.top; inst[o + 34] = c.right; inst[o + 35] = c.bottom; }
      else { inst[o + 32] = -1e5; inst[o + 33] = -1e5; inst[o + 34] = 1e5; inst[o + 35] = 1e5; }
      inst[o + 36] = L.seed; inst[o + 37] = 0; inst[o + 38] = 0; inst[o + 39] = 0;
      // embers fly off the front
      if (al > 0.5 && !L.done && embers.length < 380 && Math.random() < dt * (0.6 + L.M.fs / 18)) {
        const e = L.e[(Math.random() * L.e.length) | 0], rad = (clock - e[2]) * L.speed, an = Math.random() * 6.283;
        const ex = e[0] + Math.cos(an) * rad, ey = e[1] + Math.sin(an) * rad;
        if (rad > 0 && ex > L.ink[0] && ex < L.ink[2] && ey > L.ink[1] && ey < L.ink[3]) {
          const k = Math.max(0.6, L.M.fs / 30);
          embers.push({ x: r.left + ex, y: r.top + ey, vx: (Math.random() - 0.5) * 18 * k, vy: -(20 + Math.random() * 40) * k,
            life: 0, max: 0.8 + Math.random() * 1.6, s: (1.4 + Math.random() * 1.6) * Math.min(1.6, k), seed: Math.random() * 6.28 });
        }
      }
    }
    if (heatOn) lastHeat = clock;                               // (with the hand present too, the fluid ran every frame: lag just moving the mouse)
    const simOn = clock - lastHeat < 5;

    // ---- fluid: emit, buoyancy, vorticity, projection, advection ----
    gl.disable(gl.BLEND);
    if (simOn) {
      const texel = [1 / sw, 1 / sh], inv = [1 / W, 1 / H];
      gl.enable(gl.BLEND); gl.blendEquation(gl.MAX); gl.blendFunc(gl.ONE, gl.ONE);
      if (n) {
        gl.bindBuffer(gl.ARRAY_BUFFER, instBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, inst, 0, n * STRIDE);
        use(P.emit, { uView: [W, H], uAtlas: [ATLAS, ATLAS], uTime: clock, uAtlasT: atlas, uHeat: 1.0, uTap: [0.35 * dpr / SIM / ATLAS, 0.35 * dpr / SIM / ATLAS] });
        gl.bindFramebuffer(gl.FRAMEBUFFER, dye.a.fb); gl.viewport(0, 0, sw, sh);
        gl.bindVertexArray(vaoL); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
      }
      if (false) {
        const k = AK * (1 + hot * 0.15);
        use(P.arrowEmit, { uView: [W, H], uRect: [mx - 1.5 * k, my - 1.5 * k, AW * k, AH * k], uTex: arrowTex, uHeat: 0.5 + hot * 0.25 });
        gl.bindFramebuffer(gl.FRAMEBUFFER, dye.a.fb); gl.viewport(0, 0, sw, sh);
        gl.bindVertexArray(vaoQuad); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        const sp = Math.hypot(pvx, pvy);
        if (sp > 30) {                                         // the hand stirs the air: flames trail behind it
          gl.blendEquation(gl.FUNC_ADD);
          const R = 34, f = Math.min(1, 900 / sp) * 0.35;
          use(P.splat, { uView: [W, H], uRect: [mx - R, my - R + 6, R * 2, R * 2], uF: [pvx * f, -pvy * f] });
          gl.bindFramebuffer(gl.FRAMEBUFFER, vel.a.fb); gl.viewport(0, 0, sw, sh);
          gl.bindVertexArray(vaoQuad); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        }
      }
      gl.disable(gl.BLEND); gl.blendEquation(gl.FUNC_ADD);
      pass(vel.b, P.buoy, { uVel: vel.a, uDye: dye.a, uDt: dt, uBuoy: 340, uTurb: 260, uTime: clock, uInv: inv, uTexel: texel }); vel.swap();
      pass(curlT, P.curl, { uVel: vel.a, uTexel: texel });
      pass(vel.b, P.vort, { uVel: vel.a, uCurl: curlT, uK: 22, uDt: dt, uTexel: texel }); vel.swap();
      pass(divT, P.div, { uVel: vel.a, uTexel: texel });
      pass(pres.b, P.scale, { uSrc: pres.a, uK: 0.8, uTexel: texel }); pres.swap();
      for (let i = 0; i < 8; i++) { pass(pres.b, P.press, { uP: pres.a, uDiv: divT, uTexel: texel }); pres.swap(); }
      pass(vel.b, P.grad, { uP: pres.a, uVel: vel.a, uTexel: texel }); vel.swap();
      pass(vel.b, P.advect, { uVel: vel.a, uSrc: vel.a, uInv: inv, uDt: dt, uDiss: [0.6, 0.6, 0, 0], uConv: 0, uTexel: texel }); vel.swap();
      pass(dye.b, P.advect, { uVel: vel.a, uSrc: dye.a, uInv: inv, uDt: dt, uDiss: [3.2, 0.9, 0, 0], uConv: 0.9, uTexel: texel }); dye.swap();
    }

    // ---- draw: letters, then flames and smoke over them, embers, the arrow on top ----
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, cv.width, cv.height);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    if (n) {
      gl.bindBuffer(gl.ARRAY_BUFFER, instBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, inst, 0, n * STRIDE);
      use(P.letter, { uView: [W, H], uAtlas: [ATLAS, ATLAS], uTime: clock, uAtlasT: atlas, uGrain: grain });
      gl.bindVertexArray(vaoL); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
    }
    if (simOn) pass(null, P.fire, { uDye: dye.a, uInv: [1 / W, 1 / H], uTime: clock, uGlowR: 9 });
    let ne = 0;
    for (let i = embers.length - 1; i >= 0; i--) {
      const p = embers[i]; p.life += dt;
      const a = p.life / p.max; if (a >= 1) { embers.splice(i, 1); continue; }
      p.vx += Math.sin(clock * 3 + p.seed) * 30 * dt; p.vx *= 0.98; p.vy *= 0.995;
      p.x += p.vx * dt; p.y += p.vy * dt;
      emBufData.set([p.x, p.y, p.s * (1 - a * 0.5), (1 - a) * (0.55 + 0.45 * Math.sin(clock * 14 + p.seed * 5))], ne++ * 4);
    }
    if (ne) {
      gl.blendFunc(gl.ONE, gl.ONE);
      gl.bindBuffer(gl.ARRAY_BUFFER, emBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, emBufData, 0, ne * 4);
      use(P.ember, { uView: [W, H], uDpr: dpr });
      gl.bindVertexArray(vaoE); gl.drawArrays(gl.POINTS, 0, ne);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    }
    if (false) {
      const k = AK * (1 + hot * 0.15), fl = 0.88 + 0.12 * Math.sin(clock * 9) * Math.sin(clock * 5.3 + 1);
      use(P.arrow, { uView: [W, H], uRect: [mx - 1.5 * k, my - 1.5 * k, AW * k, AH * k], uTex: arrowTex, uGlow: fl });
      gl.bindVertexArray(vaoQuad); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
    gl.disable(gl.BLEND); gl.bindVertexArray(null);

    if (lit.size || pending.length || embers.length || simOn) raf = requestAnimationFrame(tick);
    else {                                                    // all quiet: clear the sim, sleep
      last = 0;
      for (const f of [vel.a, vel.b, dye.a, dye.b, pres.a, pres.b]) { gl.bindFramebuffer(gl.FRAMEBUFFER, f.fb); gl.clear(gl.COLOR_BUFFER_BIT); }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.clear(gl.COLOR_BUFFER_BIT);
      if (!lit.size) { shelfX = shelfY = shelfH = 0; }         // nothing burning: the atlas starts over
    }
  }
  function wake() { if (!raf) raf = requestAnimationFrame(tick); }

  addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse') { present = false; root.classList.remove('fire-hand'); return; }
    if (!present) { present = true; root.classList.add('fire-hand'); px = e.clientX; py = e.clientY; }
    mx = e.clientX; my = e.clientY;
    if (e.target.closest?.(ROOTS)) { path.push([mx, my]); wake(); } else { px = mx; py = my; return; }   // over the frame alone: nothing to burn, no work
    hotWant = e.target.closest?.('a, button, [role="button"], [data-go], [data-copy]') ? 1 : 0;
    wake();
  }, { passive: true });
  const away = () => { present = false; root.classList.remove('fire-hand'); };
  document.documentElement.addEventListener('pointerleave', away);
  document.addEventListener('pointerout', (e) => { if (!e.relatedTarget) away(); });
  addEventListener('blur', away);
  document.addEventListener('pointerdown', (e) => {          // a click throws a few embers
    if (e.pointerType !== 'mouse') return;
    for (let i = 0; i < 6; i++) embers.push({ x: e.clientX, y: e.clientY, vx: (Math.random() - 0.5) * 60, vy: -(30 + Math.random() * 60),
      life: 0, max: 0.6 + Math.random() * 0.8, s: 2 + Math.random() * 1.5, seed: Math.random() * 6.28 });
    wake();
  });

  // dev: light the text at a point (headless checks): ?burn=x,y[;x,y...] once ready, or window.__fire.burn(x, y)
  if (devOn()) {
    const burnAt = (x, y, hop = 2) => {
      const el = document.elementFromPoint(x, y);
      if (!el?.classList.contains('ch')) return false;
      const r = el.getBoundingClientRect(); light(el, x - r.left, y - r.top, clock, hop); return true;
    };
    window.__fire = { burn: burnAt, clock: () => clock, stats: () => ({ lit: lit.size, pending: pending.length, embers: embers.length, raf: !!raf }),
      letters: () => [...lit.values()].map((L) => [L.el.textContent, L.e.map((e) => e.map((v) => +v.toFixed(1))), +L.tEnd.toFixed(1), L.ink.map((v) => +v.toFixed(0)), L.box.map((v) => +v.toFixed(0))]) };
    const q = new URLSearchParams(location.search).get('burn');
    if (q) setTimeout(() => q.split(';').forEach((s) => { const [x, y] = s.split(',').map(Number); burnAt(x, y); }), 1200);
  }
}
