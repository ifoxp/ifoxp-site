// Round 14 checks on the PC (Windows Chrome, RTX, CDP from WSL): node perf14.mjs <label> [query] [throttle]
// 1) cold load (cache cleared) → wheel straight into NFS: per-frame mode log (no 2.5D frame), frame times, 3D-ready time, frame shots
// 2) hover sweep across the tower and two longhouses (card toggles, card moves)
// 3) pan across three settlements in close zoom: frame times, long tasks, tiles painted/s, settlements built, GPU memory
import { createServer } from 'node:http';
import { readFileSync, statSync, mkdirSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';
import { spawn, execSync } from 'node:child_process';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require('/home/rnode/shots/node_modules/playwright-core');
const [label = 'run', query = '', thr = '1'] = process.argv.slice(2);
const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.mp4': 'video/mp4' };
const root = '/home/rnode/perf/site', shots = `/home/rnode/perf/${label}`; mkdirSync(shots, { recursive: true });
const server = createServer((req, res) => { let p = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)); if (p.endsWith('/')) p += 'index.html';
  const f = join(root, p); try { if (!statSync(f).isFile()) throw 0; res.writeHead(200, { 'content-type': T[extname(f)] || 'application/octet-stream' }); res.end(readFileSync(f)); } catch { res.writeHead(404).end(); } }).listen(8765);
const ps = (f) => { try { execSync(`/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\\Temp\\${f}`, { stdio: 'ignore' }); } catch {} };
const killAll = () => { ps('kill-mapperf.ps1'); Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 1500); ps('kill-mapperf.ps1'); };
killAll();
process.on('exit', killAll); process.on('uncaughtException', (e) => { console.log(JSON.stringify({ label, error: String(e.stack || e) })); killAll(); process.exit(1); }); process.on('unhandledRejection', (e) => { console.log(JSON.stringify({ label, error: String(e?.stack || e) })); killAll(); process.exit(1); });
const gpuMem = () => { try { return +execSync('/usr/lib/wsl/lib/nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits').toString().trim(); } catch { return null; } };
const gpuUtil = () => { try { return +execSync('/usr/lib/wsl/lib/nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits').toString().trim(); } catch { return null; } };
const out = { label, query, throttle: +thr };
for (let k = 0; k < 30 && gpuUtil() > 15; k++) await new Promise((r) => setTimeout(r, 2000));
out.gpuBefore = { util: gpuUtil(), memMB: gpuMem() };
const chrome = spawn('/mnt/c/Program Files/Google/Chrome/Application/chrome.exe', ['--remote-debugging-port=9333', '--user-data-dir=C:\\Temp\\mapperf', '--no-first-run', '--no-default-browser-check',
  '--window-size=1920,1080', '--window-position=0,0', '--force-device-scale-factor=1', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--disable-features=CalculateNativeWinOcclusion', 'about:blank'], { stdio: 'ignore', detached: true });
let browser; for (let i = 0; i < 40; i++) { try { browser = await chromium.connectOverCDP('http://127.0.0.1:9333'); break; } catch { await new Promise((r) => setTimeout(r, 500)); } }
const ctx = browser.contexts()[0], page = ctx.pages()[0] || await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
await cdp.send('Network.enable'); await cdp.send('Network.clearBrowserCache'); await cdp.send('Network.setCacheDisabled', { cacheDisabled: false });
await cdp.send('Performance.enable');
if (+thr > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: +thr });
const errs = []; page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); }); page.on('pageerror', (e) => errs.push(e.message));
await page.addInitScript(() => { window.__lt = []; window.__modes = []; try { new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__lt.push([Math.round(e.startTime), Math.round(e.duration)]); }).observe({ type: 'longtask', buffered: true }); } catch {}
  // a per-frame log of the town mode: which picture is on screen (2D flat plan, GL world) at which zoom
  const f = (t) => { const m = window.__map?.mode?.(); if (m) { const l = window.__modes[window.__modes.length - 1]; window.__modes.push({ t: Math.round(t), s: +m.s.toFixed(2), mode: m.mode, g3: m.g3, flat: m.flat, dt: l ? Math.round(t - l.t) : 0 }); } if (!window.__modesOff) requestAnimationFrame(f); }; requestAnimationFrame(f); });
