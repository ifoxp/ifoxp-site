// Draws the engraved survey sheet on a 2D canvas. The base sheet is cached and only redrawn when the view changes;
// the loupe is drawn on top every pointer frame: inside it the land is magnified (contours bulge around the cursor)
// and the next level of detail appears (half-interval contours, full hachures, a finer grid).
import { W, H, contours, borders, hachures, summits, rose, soundings, seaHatch, fields, forest, powerline, reliefCanvas, maxH, STEP } from './terrain.js';
import { GRID, colName } from './layout.js';
import { LANG } from './lang.js';
import { drawTown, drawPackets } from './town.js';

// software canvas when the GPU is emulated (headless SwiftShader) or asked for with ?soft
// in a worker (OffscreenCanvas) buffers are OffscreenCanvases; on the page, ordinary canvases
const mkCanvas = () => (typeof document !== 'undefined' ? document.createElement('canvas') : new OffscreenCanvas(1, 1));
export const SOFT = /[?&]soft/.test(location.search) || /SwiftShader/i.test((() => { try { if (typeof document === 'undefined') return ''; const g = mkCanvas().getContext('webgl'); const e = g && g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : ''; } catch { return ''; } })());
const INK = '188,211,230', BONE = '236,230,218', RUNE = '143,208,255', GOLD = '255,196,107';
const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// world-space Path2D caches: contours per 400-unit tile and thinning step, hachures per bucket and band
function tilePaths(C, step) {
  C.tp ||= {}; if (C.tp[step]) return C.tp[step];
  const T = 400, map = new Map();
  for (const ch of C.chunks) {
    const key = Math.floor(ch.x0 / T) + ',' + Math.floor(ch.y0 / T); let t = map.get(key);
    if (!t) map.set(key, (t = { path: new Path2D(), x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity }));
    const pts = ch.pts, n = pts.length / 2; t.x0 = Math.min(t.x0, ch.x0); t.y0 = Math.min(t.y0, ch.y0); t.x1 = Math.max(t.x1, ch.x1); t.y1 = Math.max(t.y1, ch.y1);
    let px = pts[0], py = pts[1]; t.path.moveTo(px, py);
    for (let k = step; k < n; k += step) { const x = pts[k * 2], y = pts[k * 2 + 1]; t.path.quadraticCurveTo(px, py, (px + x) / 2, (py + y) / 2); px = x; py = y; }
    t.path.quadraticCurveTo(px, py, pts[(n - 1) * 2], pts[(n - 1) * 2 + 1]);
  }
  return (C.tp[step] = [...map.values()]);
}
function cached(o, key, build) { o.pc ||= {}; let P = o.pc[key]; if (!P) { P = new Path2D(); build(P); o.pc[key] = P; } return P; }
const listCache = new WeakMap();
function cachedList(arr, key, build) { let c = listCache.get(arr); if (!c) listCache.set(arr, (c = {})); if (!c[key]) { const P = new Path2D(); build(P); c[key] = P; } return c[key]; }
function pathPoly(P, pts, step) { const n = pts.length / 2; let px = pts[0], py = pts[1]; P.moveTo(px, py);
  for (let k = step; k < n; k += step) { const x = pts[k * 2], y = pts[k * 2 + 1]; P.quadraticCurveTo(px, py, (px + x) / 2, (py + y) / 2); px = x; py = y; }
  P.quadraticCurveTo(px, py, pts[(n - 1) * 2], pts[(n - 1) * 2 + 1]); }
function hachPath(b, band) {
  b.hp ||= []; if (b.hp[band]) return b.hp[band];
  const P = new Path2D(), D = b.data;
  for (let k = 0; k < D.length; k += 5) { const a = D[k + 4]; if ((a < 0.34 ? 0 : a < 0.67 ? 1 : 2) !== band) continue; P.moveTo(D[k], D[k + 1]); P.lineTo(D[k] + D[k + 2], D[k + 1] + D[k + 3]); }
  return (b.hp[band] = P);
}

export class MapRenderer {
  constructor(canvas) {
    this.c = canvas; this.ctx = canvas.getContext('2d', { alpha: false, willReadFrequently: SOFT });
    this.base = mkCanvas(); this.bctx = this.base.getContext('2d', { alpha: false, willReadFrequently: SOFT });
    this.ink = mkCanvas(); this.ictx = this.ink.getContext('2d', { willReadFrequently: SOFT });   // linework, erased softly under labels
    this.relief = reliefCanvas();
    this.dpr = 1; this.w = 0; this.h = 0; this.dirty = true; this.M = 256;   // overscan (css px) round the view: room to pan on the last painting while the next one is made this.snap = null;
    // a half-resolution draft pair, painted while the map moves and a full repaint would stall a frame
    this.dBase = mkCanvas(); this.dbctx = this.dBase.getContext('2d', { alpha: false });
    this.dInk = mkCanvas(); this.dictx = this.dInk.getContext('2d');
    this.dBase2 = mkCanvas(); this.dbctx2 = this.dBase2.getContext('2d', { alpha: false });
    // a second full-resolution buffer: the full-quality repaint is drawn into it in bands over a few frames, then swapped in
    this.bBase = mkCanvas(); this.bbctx = this.bBase.getContext('2d', { alpha: false }); this.prog = null;   // M: overscan (css px) painted round the view
  }
  resize(w, h, dpr) {
    this.dpr = dpr || Math.min(2, (typeof devicePixelRatio !== 'undefined' && devicePixelRatio) || 1); this.w = w; this.h = h;
    this.c.width = Math.round(w * this.dpr); this.c.height = Math.round(h * this.dpr);
    for (const c of [this.base, this.ink, this.bBase]) { c.width = Math.round((w + 2 * this.M) * this.dpr); c.height = Math.round((h + 2 * this.M) * this.dpr); }
    for (const c of [this.dBase, this.dInk, this.dBase2]) { c.width = Math.round((w + 2 * this.M) * this.dpr * 0.5); c.height = Math.round((h + 2 * this.M) * this.dpr * 0.5); }
    this.snap = null;
    if (this.c.style) { this.c.style.width = w + 'px'; this.c.style.height = h + 'px'; } this.dirty = true;
  }

