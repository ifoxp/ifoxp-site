// Fails the build when the download outgrows the phone budget in the spec:
// 3D JS under 500 KB gzipped, the overview scene under 4 MB, everything under 6 MB.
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
const total = files.filter((f) => !f.includes('detect-gpu')).reduce((n, f) => n + statSync(f).size, 0);
const rows = [
  ['JS, gzipped', js, 500 * 1024],
  ['scenes/overview.glb', scene, 4 * 1024 * 1024],
  ['everything (without detect-gpu tables)', total, 6 * 1024 * 1024],
];
let over = false;
for (const [name, size, limit] of rows) {
  const ok = size <= limit;
  over ||= !ok;
  console.log(`${ok ? 'ok  ' : 'OVER'} ${name.padEnd(42)} ${kb(size).padStart(8)} / ${kb(limit)}`);
}
if (over) process.exit(1);
