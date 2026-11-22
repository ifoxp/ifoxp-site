import { BackSide, Color, ShaderMaterial, type Texture } from 'three';

export interface StylizedOptions {
  fogColor: Color;
  fogNear: number;
  fogFar: number;
  rim: number;
  /** The mesh is blocks: per-face colour in its vertices, light only in the map. */
  blocks: boolean;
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
    blocks: false,
    ...opts,
  };
  // the baked atlas is seen at grazing angles; without this, block seams smear
  map.anisotropy = Math.max(map.anisotropy, 8);
  return new ShaderMaterial({
    defines: o.blocks ? { BLOCKS: '' } : {},
    vertexColors: o.blocks,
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
      varying vec3 vView;
      varying vec3 vWorld;
      #ifdef BLOCKS
      varying vec4 vColor;
      varying vec3 vLocal;
      #endif
      void main() {
        vUv = uv;
        vWorld = (modelMatrix * vec4(position, 1.0)).xyz;
        #ifdef BLOCKS
        #ifdef USE_COLOR_ALPHA
        vColor = color;
        #else
        vColor = vec4(1.0);
        #endif
        vLocal = position;
        #endif
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vView = -mv.xyz;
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
      varying vec3 vView;
      varying vec3 vWorld;
      #ifdef BLOCKS
      varying vec4 vColor;
      varying vec3 vLocal;

      // The bake writes, per face: albedo in rgb and a code in alpha (alpha * 8):
      // 0 plain, 1/2/3 cubes of 1/8, 1/4, 1/2 m, plus 4 when the face glows.
      // Cubes are found from the mesh's own coordinates, which the bake keeps
      // equal to the island's, so seams land on cube edges at any distance.
      vec3 blockColour() {
        float code = floor(vColor.a * 8.0);
        float glow = step(4.0, code);
        float cc = code - 4.0 * glow;
        vec3 albedo = vColor.rgb;
        if (cc > 0.5) {
          float cell = 0.125 * pow(2.0, cc - 1.0);
          vec3 n = normalize(cross(dFdx(vLocal), dFdy(vLocal)));  // the flat face's own normal
          vec3 id = floor((vLocal - n * 0.5 * cell) / cell);
          albedo *= 0.91 + 0.18 * fract(sin(dot(id, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
          vec3 f = fract(vLocal / cell);
          vec3 e = min(f, 1.0 - f) + abs(n);
          float d = min(min(e.x, e.y), e.z);
          // seams fade out where a cube shrinks to a few pixels, instead of shimmering
          float perPixel = length(fwidth(vLocal)) / cell;
          float strength = 0.24 * (1.0 - smoothstep(0.12, 0.35, perPixel));
          albedo *= 1.0 - strength * (1.0 - smoothstep(0.0, max(0.07, perPixel * 1.5), d));
        }
        // the light map holds half the light, so it can store up to twice white
        return albedo * texture2D(map, vUv).rgb * 2.0 + albedo * glow * 1.5;
      }
      #endif
      void main() {
        #ifdef BLOCKS
        vec3 base = blockColour();
        #else
        vec3 base = texture2D(map, vUv).rgb;
        #endif
        // light bands that slide downhill: along the ground for a river, down for a fall
        float band = 0.5 + 0.5 * sin(dot(vWorld.xz, vec2(1.7, 1.1)) * 2.2 + vWorld.y * 4.0 + uTime * 3.5);
        base *= 1.0 + uFlow * (band * band * 0.9 - 0.25);
        // every face is flat: its normal comes from the derivatives (no normals are shipped)
        vec3 n = normalize(cross(dFdx(vView), dFdy(vView)));
        vec3 v = normalize(vView);
        float rim = pow(1.0 - abs(dot(n, v)), 3.0);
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
