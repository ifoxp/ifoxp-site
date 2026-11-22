import {
  BoxGeometry, BufferAttribute, BufferGeometry, Color, ConeGeometry, CylinderGeometry, Group, Mesh, MeshBasicMaterial,
  OctahedronGeometry, PlaneGeometry, Vector3,
} from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { Billboards, glowTexture } from './fx/billboards';

export type IsletKind = 'cottage' | 'crystal' | 'beacon' | 'falls' | 'ruins' | 'grove' | 'windmill' | 'village' | 'arch';
const KINDS: IsletKind[] = ['cottage', 'crystal', 'beacon', 'falls', 'ruins', 'grove', 'windmill', 'village', 'arch'];

interface Light { at: Vector3; colour: Color; size: number; blink: number; phase: number; isle?: number }

/** Paints a geometry's vertices from dark (bottom) to moonlit (top). */
function shade(g: BufferGeometry, bottom: Color, top: Color, y0: number, y1: number): BufferGeometry {
  const geo = g.index ? g.toNonIndexed() : g;
  const pos = geo.getAttribute('position');
  const col = new Float32Array(pos.count * 3);
  const c = new Color();
  for (let i = 0; i < pos.count; i++) {
    const f = Math.min(1, Math.max(0, (pos.getY(i) - y0) / (y1 - y0)));
    c.copy(bottom).lerp(top, f * f);
    col.set([c.r, c.g, c.b], i * 3);
  }
  geo.setAttribute('color', new BufferAttribute(col, 3));
  geo.deleteAttribute('normal');
  geo.deleteAttribute('uv');
  return geo;
}

/**
 * One far-off islet: a jagged rock with a mossy cap and, by kind, a cottage
 * with lit windows, glowing crystals, a lighthouse, a waterfall, ruins with a
 * lantern, or a grove with fireflies. Returns its parts (in local space) and
 * its lights.
 */
