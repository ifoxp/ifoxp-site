/**
 * A small live demonstration inside every technical note.
 *
 * Each draws the one idea the note is about — not decoration. They share a
 * single scheduler and only animate while their note is open and the tab is
 * visible, so twenty notes never mean twenty running loops.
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
    if (c.width !== Math.round(w * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    return { ctx: ctx, w: w, h: h, A: col('--accent', '#cf9463'), L: col('--line', '#3a4250'),
             B: col('--body', '#a8afba'), H: col('--head', '#e9ecef'), G: col('--label', '#909aa6'),
             S: col('--surface', '#22262f'), I: col('--ink', '#1c2028') };
  }

  function mono(ctx, size) { ctx.font = size + 'px "JetBrains Mono", ui-monospace, monospace'; }

  var D = {};

  /* systems ---------------------------------------------------------- */

  // A UDP socket that sends nothing but still reveals the chosen interface.
  D.lanaddr = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx, p = (t * 0.0004) % 1;
    mono(x, 9); x.fillStyle = g.G;
    x.fillText('172.19.0.2', 10, 22);
    x.fillText('192.168.0.174', g.w - 92, 22);
    x.strokeStyle = g.L; x.setLineDash([3, 4]);
    x.beginPath(); x.moveTo(12, 40); x.lineTo(g.w - 12, 40); x.stroke(); x.setLineDash([]);
    x.fillStyle = g.A;
    x.beginPath(); x.arc(12 + (g.w - 24) * Math.min(1, p * 1.6), 40, 3, 0, 6.3); x.fill();
    x.fillStyle = g.G; mono(x, 8.5);
    x.fillText(p > 0.62 ? 'kernel picked the route — no packet sent' : 'connect() to the gateway…', 10, g.h - 12);
  };

  // Naive control hunts around a knee; a held reference does not.
  D.hysteresis = (function () {
    var a = [], b = [], peak = 0, held = 0, t = 0;
    return function (c) {
      var g = fit(c); if (!g) return; var x = g.ctx;
      t += 0.05;
      var temp = 0.5 + Math.sin(t) * 0.1 + Math.sin(t * 2.7) * 0.035;
      if (temp > peak) { peak = temp; held = temp; } else if (temp < peak - 0.07) { peak = temp; held = temp; }
      a.push(temp); b.push(held);
      if (a.length > 110) { a.shift(); b.shift(); }
      function line(arr, col, w) {
        x.strokeStyle = col; x.lineWidth = w; x.beginPath();
        for (var i = 0; i < arr.length; i++) {
          var px = (i / 109) * g.w, py = g.h - 20 - arr[i] * (g.h - 44);
          i ? x.lineTo(px, py) : x.moveTo(px, py);
        }
        x.stroke();
      }
      line(a, g.L, 1.3); line(b, g.A, 2);
      mono(x, 8.5); x.fillStyle = g.G;
      x.fillText('naive', 8, g.h - 6); x.fillStyle = g.A; x.fillText('held reference', 52, g.h - 6);
    };
  })();

  // One thread renders while another learns; the handoff is a snapshot list.
  D.threads = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var rows = [['main thread — renders', g.A], ['training thread', g.B]];
    for (var i = 0; i < 2; i++) {
      var y = 34 + i * 40;
      mono(x, 8.5); x.fillStyle = g.G; x.fillText(rows[i][0], 10, y - 10);
      x.strokeStyle = g.L; x.lineWidth = 6; x.lineCap = 'round';
      x.beginPath(); x.moveTo(12, y); x.lineTo(g.w - 12, y); x.stroke();
      // the main thread ticks every frame, training lands in chunks
      var n = i === 0 ? 26 : 5;
      for (var k = 0; k < n; k++) {
        var ph = ((t * (i === 0 ? 0.0012 : 0.0004)) + k / n) % 1;
        x.fillStyle = rows[i][1];
        x.globalAlpha = 0.9;
        x.beginPath(); x.arc(12 + (g.w - 24) * ph, y, i === 0 ? 2 : 3.4, 0, 6.3); x.fill();
      }
      x.globalAlpha = 1;
    }
    mono(x, 8); x.fillStyle = g.G;
    x.fillText('snapshots pass under a mutex', 10, g.h - 10);
  };

  // replace() keeps the current UTC offset, so a boundary slides.
  D.timezone = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var flip = Math.floor(t / 2200) % 2;
    mono(x, 9);
    x.fillStyle = g.G; x.fillText('1 Jan 00:00 local', 10, 22);
    var bx = 10, bw = g.w - 20, y = 40;
    x.strokeStyle = g.L; x.strokeRect(bx, y, bw, 22);
    var off = flip ? 0 : bw * 0.11;
    x.fillStyle = flip ? g.A : g.L;
    x.fillRect(bx + off, y, 3, 22);
    mono(x, 8.5); x.fillStyle = flip ? g.A : g.G;
    x.fillText(flip ? 'correct — built in the target zone' : 'off by an hour — kept August’s +03', 10, g.h - 12);
  };

  /* security --------------------------------------------------------- */

  // Concatenation has an ambiguous boundary; HMAC always returns 32 bytes.
  D.pepper = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var flip = Math.floor(t / 2400) % 2;
    mono(x, 9); x.fillStyle = g.G;
    x.fillText(flip ? 'HMAC(key, password)' : 'password + pepper', 10, 22);
    var y = 38, seg = flip ? [g.w - 20] : [(g.w - 20) * 0.55, (g.w - 20) * 0.45];
    var xoff = 10;
    for (var i = 0; i < seg.length; i++) {
      x.fillStyle = i === 0 ? g.A : g.L;
      x.globalAlpha = flip ? 0.85 : 0.6;
      x.fillRect(xoff, y, seg[i] - 2, 16);
      xoff += seg[i];
    }
    x.globalAlpha = 1;
    mono(x, 8.5); x.fillStyle = flip ? g.A : g.G;
    x.fillText(flip ? 'always 32 bytes' : 'where does one end?', 10, g.h - 12);
  };

  // A key you cannot extract can still be asked to decrypt.
  D.origin = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var same = Math.floor(t / 2600) % 2 === 0;
    mono(x, 8.5);
    var boxes = [['panel page', 10], ['vault key', g.w / 2 + 6]];
    for (var i = 0; i < 2; i++) {
      x.strokeStyle = i === 1 ? g.A : g.L;
      x.strokeRect(boxes[i][1], 28, g.w / 2 - 22, 40);
      x.fillStyle = i === 1 ? g.A : g.G;
      x.fillText(boxes[i][0], boxes[i][1] + 8, 52);
    }
    x.strokeStyle = same ? g.A : g.L;
    x.setLineDash(same ? [] : [3, 4]);
    x.beginPath(); x.moveTo(g.w / 2 - 12, 48); x.lineTo(g.w / 2 + 6, 48); x.stroke();
    x.setLineDash([]);
    x.fillStyle = same ? g.A : g.G;
    x.fillText(same ? 'same origin — XSS can ask it to decrypt' : 'separate origin — unreachable', 10, g.h - 12);
  };

  /* agents ----------------------------------------------------------- */

  D.rays = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var ang = [5, -5, 20, -20, 40, -40, 65, -65, 90, -90, 110, -110, 140, -140];
    var cx = g.w / 2, cy = g.h / 2 + 4, sweep = Math.sin(t * 0.0012) * 14;
    var len = Math.min(g.w, g.h) * 0.38;
    for (var i = 0; i < ang.length; i++) {
      var a = (ang[i] + sweep - 90) * Math.PI / 180;
      var rear = Math.abs(ang[i]) >= 110;
      x.strokeStyle = rear ? g.A : g.L;
      x.globalAlpha = rear ? 0.75 : 0.45;
      x.lineWidth = 1;
      x.beginPath(); x.moveTo(cx, cy);
      x.lineTo(cx + Math.cos(a) * len, cy + Math.sin(a) * len); x.stroke();
    }
    x.globalAlpha = 1;
    x.save(); x.translate(cx, cy); x.rotate(sweep * Math.PI / 180);
    x.fillStyle = g.A; x.fillRect(-3.5, -6, 7, 12); x.restore();
    mono(x, 8); x.fillStyle = g.G;
    x.fillText('no ray at 0° or 180° — they carry nothing', 8, g.h - 8);
  };

  // The model's own saturation estimate drives the next strategy.
  D.saturation = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var p = (t * 0.00022) % 1, sat = Math.min(0.97, p * 1.1);
    var bx = 10, bw = g.w - 20, y = 34;
    x.fillStyle = g.L; x.globalAlpha = 0.35; x.fillRect(bx, y, bw, 12); x.globalAlpha = 1;
    x.fillStyle = g.A; x.fillRect(bx, y, bw * sat, 12);
    [[0.3, 'expand'], [0.6, 'out of box'], [0.9, 'stop']].forEach(function (m) {
      x.strokeStyle = g.G; x.globalAlpha = 0.6;
      x.beginPath(); x.moveTo(bx + bw * m[0], y - 4); x.lineTo(bx + bw * m[0], y + 16); x.stroke();
      x.globalAlpha = 1; mono(x, 7.5); x.fillStyle = g.G;
      x.fillText(m[1], bx + bw * m[0] - 6, y + 28);
    });
    mono(x, 9); x.fillStyle = g.A;
    x.fillText('saturation ' + sat.toFixed(2), bx, 22);
  };

  D.elo = (function () {
    var N = 9, rnd = [], nb = [], truth = [], t = 0;
    for (var i = 0; i < N; i++) { rnd.push(1200); nb.push(1200); truth.push(i / (N - 1)); }
    function duel(pool, a, b, k) {
      var e = 1 / (1 + Math.pow(10, (pool[b] - pool[a]) / 400));
      var w = truth[a] > truth[b] ? 1 : 0;
      pool[a] += k * (w - e); pool[b] += k * ((1 - w) - (1 - e));
    }
    return function (c) {
      var g = fit(c); if (!g) return; var x = g.ctx; t++;
      if (t % 3 === 0) {
        var a = Math.floor(Math.random() * N), b = Math.floor(Math.random() * N);
        if (a !== b) duel(rnd, a, b, 24);
        var ord = nb.map(function (v, i) { return i; }).sort(function (p, q) { return nb[q] - nb[p]; });
        var i2 = Math.floor(Math.random() * (N - 1));
        duel(nb, ord[i2], ord[i2 + 1], (nb[ord[i2]] > 1260 ? 40 : 24));
      }
      if (t > 800) { t = 0; for (var r = 0; r < N; r++) { rnd[r] = 1200; nb[r] = 1200; } }
      function bars(pool, y, cc, lbl) {
        mono(x, 8); x.fillStyle = g.G; x.fillText(lbl, 8, y - 5);
        var bw = (g.w - 16) / N;
        for (var i = 0; i < N; i++) {
          var v = Math.max(0.02, Math.min(1, (pool[i] - 1110) / 200));
          x.fillStyle = cc; x.globalAlpha = 0.3 + v * 0.6;
          x.fillRect(8 + i * bw, y + 26 - v * 26, bw - 3, v * 26); x.globalAlpha = 1;
        }
      }
      bars(rnd, 16, g.L, 'random pairs');
      bars(nb, 74, g.A, 'near-neighbour pairs');
    };
  })();

  // Throttle the rate, never the completeness: every call needs a result.
  D.toolresult = function (c, t) {
    var c5 = (t * 0.0003) % 1, g = fit(c); if (!g) return; var x = g.ctx;
    var n = 8, done = Math.floor(c5 * 11);
    mono(x, 8.5); x.fillStyle = g.G; x.fillText('8 tool calls, 5 at a time', 8, 18);
    for (var i = 0; i < n; i++) {
      var col2 = i < done ? g.A : (i < done + 5 ? g.B : g.L);
      x.fillStyle = col2; x.globalAlpha = i < done ? 0.9 : (i < done + 5 ? 0.5 : 0.25);
      x.fillRect(8 + i * ((g.w - 16) / n), 30, (g.w - 16) / n - 4, 22);
      x.globalAlpha = 1;
    }
    x.fillStyle = done >= n ? g.A : g.G; mono(x, 8.5);
    x.fillText(done >= n ? 'all answered — request valid' : 'a missing result would 400 the whole request', 8, g.h - 12);
  };

  // Cheap first, model last.
  D.ladder = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var steps = ['impersonated fetch', 'DOM proximity parse', 'model'];
    var cost = [0.1, 0.25, 1];
    var at = Math.floor(((t * 0.00035) % 1) * 4);
    for (var i = 0; i < 3; i++) {
      var y = 20 + i * 30, on = i <= at, hit = i === at;
      x.strokeStyle = hit ? g.A : g.L; x.lineWidth = hit ? 1.6 : 1;
      x.globalAlpha = on ? 1 : 0.4;
      x.strokeRect(8, y, (g.w - 16) * cost[i], 20);
      mono(x, 8.5); x.fillStyle = hit ? g.A : g.G;
      x.fillText(steps[i], 14, y + 14);
      x.globalAlpha = 1;
    }
    mono(x, 8); x.fillStyle = g.G;
    x.fillText(at >= 3 ? 'most pages never reach the model' : '', 8, g.h - 8);
  };

  D.cascade = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var tiers = ['local table', 'last message', 'live API call', 'synthetic id'];
    var conf = ['high', 'medium', 'low', 'lowest'];
    var at = Math.min(3, Math.floor(((t * 0.00035) % 1) * 6));
    for (var i = 0; i < 4; i++) {
      var y = 12 + i * 26, act = i === at, past = i < at;
      x.strokeStyle = act ? g.A : g.L; x.lineWidth = act ? 1.5 : 1;
      x.globalAlpha = past ? 0.35 : 1;
      x.strokeRect(8, y, g.w - 62, 20);
      mono(x, 8.5); x.fillStyle = act ? g.A : g.B; x.fillText(tiers[i], 14, y + 14);
      x.fillStyle = g.G; x.fillText(conf[i], g.w - 48, y + 14);
      x.globalAlpha = 1;
    }
  };

  /* interface -------------------------------------------------------- */

  // The arithmetic that no eye catches on a wide monitor.
  D.linter = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var canvasW = 210, need = 3 * 74 + 2 * 8;
    mono(x, 8.5); x.fillStyle = g.G;
    x.fillText('container 210px', 8, 16);
    x.strokeStyle = g.L; x.strokeRect(8, 22, canvasW, 26);
    var cw = 74, gap = 8, over = false;
    for (var i = 0; i < 3; i++) {
      var px = 8 + i * (cw + gap);
      over = px + cw > 8 + canvasW;
      x.fillStyle = over ? g.A : g.B;
      x.globalAlpha = over ? 0.85 : 0.4;
      x.fillRect(px, 22, cw, 26); x.globalAlpha = 1;
    }
    x.fillStyle = g.A; mono(x, 8.5);
    x.fillText('3×74 + 2×8 = ' + need + 'px — overflows by ' + (need - canvasW), 8, g.h - 12);
  };

  D.grid = function (c) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    function bar(y, cols, lbl) {
      var cw = (g.w - 16) / cols, taken = Math.round(cols * 0.2);
      x.fillStyle = g.A; x.globalAlpha = 0.85; x.fillRect(8, y, taken * cw, 18);
      x.fillStyle = g.L; x.globalAlpha = 0.4; x.fillRect(8 + taken * cw, y, (g.w - 16) - taken * cw, 18);
      x.globalAlpha = 1; x.strokeStyle = g.I; x.lineWidth = 1;
      for (var i = 1; i < cols; i++) { x.beginPath(); x.moveTo(8 + i * cw, y); x.lineTo(8 + i * cw, y + 18); x.stroke(); }
      mono(x, 8); x.fillStyle = g.G; x.fillText(lbl, 8, y - 5);
    }
    bar(18, 12, '12 cols → 2.4, rounds to 2');
    bar(72, 60, '60 cols → exactly 12');
  };

  // Twenty green patches make the one red patch invisible.
  D.nocolor = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var green = Math.floor(t / 2600) % 2 === 0;
    for (var i = 0; i < 24; i++) {
      var px = 10 + (i % 8) * ((g.w - 20) / 8), py = 20 + Math.floor(i / 8) * 26;
      var bad = i === 13;
      x.fillStyle = bad ? '#c0503a' : (green ? '#4f9a63' : g.B);
      x.globalAlpha = bad ? 1 : (green ? 0.8 : 0.35);
      x.fillRect(px, py, (g.w - 20) / 8 - 5, 18);
      x.globalAlpha = 1;
    }
    mono(x, 8.5); x.fillStyle = green ? g.G : g.A;
    x.fillText(green ? 'everything coloured — the red one hides' : 'normal has no colour', 10, g.h - 10);
  };

  /* protocols -------------------------------------------------------- */

  D.manifest = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var p = (t * 0.00025) % 1;
    mono(x, 8.5); x.fillStyle = g.G; x.fillText('/manifest', 8, 16);
    x.strokeStyle = g.L; x.strokeRect(8, 22, g.w * 0.3, g.h - 44);
    for (var i = 0; i < 5; i++) {
      var on = i < Math.floor(p * 9);
      x.fillStyle = on ? g.A : g.L; x.globalAlpha = on ? 0.85 : 0.3;
      x.fillRect(14, 30 + i * 12, g.w * 0.3 - 14, 5); x.globalAlpha = 1;
    }
    var px = g.w * 0.55, pw = g.w * 0.36;
    x.strokeStyle = g.L; x.strokeRect(px, 22, pw, g.h - 44);
    var shown = Math.max(0, Math.min(6, Math.floor((p - 0.35) * 14)));
    for (var k = 0; k < shown; k++) {
      var tw = (pw - 16) / 2, th = (g.h - 60) / 3;
      x.fillStyle = g.S; x.fillRect(px + 6 + (k % 2) * (tw + 4), 28 + Math.floor(k / 2) * (th + 4), tw, th);
      x.strokeStyle = g.A; x.globalAlpha = 0.55;
      x.strokeRect(px + 6 + (k % 2) * (tw + 4), 28 + Math.floor(k / 2) * (th + 4), tw, th);
      x.globalAlpha = 1;
    }
  };

  D.combo = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var seq = ['SPRINT', 'SPRINT', 'CLICK'], p = (t * 0.0003) % 1;
    var got = Math.min(3, Math.floor(p * 5));
    mono(x, 8); x.fillStyle = g.G; x.fillText('events the server can see', 8, 16);
    for (var i = 0; i < 3; i++) {
      var bx = 8 + i * ((g.w - 16) / 3), on = i < got;
      x.strokeStyle = on ? g.A : g.L; x.globalAlpha = on ? 1 : 0.35;
      x.strokeRect(bx, 24, (g.w - 16) / 3 - 6, 20);
      mono(x, 7.5); x.fillStyle = on ? g.H : g.G; x.fillText(seq[i], bx + 5, 38);
      x.globalAlpha = 1;
    }
    if (p > 0.55) {
      var waiting = p < 0.72;
      mono(x, 8.5); x.fillStyle = waiting ? g.G : g.A;
      x.fillText(waiting ? 'waiting 5 ticks…' : 'longest match: dash + strike', 8, g.h - 12);
      if (!waiting) { x.strokeStyle = g.A; x.strokeRect(8, g.h - 42, g.w * 0.62, 18); }
    }
  };

  D.deeplink = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var gens = [['INN', 'CEH', 'KOBJ', 'FROM', 'TO'], ['CEH', 'KOBJ', 'FROM', 'TO'], ['KOBJ', 'FROM', 'TO'], ['CEH']];
    var at = Math.floor(t / 1900) % 4, parts = gens[at];
    mono(x, 8.5); x.fillStyle = g.G;
    x.fillText('one opaque parameter, ' + parts.length + ' parts', 8, 16);
    var bw = (g.w - 16) / parts.length;
    for (var i = 0; i < parts.length; i++) {
      x.strokeStyle = g.A; x.globalAlpha = 0.7;
      x.strokeRect(8 + i * bw, 26, bw - 4, 22); x.globalAlpha = 1;
      mono(x, 7.5); x.fillStyle = g.A; x.fillText(parts[i], 8 + i * bw + 5, 40);
    }
    mono(x, 8); x.fillStyle = g.G;
    x.fillText('dispatch on length — all four generations still arrive', 8, g.h - 10);
  };

  // A populated field is never overwritten by an empty one.
  D.merge = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var fields = ['name', 'role', 'city', 'email'];
    var step = Math.floor(t / 1500) % 4;
    var filled = [[1, 0, 0, 0], [1, 1, 0, 0], [1, 1, 0, 1], [1, 1, 1, 1]][step];
    for (var i = 0; i < 4; i++) {
      var y = 14 + i * 24;
      x.strokeStyle = g.L; x.strokeRect(8, y, g.w - 16, 18);
      if (filled[i]) { x.fillStyle = g.A; x.globalAlpha = 0.75; x.fillRect(8, y, (g.w - 16) * 0.72, 18); x.globalAlpha = 1; }
      mono(x, 8); x.fillStyle = filled[i] ? g.I : g.G;
      x.fillText(fields[i], 14, y + 13);
    }
    mono(x, 8); x.fillStyle = g.G;
    x.fillText('fields only gain — never cleared', 8, g.h - 8);
  };

  // A spreadsheet drawn as blocks, not appended as rows.
  D.sheet = function (c, t) {
    var g = fit(c); if (!g) return; var x = g.ctx;
    var blocks = 3, bw = (g.w - 20) / blocks;
    var lit = Math.floor((t * 0.0004) % blocks);
    for (var b = 0; b < blocks; b++) {
      for (var cc = 0; cc < 3; cc++) {
        for (var r = 0; r < 4; r++) {
          x.fillStyle = (b === lit) ? g.A : g.L;
          x.globalAlpha = (b === lit) ? (cc === 1 ? 0.75 : 0.35) : 0.22;
          x.fillRect(10 + b * bw + cc * (bw / 3.4), 22 + r * 16, bw / 3.4 - 3, 12);
          x.globalAlpha = 1;
        }
      }
      mono(x, 7.5); x.fillStyle = (b === lit) ? g.A : g.G;
      x.fillText('poll ' + (b + 1), 10 + b * bw, 16);
    }
    mono(x, 8); x.fillStyle = g.G;
    x.fillText('each run re-renders its block in place', 10, g.h - 8);
  };

  /* scheduler --------------------------------------------------------- */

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
      if (note.open && i === -1) live.push(entry);
      if (!note.open && i !== -1) live.splice(i, 1);
    });
  });

  if (!reduced.matches) {
    requestAnimationFrame(function loop(now) {
      if (!document.hidden) for (var i = 0; i < live.length; i++) live[i].fn(live[i].c, now);
      requestAnimationFrame(loop);
    });
  }
})();
