import { Vector3, type Object3D } from 'three';
import { roleOf } from './roles';

/** One stop of an island's guided tour: a project and the point to look at. */
export interface Stop { order: number; slug: string; at: Vector3 }

/** The guided tour: stops in order, Next and Back wrap round. */
export class Tour {
  private i = 0;

  constructor(readonly stops: Stop[]) {
    if (!stops.length) throw new Error('tour: no stops');
  }

  get index(): number {
    return this.i;
  }

  get current(): Stop {
    return this.stops[this.i];
  }

  next(): Stop {
    this.i = (this.i + 1) % this.stops.length;
    return this.current;
  }

  prev(): Stop {
    this.i = (this.i - 1 + this.stops.length) % this.stops.length;
    return this.current;
  }

  /** Goes to a project's stop; an unknown project starts the tour from the top. */
  select(slug: string): Stop {
    this.i = Math.max(0, this.stops.findIndex((s) => s.slug === slug));
    return this.current;
  }
}

/** The tour stops an island scene marks with stop_NN_<slug> empties, in order. */
export function stopsFrom(root: Object3D): Stop[] {
  const out: Stop[] = [];
  root.traverse((o) => {
    const r = roleOf(o);
    if (r?.kind === 'stop') out.push({ order: r.order, slug: r.slug, at: o.getWorldPosition(new Vector3()) });
  });
  return out.sort((a, b) => a.order - b.order);
}

const OUT = 5.6;    // metres beyond the stop, away from the island centre
const UP = 3.6;
const LOOK_UP = -0.7;  // stops float above their dioramas: aim at the foot, so the whole scene is in frame
const PORTRAIT = 1.45;
const PANEL_SHIFT = 1.3;
const SHEET_DROP = 3.2;

/**
 * Where the camera stands for a stop: outside it, looking back across the
 * island, a little above. A stop at the centre is seen from the arriving side
 * (+z here, Blender's -y). Portrait screens stand further back, so the stop is
 * not hidden under the bottom-sheet panel.
 */
export function stopPose(at: Vector3, centre: Vector3, aspect: number): { pos: Vector3; look: Vector3 } {
  const out = at.clone().sub(centre).setY(0);
  const hub = out.lengthSq() < 0.25;  // the centrepiece: tall and wide, seen from further back
  if (hub) out.set(0, 0, 1);
  out.normalize();
  const k = (aspect < 1 ? PORTRAIT : 1) * (hub ? 1.8 : 1);
  const pos = at.clone().addScaledVector(out, OUT * k).add(new Vector3(0, UP * k, 0));
  const look = at.clone().add(new Vector3(0, LOOK_UP, 0));
  // on wide screens the case panel covers the right side: aim right of the stop
  // so it lands in the left part of the frame (screen right = view x up)
  // on tall screens the bottom sheet covers the lower half: aim below the stop to lift it
  if (aspect < 1) look.y -= SHEET_DROP;
  if (aspect >= 1) look.add(new Vector3().crossVectors(out.clone().negate(), new Vector3(0, 1, 0)).multiplyScalar(PANEL_SHIFT));
  return { pos, look };
}

/** `?project=<slug>`: a deep link into an island's tour. */
export function projectFromUrl(search: string): string | null {
  return new URLSearchParams(search).get('project');
}

/** Where the fox hovers at a stop: beside it on the camera side, a little above. */
export function foxPerch(at: Vector3, centre: Vector3): Vector3 {
  const out = at.clone().sub(centre).setY(0);
  if (out.lengthSq() < 0.25) out.set(0, 0, 1);
  out.normalize();
  const side = new Vector3().crossVectors(out, new Vector3(0, 1, 0));
  // at the diorama's edge, to the camera's left (away from the panel), a little above its top
  return at.clone().addScaledVector(out, -0.2).addScaledVector(side, 1.1).add(new Vector3(0, 1.0, 0));  // +side is camera-left
}
