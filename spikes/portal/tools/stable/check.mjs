// Stability checks for variant C (runs inside the Playwright container; see check.sh).
// node check.mjs <out.json> <query>...  — opens the page once per query and writes each run's fingerprint
import { createRequire } from 'node:module'; import { createServer } from 'node:http'; import { readFileSync, statSync, writeFileSync } from 'node:fs'; import { extname, join, normalize } from 'node:path';
const require = createRequire(import.meta.url); const { chromium } = require('/pw/playwright-core');
const [out, ...queries] = process.argv.slice(2);
const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = createServer((req, res) => { let p = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)); if (p.endsWith('/')) p += 'index.html';
  const f = join('/w', p); try { if (!statSync(f).isFile()) throw 0; res.writeHead(200, { 'content-type': T[extname(f)] || 'application/octet-stream' }); res.end(readFileSync(f)); } catch { res.writeHead(404).end(); } }).listen(8777);
const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
const res = {};
for (const q of queries) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } }); const errs = [];
  page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto('http://127.0.0.1:8777/spikes/portal/c/' + q, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__stable, null, { timeout: 120000 });
  res[q] = await page.evaluate(() => window.__stable());
  res[q].errors = errs; console.log('done', q, Object.keys(res[q].projects).length, 'projects, reserve', res[q].reserve, 'errors', errs.length);
  await page.close();
}
writeFileSync(out, JSON.stringify(res, null, 1)); await browser.close(); server.close();
