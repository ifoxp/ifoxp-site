import {
  BufferAttribute, Color, ConeGeometry, PlaneGeometry, CylinderGeometry, Group, IcosahedronGeometry, InstancedMesh, Matrix4, Mesh as MeshClass, MeshBasicMaterial, Object3D, Quaternion, Vector3,
  type Mesh, type MeshStandardMaterial, type ShaderMaterial, type Texture,
} from 'three';
import { Billboards, glowTexture } from './fx/billboards';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { closedLoop, pointsAlong, threeAxis, carProgress, placeCar } from './fx/paths';
import { createGrass, grassSpots, lightSampler } from './fx/grass';
import { createOutlineMaterial, createStylizedMaterial } from './material';
import type { Palette } from './palette';
import type { Settings } from './quality';
import { roleOf, type IslandId } from './roles';

export interface IslandHandles {
  root: Object3D;
  pick: Mesh;
  anchor: Object3D;
  emissive: ShaderMaterial[];
}

export interface Overview {
  root: Object3D;
  islands: Record<IslandId, IslandHandles>;
  update(t: number, dt: number): void;
  /** Lifts the hovered island and brightens its glowing parts. */
  setHover(id: IslandId | null): void;
  dispose(): void;
}

// Pulse colours per path, chosen to match each island's light.
const PULSE: Record<string, string> = {
  powerline: '#fff1c4',
  trace_a: '#ffb24a',
  trace_b: '#ffb24a',
  beam: '#7ff2e6',
  link: '#bff6ff',
};
const PULSES_PER_PATH = 6;
// Direction to the sun the islands were baked with (Blender: azimuth 135 deg,
// elevation 22 deg), in three's Y-up axes.
const SUN_DIR = new Vector3(-0.656, 0.375, -0.656).normalize();
const BOB = 0.5;
const HOVER_LIFT = 0.6;
const HOVER_GLOW = 0.6;
// emissive parts sit this far above their baked colour, so they cross the bloom threshold
const EMIT_GLOW = 0.9;
const HOVER_RATE = 4; // per second: ~250 ms to settle

/**
 * The world beyond the three islands: far-off floating rocks fading into the
 * haze and a low sun, so the sky is a place and not an empty backdrop.
 */
function buildBackdrop(palette: Palette, glow: [string, string]): { group: Group; update(t: number): void } {
  const group = new Group();
  const haze = new Color(palette.sky.horizon);
  const rocks: { m: Group; y: number; phase: number }[] = [];
  let seed = 11;
  const rnd = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
  for (let i = 0; i < 14; i++) {
    const a = -Math.PI * (0.1 + 0.8 * (i / 13)) + (rnd() - 0.5) * 0.12;
    const dist = 95 + rnd() * 80;
    const size = 1.6 + rnd() * 3.2;
    const far = (dist - 95) / 80;
    // a far-off island: a rock cone and a grassy cap, both washed toward the haze
    const under = new ConeGeometry(size, size * 2.0, 7, 1);
    under.rotateX(Math.PI);
    under.translate(0, -size, 0);
    const cap = new CylinderGeometry(size * 1.02, size, size * 0.18, 7);
    const rockCol = new Color('#7a6878').lerp(haze, 0.25 + 0.4 * far);
    const capCol = new Color('#79a35a').lerp(haze, 0.2 + 0.4 * far);
    const g = new Group();
    g.add(new MeshClass(under, new MeshBasicMaterial({ color: rockCol, fog: false })));
    g.add(new MeshClass(cap, new MeshBasicMaterial({ color: capCol, fog: false })));
    for (let k = 0; k < 2; k++) {
      const tree = new ConeGeometry(size * 0.22, size * 0.7, 5);
      tree.translate((k - 0.5) * size * 0.7, size * 0.42, (rnd() - 0.5) * size * 0.6);
      g.add(new MeshClass(tree, new MeshBasicMaterial({ color: capCol.clone().multiplyScalar(0.8), fog: false })));
    }
    const y = -16 + rnd() * 16;
    g.position.set(Math.cos(a) * dist, y, Math.sin(a) * dist);
    g.rotation.y = rnd() * Math.PI;
    group.add(g);
    rocks.push({ m: g, y, phase: rnd() * 6.28 });
  }
  const sun = new Billboards(2, { additive: true, opacity: 0.8, texture: glowTexture(256) });
  sun.color(0, new Color(glow[0]));
  sun.color(1, new Color(glow[1]));
  // the glow sits toward the baked sun, lowered so it stays in the frame
  const sunAt = new Vector3(-118, 30, -128);
  sun.set(0, sunAt, 130);
  sun.set(1, sunAt, 24);
  sun.commit();
  group.add(sun.mesh);
  return {
    group,
    update(t) {
      for (const r of rocks) r.m.position.y = r.y + Math.sin(t * 0.25 + r.phase) * 0.8;
    },
  };
}

