import { Raycaster, Vector2, Vector3, type Camera, type Mesh } from 'three';
import type { IslandId } from './roles';

const ray = new Raycaster();
const ndcV = new Vector2();

/** The island whose invisible pick proxy lies under a point in screen space (-1..1). */
export function hitIsland(camera: Camera, picks: Record<IslandId, Mesh>, ndc: { x: number; y: number }): IslandId | null {
  ray.setFromCamera(ndcV.set(ndc.x, ndc.y), camera);
  let best: { id: IslandId; d: number } | null = null;
  for (const id of Object.keys(picks) as IslandId[]) {
    const hit = ray.intersectObject(picks[id], false)[0];
    if (hit && (!best || hit.distance < best.d)) best = { id, d: hit.distance };
  }
  return best?.id ?? null;
}

/** Hover and click on islands, reported to the caller. */
export function createPicker(
  camera: Camera,
  picks: Record<IslandId, Mesh>,
  el: HTMLElement,
  on: { hover(id: IslandId | null): void; select(id: IslandId): void; wasDrag?(): boolean },
): () => void {
  let current: IslandId | null = null;
  const ndcOf = (e: PointerEvent | MouseEvent) => {
    const r = el.getBoundingClientRect();
    return { x: ((e.clientX - r.left) / r.width) * 2 - 1, y: -((e.clientY - r.top) / r.height) * 2 + 1 };
  };
  const move = (e: PointerEvent) => {
    const id = hitIsland(camera, picks, ndcOf(e));
    if (id !== current) {
      current = id;
      el.style.cursor = id ? 'pointer' : '';
      on.hover(id);
    }
  };
  const click = (e: MouseEvent) => {
    if (on.wasDrag?.()) return;
    const id = hitIsland(camera, picks, ndcOf(e));
    if (id) on.select(id);
  };
  el.addEventListener('pointermove', move);
  el.addEventListener('click', click);
  return () => {
    el.removeEventListener('pointermove', move);
    el.removeEventListener('click', click);
  };
}

/** An island's radius in world metres, whatever scale its pick proxy carries (quantized meshes do). */
export function islandRadius(pick: Mesh): number {
  pick.geometry.computeBoundingSphere();
  const s = pick.getWorldScale(new Vector3());
  return (pick.geometry.boundingSphere?.radius ?? 7) * Math.max(s.x, s.y, s.z);
}
