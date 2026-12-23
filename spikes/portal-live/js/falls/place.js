// The gorge at the falls: where the land, the water and the rock are. Water level is y = 0; the fall stands to the right,
// the gorge opens on the left into the valley, where the sun comes from.
import { T, G, SUN, LIGHT, dir, noise, fbm, ss, rng, setGround, ground, tex } from '../common.js';
import { block, stoneMat } from '../stone.js'; import { baked } from '../bake.js';
import { pine, spray, fir, inst, barkMat, setMeadow, meadow, ferns, umbels } from '../plants.js';
import { cliffMat, iceMat, timberMat, trunk, many, geo, brush } from '../midgard.js';
const R = rng(77), rr = (a, b) => a + (b - a) * R(), v3 = (x, y, z) => new T.Vector3(x, y, z);

export const ROT = -.30;                                    // the photographed sky turned to the left, sun and all
export function skies() { G.uRot.value = ROT; const d = ROT * 57.2958; SUN.copy(dir(-32 + d, 9)); LIGHT.copy(dir(-76, 25)); G.uPool.value = 0; G.uAir.value = .5; G.uHB.value.set(-62, -78, 110); G.uWave.value.set(0, 999, -1, 0); }

// the frame of the fall: middle of its foot, along the lip, out of the rock
export const F = { p: v3(11, 0, -31), t: v3(.94, 0, .34), n: v3(-.34, 0, .94), H: 19 };
export const at = (x, out, y = 0) => v3(F.p.x + F.t.x * x + F.n.x * out, y, F.p.z + F.t.z * x + F.n.z * out);
export const EYE = { x: 0, z: 10.6 };

export function shore(x, z) {                               // metres to the waterline: below zero is water
  const e = (Math.hypot((x - 2) / 25, (z + 21) / 15.5) - 1) * 15.5, ax = -14, az = -30, bx = -40, bz = -150, k = Math.max(0, Math.min(1, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)));
  const c = Math.hypot(x - ax - (bx - ax) * k + Math.sin(k * 9) * 5, z - az - (bz - az) * k) - 8.5, h = Math.max(0, 1 - Math.abs(e - c) / 9);
  return Math.min(e, c) - h * h * 2.2 + noise(x * .22, z * .22, 4) * 1.5 + noise(x * .7, z * .7, 6) * .45;
}
export const ROCKS = [ // in the water and on the shore: x z width height depth
  [-6.6,-6.6,2.8,1.5,2.0],[-8.9,-5.4,2.0,1.2,1.6],[-4.4,-8.2,1.4,.75,1.0],[8.6,-7.4,3.0,1.7,2.2],[11.0,-6,2.8,2.4,2.2],[6.0,-8.9,1.5,.8,1.2],[6.8,-6.4,1.2,.7,1.0],[1.6,-8.6,1.1,.5,.8],
  [-9.8,-5.4,2.2,1.1,1.7],[-12.6,-9.5,3.0,1.6,2.4],[-15.8,-7.2,3.6,2.4,2.8],[14.2,-5.2,3.4,2.6,2.8],[17.6,-9.6,3.6,3.0,3.0],[19.2,-14.8,4.2,3.6,3.6],[-19,-19,3.4,2,2.8],[-13.5,-27,2.6,1.3,2.0]];
// what the falling water breaks on: along the lip, out from the rock, width height depth, base
export const PILE = [[4.2,2.2,3.4,8.7,5.0,-1.4],[6.6,2.0,3.0,8.4,4.4,-1.4],[7.9,4.6,3.0,4.2,3.0,-1],[4.9,4.4,2.4,5.2,2.4,-1],[8.9,6.0,2.2,2.2,2.0,-.8],[2.9,5.9,2.6,1.9,2.2,-.7],[6.0,7.2,2.6,1.7,2.3,-.7],[-7.4,3.4,3.6,3.4,3.2,-1],[-6.0,5.7,2.0,1.5,1.8,-.6],[-2.6,7.4,1.7,1.15,1.6,-.5],[9.6,3.2,4.6,6.6,4.2,-1.2],[-9.2,2.2,3.6,5.2,3.4,-1],[8.6,7.6,2.0,1.3,1.8,-.5],[-8.4,6.4,1.6,1.0,1.4,-.4]];