/** Three overlapping low-poly balls, coloured white on top and lilac below. */
function cloudPuffGeometry() {
  const parts = [
    new IcosahedronGeometry(1, 1).translate(0, 0, 0),
    new IcosahedronGeometry(0.75, 1).translate(0.9, -0.1, 0.2),
    new IcosahedronGeometry(0.7, 1).translate(-0.85, -0.15, -0.1),
  ];
  const g = mergeGeometries(parts.map((p) => p.toNonIndexed()))!;
  const pos = g.attributes.position;
  const nor = g.attributes.normal;
  const col = new Float32Array(pos.count * 3);
  const top = new Color('#ffe2c4');
  const belly = new Color('#8f86c6');
  const sunlit = new Color('#ffc58f');
  const c = new Color();
  for (let i = 0; i < pos.count; i++) {
    // peach tops, violet bellies, and a warm rim on the faces turned to the sun
    c.copy(belly).lerp(top, Math.min(1, Math.max(0, (pos.getY(i) + 0.6) / 1.4)));
    const toSun = Math.max(0, nor.getX(i) * SUN_DIR.x + nor.getY(i) * SUN_DIR.y + nor.getZ(i) * SUN_DIR.z);
    c.lerp(sunlit, toSun * 0.5);
    col.set([c.r, c.g, c.b], i * 3);
  }
  g.setAttribute('color', new BufferAttribute(col, 3));
  return g;
}

/** A cloud's slow wander around its home position: smooth, bounded, never wraps. */
export function cloudOffset(i: number, t: number, out = new Vector3()): Vector3 {
  const a = 0.011 + (i % 5) * 0.002;
  return out.set(Math.sin(t * a + i) * 5, Math.sin(t * a * 0.7 + i * 1.7) * 0.6, Math.cos(t * a * 0.8 + i * 0.9) * 5);
}

/** The baked light map's pixels, read once at a quarter size (enough for grass). */
function lightOf(map: Texture | null): ((u: number, v: number) => Color) | undefined {
  const img = map?.image as (CanvasImageSource & { width: number; height: number }) | undefined;
  if (!img?.width || typeof document === 'undefined') return undefined;
  const w = Math.max(1, img.width >> 2), h = Math.max(1, img.height >> 2);
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d');
  if (!g) return undefined;
  g.drawImage(img, 0, 0, w, h);
  try {
    return lightSampler(g.getImageData(0, 0, w, h).data, w, h);
  } catch {
    return undefined;  // a tainted canvas: grass keeps its own colour
  }
}