  // st: { cx, cy, s, ox, oy, area:{x,y,w,h}, lens:{x,y,r}|null, route:[[x,y]...]|null, sel:{x,y}|null, moving }
  // While the map moves, the last full painting (with its overscan) is only transformed — the contours are not traced
  // again every frame; a full repaint happens when the motion ends or the snapshot no longer covers the view.
  frame(st) {
    const d = this.dpr, M = this.M;
    const place = (sn) => { const k = st.s / sn.s, f = (d / sn.d) * k, tx = d * ((sn.cx - st.cx) * st.s + st.ox - (M + sn.ox) * k), ty = d * ((sn.cy - st.cy) * st.s + st.oy - (M + sn.oy) * k);
      return { k, f, tx, ty, covers: k > (sn.draft ? 0.6 : 0.72) && k < (sn.draft ? 1.8 : 1.45) && tx <= 1 && ty <= 1 && tx + sn.cv.width * f >= this.c.width - 1 && ty + sn.cv.height * f >= this.c.height - 1 }; };
    let sn = this.snap, pl = sn && place(sn), more = false;
    const same = (a) => a && a.cx === st.cx && a.cy === st.cy && a.s === st.s && a.ox === st.ox && a.oy === st.oy;
    const pan = st.moving && !st.zooming && sn && (st.intro ?? 1) >= 1;
    if (pan) {   // panning: never a half-resolution draft. The full painting has a wide margin; a new one (full resolution, in
      // three bands, centred a little ahead of the motion) starts when the view has used ~40 % of the margin
      const lv = this.lastV || st; this.lastV = { cx: st.cx, cy: st.cy };
      const drift = Math.max(Math.abs((sn.cx - st.cx) * st.s), Math.abs((sn.cy - st.cy) * st.s));
      if ((!this.prog || this.prog.draft) && (sn.draft || drift > M * 0.4 || !pl.covers)) {
        const ahead = { ...st, cx: st.cx + (st.cx - lv.cx) * 4, cy: st.cy + (st.cy - lv.cy) * 4 };
        this.prog = { st: ahead, i: 0, n: 3, draft: false, cv: sn.cv === this.base ? this.bBase : this.base };
      }
      this.dirty = false;
      if (this.prog) { const P2 = this.prog; this.paintBase(P2.st, false, P2); if (++P2.i >= P2.n) { this.prog = null; sn = this.snap; pl = place(sn); } else more = true; }
    } else if (this.dirty || (sn && sn.draft && !st.moving) || this.prog) {
      this.lastV = null;
      if (st.moving && pl && pl.covers && !(this.prog && this.prog.draft)) { /* keep transforming the last painting */ }
      else if (!sn || (st.intro ?? 1) < 1) { this.prog = null; this.paintBase(st, st.moving); this.dirty = false; sn = this.snap; pl = place(sn); }
      else {
        // a new painting arrives in three bands, one per frame, while the last one stays on screen (transformed):
        // a half-resolution draft while the map moves, the full quality once it rests
        const draft = !!st.moving, P0 = this.prog;
        if (!P0 || P0.draft !== draft || (!draft && (!same(P0.st) || (this.dirty && P0.i > 0)))) {
          const cv = draft ? (sn.cv === this.dBase ? this.dBase2 : this.dBase) : (sn.cv === this.base ? this.bBase : this.base);
          this.prog = { st: { ...st }, i: 0, n: 3, draft, cv };
        }
        this.dirty = false;
        const P2 = this.prog; this.paintBase(P2.st, P2.draft, P2);
        if (++P2.i >= P2.n) { this.prog = null; sn = this.snap; pl = place(sn); } else more = true;
      }
    }
    const ctx = this.ctx;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (pl.f !== 1 || !pl.covers) { ctx.fillStyle = '#060a11'; ctx.fillRect(0, 0, this.c.width, this.c.height); }
    ctx.setTransform(pl.f, 0, 0, pl.f, pl.tx, pl.ty); ctx.drawImage(sn.cv, 0, 0); ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (st.lens) this.paintLens(ctx, st);
    if (st.towns && st.townHot) { const { cx, cy, s, ox, oy } = st, d = this.dpr; ctx.setTransform(d, 0, 0, d, 0, 0);
      const P = (x, y, out) => { out[0] = (x - cx) * s + ox; out[1] = (y - cy) * s + oy; };
      for (const T of st.towns.values()) drawPackets(ctx, T, st.townHot, P, st.now || performance.now()); }
    return more;
  }