export function land() {
  setGround((x, z) => {
    const s = shore(x, z), r = Math.hypot(x, z); if (s < 0) return -2.9 * ss(0, 6.5, -s) - .06 + noise(x * .5, z * .5, 2) * .18 * ss(0, 2, -s);
    let h = 1.05 * (1 - Math.exp(-s / 3.6)) + ss(5, 40, s) * 6.5 + (noise(x * .11, z * .11, 3) * .7 + noise(x * .31 + 4, z * .27, 1) * .28) * ss(0, 6, s) + noise(x * .8, z * .5, 5) * .07 * ss(0, 1.5, s);
    h += ss(-20, -46, x) * 7 * ss(0, 16, s) * ss(-75, -30, z);
    const far = ss(75, 210, r), toSun = Math.exp(-Math.pow((Math.atan2(x, -z) - (-.42)) / .22, 2)); h += far * (6 + 17 * Math.max(0, fbm(x * .0085 + 3, z * .0085, 4) + .25)) * (1 - .75 * toSun);
    if (r < 26) for (const k of ROCKS) { const dx = x - k[0], dz = z - k[1], q = (dx * dx + dz * dz) / (k[2] * k[4] * .42); if (q < 6) h += k[3] * .2 * Math.exp(-q) * ss(0, 2, s); }
    return h;
  });
}

