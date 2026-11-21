import {
  Color, Mesh, PerspectiveCamera, Scene, SRGBColorSpace, WebGLRenderer,
  type MeshStandardMaterial, type Texture,
} from 'three';
import { loadScene } from './loader';
import { createStylizedMaterial } from './material';
import { palette } from './palette';

const SCENE_URL = './scenes/test_object.glb';

/**
 * Starts the world inside root. Anything that goes wrong leaves the poster
 * and the HTML in place: the page must never end up as a blank canvas.
 */
export async function boot(root: HTMLElement): Promise<'running' | 'fallback'> {
  const canvas = root.querySelector('canvas');
  const fail = (reason: unknown): 'fallback' => {
    console.error('world: showing the poster instead of 3D:', reason);
    root.classList.add('world--fallback');
    return 'fallback';
  };
  if (!canvas) return fail('no canvas');
  const gl = canvas.getContext('webgl2', { antialias: true, powerPreference: 'high-performance' });
  if (!gl) return fail('WebGL 2 is unavailable');

  try {
    const renderer = new WebGLRenderer({ canvas, context: gl, antialias: true });
    renderer.outputColorSpace = SRGBColorSpace;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    const scene = new Scene();
    scene.background = new Color(palette.sky.horizon);
    const camera = new PerspectiveCamera(42, 1, 0.1, 500);
    camera.position.set(7, 5.5, 7);
    camera.lookAt(0, 0.6, 0);

    const world = await loadScene(SCENE_URL);
    applyStylized(world);
    scene.add(world);

    const resize = () => {
      const w = root.clientWidth || 1;
      const h = root.clientHeight || 1;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    };
    resize();
    window.addEventListener('resize', resize);
    renderer.setAnimationLoop(() => renderer.render(scene, camera));
    root.classList.add('world--running');
    return 'running';
  } catch (e) {
    return fail(e);
  }
}

/** Swaps the exported PBR materials for the shared stylized one. */
export function applyStylized(root: Scene | import('three').Object3D): void {
  root.traverse((o) => {
    const mesh = o as Mesh;
    if (!mesh.isMesh) return;
    const map = (mesh.material as MeshStandardMaterial).map as Texture | null;
    if (!map) return;
    mesh.material = createStylizedMaterial(map, { fogColor: new Color(palette.sky.horizon) });
  });
}
