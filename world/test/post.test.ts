import { describe, expect, it } from 'vitest';
import { postEffects } from '../src/post';
import { settingsFor } from '../src/quality';

describe('postEffects', () => {
  it('island mode focuses on the stop (depth of field), the overview does not', () => {
    expect(postEffects(settingsFor(3), { island: true })).toContain('dof');
    expect(postEffects(settingsFor(3), { island: true })).not.toContain('tilt');
    expect(postEffects(settingsFor(3), { island: false })).not.toContain('dof');
  });
  it('a device without bloom gets no passes at all', () => {
    expect(postEffects(settingsFor(1), { island: true })).toEqual([]);
  });
});
