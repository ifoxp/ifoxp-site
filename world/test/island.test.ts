// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { Group, Object3D, Scene, Vector3 } from 'three';
import { enterIsland } from '../src/island';
import { LoadError } from '../src/loader';
import type { Project } from '../src/content';

const project = (slug: string) => ({ slug, text: { uk: { title: slug }, en: { title: slug } } }) as unknown as Project;
const PROJECTS = [project('a'), project('b')];

function islandScene(): Group {
  const g = new Group();
  for (const [name, x] of [['stop_01_a', 0], ['stop_02_b', 7]] as const) {
    const o = new Object3D();
    o.name = name;
    o.userData.name = name;
    o.position.set(x, 0, 0);
    g.add(o);
  }
  return g;
}

function deps(load: (signal: AbortSignal) => Promise<Group>, search = '') {
  const scene = new Scene();
  const overviewRoot = new Object3D();
  scene.add(overviewRoot);
  const panel = { show: vi.fn(), list: vi.fn(), hide: vi.fn() };
  const flyToPose = vi.fn();
  return {
    scene, overviewRoot, panel, flyToPose,
    d: {
      url: './scenes/island_ai.glb',
      load: (_u: string, signal: AbortSignal) => load(signal),
      scene, overviewRoot, panel, projects: PROJECTS, lang: 'uk' as const, search,
      aspect: () => 16 / 9, flyToPose,
      prepare: () => ({ update: vi.fn(), dispose: vi.fn() }),
    },
  };
}

describe('enterIsland', () => {
  it('abort mid-load returns to the overview', async () => {
    const ac = new AbortController();
    const { d, overviewRoot, panel } = deps((signal) => new Promise((_, rej) => {
      signal.addEventListener('abort', () => rej(new LoadError('aborted', 'aborted')));
    }));
    const p = enterIsland(d, ac.signal);
    ac.abort();
    expect(await p).toBeNull();
    expect(overviewRoot.visible).toBe(true);
    expect(panel.list).not.toHaveBeenCalled();
  });

  it('load failure falls back to the project list', async () => {
    const { d, overviewRoot, panel } = deps(() => Promise.reject(new LoadError('x', 'network')));
    expect(await enterIsland(d, new AbortController().signal)).toBeNull();
    expect(overviewRoot.visible).toBe(true);
    expect(panel.list).toHaveBeenCalledWith(PROJECTS, 'uk');
  });

  it('entering starts at the deep-linked stop', async () => {
    const { d, overviewRoot, panel, flyToPose } = deps(() => Promise.resolve(islandScene()), '?project=b');
    const s = await enterIsland(d, new AbortController().signal);
    expect(s!.tour.current.slug).toBe('b');
    expect(overviewRoot.visible).toBe(false);
    expect(panel.show).toHaveBeenCalledWith(PROJECTS[1], 'uk', { index: 1, total: 2 });
    expect(flyToPose).toHaveBeenCalledTimes(1);
    expect(flyToPose.mock.calls[0][2]).toBe(true);  // the first stop is reached instantly, behind the transition
    s!.goTo('next');
    expect(s!.tour.current.slug).toBe('a');
    expect((flyToPose.mock.calls[1][0] as Vector3).isVector3).toBe(true);
    expect(flyToPose.mock.calls[1][2]).toBe(false);
  });

  it('leave restores the overview and removes the island', async () => {
    const { d, scene, overviewRoot, panel } = deps(() => Promise.resolve(islandScene()));
    const s = await enterIsland(d, new AbortController().signal);
    const before = scene.children.length;
    s!.leave();
    expect(overviewRoot.visible).toBe(true);
    expect(scene.children.length).toBe(before - 1);
    expect(panel.hide).toHaveBeenCalled();
  });

  it('the island is not shown before the transition has covered the screen', async () => {
    let cover!: () => void;
    const covered = new Promise<void>((r) => { cover = r; });
    const root = islandScene();
    const { d, scene, overviewRoot, flyToPose } = deps(() => Promise.resolve(root));
    const p = enterIsland({ ...d, covered }, new AbortController().signal);
    await new Promise((r) => setTimeout(r, 10));
    expect(root.parent).toBeNull();
    expect(overviewRoot.visible).toBe(true);
    expect(flyToPose).not.toHaveBeenCalled();
    cover();
    expect(await p).not.toBeNull();
    expect(root.parent).toBe(scene);
    expect(overviewRoot.visible).toBe(false);
  });
});
