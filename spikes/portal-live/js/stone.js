// Hewn stone from code: a rounded box, knocked about by noise, its corners struck off flat. And its material:
// two photographed rocks on three planes, worn edges, moss, snow that lies on whatever faces up, runes cut into the face.
import { T, G, dress, tex, noise, rng } from './common.js'; import { baked, B } from './bake.js';

export const block = (w, h, d, seed, o) => { const g = baked('block', () => shape(w, h, d, seed, o)); g.userData.id = B.n.block; return g; };   // the number tells lod.js which thinner one is its own
function shape(w, h, d, seed, o = {}) {
  const R = rng(seed), st = o.step || .075, n = [w, h, d].map((s) => Math.max(3, Math.min(34, Math.round(s / st)))), key = new Map(), P = [], ix = [], hf = [w / 2, h / 2, d / 2], r = o.round ?? .07;
  const vid = (i, j, k) => { const q = i * 10000 + j * 100 + k; let v = key.get(q); if (v === undefined) { v = P.length / 3; key.set(q, v); P.push((i / n[0] - .5) * w, (j / n[1] - .5) * h, (k / n[2] - .5) * d); } return v; };
  const face = (a, b, c, side) => { const m = [0, 0, 0]; for (let i = 0; i < n[a]; i++) for (let j = 0; j < n[b]; j++) { const g = (di, dj) => { m[a] = i + di; m[b] = j + dj; m[c] = side ? n[c] : 0; return vid(m[0], m[1], m[2]); }; const A = g(0, 0), B = g(1, 0), C = g(1, 1), E = g(0, 1); side ? ix.push(A, B, C, A, C, E) : ix.push(A, C, B, A, E, C); } };
  for (const s of [0, 1]) { face(0, 1, 2, s); face(1, 2, 0, s); face(2, 0, 1, s); }
  const cuts = []; for (let i = 0; i < (o.chips ?? 9); i++) { const v = new T.Vector3((R() < .5 ? -1 : 1) * (.25 + R()), (R() < .5 ? -1 : 1) * (.25 + R()), (R() < .5 ? -1 : 1) * (R() < .35 ? .1 : .25 + R())).normalize(); const sup = Math.abs(v.x) * hf[0] + Math.abs(v.y) * hf[1] + Math.abs(v.z) * hf[2]; cuts.push([v, sup - (.05 + R() * R() * .22) * (o.chip ?? 1)]); }
  const V = P.length / 3, edge = new Float32Array(V), p = new T.Vector3(), q = new T.Vector3(), e = new T.Vector3(), amp = o.amp ?? .05;
  for (let i = 0; i < V; i++) {
    p.fromArray(P, i * 3); q.set(...[0, 1, 2].map((a) => Math.max(-hf[a] + r, Math.min(hf[a] - r, p.getComponent(a))))); e.copy(p).sub(q); const l = e.length() || 1; e.divideScalar(l); p.copy(q).addScaledVector(e, Math.min(l, r));
    const ds = [0, 1, 2].map((a) => hf[a] - Math.abs(p.getComponent(a))).sort((a, b) => a - b); edge[i] = Math.max(0, 1 - ds[1] / .13);
    const s = seed * 1.7, b = noise(p.x * 1.6 + s, p.y * 1.6, p.z * 1.6) * amp * 1.5 + noise(p.x * 4.3, p.y * 4.3 + s, p.z * 4.3) * amp * .8 + noise(p.x * 9, p.y * 9 + s, p.z * 9) * amp * .35; p.addScaledVector(e, b);
    for (const [v, c] of cuts) { const k = p.dot(v) - c - noise(p.x * 5 + s, p.y * 5, p.z * 5) * .02; if (k > 0) { p.addScaledVector(v, -k); edge[i] = Math.max(edge[i], .55 - k * 4); } }
    if (o.warp) o.warp(p); p.toArray(P, i * 3);
  }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('edge', new T.BufferAttribute(edge, 1)); g.setIndex(ix); g.computeVertexNormals(); return g;
}

