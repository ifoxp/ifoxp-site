// What lives at the falls: the games, each called out of the water as a figure, and the water giving way to the pointer.
// Made only once the world is on the screen, a piece at a time, so the opening does not wait for it.
import { T, G, LIGHT, ground, ss } from '../common.js';
import { F, at } from '../falls/place.js'; import { Liquid } from '../falls/liquid.js'; import { FIGURES } from '../falls/shapes.js';
const rest = () => new Promise((ok) => setTimeout(ok, 60));
export class Games {
  constructor(o) { Object.assign(this, o); this.ready = false; this.want = null; this.cut = []; this.ray = new T.Raycaster(); this.hp = new T.Vector3(); this.wp = new T.Plane(new T.Vector3(0, 1, 0), 0); this.fp = new T.Plane().setFromNormalAndCoplanarPoint(F.n, at(0, 2)); }
  make() { return this.making ||= (async () => { const { gpu, cam, pp, low, nt } = this, n0 = gpu.all.length, l = new Liquid(gpu, cam, pp, low ? 192 : 288, nt), s = new T.Scene(), g = new T.PlaneGeometry(2, 2); gpu.all.slice(n0).forEach((m) => s.add(new T.Mesh(g, m))); if (this.weak()) l.part(.42);
    await Promise.all([gpu.r.compileAsync(s, gpu.c), ...[...l.sp, l.pz, l.pt].map((p) => gpu.r.compileAsync(p.s, cam))]); for (const k in FIGURES) { do await rest(); while (this.busy?.()); l.get(k); } this.liq = l; this.size(); this.ready = true; if (this.want) l.call(this.want, this.t); })(); }
  size() { if (this.liq) this.liq.size(...this.wh(), this.weak() ? 2 : 1); }
  call(n, t) { this.t = t; this.want = n; if (this.ready) this.liq.call(n, t); else if (n) this.make(); }
  get live() { return this.ready && this.liq.live; }
  before(t, dt, m, here) {
    this.t = t; const { pool, cut, hp } = this; pool.push.set(0, 0, 0, 0); pool.drops[3].w = 0; cut.length = 0; G.uHit.value.y = -99;
    if (here && Math.abs(m.x) <= 1) { this.ray.setFromCamera(m, this.cam); const r = this.ray.ray, h = r.intersectPlane(this.wp, hp), wl = this.wl; if (h && hp.z > -40 && ground(hp.x, hp.z) <= 0) { if (wl) { const vx = (hp.x - wl.x) / dt, vz = (hp.z - wl.z) / dt, sp = Math.min(1, Math.hypot(vx, vz) / 6), c = (v) => Math.max(-9, Math.min(9, v)) * dt * 5; if (sp > .02) { pool.push.set(hp.x, hp.z, c(vx), c(vz)); pool.drops[3].set(hp.x, hp.z, .45, sp * .9); } } (this.wl ||= new T.Vector3()).copy(hp); } else this.wl = null;
      if (r.intersectPlane(this.fp, hp)) { const x = (hp.x - F.p.x) * F.t.x + (hp.z - F.p.z) * F.t.z; if (x > -8 && x < 8 && hp.y > .5 && hp.y < 19) { this.hand ||= [x, 1, hp.y, 1, 1.7]; this.hand[0] = x; this.hand[2] = hp.y; cut.push(this.hand); } else this.hand = null; } } else this.wl = this.hand = null;
    if (!this.ready) return cut; const q = this.liq; q.update(t, dt, LIGHT); const on = q.now ? 1 : 0, h = q.home, L = pool.drops; for (let i = 0; i < 3; i++) L[i].set(h.x + (Math.random() - .5) * 7, h.z + (Math.random() - .5) * 3, .3 + Math.random() * .3, q.live && Math.random() < .5 ? (on ? .1 : .5 * ss(2.4, .6, t - q.t1) * ss(.3, .7, t - q.t1)) : 0); return cut;
  }
  keep(on) { const u = this.fall.u; u.uKeep.value = on && this.live ? 1 : 0; if (this.live) { u.tK_.value = this.liq.mk[1].texture; u.uRs.value.copy(this.pool.u.uRes.value); } }
  draw() { if (this.live) this.liq.draw(LIGHT, this.skyT); }
}
