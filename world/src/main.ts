import { PerspectiveCamera, Scene, SRGBColorSpace, WebGLRenderer } from 'three';
import { getGPUTier } from 'detect-gpu';
import { LoopGate } from './loop';
import { loadScene } from './loader';
import { FpsGovernor, initialTier, settingsFor, tierOverride, type Tier } from './quality';
import { buildOverview } from './overview';
import { palette } from './palette';
import { CameraRig } from './rig';

const SCENE_URL = './scenes/overview.glb';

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
    const renderer = new WebGLRenderer({ canvas, context: gl, antialias: true, alpha: true });
    renderer.outputColorSpace = SRGBColorSpace;
    renderer.setClearColor(0x000000, 0);
    let settings = settingsFor(tier);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, settings.dpr));
    const scene = new Scene();
    const camera = new PerspectiveCamera(42, 1, 0.5, 600);
    const still = new URLSearchParams(location.search).has('still');
    const rig = new CameraRig(camera, still);

    const world = await loadScene(SCENE_URL);
    const overview = buildOverview(world, palette, settings);
    scene.add(overview.root);

    const pointer = { x: 0, y: 0 };
    root.addEventListener('pointermove', (e) => {
      const r = root.getBoundingClientRect();
      pointer.x = ((e.clientX - r.left) / r.width) * 2 - 1;
      pointer.y = ((e.clientY - r.top) / r.height) * 2 - 1;
    });
    root.addEventListener('pointerleave', () => { pointer.x = 0; pointer.y = 0; });

    const resize = () => {
      const w = root.clientWidth || 1;
      const h = root.clientHeight || 1;
      renderer.setSize(w, h, false);
      rig.setAspect(w / h);
    };
    resize();
    window.addEventListener('resize', resize);
    window.addEventListener('orientationchange', resize);
    const gate = new LoopGate();
    document.addEventListener('visibilitychange', () => { gate.visible = !document.hidden; });
    new IntersectionObserver(([e]) => { gate.onScreen = e.isIntersecting; }).observe(root);
    const governor = new FpsGovernor(tier);
    let current: Tier = tier;
    let prev = 0;
    renderer.setAnimationLoop((now) => {
      const t = still ? 4 : gate.elapsed(now);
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
      overview.update(t, dt);
      rig.update(t, pointer);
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
