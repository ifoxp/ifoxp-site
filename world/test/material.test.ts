import { describe, expect, it } from 'vitest';
import { Texture } from 'three';
import { createStylizedMaterial } from '../src/material';

describe('createStylizedMaterial', () => {
  it('starts with no glow and no flow', () => {
    const m = createStylizedMaterial(new Texture());
    expect(m.uniforms.uGlow.value).toBe(0);
    expect(m.uniforms.uFlow.value).toBe(0);
    expect(m.uniforms.uTime.value).toBe(0);
  });
  it('samples its baked map anisotropically, so block seams stay sharp at grazing angles', () => {
    const map = new Texture();
    createStylizedMaterial(map);
    expect(map.anisotropy).toBeGreaterThanOrEqual(8);
  });
});