  paintBase(st, draft, band) {
    const M = this.M, sh = (b) => [b[0] + M, b[1] + M, b[2] + M, b[3] + M];
    const keep = [this.base, this.bctx, this.ink, this.ictx, this.dpr];
    const ctxOf = (cv) => cv === this.dBase ? this.dbctx : cv === this.dBase2 ? this.dbctx2 : cv === this.bBase ? this.bbctx : keep[1];
    if (draft) { this.base = band ? band.cv : this.dBase; this.bctx = ctxOf(this.base); this.ink = this.dInk; this.ictx = this.dictx; this.dpr = this.dpr * 0.5; }
    else if (band) { this.base = band.cv; this.bctx = ctxOf(band.cv); }
    const st2 = { ...st, draft: !!draft, ox: st.ox + M, oy: st.oy + M, area: { ...st.area, x: st.area.x + M, y: st.area.y + M }, knock: (st.knock || []).map(sh) };
    if (band) { const hh = (this.h + 2 * M) / band.n, y0 = Math.floor(hh * band.i * this.dpr) - 2, y1 = Math.ceil(hh * (band.i + 1) * this.dpr) + 2;
      for (const c of [this.bctx, this.ictx]) { c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.beginPath(); c.rect(0, y0, c.canvas.width, y1 - y0); c.clip(); } }
    const w0 = this.w, h0 = this.h; this.w += 2 * M; this.h += 2 * M;
    const t0 = performance.now();
    const cv = this.base, dd = this.dpr;
    try { this.paint(this.bctx, st2, null); } finally { if (band) { this.bctx.restore(); this.ictx.restore(); } this.w = w0; this.h = h0; [this.base, this.bctx, this.ink, this.ictx, this.dpr] = keep; }
    const pf = globalThis.__perf; this.painted = (this.painted || 0) + 1; if (pf) (pf.paints ||= []).push(Math.round(performance.now() - t0));
    if (band && band.i < band.n - 1) return;
    if (band && !draft) { if (cv === this.bBase) { [this.base, this.bBase] = [this.bBase, this.base]; [this.bctx, this.bbctx] = [this.bbctx, this.bctx]; } }
    this.snap = { cx: st.cx, cy: st.cy, s: st.s, ox: st.ox, oy: st.oy, cv, d: dd, draft: !!draft };
  }

  // ---- one full drawing of the sheet; warp = optional screen-space distortion (the loupe) ----
  paint(G, st, lens) {
    const { cx, cy, s, ox, oy } = st, d = this.dpr;
    let ctx = G;
    const fine = !!lens;
    ctx.setTransform(d, 0, 0, d, 0, 0);
    // world rect visible (with margin), for culling
    const vx0 = cx - (ox + 40) / s - 40, vx1 = cx + (this.w - ox + 40) / s + 40;
    const vy0 = cy - (oy + 40) / s - 40, vy1 = cy + (this.h - oy + 40) / s + 40;
    let cul = (c) => c.x1 >= vx0 && c.x0 <= vx1 && c.y1 >= vy0 && c.y0 <= vy1;
    let tx = (x) => (x - cx) * s + ox, ty = (y) => (y - cy) * s + oy;
    let P = (x, y, out) => { out[0] = (x - cx) * s + ox; out[1] = (y - cy) * s + oy; };
    if (lens) {
      const { x: lx, y: ly, r } = lens, M = 1.42;
      const wx0 = cx + (lx - r - ox) / s, wx1 = cx + (lx + r - ox) / s, wy0 = cy + (ly - r - oy) / s, wy1 = cy + (ly + r - oy) / s;
      cul = (c) => c.x1 >= wx0 && c.x0 <= wx1 && c.y1 >= wy0 && c.y0 <= wy1;
      // magnify: a point at radius q (in the unwarped sheet) is drawn at q*(M-(M-1)u^2), u=q/r; the rim stays put
      P = (x, y, out) => {
        let X = (x - cx) * s + ox - lx, Y = (y - cy) * s + oy - ly; const q2 = (X * X + Y * Y) / (r * r);
        if (q2 < 1) { const m = M - (M - 1) * q2; X *= m; Y *= m; }
        out[0] = X + lx; out[1] = Y + ly;
      };
    }
    const p = [0, 0];

    // ground: the lit relief, then a cold light falling on the sheet from above
    ctx.fillStyle = '#060a11'; ctx.fillRect(0, 0, this.w, this.h);
    ctx.save();
    if (lens) { const M = 1.42, k = M; ctx.translate(lens.x, lens.y); ctx.scale(k * 0.94, k * 0.94); ctx.translate(-lens.x, -lens.y); }
    ctx.imageSmoothingEnabled = true; ctx.globalAlpha = 1;
    ctx.drawImage(this.relief, tx(0), ty(0), W * s, H * s);
    ctx.restore();
    if (!lens) {
      const A = st.area, lx = A.x + A.w * 0.42, ly = A.y - A.h * 0.25;
      if (!st.tile) {   // the light and the vignette belong to the view, not to a ground tile (tiles would band)
      let g = ctx.createRadialGradient(lx, ly, 0, lx, ly, A.h * 1.35);
      g.addColorStop(0, 'rgba(206,224,240,0.16)'); g.addColorStop(0.45, 'rgba(188,211,230,0.06)'); g.addColorStop(1, 'rgba(188,211,230,0)');
      ctx.fillStyle = g; ctx.fillRect(0, 0, this.w, this.h);
      const mx = A.x + A.w / 2, my = A.y + A.h / 2;
      g = ctx.createRadialGradient(mx, my, Math.min(A.w, A.h) * 0.45, mx, my, Math.hypot(A.w, A.h) * 0.62);
      g.addColorStop(0, 'rgba(3,5,9,0)'); g.addColorStop(1, 'rgba(3,5,9,0.5)');
      ctx.fillStyle = g; ctx.fillRect(0, 0, this.w, this.h);
      }
      // the linework goes onto its own transparent layer
      ctx = this.ictx; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, this.ink.width, this.ink.height); ctx.setTransform(d, 0, 0, d, 0, 0);
    }

