// Map symbols, one plain system (the legend below explains every variant that is drawn anywhere):
// - SHAPE = what the project is: square = work at Kness, circle = my own, pennant = game jam;
// - FILL and SIZE = how important it is: a big filled shape = main (tier S), then strong (A), other (B), small (C, open);
// - «#» inside = the project has a full write-up and its own town on the map (main.js adds it on the map, `full` here).
import { T } from './strings.js';

const SIZE = { S: 24, A: 18, B: 13, C: 10 };
// the «#» town mark, in the units of a 24 px symbol (the same path main.js puts into map markers)
export const TOWN_GLYPH = '<g class="tglyph"><path d="M-3.6 -1.2H3.6M-3.6 1.2H3.6M-1.2 -3.6V3.6M1.2 -3.6V3.6"/></g>';
export function symSVG(tier, size, kind = 'own', opt = {}) {
  const z = size || SIZE[tier], h = z / 2, k = z / 24;
  const shape = (r, cls) => kind === 'work' ? `<rect class="${cls}" x="${-r}" y="${-r}" width="${2 * r}" height="${2 * r}"/>`
    : kind === 'jam' ? `<path class="${cls}" d="M${-r * 0.75} ${r} V${-r} L${r} ${-r * 0.45} L${-r * 0.75} ${r * 0.1}"/>`
    : `<circle class="${cls}" r="${r}"/>`;
  let body = '';
  // tier S: one big filled shape (it used to be a double outline, which read as a mystery «double square»)
  if (tier === 'S') body = shape(9 * k, 'ring fill') + `<circle class="dot" r="${2.2 * k}"/>`;
  else if (tier === 'A') body = shape(8 * k, 'ring') + `<circle class="dot" r="${2.4 * k}"/>`;
  else if (tier === 'B') body = shape(8 * k, 'ring') + `<circle class="dot" r="${1.7 * k}"/>`;
  else body = shape(7.5 * k, 'ring');
  if (kind === 'jam') body = shape(8.5 * k, tier === 'S' ? 'ring fill' : 'ring') + (tier === 'A' ? `<circle class="dot" r="${2 * k}" cx="${-0.75 * 8.5 * k}" cy="${8.5 * k}"/>` : '');
  const g = opt.full ? `<g transform="scale(${k.toFixed(3)})">${TOWN_GLYPH}</g>` : '';
  return `<svg class="sym k-${kind} s${tier}${opt.full ? ' full' : ''}" width="${z}" height="${z}" viewBox="${-h} ${-h} ${z} ${z}" aria-hidden="true"><circle class="halo" r="6"/>${body}${g}</svg>`;
}

// The legend's body: every marker variant that appears on the map or in the list, in plain words.
// (main.js builds a first version; list.js swaps in this one, see NOTES «UI polish».)
export function legendHTML() {
  const L = T.legend;
  const item = (svg, t, cls = '') => `<li${cls ? ` class="${cls}"` : ''}><span class="lk">${svg}</span><span class="lt">${t}</span></li>`;
  return `<p class="lg-h">${L.kindH}</p>
  <ul class="lg-kinds">${['work', 'own', 'jam'].map((k) => item(symSVG('A', 18, k), T.kinds[k])).join('')}</ul>
  <p class="lg-h">${L.tierH}</p>
  <ul class="lg-tiers">${['S', 'A', 'B', 'C'].map((t) => item(symSVG(t, 0, 'own'), T.tiers[t])).join('')}</ul>
  <ul class="lg-more">${item(symSVG('S', 0, 'own', { full: true }), L.full)}${item('<svg class="route" viewBox="0 0 22 10" width="22" height="10"><path d="M0 5H22"/></svg>', T.routeLegend)}</ul>
  <p class="note">${T.legendNote}</p>`;
}
