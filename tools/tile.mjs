// Tiles screenshots into one contact sheet with the Playwright browser (no image
// libraries needed). Usage (on the PC): node tile.mjs <out.png> <cols> <img>...
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW || '/home/rnode/shots/node_modules/playwright-core');
const [out, cols, ...imgs] = process.argv.slice(2);
const W = 1800, cw = Math.floor(W / Number(cols));
const cells = imgs.map((f) => `<figure><img src="data:image/png;base64,${readFileSync(f).toString('base64')}"><figcaption>${f.split('/').pop()}</figcaption></figure>`).join('');
const html = `<style>body{margin:0;background:#111;display:grid;grid-template-columns:repeat(${cols},${cw}px)}figure{margin:0;position:relative}img{width:100%;display:block}figcaption{position:absolute;left:4px;top:2px;color:#ff0;font:bold 16px sans-serif}</style>${cells}`;
const b = await chromium.launch({ args: ['--disable-gpu-sandbox'] });
const pg = await b.newPage({ viewport: { width: W, height: 400 } });
await pg.setContent(html);
await pg.waitForTimeout(300);
await pg.screenshot({ path: out, fullPage: true });
await b.close();
