// Everything that grows, and all of it moves: firs from drawn sprays, grass in its thousands, ferns, umbels, juniper; and the rocks they stand among.
import { T, G, PORTAL, dress, tex, ground, noise, fbm, rng, ss, THROUGH, ROCKS } from './common.js';
import { block, stoneMat } from './stone.js';
const R = rng(2024), rr = (a, b) => a + (b - a) * R(), M = new T.Matrix4(), Q = new T.Quaternion(), E = new T.Euler(), v3 = (x, y, z) => new T.Vector3(x, y, z);
const local = (x, z) => { const dx = x - PORTAL.x, dz = z - PORTAL.z, c = Math.cos(PORTAL.turn), s = Math.sin(PORTAL.turn); return [dx * c - dz * s, dx * s + dz * c]; };

export function spray() {                                     // one shoot of a fir, needle by needle; a branch is a dozen of these
  const c = document.createElement('canvas'); c.width = 256; c.height = 512; const x = c.getContext('2d'); x.lineCap = 'round';
  const twig = (x0, y0, a, L, w, nl) => { const n = L / 3.1 | 0; let px = x0, py = y0; const bend = rr(-.12, .12);
    for (let i = 0; i <= n; i++) { const t = i / n, b = a + bend * t, nx = px + Math.sin(b) * L / n, ny = py - Math.cos(b) * L / n; x.strokeStyle = `rgb(${70 - t * 14 | 0},${50 + t * 8 | 0},32)`; x.lineWidth = w * (1 - t * .7); x.beginPath(); x.moveTo(px, py); x.lineTo(nx, ny); x.stroke();
      for (const s of [-1, 1]) { const na = b + s * rr(.5, 1.1) * (1 - t * .35), l = nl * rr(.75, 1.15) * (1 - t * t * .45), g = rr(.55, 1.35), y = R() < .1 ? 30 : 0; x.strokeStyle = `rgb(${(36 + y + t * 20) * g | 0},${(64 + t * 30) * g | 0},${(42 + t * 4) * g | 0})`; x.lineWidth = 1.9; x.beginPath(); x.moveTo(nx, ny); x.lineTo(nx + Math.sin(na) * l, ny - Math.cos(na) * l); x.stroke(); } px = nx; py = ny; } };
  for (let i = 0; i < 6; i++) for (const s of [-1, 1]) twig(128, 455 - i * 62 - (s > 0 ? 28 : 0), s * rr(.62, .85), (150 - i * 17) * rr(.8, 1.05), 4, 17); twig(128, 508, 0, 470, 6, 20);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.premultiplyAlpha = true; t.anisotropy = 8; return t;
}
export const pine = (t) => { const m = new T.MeshStandardMaterial({ map: t, roughness: .82, side: T.DoubleSide, alphaTest: .33 }); m.alphaToCoverage = true;
  const wv = `{ vec3 o_ = instanceMatrix[3].xyz; vec2 w_ = wind(o_.xz + position.xz * .4, o_.x * 3.); float hh = position.y * length(instanceMatrix[1].xyz); transformed.xz += w_ * (hh * hh * .0011 + flex * flex * .085); transformed.y += sin(uT * 1.9 + o_.x + position.x * 2. + position.y) * flex * .035 * (w_.x + .3); }`;
  dress(m, { key: 'pine', vPars: 'attribute float flex, shade; varying float vF, vS, vH;', v: `vF = flex; vS = shade; vH = position.y; ${wv}`, fPars: 'varying float vF, vS, vH;',
    color: `{ diffuseColor.rgb = sampledDiffuseColor.rgb / max(sampledDiffuseColor.a, .02); vec2 dx = dFdx(vMapUv * vec2(256., 512.)), dy = dFdy(vMapUv * vec2(256., 512.)); float l = max(0., .5 * log2(max(dot(dx, dx), dot(dy, dy)))); diffuseColor.a = clamp(sampledDiffuseColor.a * (1. + l * .22), 0., 1.);
      diffuseColor.rgb *= mix(.18, 1.15, vS * vS) * (.8 + .5 * vn(vWP.xz * .23)); float s_ = smoothstep(.50, .72, vn(vWP * 2.3) * .42 + vn(vWP * 17.) * .42 + vF * .12) * (gl_FrontFacing ? 1. : .25); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.8,.85,.92), s_ * .85 * smoothstep(.15, .6, vS)); }`,
    normal: 'if(!gl_FrontFacing) normal = -normal;', glow: THROUGH('.55 * vS') }); return m; };

