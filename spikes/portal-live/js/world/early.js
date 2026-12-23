// The programs the card must build take as long as anything here, and need none of the shapes: they are asked for while the
// shapes are still on their way. What is asked for again later is found ready (a program goes by its key).
import { T } from '../common.js'; import { stoneMat, NOSEG } from '../stone.js'; import { cliffMat, iceMat, timberMat } from '../midgard.js';
import { cragMat } from './crags.js'; import { materials } from './evergreens.js'; import { IDS as WOOD } from './deadwood.js'; import { IDS as PROP } from './props.js'; import { giantMats, stoneMany } from './place.js';
export function early(ren, scene, cam, low) {
  const s = new T.Scene(), g = new T.PlaneGeometry(1, 1), one = (m) => s.add(new T.Mesh(g, m)), many = (m) => s.add(new T.InstancedMesh(g, m, 1)), P = Object.values(PROP).map((f) => f());
  [cragMat(), cliffMat(true), cliffMat(false, true), ...Object.values(giantMats()), ...P, ...[{}, { segs: NOSEG() }, { gild: 1 }, { kind: 1, sigil: 1 }, { kind: 2 }, { kind: 3 }].map((o) => stoneMat({ seed: 1, ...o }))].forEach(one);
  const E = materials(low); [E.needles, E.bark, E.far, ...Object.values(WOOD).map((f) => f()), ...P, iceMat(), timberMat(), stoneMany].forEach(many); s.traverse((o) => { o.layers.enableAll(); }); return ren.compileAsync(s, cam, scene);
}