function islet(kind: IsletKind, size: number, rnd: () => number, haze: Color, far: number) {
  const rockTop = new Color('#3d4577').lerp(haze, far * 0.5);
  const rockBot = new Color('#0f1126').lerp(haze, far * 0.3);
  const moss = new Color('#25463b').lerp(haze, far * 0.5);
  const parts: BufferGeometry[] = [];
  const lights: Light[] = [];
  const add = (g: BufferGeometry, bottom: Color, top: Color) => {
    g.computeBoundingBox();
    parts.push(shade(g, bottom, top, g.boundingBox!.min.y, g.boundingBox!.max.y));
  };
  // the rock: strata stepping inwards as they go down, each ring jittered, then a
  // ragged point; lighter at the top where the moon reaches
  const levels = 5;
  for (let k = 0; k < levels; k++) {
    const r0 = size * (1 - k / levels) ** 0.9, r1 = size * (1 - (k + 1) / levels) ** 0.9 * 0.95 + size * 0.05;
    const h = size * (0.32 + rnd() * 0.12);
    const ring = new CylinderGeometry(r0 * (0.95 + rnd() * 0.08), r1, h, 7 + (k % 3), 1);
    ring.rotateY(rnd() * Math.PI);
    ring.translate((rnd() - 0.5) * size * 0.08, -h / 2 - k * size * 0.36, (rnd() - 0.5) * size * 0.08);
    const shade_ = 1 - k / levels;
    add(ring, rockBot.clone().lerp(rockTop, shade_ * 0.6), rockBot.clone().lerp(rockTop, shade_));
  }
  const tip = new ConeGeometry(size * 0.25, size * 0.9, 6).rotateX(Math.PI).translate(0, -levels * size * 0.36 - size * 0.3, 0);
  add(tip, rockBot, rockBot.clone().lerp(rockTop, 0.2));
  for (let k = 0; k < 2; k++) {  // a hanging crag off the side
    const c = new ConeGeometry(size * 0.3, size * 1.2, 5).rotateX(Math.PI);
    c.translate((k ? 1 : -1) * size * 0.7, -size * 0.9, (rnd() - 0.5) * size * 0.4);
    add(c, rockBot, rockTop.clone().multiplyScalar(0.8));
  }
  add(new CylinderGeometry(size * 1.04, size * 0.98, size * 0.16, 9), moss.clone().multiplyScalar(0.7), moss);
  const top = size * 0.08;
  const warm = new Color('#ffb860');

  switch (kind) {
    case 'cottage': {
      const w = size * 0.5;
      add(new BoxGeometry(w, w * 0.7, w * 0.8).translate(0, top + w * 0.35, 0), new Color('#3a2f3a'), new Color('#5a4656'));
      add(new ConeGeometry(w * 0.75, w * 0.5, 4).rotateY(Math.PI / 4).translate(0, top + w * 0.95, 0),
        new Color('#4a2230'), new Color('#7a3446'));
      for (const sx of [-0.22, 0.22]) {
        lights.push({ at: new Vector3(sx * w, top + w * 0.35, w * 0.41), colour: warm, size: size * 0.5, blink: 0, phase: 0 });
      }
      break;
    }
    case 'crystal': {
      for (let k = 0; k < 4; k++) {
        const h = size * (0.5 + rnd() * 0.6);
        const c = new OctahedronGeometry(size * 0.18).scale(0.6, h / (size * 0.18), 0.6);
        const x = (rnd() - 0.5) * size, z = (rnd() - 0.5) * size * 0.6;
        c.rotateZ((rnd() - 0.5) * 0.5).translate(x, top + h * 0.6, z);
        const hue = k % 2 ? new Color('#9b6bff') : new Color('#4fd0ff');
        add(c, hue.clone().multiplyScalar(0.5), hue);
        lights.push({ at: new Vector3(x, top + h * 0.7, z), colour: hue, size: size * 0.9, blink: 0.6, phase: rnd() * 6 });
      }
      break;
    }
    case 'beacon': {
      const h = size * 1.6;
      add(new CylinderGeometry(size * 0.12, size * 0.2, h, 8).translate(0, top + h / 2, 0), new Color('#d8d8e8'), new Color('#ffffff'));
      add(new CylinderGeometry(size * 0.13, size * 0.13, size * 0.12, 8).translate(0, top + h * 0.6, 0), new Color('#a0303a'), new Color('#c8404c'));
      add(new ConeGeometry(size * 0.18, size * 0.25, 8).translate(0, top + h + size * 0.22, 0), new Color('#2a2a3a'), new Color('#4a4a5a'));
      lights.push({ at: new Vector3(0, top + h + size * 0.05, 0), colour: new Color('#fff1c0'), size: size * 1.6, blink: 2.2, phase: rnd() * 6 });
      break;
    }
    case 'falls': {
      const fall = new PlaneGeometry(size * 0.25, size * 3.2).translate(size * 0.6, -size * 1.4, size * 0.75);
      add(fall, new Color('#1d3a7a'), new Color('#7fd8ff'));
      for (let k = 0; k < 4; k++) {
        lights.push({ at: new Vector3(size * 0.6, -k * size * 0.8, size * 0.8), colour: new Color('#7fd8ff'), size: size * 0.6, blink: 1.4, phase: k });
      }
      break;
    }
    case 'ruins': {
      const stone = [new Color('#3a3a52'), new Color('#6a6a88')] as const;
      for (const sx of [-1, 1]) add(new BoxGeometry(size * 0.16, size * 0.9, size * 0.16).translate(sx * size * 0.35, top + size * 0.45, 0), ...stone);
      add(new BoxGeometry(size * 0.95, size * 0.14, size * 0.2).translate(0, top + size * 0.95, 0), ...stone);
      lights.push({ at: new Vector3(0, top + size * 0.55, 0), colour: new Color('#c9a0ff'), size: size * 0.8, blink: 0.8, phase: rnd() * 6 });
      break;
    }
    case 'grove': {
      for (let k = 0; k < 4; k++) {
        const x = (rnd() - 0.5) * size * 1.2, z = (rnd() - 0.5) * size * 0.8, h = size * (0.6 + rnd() * 0.5);
        add(new ConeGeometry(h * 0.35, h, 6).translate(x, top + h / 2 + size * 0.1, z), new Color('#14281f'), new Color('#2e5a44'));
      }
      for (let k = 0; k < 6; k++) {
        lights.push({ at: new Vector3((rnd() - 0.5) * size * 1.6, top + rnd() * size, (rnd() - 0.5) * size), colour: new Color('#d8ff8a'), size: size * 0.25, blink: 3, phase: rnd() * 6 });
      }
      break;
    }
    case 'windmill': {
      add(new CylinderGeometry(size * 0.14, size * 0.2, size * 1.1, 8).translate(0, top + size * 0.55, 0), new Color('#4a3a40'), new Color('#8a7068'));
      add(new ConeGeometry(size * 0.2, size * 0.25, 8).translate(0, top + size * 1.22, 0), new Color('#3a2a30'), new Color('#6a4048'));
      for (let k = 0; k < 4; k++) {
        const blade = new BoxGeometry(size * 0.08, size * 0.75, size * 0.02).translate(0, size * 0.37, 0).rotateZ(k * Math.PI / 2 + 0.3);
        add(blade.translate(0, top + size * 1.0, size * 0.22), new Color('#6a6070'), new Color('#b0a8b8'));
      }
      lights.push({ at: new Vector3(0, top + size * 0.5, size * 0.21), colour: warm, size: size * 0.4, blink: 0, phase: 0 });
      break;
    }
    case 'village': {
      for (let k = 0; k < 3; k++) {
        const w = size * (0.3 + rnd() * 0.12), x = (k - 1) * size * 0.55, z = (rnd() - 0.5) * size * 0.5;
        add(new BoxGeometry(w, w * 0.8, w).translate(x, top + w * 0.4, z), new Color('#3a2f3a'), new Color('#5a4656'));
        add(new ConeGeometry(w * 0.75, w * 0.45, 4).rotateY(Math.PI / 4).translate(x, top + w * 1.02, z), new Color('#3a2240'), new Color('#6a3454'));
        lights.push({ at: new Vector3(x, top + w * 0.4, z + w * 0.51), colour: warm, size: size * 0.32, blink: 0, phase: 0 });
      }
      break;
    }
    case 'arch': {
      const stone = [new Color('#2e3450'), new Color('#5e6688')] as const;
      for (const sx of [-1, 1]) add(new BoxGeometry(size * 0.18, size * 1.1, size * 0.22).translate(sx * size * 0.42, top + size * 0.55, 0), ...stone);
      add(new BoxGeometry(size * 1.1, size * 0.18, size * 0.24).translate(0, top + size * 1.15, 0), ...stone);
      lights.push({ at: new Vector3(0, top + size * 0.6, 0), colour: new Color('#7fd8ff'), size: size * 1.1, blink: 0.5, phase: rnd() * 6 });
      break;
    }
  }
  return { geometry: mergeGeometries(parts)!, lights };
}