export function fir(seed, H, low, mid) {
  const r = rng(seed), P = [], N = [], U = [], F = [], S = [], I = [], a = (l, h) => l + (h - l) * r(); const W = low ? 17 : Math.round(H * 3.3), rad = H * a(.19, .235);
  for (let i = 0; i < W; i++) { const t = i / (W - 1), y0 = H * (H > 6 ? .24 + .74 * Math.pow(t, .95) : .08 + .90 * Math.pow(t, .93)), n = low ? 5 : 5 + (r() * 3 | 0), base = r() * 6.28;
    for (let k = 0; k < n; k++) { if (!low && r() < (H > 6 ? .27 : .1)) continue; const y = Math.min(H * .985, y0 + (low ? 0 : a(-.5, .5) * H / W * 1.3)); const ya = base + k / n * 6.283 + a(-.25, .25), L = (rad * Math.pow(1 - t, .82) + .2) * a(.58, 1.2), dr = low ? .3 : .18 + .55 * (1 - t) * a(.6, 1.3), up = .25 * t + ss(.82, 1, t) * .9;
      const cs = Math.cos(ya), sn = Math.sin(ya), at = (f) => [L * f, y + L * (f * up - dr * f * (f * .8 + .25) + (f > .6 ? (f - .6) * .2 : 0))], m = low ? 4 : Math.round((5 + L * 4.5) * (mid ? .55 : 1));
      for (let q = 0; q < m; q++) { const f = q === m - 1 ? .74 : .1 + .82 * q / (m - 1), sd = q === m - 1 ? 0 : q % 2 ? 1 : -1, [d, h] = at(f), [d2, h2] = at(f + .05), sl = (h2 - h) / (d2 - d), l = low ? L * .8 : (.30 + L * .34 * (1.15 - f)) * a(.8, 1.25) * (mid ? 1.35 : 1) * (1 - .62 * ss(.7, 1, t)), w = l * .5;
        const yw = ya + sd * a(.55, 1.0), fx = Math.cos(yw), fz = Math.sin(yw), fy = sl * .7 - (sd ? a(.05, .45) : 0), rl = a(-.7, .7), sx = -fz, sz = fx, b = P.length / 3; const nn = v3(fx * .5 + sx * rl * .6, .8, fz * .5 + sz * rl * .6).normalize(), sh = Math.min(1, .12 + f * .9) * (.5 + .5 * t);
        for (const [e, g] of [[-1, 0], [1, 0], [-1, 1], [1, 1]]) { const o = e * w / 2, c = o * Math.cos(rl); P.push(cs * d + fx * l * g + sx * c, h + fy * l * g + o * Math.sin(rl) - g * g * l * .12, sn * d + fz * l * g + sz * c); N.push(nn.x, nn.y, nn.z); U.push(e * .5 + .5, g); F.push((f + g * .25) * L * .7); S.push(Math.min(1, sh + g * .22)); }
        I.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); } } }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setAttribute('flex', new T.Float32BufferAttribute(F, 1)); g.setAttribute('shade', new T.Float32BufferAttribute(S, 1)); g.setIndex(I); return g;
}
export const inst = (scene, g, m, list, sh) => { const o = new T.InstancedMesh(g, m, list.length); list.forEach((l, i) => { M.compose(v3(l[0], l[1], l[2]), Q.setFromEuler(E.set(l[5] || 0, l[4], l[6] || 0)), v3(l[3], l[3] * (l[7] || 1), l[3])); o.setMatrixAt(i, M); }); o.castShadow = !!sh; o.receiveShadow = true; o.frustumCulled = false; scene.add(o); return o; };

