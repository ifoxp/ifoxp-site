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
