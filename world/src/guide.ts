import { Box3, Color, DirectionalLight, HemisphereLight, Vector3, type Group, type Mesh, type ShaderMaterial } from 'three';
import { Billboards } from './fx/billboards';
import { createFox, sparkle } from './fox';
import { roleOf } from './roles';
import { foxPerch } from './tour';

const SPARKS = 48;

/**
 * The fox guide inside an island: it flies to a perch beside each stop and
 * casts a spell at the project; sparkles stream from its paw to the model and
 * the model's glowing parts flare in answer.
 */
export function foxGuide(g: Group): { onStop(at: Vector3): void; update(t: number, dt: number): void } | null {
  const node = g.getObjectByName('fox');
  if (!node) return null;
  g.updateMatrixWorld(true);
  const centre = g.getWorldPosition(new Vector3());
  // the glowing parts of the island, by where they stand, so a stop can flare its own
  const glows: { at: Vector3; m: ShaderMaterial; o: import('three').Object3D; y: number }[] = [];
  g.traverse((o) => {
    const r = roleOf(o);
    if (r?.kind !== 'emit' || !(o as Mesh).isMesh || (o.userData.name ?? o.name).includes('fox')) return;
    const at = new Box3().setFromObject(o).getCenter(new Vector3());
    glows.push({ at, m: (o as Mesh).material as ShaderMaterial, o, y: o.position.y });
  });
  // the fox is not baked (it flies everywhere): a moonlit sky light and a warm key light it alone uses
  const sky = new HemisphereLight('#cfeaff', '#2a1d3a', 2.2);
  const key = new DirectionalLight('#ffe0c0', 2.0);
  key.position.set(-4, 8, 6);
  g.add(sky, key);
  const sparks = new Billboards(SPARKS, { additive: true });
  const gold = new Color('#ffe9a8'), cyan = new Color('#8ff7ff');
  for (let i = 0; i < SPARKS; i++) sparks.color(i, i % 3 ? cyan : gold);
  g.add(sparks.mesh);
  let target: Vector3 | null = null;
  let flare: typeof glows = [];
  const paw = new Vector3(), tmp = new Vector3();
  const fox = createFox(node, {
    onArrive: () => {
      if (!target) return;
      flare = glows.filter((x) => x.at.distanceTo(target!) < 3.5);
    },
  });
  return {
    onStop(at) {
      target = at.clone();
      flare.forEach((f) => { f.m.uniforms.uEmissiveBoost.value = 0; f.o.position.y = f.y; });
      flare = [];
      fox.flyTo(foxPerch(at, centre), at);
    },
    update(t, dt) {
      fox.update(t, dt);
      const c = fox.casting;
      node.getWorldPosition(paw).add(tmp.set(0, 0.35, 0));
      for (let i = 0; i < SPARKS; i++) {
        if (c > 0 && target) {
          const age = (c * 1.6 + i / SPARKS) % 1;
          sparks.set(i, sparkle(i, age, paw, target, tmp), 0.16 + 0.08 * Math.sin(i + t * 9));
        } else {
          // idle: a few motes circling the fox
          const a = t * 1.2 + i * 0.9;
          sparks.set(i, tmp.set(paw.x + Math.cos(a) * 0.45, paw.y - 0.2 + Math.sin(a * 1.3) * 0.25, paw.z + Math.sin(a) * 0.45),
            i % 4 === 0 ? 0.05 : 0);
        }
      }
      sparks.commit();
      const boost = c > 0 ? 1.4 * Math.sin(Math.PI * Math.min(1, c * 1.2)) : 0;
      // the project answers the spell: its glowing parts flare and hop
      flare.forEach((f) => { f.m.uniforms.uEmissiveBoost.value = boost; f.o.position.y = f.y + 0.12 * Math.abs(Math.sin(c * Math.PI * 3)) * (c > 0 ? 1 : 0); });
    },
  };
}