export const barkMat = () => dress(new T.MeshStandardMaterial({ roughness: .95 }), { key: 'bark', u: { tB: { value: tex('bark_d', true) }, tN: { value: tex('bark_n') } }, vPars: 'varying vec2 vb;', v: 'vb = uv * vec2(2., position.y * .35 + 2.); { vec2 w_ = wind(instanceMatrix[3].xz, instanceMatrix[3].x * 3.); float hh = position.y * length(instanceMatrix[1].xyz); transformed.xz += w_ * hh * hh * .0011; }',
    fPars: 'varying vec2 vb; uniform sampler2D tB, tN;', color: 'diffuseColor.rgb = texture2D(tB, vec2(vb.x, vWP.y * .5)).rgb * .75; { float s_ = smoothstep(.55, .75, vn(vWP * vec3(3., 1.2, 3.))); vec3 w_ = inverseTransformDirection(normalize(vNormal), viewMatrix); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.8,.85,.92), max(s_ * .55 * smoothstep(.3, .9, -w_.x * .5 + w_.z * .6), 1. - smoothstep(.0, .3, vWP.y - gh(vWP.xz)))); }' });
export function trees(scene, tops) {
  const mat = pine(spray()), bark = barkMat();
  const kinds = [0, 1, 2, 3].map((i) => ({ H: [9.5, 7.2, 11.5, 5][i], g: fir(31 + i, [9.5, 7.2, 11.5, 5][i]), g2: fir(31 + i, [9.5, 7.2, 11.5, 5][i], false, true), l: [], l2: [] }));
  const put = (x, z, k, s = rr(.85, 1.15), far) => kinds[k][far ? 'l2' : 'l'].push([x, ground(x, z) - .12, z, s, R() * 6.28, rr(-.03, .03), rr(-.03, .03)]);
  // placed for the picture: a dark group behind the gate's right shoulder, a lower one left of it, a few framers; the sun's gap stays open
  [[11.6,-23,2,1.05],[8.2,-25.5,1,1.2],[13.8,-29,2,1.1],[14.6,-21,0,1.0],[7.6,-31,0,1],[10.6,-17.2,3,.8],[15.4,-16.4,3,1.0],
   [-4.6,-30,0,.95],[-6.6,-33,1,1.1],[-2.6,-34,2,.85],[-8.6,-37,0,.9],[-1,-40,2,.9],[-5.4,-26.4,3,.85],[-12,-41,2,.85],[-23,-36,0,1],[-26,-33,2,.95],[-20.5,-41,1,1],[-29,-39,2,1.05],[-15.2,-19.4,3,.62],[-17.4,-22,3,.8]].forEach((a) => put(...a));
  for (let i = 0, n = 0; i < 4000 && n < 105; i++) { const y = rr(-.85, .95), d = rr(42, 92), x = Math.sin(y) * d, z = -Math.cos(y) * d, gap = Math.abs(y + .56) < .15; if (gap && R() < .93) continue; if (fbm(x * .05, z * .05) < -.05) continue; put(x, z, R() * 3 | 0, undefined, true); n++; }
  for (const [x, y, z] of tops) kinds[R() * 2 | 0].l2.push([x, y, z, rr(.55, .95), R() * 6.28, 0, 0]);
  for (const k of kinds) { if (k.l2.length) inst(scene, k.g2, mat, k.l2, false); inst(scene, k.g, mat, k.l, true); const t = new T.CylinderGeometry(.02, k.H * .019, k.H * .97, 9, 6); t.translate(0, k.H * .485, 0); inst(scene, t, bark, k.l, true); if (k.l2.length) inst(scene, t, bark, k.l2, false); }
  const far = []; for (let i = 0; i < 60000 && far.length < 3000; i++) { const y = rr(-1.05, 1.1), d = 88 + Math.pow(R(), 1.4) * 330, x = Math.sin(y) * d, z = -Math.cos(y) * d; if (fbm(x * .018 + 9, z * .018) < .02 - .2 * ss(110, 240, d)) continue; if (Math.abs(y + .56) < .12 && R() < .8) continue; far.push([x, ground(x, z) - .3, z, rr(.8, 1.35), R() * 6.28]); }
  inst(scene, fir(90, 10, true), mat, far, false);
  // a wind-thrown trunk and two snags
  const snag = (x, z, L, rx, rz, ry, r) => { const g = new T.CylinderGeometry(r * .45, r, L, 12, 14); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i) / L + .5; p.setX(i, p.getX(i) * (1 + noise(y * 6, i % 13, 3) * .2) + Math.sin(y * 3) * L * .03); p.setZ(i, p.getZ(i) * (1 + noise(y * 5, i % 13, 8) * .2) + Math.sin(y * 5) * L * .012); } g.computeVertexNormals(); inst(scene, g, bark, [[x, ground(x, z) + Math.cos(rx) * Math.cos(rz) * L * .47, z, 1, ry, rx, rz]], true); };
  snag(8.6, -12.6, 5.4, .2, 1.32, .5, .2);
  // juniper and young firs near the ground
  const bush = fir(55, 1.5); const bl = []; [[-6.4,-10.6,.75],[-7.6,-12.2,.55],[8.1,-11.2,.8],[9.2,-13.4,.6],[-3.4,-20.2,.7],[-9.4,-15.8,.8],[6.4,-9.0,.42],[-4.9,-7.4,.36],[10.4,-10.4,.9]].forEach(([x, z, s]) => bl.push([x, ground(x, z) - .06, z, s, R() * 6, 0, 0, .8])); inst(scene, bush, mat, bl, true);
}

