// Serves a built page and screenshots it at desktop and phone sizes, so the
// agent can look at the real render. Runs inside the Playwright image (see
// tools/shoot.sh); usage: node tools/shoot.mjs <dist-dir> <out-dir> [query] [waitMs]
import { createServer } from 'node:http';
import { mkdirSync, readFileSync, statSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('../world/node_modules/playwright-core');

const [dist, out, query = '', waitMs = '3000'] = process.argv.slice(2);
if (!dist || !out) {
  console.error('usage: node tools/shoot.mjs <dist-dir> <out-dir> [query] [waitMs]');
  process.exit(2);
}
const TYPES = {
  '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.webp': 'image/webp',
  '.png': 'image/png', '.svg': 'image/svg+xml', '.mp4': 'video/mp4',
};
const server = createServer((req, res) => {
  let p = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (p.endsWith('/')) p += 'index.html';
  const file = join(dist, p);
  try {
    if (!statSync(file).isFile()) throw new Error();
    res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream' });
    res.end(readFileSync(file));
  } catch {
    res.writeHead(404).end();
  }
}).listen(0);
const port = server.address().port;

const exe = '/ms-playwright/chromium-1248/chrome-linux64/chrome';
const browser = await chromium.launch({
  executablePath: exe,
  args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--ignore-gpu-blocklist'],
});
mkdirSync(out, { recursive: true });
const sizes = { desktop: { width: 1440, height: 900 }, phone: { width: 390, height: 844, isMobile: true, hasTouch: true } };
for (const [name, size] of Object.entries(sizes)) {
  const { isMobile, hasTouch, ...viewport } = size;
  const page = await browser.newPage({ viewport, isMobile: !!isMobile, hasTouch: !!hasTouch, deviceScaleFactor: 1 });
  const logs = [];
  page.on('console', (m) => logs.push(`${m.type()}: ${m.text()}`));
  page.on('pageerror', (e) => logs.push(`pageerror: ${e.message}`));
  await page.goto(`http://127.0.0.1:${port}/${query ? '?' + query : ''}`);
  await page.waitForFunction(() => {
    const w = document.getElementById('world');
    return w && (w.classList.contains('world--running') || w.classList.contains('world--fallback'));
  }, null, { timeout: 60000 }).catch(() => logs.push('timeout: world never started'));
  await page.waitForTimeout(Number(waitMs));
  const state = await page.evaluate(() => document.getElementById('world')?.className);
  await page.screenshot({ path: join(out, `${name}.png`) });
  console.log(`${name}: ${state}${logs.length ? '\n  ' + logs.join('\n  ') : ''}`);
  await page.close();
}
await browser.close();
server.close();
