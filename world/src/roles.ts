/**
 * Object names are the contract between the Blender scripts and this bundle:
 * art says what a thing is by naming it, code decides how it behaves.
 * See the role table in docs/superpowers/plans/2026-11-21-world-overview.md.
 */
export type IslandId = 'systems' | 'ai' | 'games';

export type Role =
  | { kind: 'island' | 'pick' | 'anchor' | 'sparks'; island: IslandId }
  | { kind: 'emit'; island: IslandId; flow?: true }
  | { kind: 'beacon'; island: IslandId; index: number }
  | { kind: 'screen'; island: IslandId; content: string }
  | { kind: 'stop'; order: number; slug: string }
  | { kind: 'spin'; axis: 'x' | 'y' | 'z'; rps: number }
  | { kind: 'path'; path: string; index: number }
  | { kind: 'car'; path: string; index: number }
  | { kind: 'bridge'; a: IslandId; b: IslandId };

const ISLANDS: readonly string[] = ['systems', 'ai', 'games'];
const isIsland = (s: string): s is IslandId => ISLANDS.includes(s);

export function parseRole(rawName: string): Role | null {
  // Blender's duplicate suffix is always three digits (.001); a spin speed has
  // at most two decimals, so `spin_z_0.25.001` stays unambiguous.
  let m: RegExpMatchArray | null = rawName.match(/^spin_([xyz])_(\d+(?:\.\d{1,2})?)(?:\.\d{3})?$/);
  if (m) return { kind: 'spin', axis: m[1] as 'x' | 'y' | 'z', rps: Number(m[2]) };
  const name = rawName.replace(/\.\d{3}$/, '');

  if ((m = name.match(/^(island|pick|anchor|sparks)_([a-z]+)$/)) && isIsland(m[2])) {
    return { kind: m[1] as 'island' | 'pick' | 'anchor' | 'sparks', island: m[2] };
  }
  if ((m = name.match(/^(emit|flow)_([a-z]+)_\d+$/)) && isIsland(m[2])) {
    // flowing water glows like any emissive part, and its light also runs
    return m[1] === 'flow' ? { kind: 'emit', island: m[2], flow: true } : { kind: 'emit', island: m[2] };
  }
  if ((m = name.match(/^stop_(\d+)_([a-z0-9-]+)$/))) {
    return { kind: 'stop', order: Number(m[1]), slug: m[2] };
  }
  if ((m = name.match(/^screen_([a-z]+)_([a-z]+)$/)) && isIsland(m[1])) {
    return { kind: 'screen', island: m[1], content: m[2] };
  }
  if ((m = name.match(/^beacon_([a-z]+)_(\d+)$/)) && isIsland(m[1])) {
    return { kind: 'beacon', island: m[1], index: Number(m[2]) };
  }
  if ((m = name.match(/^car_([a-z][a-z0-9_]*?)_(\d+)$/))) {
    return { kind: 'car', path: m[1], index: Number(m[2]) };
  }
  if ((m = name.match(/^path_([a-z][a-z0-9_]*?)_(\d+)$/))) {
    return { kind: 'path', path: m[1], index: Number(m[2]) };
  }
  if ((m = name.match(/^bridge_([a-z]+)_([a-z]+)$/)) && isIsland(m[1]) && isIsland(m[2])) {
    return { kind: 'bridge', a: m[1], b: m[2] };
  }
  return null;
}

/**
 * The role of a loaded object. GLTFLoader sanitizes node names (it removes
 * dots, so `spin_z_0.25` arrives as `spin_z_025`) but keeps the original in
 * userData.name, which is the one the art pipeline wrote.
 */
export function roleOf(o: { name: string; userData?: Record<string, unknown> }): Role | null {
  const original = o.userData?.name;
  return parseRole(typeof original === 'string' ? original : o.name);
}
