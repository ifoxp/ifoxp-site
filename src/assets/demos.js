/**
 * A live demonstration inside every technical note.
 *
 * These are held to the same standard as the project animations: each one
 * shows its mechanism happening rather than diagramming it, with real motion
 * and a visible before/after. They share one scheduler and run only while
 * their note is open and the tab is visible.
 */
(function () {
  'use strict';

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');

  function col(n, f) {
    var v = getComputedStyle(document.documentElement).getPropertyValue(n).trim();
    return v || f;
  }

  function fit(c) {
    var ctx = c.getContext('2d');
    if (!ctx) return null;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var r = c.getBoundingClientRect();
    var w = Math.max(r.width, 1), h = Math.max(r.height, 1);
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) {
      c.width = Math.round(w * dpr); c.height = Math.round(h * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    return {
      ctx: ctx, w: w, h: h,
      A: col('--accent', '#cf9463'), L: col('--line', '#3a4250'),
      B: col('--body', '#a8afba'), H: col('--head', '#e9ecef'),
      G: col('--label', '#909aa6'), S: col('--surface', '#22262f'),
      I: col('--ink', '#1c2028')
    };
  }

  function mono(x, s) { x.font = s + 'px "JetBrains Mono", ui-monospace, monospace'; }
  function ease(t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
  function hash(i) { var v = Math.sin(i * 12.9898) * 43758.5453; return v - Math.floor(v); }

  /** Label in the top-left of a panel. */
  function cap(g, text, colr) {
    mono(g.ctx, 8.5); g.ctx.fillStyle = colr || g.G;
    g.ctx.fillText(text, 12, 18);
  }
  /** Verdict line along the bottom. */
  function foot(g, text, colr) {
    mono(g.ctx, 8.5); g.ctx.fillStyle = colr || g.G;
    g.ctx.fillText(text, 12, g.h - 12);
  }

  var D = {};

  /* ---------------- systems and hardware ---------------- */

  // A UDP socket that sends nothing: the kernel still has to choose a route,
  // and reading the socket back reveals which interface it picked.
  D.lanaddr = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var p = (t * 0.00035) % 1;
    cap(g, 'connect() to the gateway');

    var boxY = g.h * 0.42;
    var inner = { x: 26, y: boxY, label: '172.19.0.2', sub: 'what the container sees' };
    var outer = { x: g.w - 120, y: boxY, label: '192.168.0.174', sub: 'what the router needs' };

    // The container's own view, correct and useless.
    x.strokeStyle = g.L; x.lineWidth = 1;
    x.beginPath(); x.roundRect(inner.x - 8, inner.y - 16, 96, 32, 4); x.stroke();
    mono(x, 9); x.fillStyle = g.G; x.fillText(inner.label, inner.x, inner.y + 3);
    mono(x, 7.5); x.fillStyle = g.G; x.globalAlpha = 0.6;
    x.fillText(inner.sub, inner.x - 8, inner.y + 28); x.globalAlpha = 1;

    // The route, dashed because nothing actually travels it.
    x.strokeStyle = g.L; x.setLineDash([3, 5]); x.lineDashOffset = -t * 0.03;
    x.beginPath(); x.moveTo(inner.x + 92, boxY); x.lineTo(outer.x - 10, boxY); x.stroke();
    x.setLineDash([]);

    // A probe that reaches halfway and stops — no packet leaves.
    var reach = Math.min(1, p * 1.7);
    var probeX = inner.x + 92 + (outer.x - 10 - inner.x - 92) * reach;
    if (p < 0.62) {
      x.fillStyle = g.A; x.globalAlpha = 0.9;
      x.beginPath(); x.arc(probeX, boxY, 3.2, 0, 6.284); x.fill();
      x.globalAlpha = (1 - reach) * 0.3;
      x.beginPath(); x.arc(probeX, boxY, 9, 0, 6.284); x.fill();
      x.globalAlpha = 1;
    }

    var found = p >= 0.62;
    x.strokeStyle = found ? g.A : g.L; x.lineWidth = found ? 1.5 : 1;
    x.beginPath(); x.roundRect(outer.x - 10, outer.y - 16, 108, 32, 4); x.stroke();
    mono(x, 9); x.fillStyle = found ? g.A : g.G;
    x.fillText(outer.label, outer.x, outer.y + 3);
    mono(x, 7.5); x.fillStyle = g.G; x.globalAlpha = 0.6;
    x.fillText(outer.sub, outer.x - 10, outer.y + 28); x.globalAlpha = 1;

    foot(g, found ? 'the kernel chose an interface — nothing was sent' : 'no packet, only a route lookup',
         found ? g.A : g.G);
  };

  // A fan curve at a knee: the naive trace hunts up and down forever, the
  // held reference only follows once the temperature has genuinely dropped.
  D.hysteresis = (function () {
    var naive = [], damped = [], peak = 0, held = 0, tt = 0;
    return function (c) {
      var g = fit(c); if (!g) return; var x = g.ctx;
      tt += 0.045;
      var temp = 0.5 + Math.sin(tt) * 0.11 + Math.sin(tt * 2.7) * 0.04;
      if (temp > peak) { peak = temp; held = temp; }
      else if (temp < peak - 0.07) { peak = temp; held = temp; }
      naive.push(temp); damped.push(held);
      if (naive.length > 130) { naive.shift(); damped.shift(); }

      cap(g, 'temperature oscillating at a curve knee');

      var top = 34, bot = g.h - 30;
      // the knee itself
      x.strokeStyle = g.L; x.globalAlpha = 0.35; x.setLineDash([2, 4]);
      x.beginPath(); x.moveTo(12, (top + bot) / 2); x.lineTo(g.w - 12, (top + bot) / 2); x.stroke();
      x.setLineDash([]); x.globalAlpha = 1;

      function trace(arr, colr, lw, alpha) {
        x.strokeStyle = colr; x.lineWidth = lw; x.globalAlpha = alpha;
        x.lineJoin = 'round'; x.beginPath();
        for (var i = 0; i < arr.length; i++) {
          var px = 12 + (i / 129) * (g.w - 24);
          var py = bot - arr[i] * (bot - top);
          i ? x.lineTo(px, py) : x.moveTo(px, py);
        }
        x.stroke(); x.globalAlpha = 1;
      }
      trace(naive, g.L, 1.3, 0.9);
      trace(damped, g.A, 2, 1);

      // a fan icon whose blades spin at the current rate
      var rpm = damped[damped.length - 1];
      var fx = g.w - 34, fy = top + 16, spin = tt * (0.6 + rpm * 4);
      x.strokeStyle = g.A; x.lineWidth = 1.4; x.globalAlpha = 0.85;
      for (var bl = 0; bl < 3; bl++) {
        var a = spin + bl * 2.094;
        x.beginPath(); x.moveTo(fx, fy);
        x.lineTo(fx + Math.cos(a) * 9, fy + Math.sin(a) * 9); x.stroke();
      }
      x.globalAlpha = 1;
      x.beginPath(); x.arc(fx, fy, 2, 0, 6.284); x.fillStyle = g.A; x.fill();

      mono(x, 8); x.fillStyle = g.L; x.fillText('naive — hunts', 12, g.h - 12);
      x.fillStyle = g.A; x.fillText('held reference — steady', 112, g.h - 12);
    };
  })();

  // Training blocks. On the main thread the window freezes; on a background
  // thread frames keep coming while learning lands in chunks.
  D.threads = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var bad = Math.floor(t / 4200) % 2 === 0;
    cap(g, bad ? 'model.learn() on the main thread' : 'learning on a background thread',
        bad ? g.G : g.A);

    var rows = [
      { y: g.h * 0.42, name: 'frames', colr: bad ? g.L : g.A },
      { y: g.h * 0.68, name: 'learning', colr: g.B }
    ];
    for (var i = 0; i < 2; i++) {
      var r = rows[i];
      mono(x, 8); x.fillStyle = g.G; x.fillText(r.name, 12, r.y - 11);
      x.strokeStyle = g.L; x.globalAlpha = 0.3; x.lineWidth = 6; x.lineCap = 'round';
      x.beginPath(); x.moveTo(16, r.y); x.lineTo(g.w - 16, r.y); x.stroke();
      x.globalAlpha = 1;

      // Frames stall entirely in the blocking case.
      var frozen = bad && i === 0;
      var n = i === 0 ? 22 : 5;
      for (var k = 0; k < n; k++) {
        var ph = frozen ? 0.5 : ((t * (i === 0 ? 0.0011 : 0.00035)) + k / n) % 1;
        if (frozen && k > 0) break;
        x.fillStyle = r.colr;
        x.globalAlpha = frozen ? 0.35 : 0.9;
        x.beginPath();
        x.arc(16 + (g.w - 32) * ph, r.y, i === 0 ? 2.2 : 3.6, 0, 6.284);
        x.fill();
      }
      x.globalAlpha = 1;
    }

    if (bad) {
      mono(x, 8.5); x.fillStyle = g.G; x.globalAlpha = 0.85;
      x.fillText('window frozen', g.w / 2 - 34, g.h * 0.42 - 26); x.globalAlpha = 1;
    }
    foot(g, bad ? 'no frames, no input — looks crashed'
                : 'snapshots hand state across under a mutex', bad ? g.G : g.A);
  };

  // replace() keeps the *current* offset, so a January boundary built in
  // August lands an hour late.
  D.timezone = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var wrong = Math.floor(t / 3400) % 2 === 0;
    cap(g, wrong ? 'date.replace(month=1, day=1)' : 'built in the target zone',
        wrong ? g.G : g.A);

    // A 24-hour strip with midnight marked.
    var sx = 16, sw = g.w - 32, sy = g.h * 0.42, sh = 26;
    x.strokeStyle = g.L; x.lineWidth = 1;
    x.beginPath(); x.roundRect(sx, sy, sw, sh, 3); x.stroke();
    for (var hh = 1; hh < 6; hh++) {
      x.globalAlpha = 0.3;
      x.beginPath(); x.moveTo(sx + (sw / 6) * hh, sy); x.lineTo(sx + (sw / 6) * hh, sy + sh); x.stroke();
      x.globalAlpha = 1;
    }
    mono(x, 7.5); x.fillStyle = g.G;
    x.fillText('00:00', sx, sy + sh + 14);
    x.fillText('06:00', sx + sw - 30, sy + sh + 14);

    // Where the boundary actually landed.
    var off = wrong ? sw * 0.166 : 0;
    x.fillStyle = wrong ? g.B : g.A;
    x.globalAlpha = 0.25;
    if (wrong) x.fillRect(sx, sy, off, sh);
    x.globalAlpha = 1;
    x.strokeStyle = wrong ? g.B : g.A; x.lineWidth = 2.4;
    x.beginPath(); x.moveTo(sx + off, sy - 6); x.lineTo(sx + off, sy + sh + 6); x.stroke();
    mono(x, 8); x.fillStyle = wrong ? g.B : g.A;
    x.fillText(wrong ? '01:00' : '00:00', sx + off + 6, sy - 10);

    // Kyiv's two offsets, which is where the bug comes from.
    mono(x, 7.5); x.fillStyle = g.G; x.globalAlpha = 0.75;
    x.fillText('August UTC+3   ·   1 Jan UTC+2', sx, 34);
    x.globalAlpha = 1;

    foot(g, wrong ? 'the year boundary slid by an hour' : 'daily totals line up',
         wrong ? g.B : g.A);
  };

  /* ---------------- security ---------------- */

  // Concatenation has no boundary; HMAC always produces the same width.
  D.pepper = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var hmac = Math.floor(t / 3600) % 2 === 1;
    cap(g, hmac ? 'HMAC(pepper, password)' : 'password + pepper', hmac ? g.A : g.G);

    var sx = 16, sw = g.w - 32, y = g.h * 0.36, bh = 22;
    // Two inputs of different lengths, run one after the other.
    var pwLen = 0.3 + Math.abs(Math.sin(t * 0.0006)) * 0.34;

    if (!hmac) {
      // The join: the boundary moves with the password, and two different
      // pairs can produce the same string.
      x.fillStyle = g.B; x.globalAlpha = 0.5;
      x.fillRect(sx, y, sw * pwLen, bh);
      x.fillStyle = g.L; x.globalAlpha = 0.5;
      x.fillRect(sx + sw * pwLen, y, sw * (1 - pwLen), bh);
      x.globalAlpha = 1;
      x.strokeStyle = g.B; x.setLineDash([3, 3]); x.lineWidth = 1.4;
      x.beginPath(); x.moveTo(sx + sw * pwLen, y - 8); x.lineTo(sx + sw * pwLen, y + bh + 8); x.stroke();
      x.setLineDash([]);
      mono(x, 7.5); x.fillStyle = g.B;
      x.fillText('boundary moves', sx + sw * pwLen - 34, y - 12);
      mono(x, 8); x.fillStyle = g.G;
      x.fillText('password', sx + 6, y + 15);
      x.fillText('pepper', sx + sw * pwLen + 6, y + 15);
      foot(g, 'two different pairs can join to the same string', g.B);
    } else {
      // Fixed 32 bytes, drawn as blocks that settle into place.
      var blocks = 16;
      for (var i = 0; i < blocks; i++) {
        var settle = Math.min(1, Math.max(0, ((t * 0.0009) % 2) - i * 0.045));
        x.fillStyle = g.A;
        x.globalAlpha = 0.35 + 0.5 * ease(settle);
        var bw = (sw - (blocks - 1) * 3) / blocks;
        x.fillRect(sx + i * (bw + 3), y + (1 - ease(settle)) * 6, bw, bh - (1 - ease(settle)) * 6);
      }
      x.globalAlpha = 1;
      mono(x, 7.5); x.fillStyle = g.A;
      x.fillText('32 bytes, whatever went in', sx, y - 10);
      foot(g, 'the secret is a key, not a suffix', g.A);
    }
  };

  // extractable:false stops you taking the bytes — it does not stop you
  // asking the key to decrypt.
  D.origin = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var same = Math.floor(t / 4200) % 2 === 0;
    cap(g, same ? 'vault under /password/' : 'vault on its own origin', same ? g.G : g.A);

    var lw = g.w * 0.4, rx = g.w * 0.54, rw = g.w * 0.38;
    var by = g.h * 0.32, bh = g.h * 0.36;

    // attacker page
    x.strokeStyle = g.L; x.lineWidth = 1;
    x.beginPath(); x.roundRect(16, by, lw, bh, 4); x.stroke();
    mono(x, 8); x.fillStyle = g.G; x.fillText('panel page', 24, by + 16);
    mono(x, 7.5); x.fillStyle = g.B; x.fillText('<img onerror=…>', 24, by + 32);

    // the key
    x.strokeStyle = g.A; x.lineWidth = 1.4;
    x.beginPath(); x.roundRect(rx, by, rw, bh, 4); x.stroke();
    mono(x, 8); x.fillStyle = g.A; x.fillText('key', rx + 8, by + 16);
    mono(x, 7.5); x.fillStyle = g.G; x.fillText('extractable: false', rx + 8, by + 32);

    // the request: it reaches the key only when the origins match
    var p = (t * 0.0006) % 1;
    var startX = 16 + lw - 10, endX = rx + 6;
    var reach = same ? p : Math.min(p, 0.42);
    var px = startX + (endX - startX) * reach;
    x.fillStyle = same ? g.B : g.L;
    x.globalAlpha = 0.9;
    x.beginPath(); x.arc(px, by + bh / 2, 3.4, 0, 6.284); x.fill();
    x.globalAlpha = 1;

    if (!same && p > 0.42) {
      // the wall
      x.strokeStyle = g.A; x.lineWidth = 2;
      x.globalAlpha = 0.6 + Math.sin(t * 0.01) * 0.25;
      var wallX = startX + (endX - startX) * 0.5;
      x.beginPath(); x.moveTo(wallX, by - 4); x.lineTo(wallX, by + bh + 4); x.stroke();
      x.globalAlpha = 1;
    }

    if (same && p > 0.75) {
      mono(x, 8); x.fillStyle = g.B;
      x.fillText('decrypt() →', rx + 8, by + bh - 10);
    }

    foot(g, same ? 'cannot steal the bytes — can still ask it to decrypt'
                 : 'a neighbouring page cannot reach it at all',
         same ? g.B : g.A);
  };

  /* ---------------- agents and learning ---------------- */

  // Eighteen rays with two deliberate gaps, sweeping a corner.
  D.rays = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    cap(g, 'what the agent sees');
    var ang = [5, -5, 20, -20, 40, -40, 65, -65, 90, -90, 110, -110, 140, -140];
    var cx = g.w / 2, cy = g.h / 2 + 8;
    var sweep = Math.sin(t * 0.0011) * 16;
    var len = Math.min(g.w * 0.3, g.h * 0.36);

    for (var i = 0; i < ang.length; i++) {
      var a = (ang[i] + sweep - 90) * Math.PI / 180;
      var rear = Math.abs(ang[i]) >= 110;
      // Each ray ends where it would hit the track edge, which wobbles.
      var hit = len * (0.68 + 0.32 * Math.abs(Math.cos(a * 1.4 + t * 0.0008)));
      x.strokeStyle = rear ? g.A : g.B;
      x.globalAlpha = rear ? 0.8 : 0.35;
      x.lineWidth = rear ? 1.3 : 1;
      x.beginPath(); x.moveTo(cx, cy);
      x.lineTo(cx + Math.cos(a) * hit, cy + Math.sin(a) * hit); x.stroke();
      x.fillStyle = rear ? g.A : g.B;
      x.globalAlpha = rear ? 0.9 : 0.4;
      x.beginPath(); x.arc(cx + Math.cos(a) * hit, cy + Math.sin(a) * hit, 1.8, 0, 6.284); x.fill();
    }
    x.globalAlpha = 1;

    // The two gaps, marked.
    [[-90, '0° would duplicate ±5°'], [90, '180° stares at road already run']].forEach(function (m, k) {
      var a2 = (m[0] + sweep) * Math.PI / 180;
      x.strokeStyle = g.G; x.globalAlpha = 0.28; x.setLineDash([2, 4]);
      x.beginPath(); x.moveTo(cx, cy);
      x.lineTo(cx + Math.cos(a2) * len * 0.8, cy + Math.sin(a2) * len * 0.8); x.stroke();
      x.setLineDash([]); x.globalAlpha = 1;
    });

    x.save(); x.translate(cx, cy); x.rotate(sweep * Math.PI / 180);
    x.fillStyle = g.A; x.fillRect(-4, -7, 8, 14); x.restore();

    foot(g, 'no ray at 0° or 180° — neither carries information');
  };

  // The model's own saturation estimate steers the next iteration.
  D.saturation = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var p = (t * 0.00018) % 1, sat = Math.min(0.98, p * 1.08);
    cap(g, 'META-REVIEW returns a saturation estimate');

    var sx = 16, sw = g.w - 32, y = g.h * 0.44;
    x.fillStyle = g.L; x.globalAlpha = 0.28; x.fillRect(sx, y, sw, 16); x.globalAlpha = 1;
    x.fillStyle = g.A; x.fillRect(sx, y, sw * sat, 16);

    // Thresholds that change the strategy.
    var marks = [[0.3, 'expand'], [0.6, 'out of box'], [0.9, 'stop']];
    marks.forEach(function (m) {
      var mx = sx + sw * m[0], passed = sat >= m[0];
      x.strokeStyle = passed ? g.A : g.G;
      x.globalAlpha = passed ? 0.9 : 0.4; x.lineWidth = 1;
      x.beginPath(); x.moveTo(mx, y - 8); x.lineTo(mx, y + 24); x.stroke();
      mono(x, 7.5); x.fillStyle = passed ? g.A : g.G;
      x.fillText(m[1], mx - 4, y + 36);
      x.globalAlpha = 1;
    });

    // Hypotheses accumulating, then the loop ending.
    var count = Math.floor(sat * 22);
    for (var i = 0; i < count; i++) {
      x.fillStyle = g.A;
      x.globalAlpha = 0.2 + hash(i) * 0.5;
      x.beginPath();
      x.arc(sx + 6 + (i % 11) * ((sw - 12) / 11), g.h * 0.24 + Math.floor(i / 11) * 11, 3, 0, 6.284);
      x.fill();
    }
    x.globalAlpha = 1;

    mono(x, 9); x.fillStyle = g.A;
    x.fillText(sat.toFixed(2), g.w - 44, g.h * 0.44 - 10);
    foot(g, sat >= 0.9 ? 'saturated — the loop stops itself' : 'the number drives the next strategy',
         sat >= 0.9 ? g.A : g.G);
  };

  // Random duels teach little; pairing near-neighbours separates the field.
  D.elo = (function () {
    var N = 10, rnd = [], nb = [], truth = [], tick = 0;
    for (var i = 0; i < N; i++) { rnd.push(1200); nb.push(1200); truth.push(i / (N - 1)); }
    function duel(pool, a, b, k) {
      var e = 1 / (1 + Math.pow(10, (pool[b] - pool[a]) / 400));
      var w = truth[a] > truth[b] ? 1 : 0;
      pool[a] += k * (w - e); pool[b] += k * ((1 - w) - (1 - e));
    }
    return function (c) {
      var g = fit(c); if (!g) return; var x = g.ctx; tick++;
      if (tick % 3 === 0) {
        var a = Math.floor(Math.random() * N), b = Math.floor(Math.random() * N);
        if (a !== b) duel(rnd, a, b, 24);
        var ord = nb.map(function (v, i) { return i; }).sort(function (p, q) { return nb[q] - nb[p]; });
        var j = Math.floor(Math.random() * (N - 1));
        duel(nb, ord[j], ord[j + 1], nb[ord[j]] > 1260 ? 40 : 24);
      }
      if (tick > 900) { tick = 0; for (var r = 0; r < N; r++) { rnd[r] = 1200; nb[r] = 1200; } }

      cap(g, 'same number of duels, two pairing strategies');
      function bars(pool, y, colr, lbl) {
        mono(x, 8); x.fillStyle = g.G; x.fillText(lbl, 12, y - 6);
        var bw = (g.w - 28) / N;
        for (var i = 0; i < N; i++) {
          var v = Math.max(0.03, Math.min(1, (pool[i] - 1105) / 210));
          var bh = v * (g.h * 0.23);
          x.fillStyle = colr; x.globalAlpha = 0.28 + v * 0.62;
          x.fillRect(14 + i * bw, y + g.h * 0.23 - bh, bw - 4, bh);
          x.globalAlpha = 1;
        }
      }
      bars(rnd, 30, g.L, 'random pairs');
      bars(nb, 30 + g.h * 0.36, g.A, 'near-neighbour pairs');
      foot(g, 'comparing near-equals is where the information is', g.A);
    };
  })();

  // Throttle the rate, never the completeness.
  D.toolresult = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var p = (t * 0.00028) % 1;
    var N = 8, done = Math.min(N, Math.floor(p * 11));
    cap(g, 'orchestrator emits 8 calls, 5 may run at once');

    var bw = (g.w - 32) / N;
    for (var i = 0; i < N; i++) {
      var state = i < done ? 2 : (i < done + 5 ? 1 : 0);
      var bx = 16 + i * bw, by = g.h * 0.32, bh = g.h * 0.3;
      x.fillStyle = state === 2 ? g.A : g.S;
      x.globalAlpha = state === 2 ? 0.85 : 1;
      x.beginPath(); x.roundRect(bx, by, bw - 5, bh, 3); x.fill();
      x.globalAlpha = 1;
      x.strokeStyle = state === 0 ? g.L : g.A;
      x.globalAlpha = state === 0 ? 0.3 : (state === 1 ? 0.7 : 1);
      x.lineWidth = 1; x.stroke();
      x.globalAlpha = 1;
      if (state === 1) {
        // running: a small spinner tick
        x.fillStyle = g.A; x.globalAlpha = 0.5 + 0.5 * Math.abs(Math.sin(t * 0.006 + i));
        x.beginPath(); x.arc(bx + (bw - 5) / 2, by + bh / 2, 3, 0, 6.284); x.fill();
        x.globalAlpha = 1;
      }
      mono(x, 7); x.fillStyle = g.G;
      x.fillText(String(i + 1), bx + 3, by + bh + 12);
    }
    foot(g, done >= N ? 'every call answered — the request is valid'
                      : 'one missing tool_result would 400 the whole request',
         done >= N ? g.A : g.G);
  };

  // Cheap first, model last.
  D.ladder = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var p = (t * 0.00026) % 1;
    var at = Math.min(2, Math.floor(p * 3.6));
    var steps = [
      { n: 'impersonated fetch', w: 0.3, cost: 'free' },
      { n: 'DOM proximity parse', w: 0.55, cost: 'free' },
      { n: 'model', w: 1, cost: 'paid' }
    ];
    cap(g, 'extraction ladder — cheap to expensive');

    for (var i = 0; i < 3; i++) {
      var y = g.h * 0.28 + i * (g.h * 0.2);
      var active = i === at, past = i < at;
      x.fillStyle = active ? g.A : g.L;
      x.globalAlpha = active ? 0.2 : (past ? 0.1 : 0.06);
      x.fillRect(16, y, (g.w - 32) * steps[i].w, 20);
      x.globalAlpha = 1;
      x.strokeStyle = active ? g.A : g.L;
      x.lineWidth = active ? 1.5 : 1;
      x.globalAlpha = past ? 0.4 : 1;
      x.strokeRect(16, y, (g.w - 32) * steps[i].w, 20);
      mono(x, 8); x.fillStyle = active ? g.A : (past ? g.G : g.B);
      x.fillText(steps[i].n, 22, y + 14);
      mono(x, 7.5); x.fillStyle = i === 2 ? g.B : g.G;
      x.fillText(steps[i].cost, (g.w - 32) * steps[i].w - 8, y + 14);
      x.globalAlpha = 1;
      if (past) {
        mono(x, 8); x.fillStyle = g.G;
        x.fillText('empty →', (g.w - 32) * steps[i].w + 24, y + 14);
      }
    }
    foot(g, at < 2 ? 'most pages stop here' : 'only now does it cost anything',
         at < 2 ? g.A : g.B);
  };

  // Four tiers, each answer tagged with how far it had to go.
  D.cascade = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var tiers = ['local participants table', 'last non-owner message', 'live getChat call', 'synthetic chat_id'];
    var conf = ['high', 'medium', 'low', 'lowest'];
    var at = Math.min(3, Math.floor(((t * 0.0003) % 1) * 5));
    cap(g, 'who is on the other side of this chat?');

    for (var i = 0; i < 4; i++) {
      var y = 30 + i * ((g.h - 56) / 4);
      var act = i === at, past = i < at;
      x.strokeStyle = act ? g.A : g.L;
      x.lineWidth = act ? 1.5 : 1;
      x.globalAlpha = past ? 0.3 : 1;
      x.beginPath(); x.roundRect(16, y, g.w - 90, 22, 3); x.stroke();
      if (act) { x.fillStyle = g.A; x.globalAlpha = 0.12; x.fill(); x.globalAlpha = 1; }
      mono(x, 8); x.fillStyle = act ? g.A : (past ? g.G : g.B);
      x.fillText(tiers[i], 24, y + 15);
      mono(x, 7.5); x.fillStyle = act ? g.A : g.G;
      x.globalAlpha = past ? 0.35 : 1;
      x.fillText(conf[i], g.w - 64, y + 15);
      x.globalAlpha = 1;
      if (past) {
        x.strokeStyle = g.G; x.globalAlpha = 0.4; x.lineWidth = 1;
        x.beginPath(); x.moveTo(24, y + 11); x.lineTo(g.w - 100, y + 11); x.stroke();
        x.globalAlpha = 1;
      }
    }
    foot(g, 'the answer carries how much to trust it', g.A);
  };

  /* ---------------- interface ---------------- */

  // The arithmetic no eye catches on a wide monitor: three columns with a
  // floor wider than the container they sit in.
  D.linter = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    // The viewport narrows, and at some width the grid stops fitting.
    var wide = 0.5 + 0.5 * Math.sin(t * 0.0006);
    var container = 150 + wide * 200;
    var cols = 3, colW = 74, gap = 8;
    var need = cols * colW + (cols - 1) * gap;
    var overflows = need > container;

    cap(g, 'minmax(74px, 1fr) × 3, gap 8');

    var sx = 16, y = g.h * 0.36;
    // the container
    x.strokeStyle = overflows ? g.A : g.L;
    x.lineWidth = 1.4; x.setLineDash([4, 3]);
    x.strokeRect(sx, y - 6, container, 40);
    x.setLineDash([]);
    mono(x, 7.5); x.fillStyle = g.G;
    x.fillText(Math.round(container) + 'px available', sx, y - 14);

    // the columns, which keep their floor regardless
    for (var i = 0; i < cols; i++) {
      var px = sx + i * (colW + gap);
      var out = px + colW > sx + container;
      x.fillStyle = out ? g.A : g.B;
      x.globalAlpha = out ? 0.75 : 0.3;
      x.fillRect(px, y, colW, 28);
      x.globalAlpha = 1;
    }

    mono(x, 8); x.fillStyle = overflows ? g.A : g.G;
    x.fillText('3×74 + 2×8 = ' + need + 'px', sx + container + 12, y + 18);

    foot(g, overflows ? 'overflows by ' + Math.round(need - container) + 'px — invisible on a desktop'
                      : 'fits, for now', overflows ? g.A : g.G);
  };

  // Twelve columns cannot express a fifth; sixty can.
  D.grid = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    cap(g, 'split this row 20 / 80');
    var want = 0.2;

    function bar(y, cols, label, exact) {
      var sx = 16, sw = g.w - 32, cw = sw / cols;
      var raw = cols * want, taken = Math.round(raw);
      x.fillStyle = g.A; x.globalAlpha = exact ? 0.85 : 0.5;
      x.fillRect(sx, y, taken * cw, 22);
      x.fillStyle = g.L; x.globalAlpha = 0.3;
      x.fillRect(sx + taken * cw, y, sw - taken * cw, 22);
      x.globalAlpha = 1;
      x.strokeStyle = g.I; x.lineWidth = 1;
      for (var i = 1; i < cols; i++) {
        x.globalAlpha = cols > 20 ? 0.35 : 1;
        x.beginPath(); x.moveTo(sx + i * cw, y); x.lineTo(sx + i * cw, y + 22); x.stroke();
      }
      x.globalAlpha = 1;
      // where 20% actually falls
      x.strokeStyle = exact ? g.A : g.B;
      x.setLineDash([3, 3]); x.lineWidth = 1.4;
      x.beginPath(); x.moveTo(sx + sw * want, y - 5); x.lineTo(sx + sw * want, y + 27); x.stroke();
      x.setLineDash([]);
      mono(x, 8); x.fillStyle = exact ? g.A : g.B;
      x.fillText(label, sx, y - 9);
      mono(x, 7.5); x.fillStyle = exact ? g.A : g.B;
      x.fillText(exact ? 'lands exactly' : 'off by ' + Math.abs(raw - taken).toFixed(1) + ' col',
                 sx + sw - 72, y - 9);
    }
    bar(g.h * 0.32, 12, '12 columns → 2.4', false);
    bar(g.h * 0.66, 60, '60 columns → 12', true);
    foot(g, 'every 5% is exactly three columns of sixty', g.A);
  };

  // Colour every healthy state and the one failure disappears.
  D.nocolor = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var loud = Math.floor(t / 3600) % 2 === 0;
    cap(g, loud ? 'green for healthy' : 'normal has no colour', loud ? g.G : g.A);

    var cols = 8, rows = 3;
    var cw = (g.w - 32) / cols, ch = (g.h * 0.44) / rows;
    var badIdx = 13;
    for (var i = 0; i < cols * rows; i++) {
      var px = 16 + (i % cols) * cw, py = g.h * 0.28 + Math.floor(i / cols) * ch;
      var bad = i === badIdx;
      if (bad) {
        x.fillStyle = '#c0503a';
        x.globalAlpha = loud ? 1 : 1;
      } else {
        x.fillStyle = loud ? '#4f9a63' : g.B;
        x.globalAlpha = loud ? 0.85 : 0.22;
      }
      x.fillRect(px, py, cw - 6, ch - 7);
      x.globalAlpha = 1;
    }
    // A ring that marks where the problem is, so the point is unmissable.
    var bx = 16 + (badIdx % cols) * cw, by = g.h * 0.28 + Math.floor(badIdx / cols) * ch;
    if (!loud) {
      x.strokeStyle = '#c0503a'; x.lineWidth = 1.5;
      x.globalAlpha = 0.5 + Math.sin(t * 0.005) * 0.3;
      x.strokeRect(bx - 4, by - 4, cw + 2, ch + 1);
      x.globalAlpha = 1;
    }
    foot(g, loud ? 'twenty-three green patches — where is the problem?'
                 : 'colour only where something is wrong',
         loud ? g.G : g.A);
  };

  /* ---------------- protocols and data ---------------- */

  // The server names a widget; the phone knows how to draw it.
  D.manifest = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var p = (t * 0.00022) % 1;
    cap(g, 'GET /manifest');
    var kinds = ['button', 'slider', 'toggle', 'button'];

    var sx = 16, sw = g.w * 0.34;
    var read = Math.min(4, Math.floor(p * 9));
    for (var i = 0; i < 4; i++) {
      var on = i < read, y = 34 + i * 20;
      x.strokeStyle = on ? g.A : g.L;
      x.globalAlpha = on ? 1 : 0.3;
      x.beginPath(); x.roundRect(sx, y, sw, 15, 2); x.stroke();
      mono(x, 7.5); x.fillStyle = on ? g.A : g.G;
      x.fillText('"' + kinds[i] + '"', sx + 6, y + 11);
      x.globalAlpha = 1;
    }

    var px = g.w * 0.56, pw = g.w * 0.36;
    x.strokeStyle = g.L; x.lineWidth = 1.2;
    x.beginPath(); x.roundRect(px, 28, pw, g.h - 58, 6); x.stroke();

    var shown = Math.max(0, Math.min(4, Math.floor((p - 0.36) * 10)));
    for (var k = 0; k < shown; k++) {
      var age = Math.min(1, (p - 0.36) * 10 - k);
      var ty = 36 + k * ((g.h - 76) / 4);
      var tw = pw - 16;
      x.globalAlpha = ease(age);
      x.fillStyle = g.S;
      x.beginPath(); x.roundRect(px + 8, ty, tw, (g.h - 76) / 4 - 6, 3); x.fill();
      var cx2 = px + 8 + tw / 2, cy2 = ty + ((g.h - 76) / 4 - 6) / 2;
      x.strokeStyle = g.A; x.fillStyle = g.A; x.lineWidth = 1.2;
      if (kinds[k] === 'button') {
        x.beginPath(); x.roundRect(cx2 - 16, cy2 - 6, 32, 12, 6); x.stroke();
      } else if (kinds[k] === 'slider') {
        x.beginPath(); x.moveTo(cx2 - 18, cy2); x.lineTo(cx2 + 18, cy2); x.stroke();
        x.beginPath(); x.arc(cx2 + Math.sin(t * 0.002) * 13, cy2, 4, 0, 6.284); x.fill();
      } else {
        x.beginPath(); x.roundRect(cx2 - 15, cy2 - 7, 30, 14, 7); x.stroke();
        x.beginPath(); x.arc(cx2 + (Math.sin(t * 0.0016) > 0 ? 7 : -7), cy2, 4.2, 0, 6.284); x.fill();
      }
      x.globalAlpha = 1;
    }
    foot(g, shown >= 4 ? 'a new capability is one dict entry' : 'building the grid…',
         shown >= 4 ? g.A : g.G);
  };

  // A longer sequence must not lose to the shorter one it starts with.
  D.combo = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var p = (t * 0.00026) % 1;
    var got = Math.min(3, Math.floor(p * 7));
    cap(g, 'W W is also the opening of W W + click');

    var keys = ['W', 'W', 'LMB'];
    for (var i = 0; i < 3; i++) {
      var kx = 16 + i * 44, on = i < got;
      var press = on ? Math.max(0, 1 - ((p * 7) - i)) * 2 : 0;
      x.fillStyle = on ? g.S : 'transparent';
      x.strokeStyle = on ? g.A : g.L;
      x.globalAlpha = on ? 1 : 0.3; x.lineWidth = 1;
      x.beginPath(); x.roundRect(kx, 30 + press, 36, 24, 3); x.fill(); x.stroke();
      mono(x, 9); x.fillStyle = on ? g.A : g.G;
      x.textAlign = 'center'; x.fillText(keys[i], kx + 18, 46 + press); x.textAlign = 'left';
      x.globalAlpha = 1;
    }

    // The two candidates, and which one wins.
    var waiting = p > 0.4 && p < 0.58;
    var resolved = p >= 0.58;
    var y1 = g.h * 0.55, y2 = g.h * 0.75;

    x.strokeStyle = resolved ? g.L : g.G;
    x.globalAlpha = resolved ? 0.3 : 0.6; x.lineWidth = 1;
    x.beginPath(); x.roundRect(16, y1, g.w * 0.4, 20, 3); x.stroke();
    mono(x, 8); x.fillStyle = resolved ? g.G : g.B;
    x.fillText('dash', 24, y1 + 14);
    if (resolved) {
      x.strokeStyle = g.G; x.beginPath();
      x.moveTo(24, y1 + 10); x.lineTo(16 + g.w * 0.4 - 8, y1 + 10); x.stroke();
    }
    x.globalAlpha = 1;

    x.strokeStyle = resolved ? g.A : g.G;
    x.lineWidth = resolved ? 1.6 : 1;
    x.globalAlpha = resolved ? 1 : 0.6;
    x.beginPath(); x.roundRect(16, y2, g.w * 0.52, 20, 3); x.stroke();
    if (resolved) { x.fillStyle = g.A; x.globalAlpha = 0.14; x.fill(); x.globalAlpha = 1; }
    mono(x, 8); x.fillStyle = resolved ? g.A : g.B;
    x.fillText('dash + strike', 24, y2 + 14);
    x.globalAlpha = 1;

    if (waiting) {
      var wq = (p - 0.4) / 0.18;
      x.fillStyle = g.L; x.globalAlpha = 0.3;
      x.fillRect(g.w - 96, 36, 80, 4); x.globalAlpha = 1;
      x.fillStyle = g.A; x.fillRect(g.w - 96, 36, 80 * (1 - wq), 4);
      mono(x, 7.5); x.fillStyle = g.G; x.fillText('5 ticks', g.w - 96, 30);
    }
    foot(g, resolved ? 'the longest match wins' : 'firing early makes the longer one unreachable',
         resolved ? g.A : g.G);
  };

  // One opaque parameter, four generations of format still arriving.
  D.deeplink = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var gens = [
      ['INN', 'CEH', 'KOBJ', 'FROM', 'TO'],
      ['CEH', 'KOBJ', 'FROM', 'TO'],
      ['KOBJ', 'FROM', 'TO'],
      ['CEH']
    ];
    var idx = Math.floor(t / 2100) % 4, parts = gens[idx];
    cap(g, 'startapp gives exactly one string');

    var sx = 16, sw = g.w - 32, y = g.h * 0.34;
    var bw = sw / parts.length;
    for (var i = 0; i < parts.length; i++) {
      var appear = Math.min(1, Math.max(0, ((t % 2100) / 400) - i * 0.3));
      x.globalAlpha = ease(appear);
      x.strokeStyle = g.A; x.lineWidth = 1.2;
      x.beginPath(); x.roundRect(sx + i * bw, y, bw - 4, 24, 3); x.stroke();
      x.fillStyle = g.A; x.globalAlpha = ease(appear) * 0.12; x.fill();
      x.globalAlpha = ease(appear);
      mono(x, 8); x.fillStyle = g.A; x.textAlign = 'center';
      x.fillText(parts[i], sx + i * bw + (bw - 4) / 2, y + 16);
      x.textAlign = 'left'; x.globalAlpha = 1;
    }

    // The parser branching on how many parts it got.
    var labels = ['current', 'pre-INN', 'pre-KOBJ', 'oldest'];
    for (var k = 0; k < 4; k++) {
      var ly = g.h * 0.62 + k * 15, on = k === idx;
      mono(x, 8); x.fillStyle = on ? g.A : g.G;
      x.globalAlpha = on ? 1 : 0.35;
      x.fillText((on ? '→ ' : '  ') + (5 - k) + ' parts · ' + labels[k], 16, ly);
      x.globalAlpha = 1;
    }
    foot(g, 'old links keep arriving — all four still parse', g.A);
  };

  // A populated field is never overwritten by an empty one.
  D.merge = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var fields = ['name', 'role', 'city', 'email'];
    var step = Math.floor(t / 1700) % 4;
    var states = [[1,0,0,0],[1,1,0,0],[1,1,0,1],[1,1,1,1]];
    var filled = states[step];
    var incoming = step > 0 ? states[step].map(function (v, i) { return v && !states[step-1][i]; }) : [1,0,0,0];
    cap(g, 'session ' + (step + 1) + ' arrives, partly filled');

    for (var i = 0; i < 4; i++) {
      var y = 32 + i * ((g.h - 62) / 4);
      var bh = (g.h - 62) / 4 - 7;
      x.strokeStyle = g.L; x.lineWidth = 1; x.globalAlpha = 0.5;
      x.beginPath(); x.roundRect(16, y, g.w - 32, bh, 3); x.stroke();
      x.globalAlpha = 1;
      if (filled[i]) {
        var fresh = incoming[i];
        var grow = fresh ? Math.min(1, ((t % 1700) / 500)) : 1;
        x.fillStyle = g.A; x.globalAlpha = fresh ? 0.85 : 0.45;
        x.fillRect(16, y, (g.w - 32) * 0.7 * ease(grow), bh);
        x.globalAlpha = 1;
      }
      mono(x, 8); x.fillStyle = filled[i] ? g.I : g.G;
      x.fillText(fields[i], 24, y + bh / 2 + 3);
      if (!filled[i]) {
        mono(x, 7.5); x.fillStyle = g.G; x.globalAlpha = 0.5;
        x.fillText('empty — left alone', g.w - 116, y + bh / 2 + 3);
        x.globalAlpha = 1;
      }
    }
    foot(g, 'a record can only gain information', g.A);
  };

  // A spreadsheet drawn as re-rendered blocks, not appended rows.
  D.sheet = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var blocks = 3, bw = (g.w - 32) / blocks;
    var redraw = (t * 0.00035) % blocks;
    var lit = Math.floor(redraw);
    cap(g, 'each poll is a block, re-rendered in place');

    for (var b = 0; b < blocks; b++) {
      var active = b === lit;
      var prog = active ? (redraw % 1) : 1;
      for (var cc = 0; cc < 3; cc++) {
        for (var r = 0; r < 5; r++) {
          var cellIdx = cc * 5 + r;
          var drawn = !active || cellIdx / 15 < prog;
          if (!drawn) continue;
          x.fillStyle = cc === 1 ? g.A : g.L;
          x.globalAlpha = active ? (cc === 1 ? 0.8 : 0.4) : (cc === 1 ? 0.3 : 0.18);
          x.fillRect(16 + b * bw + cc * (bw / 3.3), 34 + r * 14, bw / 3.3 - 4, 10);
          x.globalAlpha = 1;
        }
      }
      mono(x, 7.5); x.fillStyle = active ? g.A : g.G;
      x.globalAlpha = active ? 1 : 0.5;
      x.fillText('poll ' + (b + 1), 16 + b * bw, 26);
      x.globalAlpha = 1;
    }
    foot(g, 'offsets recomputed, cross-sheet links re-anchored', g.A);
  };

  /* ---------------- scheduler ---------------- */

  var live = [];

  document.querySelectorAll('canvas[data-demo]').forEach(function (canvas) {
    var fn = D[canvas.getAttribute('data-demo')];
    if (!fn) return;
    var note = canvas.closest('details');
    var entry = { c: canvas, fn: fn };
    fn(canvas, 0);
    if (!note || reduced.matches) return;
    note.addEventListener('toggle', function () {
      var i = live.indexOf(entry);
      if (note.open && i === -1) { live.push(entry); fn(canvas, performance.now()); }
      if (!note.open && i !== -1) live.splice(i, 1);
    });
  });

  if (!reduced.matches) {
    requestAnimationFrame(function loop(now) {
      if (!document.hidden) for (var i = 0; i < live.length; i++) live[i].fn(live[i].c, now);
      requestAnimationFrame(loop);
    });
  }

  window.addEventListener('resize', function () {
    for (var i = 0; i < live.length; i++) live[i].fn(live[i].c, performance.now());
  });
})();
