import { describe, expect, it, vi } from 'vitest';
import { Group, Object3D, Vector3 } from 'three';
import { createFox, sparkle } from '../src/fox';
import { SCREENS } from '../src/screens';
import { foxPerch } from '../src/tour';

function foxNode(): Object3D {
  const fox = new Group();
  for (const n of ['fox_body', 'fox_arm_l', 'fox_arm_r', 'fox_leg_l', 'fox_leg_r', 'fox_tail', 'fox_head', 'fox_ear_l', 'fox_ear_r', 'fox_ring']) {
    const o = new Object3D();
    o.name = n;
    fox.add(o);
  }
  return fox;
}

describe('createFox', () => {
  it('flies to the stop in an arc above both ends and settles there', () => {
    const node = foxNode();
    const fox = createFox(node);
    const to = new Vector3(8, 1, 0);
    fox.flyTo(to);
    expect(fox.moving).toBe(true);
    let peak = 0;
    for (let t = 0; t < 6; t += 0.05) { fox.update(t, 0.05); peak = Math.max(peak, node.position.y); }
    expect(fox.moving).toBe(false);
    expect(peak).toBeGreaterThan(2);
    expect(node.position.distanceTo(to)).toBeLessThan(0.25);  // within the hover bob
  });
  // the fox is modelled nose to Blender's -y, which glTF turns into three's +z
  it('faces where it flies', () => {
    const node = foxNode();
    const fox = createFox(node);
    fox.flyTo(new Vector3(0, 0, -8));
    fox.update(0.1, 0.1);
    fox.update(0.2, 0.1);
    const nose = new Vector3(0, 0, 1).applyEuler(node.rotation);
    expect(nose.z).toBeLessThan(-0.7);
  });
  it('turns to the project it casts at', () => {
    const node = foxNode();
    const fox = createFox(node);
    fox.flyTo(new Vector3(3, 0, 0), new Vector3(3, 0, 5));  // perch, then the model to look at
    let t = 0;
    while (fox.moving && t < 10) { t += 0.05; fox.update(t, 0.05); }
    for (let k = 0; k < 10; k++) fox.update(t + k * 0.05, 0.05);
    const nose = new Vector3(0, 0, 1).applyEuler(node.rotation);
    expect(nose.z).toBeGreaterThan(0.9);
  });
  it('keeps its face to the viewer: never turned further than three-quarters away', () => {
    const node = foxNode();
    const viewer = new Vector3(3, 2, -10);  // the camera is at -z, the project behind the fox at +z
    const fox = createFox(node, { viewer: () => viewer });
    fox.flyTo(new Vector3(3, 0, 0), new Vector3(3, 0, 5));
    let t = 0;
    while (fox.moving && t < 10) { t += 0.05; fox.update(t, 0.05); }
    for (let k = 0; k < 40; k++) fox.update(t + k * 0.05, 0.05);
    const nose = new Vector3(0, 0, 1).applyEuler(node.rotation).setY(0).normalize();
    const toViewer = viewer.clone().sub(node.position).setY(0).normalize();
    expect(nose.dot(toViewer)).toBeGreaterThan(Math.cos(Math.PI / 3) - 0.01);
  });
  it('lands with a squash: the body flattens for a moment and springs back', () => {
    const node = foxNode();
    const body = node.getObjectByName('fox_body')!;
    const fox = createFox(node);
    fox.flyTo(new Vector3(2, 0, 0));
    let t = 0, minY = 1;
    while (fox.moving && t < 10) { t += 0.02; fox.update(t, 0.02); }
    for (let k = 0; k < 15; k++) { t += 0.02; fox.update(t, 0.02); minY = Math.min(minY, body.scale.y); }
    expect(minY).toBeLessThan(0.93);
    for (let k = 0; k < 100; k++) { t += 0.02; fox.update(t, 0.02); }
    expect(body.scale.y).toBeCloseTo(1, 2);
  });
  it('now and then glances at the viewer while it works', () => {
    const node = foxNode();
    const head = node.getObjectByName('fox_head')!;
    const viewer = new Vector3(10, 2, 0);  // off to the fox's side
    const fox = createFox(node, { viewer: () => viewer });
    fox.flyTo(new Vector3(0, 0, 0.1), new Vector3(0, 0, 5));
    let t = 0, most = 0;
    while (fox.moving && t < 10) { t += 0.05; fox.update(t, 0.05); }
    for (let k = 0; k < 240; k++) { t += 0.05; fox.update(t, 0.05); most = Math.max(most, head.rotation.y); }
    expect(most).toBeGreaterThan(0.3);
  });
  it('hovers: bobs up and down at rest', () => {
    const node = foxNode();
    const fox = createFox(node);
    const ys: number[] = [];
    for (let t = 0; t < 3; t += 0.1) { fox.update(t, 0.1); ys.push(node.position.y); }
    expect(Math.max(...ys) - Math.min(...ys)).toBeGreaterThan(0.05);
  });
  it('casts its magic once on arrival', () => {
    const node = foxNode();
    const onArrive = vi.fn();
    const fox = createFox(node, { onArrive });
    fox.flyTo(new Vector3(3, 0, 0));
    let t = 0;
    while (fox.moving && t < 10) { t += 0.05; fox.update(t, 0.05); }
    fox.update(t + 0.05, 0.05);
    expect(fox.casting).toBeGreaterThan(0);
    for (let k = 0; k < 80; k++) fox.update(t + 0.1 + k * 0.05, 0.05);
    expect(onArrive).toHaveBeenCalledTimes(1);
    expect(fox.casting).toBe(0);  // the spell ends
  });
});

describe('fox poses', () => {
  it('raises its arm when the act asks', () => {
    const node = foxNode();
    const fox = createFox(node);
    fox.pose({ armR: 2.5 });
    for (let t = 0; t < 1; t += 0.05) fox.update(t, 0.05);
    expect(node.getObjectByName('fox_arm_r')!.rotation.x).toBeLessThan(-2);
  });
});

describe('sparkle', () => {
  it('travels from the paw to the target as it ages', () => {
    const from = new Vector3(0, 0, 0), to = new Vector3(4, 0, 0), out = new Vector3();
    expect(sparkle(0, 0, from, to, out).distanceTo(from)).toBeLessThan(0.6);
    expect(sparkle(0, 0.999, from, to, out).distanceTo(to)).toBeLessThan(0.6);
  });
});

describe('foxPerch', () => {
  it('hovers beside the stop, to the left of the camera, a little above it', () => {
    const at = new Vector3(7, 1, 0);
    const p = foxPerch(at, new Vector3());
    expect(p.y).toBeGreaterThan(1.5);
    expect(p.clone().setY(0).distanceTo(at.clone().setY(0))).toBeLessThan(2);
    // the camera looks from +x towards the centre: its right is up x view = -z, its left +z
    expect(p.z).toBeGreaterThan(0.5);
  });
});

describe('island screens', () => {
  it('include the task board and the route profile', () => {
    expect(SCREENS.tasks).toBeDefined();
    expect(SCREENS.profile).toBeDefined();
  });
});
