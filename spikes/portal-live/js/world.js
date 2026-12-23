// The sky (the owner's own photographed sky and its grade), the light taken from it, the snow, the far ranges, birds.
import { T, G, SUN, LIGHT, PORTAL, NOISE, dress, tex, pic, ground, noise, fbm, ss, man } from './common.js';

export function sky(scene) {
  const t = pic('tex/sky.webp'); t.minFilter = T.LinearFilter; t.generateMipmaps = false; t.anisotropy = 8;
  const m = new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, uniforms: { ...G, tS: { value: t } },
    vertexShader: 'varying vec3 d; void main(){ d = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 d; uniform sampler2D tS; uniform float uT, uRot; uniform vec3 uSun; ${NOISE}
      vec2 uvOf(vec3 n){ return vec2((atan(n.x, -n.z) - uRot + 1.08210) / 1.88496, (asin(n.y) + .13963) / .90757); }
      void main(){ vec3 n = normalize(d); vec2 uv = uvOf(n); float el = n.y;
        // the clouds drift, very slowly there and back: one sharp sample, never a blend of two
        vec2 fl = vec2(.013, .0012) * smoothstep(.06, .35, el) + vec2(.003, 0.); 
        vec3 c = texture2D(tS, uv - fl * sin(uT * .017)).rgb;
        // the rays breathe: a fan turning slowly round the sun
        vec3 R = normalize(cross(uSun, vec3(0,1,0))), U = cross(R, uSun); vec2 q = vec2(dot(n, R), dot(n, U)); float r = length(q), an = atan(q.y, q.x);
        float f = vn(vec2(an * 9. + uT * .035, uT * .05)) * .6 + vn(vec2(an * 23. - uT * .05, 4.)) * .4; float fall = exp(-r * 3.4) * smoothstep(.0, .09, r);
        c *= 1. + (f - .47) * .3 * fall * smoothstep(-.12, .06, q.y); c += vec3(1., .55, .25) * exp(-r * 14.) * .04;
        c = clamp(c, 0., .985); c = pow(c, vec3(2.2));                       // display -> linear, then back through the tone curve so the final frame shows it as it is
        vec3 A = 2.51 - c * 2.43, B = .03 - c * .59, C = -c * .14; gl_FragColor = vec4((-B + sqrt(max(B*B - 4.*A*C, 0.))) / (2.*A), 1.); }` });
  const o = new T.Mesh(new T.SphereGeometry(10, 48, 32), m); o.frustumCulled = false; o.renderOrder = 2; scene.add(o); return t;
}

export async function light(scene, ren, im, size = 0) {
  if (!im) { im = new Image(); im.src = 'tex/env.png'; await im.decode(); } const c = document.createElement('canvas'); c.width = 512; c.height = 256; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0);
  const p = x.getImageData(0, 0, 512, 256).data, W = 256, H = 128, o = new Float32Array(W * H * 4);
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    const ph = ((i + .5) / W - .5) * 2 * Math.PI, el = ((j + .5) / H - .5) * Math.PI, yaw = Math.atan2(Math.cos(ph), -Math.sin(ph));
    const u = Math.min(511, (yaw / (2 * Math.PI) + .5) * 512 | 0), v = Math.min(255, (.5 - Math.max(el, .03) / Math.PI) * 256 | 0), k = (v * 512 + u) * 4, q = (j * W + i) * 4;
    const dn = ss(.02, -.12, el); [.40, .47, .58].forEach((g, a) => { const s = Math.min((p[k + a] / 255) ** 2 * 8, 3.2) * [.9, 1, 1.08][a]; o[q + a] = s * (1 - dn) + g * dn; }); o[q + 3] = 1;
  }
  const d = new T.DataTexture(Uint16Array.from(o, T.DataUtils.toHalfFloat), W, H, T.RGBAFormat, T.HalfFloatType); d.mapping = T.EquirectangularReflectionMapping; d.minFilter = d.magFilter = T.LinearFilter; d.needsUpdate = true;
  const g = new T.PMREMGenerator(ren); scene.environment = g.fromEquirectangular(d).texture; scene.environmentIntensity = .215;
  const s = new T.DirectionalLight(new T.Color(1, .62, .30), 8.5), q = new T.Vector3(0, 0, -15); s.position.copy(LIGHT).multiplyScalar(80).add(q); s.target.position.copy(q); s.castShadow = true;
  Object.assign(s.shadow.camera, { left: -46, right: 30, top: 30, bottom: -22, near: 5, far: 170 }); s.shadow.mapSize.set(size || 4096, size || 4096); s.shadow.bias = -.0004; s.shadow.normalBias = .05; s.shadow.radius = 3; scene.add(s, s.target);
  if (size) s.shadow.map = new T.WebGLRenderTarget(size, size, { minFilter: T.NearestFilter, magFilter: T.NearestFilter, depthTexture: new T.DepthTexture(size, size, T.UnsignedShortType) }); return s;          // depth in two bytes: only for the sorting, what is read is the colour
}

export function land(scene) {
  const N = 380, w = (s) => Math.sign(s) * (Math.abs(s) * 16 + Math.pow(Math.abs(s), 4.2) * 420), pos = new Float32Array(N * N * 3), idx = [];
  for (let j = 0, k = 0; j < N; j++) for (let i = 0; i < N; i++, k += 3) { const x = w(i / (N - 1) * 2 - 1), z = w(j / (N - 1) * 2 - 1) - 11; pos[k] = x; pos[k + 1] = ground(x, z); pos[k + 2] = z; }
  for (let j = 0; j < N - 1; j++) for (let i = 0; i < N - 1; i++) { const a = j * N + i; idx.push(a, a + N, a + 1, a + 1, a + N, a + N + 1); }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  const m = dress(new T.MeshStandardMaterial({ color: 0xffffff, roughness: .8 }), { key: 'snow', vPars: 'attribute float mound;', v: 'transformed.y += mound * uMound;', u: { tN: { value: tex('snow_n') }, tD: { value: tex('snow_d', true) }, tE: { value: tex('dark_d', true) }, tEn: { value: tex('dark_n') } },
    fPars: `uniform sampler2D tN, tD, tE, tEn; float drift(vec2 p){ vec2 q = vec2(p.x * .55 + p.y * .25, p.y * 1.9 - p.x * .5); float a = fb(q * 1.1 + fb(p * .4) * 2.); return a * .11 + vn(p * vec2(3., 7.)) * .012; }`,
    color: `float near_ = smoothstep(46., 9., distance(vWP, cameraPosition)); float cav = fb(vWP.xz * .5);
      diffuseColor.rgb = mix(vec3(.62,.70,.77), vec3(.80,.83,.86), cav) * mix(vec3(1.), texture2D(tD, vWP.xz * .4).rgb * 1.35, .5 * near_);
      float wood = smoothstep(95., 170., length(vWP.xz)) * smoothstep(.36, .6, fb(vWP.xz * .035)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.07,.10,.11), wood * .8);
      vec2 pg_ = vWP.xz - uWave.xy; float dirt_ = fb(vWP.xz * .42 + 11.) * .62 + fb(vWP.xz * 2.1) * .30 + .10 * exp(-dot(pg_, pg_) * .012) + .05 * exp(-pow((vWP.x - vWP.z * -.177) * .5, 2.)); dirt_ = smoothstep(.565, .625, dirt_ + (vn(vWP.xz * 11.) - .5) * .09) * smoothstep(40., 22., length(vWP.xz)) * near_;
      vec3 ea_ = texture2D(tE, vWP.xz * .55).rgb; ea_ = ea_ * vec3(1.25, 1.02, .82) * (.55 + .9 * vn(vWP.xz * 5.)); diffuseColor.rgb = mix(diffuseColor.rgb, ea_, dirt_);
      float wet_ = smoothstep(.34, .10, vWP.y - uPool + (fb(vWP.xz * 1.7) - .45) * .5); diffuseColor.rgb = mix(diffuseColor.rgb, ea_ * mix(.55, .9, vn(vWP.xz * 1.3)), wet_); dirt_ = max(dirt_, wet_);`,
    normal: `{ vec2 e = vec2(.035, 0.); float a = drift(vWP.xz); vec2 g_ = vec2(drift(vWP.xz + e.xy) - a, drift(vWP.xz + e.yx) - a) / e.x * near_;
      vec2 t_ = (texture2D(tN, vWP.xz * .38).xy * 2. - 1.) * .55 + (texture2D(tN, vWP.zx * 1.7).xy * 2. - 1.) * .35; t_ *= near_; t_ = mix(t_, (texture2D(tEn, vWP.xz * .55).xy * 2. - 1.) * 1.5 + (vec2(vn(vWP.xz * 26.), vn(vWP.zx * 26. + 5.)) - .5) * .9, dirt_); g_ *= 1. - dirt_ * .5;
      vec3 wn = inverseTransformDirection(normal, viewMatrix); wn = normalize(wn + vec3(-g_.x + t_.x, 0., -g_.y - t_.y)); normal = normalize((viewMatrix * vec4(wn, 0.)).xyz); }`,
    rough: 'roughnessFactor = mix(mix(roughnessFactor, .55, dirt_), .28, wet_);', glow: `{ vec3 v_ = normalize(vWP - cameraPosition); vec3 wn = inverseTransformDirection(normal, viewMatrix);
      totalEmissiveRadiance += vec3(.04,.09,.13) * (.35 + .65 * max(-dot(wn, v_), 0.)) * near_ * .5 * (1. - dirt_);                      // light that has been inside the snow comes out blue
      vec2 c_ = vWP.xz * 62.; vec2 id = floor(c_); float r_ = h1(id); vec3 f_ = normalize(vec3(h1(id + 3.) - .5, .55, h1(id + 7.) - .5));
      float s_ = pow(max(dot(reflect(v_, f_), uSun), 0.), 90.) * step(.93, r_) * smoothstep(.45, .1, length(fract(c_) - .5)); totalEmissiveRadiance += vec3(1.,.72,.45) * s_ * 5. * (1. - dirt_) * smoothstep(17., 4., distance(vWP, cameraPosition));
      vec2 e_ = vWP.xz - uWave.xy; float R_ = length(e_), an = atan(e_.y, e_.x); float w_ = exp(-pow((R_ - uWave.z) * 1.5, 2.)) * uWave.w;
      float vein = smoothstep(.055, .0, abs(vn(vec2(an * 5., R_ * .55)) - .5 + (vn(vWP.xz * 3.) - .5) * .12)) * smoothstep(9., 2.2, R_) * smoothstep(1., 2.4, R_);
      totalEmissiveRadiance += RUNE * (w_ * .8 + vein * (uPow * (.45 + .25 * sin(R_ * 2.2 - uT * 2.6)) + w_ * 2.5)); }` });
  const o = new T.Mesh(g, m); o.receiveShadow = true; scene.add(o); const drifts = (list) => { const a = new Float32Array(N * N); for (let i = 0; i < N * N; i++) { const x = pos[i * 3], z = pos[i * 3 + 2]; if (Math.hypot(x - PORTAL.x, z - PORTAL.z) > 11) continue; let m = 0; for (const [cx, cz, r, h] of list) { const d = Math.hypot(x - cx, z - cz) / r; if (d < 2.4) m = Math.max(m, h * Math.exp(-d * d * 1.1) * (1 + .5 * noise(x * 2.4, z * 2.4, 2))); } a[i] = m; } g.setAttribute('mound', new T.BufferAttribute(a, 1)); }; drifts([]);
  ranges(scene); return drifts;
}
export function ranges(scene, sculpted) { const out = [];
  // the ranges: eroded, lit and hazed beforehand from this very eye (tex/range_*.webp), two layers with room between them
  for (const [nm, R, o] of (sculpted ? [['far', 1900, -7]] : [['far', 1900, -7], ['near', 1000, -6]])) {
    const t = tex('range_' + nm); t.wrapS = t.wrapT = T.ClampToEdgeWrapping; const g = new T.SphereGeometry(R, 96, 12, 0, 6.28319, Math.PI / 2 - .36, .43);
    const m = new T.ShaderMaterial({ side: T.BackSide, transparent: true, uniforms: { ...G, tR: { value: t } }, vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `varying vec3 d; uniform sampler2D tR; uniform float uT, uRot; uniform vec3 uSun; ${NOISE} void main(){ vec3 n = normalize(d); vec2 a = vec2(atan(n.x, -n.z) - uRot, asin(n.y)) * 57.29578; vec2 uv = vec2((a.x + 53.5) / 86., (a.y / 1.38 + 2.) / 16.); if(uv.x < 0. || uv.x > 1.) discard;
        vec4 c = texture2D(tR, uv); if(c.a < .01) discard; c.rgb = c.rgb * c.rgb * 3.; float s = max(dot(n, uSun), 0.); vec3 air = mix(vec3(.12,.20,.255), vec3(.50,.36,.27), pow(s, 5.) * .9) + vec3(.8,.36,.12) * pow(s, 28.) * .35;
        // cloud lying in the valleys, drifting along the walls
        float m = fb(vec3(a.x * ${nm === 'near' ? '.22' : '.3'} - uT * .006, a.y * .75 + fb(vec2(a.x * .3, uT * .01)) * 1.2, uT * .012)); m = smoothstep(.40, .68, m) * smoothstep(${nm === 'near' ? '6.2, 2.2' : '4.2, 1.2'}, a.y); c.rgb = mix(c.rgb, air * 1.12, ${sculpted ? 'max(m * .72, smoothstep(.17, .09, uv.y))' : 'm * .72'});
        gl_FragColor = vec4(c.rgb, c.a * smoothstep(0., .03, uv.x) * smoothstep(.0, .035, uv.y)); }` });
    const e = new T.Mesh(g, m); e.position.y = 1.62; e.frustumCulled = false; e.renderOrder = o; scene.add(e); out.push(e);
  }
  return out;
}

export function birds(scene) {
  const n = 9, g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([0,0,-.25, 0,0,.25, -.55,0,.05, 0,0,.25, 0,0,-.25, .55,0,.05, -.55,0,.05, -.5,0,.2, -1.25,0,.25, .55,0,.05, 1.25,0,.25, .5,0,.2], 3));
  const s = new Float32Array(n * 3); for (let i = 0; i < n; i++) s.set([Math.random() * 6.28, (Math.random() - .5) * 26, (Math.random() - .5) * 9], i * 3); g.setAttribute('s', new T.InstancedBufferAttribute(s, 3)); g.instanceCount = n;
  const m = new T.ShaderMaterial({ side: T.DoubleSide, uniforms: G, vertexShader: `attribute vec3 s; uniform float uT; void main(){ vec3 p = position; float f = sin(uT * (5. + s.x * .3) + s.x) * smoothstep(-.4, .5, sin(uT * .5 + s.x)); p.y += abs(p.x) * f * .6;
      float a = uT * .045 + s.y * .012; vec3 c = vec3(-58. + cos(a) * 24. + s.y, 25. + s.z + sin(uT * .3 + s.x), -120. + sin(a) * 18.); float cs = cos(a), sn = sin(a); p.xz = mat2(cs, sn, -sn, cs) * p.xz; gl_Position = projectionMatrix * viewMatrix * vec4(c + p * 1.25, 1.); }`,
    fragmentShader: 'void main(){ gl_FragColor = vec4(.05, .055, .07, 1.); }' });
  const o = new T.Mesh(g, m); o.frustumCulled = false; scene.add(o);
}
