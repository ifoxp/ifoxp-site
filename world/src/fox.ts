import { Vector3, type Object3D } from 'three';

const SPEED = 2.2;     // m/s along the path
const SWING = 0.6;     // leg swing, radians
const STRIDE = 9;      // leg swing rate, radians per second

/**
 * The fox guide: runs along the tour path (a loop) to the point nearest the
 * chosen stop, the shorter way round, legs swinging; at rest its tail sways.
 * Parts come from the scene by name (art/scenes/islands/fox.py).
 */
export function createFox(node: Object3D, path: Vector3[]): {
  runTo(target: Vector3): void; update(t: number, dt: number): void; readonly moving: boolean;
} {
  const part = (n: string) => node.getObjectByName(n) ?? null;
  const legs = ['fox_leg_fl', 'fox_leg_br', 'fox_leg_fr', 'fox_leg_bl'].map(part);
  const tail = part('fox_tail');
  const head = part('fox_head');
  const n = path.length;
  const nearest = (p: Vector3) => {
    let best = 0;
    path.forEach((q, i) => { if (q.distanceToSquared(p) < path[best].distanceToSquared(p)) best = i; });
    return best;
  };
  let at = nearest(node.position);   // index of the path point the fox last passed
  let goal = at;
  let dir = 0;                        // +1 or -1 round the loop, 0 at rest
  let phase = 0;
  const tmp = new Vector3();

  return {
    get moving() {
      return dir !== 0;
    },
    runTo(target) {
      goal = nearest(target);
      const ahead = (goal - at + n) % n;
      dir = ahead === 0 ? 0 : ahead <= n / 2 ? 1 : -1;
    },
    update(t, dt) {
      if (dir !== 0) {
        let left = SPEED * dt;
        while (left > 0 && dir !== 0) {
          const next = path[(at + dir + n) % n];
          tmp.subVectors(next, node.position);
          const d = tmp.length();
          if (d <= left) {
            node.position.copy(next);
            at = (at + dir + n) % n;
            left -= d;
            if (at === goal) dir = 0;
          } else {
            node.position.addScaledVector(tmp, left / d);
            left = 0;
          }
          if (d > 1e-4) node.rotation.y = Math.atan2(-tmp.x, -tmp.z);  // nose (-z) along the way
        }
        phase += dt * STRIDE;
      } else {
        phase *= Math.exp(-dt * 8);
      }
      legs.forEach((leg, i) => { if (leg) leg.rotation.x = Math.sin(phase + (i % 2) * Math.PI) * SWING * Math.min(1, Math.abs(phase) > 0.01 ? 1 : 0); });
      if (tail) tail.rotation.y = Math.sin(t * (dir ? 9 : 2)) * (dir ? 0.15 : 0.3);
      if (head) head.rotation.x = dir ? Math.sin(phase * 2) * 0.06 : Math.sin(t * 0.7) * 0.05;
    },
  };
}
