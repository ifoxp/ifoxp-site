// Screenshots a portal variant so an agent can look at the real render. Runs inside the Playwright image
// (tools/shoot.sh). usage: node shoot.mjs <page-dir> <out-dir> [steps.json]
// steps.json: [{"name":"hero"}, {"name":"open","click":"[data-id=kermo]","wait":1500},
//              {"name":"mid","scroll":1800}, {"name":"hover","hover":".card","x":0.5,"y":0.5}, {"phone":true}]
// Every step screenshots desktop (1440x900) after acting; "phone": true switches to 390x844 for the following steps.
// {"viewport":[1366,768]} resizes the current page (same page, no reload) before the step acts; it lasts for the
// following steps too; add "goto":"?" (or "?lang=en") in the same step to reload the page at that size.
// {"log":"<expression>"} prints the expression's value (JSON) after the step's wait; "noshot": true skips the picture.
import { createServer } from 'node:http';
import { readFileSync, statSync, mkdirSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require('/pw/playwright-core');
const [dir, out, stepsFile] = process.argv.slice(2);
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.mp4': 'video/mp4', '.webm': 'video/webm',
  '.woff2': 'font/woff2', '.glsl': 'text/plain', '.wgsl': 'text/plain' };
const root = '/w';
const server = createServer((req, res) => {
  let p = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (p.endsWith('/')) p += 'index.html';
  const f = join(root, p);
  try { if (!statSync(f).isFile()) throw 0; res.writeHead(200, { 'content-type': T[extname(f)] || 'application/octet-stream' }); res.end(readFileSync(f)); }
  catch { res.writeHead(404).end(); }
}).listen(0);
const port = server.address().port;
const steps = stepsFile ? JSON.parse(readFileSync(stepsFile, 'utf8')) : [{ name: 'top' }, { name: 'down1', scroll: 900 }, { name: 'down2', scroll: 1800 }, { phone: true }, { name: 'top' }];
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: '/ms-playwright/chromium-1248/chrome-linux64/chrome',
  args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--ignore-gpu-blocklist', '--enable-unsafe-webgpu'] });
// a real Chrome UA, or Google Fonts serves static cuts and variable axes do nothing
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36';
async function open(phone) {
  const ctx = await browser.newContext(phone ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: UA }
                                             : { viewport: { width: 1440, height: 900 }, userAgent: UA });
  const page = await ctx.newPage();
  page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log(`[${m.type()}] ${m.text()}`); });
  page.on('pageerror', (e) => console.log('[pageerror]', e.message));
  await page.goto(`http://localhost:${port}/${dir.replace(/^\/+|\/+$/g, '')}/`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(2500);
  return page;
}
let page = await open(false), phone = false, i = 0;
for (const s of steps) {
  if (s.phone !== undefined && s.phone !== phone) { phone = s.phone; await page.context().close(); page = await open(phone); if (!s.name) continue; }
  if (s.viewport) { await page.setViewportSize({ width: s.viewport[0], height: s.viewport[1] }); await page.waitForTimeout(s.vwait ?? 1500); }
  if (s.goto) { await page.goto(`http://localhost:${port}/${dir}/${s.goto}`, { waitUntil: 'networkidle' }); await page.waitForTimeout(2000); }
  if (s.scroll !== undefined) { await page.mouse.move(700, 450); await page.evaluate((y) => window.scrollTo(0, y), s.scroll); }
  if (s.wheel) { await page.mouse.move(700, 450); for (let k = 0; k < (s.times || 1); k++) { await page.mouse.wheel(0, s.wheel); await page.waitForTimeout(400); } }
  if (s.key) await page.keyboard.press(s.key);
  if (s.hover) await page.hover(s.hover).catch((e) => console.log('[hover]', e.message));
  if (s.mouse) await page.mouse.move(s.mouse[0], s.mouse[1], { steps: 8 });
  if (s.click) await page.click(s.click).catch((e) => console.log('[click]', e.message));
  if (s.eval) await page.evaluate(s.eval);
  await page.waitForTimeout(s.wait ?? 1200);
  if (s.log) console.log('[log]', JSON.stringify(await page.evaluate(s.log).catch((e) => 'ERR ' + e.message)));
  if (s.noshot) continue;
  const name = `${String(++i).padStart(2, '0')}-${phone ? 'phone' : 'desk'}-${s.name || 'shot'}.png`;
  await page.screenshot({ path: join(out, name), fullPage: !!s.full });
  console.log('shot', name);
}
await browser.close(); server.close();