    // survey grid
    const gStep = fine ? GRID / 4 : GRID;
    ctx.lineWidth = 1;
    ctx.strokeStyle = `rgba(${INK},${fine ? 0.08 : 0.075})`;
    ctx.setLineDash(fine ? [1, 3] : []);
    if (!lens) {   // the survey grid as one cached world-space path over the sheet and its margins
      ctx.save(); ctx.setTransform(d * s, 0, 0, d * s, d * (ox - cx * s), d * (oy - cy * s)); ctx.lineWidth = 1 / s;
      ctx.stroke(cachedList(contours, 'grid', (P2) => { for (let x = -2000; x <= W + 2000; x += GRID) { P2.moveTo(x, -2000); P2.lineTo(x, H + 2000); } for (let y = -2000; y <= H + 2000; y += GRID) { P2.moveTo(-2000, y); P2.lineTo(W + 2000, y); } }));
      ctx.restore();
    } else ctx.beginPath();
    if (lens) for (let x = Math.ceil(vx0 / gStep) * gStep; x <= vx1; x += gStep) {
      const n = 24;
      for (let k = 0; k <= n; k++) { const y = vy0 + (vy1 - vy0) * k / n; P(x, y, p); k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }
    }
    if (lens) for (let y = Math.ceil(vy0 / gStep) * gStep; y <= vy1; y += gStep) {
      const n = 24;
      for (let k = 0; k <= n; k++) { const x = vx0 + (vx1 - vx0) * k / n; P(x, y, p); k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }
    }
    if (lens) ctx.stroke(); ctx.setLineDash([]);

    // rhumb lines from the compass rose, across the whole sheet
    {
      P(rose.x, rose.y, p); const rx = p[0], ry = p[1];
      ctx.lineWidth = 0.7;
      if (!lens) {   // two cached ray bundles in world space (the 8 main bearings, and the rest)
        ctx.save(); ctx.setTransform(d * s, 0, 0, d * s, d * (ox - cx * s), d * (oy - cy * s)); ctx.lineWidth = 0.7 / s;
        for (const main of [true, false]) { ctx.strokeStyle = main ? `rgba(${BONE},0.11)` : `rgba(${INK},0.05)`;
          ctx.stroke(cachedList(rose, main ? 'rm' : 'rx', (P2) => { for (let k = 0; k < 32; k++) { if ((k % 4 === 0) !== main) continue; const a = (k / 32) * Math.PI * 2;
            P2.moveTo(rose.x + Math.cos(a) * rose.r * 1.05, rose.y + Math.sin(a) * rose.r * 1.05); P2.lineTo(rose.x + Math.cos(a) * (rose.r * 1.05 + 4000), rose.y + Math.sin(a) * (rose.r * 1.05 + 4000)); } })); }
        ctx.restore();
      }
      if (lens) for (let k = 0; k < 32; k++) {
        const a = (k / 32) * Math.PI * 2, far = 4000;
        ctx.strokeStyle = `rgba(${k % 4 === 0 ? BONE : INK},${k % 4 === 0 ? 0.11 : 0.05})`;
        ctx.beginPath();
        const n = 40; for (let q = 0; q <= n; q++) { const t = rose.r * 1.05 + (far * q) / n; P(rose.x + Math.cos(a) * t, rose.y + Math.sin(a) * t, p); q ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }
        ctx.stroke();
      }
    }

    // contours
    const minorA = fine ? 0.38 : 0.13 + 0.12 * sstep(0.3, 1.0, s);
    const fineA = fine ? 0.2 : 0.1 * sstep(1.1, 2.2, s);
    const I = st.intro ?? 1, topK = maxH / STEP;
    for (const C of contours) {
      let a, w, col = INK;
      // first load: the sheet engraves itself, sea lines first, then each contour from the shore up to the peaks
      const reveal = I >= 1 ? 1 : C.kind === 'water' ? sstep(0, 0.25, I - C.k * 0.02) : sstep(0, 0.18, I - 0.12 - (C.k / topK) * 0.55);
      if (reveal <= 0) continue;
      switch (C.kind) {
        case 'coast': a = 0.8; w = 0.95; col = BONE; break;
        case 'major': a = fine ? 0.66 : 0.4 + 0.12 * sstep(0.4, 1.0, s); w = 1.0; break;
        case 'minor': a = minorA; w = 0.7; break;
        case 'fine': a = fineA; w = 0.55; break;
        case 'water': a = (fine ? 0.24 : 0.13) * (1 - C.k * 0.17); w = 0.6; break;
      }
      a *= reveal;
      if (a < 0.015) continue;
      ctx.strokeStyle = `rgba(${col},${a})`;
      if (!lens) {   // cached world-space paths per 400-unit tile: no per-point JS work, the canvas transforms them
        const step = s < 0.5 ? 2 : 1, tiles = tilePaths(C, step);
        ctx.save(); ctx.setTransform(d * s, 0, 0, d * s, d * (ox - cx * s), d * (oy - cy * s)); ctx.lineWidth = w / s;
        for (const t of tiles) if (t.x1 >= vx0 && t.x0 <= vx1 && t.y1 >= vy0 && t.y0 <= vy1) ctx.stroke(t.path);
        ctx.restore();
      } else {
        ctx.lineWidth = w; ctx.beginPath();
        for (const ch of C.chunks) if (cul(ch)) this.poly(ctx, ch.pts, P, p, s);
        ctx.stroke();
      }
    }
    // the shore: fine horizontal rules in the shallows, closer and brighter at the water's edge (the engraver's sea)
    {
      const every = s < 0.5 ? 2 : 1;
      ctx.lineWidth = 0.6;
      for (const band of [0, 1]) {
        ctx.strokeStyle = `rgba(${INK},${(band ? 0.07 : 0.17) * (fine ? 1.6 : 1) * sstep(0, 0.3, I)})`;
        if (!lens) { ctx.save(); ctx.setTransform(d * s, 0, 0, d * s, d * (ox - cx * s), d * (oy - cy * s)); ctx.lineWidth = 0.6 / s;
          for (const b of seaHatch) { if (b.x0 + GRID + 200 < vx0 || b.x0 > vx1 || b.y0 + GRID < vy0 || b.y0 > vy1) continue; ctx.stroke(cached(b, 'sh' + band + every, (P2) => { const D = b.data;
            for (let k = 0; k < D.length; k += 4) { if (D[k + 3] !== band || (D[k + 2] / 7) % every !== 0) continue; P2.moveTo(D[k], D[k + 2]); P2.lineTo(D[k + 1], D[k + 2]); } })); }
          ctx.restore(); continue; }
        ctx.beginPath();
        for (const b of seaHatch) {
          if (b.x0 + GRID + 200 < vx0 || b.x0 > vx1 || b.y0 + GRID < vy0 || b.y0 > vy1) continue;
          const D = b.data;
          for (let k = 0; k < D.length; k += 4) {
            if (D[k + 3] !== band || (D[k + 2] / 7) % every !== 0) continue;
            P(D[k], D[k + 2], p); ctx.moveTo(p[0], p[1]); P(D[k + 1], D[k + 2], p); ctx.lineTo(p[0], p[1]);
          }
        }
        ctx.stroke();
      }
    }

