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

  function mono(ctx, size) { ctx.font = size + 'px "JetBrains Mono", ui-monospace, monospace'; }
  function ease(t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }

  /* =================================================================
     HOME SERVER PANEL
     A request leaves the browser, hits one entry point, and is routed
     to whichever of three machines owns that path. Each machine
     breathes at its own rate, and the route that just fired lights up.
     ================================================================= */
  function homelab(c, t) {
    var g = fit(c); if (!g) return;
    var ctx = g.ctx, w = g.w, h = g.h;
    var A = col('--accent', '#cf9463'), L = col('--line', '#3a4250'),
        H = col('--head', '#e9ecef'), G = col('--label', '#909aa6'),
        S = col('--surface', '#22262f');

    var entry = { x: w * 0.34, y: h / 2 };
    var nodes = [
      { x: w * 0.80, y: h * 0.20, n: 'proxmox', p: '/fan' },
      { x: w * 0.84, y: h * 0.50, n: 'vm 100',  p: '/mc' },
      { x: w * 0.80, y: h * 0.80, n: 'lxc 101', p: '/vpn' }
    ];

    // Routes, with the one currently carrying a request brightened.
    var beat = (t * 0.0006) % 1;
    var activeIdx = Math.floor(beat * 3) % 3;
    for (var i = 0; i < 3; i++) {
      var live = i === activeIdx;
      ctx.strokeStyle = live ? A : L;
      ctx.globalAlpha = live ? 0.55 : 0.3;
      ctx.lineWidth = live ? 1.4 : 1;
      ctx.beginPath();
      ctx.moveTo(entry.x, entry.y);
      // A gentle curve rather than a straight line: three straight spokes
      // read as a diagram, curves read as traffic.
      ctx.quadraticCurveTo((entry.x + nodes[i].x) / 2, entry.y + (nodes[i].y - entry.y) * 0.25,
                           nodes[i].x - 14, nodes[i].y);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;

    // Requests: in from the left edge, pause at nginx, then out to a node.
    for (var k = 0; k < 5; k++) {
      var ph = ((t * 0.00042) + k / 5) % 1;
      var target = nodes[(k + Math.floor((t * 0.00042) + k / 5)) % 3];
      var x, y, size = 2.6;
      if (ph < 0.38) {
        var q = ease(ph / 0.38);
        x = 6 + (entry.x - 6) * q; y = entry.y;
      } else if (ph < 0.46) {
        x = entry.x; y = entry.y; size = 3.4;   // held at the entry point
      } else {
        var q2 = ease((ph - 0.46) / 0.54);
        var mx = (entry.x + target.x) / 2, my = entry.y + (target.y - entry.y) * 0.25;
        var u = 1 - q2;
        x = u * u * entry.x + 2 * u * q2 * mx + q2 * q2 * (target.x - 14);
        y = u * u * entry.y + 2 * u * q2 * my + q2 * q2 * target.y;
      }
      ctx.fillStyle = A;
      ctx.globalAlpha = ph < 0.04 || ph > 0.96 ? 0 : 0.95;
      ctx.beginPath(); ctx.arc(x, y, size, 0, 6.284); ctx.fill();
    }
    ctx.globalAlpha = 1;

    // The single entry point, with a slow pulse ring.
    var pulse = (t * 0.0011) % 1;
    ctx.strokeStyle = A;
    ctx.globalAlpha = (1 - pulse) * 0.35;
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.arc(entry.x, entry.y, 10 + pulse * 16, 0, 6.284); ctx.stroke();
    ctx.globalAlpha = 1;

    ctx.fillStyle = S; ctx.strokeStyle = A; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.arc(entry.x, entry.y, 11, 0, 6.284); ctx.fill(); ctx.stroke();
    mono(ctx, 8.5); ctx.fillStyle = G; ctx.textAlign = 'center';
    ctx.fillText('nginx', entry.x, entry.y + 26);
    ctx.textAlign = 'left';

    // Machines: a small stack of bars whose height breathes independently,
    // so the three read as separate running hosts.
    for (var j = 0; j < 3; j++) {
      var nd = nodes[j], on = j === activeIdx;
      ctx.fillStyle = S; ctx.strokeStyle = on ? A : L;
      ctx.lineWidth = on ? 1.4 : 1;
      ctx.beginPath(); ctx.roundRect(nd.x - 13, nd.y - 13, 26, 26, 4); ctx.fill(); ctx.stroke();
      for (var bar = 0; bar < 3; bar++) {
        var lvl = 0.35 + 0.45 * Math.abs(Math.sin(t * 0.0013 + j * 2 + bar));
        ctx.fillStyle = on ? A : G;
        ctx.globalAlpha = on ? 0.85 : 0.4;
        ctx.fillRect(nd.x - 8 + bar * 6, nd.y + 7 - 14 * lvl, 4, 14 * lvl);
      }
      ctx.globalAlpha = 1;
      mono(ctx, 8); ctx.fillStyle = on ? A : G;
      ctx.fillText(nd.n, nd.x + 20, nd.y - 1);
      mono(ctx, 7.5); ctx.fillStyle = G; ctx.globalAlpha = 0.65;
      ctx.fillText(nd.p, nd.x + 20, nd.y + 10);
      ctx.globalAlpha = 1;
    }
  }

  /* =================================================================
     PCCONTROLLE
     The phone holds no layout of its own. It fetches a manifest, and
     each entry becomes a tile of whatever widget the entry names —
     button, slider, toggle, touchpad — drawn as it lands.
     ================================================================= */
  function manifest(c, t) {
    var g = fit(c); if (!g) return;
    var ctx = g.ctx, w = g.w, h = g.h;
    var A = col('--accent', '#cf9463'), L = col('--line', '#3a4250'),
        G = col('--label', '#909aa6'), S = col('--surface', '#22262f'),
        H = col('--head', '#e9ecef');

    var cycle = (t * 0.00019) % 1;
    var kinds = ['btn', 'slider', 'toggle', 'pad', 'btn', 'slider'];

    // Server: manifest entries light up as they are read out.
    var sx = 8, sy = h * 0.16, sw = w * 0.3, sh = h * 0.68;
    ctx.strokeStyle = L; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.roundRect(sx, sy, sw, sh, 4); ctx.stroke();
    mono(ctx, 7.5); ctx.fillStyle = G;
    ctx.fillText('GET /manifest', sx, sy - 7);

    var read = Math.min(6, Math.floor(cycle * 14));
    for (var i = 0; i < 6; i++) {
      var on = i < read;
      ctx.fillStyle = on ? A : L;
      ctx.globalAlpha = on ? 0.8 : 0.25;
      ctx.fillRect(sx + 7, sy + 10 + i * ((sh - 20) / 6), sw - 14, 4);
      ctx.globalAlpha = 1;
    }

    // The wire, drawn only while data is in flight.
    if (cycle > 0.1 && cycle < 0.5) {
      ctx.strokeStyle = A; ctx.globalAlpha = 0.5;
      ctx.setLineDash([3, 4]);
      ctx.lineDashOffset = -t * 0.04;
      ctx.beginPath(); ctx.moveTo(sx + sw + 4, h / 2); ctx.lineTo(w * 0.52, h / 2); ctx.stroke();
      ctx.setLineDash([]); ctx.globalAlpha = 1;
    }

    // Phone: tiles appear one by one, each drawn as its declared widget.
    var px = w * 0.54, py = h * 0.1, pw = w * 0.4, ph = h * 0.8;
    ctx.strokeStyle = L; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.roundRect(px, py, pw, ph, 7); ctx.stroke();

    var shown = Math.max(0, Math.min(6, Math.floor((cycle - 0.34) * 13)));
    var tw = (pw - 18) / 2, th = (ph - 22) / 3;
    for (var k = 0; k < shown; k++) {
      var tx = px + 6 + (k % 2) * (tw + 6);
      var ty = py + 7 + Math.floor(k / 2) * (th + 4);
      var age = Math.min(1, (cycle - 0.34) * 13 - k);
      ctx.globalAlpha = ease(age);
      ctx.fillStyle = S; ctx.strokeStyle = A;
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.roundRect(tx, ty, tw, th - 3, 3); ctx.fill();
      ctx.globalAlpha = ease(age) * 0.5; ctx.stroke();
      ctx.globalAlpha = ease(age);

      // Each widget kind draws its own glyph, which is the whole point:
      // the server named it, the phone knew how to render it.
      var cxx = tx + tw / 2, cyy = ty + (th - 3) / 2;
      ctx.strokeStyle = A; ctx.fillStyle = A;
      if (kinds[k] === 'btn') {
        ctx.beginPath(); ctx.roundRect(cxx - 11, cyy - 5, 22, 10, 5); ctx.stroke();
      } else if (kinds[k] === 'slider') {
        ctx.beginPath(); ctx.moveTo(cxx - 12, cyy); ctx.lineTo(cxx + 12, cyy); ctx.stroke();
        var kn = Math.sin(t * 0.002 + k) * 8;
        ctx.beginPath(); ctx.arc(cxx + kn, cyy, 3.2, 0, 6.284); ctx.fill();
      } else if (kinds[k] === 'toggle') {
        ctx.beginPath(); ctx.roundRect(cxx - 11, cyy - 5, 22, 10, 5); ctx.stroke();
        var sw2 = (Math.sin(t * 0.0016 + k) > 0) ? 5 : -5;
        ctx.beginPath(); ctx.arc(cxx + sw2, cyy, 3.2, 0, 6.284); ctx.fill();
      } else {
        ctx.globalAlpha = ease(age) * 0.45;
        ctx.beginPath(); ctx.roundRect(cxx - 12, cyy - 8, 24, 16, 2); ctx.stroke();
        ctx.globalAlpha = ease(age);
        ctx.beginPath();
        ctx.arc(cxx + Math.sin(t * 0.0022 + k) * 7, cyy + Math.cos(t * 0.0018 + k) * 4, 2.4, 0, 6.284);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    }

    mono(ctx, 7.5); ctx.fillStyle = G;
    ctx.fillText(shown >= 6 ? 'no app release needed' : 'building UI…', px, py + ph + 12);
  }

  /* =================================================================
     MAGICPLUGIN
     The gesture arrives as ordinary server events, the matcher waits
     five ticks to see whether a longer combo is coming, and then the
     spell actually fires — a fireball that travels and bursts.
     ================================================================= */
  function combo(c, t) {
    var g = fit(c); if (!g) return;
    var ctx = g.ctx, w = g.w, h = g.h;
    var A = col('--accent', '#cf9463'), L = col('--line', '#3a4250'),
        G = col('--label', '#909aa6'), H = col('--head', '#e9ecef'),
        S = col('--surface', '#22262f');

    var cycle = (t * 0.00023) % 1;
    var keys = ['W', 'W', 'LMB'];
    var casterX = w * 0.16, casterY = h * 0.62;

    // --- the input buffer, drawn as keycaps that press in ---
    var got = Math.min(3, Math.floor(cycle * 8));
    mono(ctx, 7.5); ctx.fillStyle = G;
    ctx.fillText('events the server sees', 8, 14);
    for (var i = 0; i < 3; i++) {
      var kx = 8 + i * 34, ky = 22, on = i < got;
      var press = on ? Math.max(0, 1 - ((cycle * 8) - i)) * 2 : 0;
      ctx.fillStyle = on ? S : 'transparent';
      ctx.strokeStyle = on ? A : L;
      ctx.globalAlpha = on ? 1 : 0.3;
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.roundRect(kx, ky + press, 28, 18, 3); ctx.fill(); ctx.stroke();
      mono(ctx, 8); ctx.fillStyle = on ? A : G;
      ctx.textAlign = 'center';
      ctx.fillText(keys[i], kx + 14, ky + 13 + press);
      ctx.textAlign = 'left';
      ctx.globalAlpha = 1;
    }

    // --- the five-tick wait, shown as a draining bar ---
    if (cycle > 0.38 && cycle < 0.52) {
      var wq = (cycle - 0.38) / 0.14;
      mono(ctx, 7.5); ctx.fillStyle = G;
      ctx.fillText('waiting 5 ticks for a longer match', 8, 58);
      ctx.fillStyle = L; ctx.globalAlpha = 0.4;
      ctx.fillRect(8, 63, 92, 3);
      ctx.globalAlpha = 1; ctx.fillStyle = A;
      ctx.fillRect(8, 63, 92 * (1 - wq), 3);
    } else if (cycle >= 0.52) {
      mono(ctx, 7.5); ctx.fillStyle = A;
      ctx.fillText('dash + strike', 8, 58);
    }

    // --- the caster ---
    var casting = cycle >= 0.52;
    ctx.strokeStyle = casting ? A : G;
    ctx.globalAlpha = casting ? 1 : 0.55;
    ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.arc(casterX, casterY - 12, 4.5, 0, 6.284); ctx.stroke();   // head
    ctx.beginPath(); ctx.moveTo(casterX, casterY - 7); ctx.lineTo(casterX, casterY + 7); ctx.stroke();
    var armUp = casting ? -8 : -2;
    ctx.beginPath(); ctx.moveTo(casterX, casterY - 3); ctx.lineTo(casterX + 10, casterY + armUp); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(casterX, casterY + 7); ctx.lineTo(casterX - 5, casterY + 16); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(casterX, casterY + 7); ctx.lineTo(casterX + 5, casterY + 16); ctx.stroke();
    ctx.globalAlpha = 1;

    // --- mana bar, draining while the stance is held ---
    var mana = casting ? Math.max(0, 1 - (cycle - 0.52) * 2.2) : 1;
    ctx.fillStyle = L; ctx.globalAlpha = 0.35;
    ctx.fillRect(casterX - 16, casterY + 26, 32, 4);
    ctx.globalAlpha = 1; ctx.fillStyle = A;
    ctx.fillRect(casterX - 16, casterY + 26, 32 * mana, 4);
    mono(ctx, 7); ctx.fillStyle = G;
    ctx.fillText('mana', casterX - 16, casterY + 40);

    // --- the spell itself: a fireball that travels and bursts ---
    if (casting) {
      var sp = (cycle - 0.52) / 0.48;
      var handX = casterX + 10, handY = casterY - 8;
      var targetX = w * 0.78, targetY = h * 0.38;

      if (sp < 0.72) {
        var q = sp / 0.72;
        var bx = handX + (targetX - handX) * q;
        var by = handY + (targetY - handY) * q - Math.sin(q * Math.PI) * 14;

        // trail
        for (var tr = 1; tr <= 7; tr++) {
          var tq = Math.max(0, q - tr * 0.035);
          var tx2 = handX + (targetX - handX) * tq;
          var ty2 = handY + (targetY - handY) * tq - Math.sin(tq * Math.PI) * 14;
          ctx.fillStyle = A;
          ctx.globalAlpha = (1 - tr / 8) * 0.4;
          ctx.beginPath(); ctx.arc(tx2, ty2, 5 - tr * 0.45, 0, 6.284); ctx.fill();
        }
        ctx.globalAlpha = 1;

        // core with a flicker
        var flick = 1 + Math.sin(t * 0.02) * 0.18;
        ctx.fillStyle = A;
        ctx.globalAlpha = 0.35;
        ctx.beginPath(); ctx.arc(bx, by, 9 * flick, 0, 6.284); ctx.fill();
        ctx.globalAlpha = 1;
        ctx.fillStyle = H;
        ctx.beginPath(); ctx.arc(bx, by, 3.6 * flick, 0, 6.284); ctx.fill();
      } else {
        // burst
        var bq = (sp - 0.72) / 0.28;
        var rings = 3;
        for (var r = 0; r < rings; r++) {
          var rq = Math.max(0, bq - r * 0.12);
          if (rq <= 0) continue;
          ctx.strokeStyle = A;
          ctx.globalAlpha = (1 - rq) * 0.7;
          ctx.lineWidth = 2 - r * 0.5;
          ctx.beginPath(); ctx.arc(targetX, targetY, rq * (38 + r * 16), 0, 6.284); ctx.stroke();
        }
        // Sparks fly at varied speeds and angles: an even ring reads as a
        // cog, scatter reads as an impact.
        for (var sk = 0; sk < 16; sk++) {
          var jitter = Math.sin(sk * 12.9898) * 43758.5453;
          jitter = jitter - Math.floor(jitter);
          var ang = (sk / 16) * 6.284 + jitter * 0.5;
          var speed = 0.55 + jitter * 0.9;
          var dist2 = bq * 60 * speed;
          var fade = Math.max(0, 1 - bq * (0.8 + jitter * 0.7));
          ctx.fillStyle = A;
          ctx.globalAlpha = fade * 0.95;
          var sx2 = targetX + Math.cos(ang) * dist2;
          var sy2 = targetY + Math.sin(ang) * dist2 + bq * bq * 14;
          ctx.beginPath();
          ctx.arc(sx2, sy2, (1.2 + jitter * 1.6) * fade, 0, 6.284);
          ctx.fill();
        }
        // a bright core that collapses, so the burst reads as an impact
        ctx.fillStyle = col('--head', '#e9ecef');
        ctx.globalAlpha = Math.max(0, 1 - bq * 2.2);
        ctx.beginPath(); ctx.arc(targetX, targetY, 9 * (1 - bq), 0, 6.284); ctx.fill();
        ctx.globalAlpha = 1;
      }
    }
  }

  /* =================================================================
     ALEX
     One model call returns two things at once. Speech starts the
     moment the first arrives, while the plugin is still running —
     the waveform on the right is the assistant already talking.
     ================================================================= */
  function assistant(c, t) {
    var g = fit(c); if (!g) return;
    var ctx = g.ctx, w = g.w, h = g.h;
    var A = col('--accent', '#cf9463'), L = col('--line', '#3a4250'),
        G = col('--label', '#909aa6'), B = col('--body', '#a8afba');

    var cycle = (t * 0.00024) % 1;

    // --- you speak ---
    var listening = cycle < 0.24;
    mono(ctx, 7.5); ctx.fillStyle = listening ? A : G;
    ctx.fillText('you', 8, 16);
    ctx.strokeStyle = listening ? A : L;
    ctx.globalAlpha = listening ? 1 : 0.3;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    for (var x = 0; x < w * 0.26; x++) {
      var env = Math.sin((x / (w * 0.26)) * Math.PI);
      var amp = listening ? Math.sin(x * 0.42 + t * 0.012) * 9 * env : 0;
      var y = 30 + amp;
      x ? ctx.lineTo(8 + x, y) : ctx.moveTo(8 + x, y);
    }
    ctx.stroke();
    ctx.globalAlpha = 1;

    // --- the single model call ---
    var thinking = cycle >= 0.24 && cycle < 0.36;
    var mx = w * 0.38, my = 30;
    ctx.strokeStyle = thinking ? A : L;
    ctx.globalAlpha = thinking ? 1 : 0.45;
    ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.roundRect(mx, my - 11, 54, 22, 4); ctx.stroke();
    mono(ctx, 7.5); ctx.fillStyle = thinking ? A : G;
    ctx.textAlign = 'center'; ctx.fillText('model', mx + 27, my + 3); ctx.textAlign = 'left';
    if (thinking) {
      for (var d = 0; d < 3; d++) {
        ctx.globalAlpha = 0.4 + 0.6 * Math.abs(Math.sin(t * 0.008 + d));
        ctx.fillStyle = A;
        ctx.beginPath(); ctx.arc(mx + 16 + d * 11, my + 18, 1.6, 0, 6.284); ctx.fill();
      }
    }
    ctx.globalAlpha = 1;

    // --- two tracks leaving it together ---
    var names = ['speak_response', 'plugin call'];
    var starts = [0.36, 0.36];
    var durs = [0.16, 0.5];
    var ty0 = h * 0.62;
    for (var i = 0; i < 2; i++) {
      var yy = ty0 + i * 26;
      var p = Math.max(0, Math.min(1, (cycle - starts[i]) / durs[i]));
      mono(ctx, 7.5); ctx.fillStyle = G;
      ctx.fillText(names[i], 8, yy - 8);
      ctx.strokeStyle = L; ctx.globalAlpha = 0.28; ctx.lineWidth = 5; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(10, yy); ctx.lineTo(w * 0.64, yy); ctx.stroke();
      ctx.globalAlpha = 1;
      ctx.strokeStyle = i === 0 ? A : B;
      ctx.beginPath(); ctx.moveTo(10, yy); ctx.lineTo(10 + (w * 0.64 - 10) * p, yy); ctx.stroke();
      if (p >= 1) {
        mono(ctx, 7.5); ctx.fillStyle = i === 0 ? A : B;
        ctx.fillText(i === 0 ? 'speaking' : 'done', w * 0.66, yy + 3);
      }
    }

    // --- the assistant's own voice, live while the plugin still runs ---
    var speaking = cycle > 0.52 && cycle < 0.88;
    if (speaking) {
      ctx.strokeStyle = A; ctx.lineWidth = 1.4;
      ctx.beginPath();
      for (var x2 = 0; x2 < w * 0.2; x2++) {
        var env2 = Math.sin((x2 / (w * 0.2)) * Math.PI);
        var a2 = Math.sin(x2 * 0.5 + t * 0.016) * 7 * env2;
        var y2 = h * 0.28 + a2;
        x2 ? ctx.lineTo(w * 0.74 + x2, y2) : ctx.moveTo(w * 0.74 + x2, y2);
      }
      ctx.stroke();
      mono(ctx, 7); ctx.fillStyle = A;
      ctx.fillText('«так, сер»', w * 0.74, h * 0.28 - 14);
    }
  }

  /* =================================================================
     HELLRUNNER
     A run finishes and stays behind as a clone replaying exactly what
     you did. The next attempt starts with the ghosts of every previous
     one already on the course, so finishing means beating yourself.
     ================================================================= */
  function clones(c, t) {
    var g = fit(c); if (!g) return;
    var ctx = g.ctx, w = g.w, h = g.h;
    var A = col('--accent', '#cf9463'), L = col('--line', '#3a4250'),
        G = col('--label', '#909aa6'), B = col('--body', '#a8afba');

    var LANES = 4;
    var cycle = (t * 0.00013) % 1;
    var active = Math.floor(cycle * LANES);
    var lap = (cycle * LANES) % 1;
    var x0 = 12, x1 = w - 14;

    // Obstacles the runners jump: the same course every time, which is
    // what makes the ghosts comparable.
    var gaps = [0.26, 0.52, 0.78];

    for (var i = 0; i < LANES; i++) {
      var y = h * 0.24 + i * (h * 0.19);
      var isActive = i === active;
      var done = i < active;

      // ground
      ctx.strokeStyle = L;
      ctx.globalAlpha = isActive ? 0.7 : 0.3;
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(x1, y); ctx.stroke();

      // obstacles
      for (var o = 0; o < gaps.length; o++) {
        var ox = x0 + (x1 - x0) * gaps[o];
        ctx.strokeStyle = isActive ? A : L;
        ctx.globalAlpha = isActive ? 0.5 : 0.22;
        ctx.beginPath(); ctx.moveTo(ox, y); ctx.lineTo(ox, y - 9); ctx.stroke();
      }
      ctx.globalAlpha = 1;

      if (!done && !isActive) continue;

      var prog = isActive ? lap : 1;

      // Height over the course: a jump arc near each obstacle.
      function heightAt(u) {
        var lift = 0;
        for (var q = 0; q < gaps.length; q++) {
          var d = Math.abs(u - gaps[q]);
          if (d < 0.07) lift = Math.max(lift, Math.cos((d / 0.07) * Math.PI / 2) * 15);
        }
        return lift;
      }

      // trail of the path already run
      ctx.strokeStyle = isActive ? A : B;
      ctx.globalAlpha = isActive ? 0.85 : 0.22;
      ctx.lineWidth = isActive ? 1.6 : 1;
      ctx.beginPath();
      for (var s = 0; s <= 70; s++) {
        var u = (s / 70) * prog;
        var px = x0 + (x1 - x0) * u;
        var py = y - 3 - heightAt(u);
        s ? ctx.lineTo(px, py) : ctx.moveTo(px, py);
      }
      ctx.stroke();
      ctx.globalAlpha = 1;

      // the runner itself
      var rx = x0 + (x1 - x0) * prog;
      var ry = y - 3 - heightAt(prog);
      ctx.fillStyle = isActive ? A : B;
      ctx.globalAlpha = isActive ? 1 : 0.32;
      ctx.beginPath(); ctx.arc(rx, ry - 4, 3.2, 0, 6.284); ctx.fill();
      ctx.strokeStyle = isActive ? A : B;
      ctx.lineWidth = 1.4;
      ctx.beginPath(); ctx.moveTo(rx, ry - 1); ctx.lineTo(rx, ry + 3); ctx.stroke();
      // legs, swinging while grounded
      var swing = heightAt(prog) > 1 ? 3 : Math.sin(prog * 46) * 3;
      ctx.beginPath(); ctx.moveTo(rx, ry + 3); ctx.lineTo(rx - swing, ry + 7); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(rx, ry + 3); ctx.lineTo(rx + swing, ry + 7); ctx.stroke();
      ctx.globalAlpha = 1;

      // lane label
      mono(ctx, 7); ctx.fillStyle = isActive ? A : G;
      ctx.globalAlpha = isActive ? 1 : 0.5;
      ctx.fillText(isActive ? 'run ' + (i + 1) : 'ghost ' + (i + 1), x0, y + 11);
      ctx.globalAlpha = 1;
    }

    mono(ctx, 7.5); ctx.fillStyle = G;
    ctx.fillText('rewind keeps the run — it becomes the opponent', 12, h - 6);
  }

  var VIZ = {
    homelab: homelab,
    manifest: manifest,
    combo: combo,
    assistant: assistant,
    clones: clones
  };

  var live = [];

  document.querySelectorAll('canvas[data-viz]').forEach(function (canvas) {
    var fn = VIZ[canvas.getAttribute('data-viz')];
    if (!fn) return;
    var entry = { canvas: canvas, fn: fn };
    fn(canvas, 0);
    if (reduced.matches) return;
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) {
        es.forEach(function (e) {
          var i = live.indexOf(entry);
          if (e.isIntersecting && i === -1) live.push(entry);
          if (!e.isIntersecting && i !== -1) live.splice(i, 1);
        });
      }, { rootMargin: '90px' }).observe(canvas);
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
