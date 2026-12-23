// The always-visible side list: search, technology filter, the three groups (strongest first), synced with the map.
import { T, LANG } from './strings.js';
import { symSVG } from './sym.js';

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const norm = (s) => String(s).toLowerCase().replace(/[’'`]/g, "'");
const TOP_TECHS = 9;

export class List {
  constructor(data, el, on) {
    this.data = data; this.on = on; this.q = ''; this.tech = null; this.current = null;
    this.body = el.querySelector('#list-body'); this.input = el.querySelector('#q'); this.techs = el.querySelector('#techs'); this.found = el.querySelector('#found');
    el.querySelector('#list-title').textContent = T.listTitle;
    el.querySelector('#list-count').textContent = data.projects.length;
    this.input.placeholder = T.search; this.input.setAttribute('aria-label', T.searchLabel);
    this.techs.setAttribute('aria-label', T.techAll);
    this.renderTechs(); this.renderRows(); this.chrome();
    this.input.addEventListener('input', () => { this.q = this.input.value.trim(); this.apply(); });
    this.input.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') { if (this.input.value) { this.input.value = ''; this.q = ''; this.apply(); } else this.input.blur(); e.stopPropagation(); }
      if (e.key === 'Enter') { const first = this.body.querySelector('.row:not([hidden])'); if (first) location.hash = first.dataset.id; }
      if (e.key === 'ArrowDown') { e.preventDefault(); this.body.querySelector('li:not([hidden]) .row')?.focus(); }
    });
    this.techs.addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.classList.contains('chip-more')) { this.pop.hidden ? this.openPop() : this.closePop(); return; }
      if (b.classList.contains('clear')) { this.tech = null; this.q = ''; this.input.value = ''; this.apply(); return; }
      this.tech = this.tech === b.dataset.t ? null : b.dataset.t; this.apply();
    });
    this.body.addEventListener('pointerover', (e) => { const r = e.target.closest('.row'); if (r) this.on.hover(r.dataset.id); });
    this.body.addEventListener('pointerout', (e) => { const r = e.target.closest('.row'); if (r && !r.contains(e.relatedTarget)) this.on.hover(null); });
    this.body.addEventListener('focusin', (e) => { const r = e.target.closest('.row'); if (r) this.on.hover(r.dataset.id); });
    this.body.addEventListener('focusout', () => this.on.hover(null));
    this.body.addEventListener('keydown', (e) => {
      const r = e.target.closest('.row'); if (!r) return;
      const rows = [...this.body.querySelectorAll('li:not([hidden]) .row')], i = rows.indexOf(r);
      if (e.key === 'ArrowDown') { e.preventDefault(); rows[i + 1]?.focus(); }
      if (e.key === 'ArrowUp') { e.preventDefault(); (rows[i - 1] || this.input).focus(); }
    });
    this.body.addEventListener('click', (e) => { const h = e.target.closest('.grp-h'); if (h) this.on.region(h.dataset.g);
      if (e.target.closest('.empty .reset')) { this.tech = null; this.q = ''; this.input.value = ''; this.apply(); this.input.focus(); } });
  }

  renderTechs() {
    const t = this.data.techs;
    this.techs.innerHTML = t.slice(0, TOP_TECHS).map((x) => `<button type="button" class="chip" data-t="${esc(x.name)}" aria-pressed="false">${esc(x.name)} <i>${x.n}</i></button>`).join('')
      + `<button type="button" class="chip picked" data-t="" aria-pressed="true" hidden></button>`
      + `<button type="button" class="chip chip-more" aria-expanded="false" aria-controls="techpop">${T.techMore} <i>+${t.length - TOP_TECHS}</i></button>`
      + `<button type="button" class="chip clear" hidden>${T.clear}</button>`;
    // every other technology lives in a small scrollable popover with its own filter
    const pop = document.createElement('div');
    pop.className = 'techpop'; pop.id = 'techpop'; pop.hidden = true;
    pop.innerHTML = `<input type="search" placeholder="${T.techFilter}" aria-label="${T.techFilter}" autocomplete="off" spellcheck="false"><ul>${t.map((x) => `<li><button type="button" data-t="${esc(x.name)}" title="${esc(x.name)}"><span>${esc(x.name)}</span> <i>${x.n}</i></button></li>`).join('')}</ul><p class="none" hidden>${T.techNone}</p>`;
    this.techs.after(pop); this.pop = pop;
    const f = pop.querySelector('input');
    f.addEventListener('input', () => { const q = norm(f.value.trim()); let n = 0;
      pop.querySelectorAll('li').forEach((li) => { const on = !q || norm(li.textContent).includes(q); li.hidden = !on; n += on; }); pop.querySelector('.none').hidden = n > 0; });
    f.addEventListener('keydown', (e) => { if (e.key === 'Escape') { e.stopPropagation(); this.closePop(true); }
      if (e.key === 'Enter') { const b = pop.querySelector('li:not([hidden]) button'); if (b) b.click(); }
      if (e.key === 'ArrowDown') { e.preventDefault(); pop.querySelector('li:not([hidden]) button')?.focus(); } });
    pop.addEventListener('keydown', (e) => { if (e.key === 'Escape') { e.stopPropagation(); this.closePop(true); } });
    pop.addEventListener('click', (e) => { const b = e.target.closest('button[data-t]'); if (!b) return; this.tech = b.dataset.t; this.closePop(); this.apply(); });
    document.addEventListener('pointerdown', (e) => { if (!pop.hidden && !pop.contains(e.target) && !e.target.closest('.chip-more')) this.closePop(); });
  }
  openPop() { this.pop.hidden = false; this.techs.querySelector('.chip-more').setAttribute('aria-expanded', 'true'); const f = this.pop.querySelector('input'); f.value = ''; f.dispatchEvent(new Event('input')); f.focus(); }
  closePop(refocus) { if (this.pop.hidden) return; this.pop.hidden = true; const m = this.techs.querySelector('.chip-more'); m.setAttribute('aria-expanded', 'false'); if (refocus) m.focus(); }
  renderRows() {
    // the grid square is the map's own lettering (Cyrillic on the sheet), so only the Ukrainian rows carry it
    const meta = (p) => esc(p.year) + (LANG === 'uk' && p.grid ? ` · ${esc(p.grid)}` : '');
    this.body.innerHTML = this.data.groups.map((g) => `<section class="grp" data-g="${g.id}">
      <button class="grp-h" type="button" data-g="${g.id}" aria-label="${esc(g.title)}: ${T.zoomHere.toLowerCase()}"><span class="nm">${esc(g.title)}</span><span class="n" data-n>${T.projects(g.projects.length)}</span><span class="go" aria-hidden="true">${T.zoomHere} +</span></button>
      <ol>${g.projects.map((p) => `<li data-id="${p.id}"><a class="row t${p.tier}${p.full ? ' full' : ''}" href="#${p.id}" data-id="${p.id}">
        ${symSVG(p.tier, { S: 19, A: 16, B: 13, C: 11 }[p.tier], p.kindK, { full: !!p.full })}<span class="rt"><span class="meta">${meta(p)}</span><span class="open" aria-hidden="true">${T.open} →</span></span><span class="t">${esc(p.title)}</span>
        <span class="ln">${esc(p.line)}</span>
        ${p.tier === 'S' && p.proof ? `<span class="pf"><b>${esc(p.proof.num)}</b> ${esc(p.proof.label)}</span>` : ''}
        ${p.full ? `<span class="sr">${T.fullMark}</span>` : ''}</a></li>`).join('')}</ol></section>`).join('')
      + `<div class="empty" hidden><p>${T.none}</p><button type="button" class="reset">${T.resetAll}</button></div>`;
  }

  // the map's hint steps aside after the first wheel, drag or click on the map
  chrome() {
    const map = document.getElementById('map');
    if (map) { const used = (e) => { if (e.target.closest?.('.legend, .cartouche, .tcard, .map-toggle')) return; map.classList.add('used');
      map.removeEventListener('wheel', used); map.removeEventListener('pointerdown', used); };
      map.addEventListener('wheel', used, { passive: true }); map.addEventListener('pointerdown', used); }
  }

  matches(p) {
    if (this.tech && !p.stack.includes(this.tech)) return false;
    if (!this.q) return true;
    const q = norm(this.q);
    return [p.title, p.line, p.brief || '', p.stack.join(' '), p.year, p.full?.kicker || ''].some((s) => norm(s).includes(q));
  }

  apply() {
    const set = new Set();
    for (const p of this.data.projects) if (this.matches(p)) set.add(p.id);
    const filtering = !!(this.q || this.tech);
    this.body.querySelectorAll('li[data-id]').forEach((li) => { li.hidden = !set.has(li.dataset.id); });
    this.body.querySelectorAll('.grp').forEach((s) => {
      const g = this.data.groups.find((x) => x.id === s.dataset.g), n = g.projects.filter((p) => set.has(p.id)).length;
      s.hidden = n === 0; s.querySelector('[data-n]').textContent = filtering ? T.ofProjects(n, g.projects.length) : T.projects(g.projects.length);
    });
    this.body.querySelector('.empty').hidden = set.size > 0;
    this.techs.querySelectorAll('.chip[data-t]:not(.picked)').forEach((c) => c.setAttribute('aria-pressed', String(c.dataset.t === this.tech)));
    { // a technology chosen from the popover gets its own chip, pressed
      const pk = this.techs.querySelector('.picked'), top = this.data.techs.slice(0, TOP_TECHS).some((x) => x.name === this.tech);
      pk.hidden = !this.tech || top; if (!pk.hidden) { pk.dataset.t = this.tech; pk.innerHTML = `${esc(this.tech)}<i aria-hidden="true">×</i>`; pk.setAttribute('aria-label', `${this.tech}: ${T.clear.toLowerCase()}`); }
      this.pop.querySelectorAll('button[data-t]').forEach((x) => x.classList.toggle('on', x.dataset.t === this.tech));
    }
    this.techs.querySelector('.clear').hidden = !filtering;
    // highlight the query inside titles
    this.body.querySelectorAll('.row .t').forEach((t) => {
      const p = this.data.byId.get(t.closest('.row').dataset.id), q = this.q;
      if (q && norm(p.title).includes(norm(q))) { const i = norm(p.title).indexOf(norm(q)); t.innerHTML = esc(p.title.slice(0, i)) + '<mark>' + esc(p.title.slice(i, i + q.length)) + '</mark>' + esc(p.title.slice(i + q.length)); }
      else t.textContent = p.title;
    });
    this.found.textContent = filtering ? T.found(set.size, this.data.projects.length) + (this.tech ? ` · ${this.tech}` : '') : '';
    this.on.filter(filtering ? set : null);
  }

  setTech(name) { this.tech = name; this.apply(); }
  setQuery(q) { this.input.value = q; this.q = q; this.apply(); }

  setCurrent(id) {
    this.body.querySelectorAll('.row[aria-current]').forEach((r) => r.removeAttribute('aria-current'));
    const r = id && this.body.querySelector(`.row[data-id="${id}"]`);
    if (r) { r.setAttribute('aria-current', 'true'); const b = this.body.getBoundingClientRect(), rr = r.getBoundingClientRect();
      if (rr.top < b.top + 40 || rr.bottom > b.bottom) r.scrollIntoView({ block: 'center' }); }
  }
  hot(id) { this.body.querySelectorAll('.row.hot').forEach((r) => r.classList.remove('hot')); if (id) this.body.querySelector(`.row[data-id="${id}"]`)?.classList.add('hot'); }
  visibleOrder() { return [...this.body.querySelectorAll('li[data-id]:not([hidden])')].map((li) => li.dataset.id); }
}
