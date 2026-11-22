import {
  BufferAttribute, BufferGeometry, Color, InstancedMesh, Matrix4, Quaternion, ShaderMaterial, Vector3,
} from 'three';

const GRASS_PATTERN = 1; // art/lib/voxel.py PATTERNS

/**
 * Random points on the faces of a block mesh that are grass and face the
 * sky, weighted by area. The face's pattern comes from the block code the
 * bake writes into the vertex colour's alpha (see material.ts).
 */
export function grassSpots(geometry: BufferGeometry, count: number, rnd: () => number): Vector3[] {
  const pos = geometry.getAttribute('position');
  const col = geometry.getAttribute('color');
  if (!pos || !col || col.itemSize < 4) return [];
  const index = geometry.getIndex();
  const tris = index ? index.count / 3 : pos.count / 3;
  const vi = (t: number, k: number) => (index ? index.getX(t * 3 + k) : t * 3 + k);
  const a = new Vector3(), b = new Vector3(), c = new Vector3(), n = new Vector3(), e = new Vector3();
  const faces: { a: Vector3; b: Vector3; c: Vector3; upTo: number }[] = [];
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
    faces.push({ a: a.clone(), b: b.clone(), c: c.clone(), upTo: total });
  }
  if (!faces.length) return [];
  const out: Vector3[] = [];
  for (let i = 0; i < count; i++) {
    const r = rnd() * total;
    const f = faces.find((x) => x.upTo >= r) ?? faces[faces.length - 1];
    let u = rnd(), v = rnd();
    if (u + v > 1) { u = 1 - u; v = 1 - v; }
    out.push(f.a.clone().addScaledVector(e.subVectors(f.b, f.a), u).addScaledVector(n.subVectors(f.c, f.a), v));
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

/** Grass tufts swaying in the wind, all in one draw call. */
export function createGrass(spots: Vector3[], rnd: () => number): { mesh: InstancedMesh; update(t: number): void } {
  const material = new ShaderMaterial({
    uniforms: { uTime: { value: 0 } },
    vertexColors: true,
    side: 2,
    vertexShader: /* glsl */ `
      uniform float uTime;
      varying vec3 vCol;
      void main() {
        vCol = color;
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
  spots.forEach((p, i) => {
    q.setFromAxisAngle(up, rnd() * Math.PI * 2);
    s.setScalar(0.45 + rnd() * 0.45);  // a lawn, not reeds: cars and props stay in view
    mesh.setMatrixAt(i, m.compose(p, q, s));
  });
  mesh.instanceMatrix.needsUpdate = true;
  mesh.frustumCulled = false;
  return { mesh, update: (t) => { material.uniforms.uTime.value = t; } };
}
