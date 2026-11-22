import type { IslandId } from './roles';

/**
 * Wheel zoom on the overview: the first scroll in flies close to the island
 * nearest the mouse (a look, not an entry); scrolling in again enters it;
 * scrolling out while close goes back to all the islands.
 */
export function wheelIntent(s: { state: 'idle' | 'flying' | 'focused'; peeking: boolean }, deltaY: number):
  'peek' | 'enter' | 'out' | null {
  if (s.state === 'idle') return deltaY < 0 ? 'peek' : null;
  if (s.state === 'focused' && s.peeking) return deltaY < 0 ? 'enter' : 'out';
  return null;
}

export function nearestIsland(ndc: { x: number; y: number }, at: Record<IslandId, { x: number; y: number }>): IslandId {
  let best: IslandId = 'ai', d = Infinity;
  for (const id of Object.keys(at) as IslandId[]) {
    const dd = (at[id].x - ndc.x) ** 2 + (at[id].y - ndc.y) ** 2;
    if (dd < d) { d = dd; best = id; }
  }
  return best;
}
