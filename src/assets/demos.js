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

  var BUILDERS = { hysteresis: hysteresis, rays: rays, grid: grid };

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
