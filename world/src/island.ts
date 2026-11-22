import { Vector3, type Group, type Object3D, type Scene } from 'three';
import type { Lang, Project } from './content';
import { LoadError } from './loader';
import type { Panel } from './panel';
import { Tour, projectFromUrl, stopPose, stopsFrom } from './tour';

/** What entering an island needs; injected, so the flow can be tested without WebGL. */
export interface IslandDeps {
  url: string;
  load(url: string, signal: AbortSignal, onProgress?: (f: number) => void): Promise<Group>;
  scene: Scene;
  /** The overview's islands: hidden while inside an island (sky, clouds and backdrop stay). */
  overviewRoot: Object3D;
  panel: Panel;
  projects: Project[];
  lang: Lang;
  search: string;
  aspect(): number;
  /** instant: jump there (behind the entry transition) instead of gliding. */
  flyToPose(pos: Vector3, look: Vector3, instant: boolean): void;
  /** Materials, motion and live screens for the loaded scene. */
  prepare(root: Group): { update(t: number, dt: number): void; dispose(): void };
  onProgress?(f: number): void;
  /** Resolves once the entry transition covers the screen: the island is shown only behind it. */
  covered?: Promise<void>;
  /** Called on every move of the tour (the fox runs there). */
  onStop?(at: Vector3, slug: string): void;
}

export interface IslandSession {
  tour: Tour;
  goTo(to: string | 'next' | 'prev'): void;
  update(t: number, dt: number): void;
  leave(): void;
}

/**
 * Loads an island's own scene and starts its guided tour. On abort it quietly
 * returns null (the visitor went back); on any other failure it shows the
 * island's projects as a plain list, so there is never just a blank canvas.
 */
export async function enterIsland(d: IslandDeps, signal: AbortSignal): Promise<IslandSession | null> {
  let root: Group;
  try {
    root = await d.load(d.url, signal, d.onProgress);
  } catch (e) {
    if (!(e instanceof LoadError && e.cause === 'aborted') && !signal.aborted) d.panel.list(d.projects, d.lang);
    return null;
  }
  if (signal.aborted) return null;
  await d.covered;
  if (signal.aborted) return null;
  const stops = stopsFrom(root);
  if (!stops.length) {
    d.panel.list(d.projects, d.lang);
    return null;
  }
  const life = d.prepare(root);
  d.scene.add(root);
  d.overviewRoot.visible = false;
  const tour = new Tour(stops);
  const centre = root.getWorldPosition(new Vector3());

  const open = (instant = false) => {
    const stop = tour.current;
    const { pos, look } = stopPose(stop.at, centre, d.aspect());
    d.flyToPose(pos, look, instant);
    d.onStop?.(stop.at, stop.slug);
    const p = d.projects.find((x) => x.slug === stop.slug);
    if (p) d.panel.show(p, d.lang, { index: tour.index, total: tour.stops.length });
  };
  const deep = projectFromUrl(d.search);
  if (deep) tour.select(deep);
  open(true);

  return {
    tour,
    goTo(to) {
      if (to === 'next') tour.next();
      else if (to === 'prev') tour.prev();
      else tour.select(to);
      open();
    },
    update: (t, dt) => life.update(t, dt),
    leave() {
      d.panel.hide();
      d.scene.remove(root);
      life.dispose();
      d.overviewRoot.visible = true;
    },
  };
}
