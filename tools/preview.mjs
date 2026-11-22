// Turns world/dist into a folder that publishes as a private claude.ai page:
// the page body without the document wrapper (the publisher adds its own),
// plus every asset at the same relative path. Usage: node tools/preview.mjs
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { basename, join, relative } from 'node:path';

const DIST = 'world/dist';
const OUT = 'preview';
rmSync(OUT, { recursive: true, force: true });
mkdirSync(OUT, { recursive: true });

const html = readFileSync(join(DIST, 'index.html'), 'utf8');
const head = html.match(/<head>([\s\S]*?)<\/head>/)[1]
  .replace(/<meta charset[^>]*>\s*/i, '')
  .replace(/<meta name="viewport"[^>]*>\s*/i, '');
const body = html.match(/<body>([\s\S]*?)<\/body>/)[1];
const meta = '<meta name="world-scene" content="./scenes/overview.gltf.json">';
writeFileSync(join(OUT, 'index.html'), `${meta}\n${head.trim()}\n${body.trim()}\n`);

const files = [];
(function walk(dir) {
  for (const f of readdirSync(dir)) {
    const p = join(dir, f);
    if (statSync(p).isDirectory()) walk(p);
    else if (f !== 'index.html' && !f.startsWith('test_object')) files.push(relative(DIST, p));
  }
})(DIST);
for (const f of files) {
  mkdirSync(join(OUT, f, '..'), { recursive: true });
  if (f.endsWith('.glb')) {
    // preview pages serve only web types: re-pack the glb as glTF JSON with
    // its binary chunk inlined as base64 (same scene, about a third larger)
    // the site's scenes are meshopt-compressed, and the preview page forbids the
    // WebAssembly decoder: pack the uncompressed originals from the art pipeline
    const original = join('art/out', basename(f));
    const buf = readFileSync(existsSync(original) ? original : join(DIST, f));
    const jsonLen = buf.readUInt32LE(12);
    const gltf = JSON.parse(buf.toString('utf8', 20, 20 + jsonLen));
    const binStart = 20 + jsonLen;
    const binLen = buf.readUInt32LE(binStart);
    const bin = buf.subarray(binStart + 8, binStart + 8 + binLen);
    // Images become data: URIs too: the page loads data: images but blocks the
    // blob: URLs three.js would make from images stored in the buffer.
    for (const img of gltf.images ?? []) {
      if (img.bufferView === undefined) continue;
      const bv = gltf.bufferViews[img.bufferView];
      const bytes = bin.subarray(bv.byteOffset ?? 0, (bv.byteOffset ?? 0) + bv.byteLength);
      img.uri = `data:${img.mimeType};base64,${Buffer.from(bytes).toString('base64')}`;
      delete img.bufferView;
    }
    gltf.buffers[0].uri = `data:application/octet-stream;base64,${bin.toString('base64')}`;
    const out = f.replace(/\.glb$/, '.gltf.json');
    writeFileSync(join(OUT, out), JSON.stringify(gltf));
    files[files.indexOf(f)] = out;
  } else {
    cpSync(join(DIST, f), join(OUT, f));
  }
}
writeFileSync(join(OUT, 'files.json'), JSON.stringify(files, null, 2));
console.log(`preview: ${files.length} files`);
