// Measures the «Мапа» page in Windows Chrome on the RTX (CDP from WSL). usage: node perf.mjs <label> [query] [throttle]
import { createServer } from 'node:http';
import { readFileSync, statSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';
import { spawn, execSync } from 'node:child_process';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require('/home/rnode/shots/node_modules/playwright-core');
const [label = 'run', query = '', thr = '1'] = process.argv.slice(2);
const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.mp4': 'video/mp4' };
const root = '/home/rnode/perf/site';
const server = createServer((req, res) => { let p = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)); if (p.endsWith('/')) p += 'index.html';
  const f = join(root, p); try { if (!statSync(f).isFile()) throw 0; res.writeHead(200, { 'content-type': T[extname(f)] || 'application/octet-stream' }); res.end(readFileSync(f)); } catch { res.writeHead(404).end(); } }).listen(8765);
const killAll = () => { for (let k = 0; k < 2; k++) { try { execSync('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\\Temp\\kill-mapperf.ps1', { stdio: 'ignore' }); } catch {} if (!k) Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 2000); } };
killAll();
process.on('exit', killAll); process.on('uncaughtException', (e) => { console.log(JSON.stringify({ label, error: String(e.message || e) })); killAll(); process.exit(1); }); process.on('unhandledRejection', (e) => { console.log(JSON.stringify({ label, error: String(e?.message || e) })); killAll(); process.exit(1); });
const chrome = spawn('/mnt/c/Program Files/Google/Chrome/Application/chrome.exe', ['--remote-debugging-port=9333', '--user-data-dir=C:\\Temp\\mapperf', '--no-first-run', '--no-default-browser-check',
  '--window-size=1920,1080', '--window-position=0,0', '--force-device-scale-factor=1', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--disable-features=CalculateNativeWinOcclusion', 'about:blank'], { stdio: 'ignore', detached: true });
let browser; for (let i = 0; i < 40; i++) { try { browser = await chromium.connectOverCDP('http://127.0.0.1:9333'); break; } catch { await new Promise((r) => setTimeout(r, 500)); } }
const ctx = browser.contexts()[0], page = ctx.pages()[0] || await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
await cdp.send('Network.enable'); await cdp.send('Network.clearBrowserCache');   // never a stale copy of the page
await cdp.send('Performance.enable');
if (+thr > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: +thr });
const errs = []; page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) errs.push(m.text()); }); page.on('pageerror', (e) => errs.push(e.message));
await page.addInitScript(() => { window.__lt = []; try { new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__lt.push(Math.round(e.duration)); }).observe({ type: 'longtask', buffered: true }); } catch {} });
const out = { label, query, throttle: +thr };
const t0 = Date.now();
await page.goto(`http://127.0.0.1:8765/spikes/portal/c/${query}`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__perf && window.__perf.firstFrame, null, { timeout: 30000 });
out.firstFrameMs = await page.evaluate(() => window.__perf.firstFrame);
out.gpu = await page.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); const e = g && g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'none'; });
await page.waitForTimeout(2500);
out.bytes = await page.evaluate(() => { const o = {}; for (const r of performance.getEntriesByType('resource')) { const k = r.name.match(/\.(js|css|json|woff2?)(\?|$)/)?.[1] || (r.name.includes('fonts.g') ? 'font' : 'other'); o[k] = (o[k] || 0) + (r.transferSize || r.encodedBodySize || 0); } return o; });
const frames = (ms) => page.evaluate((ms) => new Promise((res) => { const d = []; let last = performance.now(); const t0 = last; const lt0 = window.__lt.length;
  const f = (t) => { d.push(t - last); last = t; if (t - t0 < ms) requestAnimationFrame(f); else { d.shift(); d.sort((a, b) => a - b); const avg = d.reduce((a, b) => a + b, 0) / d.length;
    res({ n: d.length, fps: Math.round(1000 / avg), p95: +d[Math.floor(d.length * 0.95)]?.toFixed(1), max: +d[d.length - 1]?.toFixed(1), longTasks: window.__lt.slice(lt0) }); } };
  requestAnimationFrame(f); }), ms);
const cpu = async (ms) => { const a = await cdp.send('Performance.getMetrics'); await page.waitForTimeout(ms); const b = await cdp.send('Performance.getMetrics');
  const g = (m, k) => m.metrics.find((x) => x.name === k).value; return Math.round(((g(b, 'TaskDuration') - g(a, 'TaskDuration')) / (ms / 1000)) * 100); };
