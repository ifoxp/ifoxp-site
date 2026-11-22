import { Vector3, type PerspectiveCamera } from 'three';
import type { IslandId } from './roles';

export interface Framing {
  distance: number;
  height: number;
  fov: number;
  targetY: number;
}

const BASE: Framing = { distance: 48, height: 17, fov: 42, targetY: -2.5 };
// Island circle radius plus the largest island radius: the islands fill the frame.
const HALF_WIDTH = 15 + 7.6;

/**
 * Where the overview camera stands for a screen shape. Landscape uses the
 * same numbers as the Blender preview; narrower screens widen the lens and
 * step back until all three islands fit side to side.
 */
export function framing(aspect: number): Framing {
  const fov = aspect < 1 ? 60 : BASE.fov;
  const needed = HALF_WIDTH / (Math.tan((fov * Math.PI) / 180 / 2) * aspect);
  const distance = Math.max(BASE.distance, needed);
  return { distance, height: BASE.height * (distance / BASE.distance), fov, targetY: BASE.targetY };
}

const DRIFT = 0.12;
const DRIFT_PERIOD = 40;
const PARALLAX_AZ = 0.08;
const PARALLAX_Y = 1.5;
const EASE = 0.05;
const FLIGHT_S = 1.6;
const DRAG_LIMIT = 0.7; // radians either way: the islands stay in frame
const DRAG_FRICTION = 4; // per second
const STILL_FLIGHT_S = 0.3;

const easeInOut = (k: number) => (k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2);

interface Flight {
  target: IslandId | 'overview' | 'pose';
  fromPos: Vector3;
  fromLook: Vector3;
  toPos: Vector3;
  toLook: Vector3;
  start: number | null;
  duration: number;
}

/**
 * The overview camera: a slow idle drift plus a little pointer parallax, and
 * eased flights to an island and back. A flight ignores new targets until it
 * lands, so the camera never ends up between two islands.
 */
export class CameraRig {
  state: 'idle' | 'flying' | 'focused' = 'idle';
  private f: Framing = framing(16 / 9);
  private az = 0;
  private lift = 0;
  private flight: Flight | null = null;
  private userAz = 0;
  private spin = 0;
  private lastT: number | null = null;
  private readonly look = new Vector3(0, -4, 0);
  private readonly focusPos = new Vector3();
  private readonly focusLook = new Vector3();

  constructor(private readonly camera: PerspectiveCamera, private readonly still = false) {}

  flyTo(target: IslandId | 'overview', island?: { position: Vector3; radius: number }): boolean {
    // going home may overtake a tour glide; nothing else interrupts a flight
    if (this.state === 'flying' && !(target === 'overview' && this.flight?.target === 'pose')) return false;
    if (target === 'overview' && this.state === 'idle') return false;
    let toPos: Vector3;
    let toLook: Vector3;
    if (target === 'overview') {
      toPos = this.overviewPos();
      toLook = new Vector3(0, this.f.targetY, 0);
    } else {
      if (!island) return false;
      const dir = this.camera.position.clone().sub(island.position).setY(0).normalize();
      toPos = island.position.clone().addScaledVector(dir, island.radius * 2.4).add(new Vector3(0, island.radius * 1.15, 0));
      // aim above the top so tall landmarks (the Games peak, the Systems mast) stay in frame
      toLook = island.position.clone().add(new Vector3(0, island.radius * 0.3, 0));
    }
    this.flight = {
      target,
      fromPos: this.camera.position.clone(),
      fromLook: this.look.clone(),
      toPos,
      toLook,
      start: null,
      duration: this.still ? STILL_FLIGHT_S : FLIGHT_S,
    };
    this.state = 'flying';
    return true;
  }

  /** Inside an island: glide to a tour pose (any point, any look target). */
  flyToPose(pos: Vector3, look: Vector3, duration = 1.1): boolean {
    // a tour glide may be overtaken by the next one; a flight to or from an island may not
    if (this.state === 'flying' && this.flight?.target !== 'pose') return false;
    this.flight = {
      target: 'pose',
      fromPos: this.camera.position.clone(),
      fromLook: this.look.clone(),
      toPos: pos.clone(),
      toLook: look.clone(),
      start: null,
      duration: this.still ? STILL_FLIGHT_S : duration,
    };
    this.state = 'flying';
    return true;
  }

  /** How far the visitor has turned the world by dragging, in radians. */
  get userAzimuth(): number {
    return this.userAz;
  }

  /** A drag of dx (fraction of the screen width) turns the world, with inertia. */
  drag(dx: number): void {
    if (this.state !== 'idle') return;
    this.spin += dx * 6;
  }

  private overviewPos(): Vector3 {
    const { distance, height } = this.f;
    return new Vector3(Math.sin(this.az) * distance, height + this.lift, Math.cos(this.az) * distance);
  }

  setAspect(aspect: number): void {
    this.f = framing(aspect);
    this.camera.fov = this.f.fov;
    this.camera.aspect = aspect;
    this.camera.updateProjectionMatrix();
  }

  update(t: number, pointer: { x: number; y: number }): void {
    this.camera.up.set(0, 1, 0);
    const dt = this.lastT === null ? 0 : Math.max(0, Math.min(0.1, t - this.lastT));
    this.lastT = t;
    if (this.spin !== 0) {
      this.userAz = Math.max(-DRAG_LIMIT, Math.min(DRAG_LIMIT, this.userAz + this.spin * dt));
      this.spin *= Math.exp(-DRAG_FRICTION * dt);
      if (Math.abs(this.spin) < 1e-3) this.spin = 0;
    }
    if (this.flight) {
      const fl = this.flight;
      fl.start ??= t;
      const k = Math.min(1, (t - fl.start) / fl.duration);
      const e = easeInOut(k);
      this.camera.position.lerpVectors(fl.fromPos, fl.toPos, e);
      this.look.lerpVectors(fl.fromLook, fl.toLook, e);
      this.camera.lookAt(this.look);
      if (k >= 1) {
        this.flight = null;
        if (fl.target === 'overview') {
          this.state = 'idle';
        } else {
          this.state = 'focused';
          this.focusPos.copy(fl.toPos);
          this.focusLook.copy(fl.toLook);
        }
      }
      return;
    }
    if (this.state === 'focused') {
      this.camera.position.copy(this.focusPos);
      this.camera.lookAt(this.focusLook);
      return;
    }
    const drift = this.still ? 0 : DRIFT * Math.sin((2 * Math.PI * t) / DRIFT_PERIOD);
    const targetAz = drift + PARALLAX_AZ * pointer.x + this.userAz;
    const targetLift = -PARALLAX_Y * pointer.y;
    this.az += (targetAz - this.az) * (this.still ? 1 : EASE);
    this.lift += (targetLift - this.lift) * (this.still ? 1 : EASE);
    const { distance, height, targetY } = this.f;
    this.camera.position.set(Math.sin(this.az) * distance, height + this.lift, Math.cos(this.az) * distance);
    this.look.set(0, targetY, 0);
    this.camera.lookAt(this.look);
  }
}
