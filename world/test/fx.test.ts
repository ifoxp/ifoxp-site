import { describe, expect, it } from 'vitest';
import { Vector3 } from 'three';
import { pointsAlong, threeAxis } from '../src/fx/paths';
import { parseRole } from '../src/roles';

describe('pointsAlong', () => {
  const pts = [new Vector3(0, 0, 0), new Vector3(10, 0, 0)];
  it('interpolates by fraction of the path', () => {
    expect(pointsAlong(pts, 0.5).x).toBeCloseTo(5);
  });
  it('wraps fractions outside 0..1', () => {
    expect(pointsAlong(pts, 1.25).x).toBeCloseTo(2.5);
    expect(pointsAlong(pts, -0.25).x).toBeCloseTo(7.5);
  });
});

describe('threeAxis', () => {
  it('maps Blender axes to glTF/three axes (Z up becomes Y up)', () => {
    expect(threeAxis('z').toArray()).toEqual([0, 1, 0]);
    expect(threeAxis('y').toArray()).toEqual([0, 0, -1]);
    expect(threeAxis('x').toArray()).toEqual([1, 0, 0]);
  });
});

describe('car role', () => {
  it('reads a car and the path it drives on', () => {
    expect(parseRole('car_track_2')).toEqual({ kind: 'car', path: 'track', index: 2 });
    expect(parseRole('car_nightcar_0')).toEqual({ kind: 'car', path: 'nightcar', index: 0 });
  });
});
