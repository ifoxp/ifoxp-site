// «Місто проєкту», streets first (research/zoom-3d-town.md §3.5). From afar a project is only a marker; close up its
// architecture becomes a town plan; closer still it rises (2.5D here, or the WebGL hologram in town3d.js).
// Data mapping: districts = architecture layers (bands in data-flow order, each with its own street-grid angle),
// LANDMARKS = architecture nodes (whole blocks, L/U shapes, height by links), main streets = edges (A* on a lattice,
// merging into avenues, labelled), stalls on each district's square = stack items with «why», the monument by the
// busiest landmark = headline numbers. Filler lots, fields and minor streets are decoration so it reads as a town.

import { townSite, slopeAt, contourAngle } from './parcels.js';
import { hAt, CELL } from './terrain.js';

export const RT = 105;          // town radius, world units
export const TERR = 1.32;       // territory radius = RT * TERR (layout.js keeps it clear)
export const Z = { streets: 1.35, plan: 1.75, lots: 2.2, tilt0: 2.6, tilt1: 3.8 };   // zoom bands (s, px per world unit)
// Sizes. Every project gets a settlement scaled by `size`: a town (the 5 full write-ups), a village (strong short
// projects) or a hamlet (the rest). k scales the town radius (a house stays a house: blocks keep their size); `lm` caps
// the landmarks; `search`/`want` are townSite()'s search radius and wanted terrace radius; `z` shifts the zoom bands so
// that small settlements appear only close up (the overview stays a clean map).
export const SIZES = {
  town:    { k: 1,    pitch: 1,    lm: 99, search: RT * 2.4, want: RT * 0.85, z: 0,    gates: 2, palisade: true,  walls: true,  moveMarker: true },
  village: { k: 0.62, pitch: 0.88, lm: 8,  search: RT * 0.7, want: RT * 0.5,  z: 0.1,  gates: 2, palisade: true,  walls: true,  moveMarker: false },
  hamlet:  { k: 0.42, pitch: 0.74, lm: 5,  search: RT * 0.5, want: RT * 0.33,  z: 0.25, gates: 1, palisade: false, walls: false, moveMarker: false },
};
export const sizeOf = (p, table = {}) => { const z = townSpec(p, table).size; return SIZES[z] ? z : 'hamlet'; };

// ---- the town's data: towns.uk.json (via the table's `data`) and the hand table over what the write-up implies ----
// Precedence: the hand table (towns/<id>.js) > data/towns.uk.json > derived from projects.uk.json / index.uk.json.
const TINTS = ['bone', 'frost', 'slate', 'sea'];
const FACE_ALIAS = { longhouse: 'long', storehouse: 'stilts', store: 'stilts' };
// a layer's face from its plain words (only when neither the table nor the data says)
const FACE_RULES = [   // tested on the layer's name
  [/збір|генер|компіл|build|модул/i, 'smithy'],
  [/сервер|дані|сховищ|storage|data|довідник/i, 'stilts'],
  [/інфраструкт|тест|^ci$|деплой|розгорт/i, 'workshop'],
  [/ядро|core/i, 'hall'],
  [/^ші$|^ai$|модел|llm|розрах|обчисл/i, 'mill'],
  [/мереж|інтеграц|autocad|net/i, 'boathouse'],
  [/інтерфейс|браузер|клієнт|телефон|чат|^ui$/i, 'market'],
];
// a technology's house in a village built from the stack alone
const TECH_FACES = [
  [/sql|mongo|redis|sqlite|postgres|база|storage|s3\b|minio|json/i, 'stilts'],
  [/docker|actions|caddy|nginx|linux|wsl|ci\b|kubernetes|systemd/i, 'workshop'],
  [/openai|gpt|claude|gemini|llm|whisper|pytorch|torch|ollama|модел|baselines|qwen|llama|ші\b|ai\b/i, 'mill'],
  [/react|vue|svelte|css|html|wpf|winforms|tkinter|qt|next|ui\b|unity|godot|pyqt|electron|tauri/i, 'market'],
  [/telegram|bot|websocket|webrtc|mqtt|http|api|grpc|socket|usb|nfc|serial/i, 'boathouse'],
];
const techFace = (name) => (TECH_FACES.find(([re]) => re.test(name)) || [0, 'long'])[1];
const TOWER_RULES = [/тест|test/i, /захист|guard|безпек/i, /релей|relay/i, /вхід|sso|auth/i];
// lower-case the first letter of a plain word only (keeps «ШІ», «ПК», «Android», «Rust» as they are)
// a table's words may be one string (Ukrainian) or { uk, en, … }
const inLang = (v, lang) => (v == null ? null : typeof v === 'string' ? (lang === 'uk' ? v : null) : v[lang] ?? null);
const lc1 = (s) => (s && (/^[А-ЯҐЄІЇ][а-яґєії'’-]/.test(s) || /^(The|A|An|Every|Each|Its|Their|All|One|Your)\s/.test(s)) ? s[0].toLowerCase() + s.slice(1) : s || '');
const cap1 = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);
// the stone's plain words for a short project: the proof's number and its first words
const STOP = new Set(['з', 'із', 'зі', 'на', 'у', 'в', 'і', 'й', 'та', 'а', 'про', 'для', 'від', 'до', 'за', 'по', 'один', 'одна', 'одне', 'між',
  'якими', 'який', 'яка', 'всієї', 'усієї', 'всього', 'двох', 'трьох', 'чотирьох', '—', '→',
  'a', 'an', 'the', 'of', 'to', 'in', 'on', 'for', 'and', 'with', 'by', 'from', 'at', 'its', 'their', 'or', 'as', 'that', 'which']);
// the stone's words for a project without headline numbers: its proof, cut at a phrase end (≤ 32 characters)
function proofLine(p) {
  if (!p.proof) return [p.year, p.status].filter(Boolean).join(' · ');
  const w = `${p.proof.num} ${p.proof.label.split(/[,;:(]| — /)[0].trim()}`.split(/\s+/), out = [];
  for (const x of w) { if ((out.join(' ') + ' ' + x).trim().length > 32 && out.length >= 2) break; out.push(x); }
  const cut = out.length < w.length, last = () => out[out.length - 1];
  while (out.length > 2 && (STOP.has(last().toLowerCase()) || /^[≈~]?[\d,.]+$/.test(last()) || (cut && (/(ий|ій|ої|ого|ому|их|ими|ні|но)$/.test(last()) || /^[A-Z]/.test(last()) && /^[A-Z]/.test(w[out.length] || ''))))) out.pop();
  return out.join(' ');
}
// the story: the richest simple path along the data flow (sources → the hall → a sink), more layers and nodes is better
function deriveStory(nodes, edges, hallId, layers) {
  const out = new Map(nodes.map((n) => [n.id, []])), inn = new Map(nodes.map((n) => [n.id, 0])), layer = new Map(nodes.map((n) => [n.id, n.layer]));
  for (const e of edges) if (out.has(e.from) && out.has(e.to)) { out.get(e.from).push(e.to); inn.set(e.to, inn.get(e.to) + 1); }
  let srcs = nodes.filter((n) => !inn.get(n.id) && out.get(n.id).length).map((n) => n.id); if (!srcs.length) srcs = nodes.map((n) => n.id);
  let best = null, budget = 40000;
  const walk = (path) => {
    if (--budget < 0) return;
    const last = path[path.length - 1], nx = out.get(last).filter((q) => !path.includes(q));
    if (path.length > 1) { let back = 0; for (let i = 1; i < path.length; i++) if (layers.indexOf(layer.get(path[i])) < layers.indexOf(layer.get(path[i - 1]))) back++;
      const sc = path.length + (path.includes(hallId) ? 2 : 0) + new Set(path.map((q) => layer.get(q))).size * 1.5 + (out.get(last).length ? 0 : 1) - back * 1.5;
      if (!best || sc > best.sc) best = { sc, path: path.slice() }; }
    if (path.length < 8) for (const q of nx) { path.push(q); walk(path); path.pop(); }
  };
  for (const s of srcs) walk([s]);
  return best ? best.path : [];
}
// stack items per layer: the items its components' tech names (each item goes to the layer that names it most)
function deriveSquares(layers, nodes, stack) {
  const by = new Map(layers.map((L) => [L, []])), tally = new Map();
  for (const n of nodes) for (const it of matchStack(n.tech || '', stack, true)) { const m = tally.get(it.name) || new Map(); m.set(n.layer, (m.get(n.layer) || 0) + 1); tally.set(it.name, m); }
  for (const [name, m] of tally) { const L = [...m].sort((a, b) => b[1] - a[1] || layers.indexOf(a[0]) - layers.indexOf(b[0]))[0][0]; if (by.get(L).length < 6) by.get(L).push(name); }
  return by;
}
// Everything the generator needs, in one shape, whatever the source:
// { size, layers[], wards{layer: {tint, name, stack[], face}}, nodes[{id,label,tech,layer}], edges[{from,to,label}],
//   story[], tower, entry, exit, stone, stack[{layer, items[{name, why}]}], sections, title }
const specs = new WeakMap();
export function townSpec(p, table = {}) {
  const memo = specs.get(p); if (memo && memo.table === table) return memo.spec;
  const d = table.data || {}, f = p.full;
  const size = table.size || d.size || (f ? 'town' : p.tier === 'S' || p.tier === 'A' ? 'village' : 'hamlet');
  // the stack with its «why» (the hover card): the write-up's, else the data's squares by district, else bare names
  const flatSq = Array.isArray(d.squares) && d.squares.length && d.squares[0].name !== undefined ? d.squares : null;
  const sqStack = flatSq ? [...new Set(flatSq.map((x) => x.layer))].map((L) => ({ layer: L, items: flatSq.filter((x) => x.layer === L).map(({ name, why }) => ({ name, why: why || '' })) })) : null;
  const stack = d.stack || f?.stack || sqStack || [{ layer: 'Стек', items: (p.stack || []).map((name) => ({ name, why: '' })) }];
  let nodes = (d.nodes || f?.architecture?.nodes || null)?.map((n) => ({ ...n }));
  let edges = (d.edges || f?.architecture?.edges || null)?.map((e) => ({ ...e }));
  const fromStack = !nodes;
  if (fromStack) {   // no architecture: the houses are the project's technologies, round its main language (the first item)
    const one = d.layers?.[0]?.id || d.layers?.[0] || p.title;
    nodes = (p.stack || []).map((name, i) => ({ id: 's' + i, label: name, tech: '', layer: typeof one === 'string' ? one : p.title, face: i ? techFace(name) : 'hall' }));
    edges = nodes.slice(1).map((n) => ({ from: nodes[0].id, to: n.id, label: '' }));
  }
  edges = edges || [];
  // a village or a hamlet keeps its busiest components
  const cap = (SIZES[size] || SIZES.hamlet).lm;
  if (nodes.length > cap) {
    const deg = new Map(); for (const e of edges) for (const id of [e.from, e.to]) deg.set(id, (deg.get(id) || 0) + 1);
    const keep = new Set(nodes.slice().sort((a, b) => (deg.get(b.id) || 0) - (deg.get(a.id) || 0)).slice(0, cap).map((n) => n.id));
    nodes = nodes.filter((n) => keep.has(n.id)); edges = edges.filter((e) => keep.has(e.from) && keep.has(e.to));
  }
  // layers: the data's order (strings or {id, name, tint, face, stack}), else the order the nodes name them
  const dl = (d.layers || []).map((L) => (typeof L === 'string' ? { id: L } : { ...L, id: L.id || L.layer }));
  const layers = []; for (const L of dl) if (nodes.some((n) => n.layer === L.id)) layers.push(L.id);
  for (const n of nodes) if (!layers.includes(n.layer)) layers.push(n.layer);
  const sq = d.squares ? null : fromStack ? null : deriveSquares(layers, nodes, stack);
  const squaresOf = (L) => { const s = d.squares; if (!s) return sq?.get(L) || [];
    if (flatSq) return flatSq.filter((x) => x.layer === L).map(({ name, why }) => ({ name, why: why || '' }));   // [{layer, name, why}]
    if (Array.isArray(s)) { const q = s.find((x) => x.layer === L); return q ? q.items || q.stack || [] : []; } return s[L] || []; };
  const faceOf = (L) => { const t = (Array.isArray(table.faces) ? table.faces[layers.indexOf(L)] : table.faces?.[L]) || d.faces?.[L] || dl.find((x) => x.id === L)?.face; if (t) return FACE_ALIAS[t] || t;
    if (fromStack) return 'long';
    return (FACE_RULES.find(([re]) => re.test(L)) || [0, 'long'])[1]; };
  const wards = {};
  layers.forEach((L, i) => { const t = (Array.isArray(table.wards) ? table.wards[i] : table.wards?.[L]) || {}, x = dl.find((q) => q.id === L) || {};
    wards[L] = { tint: t.tint || x.tint || TINTS[i % TINTS.length], name: inLang(t.name, 'uk') || x.name || (fromStack ? p.title : cap1(L)), stack: t.stack || x.stack || squaresOf(L), face: faceOf(L) }; });
  const deg = new Map(); for (const e of edges) for (const id of [e.from, e.to]) deg.set(id, (deg.get(id) || 0) + 1);
  const hallId = nodes.slice().sort((a, b) => (deg.get(b.id) || 0) - (deg.get(a.id) || 0))[0]?.id;
  // the watchtower: the table's, else in the district the data marks `tower` (its other houses become workshops),
  // else (no data) a node whose name says test / guard / relay / entrance
  let tower = table.tower ?? d.tower;
  const towerLayer = layers.find((L) => wards[L].face === 'tower');
  if (tower === undefined && towerLayer) {
    const ns = nodes.filter((n) => n.layer === towerLayer && n.id !== hallId);
    tower = (TOWER_RULES.map((re) => ns.find((q) => re.test(q.id) || re.test(q.label))).find(Boolean) || ns.sort((a, b) => (deg.get(b.id) || 0) - (deg.get(a.id) || 0))[0])?.id ?? null;
  }
  if (towerLayer) wards[towerLayer].face = 'workshop';
  if (tower === undefined) { tower = null; if (size !== 'hamlet' && !fromStack && !d.faces) for (const re of TOWER_RULES) { const n = nodes.find((q) => q.id !== hallId && (re.test(q.id) || re.test(q.label))); if (n) { tower = n.id; break; } } }
  const story = table.story || d.story || (fromStack ? [nodes[1]?.id, nodes[0]?.id, nodes[2]?.id].filter(Boolean) : deriveStory(nodes, edges, hallId, layers));
  const hs = f?.headline?.slice(0, 4).map((h) => `${h.num} ${h.unit}`).join(' · ');
  const spec = { size, layers, wards, nodes, edges, story, tower, stack, fromStack, title: p.title,
    entry: inLang(table.entry, 'uk') || d.entry || null, exit: inLang(table.seaSign, 'uk') || d.exit || null, gateWord: inLang(table.gateText, 'uk') || 'Вхід',
    // a project with no number in the data gets no number on its stone: only its name (never invented)
    stone: table.stone || d.stone || (d.stone === null ? p.title : hs || proofLine(p)), sections: table.sections || d.sections || null };
  specs.set(p, { table, spec });
  return spec;
}

const TINT = { bone: '236,230,218', frost: '143,208,255', slate: '172,188,230', sea: '140,208,186' };
const INK = '188,211,230', BONE = '236,230,218', GOLD = '255,196,107', RUNE = '143,208,255';
export const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export const smoother = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * t * (t * (t * 6 - 15) + 10); };
function mulberry(a) { return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const hash = (s) => [...s].reduce((h, c) => Math.imul(h ^ c.charCodeAt(0), 16777619), 2166136261);

// ---- polygon helpers ----
const area = (P) => { let a = 0; for (let i = 0; i < P.length; i++) { const [x0, y0] = P[i], [x1, y1] = P[(i + 1) % P.length]; a += x0 * y1 - x1 * y0; } return Math.abs(a) / 2; };
export const centroid = (P) => { let x = 0, y = 0; for (const p of P) { x += p[0]; y += p[1]; } return [x / P.length, y / P.length]; };
const shrink = (P, k, c = centroid(P)) => P.map(([x, y]) => [c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k]);
function clipHalf(P, px, py, nx, ny) {
  const out = [], d = (q) => (q[0] - px) * nx + (q[1] - py) * ny;
  for (let i = 0; i < P.length; i++) {
    const a = P[i], b = P[(i + 1) % P.length], da = d(a), db = d(b);
    if (da >= 0) out.push(a);
    if ((da >= 0) !== (db >= 0)) { const t = da / (da - db); out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]); }
  }
  return out;
}
function split(P, rnd, minA, out, depth = 0) {
  if (area(P) < minA || depth > 7) { out.push(P); return; }
  let li = 0, ll = 0;
  for (let i = 0; i < P.length; i++) { const a = P[i], b = P[(i + 1) % P.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l > ll) { ll = l; li = i; } }
  const a = P[li], b = P[(li + 1) % P.length], t = 0.38 + rnd() * 0.24, ox = a[0] + (b[0] - a[0]) * t, oy = a[1] + (b[1] - a[1]) * t;
  const nx = (b[0] - a[0]) / ll, ny = (b[1] - a[1]) / ll;
  const A = clipHalf(P, ox, oy, nx, ny), B = clipHalf(P, ox, oy, -nx, -ny);
  if (A.length < 3 || B.length < 3) { out.push(P); return; }
  split(A, rnd, minA, out, depth + 1); split(B, rnd, minA, out, depth + 1);
}
const distSeg = (p, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy || 1, t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L)); return Math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dy * t); };
const distPath = (p, pts) => { let d = Infinity; for (let i = 1; i < pts.length; i++) d = Math.min(d, distSeg(p, pts[i - 1], pts[i])); return d; };
export const inPoly = (x, y, P) => { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const [xi, yi] = P[i], [xj, yj] = P[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; };
const chaikin = (pts) => { const out = [pts[0]]; for (let i = 0; i < pts.length - 1; i++) { const [a, b] = [pts[i], pts[i + 1]]; out.push([a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25], [a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75]); } out.push(pts[pts.length - 1]); return out; };

// an oriented box round a polygon: along its longest edge
export function obb(P) {
  let li = 0, ll = 0; for (let i = 0; i < P.length; i++) { const a = P[i], b = P[(i + 1) % P.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l > ll) { ll = l; li = i; } }
  const a = P[li], b = P[(li + 1) % P.length], ax = [(b[0] - a[0]) / ll, (b[1] - a[1]) / ll], pr = [-ax[1], ax[0]];
  let u0 = Infinity, u1 = -Infinity, v0 = Infinity, v1 = -Infinity;
  for (const q of P) { const u = q[0] * ax[0] + q[1] * ax[1], v = q[0] * pr[0] + q[1] * pr[1]; u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); }
  const cu = (u0 + u1) / 2, cv = (v0 + v1) / 2;
  return { c: [ax[0] * cu + pr[0] * cv, ax[1] * cu + pr[1] * cv], ax, len: u1 - u0, wid: v1 - v0 };
}
// a building: a long, low house with a steep gabled ridge (height ≤ width); a tower is the one tall thing in town
export function house(c, ax, L, Wd, tower) {
  const pr = [-ax[1], ax[0]], co = (u, v) => [c[0] + ax[0] * u + pr[0] * v, c[1] + ax[1] * u + pr[1] * v];
  const b = { c, ax, L, Wd, tower: !!tower, eave: tower ? Wd * 2.4 : Wd * 0.42, ridge: tower ? Wd * 3.2 : Wd * 0.95, rh: tower ? 0 : L / 2 - Wd * 0.08 };
  b.P = [co(-L / 2, -Wd / 2), co(L / 2, -Wd / 2), co(L / 2, Wd / 2), co(-L / 2, Wd / 2)];
  b.R = [co(-b.rh, 0), co(b.rh, 0)];
  return b;
}

