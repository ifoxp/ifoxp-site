import { T, G, SUN, LIGHT, ground, heightMap, man, ss } from '../common.js';
import { sky, light, land as snow, birds } from '../world.js';
import { Sound } from '../sound.js'; import { post } from '../post.js';
import { skies, land, gorge, stones, green, EYE, F, at } from './place.js';
import { Gpu, bake, Curtains, Pool } from './water.js'; import { Mist } from './mist.js'; import { Liquid } from './liquid.js';
const $ = (s) => document.querySelector(s), cv = $('#c'), Q = new URLSearchParams(location.search), touch = matchMedia('(hover: none)').matches, still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const fail = (m) => { document.body.classList.add('fail'); $('#load b').textContent = m; };
async function start() {
  const ren = new T.WebGLRenderer({ canvas: cv, antialias: false, powerPreference: 'high-performance' }); ren.outputColorSpace = T.LinearSRGBColorSpace; ren.toneMapping = T.NoToneMapping; ren.shadowMap.enabled = true; ren.shadowMap.type = T.PCFSoftShadowMap; ren.info.autoReset = false;
  const scene = new T.Scene(); scene.fog = new T.FogExp2(0, .01); const cam = new T.PerspectiveCamera(40, 1, .1, 2600), low = touch || Q.get('q') === 'low'; G.uGust.value = still ? .25 : 1; skies(); land();
  const loaded = new Promise((ok) => { man.onLoad = ok; man.onProgress = (u, a, b) => { $('#load i').style.transform = `scaleX(${a / b})`; }; });
  heightMap(); const skyT = sky(scene); snow(scene); const tops = gorge(scene); stones(scene); const grass = green(scene, tops, low); birds(scene);
  const sun = await light(scene, ren), gpu = new Gpu(ren), [nt, ft] = bake(gpu), fall = new Curtains(scene, nt), pool = new Pool(gpu, scene, nt, ft, low ? .6 : 1), mist = new Mist(gpu, scene, cam, sun), maxS = ren.capabilities.maxSamples, pp = post(ren, cam, low ? Math.min(2, maxS) : Math.min(4, maxS)), liq = new Liquid(gpu, cam, pp, low ? 192 : 288, nt);
  Object.assign(sun.shadow.camera, { left: -44, right: 44, top: 34, bottom: -30, near: 1, far: 190 }); sun.shadow.camera.updateProjectionMatrix(); sun.position.copy(LIGHT).multiplyScalar(90).add(new T.Vector3(2, 6, -20)); sun.target.position.set(2, 6, -20); scene.traverse((o) => { if (o.isLight) o.layers.enableAll(); }); await loaded; ren.shadowMap.autoUpdate = false;
  const base = { e: new T.Vector3(), yaw: 0, pitch: 0 }, eye = new T.Vector3(), look = new T.Vector3(); let mk = 2, mq = 3, odd = 0, W, H, pr = Math.max(1, Math.min(devicePixelRatio, low ? 1.5 : 2));
  const size = () => { W = innerWidth; H = innerHeight; const a = W / H, tall = ss(1.25, .62, a); cam.aspect = a; cam.fov = base.fov = 38 + tall * 14; base.yaw = .10 + tall * .17; base.pitch = .125 + tall * .02; base.e.set(EYE.x, ground(EYE.x, EYE.z) + 1.62, EYE.z); cam.updateProjectionMatrix(); ren.setPixelRatio(pr); ren.setSize(W, H, false); const w = Math.round(W * pr), h = Math.round(H * pr); pp.size(w, h); pool.mir.setSize(w / mk | 0, h / mk | 0); pool.u.uRes.value.set(w, h); mist.size(w, h, mq); liq.size(w, h); mist.px.value = h / 1080 * 1.6; }; size(); addEventListener('resize', size);
  pool.u.iP.value = cam.projectionMatrixInverse; pool.u.tC.value = pp.src.texture; pool.u.tZ.value = pp.src.depthTexture;
  const m = new T.Vector2(9, 9), s = new T.Vector2(), ray = new T.Raycaster(), hp = new T.Vector3(), wp = new T.Plane(new T.Vector3(0, 1, 0), 0), fp = new T.Plane(); fp.setFromNormalAndCoplanarPoint(F.n, at(0, 2)); let inSheet = null, wl = null;
  addEventListener('pointermove', (e) => { m.set(e.clientX / W * 2 - 1, 1 - e.clientY / H * 2); }); document.addEventListener('pointerleave', () => m.set(9, 9));
  const cut = []; let hand = null;
  let t = 40, last = performance.now(), frames = 0, acc = 0; window.__pr = () => pr; window.__dbg = {}; window.__call = (n) => liq.call(n, t); window.__info = ren.info;
  const draw = (dt) => {
    G.uT.value = t; cam.layers.set(0); cam.updateMatrixWorld();
    // the pointer: grass and water give way to it, and the falling sheet parts under it
    pool.push.set(0, 0, 0, 0); pool.drops[3].w = 0; cut.length = 0; if (Math.abs(m.x) <= 1) { ray.setFromCamera(m, cam); const h = ray.ray.intersectPlane(wp, hp); if (h && hp.z > -40) { if (ground(hp.x, hp.z) > 0) G.uHit.value.copy(hp); else { G.uHit.value.y = -99; if (wl) { const vx = (hp.x - wl.x) / dt, vz = (hp.z - wl.z) / dt, sp = Math.min(1, Math.hypot(vx, vz) / 6); if (sp > .02) { pool.push.set(hp.x, hp.z, Math.max(-9, Math.min(9, vx)) * dt * 5, Math.max(-9, Math.min(9, vz)) * dt * 5); pool.drops[3].set(hp.x, hp.z, .45, sp * .9); } } wl = wl || hp.clone(); wl.copy(hp); } } else wl = null;
      const q = ray.ray.intersectPlane(fp, hp); if (q) { const x = (hp.x - F.p.x) * F.t.x + (hp.z - F.p.z) * F.t.z; if (x > -8 && x < 8 && hp.y > .5 && hp.y < 19) { if (!hand) hand = [x, 1.0, hp.y, 1, 1.7]; hand[0] = x; hand[2] = hp.y; cut.push(hand); } else hand = null; } else hand = null; } else { G.uHit.value.y = -99; hand = wl = null; }
    liq.update(t, dt, LIGHT);
    { const on = liq.now ? 1 : 0, h = liq.home, L = pool.drops; for (let i = 0; i < 3; i++) L[i].set(h.x + (Math.random() - .5) * 7, h.z + (Math.random() - .5) * 3, .3 + Math.random() * .3, liq.live && Math.random() < .5 ? (on ? .1 : .5 * ss(2.4, .6, t - liq.t1) * ss(.3, .7, t - liq.t1)) : 0); }
    fall.update(t, cut); pool.sim(Math.min(dt, .033));
    fall.u.uKeep.value = 0; if (mk < 3 || (odd ^= 1)) pool.mirror(ren, scene, cam, [...grass, mist.q]);
    cam.layers.set(0); ren.autoClear = false; ren.setRenderTarget(pp.src); ren.clear(); ren.render(scene, cam); pp.occlude();
    const sn = pp.snap(true); pool.u.tC.value = sn.texture; pool.u.tZ.value = sn.depthTexture; mist.march(t, sn.depthTexture, sun); fall.u.uKeep.value = liq.live ? 1 : 0; fall.u.tK_.value = liq.mk[1].texture; fall.u.uRs.value.copy(pool.u.uRes.value); cam.layers.set(1); ren.setRenderTarget(pp.src); ren.render(scene, cam); cam.layers.set(0); liq.draw(LIGHT, skyT);
    pp.finish(t); ren.autoClear = true;
  };
  let zoom = 0; const place = (dt = 0) => { const k = still ? 0 : 1; zoom += ((liq.now ? 1 : 0) - zoom) * (1 - Math.exp(-dt * 1.5)); const zf = base.fov * (1 - .17 * zoom * k); if (Math.abs(cam.fov - zf) > .002) { cam.fov = zf; cam.updateProjectionMatrix(); } eye.copy(base.e); eye.x += s.x * .8 * k + Math.sin(t * .21) * .06 * k; eye.y += s.y * .22 * k + Math.sin(t * .33) * .025 * k; cam.position.copy(eye); const yaw = base.yaw + s.x * .035 * k + zoom * .034 * -k, p = base.pitch + s.y * .018 * k; look.set(Math.sin(yaw) * Math.cos(p), Math.sin(p), -Math.cos(yaw) * Math.cos(p)).add(eye); cam.lookAt(look); cam.updateMatrixWorld(); };
  // the games: pointing at one (or a tap, or the keyboard) calls its figure out of the water
  const list = [...document.querySelectorAll('#games button')], snd = new Sound(['rise', 'splash'], { waterfall: .5, wind: .12, theme_a: .20 }), sb = $('#snd'); let pin = null, off = 0; window.__snd = snd;
  const call = (b) => { clearTimeout(off); const n = b ? b.dataset.fig : null; list.forEach((x) => x.setAttribute('aria-pressed', x === b)); document.body.classList.toggle('calling', !!b); if (n !== liq.now) { if (n) snd.play('rise', .8, .25, .92 + Math.random() * .14); else snd.play('splash', .6, .25); } liq.call(n, t); };
  list.forEach((b) => { b.addEventListener('pointerenter', (e) => { if (e.pointerType !== 'touch') call(b); }); b.addEventListener('pointerleave', (e) => { if (e.pointerType !== 'touch') { clearTimeout(off); off = setTimeout(() => call(pin), 260); } }); b.addEventListener('focus', () => { if (b.matches(':focus-visible')) call(b); }); b.addEventListener('blur', () => { if (!pin) call(null); }); b.addEventListener('click', () => { pin = pin === b ? null : b; call(pin || (touch ? null : b)); }); b.addEventListener('keydown', (e) => { if (e.key === 'Escape') { pin = null; call(null); } }); });
  sb.addEventListener('click', async () => { const on = await snd.toggle(); sb.setAttribute('aria-pressed', on); sb.classList.toggle('on', on); });
  let slow = 0, fast = 0, quiet = 0, stall = 0, aim = 48, floor = .75, best = pr;
  const frame = (now) => { requestAnimationFrame(frame); const raw = (now - last) / 1000; last = now; if (document.hidden) return; const dt = Math.min(.05, Math.max(.001, raw)); t += dt;
    if (raw < .12 || ++stall > 6) { if (raw < .12) stall = 0; acc += raw; if (++frames >= 90 || acc > 3 && frames > 8) { const f = window.__fps = frames / acc; frames = 0; acc = 0; if (!Q.has('pr') && t > quiet) { if (f < aim) { if (++slow > 1) { slow = 0; pr = Math.max(floor, pr * .85); quiet = t + 3; size(); } } else { slow = 0; if (f > aim * 1.19 && pr < best * .99 && ++fast > 6) { fast = 0; pr = Math.min(best, pr * 1.12); quiet = t + 6; size(); } } } } }
    if (Math.abs(m.x) <= 1) s.lerp(m, 1 - Math.exp(-dt * 2.2)); else s.multiplyScalar(Math.exp(-dt)); place(dt); ren.info.reset(); draw(dt); };
  place(); cam.layers.enableAll(); if (ren.compileAsync) await ren.compileAsync(scene, cam); ren.shadowMap.needsUpdate = true; liq.warm();
  for (let i = 0; i < 360; i++) { t += .03; G.uT.value = t; pool.sim(.03); }
  // compile what shows only later, then time real frames and settle what this card can hold
  const gl = ren.getContext(), one = new Uint8Array(4), tick = () => new Promise(requestAnimationFrame), run = (n) => { const a = performance.now(); for (let i = 0; i < n; i++) { t += .016; draw(.016); } gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one); return (performance.now() - a) / n; };
  liq.call('leyfall', t); run(3); await tick(); let hz = 1e9, a0 = await tick(); for (let i = 0; i < 6; i++) { const b = await tick(); hz = Math.min(hz, Math.max(4, b - a0)); a0 = b; } const budget = Math.min(13, Math.max(8.3, hz * .72)); let ms = run(8), goal = budget;
  if (!Q.has('pr')) { const thin = (k) => scene.traverse((o) => { if (o.isInstancedMesh && o.count >= 800 && o.material.customProgramCacheKey?.() === 'pine') o.count = Math.round(o.count * k); });
    if (ms > budget * 1.7) { grass.forEach((g) => { g.geometry.instanceCount *= .55; }); sun.shadow.mapSize.set(2048, 2048); sun.shadow.map?.dispose(); sun.shadow.map = null; ren.shadowMap.needsUpdate = true; pool.it = 8; run(1); ms = run(2); }
    if (ms > 21) { window.__tier = 1; pp.samples(2); thin(.5); mk = 3; mq = 4; liq.part(.6); mist.sg.instanceCount = 7000; size(); run(1); ms = run(2); goal = 15; aim = 40; floor = .6; }
    if (ms > 27) { window.__tier = 2; pp.samples(0); pp.ao = false; pp.out.aoOn.value = 0; thin(.5); mk = 4; mq = 5; liq.part(.42); fall.thin(); pool.it = 5; size(); run(1); ms = run(2); goal = 27; aim = 26; floor = .5; }
    pr = Math.max(window.__tier ? floor : low ? .85 : 1, Math.min(pr * Math.sqrt(goal / ms), low ? 1.5 : Math.max(2, Math.min(devicePixelRatio, 2.5)), Math.sqrt(12e6 / (W * H)))); size(); run(1); if (pr > 1) { ms = run(4); if (ms > budget * 1.15) { pr = Math.max(1, pr * Math.sqrt(budget / ms)); size(); run(1); } } } else { pr = +Q.get('pr'); size(); run(1); }
  best = pr; window.__bench = { ms: +ms.toFixed(2), budget: +budget.toFixed(2), pr: +pr.toFixed(2), tier: window.__tier || 0 }; liq.reset(); ren.shadowMap.needsUpdate = true;
  Object.assign(window.__dbg, { liq, ren, scene, cam, pool, fall, mist, pp, base, sun, run });
  requestAnimationFrame((n) => { last = n; frame(n); document.body.classList.add('on'); window.__ready = true; });
}
start().catch((e) => { console.error(e); fail('Цей браузер не показує 3D. Спробуй оновити його або відкрити в Chrome.'); });