export function gorge(scene) { const { g, tops, L } = baked('gorge', () => {
  const path = new T.CatmullRomCurve3([[-34,-150],[-27,-118],[-19,-88],[-13,-67],[-6.5,-50],[.2,-40.4],[5.36,-33.04],[11,-31],[16.64,-28.96],[22.2,-24.2],[26,-16],[28.4,-6],[30,6],[31,20]].map(([x, z]) => v3(x, 0, z))), Len = path.getLength(), NS = 640, NT = 250, NB = 26;
  let uF = 0, bd = 1e9; for (let i = 0; i <= 3000; i++) { const p = path.getPointAt(i / 3000), d = Math.hypot(p.x - F.p.x, p.z - F.p.z); if (d < bd) { bd = d; uF = i / 3000 * Len; } }
  // columns stand closer where the eye is nearer
  const W = [0]; for (let i = 1; i <= 2000; i++) { const p = path.getPointAt(i / 2000); W.push(W[i - 1] + 1 / Math.pow(Math.hypot(p.x, p.z - 6) + 4, .9)); } const sOf = (f) => { const v = f * W[2000]; let a = 0, b = 2000; while (b - a > 1) { const m = a + b >> 1; W[m] < v ? a = m : b = m; } return (a + (v - W[a]) / (W[b] - W[a])) / 2000; };
  const P = [], I = [], tops = [], ice = [], n = v3(0, 0, 0);
  for (let i = 0; i <= NS; i++) {
    const s = sOf(i / NS), u = s * Len, c = path.getPointAt(s), t = path.getTangentAt(s); n.set(t.z, 0, -t.x); if (n.dot(F.n) < 0) n.negate(); const du = u - uF, zf = ss(9.6, 6.9, Math.abs(du));
    let H = 21 + ss(0, 26, du) * 9 + ss(0, -60, du) * 3 + ss(-6.5, -11, du) * 2.2 + ss(6.5, 10, du) * 3 + noise(u * .09, 2, 4) * 3.4 + noise(u * .4, 7, 1) * 1.3 + noise(u * 1.6, 3, 3) * .35; H = H + (19 - H) * ss(33, 50, du); H = H * (1 - zf) + (F.H - .35) * zf;
    for (let j = 0; j <= NT; j++) {
      const k = Math.min(1, j / (NT - NB)), back = Math.max(0, j - (NT - NB)) / NB, y = k * (H + 3.2) - 3.2, kk = Math.max(0, y / H); const L = y / 3.9 + noise(u * .11, y * .1, 3) * .9 + u * .03, li = Math.floor(L), f = L - li, rl = noise(li * 5.7, u * .16, 9);
      let d = (ss(0, .06, f) * .62 - f * .42) * (1.0 + rl) + rl * .8; d += fbm(u * .13, y * .06, 4) * 5.2 + noise(u * .34, y * .05, 3) * 1.5; { const l2 = Math.floor(L / 2.2), bu = u / 2.7 + l2 * .37 + noise(l2 * 3.3, 1) * 2, bi = Math.floor(bu), bf = bu - bi; d += noise(bi * 7.7, l2 * 5.1, 3) * 2.2 - Math.max(ss(.06, 0, bf), ss(.94, 1, bf)) * .7; } const cr = 1 - Math.abs(noise(u * .42 + noise(u * .2, y * .3) * .6, y * .06, 5)); d -= ss(.86, 1, cr) * 1.8; const fine = noise(u * 1.3, y * 1.5, 8) * .34 + noise(u * 3.1, y * 3.4, 2) * .15 + noise(u * 7, y * 8, 6) * .05 - Math.abs(noise(u * .9, y * .35, 12)) * .9 + ss(0, .12, (y / .9 + noise(u * .3, y * .3, 4)) % 1) * .16; d -= kk * kk * 3.2;
      // under the lip the rock is worn back, and hangs over a little
      const w = -.75 - 1.9 * Math.sin(Math.min(1, kk) * 3.1416) * (.8 + .3 * noise(du * .5, 3)) + (ss(0, .12, f) * .55 - f * .35) * (1 + rl) * ss(1, .9, kk) + noise(Math.floor(du / 1.3 + li * .4) * 3.1, li * 2.3) * .45 * ss(1, .92, kk) + ss(.93, 1, kk) * .55; d = d * (1 - zf) + w * zf + fine * (1 - zf * .4);
      const Y = y + back * (1 - zf) * (1.3 + noise(u * .3, back * 3, 6) * 1.8), px = c.x + n.x * (d - back * 17), pz = c.z + n.z * (d - back * 17); P.push(px, Y, pz);
      if ((j === NT - NB + 7 || j === NT - NB + 14) && R() < .11 && zf < .02) tops.push([px, Y - .3, pz, du]);
      if (f < .06 && kk > .12 && kk < .985 && R() < .55 && !back && rl > -.2 && zf < .4) ice.push([px + n.x * .06, Y, pz + n.z * .06]); } }
  for (let i = 0; i < NS; i++) for (let j = 0; j < NT; j++) { const a = i * (NT + 1) + j, b = a + NT + 1; I.push(a, b, a + 1, b, b + 1, a + 1); }
  const g = geo(P, I), nn = g.attributes.normal, q = (NS * .8 | 0) * (NT + 1) + 90; if (nn.getX(q) * (P[q * 3] - 0) + nn.getZ(q) * (P[q * 3 + 2] - 6) > 0) { for (let i = 0; i < I.length; i += 3) [I[i], I[i + 1]] = [I[i + 1], I[i]]; g.setIndex(I); g.computeVertexNormals(); }
  const L = [];
  for (const p of ice.slice(0, 1500)) for (let k = 0; k < 3; k++) if (rr(0, 1) < .5) { const near = Math.hypot(p[0] - F.p.x, p[2] - F.p.z) < 17 ? 1.7 : 1; L.push([p[0] + rr(-.3, .3), p[1] + .06, p[2] + rr(-.25, .25), [rr(.8, 1.6), rr(.4, 1.5) * rr(.3, 1.1) * near, rr(.8, 1.6)], rr(-.05, .05), 0, rr(-.05, .05)]); }
  return { g, tops, L }; });
  const m = cliffMat(true); m.side = T.DoubleSide; m.shadowSide = T.DoubleSide; const o = new T.Mesh(g, m); o.castShadow = o.receiveShadow = true; o.name = 'gorge'; scene.add(o);
  const ig = new T.ConeGeometry(.055, 1, 7, 5); { const p = ig.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i); p.setX(i, p.getX(i) * (1 + .25 * Math.sin(y * 26))); p.setZ(i, p.getZ(i) * (1 + .25 * Math.sin(y * 26 + 1))); } ig.computeVertexNormals(); } ig.translate(0, .5, 0); ig.rotateX(Math.PI);
  many(scene, ig, iceMat(), L, false).name = 'ice'; return tops;
}

