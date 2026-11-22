import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readGlb } from './glb.mjs';

const glb = () => readGlb('art/out/island_ai.glb');
const names = (json) => json.nodes.map((n) => n.name);
const SLUGS = ['ai-chat-platform', 'team-planning', 'power-line-tools', 'calc-generator', 'research-assistant',
  'meeting-notes', 'company-bot', 'price-search', 'erp-agents', 'youth-hackathon'];

test('the interior has a stop per Kness project in tour order', () => {
  const stops = names(glb().json).map((n) => n.match(/^stop_(\d+)_([a-z0-9-]+)$/)).filter(Boolean)
    .sort((a, b) => Number(a[1]) - Number(b[1]));
  assert.deepEqual(stops.map((m) => Number(m[1])), SLUGS.map((_, i) => i + 1));
  assert.deepEqual(stops.map((m) => m[2]), SLUGS);
});

test('every project has three places for the fox to act, each with what it looks at', () => {
  const n = new Set(names(glb().json));
  for (const slug of SLUGS) for (const k of [0, 1, 2]) {
    assert.ok(n.has(`act_${slug}_${k}`), `act_${slug}_${k}`);
    assert.ok(n.has(`actlook_${slug}_${k}`), `actlook_${slug}_${k}`);
  }
});

test('the tour path is a loop of at least 24 points', () => {
  assert.ok(names(glb().json).filter((n) => /^path_tour_\d+$/.test(n)).length >= 24);
});

test('the fox stands like a little person: arms, legs, a tail and a head', () => {
  const n = new Set(names(glb().json));
  for (const p of ['fox', 'fox_body', 'fox_arm_l', 'fox_arm_r', 'fox_leg_l', 'fox_leg_r', 'fox_tail', 'fox_head', 'fox_ear_mesh_l', 'fox_ear_mesh_r']) assert.ok(n.has(p), p);
});

test('the interior stays inside 6 MB and 150 primitives', () => {
  const { json, fileBytes } = glb();
  assert.ok(fileBytes <= 6 * 1024 * 1024, `${fileBytes} bytes`);
  const prims = json.meshes.reduce((n, m) => n + m.primitives.length, 0);
  assert.ok(prims <= 150, `${prims} primitives`);
});

test('positions are quantized (KHR_mesh_quantization)', () => {
  assert.ok((glb().json.extensionsUsed ?? []).includes('KHR_mesh_quantization'));
});
