import type { Group } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

export class LoadError extends Error {
  constructor(message: string, readonly cause: 'network' | 'parse' | 'aborted') {
    super(message);
    this.name = 'LoadError';
  }
}

/** Fetches and parses a glb, turning every failure into one of three causes. */
export async function loadScene(url: string, signal?: AbortSignal): Promise<Group> {
  if (signal?.aborted) throw new LoadError(`load of ${url} aborted`, 'aborted');
  let buffer: ArrayBuffer;
  try {
    const res = await fetch(url, { signal });
    if (!res.ok) throw new LoadError(`${url}: HTTP ${res.status}`, 'network');
    buffer = await res.arrayBuffer();
  } catch (e) {
    if (e instanceof LoadError) throw e;
    if (signal?.aborted || (e as Error).name === 'AbortError') {
      throw new LoadError(`load of ${url} aborted`, 'aborted');
    }
    throw new LoadError(`${url}: ${(e as Error).message}`, 'network');
  }
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const base = url.slice(0, url.lastIndexOf('/') + 1);
  try {
    const gltf = await loader.parseAsync(buffer, base);
    return gltf.scene;
  } catch (e) {
    throw new LoadError(`${url}: ${(e as Error).message}`, 'parse');
  }
}
