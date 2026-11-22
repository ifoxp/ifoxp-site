import {
  AdditiveBlending, BoxGeometry, Color, DoubleSide, Group, Mesh, MeshBasicMaterial, PlaneGeometry, Vector3,
} from 'three';
import { Billboards } from './fx/billboards';

/**
 * Life in the air over an island interior, so the top of the frame is never an
 * empty sky: warm lanterns drifting up, little delivery drones circling with
 * blinking lights, and translucent data panels turning slowly in the dark.
 */
export function createSkyLife(radius: number) {
  const group = new Group();
  let seed = 31;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

  const LANTERNS = 70;
  const lanterns = new Billboards(LANTERNS, { additive: true });
  const lanternHome: { x: number; z: number; y0: number; speed: number; phase: number }[] = [];
  for (let i = 0; i < LANTERNS; i++) {
    const a = rnd() * Math.PI * 2, r = radius * (0.3 + rnd() * 1.6);
    lanternHome.push({ x: Math.cos(a) * r, z: Math.sin(a) * r, y0: 5 + rnd() * 20, speed: 0.15 + rnd() * 0.25, phase: rnd() * 6 });
    lanterns.color(i, new Color(rnd() < 0.8 ? '#ffb85c' : '#8ff7ff'));
  }
  group.add(lanterns.mesh);

  const drones: { m: Group; r: number; h: number; w: number; p: number; light: MeshBasicMaterial }[] = [];
  const body = new MeshBasicMaterial({ color: '#2a3442' });
  for (let i = 0; i < 6; i++) {
    const d = new Group();
    d.add(new Mesh(new BoxGeometry(0.5, 0.12, 0.5), body));
    for (const [x, z] of [[0.35, 0.35], [-0.35, 0.35], [0.35, -0.35], [-0.35, -0.35]]) {
      const rotor = new Mesh(new BoxGeometry(0.34, 0.02, 0.06), body);
      rotor.position.set(x, 0.08, z);
      d.add(rotor);
    }
    const base = new Color(i % 2 ? '#ff4a3a' : '#5dff8a');
    const light = new MeshBasicMaterial({ color: base.clone() });
    light.userData.base = base;
    const lamp = new Mesh(new BoxGeometry(0.1, 0.08, 0.1), light);
    lamp.position.y = -0.1;
    d.add(lamp);
    d.userData.sky = true;
    group.add(d);
    drones.push({ m: d, r: radius * (0.5 + rnd() * 0.9), h: 7 + rnd() * 6, w: (0.08 + rnd() * 0.08) * (i % 2 ? 1 : -1), p: rnd() * 6, light });
  }

  const panels: { m: Mesh; at: Vector3; spin: number; p: number }[] = [];
  for (let i = 0; i < 9; i++) {
    const mat = new MeshBasicMaterial({ color: new Color(i % 3 ? '#3fe0d0' : '#8a5cd9'), transparent: true, opacity: 0.22,
      blending: AdditiveBlending, side: DoubleSide, depthWrite: false });
    const m = new Mesh(new PlaneGeometry(2.2 + rnd() * 2, 1.2 + rnd()), mat);
    const a = rnd() * Math.PI * 2, r = radius * (0.9 + rnd() * 0.8);
    const at = new Vector3(Math.cos(a) * r, 9 + rnd() * 10, Math.sin(a) * r);
    m.position.copy(at);
    m.userData.sky = true;
    group.add(m);
    panels.push({ m, at, spin: 0.05 + rnd() * 0.1, p: rnd() * 6 });
  }

  const tmp = new Vector3();
  return {
    group,
    counts: { lanterns: LANTERNS, drones: drones.length, panels: panels.length },
    update(t: number, _dt: number) {
      lanternHome.forEach((l, i) => {
        const y = l.y0 + ((t * l.speed + l.phase * 3) % 18);
        tmp.set(l.x + Math.sin(t * 0.3 + l.phase) * 0.6, y, l.z + Math.cos(t * 0.27 + l.phase) * 0.6);
        lanterns.set(i, tmp, 0.35 * (0.8 + 0.2 * Math.sin(t * 3 + i)));
      });
      lanterns.commit();
      for (const d of drones) {
        const a = t * d.w + d.p;
        d.m.position.set(Math.cos(a) * d.r, d.h + Math.sin(t * 0.7 + d.p) * 0.4, Math.sin(a) * d.r);
        d.m.rotation.y = -a;
        d.light.color.copy(d.light.userData.base as Color).multiplyScalar((t * 2 + d.p) % 1 < 0.2 ? 1.6 : 0.3);  // a blink
      }
      for (const p of panels) {
        p.m.position.set(p.at.x, p.at.y + Math.sin(t * 0.4 + p.p) * 0.5, p.at.z);
        p.m.rotation.y = t * p.spin + p.p;
      }
    },
  };
}
