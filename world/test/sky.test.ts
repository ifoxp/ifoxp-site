import { describe, expect, it } from 'vitest';
import { Vector3 } from 'three';
import { createSkyLife } from '../src/sky';

describe('createSkyLife', () => {
  const sky = createSkyLife(15);
  it('fills the air above the island: lanterns, drones and data panels', () => {
    expect(sky.counts.lanterns).toBeGreaterThan(40);
    expect(sky.counts.drones).toBeGreaterThanOrEqual(4);
    expect(sky.counts.panels).toBeGreaterThanOrEqual(6);
  });
  it('keeps everything above the plaza and moving', () => {
    const before = sky.group.children.map((c) => c.position.clone());
    sky.update(5, 0.1);
    const moved = sky.group.children.some((c, i) => !c.position.equals(before[i] ?? new Vector3()));
    expect(moved).toBe(true);
    for (const c of sky.group.children) if (c.userData.sky) expect(c.position.y).toBeGreaterThan(4);
  });
});
