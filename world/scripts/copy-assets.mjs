// Copies build inputs that live outside world/: the baked scenes from the art
// pipeline, compressed with meshopt on the way (about 40% smaller downloads;
// positions and UVs keep 16 bits, as baked, so nothing visible changes). Both
// destinations are gitignored build outputs.
import { cpSync, existsSync, mkdirSync, readdirSync, rmSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const scenesOut = 'public/scenes';
rmSync(scenesOut, { recursive: true, force: true });  // no stale scenes left from earlier runs
mkdirSync(scenesOut, { recursive: true });
const artOut = '../art/out';
if (existsSync(artOut)) {
  // only the site's own scenes: the art pipeline also leaves test models there
  await MeshoptEncoder.ready;
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
  for (const f of readdirSync(artOut).filter((f) => /^(overview|island_[a-z]+)\.glb$/.test(f))) {
    const doc = await io.read(`${artOut}/${f}`);
    await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeTexcoord: 16, quantizeColor: 8 }));
    await io.write(`${scenesOut}/${f}`, doc);
  }
}

// detect-gpu's benchmark tables are self-hosted, so tier detection works
// without a third-party request.
cpSync('node_modules/detect-gpu/dist/benchmarks', 'public/detect-gpu', { recursive: true });