export function stones(scene) {
  const wall = cliffMat(true);
  const add = (x, y, z, w, h, d, i, big) => { const g = block(w, h, d, 700 + i * 3, { chips: 24, chip: Math.min(big ? 7 : 4.5, 2.4 * h), amp: big ? .10 : .05 * Math.max(1, Math.min(2.2, h) * 1.3), round: Math.min(w, h, d) * (big ? .14 : .3), warp: big ? (p) => { const l = p.y / 1.1 + noise(p.x * .5 + i, p.z * .5) * .8, f = l - Math.floor(l), k = 1 + (ss(0, .1, f) * .10 - f * .07) + noise(Math.floor(l) * 3.3, i) * .09 + noise(p.x * 1.1 + i, p.y * .4, p.z * 1.1) * .16; p.x *= k; p.z *= k; } : 0, step: Math.max(.06, w / (big ? 30 : 26)) }), e = new T.Mesh(g, big ? wall : stoneMat({ seed: 700 + i, kind: 3 })); e.position.set(x, y, z); e.rotation.set(rr(-.16, .16), big ? Math.atan2(F.n.x, F.n.z) + rr(-.3, .3) : rr(0, 6), rr(-.16, .16)); e.castShadow = e.receiveShadow = true; e.name = big ? 'gorge' : 'rock'; scene.add(e); return e; };
  ROCKS.forEach(([x, z, w, h, d], i) => add(x, Math.max(-.35, ground(x, z)) + h * .06, z, w, h, d, i));
  PILE.forEach(([x, out, w, h, d, y0], i) => { const p = at(x, out); add(p.x, y0 + h / 2, p.z, w, h, d, 40 + i, true); });
  // teeth in the lip, that split the river before it falls
  [[3.0,-.1,2.3,3.4,2.6],[-5.5,-.2,1.3,2.4,2.2],[7.6,-.2,2.4,4.2,2.8],[-8.3,-.4,2.6,3.6,2.6],[-1.2,-.5,1.0,1.7,1.6],[1.0,-.6,.7,1.4,1.4]].forEach(([x, out, w, h, d], i) => { const p = at(x, out); add(p.x, F.H - h * .5 + [1.0,.7,1.9,1.5,.5,.35][i], p.z, w, h, d, 60 + i, true); });
}

