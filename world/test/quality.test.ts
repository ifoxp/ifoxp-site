import { describe, expect, it } from 'vitest';
import { FpsGovernor, initialTier, settingsFor, tierOverride, type Tier } from '../src/quality';

describe('initialTier', () => {
  it('gives the poster to devices with no GPU answer', () => {
    expect(initialTier(null, false)).toBe(0);
  });
  it('caps phones at tier 2', () => {
    expect(initialTier({ tier: 3, isMobile: true }, false)).toBe(2);
  });
  it('gives the poster to anyone who asked for reduced motion', () => {
    expect(initialTier({ tier: 3, isMobile: false }, true)).toBe(0);
  });
  it('keeps a desktop tier as detected', () => {
    expect(initialTier({ tier: 1, isMobile: false }, false)).toBe(1);
  });
});

describe('tierOverride', () => {
  it('reads ?tier=N for previews and debugging', () => {
    expect(tierOverride('?tier=2')).toBe(2);
    expect(tierOverride('?still=1&tier=3')).toBe(3);
  });
  it('ignores a missing or invalid value', () => {
    expect(tierOverride('')).toBeNull();
    expect(tierOverride('?tier=7')).toBeNull();
  });
});

describe('FpsGovernor', () => {
  it('drops a tier after a slow two-second window', () => {
    const g = new FpsGovernor(2);
    let t: Tier = 2;
    for (let i = 0; i < 60; i++) t = g.sample(1 / 20);
    expect(t).toBe(1);
  });
  it('changes at most once per five seconds', () => {
    const g = new FpsGovernor(3);
    let t: Tier = 3;
    for (let i = 0; i < 80; i++) t = g.sample(1 / 20); // 4 s of 20 fps
    expect(t).toBe(2);
  });
  it('climbs back after ten good seconds but never above the start', () => {
    const g = new FpsGovernor(2);
    let t: Tier = 2;
    for (let i = 0; i < 60; i++) t = g.sample(1 / 20);
    for (let i = 0; i < 60 * 30; i++) t = g.sample(1 / 60);
    expect(t).toBe(2);
  });
});

describe('settingsFor', () => {
  it('caps the pixel ratio and gates bloom by tier', () => {
    expect(settingsFor(1)).toMatchObject({ dpr: 1, bloom: false });
    expect(settingsFor(2)).toMatchObject({ dpr: 1.5, bloom: true });
    expect(settingsFor(3)).toMatchObject({ dpr: 2, bloom: true });
  });
  it('never gives a lower tier more particles', () => {
    expect(settingsFor(1).sparks).toBeLessThanOrEqual(settingsFor(2).sparks);
    expect(settingsFor(2).clouds).toBeLessThanOrEqual(settingsFor(3).clouds);
  });
  it('grows grass and fireflies only where the device can afford them', () => {
    expect(settingsFor(1).grass).toBe(0);
    expect(settingsFor(2).grass).toBeGreaterThan(0);
    expect(settingsFor(3).grass).toBeGreaterThanOrEqual(settingsFor(2).grass);
    expect(settingsFor(1).fireflies).toBeLessThanOrEqual(settingsFor(3).fireflies);
  });
  it('starts an unrecognised desktop GPU high and lets the frame rate bring it down', () => {
    // detect-gpu answers a GPU newer than its tables (an RTX 5070) with a fallback tier 1
    expect(initialTier({ tier: 1, isMobile: false, type: 'FALLBACK' }, false)).toBe(3);
    expect(initialTier({ tier: 1, isMobile: true, type: 'FALLBACK' }, false)).toBe(1);
  });
});
