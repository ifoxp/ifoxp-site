import { describe, expect, it } from 'vitest';
import { BufferAttribute, BufferGeometry, Group, Mesh } from 'three';
import { ensureNormals, inlineToGlb, loadScene, readWithProgress } from '../src/loader';
import { TRI_MESHOPT } from './fixtures/tri_meshopt';

describe('loadScene', () => {
  it('decodes a scene compressed with meshopt', async () => {
    const scene = await loadScene(`data:model/gltf-binary;base64,${TRI_MESHOPT}`);
    const mesh = scene.getObjectByName('tri') as import('three').Mesh;
    expect(mesh.geometry.getAttribute('position').count).toBe(3);
  });
  it('reports a missing file as a network error', async () => {
    await expect(loadScene('http://127.0.0.1:9/missing.glb')).rejects.toMatchObject({ cause: 'network' });
  });
  it('reports an aborted load as aborted', async () => {
    const ac = new AbortController();
    ac.abort();
    await expect(loadScene('http://127.0.0.1:9/x.glb', ac.signal)).rejects.toMatchObject({ cause: 'aborted' });
  });
});

describe('inlineToGlb', () => {
  it('turns glTF JSON with a data: buffer into a binary glb, so nothing fetches a data: URL', () => {
    const gltf = {
      asset: { version: '2.0' },
      nodes: [{ name: 'island_games' }],
      buffers: [{ byteLength: 4, uri: 'data:application/octet-stream;base64,AQIDBA==' }],
    };
    const glb = inlineToGlb(new TextEncoder().encode(JSON.stringify(gltf)).buffer);
    const view = new DataView(glb);
    expect(new TextDecoder().decode(new Uint8Array(glb, 0, 4))).toBe('glTF');
    expect(view.getUint32(8, true)).toBe(glb.byteLength);
    const jsonLen = view.getUint32(12, true);
    const json = JSON.parse(new TextDecoder().decode(new Uint8Array(glb, 20, jsonLen)));
    expect(json.buffers[0].uri).toBeUndefined();
    expect(Array.from(new Uint8Array(glb, 20 + jsonLen + 8, 4))).toEqual([1, 2, 3, 4]);
  });
  it('passes a glb through untouched', () => {
    const glb = inlineToGlb(new Uint8Array([0x67, 0x6c, 0x54, 0x46, 2, 0, 0, 0]).buffer);
    expect(new TextDecoder().decode(new Uint8Array(glb, 0, 4))).toBe('glTF');
  });
});

describe('ensureNormals', () => {
  it('gives meshes shipped without normals a set, for the outline hulls', () => {
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0]), 3));
    const root = new Group();
    root.add(new Mesh(g));
    ensureNormals(root);
    const n = g.getAttribute('normal');
    expect(n).toBeDefined();
    expect([n.getX(0), n.getY(0), n.getZ(0)]).toEqual([0, 0, 1]);
  });
});

describe('readWithProgress', () => {
  const stream = (chunks: number[]) => new ReadableStream<Uint8Array>({
    start(c) {
      for (const n of chunks) c.enqueue(new Uint8Array(n));
      c.close();
    },
  });

  it('reports the share of the file read so far and returns all its bytes', async () => {
    const seen: number[] = [];
    const res = new Response(stream([40, 60]), { headers: { 'content-length': '100' } });
    const buf = await readWithProgress(res, (f) => seen.push(f));
    expect(buf.byteLength).toBe(100);
    expect(seen).toEqual([0.4, 1]);
  });

  it('reports nothing it cannot measure when the size is unknown', async () => {
    const seen: number[] = [];
    const buf = await readWithProgress(new Response(stream([10, 10])), (f) => seen.push(f));
    expect(buf.byteLength).toBe(20);
    expect(seen).toEqual([]);
  });
});
