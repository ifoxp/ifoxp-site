import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readGlb } from './glb.mjs';

test('test_object.glb has one baked mesh with a lightmap image', () => {
  const { json, fileBytes } = readGlb('art/out/test_object.glb');
  const names = json.nodes.map((n) => n.name);
  assert.ok(names.includes('baked_test'), `nodes: ${names.join(', ')}`);
  assert.equal(json.images.length, 1);
  assert.ok(json.meshes[0].primitives[0].attributes.TEXCOORD_0 !== undefined);
  assert.ok(fileBytes < 1_500_000, `${fileBytes} bytes`);
});
