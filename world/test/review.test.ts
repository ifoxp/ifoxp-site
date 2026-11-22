// @vitest-environment jsdom
import { describe, expect, it } from 'vitest';
import { Object3D, Vector3 } from 'three';
import { PropertyBinding } from 'three';
import { roleOf } from '../src/roles';
import { LoopGate } from '../src/loop';
import { watchContextLoss } from '../src/context';
import { createLabels } from '../src/labels';
import { cloudOffset } from '../src/overview';
import { closedLoop } from '../src/fx/paths';

describe('roleOf (names as three.js actually delivers them)', () => {
  it('reads the original Blender name, since three strips the dot from spin_z_0.25', () => {
    const o = new Object3D();
    o.name = PropertyBinding.sanitizeNodeName('spin_z_0.25');
    o.userData.name = 'spin_z_0.25';
    expect(o.name).toBe('spin_z_025');
    expect(roleOf(o)).toEqual({ kind: 'spin', axis: 'z', rps: 0.25 });
  });
});

describe('LoopGate after a hidden tab (no frames arrive while hidden)', () => {
  it('advances at most one short step on the first frame back', () => {
    const gate = new LoopGate();
    gate.elapsed(0);
    gate.elapsed(16);
    const before = gate.elapsed(32);
    const after = gate.elapsed(30_032); // 30 s later, first frame after returning
    expect(after - before).toBeLessThanOrEqual(0.1);
  });
});

describe('watchContextLoss', () => {
  it('falls back to the poster when the GPU context is lost and recovers on restore', () => {
    const root = document.createElement('div');
    const canvas = document.createElement('canvas');
    root.appendChild(canvas);
    let paused = 0;
    let resumed = 0;
    watchContextLoss(canvas, root, { pause: () => paused++, resume: () => resumed++ });
    canvas.dispatchEvent(new Event('webglcontextlost', { cancelable: true }));
    expect(root.classList.contains('world--fallback')).toBe(true);
    expect(paused).toBe(1);
    canvas.dispatchEvent(new Event('webglcontextrestored'));
    expect(root.classList.contains('world--fallback')).toBe(false);
    expect(resumed).toBe(1);
  });
});

describe('hidden labels', () => {
  it('cannot be reached with Tab while hidden', () => {
    const c = document.createElement('div');
    const a = new Object3D();
    const labels = createLabels(c, { systems: a, ai: a, games: a },
      { systems: { title: 's', line: '' }, ai: { title: 'a', line: '' }, games: { title: 'g', line: '' } },
      { select: () => {}, hover: () => {} });
    labels.setVisible(false);
    for (const b of c.querySelectorAll('button')) expect(b.tabIndex).toBe(-1);
    labels.setVisible(true);
    for (const b of c.querySelectorAll('button')) expect(b.tabIndex).toBe(0);
  });
});

describe('cloudOffset', () => {
  it('drifts smoothly without ever jumping', () => {
    for (let t = 0; t < 2000; t += 0.5) {
      const a = cloudOffset(3, t);
      const b = cloudOffset(3, t + 0.016);
      expect(a.distanceTo(b)).toBeLessThan(0.05);
    }
  });
});

describe('closedLoop', () => {
  it('repeats the first point so a lap has no gap', () => {
    const pts = [new Vector3(0, 0, 0), new Vector3(1, 0, 0), new Vector3(1, 0, 1)];
    const loop = closedLoop(pts);
    expect(loop).toHaveLength(4);
    expect(loop[3].equals(pts[0])).toBe(true);
  });
});
