// The town as an engraving that rises from the sheet (round 7, direction «Креслення, що встає з гравюри»):
// a plinth with hatched slopes lifts the terrace; longhouses with steep gabled roofs and one watchtower are drawn in
// the map's own stroke (log courses on walls, hatching down the roofs, each district its own tone) with a rune-blue
// edge; a palisade with gates on the terrace edge; dim amber windows, thin smoke, sparse snow and slow lights moving
// along the streets in the data-flow direction (gold under the hand). Pitch, bearing and rise follow the zoom.
import * as THREE from 'three';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RT, TERR, Z, smoother } from './town.js';

const FOV = 30, PITCH = 50 * Math.PI / 180, BEAR = -14 * Math.PI / 180, PL = 5;   // PL: the plinth's height
export const tiltAt = (s) => smoother(Z.tilt0, Z.tilt1, s);
const PAPER = 0x141c28;

const VS = `
attribute vec3 tone; attribute float roof; attribute float hu; attribute float along; attribute float eave; attribute float warm; attribute float bid;
varying vec3 vTone; varying float vRoof; varying float vHu; varying float vAlong; varying float vEave; varying float vWarm; varying float vBid; varying float vY; varying vec3 vN; varying vec2 vW;
uniform float uRise; uniform float uPL;
void main() {
  vTone = tone; vRoof = roof; vHu = hu; vAlong = along; vEave = eave; vWarm = warm; vBid = bid;
  vec3 p = position; if (roof < 1.5) p.y = uPL + (p.y - uPL) * uRise;
  vW = p.xz; vY = p.y - uPL; vN = normalize(mat3(modelMatrix) * normal);
  gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(p, 1.0);
}`;
const FS = `
uniform vec3 uPaper; uniform vec3 uGold; uniform float uHot; uniform float uRise;
varying vec3 vTone; varying float vRoof; varying float vHu; varying float vAlong; varying float vEave; varying float vWarm; varying float vBid; varying float vY; varying vec3 vN; varying vec2 vW;
float lines(float c, float thick) {   // antialiased engraving lines; fade to their mean tone where they would alias
  float w = fwidth(c), d = abs(fract(c + 0.5) - 0.5), t = max(thick, w * 0.75);
  float l = 1.0 - smoothstep(t - w * 0.5, t + w * 0.5, d), fade = 1.0 - smoothstep(0.25, 0.5, w);
  return mix(thick * 2.0, l, fade);
}
uniform float uD;
float stipple(vec2 q, float dens) {   // engraved snow: a sparse jittered dot screen; gone where it would alias or far away
  vec2 g = q / 1.4, c = floor(g); float h = fract(sin(dot(c, vec2(12.9898, 78.233))) * 43758.5453);
  vec2 f = fract(g) - 0.5 - (vec2(fract(h * 7.0), fract(h * 13.0)) - 0.5) * 0.6; float w = fwidth(g.x);
  float far = 1.0 - smoothstep(uD * 0.9, uD * 1.25, gl_FragCoord.z / gl_FragCoord.w);
  return step(h, dens) * (1.0 - smoothstep(0.07, 0.07 + w, length(f))) * (1.0 - smoothstep(0.12, 0.25, w)) * far;
}
vec3 groundCol(vec2 q, float dens) { return vec3(0.13, 0.175, 0.24) + vec3(0.11, 0.12, 0.13) * stipple(q, dens); }
void main() {
  vec3 N = normalize(vN); float lam = clamp(dot(N, normalize(vec3(-0.45, 0.8, -0.35))), 0.0, 1.0);
  vec3 tone = abs(vBid - uHot) < 0.5 ? uGold : vTone;
  vec3 col;
  vec3 snow = vec3(0.5, 0.57, 0.66);
  if (vRoof > 4.5) { col = vec3(0.16, 0.2, 0.26) * (0.7 + 0.5 * lam); }                         // stone
  else if (vRoof > 3.5) { col = mix(snow * 0.85, groundCol(vW, 0.3), smoothstep(0.0, 1.0, vHu)); }  // drifts in the lee of the walls: denser
  else if (vRoof > 2.5) { col = mix(snow * 0.85, groundCol(vW, 0.12), smoothstep(0.0, 0.05, vHu)); } // plinth top: sparse snow, a thin drift at the palisade
  else {
    float l = vRoof > 0.5 ? lines(vHu / 1.1, 0.14) : lines(vY / 1.0, 0.1);      // roofs: hatching down the slope; walls: log courses
    col = uPaper * (0.55 + 0.75 * lam) + tone * l * (0.28 + 0.42 * lam);
  }
  if (vWarm > 0.5 && vRoof < 0.5 && vY > 0.0) {                                // dim amber windows in the key buildings
    float wx = abs(fract(vAlong / 3.4) - 0.5), wy = vY / max(vEave, 0.01) / max(uRise, 0.01);
    float win = (1.0 - smoothstep(0.1, 0.1 + fwidth(vAlong / 3.4), wx)) * step(0.32, wy) * step(wy, 0.62);
    col = mix(col, vec3(1.0, 0.64, 0.3), win * 0.85);
  }
  if (abs(vBid - uHot) < 0.5) col += uGold * 0.08;
  gl_FragColor = vec4(col, 1.0);
}`;

