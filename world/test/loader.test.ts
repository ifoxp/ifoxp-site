import { describe, expect, it } from 'vitest';
import { loadScene } from '../src/loader';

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