let own_d = null; export const setMeadow = (f, tufts, look) => { own_d = f; TUFTS.length = 0; TUFTS.push(...tufts); };
const dens = (x, z) => { if (own_d) return own_d(x, z); // where the meadow stands: thick on the left and round the rocks, thin before the gate
  const [lx, lz] = local(x, z); if (Math.abs(lx) < 3.5 && lz > -1.7 && lz < 2.2) return 0; const path = Math.exp(-Math.pow((x - (z / PORTAL.z) * PORTAL.x - .3) / 3.3, 2)) * (z > PORTAL.z - 2 ? 1 : 0); return Math.max(0, ss(-.16, .32, fbm(x * .19 + 5, z * .19, 3)) * .95 + ss(-2.5, -8, x) * .3 + ss(5.5, 9, x) * .25 - path * 1.5 - ss(-22, -46, z) * .5); };

// low green tufts that came through the snow near the viewer
const TUFTS = [[1.9,-4.9,.1,70],[2.8,-5.2,.2,90],[3.9,-5.4,.15,80],[1.1,-5.9,.3,60],[4.4,-6.6,.2,90],[2.5,-6.6,.1,60],[.2,-7.2,.25,60],[5.3,-8.6,.2,90],[1.7,-8.4,.1,50],[3.3,-4.0,.1,60],[-1.9,-6.2,.2,80],[-2.8,-8.3,.15,90],[6.1,-10.2,.3,90],[-.4,-10.6,.2,70]];
export function meadow(scene, q) {
  const mk = (n, w, seg, tip, key, pick) => {
    const P = [], N = [], I = [], hs = []; for (let i = 0; i <= seg; i++) { const t = i / seg, k = tip(t) * w; P.push(-k, t, 0, k, t, 0); N.push(-.45, .3, .85, .45, .3, .85); if (i < seg) { const b = i * 2; I.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); } }
    const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setIndex(I); const A = new Float32Array(n * 4), B = new Float32Array(n * 4); let c = 0, cx, cz, left = 0, ck = 0, own = 0; const own_ = key ? [] : TUFTS.slice();
    for (let i = 0; i < n * 30 && c < n; i++) { if (left <= 0 && own_.length) { [cx, cz, ck, left] = own_.pop(); own = 1; } else if (left <= 0) { own = 0; const y = rr(-.95, .85), d = 4.4 + Math.pow(R(), .8) * 34; cx = Math.sin(y) * d; cz = -Math.cos(y) * d; if (R() > dens(cx, cz)) continue; left = 14 + R() * 34; ck = R(); } left--; const s = .32 * Math.sqrt(-2 * Math.log(R() + 1e-4)) * .7, an = R() * 6.28, x = cx + Math.cos(an) * s, z = cz + Math.sin(an) * s; const p = pick(ck, s); if (!own && dens(x, z) <= 0) continue; A.set([x, ground(x, z) - .04, z, p[0]], c * 4); B.set([Math.atan2(x, z) + rr(-1.1, 1.1), p[1], R(), p[2]], c * 4); c++; }
    g.setAttribute('ia', new T.InstancedBufferAttribute(A, 4)); g.setAttribute('ib', new T.InstancedBufferAttribute(B, 4)); g.instanceCount = c;
    const m = dress(new T.MeshStandardMaterial({ roughness: .7, side: T.DoubleSide }), { key: 'grass' + key, vPars: 'attribute vec4 ia, ib; varying vec3 vG;',
      vn: 'objectNormal = normalize(mat3(cos(ib.x), 0., -sin(ib.x), 0., 1., 0., sin(ib.x), 0., cos(ib.x)) * objectNormal);',
      v: `{ float t = position.y, h = ia.w, cs = cos(ib.x), sn = sin(ib.x); vG = vec3(t, ib.z, ib.w); vec2 w = wind(ia.xz, ib.z * 6.28) + push(ia.xyz) * 1.4; vec2 bend = vec2(sn, cs) * ib.y + w * .62; float l = length(bend) * t * .9; float c_ = 1. / (1. + l * l * .5);
        transformed = ia.xyz + vec3(cs, 0., -sn) * position.x * (.7 + .6 * ib.z) + vec3(bend.x * t * t * h * c_, t * h * c_, bend.y * t * t * h * c_); }`,
      fPars: 'varying vec3 vG;', color: `{ vec3 dry = mix(vec3(.30,.19,.075), vec3(.55,.39,.17), vG.x), gr = mix(vec3(.05,.09,.025), vec3(.15,.23,.07), vG.x), ru = mix(vec3(.17,.07,.03), vec3(.46,.20,.06), vG.x); vec3 c = vG.z < .5 ? mix(gr, dry, vG.z * 2. * (.4 + .6 * vG.x)) : mix(dry, ru, (vG.z - .5) * 2.);
        c *= (.7 + .6 * vG.y) * mix(.35, 1.1, smoothstep(0., .5, vG.x)); float f = smoothstep(.62, .95, vG.x + vG.y * .25 - .1) * .35 + (1. - smoothstep(.0, .13, vG.x)) * .5; diffuseColor.rgb = mix(c, vec3(.82,.86,.92), f); }`,
      glow: THROUGH('.95 * smoothstep(.1, .8, vG.x)') });
    const o = new T.Mesh(g, m); o.frustumCulled = false; o.receiveShadow = true; scene.add(o); return o; };
  const near = (n) => Math.round(n * q);
  return [mk(near(60000), .0052, 5, (t) => 1 - t * t * .92, 0, (k, s) => { const tall = k > .42; return [(tall ? rr(.42, .95) : rr(.16, .42)) * (1 - s * .5), rr(.1, .62), Math.min(1, Math.max(0, (k < .5 ? .06 : k > .93 ? .85 : .48) + rr(-.12, .12)))]; }),
  mk(near(4200), .017, 9, (t) => t < .62 ? .14 : .14 + Math.sin((t - .62) / .38 * Math.PI) * (.62 + .3 * Math.sin(t * 90)), 1, () => [rr(.75, 1.45), rr(.1, .38), rr(.44, .6)])];
}

