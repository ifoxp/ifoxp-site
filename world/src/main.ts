import { CanvasTexture, PerspectiveCamera, Scene, SRGBColorSpace, WebGLRenderer } from 'three';
import { getGPUTier } from 'detect-gpu';
import { LoopGate } from './loop';
import { loadScene } from './loader';
import { FpsGovernor, initialTier, settingsFor, tierOverride, type Tier } from './quality';
import { createLabels, type LabelText } from './labels';
import { buildOverview } from './overview';
import { watchContextLoss } from './context';
import { createPost } from './post';
import { createPicker, islandRadius } from './picking';
import type { IslandId } from './roles';
import { palette } from './palette';
import { CameraRig } from './rig';
import { enterIsland, type IslandSession } from './island';
import { createPanel } from './panel';
import { foxGuide } from './guide';
import { createSkyLife } from './sky';
import { projectsOf } from './content';
import { projectFromUrl } from './tour';
import { nearestIsland, wheelIntent } from './zoom';
import { LOOKS, MOOD } from './look';

// A page can point at another copy of the scene (the private preview serves
// it as glTF JSON, because preview pages refuse .glb files).
const SCENE_URL =
  document.querySelector<HTMLMetaElement>('meta[name="world-scene"]')?.content ?? './scenes/overview.glb';

