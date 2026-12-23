// The reading panel. Layer 1 = what it is, role, period, numbers, stack, links, main media.
// «Читати повністю» opens layer 2 (problem → solution → how → architecture → stack and why);
// «Ще глибше» opens layer 3 (hard problems, decisions, all numbers, AI, result, next, every picture).
import { T } from './strings.js';
import { distName } from './districts.js';
import { archSVG } from './arch.js';
import { symSVG } from './sym.js';
import { TOWNS } from './towns/index.js';

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const tierName = (t) => T.tier1[t];

function mediaEl(m, cls = '') {
  const crop = /nfsu-browser\/site-/.test(m.src) ? ' class="crop-left"' : '';   // the right half of those shots has a headless-only error box
  if (m.type === 'video') return `<video src="${esc(m.url)}" poster="${esc(m.poster)}" muted playsinline loop preload="none" controls aria-label="${esc(m.alt)}"></video>`;
  return `<img src="${esc(m.url)}" alt="${esc(m.alt)}" loading="lazy" decoding="async"${crop}>`;
}
function linksHTML(links) {
  return links && links.length ? `<ul class="links">${links.map((l) => `<li><a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.label)}</a></li>`).join('')}</ul>`
    : `<p class="muted">${T.noLinks}</p>`;
}

// «Показати на мапі» for every project (`#id/misto` works for all 39; on a phone it is the only way to reach a hamlet);
// the five hand-made towns also say what the town shows
const townLink = (p) => `<p class="town-link"><button type="button" data-act="town">${T.showOnMap} →</button>${TOWNS[p.id] ? ` <span>${T.townCta}</span>` : ''}</p>`;

