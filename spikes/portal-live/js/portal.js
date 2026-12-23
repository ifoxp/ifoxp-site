// The gate: 40-odd pieces that lie ruined in the snow, fly up and lock when called, and fall when let go.
import { T, G, PORTAL, NOISE, ground, rng, ss } from './common.js';
import { block, stoneMat, NOSEG } from './stone.js';
const A = 1.95, HS = 4.7;                             // the opening: half width, and where the arch springs
// Elder Futhark, as strokes in a 1 x 1.6 cell: x0 y0 x1 y1
const RU = { f: [[-.25,-.8,-.25,.8],[-.25,.45,.4,.8],[-.25,.05,.4,.4]], i: [[0,-.8,0,.8]], o: [[0,.8,.42,.3],[0,.8,-.42,.3],[.42,.3,-.42,-.8],[-.42,.3,.42,-.8]], x: [[0,-.8,0,.8],[0,.05,.45,.75],[0,.05,-.45,.75]],
  p: [[-.35,-.8,-.35,.8],[-.35,.8,.05,.45],[.05,.45,.38,.8],[-.35,-.8,.05,-.45],[.05,-.45,.38,-.8]], r: [[-.3,-.8,-.3,.8],[-.3,.8,.3,.42],[.3,.42,-.3,.05],[-.3,.05,.35,-.8]], t: [[0,-.8,0,.8],[0,.8,-.42,.38],[0,.8,.42,.38]], s: [[-.3,.8,-.3,.1],[-.3,.1,.3,.3],[.3,.3,.3,-.8]],
  h: [[-.35,-.8,-.35,.8],[.35,-.8,.35,.8],[-.35,.25,.35,-.2]], d: [[-.42,-.6,-.42,.6],[.42,-.6,.42,.6],[-.42,.6,.42,-.6],[-.42,-.6,.42,.6]], k: [[.3,.7,-.25,0],[-.25,0,.3,-.7]], n: [[0,-.8,0,.8],[-.32,.25,.32,-.2]], g: [[-.4,-.7,.4,.7],[.4,-.7,-.4,.7]], m: [[-.4,-.8,-.4,.8],[.4,-.8,.4,.8],[-.4,.8,.4,.1],[.4,.8,-.4,.1]] };
const segs = (k) => { const s = NOSEG(); RU[k].forEach((q, i) => s[i].set(...q)); return s; };
const V = (x, y, z) => new T.Vector3(x, y, z), _q = new T.Quaternion(), _q2 = new T.Quaternion(), _m = new T.Matrix4(), _v = V(0, 0, 0), _e = new T.Euler();

