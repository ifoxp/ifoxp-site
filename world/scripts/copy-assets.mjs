// Copies build inputs that live outside world/: the baked scenes from the art
// pipeline. Both destinations are gitignored build outputs.
import { cpSync, existsSync, mkdirSync, readdirSync, rmSync } from 'node:fs';

const scenesOut = 'public/scenes';
rmSync(scenesOut, { recursive: true, force: true });  // no stale scenes left from earlier runs
mkdirSync(scenesOut, { recursive: true });
const artOut = '../art/out';
if (existsSync(artOut)) {
  // only the site's own scenes: the art pipeline also leaves test models there
  for (const f of readdirSync(artOut).filter((f) => /^(overview|island_[a-z]+)\.glb$/.test(f))) {
    cpSync(`${artOut}/${f}`, `${scenesOut}/${f}`);
  }
}

// detect-gpu's benchmark tables are self-hosted, so tier detection works
// without a third-party request.
cpSync('node_modules/detect-gpu/dist/benchmarks', 'public/detect-gpu', { recursive: true });
