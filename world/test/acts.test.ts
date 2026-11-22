import { describe, expect, it } from 'vitest';
import { ACTS, beatAt, beatsOf } from '../src/acts';

const KNESS = ['ai-chat-platform', 'team-planning', 'power-line-tools', 'calc-generator', 'research-assistant',
  'meeting-notes', 'company-bot', 'price-search', 'erp-agents', 'youth-hackathon'];
const samples = (slug: string) => beatsOf(slug).flatMap((b) => [0.05, 0.3, 0.5, 0.8, 0.97].map((k) => ({ b, ...beatAt(b, b.duration * k) })));

describe('fox acts', () => {
  it('every Kness project has a show of at least three scenes in at least two places', () => {
    for (const slug of KNESS) {
      const beats = ACTS[slug];
      expect(beats?.length ?? 0, slug).toBeGreaterThanOrEqual(3);
      expect(new Set(beats.map((b) => b.spot)).size, slug).toBeGreaterThanOrEqual(2);
      expect(new Set(beats.map((b) => b.name)).size, slug).toBe(beats.length);
    }
  });
  it('the fox casts no sparkles of its own: only the shock and the confetti', () => {
    for (const slug of [...KNESS, 'nope']) for (const s of samples(slug)) expect(['shock', 'confetti', 'none', undefined]).toContain(s.fx.sparks);
  });
  it('the power line shocks the fox: a yellow flash and a jolt in the middle of a scene', () => {
    const shock = ACTS['power-line-tools'].find((b) => b.name === 'shock')!;
    const mid = beatAt(shock, shock.duration * 0.45);
    expect(mid.fx.sparks).toBe('shock');
    expect(mid.fx.flash).toBeGreaterThan(0);
    expect(beatAt(shock, 0.05).fx.flash ?? 0).toBe(0);
  });
  it('at the meeting table the fox sits and talks: lines appear in the transcript', () => {
    const talk = ACTS['meeting-notes'].find((b) => b.name === 'talk')!;
    const a = beatAt(talk, 3);
    expect(a.pose.sit).toBeGreaterThan(0.5);
    expect(a.fx.say).toMatch(/Лисичка:/);
  });
  it('a scene loops within its duration and never returns an undefined pose', () => {
    for (const slug of KNESS) for (const b of ACTS[slug]) expect(beatAt(b, b.duration * 2.5).pose).toBeDefined();
  });
  it('an unknown project falls back to a plain show', () => {
    expect(beatsOf('nope').length).toBeGreaterThanOrEqual(1);
  });
});
