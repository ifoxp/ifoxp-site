// Loads the 39-project index and the 5 full write-ups, merges them, and builds the technology list.
import { kindOf, districtOf } from './districts.js';
import { LANG } from './lang.js';
import { dataURL } from './world.js';
const IDX_OF = (l) => dataURL(`index.${l}.json`);
const FULL_OF = (l) => dataURL(`projects.${l}.json`);
const GROUP_ALIAS = { 'work-ai': 'work', systems: 'systems', games: 'games' };

// lang: the page's language by default. The map's layout always runs on the Ukrainian texts (label lengths feed the
// placement), so the geometry is the same in both languages; positions are then copied by id.
export async function loadData(lang = LANG) {
  const IDX = IDX_OF(lang), FULL = FULL_OF(lang);
  const [idx, full] = await Promise.all([fetch(IDX).then((r) => r.json()), fetch(FULL).then((r) => r.json())]);
  const fullById = new Map(full.projects.map((p) => [p.id, p]));
  const projects = idx.projects.slice().sort((a, b) => a.rank - b.rank).map((p) => {
    const f = fullById.get(p.id) || null;
    if (f) for (const m of f.media || []) m.url = new URL(m.src, FULL).href, m.poster = m.type === 'video' ? m.url.replace(/\.mp4$/, '.poster.webp') : null;
    const q = { ...p, full: f, short: shortLine(p.line) }; q.kindK = kindOf(q); q.district = districtOf(q); return q;
  });
  const groups = idx.groups.map((g) => ({ ...g, projects: projects.filter((p) => p.group === g.id) }));
  // technologies by how many projects use them
  const count = new Map();
  for (const p of projects) for (const s of p.stack) count.set(s, (count.get(s) || 0) + 1);
  const techs = [...count].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).map(([name, n]) => ({ name, n }));
  return { projects, groups, techs, byId: new Map(projects.map((p) => [p.id, p])) };
}

// the first clause of a project's line, for map labels ("one line")
function shortLine(line) {
  for (const sep of [': ', '; ', ' — ']) {
    const i = line.indexOf(sep);
    if (i >= 28 && i <= 96) return line.slice(0, i);
  }
  return line.replace(/\.$/, '');
}
