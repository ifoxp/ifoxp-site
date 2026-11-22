import { describe, expect, it } from 'vitest';
import { buildBackdrop } from '../src/backdrop';

describe('buildBackdrop', () => {
  const b = buildBackdrop('#262b52');

  it('fills the far sky with islets of several kinds, not one repeated cone', () => {
    expect(b.islets.length).toBeGreaterThanOrEqual(12);
    expect(new Set(b.islets.map((i) => i.kind)).size).toBeGreaterThanOrEqual(5);
  });
  it('gives the night its own small lights: windows, crystals, a beacon, stars', () => {
    expect(b.lights).toBeGreaterThan(20);
    expect(b.stars).toBeGreaterThan(80);
  });
  it('keeps every islet behind the three islands', () => {
    for (const i of b.islets) expect(Math.hypot(i.at.x, i.at.z)).toBeGreaterThan(80);
  });
});