const frames = (ms) => page.evaluate((ms) => new Promise((res) => { const d = []; let last = performance.now(); const t0 = last; const lt0 = window.__lt.length;
  const f = (t) => { d.push(t - last); last = t; if (t - t0 < ms) requestAnimationFrame(f); else { d.shift(); d.sort((a, b) => a - b); const avg = d.reduce((a, b) => a + b, 0) / d.length;
    res({ n: d.length, fps: Math.round(1000 / avg), p95: +d[Math.floor(d.length * 0.95)]?.toFixed(1), max: +d[d.length - 1]?.toFixed(1), over50: d.filter((x) => x > 50).length, longTasks: window.__lt.slice(lt0).map((x) => x[1]) }); } };
  requestAnimationFrame(f); }), ms);
const cpu = async (ms) => { const a = await cdp.send('Performance.getMetrics'); await page.waitForTimeout(ms); const b = await cdp.send('Performance.getMetrics');
  const g = (m, k) => m.metrics.find((x) => x.name === k).value; return Math.round(((g(b, 'TaskDuration') - g(a, 'TaskDuration')) / (ms / 1000)) * 100); };

// ---- 1. cold load, wheel straight into NFS ----
const tNav = Date.now();
await page.goto(`http://127.0.0.1:8765/spikes/portal/c/${query}`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__perf && window.__perf.firstFrame, null, { timeout: 30000 });
out.firstFrameMs = await page.evaluate(() => window.__perf.firstFrame);
out.gpu = await page.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); const e = g && g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'none'; });
await page.waitForFunction(() => document.querySelector('.mk[data-id="nfsu-browser"] .sym'), null, { timeout: 15000 });
if (process.env.PROF) { await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 500 }); await cdp.send('Profiler.start'); }
const wheelP = frames(6000);
{ const r = await page.evaluate(() => { const e = document.querySelector('.mk[data-id="nfsu-browser"] .sym').getBoundingClientRect(); return [e.x + e.width / 2, e.y + e.height / 2]; });
  await page.mouse.move(r[0], r[1]); let k = 0;
  for (let i = 0; i < 46; i++) { await page.mouse.wheel(0, -110); await page.waitForTimeout(90); if (i % 4 === 3 && k < 12) await page.screenshot({ path: `${shots}/wheel-${String(k++).padStart(2, '0')}.png` }); } }
out.wheelIntoTown = await wheelP;
if (process.env.PROF) { const { profile } = await cdp.send('Profiler.stop'); const byId = new Map(profile.nodes.map((n) => [n.id, n])), parent = new Map(); for (const n of profile.nodes) for (const c of n.children || []) parent.set(c, n.id);
  // self time by function, and inclusive time by our own top frames (first frame from c/js in the stack)
  const self = new Map(), incl = new Map(), dt = profile.timeDeltas;
  profile.samples.forEach((id, i) => { const n = byId.get(id), k = n.callFrame.functionName + ' ' + n.callFrame.url.split('/').pop() + ':' + n.callFrame.lineNumber; self.set(k, (self.get(k) || 0) + (dt[i] || 0));
    const seen = new Set(); for (let q = id; q; q = parent.get(q)) { const f = byId.get(q).callFrame; if (!/portal\/c\/js/.test(f.url)) continue; const k2 = f.functionName + ' ' + f.url.split('/').pop() + ':' + f.lineNumber; if (!seen.has(k2)) { seen.add(k2); incl.set(k2, (incl.get(k2) || 0) + (dt[i] || 0)); } } });
  out.profileSelf = [...self].sort((a, b) => b[1] - a[1]).slice(0, 15).map(([k, v]) => [k, Math.round(v / 1000)]);
  out.profileIncl = [...incl].sort((a, b) => b[1] - a[1]).slice(0, 25).map(([k, v]) => [k, Math.round(v / 1000)]); }
