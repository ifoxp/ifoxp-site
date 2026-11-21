import {
  Color, Mesh, PerspectiveCamera, Scene, SRGBColorSpace, WebGLRenderer,
  type MeshStandardMaterial, type Texture,
} from 'three';
import { getGPUTier } from 'detect-gpu';
import { LoopGate } from './loop';
import { loadScene } from './loader';
import { FpsGovernor, initialTier, settingsFor, tierOverride, type Tier } from './quality';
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
  const tier = await chooseTier();
  if (tier === 0) return fail('quality tier 0 (no GPU answer or reduced motion)');
  const gl = canvas.getContext('webgl2', { antialias: true, powerPreference: 'high-performance' });
  if (!gl) return fail('WebGL 2 is unavailable');

  try {
    const renderer = new WebGLRenderer({ canvas, context: gl, antialias: true });
    renderer.outputColorSpace = SRGBColorSpace;
    let settings = settingsFor(tier);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, settings.dpr));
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
    const gate = new LoopGate();
    document.addEventListener('visibilitychange', () => { gate.visible = !document.hidden; });
    new IntersectionObserver(([e]) => { gate.onScreen = e.isIntersecting; }).observe(root);
    const governor = new FpsGovernor(tier);
    let current: Tier = tier;
    let prev = 0;
    renderer.setAnimationLoop((now) => {
      const t = gate.elapsed(now);
      if (!gate.shouldRender()) return;
      const dt = Math.min(t - prev, 0.1);
      prev = t;
      if (dt > 0) {
        const next = governor.sample(dt);
        if (next !== current) {
          current = next;
          settings = settingsFor(next);
          renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, settings.dpr));
          resize();
        }
      }
      renderer.render(scene, camera);
    });
    root.classList.add('world--running');
    return 'running';
  } catch (e) {
    return fail(e);
  }
}

async function chooseTier(): Promise<Tier> {
  const forced = tierOverride(location.search);
  if (forced !== null) return forced;
  const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
  try {
    const gpu = await getGPUTier({ benchmarksURL: './detect-gpu' });
    return initialTier({ tier: gpu.tier, isMobile: !!gpu.isMobile }, reduced);
  } catch {
    return initialTier(null, reduced);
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