// Ukrainian copy for the preview; the content plan moves it into locale files.
const LABELS: Record<IslandId, LabelText> = {
  systems: { title: 'Системи', line: 'Складне, доведене до релізу' },
  ai: { title: 'ШІ в бізнесі · Kness Group', line: 'Інженерія й агенти в енергетиці' },
  games: { title: 'Ігри й творчість', line: 'Моди, ШІ, що вчиться, гейм-джеми' },
};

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
    const look = LOOKS[MOOD];
    scene.background = skyTexture(look.sky);
    root.style.background = `linear-gradient(180deg, ${look.sky.map(([at, c]) => `${c} ${Math.round(at * 100)}%`).join(', ')})`;
    const camera = new PerspectiveCamera(42, 1, 0.5, 600);
    const still = new URLSearchParams(location.search).has('still');
    const rig = new CameraRig(camera, still);

    const loaderBar = root.querySelector<HTMLElement>('.world-loader');
    const loaderPct = root.querySelector<HTMLElement>('.world-loader-pct');
    const world = await loadScene(SCENE_URL, undefined, (f) => {
      loaderBar?.style.setProperty('--p', f.toFixed(3));
      if (loaderPct) loaderPct.textContent = `збираю світ… ${Math.round(f * 100)}%`;
    });
    const overview = buildOverview(world, { ...palette, sky: { ...palette.sky, horizon: look.haze } }, settings, { cloudTint: look.clouds, sunGlow: look.glow });
    scene.add(overview.root);

    let post = createPost(renderer, scene, camera, settings);
    const pointer = { x: 0, y: 0 };
    root.addEventListener('pointermove', (e) => {
      const r = root.getBoundingClientRect();
      pointer.x = ((e.clientX - r.left) / r.width) * 2 - 1;
      pointer.y = ((e.clientY - r.top) / r.height) * 2 - 1;
    });
    root.addEventListener('pointerleave', () => { pointer.x = 0; pointer.y = 0; });

    const picks = Object.fromEntries(
      (Object.keys(overview.islands) as IslandId[]).map((id) => [id, overview.islands[id].pick]),
    ) as Record<IslandId, import('three').Mesh>;
    const anchors = Object.fromEntries(
      (Object.keys(overview.islands) as IslandId[]).map((id) => [id, overview.islands[id].anchor]),
    ) as Record<IslandId, import('three').Object3D>;
    const card = root.querySelector<HTMLElement>('.world-card');
    let arriving: IslandId | null = null;
    let peeking = false;  // flown close by the wheel: a look, not an entry
    const select = (id: IslandId, peek = false) => {
      peeking = peek;
      const h = overview.islands[id];
      const radius = islandRadius(h.pick) * 0.9;
      const position = h.root.getWorldPosition(new (camera.position.constructor as typeof import('three').Vector3)());
      if (rig.flyTo(id, { position, radius })) {
        arriving = id;
        overview.setHover(null);
        labels.setVisible(false);
      }
    };
    const labels = createLabels(root.querySelector<HTMLElement>('.world-labels')!, anchors, LABELS, {
      select,
      hover: (id) => { if (rig.state === 'idle') overview.setHover(id); },
    });
    // dragging turns the world; a press that barely moved still counts as a click
    let dragFrom: number | null = null;
    let lastX = 0;
    let moved = 0;
    canvas.addEventListener('pointerdown', (e) => {
      dragFrom = lastX = e.clientX;
      moved = 0;
      canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener('pointermove', (e) => {
      if (dragFrom === null) return;
      const dx = e.clientX - lastX;
      lastX = e.clientX;
      moved += Math.abs(dx);
      if (moved > 6) rig.drag(-dx / (root.clientWidth || 1));
    });
    const endDrag = () => { dragFrom = null; };
    canvas.addEventListener('pointerup', endDrag);
    canvas.addEventListener('pointercancel', endDrag);
    createPicker(camera, picks, canvas, {
      wasDrag: () => moved > 6,
      hover: (id) => { if (rig.state === 'idle') overview.setHover(id); },
      select: (id) => { if (rig.state === 'idle') select(id); else if (peeking && rig.state === 'focused' && arriving === id) arrive(id); },
    });
    // inside an island: its own scene, the guided tour and the case panel
    let session: IslandSession | null = null;
    let guide: ReturnType<typeof foxGuide> = null;
    let focusAt: import('three').Vector3 | null = null;
    // the depth-of-field focus glides to the new stop instead of jumping
    const focusCur = new (camera.position.constructor as typeof import('three').Vector3)();
    let entering: AbortController | null = null;
    // leaving is an idempotent reset: whatever state we are in (loading, gliding,
    // a failed load showing the list), everything inside-island goes away
    const iris = root.querySelector<HTMLElement>('.world-iris');
    const IRIS_MS = 700;  // the CSS transition of .world-iris
    let leaving = false;
    const reset = () => {
      entering?.abort();
      entering = null;
      if (session) setPost(false);
      session?.leave();
      session = null;
      focusAt = null;
      panel.hide();
      if (card) card.hidden = true;
      arriving = null;
      rig.flyTo('overview');
    };
    const backToIslands = () => {
      if (leaving) return;
      if (!session) {  // still loading, or a failed load: nothing to hide behind the iris
        reset();
        iris?.classList.remove('world-iris--cover', 'world-iris--now');
        return;
      }
      // from inside an island: the iris closes, the island goes, the iris opens on the overview
      leaving = true;
      panel.hide();
      iris?.classList.add('world-iris--cover', 'world-iris--now');
      setTimeout(() => {
        reset();
        setTimeout(() => { iris?.classList.remove('world-iris--cover', 'world-iris--now'); leaving = false; }, 250);
      }, IRIS_MS);
    };
    const panel = createPanel(root, {
      next: () => session?.goTo('next'),
      prev: () => session?.goTo('prev'),
      back: backToIslands,
    });
    const islandProjects = projectsOf('ai');
    const enter = async (id: IslandId) => {
      const mine = new AbortController();
      entering = mine;
      // the transition: a magic iris closes over the screen while the island loads
      const status = iris?.querySelector('span');
      if (status) status.textContent = '';
      const started = performance.now();
      iris?.classList.add('world-iris--cover');
      const result = await enterIsland({
        url: SCENE_URL.replace('overview', `island_${id}`),
        load: loadScene,
        scene,
        overviewRoot: overview.layer,
        panel,
        projects: islandProjects,
        lang: 'uk',
        search: location.search,
        aspect: () => (root.clientWidth || 1) / (root.clientHeight || 1),
        flyToPose: (pos, lookAt, instant) => rig.flyToPose(pos, lookAt, instant ? 0.01 : 1.1),
        // the island appears only once the iris has closed (its 350 ms delay plus the close),
        // however fast a cached scene loads
        covered: new Promise((r) => setTimeout(r, 350 + IRIS_MS + 30)),
        prepare: (g) => {
          const inner = buildOverview(g, palette, settings, { interior: true });
          guide = foxGuide(g, () => camera.position);
          const air = createSkyLife(15);
          g.add(air.group);
          return {
            update: (t, dt) => { inner.update(t, dt); guide?.update(t, dt); air.update(t, dt); },
            dispose: () => {
              inner.dispose();
              guide = null;
              // free the island's GPU memory: a visitor may go in and out many times
              g.traverse((o) => {
                const m = o as import('three').Mesh;
                if (!m.isMesh) return;
                m.geometry.dispose();
                for (const mat of [m.material].flat() as import('three').ShaderMaterial[]) {
                  for (const v of Object.values(mat.uniforms ?? {})) (v.value as { isTexture?: boolean; dispose?: () => void })?.isTexture && (v.value as { dispose(): void }).dispose();
                  (mat as unknown as { map?: { dispose(): void } }).map?.dispose();
                  mat.dispose();
                }
              });
            },
          };
        },
        onStop: (at, slug) => {
          guide?.onStop(at, slug);
          if (!focusAt) focusCur.copy(at);  // the first stop is in focus at once
          focusAt = at.clone();
        },
        onProgress: (f) => { if (status) status.textContent = `${Math.round(f * 100)}%`; },
      }, mine.signal);
      if (entering !== mine) { result?.leave(); return; }  // the visitor left meanwhile
      entering = null;
      session = result;
      if (session) setPost(true);
      // open the iris once it has fully closed (its 350 ms delay plus the close) and the
      // island's first frames are drawn behind it, however fast the scene loaded
      const wait = Math.max(150, 350 + IRIS_MS + 150 - (performance.now() - started));
      setTimeout(() => iris?.classList.remove('world-iris--cover'), wait);
    };
    card?.querySelector('button')?.addEventListener('click', backToIslands);

    const setPost = (island: boolean) => {
      post.dispose();
      post = createPost(renderer, scene, camera, settings, { island });
      post.setSize(root.clientWidth || 1, root.clientHeight || 1);
      if (island && focusAt) post.focus?.(focusAt);
    };
    // after a wheel look, enter the island we are close to (as a click would have)
    const arrive = (id: IslandId) => {
      if (session || entering || leaving) return;  // a click and a scroll at once must not enter twice
      peeking = false;
      if (id === 'ai') void enter('ai');
      else if (card) {
        card.querySelector('p')!.innerHTML = 'Острів <b data-island></b> відкриється на наступному етапі.';
        card.querySelector('[data-island]')!.textContent = LABELS[id].title;
        card.hidden = false;
        card.querySelector('button')?.focus();
      }
    };
    let wheelLock = 0;
    canvas.addEventListener('wheel', (e) => {
      if (session || entering) return;
      e.preventDefault();
      if (performance.now() < wheelLock) return;
      const intent = wheelIntent({ state: rig.state, peeking }, e.deltaY);
      if (!intent) return;
      wheelLock = performance.now() + 700;
      if (intent === 'peek') {
        const r = canvas.getBoundingClientRect();
        const ndc = { x: ((e.clientX - r.left) / r.width) * 2 - 1, y: -(((e.clientY - r.top) / r.height) * 2 - 1) };
        const at = {} as Record<IslandId, { x: number; y: number }>;
        for (const id of Object.keys(overview.islands) as IslandId[]) {
          const p = overview.islands[id].root.getWorldPosition(new (camera.position.constructor as typeof import('three').Vector3)()).project(camera);
          at[id] = { x: p.x, y: p.y };
        }
        select(nearestIsland(ndc, at), true);
      } else if (intent === 'enter' && arriving) arrive(arriving);
      else if (intent === 'out') { peeking = false; backToIslands(); }
    }, { passive: false });

    const resize = () => {
      const w = root.clientWidth || 1;
      const h = root.clientHeight || 1;
      renderer.setSize(w, h, false);
      post.setSize(w, h);
      rig.setAspect(w / h);
    };
    resize();
    window.addEventListener('resize', resize);
    window.addEventListener('orientationchange', resize);
    const gate = new LoopGate();
    let loop: ((now: number) => void) | null = null;
    watchContextLoss(canvas, root, {
      pause: () => {
        renderer.setAnimationLoop(null);
        labels.setVisible(false);
        if (card) card.hidden = true;
      },
      resume: () => {
        labels.setVisible(rig.state === 'idle');
        renderer.setAnimationLoop(loop);
      },
    });
    document.addEventListener('visibilitychange', () => { gate.visible = !document.hidden; });
    new IntersectionObserver(([e]) => { gate.onScreen = e.isIntersecting; }).observe(root);
    const governor = new FpsGovernor(tier);
    let current: Tier = tier;
    let prev = 0;
    loop = (now: number) => {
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
          post.dispose();
          post = createPost(renderer, scene, camera, settings, { island: !!session });
          if (session && focusAt) post.focus?.(focusAt);  // a new composer keeps the focus
          overview.applySettings(settings);  // e.g. no grass on a device that cannot keep up
          resize();
        }
      }
      overview.update(t, dt);
      session?.update(t, dt);
      if (session && focusAt) {
        focusCur.lerp(focusAt, 1 - Math.exp(-dt * 2.5));
        post.focus?.(focusCur);
      }
      const was = rig.state;
      rig.update(t, rig.state === 'idle' ? pointer : { x: 0, y: 0 });
      if (was === 'flying' && rig.state === 'focused' && peeking) {
        // a look from the wheel: stay close; scrolling again enters, scrolling out goes back
      } else if (was === 'flying' && rig.state === 'focused' && arriving === 'ai' && !session && !entering) {
        void enter('ai');
      } else if (was === 'flying' && rig.state === 'focused' && arriving && arriving !== 'ai' && card) {
        card.querySelector('p')!.innerHTML = 'Острів <b data-island></b> відкриється на наступному етапі.';
        card.querySelector('[data-island]')!.textContent = LABELS[arriving].title;
        card.hidden = false;
        card.querySelector('button')?.focus();
        root.dispatchEvent(new CustomEvent('world:island', { detail: { id: arriving } }));
      }
      if (was === 'flying' && rig.state === 'idle') labels.setVisible(true);
      labels.update(camera, root.clientWidth, root.clientHeight);
      post.render(dt);
    };
    renderer.setAnimationLoop(loop);
    root.classList.add('world--running');
    // a deep link to a Kness project flies straight into the island
    const deep = projectFromUrl(location.search);
    if (deep && islandProjects.some((p) => p.slug === deep)) select('ai');
    return 'running';
  } catch (e) {
    return fail(e);
  }
}

/** The sky as a vertical gradient texture, so post-processing sees it too. */
function skyTexture(stops: [number, string][]): CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 2;
  c.height = 512;
  const g = c.getContext('2d')!;
  const gr = g.createLinearGradient(0, 0, 0, 512);
  for (const [at, colour] of stops) gr.addColorStop(at, colour);
  g.fillStyle = gr;
  g.fillRect(0, 0, 2, 512);
  const tex = new CanvasTexture(c);
  tex.colorSpace = SRGBColorSpace;
  return tex;
}

async function chooseTier(): Promise<Tier> {
  const forced = tierOverride(location.search);
  if (forced !== null) return forced;
  const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
  try {
    const gpu = await getGPUTier({ benchmarksURL: './detect-gpu' });
    return initialTier({ tier: gpu.tier, isMobile: !!gpu.isMobile, type: gpu.type }, reduced);
  } catch {
    return initialTier(null, reduced);
  }
}
