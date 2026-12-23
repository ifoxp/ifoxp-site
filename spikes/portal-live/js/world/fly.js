// The flights: one camera, one world. Every place has a stand (where the eye comes to rest) and a way in from the summit;
// from place to place it goes up out of one way and down into the other. Nothing here is recorded: it is a curve and a clock.
import { T, ss } from '../common.js';
import { TEMPLE } from './land.js';
// x z, height over the ground, yaw, pitch, fov; ty tp: how the look turns on a tall screen; via: the way in from the summit [x, y, z];
// sh: the box the sun's shadows are drawn for [x, z, half side]; sway: how far the eye follows the pointer
export const PLACES = {
  portal: { x: 50, z: 119, h: 3, yaw: -.10, pitch: .10, fov: 45, ty: .14, tp: -.05, via: [[53, 60, 168], [44, 44, 146]], sh: [50, 104, 62], sway: .6 },
  house: { x: -24, z: 129, h: 2.7, yaw: -.80, pitch: .03, fov: 42, ty: .21, tp: -.04, via: [[44, 60, 166], [10, 40, 144]], sh: [-36, 108, 60], sway: .6 },
  stones: { x: -1.5, z: 102.5, h: 2.3, yaw: -.80, pitch: .05, fov: 47, ty: .19, tp: -.23, via: [[46, 60, 166], [18, 42, 124]], sh: [-14, 84, 60], sway: .5 },
  falls: { x: 0, z: 10.6, h: 1.62, yaw: .10, pitch: .125, fov: 38, ty: .17, tp: .02, via: [[36, 57, 150], [-4, 47, 92], [-6, 30, 40]], sh: [2, -20, 60], sway: .8 },
  temple: { x: -95, z: 10, h: 14, yaw: -.75, pitch: .20, fov: 45, ty: .16, tp: -.02, via: [[30, 57, 148], [-28, 52, 92], [-72, 34, 48]], sh: [-140, -50, 110], sway: .9 },
};
const V = (a) => new T.Vector3(...a), near = (a, b) => b + Math.atan2(Math.sin(a - b), Math.cos(a - b)), _a = new T.Vector3(), _b = new T.Vector3();
// a road with no corners in it: the bends of the curve through the points are spread out until even their change is even
export function smooth(pts) { const c = new T.CatmullRomCurve3(pts, false, 'centripetal'); c.arcLengthDivisions = 300; const n = 72, P = c.getSpacedPoints(n), Q = P.map((p) => p.clone()); for (let k = 0; k < 46; k++) { for (let i = 1; i < n; i++) Q[i].copy(P[i - 1]).add(P[i + 1]).multiplyScalar(.25).addScaledVector(P[i], .5); for (let i = 1; i < n; i++) P[i].copy(Q[i]); } const o = new T.CatmullRomCurve3(P, false, 'catmullrom', .5); o.arcLengthDivisions = 600; return o; }
export class Fly {
  constructor(base, ground, home) {
    this.b = base; this.at = 'summit'; this.on = false; this.roll = 0; this.k = 1; this.vel = 0; this.home = { p: base.e.clone(), yaw: base.yaw, pitch: base.pitch, fov: base.fov, ty: 0, tp: .045, sway: .9, sh: home, via: [] };
    this.P = { summit: this.home }; for (const n in PLACES) { const q = PLACES[n]; this.P[n] = { ...q, p: new T.Vector3(q.x, Math.max(0, ground(q.x, q.z)) + q.h, q.z), via: q.via.map(V) }; }
  }
  path(from, to, p0) { const A = this.P[from], B = this.P[to], up = A.via.slice().reverse(), dn = B.via.slice(); if (from !== 'summit' && to !== 'summit') { up.length = Math.min(up.length, 1); while (dn.length > 1) dn.shift(); const m = up[0].clone().lerp(dn[0], .5); m.y = Math.max(up[0].y, dn[0].y) + 5; return [p0, ...up, m, ...dn, B.p]; } return [p0, ...up, ...dn, B.p]; }
  /** sets off for a place; from the middle of another flight it simply bends away */
  go(to) {
    if (to === this.at && !this.on) return false; const b = this.b, mid = this.on, B = this.P[to], p0 = b.e.clone(); let pts;
    if (mid) { const last = B.via.at(-1), v = this.dir.clone().multiplyScalar(Math.min(14, this.vel * .8)); pts = [p0, p0.clone().add(v), ...(last && last.distanceTo(p0) > 14 && p0.distanceTo(B.p) > last.distanceTo(B.p) ? [last] : []), B.p]; } else pts = this.path(this.at, to, p0);
    this.c = smooth(pts); this.len = this.c.getLength(); this.dur = Math.max(3.6, 2.6 + Math.sqrt(this.len) * .30); this.a = mid ? Math.min(1.6, this.vel * this.dur / this.len) : 0;
    this.f = { yaw: b.yaw, pitch: b.pitch, fov: b.fov, ty: b.ty, tp: b.tp, sway: b.sway }; this.from = this.at; this.at = to; this.on = true; this.t = 0; this.k = 0; this.ly = b.yaw; this.dir = new T.Vector3(); return true;
  }
  jump(to) { const b = this.b, B = this.P[to]; b.e.copy(B.p); for (const n of ['yaw', 'pitch', 'fov', 'ty', 'tp', 'sway']) b[n] = B[n]; this.from = this.at; this.at = to; this.on = false; this.k = 1; this.roll = 0; }
  step(dt) {
    if (!this.on) return; const b = this.b, B = this.P[this.at], f = this.f; this.t += dt; const u = this.k = Math.min(1, this.t / this.dur), a = this.a, u3 = u * u * u, s = Math.min(1, a * (u - 6 * u3 + 8 * u3 * u - 3 * u3 * u * u) + u3 * (10 - 15 * u + 6 * u * u));
    _a.copy(b.e); this.c.getPointAt(s, b.e); this.vel = _a.distanceTo(b.e) / Math.max(dt, .001); this.c.getTangentAt(Math.min(1, s + .05), this.dir);
    // the look goes from the old view to the new one; on the way in it leans to where the eye is going
    const w = ss(.08, .86, u), by = f.yaw + (near(B.yaw, f.yaw) - f.yaw) * w, bp = f.pitch + (B.pitch - f.pitch) * w, ty = near(Math.atan2(this.dir.x, -this.dir.z), by), tp = Math.asin(this.dir.y) * .62;
    const lean = ss(.04, .32, u) * ss(.98, .5, u) * ss(1.5, .5, Math.abs(ty - by)); b.yaw = by + (ty - by) * lean * .8; b.pitch = bp + (tp - bp) * lean * .85;
    b.fov = f.fov + (B.fov - f.fov) * w + Math.sin(u * Math.PI) ** 2 * 6; b.ty = f.ty + (B.ty - f.ty) * w; b.tp = f.tp + (B.tp - f.tp) * w; b.sway = Math.min(B.sway, f.sway) * (1 - Math.sin(u * Math.PI)) + B.sway * Math.sin(u * Math.PI) * w * .4;
    const r = (b.yaw - this.ly) / Math.max(dt, .001); this.ly = b.yaw; this.roll += (Math.max(-.1, Math.min(.1, -r * .16)) * Math.sin(u * Math.PI) - this.roll) * (1 - Math.exp(-dt * 3));
    if (u >= 1) { b.e.copy(B.p); for (const n of ['yaw', 'pitch', 'fov', 'ty', 'tp', 'sway']) b[n] = B[n]; b.yaw = B.yaw; this.on = false; this.roll = 0; this.vel = 0; }
  }
}
