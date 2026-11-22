import { Vector3, type Object3D } from 'three';

const SPEED = 4.5;        // m/s along the flight
const LIFT = 1.6;         // extra height at the top of the arc, plus a share of the distance
const BOB = 0.08;         // hover bob, metres
const CAST_S = 2.4;       // how long the magic lasts after landing

/**
 * The fox guide flies by magic: it floats with a gentle bob, flies to each
 * stop on a smooth arc, leaning into the flight with its tail streaming, and
 * on arrival casts a spell at the project (sparkles from its paw to the
 * model; the island makes the model answer through onArrive). Parts come
 * from the scene by name (art/scenes/islands/fox.py).
 */
export function createFox(node: Object3D, opts: { onArrive?(target: Vector3): void } = {}): {
  /** Fly to `dest`; on arrival turn to face `look` (the project) if given. */
  flyTo(dest: Vector3, look?: Vector3): void;
  update(t: number, dt: number): void;
  readonly moving: boolean;
  /** 0 when idle, else how far through its cast (0..1]. */
  readonly casting: number;
} {
  const part = (n: string) => node.getObjectByName(n) ?? null;
  const tail = part('fox_tail'), head = part('fox_head'), ring = part('fox_ring');
  const ears = [part('fox_ear_l'), part('fox_ear_r')];
  const paws = ['fox_leg_fl', 'fox_leg_fr', 'fox_leg_bl', 'fox_leg_br'].map(part);
  const home = node.position.clone();   // where it hovers when not flying
  let from = home.clone(), to = home.clone(), u = 1, length = 0;
  let cast = 0, target: Vector3 | null = null, look: Vector3 | null = null;
  const tmp = new Vector3(), prev = new Vector3();

  const arc = (k: number, out: Vector3) => {
    const s = k * k * (3 - 2 * k);  // ease in and out
    out.lerpVectors(from, to, s);
    out.y += Math.sin(Math.PI * k) * (LIFT + length * 0.12);
    return out;
  };

  return {
    get moving() { return u < 1; },
    get casting() { return cast > 0 ? Math.min(1, cast / CAST_S) : 0; },
    flyTo(dest, at) {
      look = at ? at.clone() : null;
      from = home.clone();
      to = dest.clone();
      length = from.distanceTo(to);
      u = length < 0.05 ? 1 : 0;
      target = dest.clone();
      cast = 0;
      if (u >= 1) { home.copy(to); cast = 1e-6; opts.onArrive?.(target); }
    },
    update(t, dt) {
      if (u < 1) {
        prev.copy(node.position);
        u = Math.min(1, u + (dt * SPEED) / Math.max(1, length * 1.2));
        arc(u, home);
        tmp.subVectors(home, prev);
        // the nose is three's +z (Blender's -y after the glTF axis change)
        if (tmp.lengthSq() > 1e-8) node.rotation.y = Math.atan2(tmp.x, tmp.z);
        node.rotation.x = Math.max(-0.35, Math.min(0.35, -tmp.y / Math.max(dt, 1e-3) * 0.08));
        if (u >= 1) { cast = 1e-6; node.rotation.x = 0; if (target) opts.onArrive?.(target); }
      } else if (cast > 0) {
        cast += dt;
        if (cast > CAST_S) cast = 0;
      }
      if (u >= 1 && look) {  // perched: turn to face the project, smoothly
        const want = Math.atan2(look.x - home.x, look.z - home.z);
        let d = want - node.rotation.y;
        d = Math.atan2(Math.sin(d), Math.cos(d));
        node.rotation.y += d * Math.min(1, dt * 6);
      }
      // float: the hover bob rides on top of the flight
      node.position.copy(home);
      node.position.y += Math.sin(t * 2.2) * BOB;
      const flying = u < 1;
      if (tail) tail.rotation.x = flying ? 0.5 + Math.sin(t * 9) * 0.1 : Math.sin(t * 1.6) * 0.12;
      if (tail) tail.rotation.y = Math.sin(t * (flying ? 7 : 1.3)) * (flying ? 0.12 : 0.25);
      if (head) head.rotation.z = Math.sin(t * 0.9) * 0.06;
      ears.forEach((e, i) => { if (e) e.rotation.x = Math.max(0, Math.sin(t * 3.1 + i * 2)) ** 8 * 0.4 - (flying ? 0.35 : 0); });
      paws.forEach((p, i) => { if (p) p.rotation.x = flying ? 0.6 : Math.sin(t * 2.2 + i) * 0.1; });
      // the front-right paw raises to cast
      if (paws[1] && cast > 0) paws[1].rotation.x = -1.2 * Math.sin(Math.PI * Math.min(1, cast / CAST_S));
      if (ring) { ring.rotation.y = t * 1.5; ring.scale.setScalar(1 + 0.08 * Math.sin(t * 3)); }
    },
  };
}

/** Sparkle i of a cast at age a (0..1): from the paw to the target on a twisting path. */
export function sparkle(i: number, a: number, from: Vector3, to: Vector3, out: Vector3): Vector3 {
  out.lerpVectors(from, to, a);
  const swirl = (1 - a) * 0.5;
  out.x += Math.cos(i * 2.4 + a * 9) * swirl;
  out.y += Math.sin(Math.PI * a) * 0.8 + Math.sin(i * 1.7 + a * 7) * swirl * 0.5;
  out.z += Math.sin(i * 2.4 + a * 9) * swirl;
  return out;
}
