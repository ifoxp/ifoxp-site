import { Matrix4, Vector3, type Object3D } from 'three';

/** A point a fraction u of the way along a polyline; u wraps, so loops loop. */
export function pointsAlong(points: Vector3[], u: number, out = new Vector3()): Vector3 {
  const n = points.length - 1;
  const w = ((u % 1) + 1) % 1;
  const f = w * n;
  const i = Math.min(Math.floor(f), n - 1);
  return out.lerpVectors(points[i], points[i + 1], f - i);
}

/**
 * Blender is Z-up and glTF is Y-up; the exporter converts every node, so a
 * mesh's Blender local axis ends up as a different local axis here.
 */
export function threeAxis(blenderAxis: 'x' | 'y' | 'z'): Vector3 {
  switch (blenderAxis) {
    case 'x': return new Vector3(1, 0, 0);
    case 'y': return new Vector3(0, 0, -1);
    case 'z': return new Vector3(0, 1, 0);
  }
}

/** A loop's points with the first repeated at the end, so a lap has no gap. */
export function closedLoop(points: Vector3[]): Vector3[] {
  if (points.length < 2 || points[0].equals(points[points.length - 1])) return points;
  return [...points, points[0].clone()];
}

// laps per second for paths whose cars race; the rest cruise at 0.06
const CAR_SPEED: Record<string, number> = { track: 0.125 };  // the sky track is ~50 m: ~6 m/s

/**
 * How far round its loop (in laps) a car is at time t. Racing cars each surge
 * and fade on their own rhythm, so the order on the track keeps changing.
 */
export function carProgress(path: string, index: number, t: number): number {
  const speed = CAR_SPEED[path];
  if (speed === undefined) return t * 0.06 + index / 3;
  return t * speed + index / 3 + 0.06 * Math.sin(t * (0.5 + index * 0.17) + index * 2.1);
}

const _ahead = new Vector3(), _up = new Vector3(), _x = new Vector3(), _z = new Vector3(), _m = new Matrix4();

/**
 * Sets a car on its line at u: position on the line, nose (+z) along it, and
 * its roof (+y) towards the deck's up at that point, so on a banked or sloping
 * track it sits on the deck instead of cutting into it. pts and ups are in
 * the car's parent space.
 */
export function placeCar(car: Object3D, pts: Vector3[], ups: Vector3[], u: number): void {
  pointsAlong(pts, u, car.position);
  pointsAlong(pts, u + 0.004, _ahead);
  pointsAlong(ups, u, _up).normalize();
  _z.subVectors(_ahead, car.position).normalize();
  _x.crossVectors(_up, _z).normalize();
  _up.crossVectors(_z, _x);
  car.quaternion.setFromRotationMatrix(_m.makeBasis(_x, _up, _z));
}