// the faces the renderer has no special part for yet are shaped here (the plan carries eave, ridge, length, width):
// a hall is wide and high-roofed; a market is low open stalls; a mill a squat tower-like body under a steep roof;
// a boathouse (naust) a long roof that comes down almost to the ground
const FACE_SHAPE = {
  hall: (b, lm) => { if (!lm) return; b.ridge = b.Wd * 1.08; b.eave = b.Wd * 0.46; b.h = b.ridge; },
  market: (b) => { b.ridge = b.Wd * 0.58; b.eave = b.Wd * 0.34; b.h = b.ridge; },
  mill: (b, lm) => { if (!lm) return; const L2 = Math.min(b.L, b.Wd * 1.15), rh = Math.max(0, L2 / 2 - b.Wd * 0.08) * 0.3;
    b.P = rectAt(b.c, b.ax, L2, b.Wd); b.L = L2; b.rh = rh; b.R = [[b.c[0] - b.ax[0] * rh, b.c[1] - b.ax[1] * rh], [b.c[0] + b.ax[0] * rh, b.c[1] + b.ax[1] * rh]];
    b.eave = b.Wd * 1.05; b.ridge = b.Wd * 1.75; b.h = b.ridge; },
  boathouse: (b) => { b.ridge = b.Wd * 0.88; b.eave = b.Wd * 0.16; b.h = b.ridge; },
};
const rectAt = (c, ax, L, Wd) => { const pr = [-ax[1], ax[0]], co = (u, v) => [c[0] + ax[0] * u + pr[0] * v, c[1] + ax[1] * u + pr[1] * v]; return [co(-L / 2, -Wd / 2), co(L / 2, -Wd / 2), co(L / 2, Wd / 2), co(-L / 2, Wd / 2)]; };
// the words on a gate: «Вхід: копія гри гравця»; a label that already says it is a gate stands alone
// (legacy: the NFS table's hand story keeps its plain toLowerCase)
function gateWords(label, word, legacy) {
  if (!label) return '';
  if (new RegExp('^' + word, 'i').test(label)) return label;
  if (/вхід|вихід|брама|^entry|^exit|gate/i.test(label)) return cap1(label);
  return word + ': ' + (legacy ? label.toLowerCase() : lc1(label));
}
const zBands = (dz) => (dz ? { streets: Z.streets + dz, plan: Z.plan + dz, lots: Z.lots + dz * 0.5, tilt0: Z.tilt0, tilt1: Z.tilt1 } : Z);

// ---- the site ----
// Where a project's settlement stands: the widest flat terrace in its parcel at its size (parcels.js: townSite). The
// five towns are exactly as before. A parcel too small for a village steps down to a hamlet; a hamlet that finds no
// terrace takes whatever gentle ground its parcel has near the marker. The result carries the size it was built for.
export function siteFor(p, table, parcels, k) {
  let size = sizeOf(p, table), SZ = SIZES[size];
  let s = townSite(parcels, k, p.x, p.y, SZ.search, SZ.want);
  if (size === 'town') return s && Object.assign(s, { size });
  const enough = (q, want) => q && q.area >= Math.PI * (want * 0.62) ** 2;
  if (!enough(s, SZ.want) && size === 'village') { size = 'hamlet'; SZ = SIZES.hamlet; const s2 = townSite(parcels, k, p.x, p.y, SZ.search, SZ.want); if (s2) s = s2; }
  if (!enough(s, SZ.want)) { const s2 = looseSite(parcels, k, p.x, p.y, SZ.want); if (s2 && (!s || s2.area > s.area)) s = s2; }
  return s && Object.assign(s, { size });
}
function looseSite(P, k, x0, y0, want) {
  let res = null;
  for (const sMax of [0.02, 0.04, 0.08]) { const q = looseAt(P, k, x0, y0, want, sMax); if (q && (!res || q.area > res.area)) res = q; if (res && res.area >= Math.PI * (want * 0.62) ** 2) break; }
  return res;
}
function looseAt(P, k, x0, y0, want, sMax) {
  const ok = (x, y) => P.at(x, y) === k && hAt(x, y) > 0.04 && slopeAt(x, y) < sMax;
  let best = null;
  for (let y = y0 - want; y <= y0 + want; y += 6) for (let x = x0 - want; x <= x0 + want; x += 6) {
    if (!ok(x, y)) continue; let c = 0;
    for (let v = -want; v <= want; v += 6) for (let u = -want; u <= want; u += 6) if (u * u + v * v < want * want && ok(x + u, y + v)) c++;
    const sc = c - Math.hypot(x - x0, y - y0) * 0.05; if (!best || sc > best.sc) best = { x, y, sc };
  }
  if (!best) return null;
  const R2 = want * 1.12, x0c = best.x - R2, y0c = best.y - R2, n = Math.ceil((2 * R2) / CELL) + 1, m = new Uint8Array(n * n);
  const W2 = (i, j) => [x0c + i * CELL, y0c + j * CELL], q = [[Math.round((best.x - x0c) / CELL), Math.round((best.y - y0c) / CELL)]]; m[q[0][1] * n + q[0][0]] = 1;
  while (q.length) { const [i, j] = q.pop(); for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = i + di, b = j + dj; if (a < 0 || b < 0 || a >= n || b >= n || m[b * n + a]) continue;
    const [x, y] = W2(a, b); if (Math.hypot(x - best.x, y - best.y) > R2 || !ok(x, y)) continue; m[b * n + a] = 1; q.push([a, b]); } }
  const cells = []; for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) if (m[j * n + i]) cells.push(W2(i, j));
  const zoneAt = (x, y) => { const i = Math.round((x - x0c) / CELL), j = Math.round((y - y0c) / CELL); return i >= 0 && j >= 0 && i < n && j < n && m[j * n + i] === 1; };
  return { C: [best.x, best.y], zoneAt, cells, area: cells.length * CELL * CELL, hc: hAt(best.x, best.y), slopeAt, contourAngle, loose: true };
}

// A terrace much wider than the town needs leaves empty plinth. Keep about `budget` units² of it, grown outward from a
// spine through the centre: the spine lies along the terrace (or points at the water when the parcel has a shore), its
// length follows the story's steps, and the growth is a walk over the terrace (steeper and rougher cells later), so the
// town keeps the terrace's own ragged outline instead of an ellipse.
function compact(site, budget, o) {
  if (!site || site.area <= budget) return site;
  const C = site.C, n = site.cells.length; let xx = 0, yy = 0, xy = 0;
  for (const [x, y] of site.cells) { const dx = x - C[0], dy = y - C[1]; xx += dx * dx; yy += dy * dy; xy += dx * dy; }
  const a = 0.5 * Math.atan2(2 * xy, xx - yy); let dir = [Math.cos(a), Math.sin(a)];
  // water on the parcel's side: the nearest wet point whose way from the centre runs over our own land
  let wet = null;
  for (let r = 20; r <= o.reach && !wet; r += 8) for (let k = 0; k < 32; k++) { const t = (k / 32) * Math.PI * 2, q = [C[0] + Math.cos(t) * r, C[1] + Math.sin(t) * r];
    if (!o.landAt(q[0], q[1]) && o.own(C[0] + Math.cos(t) * r * 0.6, C[1] + Math.sin(t) * r * 0.6)) { wet = { q, r }; break; } }
  const half = Math.sqrt(budget) * 0.5 * (0.8 + 0.08 * Math.min(8, o.steps));
  let A, B;
  if (wet) { dir = [(wet.q[0] - C[0]) / wet.r, (wet.q[1] - C[1]) / wet.r]; const fw = Math.min(half * 1.3, wet.r - 4); A = [C[0] - dir[0] * (2 * half - fw), C[1] - dir[1] * (2 * half - fw)]; B = [C[0] + dir[0] * fw, C[1] + dir[1] * fw]; }
  else { A = [C[0] - dir[0] * half, C[1] - dir[1] * half]; B = [C[0] + dir[0] * half, C[1] + dir[1] * half]; }
  // a walk over the zone's cells from the spine (Dijkstra on the cell grid; the cost grows with slope and a little noise)
  let x0 = Infinity, y0 = Infinity; for (const [x, y] of site.cells) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); }
  const key = (x, y) => Math.round((y - y0) / CELL) * 100000 + Math.round((x - x0) / CELL), at = new Map(site.cells.map((c, i) => [key(c[0], c[1]), i]));
  const dist = new Float64Array(n).fill(Infinity), done = new Uint8Array(n), nz = (x, y) => 0.5 + 0.5 * Math.sin(x * 0.11 + Math.sin(y * 0.07) * 2) * Math.cos(y * 0.09 - x * 0.03);
  site.cells.forEach(([x, y], i) => { if (distSeg([x, y], A, B) < CELL * 1.5) dist[i] = 0; });
  if (!dist.some((d) => d === 0)) { let bi = 0, bd = Infinity; site.cells.forEach(([x, y], i) => { const d = Math.hypot(x - C[0], y - C[1]); if (d < bd) { bd = d; bi = i; } }); dist[bi] = 0; }
  const keepN = Math.max(1, Math.round(budget / (CELL * CELL))), out = [];
  for (let it = 0; it < keepN; it++) {
    let bi = -1, bd = Infinity; for (let i = 0; i < n; i++) if (!done[i] && dist[i] < bd) { bd = dist[i]; bi = i; }
    if (bi < 0) break; done[bi] = 1; out.push(site.cells[bi]);
    const [x, y] = site.cells[bi];
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const j = at.get(key(x + dx * CELL, y + dy * CELL)); if (j === undefined || done[j]) continue;
      const c = bd + CELL * (1 + site.slopeAt(x, y) * 120 + nz(x, y) * 0.9); if (c < dist[j]) dist[j] = c; }
  }
  const keep = new Set(out.map(([x, y]) => key(x, y)));
  return { ...site, cells: out, area: out.length * CELL * CELL, zoneAt: (x, y) => keep.has(key(x, y)) && site.zoneAt(x, y), spine: [A, B], wet: wet && wet.q };
}

