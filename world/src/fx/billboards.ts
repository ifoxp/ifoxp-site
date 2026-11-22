import {
  AdditiveBlending, Color, DataTexture, InstancedMesh, LinearFilter, Matrix4, NormalBlending, PlaneGeometry,
  RGBAFormat, ShaderMaterial, Vector3, type Blending,
} from 'three';

/** A soft round dot, generated in code so it needs no image file. */
export function glowTexture(size = 64): DataTexture {
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const dx = (x + 0.5) / size - 0.5;
      const dy = (y + 0.5) / size - 0.5;
      const d = Math.min(1, Math.sqrt(dx * dx + dy * dy) * 2);
      const a = Math.pow(1 - d, 2.2);
      const i = (y * size + x) * 4;
      data[i] = data[i + 1] = data[i + 2] = 255;
      data[i + 3] = Math.round(a * 255);
    }
  }
  const tex = new DataTexture(data, size, size, RGBAFormat);
  tex.magFilter = LinearFilter;
  tex.minFilter = LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

const GLOW = glowTexture();

/**
 * Many camera-facing quads in one draw call: pulses, sparks, clouds. Each
 * instance has a position, a size and a colour.
 */
export class Billboards {
  readonly mesh: InstancedMesh;
  private readonly m = new Matrix4();
  private readonly v = new Vector3();
  private readonly s = new Vector3();

  constructor(count: number, opts: { additive: boolean; opacity?: number; texture?: DataTexture }) {
    const blending: Blending = opts.additive ? AdditiveBlending : NormalBlending;
    const material = new ShaderMaterial({
      uniforms: { map: { value: opts.texture ?? GLOW }, uOpacity: { value: opts.opacity ?? 1 } },
      transparent: true,
      depthWrite: false,
      blending,
      vertexShader: /* glsl */ `
        varying vec2 vUv;
        varying vec3 vColor;
        void main() {
          vUv = uv;
          #ifdef USE_INSTANCING_COLOR
            vColor = instanceColor;
          #else
            vColor = vec3(1.0);
          #endif
          vec4 mv = modelViewMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0);
          float size = length(instanceMatrix[0].xyz);
          mv.xy += position.xy * size;
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: /* glsl */ `
        uniform sampler2D map;
        uniform float uOpacity;
        varying vec2 vUv;
        varying vec3 vColor;
        void main() {
          float a = texture2D(map, vUv).a * uOpacity;
          if (a < 0.003) discard;
          gl_FragColor = vec4(vColor, a);
        }`,
    });
    this.mesh = new InstancedMesh(new PlaneGeometry(1, 1), material, Math.max(count, 1));
    this.mesh.count = count;
    this.mesh.frustumCulled = false;
    const white = new Color(1, 1, 1);
    for (let i = 0; i < Math.max(count, 1); i++) this.mesh.setColorAt(i, white);
  }

  set(i: number, position: Vector3, size: number): void {
    this.s.set(size, size, size);
    this.m.compose(position, this.mesh.quaternion.identity(), this.s);
    this.mesh.setMatrixAt(i, this.m);
  }

  color(i: number, c: Color): void {
    this.mesh.setColorAt(i, c);
  }

  commit(): void {
    this.mesh.instanceMatrix.needsUpdate = true;
    if (this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true;
  }

  get scratch(): Vector3 {
    return this.v;
  }
}
