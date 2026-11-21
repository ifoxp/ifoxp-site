import { describe, expect, it } from 'vitest';
import { PerspectiveCamera, Vector3 } from 'three';
import { CameraRig } from '../src/rig';

const island = { position: new Vector3(10, 0, 0), radius: 7 };
const still = { x: 0, y: 0 };

describe('CameraRig.flyTo', () => {
  it('flies to an island and settles there', () => {
    const cam = new PerspectiveCamera();
    const rig = new CameraRig(cam);
    rig.setAspect(16 / 9);
    rig.update(0, still);
    expect(rig.flyTo('games', island)).toBe(true);
    expect(rig.state).toBe('flying');
    rig.update(0.1, still);
    rig.update(1.8, still);
    expect(rig.state).toBe('focused');
    expect(cam.position.distanceTo(island.position)).toBeLessThan(island.radius * 4);
  });

  it('ignores a second target while a flight is in progress', () => {
    const cam = new PerspectiveCamera();
    const rig = new CameraRig(cam);
    rig.update(0, still);
    rig.flyTo('games', island);
    expect(rig.flyTo('ai', { position: new Vector3(-10, 0, 0), radius: 7 })).toBe(false);
    rig.update(0.1, still);
    rig.update(1.8, still);
    expect(cam.position.x).toBeGreaterThan(0);
  });

  it('never rolls the camera', () => {
    const cam = new PerspectiveCamera();
    const rig = new CameraRig(cam);
    rig.update(0, still);
    rig.flyTo('games', island);
    for (let t = 0.1; t < 2; t += 0.1) {
      rig.update(t, still);
      expect(cam.up.y).toBeCloseTo(1);
    }
  });

  it('flies back to the overview', () => {
    const cam = new PerspectiveCamera();
    const rig = new CameraRig(cam);
    rig.setAspect(16 / 9);
    rig.update(0, still);
    rig.flyTo('games', island);
    rig.update(0.1, still);
    rig.update(2, still);
    expect(rig.flyTo('overview')).toBe(true);
    rig.update(2.1, still);
    rig.update(4, still);
    expect(rig.state).toBe('idle');
    expect(cam.position.length()).toBeGreaterThan(55);
  });
});
