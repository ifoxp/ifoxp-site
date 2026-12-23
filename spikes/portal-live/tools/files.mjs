// js/files.js: every packed file by its plain name, with the mark of its contents in the name it is served under, and its size.
import { readFileSync, writeFileSync, existsSync } from 'node:fs'; import { createHash } from 'node:crypto'; import { join } from 'node:path';
export const mark = (u) => createHash('sha256').update(u).digest('hex').slice(0, 10);
export function files(R) { const all = {}; for (const f of ['geo/p.json', 'tex/p.json']) if (existsSync(join(R, f))) Object.assign(all, JSON.parse(readFileSync(join(R, f), 'utf8'))); writeFileSync(join(R, 'js/files.js'), `// written by tools/files.mjs (pack.mjs, tex.mjs); do not edit\nexport default {\n${Object.keys(all).sort().map((k) => `  ${JSON.stringify(k)}: ${JSON.stringify(all[k])},`).join('\n')}\n};\n`); }