/** Turns the loaded glTF into the living overview: materials, motion, clouds. */
export function buildOverview(scene: Group, palette: Palette, s: Settings, opts: { cloudTint?: string; sunGlow?: [string, string] } = {}): Overview {
  const fogColor = new Color(palette.sky.horizon);
  const islands = {} as Record<IslandId, IslandHandles>;
  const spins: { obj: Object3D; axis: Vector3; rps: number; base: Quaternion }[] = [];
  const paths = new Map<string, { parent: Object3D; points: { i: number; p: Vector3; up: Vector3 }[] }>();
  const cars: { obj: Object3D; path: string; index: number }[] = [];
  let sparksAt: { parent: Object3D; centre: Vector3 } | null = null;
  const disposables: { dispose(): void }[] = [];
  const outlines: Mesh[] = [];

  scene.traverse((o) => {
    const mesh = o as Mesh;
    if (mesh.isMesh) {
      const map = (mesh.material as MeshStandardMaterial).map as Texture | null;
      if (map) {
        const blocks = mesh.geometry.getAttribute('color') !== undefined;
        const mat = createStylizedMaterial(map, { fogColor, fogNear: 95, fogFar: 260, blocks });
        mesh.material = mat;
        disposables.push(mat);
        if (s.bloom && !mesh.name.startsWith('pick_')) outlines.push(mesh);
      }
    }
    const role = roleOf(o);
    if (!role) return;
    switch (role.kind) {
      case 'island':
        islands[role.island] = { ...(islands[role.island] ?? {}), root: o } as IslandHandles;
        break;
      case 'pick':
        o.visible = false;
        islands[role.island] = { ...(islands[role.island] ?? {}), pick: o as Mesh } as IslandHandles;
        break;
      case 'anchor':
        islands[role.island] = { ...(islands[role.island] ?? {}), anchor: o } as IslandHandles;
        break;
      case 'spin':
        spins.push({ obj: o, axis: threeAxis(role.axis), rps: role.rps, base: o.quaternion.clone() });
        break;
      case 'path': {
        const entry = paths.get(role.path) ?? { parent: o.parent!, points: [] };
        // a path point's +y is the deck's up there (banked track); plain paths keep +y up
        entry.points.push({ i: role.index, p: o.position.clone(), up: new Vector3(0, 1, 0).applyQuaternion(o.quaternion) });
        paths.set(role.path, entry);
        break;
      }
      case 'car':
        cars.push({ obj: o, path: role.path, index: role.index });
        break;
      case 'sparks':
        sparksAt = { parent: o.parent!, centre: o.position.clone() };
        break;
      default:
        break;
    }
  });

  // a dark outline around every baked shape, on devices that can afford it
  if (outlines.length) {
    const om = createOutlineMaterial();
    disposables.push(om);
    for (const m of outlines) {
      const hull = new MeshClass(m.geometry, om);
      hull.name = 'outline';
      m.add(hull);
    }
  }

  // emissive materials, gathered after the material swap
  const flows: ShaderMaterial[] = [];
  scene.traverse((o) => {
    const role = roleOf(o);
    if (role?.kind === 'emit' && (o as Mesh).isMesh) {
      const h = islands[role.island];
      const m = (o as Mesh).material as ShaderMaterial;
      m.uniforms.uGlow.value = EMIT_GLOW;
      if (role.flow) {
        m.uniforms.uFlow.value = 1;
        flows.push(m);
      }
      (h.emissive ??= []).push(m);
    }
  });
  for (const id of Object.keys(islands) as IslandId[]) islands[id].emissive ??= [];

  const polylines = new Map<string, { parent: Object3D; pts: Vector3[]; ups: Vector3[] }>();
  const carPaths = new Set(cars.map((c) => c.path));
  for (const [name, e] of paths) {
    const sorted = e.points.sort((a, b) => a.i - b.i);
    const pts = sorted.map((x) => x.p);
    const ups = sorted.map((x) => x.up);
    const closed = carPaths.has(name) ? closedLoop(pts) : pts;
    // ups stay in step with the points, whatever their own values
    polylines.set(name, { parent: e.parent, pts: closed, ups: closed.length > ups.length ? [...ups, ups[0]] : ups });
  }

  // energy pulses: one billboard set per parent island, all its paths together
  const pulseSets: { bb: Billboards; items: { pts: Vector3[]; offset: number; speed: number }[] }[] = [];
  const byParent = new Map<Object3D, string[]>();
  for (const [name, pl] of polylines) {
    if (!(name in PULSE)) continue;
    byParent.set(pl.parent, [...(byParent.get(pl.parent) ?? []), name]);
  }
  for (const [parent, names] of byParent) {
    const items: { pts: Vector3[]; offset: number; speed: number }[] = [];
    const bb = new Billboards(names.length * PULSES_PER_PATH, { additive: true });
    names.forEach((name) => {
      const pts = polylines.get(name)!.pts;
      for (let k = 0; k < PULSES_PER_PATH; k++) {
        bb.color(items.length, new Color(PULSE[name]));
        items.push({ pts, offset: k / PULSES_PER_PATH, speed: name === 'beam' ? 0.45 : 0.12 });
      }
    });
    parent.add(bb.mesh);
    pulseSets.push({ bb, items });
  }

  // sparks orbiting the portal
  let sparks: Billboards | null = null;
  if (sparksAt && s.sparks > 0) {
    sparks = new Billboards(s.sparks, { additive: true });
    const violet = new Color('#b88cff');
    const amber = new Color('#ffcf8a');
    for (let i = 0; i < s.sparks; i++) sparks.color(i, i % 3 ? violet : amber);
    (sparksAt as { parent: Object3D }).parent.add(sparks.mesh);
  }

  // grass swaying on the block island's lawns, and fireflies drifting over it
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  let grass: ReturnType<typeof createGrass> | null = null;
  let fireflies: { bb: Billboards; home: Vector3[] } | null = null;
  scene.traverse((o) => {
    const m = o as Mesh;
    if (!m.isMesh || !('BLOCKS' in ((m.material as ShaderMaterial).defines ?? {}))) return;  // BLOCKS is ''
    if (s.grass > 0) {
      grass = createGrass(grassSpots(m.geometry, s.grass, rnd), rnd, lightOf((m.material as ShaderMaterial).uniforms.map.value));
      m.add(grass.mesh);
      disposables.push(grass.mesh.geometry, grass.mesh.material as ShaderMaterial);
    }
    if (s.fireflies > 0) {
      const bb = new Billboards(s.fireflies, { additive: true });
      const home: Vector3[] = [];
      const warm = new Color('#ffd27a'), green = new Color('#c8ff8a');
      for (let i = 0; i < s.fireflies; i++) {
        const a = rnd() * Math.PI * 2, r = 1 + rnd() * 5.5;
        home.push(new Vector3(Math.cos(a) * r, 0.4 + rnd() * 2.6, Math.sin(a) * r));
        bb.color(i, i % 3 ? warm : green);
      }
      m.parent!.add(bb.mesh);
      fireflies = { bb, home };
    }
  });

  // a sea of low-poly cloud puffs under the islands: white tops, lilac bellies
  const puff = cloudPuffGeometry();
  const cloudMat = new MeshBasicMaterial({ vertexColors: true, fog: false, color: new Color(opts.cloudTint ?? '#ffffff') });
  const clouds = new InstancedMesh(puff, cloudMat, Math.max(1, s.clouds));
  clouds.count = s.clouds;
  disposables.push(puff, cloudMat);
  const cloudSeeds: { x: number; z: number; y: number; size: number }[] = [];
  for (let i = 0; i < s.clouds; i++) {
    const a = i * 2.39996;
    const r = 6 + ((i * 7.3) % 52);
    cloudSeeds.push({ x: Math.cos(a) * r, z: Math.sin(a) * r, y: -17 - (i % 4) * 1.4, size: 2.2 + (i % 5) * 0.9 });
  }
  const root = new Group();
  root.add(scene);
  root.add(clouds);
  const backdrop = buildBackdrop(palette, opts.sunGlow ?? ['#ffb98a', '#fff1dc']);
  root.add(backdrop.group);

  // soft shadows of the islands on the cloud sea
  const g = glowTexture(128);
  const shadowMat = new MeshBasicMaterial({ map: g, color: '#4a3d6e', transparent: true, opacity: 0.5, depthWrite: false, fog: false });
  disposables.push(shadowMat, g);
  for (const id of Object.keys(islands) as IslandId[]) {
    const r = islands[id].root;
    const sh = new MeshClass(new PlaneGeometry(20, 20), shadowMat);
    sh.rotation.x = -Math.PI / 2;
    sh.position.set(r.position.x + 3, -15.2, r.position.z + 3);
    root.add(sh);
  }

  const bobBase = new Map<Object3D, number>();
  (Object.keys(islands) as IslandId[]).forEach((id) => bobBase.set(islands[id].root, islands[id].root.position.y));

  const tmp = new Vector3();
  const q = new Quaternion();
  const cloudMatrix = new Matrix4();
  const cloudQuat = new Quaternion();
  const cloudScale = new Vector3();
  let hovered: IslandId | null = null;
  const hover = { systems: 0, ai: 0, games: 0 } as Record<IslandId, number>;
  let lastT = 0;
  return {
    root,
    islands,
    setHover(id) {
      hovered = id;
    },
    update(t: number) {
      const dt = Math.max(0, Math.min(0.1, t - lastT));
      lastT = t;
      (Object.keys(islands) as IslandId[]).forEach((id, k) => {
        const goal = hovered === id ? 1 : 0;
        hover[id] += (goal - hover[id]) * Math.min(1, dt * HOVER_RATE * 3);
        const r = islands[id].root;
        r.position.y = bobBase.get(r)! + Math.sin(t * 0.6 + k * 2.1) * BOB + hover[id] * HOVER_LIFT;
        for (const m of islands[id].emissive) m.uniforms.uEmissiveBoost.value = hover[id] * HOVER_GLOW;
      });
      for (const m of flows) m.uniforms.uTime.value = t;
      for (const sp of spins) {
        q.setFromAxisAngle(sp.axis, t * sp.rps * Math.PI * 2);
        sp.obj.quaternion.copy(sp.base).multiply(q);
      }
      for (const c of cars) {
        const pl = polylines.get(c.path);
        if (!pl) continue;
        placeCar(c.obj, pl.pts, pl.ups, carProgress(c.path, c.index, t));
      }
      for (const set of pulseSets) {
        set.items.forEach((it, i) => {
          const u = t * it.speed + it.offset;
          set.bb.set(i, pointsAlong(it.pts, u, tmp), 0.55 + 0.25 * Math.sin(t * 6 + i));
        });
        set.bb.commit();
      }
      if (sparks && sparksAt) {
        const c = (sparksAt as { centre: Vector3 }).centre;
        for (let i = 0; i < sparks.mesh.count; i++) {
          const a = t * (0.8 + (i % 7) * 0.05) + i * 0.7;
          const rr = 1.8 + (i % 5) * 0.25;
          tmp.set(c.x + Math.cos(a) * rr, c.y + Math.sin(a * 1.3 + i) * 0.7, c.z + Math.sin(a) * rr * 0.5);
          sparks.set(i, tmp, 0.18 + (i % 4) * 0.05);
        }
        sparks.commit();
      }
      (grass as ReturnType<typeof createGrass> | null)?.update(t);
      const ff = fireflies as { bb: Billboards; home: Vector3[] } | null;
      if (ff) {
        ff.home.forEach((h, i) => {
          tmp.set(h.x + Math.sin(t * 0.4 + i) * 0.6, h.y + Math.sin(t * 0.7 + i * 1.3) * 0.3, h.z + Math.cos(t * 0.35 + i * 0.7) * 0.6);
          // each blinks on its own beat
          ff.bb.set(i, tmp, 0.07 + 0.07 * Math.max(0, Math.sin(t * (1.1 + (i % 5) * 0.23) + i)));
        });
        ff.bb.commit();
      }
      cloudSeeds.forEach((c, i) => {
        tmp.set(c.x, c.y, c.z).add(cloudOffset(i, t));
        cloudMatrix.compose(tmp, cloudQuat, cloudScale.set(c.size * 1.6, c.size * 0.7, c.size));
        clouds.setMatrixAt(i, cloudMatrix);
      });
      clouds.instanceMatrix.needsUpdate = true;
      backdrop.update(t);
    },
    dispose() {
      disposables.forEach((d) => d.dispose());
    },
  };
}
