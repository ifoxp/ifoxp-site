import { T } from './strings.js';
// A project's architecture drawn as a survey plan: layers are strata separated by dotted contour rules, components
// are boxed stations, links are numbered traverse legs (the numbers are explained in a list under the plan, so no
// label ever lies on a box or a line).
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function wrap(text, n) {
  const out = []; let line = '';
  for (const w of String(text).split(/\s+/)) {
    if (!line) line = w; else if ((line + ' ' + w).length <= n) line += ' ' + w; else { out.push(line); line = w; }
  }
  if (line) out.push(line);
  return out;
}

export function archSVG(arch, Wd = 560) {
  const layers = [];
  for (const n of arch.nodes) { let L = layers.find((l) => l.name === n.layer); if (!L) layers.push(L = { name: n.layer, nodes: [] }); L.nodes.push(n); }
  const pos = new Map(), boxes = [];
  const GAPX = 14, PADT = 22, ROWG = 14, BANDG = 40;
  let y = 6, svg = '';
  const bandRules = [];
  for (const L of layers) {
    const n = L.nodes.length, rows = [];
    const per = n <= 3 ? n : n === 4 ? 2 : 3;
    for (let k = 0; k < n; k += per) rows.push(L.nodes.slice(k, k + per));
    const top = y;
    y += PADT;
    for (const row of rows) {
      const bw = Math.min(200, (Wd - GAPX * (3 - 1)) / 3), total = row.length * bw + (row.length - 1) * GAPX;
      let x = (Wd - total) / 2, rh = 0;
      const items = row.map((nd) => {
        const lab = wrap(nd.label, 19), tech = wrap(nd.tech, 25);
        const h = 12 + lab.length * 18 + 4 + tech.length * 15 + 8;
        rh = Math.max(rh, h);
        const it = { nd, x, lab, tech, w: bw }; x += bw + GAPX; return it;
      });
      for (const it of items) {
        const b = { id: it.nd.id, x0: it.x, y0: y, x1: it.x + it.w, y1: y + rh, cx: it.x + it.w / 2, cy: y + rh / 2, it };
        pos.set(it.nd.id, b); boxes.push(b);
      }
      y += rh + ROWG;
    }
    y += BANDG - ROWG;
    bandRules.push({ name: L.name, top, bottom: y - BANDG / 2 });
  }
  const Hh = y - BANDG / 2 + 6;

  // edges, clipped to box borders
  const clip = (b, x, y2) => {   // from box centre towards (x, y2): point on the border
    const dx = x - b.cx, dy = y2 - b.cy, hw = (b.x1 - b.x0) / 2 + 3, hh = (b.y1 - b.y0) / 2 + 3;
    const t = Math.min(hw / Math.abs(dx || 1e-6), hh / Math.abs(dy || 1e-6));
    return [b.cx + dx * t, b.cy + dy * t];
  };
  const inBox = (x, y2) => boxes.some((b) => x > b.x0 - 11 && x < b.x1 + 11 && y2 > b.y0 - 11 && y2 < b.y1 + 11);
  const legs = [], badges = [];
  arch.edges.forEach((e, k) => {
    const a = pos.get(e.from), b = pos.get(e.to); if (!a || !b) return;
    // same box row: run along the bottom; otherwise a slight curve so parallel legs separate
    let p0, p1, c;
    if (Math.abs(a.cy - b.cy) < 4) {
      p0 = [a.cx, a.y1 + 2]; p1 = [b.cx, b.y1 + 2]; c = [(a.cx + b.cx) / 2, Math.max(a.y1, b.y1) + 26];
    } else {
      p0 = clip(a, b.cx, b.cy); p1 = clip(b, a.cx, a.cy);
      const mx = (p0[0] + p1[0]) / 2, my = (p0[1] + p1[1]) / 2, dx = p1[0] - p0[0], dy = p1[1] - p0[1], len = Math.hypot(dx, dy);
      const bend = (k % 2 ? 1 : -1) * Math.min(28, len * 0.12);
      c = [mx - dy / len * bend, my + dx / len * bend];
    }
    const q = (t) => [(1 - t) * (1 - t) * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0], (1 - t) * (1 - t) * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]];
    // arrowhead direction at the end
    const e1 = q(0.94), ang = Math.atan2(p1[1] - e1[1], p1[0] - e1[0]);
    const ah = `M${p1[0]} ${p1[1]} L${p1[0] - 7 * Math.cos(ang - 0.4)} ${p1[1] - 7 * Math.sin(ang - 0.4)} M${p1[0]} ${p1[1]} L${p1[0] - 7 * Math.cos(ang + 0.4)} ${p1[1] - 7 * Math.sin(ang + 0.4)}`;
    legs.push(`<path class="edge" data-e="${k}" data-from="${esc(e.from)}" data-to="${esc(e.to)}" d="M${p0[0].toFixed(1)} ${p0[1].toFixed(1)} Q${c[0].toFixed(1)} ${c[1].toFixed(1)} ${p1[0].toFixed(1)} ${p1[1].toFixed(1)} ${ah}"/>`);
    // badge: the clearest point along the leg
    let spot = q(0.5);
    for (const t of [0.5, 0.42, 0.58, 0.34, 0.66, 0.26, 0.74, 0.18, 0.82]) { const p = q(t);
      if (!inBox(p[0], p[1]) && !badges.some((o) => Math.hypot(o[0] - p[0], o[1] - p[1]) < 17)) { spot = p; break; } }
    badges.push(spot);
    legs.push(`<g class="ebadge" data-e="${k}"><circle cx="${spot[0].toFixed(1)}" cy="${spot[1].toFixed(1)}" r="8"/><text x="${spot[0].toFixed(1)}" y="${spot[1].toFixed(1)}">${k + 1}</text></g>`);
  });

  // strata rules + names
  bandRules.forEach((b, i) => {
    svg += `<text class="band-l" x="0" y="${b.top + 12}">${esc(b.name.toUpperCase())}</text>`;
    if (i < bandRules.length - 1) {
      let d = `M0 ${b.bottom}`; for (let x = 0; x <= Wd; x += 20) d += ` L${x} ${(b.bottom + Math.sin(x / 34 + i) * 2.2).toFixed(1)}`;
      svg += `<path class="band" d="${d}"/>`;
    }
  });
  let nodes = '';
  for (const b of boxes) {
    const { it } = b; let ty = b.y0 + 12;
    nodes += `<g class="n" data-n="${esc(b.id)}"><rect class="nbox" x="${b.x0}" y="${b.y0}" width="${b.x1 - b.x0}" height="${b.y1 - b.y0}"/>`;
    nodes += `<path d="M${b.x0 + 10} ${b.y0 - 0.5} l4 6 h-8z" fill="var(--bone)" opacity=".6"/>`;
    for (const l of it.lab) { ty += 15; nodes += `<text class="nlab" x="${b.x0 + 10}" y="${ty}">${esc(l)}</text>`; ty += 3; }
    ty += 2;
    for (const l of it.tech) { ty += 14; nodes += `<text class="ntech" x="${b.x0 + 10}" y="${ty}">${esc(l)}</text>`; ty += 1; }
    nodes += '</g>';
  }
  const label = (id) => arch.nodes.find((n) => n.id === id)?.label || id;
  const list = arch.edges.map((e, k) => `<li data-e="${k}"><span class="b">${k + 1}</span>${esc(label(e.from))} → ${esc(label(e.to))}${e.label ? ` <em>· ${esc(e.label)}</em>` : ''}</li>`).join('');
  return { svg: `<svg viewBox="-2 0 ${Wd + 4} ${Hh}" role="img" aria-label="${T.archLabel}">${svg}${legs.join('')}${nodes}</svg>`, list: `<ol class="edges">${list}</ol>` };
}