    // Kness: field boundaries of a surveyed estate
    const inView = (b) => !(b.x0 + GRID < vx0 || b.x0 > vx1 || b.y0 + GRID < vy0 || b.y0 > vy1) && (!lens || cul({ x0: b.x0, y0: b.y0, x1: b.x0 + GRID, y1: b.y0 + GRID }));
    ctx.strokeStyle = `rgba(${BONE},${(fine ? 0.3 : 0.12 + 0.08 * sstep(0.4, 1, s)) * sstep(0.5, 1, I)})`; ctx.lineWidth = 0.6;
    if (!lens) { ctx.save(); ctx.setTransform(d * s, 0, 0, d * s, d * (ox - cx * s), d * (oy - cy * s)); ctx.lineWidth = 0.6 / s;
      for (const b of fields) if (inView(b)) ctx.stroke(cached(b, 'f', (P2) => { const D = b.data; for (let k = 0; k < D.length; k += 4) { P2.moveTo(D[k], D[k + 1]); P2.lineTo(D[k + 2], D[k + 3]); } }));
      ctx.restore(); } else ctx.beginPath();
    if (lens) for (const b of fields) { if (!inView(b)) continue; const D = b.data;
      for (let k = 0; k < D.length; k += 4) { P(D[k], D[k + 1], p); ctx.moveTo(p[0], p[1]); P(D[k + 2], D[k + 3], p); ctx.lineTo(p[0], p[1]); } }
    if (lens) ctx.stroke();
    // games: tree marks — a small crown on a stem, denser in patches
    {
      const r = Math.max(1.2, Math.min(2.6, 3.4 * s)) * (fine ? 1.3 : 1);
      ctx.strokeStyle = `rgba(${INK},${(fine ? 0.55 : 0.3) * sstep(0.5, 1, I)})`; ctx.lineWidth = 0.7;
      if (!lens) { const band = Math.round(Math.log2(s) * 6), sq = 2 ** (band / 6), rq = Math.max(1.2, Math.min(2.6, 3.4 * sq)) / sq, stem = sq > 0.5;
        ctx.save(); ctx.setTransform(d * s, 0, 0, d * s, d * (ox - cx * s), d * (oy - cy * s)); ctx.lineWidth = 0.7 / s;
        for (const b of forest) if (inView(b)) ctx.stroke(cached(b, 'fo' + band, (P2) => { const D = b.data; for (let k = 0; k < D.length; k += 2) { const x = D[k], y = D[k + 1];
          P2.moveTo(x + rq, y - rq); P2.arc(x, y - rq, rq, 0, Math.PI * 2); if (stem) { P2.moveTo(x, y); P2.lineTo(x, y + rq * 0.9); } } }));
        ctx.restore(); }
      else ctx.beginPath();
      if (lens) for (const b of forest) { if (!inView(b)) continue; const D = b.data;
        for (let k = 0; k < D.length; k += 2) { P(D[k], D[k + 1], p); ctx.moveTo(p[0] + r, p[1] - r); ctx.arc(p[0], p[1] - r, r, 0, Math.PI * 2);
          if (s > 0.5 || fine) { ctx.moveTo(p[0], p[1]); ctx.lineTo(p[0], p[1] + r * 0.9); } } }
      if (lens) ctx.stroke();
    }

    // hachures
    const hA = (fine ? 0.6 : 0.2 + 0.18 * sstep(0.35, 1.0, s)) * sstep(0.6, 1, I);
    const hs = 1;
    ctx.lineWidth = fine ? 0.9 : 0.75;
    if (!lens && hA > 0.005) for (let band = 0; band < 3; band++) {   // cached world-space paths, one per bucket and band
      ctx.strokeStyle = `rgba(${INK},${hA * (0.35 + band * 0.32)})`;
      ctx.save(); ctx.setTransform(d * s, 0, 0, d * s, d * (ox - cx * s), d * (oy - cy * s)); ctx.lineWidth = ctx.lineWidth / s;
      for (const b of hachures) { if (b.x0 + GRID < vx0 || b.x0 > vx1 || b.y0 + GRID < vy0 || b.y0 > vy1) continue; ctx.stroke(hachPath(b, band)); }
      ctx.restore();
    }
    if (lens) for (let band = 0; band < 3; band++) {          // three alpha bands keep the stroke count to 3 calls
      ctx.strokeStyle = `rgba(${INK},${hA * (0.35 + band * 0.32)})`; ctx.beginPath();
      for (const b of hachures) {
        if (b.x0 + GRID < (lens ? vx0 : vx0) || b.x0 > vx1 || b.y0 + GRID < vy0 || b.y0 > vy1) continue;
        if (lens && !cul({ x0: b.x0, y0: b.y0, x1: b.x0 + GRID, y1: b.y0 + GRID })) continue;
        const D = b.data;
        for (let k = 0; k < D.length; k += 5) {
          const a = D[k + 4]; if ((a < 0.34 ? 0 : a < 0.67 ? 1 : 2) !== band) continue;
          P(D[k], D[k + 1], p); ctx.moveTo(p[0], p[1]); P(D[k] + D[k + 2] * hs, D[k + 1] + D[k + 3] * hs, p); ctx.lineTo(p[0], p[1]);
        }
      }
      ctx.stroke();
    }

