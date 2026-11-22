import { describe, expect, it } from 'vitest';
import { Vector3 } from 'three';
import { carProgress, pointsAlong, threeAxis } from '../src/fx/paths';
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

describe('carProgress', () => {
  it('races the learning cars round their 50 m sky track in about eight seconds a lap', () => {
    const laps = carProgress('track', 0, 10) - carProgress('track', 0, 0);
    expect(laps).toBeGreaterThanOrEqual(1);
    expect(laps).toBeLessThanOrEqual(1.6);
  });
  it('lets the racing cars gain and lose on each other, so they overtake', () => {
    const gap = (t: number) => carProgress('track', 1, t) - carProgress('track', 0, t);
    const gaps = [0, 3, 6, 9, 12].map(gap);
    expect(Math.max(...gaps) - Math.min(...gaps)).toBeGreaterThan(0.05);
  });
  it('keeps the night car on its slow cruise', () => {
    expect(carProgress('nightcar', 0, 10) - carProgress('nightcar', 0, 0)).toBeCloseTo(0.6, 5);
  });
});