out.longTaskTimes = await page.evaluate(() => window.__lt.filter((x) => x[1] > 50));
await page.waitForTimeout(2500); await page.screenshot({ path: `${shots}/wheel-end.png` });
out.modes = await page.evaluate(() => { const M = window.__modes, seg = []; for (const m of M) { const k = `${m.mode}|${m.g3 ? 'GL' : m.flat ? '2D-flat' : '2D'}`; const l = seg[seg.length - 1]; if (!l || l.k !== k) seg.push({ k, from: m.t, s0: m.s, s1: m.s, n: 1 }); else { l.s1 = m.s; l.n++; } } return seg; });
await page.evaluate(() => { window.__modesOff = true; });
out.drew25dInGLMode = await page.evaluate(() => window.__modes.filter((m) => m.mode === '3d' && !m.g3 && !m.flat && m.s >= 2.6).length);
out.glFrames = await page.evaluate(() => ({ first: window.__map.world()?.stats.firstFrame, worst: window.__map.world()?.stats.worst }));
out.ready = await page.evaluate(() => ({ prep: window.__perf.prep, worldReady: window.__perf.worldReady, closeAt: window.__perf.closeAt, first: window.__perf.firstFrame, townBuild: window.__perf.townBuild, tiles: window.__perf.tiles }));

// ---- 2. hover sweep across the tower and two longhouses ----
await page.evaluate(() => window.__map.townAt('nfsu-browser', 3.8)); await page.waitForTimeout(3500);
const sweep = async (tag) => {
  const h = await page.evaluate(() => window.__hitsFor()); if (!h) return { error: 'no hits' };
  const pts = Object.values(h).filter(Boolean); if (pts.length < 2) return { error: 'too few', h };
  const path = []; for (let i = 1; i < pts.length; i++) for (let k = 0; k <= 30; k++) path.push([pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * k / 30, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * k / 30]);
  await page.evaluate(() => { window.__cards = []; const c = document.querySelector('.tcard'); new MutationObserver(() => { const r = c.getBoundingClientRect(); window.__cards.push([Math.round(performance.now()), c.hidden ? 0 : 1, c.querySelector('b')?.textContent || '', Math.round(r.x), Math.round(r.y)]); }).observe(c, { attributes: true, childList: true, subtree: true, attributeFilter: ['hidden', 'style'] }); });
  let n = 0; for (const [x, y] of path) { await page.mouse.move(x, y); await page.waitForTimeout(25); if (n++ % 15 === 0) await page.screenshot({ path: `${shots}/hover-${tag}-${String(n).padStart(3, '0')}.png` }); }
  await page.mouse.move(40, 1000); await page.waitForTimeout(400);
  return page.evaluate(() => { const C = window.__cards; let shows = 0, hides = 0, moves = 0, last = null; for (const c of C) { if (last) { if (!last[1] && c[1]) shows++; if (last[1] && !c[1]) hides++; if (last[1] && c[1] && last[2] === c[2] && (last[3] !== c[3] || last[4] !== c[4])) moves++; } else if (c[1]) shows++; last = c; }
    return { events: C.length, shows, hides, movesSameBuilding: moves, names: [...new Set(C.map((c) => c[2]).filter(Boolean))] }; });
};
out.hoverGL = await sweep('gl');

