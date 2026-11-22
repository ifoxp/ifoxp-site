import { describe, expect, it } from 'vitest';
import { Matrix4, Texture } from 'three';
import { createOutlineMaterial, createStylizedMaterial } from '../src/material';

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
  it('draws blocks itself when asked: colour from the vertices, the map is light only', () => {
    const m = createStylizedMaterial(new Texture(), { blocks: true });
    expect(m.vertexColors).toBe(true);
    expect(m.defines.BLOCKS).toBeDefined();
  });
  it('leaves ordinary baked meshes as they were', () => {
    const m = createStylizedMaterial(new Texture());
    expect(m.vertexColors).toBe(false);
    expect(m.defines?.BLOCKS).toBeUndefined();
  });
  it('can draw a scan: a faint survey grid and a ring sweeping out from the island centre', () => {
    const m = createStylizedMaterial(new Texture(), { scan: true });
    expect(m.defines.SCAN).toBeDefined();
    expect(m.uniforms.uTime.value).toBe(0);
  });
  it('undoes a quantized mesh\'s transform, so cubes and patterns stay in island coordinates', () => {
    const m = createStylizedMaterial(new Texture(), { blocks: true });
    expect(m.uniforms.uLocal.value.equals(new Matrix4())).toBe(true);
    expect(m.vertexShader).toContain('uLocal');
  });
  it('pushes outlines out in world units, so a quantized mesh does not get a fat outline', () => {
    expect(createOutlineMaterial().vertexShader).toContain('modelMatrix');
  });
});
