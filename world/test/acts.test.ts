import { describe, expect, it } from 'vitest';
import { ACTS, actAt } from '../src/acts';

const KNESS = ['ai-chat-platform', 'team-planning', 'power-line-tools', 'calc-generator', 'research-assistant',
  'meeting-notes', 'company-bot', 'price-search', 'erp-agents', 'youth-hackathon'];

describe('fox acts', () => {
  it('every Kness project has its own act', () => {
    for (const slug of KNESS) expect(ACTS[slug], slug).toBeDefined();
    expect(new Set(KNESS.map((s) => ACTS[s])).size).toBe(KNESS.length);
  });
  it('the power line shocks the fox: a yellow flash and a jolt in the middle of the act', () => {
    const mid = actAt('power-line-tools', ACTS['power-line-tools'].duration * 0.45);
    expect(mid.fx.sparks).toBe('shock');
    expect(mid.fx.flash).toBeGreaterThan(0);
    const start = actAt('power-line-tools', 0.05);
    expect(start.fx.flash ?? 0).toBe(0);
  });
  it('at the meeting table the fox sits and talks: lines appear in the transcript', () => {
    const a = actAt('meeting-notes', 3);
    expect(a.pose.sit).toBeGreaterThan(0.5);
    expect(a.fx.say).toMatch(/Лисичка:/);
  });
  it('loops after its duration and never returns an undefined pose', () => {
    for (const slug of KNESS) {
      const d = ACTS[slug].duration;
      expect(actAt(slug, d * 2.5).pose).toBeDefined();
    }
  });
  it('an unknown project falls back to a plain spell', () => {
    expect(actAt('nope', 1).fx.sparks).toBe('magic');
  });
});
