import { BackSide, Color, ShaderMaterial, type Texture } from 'three';

export interface StylizedOptions {
  fogColor: Color;
  fogNear: number;
  fogFar: number;
  rim: number;
}

/**
 * The one material every baked mesh uses. Light is already in the texture,
 * so this only adds what baking can't know: a rim that depends on the view,
 * fog that depends on distance, a boost for hover highlights, a steady glow
 * that lifts emissive parts past the bloom threshold (a baked texture tops
 * out at 1.0), and running light bands for flowing water.
 */
export function createStylizedMaterial(map: Texture, opts?: Partial<StylizedOptions>): ShaderMaterial {
  const o: StylizedOptions = {
    fogColor: new Color('#c9c2b1'),
    fogNear: 60,
    fogFar: 160,
    rim: 0.35,
    ...opts,
  };
  // the baked atlas is seen at grazing angles; without this, block seams smear
  map.anisotropy = Math.max(map.anisotropy, 8);
  return new ShaderMaterial({
    uniforms: {
      map: { value: map },
      uRim: { value: o.rim },
      uFogColor: { value: o.fogColor },
      uFogNear: { value: o.fogNear },
      uFogFar: { value: o.fogFar },
      uEmissiveBoost: { value: 0 },
      uGlow: { value: 0 },
      uFlow: { value: 0 },
      uTime: { value: 0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vView;
      varying vec3 vWorld;
      void main() {
        vUv = uv;
        vWorld = (modelMatrix * vec4(position, 1.0)).xyz;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vView = -mv.xyz;
        vNormal = normalize(normalMatrix * normal);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */ `
      uniform sampler2D map;
      uniform float uRim;
      uniform vec3 uFogColor;
      uniform float uFogNear;
      uniform float uFogFar;
      uniform float uEmissiveBoost;
      uniform float uGlow;
      uniform float uFlow;
      uniform float uTime;
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vView;
      varying vec3 vWorld;
      void main() {
        vec3 base = texture2D(map, vUv).rgb;
        // light bands that slide downhill: along the ground for a river, down for a fall
        float band = 0.5 + 0.5 * sin(dot(vWorld.xz, vec2(1.7, 1.1)) * 2.2 + vWorld.y * 4.0 + uTime * 3.5);
        base *= 1.0 + uFlow * (band * band * 0.9 - 0.25);
        vec3 n = normalize(vNormal);
        vec3 v = normalize(vView);
        float rim = pow(1.0 - max(dot(n, v), 0.0), 3.0);
        // a cool rim, as if the sky lit the edges: separates forms from the haze
        vec3 col = base + vec3(0.55, 0.7, 1.0) * rim * uRim * 0.6 + base * (uEmissiveBoost + uGlow);
        col = mix(vec3(dot(col, vec3(0.299, 0.587, 0.114))), col, 1.18);
        float fog = smoothstep(uFogNear, uFogFar, length(vView));
        gl_FragColor = vec4(mix(col, uFogColor, fog), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}

/** Inverted-hull outline: the back faces pushed out along the normals, drawn dark. */
export function createOutlineMaterial(width = 0.05, colour = '#1d1630'): ShaderMaterial {
  return new ShaderMaterial({
    uniforms: { uWidth: { value: width }, uColor: { value: new Color(colour) } },
    side: BackSide,
    vertexShader: /* glsl */ `
      uniform float uWidth;
      void main() {
        vec3 p = position + normal * uWidth;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      uniform vec3 uColor;
      void main() {
        gl_FragColor = vec4(uColor, 1.0);
        #include <colorspace_fragment>
      }`,
  });
}
