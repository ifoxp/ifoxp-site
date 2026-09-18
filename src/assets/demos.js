/**
 * Small live demonstrations inside the technical notes.
 *
 * Each one animates only while its <details> is open and the tab is visible,
 * so a page with sixteen notes never runs sixteen loops. Everything is plain
 * canvas: no dependencies, and a note without a demo simply has no canvas.
 */
(function () {
  'use strict';

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');

  function colour(name, fallback) {
    var v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  }

  function setup(canvas) {
    var ctx = canvas.getContext('2d');
    if (!ctx) return null;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var rect = canvas.getBoundingClientRect();
    var w = Math.max(rect.width, 1), h = Math.max(rect.height, 1);
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx: ctx, w: w, h: h };
  }

  /* ------------------------------------------------------------------
     Hysteresis: a fan curve with and without a held reference point.
     The grey trace hunts up and down; the accent one does not.
     ------------------------------------------------------------------ */
  function hysteresis(canvas) {
    var s = setup(canvas);
    if (!s) return function () {};
    var t = 0, peak = 0, held = 0;
    var naive = [], damped = [];

    return function step() {
      var g = setup(canvas);
      if (!g) return;
      var ctx = g.ctx, w = g.w, h = g.h;
      t += 0.045;

      // Temperature oscillating right on a curve knee — the case that makes
      // a naive controller audible.
      var temp = 0.5 + Math.sin(t) * 0.09 + Math.sin(t * 2.7) * 0.03;

      var naiveRpm = temp;
      if (temp > peak) { peak = temp; held = temp; }
      else if (temp < peak - 0.06) { peak = temp; held = temp; }
      var dampedRpm = held;

      naive.push(naiveRpm); damped.push(dampedRpm);
      if (naive.length > 120) { naive.shift(); damped.shift(); }

      ctx.clearRect(0, 0, w, h);
      function trace(arr, col, width) {
        ctx.strokeStyle = col; ctx.lineWidth = width;
        ctx.lineJoin = 'round'; ctx.beginPath();
        for (var i = 0; i < arr.length; i++) {
          var x = (i / 119) * w;
          var y = h - 8 - arr[i] * (h - 22);
          i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
        }
        ctx.stroke();
      }
      trace(naive, colour('--line', '#3a4250'), 1.4);
      trace(damped, colour('--accent', '#cf9463'), 2);
    };
  }

  /* ------------------------------------------------------------------
     The ray fan: eighteen sensors, with the two deliberate gaps at 0°
     and 180° visible as absences.
     ------------------------------------------------------------------ */
  function rays(canvas) {
    var angles = [5, -5, 20, -20, 40, -40, 65, -65, 90, -90, 110, -110, 140, -140];
    var phase = 0;

    return function step() {
      var g = setup(canvas);
      if (!g) return;
      var ctx = g.ctx, w = g.w, h = g.h;
      phase += 0.012;
      ctx.clearRect(0, 0, w, h);

      var cx = w / 2, cy = h / 2 + 6;
      var len = Math.min(w, h) * 0.42;
      var sweep = Math.sin(phase) * 12;

      ctx.strokeStyle = colour('--line', '#3a4250');
      ctx.lineWidth = 1;
      for (var i = 0; i < angles.length; i++) {
        var a = (angles[i] + sweep - 90) * Math.PI / 180;
        var reach = len * (0.6 + 0.4 * Math.abs(Math.cos(a * 1.3 + phase)));
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.lineTo(cx + Math.cos(a) * reach, cy + Math.sin(a) * reach);
        ctx.stroke();
      }

      // The car
      ctx.fillStyle = colour('--accent', '#cf9463');
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(sweep * Math.PI / 180);
      ctx.fillRect(-4, -7, 8, 14);
      ctx.restore();
    };
  }

  /* ------------------------------------------------------------------
     Twelve columns cannot express 20/80; sixty can. The top bar shows
     the rounding error, the bottom one lands exactly.
     ------------------------------------------------------------------ */
  function grid(canvas) {
    var drawn = false;
    return function step() {
      if (drawn) return;
      var g = setup(canvas);
      if (!g) return;
      drawn = true;
      var ctx = g.ctx, w = g.w, h = g.h;
      ctx.clearRect(0, 0, w, h);

      function bar(y, cols, want, label) {
        var cw = w / cols;
        var exact = cols * want;
        var taken = Math.round(exact);
        ctx.fillStyle = colour('--accent', '#cf9463');
        ctx.globalAlpha = 0.9;
        ctx.fillRect(0, y, taken * cw, 16);
        ctx.globalAlpha = 0.25;
        ctx.fillStyle = colour('--soft', '#8c94a1');
        ctx.fillRect(taken * cw, y, w - taken * cw, 16);
        ctx.globalAlpha = 1;

        ctx.strokeStyle = colour('--ink', '#1c2028');
        ctx.lineWidth = 1;
        for (var i = 1; i < cols; i++) {
          ctx.beginPath(); ctx.moveTo(i * cw, y); ctx.lineTo(i * cw, y + 16); ctx.stroke();
        }
        ctx.fillStyle = colour('--label', '#909aa6');
        ctx.font = '10px ui-monospace, monospace';
        ctx.fillText(label, 0, y - 5);
      }

      bar(16, 12, 0.2, '12 cols → 2.4 = rounds to 2');
      bar(64, 60, 0.2, '60 cols → 12 exactly');
    };
  }

  /* ------------------------------------------------------------------
     Elo pairing: random duels settle slowly because most are foregone
     conclusions; pairing near-neighbours separates the field faster.
     ------------------------------------------------------------------ */
  function elo(canvas) {
    var t = 0;
    var N = 10;
    var randomPool = [], neighbourPool = [];
    for (var i = 0; i < N; i++) { randomPool.push(1200); neighbourPool.push(1200); }
    var truth = [];
    for (var j = 0; j < N; j++) truth.push(j / (N - 1));

    function duel(pool, a, b, k) {
      var exp = 1 / (1 + Math.pow(10, (pool[b] - pool[a]) / 400));
      var win = truth[a] > truth[b] ? 1 : 0;
      pool[a] += k * (win - exp);
      pool[b] += k * ((1 - win) - (1 - exp));
    }

    return function step() {
      var g = setup(canvas);
      if (!g) return;
      var ctx = g.ctx, w = g.w, h = g.h;
      t++;

      if (t % 4 === 0) {
        var a = Math.floor(Math.random() * N), b = Math.floor(Math.random() * N);
        if (a !== b) duel(randomPool, a, b, 24);
        // Neighbour pairing: sort by current rating, duel adjacent entries.
        var order = neighbourPool.map(function (v, i) { return i; })
          .sort(function (x, y) { return neighbourPool[y] - neighbourPool[x]; });
        var p = Math.floor(Math.random() * (N - 1));
        var elite = neighbourPool[order[p]] > 1260 || neighbourPool[order[p + 1]] > 1260;
        duel(neighbourPool, order[p], order[p + 1], elite ? 40 : 24);
      }
      if (t > 900) { t = 0; for (var r = 0; r < N; r++) { randomPool[r] = 1200; neighbourPool[r] = 1200; } }

      ctx.clearRect(0, 0, w, h);
      function bars(pool, y, c, lbl) {
        ctx.fillStyle = colour('--label', '#909aa6');
        ctx.font = '9px ui-monospace, monospace';
        ctx.fillText(lbl, 2, y - 6);
        var bw = (w - 8) / N;
        for (var i = 0; i < N; i++) {
          var v = Math.max(0, Math.min(1, (pool[i] - 1100) / 220));
          ctx.fillStyle = c;
          ctx.globalAlpha = 0.35 + v * 0.55;
          ctx.fillRect(4 + i * bw, y + 30 - v * 30, bw - 3, v * 30 + 1);
          ctx.globalAlpha = 1;
        }
      }
      bars(randomPool, 14, colour('--line', '#3a4250'), 'random pairs');
      bars(neighbourPool, 76, colour('--accent', '#cf9463'), 'near-neighbour pairs');
    };
  }

  /* ------------------------------------------------------------------
     The resolution cascade: each tier is tried in turn, and the answer
     carries how much it should be trusted.
     ------------------------------------------------------------------ */
  function cascade(canvas) {
    var t = 0;
    var tiers = ['local table', 'last message', 'live API call', 'synthetic id'];
    var conf = ['high', 'medium', 'low', 'lowest'];

    return function step() {
      var g = setup(canvas);
      if (!g) return;
      var ctx = g.ctx, w = g.w, h = g.h;
      t += 1;
      var cycle = (t / 260) % 1;
      var reached = Math.min(tiers.length - 1, Math.floor(cycle * 6));

      ctx.clearRect(0, 0, w, h);
      for (var i = 0; i < tiers.length; i++) {
        var y = 10 + i * 27;
        var done = i < reached, active = i === reached;
        ctx.strokeStyle = active ? colour('--accent', '#cf9463') : colour('--line', '#3a4250');
        ctx.globalAlpha = done ? 0.4 : 1;
        ctx.lineWidth = active ? 1.6 : 1;
        ctx.strokeRect(4, y, w - 60, 20);
        ctx.fillStyle = active ? colour('--accent', '#cf9463') : colour('--body', '#a8afba');
        ctx.font = '9px ui-monospace, monospace';
        ctx.fillText(tiers[i], 10, y + 14);
        ctx.fillStyle = colour('--label', '#909aa6');
        ctx.fillText(conf[i], w - 50, y + 14);
        ctx.globalAlpha = 1;
      }
    };
  }

  var BUILDERS = {
    hysteresis: hysteresis,
    rays: rays,
    grid: grid,
    elo: elo,
    cascade: cascade
  };

  var active = [];

  function tick() {
    if (!document.hidden) {
      for (var i = 0; i < active.length; i++) active[i].step();
    }
    requestAnimationFrame(tick);
  }

  document.querySelectorAll('canvas[data-demo]').forEach(function (canvas) {
    var kind = canvas.getAttribute('data-demo');
    var make = BUILDERS[kind];
    if (!make) return;
    var step = make(canvas);
    var entry = { step: step };
    var note = canvas.closest('details');
    if (!note) return;

    function sync() {
      var idx = active.indexOf(entry);
      if (note.open && idx === -1) {
        active.push(entry);
        step();
      } else if (!note.open && idx !== -1) {
        active.splice(idx, 1);
      }
    }
    // A still frame renders immediately; motion only runs while open.
    note.addEventListener('toggle', function () {
      if (reduced.matches) { if (note.open) step(); return; }
      sync();
    });
  });

  if (!reduced.matches) requestAnimationFrame(tick);
})();