export function ferns(scene, places) {
  const P = [], N = [], I = [], TT = []; for (let f = 0; f < 11; f++) { const ya = f / 11 * 6.283 + rr(-.25, .25), L = rr(.62, 1), lift = rr(.8, 1.35), cs = Math.cos(ya), sn = Math.sin(ya), n = 24, at = (t) => [L * (t * .92), L * (lift * t - lift * 1.02 * t * t * .92)];
    for (let i = 1; i < n; i++) { const t = i / n, [d, y] = at(t), [d2, y2] = at(t + .035), w = L * .26 * Math.sin(Math.pow(t, .6) * Math.PI) * (1 - t * .35) + .015; for (const s of [-1, 1]) { const b = P.length / 3, k = L * .021, tipd = d + w * .55; const pt = (dd, side, yy) => P.push(cs * dd - sn * side, yy, sn * dd + cs * side); pt(d - k, s * .004, y); pt(d + k * 1.2, s * .004, y2); pt((d + tipd) / 2 - k, s * w * .5, y + .012); pt((d + tipd) / 2 + k, s * w * .5, y + .02); pt(tipd, s * w, y - w * .28); for (let q = 0; q < 5; q++) { const nn = v3(-sn * s * .3 + cs * .2, .9, cs * s * .3 + sn * .2).normalize(); N.push(nn.x, nn.y, nn.z); TT.push(t); } I.push(b, b + 1, b + 2, b + 1, b + 3, b + 2, b + 2, b + 3, b + 4); } } }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('ft', new T.Float32BufferAttribute(TT, 1)); g.setIndex(I);
  const m = dress(new T.MeshStandardMaterial({ roughness: .65, side: T.DoubleSide }), { key: 'fern', vPars: 'attribute float ft; varying float vT, vK;', v: '{ vT = ft; vec3 o_ = instanceMatrix[3].xyz; vK = o_.x > .5 && o_.x < 5.5 && o_.z > -9.6 ? .2 + .2 * fract(o_.x * 7.) : fract(o_.x * 7.31 + o_.z * 3.77); vec2 w_ = wind(o_.xz, o_.x * 5.) + push(o_); float c = cos(vK * 6.28 + o_.x); transformed.xz += w_ * ft * ft * .13; transformed.y += sin(uT * 2.3 + position.x * 5. + o_.x) * ft * .018; }',
    fPars: 'varying float vT, vK;', color: '{ vec3 g_ = mix(vec3(.05,.10,.025), vec3(.15,.27,.06), vT), r_ = mix(vec3(.15,.06,.022), vec3(.34,.145,.045), vT); diffuseColor.rgb = mix(g_, r_, step(.52, vK) * .92) * (.6 + .7 * vT); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.82,.87,.93), smoothstep(.6, .78, vn(vWP * 9.)) * .55); }', glow: THROUGH('.4') });
  const l = []; const p = (x, z, s) => l.push([x, ground(x, z) - .02, z, s, R() * 6.28, rr(-.1, .1), rr(-.1, .1)]);
  (places || [[-4.5,-8,.75],[-2.7,-9.8,.7],[-5.7,-6.4,.9],[6.6,-8.4,.9],[7.4,-9.6,.8],[5.9,-10.4,.6],[8,-14.6,.9],[-1.9,-14.9,.7],[-3.2,-16.4,.85],[8.5,-16.4,.8],[-6.9,-9.6,1],[-2.3,-5.2,.62],[4.6,-5.6,.6],[5.4,-6.8,.75],[2.35,-5.3,.5],[3.5,-6.2,.62],[1.55,-6.3,.42],[5,-9.2,.6],[.7,-9.2,.5],[3.0,-4.3,.42]]).forEach((a) => p(...a));
  for (let i = 0; i < 2000 && l.length < 44; i++) { const y = rr(-.95, .85), d = rr(5, 26), x = Math.sin(y) * d, z = -Math.cos(y) * d; if (dens(x, z) > .05 && R() < dens(x, z) * .8) p(x, z, rr(.45, .95)); } inst(scene, g, m, l, true);
}