export function renderProject(p, nav) {
  const f = p.full;
  const kick = `<p class="kick"><span>${esc(groupTitle(p.group))}${p.district ? ` · ${esc(distName(p.district))}` : ''}</span><span class="tier">${symSVG(p.tier, 13, p.kindK)} ${esc(tierName(p.tier))}</span><span>${esc(p.year)}</span></p>`;
  const bar = (tabs) => `<div class="pp-bar"><button class="pp-back" type="button" data-act="close">${T.backToList}</button>${tabs}<button class="x" type="button" data-act="close" aria-label="${T.close}">×</button></div>`;
  const pnav = `<nav class="pnav" aria-label="${T.otherProjects}">${nav.prev ? `<a href="#${esc(nav.prev.id)}"><span class="k">← ${T.prev}</span><span class="t">${esc(nav.prev.title)}</span></a>` : ''}${nav.next ? `<a href="#${esc(nav.next.id)}"><span class="k">${T.nextP} →</span><span class="t">${esc(nav.next.title)}</span></a>` : ''}</nav>`;

  if (!f) {
    // a short card: line + brief + stack + proof + links, said plainly
    return `<article class="pp" data-id="${esc(p.id)}">${bar(`<span class="tab solo">${T.short}</span>`)}
      ${kick}<h2 class="title" tabindex="-1">${esc(p.title)}</h2>
      <p class="lede">${esc(p.line)}</p>
      ${p.proof ? `<div class="proofbox"><span class="n">${esc(p.proof.num)}</span><span class="l"><span class="k">${T.proof}</span>${esc(p.proof.label)}</span></div>` : ''}
      <dl class="facts"><dt>${T.role}</dt><dd>${esc(cap(p.role))}</dd><dt>${T.period}</dt><dd>${esc(cap(p.period))}</dd><dt>${T.status}</dt><dd>${esc(cap(p.status))}</dd><dt>${T.kind}</dt><dd>${esc(cap(p.kind))} ${T.projectWord}</dd></dl>
      <p class="body">${esc(p.brief)}</p>
      <h3 class="sec">${T.stack}</h3><ul class="stackline">${p.stack.map((s) => `<li>${esc(s)}</li>`).join('')}</ul>
      <h3 class="sec">${T.links}</h3>${linksHTML(p.links)}
      ${townLink(p)}
      ${pnav}</article>`;
  }

  const media = (f.media || []).filter((m) => !/icon/.test(m.src));
  const phones = media.filter((m) => /phone/.test(m.src));
  // main media: a clip if there is one; else a row of phone screens; else the first picture; else the architecture plan
  const main = media.find((m) => m.type === 'video') || (phones.length >= 2 ? null : media[0]);
  const strip = !main && phones.length >= 2 ? phones.slice(0, 3) : [];
  const rest = media.filter((m) => m !== main && !strip.includes(m));
  const heads = f.headline.slice(0, 4).map((h) => `<div class="hd"><span class="n">${esc(h.num)}</span><span class="u">${esc(h.unit)}</span><span class="l">${esc(h.label)}</span></div>`).join('');
  const tabs = `<nav class="tabs" aria-label="${T.layers}">${[T.layer1, T.layer2, T.layer3].map((t, i) => `<button class="tab" type="button" data-layer="${i + 1}"${i === 0 ? ' aria-current="true"' : ''}><b>${i + 1}</b>${t}</button>`).join('')}</nav>`;
  const A = archSVG(f.architecture);
  const stackGrid = f.stack.map((L) => `<div class="lay"><h4>${esc(L.layer)}</h4><dl>${L.items.map((i) => `<div><dt>${esc(i.name)}</dt><dd>${esc(i.why)}</dd></div>`).join('')}</dl></div>`).join('');
  let k3 = 3; const n3 = () => ++k3;
  const sec = (no, t) => `<h3 class="sec"><span class="no">${no}</span>${t}</h3>`;

  return `<article class="pp" data-id="${esc(p.id)}">${bar(tabs)}
    <section class="layer" data-layer="1" aria-label="${T.layer1}">
      ${kick}<h2 class="title" tabindex="-1">${esc(p.title)}</h2>
      <p class="lede">${esc(f.kicker)}</p>
      <div class="heads">${heads}</div>
      <dl class="facts">
        <dt>${T.role}</dt><dd>${esc(f.role)}</dd>
        <dt>${T.period}</dt><dd>${esc(cap(f.period.text))}</dd>
        <dt>${T.status}</dt><dd>${esc(cap(f.status))}</dd>
        <dt>${T.share}</dt><dd>${esc(f.share)}</dd>
        <dt>${T.team}</dt><dd>${esc(f.team)}</dd>
        <dt>${T.access}</dt><dd>${esc(f.access)}</dd>
      </dl>
      ${sec('1.1', T.stack)}<ul class="stackline">${p.stack.map((s) => `<li>${esc(s)}</li>`).join('')}</ul>
      ${sec('1.2', T.links)}${linksHTML(f.links)}
      ${townLink(p)}
      ${main ? `<div class="media-main"><figure><div class="frame">${mediaEl(main)}</div><figcaption>${esc(main.caption)}</figcaption></figure></div>`
        : strip.length ? `<div class="media-main strip">${strip.map((m) => `<figure><div class="frame">${mediaEl(m)}</div><figcaption>${esc(m.caption)}</figcaption></figure>`).join('')}</div>`
        : `<div class="media-main"><figure><div class="frame plan">${archSVG(f.architecture, 560).svg}</div><figcaption>${T.archThumb}</figcaption></figure></div>`}
      <button class="more" type="button" data-open="2"><span class="a">→</span><span><span class="m">${T.readFull}</span><span class="s">${T.readFullSub}</span></span><span class="lay">${T.layerOf(2)}</span></button>
    </section>
    <section class="layer" data-layer="2" hidden aria-label="${T.layer2}">
      <p class="layer-h">${T.layerOf(2)} · ${T.layer2.toUpperCase()}</p>
      ${sec('2.1', T.problem)}<p class="body">${esc(f.problem)}</p>
      ${sec('2.2', T.solution)}<p class="body">${esc(f.solution)}</p>
      ${sec('2.3', T.how)}<ol class="steps">${f.how.map((h) => `<li><b>${esc(h.title)}</b><p>${esc(h.text)}</p></li>`).join('')}</ol>
      ${sec('2.4', T.arch)}<div class="arch"><p class="arch-sum">${esc(f.architecture.summary)}</p>${A.svg}<p class="muted arch-note">${T.archNote}</p>${A.list}</div>
      ${sec('2.5', T.stackWhy)}<div class="stackgrid">${stackGrid}</div>
      <button class="more" type="button" data-open="3"><span class="a">→</span><span><span class="m">${T.readDeeper}</span><span class="s">${T.readDeeperSub}</span></span><span class="lay">${T.layerOf(3)}</span></button>
    </section>
    <section class="layer" data-layer="3" hidden aria-label="${T.layer3}">
      <p class="layer-h">${T.layerOf(3)} · ${T.layer3.toUpperCase()}</p>
      ${sec('3.1', T.deep)}<div class="deep">${f.deep.map((d) => `<article><h4>${esc(d.title)}</h4><p>${esc(d.text)}</p></article>`).join('')}</div>
      ${sec('3.2', T.decisions)}${f.decisions.map((d) => `<div class="dec"><div><span class="k">${T.chose}</span><span class="chose">${esc(d.choice)}</span></div><div><span class="k">${T.over}</span><span class="over">${esc(d.over)}</span></div><div><span class="k">${T.why}</span><span class="why">${esc(d.why)}</span></div></div>`).join('')}
      ${sec('3.3', T.numbers)}<div class="nums">${[...f.headline.map((h) => ({ num: h.num, label: `${h.unit}: ${h.label}` })), ...f.numbers].map((n) => `<div><b>${esc(n.num)}</b><span>${esc(n.label)}</span></div>`).join('')}</div>
      ${f.ai ? sec('3.' + n3(), T.ai) + `<p class="body">${esc(f.ai)}</p>` : ''}
      ${sec('3.' + n3(), T.result)}<p class="body">${esc(f.result)}</p>
      ${f.next ? sec('3.' + n3(), T.next) + `<p class="body">${esc(f.next)}</p>` : ''}
      ${rest.length ? sec('3.' + n3(), T.media) + `<div class="gallery">${rest.map((m) => `<figure class="${/phone/.test(m.src) ? 'tall' : ''}">${mediaEl(m)}<figcaption>${esc(m.caption)}</figcaption></figure>`).join('')}</div>` : ''}
    </section>
    ${pnav}</article>`;
}

