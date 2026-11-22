import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readGlb } from './glb.mjs';

const glb = () => readGlb('art/out/overview.glb');
const names = (json) => json.nodes.map((n) => n.name.replace(/\.\d{3}$/, ''));

test('every island has its root, pick proxy and label anchor', () => {
  const n = new Set(names(glb().json));
  for (const id of ['systems', 'ai', 'games']) {
    for (const p of ['island_', 'pick_', 'anchor_']) assert.ok(n.has(p + id), p + id);
  }
});

test('three rope bridges join the islands', () => {
  const n = new Set(names(glb().json));
  for (const b of ['bridge_systems_ai', 'bridge_ai_games', 'bridge_games_systems']) assert.ok(n.has(b), b);
});

test('the overview stays inside its phone budget', () => {
  const { json, fileBytes } = glb();
  assert.ok(fileBytes <= 4 * 1024 * 1024, `overview.glb is ${fileBytes} bytes`);
  const prims = json.meshes.reduce((n, m) => n + m.primitives.length, 0);
  assert.ok(prims <= 120, `${prims} primitives`);
});

test('the Games island has its runes, portal, sparks, track path and cars', () => {
  const all = names(glb().json);
  const n = new Set(all);
  for (const x of ['emit_games_1', 'emit_games_2', 'sparks_games']) assert.ok(n.has(x), x);
  assert.ok(all.filter((x) => x.startsWith('path_track_')).length >= 12, 'track path points');
  assert.ok(all.filter((x) => x.startsWith('car_track_')).length >= 2, 'cars on the track');
});

test('only the Games land carries per-face colour, so its blocks are drawn sharp at runtime', () => {
  const { json } = glb();
  const withColour = json.nodes.filter((n) => n.mesh !== undefined
    && json.meshes[n.mesh].primitives.some((p) => 'COLOR_0' in p.attributes)).map((n) => n.name);
  assert.deepEqual(withColour, ['baked_games']);
});

test('meshes ship without normals: flat faces get theirs in the shader', () => {
  const { json } = glb();
  const withNormals = json.meshes.filter((m) => m.primitives.some((p) => 'NORMAL' in p.attributes)).map((m) => m.name);
  assert.deepEqual(withNormals, []);
});

test('the AI-in-business island has turbines, lit windows and a power line', () => {
  const all = names(glb().json);
  assert.ok(all.filter((x) => /^spin_z_/.test(x)).length >= 2, 'turbine rotors');
  assert.ok(all.includes('emit_ai_1'), 'emit_ai_1');
  assert.ok(all.filter((x) => x.startsWith('path_powerline_')).length >= 12, 'power line path');
});

test('the Systems island has glowing monoliths, traces, a data beam and a night car', () => {
  const all = names(glb().json);
  assert.ok(all.filter((x) => x.startsWith('emit_systems_')).length >= 4, 'monolith strips');
  for (const p of ['trace_a', 'trace_b', 'beam', 'nightcar']) {
    assert.ok(all.filter((x) => x.startsWith(`path_${p}_`)).length >= 8, `path_${p}`);
  }
});

import { readFileSync } from 'node:fs';
import { inflateSync } from 'node:zlib';

// Decodes an 8-bit PNG far enough to find its brightest byte.
function pngMax(path) {
  const d = readFileSync(path);
  let i = 8;
  const idat = [];
  while (i < d.length) {
    const n = d.readUInt32BE(i);
    const type = d.toString('ascii', i + 4, i + 8);
    if (type === 'IDAT') idat.push(d.subarray(i + 8, i + 8 + n));
    i += 12 + n;
  }
  const raw = inflateSync(Buffer.concat(idat));
  let max = 0;
  for (let k = 0; k < raw.length; k += 31) max = Math.max(max, raw[k]);
  return max;
}

test('every island bake actually holds light (a broken GPU backend writes black)', () => {
  for (const id of ['systems', 'ai', 'games']) {
    assert.ok(pngMax(`art/out/overview_${id}.png`) > 40, `overview_${id}.png is black`);
  }
});
