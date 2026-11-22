import { Box3, Color, DirectionalLight, HemisphereLight, Vector3, type Group, type Mesh, type Object3D, type ShaderMaterial } from 'three';
import { Billboards } from './fx/billboards';
import { beatAt, beatsOf, type Beat } from './acts';
import { createFox } from './fox';
import { roleOf } from './roles';
import { setFoxLine } from './screens';
import { foxPerch } from './tour';

const SPARKS = 48;

/**
 * The fox guide inside an island: at each project it plays that project's
 * show (acts.ts), scene after scene, hopping between the project's places
 * (act_<slug>_<n>, looking at actlook_<slug>_<n>; else a perch beside the
 * stop): a pose, and effects round it — an electric shock, confetti, the
 * project's glowing parts flaring and hopping, a line on the project's screen.
 * It keeps its face to the viewer (the camera).
 */
export function foxGuide(g: Group, viewer?: () => Vector3): { onStop(at: Vector3, slug: string): void; update(t: number, dt: number): void } | null {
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
    shock: [new Color('#fff7b0'), new Color('#9fd8ff')],
    confetti: [new Color('#ff5a8a'), new Color('#5dff8a'), new Color('#ffd23f'), new Color('#7f8cff')],
  };
  let mode: keyof typeof palettes | 'none' = 'none';
  const paint = (m: keyof typeof palettes) => {
    if (m === mode) return;
    mode = m;
    for (let i = 0; i < SPARKS; i++) sparks.color(i, palettes[m][i % palettes[m].length]);
  };
  paint('confetti');

  let landedAt = -1, now = 0;
  let near: typeof glows = [];
  let beats: Beat[] = [], bi = 0, spots: { at: Vector3; look: Vector3 }[] = [];
  const paw = new Vector3(), tmp = new Vector3();
  const fox = createFox(node, { onArrive: () => { landedAt = now; }, viewer });
  const go = (spot: number) => {
    const s = spots[Math.min(spot, spots.length - 1)];
    landedAt = -1;
    fox.flyTo(s.at, s.look);
  };
  const quiet = () => {
    near.forEach((f) => { f.m.uniforms.uEmissiveBoost.value = 0; f.o.position.y = f.y; });
    setFoxLine(null);
  };

  return {
    onStop(at, s) {
      quiet();
      beats = beatsOf(s);
      bi = 0;
      spots = [0, 1, 2].map((n) => ({ at: marks.get(`act_${s}_${n}`), look: marks.get(`actlook_${s}_${n}`) }))
        .filter((x): x is { at: Vector3; look: Vector3 } => !!x.at && !!x.look);
      if (!spots.length) spots = [{ at: marks.get(`act_${s}`) ?? foxPerch(at, centre), look: marks.get(`actlook_${s}`) ?? at.clone() }];
      near = glows.filter((x) => x.at.distanceTo(at) < 3.5);
      go(beats[0].spot);
    },
    update(t, dt) {
      now = t;
      let acting = landedAt >= 0 && !fox.moving;
      if (acting && beats.length && t - landedAt > beats[bi].duration * (beats.length > 1 ? 1 : Infinity)) {  // the next scene
        const from = beats[bi].spot;
        bi = (bi + 1) % beats.length;
        quiet();
        if (Math.min(beats[bi].spot, spots.length - 1) !== Math.min(from, spots.length - 1)) { go(beats[bi].spot); acting = false; } else landedAt = t;
      }
      const a = acting && beats.length ? beatAt(beats[bi], t - landedAt) : null;
      fox.pose(a?.pose ?? null);
      fox.update(t, dt);
      const fx = a?.fx ?? {};
      node.getWorldPosition(paw).add(tmp.set(0, 0.45, 0));
      const m = fx.sparks ?? 'none';
      if (m !== 'none') paint(m);
      for (let i = 0; i < SPARKS; i++) {
        let size = 0;
        if (m === 'shock') {  // crackles all round the fox
          const r = 0.25 + 0.35 * ((i * 0.618 + t * 7) % 1);
          tmp.set(paw.x + Math.cos(i * 2.4 + t * 31) * r, paw.y - 0.1 + Math.sin(i * 1.3 + t * 23) * r, paw.z + Math.sin(i * 2.4 + t * 29) * r);
          size = 0.06 + 0.08 * Math.abs(Math.sin(i * 7 + t * 40));
        } else if (m === 'confetti') {  // a burst that rises and falls round the fox
          const age = ((t - landedAt) * 0.8 + i / SPARKS) % 1;
          const a2 = i * 2.39;
          tmp.set(paw.x + Math.cos(a2) * age * 1.2, paw.y + 1.2 * age - 1.6 * age * age + 0.3, paw.z + Math.sin(a2) * age * 1.2);
          size = 0.08;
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