let groups = [];
export function setGroups(g) { groups = g; }
const groupTitle = (id) => groups.find((g) => g.id === id)?.title || id;
const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);

// wire up tabs / «read more» buttons inside a rendered panel
export function wirePanel(root, scroller, reduced) {
  const show = (n, scroll) => {
    root.querySelectorAll('.layer').forEach((L) => { if (+L.dataset.layer <= n) L.hidden = false; });
    root.querySelectorAll('.more').forEach((b) => { if (+b.dataset.open <= n) b.hidden = true; });
    if (scroll) {
      const L = root.querySelector(`.layer[data-layer="${n}"]`);
      if (L) { scroller.scrollTo({ top: n === 1 ? 0 : L.offsetTop - 54, behavior: reduced ? 'auto' : 'smooth' }); }
    }
    setTab(n);
  };
  const setTab = (n) => root.querySelectorAll('.tab[data-layer]').forEach((t) => t.setAttribute('aria-current', String(+t.dataset.layer === n)));
  root.addEventListener('click', (e) => {
    const b = e.target.closest('[data-open], .tab[data-layer]'); if (!b) return;
    show(+(b.dataset.open || b.dataset.layer), true);
  });
  // the tab follows what you read
  scroller.addEventListener('scroll', () => {
    let cur = 1;
    root.querySelectorAll('.layer:not([hidden])').forEach((L) => { if (L.offsetTop - 120 <= scroller.scrollTop) cur = +L.dataset.layer; });
    setTab(cur);
  }, { passive: true });
  // architecture: hovering a link in the list lights its leg and both ends
  root.querySelectorAll('.arch').forEach((A) => {
    const lit = (k, on) => {
      const e = A.querySelector(`.edge[data-e="${k}"]`); if (!e) return;
      e.classList.toggle('hot', on);
      for (const id of [e.dataset.from, e.dataset.to]) A.querySelector(`g.n[data-n="${CSS.escape(id)}"]`)?.classList.toggle('hot', on);
    };
    A.addEventListener('pointerover', (e) => { const li = e.target.closest('[data-e]'); if (li) lit(li.dataset.e, true); });
    A.addEventListener('pointerout', (e) => { const li = e.target.closest('[data-e]'); if (li) lit(li.dataset.e, false); });
  });
  return show;
}
