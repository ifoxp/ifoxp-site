// Renders the poster: the overview frozen at t = 4 s, shown before the 3D is
// ready and to devices that get no 3D. Runs in the Playwright image after a
// build: node world/scripts/poster.mjs (from the repo root).
import { createServer } from 'node:http';
import { readFileSync, statSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('../node_modules/playwright-core');
const dist = 'world/dist';
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.glb': 'model/gltf-binary', '.json': 'application/json' };
const server = createServer((req, res) => {
  let p = normalize(new URL(req.url, 'http://x').pathname);
  if (p.endsWith('/')) p += 'index.html';
  try {
    const f = join(dist, p);
    statSync(f);
    res.writeHead(200, { 'content-type': TYPES[extname(f)] || 'application/octet-stream' });
    res.end(readFileSync(f));
  } catch {
    res.writeHead(404).end();
  }
}).listen(0);
const browser = await chromium.launch({
  executablePath: '/ms-playwright/chromium-1248/chrome-linux64/chrome',
  args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader'],
});
const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
await page.goto(`http://127.0.0.1:${server.address().port}/?still=1&tier=2`);
await page.waitForSelector('#world.world--running', { timeout: 60000 });
await page.addStyleTag({ content: '.world-labels, .world-card { display: none !important; }' });
await page.waitForTimeout(1500);
await page.screenshot({ path: 'world/public/poster.jpg', type: 'jpeg', quality: 78 });
console.log('poster: world/public/poster.jpg', statSync('world/public/poster.jpg').size, 'bytes');
await browser.close();
server.close();
