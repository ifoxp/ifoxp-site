import { describe, expect, it } from 'vitest';
import { lightHref, parseLight, sceneUrlFor } from '../src/look';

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
