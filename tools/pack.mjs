// Packs a .glb in place without any decoder at runtime: light-map uvs become
// normalized unsigned shorts and vertex colours normalized unsigned bytes,
// both allowed by core glTF 2.0, so three.js reads them as they are.
// Usage: node tools/pack.mjs <file.glb>...   (running it twice changes nothing)
import { readFileSync, writeFileSync } from 'node:fs';

const FLOAT = 5126, UBYTE = 5121, USHORT = 5123;
const SIZE = { [FLOAT]: 4, [USHORT]: 2, [UBYTE]: 1, 5125: 4, 5122: 2, 5120: 1 };
const COUNT = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };

function read(acc, view, bin) {
  const n = acc.count * COUNT[acc.type];
  const at = (view.byteOffset ?? 0) + (acc.byteOffset ?? 0);
  const buf = bin.buffer.slice(bin.byteOffset + at, bin.byteOffset + at + n * SIZE[acc.componentType]);
  const raw = acc.componentType === FLOAT ? new Float32Array(buf)
    : acc.componentType === USHORT ? new Uint16Array(buf) : new Uint8Array(buf);
  const scale = acc.componentType === FLOAT ? 1 : acc.componentType === USHORT ? 65535 : 255;
  return Float32Array.from(raw, (v) => v / scale);
}

export function pack(glb) {
  const jsonLen = glb.readUInt32LE(12);
  const json = JSON.parse(glb.toString('utf8', 20, 20 + jsonLen));
  const binStart = 20 + jsonLen;
  const bin = glb.subarray(binStart + 8, binStart + 8 + glb.readUInt32LE(binStart));

  // which accessors to repack, and how
  const target = new Map();
  for (const m of json.meshes ?? []) for (const p of m.primitives) {
    for (const [name, i] of Object.entries(p.attributes)) {
      const acc = json.accessors[i];
      const view = json.bufferViews[acc.bufferView];
      if (view.byteStride) continue;  // interleaved: leave alone
      if (name.startsWith('TEXCOORD_') && acc.componentType === FLOAT) {
        const v = read(acc, view, bin);
        if (v.every((x) => x >= -1e-4 && x <= 1 + 1e-4)) target.set(i, { type: USHORT, values: v });
      } else if (name.startsWith('COLOR_') && acc.componentType !== UBYTE) {
        target.set(i, { type: UBYTE, values: read(acc, view, bin) });
      }
    }
  }
  if (!target.size) return glb;

  // rebuild the binary chunk: untouched views copied, repacked accessors get new views
  const chunks = [];
  let offset = 0;
  const add = (bytes) => {
    const at = offset;
    chunks.push(bytes);
    offset += bytes.length;
    const pad = (4 - (offset % 4)) % 4;
    if (pad) { chunks.push(Buffer.alloc(pad)); offset += pad; }
    return at;
  };
  const used = new Set();
  json.accessors.forEach((a, i) => { if (!target.has(i) && a.bufferView !== undefined) used.add(a.bufferView); });
  for (const img of json.images ?? []) if (img.bufferView !== undefined) used.add(img.bufferView);
  const views = [];
  const remap = new Map();
  json.bufferViews.forEach((v, i) => {
    if (!used.has(i)) return;
    const bytes = bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength);
    remap.set(i, views.length);
    views.push({ ...v, buffer: 0, byteOffset: add(Buffer.from(bytes)) });
  });
  json.accessors.forEach((a, i) => {
    const t = target.get(i);
    if (!t) {
      if (a.bufferView !== undefined) a.bufferView = remap.get(a.bufferView);
      return;
    }
    const max = t.type === USHORT ? 65535 : 255;
    const arr = t.type === USHORT ? new Uint16Array(t.values.length) : new Uint8Array(t.values.length);
    t.values.forEach((v, k) => { arr[k] = Math.round(Math.min(1, Math.max(0, v)) * max); });
    const bytes = Buffer.from(arr.buffer);
    const target_ = json.bufferViews[a.bufferView].target;
    views.push({ buffer: 0, byteOffset: add(bytes), byteLength: bytes.length, ...(target_ ? { target: target_ } : {}) });
    a.bufferView = views.length - 1;
    a.byteOffset = 0;
    a.componentType = t.type;
    a.normalized = true;
    delete a.min;
    delete a.max;
  });
  for (const img of json.images ?? []) if (img.bufferView !== undefined) img.bufferView = remap.get(img.bufferView);
  json.bufferViews = views;
  json.buffers = [{ byteLength: offset }];

  const newBin = Buffer.concat(chunks);
  let jsonBytes = Buffer.from(JSON.stringify(json));
  const jpad = (4 - (jsonBytes.length % 4)) % 4;
  jsonBytes = Buffer.concat([jsonBytes, Buffer.alloc(jpad, 0x20)]);
  const out = Buffer.alloc(12 + 8 + jsonBytes.length + 8 + newBin.length);
  out.write('glTF', 0, 'ascii');
  out.writeUInt32LE(2, 4);
  out.writeUInt32LE(out.length, 8);
  out.writeUInt32LE(jsonBytes.length, 12);
  out.writeUInt32LE(0x4e4f534a, 16);
  jsonBytes.copy(out, 20);
  const b = 20 + jsonBytes.length;
  out.writeUInt32LE(newBin.length, b);
  out.writeUInt32LE(0x004e4942, b + 4);
  newBin.copy(out, b + 8);
  return out;
}

if (process.argv[1]?.endsWith('pack.mjs')) {
  for (const f of process.argv.slice(2)) {
    const before = readFileSync(f);
    const after = pack(before);
    writeFileSync(f, after);
    console.log(`pack: ${f} ${before.length} -> ${after.length} bytes`);
  }
}
