// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { boot } from '../src/main';

describe('boot', () => {
  afterEach(() => vi.restoreAllMocks());

  it('falls back to the poster when WebGL is unavailable', async () => {
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null);
    const err = vi.spyOn(console, 'error').mockImplementation(() => {});
    const root = document.createElement('div');
    root.innerHTML = '<img class="world-poster"><canvas></canvas><div class="world-labels"></div>';
    expect(await boot(root)).toBe('fallback');
    expect(root.classList.contains('world--fallback')).toBe(true);
    expect(err).toHaveBeenCalledTimes(1);
  });
});
