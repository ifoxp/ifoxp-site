// A living layer over the pre-rendered film: one WebGL2 full-screen pass that draws the current frame (the playing
// clip or the station still) and adds what a render can't: depth parallax under the cursor, a torch that relights
// the snow, falling snow that the cursor's wind pushes, a push-in toward a place, and grain/blur/aberration that
// grow with the camera's speed. The <video>/<img> stay in the DOM as sources; the canvas is what you see.
// Depth: depth/<station>.png (white = near) when present, else a horizon-based guess.
(() => {
  const root = document.documentElement, KT = window.KT;
  const cv = document.createElement('canvas');
  cv.className = 'fx'; cv.setAttribute('aria-hidden', 'true');
  document.querySelector('.film').append(cv);
  const gl = cv.getContext('webgl2', { premultipliedAlpha: false, antialias: false });
  if (!gl) return;   // no WebGL: the plain film shows through
  root.classList.add('fx-on');
  const O = Object.assign({ torch: .7, snow: .8, parallax: 1, grade: 0 }, window.FX_OPTS || {});

  const VS = `#version 300 es
  in vec2 p; out vec2 v; void main(){ v = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }`;
  const FS = `#version 300 es
  precision highp float;
  in vec2 v; out vec4 o;
  uniform sampler2D uImg, uDepth;
  uniform vec2 uRes, uImgRes, uMouse, uWind, uTorch;
  uniform vec3 uFocus;
  uniform float uTime, uSpeed, uPar, uHasDepth, uTorchK, uSnow, uGrade;
  float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
  // cover-crop like object-fit: cover; object-position: 50% 30%
  vec2 coverUV(vec2 uv){
    float ra = uRes.x / uRes.y, ri = uImgRes.x / uImgRes.y;
    vec2 s = ra > ri ? vec2(1., ri / ra) : vec2(ra / ri, 1.);
    vec2 off = ra > ri ? vec2(0., (1. - s.y) * .7) : vec2((1. - s.x) * .5, 0.);
    return off + uv * s;
  }
  float depthAt(vec2 iuv){
    if (uHasDepth > .5) return texture(uDepth, iuv).r;
    // a guess for a landscape: sky and far ridges far, the ground nearer toward the bottom
    float y = 1. - iuv.y;
    return smoothstep(.36, 1., y) * .9 + .05;
  }
  vec3 snowLayer(vec2 uv, float scale, float speed, float size, vec2 wind, vec2 m){
    vec2 q = uv * scale; q.y += uTime * speed; q.x += sin(uTime * .3 + uv.y * 3.) * .3 + wind.x * 4.;
    vec2 id = floor(q), f = fract(q) - .5;
    float h = hash(id);
    vec2 c = vec2(hash(id + 3.1) - .5, hash(id + 7.7) - .5) * .7;
    float d = length(f - c);
    float flake = smoothstep(size, size * .2, d) * step(.55, h);
    return vec3(flake * (.5 + .5 * h));
  }
  void main(){
    vec2 uv = v;
    // the push-in toward a place
    uv = mix(uv, uFocus.xy, uFocus.z * .07);
    // overscan so parallax never shows an edge
    uv = (uv - .5) / 1.045 + .5;
    vec2 iuv = coverUV(uv);
    float d = depthAt(iuv);
    iuv += uMouse * uPar * (d - .35) * vec2(.012, .008);
    // speed: radial smear + chromatic split
    vec2 dir = (iuv - coverUV(vec2(.5, .45)));
    float sp = uSpeed;
    vec3 col = vec3(0.);
    for (int i = 0; i < 6; i++) {
      float k = float(i) / 5.;
      vec2 u = iuv - dir * k * .035 * sp;
      col += vec3(texture(uImg, u + dir * .004 * sp).r, texture(uImg, u).g, texture(uImg, u - dir * .004 * sp).b);
    }
    col /= 6.;
    // the torch: warm light near the cursor, stronger on near snow, soft on far things
    vec2 px = v * uRes;
    float r = length(px - uTorch) / max(uRes.x, uRes.y);
    float t = exp(-r * r * 26.) * uTorchK;
    vec3 warm = vec3(1.0, .62, .32);
    col = col + col * warm * t * (.55 + .7 * d) + warm * t * .07;
    // while pushing in toward a place, the rest of the frame steps back
    float fd = length((v - uFocus.xy) * vec2(uRes.x / uRes.y, 1.));
    col *= 1. - uFocus.z * .38 * smoothstep(.1, .55, fd);
    // grade: 0 = as rendered, 1 = colder
    col = mix(col, col * vec3(.92, .98, 1.08), uGrade);
    // snow in three depths; flakes near the cursor are blown aside
    vec2 suv = v * vec2(uRes.x / uRes.y, 1.);
    vec2 m = uTorch / uRes.y;
    vec2 away = suv - m; float md = length(away);
    suv += normalize(away + 1e-4) * exp(-md * md * 40.) * .05;
    vec3 sn = snowLayer(suv, 7., .06, .045, uWind * .3, m) * .5
            + snowLayer(suv + 3.7, 12., .1, .05, uWind * .6, m) * .7
            + snowLayer(suv + 9.2, 20., .16, .06, uWind, m) * .55;
    col += sn * uSnow * .85;
    // vignette + grain
    float vg = 1. - dot(v - .5, v - .5) * .9;
    col *= vg;
    col += (hash(v * uRes + fract(uTime) * 91.) - .5) * (.035 + .05 * sp);
    o = vec4(col, 1.);
  }`;
  const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(x)); return x; };
  const prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog); gl.useProgram(prog);
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  const U = {}; for (const n of ['uImg', 'uDepth', 'uRes', 'uImgRes', 'uMouse', 'uWind', 'uTorch', 'uFocus', 'uTime', 'uSpeed', 'uPar', 'uHasDepth', 'uTorchK', 'uSnow', 'uGrade']) U[n] = gl.getUniformLocation(prog, n);
  const tex = (unit) => { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([20, 24, 30, 255])); return t; };
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);   // texture row 0 = the bottom of the picture, like v
  const tImg = tex(0), tDepth = tex(1);
  gl.uniform1i(U.uImg, 0); gl.uniform1i(U.uDepth, 1);

  let W = 0, H = 0;
  const size = () => { const dpr = Math.min(1.5, devicePixelRatio || 1); W = cv.width = Math.round(innerWidth * dpr); H = cv.height = Math.round(innerHeight * dpr); gl.viewport(0, 0, W, H); };
  size(); addEventListener('resize', size);

  // which source is on screen: a playing clip, or the station still
  const still = document.querySelector('.film .still');
  let lastSrc = null, imgW = 16, imgH = 9, hasDepth = 0, depthFor = '';
  const depths = {};
  function upload(src) {
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tImg);
    try { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src); } catch { return; }
    imgW = src.videoWidth || src.naturalWidth || 16; imgH = src.videoHeight || src.naturalHeight || 9;
  }
  function loadDepth(id) {
    if (depthFor === id) return; depthFor = id; hasDepth = 0;
    if (id.startsWith('__')) return;
    const use = (img) => { gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tDepth); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img); hasDepth = 1; };
    if (depths[id]) { if (depths[id].complete && depths[id].naturalWidth) use(depths[id]); return; }
    const img = new Image(); img.src = `depth/${id}.png`; depths[id] = img;
    img.onload = () => { if (depthFor === id) use(img); };
  }

  // state the page can steer
  const FX = (window.FX = { focus: [0, 0, 0], focusTo: [.5, .5, 0], torchK: O.torch, snow: O.snow });
  FX.focusPlace = (xy) => { FX.focusTo = xy ? [xy[0], 1 - xy[1], 1] : [FX.focusTo[0], FX.focusTo[1], 0]; };
  const t0 = performance.now(); let last = t0, spd = 0, mx = 0, my = 0, wx = 0, wy = 0, px0 = 0, py0 = 0, par = 1;
  const damp = (a, b, r, dt) => a + (b - a) * (1 - Math.exp(-r * dt));
  function frame(now) {
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    const tr = KT.torch, flying = root.classList.contains('flying') || root.classList.contains('intro-on');
    // source
    const vid = document.querySelector('.film video.on');
    const stillOn = still && (still.classList.contains('pin') || root.classList.contains('at-summit')) && still.complete && still.naturalWidth;
    const src = stillOn ? still : vid;
    if (src && (src !== lastSrc || src.tagName === 'VIDEO')) { if (src.tagName !== 'VIDEO' || src.readyState >= 2) upload(src); lastSrc = src; }
    const st = root.dataset.station || 'summit';
    if (!flying) loadDepth(stillOn ? st : '__none'); else hasDepth = 0;
    // smoothed inputs
    spd = damp(spd, flying ? 1 : 0, flying ? 3 : 2, dt);
    par = damp(par, flying ? 0 : O.parallax, 2.5, dt);
    const nx = tr.x / innerWidth * 2 - 1, ny = tr.y / innerHeight * 2 - 1;
    mx = damp(mx, nx, 3, dt); my = damp(my, ny, 3, dt);
    const vx = (tr.x - px0) / Math.max(dt, 1e-3) / innerWidth, vy = (tr.y - py0) / Math.max(dt, 1e-3) / innerHeight; px0 = tr.x; py0 = tr.y;
    wx = damp(wx, Math.max(-2, Math.min(2, vx)), 2, dt); wy = damp(wy, vy, 2, dt);
    for (let i = 0; i < 3; i++) FX.focus[i] = damp(FX.focus[i], FX.focusTo[i], i === 2 ? 1.6 : 4, dt);
    const dpr = W / innerWidth;
    gl.uniform2f(U.uRes, W, H); gl.uniform2f(U.uImgRes, imgW, imgH);
    gl.uniform2f(U.uMouse, mx, -my); gl.uniform2f(U.uWind, wx * .4, wy * .4);
    gl.uniform2f(U.uTorch, tr.x * dpr, (innerHeight - tr.y) * dpr);
    gl.uniform3f(U.uFocus, FX.focus[0], FX.focus[1], FX.focus[2]);
    gl.uniform1f(U.uTime, (now - t0) / 1000); gl.uniform1f(U.uSpeed, spd); gl.uniform1f(U.uPar, par);
    gl.uniform1f(U.uHasDepth, hasDepth); gl.uniform1f(U.uTorchK, FX.torchK * (tr.idle ? .6 : 1) * (root.classList.contains('clean') ? .5 : 1));
    gl.uniform1f(U.uSnow, FX.snow); gl.uniform1f(U.uGrade, O.grade);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    requestAnimationFrame(frame);
  }
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) { O.parallax = 0; FX.snow *= .4; }
  requestAnimationFrame(frame);
})();
