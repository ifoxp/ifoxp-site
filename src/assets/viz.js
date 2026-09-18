/**
 * Per-project visualisations.
 *
 * Every project on this page gets a canvas that animates the one mechanism
 * that makes it interesting, rather than a screenshot. They are written as a
 * registry of small draw functions sharing one scheduler, so adding a project
 * means adding one entry here and one `viz` key in projects.json.
 *
 * Only what is on screen animates: an IntersectionObserver starts and stops
 * each canvas, so scrolling past a project costs nothing. No dependencies.
 */
(function () {
  'use strict';

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');

  function col(name, fallback) {
    var v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  }

  function fit(canvas) {
    var ctx = canvas.getContext('2d');
    if (!ctx) return null;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var r = canvas.getBoundingClientRect();
    var w = Math.max(r.width, 1), h = Math.max(r.height, 1);
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    return { ctx: ctx, w: w, h: h };
  }

  function rng(seed) {
    var s = seed >>> 0;
    return function () {
      s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0;
      return s / 4294967296;
    };
  }

  /* =================================================================
     HOME SERVER PANEL — three machines, one domain
     Requests leave the browser, pass the single entry point, and fan
     out to whichever machine owns that service.
     ================================================================= */
  function homelab(c, t) {
    var g = fit(c); if (!g) return;
    var ctx = g.ctx, w = g.w, h = g.h;
    var accent = col('--accent', '#cf9463'),
        line = col('--line', '#3a4250'),
        head = col('--head', '#e9ecef'),
        label = col('--label', '#909aa6');

    var entry = { x: w * 0.3, y: h / 2 };
    var nodes = [
      { x: w * 0.75, y: h * 0.22, n: 'proxmox' },
      { x: w * 0.8,  y: h * 0.5,  n: 'vm 100' },
      { x: w * 0.75, y: h * 0.78, n: 'lxc 101' }
    ];

    ctx.strokeStyle = line;
    ctx.lineWidth = 1;
    for (var i = 0; i < nodes.length; i++) {
      ctx.beginPath();
      ctx.moveTo(entry.x, entry.y);
      ctx.lineTo(nodes[i].x, nodes[i].y);
      ctx.stroke();
    }

    // Packets: each takes the same path in, then diverges.
    for (var k = 0; k < 6; k++) {
      var p = ((t * 0.00035) + k / 6) % 1;
      var target = nodes[k % 3];
      var x, y;
      if (p < 0.45) {
        var q = p / 0.45;
        x = w * 0.04 + (entry.x - w * 0.04) * q;
        y = entry.y;
      } else {
        var q2 = (p - 0.45) / 0.55;
        x = entry.x + (target.x - entry.x) * q2;
        y = entry.y + (target.y - entry.y) * q2;
      }
      ctx.fillStyle = accent;
      ctx.globalAlpha = p < 0.06 || p > 0.94 ? 0 : 0.85;
      ctx.beginPath();
      ctx.arc(x, y, 2.4, 0, 6.284);
      ctx.fill();
    }
    ctx.globalAlpha = 1;

    // The single entry point
    ctx.strokeStyle = accent;
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(entry.x, entry.y, 9, 0, 6.284);
    ctx.stroke();
    ctx.fillStyle = label;
    ctx.font = '9px ui-monospace, monospace';
    ctx.textAlign = 'center';
    ctx.fillText('nginx', entry.x, entry.y + 24);

    ctx.textAlign = 'left';
    for (var j = 0; j < nodes.length; j++) {
      ctx.fillStyle = head;
      ctx.fillRect(nodes[j].x - 5, nodes[j].y - 5, 10, 10);
      ctx.fillStyle = label;
      ctx.fillText(nodes[j].n, nodes[j].x + 12, nodes[j].y + 3);
    }
  }

  /* =================================================================
     AI_RACING — the sensor fan sweeping a corner
     ================================================================= */
  function racing(c, t) {
    var g = fit(c); if (!g) return;
    var ctx = g.ctx, w = g.w, h = g.h;
    var accent = col('--accent', '#cf9463'),
        line = col('--line', '#3a4250'),
        body = col('--body', '#a8afba');

    // A corner of track. The radius is derived from the smaller side and the
    // stroke width is included, so the band never clips at any canvas size.
    var cx = w * 0.5, cy = h * 0.52;
    var band = 14;
    var r = Math.max(24, Math.min(w, h) * 0.5 - band - 10);
    ctx.strokeStyle = line;
    ctx.lineWidth = band;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.arc(cx, cy, r, Math.PI * 0.62, Math.PI * 1.78);
    ctx.stroke();

    var phase = t * 0.0009;
    var pos = Math.PI * 0.95 + Math.sin(phase) * 0.42;
    var px = cx + Math.cos(pos) * r;
    var py = cy + Math.sin(pos) * r;
    var heading = pos + Math.PI / 2;

    var angles = [5, -5, 20, -20, 40, -40, 65, -65, 90, -90, 110, -110, 140, -140];
    ctx.lineWidth = 1;
    ctx.lineCap = 'butt';
    for (var i = 0; i < angles.length; i++) {
      var a = heading + angles[i] * Math.PI / 180;
      var reach = 14 + Math.min(30, r * 0.32) * Math.abs(Math.cos(angles[i] * Math.PI / 180));
      ctx.strokeStyle = Math.abs(angles[i]) >= 110 ? accent : body;
      ctx.globalAlpha = Math.abs(angles[i]) >= 110 ? 0.55 : 0.3;
      ctx.beginPath();
      ctx.moveTo(px, py);
      ctx.lineTo(px + Math.cos(a) * reach, py + Math.sin(a) * reach);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;

    ctx.save();
    ctx.translate(px, py);
    ctx.rotate(heading);
    ctx.fillStyle = accent;
    ctx.fillRect(-3.5, -6, 7, 12);
    ctx.restore();
  }

  /* =================================================================
     PCCONTROLLE — the phone builds its grid from the manifest
     ================================================================= */
  function manifest(c, t) {
    var g = fit(c); if (!g) return;
    var ctx = g.ctx, w = g.w, h = g.h;
    var accent = col('--accent', '#cf9463'),
        line = col('--line', '#3a4250'),
        label = col('--label', '#909aa6'),
        surface = col('--surface', '#22262f');

    var cycle = (t * 0.00022) % 1;

    // Server side
    ctx.strokeStyle = line;
    ctx.lineWidth = 1;
    ctx.strokeRect(w * 0.06, h * 0.25, w * 0.26, h * 0.5);
    ctx.fillStyle = label;
    ctx.font = '9px ui-monospace, monospace';
    ctx.fillText('/manifest', w * 0.06, h * 0.2);

    for (var i = 0; i < 5; i++) {
      ctx.fillStyle = i < Math.floor(cycle * 9) ? accent : line;
      ctx.globalAlpha = i < Math.floor(cycle * 9) ? 0.8 : 0.3;
      ctx.fillRect(w * 0.09, h * 0.31 + i * 13, w * 0.2, 5);
    }
    ctx.globalAlpha = 1;

    // Phone
    var px = w * 0.56, py = h * 0.16, pw = w * 0.34, ph = h * 0.68;
    ctx.strokeStyle = line;
    ctx.strokeRect(px, py, pw, ph);

    // Tiles appear as the manifest is read
    var shown = Math.max(0, Math.min(8, Math.floor((cycle - 0.35) * 16)));
    var tw = (pw - 20) / 2, th = (ph - 24) / 4;
    for (var k = 0; k < 8; k++) {
      if (k >= shown) break;
      var tx = px + 7 + (k % 2) * (tw + 6);
      var ty = py + 8 + Math.floor(k / 2) * (th + 4);
      ctx.fillStyle = surface;
      ctx.fillRect(tx, ty, tw, th - 4);
      ctx.strokeStyle = accent;
      ctx.globalAlpha = 0.5;
      ctx.strokeRect(tx, ty, tw, th - 4);
      ctx.globalAlpha = 1;
    }

    if (cycle > 0.12 && cycle < 0.4) {
      ctx.strokeStyle = accent;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(w * 0.33, h * 0.5);
      ctx.lineTo(px, h * 0.5);
      ctx.stroke();
      ctx.setLineDash([]);
    }
  }

  /* =================================================================
     MAGICPLUGIN — observable events resolve into the longest combo
     ================================================================= */
  function combo(c, t) {
    var g = fit(c); if (!g) return;
    var ctx = g.ctx, w = g.w, h = g.h;
    var accent = col('--accent', '#cf9463'),
        line = col('--line', '#3a4250'),
        head = col('--head', '#e9ecef'),
        label = col('--label', '#909aa6');

    var seq = ['SPRINT', 'SPRINT', 'CLICK'];
    var cycle = (t * 0.00028) % 1;
    var arrived = Math.min(seq.length, Math.floor(cycle * 5));

    ctx.font = '9px ui-monospace, monospace';
    ctx.fillStyle = label;
    ctx.fillText('events the server can see', w * 0.06, h * 0.2);

    for (var i = 0; i < seq.length; i++) {
      var x = w * 0.06 + i * (w * 0.2);
      var on = i < arrived;
      ctx.strokeStyle = on ? accent : line;
      ctx.globalAlpha = on ? 1 : 0.35;
      ctx.strokeRect(x, h * 0.3, w * 0.17, 22);
      ctx.fillStyle = on ? head : label;
      ctx.font = '8px ui-monospace, monospace';
      ctx.fillText(seq[i], x + 6, h * 0.3 + 14);
      ctx.globalAlpha = 1;
    }

    // The five-tick wait, then the longest match wins
    if (cycle > 0.55) {
      var waiting = cycle < 0.72;
      ctx.fillStyle = label;
      ctx.font = '9px ui-monospace, monospace';
      ctx.fillText(waiting ? 'waiting 5 ticks…' : 'longest match', w * 0.06, h * 0.62);

      if (!waiting) {
        ctx.strokeStyle = accent;
        ctx.lineWidth = 1.5;
        ctx.strokeRect(w * 0.06, h * 0.7, w * 0.54, 24);
        ctx.fillStyle = accent;
        ctx.font = '9px ui-monospace, monospace';
        ctx.fillText('dash + strike', w * 0.1, h * 0.7 + 16);
      }
    }
  }

  /* =================================================================
     ALEX — speech starts before the action finishes
     ================================================================= */
  function assistant(c, t) {
    var g = fit(c); if (!g) return;
    var ctx = g.ctx, w = g.w, h = g.h;
    var accent = col('--accent', '#cf9463'),
        line = col('--line', '#3a4250'),
        label = col('--label', '#909aa6'),
        body = col('--body', '#a8afba');

    var cycle = (t * 0.00025) % 1;

    // Waveform
    ctx.strokeStyle = cycle < 0.25 ? accent : line;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    for (var x = 0; x < w * 0.3; x++) {
      var amp = cycle < 0.25 ? Math.sin(x * 0.28 + t * 0.006) * (10 * Math.sin(x / (w * 0.3) * Math.PI)) : 0;
      var y = h * 0.3 + amp;
      x ? ctx.lineTo(w * 0.05 + x, y) : ctx.moveTo(w * 0.05 + x, y);
    }
    ctx.stroke();

    ctx.font = '9px ui-monospace, monospace';
    ctx.fillStyle = label;

    // Two tracks leaving one model call
    var trackY = [h * 0.58, h * 0.8];
    var names = ['speak_response', 'plugin call'];
    for (var i = 0; i < 2; i++) {
      var start = 0.3;
      var dur = i === 0 ? 0.18 : 0.5;
      var p = Math.max(0, Math.min(1, (cycle - start) / dur));
      ctx.strokeStyle = line;
      ctx.lineWidth = 5;
      ctx.lineCap = 'round';
      ctx.globalAlpha = 0.25;
      ctx.beginPath();
      ctx.moveTo(w * 0.05, trackY[i]);
      ctx.lineTo(w * 0.72, trackY[i]);
      ctx.stroke();
      ctx.globalAlpha = 1;
      ctx.strokeStyle = i === 0 ? accent : body;
      ctx.beginPath();
      ctx.moveTo(w * 0.05, trackY[i]);
      ctx.lineTo(w * 0.05 + (w * 0.67) * p, trackY[i]);
      ctx.stroke();
      ctx.fillStyle = label;
      ctx.fillText(names[i], w * 0.05, trackY[i] - 10);
      if (p >= 1) {
        ctx.fillStyle = i === 0 ? accent : body;
        ctx.fillText(i === 0 ? 'speaking' : 'done', w * 0.75, trackY[i] + 3);
      }
    }
  }

  /* =================================================================
     HELLRUNNER — each run leaves a clone behind
     ================================================================= */
  function clones(c, t) {
    var g = fit(c); if (!g) return;
    var ctx = g.ctx, w = g.w, h = g.h;
    var accent = col('--accent', '#cf9463'),
        line = col('--line', '#3a4250'),
        body = col('--body', '#a8afba');

    var lanes = 4;
    var cycle = (t * 0.00018) % 1;
    var active = Math.floor(cycle * lanes);

    ctx.lineWidth = 1;
    for (var i = 0; i < lanes; i++) {
      var y = h * 0.22 + i * (h * 0.19);
      ctx.strokeStyle = line;
      ctx.globalAlpha = 0.5;
      ctx.beginPath();
      ctx.moveTo(w * 0.06, y);
      ctx.lineTo(w * 0.94, y);
      ctx.stroke();
      ctx.globalAlpha = 1;

      var isActive = i === active;
      var prog = isActive ? (cycle * lanes) % 1 : (i < active ? 1 : 0);
      if (prog <= 0) continue;

      // The runner's path, with a small bob so it reads as running
      ctx.strokeStyle = isActive ? accent : body;
      ctx.globalAlpha = isActive ? 1 : 0.35;
      ctx.lineWidth = isActive ? 2 : 1.2;
      ctx.beginPath();
      for (var s = 0; s <= prog * 60; s++) {
        var px = w * 0.06 + (w * 0.88) * (s / 60);
        var py = y - Math.abs(Math.sin(s * 0.4 + i)) * 7;
        s ? ctx.lineTo(px, py) : ctx.moveTo(px, py);
      }
      ctx.stroke();

      ctx.fillStyle = isActive ? accent : body;
      var hx = w * 0.06 + (w * 0.88) * prog;
      var hy = y - Math.abs(Math.sin(prog * 60 * 0.4 + i)) * 7;
      ctx.beginPath();
      ctx.arc(hx, hy, isActive ? 3.5 : 2.5, 0, 6.284);
      ctx.fill();
      ctx.globalAlpha = 1;
    }
  }

  var VIZ = {
    homelab: homelab,
    racing: racing,
    manifest: manifest,
    combo: combo,
    assistant: assistant,
    clones: clones
  };

  var live = [];

  document.querySelectorAll('canvas[data-viz]').forEach(function (canvas) {
    var fn = VIZ[canvas.getAttribute('data-viz')];
    if (!fn) return;
    var entry = { canvas: canvas, fn: fn, on: false };

    // A still first frame so nothing is blank before it scrolls into view.
    fn(canvas, 0);

    if (reduced.matches) return;

    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) {
        es.forEach(function (e) {
          entry.on = e.isIntersecting;
          var i = live.indexOf(entry);
          if (entry.on && i === -1) live.push(entry);
          if (!entry.on && i !== -1) live.splice(i, 1);
        });
      }, { rootMargin: '80px' }).observe(canvas);
    } else {
      live.push(entry);
    }
  });

  if (!reduced.matches) {
    requestAnimationFrame(function loop(now) {
      if (!document.hidden) {
        for (var i = 0; i < live.length; i++) live[i].fn(live[i].canvas, now);
      }
      requestAnimationFrame(loop);
    });
  }

  window.addEventListener('resize', function () {
    for (var i = 0; i < live.length; i++) live[i].fn(live[i].canvas, performance.now());
  });
})();