/**
 * The night beyond the three islands: far-off islets each with its own
 * character and small lights, a moon, and stars. Built in code, unlit (the
 * colours are painted in), so it costs a few draw calls.
 */
export function buildBackdrop(hazeHex: string, moon: [string, string] = ['#3a4a8a', '#c9d6ff']) {
  const group = new Group();
  const haze = new Color(hazeHex);
  let seed = 11;
  const rnd = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
  const material = new MeshBasicMaterial({ vertexColors: true, fog: false, side: 2 });
  const islets: { kind: IsletKind; at: Vector3; m: Mesh; y: number; phase: number }[] = [];
  const lights: Light[] = [];
  const order = [...KINDS, ...KINDS] as IsletKind[];
  for (let i = 0; i < order.length; i++) {
    const a = -Math.PI * (0.06 + 0.88 * (i / (order.length - 1))) + (rnd() - 0.5) * 0.1;
    const dist = 88 + rnd() * 80;
    const size = 2.2 + rnd() * 3.2;
    const far = (dist - 88) / 80;
    const kind = order[(i * 7) % order.length];
    const { geometry, lights: own } = islet(kind, size, rnd, haze, far);
    const m = new Mesh(geometry, material);
    const y = -14 + rnd() * 18;
    const at = new Vector3(Math.cos(a) * dist, y, Math.sin(a) * dist);
    m.position.copy(at);
    m.rotation.y = rnd() * Math.PI * 2;
    m.updateMatrix();
    group.add(m);
    islets.push({ kind, at, m, y, phase: rnd() * 6.28 });
    for (const l of own) lights.push({ ...l, at: l.at.clone().applyMatrix4(m.matrix), isle: i });
  }

  const glow = new Billboards(lights.length, { additive: true });
  lights.forEach((l, i) => glow.color(i, l.colour));
  group.add(glow.mesh);

  // stars: a dome of faint points above the horizon, each twinkling on its own beat
  const starCount = 160;
  const stars = new Billboards(starCount, { additive: true });
  const starAt: Vector3[] = [];
  for (let i = 0; i < starCount; i++) {
    const az = rnd() * Math.PI * 2, el = 0.12 + Math.pow(rnd(), 0.7) * 1.3;
    starAt.push(new Vector3(Math.cos(az) * Math.cos(el), Math.sin(el), Math.sin(az) * Math.cos(el)).multiplyScalar(320));
    stars.color(i, new Color(rnd() < 0.2 ? '#ffe7c4' : '#dfe6ff'));
  }
  group.add(stars.mesh);

  const moonGlow = new Billboards(2, { additive: true, opacity: 0.85, texture: glowTexture(256) });
  moonGlow.color(0, new Color(moon[0]));
  moonGlow.color(1, new Color(moon[1]));
  const moonAt = new Vector3(-118, 52, -128);
  moonGlow.set(0, moonAt, 90);
  moonGlow.set(1, moonAt, 14);
  moonGlow.commit();
  group.add(moonGlow.mesh);

  const tmp = new Vector3();
  return {
    group,
    islets,
    lights: lights.length,
    stars: starCount,
    update(t: number) {
      for (const it of islets) it.m.position.y = it.y + Math.sin(t * 0.25 + it.phase) * 0.8;
      lights.forEach((l, i) => {
        const isle = islets[l.isle ?? 0];
        tmp.copy(l.at);
        tmp.y += isle.m.position.y - isle.y;  // ride the islet's bob
        const pulse = l.blink ? 0.55 + 0.45 * Math.max(0, Math.sin(t * l.blink + l.phase)) : 1;
        glow.set(i, tmp, l.size * pulse);
      });
      glow.commit();
      starAt.forEach((p, i) => stars.set(i, p, 2.2 + 1.2 * Math.sin(t * (0.7 + (i % 7) * 0.3) + i)));
      stars.commit();
    },
  };
}
