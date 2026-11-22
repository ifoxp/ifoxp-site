import { describe, expect, it } from 'vitest';
import { BufferAttribute, BufferGeometry } from 'three';
import { createGrass, grassSpots, lightSampler } from '../src/fx/grass';

// three triangles: grass facing up (y = 1), stone facing up, grass on a wall
function field(): BufferGeometry {
  const pos = [
    0, 1, 0, 0, 1, 1, 1, 1, 0,      // up, grass (wound to face +y)
    5, 1, 0, 5, 1, 1, 6, 1, 0,      // up, stone
    0, 0, 3, 1, 0, 3, 0, 1, 3,      // wall, grass
  ];
  const code = (pattern: number) => (pattern * 16 + 3 * 2 + 1) / 255;
  const a = [code(1), code(1), code(1), code(3), code(3), code(3), code(1), code(1), code(1)];
  const col: number[] = [];
  for (const w of a) col.push(0.3, 0.6, 0.3, w);
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3));
  g.setAttribute('color', new BufferAttribute(new Float32Array(col), 4));
  // the grass triangle's light-map uvs span the left half of the map
  g.setAttribute('uv', new BufferAttribute(new Float32Array([0, 0, 0, 1, 0.5, 0, 0.5, 0, 0.5, 1, 1, 0, 1, 1, 1, 1, 1, 1]), 2));
  return g;
}

describe('grassSpots', () => {
  it('scatters tufts only over grass that faces the sky', () => {
    let seed = 1;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const spots = grassSpots(field(), 50, rnd);
    expect(spots).toHaveLength(50);
    for (const { p } of spots) {
      expect(p.y).toBeCloseTo(1);
      expect(p.x).toBeGreaterThanOrEqual(0);
      expect(p.x).toBeLessThanOrEqual(1);
      expect(p.z).toBeGreaterThanOrEqual(0);
      expect(p.z).toBeLessThanOrEqual(1);
    }
  });
  it('leaves the small cubes of trees and props bare, even where they are grass-coloured', () => {
    const g = field();
    const col = g.getAttribute('color') as BufferAttribute;
    for (let i = 0; i < 3; i++) col.setW(i, (1 * 16 + 2 * 2 + 1) / 255);  // grass on quarter-metre cubes
    expect(grassSpots(g, 10, Math.random)).toEqual([]);
  });
  it('gives nothing back when there is no grass', () => {
    const g = field();
    const col = g.getAttribute('color') as BufferAttribute;
    for (let i = 0; i < col.count; i++) col.setW(i, (3 * 16 + 7) / 255);
    expect(grassSpots(g, 10, Math.random)).toEqual([]);
  });
});

describe('grass light', () => {
  it('carries each tuft\'s light-map position, so it can be lit like the ground under it', () => {
    let seed = 3;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    for (const { uv } of grassSpots(field(), 20, rnd)) {
      expect(uv!.x).toBeGreaterThanOrEqual(0);
      expect(uv!.x).toBeLessThanOrEqual(0.5);
    }
  });
  it('reads the light map back: a black texel is no light, a white one is twice white', () => {
    // 2 x 1 pixels: black, white
    const data = new Uint8ClampedArray([0, 0, 0, 255, 255, 255, 255, 255]);
    const at = lightSampler(data, 2, 1);
    expect(at(0.25, 0.5).r).toBeCloseTo(0);
    expect(at(0.75, 0.5).r).toBeCloseTo(2);
  });
});

describe('createGrass', () => {
  it('thins out when the device needs it, and grows back up to what was planted', () => {
    let seed = 5;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const g = createGrass(grassSpots(field(), 40, rnd), rnd);
    g.setCount(0);
    expect(g.mesh.count).toBe(0);
    g.setCount(10);
    expect(g.mesh.count).toBe(10);
    g.setCount(1000);
    expect(g.mesh.count).toBe(40);
  });
});
