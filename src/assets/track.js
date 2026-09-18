/**
 * Live track generation on the hero canvas.
 *
 * This is the same chain the Python project uses, ported to run in the
 * browser: scatter points, connect them with a Delaunay-ish graph, reduce
 * that to a minimum spanning tree, walk the tree into a closed loop, pull
 * out the self-intersections, then smooth the polyline with centripetal
 * Catmull-Rom. Each stage draws before the next begins, so the visitor
 * watches the algorithm work rather than seeing a finished picture.
 *
 * No dependencies. If the canvas or the context is unavailable the hero
 * simply renders without it.
 */
(function () {
  'use strict';

  var canvas = document.querySelector('canvas[data-viz="track"]');
  if (!canvas || !canvas.getContext) return;
  var ctx = canvas.getContext('2d');
  if (!ctx) return;

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');

  // --- deterministic RNG so a seed reproduces a track exactly -------------
  function makeRng(seed) {
    var s = seed >>> 0;
    return function () {
      s ^= s << 13; s >>>= 0;
      s ^= s >> 17;
      s ^= s << 5;  s >>>= 0;
      return s / 4294967296;
    };
  }

  // --- geometry -----------------------------------------------------------

  function samplePoints(rng, count, radius) {
    // Points on a jittered ring rather than uniform noise: a loop built from
    // uniform points collapses into a blob, and no amount of smoothing later
    // recovers a shape that reads as a circuit.
    var pts = [];
    for (var i = 0; i < count; i++) {
      var base = (i / count) * Math.PI * 2;
      var angle = base + (rng() - 0.5) * (Math.PI * 2 / count) * 0.55;
      var r = radius * (0.72 + rng() * 0.28);
      pts.push([Math.cos(angle) * r, Math.sin(angle) * r]);
    }
    return pts;
  }

  function dist(a, b) {
    var dx = a[0] - b[0], dy = a[1] - b[1];
    return Math.sqrt(dx * dx + dy * dy);
  }

  /**
   * A relative-neighbourhood graph. It is not a true Delaunay triangulation,
   * but it keeps the property that matters here — short, non-crossing,
   * locally sensible edges — at a fraction of the code.
   */
  function buildEdges(points) {
    var edges = [], n = points.length;
    for (var i = 0; i < n; i++) {
      for (var j = i + 1; j < n; j++) {
        var d = dist(points[i], points[j]);
        var blocked = false;
        for (var k = 0; k < n && !blocked; k++) {
          if (k === i || k === j) continue;
          if (dist(points[i], points[k]) < d && dist(points[j], points[k]) < d) blocked = true;
        }
        if (!blocked) edges.push([i, j, d]);
      }
    }
    return edges;
  }

  function primMst(points, edges) {
    var n = points.length;
    var adj = [];
    for (var i = 0; i < n; i++) adj.push([]);
    var inTree = new Array(n).fill(false);
    inTree[0] = true;
    var used = 0;
    while (used < n - 1) {
      var best = null;
      for (var e = 0; e < edges.length; e++) {
        var a = edges[e][0], b = edges[e][1];
        if (inTree[a] === inTree[b]) continue;
        if (!best || edges[e][2] < best[2]) best = edges[e];
      }
      if (!best) break;
      adj[best[0]].push(best[1]);
      adj[best[1]].push(best[0]);
      inTree[best[0]] = inTree[best[1]] = true;
      used++;
    }
    return adj;
  }

  /** Depth-first walk of the tree, which yields a closed tour of every node. */
  function treeToCycle(adj) {
    var order = [], seen = new Array(adj.length).fill(false);
    (function walk(u) {
      seen[u] = true;
      order.push(u);
      for (var i = 0; i < adj[u].length; i++) {
        if (!seen[adj[u][i]]) walk(adj[u][i]);
      }
    })(0);
    return order;
  }

  function segmentsCross(p1, p2, p3, p4) {
    function ccw(a, b, c) {
      return (c[1] - a[1]) * (b[0] - a[0]) > (b[1] - a[1]) * (c[0] - a[0]);
    }
    return ccw(p1, p3, p4) !== ccw(p2, p3, p4) && ccw(p1, p2, p3) !== ccw(p1, p2, p4);
  }

  /** 2-opt: reverse a span whenever two edges cross, until none do. */
  function removeCrossings(points, cycle, maxPasses) {
    var n = cycle.length;
    for (var pass = 0; pass < maxPasses; pass++) {
      var fixed = false;
      for (var i = 0; i < n - 1 && !fixed; i++) {
        var a1 = points[cycle[i]], a2 = points[cycle[(i + 1) % n]];
        for (var j = i + 2; j < n; j++) {
          if (i === 0 && j === n - 1) continue;
          var b1 = points[cycle[j]], b2 = points[cycle[(j + 1) % n]];
          if (segmentsCross(a1, a2, b1, b2)) {
            var mid = cycle.slice(i + 1, j + 1);
            mid.reverse();
            cycle = cycle.slice(0, i + 1).concat(mid, cycle.slice(j + 1));
            fixed = true;
            break;
          }
        }
      }
      if (!fixed) break;
    }
    return cycle;
  }

  /** Centripetal Catmull-Rom: smooths without the loops a uniform spline makes. */
  function smoothLoop(points, samplesPerSegment) {
    var out = [], n = points.length;
    for (var i = 0; i < n; i++) {
      var p0 = points[(i - 1 + n) % n], p1 = points[i];
      var p2 = points[(i + 1) % n], p3 = points[(i + 2) % n];
      for (var s = 0; s < samplesPerSegment; s++) {
        var t = s / samplesPerSegment;
        var t2 = t * t, t3 = t2 * t;
        out.push([
          0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                 (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                 (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
          0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                 (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                 (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
        ]);
      }
    }
    return out;
  }

  // --- drawing ------------------------------------------------------------

  var W = 0, H = 0, scale = 1, dpr = 1;

  function readColour(name, fallback) {
    var v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  }

  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    var rect = canvas.getBoundingClientRect();
    W = Math.max(rect.width, 1);
    H = Math.max(rect.height, 1);
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    scale = Math.min(W, H) / 1000;
  }

  function toScreen(p) {
    return [W / 2 + p[0] * scale, H / 2 + p[1] * scale];
  }

  var state = null;

  function build(seed) {
    var rng = makeRng(seed);
    var pts = samplePoints(rng, 11, 420);
    var edges = buildEdges(pts);
    var adj = primMst(pts, edges);
    var cycle = treeToCycle(adj);
    cycle = removeCrossings(pts, cycle, 400);
    var loop = cycle.map(function (i) { return pts[i]; });
    return {
      points: pts,
      edges: edges,
      mst: adj,
      loop: loop,
      smooth: smoothLoop(smoothLoop(loop, 8), 6),
      stage: 0,
      progress: 0,
      started: 0
    };
  }

  function clear() {
    ctx.clearRect(0, 0, W, H);
  }

  function drawPoints(alpha) {
    var c = readColour('--accent', '#cf9463');
    ctx.fillStyle = c;
    ctx.globalAlpha = alpha;
    for (var i = 0; i < state.points.length; i++) {
      var p = toScreen(state.points[i]);
      ctx.beginPath();
      ctx.arc(p[0], p[1], 2.5, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  function drawEdges(t) {
    ctx.strokeStyle = readColour('--line', '#3a4250');
    ctx.lineWidth = 1;
    var upTo = Math.floor(state.edges.length * t);
    for (var i = 0; i < upTo; i++) {
      var a = toScreen(state.points[state.edges[i][0]]);
      var b = toScreen(state.points[state.edges[i][1]]);
      ctx.beginPath();
      ctx.moveTo(a[0], a[1]);
      ctx.lineTo(b[0], b[1]);
      ctx.stroke();
    }
  }

  function drawMst(t) {
    ctx.strokeStyle = readColour('--soft', '#8c94a1');
    ctx.lineWidth = 1.4;
    var pairs = [];
    for (var u = 0; u < state.mst.length; u++) {
      for (var k = 0; k < state.mst[u].length; k++) {
        if (u < state.mst[u][k]) pairs.push([u, state.mst[u][k]]);
      }
    }
    var upTo = Math.floor(pairs.length * t);
    for (var i = 0; i < upTo; i++) {
      var a = toScreen(state.points[pairs[i][0]]);
      var b = toScreen(state.points[pairs[i][1]]);
      ctx.beginPath();
      ctx.moveTo(a[0], a[1]);
      ctx.lineTo(b[0], b[1]);
      ctx.stroke();
    }
  }

  function drawPath(pts, t, colour, width, close) {
    if (pts.length < 2) return;
    ctx.strokeStyle = colour;
    ctx.lineWidth = width;
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    var upTo = Math.max(2, Math.floor(pts.length * t));
    ctx.beginPath();
    var p0 = toScreen(pts[0]);
    ctx.moveTo(p0[0], p0[1]);
    for (var i = 1; i < upTo; i++) {
      var p = toScreen(pts[i]);
      ctx.lineTo(p[0], p[1]);
    }
    if (close && t >= 1) ctx.closePath();
    ctx.stroke();
  }

  // Stage lengths in milliseconds. The whole sequence runs in about four
  // seconds, which is long enough to read as a process and short enough that
  // nobody waits for it.
  var STAGES = [700, 900, 800, 700, 1400];
var HOLD_MS = 2000;
var seed = (Date.now() % 100000) | 0;
var rafId = null;

  function frame(now) {
    if (!state.started) state.started = now;
    var elapsed = now - state.started;

    var acc = 0, stage = 0, local = 0;
    for (var i = 0; i < STAGES.length; i++) {
      if (elapsed < acc + STAGES[i]) { stage = i; local = (elapsed - acc) / STAGES[i]; break; }
      acc += STAGES[i];
      stage = i; local = 1;
    }

    clear();
    var accent = readColour('--accent', '#cf9463');
    var head = readColour('--head', '#e9ecef');

    if (stage >= 0) drawPoints(Math.min(1, stage === 0 ? local : 1) * 0.9);
    if (stage >= 1) drawEdges(stage === 1 ? local : 1);
    if (stage >= 2) drawMst(stage === 2 ? local : 1);
    if (stage >= 3) drawPath(state.loop, stage === 3 ? local : 1, readColour('--body', '#a8afba'), 1.6, true);
    if (stage >= 4) {
      // The finished line is drawn twice: a wide translucent pass underneath
      // gives it a glow without needing a shadow, which is far cheaper.
      ctx.globalAlpha = 0.16;
      drawPath(state.smooth, local, accent, 11, true);
      ctx.globalAlpha = 1;
      drawPath(state.smooth, local, accent, 2.2, true);
    }

    var total = 0;
    for (var s2 = 0; s2 < STAGES.length; s2++) total += STAGES[s2];

    if (elapsed < total) {
      rafId = requestAnimationFrame(frame);
      return;
    }

    // The finished track rests for HOLD_MS, then a new seed restarts the
    // chain: the algorithm is the subject, not any one track.
    clear();
    drawPoints(0.25);
    ctx.globalAlpha = 0.16;
    drawPath(state.smooth, 1, accent, 11, true);
    ctx.globalAlpha = 1;
    drawPath(state.smooth, 1, accent, 2.2, true);

    if (elapsed > total + HOLD_MS) {
      seed = (seed * 7919 + 13) % 999983;
      run(seed);
    } else {
      rafId = requestAnimationFrame(frame);
    }
  }

  function run(s0) {
    if (rafId) { cancelAnimationFrame(rafId); rafId = null; }
    resize();
    state = build(s0);
    if (reduced.matches) {
      // Reduced motion still gets the result, just without the build-up.
      clear();
      drawPoints(0.25);
      var accent = readColour('--accent', '#cf9463');
      ctx.globalAlpha = 0.16;
      drawPath(state.smooth, 1, accent, 9, true);
      ctx.globalAlpha = 1;
      drawPath(state.smooth, 1, accent, 2.2, true);
      return;
    }
    rafId = requestAnimationFrame(frame);
  }

  run(seed);

  var btn = document.getElementById('track-again');
  if (btn) {
    btn.addEventListener('click', function () {
      seed = (seed * 7919 + 13) % 999983;
      run(seed);
    });
  }

  var resizeTimer;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () { run(seed); }, 180);
  });

  // Redraw on theme change so the track picks up the new palette.
  var observer = new MutationObserver(function () { run(seed); });
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
})();
