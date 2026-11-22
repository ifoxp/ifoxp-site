import { describe, expect, it } from 'vitest';
import { SCREENS, TERMINAL, TERMINAL_CYCLE_S, screenLines } from '../src/screens';

describe('live screens', () => {
  it('has content for every screen the islands carry', () => {
    for (const name of ['board', 'terminal', 'phone', 'runes']) expect(SCREENS[name]).toBeDefined();
  });
  it('types the terminal out line by line, holds it, then starts over', () => {
    expect(screenLines(0)).toEqual(TERMINAL.slice(0, 1));
    expect(screenLines(TERMINAL_CYCLE_S * 0.9)).toEqual(TERMINAL);
    expect(screenLines(TERMINAL_CYCLE_S + 0.01)).toEqual(TERMINAL.slice(0, 1));
  });
});