// ---- 3. pan across three settlements in close zoom ----
const ids = await page.evaluate(() => { const T = window.__map.towns(), a = T.get('nfsu-browser').C; return [...T.values()].map((t) => [t.id, Math.hypot(t.C[0] - a[0], t.C[1] - a[1]), t.C]).sort((p, q) => p[1] - q[1]).slice(0, 3).map((x) => x[0]); });
out.panTowns = ids;
await page.evaluate(() => window.__map.townAt('nfsu-browser', 3.2)); await page.waitForTimeout(3000);
const m0 = gpuMem(), s0 = await page.evaluate(() => ({ ...window.__map.world()?.stats, tiles: window.__perf.tiles.painted, built: window.__perf.townBuild.length }));
const panP = frames(9000); const tp0 = Date.now();
for (let leg = 1; leg < ids.length; leg++) {
  const [a, b] = await page.evaluate(([p, q]) => { const T = window.__map.towns(); const toS = (C) => { const v = window.__map.view; return [C[0], C[1]]; }; return [T.get(p).C, T.get(q).C]; }, [ids[leg - 1], ids[leg]]);
  // drag the map: the target settlement moves to the centre (screen px = world units × s; tilt makes it approximate)
  const s = 3.2, dx = -(b[0] - a[0]) * s, dy = -(b[1] - a[1]) * s, steps = 40;
  const X0 = dx < 0 ? 1500 : 800, Y0 = dy < 0 ? 900 : 420;   // start so the drag stays inside the map
  await page.mouse.move(40, 1000); await page.waitForTimeout(300);   // the hover card gone first (a press on it is not a drag)
  await page.mouse.move(X0, Y0); await page.mouse.down();
  for (let k = 1; k <= steps; k++) { await page.mouse.move(X0 + dx * k / steps * 0.5, Y0 + dy * k / steps * 0.5); await page.waitForTimeout(40); }
  await page.mouse.up(); await page.mouse.move(40, 1000); await page.waitForTimeout(300); await page.mouse.move(X0, Y0); await page.mouse.down();
  for (let k = 1; k <= steps; k++) { await page.mouse.move(X0 + dx * k / steps * 0.5, Y0 + dy * k / steps * 0.5); await page.waitForTimeout(40); }
  await page.mouse.up(); await page.waitForTimeout(300); out['panLeg' + leg] = await page.evaluate(() => window.__map.townNow()); await page.screenshot({ path: `${shots}/pan-${leg}.png` });
}
out.panFrames = await panP;
await page.waitForTimeout(2500);
const s1 = await page.evaluate(() => ({ ...window.__map.world()?.stats, tiles: window.__perf.tiles.painted, built: window.__perf.townBuild.length, townNow: window.__map.townNow(), mode: window.__map.mode(), worldTiles: window.__map.world()?.tiles.size, worldTowns: [...(window.__map.world()?.towns.keys() || [])] }));
const secs = (Date.now() - tp0) / 1000;
out.stream = { secs: +secs.toFixed(1), tilesPainted: s1.tiles - s0.tiles, tilesPerSec: +((s1.tiles - s0.tiles) / secs).toFixed(1), evicted: (s1.evicted || 0) - (s0.evicted || 0), tileBytesMB: Math.round((s1.bytes || 0) / 1048576), settlementsBuilt: s1.built - s0.built, gpuMemBeforeMB: m0, gpuMemAfterMB: gpuMem(), end: s1 };
out.townBuildMs = await page.evaluate(() => window.__perf.townBuild);
await page.screenshot({ path: `${shots}/pan-end.png` });
out.idleCloseCpu = await cpu(3000);
await page.waitForTimeout(9000);
{ const k0 = await page.evaluate(() => window.__perf.ticks); out.idleCloseAfter10sCpu = await cpu(3000); out.idleTicksPerSec = Math.round((await page.evaluate(() => window.__perf.ticks) - k0) / 3); out.busy = await page.evaluate(() => ({ busy: window.__map.world()?.busy, building: window.__map.world()?.building })); }
out.warm = await page.evaluate(() => window.__perf.warm);
out.heapMB = await page.evaluate(() => Math.round((performance.memory?.usedJSHeapSize || 0) / 1048576));
out.tier = await page.evaluate(() => window.__perf.tier + (window.__perf.stepDown ? ' → ' + window.__perf.stepDown.join(' → ') : ''));
out.errors = errs;
console.log(JSON.stringify(out));
try { const bs = await browser.newBrowserCDPSession(); await bs.send('Browser.close'); } catch {}
await new Promise((r) => setTimeout(r, 1500));
ps('kill-mapperf.ps1');
server.close(); process.exit(0);