export function umbels(scene, places) {
  const P = [], N = [], K = [], I = []; const tube = (a, b, r0, r1, k) => { const d = b.clone().sub(a).normalize(), u = v3(d.y, -d.x, .01).normalize(), w = d.clone().cross(u), o = P.length / 3; for (const [p, r] of [[a, r0], [b, r1]]) for (let i = 0; i < 4; i++) { const n = u.clone().multiplyScalar(Math.cos(i * 1.5708)).addScaledVector(w, Math.sin(i * 1.5708)); P.push(...p.clone().addScaledVector(n, r).toArray()); N.push(...n.toArray()); K.push(k); } for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; I.push(o + i, o + j, o + i + 4, o + j, o + j + 4, o + i + 4); } };
  const cap = (c, r) => { const g = new T.SphereGeometry(r, 9, 6), o = P.length / 3, p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i); P.push(c.x + p.getX(i), c.y + (y > 0 ? y * .75 : y * .25), c.z + p.getZ(i)); N.push(g.attributes.normal.getX(i), g.attributes.normal.getY(i), g.attributes.normal.getZ(i)); K.push(1); } for (const i of g.index.array) I.push(i + o); };
  const head = (b, s, n) => { for (let i = 0; i < n; i++) { const a = i * 2.4, q = Math.sqrt(i / n) * s, e = v3(b.x + Math.cos(a) * q, b.y + s * .75 - q * q / s * .4, b.z + Math.sin(a) * q); tube(b, e, .003, .0025, 0); cap(e, s * .2 * rr(.8, 1.15)); } };
  const s0 = v3(0, 0, 0), s1 = v3(.03, .55, .02), s2 = v3(.02, 1, 0); tube(s0, s1, .009, .007, 0); tube(s1, s2, .007, .005, 0); head(s2, .125, 13); const b1 = v3(.2, .82, .08); tube(s1, b1, .005, .004, 0); head(b1, .08, 8);
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('k', new T.Float32BufferAttribute(K, 1)); g.setIndex(I);
  const m = dress(new T.MeshStandardMaterial({ roughness: .8 }), { key: 'umbel', vPars: 'attribute float k; varying float vK;', v: '{ vK = k; vec3 o_ = instanceMatrix[3].xyz; vec2 w_ = wind(o_.xz, o_.x * 9.) + push(o_); float y = position.y; transformed.xz += w_ * y * y * .24; }', fPars: 'varying float vK;', color: 'diffuseColor.rgb = mix(vec3(.085,.06,.035), vec3(.80,.91,.95), vK);', glow: '{ vec3 v_ = normalize(vWP - cameraPosition); totalEmissiveRadiance += vec3(1.,.6,.32) * .5 * vK * pow(max(dot(v_, uSun), 0.), 5.) * .6; }' });
  const l = []; (places || [[-3.3,-5.9,.8],[-3.1,-6.6,.95],[5.7,-8.1,.85]]).forEach(([x, z, s]) => l.push([x, ground(x, z), z, s, R() * 6, rr(-.1, .1), rr(-.1, .1)]));
  for (let i = 0; i < 3000 && l.length < 46; i++) { const y = rr(-.95, .85), d = rr(5.5, 30), x = Math.sin(y) * d, z = -Math.cos(y) * d; if (R() < dens(x, z) * .7) l.push([x, ground(x, z), z, rr(.6, 1.15), R() * 6, rr(-.12, .12), rr(-.12, .12)]); } inst(scene, g, m, l, true);
}

export function rocks(scene) {
  ROCKS.forEach(([x, z, w, h, d], i) => {
    const g = block(w, h, d, 300 + i * 3, { chips: 22, chip: Math.min(3, 2.6 * h), amp: .05 * Math.max(1, h * 1.4), round: Math.min(w, h, d) * .32, step: Math.max(.045, w / 26) }), m = stoneMat({ seed: 300 + i, kind: 3 }), e = new T.Mesh(g, m); e.position.set(x, ground(x, z) + h * .02, z); e.rotation.set(rr(-.2, .2), rr(0, 6), rr(-.2, .2)); e.castShadow = e.receiveShadow = true; scene.add(e); });
}