out.idleOverviewCpu = await cpu(4000);
// pan + wheel on the overview
if (process.env.PROF) { await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 200 }); await cdp.send('Profiler.start'); }
const panP = frames(4000);
await page.mouse.move(1000, 540); await page.mouse.down();
for (let i = 0; i < 60; i++) { await page.mouse.move(1000 + Math.sin(i / 6) * 300, 540 + Math.cos(i / 9) * 150); await page.waitForTimeout(16); if (i === 30) await page.screenshot({ path: `/home/rnode/perf/${label}-drag-overview.png` }); }
await page.mouse.up();
for (let i = 0; i < 10; i++) { await page.mouse.wheel(0, i < 5 ? -200 : 200); await page.waitForTimeout(120); }
out.panZoom = await panP;
if (process.env.PROF) { const { profile } = await cdp.send('Profiler.stop'); const self = new Map(), dt = profile.timeDeltas, byId = new Map(profile.nodes.map((n) => [n.id, n]));
  profile.samples.forEach((id, i) => { const n = byId.get(id), k = n.callFrame.functionName + ' ' + n.callFrame.url.split('/').pop() + ':' + n.callFrame.lineNumber; self.set(k, (self.get(k) || 0) + (dt[i] || 0)); });
  out.profile = [...self].sort((a, b) => b[1] - a[1]).slice(0, 18).map(([k, v]) => [k, Math.round(v / 1000)]); }
// zoom continuously into the town
await page.evaluate(() => window.__map.go('systems')); await page.waitForTimeout(2500);
out.prepAtGroup = await page.evaluate(() => window.__perf.prep.slice());
// drag at the group zoom (sharpness while panning: no half-resolution draft), a shot mid-drag
{ const dP = frames(3500); await page.mouse.move(1300, 600); await page.mouse.down();
  for (let i = 0; i < 70; i++) { await page.mouse.move(1300 - i * 9, 600 - Math.sin(i / 10) * 120); await page.waitForTimeout(16); if (i === 45) await page.screenshot({ path: `/home/rnode/perf/${label}-drag-group.png` }); }
  await page.mouse.up(); out.dragGroup = await dP; await page.waitForTimeout(1500); await page.evaluate(() => window.__map.go('systems')); await page.waitForTimeout(2500); }
const zP = frames(4500);
{ const r = await page.evaluate(() => { const e = document.querySelector('.mk[data-id="nfsu-browser"] .sym').getBoundingClientRect(); return [e.x + e.width / 2, e.y + e.height / 2]; });
  await page.mouse.move(r[0], r[1]); for (let i = 0; i < 34; i++) { await page.mouse.wheel(0, -110); await page.waitForTimeout(110); } }
out.zoomIntoTown = await zP;
out.prep = await page.evaluate(() => window.__perf.prep.slice());
await page.waitForTimeout(1500);
out.idle3dFrames = await frames(3000);
out.idle3dCpu = await cpu(4000);
await page.waitForTimeout(9000);
out.idle3dAfter10sCpu = await cpu(4000);
out.idle3dAfter10sFrames = await frames(2000);
out.scale = await page.evaluate(() => window.__map.view.s);
out.tier = await page.evaluate(() => window.__perf.tier + (window.__perf.stepDown ? ' → ' + window.__perf.stepDown.join(' → ') : ''));
out.heapMB = await page.evaluate(() => Math.round((performance.memory?.usedJSHeapSize || 0) / 1048576));
try { out.gpuMemMB = execSync('/usr/lib/wsl/lib/nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits').toString().trim(); } catch {}
await page.screenshot({ path: `/home/rnode/perf/${label}.png` });
out.boot = await page.evaluate(() => { const p = window.__perf; return { workerAt: p.workerAt, terrain: p.terrain, workerBoot: p.workerBoot, mainStart: p.mainStart, data: p.data, layout: p.layout, parcels: p.parcels, towns: p.towns, first: p.firstFrame, paints: (p.paints || []).slice(0, 40) }; });
out.errors = errs;
console.log(JSON.stringify(out));
try { const bs = await browser.newBrowserCDPSession(); await bs.send('Browser.close'); } catch {}
await new Promise((r) => setTimeout(r, 1500));
// only the Chrome this script started (its own profile dir) — never the owner's browser
try { execSync('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\\Temp\\kill-mapperf.ps1', { stdio: 'ignore' }); } catch {}
server.close(); process.exit(0);
