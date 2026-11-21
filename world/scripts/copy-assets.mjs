// Copies build inputs that live outside world/: the baked scenes from the art
// pipeline. Both destinations are gitignored build outputs.
import { cpSync, existsSync, mkdirSync, readdirSync } from 'node:fs';

const scenesOut = 'public/scenes';
mkdirSync(scenesOut, { recursive: true });
const artOut = '../art/out';
if (existsSync(artOut)) {
  for (const f of readdirSync(artOut).filter((f) => f.endsWith('.glb'))) {
    cpSync(`${artOut}/${f}`, `${scenesOut}/${f}`);
  }
}

// detect-gpu's benchmark tables are self-hosted, so tier detection works
// without a third-party request.
cpSync('node_modules/detect-gpu/dist/benchmarks', 'public/detect-gpu', { recursive: true });