// ---- the plan ----
// opt.inParcel(x, y): true on the project's own parcel (scenery outside the palisade stays on it when given)
// opt.lang: the words' language ('uk' by default). The geometry is always built from the Ukrainian (canonical) data and
// another language only swaps the words, so a town is the same place in every language.
export function makeTown(p, table = {}, landAt, site, opt = {}) {
  const lang = opt.lang || globalThis.__LANG || 'uk';
  if (lang !== 'uk') return townInLang(makeTown(p, table, landAt, site, { ...opt, lang: 'uk' }), table, lang);
  let sp = townSpec(p, table);
  if (site?.size && site.size !== sp.size && SIZES[site.size]) sp = townSpec(p, { ...table, size: site.size });
  const SZ = SIZES[sp.size] || SIZES.hamlet, R = RT * SZ.k;
  const arch = { nodes: sp.nodes, edges: sp.edges }, rnd = mulberry(hash(p.id)), C = site ? site.C.slice() : [p.x, p.y];
  const own = opt.inParcel || (() => true);
  // NFS is the approved reference (round 10): `legacy` keeps its whole terrace, its grove, its scenery and its words
  const legacy = !!table.legacy, rnd2 = mulberry(hash(p.id + ':decor'));
  if (!legacy) site = compact(site, sp.nodes.length * (sp.size === 'hamlet' ? 1500 : 900), { landAt, own, steps: (sp.story || []).length, reach: RT * SZ.k * 1.7 });
  // the town's long axis follows its terrace (principal axis of the buildable zone)
  let phi = table.rotate ?? -0.12;
  if (site) { let xx = 0, yy = 0, xy = 0; for (const [x, y] of site.cells) { const dx = x - C[0], dy = y - C[1]; xx += dx * dx; yy += dy * dy; xy += dx * dy; } phi = 0.5 * Math.atan2(2 * xy, xx - yy); }
  const ca = Math.cos(phi), sa = Math.sin(phi);
  const toW = (u, v) => [C[0] + u * ca - v * sa, C[1] + u * sa + v * ca];                // town frame → world
  const toU = (x, y) => { const dx = x - C[0], dy = y - C[1]; return [dx * ca + dy * sa, -dx * sa + dy * ca]; };
  const ph = rnd() * 6.28, ph2 = rnd() * 6.28;
  const outR = (a) => R * (0.9 + 0.07 * Math.sin(2 * a + ph) + 0.05 * Math.sin(5 * a + ph2));
  const inside = site ? (x, y) => site.zoneAt(x, y) : (x, y, k = 1) => { const [u, v] = toU(x, y), a = Math.atan2(v, u); return Math.hypot(u, v) < outR(a) * k; };

  // 1. districts as bands across the town in data-flow order; nodes by barycentre, then a small force layout
  const layers = sp.layers.slice();
  const nL = layers.length;
  let colU = layers.map((_, i) => (nL === 1 ? 0 : -0.62 + (1.24 * i) / (nL - 1)) * R);
  if (site) {   // the bands share out the terrace's length
    const us = site.cells.map(([x, y]) => toU(x, y)[0]).sort((a, b) => a - b), q = (t) => us[Math.floor(t * (us.length - 1))];
    const u0 = q(0.1), u1 = q(0.9); colU = layers.map((_, i) => (nL === 1 ? (u0 + u1) / 2 : u0 + ((u1 - u0) * i) / (nL - 1)));
  }
  const deg = new Map(); for (const e of arch.edges) for (const id of [e.from, e.to]) deg.set(id, (deg.get(id) || 0) + 1);
  const pos = new Map();
  layers.forEach((L, li) => arch.nodes.filter((n) => n.layer === L).forEach((n, k, a) => pos.set(n.id, [colU[li], (k - (a.length - 1) / 2) * R * 0.36])));
  for (let it = 0; it < 2; it++) layers.forEach((L, li) => {   // barycentre ordering (fewer crossings)
    const ns = arch.nodes.filter((n) => n.layer === L);
    const bary = (n) => { const nb = arch.edges.filter((e) => e.from === n.id || e.to === n.id).map((e) => pos.get(e.from === n.id ? e.to : e.from)[1]); return nb.length ? nb.reduce((a, b) => a + b) / nb.length : pos.get(n.id)[1]; };
    ns.sort((a, b) => bary(a) - bary(b)).forEach((n, k) => pos.set(n.id, [colU[li] + (rnd() - 0.5) * R * 0.08, (k - (ns.length - 1) / 2) * R * 0.36 * (1 + (rnd() - 0.5) * 0.3)]));
  });
  for (let it = 0; it < 200; it++) {
    const F = new Map(arch.nodes.map((n) => [n.id, [0, 0]]));
    for (const e of arch.edges) { const a = pos.get(e.from), b = pos.get(e.to), dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1, k = (d - R * 0.4) * 0.02;
      F.get(e.from)[0] += dx / d * k; F.get(e.from)[1] += dy / d * k; F.get(e.to)[0] -= dx / d * k; F.get(e.to)[1] -= dy / d * k; }
    for (const a of arch.nodes) for (const b of arch.nodes) { if (a === b) continue; const A = pos.get(a.id), B = pos.get(b.id), dx = A[0] - B[0], dy = A[1] - B[1], d = Math.hypot(dx, dy) || 1;
      if (d < R * 0.34) { const k = (R * 0.34 - d) * 0.08; F.get(a.id)[0] += dx / d * k; F.get(a.id)[1] += dy / d * k; } }
    for (const n of arch.nodes) { const P = pos.get(n.id), Fv = F.get(n.id), li = layers.indexOf(n.layer);
      Fv[0] += (colU[li] - P[0]) * 0.06; const r = Math.hypot(P[0], P[1]);
      if (site && !inside(...toW(P[0], P[1]))) { Fv[0] -= P[0] * 0.08; Fv[1] -= P[1] * 0.08; }
      else if (!site && r > R * 0.7) { Fv[0] -= P[0] / r * (r - R * 0.7) * 0.2; Fv[1] -= P[1] / r * (r - R * 0.7) * 0.2; }
      P[0] += Fv[0]; P[1] += Fv[1]; }
  }

  // 2. a street grid per district, each at its own angle; cells clipped to the district's band
  const S = RT * 0.17 * SZ.pitch * (site ? Math.min(1, Math.max(site.loose ? 0.35 : 0.72, Math.sqrt(site.area / (Math.PI * (R * 0.85) ** 2)))) : 1), hw = S * 0.13;                               // block pitch and half a minor street
  const ang = layers.map((_, i) => [0, 0.21, -0.14, 0.42, -0.3][i % 5]);
  const bandOf = (u) => { let best = 0, bd = Infinity; colU.forEach((c, i) => { const d = Math.abs(u - c); if (d < bd) { bd = d; best = i; } }); return best; };
  const cells = [];                                                 // {d, i, j, P (world), c, use}
  layers.forEach((L, d) => {
    // streets follow the contours of this district's ground (hill-town style); on flat ground, a turned grid
    let ta = phi + ang[d];
    if (site) { const bc = site.cells.filter(([x, y]) => bandOf(toU(x, y)[0]) === d), m = bc.length ? centroid(bc) : C, ct = site.contourAngle(m[0], m[1], R * 0.25);
      if (ct.strength > 1e-4) ta = ct.a; }
    const cA = Math.cos(ta), sA = Math.sin(ta);
    const g2w = (x, y) => [C[0] + x * cA - y * sA, C[1] + x * sA + y * cA];
    const n = Math.ceil(R * 1.1 / S);
    for (let i = -n; i < n; i++) for (let j = -n; j < n; j++) {
      const c = g2w((i + 0.5) * S, (j + 0.5) * S), [u] = toU(c[0], c[1]);
      if (bandOf(u) !== d || !inside(c[0], c[1])) continue;
      let P = [g2w(i * S + hw, j * S + hw), g2w((i + 1) * S - hw, j * S + hw), g2w((i + 1) * S - hw, (j + 1) * S - hw), g2w(i * S + hw, (j + 1) * S - hw)];
      // clip to the band (district borders become streets at an angle)
      const nx = ca, ny = sa;
      if (d > 0) { const b = (colU[d - 1] + colU[d]) / 2 + hw * 1.6, o = toW(b, 0); P = clipHalf(P, o[0], o[1], nx, ny); }
      if (d < nL - 1) { const b = (colU[d] + colU[d + 1]) / 2 - hw * 1.6, o = toW(b, 0); P = clipHalf(P, o[0], o[1], -nx, -ny); }
      if (P.length < 3 || area(P) < S * S * 0.2) continue;
      if (site && (P.filter((q) => inside(q[0], q[1])).length < P.length - 1 || !inside(...centroid(P)))) continue;   // never over water, a cliff or the parcel line
      const r = Math.hypot(...toU(c[0], c[1])) / outR(Math.atan2(toU(c[0], c[1])[1], toU(c[0], c[1])[0]));
      if (site) {   // each block turns a little toward its own contour line, so the plan bends with the land
        const c0 = centroid(P), la = site.contourAngle(c0[0], c0[1], S * 0.9); let da = la.a - ta;
        while (da > Math.PI / 2) da -= Math.PI; while (da < -Math.PI / 2) da += Math.PI;
        da = Math.max(-0.32, Math.min(0.32, da)) * (la.strength > 1e-5 ? 1 : 0);
        const cd = Math.cos(da), sd = Math.sin(da);
        P = P.map(([x, y]) => { const dx = (x - c0[0]) * 0.9, dy = (y - c0[1]) * 0.9; return [c0[0] + dx * cd - dy * sd, c0[1] + dx * sd + dy * cd]; });
        if (P.some((q) => !inside(q[0], q[1]))) continue;
      }
      const cc = centroid(P), edge = site ? [0, 1, 2, 3, 4, 5, 6, 7].some((k) => !inside(cc[0] + Math.cos(k * 0.785) * S * 1.1, cc[1] + Math.sin(k * 0.785) * S * 1.1)) : r > 0.8;
      cells.push({ d, i, j, P, c: cc, edge, g2w, use: null, slope: site ? site.slopeAt(cc[0], cc[1]) : 0 });
    }
  });

  // 3. landmarks: each node takes the cell nearest its position; hubs take two; L / U footprints
  const landmarks = [];
  const nodesByDeg = arch.nodes.slice().sort((a, b) => (deg.get(b.id) || 0) - (deg.get(a.id) || 0));
  for (const n of nodesByDeg) {
    const d = layers.indexOf(n.layer), w = toW(...pos.get(n.id));
    let free = cells.filter((c) => c.d === d && !c.use && !c.edge); if (!free.length) free = cells.filter((c) => c.d === d && !c.use); if (!free.length) free = cells.filter((c) => !c.use);
    const cost = (c) => Math.hypot(c.c[0] - w[0], c.c[1] - w[1]) + c.slope * 9000;   // landmarks take the flattest spots near their place
    const cell = free.sort((a, b) => cost(a) - cost(b))[0];
    if (!cell) continue;
    cell.use = 'lm';
    let foot = cell.P, k = deg.get(n.id) || 0;
    if (k >= 3) {   // a hub: join the neighbour cell across the minor street
      const nb = cells.find((c) => c.d === d && !c.use && !c.edge && c.j === cell.j && Math.abs(c.i - cell.i) === 1) || cells.find((c) => c.d === d && !c.use && !c.edge && c.i === cell.i && Math.abs(c.j - cell.j) === 1);
      if (nb) { nb.use = 'lm'; const all = [...cell.P, ...nb.P]; foot = hull(all); }
    }
    // a longhouse along the block: more links make it LONGER, never taller; the tests are the town's watchtower
    const ob = obb(shrink(foot, 0.92)), tower = n.id === sp.tower;
    const hall = n.id === nodesByDeg[0].id;   // the busiest component is the town's hall
    const Wd = tower ? Math.min(ob.wid, ob.len) * 0.5 : Math.min(ob.wid * (hall ? 0.8 : 0.66), S * (hall ? 0.56 : 0.42)), Ln = tower ? Wd : Math.min(ob.len * 0.96, Wd * (hall ? 2.1 : 1.35 + 0.32 * k));
    const hb = house(ob.c, ob.ax, Ln, Wd, tower);
    landmarks.push(Object.assign(hb, { id: n.id, n, c: ob.c, cell, d, deg: k, h: hb.ridge, warm: k >= 2 || tower, hall }));
  }
  const lm = new Map(landmarks.map((l) => [l.id, l])); for (const L of landmarks) L.b = { c: L.c };
  const maxDeg = Math.max(...landmarks.map((l) => l.deg));

  // 4. main streets = edges: A* on a lattice; footprints forbidden, used cells cheaper (they merge into avenues)
  const G = S / 2, N = Math.ceil((R * 2.3) / G), o0 = -N * G / 2;
  const cellAt = (x, y) => { const [u, v] = toU(x, y); return [Math.round((u - o0) / G), Math.round((v - o0) / G)]; };
  const latW = (i, j) => toW(o0 + i * G, o0 + j * G);
  const blocked = new Uint8Array(N * N), used = new Float32Array(N * N).fill(1);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const [x, y] = latW(i, j); if (!inside(x, y, 1.05) || landmarks.some((L) => inPoly(x, y, shrink(L.P, 1.12)))) blocked[j * N + i] = 1; }
  const streets = [];
  arch.edges.forEach((e, k) => {
    const A = lm.get(e.from), B = lm.get(e.to); if (!A || !B) return;
    const door = (L, T) => { let best = null; for (let q = 0; q < L.P.length; q++) { const a = L.P[q], b = L.P[(q + 1) % L.P.length], m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; const dd = Math.hypot(m[0] - T[0], m[1] - T[1]); if (!best || dd < best.dd) best = { m, dd }; } return best.m; };
    const da = door(A, B.c), db = door(B, A.c);
    const s0 = nearFree(cellAt(...da)), s1 = nearFree(cellAt(...db));
    let path = astar(s0, s1); if (!path) return;
    // a link goes the short way: if merging into avenues made it a detour, route it again without the discount
    const plen = (P2) => P2.reduce((t, q, i) => t + (i ? Math.hypot(q[0] - P2[i - 1][0], q[1] - P2[i - 1][1]) : 0), 0);
    if (plen(path) > 1.5 * Math.hypot(s1[0] - s0[0], s1[1] - s0[1]) + 3) { const keep = used.slice(); used.fill(1); path = astar(s0, s1) || path; used.set(keep); }
    for (const [i, j] of path) used[j * N + i] = 0.6;
    let pts = [da, ...path.map(([i, j]) => latW(i, j)), db];
    pts = simplify(pts); pts = chaikin(chaikin(pts));
    streets.push({ e, k, pts });
  });
  function nearFree([i, j]) { for (let r = 0; r < 6; r++) for (let dj = -r; dj <= r; dj++) for (let di = -r; di <= r; di++) { const a = i + di, b = j + dj; if (a >= 0 && b >= 0 && a < N && b < N && !blocked[b * N + a]) return [a, b]; } return [i, j]; }
  function astar(s, t) {
    const key = (i, j) => j * N + i, open = [[0, s[0], s[1]]], gS = new Map([[key(...s), 0]]), from = new Map();
    while (open.length) {
      let bi = 0; for (let q = 1; q < open.length; q++) if (open[q][0] < open[bi][0]) bi = q;
      const [, i, j] = open.splice(bi, 1)[0];
      if (i === t[0] && j === t[1]) { const out = [[i, j]]; let k2 = key(i, j); while (from.has(k2)) { k2 = from.get(k2); out.unshift([k2 % N, (k2 / N) | 0]); } return out; }
      for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
        const a = i + di, b = j + dj; if (a < 0 || b < 0 || a >= N || b >= N || (blocked[b * N + a] && !(a === t[0] && b === t[1]))) continue;
        const c = gS.get(key(i, j)) + (di && dj ? Math.SQRT2 * 1.3 : 1) * used[b * N + a];
        if (c < (gS.get(key(a, b)) ?? Infinity)) { gS.set(key(a, b), c); from.set(key(a, b), key(i, j)); open.push([c + Math.hypot(t[0] - a, t[1] - b) * 0.6, a, b]); }
      }
    }
    return null;
  }
  function simplify(pts) { const out = [pts[0]]; for (let i = 1; i < pts.length - 1; i++) { const a = out[out.length - 1], b = pts[i], c = pts[i + 1]; if (Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) > 1e-6) out.push(b); } out.push(pts[pts.length - 1]); return out; }

  // 5. the monument's square next to the busiest landmark; one stall square per district
  const hub = landmarks.find((l) => l.deg === maxDeg);
  const freeNear = (c, d) => cells.filter((x) => !x.use && !x.edge && (d === undefined || x.d === d)).sort((a, b) => Math.hypot(a.c[0] - c[0], a.c[1] - c[1]) - Math.hypot(b.c[0] - c[0], b.c[1] - c[1]))[0];
  const plazaCell = hub && freeNear(hub.c); if (plazaCell) plazaCell.use = 'plaza';
  const squares = [];
  layers.forEach((L, d) => {
    const all = sp.stack.flatMap((x) => x.items), signs = (sp.wards[L]?.stack || []).map((n) => (typeof n === 'string' ? all.find((it) => it.name === n) || { name: n, why: '' } : n)).filter(Boolean);
    const ns = landmarks.filter((l) => l.d === d); if (!signs.length || !ns.length) return;
    const cx = ns.reduce((a, l) => a + l.c[0], 0) / ns.length, cy = ns.reduce((a, l) => a + l.c[1], 0) / ns.length;
    const q = freeNear([cx, cy], d); if (!q) return; q.use = 'square'; squares.push({ b: { c: q.c, P: q.P }, signs, ward: d });
  });

  // 6. farmsteads: every component's longhouse gets a fenced yard with 2–3 outbuildings; huts gather near them
  const houses = [], fields = [], yards = [], paths = [];
  const hwM = S * 0.17;
  const clearOf = (H) => (!site || H.every((q) => inside(q[0], q[1])))
    && !landmarks.some((Lm) => H.some((q) => inPoly(q[0], q[1], Lm.P)) || Lm.P.some((q) => inPoly(q[0], q[1], H)))
    && !streets.some((st) => H.some((q) => distPath(q, st.pts) < hwM))
    && !houses.some((o) => H.some((q) => inPoly(q[0], q[1], o.P)) || o.P.some((q) => inPoly(q[0], q[1], H)));
  for (const Lm of landmarks) {
    if (Lm.tower) continue;
    const ax = Lm.ax, pr = [-ax[1], ax[0]], at = (u, v) => [Lm.c[0] + ax[0] * u + pr[0] * v, Lm.c[1] + ax[1] * u + pr[1] * v];
    // the yard lies on the side away from the nearest street; the house's door faces the street
    let side = 1, best = Infinity;
    for (const sg of [1, -1]) { const q = at(0, sg * Lm.Wd); const d = Math.min(...streets.map((st) => distPath(q, st.pts))); if (d < best) { best = d; side = sg; } }
    const yv = -side, ow = Lm.Wd * 0.55, yl = Lm.L / 2 + ow * 0.6, yd = Lm.Wd / 2 + ow * 2.2;
    const yard = [at(-yl, yv * Lm.Wd * 0.5), at(yl, yv * Lm.Wd * 0.5), at(yl, yv * yd), at(-yl, yv * yd)];
    if (!(!site || yard.every((q) => inside(q[0], q[1])))) continue;
    const outs = [[-yl + ow * 0.75, yv * (Lm.Wd / 2 + ow * 1.25), 1], [yl - ow * 0.75, yv * (Lm.Wd / 2 + ow * 1.25), 1], [0, yv * (yd - ow * 0.55), 0]];
    let n = 0;
    for (const [u, v, across] of outs) {
      if (n >= 2 + (Lm.deg >= 3 ? 1 : 0)) break;
      const a2 = across ? pr : ax, hb = house(at(u, v), a2, ow * 1.6, ow, false);
      if (!clearOf(hb.P)) continue; hb.d = Lm.d; hb.h = hb.ridge; hb.out = true; houses.push(hb); n++;
    }
    if (!legacy && sp.size === 'hamlet') {   // a hamlet's farmyard: one wattle fence round the house, its outbuildings and yard (open side = gate)
      const pts = [...Lm.P, ...yard, ...houses.filter((h) => h.out && h.d === Lm.d && Math.hypot(h.c[0] - Lm.c[0], h.c[1] - Lm.c[1]) < Lm.L + yd * 2).flatMap((h) => h.P)], ob = obb(hull(pts));
      const fence = rectAt(ob.c, ob.ax, ob.len + 3, ob.wid + 3);
      yards.push({ P: fence.every((q) => inside(q[0], q[1]) || own(q[0], q[1])) ? [fence[0], fence[1], fence[2], fence[3]] : yard, id: Lm.id, d: Lm.d, closed: true });
    } else yards.push({ P: yard, id: Lm.id, d: Lm.d });
    // a trodden path from the door to the street
    const door = at(0, side * Lm.Wd / 2); let tgt = null, bd = Infinity;
    for (const st of streets) for (const q of st.pts) { const d = Math.hypot(q[0] - door[0], q[1] - door[1]); if (d < bd) { bd = d; tgt = q; } }
    if (tgt && bd < S * 0.9) paths.push([door, [(door[0] + tgt[0]) / 2 + pr[0] * 1.2, (door[1] + tgt[1]) / 2 + pr[1] * 1.2], tgt]);
    Lm.door = door;
  }
  // district names (not NFS): a hamlet shows none, a village two at most; each gets a truly empty cell of its own, clear
  // of the buildings (their names stand over them) and of the other names
  const wardShow = new Set(), labelCell = new Map();
  if (!legacy) {
    const byLm = layers.map((_, d) => landmarks.filter((l) => l.d === d).length);
    layers.map((_, d) => d).sort((a, b) => byLm[b] - byLm[a]).slice(0, sp.size === 'hamlet' ? 0 : sp.size === 'village' ? 2 : 99).forEach((d) => wardShow.add(d));
    const picked = [];
    for (const d of [...wardShow].sort((a, b) => a - b)) {
      const own2 = cells.filter((x) => x.d === d), wc = own2.length ? centroid(own2.map((x) => x.c)) : C; let best = null;
      for (const x of own2) { if (x.use) continue;
        const dl = Math.min(...landmarks.map((l) => Math.hypot(l.c[0] - x.c[0], l.c[1] - x.c[1]) - l.L * 0.5)), dp = Math.min(Infinity, ...picked.map((q) => Math.hypot(q[0] - x.c[0], q[1] - x.c[1])));
        if (dl < S * 0.75 || dp < S * 2.4) continue;
        const sc = -Math.hypot(x.c[0] - wc[0], x.c[1] - wc[1]) - (x.edge ? S * 1.5 : 0) + Math.min(dl, S * 1.5) * 0.6; if (!best || sc > best.sc) best = { sc, x }; }
      if (best) { best.x.use = 'label'; labelCell.set(d, best.x); picked.push(best.x.c); }
    }
  }
  for (const c of cells) {
    if (c.use) continue;
    if (!legacy && sp.size === 'hamlet') { if (landAt(c.c[0], c.c[1]) && !yards.some((Y) => inPoly(c.c[0], c.c[1], Y.P))) fields.push({ P: c.P, dir: phi + ang[c.d] + (rnd() < 0.5 ? 0 : Math.PI / 2) }); continue; }   // a hamlet: farmyards and fields, no hut clusters
    const near = landmarks.some((Lm) => Math.hypot(Lm.c[0] - c.c[0], Lm.c[1] - c.c[1]) < S * (legacy ? 1.8 : 2.6));
    if (!near) { if (legacy ? c.edge && landAt(c.c[0], c.c[1]) : landAt(c.c[0], c.c[1])) fields.push({ P: c.P, dir: phi + ang[c.d] + (rnd() < 0.5 ? 0 : Math.PI / 2) }); continue; }   // huts only gather near the farmsteads
    const lots = []; split(c.P, rnd, (S * 0.36) ** 2, lots);
    for (const L of lots) {
      if (rnd() < 0.2) continue;
      const H = shrink(L, 0.76);
      if (yards.some((Y) => H.some((q) => inPoly(q[0], q[1], Y.P)))) continue;
      if (!clearOf(H)) continue;
      const ob = obb(H); if (ob.len < 2.2 || ob.wid < 1.6) continue;
      const Wd = Math.min(ob.wid * 0.78, 6), hb = house(ob.c, ob.ax, Math.min(ob.len * 0.85, Wd * 2.2), Wd, false);   // a low hut
      hb.d = c.d; hb.h = hb.ridge; houses.push(hb);
    }
  }
  // the empty middle (not NFS, not hamlets): a market square on the free block nearest the centre, huts on the others
  const markets = [];
  if (!legacy && sp.size !== 'hamlet') {
    const hasHouse = (c) => houses.some((h) => inPoly(h.c[0], h.c[1], c.P)) || yards.some((Y) => inPoly(c.c[0], c.c[1], Y.P));
    const empty = cells.filter((c) => !c.use && !c.edge && !hasHouse(c)).sort((a, b) => Math.hypot(a.c[0] - C[0], a.c[1] - C[1]) - Math.hypot(b.c[0] - C[0], b.c[1] - C[1]));
    empty.forEach((c, i) => {
      for (let k = fields.length - 1; k >= 0; k--) if (fields[k].P === c.P) fields.splice(k, 1);
      if (i === 0 && Math.hypot(c.c[0] - C[0], c.c[1] - C[1]) < R * 0.7) {   // stalls round a square
        c.use = 'market'; const Q = shrink(c.P, 0.78); markets.push({ P: Q, c: c.c, d: c.d });
        for (let e = 0; e < Q.length; e++) { const a = Q[e], b = Q[(e + 1) % Q.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]); if (L < 5) continue; const ax = [(b[0] - a[0]) / L, (b[1] - a[1]) / L];
          for (const t of [0.3, 0.7]) { const hb = house([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], ax, 3.4, 2.2, false); if (!clearOf(hb.P)) continue; Object.assign(hb, { d: c.d, h: hb.ridge, stall: true }); houses.push(hb); } }
        return;
      }
      const lots = []; split(c.P, rnd2, (S * 0.36) ** 2, lots);
      for (const L of lots) { if (rnd2() < 0.3) continue; const H = shrink(L, 0.76); if (!clearOf(H)) continue; const ob = obb(H); if (ob.len < 2.2 || ob.wid < 1.6) continue;
        const Wd = Math.min(ob.wid * 0.78, 6), hb = house(ob.c, ob.ax, Math.min(ob.len * 0.85, Wd * 2.2), Wd, false); hb.d = c.d; hb.h = hb.ridge; houses.push(hb); }
    });
  }
  // low stone walls on the borders between districts (the architecture's layer borders)
  const walls = [];
  for (let d = 0; d < (SZ.walls ? nL - 1 : 0); d++) {
    const ub = (colU[d] + colU[d + 1]) / 2, w = []; let run = [];
    for (let v = -R * 1.4; v <= R * 1.4; v += 2) {   // a low dry-stone wall: it wanders a little and has gaps
      const q = toW(ub + Math.sin(v / 9 + d * 2) * 2.2 + Math.sin(v / 3.7) * 0.6, v), gap = rnd() < 0.09;
      if (!gap && inside(q[0], q[1]) && !streets.some((st) => distPath(q, st.pts) < hwM * 1.3)) run.push(q); else { if (run.length > 3) walls.push(run); run = []; } }
    if (run.length > 3) walls.push(run);
  }
  // the terrace edge (ray-marched from the centre in the zone) carries the palisade; three gates where the land opens
  const outline = []; for (let i = 0; i < 96; i++) { const a = (i / 96) * Math.PI * 2;
    let r = 0; if (site) { for (let q = 2; q < R * 1.6; q += 2) { if (inside(C[0] + Math.cos(a) * q, C[1] + Math.sin(a) * q)) r = q; else if (q > r + 8) break; } r += 3; }
    else r = outR(a) * 1.04;
    outline.push([C[0] + Math.cos(a) * r, C[1] + Math.sin(a) * r]); }
  for (let it = 0; it < 2; it++) for (let i = 0; i < outline.length; i++) { const a = outline[(i + 95) % 96], b = outline[(i + 1) % 96], o = outline[i]; outline[i] = [(a[0] + 2 * o[0] + b[0]) / 4, (a[1] + 2 * o[1] + b[1]) / 4]; }
  if (opt.inParcel) for (let i = 0; i < outline.length; i++) {   // the palisade never steps over the parcel line
    let [x, y] = outline[i]; const dx = C[0] - x, dy = C[1] - y, L0 = Math.hypot(dx, dy) || 1;
    for (let t = 0; t < L0 * 0.5 && !own(x, y); t += 1) { x += dx / L0; y += dy / L0; } outline[i] = [x, y]; }
  // the story road: enters through a gate by the player's copy, passes the build district, the hall and the stores,
  // and leaves towards the sea; it winds a little and is cobbled
  const nearIdx = (q) => { let bi = 0, bd = Infinity; outline.forEach((o, i) => { const d = Math.hypot(o[0] - q[0], o[1] - q[1]); if (d < bd) { bd = d; bi = i; } }); return bi; };
  const seq = (sp.story || []).map((id) => landmarks.find((l) => l.id === id)).filter(Boolean);
  let road = [], gates = SZ.gates > 1 ? [0, 32, 64] : [];
  if (seq.length > 1) {
    const gIn = nearIdx(seq[0].c), last = seq[seq.length - 1];
    let gOut = 0, bd = Infinity; outline.forEach((o, i) => { if (Math.abs(((i - gIn + 144) % 96) - 48) > 40) return; const d = Math.hypot(o[0] - last.c[0], o[1] - last.c[1]) - (landAt(o[0] + (o[0] - C[0]) * 0.3, o[1] + (o[1] - C[1]) * 0.3) ? 0 : 40); if (d < bd) { bd = d; gOut = i; } });
    gates = SZ.gates > 1 ? [gIn, gOut] : [gIn];
    let stops = [outline[gIn], ...seq.map((l) => l.door || l.c), ...(SZ.gates > 1 ? [outline[gOut]] : [])];
    for (let pass = 0; pass < 3; pass++) stops = stops.filter((q, i) => { if (i === 0 || i === stops.length - 1) return true;   // no doubling back: drop stops where the road would turn around
      const a = stops[i - 1], b = stops[i + 1], v1 = [q[0] - a[0], q[1] - a[1]], v2 = [b[0] - q[0], b[1] - q[1]];
      return (v1[0] * v2[0] + v1[1] * v2[1]) / ((Math.hypot(...v1) * Math.hypot(...v2)) || 1) > -0.35; });
    for (let i = 0; i < stops.length; i++) {
      road.push(stops[i]);
      if (i < stops.length - 1) { const a = stops[i], b2 = stops[i + 1], m = [(a[0] + b2[0]) / 2, (a[1] + b2[1]) / 2], L2 = Math.hypot(b2[0] - a[0], b2[1] - a[1]) || 1;
        const k = (i % 2 ? 1 : -1) * L2 * 0.05; road.push([m[0] - (b2[1] - a[1]) / L2 * k, m[1] + (b2[0] - a[0]) / L2 * k]); }
    }
    road = chaikin(chaikin(chaikin(road)));
  }
  const gateIn = seq.length ? outline[gates[0]] : null;
  // the heart: the square in front of the hall, a fire in the middle, a runestone with the plain numbers
  const hall = landmarks.find((l) => l.hall);
  const fire = plazaCell ? plazaCell.c : hall ? hall.door || hall.c : C;
  const stone = plazaCell ? [plazaCell.c[0] + (plazaCell.P[1][0] - plazaCell.c[0]) * 0.5, plazaCell.c[1] + (plazaCell.P[1][1] - plazaCell.c[1]) * 0.5] : fire;
  const spokes = landmarks.filter((l) => l !== hall).sort((a, b) => Math.hypot(a.c[0] - fire[0], a.c[1] - fire[1]) - Math.hypot(b.c[0] - fire[0], b.c[1] - fire[1])).slice(0, 3).map((l) => [fire, l.door || l.c]);
  const wards = layers.map((L, d) => ({ layer: L, d, q: sp.wards[L] || {}, c: (() => { const cs = cells.filter((x) => x.d === d && !x.edge); return cs.length ? centroid(cs.map((x) => x.c)) : C; })() }));
  if (!legacy) {   // district names on their reserved empty cells; `box` = that cell's free ground (world units), so the renderer
    // can hide a name whose text would still run onto a building's name
    wards.forEach((w) => { const c = labelCell.get(w.d);
      if (c) { w.c = c.c; const xs = c.P.map((q) => q[0]), ys = c.P.map((q) => q[1]); w.box = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; }
      if (!wardShow.has(w.d)) { w.hidden = true; w.q = { ...w.q, name: '\u200b' }; } });
  }
  // district faces: smithies in the build district, storehouses on stilts in the server district, a workshop in infrastructure
  const faces = Object.fromEntries(layers.map((L) => [L, sp.wards[L]?.face || 'long']));
  for (const b of [...landmarks, ...houses]) {
    if (b.stall) { b.kind = 'market'; b.lift = 0; FACE_SHAPE.market(b); continue; }
    const kind = (b.id && b.n.face && (FACE_ALIAS[b.n.face] || b.n.face)) || faces[layers[b.d]] || 'long'; b.kind = b.tower ? 'tower' : kind; b.lift = 0;
    if (kind === 'stilts') b.lift = Math.min(3.2, b.Wd * 0.45);
    if (kind === 'workshop' && !b.tower) { b.ridge = b.Wd * 0.62; b.eave = b.Wd * 0.4; b.h = b.ridge; }
    if (kind === 'smithy') b.chimney = true;
    if (b.tower || !FACE_SHAPE[kind]) continue;
    FACE_SHAPE[kind](b, !!b.id);   // the other faces: hall, market, mill, boathouse (the shape is in the plan)
  }
  // the shore by the sea gate: a jetty out over the water, boats at its end, fish-drying racks inside the gate
  let shore = null;
  const exitIdx = gates.length > 1 ? gates[1] : null, last = seq[seq.length - 1];
  if (seq.length > 1 && exitIdx !== null) {
    const O = outline[exitIdx], dl = Math.hypot(O[0] - C[0], O[1] - C[1]) || 1, dir = [(O[0] - C[0]) / dl, (O[1] - C[1]) / dl], pr = [-dir[1], dir[0]];
    const at = (u, v) => [O[0] + dir[0] * u + pr[0] * v, O[1] + dir[1] * u + pr[1] * v];
    const wet = [12, 18, 24, 30].filter((u) => !landAt(...at(u, 0))).length >= 2;   // a jetty only over real water
    let u0 = 0; if (!legacy) for (let u = 4; u <= 40; u += 2) if (!landAt(...at(u, 0)) && !landAt(...at(u + 6, 0))) { u0 = u; break; }
    const jl = legacy ? 30 : u0 + 14;
    if (legacy ? wet : u0) shore = { O, dir, pr, a: at(-1, 0), b: at(jl, 0), w: 2.4,
      boats: [[jl, 5.5], [jl - 6, -5], [jl + 3, -4.5]].map(([u, v], i) => ({ c: at(u, v), ax: i === 1 ? pr : dir, L: 7, W: 2.2 })),
      racks: [-10, -14, -18].map((u, i) => [at(u, -7 + i), at(u, 7 - i)]),
      sign: at(-3, 4), text: sp.exit || (table.story || sp.fromStack ? '' : gateWords(last.n.label, 'Вихід')) };
  }
  // spruces in groups and boulders outside the palisade, on land
  const trees = [], rocks = [], foot = outline.map(([x, y]) => [C[0] + (x - C[0]) * 1.17, C[1] + (y - C[1]) * 1.17]);
  const distPoly = (q, P) => { let d = Infinity; for (let i = 0; i < P.length; i++) d = Math.min(d, distSeg(q, P[i], P[(i + 1) % P.length])); return d; };
  const island = legacy ? null : islandDecor({ group: p.group, C, outline, foot, inside, landAt, own, slopeAt: site ? site.slopeAt : () => 0, rnd: rnd2, shore, gateIn: seq.length ? outline[gates[0]] : null, trees, rocks, distPoly, R });
  for (let a = 0; legacy && a < Math.PI * 2; a += 0.045) {
    const i0 = Math.round((a / (Math.PI * 2)) * outline.length) % outline.length, o = outline[i0], ro = Math.hypot(o[0] - C[0], o[1] - C[1]);
    if (Math.sin(a * 5 + 1.3) + Math.sin(a * 11) * 0.5 < -0.2) continue;   // groves, not a ring
    for (let k = 0; k < 4; k++) { const r = ro * (1.2 + rnd() * 0.7), q = [C[0] + Math.cos(a) * r, C[1] + Math.sin(a) * r], h = 3.6 + rnd() * 2.2, rad = h * 0.27;
      // only on flat open ground: clear of the plinth's foot (outline × 1.17) by its own radius + 3, of the jetty, of other trees
      if (!landAt(q[0], q[1]) || inside(q[0], q[1]) || inPoly(q[0], q[1], foot) || distPoly(q, foot) < rad + 3 || (!legacy && !own(q[0], q[1]))) continue;
      if (site && site.slopeAt(q[0], q[1]) > 0.03) continue;
      if (shore && (distSeg(q, shore.a, shore.b) < rad + 6 || shore.boats.some((b) => Math.hypot(q[0] - b.c[0], q[1] - b.c[1]) < rad + 6))) continue;
      if (trees.some((o) => Math.hypot(o.c[0] - q[0], o.c[1] - q[1]) < (o.rad + rad) * 0.9)) continue;
      trees.push({ c: q, h, rad }); }
    if (rnd() < 0.15) { const r = ro * (1.12 + rnd() * 0.2), q = [C[0] + Math.cos(a) * r, C[1] + Math.sin(a) * r]; if (landAt(q[0], q[1]) && own(q[0], q[1]) && !inPoly(q[0], q[1], foot) && distPoly(q, foot) > 3 && !trees.some((o) => Math.hypot(o.c[0] - q[0], o.c[1] - q[1]) < o.rad + 2.5)) rocks.push({ c: q, r: 0.8 + rnd() * 1.4 }); }
  }
  // the project's own sign (towns/<id>.js `signature`): pylons, a bridge over a ditch, standing stones, mill sails, a post
  const signature = !legacy && table.signature ? makeSignature(table.signature, { landmarks, houses, road, outline, gates, C, inside, landAt, own, cells, S, rnd: rnd2, shore }) : null;
  // the label budget: three numbers on the stone (≈ 45 characters), gate words ≤ 40 (the full text stays in *Full)
  const hs = legacy ? sp.stone : stoneWords(sp.stone);
  const gIn = sp.fromStack && !sp.entry ? '' : gateWords(sp.entry || seq[0]?.n.label, sp.gateWord, !sp.entry && sp.size === 'town' && table.story);
  const gOutT = exitIdx !== null && seq.length > 1 && !shore && !(sp.fromStack && !sp.exit) ? gateWords(sp.exit || last.n.label, 'Вихід') : '';
  if (shore && !legacy) { shore.textFull = shore.text; shore.text = shortWords(shore.text, 40); }
  const T = { id: p.id, p, C, shore, trees, rocks, gates, road, gateIn, stoneText: hs, stoneH: 7, gateText: legacy ? gIn : shortWords(gIn, 40), yards, paths, walls, fire, stone, spokes, zoneCells: site ? site.cells : null, cells, landmarks, lm, streets, houses, fields, squares, plaza: plazaCell, outline, wards, S, hwM, hits: [], maxDeg,
    // added for every size (older readers ignore them): the settlement's size and radius, its zoom bands, the graph and
    // stack it was built from (the hover card), the exit gate and its words, a fence instead of a palisade (hamlets)
    size: sp.size, R, Z: zBands(SZ.z), edges: arch.edges, stack: sp.stack, title: p.title, fence: !SZ.palisade,
    gateOut: exitIdx !== null && seq.length > 1 ? outline[exitIdx] : null,
    gateOutText: legacy ? gOutT : shortWords(gOutT, 40),
    // round 13: full words for the hover, the island's scenery, the project's sign
    stoneFull: sp.stone, gateTextFull: gIn, gateOutTextFull: gOutT, island, signature, spine: site?.spine || null, legacy, lang: 'uk',
    // round 14: a hamlet stands on the bare land (no plinth, no ring: its farmyards have their own fences); a market square
    markets, noPlinth: !legacy && sp.size === 'hamlet', noRing: !legacy && sp.size === 'hamlet' };
  if (T.noRing) T.gates = [];
  quietLabels(T);
  return T;
}
// A building whose name only repeats a number the stone already shows («16 навичок-плагінів») keeps its name in the card
// but stands unnamed on the map: `mapLabel` is the map's word ('' = none); the renderer falls back to n.label without it.
function quietLabels(T) {
  const nums = (T.stoneFull || T.stoneText || '').match(/[≈~]?\d[\d\s,.]*/g)?.map((x) => x.replace(/[≈~\s]/g, '')) || [];
  for (const L of T.landmarks) { const m = /^[≈~]?(\d[\d\s,.]*)/.exec(L.n.label || ''); L.mapLabel = m && nums.includes(m[1].replace(/\s/g, '')) ? '' : L.n.label; }
}
// The same town in another language: every word is swapped from data/towns.<lang>.json (by node id, edge ends and
// district position) and the hand tables' { uk, en } words; nothing else changes. Returns the town (changed in place).
export function townInLang(T, table, lang) {
  const B = table.byLang?.[lang], d = B?.data; if (!d || lang === T.lang) return T;
  const legacy = !!table.legacy, word = lang === 'uk' ? { in: 'Вхід', out: 'Вихід' } : { in: inLang(table.gateText, lang) || 'Entry', out: 'Exit' };
  const nodes = new Map((d.nodes || []).map((n) => [n.id, n])), layersL = (d.layers || []).map((L) => (typeof L === 'string' ? L : L.id || L.layer));
  for (const L of T.landmarks) { const n = nodes.get(L.id); if (n) L.n = { ...L.n, label: n.label, tech: n.tech, role: n.role, layer: n.layer }; }
  const eKey = (e) => e.from + '>' + e.to, edges = new Map((d.edges || []).map((e) => [eKey(e), e]));
  T.edges = T.edges.map((e) => ({ ...e, label: edges.get(eKey(e))?.label ?? e.label }));
  const eNew = new Map(T.edges.map((e) => [eKey(e), e])); for (const st of T.streets) st.e = eNew.get(eKey(st.e)) || st.e;
  // the stack with its «why» from the data's squares (by district position), and each square's stalls
  const sq = Array.isArray(d.squares) ? d.squares : [];
  T.stack = [...new Set(sq.map((x) => x.layer))].map((L) => ({ layer: L, items: sq.filter((x) => x.layer === L).map(({ name, why }) => ({ name, why: why || '' })) }));
  for (const Q of T.squares) { const L = layersL[Q.ward], items = sq.filter((x) => x.layer === L); if (items.length) Q.signs = items.map(({ name, why }) => ({ name, why: why || '' })); }
  // districts: the table's name in this language, else the data's layer word
  T.wards.forEach((w) => { const t = Array.isArray(table.wards) ? table.wards[w.d] : null, name = inLang(t?.name, lang) || cap1(layersL[w.d] || w.layer);
    w.layer = layersL[w.d] || w.layer; w.q = { ...w.q, name: w.hidden ? '\u200b' : name }; });
  // the stone, the gates, the jetty's sign, the title
  const title = B.title || T.title, stoneFull = d.stone ?? (d.stone === null ? title : T.stoneFull);
  T.stoneFull = stoneFull; T.stoneText = legacy ? stoneFull : stoneWords(stoneFull);
  const first = T.landmarks.find((l) => l.id === d.story?.[0]), lastN = T.landmarks.find((l) => l.id === d.story?.[d.story.length - 1]);
  if (T.gateText) { const g = gateWords(d.entry || first?.n.label, word.in, false); T.gateTextFull = g; T.gateText = legacy ? g : shortWords(g, 40); }
  if (T.gateOutText) { const g = gateWords(d.exit || lastN?.n.label, word.out); T.gateOutTextFull = g; T.gateOutText = legacy ? g : shortWords(g, 40); }
  if (T.shore?.text) { const t = inLang(table.seaSign, lang) || d.exit || T.shore.text; T.shore.textFull = t; T.shore.text = legacy ? t : shortWords(t, 40); }
  if (T.signature && table.signature?.hover) T.signature.hover = inLang(table.signature.hover, lang) || T.signature.hover;
  T.title = title; T.lang = lang;
  quietLabels(T);
  return T;
}
// words on the stone: at most three numbers and about 45 characters
function stoneWords(t) { if (!t) return t; const it = t.split(' · '), out = []; for (const x of it) { if (out.length >= 3 || (out.length && (out.join(' · ') + ' · ' + x).length > 45)) break; out.push(x); } return out.length === 1 ? shortWords(out[0].split(/: | — /)[0], 45) : out.join(' · '); }
// a gate's words cut at a word end (≤ n characters), without a dangling preposition, with «…» when cut
function shortWords(t, n) {
  if (!t || t.length <= n) return t; const w = t.split(/\s+/), out = [];
  for (const x of w) { if ((out.join(' ') + ' ' + x).trim().length > n - 1) break; out.push(x); }
  while (out.length > 2 && STOP.has(out[out.length - 1].toLowerCase().replace(/[,.;:]$/, ''))) out.pop();
  return out.join(' ').replace(/[,;:]$/, '') + '…';
}
// The project's own sign, placed by the generator (plan data; 2D draws it, 3D parts are listed in NOTES «Для рендера»)
function makeSignature(sig, o) {
  const { landmarks, houses, road, outline, gates, C, inside, landAt, own, cells, S, rnd } = o;
  const drop = (test) => { for (let i = houses.length - 1; i >= 0; i--) if (!houses[i].sig && test(houses[i])) houses.splice(i, 1); };
  const onLm = (q, m) => landmarks.some((l) => inPoly(q[0], q[1], shrink(l.P, 1 + m / Math.max(2, l.Wd))));
  const alongRoad = (step) => { const pts = []; if (road.length < 2) return pts; let acc = 0, next = step * 0.5;
    for (let i = 1; i < road.length; i++) { const a = road[i - 1], b = road[i], L = Math.hypot(b[0] - a[0], b[1] - a[1]); while (acc + L >= next) { const t = (next - acc) / L; pts.push({ q: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], t: [(b[0] - a[0]) / L, (b[1] - a[1]) / L] }); next += step; } acc += L; }
    return pts; };
  if (sig.kind === 'pylons') {   // a power line on lattice pylons beside the road, leaving the town through the exit gate
    const side = sig.side || 1, pts = [];
    for (const { q, t } of alongRoad(sig.step || 15)) { const c = [q[0] - t[1] * 6 * side, q[1] + t[0] * 6 * side]; if (!inside(c[0], c[1]) || onLm(c, 1.5)) continue; pts.push(c); }
    if (road.length > 1) for (const [end, prev, k] of [[road[road.length - 1], road[road.length - 4] || road[0], 1], [road[0], road[3] || road[road.length - 1], -1]]) {   // out into the fields
      const d = [end[0] - prev[0], end[1] - prev[1]], L = Math.hypot(...d) || 1, u = [d[0] / L, d[1] / L], nrm = [-u[1] * 6 * side, u[0] * 6 * side];
      for (let i = 1; i <= (k > 0 ? 3 : 2); i++) { const c = [end[0] + u[0] * 15 * i + nrm[0], end[1] + u[1] * 15 * i + nrm[1]]; if (!landAt(c[0], c[1]) || !own(c[0], c[1])) break; k > 0 ? pts.push(c) : pts.unshift(c); } }
    drop((h) => pts.some((c) => Math.hypot(h.c[0] - c[0], h.c[1] - c[1]) < h.L * 0.6 + 2));
    const h = sig.h || 14, gl = pts[pts.length - 1];
    return { kind: 'pylons', pts, h, label: '', glow: gl, glowH: h, hover: inLang(sig.hover, 'uk') || '' };
  }
  if (sig.kind === 'bridge') {   // a ditch across the town and a timber bridge where the road crosses it, by the named building
    const L0 = landmarks.find((l) => l.id === sig.at) || landmarks[0], anchor = L0?.door || L0?.c || C;
    let best = null; road.forEach((q, i) => { if (i < 2 || i > road.length - 3) return; const d = Math.hypot(q[0] - anchor[0], q[1] - anchor[1]); if (!best || d < best.d) best = { d, i }; });
    if (!best) return null;
    for (const off of [0, 3, -3, 6, -6, 9, -9, 12, -12, 15, -15]) {
      const i = Math.max(1, Math.min(road.length - 2, best.i + off)), q = road[i], tq = [road[i + 1][0] - road[i - 1][0], road[i + 1][1] - road[i - 1][1]], tl = Math.hypot(...tq) || 1, t = [tq[0] / tl, tq[1] / tl], n = [-t[1], t[0]];
      const ditch = []; for (const sg of [-1, 1]) { const half = []; for (let r = 0; r < 120; r += 2) { const w = Math.sin(r * 0.21 + sg) * 1.2, p2 = [q[0] + n[0] * r * sg + t[0] * w, q[1] + n[1] * r * sg + t[1] * w]; if (!inside(p2[0], p2[1])) break; half.push(p2); } sg < 0 ? ditch.unshift(...half.reverse()) : ditch.push(...half.slice(1)); }
      if (ditch.length < 6 || ditch.some((p2) => onLm(p2, 2.4))) continue;
      drop((h) => ditch.some((p2) => Math.hypot(h.c[0] - p2[0], h.c[1] - p2[1]) < h.L * 0.6 + 4));
      const deck = [[q[0] - t[0] * 9, q[1] - t[1] * 9], [q[0] + t[0] * 9, q[1] + t[1] * 9]];
      return { kind: 'bridge', ditch, w: 4, deck, dw: 3, at: L0?.id, label: '', glow: [deck[1][0] + n[0] * 3.8, deck[1][1] + n[1] * 3.8], glowH: 3.2, hover: inLang(sig.hover, 'uk') || '' };
    }
    return null;
  }
  if (sig.kind === 'stones') {   // a circle of standing stones on the clearest open cell near the named building
    const L0 = landmarks.find((l) => l.id === sig.near), r = sig.r || 6;
    const ok = (c) => inside(c[0], c[1]) && [0, 1, 2, 3, 4, 5, 6, 7].every((k) => inside(c[0] + Math.cos(k * 0.785) * (r + 1.5), c[1] + Math.sin(k * 0.785) * (r + 1.5))) && !landmarks.some((l) => Math.hypot(l.c[0] - c[0], l.c[1] - c[1]) < r + l.L * 0.55 + 1.5) && distPath(c, road) > r + 2.5;
    const cand = cells.filter((c) => !c.use && ok(c.c)).sort((a, b) => (L0 ? Math.hypot(a.c[0] - L0.c[0], a.c[1] - L0.c[1]) - Math.hypot(b.c[0] - L0.c[0], b.c[1] - L0.c[1]) : 0));
    const c0 = cand[0]?.c; if (!c0) return null;
    const n = sig.n || 9, stones = []; for (let k = 0; k < n; k++) { const a = (k / n) * Math.PI * 2 + rnd() * 0.15; stones.push({ c: [c0[0] + Math.cos(a) * r, c0[1] + Math.sin(a) * r], h: 3.6 + rnd() * 2.2, w: 1.5 + rnd() * 0.7, a }); }
    drop((h) => Math.hypot(h.c[0] - c0[0], h.c[1] - c0[1]) < r + h.L * 0.5 + 2.5);
    return { kind: 'stones', c: c0, r, stones, label: '', glow: c0, glowH: 0.6, hover: inLang(sig.hover, 'uk') || '' };
  }
  if (sig.kind === 'sails') {   // a windmill's four sails on the gable of the mill
    const L0 = landmarks.find((l) => l.id === sig.on) || landmarks.find((l) => l.kind === 'mill') || landmarks.find((l) => l.hall); if (!L0) return null;
    L0.sails = true;
    return { kind: 'sails', on: L0.id, c: [L0.c[0] + L0.ax[0] * L0.L * 0.52, L0.c[1] + L0.ax[1] * L0.L * 0.52], ax: L0.ax, hub: L0.eave + (L0.ridge - L0.eave) * 0.6, r: Math.max(7, L0.Wd * 2.6), label: '',
      glow: L0.door || L0.c, glowH: 1.4, hover: inLang(sig.hover, 'uk') || '' };
  }
  if (sig.kind === 'post') {   // a post station just inside the entrance: a stable, a hitching rail, a signpost with a lantern
    const g = outline[gates[0] ?? 0], d = [C[0] - g[0], C[1] - g[1]], L = Math.hypot(...d) || 1, u = [d[0] / L, d[1] / L], n = [-u[1], u[0]];
    for (const sd of [1, -1]) for (const fw of [13, 17, 21, 25]) {
      const c = [g[0] + u[0] * fw + n[0] * 9 * sd, g[1] + u[1] * fw + n[1] * 9 * sd], hb = house(c, u, 12, 5.6, false);
      if (!hb.P.every((q) => inside(q[0], q[1])) || hb.P.some((q) => onLm(q, 1)) || distPath(c, road) < 5) continue;
      drop((h) => Math.hypot(h.c[0] - c[0], h.c[1] - c[1]) < h.L * 0.5 + 9);
      const nl = landmarks.slice().sort((p1, p2) => Math.hypot(p1.c[0] - c[0], p1.c[1] - c[1]) - Math.hypot(p2.c[0] - c[0], p2.c[1] - c[1]))[0];
      Object.assign(hb, { sig: true, h: hb.ridge, d: nl ? nl.d : 0, kind: 'long', lift: 0 }); houses.push(hb);
      const rail = [[c[0] - n[0] * 5 * sd - u[0] * 5, c[1] - n[1] * 5 * sd - u[1] * 5], [c[0] - n[0] * 5 * sd + u[0] * 5, c[1] - n[1] * 5 * sd + u[1] * 5]];
      const sign = [g[0] + u[0] * 7 - n[0] * 4 * sd, g[1] + u[1] * 7 - n[1] * 4 * sd];
      return { kind: 'post', c, ax: u, rail, sign, label: '', glow: sign, glowH: 7, hover: inLang(sig.hover, 'uk') || '' };
    }
    return null;
  }
  return null;
}
// The island's character round a town (not NFS): Kness lowland = ploughed fields with hedges and a few hedgerow trees;
// Systems = rocks and broken scarps where the ground falls away, sparse spruce; Games = dense forest with a clearing
// where the road comes in. Trees and rocks go into the plan's existing lists (3D draws them today); fields, hedges and
// scarps are new lists (2D draws them; the 3D ground needs them, see NOTES «Для рендера»).
function islandDecor(o) {
  const { group, C, outline, foot, inside, landAt, own, slopeAt, rnd, shore, gateIn, trees, rocks, distPoly } = o;
  const TAU = Math.PI * 2, N = outline.length, roAt = (a) => { const q = outline[((Math.round((a / TAU) * N) % N) + N) % N]; return Math.hypot(q[0] - C[0], q[1] - C[1]); };
  const polar = (a, r) => [C[0] + Math.cos(a) * r, C[1] + Math.sin(a) * r];
  const nearShore = (q, m) => shore && (distSeg(q, shore.a, shore.b) < m || shore.boats.some((b) => Math.hypot(q[0] - b.c[0], q[1] - b.c[1]) < m));
  // our own parcel all round a point (a tree or a stone never reaches over the line to a neighbour's scenery)
  const ownR = (q, r) => own(q[0], q[1]) && [0, 1, 2, 3, 4, 5].every((k) => own(q[0] + Math.cos(k * 1.047) * (r + 1), q[1] + Math.sin(k * 1.047) * (r + 1)));
  const open = (q, m = 3) => landAt(q[0], q[1]) && ownR(q, Math.min(m, 3)) && !inside(q[0], q[1]) && !inPoly(q[0], q[1], foot) && distPoly(q, foot) > m && !nearShore(q, m + 4);
  const gA = gateIn ? Math.atan2(gateIn[1] - C[1], gateIn[0] - C[0]) : null, angD = (a, b) => Math.abs(((a - b + 3 * Math.PI) % TAU) - Math.PI);
  const grove = (x, y) => Math.sin(x * 0.045 + Math.sin(y * 0.031) * 1.7) + Math.cos(y * 0.052 - x * 0.017) * 0.8;
  const farmland = [], hedges = [], cliffs = [];
  // Kness: fields in two rings of sectors that follow the palisade, the road's sector left open
  // a quad is farmable when its corners, edge middles and centre are open ground on our own parcel (never a neighbour's)
  const quadOpen = (P, m) => [...P, ...P.map((q, i) => { const b = P[(i + 1) % P.length]; return [(q[0] + b[0]) / 2, (q[1] + b[1]) / 2]; }), centroid(P)].every((q) => open(q, m));
  const wetNear = (P) => P.some((q) => [0, 1, 2, 3, 4, 5].some((k) => !landAt(q[0] + Math.cos(k * 1.05) * 9, q[1] + Math.sin(k * 1.05) * 9)));
  // Kness: a farmed ring round every settlement, rows of strips that follow the palisade (the road's sector left open):
  // on gentle ground ploughed strips along the contour, on steeper ground terraced strips, by water hay meadows
  if (group === 'work') {
    // where the parcel is tight, the strips are smaller (crofts): two passes, the second only if the first farmed little
    for (const [sz, rowsK, mOpen] of [[1, [[9, 29], [32, 52], [55, 73]], 2], [0.55, [[5, 16], [18, 29], [31, 42], [44, 55]], 1]]) {
    if (sz < 1 && farmland.length >= 6) break;
    for (let a0 = rnd() * 0.3; a0 < TAU - 0.1;) {
      const ro0 = roAt(a0), da = (22 + rnd() * 8) * sz / (ro0 + 20), a1 = a0 + da; a0 = a1 + 2.5 / (ro0 + 20);
      if (gA !== null && angD(a1 - da / 2, gA) < 18 / (ro0 + 20)) continue;
      let rows = 0;
      for (const [k0, k1] of rowsK) {
        if (rows >= 2 || rnd() < 0.12) continue;
        const b0 = a1 - da, P = [polar(b0, roAt(b0) + k0), polar(a1, roAt(a1) + k0), polar(a1, roAt(a1) + k1), polar(b0, roAt(b0) + k1)];
        if (!quadOpen(P, mOpen) || farmland.some((F) => P.some((q) => inPoly(q[0], q[1], F.P)) || F.P.some((q) => inPoly(q[0], q[1], P)))) continue;
        const c = centroid(P), sl = Math.max(...[...P, c].map((q) => slopeAt(q[0], q[1])));
        if (sl > 0.075) continue;
        const ct = contourAngle(c[0], c[1], 10), along = ct.strength > 1e-6 ? ct.a : (b0 + a1) / 2;
        const kind = wetNear(P) ? 'meadow' : sl < 0.03 ? 'plough' : 'terrace';
        const F = { P: shrink(P, 0.92), dir: kind === 'plough' && rnd() < 0.3 ? along + Math.PI / 2 : along, kind };
        if (kind === 'meadow') { F.stacks = []; for (let k = 0; k < 3; k++) { const q = [c[0] + (rnd() - 0.5) * 12, c[1] + (rnd() - 0.5) * 10]; if (inPoly(q[0], q[1], F.P)) F.stacks.push(q); } }
        farmland.push(F); rows++;
        if (kind !== 'terrace' && rnd() < 0.65) { const h = []; for (let t = 0; t <= 1.001; t += 0.125) { const a = b0 + (a1 - b0) * t, q = polar(a, roAt(a) + k1 + 1 + Math.sin(t * 9 + b0 * 5) * 0.8); if (own(q[0], q[1]) && landAt(q[0], q[1])) h.push(q); else break; } if (h.length > 2) hedges.push(h);
          for (let t = 0.15; t < 1; t += 0.3) if (rnd() < 0.45) { const a = b0 + (a1 - b0) * t, q = polar(a, roAt(a) + k1 + 2.5); if (open(q, 1)) trees.push({ c: q, h: 3.4 + rnd() * 1.6, rad: 1.1 }); } }
      }
    }
    }
  }
  // Systems: scarps along the real breaks of slope round the settlement (every place the ground steepens sharply, more
  // than one ring), boulder fields below them; all on our own parcel
  if (group === 'systems') {
    const hitsAt = [];
    for (let i = 0; i < N * 2; i++) { const a = (i / (N * 2)) * TAU, ro = roAt(a), hs = []; let prev = slopeAt(...polar(a, ro * 1.12));
      for (let r = ro * 1.15; r < ro * 2.6 + 30; r += 2) { const q = polar(a, r); if (!landAt(q[0], q[1]) || !own(q[0], q[1])) break; const sl = slopeAt(q[0], q[1]);
        if (sl > 0.014 && sl > prev * 1.35 && !inPoly(q[0], q[1], foot) && distPoly(q, foot) > 3 && !hs.some((h) => r - h.r < 10)) hs.push({ q, r, sl });
        prev = prev * 0.6 + sl * 0.4; }
      hitsAt.push(hs); }
    // chain hits of neighbouring rays whose radii agree into scarp lines
    const used = hitsAt.map((hs) => hs.map(() => false));
    for (let i = 0; i < hitsAt.length; i++) for (let j = 0; j < hitsAt[i].length; j++) { if (used[i][j]) continue;
      const run = [hitsAt[i][j].q]; used[i][j] = true; let cur = hitsAt[i][j];
      for (let k = i + 1; k < hitsAt.length; k++) { let bi = -1, bd = 9; hitsAt[k].forEach((h, m) => { if (used[k][m]) return; const d = Math.hypot(h.q[0] - cur.q[0], h.q[1] - cur.q[1]); if (d < bd) { bd = d; bi = m; } });
        if (bi < 0) break; used[k][bi] = true; cur = hitsAt[k][bi]; run.push(cur.q); }
      if (run.length > 3) cliffs.push(run); }
    for (const cl of cliffs) for (let i = 0; i < cl.length; i += 2) {   // a boulder field below each stretch of scarp
      const q0 = cl[i], d = [q0[0] - C[0], q0[1] - C[1]], L = Math.hypot(...d) || 1, u = [d[0] / L, d[1] / L];
      for (let k = 0, n = 1 + Math.floor(rnd() * 3); k < n; k++) { const off = 3 + rnd() * 8, q = [q0[0] + u[0] * off + (rnd() - 0.5) * 5, q0[1] + u[1] * off + (rnd() - 0.5) * 5];
        if (open(q, 1.5) && !rocks.some((r) => Math.hypot(r.c[0] - q[0], r.c[1] - q[1]) < r.r + 1.6)) rocks.push({ c: q, r: 0.9 + rnd() * 2.1 }); } }
  }
  // trees: a jittered grid thinned by a grove field; dense in Games (a clearing where the road comes in), sparse elsewhere
  const dens = group === 'games' ? 0.78 : group === 'systems' ? 0.16 : 0.05, cap = group === 'games' ? 380 : group === 'systems' ? 90 : 50, g = group === 'games' ? 4.4 : 5.5;
  const rMax = Math.max(...outline.map((q) => Math.hypot(q[0] - C[0], q[1] - C[1]))) * 2.2;
  for (let y = C[1] - rMax; y <= C[1] + rMax && trees.length < cap; y += g) for (let x = C[0] - rMax; x <= C[0] + rMax && trees.length < cap; x += g) {
    const q = [x + (rnd() - 0.5) * g * 0.8, y + (rnd() - 0.5) * g * 0.8], a = Math.atan2(q[1] - C[1], q[0] - C[0]), rr = Math.hypot(q[0] - C[0], q[1] - C[1]) / roAt(a);
    if (rr < 1.18 || rr > 2.2) continue;
    if (rnd() > dens * (group === 'games' ? (grove(q[0], q[1]) > -0.9 ? 1 : 0.25) : (grove(q[0], q[1]) > 0.6 ? 1 : 0.2))) continue;
    if (group === 'games' && gA !== null && angD(a, gA) < 0.42) continue;   // the clearing where the road comes in
    const h = 3.6 + rnd() * 2.2, rad = h * 0.27;
    if (!open(q, rad + 3) || slopeAt(q[0], q[1]) > (group === 'games' ? 0.05 : 0.03)) continue;
    if (farmland.some((F) => inPoly(q[0], q[1], F.P))) continue;
    if (trees.some((t) => Math.hypot(t.c[0] - q[0], t.c[1] - q[1]) < (t.rad + rad) * 0.9)) continue;
    trees.push({ c: q, h, rad });
  }
  // a few loose boulders everywhere (more on Systems)
  for (let i = 0, nR = group === 'systems' ? rocks.length + 18 : rocks.length + 8, n0 = rocks.length; i < (nR - n0) * 3 && rocks.length < nR; i++) { const a = rnd() * TAU, q = polar(a, roAt(a) * (1.15 + rnd() * 0.6));
    if (open(q, 2) && !trees.some((t) => Math.hypot(t.c[0] - q[0], t.c[1] - q[1]) < t.rad + 2.5) && !farmland.some((F) => inPoly(q[0], q[1], F.P))) rocks.push({ c: q, r: 0.8 + rnd() * (group === 'systems' ? 2.2 : 1.2) }); }
  return { group, farmland, hedges, cliffs };
}
function hull(pts) {   // convex hull (monotone chain)
  const P = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], up = []; for (const p of P) { while (lo.length > 1 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
  for (const p of P.reverse()) { while (up.length > 1 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}
// footprints with a little character: hubs a U (open court to the street), others an L or a plain hall
function shapeFor(P, k, rnd) {
  const B = shrink(P, 0.9); if (B.length !== 4) return B;
  const [a, b, c, d] = B, lerp = (p, q, t) => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
  if (k >= 3) { const m1 = lerp(a, b, 0.35), m2 = lerp(a, b, 0.65), n1 = lerp(d, c, 0.35), n2 = lerp(d, c, 0.65), i1 = lerp(m1, n1, 0.5), i2 = lerp(m2, n2, 0.5); return [a, m1, i1, i2, m2, b, c, d]; }
  if (rnd() < 0.6) { const ctr = lerp(lerp(a, b, 0.5), lerp(d, c, 0.5), 0.5); return [a, b, lerp(b, c, 0.5), ctr, lerp(d, c, 0.5), d]; }
  return B;
}

// ---- drawing in 2D: flat stages, then a 2.5D rise when WebGL is not used ----
const FONT = { lm: '600 15px Cormorant, Georgia, serif', tech: '400 12px Onest, system-ui, sans-serif', ward: 'italic 500 16px Cormorant, Georgia, serif',
  st: 'italic 500 12.5px Cormorant, Georgia, serif', sign: '400 12px Onest, system-ui, sans-serif', sq: 'italic 500 12.5px Cormorant, Georgia, serif',
  num: '600 19px Cormorant, Georgia, serif', unit: '500 12px "Alegreya SC", Georgia, serif' };
function wrapText(ctx, text, maxW) { const out = []; let line = ''; for (const w of String(text).split(/\s+/)) { const t = line ? line + ' ' + w : w; if (ctx.measureText(t).width <= maxW || !line) line = t; else { out.push(line); line = w; } } if (line) out.push(line); return out; }
const poly = (ctx, P, Pf, p, dy = 0) => { P.forEach((q, i) => { Pf(q[0], q[1], p); i ? ctx.lineTo(p[0], p[1] + dy) : ctx.moveTo(p[0], p[1] + dy); }); ctx.closePath(); };
const path = (ctx, pts, Pf, p) => { pts.forEach((q, i) => { Pf(q[0], q[1], p); i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }); };
const offsetPath = (pts, d) => pts.map(([x, y], i) => { const n = pts[Math.min(pts.length - 1, i + 1)], m = pts[Math.max(0, i - 1)], L = Math.hypot(n[0] - m[0], n[1] - m[1]) || 1; return [x - (n[1] - m[1]) / L * d, y + (n[0] - m[0]) / L * d]; });

export function drawTown(ctx, T, o) {
  const { s, P: Pf, lens, hot, erase, view, gl } = o, p = [0, 0];
  const ZB = T.Z || Z;                                                 // a village or a hamlet appears a little closer
  if (s < ZB.streets || gl) return;                                    // from afar: the marker only (or WebGL draws it)
  Pf(T.C[0], T.C[1], p); const R = (T.R || RT) * 1.5 * s;
  if (p[0] < view[0] - R || p[0] > view[2] + R || p[1] < view[1] - R || p[1] > view[3] + R) return;
  const a1 = sstep(ZB.streets, ZB.streets + 0.25, s), a2 = sstep(ZB.plan, ZB.plan + 0.25, s), a3 = sstep(ZB.lots, ZB.lots + 0.25, s);
  const rise = lens ? 0 : smoother(Z.tilt0, Z.tilt1, s) * 0.62 * s;      // 2.5D: px of roof lift per world unit of height
  const hits = lens ? null : (T.hits = []);
  const hotSet = new Set(), hotStreets = new Set();
  if (hot) { hotSet.add(hot); for (const st of T.streets) if (st.e.from === hot || st.e.to === hot) { hotStreets.add(st.k); hotSet.add(st.e.from); hotSet.add(st.e.to); } }
  ctx.save(); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  // calm ground under the town: the contour linework fades out under its (irregular) outline
  if (erase && a2 > 0) { ctx.save(); ctx.globalCompositeOperation = 'destination-out'; ctx.fillStyle = `rgba(0,0,0,${0.75 * a2})`; ctx.beginPath();
    if (T.noPlinth) for (const Y of T.yards || []) poly(ctx, shrink(Y.P, 1.15), Pf, p);   // a hamlet: calm ground only in its farmyards
    else if (T.zoneCells) { const r = 3.4; for (const [x, y] of T.zoneCells) { Pf(x - r, y - r, p); const x0 = p[0], y0 = p[1]; Pf(x + r, y + r, p); ctx.rect(x0, y0, p[0] - x0, p[1] - y0); } }
    else poly(ctx, T.outline, Pf, p);
    ctx.fill(); ctx.restore(); }
  // district tints (very faint), then block outlines (the minor streets read as the gaps)
  for (const c of T.noPlinth ? [] : T.cells) { const tint = TINT[T.wards[c.d].q.tint || 'bone']; ctx.beginPath(); poly(ctx, c.P, Pf, p); ctx.fillStyle = `rgba(${tint},${0.11 * a1})`; ctx.fill(); }
  if (a2 > 0.02) { ctx.strokeStyle = `rgba(${INK},${0.32 * a2})`; ctx.lineWidth = 0.7; ctx.beginPath(); for (const c of T.cells) poly(ctx, c.P, Pf, p); ctx.stroke(); }
  // fields at the town's thin edge
  if (a2 > 0.02) for (const F of T.fields) {
    ctx.save(); ctx.beginPath(); poly(ctx, F.P, Pf, p); ctx.clip();
    const c = centroid(F.P), dx = Math.cos(F.dir), dy = Math.sin(F.dir), step = Math.max(3 / s, 1.6);
    ctx.strokeStyle = `rgba(${INK},${0.28 * a2})`; ctx.lineWidth = 0.6; ctx.beginPath();
    for (let k = -12; k <= 12; k++) { const ox = -dy * k * step, oy = dx * k * step; Pf(c[0] + ox - dx * 30, c[1] + oy - dy * 30, p); ctx.moveTo(p[0], p[1]); Pf(c[0] + ox + dx * 30, c[1] + oy + dy * 30, p); ctx.lineTo(p[0], p[1]); }
    ctx.stroke(); ctx.restore();
  }
  if (a2 > 0.02 && T.island) drawIsland(ctx, T.island, Pf, p, s, a2, T.C);
  if (a2 > 0.02 && T.signature?.kind === 'bridge') drawSign(ctx, T.signature, Pf, p, s, a2, 0, 'ground');
  // main streets (the 13 edges): fine frost double lines, merged where they share an avenue
  const wS = T.hwM * 2 * s;
  if (erase) { ctx.save(); ctx.globalCompositeOperation = 'destination-out'; ctx.strokeStyle = `rgba(0,0,0,${0.85 * a1})`; ctx.lineWidth = Math.max(3, wS);
    for (const st of T.streets) { ctx.beginPath(); path(ctx, st.pts, Pf, p); ctx.stroke(); } ctx.restore(); }
  for (const st of T.streets) {
    const on = hotStreets.has(st.k);
    ctx.strokeStyle = on ? `rgba(${GOLD},.95)` : `rgba(${BONE},${0.4 * a1})`; ctx.lineWidth = on ? 1.6 : 0.6;
    if (wS > 5) for (const off of [-1, 1]) { ctx.beginPath(); path(ctx, offsetPath(st.pts, off * T.hwM), Pf, p); ctx.stroke(); }
    else { ctx.beginPath(); path(ctx, st.pts, Pf, p); ctx.stroke(); }
  }
  // the story road (exe → C → wasm → browser → server …) and the palisade on the terrace edge
  if (T.road && T.road.length > 1) {   // a winding cobbled road: two kerbs and a row of setts
    const wR = T.hwM * 1.3;
    ctx.strokeStyle = `rgba(${BONE},${0.65 * a1})`; ctx.lineWidth = 1.1; for (const off of [-1, 1]) { ctx.beginPath(); path(ctx, offsetPath(T.road, off * wR), Pf, p); ctx.stroke(); }
    if (s > 1.7) { ctx.setLineDash([1.2, 2.6]); ctx.lineWidth = 1.6; ctx.strokeStyle = `rgba(${BONE},${0.35 * a2})`; ctx.beginPath(); path(ctx, T.road, Pf, p); ctx.stroke(); ctx.setLineDash([]); }
  }
  if (a2 > 0.02) {
    // stone walls between districts: a double line with block joints
    ctx.strokeStyle = `rgba(${BONE},${0.5 * a2})`; ctx.lineWidth = 0.8;
    for (const w of T.walls || []) { for (const off of [-0.6, 0.6]) { ctx.beginPath(); path(ctx, offsetPath(w, off), Pf, p); ctx.stroke(); } }
    // yards: wattle fences (short woven strokes), the gap faces the house
    ctx.strokeStyle = `rgba(${INK},${0.6 * a2})`; ctx.lineWidth = 0.9; ctx.setLineDash([2, 1.5]);
    for (const Y of T.yards || []) { ctx.beginPath(); const q = Y.P; path(ctx, [q[0], q[3], q[2], q[1]], Pf, p); ctx.stroke(); }
    for (const M of T.markets || []) { ctx.beginPath(); poly(ctx, M.P, Pf, p); ctx.strokeStyle = `rgba(${BONE},${0.4 * a2})`; ctx.setLineDash([1.5, 2]); ctx.stroke(); ctx.strokeStyle = `rgba(${INK},${0.6 * a2})`; ctx.setLineDash([2, 1.5]); }
    ctx.setLineDash([]);
    // trodden paths from doors to the streets
    ctx.strokeStyle = `rgba(${BONE},${0.18 * a2})`; ctx.lineWidth = 0.6;
    for (const pp of T.paths || []) { ctx.beginPath(); path(ctx, pp, Pf, p); ctx.stroke(); }
    // lanes from the fire on the square to the nearest houses
    ctx.strokeStyle = `rgba(${BONE},${0.14 * a2})`; for (const sp of T.spokes || []) { ctx.beginPath(); path(ctx, sp, Pf, p); ctx.stroke(); }
  }
  if (T.noRing) { /* a hamlet: no ring at all — each farmyard has its own fence */ }
  else if (a2 > 0.02 && T.fence) {   // a hamlet: a low wattle fence round the yards instead of a palisade
    ctx.strokeStyle = `rgba(${INK},${0.7 * a2})`; ctx.lineWidth = 0.9; ctx.setLineDash([2.2, 1.6]); ctx.beginPath(); let on = false;
    T.outline.forEach((q, i) => { if (T.gates.some((g) => Math.abs(((i - g + 144) % 96) - 48) > 46)) { on = false; return; } Pf(q[0], q[1], p); on ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); on = true; });
    ctx.stroke(); ctx.setLineDash([]);
  } else if (a2 > 0.02) {
    ctx.strokeStyle = `rgba(${BONE},${0.75 * a2})`; ctx.lineWidth = 1.1; ctx.beginPath(); let on = false;
    T.outline.forEach((q, i) => { if (T.gates.some((g) => Math.abs(((i - g + 144) % 96) - 48) > 47)) { on = false; return; } Pf(q[0], q[1], p); on ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); on = true; });
    ctx.stroke();
    if (s > 1.9) { ctx.lineWidth = 0.8; ctx.beginPath(); T.outline.forEach((q, i) => { if (i % 2 || T.gates.some((g) => Math.abs(((i - g + 144) % 96) - 48) > 45)) return; Pf(q[0], q[1], p); ctx.moveTo(p[0], p[1]); ctx.lineTo(p[0], p[1] - 3 - 2 * rise); }); ctx.stroke(); }
  }
  const scr = (q, h) => { Pf(q[0], q[1], p); return [p[0], p[1] - h * rise]; };
  if (a2 > 0.02) {
    // spruces and boulders outside the palisade
    for (const tr of T.trees || []) { Pf(tr.c[0], tr.c[1], p); const h = tr.h * 0.35 * s * (rise > 0.05 ? 1.6 : 1), w = h * 0.45;
      ctx.beginPath(); ctx.moveTo(p[0], p[1] - h); ctx.lineTo(p[0] + w, p[1]); ctx.lineTo(p[0] - w, p[1]); ctx.closePath(); ctx.fillStyle = `rgba(28,40,55,${0.95 * a2})`; ctx.fill(); ctx.strokeStyle = `rgba(${INK},${0.6 * a2})`; ctx.lineWidth = 0.7; ctx.stroke();
      ctx.fillStyle = `rgba(240,245,250,${0.8 * a2})`; ctx.beginPath(); ctx.moveTo(p[0], p[1] - h); ctx.lineTo(p[0] + w * 0.3, p[1] - h * 0.7); ctx.lineTo(p[0] - w * 0.3, p[1] - h * 0.7); ctx.closePath(); ctx.fill(); }
    for (const r of T.rocks || []) { Pf(r.c[0], r.c[1], p); ctx.beginPath(); ctx.ellipse(p[0], p[1], r.r * s, r.r * s * 0.6, 0, 0, 6.29); ctx.fillStyle = `rgba(60,75,95,${0.9 * a2})`; ctx.fill(); ctx.strokeStyle = `rgba(${BONE},${0.5 * a2})`; ctx.stroke(); }
    // the shore: jetty, boats, racks
    if (T.shore) { const S2 = T.shore, off2 = (q, d) => [q[0] + S2.pr[0] * d, q[1] + S2.pr[1] * d];
      ctx.strokeStyle = `rgba(${BONE},${0.8 * a2})`; ctx.lineWidth = 1; for (const d of [-S2.w, S2.w]) { ctx.beginPath(); path(ctx, [off2(S2.a, d), off2(S2.b, d)], Pf, p); ctx.stroke(); }
      ctx.lineWidth = 0.6; ctx.beginPath(); for (let k = 0; k <= 30; k += 1.5) { const q = [S2.a[0] + (S2.b[0] - S2.a[0]) * k / 31, S2.a[1] + (S2.b[1] - S2.a[1]) * k / 31]; Pf(...off2(q, -S2.w), p); ctx.moveTo(p[0], p[1]); Pf(...off2(q, S2.w), p); ctx.lineTo(p[0], p[1]); } ctx.stroke();
      for (const bt of S2.boats) { Pf(bt.c[0], bt.c[1], p); ctx.beginPath(); ctx.ellipse(p[0], p[1], bt.L / 2 * s, bt.W / 2 * s, Math.atan2(bt.ax[1], bt.ax[0]), 0, 6.29); ctx.fillStyle = `rgba(62,70,82,${a2})`; ctx.fill(); ctx.strokeStyle = `rgba(${BONE},${0.8 * a2})`; ctx.stroke(); }
      ctx.strokeStyle = `rgba(${BONE},${0.6 * a2})`; for (const [q0, q1] of S2.racks) { ctx.beginPath(); path(ctx, [q0, q1], Pf, p); ctx.stroke(); } }
    // gates: two towers and a beam, with a torch glow
    for (const g of T.gates || []) { const a = T.outline[(g + 95) % 96], b = T.outline[(g + 1) % 96];
      if (T.fence) { ctx.strokeStyle = `rgba(${BONE},${0.8 * a2})`; ctx.lineWidth = 1.1; ctx.beginPath(); for (const q of [a, b]) { const g0 = scr(q, 0), g1 = scr(q, 2.4); ctx.moveTo(g0[0], g0[1]); ctx.lineTo(g1[0], g1[1] - 2); } ctx.stroke(); continue; }
      const ta = scr(a, 7), tb = scr(b, 7); Pf(...a, p); const pa = [p[0], p[1]]; Pf(...b, p); const pb = [p[0], p[1]];
      ctx.strokeStyle = `rgba(${BONE},${0.9 * a2})`; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(...pa); ctx.lineTo(...ta); ctx.moveTo(...pb); ctx.lineTo(...tb); ctx.moveTo(ta[0], ta[1] + 1.5 * rise); ctx.lineTo(tb[0], tb[1] + 1.5 * rise); ctx.stroke();
      for (const q of [ta, tb]) { ctx.fillStyle = 'rgba(20,28,40,.95)'; ctx.fillRect(q[0] - 2.5, q[1] - 2.5, 5, 5); ctx.strokeRect(q[0] - 2.5, q[1] - 2.5, 5, 5);
        const gl = ctx.createRadialGradient(q[0], q[1] - 4, 0, q[0], q[1] - 4, 9); gl.addColorStop(0, 'rgba(255,190,110,.9)'); gl.addColorStop(1, 'rgba(255,138,61,0)'); ctx.fillStyle = gl; ctx.beginPath(); ctx.arc(q[0], q[1] - 4, 9, 0, 6.29); ctx.fill(); } }
    // warm pools on the snow in front of lit doors (a forge glow at the smithies)
    for (const L of T.landmarks) { if (!L.warm || !L.door) continue; Pf(L.door[0], L.door[1], p); const r = 5 + 3 * s, gl = ctx.createRadialGradient(p[0], p[1], 0, p[0], p[1], r);
      gl.addColorStop(0, L.kind === 'smithy' ? 'rgba(255,130,50,.5)' : 'rgba(255,190,110,.35)'); gl.addColorStop(1, 'rgba(255,138,61,0)'); ctx.fillStyle = gl; ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, 6.29); ctx.fill(); }
  }
  // buildings: longhouses (plan stage) and huts (lots stage); in 2.5D they rise with gabled roofs, back to front
  const items = [];
  if (a3 > 0.02) for (const H of T.houses) items.push(H);
  if (a2 > 0.02) for (const L of T.landmarks) items.push(L);
  if (rise > 0.05) items.sort((a, b) => a.c[1] - b.c[1]);
  for (const it of items) {
    const L = it.id ? it : null, on = L && hot === L.id, near = L && !on && hotSet.has(L.id), al = L ? a2 : a3;
    const tint = TINT[T.wards[it.d ?? 0]?.q.tint || 'bone'];
    const ink = on ? `rgba(${GOLD},1)` : near ? `rgba(${RUNE},.95)` : `rgba(${RUNE},${(L ? 0.85 : 0.42) * al})`;
    const fillW = on ? 'rgba(60,44,20,.95)' : 'rgba(16,24,35,.92)', fillR = on ? 'rgba(90,64,26,.95)' : `rgba(${tint},${0.16 * al})`;
    const lf = it.lift || 0, base = it.P.map((q) => scr(q, lf)), eave = it.P.map((q) => scr(q, lf + it.eave)), rid = it.R.map((q) => scr(q, lf + it.ridge));
    if (lf && rise > 0.05) { ctx.strokeStyle = `rgba(${BONE},${0.7 * al})`; ctx.lineWidth = 0.8; ctx.beginPath(); it.P.forEach((q, i) => { const g0 = scr(q, 0); ctx.moveTo(...g0); ctx.lineTo(...base[i]); }); ctx.stroke(); }
    if (rise > 0.05 && !it.tower) { ctx.save(); ctx.strokeStyle = 'rgba(244,248,252,.9)'; ctx.lineWidth = 1.8; ctx.beginPath(); ctx.moveTo(...rid[0]); ctx.lineTo(...rid[1]); ctx.stroke(); ctx.restore(); }
    ctx.lineWidth = on ? 1.6 : L ? 1 : 0.7;
    if (rise > 0.05) {
      for (let i = 0; i < 4; i++) { const a = base[i], b = base[(i + 1) % 4], m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], cx = (base[0][0] + base[2][0]) / 2, cy = (base[0][1] + base[2][1]) / 2;
        if ((m[1] - cy) <= 0.5) continue;   // only walls turned toward the viewer
        ctx.beginPath(); ctx.moveTo(...a); ctx.lineTo(...b); ctx.lineTo(...eave[(i + 1) % 4]); ctx.lineTo(...eave[i]); ctx.closePath(); ctx.fillStyle = fillW; ctx.fill(); ctx.strokeStyle = ink; ctx.stroke();
        if (L && L.warm && s > 1.6) { ctx.fillStyle = 'rgba(255,170,80,.75)'; for (let k = 1; k < 4; k++) { const t = k / 4, x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t + (eave[i][1] - a[1]) * 0.5; ctx.fillRect(x - 1.2, y - 1.6, 2.4, 3.2); } } }
    }
    // roof: two slopes and the gable ends, far slope first
    const slopes = [[eave[0], eave[1], rid[1], rid[0]], [eave[3], eave[2], rid[1], rid[0]]].sort((A, B) => (A[0][1] + A[1][1]) - (B[0][1] + B[1][1]));
    for (const Q of slopes) { ctx.beginPath(); Q.forEach((q, i) => (i ? ctx.lineTo(...q) : ctx.moveTo(...q))); ctx.closePath(); ctx.fillStyle = fillR; ctx.fill(); ctx.strokeStyle = ink; ctx.stroke();
      if (L && s > 1.5) { ctx.save(); ctx.clip(); ctx.strokeStyle = `rgba(${tint},${0.45 * al})`; ctx.lineWidth = 0.6; ctx.beginPath();   // hatching down the slope
        for (let k = 1; k < 10; k++) { const t = k / 10, e = [Q[0][0] + (Q[1][0] - Q[0][0]) * t, Q[0][1] + (Q[1][1] - Q[0][1]) * t], r = [Q[3][0] + (Q[2][0] - Q[3][0]) * t, Q[3][1] + (Q[2][1] - Q[3][1]) * t]; ctx.moveTo(...e); ctx.lineTo(...r); }
        ctx.stroke(); ctx.restore(); } }
    if (L && hits) hits.push({ type: 'lm', id: L.id, poly: [...base, ...eave, ...rid].length ? hullS([...base, ...rid]) : base });
  }
  if (a2 > 0.02 && T.signature) drawSign(ctx, T.signature, Pf, p, s, a2, rise, 'up');
  // the monument's square and the stall squares
  if (T.plaza && a2 > 0.02) { ctx.beginPath(); poly(ctx, shrink(T.plaza.P, 0.86), Pf, p); ctx.strokeStyle = `rgba(${BONE},${0.6 * a2})`; ctx.lineWidth = 0.9; ctx.stroke();
    Pf(T.plaza.c[0], T.plaza.c[1], p); const r = Math.max(2.5, 3 * s * 0.5); ctx.fillStyle = `rgba(${BONE},${0.9 * a2})`; ctx.beginPath(); ctx.moveTo(p[0], p[1] - r * 1.8); ctx.lineTo(p[0] + r * 0.6, p[1] + r * 0.6); ctx.lineTo(p[0] - r * 0.6, p[1] + r * 0.6); ctx.closePath(); ctx.fill(); }
  else if (T.plaza) { Pf(T.plaza.c[0], T.plaza.c[1], p); ctx.fillStyle = `rgba(${BONE},${0.9 * a1})`; ctx.beginPath(); ctx.arc(p[0], p[1], 3, 0, 6.29); ctx.fill(); }
  if (a2 > 0.02) for (const Q of T.squares) { ctx.beginPath(); poly(ctx, shrink(Q.b.P, 0.86), Pf, p); ctx.strokeStyle = `rgba(${BONE},${0.45 * a2})`; ctx.lineWidth = 0.7; ctx.setLineDash([2, 3]); ctx.stroke(); ctx.setLineDash([]); }

  // ---- words (with their own collision boxes) ----
  const boxes = [], free = (b) => !boxes.some((q) => b[0] < q[2] && b[2] > q[0] && b[1] < q[3] && b[3] > q[1]);
  const halo = (t, x, y) => { ctx.strokeText(t, x, y); ctx.fillText(t, x, y); };
  ctx.strokeStyle = 'rgba(7,11,18,0.92)'; ctx.lineWidth = 3.2; ctx.textBaseline = 'alphabetic';
  const card = typeof window !== 'undefined' && window.__cardBox; if (card) boxes.push(card.slice());   // the hover card keeps its space
  if (T.fire && a2 > 0.02) {   // the heart: a fire on the square, the runestone with the plain numbers, the entrance gate
    Pf(T.fire[0], T.fire[1], p); const g = ctx.createRadialGradient(p[0], p[1], 0, p[0], p[1], 14 + 4 * s);
    g.addColorStop(0, 'rgba(255,190,110,.9)'); g.addColorStop(0.3, 'rgba(255,138,61,.35)'); g.addColorStop(1, 'rgba(255,138,61,0)'); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p[0], p[1], 14 + 4 * s, 0, 6.29); ctx.fill();
    Pf(T.stone[0], T.stone[1], p); const sx = p[0], sy = p[1] - T.stoneH * rise;
    ctx.fillStyle = 'rgba(30,40,55,.95)'; ctx.strokeStyle = `rgba(${BONE},.9)`; ctx.lineWidth = 1; ctx.beginPath(); ctx.ellipse(p[0], p[1], 3, 2, 0, 0, 6.29); ctx.fill(); ctx.stroke();
    if (rise > 0.05) { ctx.beginPath(); ctx.moveTo(p[0] - 2.5, p[1]); ctx.lineTo(p[0] - 2, sy); ctx.lineTo(p[0] + 2, sy - 1); ctx.lineTo(p[0] + 2.5, p[1]); ctx.closePath(); ctx.fill(); ctx.stroke(); }
    if (a3 > 0.3 && !lens) { ctx.font = FONT.unit; ctx.textAlign = 'center'; const t = T.stoneText, W = ctx.measureText(t).width, y = p[1] + 20, b = [sx - W / 2 - 4, y - 14, sx + W / 2 + 4, y + 4];
      if (free(b)) { boxes.push(b); ctx.strokeStyle = `rgba(${BONE},.6)`; ctx.lineWidth = 0.8; ctx.beginPath(); ctx.moveTo(sx, p[1] + 2); ctx.lineTo(sx, y - 12); ctx.stroke();
        ctx.strokeStyle = 'rgba(7,11,18,0.92)'; ctx.lineWidth = 3.2; ctx.fillStyle = `rgba(${BONE},1)`; halo(t, sx, y); } }
    // gate words (a long one wraps into lines of ≤ 240 px, its last line where a short one stands)
    const gateLabel = (q, t) => { Pf(q[0], q[1], p); ctx.font = FONT.st; ctx.textAlign = 'center'; const L2 = ctx.measureText(t).width <= 260 ? [t] : wrapText(ctx, t, 240), W = Math.max(...L2.map((l) => ctx.measureText(l).width)), H2 = (L2.length - 1) * 14;
      const b = [p[0] - W / 2, p[1] - 30 - H2, p[0] + W / 2, p[1] - 14]; if (!free(b)) return; boxes.push(b); ctx.strokeStyle = 'rgba(7,11,18,0.92)'; ctx.lineWidth = 3.2; ctx.fillStyle = `rgba(${GOLD},.95)`;
      L2.forEach((l, k) => halo(l, p[0], p[1] - 18 - H2 + k * 14)); };
    if (T.gateIn && T.gateText && a3 > 0.3 && !lens) gateLabel(T.gateIn, T.gateText);
    if (T.gateOut && T.gateOutText && a3 > 0.3 && !lens) gateLabel(T.gateOut, T.gateOutText);
    ctx.strokeStyle = 'rgba(7,11,18,0.92)'; ctx.lineWidth = 3.2;
  }
  if (a2 > 0.02) for (const L of T.landmarks.slice().sort((a, b) => b.deg - a.deg)) {   // landmark names (busiest first), tech closer
    if (hot === L.id && card) continue;   // the card already names it
    Pf(L.c[0], L.c[1], p); const cx = p[0], cy = p[1] - L.h * rise - (rise > 0.05 ? 18 : 0);
    if (rise > 0.05) { ctx.save(); ctx.strokeStyle = `rgba(${BONE},.6)`; ctx.lineWidth = 0.8; ctx.beginPath(); ctx.moveTo(cx, p[1] - L.h * rise); ctx.lineTo(cx, cy + 6); ctx.stroke(); ctx.restore(); }
    const sp = L.P.map(([x, y]) => { Pf(x, y, p); return p[0]; }), bw = Math.max(90, (Math.max(...sp) - Math.min(...sp)) * 1.1);
    ctx.font = FONT.lm; if ((L.mapLabel ?? L.n.label) === '' && hot !== L.id) continue; const name = wrapText(ctx, L.mapLabel || L.n.label, bw); ctx.font = FONT.tech; const tech = a3 > 0.3 && hot === L.id ? wrapText(ctx, L.n.tech, bw) : [];
    const h = name.length * 16 + (tech.length ? 3 + tech.length * 14 : 0);
    const W = Math.max(...name.map((l) => (ctx.font = FONT.lm, ctx.measureText(l).width)), ...tech.map((l) => (ctx.font = FONT.tech, ctx.measureText(l).width)));
    const b = [cx - W / 2 - 3, cy - h / 2 - 3, cx + W / 2 + 3, cy + h / 2 + 3]; if (!free(b)) continue; boxes.push(b);
    let y = cy - h / 2 + 12; ctx.textAlign = 'center';
    ctx.font = FONT.lm; ctx.fillStyle = hot === L.id ? `rgba(${GOLD},1)` : `rgba(255,255,255,${a2})`; for (const l of name) { halo(l, cx, y); y += 16; }
    if (tech.length) { y += 3; ctx.font = FONT.tech; ctx.fillStyle = `rgba(207,219,230,${a3})`; for (const l of tech) { halo(l, cx, y); y += 14; } }
  }
  if (a2 > 0.02) for (const w of T.wards) {   // district names
    if (w.hidden) continue;
    Pf(w.c[0], w.c[1], p); ctx.font = FONT.ward; const t = w.q.name || w.layer, W = ctx.measureText(t).width, b = [p[0] - W / 2, p[1] - 14, p[0] + W / 2, p[1] + 4];
    if (!free(b)) continue; boxes.push(b); ctx.textAlign = 'center'; ctx.fillStyle = `rgba(${TINT[w.q.tint || 'bone']},${a2})`; halo(t, p[0], p[1]);
  }
  const hotD = hot && T.lm.get(hot)?.d;
  if (a3 > 0.3 && !lens && rise < 2) for (const Q of T.squares) {   // stalls: only for the district under the hand
    if (!(hot && (hot.startsWith('sign:') || hotD === Q.ward))) continue;
    Pf(Q.b.c[0], Q.b.c[1], p); const lines = Q.signs, h = 16 + lines.length * 16; let y = p[1] - h / 2 + 11;
    ctx.font = FONT.sign; const W = Math.max(...lines.map((it) => ctx.measureText('▪ ' + it.name).width)) + 8;
    const b = [p[0] - W / 2, p[1] - h / 2, p[0] + W / 2, p[1] + h / 2]; if (!free(b)) continue; boxes.push(b);
    ctx.textAlign = 'center'; ctx.font = FONT.sq; ctx.fillStyle = `rgba(${RUNE},${a3})`; halo('Стек кварталу', p[0], y); y += 16; ctx.textAlign = 'left'; ctx.font = FONT.sign;
    for (const it of lines) { ctx.fillStyle = hot === 'sign:' + it.name ? `rgba(${GOLD},1)` : `rgba(${BONE},${a3})`; halo('▪ ' + it.name, p[0] - W / 2 + 4, y);
      if (hits) hits.push({ type: 'sign', name: it.name, why: it.why, box: [p[0] - W / 2, y - 12, p[0] + W / 2, y + 4] }); y += 16; }
  }
  if (a3 > 0.3 && rise < 1) for (const st of T.streets) {   // street names along their longest leg (flat stage only)
    if (!st.e.label) continue;
    const sp = st.pts.map(([x, y]) => { Pf(x, y, p); return [p[0], p[1]]; });
    let best = null, acc = 0, i0 = 0;
    for (let i = 1; i < sp.length; i++) { const a = Math.atan2(sp[i][1] - sp[i - 1][1], sp[i][0] - sp[i - 1][0]), a0 = Math.atan2(sp[i0 + 1][1] - sp[i0][1], sp[i0 + 1][0] - sp[i0][0]);
      if (Math.abs(a - a0) > 0.25) { i0 = i - 1; acc = 0; } acc = Math.hypot(sp[i][0] - sp[i0][0], sp[i][1] - sp[i0][1]); if (!best || acc > best.L) best = { a: sp[i0], b: sp[i], L: acc }; }
    ctx.font = FONT.st; const W = ctx.measureText(st.e.label).width; if (!best || best.L < W + 16) continue;
    let an = Math.atan2(best.b[1] - best.a[1], best.b[0] - best.a[0]); if (an > Math.PI / 2) an -= Math.PI; if (an < -Math.PI / 2) an += Math.PI;
    const mx = (best.a[0] + best.b[0]) / 2, my = (best.a[1] + best.b[1]) / 2, hx = Math.abs(Math.cos(an)) * W / 2 + 6, hy = Math.abs(Math.sin(an)) * W / 2 + 6;
    const b = [mx - hx, my - hy, mx + hx, my + hy]; if (!free(b)) continue; boxes.push(b);
    ctx.save(); ctx.translate(mx, my); ctx.rotate(an); ctx.textAlign = 'center'; ctx.fillStyle = hotStreets.has(st.k) ? `rgba(${GOLD},1)` : `rgba(${BONE},${0.9 * a3})`; halo(st.e.label, 0, -wS / 2 - 3); ctx.restore();
  }
  ctx.restore();
}

