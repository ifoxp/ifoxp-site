import { describe, expect, it } from 'vitest';
import { inlineToGlb, loadScene } from '../src/loader';

describe('loadScene', () => {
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
