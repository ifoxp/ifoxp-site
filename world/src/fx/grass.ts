import {
  BufferAttribute, BufferGeometry, Color, InstancedMesh, Matrix4, Quaternion, ShaderMaterial, Vector2, Vector3,
} from 'three';

const GRASS_PATTERN = 1; // art/lib/voxel.py PATTERNS

/**
 * Random points on the faces of a block mesh that are grass and face the
 * sky, weighted by area. The face's pattern comes from the block code the
 * bake writes into the vertex colour's alpha (see material.ts).
 */
export interface GrassSpot { p: Vector3; uv: Vector2 | null }

export function grassSpots(geometry: BufferGeometry, count: number, rnd: () => number): GrassSpot[] {
  const pos = geometry.getAttribute('position');
  const col = geometry.getAttribute('color');
  const uvs = geometry.getAttribute('uv');
  if (!pos || !col || col.itemSize < 4) return [];
  const index = geometry.getIndex();
  const tris = index ? index.count / 3 : pos.count / 3;
  const vi = (t: number, k: number) => (index ? index.getX(t * 3 + k) : t * 3 + k);
  const a = new Vector3(), b = new Vector3(), c = new Vector3(), n = new Vector3(), e = new Vector3();
  const faces: { a: Vector3; b: Vector3; c: Vector3; ua?: Vector2; ub?: Vector2; uc?: Vector2; upTo: number }[] = [];
  const uvAt = (i: number) => (uvs ? new Vector2(uvs.getX(i), uvs.getY(i)) : undefined);
  let total = 0;
  for (let t = 0; t < tris; t++) {
    const k = Math.round(col.getW(vi(t, 0)) * 255);
    // grass pattern on the island's own half-metre cubes (not on trees or props)
    if (Math.floor(k / 16) !== GRASS_PATTERN || Math.floor(k / 2) % 4 !== 3) continue;
    a.fromBufferAttribute(pos, vi(t, 0));
    b.fromBufferAttribute(pos, vi(t, 1));
    c.fromBufferAttribute(pos, vi(t, 2));
    n.subVectors(b, a).cross(e.subVectors(c, a));
    const area = n.length() / 2;
    if (area <= 0 || n.y / (2 * area) < 0.9) continue;
    total += area;
    faces.push({ a: a.clone(), b: b.clone(), c: c.clone(), ua: uvAt(vi(t, 0)), ub: uvAt(vi(t, 1)), uc: uvAt(vi(t, 2)), upTo: total });
  }
  if (!faces.length) return [];
  const out: GrassSpot[] = [];
  for (let i = 0; i < count; i++) {
    const r = rnd() * total;
    const f = faces.find((x) => x.upTo >= r) ?? faces[faces.length - 1];
    let u = rnd(), v = rnd();
    if (u + v > 1) { u = 1 - u; v = 1 - v; }
    const p = f.a.clone().addScaledVector(e.subVectors(f.b, f.a), u).addScaledVector(n.subVectors(f.c, f.a), v);
    const uv = f.ua && f.ub && f.uc
      ? f.ua.clone().multiplyScalar(1 - u - v).addScaledVector(f.ub, u).addScaledVector(f.uc, v)
      : null;
    out.push({ p, uv });
  }
  return out;
}

/** One tuft: three thin blades leaning apart, dark at the root, light at the tip. */
function tuftGeometry(): BufferGeometry {
  const pos: number[] = [];
  const col: number[] = [];
  const root = new Color('#2f7a46'), tip = new Color('#8fd27a');
  for (let k = 0; k < 3; k++) {
    const a = (k / 3) * Math.PI * 2;
    const lean = 0.05;
    const h = 0.16 + 0.05 * k;
    const w = 0.025;
    const dx = Math.cos(a), dz = Math.sin(a);
    // a blade is one triangle, crossed by a second at right angles so it reads from any side
    for (const [sx, sz] of [[-dz, dx], [dx, dz]]) {
      pos.push(-sx * w, 0, -sz * w, sx * w, 0, sz * w, dx * lean, h, dz * lean);
      col.push(root.r, root.g, root.b, root.r, root.g, root.b, tip.r, tip.g, tip.b);
    }
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3));
  g.setAttribute('color', new BufferAttribute(new Float32Array(col), 3));
  return g;
}

/**
 * Reads a light map's pixels back as light: the bake stores half the light in
 * sRGB (art/lib/bake.py), so a white texel is twice white in linear terms.
 */
export function lightSampler(data: Uint8ClampedArray, w: number, h: number): (u: number, v: number) => Color {
  const lin = (c: number) => Math.pow(c / 255, 2.2) * 2;
  return (u, v) => {
    const x = Math.min(w - 1, Math.max(0, Math.floor(u * w)));
    const y = Math.min(h - 1, Math.max(0, Math.floor(v * h)));
    const i = (y * w + x) * 4;
    return new Color(lin(data[i]), lin(data[i + 1]), lin(data[i + 2]));
  };
}

/**
 * Grass tufts swaying in the wind, all in one draw call. With a light
 * sampler each tuft takes the baked light of the ground it grows from, so
 * grass darkens in shadow and at night, and warms by a lantern.
 */
export function createGrass(
  spots: GrassSpot[], rnd: () => number, light?: (u: number, v: number) => Color,
): { mesh: InstancedMesh; update(t: number): void; setCount(n: number): void } {
  const material = new ShaderMaterial({
    uniforms: { uTime: { value: 0 } },
    vertexColors: true,
    side: 2,
    vertexShader: /* glsl */ `
      uniform float uTime;
      varying vec3 vCol;
      void main() {
        vCol = color;
        #ifdef USE_INSTANCING_COLOR
        vCol *= instanceColor;
        #endif
        vec4 world = instanceMatrix * vec4(position, 1.0);
        float sway = sin(uTime * 1.8 + world.x * 0.9 + world.z * 0.6) * 0.06 + sin(uTime * 3.1 + world.z) * 0.02;
        world.x += sway * position.y * 5.0;
        gl_Position = projectionMatrix * modelViewMatrix * world;
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vCol;
      void main() {
        gl_FragColor = vec4(vCol, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const mesh = new InstancedMesh(tuftGeometry(), material, spots.length);
  const m = new Matrix4(), q = new Quaternion(), s = new Vector3(), up = new Vector3(0, 1, 0);
  spots.forEach(({ p, uv }, i) => {
    if (light) mesh.setColorAt(i, uv ? light(uv.x, uv.y) : new Color(1, 1, 1));
    q.setFromAxisAngle(up, rnd() * Math.PI * 2);
    s.setScalar(0.45 + rnd() * 0.45);  // a lawn, not reeds: cars and props stay in view
    mesh.setMatrixAt(i, m.compose(p, q, s));
  });
  mesh.instanceMatrix.needsUpdate = true;
  mesh.frustumCulled = false;
  const planted = spots.length;
  return {
    mesh,
    update: (t) => { material.uniforms.uTime.value = t; },
    // the FPS governor thins the grass on a struggling device (and lets it grow back)
    setCount: (n) => { mesh.count = Math.max(0, Math.min(planted, n)); },
  };
}
