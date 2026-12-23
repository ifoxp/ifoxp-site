// Places every project on its region's land so that labels never collide: tier-S landmarks first (their labels must fit
// at the overview scale), then everyone else (their labels must fit when the region is zoomed in). Deterministic.
import { W, H, REGIONS, hAt, ownerAt, blobAt, rng as rng0 } from './terrain.js';
import { DISTRICTS } from './districts.js';
import { RT, TERR } from './town.js';
// every project with a full write-up gets a territory: a disk where its town stands and no one else may stand
const TR = RT * TERR;
export const territories = [];
const circBox = (d, b) => { const cx = Math.max(b.x0, Math.min(d.x, b.x1)), cy = Math.max(b.y0, Math.min(d.y, b.y1)); return Math.hypot(d.x - cx, d.y - cy) < d.r; };

export const S0 = 0.33, S1 = 0.64;            // nominal overview / region scales (px per world unit) used for fitting
const MARK = 16;                             // marker clearance, px
export const GRID = 200;                     // survey squares
const COLS = 'АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩЮЯ';   // a wider sheet (added islands) continues the alphabet

export function gridRef(x, y) { return COLS[Math.min(COLS.length - 1, Math.floor(x / GRID))] + (Math.min(9, Math.floor(y / GRID)) + 1); }
// seeded randomness from a text (a project's or a group's id): the same id always gets the same place
function hashStr(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
function seeded(s) { let a = hashStr(s); return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const hash01 = (...a) => hashStr(a.join('|')) / 4294967296;
export const colName = (i) => COLS[i];

// label size estimates (px) from text length, close to what the CSS renders
function est0(p) {   // overview: S = title + proof, A = title only
  if (p.tier !== 'S') { const tw = p.title.length * 8.6; return { w: Math.min(250, tw) + 14, h: Math.ceil(tw / 250) * 20 + 10 }; }
  const tw = p.title.length * 9.8, tl = Math.ceil(tw / 290), pw = p.proof ? (p.proof.num.length * 9 + p.proof.label.length * 6.6) : 0, pl = Math.ceil(pw / 220);
  return { w: Math.min(290, Math.max(Math.min(tw, 290), Math.min(pw, 220))) + 14, h: tl * 22 + (pl ? 4 + pl * 16 : 0) + 10 };
}
const distLbl = (name) => ({ w: name.length * 9 + 30, h: 26 });
function est1(p) {   // zoomed region: title, one line, year
  const tw = p.title.length * (p.tier === 'S' ? 9.8 : 8.4), mw = p.tier === 'S' ? 290 : 250, tl = Math.ceil(tw / mw);
  const ll = Math.min(2, Math.ceil(p.short.length * 6.9 / 240));
  return { w: Math.min(mw, Math.max(tw, Math.min(p.short.length * 6.9, 240))) + 6, h: tl * (p.tier === 'S' ? 22 : 19) + 3 + ll * 17.5 + 3 + 13 + 6 };
}
const boxAt = (x, y, side, L, s) => {
  const w = L.w / s, h = L.h / s, gap = (MARK * 0.9) / s, top = y - 12 / s;
  return side > 0 ? { x0: x + gap, y0: top, x1: x + gap + w, y1: top + h } : { x0: x - gap - w, y0: top, x1: x - gap, y1: top + h };
};
const hit = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;

// opt.pins (data/pins.json): what is pinned comes back exactly where it was; opt.reserveAt(x, y): land no pinned
// parcel took (new projects on a pinned island go there). Without pins: the original layout, as it always was.
export function layout(groups, opt = {}) {
  const pins = opt.pins || null, PP = pins?.projects || {}, PG = pins?.groups || {};
  const placed0 = [], placed1 = [], points = [];
  // overview labels must stay over the sheet the overview shows: the land's bounding box
  let lx0 = W, lx1 = 0, ly0 = H, ly1 = 0;
  for (let y = 0; y < H; y += 10) for (let x = 0; x < W; x += 10) if (hAt(x, y) > 0) { lx0 = Math.min(lx0, x); lx1 = Math.max(lx1, x); ly0 = Math.min(ly0, y); ly1 = Math.max(ly1, y); }
  const regions = {};
  groups.forEach((g, gi) => { regions[g.id] = { ...REGIONS[gi], gi, label: null, box: null, districts: [] }; });
  const plateBox = (g, x, y) => { const w = (g.title.length * 19 + 60) / S0, h = 70 / S0; return { x0: x - w / 2, y0: y - h / 2, x1: x + w / 2, y1: y + h / 2 }; };
  const distBoxes = (name, x, y) => { const L = distLbl(name); return [{ x0: x - L.w / 2 / S0, y0: y - L.h / 2 / S0, x1: x + L.w / 2 / S0, y1: y + L.h / 2 / S0 }, { x0: x - L.w / 2 / S1, y0: y - L.h / 2 / S1, x1: x + L.w / 2 / S1, y1: y + L.h / 2 / S1 }]; };
  // 1. pinned groups and projects come back where they were, and take the room they took
  if (pins) groups.forEach((g, gi) => {
    const G = PG[g.id]; if (!G) return;
    regions[g.id].label = { x: G.label[0], y: G.label[1] }; const pb = plateBox(g, G.label[0], G.label[1]); placed0.push(pb); placed1.push(pb);
    for (const d of DISTRICTS[g.id] || []) { const q = G.districts?.[d.id]; if (!q) continue;
      const [b0, b1] = distBoxes(d.name, q[0], q[1]); placed0.push(b0); placed1.push(b1); regions[g.id].districts.push({ id: d.id, name: d.name, x: q[0], y: q[1], n: d.ids.length }); }
    for (const p of g.projects) { const q = PP[p.id]; if (!q) continue;
      p.x = q[0]; p.y = q[1]; p.side = q[2]; p.grid = gridRef(p.x, p.y);
      if (p.full) territories.push({ id: p.id, x: p.x, y: p.y, r: TR });
      placed1.push(boxAt(p.x, p.y, p.side, est1(p), S1)); if (p.tier === 'S' || p.tier === 'A') placed0.push(boxAt(p.x, p.y, p.side, est0(p), S0)); points.push([p.x, p.y]); }
  });
  // 2. groups with no pins (a new island, or no pins at all): laid out from scratch — the original algorithm, seeded by
  // the group's id when pins exist (so it does not depend on anything else)
  groups.forEach((g, gi) => {
    if (pins && PG[g.id]) return;
    const rng = pins ? seeded('group:' + g.id) : rng0;
    const R = REGIONS[gi];
    // candidate sites: land owned by this massif, away from the shore
    const cand = [], loose = [], sea = [];
    for (let y = 60; y < H - 60; y += 18) for (let x = 60; x < W - 60; x += 18) {
      const jx = x + (rng() - 0.5) * 12, jy = y + (rng() - 0.5) * 12;
      if (blobAt(jx, jy, gi) > 0.1 && ownerAt(jx, jy) === gi) sea.push([jx, jy]);
      if (ownerAt(jx, jy) !== gi || hAt(jx, jy) < 0.03) continue;
      loose.push([jx, jy]);
      if (hAt(jx, jy) < 0.07 || blobAt(jx, jy, gi) < 0.22) continue;
      if (hAt(jx + 40, jy) < 0.02 || hAt(jx - 40, jy) < 0.02 || hAt(jx, jy + 40) < 0.02 || hAt(jx, jy - 40) < 0.02) continue;
      cand.push([jx, jy]);
    }
    const ps = g.projects;   // already in rank order
    // the group's name plate first: the clearest spot near the north of the island, preferably over water
    {
      const w = (g.title.length * 19 + 60) / S0, h = 70 / S0; let best = null, bs = Infinity;
      for (const [x, y] of sea) {
        const box = { x0: x - w / 2, y0: y - h / 2, x1: x + w / 2, y1: y + h / 2 };
        if (box.x0 < 30 || box.x1 > W - 30 || box.y0 < 30 || box.y1 > H - 30) continue;
        if (placed0.some((o) => hit(o, box))) continue;
        let land = 0; for (let q = -2; q <= 2; q++) if (hAt(x + q * w / 5, y) > 0) land++;
        const sc = Math.min(Math.hypot((x - R.x) / R.rx, (y - R.y + R.ry * 0.7) / R.ry), Math.hypot((x - R.x) / R.rx, (y - R.y - R.ry * 0.8) / R.ry) + 0.15) + land * 0.4;
        if (sc < bs) { bs = sc; best = { x, y, box }; }
      }
      if (!best) best = { x: R.x, y: R.y - R.ry * 0.7, box: { x0: 0, y0: 0, x1: 0, y1: 0 } };
      regions[g.id].label = { x: best.x, y: best.y }; placed0.push(best.box); placed1.push(best.box);
    }
    // districts: the island is cut into angular sectors sized by how many projects each district holds;
    // a district's name sits at the heart of its sector and its projects gather round it
    const D = DISTRICTS[g.id] || [], dAnchor = new Map(), sectors = [];
    regions[g.id].districts = [];
    if (D.length) {
      const cells = loose.map(([x, y]) => [x, y, Math.atan2((y - R.y) / R.ry, (x - R.x) / R.rx)]).sort((a, b) => a[2] - b[2]);
      const tot = D.reduce((t, d) => t + Math.max(d.ids.length, 2.5), 0);
      let i0 = 0;
      D.forEach((d, di) => {
        const n = di === D.length - 1 ? cells.length - i0 : Math.round(cells.length * Math.max(d.ids.length, 2.5) / tot);
        const sec = cells.slice(i0, i0 + n); i0 += n;
        const inner = sec.filter(([x, y]) => blobAt(x, y, gi) > 0.42 && hAt(x, y) > 0.06); const src = inner.length > 8 ? inner : sec;
        const ax = src.reduce((t, c) => t + c[0], 0) / src.length, ay = src.reduce((t, c) => t + c[1], 0) / src.length;
        sectors.push({ d, src, sec, ax, ay });
        for (const id of d.ids) dAnchor.set(id, [ax, ay]);
      });
    }
    // district names: the clear spot nearest the sector's heart (after the landmarks, before everyone else)
    const placeDistricts = () => {
      for (const { d, src, sec, ax, ay } of sectors) {
        const L = distLbl(d.name); let best = null, bs = Infinity;
        for (const [x, y] of src.concat(sec)) {
          const b0 = { x0: x - L.w / 2 / S0, y0: y - L.h / 2 / S0, x1: x + L.w / 2 / S0, y1: y + L.h / 2 / S0 };
          const b1 = { x0: x - L.w / 2 / S1, y0: y - L.h / 2 / S1, x1: x + L.w / 2 / S1, y1: y + L.h / 2 / S1 };
          if (placed0.some((o) => hit(o, b0)) || placed1.some((o) => hit(o, b1))) continue;
          if (territories.some((d) => circBox(d, b1) || circBox(d, b0))) continue;
          if (points.some((q) => q[0] > b0.x0 - 8 / S0 && q[0] < b0.x1 + 8 / S0 && q[1] > b0.y0 - 8 / S0 && q[1] < b0.y1 + 8 / S0)) continue;
          const sc = Math.hypot(x - ax, y - ay); if (sc < bs) { bs = sc; best = { x, y, b0, b1 }; }
        }
        if (!best) continue;      // no room: the district has no name on the map (its projects still say it in the panel)
        placed0.push(best.b0); placed1.push(best.b1);
        regions[g.id].districts.push({ id: d.id, name: d.name, x: best.x, y: best.y, n: d.ids.length });
      }
    };
    const placeOne = (p, k) => {
      let best = null, bestScore = Infinity;
      const isS = p.tier === 'S' || (p.tier === 'A' && !relaxA), LBL0 = est0(p), LBL1 = est1(p), anc = dAnchor.get(p.id) || [R.x, R.y];
      for (const pool of [cand, loose]) { if (best) break; for (const [x, y] of pool) {
        for (const side of [1, -1]) {
          const b1 = boxAt(x, y, side, LBL1, S1);
          if (b1.x0 < 20 || b1.x1 > W - 20 || b1.y0 < 20 || b1.y1 > H - 20) continue;
          if (territories.some((d) => Math.hypot(x - d.x, y - d.y) < d.r + 16 / S1 || circBox(d, b1))) continue;
          if (p.full) {   // the town needs its whole disk: on land, empty of other sites and labels
            const d = { x, y, r: TR };
            if (points.some((q) => Math.hypot(q[0] - x, q[1] - y) < TR + 16 / S1)) continue;
            if (placed1.some((o) => circBox(d, o)) || placed0.some((o) => circBox(d, o))) continue;
            let wet = 0; for (let q = 0; q < 16; q++) { const a = q * 0.3927; if (hAt(x + Math.cos(a) * RT * 1.05, y + Math.sin(a) * RT * 1.05) < 0.02) wet++; if (q % 2 === 0 && hAt(x + Math.cos(a) * RT * 0.5, y + Math.sin(a) * RT * 0.5) < 0.02) wet += 2; }
            if (wet > 2) continue;
          }
          if (placed1.some((o) => hit(o, b1))) continue;
          let b0 = null;
          if (isS) { b0 = boxAt(x, y, side, LBL0, S0); if (territories.some((d) => circBox(d, b0))) continue; if (b0.x0 < lx0 + 10 || b0.x1 > lx1 - 10 || b0.y0 < ly0 || b0.y1 > ly1) continue;
            if (placed0.some((o) => hit(o, b0))) continue;
            const mg = 10 / S0; if (points.some((q) => q[0] > b0.x0 - mg && q[0] < b0.x1 + mg && q[1] > b0.y0 - mg && q[1] < b0.y1 + mg)) continue; }
          { const mg = 10 / S1; if (points.some((q) => q[0] > b1.x0 - mg && q[0] < b1.x1 + mg && q[1] > b1.y0 - mg && q[1] < b1.y1 + mg)) continue; }
          if (placed1.some((o) => x > o.x0 - 12 / S1 && x < o.x1 + 12 / S1 && y > o.y0 - 12 / S1 && y < o.y1 + 12 / S1)) continue;
          const m = MARK * 1.6 / S1; if (points.some((q) => Math.abs(q[0] - x) < m && Math.abs(q[1] - y) < m)) continue;
          if (isS) { const m0 = 30 / S0; if (points.some((q) => Math.abs(q[0] - x) < m0 && Math.abs(q[1] - y) < m0)) continue; }
          // overview dots must not sit under a landmark label either
          const mp = { x0: x - 6 / S0, y0: y - 6 / S0, x1: x + 6 / S0, y1: y + 6 / S0 };
          if (!isS && placed0.some((o) => hit(o, mp))) continue;
          // close to its district's name (the strongest closest); slight preference for labels to the right
          const d = Math.hypot(x - anc[0], y - anc[1]) / R.rx;
          const score = d * 3 + (side < 0 ? 0.06 : 0) + rng() * 0.04;
          if (score < bestScore) { bestScore = score; best = { x, y, side, b0, b1 }; }
        }
      } }
      if (!best && p.tier === 'A' && !relaxA) { relaxA = true; return placeOne(p, k); }
      if (!best) {   // crowded: take the site whose label overlaps the others least
        const area = (a, b2) => Math.max(0, Math.min(a.x1, b2.x1) - Math.max(a.x0, b2.x0)) * Math.max(0, Math.min(a.y1, b2.y1) - Math.max(a.y0, b2.y0));
        let bo = Infinity;
        for (const [x, y] of loose) for (const side of [1, -1]) {
          const m = (p.tier === 'S' ? 30 / S0 : MARK * 1.6 / S1); if (points.some((q) => Math.abs(q[0] - x) < m && Math.abs(q[1] - y) < m)) continue;
          const b1 = boxAt(x, y, side, LBL1, S1); if (b1.x0 < 20 || b1.x1 > W - 20) continue;
          if (territories.some((d) => Math.hypot(x - d.x, y - d.y) < d.r + 10 || (d.id !== p.id && circBox(d, b1)))) continue;
          const o = placed1.reduce((t, q) => t + area(q, b1), 0) + placed0.reduce((t, q) => t + area(q, { x0: x - 8 / S0, y0: y - 8 / S0, x1: x + 8 / S0, y1: y + 8 / S0 }), 0) * 4;
          if (o < bo) { bo = o; best = { x, y, side, b0: isS ? boxAt(x, y, side, LBL0, S0) : null, b1 }; }
        }
      }
      if (p.full) territories.push({ id: p.id, x: best.x, y: best.y, r: TR });
      p.x = best.x; p.y = best.y; p.side = best.side; p.grid = gridRef(best.x, best.y);
      placed1.push(best.b1); points.push([best.x, best.y]);
      if (best.b0) placed0.push(best.b0);
    };
    let relaxA = false;
    ps.forEach((p, k) => { if (p.full) placeOne(p, k); });   // territories first
    placeDistricts();
    ps.forEach((p, k) => { if (p.tier === 'S' && !p.full) placeOne(p, k); });
    // tier A: with an overview label if there is room for one; otherwise as an ordinary site
    ps.forEach((p, k) => { if (p.tier !== 'A' || p.full) return; relaxA = false; placeOne(p, k, true); });
    ps.forEach((p, k) => { if (p.tier !== 'S' && p.tier !== 'A' && !p.full) placeOne(p, k); });
    // region bounds for zooming: all its markers and their labels
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const p of ps) { const b = boxAt(p.x, p.y, p.side, est1(p), S1); x0 = Math.min(x0, b.x0, p.x - 30); y0 = Math.min(y0, b.y0); x1 = Math.max(x1, b.x1, p.x + 30); y1 = Math.max(y1, b.y1); }
    regions[g.id].box = { x0, y0, x1, y1 };
  });
  // 3. new projects on pinned islands: into the island's reserve, at a spot chosen by the project's id
  if (pins) groups.forEach((g, gi) => { if (!PG[g.id]) return;
    for (const p of g.projects.filter((q) => !PP[q.id]).sort((a, b) => (a.id < b.id ? -1 : 1))) placeNew(p, g, gi); });
  // the groups' bounds for zooming (all their markers and labels)
  for (const g of groups) { if (!pins || !PG[g.id]) continue;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const p of g.projects) { const b = boxAt(p.x, p.y, p.side, est1(p), S1); x0 = Math.min(x0, b.x0, p.x - 30); y0 = Math.min(y0, b.y0); x1 = Math.max(x1, b.x1, p.x + 30); y1 = Math.max(y1, b.y1); }
    regions[g.id].box = { x0, y0, x1, y1 }; }
  return regions;

  function placeNew(p, g, gi) {
    const R = REGIONS[gi], reserve = opt.reserveAt || (() => true);
    const d = (DISTRICTS[g.id] || []).find((q) => q.ids.includes(p.id)), dn = d && regions[g.id].districts.find((q) => q.id === d.id), anc = dn ? [dn.x, dn.y] : [R.x, R.y];
    const r0 = p.full ? TR : 70, LBL1 = est1(p);
    let best = null;
    for (const strict of [true, false]) {
      if (best) break;
      for (let y = 60; y < H - 60; y += 18) for (let x = 60; x < W - 60; x += 18) {
        if (ownerAt(x, y) !== gi || hAt(x, y) < 0.05 || !reserve(x, y)) continue;
        let n = 0, ok = 0; for (let v = -r0; v <= r0; v += 10) for (let u = -r0; u <= r0; u += 10) if (u * u + v * v <= r0 * r0) { n++; if (hAt(x + u, y + v) > 0.02 && reserve(x + u, y + v)) ok++; }
        const frac = ok / n; if (frac < (strict ? 0.6 : 0.15)) continue;
        if (points.some((q) => Math.hypot(q[0] - x, q[1] - y) < MARK * 1.6 / S1)) continue;
        if (territories.some((t) => Math.hypot(x - t.x, y - t.y) < t.r + 16 / S1)) continue;
        for (const side of [1, -1]) {
          const b1 = boxAt(x, y, side, LBL1, S1); if (b1.x0 < 20 || b1.x1 > W - 20 || b1.y0 < 20 || b1.y1 > H - 20) continue;
          if (strict && placed1.some((o) => hit(o, b1))) continue;
          const sc = Math.hypot(x - anc[0], y - anc[1]) / R.rx + (1 - frac) * 2 + hash01(p.id, x, y) * 0.6 + (side < 0 ? 0.05 : 0);
          if (!best || sc < best.sc) best = { x, y, side, b1, sc };
        }
      }
    }
    if (!best) best = { x: R.x, y: R.y, side: 1, b1: boxAt(R.x, R.y, 1, LBL1, S1) };   // no reserve left on this island
    p.x = best.x; p.y = best.y; p.side = best.side; p.grid = gridRef(p.x, p.y);
    if (p.full) territories.push({ id: p.id, x: p.x, y: p.y, r: TR });
    placed1.push(best.b1); points.push([p.x, p.y]);
  }
}