// shared (optional): one world for all settlements — { renderer, scene, camera, canvas, labels, lctx, origin: [x, y], lineMats }.
// Then this settlement adds its objects to the shared scene in world-relative coordinates and the world renders.
// built in slices: a generator that yields between stages, so a settlement can be put together over several frames
export function createTown3D(...a) { const g = createTown3DSteps(...a); let r; while (!(r = g.next()).done); return r.value; }
export function* createTown3DSteps(host, T, groundCanvas, Q = { dpr: 2, snow: 260, smoke: true, sparks: true, embers: true }, shared = null) {
  // the plinth by settlement size: a town stands on a raised terrace, a village lower, a hamlet almost on the ground
  // a hamlet without a plinth (T.noPlinth): its farmyards stand right on the ground
  const PL = T.noPlinth ? 0.12 : T.size === 'hamlet' ? 1.4 : T.size === 'village' ? 3 : 5;
  // the stela's height by settlement size: a town's stands tall, a hamlet's about as high as a roof ridge
  const SH = T.size === 'town' ? T.stoneH * 1.5 : T.size === 'village' ? T.stoneH * 1.1 : Math.max(4, ...T.landmarks.map((l) => l.ridge || 0));
  const canvas = shared ? shared.canvas : document.createElement('canvas'); if (!shared) { canvas.className = 'town3d'; host.append(canvas); }
  const labels = shared ? shared.labels : document.createElement('canvas'); if (!shared) { labels.className = 'town3d-labels'; host.append(labels); }
  const lctx = labels.getContext('2d');
  const renderer = shared ? shared.renderer : new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance' });
  if (!shared) { renderer.setClearColor(PAPER, 1); renderer.debug.checkShaderErrors = false; }   // no synchronous getProgramInfoLog: the shaders compile in parallel
  const sceneReal = shared ? shared.scene : new THREE.Scene(); if (!shared) sceneReal.fog = new THREE.Fog(PAPER, 1000, 2000);
  const owned = [];   // what this settlement put into the (possibly shared) scene
  const group = new THREE.Group();   // everything of this settlement; it joins the scene only when complete
  const scene = { add: (...os) => { for (const o of os) { group.add(o); owned.push(o); } }, remove: (o) => { group.remove(o); const i = owned.indexOf(o); if (i >= 0) owned.splice(i, 1); }, get fog() { return sceneReal.fog; } };
  const camera = shared ? shared.camera : new THREE.PerspectiveCamera(FOV, 1, 1, 6000);
  const C = T.C, OX = shared ? shared.origin[0] : C[0], OY = shared ? shared.origin[1] : C[1], L = (x, y) => [x - OX, y - OY];
  const rune = new THREE.Color('#8fd0ff'), bone = new THREE.Color('#ece6da'), gold = new THREE.Color('#ffc46b');
  const tints = { bone: '#ece6da', frost: '#8fd0ff', slate: '#acbce6', sea: '#8cd0ba' };
  const toneOf = (d) => new THREE.Color(tints[T.wards[d ?? 0]?.q.tint || 'bone']);
  const lineMats = [];

  yield;
  // ground: the engraved sheet stays visible under and around the town
  const Lg = RT * TERR * 3.2;
  const tex = groundCanvas ? new THREE.CanvasTexture(groundCanvas) : null; if (tex) { tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = renderer.capabilities.getMaxAnisotropy(); }
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(Lg, Lg).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: tex }));
  if (tex) scene.add(ground); else ground.visible = false;

  yield;
  // geometry with the engraving attributes
  const pos = [], nor = [], tone = [], roofA = [], hu = [], along = [], eaveA = [], warmA = [], bidA = [];
  const tri = (a, b, c, t, roof, hus, als, e, w, bid) => {
    const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], ac = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    let n = [ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0]]; const m = Math.hypot(...n) || 1; n = n.map((v) => v / m);
    [a, b, c].forEach((q, i) => { pos.push(...q); nor.push(...n); tone.push(t.r, t.g, t.b); roofA.push(roof); hu.push(hus[i]); along.push(als[i]); eaveA.push(e); warmA.push(w); bidA.push(bid); });
  };
  const quad = (a, b, c, d, t, roof, h4, a4, e, w, bid) => { tri(a, b, c, t, roof, [h4[0], h4[1], h4[2]], [a4[0], a4[1], a4[2]], e, w, bid); tri(a, c, d, t, roof, [h4[0], h4[2], h4[3]], [a4[0], a4[2], a4[3]], e, w, bid); };
  const P3 = (q, y) => { const [u, v] = L(q[0], q[1]); return [u, y, v]; };
  const lmIndex = new Map(T.landmarks.map((l, i) => [l.id, i]));
  const addHouse = (b, bid, warm) => {
    const t = toneOf(b.d), lf = b.lift || 0, y0 = PL + lf, ye = PL + lf + b.eave, yr = PL + lf + b.ridge;
    const B = b.P.map((q) => P3(q, y0)), E = b.P.map((q) => P3(q, ye)), Rr = b.R.map((q) => P3(q, yr));
    const lenOf = (i) => Math.hypot(b.P[(i + 1) % 4][0] - b.P[i][0], b.P[(i + 1) % 4][1] - b.P[i][1]);
    for (let i = 0; i < 4; i++) { const j = (i + 1) % 4, l = lenOf(i); quad(B[i], B[j], E[j], E[i], t, 0, [0, 0, 0, 0], [0, l, l, 0], b.eave, warm, bid); }
    // roof: two slopes (hatching runs down the slope, so its coordinate is along the ridge) and the gable ends
    const ua = (q) => (q[0] - L(...b.c)[0]) * b.ax[0] + (q[2] - L(...b.c)[1]) * b.ax[1];
    quad(E[0], E[1], Rr[1], Rr[0], t, 1, [ua(E[0]), ua(E[1]), ua(Rr[1]), ua(Rr[0])], [0, 0, 0, 0], b.eave, 0, bid);
    quad(E[2], E[3], Rr[0], Rr[1], t, 1, [ua(E[2]), ua(E[3]), ua(Rr[0]), ua(Rr[1])], [0, 0, 0, 0], b.eave, 0, bid);
    tri(E[3], E[0], Rr[0], t, 1, [0, 1, 0.5].map((k) => k * b.Wd), [0, 0, 0], b.eave, 0, bid);
    tri(E[1], E[2], Rr[1], t, 1, [0, 1, 0.5].map((k) => k * b.Wd), [0, 0, 0], b.eave, 0, bid);
    if (b.chimney) {   // the smithy's stone chimney at one end
      const [cu, cv] = L(...b.R[1]), s2 = Math.max(0.6, b.Wd * 0.14), top = yr + 2.2, cs = [[-s2, -s2], [s2, -s2], [s2, s2], [-s2, s2]].map(([a, c]) => [cu + a, cv + c]);
      for (let i = 0; i < 4; i++) { const a = cs[i], c = cs[(i + 1) % 4]; quad([a[0], ye, a[1]], [c[0], ye, c[1]], [c[0], top, c[1]], [a[0], top, a[1]], t, 5, [0, 0, 0, 0], [0, 0, 0, 0], 1, 0, bid); }
      b.chimTop = [cu, top, cv];
    }
  };
  T.landmarks.forEach((l, i) => addHouse(l, i, l.warm ? 1 : 0));
  const nLm = pos.length;
  for (const h of T.houses) addHouse(h, -1, 0);
  const bodyGeo = new THREE.BufferGeometry();
  const A = (arr, n) => new THREE.BufferAttribute(new Float32Array(arr), n);
  bodyGeo.setAttribute('position', A(pos, 3)); bodyGeo.setAttribute('normal', A(nor, 3)); bodyGeo.setAttribute('tone', A(tone, 3)); bodyGeo.setAttribute('roof', A(roofA, 1));
  bodyGeo.setAttribute('hu', A(hu, 1)); bodyGeo.setAttribute('along', A(along, 1)); bodyGeo.setAttribute('eave', A(eaveA, 1)); bodyGeo.setAttribute('warm', A(warmA, 1)); bodyGeo.setAttribute('bid', A(bidA, 1));

  yield;
  // the plinth: the terrace lifted from the sheet, sides flaring out and hatched down the slope
  pos.length = nor.length = tone.length = roofA.length = hu.length = along.length = eaveA.length = warmA.length = bidA.length = 0;
  const ol = T.outline, n = ol.length, paperT = new THREE.Color(PAPER), sideT = new THREE.Color('#c9d8e6');
  let acc = 0;
  const jit = (i, k) => { const x = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return x - Math.floor(x); };
  const ring = (q, i, k, base) => { const f = base + jit(i, k) * 0.035; return [C[0] + (q[0] - C[0]) * f, C[1] + (q[1] - C[1]) * f]; };
  for (let i = 0; i < (T.noPlinth ? 0 : n); i++) {   // a rocky, terraced edge: a broken upper scarp, a ledge, a lower slope
    const a = ol[i], b = ol[(i + 1) % n], i1 = (i + 1) % n, seg = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const hm = (j) => PL * (0.5 + jit(j, 3) * 0.12);
    const a1 = ring(a, i, 1, 1.03), b1 = ring(b, i1, 1, 1.03), a2 = ring(a, i, 2, 1.07), b2 = ring(b, i1, 2, 1.07), a3 = ring(a, i, 4, 1.13), b3 = ring(b, i1, 4, 1.13);
    quad(P3(a1, hm(i)), P3(b1, hm(i1)), P3(b, PL), P3(a, PL), sideT, 1, [acc, acc + seg, acc + seg, acc], [0, 0, 0, 0], 1, 0, -2);
    quad(P3(a2, hm(i) - 0.3), P3(b2, hm(i1) - 0.3), P3(b1, hm(i1)), P3(a1, hm(i)), paperT, 3, [0.5, 0.5, 0.5, 0.5], [0, 0, 0, 0], 1, 0, -2);
    quad(P3(a3, 0), P3(b3, 0), P3(b2, hm(i1) - 0.3), P3(a2, hm(i) - 0.3), sideT, 1, [acc, acc + seg, acc + seg, acc], [0, 0, 0, 0], 1, 0, -2);
    tri(P3(a, PL), P3(b, PL), P3(C, PL), paperT, 3, [0, 0, 1], [0, 0, 0], 1, 0, -2);
    acc += seg;
  }
  for (const b of [...T.landmarks, ...T.houses]) {   // a drift skirt round each house
    const c0 = b.c, out = (q, k) => [c0[0] + (q[0] - c0[0]) * k + Math.sign(q[0] - c0[0]) * 0, c0[1] + (q[1] - c0[1]) * k];
    const k = 1 + 2.2 / Math.max(2, Math.min(b.L, b.Wd));
    for (let i = 0; i < 4; i++) { const a = b.P[i], c = b.P[(i + 1) % 4];
      quad(P3(a, PL + 0.04), P3(c, PL + 0.04), P3(out(c, k), PL + 0.04), P3(out(a, k), PL + 0.04), paperT, 4, [0, 0, 1, 1], [0, 0, 0, 0], 1, 0, -2); }
  }
  for (const w of T.walls || []) for (let i = 1; i < w.length; i++) {   // low dry-stone walls: uneven blocks with drifts
    const a = w[i - 1], b = w[i], h = 0.7 + jit(i, w.length) * 0.6, dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, nx = -dy / l * 0.55, ny = dx / l * 0.55;
    const c4 = [[a[0] + nx, a[1] + ny], [b[0] + nx, b[1] + ny], [b[0] - nx, b[1] - ny], [a[0] - nx, a[1] - ny]];
    for (let k = 0; k < 4; k++) { const p0 = c4[k], p1 = c4[(k + 1) % 4]; quad(P3(p0, PL), P3(p1, PL), P3(p1, PL + h), P3(p0, PL + h), sideT, 5, [0, 0, 0, 0], [0, 0, 0, 0], 1, 0, -2); }
    quad(P3(c4[0], PL + h), P3(c4[1], PL + h), P3(c4[2], PL + h), P3(c4[3], PL + h), sideT, 5, [0, 0, 0, 0], [0, 0, 0, 0], 1, 0, -2);
    const k2 = 2.2; quad(P3(c4[3], PL + 0.03), P3(c4[2], PL + 0.03), P3([b[0] - nx * k2, b[1] - ny * k2], PL + 0.03), P3([a[0] - nx * k2, a[1] - ny * k2], PL + 0.03), paperT, 4, [0, 0, 1, 1], [0, 0, 0, 0], 1, 0, -2);
  }
  const plGeo = new THREE.BufferGeometry();
  plGeo.setAttribute('position', A(pos, 3)); plGeo.setAttribute('normal', A(nor, 3)); plGeo.setAttribute('tone', A(tone, 3)); plGeo.setAttribute('roof', A(roofA, 1));
  plGeo.setAttribute('hu', A(hu, 1)); plGeo.setAttribute('along', A(along, 1)); plGeo.setAttribute('eave', A(eaveA, 1)); plGeo.setAttribute('warm', A(warmA, 1)); plGeo.setAttribute('bid', A(bidA, 1));
  const uniforms = { uD: { value: 300 }, uPaper: { value: new THREE.Color('#2b3b53') }, uGold: { value: gold }, uHot: { value: -9 }, uRise: { value: 1 }, uPL: { value: PL } };
  const mat = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, uniforms, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1, side: THREE.DoubleSide, fog: false });
  const plinth = new THREE.Mesh(plGeo, mat), bodies = new THREE.Mesh(bodyGeo, mat);
  const stoneGeo = (() => { const w = 1.3, h = SH, sh = new THREE.Shape(); sh.moveTo(-w, -h / 2); sh.lineTo(w, -h / 2); sh.lineTo(w * 0.92, h / 2 - w); sh.absarc(0, h / 2 - w, w * 0.92, 0, Math.PI, false); sh.lineTo(-w, -h / 2);
    const g = new THREE.ExtrudeGeometry(sh, { depth: 1, bevelEnabled: true, bevelSize: 0.12, bevelThickness: 0.12, bevelSegments: 1, curveSegments: 10 }); g.translate(0, 0, -0.5); return g; })();
  const stoneM = new THREE.Mesh(stoneGeo, new THREE.MeshBasicMaterial({ color: 0x232c3a }));   // dark dressed stone, no light of its own
  const plaque = new THREE.Mesh(new THREE.BoxGeometry(5, 0.5, 1.8), new THREE.MeshBasicMaterial({ color: 0x3a4a60 }));
  { const [u, v] = L(...T.stone); stoneM.position.set(u, PL + SH / 2, v); scene.add(stoneM); plaque.position.set(u, PL + 0.25, v + 2.2); scene.add(plaque);
    const se = new LineSegmentsGeometry(); se.setPositions(Array.from(new THREE.EdgesGeometry(stoneM.geometry).attributes.position.array));
    const sm = new LineMaterial({ color: bone, linewidth: 1.2, transparent: true, opacity: 0.9 }); lineMats.push(sm); const sl = new LineSegments2(se, sm); sl.position.copy(stoneM.position); scene.add(sl); stoneM.userData.edge = sl; }
  scene.add(plinth, bodies);
  const plinthGroup = new THREE.Group(); scene.add(plinthGroup);

  const fat = (arr, color, width, opacity, order = 3) => {
    const g = new LineSegmentsGeometry(); g.setPositions(arr);
    const m = new LineMaterial({ color, linewidth: width, transparent: true, opacity, depthWrite: false }); lineMats.push(m);
    const l = new LineSegments2(g, m); l.renderOrder = order; scene.add(l); return l;
  };
  const Y = PL + 0.15;
  const path3 = (pts, y) => { const a = []; for (let i = 1; i < pts.length; i++) { const [x0, z0] = L(...pts[i - 1]), [x1, z1] = L(...pts[i]); a.push(x0, y, z0, x1, y, z1); } return a; };
  yield;
  // the story road through the districts in data-flow order, then the streets
  const off = (pts, d) => pts.map(([x, y], i) => { const n = pts[Math.min(pts.length - 1, i + 1)], m = pts[Math.max(0, i - 1)], l = Math.hypot(n[0] - m[0], n[1] - m[1]) || 1; return [x - (n[1] - m[1]) / l * d, y + (n[0] - m[0]) / l * d]; });
  if (T.road?.length > 1) {   // the winding cobbled story road: kerbs and a row of setts
    const wR = T.hwM * 1.35; fat(path3(off(T.road, -wR), Y), bone, 1.3, 0.7, 1); fat(path3(off(T.road, wR), Y), bone, 1.3, 0.7, 1); fat(path3(T.road, Y - 0.05), bone, 9, 0.07, 1);
    const setts = []; let acc = 0; for (let i = 1; i < T.road.length; i++) { const a = T.road[i - 1], b = T.road[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      for (let d = (2.2 - acc % 2.2); d < l; d += 2.2) { const t = d / l, q = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], e = [a[0] + (b[0] - a[0]) * (t + 0.7 / l), a[1] + (b[1] - a[1]) * (t + 0.7 / l)]; setts.push(...path3([q, e], Y)); }
      acc += l; }
    fat(setts, bone, 3, 0.4, 1);
  }
  for (const Y2 of T.yards || []) {   // wattle fences round the farmyards; a closed yard has its gap in the side q1→q0
    const q = Y2.P, lerp = (a, b, f) => [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f], segs = [[q[0], q[3]], [q[3], q[2]], [q[2], q[1]]];
    if (Y2.closed) segs.push([q[1], lerp(q[1], q[0], 0.36)], [lerp(q[1], q[0], 0.64), q[0]]);
    const posts = [], rail = [];
    for (const [a, b] of segs) { const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; rail.push(...path3([a, b], PL + 1.1), ...path3([a, b], PL + 0.6));
      for (let d = 0; d <= l + 0.01; d += 1.4) { const [u, v] = L(...lerp(a, b, Math.min(1, d / l))); posts.push(u, PL, v, u, PL + 1.5, v); } }
    fat(posts, rune, 1, 0.55, 3); fat(rail, rune, 1, 0.5, 3); }
  for (const M of T.markets || []) {   // a trodden market square: paler ground and a dotted edge (its stalls are houses)
    const c = M.P.reduce((a, q) => [a[0] + q[0] / M.P.length, a[1] + q[1] / M.P.length], [0, 0]), tri3 = [];
    for (let i = 0; i < M.P.length; i++) tri3.push(...P3(c, PL + 0.03), ...P3(M.P[(i + 1) % M.P.length], PL + 0.03), ...P3(M.P[i], PL + 0.03));
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(tri3), 3));
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: 0x34445c, side: THREE.DoubleSide, fog: false })); m.renderOrder = 0; scene.add(m);
    const dots = []; for (let i = 0; i < M.P.length; i++) { const a = M.P[i], b = M.P[(i + 1) % M.P.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      for (let d = 0; d < l - 0.6; d += 2) { const f0 = d / l, f1 = Math.min(1, (d + 1) / l); dots.push(...path3([[a[0] + (b[0] - a[0]) * f0, a[1] + (b[1] - a[1]) * f0], [a[0] + (b[0] - a[0]) * f1, a[1] + (b[1] - a[1]) * f1]], PL + 0.08)); } }
    fat(dots, bone, 1, 0.5, 2); }
  for (const pp of T.paths || []) fat(path3(pp, Y), bone, 0.7, 0.2, 1);
  for (const sp of T.spokes || []) fat(path3(sp, Y), bone, 0.7, 0.18, 1);
  for (const st of T.streets) fat(path3(st.pts, Y + 0.05), rune, 0.6, 0.35, 1);
  yield;
  // edges: rune blue, like the portal door; depth-tested, so only visible silhouettes show
  const edges = (g) => Array.from(new THREE.EdgesGeometry(g, 20).attributes.position.array);
  const em = new LineMaterial({ color: rune, linewidth: 1.1, transparent: true, opacity: 0.9, depthWrite: false }); lineMats.push(em);
  const sub = (a, b) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(bodyGeo.attributes.position.array.slice(a, b), 3)); return g; };
  const eg = new LineSegmentsGeometry(); eg.setPositions(edges(sub(0, nLm)));
  const edgeLines = new LineSegments2(eg, em); edgeLines.renderOrder = 3; scene.add(edgeLines);
  yield;
  const eh = new LineSegmentsGeometry(); eh.setPositions(edges(sub(nLm, bodyGeo.attributes.position.array.length)));   // huts: half as bright
  const emH = new LineMaterial({ color: rune, linewidth: 1, transparent: true, opacity: 0.45, depthWrite: false }); lineMats.push(emH);
  const hutLines = new LineSegments2(eh, emH); hutLines.renderOrder = 3; scene.add(hutLines);
  yield;
  // the palisade on the terrace edge, broken at the gates
  if (!T.noRing) { const posts = [], rail = []; const gate = (i) => T.gates.some((g) => Math.abs(((i - g + 144) % n) - n / 2) > n / 2 - 1);
    const ph = T.fence ? 1.6 : 3.4, rh = T.fence ? 1.1 : 2.6;   // a hamlet: a low wattle fence, not a palisade
    for (let i = 0; i < n; i++) { if (gate(i)) continue; const [u, v] = L(...ol[i]); posts.push(u, PL, v, u, PL + ph, v);
      const [u2, v2] = L(...ol[(i + 1) % n]); if (!gate(i + 1)) { rail.push(u, PL + rh, v, u2, PL + rh, v2); if (T.fence) rail.push(u, PL + rh * 0.55, v, u2, PL + rh * 0.55, v2); } }
    fat(posts, T.fence ? rune : bone, 1, 0.75, 3); fat(rail, T.fence ? rune : bone, 1, 0.6, 3); }
  yield;
  // the hovered landmark and its streets, in gold
  let hotStreets = null, hotId = null;
  const setHot = (id) => {
    if (id === hotId) return; hotId = id;
    if (hotStreets) { scene.remove(hotStreets); hotStreets.geometry.dispose(); hotStreets = null; }
    uniforms.uHot.value = id != null && lmIndex.has(id) ? lmIndex.get(id) : -9;
    if (id && lmIndex.has(id)) { const a = []; for (const st of T.streets) if (st.e.from === id || st.e.to === id) a.push(...path3(st.pts, Y + 0.1)); hotStreets = fat(a, gold, 2.2, 0.95, 4); }
  };

  yield;
  // life: slow lights along the streets (data-flow direction), thin smoke over warm roofs, sparse snow
  const dot = (() => { const c = document.createElement('canvas'); c.width = c.height = 32; const g = c.getContext('2d'), gr = g.createRadialGradient(16, 16, 0, 16, 16, 16);
    gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.4, 'rgba(255,255,255,.5)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 32, 32); return new THREE.CanvasTexture(c); })();
  const pts = (N, size, color, opacity, additive = true, atten = false) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(N * 3), 3));
    const m = new THREE.PointsMaterial({ size, map: dot, vertexColors: true, transparent: true, opacity, depthWrite: false, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending, sizeAttenuation: atten }); m.color = color;
    const o = new THREE.Points(g, m); o.renderOrder = 5; o.frustumCulled = false; scene.add(o); return o; };
  const streetLen = T.streets.map((st) => { const sp = st.pts.map((q) => L(...q)), len = [0]; for (let i = 1; i < sp.length; i++) len.push(len[i - 1] + Math.hypot(sp[i][0] - sp[i - 1][0], sp[i][1] - sp[i - 1][1])); return { sp, len, st }; });
  const sparks = pts(streetLen.length * 2, 5, new THREE.Color(1, 1, 1), 1);
  yield;
  // smoke rises only from real sources: the smithies' chimneys and the hall's smoke hole in the middle of its ridge
  const smokers = [...T.landmarks.filter((l) => l.chimTop).map((l) => ({ p: l.chimTop })), ...T.landmarks.filter((l) => l.hall).map((l) => { const [u0, v0] = L(...l.R[0]), [u1, v1] = L(...l.R[1]); return { p: [(u0 + u1) / 2, PL + (l.lift || 0) + l.ridge, (v0 + v1) / 2] }; })].slice(0, Q.smoke ? 5 : 0), NS = 22;
  const smoke = pts(Math.max(1, smokers.length * NS), 11, new THREE.Color(1, 1, 1), 0.5, false);
  const NSN = Math.max(1, Q.snow), snow = pts(NSN, 3, new THREE.Color(1, 1, 1), 0.7, false);
  const fireGlow = pts(1, 46, new THREE.Color(1, 1, 1), 1), NE = 18, embers = pts(NE, 4, new THREE.Color(1, 1, 1), 1);
  { const [u, v] = L(...T.fire); fireGlow.geometry.attributes.position.array.set([u, PL + 1, v]); fireGlow.geometry.attributes.color.array.set([1, 0.55, 0.22]); }
  const rnd = (i) => { const x = Math.sin(i * 127.1) * 43758.5453; return x - Math.floor(x); };
  const R0 = RT * 1.4;
  function life(now, reduced, hot) {
    const t = now / 1000;
    { const P = sparks.geometry.attributes.position.array, Cc = sparks.geometry.attributes.color.array; let k = 0;
      for (const S of streetLen) for (const ph of [0, 0.5]) {
        const on = hot && (S.st.e.from === hot || S.st.e.to === hot), L2 = S.len[S.len.length - 1] || 1, d = (((t / (L2 / 9)) + ph + S.st.k * 0.13) % 1) * L2;
        let i = 1; while (i < S.len.length - 1 && S.len[i] < d) i++; const f = (d - S.len[i - 1]) / ((S.len[i] - S.len[i - 1]) || 1), a = S.sp[i - 1], b = S.sp[i] || a;
        P[k * 3] = a[0] + (b[0] - a[0]) * f; P[k * 3 + 1] = Y + 0.6; P[k * 3 + 2] = a[1] + (b[1] - a[1]) * f;
        const c = on ? [1, 0.77, 0.42] : [0.55, 0.38, 0.18]; Cc[k * 3] = c[0]; Cc[k * 3 + 1] = c[1]; Cc[k * 3 + 2] = c[2]; k++; }
      sparks.geometry.attributes.position.needsUpdate = sparks.geometry.attributes.color.needsUpdate = true; }
    { const P = smoke.geometry.attributes.position.array, Cc = smoke.geometry.attributes.color.array;
      smokers.forEach((sm, si) => { const [u, y0, v] = sm.p; for (let j = 0; j < NS; j++) { const k = si * NS + j, ph = ((t * 0.16 + j / NS + si * 0.3) % 1);
        P[k * 3] = u + ph * ph * 5 + Math.sin(ph * 6 + t * 0.8) * 0.4 * ph; P[k * 3 + 1] = PL + (y0 - PL) * uniforms.uRise.value + ph * 9; P[k * 3 + 2] = v - ph * ph * 2;
        const a = (1 - ph) * (1 - ph) * Math.min(1, ph * 8) * 0.16; Cc[k * 3] = Cc[k * 3 + 1] = a * 0.9; Cc[k * 3 + 2] = a; } });
      smoke.geometry.attributes.position.needsUpdate = smoke.geometry.attributes.color.needsUpdate = true; }
    { const P = snow.geometry.attributes.position.array, Cc = snow.geometry.attributes.color.array;
      for (let i = 0; i < NSN; i++) { const ph = (rnd(i) + t * (0.03 + rnd(i + 9) * 0.02)) % 1;
        P[i * 3] = L(...C)[0] + (rnd(i + 1) - 0.5) * 2 * R0 + Math.sin(t * 0.5 + i) * 2; P[i * 3 + 1] = (1 - ph) * 90; P[i * 3 + 2] = L(...C)[1] + (rnd(i + 2) - 0.5) * 2 * R0;
        Cc[i * 3] = Cc[i * 3 + 1] = Cc[i * 3 + 2] = 0.85; }
      snow.geometry.attributes.position.needsUpdate = snow.geometry.attributes.color.needsUpdate = true; }
    { const [u, v] = L(...T.fire), P = embers.geometry.attributes.position.array, Cc = embers.geometry.attributes.color.array;
      for (let i = 0; i < NE; i++) { const ph = (t * 0.35 + i / NE) % 1; P[i * 3] = u + Math.sin(i * 3.1 + t) * 0.8 * ph; P[i * 3 + 1] = PL + 0.6 + ph * 10; P[i * 3 + 2] = v + Math.cos(i * 2.3 + t) * 0.8 * ph;
        const a = (1 - ph); Cc[i * 3] = a; Cc[i * 3 + 1] = a * 0.6; Cc[i * 3 + 2] = a * 0.25; }
      embers.geometry.attributes.position.needsUpdate = embers.geometry.attributes.color.needsUpdate = true;
      const fl = 0.85 + 0.15 * Math.sin(t * 7.3) * Math.sin(t * 3.1); fireGlow.material.opacity = reduced ? 0.9 : fl; }
    sparks.visible = !reduced && Q.sparks; smoke.visible = !reduced && Q.smoke; snow.visible = !reduced && Q.snow > 0; embers.visible = !reduced && Q.embers;
  }

  yield;
  // ---- round 9 scenery ----
  const darkM = new THREE.MeshBasicMaterial({ color: 0x24324a }), woodM = new THREE.MeshBasicMaterial({ color: 0x3e4652 });
  const edgeOf = (geo, mesh, color = bone, op = 0.85) => { const g = new LineSegmentsGeometry(); g.setPositions(Array.from(new THREE.EdgesGeometry(geo).attributes.position.array));
    const m = new LineMaterial({ color, linewidth: 1, transparent: true, opacity: op }); lineMats.push(m); const l = new LineSegments2(g, m); l.position.copy(mesh.position); l.rotation.copy(mesh.rotation); l.scale.copy(mesh.scale); scene.add(l); return l; };
  const box = (w, h, d, x, y, z, mat = darkM, rotY = 0) => { const g = new THREE.BoxGeometry(w, h, d), m = new THREE.Mesh(g, mat); m.position.set(x, y, z); m.rotation.y = rotY; scene.add(m); m.userData.edge = edgeOf(g, m); return m; };
  const riseObjs = [];
  yield;
  // gates: two small towers and a crossbeam, a torch on each tower
  const torchPos = [];
  for (const g of T.gates) { const a = ol[(g + n - 1) % n], b = ol[(g + 1) % n];
    if (T.fence) { for (const q of [a, b]) { const [u, v] = L(...q); riseObjs.push(box(0.5, 2.4, 0.5, u, PL + 1.2, v)); } continue; }   // a hamlet's gate: two posts
    for (const q of [a, b]) { const [u, v] = L(...q); riseObjs.push(box(2.2, 7, 2.2, u, PL + 3.5, v)); torchPos.push([u, PL + 7.6, v]); }
    const [u0, v0] = L(...a), [u1, v1] = L(...b), mx = (u0 + u1) / 2, mz = (v0 + v1) / 2, len = Math.hypot(u1 - u0, v1 - v0);
    riseObjs.push(box(len, 0.8, 0.8, mx, PL + 6.2, mz, darkM, -Math.atan2(v1 - v0, u1 - u0))); }
  const torches = pts(Math.max(1, torchPos.length), 18, new THREE.Color(1, 1, 1), 1); torches.geometry.attributes.position.array.set(torchPos.flat());
  { const c = torches.geometry.attributes.color.array; for (let i = 0; i < torchPos.length; i++) c.set([1, 0.62, 0.28], i * 3); }
  yield;
  // the shore: a jetty on posts, boats, drying racks
  if (T.shore) { const S2 = T.shore, [ua, va] = L(...S2.a), [ub, vb] = L(...S2.b), ang = -Math.atan2(vb - va, ub - ua), len = Math.hypot(ub - ua, vb - va);
    box(len, 0.4, S2.w * 2, (ua + ub) / 2, 1.6, (va + vb) / 2, woodM, ang);
    const posts = []; for (let k = 0; k <= len; k += 4) { const t2 = k / len, x = ua + (ub - ua) * t2, z = va + (vb - va) * t2; for (const sg of [-1, 1]) posts.push(x - S2.pr[1] * 0, 0, z, x, 1.6, z); }
    fat(posts.map((v2, i) => v2), bone, 1, 0.6, 3);
    for (const bt of S2.boats) { const [u, v] = L(...bt.c), sh = new THREE.Shape(); sh.moveTo(-bt.L / 2, 0); sh.quadraticCurveTo(0, bt.W, bt.L / 2, 0); sh.quadraticCurveTo(0, -bt.W, -bt.L / 2, 0);
      const g = new THREE.ExtrudeGeometry(sh, { depth: 0.9, bevelEnabled: false }).rotateX(-Math.PI / 2), m = new THREE.Mesh(g, woodM); m.position.set(u, 0.3, v); m.rotation.y = -Math.atan2(bt.ax[1], bt.ax[0]); scene.add(m); edgeOf(g, m); }
    const rk = []; for (const [p0, p1] of S2.racks) { const [u0, v0] = L(...p0), [u1, v1] = L(...p1); rk.push(u0, PL, v0, u0, PL + 2.4, v0, u1, PL, v1, u1, PL + 2.4, v1, u0, PL + 2.4, v0, u1, PL + 2.4, v1);
      for (let k = 1; k < 6; k++) { const t2 = k / 6, x = u0 + (u1 - u0) * t2, z = v0 + (v1 - v0) * t2; rk.push(x, PL + 2.4, z, x, PL + 1.5, z); } }
    riseObjs.push(fat(rk, bone, 1, 0.7, 3)); }
  yield;
  // spruces in groves and boulders outside the palisade
  if (T.trees?.length) { const parts = [];
    for (const [r0, y0, h0] of [[1, 0, 2.4], [0.75, 1.1, 2], [0.45, 2.1, 1.6]]) { const g = new THREE.ConeGeometry(r0, h0, 6); g.translate(0, y0 + h0 / 2, 0);
      const c = new Float32Array(g.attributes.position.count * 3); for (let i = 0; i < c.length / 3; i++) { const y = g.attributes.position.getY(i), top = r0 < 0.5 && y > y0 + h0 * 0.7; c.set(top ? [0.88, 0.92, 0.96] : [0.1, 0.15, 0.2], i * 3); }
      g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.deleteAttribute('uv'); g.deleteAttribute('normal'); parts.push(g); }
    const tg = mergeGeometries(parts), im = new THREE.InstancedMesh(tg, new THREE.MeshBasicMaterial({ vertexColors: true, fog: false }), T.trees.length), mm = new THREE.Matrix4();
    const te = Array.from(new THREE.EdgesGeometry(tg, 1).attributes.position.array), all = [], vv = new THREE.Vector3();
    T.trees.forEach((tr, i) => { const [u, v] = L(...tr.c), k = tr.h / 3.7; mm.makeScale(k, k, k).setPosition(u, 0, v); im.setMatrixAt(i, mm);
      for (let q = 0; q < te.length; q += 3) { vv.set(te[q], te[q + 1], te[q + 2]).applyMatrix4(mm); all.push(vv.x, vv.y, vv.z); } });
    scene.add(im); fat(all, rune, 0.7, 0.35, 3); }
  if (T.rocks?.length) {   // boulders: faceted dark stones, their facet edges engraved in bone (no pale blob)
    const g = new THREE.DodecahedronGeometry(1, 0); { const P = g.attributes.position; for (let i = 0; i < P.count; i++) { const k = 0.82 + 0.3 * Math.abs(Math.sin(i * 7.31 + P.getX(i) * 3)); P.setXYZ(i, P.getX(i) * k, Math.max(-0.2, P.getY(i)) * k, P.getZ(i) * k); } g.computeVertexNormals(); }
    const im = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ color: 0x1c2533 }), T.rocks.length), mm = new THREE.Matrix4(), ro = new THREE.Matrix4(), vv = new THREE.Vector3();
    const re = Array.from(new THREE.EdgesGeometry(g, 25).attributes.position.array), all = [];
    T.rocks.forEach((r, i) => { const [u, v] = L(...r.c); ro.makeRotationY(i * 2.39); mm.makeScale(r.r, r.r * 0.62, r.r).premultiply(ro).setPosition(u, r.r * 0.22, v); im.setMatrixAt(i, mm);
      for (let q = 0; q < re.length; q += 3) { vv.set(re[q], re[q + 1], re[q + 2]).applyMatrix4(mm); all.push(vv.x, vv.y, vv.z); } });
    scene.add(im); fat(all, bone, 0.6, 0.32, 3); }
  yield;
  // haystacks on the hay meadows round the settlement (generator r15: F.stacks): small straw cones with a snow cap
  { const st = []; for (const F of T.island?.farmland || []) for (const q of F.stacks || []) st.push(q);
    if (st.length) { const g = new THREE.ConeGeometry(1.05, 1.9, 7); g.translate(0, 0.95, 0); const c = new Float32Array(g.attributes.position.count * 3);
      for (let i = 0; i < c.length / 3; i++) c.set(g.attributes.position.getY(i) > 1.55 ? [0.9, 0.93, 0.96] : [0.52, 0.45, 0.3], i * 3);
      g.setAttribute('color', new THREE.BufferAttribute(c, 3));
      const im = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, fog: false }), st.length), mm = new THREE.Matrix4(), vv = new THREE.Vector3(), ge = Array.from(new THREE.EdgesGeometry(g, 20).attributes.position.array), all = [];
      st.forEach((q, i) => { const [u, v] = L(...q); mm.makeRotationY(i * 1.7).setPosition(u, 0, v); im.setMatrixAt(i, mm); for (let k = 0; k < ge.length; k += 3) { vv.set(ge[k], ge[k + 1], ge[k + 2]).applyMatrix4(mm); all.push(vv.x, vv.y, vv.z); } });
      scene.add(im); fat(all, bone, 0.7, 0.45, 3); } }
  yield;
  // a white snow ridge on every roof; stilts under the storehouses; warm light pools in front of lit doors
  { const rd = [], st = [];
    for (const b of [...T.landmarks, ...T.houses]) { if (b.tower) continue; const lf = b.lift || 0, [u0, v0] = L(...b.R[0]), [u1, v1] = L(...b.R[1]); rd.push(u0, PL + lf + b.ridge + 0.05, v0, u1, PL + lf + b.ridge + 0.05, v1);
      if (lf) for (const q of b.P) { const [u, v] = L(...q); st.push(u, PL, v, u, PL + lf, v); } }
    riseObjs.push(fat(rd, new THREE.Color('#f4f8fc'), 2.4, 0.95, 4)); if (st.length) riseObjs.push(fat(st, bone, 1.2, 0.8, 3)); }
  yield;
  // faces with their own parts: mill sails on a gable, market awnings along a long side, a boathouse slipway
  { const sails = [], awn = [], slip = [];
    for (const b of [...T.landmarks, ...T.houses]) {
      const lf = b.lift || 0, pr = [-b.ax[1], b.ax[0]], at = (u, v) => L(b.c[0] + b.ax[0] * u + pr[0] * v, b.c[1] + b.ax[1] * u + pr[1] * v);
      if (b.kind === 'mill') { const [hx, hz] = at(b.L / 2 + 0.4, 0), hy = PL + lf + b.eave + (b.ridge - b.eave) * 0.6, r = b.Wd * 0.9;
        for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2 + 0.4, dv = Math.cos(a) * r, dy = Math.sin(a) * r;
          sails.push(hx, hy, hz, hx + pr[0] * dv, hy + dy, hz + pr[1] * dv);
          for (const f of [0.45, 0.75, 1]) { const w = 0.5; sails.push(hx + pr[0] * dv * f - pr[0] * Math.sin(a) * w, hy + dy * f + Math.cos(a) * w, hz + pr[1] * dv * f - pr[1] * Math.sin(a) * w, hx + pr[0] * dv * f, hy + dy * f, hz + pr[1] * dv * f); } } }
      if (b.kind === 'market') { const y0 = PL + lf + b.eave * 0.95, y1 = PL + lf + b.eave * 0.45;
        for (let u = -b.L / 2 + 0.6; u <= b.L / 2 - 0.6; u += 0.9) { const [x0, z0] = at(u, b.Wd / 2), [x1, z1] = at(u, b.Wd / 2 + b.Wd * 0.45); awn.push(x0, y0, z0, x1, y1, z1); }
        const [a0, c0] = at(-b.L / 2 + 0.6, b.Wd / 2 + b.Wd * 0.45), [a1, c1] = at(b.L / 2 - 0.6, b.Wd / 2 + b.Wd * 0.45); awn.push(a0, y1, c0, a1, y1, c1); }
      if (b.kind === 'boathouse') { for (const v of [-b.Wd * 0.25, b.Wd * 0.25]) { const [x0, z0] = at(b.L / 2, v), [x1, z1] = at(b.L / 2 + 7, v); slip.push(x0, PL + lf, z0, x1, Math.max(0.2, PL + lf - 3), z1); }
        for (let u = 0.5; u < 7; u += 1.2) { const [x0, z0] = at(b.L / 2 + u, -b.Wd * 0.3), [x1, z1] = at(b.L / 2 + u, b.Wd * 0.3), y = PL + lf - 3 * (u / 7); slip.push(x0, Math.max(0.2, y), z0, x1, Math.max(0.2, y), z1); } }
    }
    if (sails.length) riseObjs.push(fat(sails, bone, 1.2, 0.85, 4));
    if (awn.length) riseObjs.push(fat(awn, gold, 1, 0.55, 4));
    if (slip.length) fat(slip, bone, 1, 0.6, 3); }
  yield;
  // the project's own sign (T.signature): pylons with sagging wires, a ditch and a bridge, standing stones, mill sails, a post
  const G = T.signature;
  if (G) {
    const line = [], lit = [];
    if (G.kind === 'pylons') {
      const tops = G.pts.map((q) => { const [u, v] = L(...q); return [u, PL + G.h, v]; });
      G.pts.forEach((q, i) => { const [u, v] = L(...q), w = G.h * 0.18, h = G.h, nb = G.pts[Math.min(G.pts.length - 1, i + 1)], pb = G.pts[Math.max(0, i - 1)], dx = nb[0] - pb[0], dz = nb[1] - pb[1], dl = Math.hypot(dx, dz) || 1, nx = -dz / dl, nz = dx / dl;
        for (const [a0, a1] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) line.push(u + a0 * w * 0.7, PL, v + a1 * w * 0.7, u, PL + h, v);   // the lattice legs
        for (const f of [0.35, 0.65]) line.push(u - nx * w * (1 - f) * 0.7, PL + h * f, v - nz * w * (1 - f) * 0.7, u + nx * w * (1 - f) * 0.7, PL + h * f, v + nz * w * (1 - f) * 0.7);
        line.push(u - nx * w * 1.6, PL + h * 0.88, v - nz * w * 1.6, u + nx * w * 1.6, PL + h * 0.88, v + nz * w * 1.6);   // the cross-arm
        G['_n' + i] = [nx, nz, w]; });
      for (let i = 1; i < G.pts.length; i++) for (const k of [-1, 1]) { const [u0, v0] = L(...G.pts[i - 1]), [u1, v1] = L(...G.pts[i]), [nx, nz, w] = G['_n' + i];
        let px = u0 + nx * w * 1.5 * k, py = PL + G.h * 0.86, pz = v0 + nz * w * 1.5 * k;
        for (let t = 1; t <= 8; t++) { const f = t / 8, x = u0 + (u1 - u0) * f + nx * w * 1.5 * k, z = v0 + (v1 - v0) * f + nz * w * 1.5 * k, y = PL + G.h * 0.86 - Math.sin(f * Math.PI) * G.h * 0.18; lit.push(px, py, pz, x, y, z); px = x; py = y; pz = z; } }
      void tops;
    }
    if (G.kind === 'bridge') {
      for (let i = 1; i < G.ditch.length; i++) { const [u0, v0] = L(...G.ditch[i - 1]), [u1, v1] = L(...G.ditch[i]); lit.push(u0, PL + 0.08, v0, u1, PL + 0.08, v1); }
      const [A, B] = G.deck, [ua, va] = L(...A), [ub, vb] = L(...B), dx = ub - ua, dz = vb - va, dl = Math.hypot(dx, dz) || 1, nx = -dz / dl * G.dw, nz = dx / dl * G.dw, y = PL + 1.2;
      const deck = new THREE.Mesh(new THREE.BoxGeometry(dl, 0.35, G.dw * 2), woodM); deck.position.set((ua + ub) / 2, y, (va + vb) / 2); deck.rotation.y = -Math.atan2(dz, dx); scene.add(deck); deck.userData.edge = edgeOf(deck.geometry, deck); riseObjs.push(deck);
      for (const k of [-1, 1]) { line.push(ua + nx * k, y + 1.1, va + nz * k, ub + nx * k, y + 1.1, vb + nz * k); for (let f = 0; f <= 1.001; f += 0.25) line.push(ua + dx * f + nx * k, y, va + dz * f + nz * k, ua + dx * f + nx * k, y + 1.1, va + dz * f + nz * k); }
    }
    if (G.kind === 'stones') for (const st of G.stones) { const [u, v] = L(...st.c), m = box(st.w, st.h, st.w * 0.45, u, PL + st.h / 2, v, new THREE.MeshBasicMaterial({ color: 0x4a5a70 }), -st.a); riseObjs.push(m); }
    if (G.kind === 'sails') { const [hx, hz] = L(...G.c), hy = PL + G.hub, pr = [-G.ax[1], G.ax[0]], r = G.r;
      for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2 + 0.6, dv = Math.cos(a) * r, dy = Math.sin(a) * r, ex = hx + pr[0] * dv, ey = hy + dy, ez = hz + pr[1] * dv;
        line.push(hx, hy, hz, ex, ey, ez); const sw = [-Math.sin(a), Math.cos(a)];   // the lattice frame of each sail
        for (const f of [0.3, 0.55, 0.8, 1]) { const bx = hx + pr[0] * dv * f, by = hy + dy * f, bz = hz + pr[1] * dv * f; line.push(bx, by, bz, bx + pr[0] * sw[0] * r * 0.22, by + sw[1] * r * 0.22, bz + pr[1] * sw[0] * r * 0.22); }
        line.push(hx + pr[0] * dv * 0.3 + pr[0] * sw[0] * r * 0.22, hy + dy * 0.3 + sw[1] * r * 0.22, hz + pr[1] * dv * 0.3 + pr[1] * sw[0] * r * 0.22, ex + pr[0] * sw[0] * r * 0.22, ey + sw[1] * r * 0.22, ez + pr[1] * sw[0] * r * 0.22); } }
    if (G.kind === 'post') { const [r0, r1] = G.rail.map((q) => L(...q)), [su, sv] = L(...G.sign);
      line.push(r0[0], PL + 1.1, r0[1], r1[0], PL + 1.1, r1[1], r0[0], PL, r0[1], r0[0], PL + 1.1, r0[1], r1[0], PL, r1[1], r1[0], PL + 1.1, r1[1]);
      line.push(su, PL, sv, su, PL + 4, sv, su, PL + 3.4, sv, su + 2, PL + 3.4, sv, su, PL + 2.6, sv, su - 1.6, PL + 2.6, sv);
      const lan = pts(1, 16, new THREE.Color(1, 1, 1), 1); lan.geometry.attributes.position.array.set([su + 2, PL + 3.1, sv]); lan.geometry.attributes.color.array.set([1, 0.62, 0.28]); }
    if (line.length) riseObjs.push(fat(line, bone, 1.1, 0.9, 4));
    if (lit.length) riseObjs.push(fat(lit, rune, G.kind === 'bridge' ? 3 : 1, G.kind === 'bridge' ? 0.55 : 0.8, 4));
  }
  yield;
  // the sign's own warm light (generator: signature.glow, glowH) — a soft point, not a lamp model
  if (G?.glow) { const gp = pts(1, 34, new THREE.Color(1, 1, 1), 0.9); const [u, v] = L(...G.glow); gp.geometry.attributes.position.array.set([u, PL + (G.glowH || 1), v]); gp.geometry.attributes.color.array.set([1, 0.6, 0.26]); gp.userData.glowH = G.glowH || 1; riseObjs.push(gp); }
  const warmB = T.landmarks.filter((l) => l.warm && l.door);
  const pools = pts(warmB.length, 12, new THREE.Color(1, 1, 1), 0.5, true, true);
  { const P = pools.geometry.attributes.position.array, c = pools.geometry.attributes.color.array;
    warmB.forEach((l, i) => { const [u, v] = L(...l.door); P.set([u, PL + 0.1, v], i * 3); c.set(l.kind === 'smithy' ? [1, 0.45, 0.15] : [0.85, 0.5, 0.22], i * 3); }); }
  const scenery = [torches, pools];

  yield; sceneReal.add(group);
  let W = 1, H = 1, visible = false, lifeDone = false, lastT = 0;
  const v3 = new THREE.Vector3(), ray = new THREE.Raycaster();
  function render(o) {
    const { view, area, s, hot, now } = o;
    if (shared) { W = area.w; H = area.h; }
    else if (W !== area.w || H !== area.h) { W = area.w; H = area.h; const dpr = Math.min(Q.dpr, devicePixelRatio || 1); renderer.setPixelRatio(dpr); renderer.setSize(W, H, false);
      canvas.style.width = labels.style.width = W + 'px'; canvas.style.height = labels.style.height = H + 'px'; labels.width = W * dpr; labels.height = H * dpr;
      camera.aspect = W / H; camera.updateProjectionMatrix(); }
    const t = tiltAt(s) * (o.tiltK ?? 1), pitch = t * PITCH, bear = t * BEAR, D = (H / 2) / Math.tan((FOV / 2) * Math.PI / 180) / s;
    if (!shared) {
      for (const m of lineMats) m.resolution.set(W, H);
      host.style.transform = `translate(${area.x}px, ${area.y}px)`;
      const [tx, tz] = L(view.cx, view.cy);
      camera.position.set(tx + D * Math.sin(bear) * Math.sin(pitch), D * Math.cos(pitch), tz + D * Math.cos(bear) * Math.sin(pitch));
      camera.up.set(-Math.sin(bear), 0, -Math.cos(bear)); camera.lookAt(tx, 0, tz);
      scene.fog.near = D * 1.15; scene.fog.far = D * 1.15 + Lg * 0.9;
    }
    uniforms.uRise.value = Math.max(0.001, t); uniforms.uD.value = D;
    plinth.scale.y = bodies.scale.y = 1; stoneM.scale.y = stoneM.userData.edge.scale.y = Math.max(0.01, t); stoneM.position.y = stoneM.userData.edge.position.y = PL + SH / 2 * t;
    ground.material.color.setScalar(1 - 0.2 * t);
    setHot(hot && !hot.startsWith('sign:') ? hot : null);
    const anim = !o.reduced && o.animate !== false && (Q.snow > 0 || Q.smoke || Q.sparks || Q.embers);
    if (anim || !lifeDone) { life(now, o.reduced, hotId); lifeDone = true; }
    // edges follow the rise (cheap: scale the line object about the plinth top)
    edgeLines.position.y = hutLines.position.y = PL * (1 - t); edgeLines.scale.y = hutLines.scale.y = t;
    for (const o of riseObjs) { if (!o.userData.y0) { o.userData.y0 = o.position.y || 0.0001; o.userData.s0 = o.scale.y; }
      if (o.isLineSegments2) { o.position.y = PL * (1 - t); o.scale.y = Math.max(0.001, t); } else { o.position.y = PL + (o.userData.y0 - PL) * t; o.scale.y = Math.max(0.001, t) * o.userData.s0; const e = o.userData.edge; if (e) { e.position.y = o.position.y; e.scale.y = o.scale.y; } } }
    if (!shared) { renderer.render(sceneReal, camera); drawLabels(t, hot, area); }
    lastT = t;
    return anim;   // ambient life wants more frames (the caller throttles them to ~30 fps and stops them when idle)
  }
  // labels: on a short post from their own roof; hidden when another building stands in front
  function drawLabels(t, hot, area, sharedBoxes) {
    const dpr = labels.width / W; lctx.setTransform(dpr, 0, 0, dpr, 0, 0); if (!sharedBoxes) lctx.clearRect(0, 0, W, H);
    const proj = (x, y, z) => { v3.set(x, y, z).project(camera); return [(v3.x + 1) / 2 * W, (1 - v3.y) / 2 * H, v3.z]; };
    T.hits = [];
    const boxes = sharedBoxes || [], free = (b) => !boxes.some((q) => b[0] < q[2] && b[2] > q[0] && b[1] < q[3] && b[3] > q[1]);
    lctx.lineJoin = 'round'; lctx.textAlign = 'center';
    const halo = (s, x, y) => { lctx.strokeStyle = 'rgba(10,15,23,0.92)'; lctx.lineWidth = 3.2; lctx.strokeText(s, x, y); lctx.fillText(s, x, y); };
    const yOf = (b, h) => PL + ((b.lift || 0) + h) * t;
    for (const l of T.landmarks) {
      const ps = [...l.P.map((q) => { const [u, v] = L(...q); return proj(u, PL, v); }), ...l.R.map((q) => { const [u, v] = L(...q); return proj(u, yOf(l, l.ridge), v); }),
        ...l.P.map((q) => { const [u, v] = L(...q); return proj(u, yOf(l, l.eave), v); })];
      T.hits.push({ type: 'lm', id: l.id, poly: hull2(ps).map(([x, y]) => [x + area.x, y + area.y]) });
    }
    bodies.updateMatrixWorld(true);
    // occlusion: a ray from the camera against each building's box (cheap slabs; a gabled roof counts as its box)
    const cp = camera.position, hidden = (wx, wy, wz) => { const dx = wx - cp.x, dy = wy - cp.y, dz = wz - cp.z, d = Math.hypot(dx, dy, dz); return occluded(cp.x, cp.y, cp.z, dx / d, dy / d, dz / d, d - 1.2); };
    const card = window.__cardBox && [window.__cardBox[0] - area.x, window.__cardBox[1] - area.y, window.__cardBox[2] - area.x, window.__cardBox[3] - area.y];
    if (card) boxes.push(card);
    if (hot) { const hh = T.hits.find((q) => q.id === hot); if (hh) { const xs = hh.poly.map((q) => q[0] - area.x), ys = hh.poly.map((q) => q[1] - area.y); boxes.push([Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]); } }
    { const [u, v] = L(...T.stone), [x, y, z] = proj(u, PL + SH * t, v), pq = proj(u, PL + 0.5, v + 2.2);   // the runestone's plain numbers, on a post
      if (z < 1) { lctx.font = '500 12.5px "Alegreya SC", Georgia, serif'; const base = pq, sl = wrapLine(lctx, T.stoneText, 360), tw = Math.max(...sl.map((l) => mw(lctx, l))), ly = base[1] + 13, b = [base[0] - tw / 2 - 8, ly - 15, base[0] + tw / 2 + 8, ly + 7 + (sl.length - 1) * 16];
        if (free(b)) { boxes.push(b); lctx.strokeStyle = 'rgba(236,230,218,.65)'; lctx.lineWidth = 1; lctx.fillStyle = 'rgba(20,28,40,.92)'; const ph2 = 18 + (sl.length - 1) * 16; lctx.fillRect(base[0] - tw / 2 - 6, ly - 13, tw + 12, ph2); lctx.strokeStyle = 'rgba(236,230,218,.7)'; lctx.lineWidth = 1; lctx.strokeRect(base[0] - tw / 2 - 6, ly - 13, tw + 12, ph2); lctx.fillStyle = '#ece6da'; sl.forEach((l, i) => lctx.fillText(l, base[0], ly + i * 16)); } } }
    if (T.shore?.text) { const [u, v] = L(...T.shore.sign), [x, y, z] = proj(u, PL + 2, v);
      if (z < 1) { lctx.font = 'italic 500 14px Cormorant, Georgia, serif'; const tw = mw(lctx, T.shore.text), b = [x - tw / 2 - 4, y - 14, x + tw / 2 + 4, y + 4];
        if (free(b)) { boxes.push(b); lctx.fillStyle = '#ffc46b'; halo(T.shore.text, x, y); } } }
    const gateWords = (q, text) => { if (!q || !text) return; const [u, v] = L(...q), [x, y, z] = proj(u, PL + 3.4, v); if (z >= 1) return;
      lctx.font = 'italic 500 14px Cormorant, Georgia, serif'; const lines = wrapLine(lctx, text, 300), tw = Math.max(...lines.map((l) => mw(lctx, l))), ly = y - 14 - (lines.length - 1) * 15;
      const b = [x - tw / 2 - 4, ly - 13, x + tw / 2 + 4, y - 10]; if (!free(b)) return; boxes.push(b); lctx.fillStyle = '#ffc46b'; lines.forEach((l, i) => halo(l, x, ly + i * 15)); };
    gateWords(T.gateIn, T.gateText); gateWords(T.gateOut, T.gateOutText);
    const full = (q, short, long, y = 3.4) => { if (!q || !long || long === short) return; const [u, v] = L(...q), [x, yy, z] = proj(u, PL + y, v); if (z >= 1) return;
      T.hits.push({ type: 'sign', name: short || long, why: long, box: [x - 60 + area.x, yy - 40 + area.y, x + 60 + area.x, yy + 6 + area.y] }); };
    if (G?.hover && G.glow) { const [u, v] = L(...G.glow), [x, yy, z] = proj(u, PL + (G.glowH || 1) * t, v);   // the sign under the hand tells what it is
      if (z < 1) T.hits.push({ type: 'sign', name: G.hover, why: '', box: [x - 22 + area.x, yy - 26 + area.y, x + 22 + area.x, yy + 14 + area.y] }); }
    full(T.gateIn, T.gateText, T.gateTextFull); full(T.gateOut, T.gateOutText, T.gateOutTextFull); full(T.stone, T.stoneText, T.stoneFull, SH * 0.6); if (T.shore) full(T.shore.sign, T.shore.text, T.shore.textFull, 2);
    for (const l of T.landmarks.slice().sort((a, b) => b.deg - a.deg)) {
      if (hot === l.id && card) continue;
      const [u, v] = L(...l.c), top = proj(u, yOf(l, l.ridge), v); if (top[2] > 1 || top[0] < 0 || top[0] > W || top[1] < 0 || top[1] > H) continue;
      if (t > 0.15 && hidden(u, yOf(l, l.ridge) + 0.3, v)) continue;
      const word = l.mapLabel ?? l.n.label; if (!word) continue;   // the generator's map word ('' = stands unnamed)
      lctx.font = '600 15px Cormorant, Georgia, serif'; const tw = mw(lctx, word), ly = top[1] - 16;
      const b = [top[0] - tw / 2 - 4, ly - 14, top[0] + tw / 2 + 4, ly + 4]; if (!free(b)) continue; boxes.push(b);
      lctx.strokeStyle = 'rgba(236,230,218,.65)'; lctx.lineWidth = 1; lctx.beginPath(); lctx.moveTo(top[0], top[1] - 1); lctx.lineTo(top[0], ly + 5); lctx.stroke();
      lctx.fillStyle = hot === l.id ? '#ffc46b' : '#ffffff'; halo(word, top[0], ly);
    }
    // district names (after the building names: a name that would cross one gives way) lie on the ground, spaced capitals, where their ground shows
    for (const w of T.wards) {
      if (w.hidden) continue;
      const [u, v] = L(...w.c), [x, y, z] = proj(u, PL, v); if (z > 1 || (t > 0.15 && hidden(u, PL + 0.3, v))) continue;
      const name = (w.q.name || w.layer).toUpperCase(); lctx.font = '500 13px "Alegreya SC", Georgia, serif'; lctx.letterSpacing = '2px';
      const tw = mw(lctx, name), b = [x - tw / 2, y - 12, x + tw / 2, y + 4]; if (!free(b)) { lctx.letterSpacing = '0px'; continue; }
      boxes.push(b); lctx.fillStyle = `rgba(${tints[w.q.tint || 'bone'] === '#ece6da' ? '236,230,218' : '188,211,230'},.95)`; halo(name, x, y); lctx.letterSpacing = '0px';
    }
    if (hot && !hot.startsWith('sign:')) for (const st of T.streets) {
      if (st.e.from !== hot && st.e.to !== hot || !st.e.label) continue;
      const m = st.pts[Math.floor(st.pts.length / 2)], [u, v] = L(...m), [x, y, z] = proj(u, PL, v); if (z > 1) continue;
      lctx.font = 'italic 500 13px Cormorant, Georgia, serif'; const tw = mw(lctx, st.e.label), b = [x - tw / 2, y - 12, x + tw / 2, y + 4];
      if (!free(b)) continue; boxes.push(b); lctx.fillStyle = '#ffc46b'; halo(st.e.label, x, y);
    }
  }
  // occlusion boxes: one per building (centre, axis, half sizes, height above the plinth)
  const occ = [...T.landmarks, ...T.houses].map((q) => { const [u, v] = L(...q.c); return [u, v, q.ax[0], q.ax[1], (q.L || 4) / 2, (q.Wd || 3) / 2, q.lift || 0, q.ridge || 3]; });
  function occluded(ox, oy, oz, dx, dy, dz, far) {
    const tr = uniforms.uRise.value;
    for (const [u, v, a0, a1, hl, hw, lf, rg] of occ) {
      const ru = (ox - u) * a0 + (oz - v) * a1, rv = -(ox - u) * a1 + (oz - v) * a0, du = dx * a0 + dz * a1, dv = -dx * a1 + dz * a0;
      let t0 = 0, t1 = far;
      const slab = (o, d, lo, hi) => { if (Math.abs(d) < 1e-9) return o >= lo && o <= hi; let ta = (lo - o) / d, tb = (hi - o) / d; if (ta > tb) { const x = ta; ta = tb; tb = x; } if (ta > t0) t0 = ta; if (tb < t1) t1 = tb; return t0 <= t1; };
      if (slab(ru, du, -hl, hl) && slab(rv, dv, -hw, hw) && slab(oy, dy, PL, PL + (lf + rg) * tr)) return true;
    }
    return false;
  }
  function show(on) { if (on === visible) return; visible = on; host.classList.toggle('on', on); }
  // quality can step down at run time: pixel ratio and ambient effects
  function setQuality(q) { Object.assign(Q, q); W = -1; snow.visible = Q.snow > 0; if (!Q.smoke) smoke.visible = false; if (!Q.sparks) sparks.visible = false; if (!Q.embers) embers.visible = false; }
  async function warm(o) { if (!shared) { if (renderer.compileAsync && renderer.extensions.has('KHR_parallel_shader_compile')) await renderer.compileAsync(sceneReal, camera); else renderer.compile(sceneReal, camera); } render(o); }
  function dispose() {
    sceneReal.remove(group); for (const o of owned.splice(0)) { group.remove(o); o.traverse?.((q) => { q.geometry?.dispose?.(); if (q.material && !shared?.keepMats?.has(q.material)) q.material.dispose?.(); }); }
    tex?.dispose();
    if (!shared) { renderer.dispose(); canvas.remove(); labels.remove(); }
  }
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); api.lost = true; });
  const api = { render, show, warm, setQuality, dispose, labelsInto: (hot, area, boxes) => drawLabels(lastT, hot, area, boxes), mats: lineMats, group, T, id: T.id, C: T.C, R: T.R || RT, get visible() { return visible; }, lost: false, tiltAt, PITCH, BEAR };
  return api;
}
const MW = new Map();   // text widths by font (the labels pass measures the same words every frame)
function mw(ctx, str) { const k = ctx.font + '|' + ctx.letterSpacing + '|' + str; let w = MW.get(k); if (w === undefined) { w = ctx.measureText(str).width; if (MW.size > 4000) MW.clear(); MW.set(k, w); } return w; }
const WL = new Map();
function wrapLine(ctx, text, maxW) { const k = ctx.font + '|' + maxW + '|' + text; if (WL.has(k)) return WL.get(k); const r = wrapLine0(ctx, text, maxW); if (WL.size > 500) WL.clear(); WL.set(k, r); return r; }
function wrapLine0(ctx, text, maxW) { const out = []; let line = ''; for (const w of String(text).split(/\s+/)) { const t = line ? line + ' ' + w : w; if (ctx.measureText(t).width <= maxW || !line) line = t; else { out.push(line); line = w; } } if (line) out.push(line); return out; }
function hull2(pts) {
  const P = pts.map((p) => [p[0], p[1]]).sort((a, b) => a[0] - b[0] || a[1] - b[1]), cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], up = []; for (const p of P) { while (lo.length > 1 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
  for (const p of P.reverse()) { while (up.length > 1 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}