/* =====================================================================
   HERO — a quiet field that reacts to the pointer.
   Not another algorithm: the opening needs presence, not a second
   demonstration, so this is atmosphere that responds and nothing more.
   ===================================================================== */
(function () {
  var canvas = document.getElementById('hero-field');
  if (!canvas || !canvas.getContext) return;
  var ctx = canvas.getContext('2d');
  if (!ctx) return;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');

  var pts = [], W = 0, H = 0, dpr = 1;
  var mouse = { x: -999, y: -999 };

  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    var r = canvas.getBoundingClientRect();
    W = Math.max(r.width, 1); H = Math.max(r.height, 1);
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var n = Math.min(54, Math.round((W * H) / 7000));
    pts = [];
    for (var i = 0; i < n; i++) {
      pts.push({
        x: Math.random() * W, y: Math.random() * H,
        vx: (Math.random() - 0.5) * 0.14, vy: (Math.random() - 0.5) * 0.14
      });
    }
  }

  function draw() {
    var cs = getComputedStyle(document.documentElement);
    var accent = cs.getPropertyValue('--accent').trim() || '#cf9463';
    var line = cs.getPropertyValue('--line').trim() || '#3a4250';
    ctx.clearRect(0, 0, W, H);

    for (var i = 0; i < pts.length; i++) {
      var p = pts[i];
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > W) p.vx *= -1;
      if (p.y < 0 || p.y > H) p.vy *= -1;

      // Points near the pointer drift towards it, so the field acknowledges
      // the cursor without chasing it.
      var dx = mouse.x - p.x, dy = mouse.y - p.y;
      var d = Math.sqrt(dx * dx + dy * dy);
      if (d < 140 && d > 1) { p.x += (dx / d) * 0.45; p.y += (dy / d) * 0.45; }

      for (var j = i + 1; j < pts.length; j++) {
        var q = pts[j];
        var ddx = p.x - q.x, ddy = p.y - q.y;
        var dd = Math.sqrt(ddx * ddx + ddy * ddy);
        if (dd > 108) continue;
        ctx.strokeStyle = line;
        ctx.globalAlpha = (1 - dd / 108) * 0.5;
        ctx.lineWidth = 1;
        ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y); ctx.stroke();
      }

      var near = d < 140;
      ctx.fillStyle = near ? accent : line;
      ctx.globalAlpha = near ? 0.9 : 0.55;
      ctx.beginPath(); ctx.arc(p.x, p.y, near ? 2.4 : 1.7, 0, 6.284); ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  resize();
  draw();
  if (reduce.matches) return;

  var raf;
  function loop() { draw(); raf = requestAnimationFrame(loop); }
  loop();

  canvas.parentElement.addEventListener('pointermove', function (e) {
    var r = canvas.getBoundingClientRect();
    mouse.x = e.clientX - r.left; mouse.y = e.clientY - r.top;
  });
  canvas.parentElement.addEventListener('pointerleave', function () {
    mouse.x = -999; mouse.y = -999;
  });

  var rt;
  window.addEventListener('resize', function () {
    clearTimeout(rt); rt = setTimeout(function () { resize(); }, 160);
  });
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) { cancelAnimationFrame(raf); } else { loop(); }
  });
})();