const cache = {}; const t = (n, s) => cache[n] ||= tex(n, s);
export const NOSEG = () => Array.from({ length: 5 }, () => new T.Vector4(0, 99, 0, 99));
/** o: { seed, segs, rc:[x,y], rs, sigil, off:[x,y], kind: 0 stone | 1 wood | 2 iron | 3 boulder } */
export function stoneMat(o) {
  const u = { uOff: { value: new T.Vector3(o.seed * 1.37 % 7, o.seed * 2.11 % 5, o.seed * .77 % 9) }, uSeg: { value: o.segs || NOSEG() }, uRc: { value: new T.Vector3(...(o.rc || [0, 0]), o.rs || 1) }, uGlow: { value: 0 }, uSeam: { value: 0 }, uSnow: { value: 1 }, uDoor: { value: new T.Vector3(...(o.off || [0, 0]), 0) }, uPl: { value: o.plank || 0 }, uHalf: { value: o.half || .3 },
    tA: { value: t('stone_d', true) }, tAn: { value: t('stone_n') }, tB: { value: t(o.kind === 3 ? 'moss_d' : 'dark_d', true) }, tBn: { value: t(o.kind === 3 ? 'moss_n' : 'dark_n') }, tH: { value: t('stone_h') }, tW: { value: t('wood_d', true) }, tWn: { value: t('wood_n') } };
  const K = o.kind || 0, m = new T.MeshStandardMaterial({ roughness: .85, metalness: K === 2 ? .75 : 0 }); m.defines = { KIND: K, ...(o.sigil ? { SIGIL: 1 } : {}), ...(o.segs ? { RUNES: 1 } : {}), ...(o.gild ? { GILD: 1 } : {}) }; m.userData.u = u;
  return dress(m, { key: `stone${K}${o.sigil ? 's' : ''}${o.segs ? 'r' : ''}${o.gild ? 'g' : ''}`, u,
    vPars: 'attribute float edge; varying float vE; varying vec3 vO, vN; uniform float uSnow; uniform vec3 uOff;',
    v: `vE = edge; vO = position; vN = normal; { mat3 m3 = mat3(modelMatrix); vec3 wn = normalize(m3 * normal); vec3 w0 = (modelMatrix * vec4(position, 1.)).xyz;
      float s = smoothstep(.55, .9, wn.y - (1. - uSnow) * .8) * smoothstep(.25, .6, vn(w0.xz * 1.6 + uOff.xy) + .22); transformed += (vec3(0., 1., 0.) * m3) * s * (.045 + .05 * vn(w0.xz * 3.)); }`,
    fPars: `varying float vE; varying vec3 vO, vN; uniform sampler2D tA, tAn, tB, tBn, tH, tW, tWn; uniform vec3 uOff, uRc, uDoor; uniform vec4 uSeg[5]; uniform float uGlow, uSeam, uSnow, uPl, uHalf; uniform mat3 normalMatrix;
      float cut_, dist_, snow_; vec3 on_;
      vec4 tri(sampler2D t, vec3 p, vec3 w){ return texture2D(t, p.zy) * w.x + texture2D(t, p.xz) * w.y + texture2D(t, p.xy) * w.z; }
      vec3 triN(sampler2D t, vec3 p, vec3 w, vec3 n, float k){ vec3 a = texture2D(t, p.zy).xyz * 2. - 1., b = texture2D(t, p.xz).xyz * 2. - 1., c = texture2D(t, p.xy).xyz * 2. - 1.;
        return normalize(n + (vec3(0., a.y, a.x) * w.x + vec3(b.x, 0., b.y) * w.y + vec3(c.x, c.y, 0.) * w.z) * k); }
      float sg(vec2 p, vec4 s){ vec2 a = p - s.xy, b = s.zw - s.xy; return length(a - b * clamp(dot(a, b) / dot(b, b), 0., 1.)); }
      float bx(float a, float b){ return max(a, b); }
      // the door's own mark: a double ring with notches, a lozenge with a heart, a spine that runs to the threshold
      float sigil(vec2 p){ vec2 q = p - vec2(0., 3.55); float r = length(q), d = min(abs(r - 1.30), abs(r - .98)); float an = atan(q.y, q.x), k = 6.28318 / 24.; float a = mod(an + k * .5, k) - k * .5;
        d = min(d, max(abs(a) * r, abs(r - 1.14) - .1)); vec2 l = abs(q); d = min(d, abs(l.x * .82 + l.y * .57 - .42)); d = min(d, abs(r - .11));
        d = min(d, max(abs(q.x), max(q.y + 1.3, -q.y - 3.2))); vec2 z = abs(p - vec2(0., 1.35)); d = min(d, abs(z.x * .82 + z.y * .57 - .25)); 
        for(int i = 0; i < 3; i++){ float y = 1.98 - float(i) * .62 - step(.5, float(i)) * .3; vec2 e = vec2(abs(p.x), p.y - y); d = min(d, sg(e, vec4(0., 0., .27, .22))); }
        d = min(d, sg(vec2(abs(q.x), q.y), vec4(0., 1.52, .42, 2.02))); d = min(d, sg(vec2(abs(q.x), q.y), vec4(.42, 2.02, .25, 2.3))); return d; }
      // three strands plaited between two rails: the band on the plain stones, once gilded
      float braid(vec2 p){ float d = abs(abs(p.y) - .225), w = 6.28318 / .66; for(int i = 0; i < 3; i++){ float a = p.x * w + float(i) * 2.0944, s = .145 * w * cos(a); float e = abs(p.y - .145 * sin(a)) / sqrt(1. + s * s); d = min(d, abs(e - .012)); } return max(d, abs(p.x) - uHalf); }
      float cutD(vec2 p){
      #ifdef GILD
        return uDoor.x > .5 ? braid(p) : braid(p.yx);
      #endif
      #ifdef SIGIL
        return sigil(p + uDoor.xy);
      #endif
      #ifdef RUNES
        vec2 q = (p - uRc.xy) / uRc.z; float d = 9.; for(int i = 0; i < 5; i++) d = min(d, sg(q, uSeg[i])); return d * uRc.z;
      #endif
        return 9.; }`,
    color: `on_ = normalize(vN); vec3 tw_ = pow(abs(on_), vec3(5.)); tw_ /= tw_.x + tw_.y + tw_.z; vec3 op_ = vO * .42 + uOff; vec3 wn_ = inverseTransformDirection(normalize(normalMatrix * on_), viewMatrix); float hh_ = gh(vWP.xz);
      #if KIND == 1
        float gu_ = (uPl + .5) * .2 + clamp(vO.x / (uHalf * 2.), -.47, .47) * .185; vec2 wu_ = vec2(gu_, vO.y * .42 + uOff.y); vec3 a_ = texture2D(tW, wu_).rgb; if(abs(on_.x) > .7) a_ = texture2D(tW, vec2(uPl * .2 + .1 + vO.z * .3, vO.y * .42)).rgb;
        float l_ = dot(a_, vec3(.33)); a_ = mix(a_ * vec3(1.18, .98, .8), vec3(l_) * vec3(1.35, 1.12, .92), .4) * 1.5; a_ *= .75 + .5 * fb(vec2(vO.x * 6., vO.y * .8) + uOff.xy); a_ = mix(a_, a_ * vec3(1.8, 1.65, 1.5), vE * .35);
      #elif KIND == 2
        vec3 a_ = vec3(.085,.066,.05) * (.6 + fb(vO * 7. + uOff)); a_ = mix(a_, vec3(.16,.065,.03), smoothstep(.5, .75, fb(vO * 3.1 + uOff.yzx)) * .8); a_ *= .4 + 1.5 * dot(tri(tA, vO * 1.9 + uOff, tw_).rgb, vec3(.33)); a_ = mix(a_, vec3(.22,.2,.19), vE * .3);
      #else
        vec3 A_ = tri(tA, op_, tw_).rgb, B_ = tri(tB, op_ * 1.1 + .37, tw_).rgb; float n_ = fb(vO * .9 + uOff); float gA_ = dot(A_, vec3(.33));
        #if KIND == 3
        vec3 a_ = mix(vec3(gA_) * vec3(.72,.71,.71), B_ * vec3(.75,.82,.75), smoothstep(.36, .6, n_)); a_ *= 1.35 * (.35 + 1.5 * dot(tri(tA, op_ * 4.3 + .7, tw_).rgb, vec3(.33)) / max(.12, .5));
        #else
        vec3 a_ = mix(mix(vec3(gA_), A_, .45) * vec3(.60,.59,.59), B_ * vec3(2.5, 2.5, 2.6), smoothstep(.38, .62, n_) * .62);
        #endif
        a_ *= mix(.62, 1.18, smoothstep(.25, .75, tri(tH, op_, tw_).r)); a_ = mix(a_, a_ * 1.55 + .015, vE * smoothstep(.3, .6, fb(vO * 6.)) * .6);
        float mo_ = smoothstep(.56, .72, fb(vWP * .0 + vO * 1.7 + uOff.zxy) + wn_.y * .14 + (1. - gA_) * .1 - .02); a_ = mix(a_, vec3(.075,.085,.03) * (.5 + 1.3 * vn(vO * 38.)), mo_ * .82);
      #endif
      dist_ = on_.z > .55 ? cutD(vO.xy) : 9.; float cw_ = ${o.sigil ? '.042' : '.046'}; cut_ = 1. - smoothstep(cw_ * .45, cw_, dist_ + (vn(vO.xy * 30.) - .5) * .008); 
      #ifdef GILD
        float gd_ = cut_ * smoothstep(.36, .52, fb(vO * 4. + uOff)); a_ = mix(a_ * (1. - cut_ * .7), vec3(.42,.29,.12) * (.6 + .7 * vn(vO * 31.)), gd_);
      #else
        a_ *= 1. - cut_ * .72;
      #endif
      snow_ = smoothstep(.44, .66, wn_.y + (fb(vWP.xz * 2.2) - .5) * .7 + (vn(vWP.xz * 17.) - .5) * .12 - (1. - uSnow) * .8); 
      #if KIND == 3
        { float cr_ = tri(tH, op_ * 2.6, tw_).r + (vn(vWP * 41.) - .5) * .35; snow_ = smoothstep(.50, .575, wn_.y + (fb(vWP.xz * 2.2) - .5) * .6 - (cr_ - .5) * .34); }
      #endif
      float bank_ = 1. - smoothstep(.05, .13, vWP.y - hh_ - (fb(vO.xz * 2. + vO.y) - .42) * .5 + (vn(vWP * 23.) - .5) * .05); snow_ = max(snow_, bank_ * .95 * smoothstep(-.35, .1, wn_.y)); snow_ *= 1. - uSeam * .4;
      a_ = mix(a_, a_ * .6, smoothstep(.5, .15, vWP.y - hh_) * (1. - snow_)); float wt_ = smoothstep(1.1, .15, vWP.y - uPool + (fb(vWP * 1.4) - .5) * 1.2); snow_ *= 1. - wt_; a_ *= 1. - wt_ * .55; diffuseColor.rgb = mix(a_, vec3(.86,.89,.94), snow_);`,
    rough: `{ float w_ = fb(vO * 1.3 + uOff.yxz); roughnessFactor = ${K === 2 ? '.5 + .3 * w_' : K === 1 ? '.72' : 'mix(.92, .5, smoothstep(.45, .7, w_))'}; roughnessFactor = mix(roughnessFactor, .8, snow_); roughnessFactor = mix(roughnessFactor, .2, wt_); }`,
    metal: `metalnessFactor *= 1. - snow_;
      #ifdef GILD
        metalnessFactor = gd_ * .75 * (1. - snow_); roughnessFactor = mix(roughnessFactor, .38, gd_);
      #endif`,
    normal: `{ vec3 n_ = on_;
      #if KIND == 1
        vec3 t_ = texture2D(tWn, wu_).xyz * 2. - 1.; n_ = normalize(n_ + vec3(t_.xy, 0.) * 1.3 * (1. - snow_));
      #elif KIND == 2
        n_ = normalize(n_ + (vec3(vn(vO * 28.), vn(vO * 28. + 9.), vn(vO * 28. + 21.)) - .5) * .35); n_ = triN(tBn, vO * 1.7 + uOff, tw_, n_, 1.3);
      #else
        n_ = triN(tAn, op_, tw_, n_, 1.6 * (1. - snow_ * .8)); n_ = triN(tBn, op_ * 1.1 + .37, tw_, n_, .6 * (1. - snow_ * .9));
      #endif
        if(dist_ < .09){ vec2 e = vec2(.006, 0.); vec2 g_ = vec2(cutD(vO.xy + e.xy) - cutD(vO.xy - e.xy), cutD(vO.xy + e.yx) - cutD(vO.xy - e.yx)) / .012; float s_ = smoothstep(.0, .012, dist_) * smoothstep(.066, .044, dist_); n_ = normalize(n_ - vec3(g_, 0.) * s_ * 1.5); }
        normal = normalize(normalMatrix * n_); if(snow_ > .01){ vec3 sn_ = normalize((viewMatrix * vec4(normalize(wn_ + vec3(vn(vWP.xz * 9.) - .5, 1.1, vn(vWP.zx * 9.) - .5) + (vec3(vn(vWP * 63.), .5, vn(vWP.zxy * 63.)) - .5) * .42), 0.)).xyz); normal = normalize(mix(normal, sn_, snow_ * .75)); } }`,
    glow: `{ float fl_ = .72 + .28 * sin(uT * 1.7 + vWP.y * 1.3) * vn(vO.xy * 2.5 + uT * .5); float core_ = 1. - smoothstep(.002, .017, dist_ + (vn(vO.xy * 22.) - .5) * .008);
      totalEmissiveRadiance += (RUNE * cut_ * (.55 + .5 * vn(vO.xy * 9. - uT * .4)) + vec3(.34,.70,1.) * core_ * 2.6) * uGlow * fl_; if(dist_ < 2.) totalEmissiveRadiance += RUNE * diffuseColor.rgb * exp(-dist_ * 8.) * 1.5 * uGlow * (1. - cut_);
      float sm_ = smoothstep(.55, 1., vE) * smoothstep(.35, .65, vn(vO * 5. + uT * .8)); totalEmissiveRadiance += RUNE * sm_ * uSeam * 2.2; }` });
}
