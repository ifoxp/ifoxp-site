import { Vector3, type Camera, type Object3D } from 'three';
import type { IslandId } from './roles';

export interface LabelText {
  title: string;
  line: string;
}

/**
 * HTML labels pinned above each island: real buttons, so they are sharp,
 * readable by screen readers, and reachable with Tab and Enter.
 */
export function createLabels(
  container: HTMLElement,
  anchors: Record<IslandId, Object3D>,
  text: Record<IslandId, LabelText>,
  on: { select(id: IslandId): void; hover(id: IslandId | null): void },
): { update(camera: Camera, w: number, h: number): void; setVisible(v: boolean): void } {
  const els = {} as Record<IslandId, HTMLButtonElement>;
  for (const id of Object.keys(anchors) as IslandId[]) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'world-label';
    b.innerHTML = `<strong></strong><span></span>`;
    b.querySelector('strong')!.textContent = text[id].title;
    b.querySelector('span')!.textContent = text[id].line;
    b.addEventListener('click', () => on.select(id));
    b.addEventListener('pointerenter', () => on.hover(id));
    b.addEventListener('pointerleave', () => on.hover(null));
    b.addEventListener('focus', () => on.hover(id));
    b.addEventListener('blur', () => on.hover(null));
    container.appendChild(b);
    els[id] = b;
  }
  const p = new Vector3();
  return {
    update(camera, w, h) {
      for (const id of Object.keys(els) as IslandId[]) {
        anchors[id].getWorldPosition(p).project(camera);
        const behind = p.z > 1;
        const el = els[id];
        el.style.visibility = behind ? 'hidden' : '';
        el.style.transform = `translate(${((p.x + 1) / 2) * w}px, ${((1 - p.y) / 2) * h}px) translate(-50%, -100%)`;
      }
    },
    setVisible(v) {
      container.classList.toggle('world-labels--hidden', !v);
      // invisible labels must not be reachable with Tab
      for (const el of Object.values(els)) el.tabIndex = v ? 0 : -1;
    },
  };
}
