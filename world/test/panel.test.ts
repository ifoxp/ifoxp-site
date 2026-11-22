// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { createPanel, renderMarkdown } from '../src/panel';
import { parseProject } from '../src/content';

const P = parseProject(`---
slug: demo
island: ai
tier: headline
order: 1
kind: work
period: 2025
stack: [Python, FastAPI]
links: []
title.uk: Демо
title.en: Demo
summary.uk: Коротко для HR.
summary.en: Short for HR.
role.uk: Єдиний розробник
role.en: Sole developer
metrics.uk: [≈600 користувачів, 4 год → 2 хв]
metrics.en: [≈600 users]
---
# uk
## Задача
Текст <script>x</script>.
- пункт
# en
## Task
Text.
`);

function setup() {
  const root = document.createElement('div');
  document.body.append(root);
  const nav = { next: vi.fn(), prev: vi.fn(), back: vi.fn() };
  return { root, nav, panel: createPanel(root, nav) };
}

describe('createPanel', () => {
  it('shows title, summary and metrics of a project', () => {
    const { root, panel } = setup();
    panel.show(P, 'uk', { index: 0, total: 10 });
    const text = root.textContent ?? '';
    expect(text).toContain('Демо');
    expect(text).toContain('Коротко для HR.');
    expect(root.querySelectorAll('.case-metric')).toHaveLength(2);
    expect(text).toContain('1 / 10');
    expect(text).toContain('Python');
  });
  it('Next and Back buttons call the navigation', () => {
    const { root, nav, panel } = setup();
    panel.show(P, 'uk', { index: 0, total: 10 });
    root.querySelector<HTMLButtonElement>('[data-nav="next"]')!.click();
    root.querySelector<HTMLButtonElement>('[data-nav="prev"]')!.click();
    root.querySelector<HTMLButtonElement>('[data-nav="back"]')!.click();
    expect(nav.next).toHaveBeenCalledTimes(1);
    expect(nav.prev).toHaveBeenCalledTimes(1);
    expect(nav.back).toHaveBeenCalledTimes(1);
  });
  it('ArrowRight / ArrowLeft move and Escape goes back', () => {
    const { nav, panel } = setup();
    panel.show(P, 'uk', { index: 0, total: 10 });
    for (const key of ['ArrowRight', 'ArrowLeft', 'Escape']) document.dispatchEvent(new KeyboardEvent('keydown', { key }));
    expect(nav.next).toHaveBeenCalledTimes(1);
    expect(nav.prev).toHaveBeenCalledTimes(1);
    expect(nav.back).toHaveBeenCalledTimes(1);
    panel.hide();
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight' }));
    expect(nav.next).toHaveBeenCalledTimes(1);  // a hidden panel does not steer
  });
  it('puts the tour controls above the story, and folds the story away', () => {
    const { root, panel } = setup();
    panel.show(P, 'uk', { index: 0, total: 10 });
    const nav = root.querySelector('.case-nav')!;
    const story = root.querySelector('details.case-more')!;
    expect(story).not.toBeNull();
    expect(story.hasAttribute('open')).toBe(false);
    expect(nav.compareDocumentPosition(story) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(story.querySelector('.case-body')).not.toBeNull();
  });
  it('focus moves into the panel when a project opens', () => {
    const { root, panel } = setup();
    panel.show(P, 'uk', { index: 0, total: 10 });
    expect(root.contains(document.activeElement)).toBe(true);
  });
  it('list shows every project as a link', () => {
    const { root, panel } = setup();
    panel.list([P, { ...P, slug: 'two' }], 'uk');
    expect(root.querySelectorAll('a[href*="project="]')).toHaveLength(2);
  });
});

describe('renderMarkdown', () => {
  it('renders headings, lists and links, and escapes HTML', () => {
    const html = renderMarkdown('## Задача\nТекст <b>x</b> [сайт](https://a.b/c).\n- пункт\n- другий');
    expect(html).toContain('<h3>Задача</h3>');
    expect(html).toContain('<li>пункт</li>');
    expect(html).toContain('<a href="https://a.b/c" target="_blank" rel="noopener">сайт</a>');
    expect(html).toContain('&lt;b&gt;');
    expect(html).not.toContain('<b>');
  });
});
