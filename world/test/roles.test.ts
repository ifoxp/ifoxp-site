import { describe, expect, it } from 'vitest';
import { parseRole } from '../src/roles';

describe('parseRole', () => {
  it('reads a spinning part with its axis and speed', () => {
    expect(parseRole('spin_z_0.25')).toEqual({ kind: 'spin', axis: 'z', rps: 0.25 });
  });
  it('keeps a spin speed intact when Blender adds a duplicate suffix', () => {
    expect(parseRole('spin_z_0.25.001')).toEqual({ kind: 'spin', axis: 'z', rps: 0.25 });
  });
  it('ignores the suffix Blender adds to duplicates', () => {
    expect(parseRole('pick_games.001')).toEqual({ kind: 'pick', island: 'games' });
  });
  it('reads a path point with its index', () => {
    expect(parseRole('path_powerline_07')).toEqual({ kind: 'path', path: 'powerline', index: 7 });
  });
  it('reads a path name that itself contains an underscore', () => {
    expect(parseRole('path_trace_a_03')).toEqual({ kind: 'path', path: 'trace_a', index: 3 });
  });
  it('reads a bridge between two islands', () => {
    expect(parseRole('bridge_ai_games')).toEqual({ kind: 'bridge', a: 'ai', b: 'games' });
  });
  it('reads island-scoped roles', () => {
    expect(parseRole('island_systems')).toEqual({ kind: 'island', island: 'systems' });
    expect(parseRole('anchor_ai')).toEqual({ kind: 'anchor', island: 'ai' });
    expect(parseRole('emit_games_2')).toEqual({ kind: 'emit', island: 'games' });
    expect(parseRole('sparks_games')).toEqual({ kind: 'sparks', island: 'games' });
  });
  it('reads flowing water as a glowing part that also flows', () => {
    expect(parseRole('flow_games_1')).toEqual({ kind: 'emit', island: 'games', flow: true });
  });
  it('reads an aviation beacon with its island and number', () => {
    expect(parseRole('beacon_ai_2')).toEqual({ kind: 'beacon', island: 'ai', index: 2 });
  });
  it('reads a live screen with its island and content', () => {
    expect(parseRole('screen_ai_board')).toEqual({ kind: 'screen', island: 'ai', content: 'board' });
  });
  it('reads a tour stop with its number and project', () => {
    expect(parseRole('stop_03_power-line-tools')).toEqual({ kind: 'stop', order: 3, slug: 'power-line-tools' });
  });
  it('rejects unknown islands and plain names', () => {
    expect(parseRole('pick_moon')).toBeNull();
    expect(parseRole('baked_systems')).toBeNull();
    expect(parseRole('spin_w_1')).toBeNull();
  });
});