// the island's scenery in 2D: ploughed fields and hedges (Kness), scarps with hatching down the fall (Systems)
function drawIsland(ctx, I, Pf, p, s, a, C) {
  ctx.save();
  for (const F of I.farmland) {
    ctx.save(); ctx.beginPath(); poly(ctx, F.P, Pf, p); ctx.fillStyle = `rgba(${BONE},${0.05 * a})`; ctx.fill(); ctx.strokeStyle = `rgba(${INK},${0.35 * a})`; ctx.lineWidth = 0.6; ctx.stroke(); ctx.clip();
    const c = centroid(F.P), dx = Math.cos(F.dir), dy = Math.sin(F.dir);
    if (F.kind === 'meadow') {   // a hay meadow: loose grass stipple and a few haystacks
      ctx.fillStyle = `rgba(150,190,160,${0.35 * a})`; for (let k = 0; k < 40; k++) { const x = c[0] + Math.sin(k * 12.9898) * 13, y = c[1] + Math.cos(k * 78.233) * 11; Pf(x, y, p); ctx.fillRect(p[0], p[1], 1.2, 1.2); }
      ctx.restore(); for (const q of F.stacks || []) { Pf(q[0], q[1], p); ctx.beginPath(); ctx.arc(p[0], p[1], Math.max(1.6, 0.9 * s), 0, 6.29); ctx.fillStyle = `rgba(120,104,70,${0.9 * a})`; ctx.fill(); ctx.strokeStyle = `rgba(${BONE},${0.7 * a})`; ctx.lineWidth = 0.6; ctx.stroke(); }
      continue;
    }
    const step = F.kind === 'terrace' ? Math.max(5 / s, 3.2) : Math.max(3 / s, 1.6);
    ctx.strokeStyle = `rgba(${INK},${(F.kind === 'terrace' ? 0.4 : 0.26) * a})`; ctx.lineWidth = F.kind === 'terrace' ? 0.8 : 0.6; ctx.beginPath();
    for (let k = -14; k <= 14; k++) { const ox = -dy * k * step, oy = dx * k * step; Pf(c[0] + ox - dx * 40, c[1] + oy - dy * 40, p); ctx.moveTo(p[0], p[1]); Pf(c[0] + ox + dx * 40, c[1] + oy + dy * 40, p); ctx.lineTo(p[0], p[1]);
      if (F.kind === 'terrace') for (let t = -36; t <= 36; t += 6) { Pf(c[0] + ox + dx * t, c[1] + oy + dy * t, p); ctx.moveTo(p[0], p[1]); Pf(c[0] + ox + dx * t - dy * 1.2, c[1] + oy + dy * t + dx * 1.2, p); ctx.lineTo(p[0], p[1]); } }   // terrace risers
    ctx.stroke(); ctx.restore();
  }
  ctx.strokeStyle = `rgba(150,190,160,${0.55 * a})`; ctx.lineWidth = 1.6; ctx.setLineDash([1, 2.2]); ctx.lineCap = 'round';
  for (const h of I.hedges) { ctx.beginPath(); path(ctx, h, Pf, p); ctx.stroke(); }
  ctx.setLineDash([]);
  for (const cl of I.cliffs) {
    ctx.strokeStyle = `rgba(${BONE},${0.55 * a})`; ctx.lineWidth = 1; ctx.beginPath(); path(ctx, cl, Pf, p); ctx.stroke();
    ctx.lineWidth = 0.7; ctx.beginPath();
    for (let i = 0; i < cl.length; i++) { const q = cl[i], d = [q[0] - C[0], q[1] - C[1]], L = Math.hypot(...d) || 1; Pf(q[0], q[1], p); ctx.moveTo(p[0], p[1]); Pf(q[0] + d[0] / L * (2.5 + (i % 2) * 1.5), q[1] + d[1] / L * (2.5 + (i % 2) * 1.5), p); ctx.lineTo(p[0], p[1]); }
    ctx.stroke();
  }
  ctx.restore();
}
// the project's sign in 2D / 2.5D ('ground' pass under the streets, 'up' pass over the houses)
function drawSign(ctx, G, Pf, p, s, a, rise, pass) {
  const scr = (q, h) => { Pf(q[0], q[1], p); return [p[0], p[1] - h * rise]; };
  ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  if (pass === 'up' && G.glow) { const g = scr(G.glow, G.glowH || 0), r = 7 + 2.5 * s, gl = ctx.createRadialGradient(g[0], g[1], 0, g[0], g[1], r);   // its warm light
    gl.addColorStop(0, `rgba(255,190,110,${0.85 * a})`); gl.addColorStop(0.35, `rgba(255,138,61,${0.3 * a})`); gl.addColorStop(1, 'rgba(255,138,61,0)'); ctx.fillStyle = gl; ctx.beginPath(); ctx.arc(g[0], g[1], r, 0, 6.29); ctx.fill(); }
  if (G.kind === 'bridge' && pass === 'ground') {
    ctx.strokeStyle = `rgba(20,36,52,${0.95 * a})`; ctx.lineWidth = G.w * 2 * s; ctx.beginPath(); path(ctx, G.ditch, Pf, p); ctx.stroke();   // water in the ditch
    ctx.strokeStyle = `rgba(${INK},${0.7 * a})`; ctx.lineWidth = 0.8; for (const d of [-G.w, G.w]) { ctx.beginPath(); path(ctx, offsetPath(G.ditch, d), Pf, p); ctx.stroke(); }
    ctx.strokeStyle = `rgba(${RUNE},${0.35 * a})`; ctx.lineWidth = 0.6; ctx.setLineDash([3, 4]); ctx.beginPath(); path(ctx, G.ditch, Pf, p); ctx.stroke(); ctx.setLineDash([]);
  }
  if (G.kind === 'bridge' && pass === 'up') {   // the timber deck with rails and planks, over the road
    const [A, B] = G.deck, t = [B[0] - A[0], B[1] - A[1]], L = Math.hypot(...t) || 1, n = [-t[1] / L * G.dw, t[0] / L * G.dw], h = 1.2;
    const Q = [[A[0] + n[0], A[1] + n[1]], [B[0] + n[0], B[1] + n[1]], [B[0] - n[0], B[1] - n[1]], [A[0] - n[0], A[1] - n[1]]].map((q) => scr(q, h));
    ctx.beginPath(); Q.forEach((q, i) => (i ? ctx.lineTo(...q) : ctx.moveTo(...q))); ctx.closePath(); ctx.fillStyle = `rgba(70,58,44,${0.95 * a})`; ctx.fill(); ctx.strokeStyle = `rgba(${BONE},${0.9 * a})`; ctx.lineWidth = 1; ctx.stroke();
    ctx.lineWidth = 0.6; ctx.strokeStyle = `rgba(${BONE},${0.5 * a})`; ctx.beginPath(); for (let k = 1; k < 8; k++) { const f = k / 8, q0 = [Q[0][0] + (Q[1][0] - Q[0][0]) * f, Q[0][1] + (Q[1][1] - Q[0][1]) * f], q1 = [Q[3][0] + (Q[2][0] - Q[3][0]) * f, Q[3][1] + (Q[2][1] - Q[3][1]) * f]; ctx.moveTo(...q0); ctx.lineTo(...q1); } ctx.stroke();
    ctx.strokeStyle = `rgba(${BONE},${0.9 * a})`; ctx.lineWidth = 1; for (const [i, j] of [[0, 1], [3, 2]]) { const r0 = [Q[i][0], Q[i][1] - 2 - 1.2 * rise], r1 = [Q[j][0], Q[j][1] - 2 - 1.2 * rise]; ctx.beginPath(); ctx.moveTo(...r0); ctx.lineTo(...r1); ctx.moveTo(...Q[i]); ctx.lineTo(...r0); ctx.moveTo(...Q[j]); ctx.lineTo(...r1); ctx.stroke(); }
  }
  if (G.kind === 'pylons' && pass === 'up') {   // lattice pylons and sagging wires
    const tops = G.pts.map((q) => scr(q, G.h)), base = G.pts.map((q) => scr(q, 0)), ht = Math.max(7, G.h * Math.max(rise, 0.45 * s));
    const top = (i) => [base[i][0], base[i][1] - ht];
    ctx.strokeStyle = `rgba(${BONE},${0.9 * a})`; ctx.lineWidth = 0.9;
    base.forEach((b, i) => { const t = top(i), w = ht * 0.22; ctx.beginPath(); ctx.moveTo(b[0] - w, b[1]); ctx.lineTo(t[0], t[1]); ctx.lineTo(b[0] + w, b[1]); ctx.moveTo(b[0] - w * 0.55, b[1] - ht * 0.4); ctx.lineTo(b[0] + w * 0.55, b[1] - ht * 0.4); ctx.moveTo(t[0] - w * 1.2, t[1] + ht * 0.12); ctx.lineTo(t[0] + w * 1.2, t[1] + ht * 0.12); ctx.stroke(); });
    ctx.strokeStyle = `rgba(${RUNE},${0.75 * a})`; ctx.lineWidth = 0.7;
    for (let i = 1; i < base.length; i++) for (const k of [-1, 1]) { const w = ht * 0.26 * k, A = top(i - 1), B = top(i), y0 = A[1] + ht * 0.12, y1 = B[1] + ht * 0.12, sag = Math.hypot(B[0] - A[0], B[1] - A[1]) * 0.12;
      ctx.beginPath(); ctx.moveTo(A[0] + w, y0); ctx.quadraticCurveTo((A[0] + B[0]) / 2 + w, (y0 + y1) / 2 + sag, B[0] + w, y1); ctx.stroke(); }
    void tops;
  }
  if (G.kind === 'stones' && pass === 'up') {   // standing stones in a ring
    ctx.fillStyle = `rgba(${BONE},${0.07 * a})`; ctx.strokeStyle = `rgba(${BONE},${0.6 * a})`; ctx.lineWidth = 0.8; ctx.setLineDash([2, 2.5]); ctx.beginPath(); Pf(G.c[0], G.c[1], p); ctx.arc(p[0], p[1], (G.r + 2) * s, 0, 6.29); ctx.fill(); ctx.stroke(); ctx.setLineDash([]);
    for (const st of G.stones.slice().sort((x, y) => x.c[1] - y.c[1])) { const b = scr(st.c, 0), hh = Math.max(6, st.h * Math.max(rise, 0.9 * s)), w = Math.max(2.4, st.w * s * 0.9);
      ctx.fillStyle = `rgba(52,64,82,${a})`; ctx.strokeStyle = `rgba(${BONE},${0.9 * a})`; ctx.lineWidth = 0.9; ctx.beginPath(); ctx.moveTo(b[0] - w, b[1]); ctx.lineTo(b[0] - w * 0.8, b[1] - hh); ctx.quadraticCurveTo(b[0], b[1] - hh * 1.15, b[0] + w * 0.8, b[1] - hh); ctx.lineTo(b[0] + w, b[1]); ctx.closePath(); ctx.fill(); ctx.stroke(); }
  }
  if (G.kind === 'sails' && pass === 'up') {   // four sails on the mill's gable (the windmill sign of old charts)
    const hub = scr(G.c, G.hub), r = Math.max(9, G.r * s), ang0 = Math.atan2(G.ax[1], G.ax[0]) + 0.6;
    ctx.strokeStyle = `rgba(${BONE},${0.95 * a})`; ctx.fillStyle = `rgba(${BONE},${0.18 * a})`; ctx.lineWidth = 1;
    for (let k = 0; k < 4; k++) { const an = ang0 + k * Math.PI / 2, ux = Math.cos(an), uy = Math.sin(an) * (rise > 0.05 ? 1 : 1), vx = -uy, vy = ux;
      ctx.beginPath(); ctx.moveTo(hub[0], hub[1]); ctx.lineTo(hub[0] + ux * r, hub[1] + uy * r); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(hub[0] + ux * r * 0.25, hub[1] + uy * r * 0.25); ctx.lineTo(hub[0] + ux * r, hub[1] + uy * r); ctx.lineTo(hub[0] + ux * r + vx * r * 0.22, hub[1] + uy * r + vy * r * 0.22); ctx.lineTo(hub[0] + ux * r * 0.25 + vx * r * 0.22, hub[1] + uy * r * 0.25 + vy * r * 0.22); ctx.closePath(); ctx.fill(); ctx.stroke(); }
    ctx.fillStyle = `rgba(${GOLD},${a})`; ctx.beginPath(); ctx.arc(hub[0], hub[1], 1.8, 0, 6.29); ctx.fill();
  }
  if (G.kind === 'post' && pass === 'up') {   // hitching rail and a signpost with a lantern
    ctx.strokeStyle = `rgba(${BONE},${0.9 * a})`; ctx.lineWidth = 1; const [r0, r1] = G.rail.map((q) => scr(q, 0)), up = Math.max(3, 1.4 * Math.max(rise, 0.5 * s));
    ctx.beginPath(); ctx.moveTo(...r0); ctx.lineTo(r0[0], r0[1] - up); ctx.lineTo(r1[0], r1[1] - up); ctx.lineTo(...r1); ctx.stroke();
    const b = scr(G.sign, 0), ht = Math.max(9, 5 * Math.max(rise, 0.5 * s)); ctx.beginPath(); ctx.moveTo(...b); ctx.lineTo(b[0], b[1] - ht); ctx.moveTo(b[0] - 4, b[1] - ht * 0.8); ctx.lineTo(b[0] + 5, b[1] - ht * 0.75); ctx.moveTo(b[0] + 4, b[1] - ht * 0.6); ctx.lineTo(b[0] - 5, b[1] - ht * 0.55); ctx.stroke();
    const gl = ctx.createRadialGradient(b[0], b[1] - ht, 0, b[0], b[1] - ht, 8); gl.addColorStop(0, `rgba(255,190,110,${0.9 * a})`); gl.addColorStop(1, 'rgba(255,138,61,0)'); ctx.fillStyle = gl; ctx.beginPath(); ctx.arc(b[0], b[1] - ht, 8, 0, 6.29); ctx.fill();
  }
  ctx.restore();
}
// packets drifting along a hovered landmark's streets (over the cached sheet, every frame)
export function drawPackets(ctx, T, hot, Pf, now) {
  if (!hot || hot.startsWith('sign:')) return false;
  const p = [0, 0];
  for (const st of T.streets) {
    if (st.e.from !== hot && st.e.to !== hot) continue;
    const sp = st.pts.map(([x, y]) => { Pf(x, y, p); return [p[0], p[1]]; });
    const len = []; let L = 0; for (let i = 1; i < sp.length; i++) { L += Math.hypot(sp[i][0] - sp[i - 1][0], sp[i][1] - sp[i - 1][1]); len.push(L); }
    for (const ph of [0, 0.5]) {
      const d = (((now / 2400) + ph) % 1) * L; let i = 0; while (i < len.length - 1 && len[i] < d) i++;
      const d0 = i ? len[i - 1] : 0, t = (d - d0) / ((len[i] - d0) || 1), a = sp[i], b = sp[i + 1];
      ctx.fillStyle = 'rgba(255,196,107,0.95)'; ctx.beginPath(); ctx.arc(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 3, 0, 6.29); ctx.fill();
    }
  }
  return true;
}
function hullS(pts) { const P = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); const lo = [], up = []; for (const p of P) { while (lo.length > 1 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); } for (const p of P.reverse()) { while (up.length > 1 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); } return lo.slice(0, -1).concat(up.slice(0, -1)); }
// the stack items a component's tech names; whysFor (the hover card) keeps only items that say why they were taken
function matchStack(tech, stack, all) {
  const has = (hay, part) => new RegExp(`(^|[^A-Za-z0-9])${part.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}([^A-Za-z0-9]|$)`, 'i').test(hay);
  const out = []; for (const L of stack || []) for (const it of L.items) { if (!all && !it.why) continue; const ps = it.name.split(/\s*[,+]\s*|\s+\/\s+/).filter(Boolean); if (ps.some((q) => has(tech, q))) out.push(it); }
  return out;
}
export const whysFor = (tech, stack) => matchStack(tech, stack, false);
