// Every project's settlement. TOWNS = the five with a full write-up; townFor(p) gives a table for ANY project, so towns,
// villages and hamlets go through the same generator (js/town.js). A hand table (towns/<id>.js) only adds what the data
// can't say (per language where it is words); data/towns.<lang>.json feed the generator through `table.data` / `byLang`.
import nfsu from './nfsu-browser.js';
import kermo from './kermo.js';
import aiPlatform from './ai-platform.js';
import powerline from './powerline.js';
import leyfall from './leyfall.js';
import alexa from './alexa.js';

// data/towns.<lang>.json (the data pass): { "<id>": { size, layers, nodes, edges, story, entry, exit, squares, stone,
// faces } }, the same ids, nodes, edges and layer order in every language. Ukrainian is the canonical one: the plan's
// geometry is built from it, and another language only swaps the words (town.js: makeTown(..., { lang }), townInLang).
// index.<lang>.json gives each project's title per language.
export const LANGS = ['uk', 'en'];
const load = async (f) => { try { const j = await fetch(new URL('../../../data/' + f, import.meta.url)).then((r) => r.json()); const src = j.towns || j.projects || j; return Array.isArray(src) ? Object.fromEntries(src.map((t) => [t.id, t])) : src; } catch { return {}; } };
const [DATA, ...rest] = await Promise.all(['towns.uk.json', ...LANGS.slice(1).map((l) => `towns.${l}.json`), ...LANGS.slice(1).map((l) => `index.${l}.json`)].map(load));
const BY = { uk: DATA }, TITLES = {};
LANGS.slice(1).forEach((l, i) => { BY[l] = rest[i]; TITLES[l] = rest[LANGS.length - 1 + i]; });
const withData = (id, t) => {
  t.byLang = Object.fromEntries(LANGS.map((l) => [l, { data: BY[l][id] || null, title: l === 'uk' ? null : TITLES[l]?.[id]?.title || null }]));
  return DATA[id] ? Object.assign(t, { data: DATA[id], sections: t.sections || DATA[id].sections }) : t;
};

export const TOWNS = Object.fromEntries(Object.entries({ 'nfsu-browser': nfsu, kermo, 'ai-platform': aiPlatform, powerline, leyfall }).map(([id, t]) => [id, withData(id, t)]));
// hand tables of villages and hamlets (only what the data can't say, e.g. the project's sign)
const SMALL = Object.fromEntries(Object.entries({ alexa }).map(([id, t]) => [id, withData(id, t)]));
// a table for any project: its hand table, or a plain one (the generator derives the rest from the data)
const plain = new Map();
export function townFor(p) {
  if (TOWNS[p.id]) return TOWNS[p.id];
  if (SMALL[p.id]) return SMALL[p.id];
  if (!plain.has(p.id)) plain.set(p.id, withData(p.id, {}));
  return plain.get(p.id);
}