export function green(scene, tops, low) {
  const mat = pine(spray()), bark = barkMat(), Hs = [9.5, 7.2, 11.5, 5], kinds = Hs.map((H, i) => ({ H, g: fir(31 + i, H), g2: fir(31 + i, H, false, true), l: [], l2: [] }));
  const put = (x, z, k, s = rr(.85, 1.15), far) => { if (shore(x, z) > .6) kinds[k][far ? 'l2' : 'l'].push([x, ground(x, z) - .12, z, s, R() * 6.28, rr(-.03, .03), rr(-.03, .03)]); };
  [[-16.5,-1.2,1,1.05],[-19.5,-4.8,2,1.05],[-23,-9,0,1.1],[-26,-14,2,1.1],[-22.5,-1,2,1.1],[-29,-19,2,1],[-27.5,-9,2,1.25],[-32,-25,0,1.2],[-34,-14,2,1.2],[-14.2,1.6,3,.75],[-31,-32,2,.9],[-36,-36,2,1.1],[-12.4,2.4,3,.5],[-25,-24.5,3,.9]].forEach((a) => put(...a));
  for (let i = 0, n = 0; i < 6000 && n < 300; i++) { const x = rr(-100, -20), z = rr(-125, -8); if (shore(x, z) < 3 || fbm(x * .05, z * .05) < -.1) continue; put(x, z, R() * 3 | 0, undefined, true); n++; }
  for (let i = 0, n = 0; i < 900 && n < 70; i++) { const x = rr(-46, -4), z = rr(-150, -62); if (shore(x, z) < 1.5) continue; put(x, z, R() * 3 | 0, undefined, true); n++; }
  for (const [x, y, z, du] of tops) kinds[R() * 3 | 0][Math.abs(du) < 34 ? 'l' : 'l2'].push([x, y, z, rr(.4, .85), R() * 6.28, rr(-.06, .06), rr(-.06, .06)]);
  for (const k of kinds) { const t = new T.CylinderGeometry(.02, k.H * .019, k.H * .97, 9, 6); t.translate(0, k.H * .485, 0); if (k.l2.length) { inst(scene, k.g2, mat, k.l2, false); inst(scene, t, bark, k.l2, false); } if (k.l.length) { inst(scene, k.g, mat, k.l, true); inst(scene, t, bark, k.l, true); } }
  const far = []; for (let i = 0; i < 60000 && far.length < 2600; i++) { const y = rr(-1.25, .1), d = 95 + Math.pow(R(), 1.4) * 330, x = Math.sin(y) * d, z = -Math.cos(y) * d; if (shore(x, z) < 4 || fbm(x * .018 + 9, z * .018) < .02 - .2 * ss(110, 240, d)) continue; far.push([x, ground(x, z) - .3, z, rr(.8, 1.35), R() * 6.28]); }
  inst(scene, fir(90, 10, true), mat, far, false);
  const tm = timberMat(), g = (x, z, d = 0) => [x, ground(x, z) + d, z];
  many(scene, trunk(13, .4, 3, { stubs: 26, from: .1, len: .13, taper: .35, thin: .5 }), tm, [[...g(-10.6, -1.6), 1, .03, 1.2, .05]]);
  many(scene, trunk(9, .27, 34, { stubs: 16, from: .25, len: .16 }), tm, [[-17, 1.4, -13, 1.1, 0, 2.6, -1.36]]);
  many(scene, trunk(7, .22, 21, { stubs: 13, from: .35, len: .17, taper: .3 }), tm, [[...g(-20.5, -13), 1, .05, 2.2, .12], [...g(-25, -28), 1.2, .08, .8, -.1]]);
  setMeadow((x, z) => { const s = shore(x, z); if (s < .35) return 0; return Math.max(0, ss(-.16, .3, fbm(x * .19 + 5, z * .19, 3)) * .95 + ss(-3, -9, x) * .3) * ss(.35, 1.4, s) * (z > 4.6 && Math.abs(x) < 1.2 ? 0 : 1); }, [[1.6,-4.4,.2,90],[2.7,-4.8,.15,90],[-1.4,-4.6,.2,90],[3.9,-5.2,.2,130],[-2.9,-4.7,.3,120],[5.2,-4.9,.2,120],[-4.6,-4.9,.2,130],[4.7,-3.8,.3,80],[-6.2,-4.4,.3,120],[7.4,-4.6,.3,120]]);
  const grass = meadow(scene, low ? .4 : .8);
  ferns(scene, [[-2.6,-4.5,.7],[-4.0,-4.6,.9],[2.4,-4.6,.55],[4.4,-4.7,.8],[5.9,-4.8,.9],[-5.6,-4.2,1],[7.2,-4.2,.9],[1.1,-3.9,.5]]); umbels(scene, [[-2.9,.9,.8],[3.3,.9,.9],[-4.6,1.9,.9]].filter(([x, z]) => shore(x, z) > .3));
  brush(scene, [[-4.9,-4,1.1],[5.6,-4,1.1],[-7.4,-3.8,1.3],[-11.5,-4.5,1.2],[8.6,-4,1.3]], (x, z) => shore(x, z) < .8);
  return grass;
}
