import { Box3, Color, DirectionalLight, HemisphereLight, Vector3, type Group, type Mesh, type Object3D, type ShaderMaterial } from 'three';
import { Billboards } from './fx/billboards';
import { actAt } from './acts';
import { createFox, sparkle } from './fox';
import { roleOf } from './roles';
import { setFoxLine } from './screens';
import { foxPerch } from './tour';

const SPARKS = 48;

/**
 * The fox guide inside an island: it flies to each project's act point
 * (act_<slug>, looking at actlook_<slug>; else a perch beside the stop) and
 * plays that project's act (acts.ts): a pose, and effects around it — a spell
 * of sparkles, an electric shock, confetti, the project's glowing parts
 * flaring and hopping, a line on the project's screen.
 */
export function foxGuide(g: Group): { onStop(at: Vector3, slug: string): void; update(t: number, dt: number): void } | null {
  const node = g.getObjectByName('fox');
  if (!node) return null;
  g.updateMatrixWorld(true);
  const centre = g.getWorldPosition(new Vector3());
  const marks = new Map<string, Vector3>();
  g.traverse((o) => {
    const n = (o.userData.name ?? o.name) as string;
    if (/^act(look)?_/.test(n)) marks.set(n, o.getWorldPosition(new Vector3()));
  });
  // the glowing parts of the island, by where they stand, so a stop can flare its own
  const glows: { at: Vector3; m: ShaderMaterial; o: Object3D; y: number }[] = [];
  g.traverse((o) => {
    const r = roleOf(o);
    if (r?.kind !== 'emit' || !(o as Mesh).isMesh || (o.userData.name ?? o.name).includes('fox')) return;
    glows.push({ at: new Box3().setFromObject(o).getCenter(new Vector3()), m: (o as Mesh).material as ShaderMaterial, o, y: o.position.y });
  });
  // the fox is not baked (it flies everywhere): a moonlit sky light and a warm key light
  const sky = new HemisphereLight('#cfeaff', '#2a1d3a', 2.2);
  const key = new DirectionalLight('#ffe0c0', 2.0);
  key.position.set(-4, 8, 6);
  g.add(sky, key);
  const sparks = new Billboards(SPARKS, { additive: true });
  const flash = new Billboards(1, { additive: true });
  flash.color(0, new Color('#fff3a0'));
  g.add(sparks.mesh, flash.mesh);
  const palettes = {
    magic: [new Color('#8ff7ff'), new Color('#ffe9a8')],
    shock: [new Color('#fff7b0'), new Color('#9fd8ff')],
    confetti: [new Color('#ff5a8a'), new Color('#5dff8a'), new Color('#ffd23f'), new Color('#7f8cff')],
  };
  let mode: keyof typeof palettes | 'none' = 'magic';
  const paint = (m: keyof typeof palettes) => {
    if (m === mode) return;
    mode = m;
    for (let i = 0; i < SPARKS; i++) sparks.color(i, palettes[m][i % palettes[m].length]);
  };
  paint('confetti');
  paint('magic');

  let slug = '', look: Vector3 | null = null, landedAt = -1, now = 0;
  let near: typeof glows = [];
  const paw = new Vector3(), tmp = new Vector3();
  const fox = createFox(node, { onArrive: () => { landedAt = now; } });
  const quiet = () => {
    near.forEach((f) => { f.m.uniforms.uEmissiveBoost.value = 0; f.o.position.y = f.y; });
    setFoxLine(null);
  };

  return {
    onStop(at, s) {
      quiet();
      slug = s;
      landedAt = -1;
      look = marks.get(`actlook_${s}`) ?? at.clone();
      near = glows.filter((x) => x.at.distanceTo(at) < 3.5);
      fox.flyTo(marks.get(`act_${s}`) ?? foxPerch(at, centre), look);
    },
    update(t, dt) {
      now = t;
      const acting = landedAt >= 0 && !fox.moving;
      const a = acting ? actAt(slug, t - landedAt) : null;
      fox.pose(a?.pose ?? null);
      fox.update(t, dt);
      const fx = a?.fx ?? {};
      node.getWorldPosition(paw).add(tmp.set(0, 0.45, 0));
      const m = fx.sparks ?? 'none';
      if (m !== 'none') paint(m);
      for (let i = 0; i < SPARKS; i++) {
        let size = 0;
        if (m === 'magic' && look) {
          sparkle(i, ((t - landedAt) * 0.7 + i / SPARKS) % 1, paw, look, tmp);
          size = 0.14 + 0.06 * Math.sin(i + t * 9);
        } else if (m === 'shock') {  // crackles all round the fox
          const r = 0.25 + 0.35 * ((i * 0.618 + t * 7) % 1);
          tmp.set(paw.x + Math.cos(i * 2.4 + t * 31) * r, paw.y - 0.1 + Math.sin(i * 1.3 + t * 23) * r, paw.z + Math.sin(i * 2.4 + t * 29) * r);
          size = 0.06 + 0.08 * Math.abs(Math.sin(i * 7 + t * 40));
        } else if (m === 'confetti') {  // a burst that rises and falls round the fox
          const age = ((t - landedAt) * 0.8 + i / SPARKS) % 1;
          const a2 = i * 2.39;
          tmp.set(paw.x + Math.cos(a2) * age * 1.2, paw.y + 1.2 * age - 1.6 * age * age + 0.3, paw.z + Math.sin(a2) * age * 1.2);
          size = 0.08;
        } else if (!acting) {  // idle or flying: a few motes circling the fox
          const a3 = t * 1.2 + i * 0.9;
          tmp.set(paw.x + Math.cos(a3) * 0.45, paw.y - 0.2 + Math.sin(a3 * 1.3) * 0.25, paw.z + Math.sin(a3) * 0.45);
          size = i % 4 === 0 ? 0.05 : 0;
        }
        sparks.set(i, tmp, size);
      }
      sparks.commit();
      flash.set(0, paw, (fx.flash ?? 0) * 2.2);
      flash.commit();
      near.forEach((f) => {
        f.m.uniforms.uEmissiveBoost.value = 1.4 * (fx.flare ?? 0);
        f.o.position.y = f.y + (fx.hop ?? 0);
      });
      setFoxLine(fx.say ?? null);
    },
  };
}
