import { type PerspectiveCamera } from 'three';

export interface Framing {
  distance: number;
  height: number;
  fov: number;
  targetY: number;
}

const BASE: Framing = { distance: 62, height: 22, fov: 42, targetY: -4 };
// Island circle radius plus the largest island radius, with 8% breathing room.
const HALF_WIDTH = (15 + 7.6) * 1.08;

/**
 * Where the overview camera stands for a screen shape. Landscape uses the
 * same numbers as the Blender preview; narrower screens widen the lens and
 * step back until all three islands fit side to side.
 */
export function framing(aspect: number): Framing {
  const fov = aspect < 1 ? 55 : BASE.fov;
  const needed = HALF_WIDTH / (Math.tan((fov * Math.PI) / 180 / 2) * aspect);
  const distance = Math.max(BASE.distance, needed);
  return { distance, height: BASE.height * (distance / BASE.distance), fov, targetY: BASE.targetY };
}

const DRIFT = 0.12;
const DRIFT_PERIOD = 40;
const PARALLAX_AZ = 0.08;
const PARALLAX_Y = 1.5;
const EASE = 0.05;

/** The overview camera: a slow idle drift plus a little pointer parallax. */
export class CameraRig {
  private f: Framing = framing(16 / 9);
  private az = 0;
  private lift = 0;

  constructor(private readonly camera: PerspectiveCamera, private readonly still = false) {}

  setAspect(aspect: number): void {
    this.f = framing(aspect);
    this.camera.fov = this.f.fov;
    this.camera.aspect = aspect;
    this.camera.updateProjectionMatrix();
  }

  update(t: number, pointer: { x: number; y: number }): void {
    const drift = this.still ? 0 : DRIFT * Math.sin((2 * Math.PI * t) / DRIFT_PERIOD);
    const targetAz = drift + PARALLAX_AZ * pointer.x;
    const targetLift = -PARALLAX_Y * pointer.y;
    this.az += (targetAz - this.az) * (this.still ? 1 : EASE);
    this.lift += (targetLift - this.lift) * (this.still ? 1 : EASE);
    const { distance, height, targetY } = this.f;
    this.camera.position.set(Math.sin(this.az) * distance, height + this.lift, Math.cos(this.az) * distance);
    this.camera.up.set(0, 1, 0);
    this.camera.lookAt(0, targetY, 0);
  }
}
