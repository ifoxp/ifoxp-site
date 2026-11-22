import { describe, expect, it } from 'vitest';
import { nearestIsland, wheelIntent } from '../src/zoom';

describe('wheel zoom on the overview', () => {
  it('the first scroll in flies close to an island without entering', () => {
    expect(wheelIntent({ state: 'idle', peeking: false }, -100)).toBe('peek');
  });
  it('scrolling in again while close enters it', () => {
    expect(wheelIntent({ state: 'focused', peeking: true }, -100)).toBe('enter');
  });
  it('scrolling out while close goes back to all the islands', () => {
    expect(wheelIntent({ state: 'focused', peeking: true }, 100)).toBe('out');
  });
  it('ignores the wheel mid-flight, inside an island, and scrolling out on the overview', () => {
    expect(wheelIntent({ state: 'flying', peeking: true }, -100)).toBeNull();
    expect(wheelIntent({ state: 'focused', peeking: false }, -100)).toBeNull();
    expect(wheelIntent({ state: 'idle', peeking: false }, 100)).toBeNull();
  });
  it('picks the island nearest the mouse', () => {
    const at = { systems: { x: -0.6, y: 0 }, ai: { x: 0.6, y: -0.1 }, games: { x: 0, y: 0.5 } };
    expect(nearestIsland({ x: 0.5, y: 0 }, at)).toBe('ai');
    expect(nearestIsland({ x: -0.1, y: 0.4 }, at)).toBe('games');
  });
});
