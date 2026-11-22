// Fails the build when the download outgrows the phone budget in the spec:
// 3D JS under 500 KB gzipped, the overview scene under 4 MB, everything a visitor
// downloads under 6 MB, an island's own scene under 2 MB downloaded. "Downloaded"
// is what nginx sends: gzipped for scenes, scripts and data, images as they are.
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { gzipSync } from 'node:zlib';

const DIST = 'dist';
const files = [];
(function walk(dir) {
  for (const f of readdirSync(dir)) {
    const p = join(dir, f);
    if (statSync(p).isDirectory()) walk(p);
    else files.push(p);
  }
})(DIST);

const kb = (n) => `${(n / 1024).toFixed(0)} KB`;
const js = files.filter((f) => f.endsWith('.js')).reduce((n, f) => n + gzipSync(readFileSync(f)).length, 0);
const scene = files.filter((f) => f.endsWith('overview.glb')).reduce((n, f) => n + statSync(f).size, 0);
const sent = (f) => (/\.(jpe?g|png|webp)$/.test(f) ? statSync(f).size : gzipSync(readFileSync(f)).length);
const total = files.filter((f) => !f.includes('detect-gpu')).reduce((n, f) => n + sent(f), 0);
const islands = files.filter((f) => /island_[a-z]+\.glb$/.test(f));
const rows = [
  ['JS, gzipped', js, 500 * 1024],
  ['scenes/overview.glb', scene, 4 * 1024 * 1024],
  ['everything downloaded (without detect-gpu)', total, 6 * 1024 * 1024],
  ...islands.map((f) => [`${f.replace(/^dist\//, '')}, downloaded`, sent(f), 2 * 1024 * 1024]),
];
let over = false;
for (const [name, size, limit] of rows) {
  const ok = size <= limit;
  over ||= !ok;
  console.log(`${ok ? 'ok  ' : 'OVER'} ${name.padEnd(42)} ${kb(size).padStart(8)} / ${kb(limit)}`);
}
if (over) process.exit(1);
