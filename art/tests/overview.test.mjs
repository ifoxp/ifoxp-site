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
