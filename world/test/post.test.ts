import { describe, expect, it } from 'vitest';
import { postEffects } from '../src/post';
import { settingsFor } from '../src/quality';

describe('postEffects', () => {
  it('island mode adds the tilt-shift pass, the overview does not', () => {
    expect(postEffects(settingsFor(3), { island: true })).toContain('tilt');
    expect(postEffects(settingsFor(3), { island: false })).not.toContain('tilt');
  });
  it('a device without bloom gets no passes at all', () => {
    expect(postEffects(settingsFor(1), { island: true })).toEqual([]);
  });
});
