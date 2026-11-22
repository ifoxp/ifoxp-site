import { describe, expect, it } from 'vitest';
import { parseProject, projectsOf, allProjects } from '../src/content';

const SAMPLE = `---
slug: demo-tool
island: ai
tier: headline
order: 2
kind: work
period: 2025–2026
stack: [Python, FastAPI, Docker]
links: []
title.uk: Демо інструмент
title.en: Demo tool
summary.uk: Робить щось корисне.
summary.en: Does something useful.
role.uk: Єдиний розробник
role.en: Sole developer
metrics.uk: [≈600 користувачів, 4 год → 2 хв]
metrics.en: [≈600 users, 4 h → 2 min]
---
# uk
## Задача
Українська частина.
# en
## Task
English part.
`;

describe('parseProject', () => {
  it('parses front matter, lists and both language bodies', () => {
    const p = parseProject(SAMPLE);
    expect(p.slug).toBe('demo-tool');
    expect(p.island).toBe('ai');
    expect(p.tier).toBe('headline');
    expect(p.order).toBe(2);
    expect(p.stack).toEqual(['Python', 'FastAPI', 'Docker']);
    expect(p.links).toEqual([]);
    expect(p.metrics.en).toEqual(['≈600 users', '4 h → 2 min']);
    expect(p.text.uk.title).toBe('Демо інструмент');
    expect(p.text.uk.body).toContain('Українська частина.');
    expect(p.text.uk.body).not.toContain('English part.');
    expect(p.text.en.body).toContain('English part.');
  });
  it('throws naming the missing field when slug is absent', () => {
    expect(() => parseProject(SAMPLE.replace('slug: demo-tool\n', ''))).toThrow(/slug/);
  });
});

describe('projectsOf', () => {
  it('puts headline before secondary, each by order', () => {
    const ps = projectsOf('ai', [
      parseProject(SAMPLE.replace('tier: headline', 'tier: secondary').replace('order: 2', 'order: 1').replace('demo-tool', 'b')),
      parseProject(SAMPLE.replace('order: 2', 'order: 3').replace('demo-tool', 'c')),
      parseProject(SAMPLE.replace('demo-tool', 'a')),
    ]);
    expect(ps.map((p) => p.slug)).toEqual(['a', 'c', 'b']);
  });
});

describe('shipped content', () => {
  it('every shipped Kness file parses and has text in both languages', () => {
    const ai = projectsOf('ai', allProjects());
    for (const p of ai) {
      for (const lang of ['uk', 'en'] as const) {
        expect(p.text[lang].title, `${p.slug} ${lang}`).not.toBe('');
        expect(p.text[lang].summary, `${p.slug} ${lang}`).not.toBe('');
        expect(p.text[lang].body.length, `${p.slug} ${lang}`).toBeGreaterThan(40);
      }
    }
  });
});
