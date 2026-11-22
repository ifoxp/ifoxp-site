import { TextureLoader, type Group, type Mesh, type Object3D } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

export class LoadError extends Error {
  constructor(message: string, readonly cause: 'network' | 'parse' | 'aborted') {
    super(message);
    this.name = 'LoadError';
  }
}

const GLB_MAGIC = 0x46546c67; // 'glTF'
const CHUNK_JSON = 0x4e4f534a;
const CHUNK_BIN = 0x004e4942;

/**
 * Re-packs glTF JSON whose buffer is an inlined data: URI into a binary glb.
 * The private preview serves the scene as JSON (it refuses .glb files) but
 * also forbids fetching data: URLs, which is how three.js would read the
 * inlined buffer; decoding it here avoids that fetch. A glb passes through.
 */
export function inlineToGlb(input: ArrayBuffer): ArrayBuffer {
  if (input.byteLength >= 4 && new DataView(input).getUint32(0, true) === GLB_MAGIC) return input;
  const json = JSON.parse(new TextDecoder().decode(input));
  const uri: string | undefined = json.buffers?.[0]?.uri;
  if (!uri?.startsWith('data:')) return input;
  const b64 = uri.slice(uri.indexOf(',') + 1);
  const raw = atob(b64);
  const bin = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) bin[i] = raw.charCodeAt(i);
  delete json.buffers[0].uri;

  const jsonBytes = new TextEncoder().encode(JSON.stringify(json));
  const jsonPad = (4 - (jsonBytes.length % 4)) % 4;
  const binPad = (4 - (bin.length % 4)) % 4;
  const total = 12 + 8 + jsonBytes.length + jsonPad + 8 + bin.length + binPad;
  const out = new ArrayBuffer(total);
  const view = new DataView(out);
  const bytes = new Uint8Array(out);
  view.setUint32(0, GLB_MAGIC, true);
  view.setUint32(4, 2, true);
  view.setUint32(8, total, true);
  view.setUint32(12, jsonBytes.length + jsonPad, true);
  view.setUint32(16, CHUNK_JSON, true);
  bytes.set(jsonBytes, 20);
  bytes.fill(0x20, 20 + jsonBytes.length, 20 + jsonBytes.length + jsonPad);
  const binAt = 20 + jsonBytes.length + jsonPad;
  view.setUint32(binAt, bin.length + binPad, true);
  view.setUint32(binAt + 4, CHUNK_BIN, true);
  bytes.set(bin, binAt + 8);
  return out;
}

/** Fetches and parses a glb, turning every failure into one of three causes. */
export async function loadScene(url: string, signal?: AbortSignal, onProgress?: (fraction: number) => void): Promise<Group> {
  if (signal?.aborted) throw new LoadError(`load of ${url} aborted`, 'aborted');
  let buffer: ArrayBuffer;
  try {
    const res = await fetch(url, { signal });
    if (!res.ok) throw new LoadError(`${url}: HTTP ${res.status}`, 'network');
    buffer = onProgress ? await readWithProgress(res, onProgress) : await res.arrayBuffer();
  } catch (e) {
    if (e instanceof LoadError) throw e;
    if (signal?.aborted || (e as Error).name === 'AbortError') {
      throw new LoadError(`load of ${url} aborted`, 'aborted');
    }
    throw new LoadError(`${url}: ${(e as Error).message}`, 'network');
  }
  const glb = inlineToGlb(buffer);
  const loader = new GLTFLoader();
  // The site's scenes are meshopt-compressed (much smaller downloads). The
  // decoder is fetched only for such a scene: it instantiates WebAssembly,
  // which the preview page's security policy forbids (its scenes are not
  // compressed).
  if (usesMeshopt(glb)) {
    const { MeshoptDecoder } = await import('three/examples/jsm/libs/meshopt_decoder.module.js');
    await MeshoptDecoder.ready;
    loader.setMeshoptDecoder(MeshoptDecoder);
  }
  // Textures through <img> instead of fetch(): the preview page lets images
  // load from blob: URLs but blocks fetching them, which is what three's
  // default ImageBitmapLoader does in Chrome.
  loader.register((parser) => {
    (parser as unknown as { textureLoader: TextureLoader }).textureLoader = new TextureLoader(parser.options.manager);
    return { name: 'ifoxp_img_textures' };
  });
  const base = url.slice(0, url.lastIndexOf('/') + 1);
  try {
    const gltf = await loader.parseAsync(glb, base);
    ensureNormals(gltf.scene);
    return gltf.scene;
  } catch (e) {
    throw new LoadError(`${url}: ${(e as Error).message}`, 'parse');
  }
}

/**
 * Reads a response body chunk by chunk, reporting the share read so far, so
 * the loading screen can show real progress. Without a content-length (a
 * compressed or chunked reply) there is nothing honest to report.
 */
export async function readWithProgress(res: Response, onProgress: (fraction: number) => void): Promise<ArrayBuffer> {
  const total = Number(res.headers.get('content-length')) || 0;
  if (!res.body) return res.arrayBuffer();
  const reader = res.body.getReader();
  const chunks: Uint8Array[] = [];
  let read = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    read += value.byteLength;
    if (total) onProgress(Math.min(1, read / total));
  }
  const out = new Uint8Array(read);
  let at = 0;
  for (const c of chunks) {
    out.set(c, at);
    at += c.byteLength;
  }
  return out.buffer;
}

/**
 * Scenes ship without normals to save download: every face is flat, so the
 * shader takes its normal from screen-space derivatives. Only the outline
 * hulls need vertex normals; they are rebuilt here.
 */
export function ensureNormals(root: Object3D): void {
  root.traverse((o) => {
    const m = o as Mesh;
    if (m.isMesh && !m.geometry.getAttribute('normal')) m.geometry.computeVertexNormals();
  });
}

/** Whether a glb's JSON names the meshopt compression extension. */
function usesMeshopt(glb: ArrayBuffer): boolean {
  const view = new DataView(glb);
  if (glb.byteLength < 20 || view.getUint32(0, true) !== 0x46546c67) return false;
  const json = new TextDecoder().decode(new Uint8Array(glb, 20, view.getUint32(12, true)));
  return json.includes('EXT_meshopt_compression');
}