export class Portal {
  constructor(scene, fx) {
    this.fx = fx; this.now = 0; this.items = []; this.want = false; this.open = 0; this.wantOpen = false; this.k = 0; this.mat = new T.Matrix4().compose(V(PORTAL.x, PORTAL.y, PORTAL.z), new T.Quaternion().setFromEuler(new T.Euler(0, PORTAL.turn, 0)), V(1, 1, 1)); this.qm = new T.Quaternion().setFromRotationMatrix(this.mat);
    const R = rng(77); let seed = 5;
    const add = (g, m, x, y, z, o = {}) => { const e = new T.Mesh(g, m); e.castShadow = e.receiveShadow = true; g.computeBoundingBox(); scene.add(e); const it = { e, u: m.userData.u, t: V(x, y, z).applyMatrix4(this.mat), tq: this.qm.clone().multiply(new T.Quaternion().setFromEuler(new T.Euler(0, 0, o.a || 0))), loc: V(x, y, z), size: g.boundingBox.getSize(V(0, 0, 0)), kind: 'stone', ord: y, st: 0, gl: 0, ...o }; if (!o.fixed) this.items.push(it); else { e.position.copy(it.t); e.quaternion.copy(it.tq); it.u.uSnow.value = .9; } return it; };
    // the threshold stays: worn slabs, half in the snow
    [[-2.45, 2.5, 1.9], [-.05, 2.2, 2.05], [2.35, 2.45, 1.85]].forEach(([x, w, d], i) => add(block(w, .5, d, ++seed, { chips: 12, amp: .03 }), stoneMat({ seed }), x, -.12, .12, { fixed: 1, a: [.018, -.012, .02][i] }));
    [[-1.3, 2.4], [1.2, 2.5]].forEach(([x, w], i) => add(block(w, .34, .95, ++seed, { chips: 12, amp: .03 }), stoneMat({ seed }), x, -.24, 1.42, { fixed: 1, a: [-.02, .03][i] }));
    // the two jambs, big hewn stones, no two courses alike
    const run = { '-1': ['r', 0, 't', 'h', 0], 1: ['m', 0, 'n', 0, 'd'] };
    for (const s of [-1, 1]) { let y = .12; const hs = s < 0 ? [1.22, .78, 1.0, .72, .98] : [.95, 1.08, .74, 1.05, .88], k = (HS - .12) / hs.reduce((a, b) => a + b); hs.forEach((h0, i) => { const h = h0 * k, w = [1.62, 1.34, 1.52, 1.3, 1.46][(i + (s > 0 ? 2 : 0)) % 5], d = 1.42 + R() * .3, r = run[s][i]; ++seed;
      add(block(w, h - .025, d, seed), stoneMat({ seed, ...(r ? { segs: segs(r), rc: [0, 0], rs: Math.min(h * .4, .42) } : { gild: 1, off: [1, 0], half: w / 2 - .14 }) }), s * (A + w / 2 - .02 + (R() - .5) * .05), y + h / 2, (R() - .5) * .12, { rune: !!r, mute: !r }); y += h; }); }
    // the arch: nine wedges and a tall key. The five in the middle read ᛁ ᚠ ᛟ ᛉ ᛈ
    const N = 9, wd = 'ghifoxpks'; for (let i = 0; i < N; i++) {
      const a = Math.PI * (1 - (i + .5) / N), key = i === 4, th = key ? 1.95 : 1.22 + [.12, -.05, .16, 0, 0, .05, .2, -.02, .1][i], r = A + th / 2 - .02, half = Math.PI / N / 2, d = key ? 1.75 : 1.4 + R() * .2, r1 = A, w = 2 * Math.tan(half) * (A + th) - .03; ++seed;
      const g = block(w, th, d, seed, { chips: key ? 8 : 9, warp: (p) => { const ry = p.y + th / 2 + r1; p.x *= Math.min(1, (ry * Math.tan(half) * 2 - .03) / w + (key ? .02 : 0)); if (key && p.y > .35) p.x *= 1 - (p.y - .35) * .42; } });
      add(g, stoneMat({ seed, segs: segs(wd[i]), rc: [0, key ? .05 : .04], rs: key ? .5 : .33 }), Math.cos(a) * r, HS + Math.sin(a) * r, key ? .06 : 0, { a: a - Math.PI / 2, rune: true, ord: HS + Math.sin(a) * 2 + (key ? 3 : 0), key });
    }
    // rough shoulder stones that lean on the jambs outside: they break the outline
    [[-3.75, .5, .95, 1.05], [-3.65, 1.4, .7, .8], [3.75, .42, 1.1, .9], [3.6, 1.25, .8, .75], [3.45, 1.95, .55, .6], [-3.35, 4.95, .8, .55], [3.4, 5.0, .75, .6]].forEach(([x, y, w, h]) => add(block(w, h, 1.0 + R() * .3, ++seed, { chips: 14, chip: 1.3, amp: .05 }), stoneMat({ seed }), x, y, (R() - .5) * .3, { a: (R() - .5) * .16 }));
    // two leaves, three planks each
    const top = (x) => HS + Math.sqrt(Math.max(0, A * A - x * x)); const ws = [.66, .62, .65];
    for (const s of [-1, 1]) { let x0 = .012; ws.forEach((w, i) => { const xc = s * (x0 + w / 2), h = top(Math.max(x0, 0)) - .1; ++seed; const g = block(w - .016, h, .24, seed, { step: .085, round: .025, chips: 5, chip: .3, amp: .008, warp: (p) => { const lim = top(Math.min(A - .001, Math.abs(p.x + xc))) - .05 - (.1 + h / 2); if (p.y > lim) p.y = lim; p.z += .5 * p.x * p.x; } });
      add(g, stoneMat({ seed, kind: 1, sigil: 1, off: [xc, .1 + h / 2], plank: (i + (s > 0 ? 2 : 0)) % 5, half: w / 2 }), xc, .1 + h / 2, -.1, { kind: 'plank', leaf: s, ord: 4.5 + i * .5, rune: true }); x0 += w; });
      for (const [y, l] of [[.85, 1.84], [2.05, 1.84], [5.05, 1.78]]) { ++seed; const g = strap(l, seed); add(g, stoneMat({ seed, kind: 2 }), s * (.02 + l / 2 + .04), y, .06, { kind: 'iron', leaf: s, ord: 8 + y * .1 }); } }
    this.items.sort((a, b) => a.ord - b.ord); this.rest(R);
    for (const it of this.items) { it.e.position.copy(it.r); it.e.quaternion.copy(it.rq); }
    this.veil(scene); this.lamp = new T.PointLight(0x6fb4ff, 0, 26, 1.7); this.lamp2 = new T.PointLight(0x66b0ff, 0, 18, 1.8); this.place(this.lamp, 0, 3.3, 1.9); this.place(this.lamp2, 0, .8, 3.2); scene.add(this.lamp, this.lamp2); this.moved = true;
    this.hit = new T.Mesh(new T.BoxGeometry(9.4, 9.4, 5.5), new T.MeshBasicMaterial({ visible: false })); this.place(this.hit, 0, 4.2, 1.4); this.hit.quaternion.copy(this.qm); this.hit.updateMatrixWorld(); 
  }
  place(o, x, y, z) { o.position.set(x, y, z).applyMatrix4(this.mat); }
  // Where each piece fell: heaps at the feet of the jambs, the arch thrown forward, the planks across it, the key upright in the snow
  rest(R) {
    const put = []; const free = (x, z, r, lay) => put.every((p) => Math.hypot(p[0] - x, p[1] - z) > (p[2] + r) * lay);
    for (const it of this.items) {
      const s = it.size, big = Math.max(s.x, s.y, s.z) / 2; let x, z, tries = 0, q = new T.Quaternion(), ly = 0, sink;
      if (it.key) { x = .55; z = 3.9; q.setFromEuler(new T.Euler(-.2, .16, .3)); sink = .4; }
      else if (it.kind === 'plank') { const i = put.filter((p) => p[3] === 'plank').length; [x, z] = [[-1.7, 3.9], [2.9, 3.7], [-3.3, 3.0], [4.0, 1.4], [.3, 1.2], [-4.2, 1.0]][i]; q.setFromEuler(new T.Euler(-1.0 + [.0, -.12, -.2, .3, .35, .42][i], [0, 0, 0, 0, 0, 0][i], 0)); q.premultiply(_q.setFromAxisAngle(V(0, 1, 0), [.42, -.5, .95, -.75, .1, .9][i])); ly = [.1, .05, -.1, -.2, -.1, -.1][i]; sink = .3; }
      else if (it.kind === 'iron') { x = (R() - .5) * 7; z = 1.5 + R() * 3.5; q.setFromEuler(new T.Euler(-1.45 + R() * .2, 0, R() * 6)); ly = .07; sink = .1; }
      else { const side = Math.sign(it.loc.x) || 1, hi = it.loc.y > 4.5; do { x = hi ? (R() - .5) * 9.4 : side * (2.2 + R() * 3.1); z = hi ? 1.2 + R() * 3.2 : -.6 + R() * 2.9; tries++; } while (!(free(x, z, big * .82, 1 - tries * .004) && !(Math.abs(x - .55) < 1.2 && z > 3)) && tries < 160);
        q.setFromEuler(new T.Euler((R() - .5) * .7 + (R() < .5 ? -1.4 : 0), R() * 6.28, (R() - .5) * .8 + (R() < .35 ? 1.5 : 0))); sink = .42 + R() * .3; }
      put.push([x, z, big, it.kind]); it.r = V(x, 0, z).applyMatrix4(this.mat); it.rq = this.qm.clone().multiply(q); _m.makeRotationFromQuaternion(it.rq); const m = _m.elements, ey = (Math.abs(m[1]) * s.x + Math.abs(m[5]) * s.y + Math.abs(m[9]) * s.z) / 2; it.r.y = ground(it.r.x, it.r.z) + ly + ey * (1 - sink * (it.kind === 'plank' ? .2 : 1)) - (it.kind === 'plank' ? ey * .55 : 0);
    }
  }
  veil(scene) {
    const s = new T.Shape(); s.moveTo(-A - .1, 0); s.lineTo(A + .1, 0); s.lineTo(A + .1, HS); s.absarc(0, HS, A + .1, 0, Math.PI); s.lineTo(-A - .1, 0);
    this.vm = new T.ShaderMaterial({ transparent: true, side: T.DoubleSide, uniforms: { ...G, uA: { value: 0 } }, vertexShader: 'varying vec2 p; varying vec3 w; void main(){ p = position.xy; w = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.); }',
      fragmentShader: `varying vec2 p; varying vec3 w; uniform float uT, uA, uOpen; ${NOISE}
        void main(){ vec2 c = p - vec2(0., 3.55); vec3 v = normalize(w - cameraPosition); vec3 col = vec3(0.);
          for(int i = 0; i < 5; i++){ float z = .3 + float(i) * .55; vec2 q = c - v.xy * z * 1.7; float r = length(q) / (1. + z * .22), a = atan(q.y, q.x) + (1.6 - r) * .85 + uT * (.10 + .05 * float(i)); vec2 e = vec2(cos(a), sin(a)) * (1.4 + float(i) * .4);
            float n = fb(vec3(e * (1.1 + r * .5), r * 1.7 - uT * .55 + float(i) * 3.7)); float s = smoothstep(.42, .78, n) * exp(-r * .28); col += mix(vec3(.03,.22,.75), vec3(.45,.85,1.), s) * s * (1.15 - z * .28); }
          float r = length(c); col += vec3(.75,.92,1.) * (exp(-r * r * 1.7) * 1.0 + exp(-r * 1.1) * .22) * (.85 + .15 * sin(uT * 2.1)); col += vec3(1.,.72,.38) * exp(-r * r * 5.) * .7;
          float ed = min(${(A).toFixed(2)} - abs(p.x), p.y > ${HS.toFixed(1)} ? ${A} - length(p - vec2(0., ${HS.toFixed(1)})) : 9.); col += vec3(.2,.6,1.) * exp(-max(ed, 0.) * 5.) * 1.6; vec2 g = p * 9. - v.xy * 14.; vec2 id = floor(g); float st = step(.965, h1(id)) * smoothstep(.35, .0, length(fract(g) - .5)) * (.5 + .5 * sin(uT * 3. + h1(id + 2.) * 6.)); col += st * vec3(.8,.95,1.) * 2.;
          gl_FragColor = vec4(col * (.35 + .75 * uOpen), uA); }` });
    const e = new T.Mesh(new T.ShapeGeometry(s, 40), this.vm); e.position.set(0, .1, -.42).applyMatrix4(this.mat); e.quaternion.copy(this.qm); e.visible = false; scene.add(e); this.ve = e;
    // light falling out of the opened door, over the threshold and the snow
    this.sm = new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, side: T.DoubleSide, uniforms: G, vertexShader: 'varying vec3 p; void main(){ p = position; float k = p.z / 6.; gl_Position = projectionMatrix * modelViewMatrix * vec4(p.x * (1. + k * .55), p.y * (1. - k * .12), p.z, 1.); }',
      fragmentShader: `varying vec3 p; uniform float uT, uOpen; ${NOISE} void main(){ float k = p.z / 6.; float n = vn(vec2(p.x * 2.3 + p.y * .25, uT * .25)) * .6 + vn(vec2(p.x * 6. - uT * .2, p.y * .4)) * .4; float a = pow(1. - k, 1.8) * smoothstep(${A}, ${A - .7}, abs(p.x)) * smoothstep(6.7, 5., p.y) * smoothstep(.2, 1.6, p.y) * (.25 + n) * uOpen; gl_FragColor = vec4(vec3(.16,.5,1.) * a * .085, 1.); }` });
    const n = 14, P = [], I = []; for (let i = 0; i < n; i++) { const z = (i + .5) / n * 6, b = P.length / 3; P.push(-A, 0, z, A, 0, z, A, 6.7, z, -A, 6.7, z); I.push(b, b + 1, b + 2, b, b + 2, b + 3); } const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setIndex(I); const c = new T.Mesh(g, this.sm); c.applyMatrix4(new T.Matrix4().makeTranslation(0, .1, 0).premultiply(this.mat)); c.renderOrder = 5; scene.add(c); this.sh = c;
  }
  call(on, t) {
    this.now = t; if (on === this.want) return; this.want = on; this.fx.snd?.(on ? 'rise' : 'fall', this.k); if (!on) this.wantOpen = false; const n = this.items.length;
    this.items.forEach((it, i) => { const o = on ? i : n - 1 - i; it.st = 1; it.t0 = this.now + (on ? .06 + o * .05 + Math.random() * .08 : .12 + (it.kind === 'iron' ? 0 : .12) + o * .034 + Math.random() * .12); it.from = null; it.ph = Math.random() * 9; }); this.t0 = this.now; if (!on) this.done = false;
  }
  get ready() { return this.want && this.k > .995; }
  update(t, dt) {
    this.now = t; let up = 0; this.moved = false; const P = _v;
    for (const it of this.items) {
      const e = it.e; it.home ??= 0;
      if (it.st === 1 && t < it.t0 && this.want && it.home < 1) { const s = ss(it.t0 - .5, it.t0, t) * .012; if (!it.b) it.b = e.position.clone(); e.position.set(it.b.x + Math.sin(t * 61 + it.ph) * s, it.b.y + Math.abs(Math.sin(t * 47 + it.ph)) * s, it.b.z); it.gl = Math.max(it.gl, ss(it.t0 - .5, it.t0, t) * .8, .45 * ss(0, .25, t - this.t0)); this.moved = true; }
      if (it.st === 1 && t >= it.t0) {
        this.moved = true;
        if (!it.from) { it.from = { p: e.position.clone(), q: e.quaternion.clone(), v: (it.v || V(0, 0, 0)).clone() }; it.b = null; const d = it.from.p.distanceTo(this.want ? it.t : it.r);
          if (this.want) { it.dur = 1.0 + d * .05 + Math.random() * .2; it.c1 = it.from.p.clone().addScaledVector(it.from.v, .3).add(V((Math.random() - .5) * 1.6, 1.6 + Math.random() * 1.8 + (it.t.y > 4 ? 2 : 0), .8)); it.c2 = it.t.clone().add(V(it.loc.x * .16, .35, 0)).add(V(0, 0, 2.3 + Math.random()).applyQuaternion(this.qm)); it.sp = V(Math.random() - .5, Math.random() - .5, Math.random() - .5).normalize(); if (d > .6 && it.kind !== 'iron') this.fx.puff(it.from.p, Math.max(it.size.x, it.size.y) * .55, 3, 1); }
          else { const vy = .6 + Math.random() * 1.1, h = Math.max(.05, it.from.p.y - it.r.y); it.vy = vy; it.dur = (vy + Math.sqrt(vy * vy + 2 * 12 * h)) / 12; it.sp = V(Math.random() - .5, Math.random() * .3, Math.random() - .5).normalize(); it.land = false; } }
        const f = it.from, a = (t - it.t0) / it.dur;
        if (this.want) { const c = Math.min(1, a), s = c < .7 ? c * c * (3 - 2 * c) * (1 - c * .12) : c * c * (3 - 2 * c) * (1 - c * .12) + (1 - .88) * ss(.7, 1, c), w = 1 - s; const old = P.copy(e.position); 
          e.position.set(0, 0, 0).addScaledVector(f.p, w * w * w).addScaledVector(it.c1, 3 * w * w * s).addScaledVector(it.c2, 3 * w * s * s).addScaledVector(it.t, s * s * s); it.v = e.position.clone().sub(old).divideScalar(Math.max(dt, .004)); if (it.v.length() > 20) it.v.setLength(20);
          e.quaternion.slerpQuaternions(f.q, it.tq, ss(.05, .92, c)); e.quaternion.premultiply(_q.setFromAxisAngle(it.sp, Math.sin(c * Math.PI) * 1.1)); it.home = c; if (Math.random() < dt * 34 && c < .95) this.fx.spark(e.position, 1, .5, it.size.x * .4);
          if (c >= 1) { it.st = 2; it.v = null; it.hitT = t; e.position.copy(it.t); e.quaternion.copy(it.tq); this.fx.slam(it.t, it.kind === 'iron' ? .5 : it.key ? 2.2 : 1, it.size); if (it.key) this.lock(t); } }
        else { const T1 = Math.min(a, 1) * it.dur, c = Math.min(1, a); e.position.lerpVectors(f.p, it.r, c); e.position.y = f.p.y + it.vy * T1 - 6 * T1 * T1; e.quaternion.slerpQuaternions(f.q, it.rq, ss(0, 1, c)); e.quaternion.premultiply(_q2.setFromAxisAngle(it.sp, Math.sin(c * Math.PI) * .9)); it.home = 1 - c;
          if (a >= 1) { if (!it.land) { it.land = true; it.home = 0; this.fx.puff(it.r, Math.max(it.size.x, it.size.y) * .7, 5, 1.6); this.fx.shake(.05 * it.size.x); this.fx.snd?.('land', Math.min(1.4, it.size.x * .7), (it.r.x + 1) / 9); } const b = (t - it.t0 - it.dur) / .42; e.position.copy(it.r); e.quaternion.copy(it.rq); if (b < 1) { const k = Math.sin(b * Math.PI) * (1 - b) * .16; e.position.y += k; e.quaternion.premultiply(_q2.setFromAxisAngle(it.sp, k * .7)); } else { it.st = 0; it.v = null; } } }
      }
      const fly = it.st === 1 && t >= it.t0, set = it.st === 2; up += it.home; const asleep = it.rune ? (it.key ? .34 : .07) * (.6 + .4 * Math.sin(t * 1.1 + it.loc.x * 2)) : 0;
      const tg = this.want ? (fly || set ? 1 + (it.hot || 0) : it.gl) : asleep + (this.rouse || 0) * (it.rune ? .75 + .25 * Math.sin(t * 7 + it.loc.x * 3) : 0); it.gl += (tg - it.gl) * Math.min(1, dt * (this.want ? 5 : 3)); it.u.uGlow.value = (it.mute ? 0 : 1) * it.gl * (it.kind === 'plank' ? ss(.9, 1, this.k) * .75 + .25 : .85) * (1 + 2.2 * Math.exp(-Math.max(0, t - (this.lockT ?? -9)) * 1.6) * +(this.done || 0)) * (it.kind === 'plank' ? .85 : 1);
      const sm = fly && this.want ? .55 : set ? Math.exp(-(t - it.hitT) * 1.5) * 1.3 + .05 : 0; it.u.uSeam.value += (sm - it.u.uSeam.value) * Math.min(1, dt * 14); const sn = it.kind === 'plank' ? .5 : it.home > .02 ? Math.max(.42, 1 - it.home * 4) : 1; it.u.uSnow.value += (sn - it.u.uSnow.value) * Math.min(1, dt * (sn > .9 ? .5 : 5));
    }
    this.k = up / this.items.length; const wo = this.wantOpen && this.ready ? 1 : 0; const o0 = this.open; this.open += (wo - this.open) * Math.min(1, dt * (wo ? 1.15 : 3)); if (Math.abs(wo - this.open) < .001) this.open = wo; 
    if (this.open > 0 && this.want) { const an = this.open * 1.5; for (const it of this.items) if (it.leaf && it.st === 2) { const hx = it.leaf * A; _m.makeTranslation(hx, 0, -.1).multiply(new T.Matrix4().makeRotationY(-it.leaf * an)).multiply(new T.Matrix4().makeTranslation(-hx, 0, .1)); _m.premultiply(this.mat); it.e.position.copy(it.loc).applyMatrix4(_m); it.e.quaternion.setFromRotationMatrix(_m); } if (o0 !== this.open) this.moved = true; }
    else if (o0 !== this.open) for (const it of this.items) if (it.leaf && it.st === 2) { it.e.position.copy(it.t); it.e.quaternion.copy(it.tq); this.moved = true; }
    const va = ss(.93, 1, this.k); this.vm.uniforms.uA.value = va; this.ve.visible = va > .001; this.sh.visible = this.open > .01; G.uOpen.value = this.open; { const w = 1 - ss(0, .35, this.k); G.uMound.value += (w - G.uMound.value) * Math.min(1, dt * (w > .5 ? .7 : 3)); } const pw = G.uPow.value; G.uPow.value += (ss(.35, 1, this.k) - pw) * Math.min(1, dt * 3);
    const fl = .9 + .1 * Math.sin(t * 2.3) * Math.sin(t * 3.7), bl = this.done ? Math.exp(-(t - this.lockT) * 1.8) : 0; this.lamp.intensity = (ss(.1, 1, this.k) * 8 + bl * 60 + this.open * 46) * fl; this.lamp2.intensity = (1.2 + ss(0, .6, this.k) * 6 + this.open * 30) * fl; 
    const w = G.uWave.value; if (this.done) { const a = t - this.lockT; w.z = a * 9; w.w = Math.exp(-a * .95); } else w.w = 0; return bl;
  }
  lock(t) { this.done = true; this.lockT = t; this.fx.burst(V(0, 3.6, .5).applyMatrix4(this.mat), this.mat); }
}

function strap(l, seed) {                              // a forged strap with a spear end and three studs
  const parts = [block(l, .17, .06, seed, { step: .05, round: .02, chips: 6, chip: .12, amp: .006, warp: (p) => { const e = Math.abs(p.x) / (l / 2); p.y *= e > .8 ? 1 + (e - .8) * 1.6 - Math.max(0, e - .9) * 9 : 1; } })];
  for (const x of [-.4, 0, .4]) { const g = new T.SphereGeometry(.05, 12, 8); g.scale(1, 1, .7); g.translate(x * l * .9, 0, .035); const n = g.attributes.position.count; g.setAttribute('edge', new T.Float32BufferAttribute(new Float32Array(n).fill(.8), 1)); parts.push(g); }
  const P = [], N = [], E = [], I = []; for (const g of parts) { const b = P.length / 3; const a = g.attributes; for (let i = 0; i < a.position.count; i++) { P.push(a.position.getX(i), a.position.getY(i), a.position.getZ(i)); N.push(a.normal.getX(i), a.normal.getY(i), a.normal.getZ(i)); E.push(a.edge.getX(i)); } for (const i of g.index.array) I.push(i + b); }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('edge', new T.Float32BufferAttribute(E, 1)); g.setIndex(I); return g;
}
