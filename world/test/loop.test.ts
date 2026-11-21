import { describe, expect, it } from 'vitest';
import { LoopGate } from '../src/loop';

describe('LoopGate', () => {
  it('does not advance animation time while hidden', () => {
    const gate = new LoopGate();
    gate.visible = true;
    gate.onScreen = true;
    gate.elapsed(0);
    gate.elapsed(1000);
    gate.visible = false;
    gate.elapsed(11000);
    gate.visible = true;
    expect(gate.elapsed(11016)).toBeCloseTo(1.016, 2);
  });
  it('renders only when the tab is visible and the canvas is on screen', () => {
    const gate = new LoopGate();
    gate.visible = true;
    gate.onScreen = false;
    expect(gate.shouldRender()).toBe(false);
    gate.onScreen = true;
    expect(gate.shouldRender()).toBe(true);
  });
});
