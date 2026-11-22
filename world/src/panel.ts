import type { Lang, Project } from './content';

/**
 * The case panel of an island's tour: a recruiter summary first, then numbers,
 * role and stack, then the story. A card on the right on wide screens, a
 * bottom sheet on tall ones (CSS in index.html). Arrow keys move through the
 * tour and Escape goes back to the islands while the panel is open.
 */
const UI: Record<Lang, { next: string; prev: string; back: string; role: string; stack: string; all: string; more: string }> = {
  uk: { next: 'Далі →', prev: '← Назад', back: 'До островів', role: 'Роль', stack: 'Стек', all: 'Проєкти острова', more: 'Детальніше' },
  en: { next: 'Next →', prev: '← Back', back: 'To the islands', role: 'Role', stack: 'Stack', all: "This island's projects", more: 'More' },
};

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/** The Markdown our case texts use: `##` headings, paragraphs, `-` lists, links. Everything else is text. */
export function renderMarkdown(md: string): string {
  const inline = (s: string) => esc(s).replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g,
    (_, t, u) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`);
  const out: string[] = [];
  let list = false;
  for (const raw of md.split('\n')) {
    const line = raw.trim();
    const item = line.match(/^[-*] (.*)$/);
    if (!item && list) { out.push('</ul>'); list = false; }
    if (!line) continue;
    if (item) {
      if (!list) { out.push('<ul>'); list = true; }
      out.push(`<li>${inline(item[1])}</li>`);
    } else if (line.startsWith('## ')) out.push(`<h3>${inline(line.slice(3))}</h3>`);
    else out.push(`<p>${inline(line)}</p>`);
  }
  if (list) out.push('</ul>');
  return out.join('');
}

export interface Panel {
  show(p: Project, lang: Lang, pos: { index: number; total: number }): void;
  list(ps: Project[], lang: Lang): void;
  hide(): void;
}

export function createPanel(root: HTMLElement, nav: { next(): void; prev(): void; back(): void }): Panel {
  const el = document.createElement('section');
  el.className = 'case-panel';
  el.hidden = true;
  el.setAttribute('aria-live', 'polite');
  root.append(el);

  el.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLElement>('[data-nav]');
    if (!b) return;
    const k = b.dataset.nav as 'next' | 'prev' | 'back';
    nav[k]();
  });
  document.addEventListener('keydown', (e) => {
    if (el.hidden) return;
    if (e.key === 'ArrowRight') nav.next();
    else if (e.key === 'ArrowLeft') nav.prev();
    else if (e.key === 'Escape') nav.back();
  });

  const navRow = (lang: Lang, counter: string) => `
    <nav class="case-nav">
      <button type="button" data-nav="prev">${UI[lang].prev}</button>
      <span class="case-count">${counter}</span>
      <button type="button" data-nav="next">${UI[lang].next}</button>
    </nav>`;

  return {
    show(p, lang, pos) {
      const t = p.text[lang];
      el.innerHTML = `
        <h2 tabindex="-1">${esc(t.title)}</h2>
        <p class="case-summary">${esc(t.summary)}</p>
        ${p.metrics[lang].length ? `<ul class="case-metrics">${p.metrics[lang].map((m) => `<li class="case-metric">${esc(m)}</li>`).join('')}</ul>` : ''}
        <dl class="case-facts">
          ${t.role ? `<dt>${UI[lang].role}</dt><dd>${esc(t.role)}</dd>` : ''}
          ${p.stack.length ? `<dt>${UI[lang].stack}</dt><dd>${p.stack.map(esc).join(' · ')}</dd>` : ''}
        </dl>
        ${navRow(lang, `${pos.index + 1} / ${pos.total}`)}
        <details class="case-more"><summary>${UI[lang].more}</summary>
          <div class="case-body">${renderMarkdown(t.body)}</div>
        </details>
        <button type="button" class="case-back" data-nav="back">${UI[lang].back}</button>`;
      el.hidden = false;
      el.scrollTop = 0;
      el.querySelector<HTMLElement>('h2')?.focus({ preventScroll: true });
    },
    list(ps, lang) {
      el.innerHTML = `
        <h2 tabindex="-1">${UI[lang].all}</h2>
        <ul class="case-list">${ps.map((p) => `<li><a href="?project=${encodeURIComponent(p.slug)}">${esc(p.text[lang].title)}</a>
          <span>${esc(p.text[lang].summary)}</span></li>`).join('')}</ul>
        <button type="button" class="case-back" data-nav="back">${UI[lang].back}</button>`;
      el.hidden = false;
      el.querySelector<HTMLElement>('h2')?.focus({ preventScroll: true });
    },
    hide() {
      el.hidden = true;
    },
  };
}
