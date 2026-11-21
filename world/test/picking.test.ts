import { describe, expect, it } from 'vitest';
import { CylinderGeometry, Mesh, MeshBasicMaterial, PerspectiveCamera } from 'three';
import { hitIsland } from '../src/picking';

function setup() {
  const cam = new PerspectiveCamera(42, 16 / 9, 0.5, 600);
  cam.position.set(0, 22, 62);
  cam.lookAt(0, -4, 0);
  cam.updateMatrixWorld();
  const make = (x: number, z: number) => {
    const m = new Mesh(new CylinderGeometry(7, 7, 3, 16), new MeshBasicMaterial());
    m.position.set(x, 0, z);
    m.visible = false;
    m.updateMatrixWorld();
    return m;
  };
  return { cam, picks: { systems: make(-14, 5), ai: make(14, 5), games: make(0, -15) } };
}

describe('hitIsland', () => {
  it('finds the island under the pointer even though proxies are invisible', () => {
    const { cam, picks } = setup();
    const p = picks.ai.position.clone().project(cam);
    expect(hitIsland(cam, picks, { x: p.x, y: p.y })).toBe('ai');
  });
  it('returns null over empty sky', () => {
    const { cam, picks } = setup();
    expect(hitIsland(cam, picks, { x: 0, y: 0.95 })).toBeNull();
  });
});
