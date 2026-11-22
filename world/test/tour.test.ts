import { describe, expect, it } from 'vitest';
import { Group, Object3D, Vector3 } from 'three';
import { Tour, projectFromUrl, stopPose, stopsFrom } from '../src/tour';

const stops = ['a', 'b', 'c'].map((slug, i) => ({ order: i + 1, slug, at: new Vector3(i, 0, 0) }));

describe('Tour', () => {
  it('next and prev wrap round the stops', () => {
    const t = new Tour(stops);
    expect(t.current.slug).toBe('a');
    expect(t.prev().slug).toBe('c');
    expect(t.next().slug).toBe('a');
    expect(t.next().slug).toBe('b');
  });
  it('select finds a stop by slug and falls back to the first', () => {
    const t = new Tour(stops);
    expect(t.select('c').slug).toBe('c');
    expect(t.index).toBe(2);
    expect(t.select('nope').slug).toBe('a');
  });
});

describe('stopsFrom', () => {
  it('orders stops by their number', () => {
    const root = new Group();
    for (const name of ['stop_02_b', 'stop_01_a', 'stop_03_c', 'path_tour_00']) {
      const o = new Object3D();
      o.name = name;
      o.userData.name = name;
      root.add(o);
    }
    expect(stopsFrom(root).map((s) => s.slug)).toEqual(['a', 'b', 'c']);
  });
});

describe('stopPose', () => {
  const centre = new Vector3(0, 0, 0);
  const at = new Vector3(7, 0, 0);
  it('the camera looks at the stop from outside the island', () => {
    const { pos, look } = stopPose(at, centre, 16 / 9);
    expect(pos.distanceTo(centre)).toBeGreaterThan(at.distanceTo(centre));
    expect(pos.y).toBeGreaterThan(at.y);
    expect(look.distanceTo(at)).toBeLessThan(3);
  });
  it('landscape poses aim right of the stop, so it sits left of the case panel', () => {
    const { pos, look } = stopPose(at, centre, 16 / 9);
    const view = look.clone().sub(pos).setY(0).normalize();
    const right = new Vector3().crossVectors(view, new Vector3(0, 1, 0));
    expect(look.clone().sub(at).dot(right)).toBeGreaterThan(1);
    expect(stopPose(at, centre, 0.5).look.clone().sub(at).setY(0).length()).toBeLessThan(0.01);
  });
  it('portrait poses aim below the stop, so it sits above the bottom sheet', () => {
    expect(stopPose(at, centre, 0.5).look.y).toBeLessThan(at.y - 1);
  });
  it('portrait poses stand further back', () => {
    const wide = stopPose(at, centre, 16 / 9).pos.distanceTo(at);
    const tall = stopPose(at, centre, 0.5).pos.distanceTo(at);
    expect(tall / wide).toBeGreaterThanOrEqual(1.4);
  });
  it('the big centrepiece is seen from further back than the districts', () => {
    const centreDist = stopPose(centre.clone(), centre, 16 / 9).pos.distanceTo(centre);
    const districtDist = stopPose(at, centre, 16 / 9).pos.distanceTo(at);
    expect(centreDist).toBeGreaterThan(districtDist * 1.5);
  });
  it('a district is framed whole: aimed at its foot, from far enough back', () => {
    const { pos, look } = stopPose(at, centre, 16 / 9);
    expect(look.y).toBeLessThan(at.y);
    expect(pos.distanceTo(at)).toBeGreaterThan(6.5);
  });
  it('a stop at the centre is viewed from the arriving side', () => {
    const { pos } = stopPose(centre.clone(), centre, 16 / 9);
    expect(pos.z).toBeGreaterThan(0);  // three's +z is Blender's -y, the camera side
  });
});

describe('projectFromUrl', () => {
  it('reads ?project=', () => {
    expect(projectFromUrl('?tier=3&project=team-planning')).toBe('team-planning');
    expect(projectFromUrl('?tier=3')).toBeNull();
  });
});
