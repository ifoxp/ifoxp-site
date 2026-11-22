import { Vector3, type Object3D } from 'three';
import type { Pose } from './acts';

const SPEED = 4.5;        // m/s along the flight
const LIFT = 1.6;         // extra height at the top of the arc, plus a share of the distance
const BOB = 0.06;         // hover bob, metres
const CAST_S = 2.4;       // how long the plain spell lasts after landing
const AWAY = 0.6;         // the furthest it turns from the viewer when perched (radians): seen from above, more reads as its back

/**
 * The fox guide: a chibi fox that stands like a little person and flies by
 * magic. It floats with a gentle bob, flies to each stop on a smooth arc and
 * then plays that project's act (acts.ts): poses are blended onto its pivots
 * (art/scenes/islands/fox.py). The nose is three's +z: glTF turns Blender's
 * -y (the modelled front) into +z.
 */
export function createFox(node: Object3D, opts: { onArrive?(target: Vector3): void; viewer?(): Vector3 | null } = {}): {
  /** Fly to `dest`; on arrival turn to face `look` (the project) if given. */
  flyTo(dest: Vector3, look?: Vector3): void;
  /** The act's pose while perched (null: just float). */
  pose(p: Pose | null): void;
  update(t: number, dt: number): void;
  readonly moving: boolean;
  /** 0 when idle, else how far through its plain spell (0..1]. */
  readonly casting: number;
} {
  const part = (n: string) => node.getObjectByName(n) ?? null;
  const body = part('fox_body'), head = part('fox_head'), tail = part('fox_tail'), ring = part('fox_ring');
  const ears = [part('fox_ear_l'), part('fox_ear_r')];
  const arms = [part('fox_arm_l'), part('fox_arm_r')];
  const legs = [part('fox_leg_l'), part('fox_leg_r')];
  const side = (o: Object3D | null) => (o && o.position.x < 0 ? -1 : 1);  // outward is away from the body's centre line
  const bodyY = body?.position.y ?? 0;
  const home = node.position.clone();
  let from = home.clone(), to = home.clone(), u = 1, length = 0;
  let cast = 0, target: Vector3 | null = null, look: Vector3 | null = null;
  let act: Pose | null = null;
  const tmp = new Vector3(), prev = new Vector3();
  const cur: Required<Pose> = { armL: 0, armR: 0, spreadL: 0, spreadR: 0, legs: 0, lean: 0, sit: 0, lift: 0, head: 0, turn: 0, jitter: 0, ears: 0, spin: 0 };
  let yaw = node.rotation.y;
  let landed = -1, now = 0, crouch = 0;  // when it last touched down; a crouch before take-off (s left)
  let glance = 0;  // how far its head is turned to the viewer

  const arc = (k: number, out: Vector3) => {
    const s = k * k * (3 - 2 * k);
    out.lerpVectors(from, to, s);
    out.y += Math.sin(Math.PI * k) * (Math.min(LIFT, 0.4 + length * 0.5) + length * 0.12);  // short hops stay low
    return out;
  };

  return {
    get moving() { return u < 1; },
    get casting() { return cast > 0 ? Math.min(1, cast / CAST_S) : 0; },
    pose(p) { act = p; },
    flyTo(dest, at) {
      look = at ? at.clone() : null;
      from = home.clone();
      to = dest.clone();
      length = from.distanceTo(to);
      u = length < 0.05 ? 1 : 0;
      crouch = u < 1 && landed >= 0 ? 0.22 : 0;  // a little crouch, then the jump
      target = dest.clone();
      cast = 0;
      act = null;
      if (u >= 1) { home.copy(to); cast = 1e-6; opts.onArrive?.(target); }
    },
    update(t, dt) {
      now = t;
      if (crouch > 0) crouch = Math.max(0, crouch - dt);
      const flying = u < 1 && crouch <= 0;
      if (flying) {
        prev.copy(home);
        u = Math.min(1, u + (dt * SPEED) / Math.max(1, length * 1.2));
        arc(u, home);
        tmp.subVectors(home, prev);
        if (tmp.lengthSq() > 1e-8) yaw = Math.atan2(tmp.x, tmp.z);
        node.rotation.x = Math.max(-0.35, Math.min(0.35, (tmp.y / Math.max(dt, 1e-3)) * -0.08)) + 0.25;  // leaning into the flight
        if (u >= 1) { cast = 1e-6; node.rotation.x = 0; landed = t; if (target) opts.onArrive?.(target); }
      } else if (cast > 0) {
        cast += dt;
        if (cast > CAST_S) cast = 0;
      }
      if (!flying && u >= 1 && look) {  // perched: turn to face the project, but never show the viewer its back
        let want = Math.atan2(look.x - home.x, look.z - home.z);
        const eye = opts.viewer?.();
        if (eye) {
          const v = Math.atan2(eye.x - home.x, eye.z - home.z);
          const off = Math.atan2(Math.sin(want - v), Math.cos(want - v));
          want = v + Math.max(-AWAY, Math.min(AWAY, off));
        }
        let d = want - yaw;
        d = Math.atan2(Math.sin(d), Math.cos(d));
        yaw += d * Math.min(1, dt * 6);
      }
      // the pose to reach: flying (arms back, legs together), the act, or a gentle idle
      const want: Pose = crouch > 0 ? { lean: 0.35, legs: -0.5, armL: -0.4, armR: -0.4, lift: -0.08, ears: -0.6 }
        : flying ? { armL: -0.5, armR: -0.5, legs: 0.3, ears: -0.4 }
        : act ?? { armL: 0.15 + 0.1 * Math.sin(t * 1.7), armR: 0.15 + 0.1 * Math.sin(t * 1.7 + 1), head: 0.05 * Math.sin(t * 0.8) };
      const k = 1 - Math.exp(-dt * 12);
      for (const key of Object.keys(cur) as (keyof Pose)[]) cur[key] += ((want[key] ?? 0) - cur[key]) * k;

      node.rotation.y = yaw + (flying ? 0 : cur.spin);
      node.position.copy(home);
      node.position.y += Math.sin(t * 2.2) * BOB * (1 - cur.sit) + cur.lift;
      const j = cur.jitter;
      // touching down: the body squashes and springs back
      const since = landed >= 0 ? now - landed : 99;
      const squash = since < 1.2 ? 0.16 * Math.exp(-since * 6) * Math.cos(since * 16) : 0;
      if (body) {
        body.rotation.set(cur.lean + j * Math.sin(t * 53), j * Math.sin(t * 47), j * Math.sin(t * 61));
        body.position.y = bodyY - 0.15 * cur.sit;
        body.scale.set(1 + squash * 0.7, 1 - squash, 1 + squash * 0.7);
      }
      // arms hang along -y; a negative x-rotation swings them forward, z-rotation spreads them out
      const [al, ar] = arms;
      if (al) al.rotation.set(-cur.armL, 0, side(al) * cur.spreadL);
      if (ar) ar.rotation.set(-cur.armR, 0, side(ar) * cur.spreadR);
      legs.forEach((l, i) => { if (l) l.rotation.x = -cur.legs + (flying ? 0 : 0.08 * Math.sin(t * 2 + i * Math.PI)) * (1 - cur.sit); });
      // every few seconds, while it works, it looks up at the viewer for a moment
      let toViewer = 0;
      const eye = !flying && u >= 1 ? opts.viewer?.() : null;
      if (eye && Math.sin(t * 1.1) > 0.55) {
        const v = Math.atan2(eye.x - home.x, eye.z - home.z) - node.rotation.y;
        toViewer = Math.max(-0.9, Math.min(0.9, Math.atan2(Math.sin(v), Math.cos(v))));
      }
      glance += (toViewer - glance) * (1 - Math.exp(-dt * 5));
      if (head) head.rotation.set(cur.head * (1 - Math.abs(glance)), cur.turn + glance, 0.05 * Math.sin(t * 0.9));
      ears.forEach((e, i) => { if (e) e.rotation.x = -0.5 * cur.ears + Math.max(0, Math.sin(t * 3.1 + i * 2)) ** 8 * 0.3; });
      if (tail) {
        tail.rotation.x = flying ? 0.6 + Math.sin(t * 9) * 0.1 : Math.sin(t * 1.6) * 0.12 + j * Math.sin(t * 70);
        const happy = Math.max(0, cur.ears);  // ears up: a happy, quicker wag
        tail.rotation.y = Math.sin(t * (flying ? 7 : 1.3 + 6 * happy)) * (flying ? 0.12 : 0.25 + 0.15 * happy);
      }
      if (ring) { ring.rotation.y = t * 1.5; ring.scale.setScalar((1 + 0.08 * Math.sin(t * 3)) * (1 - 0.7 * cur.sit)); }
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
