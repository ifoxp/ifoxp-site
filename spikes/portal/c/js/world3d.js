// One close-zoom world (round 14): a single GL layer over the whole map area. Its ground is the engraved sheet in
// streamed tiles (painted in the render worker, uploaded one or two per frame, least recently needed evicted over a
// budget), and the settlements round the view live in the same scene (town3d.js in shared mode). Pitch, bearing and
// the rise follow the zoom as in town3d.js; at pitch 0 the scene lies flat like the sheet.
import * as THREE from 'three';
import { createTown3DSteps, tiltAt } from './town3d.js';

const FOV = 30, PITCH = 50 * Math.PI / 180, BEAR = -14 * Math.PI / 180, PAPER = 0x141c28;
const LEVELS = [512, 256, 128, 64];   // world units per tile; level 0 is the coarse floor under everything
const key = (l, i, j) => l + ':' + i + ':' + j;

export function createWorld(host, opt) {
  const canvas = document.createElement('canvas'); canvas.className = 'town3d'; host.append(canvas);
  const labels = document.createElement('canvas'); labels.className = 'town3d-labels'; host.append(labels);
  const lctx = labels.getContext('2d');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance' });
  renderer.setClearColor(PAPER, 1); renderer.debug.checkShaderErrors = false;
  const scene = new THREE.Scene(); scene.fog = new THREE.Fog(PAPER, 1000, 2000);
  const camera = new THREE.PerspectiveCamera(FOV, 1, 1, 9000);
  const origin = [1600, 1000];
  { const t = new THREE.DataTexture(new Uint8Array([20, 28, 40, 255]), 1, 1); t.needsUpdate = true; t.colorSpace = THREE.SRGBColorSpace;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: t, depthWrite: true })); m.position.set(0, -5000, 0); scene.add(m); }   // world → scene offset (keeps float precision near the towns)
  const shared = { renderer, scene, camera, canvas, labels, lctx, origin };
  const towns = new Map(), tiles = new Map(), pending = new Set(), ready = [];
  const warmRT = new THREE.WebGLRenderTarget(64, 64);   // a hidden draw target for warming
  let inFlight = 0, visible = false, W = 1, H = 1, dpr = 0;
  const stats = { loaded: 0, evicted: 0, bytes: 0, t0: 0 };
  const N = opt.tileN, maxLevel = opt.maxLevel ?? 3, BYTES = N * N * 4 * 1.34;

  // which tiles the view needs: the coarse floor over a wide rect, the fine level (by pixel density) near the target;
  // under tilt the far (upper) side of the screen reaches further, so the rect grows that way
  function want(view, s, t, area) {
    const need = s * Math.min(2, devicePixelRatio || 1) * 0.8; let fine = 1;
    while (fine < maxLevel && N / LEVELS[fine] < need) fine++;
    const hw = area.w / 2 / s, hh = area.h / 2 / s, out = [];
    const rect = (l, k) => { const T = LEVELS[l], m = T * 0.35, x0 = view.cx - hw * (1 + 0.7 * t) * k - m, x1 = view.cx + hw * (1 + 0.7 * t) * k + m, y0 = view.cy - hh * (1 + 1.45 * t) * k - m, y1 = view.cy + hh * (1 + 0.3 * t) * k + m;
      for (let j = Math.floor(y0 / T); j <= Math.floor(y1 / T); j++) for (let i = Math.floor(x0 / T); i <= Math.floor(x1 / T); i++) {
        const cx = (i + 0.5) * T, cy = (j + 0.5) * T; out.push({ l, i, j, d: Math.hypot((cx - view.cx) / hw, (cy - view.cy) / hh) + (l < fine ? -100 : 0) }); } };
    rect(fine >= 2 ? 1 : 0, 1.6); rect(fine, 1);   // the floor: one level coarser than the view needs (a 512-unit floor only when far)
    return out.sort((a, b) => a.d - b.d);
  }
  function stream(view, s, t, area) {
    const need = want(view, s, t, area), now = performance.now(); let have = 0, coarse = 0, coarseN = 0; const fl = need.length ? Math.min(...need.map((n) => n.l)) : 0;
    for (const n of need) { const tl = tiles.get(key(n.l, n.i, n.j)); if (tl) { tl.last = now; have++; if (n.l === fl) coarse++; } if (n.l === fl) coarseN++; }
    for (const n of need) {
      if (inFlight >= 3) break;
      const k = key(n.l, n.i, n.j); if (tiles.has(k) || pending.has(k)) continue;
      pending.add(k); inFlight++; if (!stats.t0) stats.t0 = now;
      const T = LEVELS[n.l], cx = (n.i + 0.5) * T, cy = (n.j + 0.5) * T, tp = performance.now();
      opt.paintTile(cx, cy, T, N).then((img) => { inFlight--; ready.push({ k, l: n.l, cx, cy, T, img }); opt.onTile?.(performance.now() - tp); })
        .catch(() => { pending.delete(k); inFlight--; });
    }
    // two uploads per frame at most (a 512² texture upload is about a millisecond)
    for (let q = 0; q < 2 && ready.length; q++) {
      const r = ready.shift(); pending.delete(r.k);
      const bmp = typeof ImageBitmap !== 'undefined' && r.img instanceof ImageBitmap;
      const tex = bmp ? new THREE.Texture(r.img) : new THREE.CanvasTexture(r.img); if (bmp) tex.flipY = false;   // the worker flipped it already
      tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); tex.needsUpdate = true;
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(r.T, r.T).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: tex, depthWrite: r.l === 0 }));
      mesh.position.set(r.cx - origin[0], -0.06 + 0.01 * r.l, r.cy - origin[1]); mesh.renderOrder = -20 + r.l;
      renderer.initTexture(tex);   // uploaded now (one or two per frame), not all at once on the first visible frame
      scene.add(mesh); tiles.set(r.k, { mesh, tex, l: r.l, last: now, bmp: bmp ? r.img : null }); stats.loaded++; stats.bytes += BYTES;
    }
    // over budget: the least recently needed tiles that are not needed now go
    if (tiles.size > opt.budget) {
      const keep = new Set(need.map((n) => key(n.l, n.i, n.j)));
      const old = [...tiles].filter(([k]) => !keep.has(k)).sort((a, b) => a[1].last - b[1].last);
      for (const [k, tl] of old.slice(0, tiles.size - opt.budget)) { scene.remove(tl.mesh); tl.mesh.geometry.dispose(); tl.mesh.material.dispose(); tl.tex.dispose(); tl.bmp?.close?.(); tiles.delete(k); stats.evicted++; stats.bytes -= BYTES; }
    }
    pump(opt.slice || 6);

    api.busy = inFlight > 0 || ready.length > 0 || !!building;
    return { needed: need.length, have, coarse: coarseN > 0 && coarse >= coarseN };
  }
  // a settlement is built in slices of a few ms per frame (town3d.js yields between its stages); one at a time
  let building = null, warming = null, warmDraw = null; const warm = [];
  const cp = new THREE.Vector3(), cq = new THREE.Quaternion();
  const aim = (tw) => { cp.copy(camera.position); cq.copy(camera.quaternion); const x = tw.C[0] - origin[0], z = tw.C[1] - origin[1]; camera.position.set(x, 380, z + 320); camera.lookAt(x, 0, z); camera.updateMatrixWorld(); };
  const unaim = () => { camera.position.copy(cp); camera.quaternion.copy(cq); camera.updateMatrixWorld(); };
  function background() {
    // a finished settlement, while the world is still hidden: its programs compile in parallel (no stall), then one
    // hidden draw uploads its buffers — so the first visible frame has nothing left to prepare
    if (warm.length && !warming) { const tw = warm.shift(); if (towns.get(tw.id) === tw) { warming = tw; const t0 = performance.now(); aim(tw);
      const go = renderer.compileAsync && renderer.extensions.has('KHR_parallel_shader_compile') ? renderer.compileAsync(tw.group, camera, scene) : Promise.resolve(renderer.compile(tw.group, camera, scene));
      unaim(); go.then(() => { if (towns.get(tw.id) === tw) warmDraw = { tw, parts: [...tw.group.children], t0: performance.now(), c: Math.round(performance.now() - t0) }; else warming = null; }).catch(() => { warming = null; }); } }
    // the hidden draw goes in slices (a few objects per frame: each first draw uploads its buffers), then the words once
    if (warmDraw && !visible) { const { tw } = warmDraw, t0 = performance.now(); aim(tw); renderer.setRenderTarget(warmRT);
      while (warmDraw.parts.length && performance.now() - t0 < (opt.slice || 6)) renderer.render(warmDraw.parts.shift(), camera);
      renderer.setRenderTarget(null); unaim();
      if (!warmDraw.parts.length) { const hk = tw.T.hits; tw.labelsInto(null, { x: 0, y: 0, w: W, h: H }, []); tw.T.hits = hk; lctx.setTransform(1, 0, 0, 1, 0, 0); lctx.clearRect(0, 0, labels.width, labels.height); opt.onWarm?.(tw.id, warmDraw.c, Math.round(performance.now() - warmDraw.t0)); warmDraw = null; warming = null; } }
    else if (warmDraw && visible) { warmDraw = null; warming = null; }
  }
  function addTown(T, Q) { if (towns.has(T.id) || building) return false; building = { id: T.id, gen: createTown3DSteps(host, T, null, Q, shared), ms: 0, t0: performance.now() }; pump(opt.slice || 6); return true; }
  function pump(budget) {
    background();
    if (!building) return; const t0 = performance.now();
    while (performance.now() - t0 < budget) { const a = performance.now(), r = building.gen.next(), d = performance.now() - a; building.k = (building.k || 0) + 1; if (d > (building.max || 0)) { building.max = d; building.maxAt = building.k; }
      if (r.done) { towns.set(building.id, r.value); warm.push(r.value); building.ms += performance.now() - t0; opt.onBuilt?.(building.id, building.ms, performance.now() - building.t0, Math.round(building.max) + '@' + building.maxAt); building = null; return; } }
    building.ms += performance.now() - t0;
  }
  function dropTown(id) { const tw = towns.get(id); if (!tw) return; tw.dispose(); towns.delete(id); }

  function resize(area, want) {   // done ahead (at load and on resize), so the first visible frame does not allocate
    const d = Math.min(want || 2, devicePixelRatio || 1);
    if (W !== area.w || H !== area.h || d !== dpr) { W = area.w; H = area.h; dpr = d; renderer.setPixelRatio(dpr); renderer.setSize(W, H, false);
      canvas.style.width = labels.style.width = W + 'px'; canvas.style.height = labels.style.height = H + 'px'; labels.width = Math.round(W * dpr); labels.height = Math.round(H * dpr);
      camera.aspect = W / H; camera.updateProjectionMatrix(); }
  }
  // the camera for a view: target on the ground at the view centre, pitch/bearing by the zoom (the tilt held by tiltK)
  function place(cam, view, s, tiltK, h) {
    const t = tiltAt(s) * tiltK, pitch = t * PITCH, bear = t * BEAR, D = (h / 2) / Math.tan((FOV / 2) * Math.PI / 180) / s;
    const tx = view.cx - origin[0], tz = view.cy - origin[1];
    cam.position.set(tx + D * Math.sin(bear) * Math.sin(pitch), D * Math.cos(pitch), tz + D * Math.cos(bear) * Math.sin(pitch));
    cam.up.set(-Math.sin(bear), 0, -Math.cos(bear)); cam.lookAt(tx, 0, tz); cam.updateMatrixWorld(); return D;
  }
  // the world point on the ground under a screen point (map-area px) for a given view — the zoom keeps it under the hand
  const pc = new THREE.PerspectiveCamera(FOV, 1, 1, 9000), nd = new THREE.Vector3();
  function groundAt(view, s, x, y, area, tiltK = 1) {
    pc.aspect = area.w / area.h; pc.updateProjectionMatrix(); place(pc, view, s, tiltK, area.h);
    nd.set(x / area.w * 2 - 1, -(y / area.h * 2 - 1), 0.5).unproject(pc).sub(pc.position).normalize();
    if (nd.y > -1e-4) return null; const k = -pc.position.y / nd.y;
    return [pc.position.x + nd.x * k + origin[0], pc.position.z + nd.z * k + origin[1]];
  }
  function render(o) {
    const { view, area, s, hot, hotTown } = o;
    resize(area, o.dpr);
    host.style.transform = `translate(${area.x}px, ${area.y}px)`;
    const t = tiltAt(s) * (o.tiltK ?? 1), D = place(camera, view, s, o.tiltK ?? 1, H);
    // the far ground fades into the paper (the sheet's tone), so the edge of the streamed ground is never seen
    const reach = Math.hypot(W, H) / s; scene.fog.near = D * 1.1 + reach * 0.35; scene.fog.far = D * 1.1 + reach * (0.9 + 0.6 * (1 - t));
    const q0 = performance.now(); let anim = false; const hw = W / 2 / s * (1 + 0.7 * t), hh = H / 2 / s * (1 + 1.45 * t);
    const inView = (tw) => Math.abs(tw.C[0] - view.cx) < hw + tw.R * 1.4 && Math.abs(tw.C[1] - view.cy) < hh + tw.R * 1.4;
    for (const tw of towns.values()) { const on = inView(tw); for (const m of tw.mats) m.resolution.set(W, H);   // ambient life only where it is seen
      if (tw.render({ ...o, animate: on && o.animate, hot: tw.id === hotTown ? hot : null }) && on) anim = true; }
    const q1 = performance.now(); renderer.render(scene, camera); const q2 = performance.now();
    // words: the settlement nearest the view centre first, so its names win the room; only settlements near the view
    lctx.setTransform(labels.width / W, 0, 0, labels.width / W, 0, 0); lctx.clearRect(0, 0, W, H);
    const boxes = [];
    const near = [...towns.values()].filter(inView)
      .sort((a, b) => Math.hypot(a.C[0] - view.cx, a.C[1] - view.cy) - Math.hypot(b.C[0] - view.cx, b.C[1] - view.cy));
    for (const tw of near) tw.labelsInto(tw.id === hotTown ? hot : null, area, boxes);
    const q3 = performance.now(), fr = [Math.round(q1 - q0), Math.round(q2 - q1), Math.round(q3 - q2)]; if (!stats.firstFrame) stats.firstFrame = fr; if (q3 - q0 > (stats.worst?.[3] || 0)) stats.worst = [...fr, Math.round(q3 - q0)];
    return anim;
  }
  function show(on) { if (on === visible) return; visible = on; host.classList.toggle('on', on); }
  function dispose() { warmRT.dispose(); for (const id of [...towns.keys()]) dropTown(id); for (const tl of tiles.values()) { tl.mesh.geometry.dispose(); tl.mesh.material.dispose(); tl.tex.dispose(); tl.bmp?.close?.(); } tiles.clear(); renderer.dispose(); canvas.remove(); labels.remove(); }
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); api.lost = true; });
  const api = { render, resize, stream, groundAt, addTown, dropTown, get building() { return building?.id || null; }, get warming() { return !!warming || warm.length > 0; }, pump, towns, tiles, stats, show, dispose, lost: false, busy: false, tiltAt, PITCH, BEAR, renderer,
    get visible() { return visible; },
    compile: async () => { if (renderer.compileAsync && renderer.extensions.has('KHR_parallel_shader_compile')) await renderer.compileAsync(scene, camera); else renderer.compile(scene, camera); },
    setQuality: (q) => { dpr = 0; for (const tw of towns.values()) tw.setQuality(q); } };
  return api;
}
