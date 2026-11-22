import { describe, expect, it } from 'vitest';
import { Group, Object3D, Vector3 } from 'three';
import { createFox } from '../src/fox';
import { SCREENS } from '../src/screens';

function foxNode(): Object3D {
  const fox = new Group();
  for (const n of ['fox_leg_fl', 'fox_leg_fr', 'fox_leg_bl', 'fox_leg_br', 'fox_tail', 'fox_head']) {
    const o = new Object3D();
    o.name = n;
    o.userData.name = n;
    fox.add(o);
  }
  return fox;
}
// a loop of 16 points on a circle of radius 8
const loop = Array.from({ length: 16 }, (_, i) => new Vector3(Math.cos((i / 16) * 2 * Math.PI) * 8, 0, Math.sin((i / 16) * 2 * Math.PI) * 8));

describe('createFox', () => {
  it('reaches the stop and stops moving', () => {
    const node = foxNode();
    node.position.copy(loop[0]);
    const fox = createFox(node, loop);
    fox.runTo(loop[4]);
    expect(fox.moving).toBe(true);
    for (let t = 0; t < 20; t += 0.05) fox.update(t, 0.05);
    expect(fox.moving).toBe(false);
    expect(node.position.distanceTo(loop[4])).toBeLessThan(0.05);
  });
  it('takes the shorter way round the loop', () => {
    const node = foxNode();
    node.position.copy(loop[0]);
    const fox = createFox(node, loop);
    fox.runTo(loop[14]);  // two steps back, not fourteen forward
    fox.update(0.05, 0.05);
    fox.update(0.1, 0.4);
    expect(node.position.z).toBeLessThan(0);
  });
  it('swings its legs while running', () => {
    const node = foxNode();
    node.position.copy(loop[0]);
    const fox = createFox(node, loop);
    fox.runTo(loop[8]);
    fox.update(0.2, 0.1);
    expect(Math.abs(node.getObjectByName('fox_leg_fl')!.rotation.x)).toBeGreaterThan(0.01);
  });
});

describe('island screens', () => {
  it('include the task board and the route profile', () => {
    expect(SCREENS.tasks).toBeDefined();
    expect(SCREENS.profile).toBeDefined();
  });
});
