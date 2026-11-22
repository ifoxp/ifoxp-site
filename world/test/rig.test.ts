import { describe, expect, it } from 'vitest';
import { framing } from '../src/rig';

describe('framing', () => {
  it('uses the Blender preview camera on a landscape screen', () => {
    expect(framing(16 / 9)).toEqual({ distance: 62, height: 22, fov: 42, targetY: -4 });
  });
  it('keeps all three island tops in frame on a portrait phone', () => {
    const aspect = 390 / 844;
    const f = framing(aspect);
    const halfW = Math.tan((f.fov * Math.PI) / 180 / 2) * f.distance * aspect;
    expect(halfW).toBeGreaterThanOrEqual((15 + 7.6) * 1.08);
  });
  it('never narrows the view below the landscape framing', () => {
    expect(framing(1.2).distance).toBeGreaterThanOrEqual(62);
  });
});

import { PerspectiveCamera } from 'three';
import { CameraRig } from '../src/rig';

describe('CameraRig.drag', () => {
  const still = { x: 0, y: 0 };
  it('turns the camera around the islands when dragged', () => {
    const cam = new PerspectiveCamera();
    const rig = new CameraRig(cam, true);
    rig.setAspect(16 / 9);
    rig.update(0, still);
    const x0 = cam.position.x;
    rig.drag(0.25);
    for (let t = 0.016; t < 1; t += 0.016) rig.update(t, still);
    expect(cam.position.x).not.toBeCloseTo(x0, 1);
  });
  it('stops at a limit so the islands never leave the frame', () => {
    const cam = new PerspectiveCamera();
    const rig = new CameraRig(cam, true);
    rig.update(0, still);
    rig.drag(50);
    for (let t = 0.016; t < 3; t += 0.016) rig.update(t, still);
    expect(Math.abs(rig.userAzimuth)).toBeLessThanOrEqual(0.7 + 1e-6);
  });
});
