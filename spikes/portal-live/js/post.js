// The frame's finish: the scene in HDR with 4x MSAA -> contact shadows (AO from depth) -> glow -> sun shafts -> tone, grade, grain.
import { T, SUN } from './common.js';
const VS = 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }';
export function post(ren, cam, samples) {
  const S = new T.Scene(), q = new T.Mesh(new T.PlaneGeometry(2, 2)), oc = new T.OrthographicCamera(); q.frustumCulled = false; S.add(q);
  const rt = (d, o = {}) => ({ d, t: new T.WebGLRenderTarget(4, 4, { type: T.HalfFloatType, depthBuffer: false, minFilter: T.LinearFilter, magFilter: T.LinearFilter, ...o }) });
  const main = rt(1, { depthBuffer: true, samples }); main.t.depthTexture = new T.DepthTexture(4, 4, T.UnsignedIntType);
  const ao = rt(2, { type: T.UnsignedByteType }), ao2 = rt(2, { type: T.UnsignedByteType }), ray = rt(4), ray2 = rt(4), dn = [2, 4, 8, 16, 32, 64].map((d) => rt(d)), up = [2, 4, 8, 16, 32].map((d) => rt(d)), all = [main, ao, ao2, ray, ray2, ...dn, ...up];
  const list = []; const mat = (f, u) => { const m = new T.ShaderMaterial({ vertexShader: VS, fragmentShader: `varying vec2 v; ${f}`, uniforms: Object.fromEntries(Object.entries(u).map(([k, x]) => [k, { value: x }])), depthTest: false, depthWrite: false }); m.blending = T.NoBlending; list.push(m); return m; };
  const DEPTH = `uniform sampler2D tZ; uniform mat4 iP, P; float zv(vec2 u){ float z = texture2D(tZ, u).r * 2. - 1.; return -(iP * vec4(0., 0., z, 1.)).z / (iP * vec4(0., 0., z, 1.)).w; }
    vec3 pos(vec2 u){ vec4 p = iP * vec4(u * 2. - 1., texture2D(tZ, u).r * 2. - 1., 1.); return p.xyz / p.w; }`;
  const mAO = mat(`${DEPTH} float bay(vec2 f){ ivec2 p = ivec2(mod(f, 4.)); int x = p.x ^ p.y, y = p.y; return (float(((x & 1) << 3) | ((y & 1) << 2) | (x & 2) | ((y & 2) >> 1)) + .5) / 16.; }   /* a 4x4 pattern the 4x4 blur below removes exactly: no grain */ uniform vec2 px; void main(){ float d0 = texture2D(tZ, v).r; vec3 p = pos(v); if(d0 > .99999 || -p.z > 70.){ gl_FragColor = vec4(1.); return; }
      vec3 a = pos(v + vec2(px.x, 0.)) - p, b = p - pos(v - vec2(px.x, 0.)), c = pos(v + vec2(0., px.y)) - p, e = p - pos(v - vec2(0., px.y)); vec3 n = normalize(cross(abs(a.z) < abs(b.z) ? a : b, abs(c.z) < abs(e.z) ? c : e));
      float o = 0., w = 0., j = bay(gl_FragCoord.xy);
      for(int i = 0; i < 18; i++){ float t = (float(i) + j) / 18.; float an = float(i) * 2.39996 + j * 6.283; float R = i % 2 == 0 ? .28 : 1.1; vec2 u = v + vec2(cos(an), sin(an) * px.y / px.x) * t * R * .75 / -p.z * vec2(P[0][0], P[0][0]) * .5;
        vec3 s = pos(u) - p; float l = length(s) + 1e-4; float k = max(dot(s, n) / l - .12, 0.) * smoothstep(R * 1.6, R * .3, l); o += k; w += 1.; } gl_FragColor = vec4(clamp(1. - o / w * 2.6, 0., 1.)); }`, { tZ: main.t.depthTexture, iP: cam.projectionMatrixInverse, P: cam.projectionMatrix, px: new T.Vector2() });
  const mBl = mat(`${DEPTH} uniform sampler2D tA; uniform vec2 px; void main(){ float z = zv(v), s = 0., w = 0.; for(int y = -2; y < 2; y++) for(int x = -2; x < 2; x++){ vec2 u = v + (vec2(x, y) + .5) * px; float k = exp(-abs(zv(u) - z) * 4. / max(z * .1, 1.)) + 1e-4; s += texture2D(tA, u).r * k; w += k; } gl_FragColor = vec4(s / w); }`, { tA: ao.t.texture, tZ: main.t.depthTexture, iP: cam.projectionMatrixInverse, P: cam.projectionMatrix, px: new T.Vector2() });
  const mDn = mat(`uniform sampler2D tA; uniform vec2 px; uniform float first; vec3 s(vec2 o){ vec3 c = texture2D(tA, v + o * px).rgb; if(first > .5){ c = min(c, vec3(24.)); float l = max(c.r, max(c.g, c.b)); c *= smoothstep(.75, 2.2, l); c /= 1. + l * .03; } return c; }
      void main(){ gl_FragColor = vec4((s(vec2(-1,-1)) + s(vec2(1,-1)) + s(vec2(-1,1)) + s(vec2(1,1))) * .125 + (s(vec2(-2,0)) + s(vec2(2,0)) + s(vec2(0,2)) + s(vec2(0,-2))) * .0625 + s(vec2(0)) * .25, 1.); }`, { tA: null, px: new T.Vector2(), first: 0 });
  const mUp = mat(`uniform sampler2D tA, tB; uniform vec2 px; uniform float k; vec3 s(vec2 o){ return texture2D(tA, v + o * px).rgb; }
      void main(){ vec3 c = (s(vec2(-1,-1)) + s(vec2(1,-1)) + s(vec2(-1,1)) + s(vec2(1,1))) + 2. * (s(vec2(1,0)) + s(vec2(-1,0)) + s(vec2(0,1)) + s(vec2(0,-1))) + 4. * s(vec2(0)); gl_FragColor = vec4(texture2D(tB, v).rgb + c / 16. * k, 1.); }`, { tA: null, tB: null, px: new T.Vector2(), k: .85 });
  const mRy = mat(`uniform sampler2D tA, tZ; uniform vec2 s; uniform float asp, st, first; void main(){ vec2 d = (s - v) * st; vec3 c = vec3(0.); float w = 0., k = 1.; vec2 u = v; if(first > .5) u += d * fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))) / 24.;
      for(int i = 0; i < 24; i++){ vec3 a = texture2D(tA, u).rgb; if(first > .5){ vec2 e = (u - s) * vec2(asp, 1.); a = step(.99999, texture2D(tZ, u).r) * min(a, vec3(6.)) * exp(-dot(e, e) * 9.); } c += a * k; w += k; k *= .965; u += d / 24.; } gl_FragColor = vec4(c / w, 1.); }`, { tA: null, tZ: main.t.depthTexture, s: new T.Vector2(), asp: 1, st: .9, first: 1 });
  const mOut = mat(`uniform sampler2D tA, tO, tB, tR, tZ; uniform float aoOn, sharp, t, flash, asp, sunIn; uniform vec2 px; 
      vec3 tm(vec3 c){ return clamp((c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14), 0., 1.); }
      vec3 S(vec2 o){ return tm(max(texture2D(tA, v + o * px).rgb, 0.)); }
      void main(){ vec3 c = texture2D(tA, v).rgb; vec3 m_ = tm(max(c, 0.)), n_ = S(vec2(0,1)), s_ = S(vec2(0,-1)), e_ = S(vec2(1,0)), w_ = S(vec2(-1,0)); vec3 lo = min(m_, min(min(n_, s_), min(e_, w_))), hi = max(m_, max(max(n_, s_), max(e_, w_)));
        vec3 k_ = sqrt(clamp(min(lo, 1. - hi) / max(hi, 1e-3), 0., 1.)) * -sharp; vec3 q_ = clamp((m_ + (n_ + s_ + e_ + w_) * k_) / (1. + 4. * k_), 0., 1.); c *= clamp((q_ + .004) / (m_ + .004), .5, 1.7);   // contrast-adaptive sharpening
        float dz_ = 260. / (2600. - texture2D(tZ, v).r * 2599.9); bool land = texture2D(tZ, v).r < .99999; float o = texture2D(tO, v).r; if(land && aoOn > .5) c *= mix(vec3(.20,.24,.34), vec3(1.), o);
        c += texture2D(tB, v).rgb * .06; c += texture2D(tR, v).rgb * vec3(1., .62, .34) * .13 * sunIn * (land ? smoothstep(6., 60., dz_) * 1.3 : .12); c += vec3(.3,.6,1.) * flash;
        c = clamp((c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14), 0., 1.); c = pow(c, vec3(1. / 2.2));
        if(land){ float l = dot(c, vec3(.3,.59,.11)); c = mix(vec3(l), c, .96); c = mix(c, c * c * (3. - 2. * c), .38); c += vec3(-.016, .002, .012) * (1. - l) * smoothstep(0., .25, l); c *= vec3(.985, .985, .965); }
        vec2 e = (v - .5) * vec2(1.05, 1.); c *= 1. - dot(e, e) * .58; float g = fract(sin(dot(gl_FragCoord.xy + 0., vec2(12.9898, 78.233))) * 43758.5453); c += (g - .5) / 255.; gl_FragColor = vec4(c, 1.); }`,
    { tA: main.t.texture, tO: ao2.t.texture, tB: up[0].t.texture, tR: ray2.t.texture, tZ: main.t.depthTexture, t: 0, flash: 0, asp: 1, sunIn: 1, aoOn: 1, sharp: .13, px: new T.Vector2() });
  const mMul = mat('uniform sampler2D tO; void main(){ gl_FragColor = vec4(mix(vec3(.20,.24,.34), vec3(1.), texture2D(tO, v).r), 1.); }', { tO: null }); mMul.blending = T.CustomBlending; mMul.blendSrc = T.ZeroFactor; mMul.blendDst = T.SrcColorFactor; mMul.transparent = true;
  const go = (m, t, set) => { for (const k in set) m.uniforms[k].value = set[k]; q.material = m; ren.setRenderTarget(t ? t.t : null); ren.render(S, oc); };
  let W = 0, H = 0; const sv = new T.Vector3();
  return { list, out: mOut.uniforms, ao: true, main, src: main.t,
    // the frame so far, to be read while more is drawn over it; without MSAA that needs a copy of its own
    snap(fresh) { if (main.t.samples > 0) return main.t; if (!this.sn) { this.sn = new T.WebGLRenderTarget(W, H, { type: T.HalfFloatType, depthBuffer: true }); this.sn.depthTexture = new T.DepthTexture(W, H, T.UnsignedIntType); this.sm = mat('uniform sampler2D tA, tZ; void main(){ gl_FragColor = texture2D(tA, v); gl_FragDepth = texture2D(tZ, v).r; }', { tA: null, tZ: null }); this.sm.depthTest = true; this.sm.depthFunc = T.AlwaysDepth; this.sm.depthWrite = true; } if (fresh) { if (this.sn.width !== W || this.sn.height !== H) this.sn.setSize(W, H); go(this.sm, { t: this.sn }, { tA: main.t.texture, tZ: main.t.depthTexture }); } return this.sn; },
    // the still world kept as one finished picture with its depth: hold() puts it away, lay() brings it back under a new frame
    hold() { if (!this.kt) { this.kt = new T.WebGLRenderTarget(W, H, { type: T.HalfFloatType, depthBuffer: true, minFilter: T.NearestFilter, magFilter: T.NearestFilter }); this.kt.depthTexture = new T.DepthTexture(W, H, T.UnsignedIntType); this.km = mat('uniform sampler2D tA, tZ; void main(){ gl_FragColor = texture2D(tA, v); gl_FragDepth = texture2D(tZ, v).r; }', { tA: null, tZ: null }); this.km.depthTest = true; this.km.depthFunc = T.AlwaysDepth; this.km.depthWrite = true; }
      if (this.kt.width !== W || this.kt.height !== H) this.kt.setSize(W, H); go(this.km, { t: this.kt }, { tA: main.t.texture, tZ: main.t.depthTexture }); },
    lay() { go(this.km, main, { tA: this.kt.texture, tZ: this.kt.depthTexture }); mOut.uniforms.aoOn.value = 0; this.done = true; return this.kt; },
    samples(n) { if (main.t.samples === n) return; main.t.samples = n; main.t.dispose(); }, size(w, h) { W = w; H = h; this.wh = 0; for (const r of all) r.t.setSize(Math.max(1, w / r.d | 0), Math.max(1, h / r.d | 0)); mAO.uniforms.px.value.set(2 / w, 2 / h); mBl.uniforms.px.value.set(2 / w, 2 / h); mOut.uniforms.px.value.set(1 / w, 1 / h); },
    render(scene, t) { ren.setRenderTarget(main.t); ren.clear(); ren.render(scene, cam); this.finish(t); },
    // contact shadows laid on the solid world alone, before water and mist come over it
    occlude() { if (!this.ao) return; go(mAO, ao); go(mBl, ao2); if (!mMul.uniforms.tO.value) mMul.uniforms.tO.value = ao2.t.texture; go(mMul, main); mOut.uniforms.aoOn.value = 0; this.done = true; },
    finish(t) {
      if (this.ao && !this.done) { go(mAO, ao); go(mBl, ao2); } else if (!this.wh) { this.wh = 1; const c = new T.Color(); ren.getClearColor(c); const a = ren.getClearAlpha(); ren.setRenderTarget(ao2.t); ren.setClearColor(0xffffff, 1); ren.clear(); ren.setClearColor(c, a); }
      let src = main; dn.forEach((d, i) => { mDn.uniforms.px.value.set(src.d / W, src.d / H); go(mDn, d, { tA: src.t.texture, first: i ? 0 : 1 }); src = d; });
      for (let i = up.length - 1; i >= 0; i--) { mUp.uniforms.px.value.set(src.d / W, src.d / H); go(mUp, up[i], { tA: src.t.texture, tB: dn[i].t.texture }); src = up[i]; }
      sv.copy(cam.position).addScaledVector(SUN, 500).project(cam); const e = Math.max(Math.abs(sv.x), Math.abs(sv.y)); const on = sv.z < 1 ? Math.max(0, Math.min(1, (1.7 - e) / .6)) : 0;
      mRy.uniforms.s.value.set(sv.x * .5 + .5, sv.y * .5 + .5); go(mRy, ray, { tA: main.t.texture, first: 1, st: .85, asp: W / H }); go(mRy, ray2, { tA: ray.t.texture, first: 0, st: .12 });
      go(mOut, null, { t, asp: W / H, sunIn: on * (this.sunK ?? 1) });
    } };
}
