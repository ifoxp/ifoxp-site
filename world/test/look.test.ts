import { describe, expect, it } from 'vitest';
import { lightHref, loadOut, parseLight, remaining, sceneUrlFor, toggleOut } from '../src/look';

describe('parseLight', () => {
  it('reads a mood and a sun direction from ?light=', () => {
    expect(parseLight('?light=night-225')).toEqual({ mood: 'night', sun: 225 });
  });
  it('ignores what it does not know', () => {
    expect(parseLight('?light=noon-90')).toBeNull();
    expect(parseLight('?light=day-100')).toBeNull();
    expect(parseLight('?tier=2')).toBeNull();
  });
});

describe('sceneUrlFor', () => {
  it('points at the baked variant next to the default scene, keeping its format', () => {
    expect(sceneUrlFor('./scenes/overview.gltf.json', { mood: 'day', sun: 45 })).toBe('./scenes/overview-day-45.gltf.json');
    expect(sceneUrlFor('./scenes/overview.glb', { mood: 'dusk', sun: 135 })).toBe('./scenes/overview-dusk-135.glb');
  });
});

describe('lightHref', () => {
  it('switches the light and keeps the other parameters', () => {
    expect(lightHref('?tier=3&light=day-45', { mood: 'night', sun: 315 })).toBe('?tier=3&light=night-315');
  });
});

describe('crossing variants out', () => {
  const memory = () => {
    const m = new Map<string, string>();
    return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v) };
  };

  it('remembers a crossed-out variant and forgets it when crossed again', () => {
    const store = memory();
    toggleOut(store, 'day-45');
    expect(loadOut(store).has('day-45')).toBe(true);
    toggleOut(store, 'day-45');
    expect(loadOut(store).has('day-45')).toBe(false);
  });
  it('counts what is left of the twelve', () => {
    const store = memory();
    toggleOut(store, 'day-45');
    toggleOut(store, 'night-315');
    expect(remaining(loadOut(store))).toBe(10);
  });
  it('carries on without storage (private windows, blocked site data)', () => {
    const broken = { getItem: () => { throw new Error('denied'); }, setItem: () => { throw new Error('denied'); } };
    expect(() => toggleOut(broken, 'day-45')).not.toThrow();
    expect(loadOut(broken).size).toBe(0);
  });
});