    // soundings: tiny depth figures in the sea, only when close
    if ((s > 0.55 || fine) && !st.draft) {   // depth figures: not in the moving draft
      ctx.font = `italic 500 ${fine ? 12 : 11}px Cormorant, Georgia, serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillStyle = `rgba(${RUNE},${fine ? 0.6 : 0.32 * sstep(0.55, 0.8, s)})`;
      for (const q of soundings) { if (!cul({ x0: q.x, y0: q.y, x1: q.x, y1: q.y })) continue; P(q.x, q.y, p); ctx.fillText(String(q.d), p[0], p[1]); }
    }

    // the compass rose
    {
      P(rose.x, rose.y, p); const cx0 = p[0], cy0 = p[1], R = rose.r * s * (lens ? 1.3 : 1);
      if (R > 14) {
        ctx.lineWidth = 1; ctx.strokeStyle = `rgba(${BONE},0.55)`;
        ctx.beginPath(); ctx.arc(cx0, cy0, R, 0, Math.PI * 2); ctx.stroke();
        ctx.strokeStyle = `rgba(${BONE},0.3)`; ctx.beginPath(); ctx.arc(cx0, cy0, R * 0.93, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath();
        for (let k = 0; k < 64; k++) { const a = (k / 64) * Math.PI * 2, r0 = R * (k % 8 === 0 ? 0.86 : 0.9);
          ctx.moveTo(cx0 + Math.cos(a) * r0, cy0 + Math.sin(a) * r0); ctx.lineTo(cx0 + Math.cos(a) * R * 0.93, cy0 + Math.sin(a) * R * 0.93); }
        ctx.stroke();
        // the star: minor points, then intercardinals, then cardinals; each point half lit, half in shadow, as engraved
        for (const [n, len, w, off] of [[8, 0.42, 0.07, Math.PI / 8], [4, 0.6, 0.1, Math.PI / 4], [4, 0.95, 0.13, 0]]) {
          for (let k = 0; k < n; k++) {
            const a = (k / n) * Math.PI * 2 + off - Math.PI / 2, tipx = cx0 + Math.cos(a) * R * len, tipy = cy0 + Math.sin(a) * R * len;
            const lx = cx0 + Math.cos(a - Math.PI / 2) * R * w, ly = cy0 + Math.sin(a - Math.PI / 2) * R * w;
            const rx2 = cx0 + Math.cos(a + Math.PI / 2) * R * w, ry2 = cy0 + Math.sin(a + Math.PI / 2) * R * w;
            ctx.lineWidth = 0.8; ctx.strokeStyle = `rgba(${BONE},0.7)`;
            ctx.fillStyle = '#070b11'; ctx.beginPath(); ctx.moveTo(lx, ly); ctx.lineTo(tipx, tipy); ctx.lineTo(rx2, ry2); ctx.closePath(); ctx.fill(); ctx.stroke();
            ctx.fillStyle = `rgba(${BONE},0.7)`; ctx.beginPath(); ctx.moveTo(cx0, cy0); ctx.lineTo(lx, ly); ctx.lineTo(tipx, tipy); ctx.closePath(); ctx.fill();
          }
        }
        ctx.fillStyle = '#070b11'; ctx.beginPath(); ctx.arc(cx0, cy0, R * 0.05, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        ctx.fillStyle = `rgba(${BONE},0.8)`; ctx.font = `600 ${Math.max(10, R * 0.2)}px "Alegreya SC", serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(LANG === 'en' ? 'N' : 'Пн', cx0, cy0 - R * 1.13);
      }
    }

    // Kness: the power line on its pylons; roads between the projects (double ruled lines)
    {
      ctx.strokeStyle = `rgba(${BONE},${0.34 * sstep(0.5, 1, I)})`; ctx.lineWidth = 0.8; ctx.beginPath();
      let on = false;
      for (const [x, y, land] of powerline) { if (!land) { on = false; continue; } P(x, y, p); on ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); on = true; }
      ctx.stroke(); ctx.beginPath();
      powerline.forEach(([x, y, land], k) => { if (!land || k % 12) return; P(x, y, p); ctx.moveTo(p[0] - 3, p[1] - 3); ctx.lineTo(p[0] + 3, p[1] + 3); ctx.moveTo(p[0] + 3, p[1] - 3); ctx.lineTo(p[0] - 3, p[1] + 3); });
      ctx.stroke();
      if (st.roads) {
        for (const [off, a] of [[-1.1, 0.3], [1.1, 0.3]]) {
          ctx.strokeStyle = `rgba(${BONE},${a * sstep(0.5, 1, I)})`; ctx.lineWidth = 0.7; ctx.beginPath();
          for (const R of st.roads) {
            R.forEach(([x, y], k) => { P(x, y, p); const n = R[Math.min(R.length - 1, k + 1)], m = R[Math.max(0, k - 1)];
              const dx = n[0] - m[0], dy = n[1] - m[1], L = Math.hypot(dx, dy) || 1, ox2 = -dy / L * off, oy2 = dx / L * off;
              k ? ctx.lineTo(p[0] + ox2, p[1] + oy2) : ctx.moveTo(p[0] + ox2, p[1] + oy2); });
          }
          ctx.stroke();
        }
      }
    }

    // summits: survey crosses; in the systems ranges, crags (a hatched peak sign)
    if (s > 0.5 || fine) {
      ctx.strokeStyle = `rgba(${BONE},${fine ? 0.7 : 0.4})`; ctx.lineWidth = 1; ctx.beginPath();
      for (const t of summits) { if (!cul({ x0: t.x, y0: t.y, x1: t.x, y1: t.y }) || t.crag) continue; P(t.x, t.y, p);
        ctx.moveTo(p[0] - 3.5, p[1]); ctx.lineTo(p[0] + 3.5, p[1]); ctx.moveTo(p[0], p[1] - 3.5); ctx.lineTo(p[0], p[1] + 3.5); }
      ctx.stroke();
    }

    {
      const z = Math.max(4, Math.min(8, 10 * s)) * (fine ? 1.3 : 1);
      ctx.strokeStyle = `rgba(${BONE},${(fine ? 0.8 : 0.55) * sstep(0.5, 1, I)})`; ctx.fillStyle = 'rgba(6,10,17,0.55)'; ctx.lineWidth = 0.9;
      for (const t of summits) { if (!t.crag || !cul({ x0: t.x, y0: t.y, x1: t.x, y1: t.y })) continue; P(t.x, t.y, p);
        ctx.beginPath(); ctx.moveTo(p[0] - z, p[1] + z * 0.6); ctx.lineTo(p[0] - z * 0.15, p[1] - z); ctx.lineTo(p[0] + z * 0.35, p[1] - z * 0.25); ctx.lineTo(p[0] + z * 0.6, p[1] - z * 0.55); ctx.lineTo(p[0] + z, p[1] + z * 0.6); ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.beginPath(); for (let q = 1; q < 4; q++) { const fx = p[0] - z * 0.15 + q * z * 0.22; ctx.moveTo(fx, p[1] - z + q * z * 0.3); ctx.lineTo(fx - z * 0.1, p[1] + z * 0.55); } ctx.stroke(); }
    }

    // region borders: the dash-dot of administrative lines
    ctx.strokeStyle = `rgba(${BONE},${fine ? 0.6 : 0.42})`; ctx.lineWidth = 1.3; ctx.setLineDash([9, 4, 1.5, 4]);
    if (!lens) { ctx.save(); ctx.setTransform(d * s, 0, 0, d * s, d * (ox - cx * s), d * (oy - cy * s)); ctx.lineWidth = 1.3 / s; ctx.setLineDash([9 / s, 4 / s, 1.5 / s, 4 / s]); ctx.stroke(cachedList(borders, 'bd', (P2) => { for (const ch of borders) pathPoly(P2, ch.pts, 1); })); ctx.restore(); }
    else { ctx.beginPath(); for (const ch of borders) if (cul(ch)) this.poly(ctx, ch.pts, P, p, s); ctx.stroke(); }
    ctx.setLineDash([]);

    // parcels: faint survey property lines at the group zoom only
    if (st.parcels && !lens) { const a = 0.4 * sstep(0.45, 0.6, s) * (1 - sstep(1.15, 1.4, s));
      if (a > 0.01) { const D = st.parcels; ctx.strokeStyle = `rgba(${BONE},${a})`; ctx.save(); ctx.setTransform(d * s, 0, 0, d * s, d * (ox - cx * s), d * (oy - cy * s)); ctx.lineWidth = 1 / s;
        ctx.stroke(cachedList(D, 'pc', (P2) => { for (let k = 0; k < D.length; k += 4) { P2.moveTo(D[k], D[k + 1]); P2.lineTo(D[k + 2], D[k + 3]); } })); ctx.restore(); } }

    // towns: engraved into the sheet (erasing the contours under them), revealed by zoom
    // towns; when one settlement is in focus its neighbours stay as quiet silhouettes (streets and tints, no words)
    if (st.towns) for (const T of st.towns.values()) {
      const quiet = st.townFocus && T.id !== st.townFocus, ZT = T.Z || { plan: 1.75 };
      if (quiet) { ctx.save(); ctx.globalAlpha = 0.55; }
      drawTown(ctx, T, { s: quiet ? Math.min(lens ? s * 1.42 : s, ZT.plan - 0.01) : st.flat ? Math.min(lens ? s * 1.42 : s, (T.Z || ZT).tilt0 ? (T.Z || ZT).tilt0 - 0.001 : 2.599) : lens ? s * 1.42 : s, P, lens, hot: quiet ? null : st.townHot, erase: !lens, view: [0, 0, this.w, this.h], gl: st.gl && !quiet });
      if (quiet) ctx.restore();
    }

    // a filter's survey route: a dashed traverse through every matching project
    if (st.route && st.route.length > 1) {
      ctx.strokeStyle = `rgba(${RUNE},0.8)`; ctx.lineWidth = 1.5; ctx.setLineDash([7, 5]);
      ctx.beginPath(); st.route.forEach(([x, y], k) => { P(x, y, p); k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }); ctx.stroke();
      ctx.setLineDash([]);
      ctx.strokeStyle = `rgba(${RUNE},0.5)`; ctx.lineWidth = 1;
      for (let k = 1; k < st.route.length; k++) {      // range ticks at the middle of every leg
        const [x0, y0] = st.route[k - 1], [x1, y1] = st.route[k]; P((x0 + x1) / 2, (y0 + y1) / 2, p);
        const a = Math.atan2(y1 - y0, x1 - x0) + Math.PI / 2; ctx.beginPath();
        ctx.moveTo(p[0] - Math.cos(a) * 4, p[1] - Math.sin(a) * 4); ctx.lineTo(p[0] + Math.cos(a) * 4, p[1] + Math.sin(a) * 4); ctx.stroke();
      }
    }

    // knockouts: the linework breaks under every label (the lit relief stays under the text)
    if (!lens) {
      const knock = st.knock;
      if (knock && knock.length) {
        ctx.save(); ctx.globalCompositeOperation = 'destination-out'; ctx.fillStyle = '#000';
        // the engraver's convention: only the lines under the words break, crisply, on the words' own boxes (no feathering:
        // a blurred erase made the islands look deformed from afar)
        for (const b of knock) ctx.fillRect(b[0] + 3, b[1] + 3, b[2] - b[0] - 6, b[3] - b[1] - 6);
        ctx.restore();
      }
      G.setTransform(1, 0, 0, 1, 0, 0); G.drawImage(this.ink, 0, 0); G.setTransform(d, 0, 0, d, 0, 0);
      ctx = G;
    }

    // the selected project: range rings and bearing ticks (warm: it is the place you arrived at)
    if (st.sel) {
      P(st.sel.x, st.sel.y, p);
      ctx.strokeStyle = `rgba(${GOLD},0.32)`; ctx.lineWidth = 1;
      for (const r of [34, 70, 112]) { ctx.setLineDash(r === 70 ? [2, 5] : []); ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, Math.PI * 2); ctx.stroke(); }
      ctx.setLineDash([]); ctx.beginPath();
      for (let k = 0; k < 36; k++) { const a = (k / 36) * Math.PI * 2, r0 = k % 9 === 0 ? 102 : 108;
        ctx.moveTo(p[0] + Math.cos(a) * r0, p[1] + Math.sin(a) * r0); ctx.lineTo(p[0] + Math.cos(a) * 116, p[1] + Math.sin(a) * 116); }
      ctx.stroke();
    }

    if (!lens && !st.noFrame) this.neatline(ctx, st);   // the page draws the frame as a fixed overlay (round 14)
  }

  // smooth polyline: quadratic curves through midpoints, points thinned when they are closer than ~1.4 px
  poly(ctx, pts, P, p, s) {
    const n = pts.length / 2, step = Math.max(1, Math.floor(1.4 / (5 * s)));
    P(pts[0], pts[1], p); ctx.moveTo(p[0], p[1]);
    let px = p[0], py = p[1];
    for (let k = step; k < n; k += step) {
      P(pts[k * 2], pts[k * 2 + 1], p);
      ctx.quadraticCurveTo(px, py, (px + p[0]) / 2, (py + p[1]) / 2); px = p[0]; py = p[1];
    }
    P(pts[(n - 1) * 2], pts[(n - 1) * 2 + 1], p); ctx.quadraticCurveTo(px, py, p[0], p[1]);
  }

  // the sheet's frame: a double rule around the map area with the survey squares lettered along the margins
  neatline(ctx, st) { drawNeatline(ctx, st); }
  neatline0(ctx, st) {
    const { x, y, w, h } = st.area, { cx, cy, s, ox, oy } = st, m = 14;
    ctx.strokeStyle = `rgba(${BONE},0.5)`; ctx.lineWidth = 1;
    ctx.strokeRect(x + m + 0.5, y + m + 0.5, w - 2 * m - 1, h - 2 * m - 1);
    ctx.strokeStyle = `rgba(${BONE},0.22)`;
    ctx.strokeRect(x + m + 4.5, y + m + 4.5, w - 2 * m - 9, h - 2 * m - 9);
    // margin band behind the letters
    ctx.font = '600 10px "Alegreya SC", serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = `rgba(${BONE},0.55)`; ctx.strokeStyle = `rgba(${BONE},0.4)`;
    ctx.beginPath();
    for (let gx = 0; gx <= W; gx += GRID) {
      const sx = (gx - cx) * s + ox; if (sx < x + m + 4 || sx > x + w - m - 4) continue;
      ctx.moveTo(sx, y + m); ctx.lineTo(sx, y + m + 5); ctx.moveTo(sx, y + h - m); ctx.lineTo(sx, y + h - m - 5);
    }
    for (let gy = 0; gy <= H; gy += GRID) {
      const sy = (gy - cy) * s + oy; if (sy < y + m + 4 || sy > y + h - m - 4) continue;
      ctx.moveTo(x + m, sy); ctx.lineTo(x + m + 5, sy); ctx.moveTo(x + w - m, sy); ctx.lineTo(x + w - m - 5, sy);
    }
    ctx.stroke();
    for (let i = 0; i < W / GRID; i++) {
      const sx = (i * GRID + GRID / 2 - cx) * s + ox; if (sx < x + m + 10 || sx > x + w - m - 10) continue;
      ctx.fillText(colName(i), sx, y + m - 6 + 0.5); ctx.fillText(colName(i), sx, y + h - m + 7);
    }
    for (let j = 0; j < H / GRID; j++) {
      const sy = (j * GRID + GRID / 2 - cy) * s + oy; if (sy < y + m + 10 || sy > y + h - m - 10) continue;
      ctx.fillText(String(j + 1), x + m - 7, sy); ctx.fillText(String(j + 1), x + w - m + 7, sy);
    }
  }

  paintLens(ctx, st) {
    const L = st.lens, d = this.dpr;
    ctx.save();
    ctx.setTransform(d, 0, 0, d, 0, 0);
    ctx.beginPath(); ctx.arc(L.x, L.y, L.r, 0, Math.PI * 2); ctx.clip();
    this.paint(ctx, st, L);
    // a cold glass sheen
    const g = ctx.createRadialGradient(L.x - L.r * 0.35, L.y - L.r * 0.4, 0, L.x, L.y, L.r);
    g.addColorStop(0, 'rgba(188,211,230,0.07)'); g.addColorStop(0.7, 'rgba(188,211,230,0)'); g.addColorStop(1, 'rgba(0,0,0,0.35)');
    ctx.fillStyle = g; ctx.fillRect(L.x - L.r, L.y - L.r, L.r * 2, L.r * 2);
    ctx.restore();
  }
}

// the sheet's frame: a double rule round the map area, the survey squares' ticks and letters along it. The page draws
// it on its own fixed canvas (it never moves with the map; only the ticks and letters follow the view)
export function drawNeatline(ctx, st) { MapRenderer.prototype.neatline0.call(null, ctx, st); }
