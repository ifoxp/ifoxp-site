import { BackSide, Color, Matrix4, ShaderMaterial, type Texture } from 'three';

export interface StylizedOptions {
  fogColor: Color;
  fogNear: number;
  fogFar: number;
  rim: number;
  /** The mesh is blocks: per-face colour in its vertices, light only in the map. */
  blocks: boolean;
  /** A survey grid and a scan ring sweeping out from the island centre (Kness). */
  scan: boolean;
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
    scan: false,
    ...opts,
  };
  // the baked atlas is seen at grazing angles; without this, block seams smear
  map.anisotropy = Math.max(map.anisotropy, 8);
  return new ShaderMaterial({
    defines: { ...(o.blocks ? { BLOCKS: '' } : {}), ...(o.scan ? { SCAN: '' } : {}) },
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
      // the mesh's own transform: undoes quantization, so vLocal is in island coordinates
      uLocal: { value: new Matrix4() },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      varying vec3 vView;
      varying vec3 vWorld;
      uniform mat4 uLocal;
      #ifdef BLOCKS
      varying vec4 vColor;
      #endif
      #if defined(BLOCKS) || defined(SCAN)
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
        #endif
        #if defined(BLOCKS) || defined(SCAN)
        vLocal = (uLocal * vec4(position, 1.0)).xyz;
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
      #if defined(BLOCKS) || defined(SCAN)
      varying vec3 vLocal;
      #endif
      #ifdef BLOCKS
      varying vec4 vColor;

      // The bake writes, per face, the albedo in rgb and k = alpha * 255 with
      // k = pattern * 16 + glow * 8 + cube * 2 + 1 (art/lib/bake.py face_colours):
      // cube 0 plain, 1/2/3 cubes of 1/8, 1/4, 1/2 m; patterns 1 grass, 2 dirt,
      // 3 stone, 4 planks, 5 leaves, 6 roof tiles, 7 soft speckle, 8 circuit
      // traces, 9 solar cells (8 and 9 on plain faces too). Cubes are
      // found from the mesh's own coordinates, which the bake keeps equal to
      // the island's, so seams land on cube edges at any distance.
      float hash(vec3 p) {
        return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
      }

      // 8 x 8 pixels painted across one face of one cube
      float pattern(float pat, vec2 q, vec3 id) {
        vec2 f = fract(q);
        vec2 px = floor(f * 8.0);
        float h = hash(vec3(px, dot(id, vec3(1.0, 57.0, 113.0))));
        if (pat < 1.5) return 1.0 + (h < 0.16 ? 0.13 : 0.0) - (h > 0.86 ? 0.11 : 0.0);  // grass
        if (pat < 2.5) return 1.0 - (h > 0.78 ? 0.16 : 0.0) + (h < 0.07 ? 0.12 : 0.0);  // dirt
        if (pat < 3.5) {                                                                  // stone
          float blot = hash(vec3(floor(f * 3.0), dot(id, vec3(7.0, 3.0, 11.0))));
          return (0.9 + 0.14 * blot) - (h > 0.9 ? 0.2 : 0.0);
        }
        if (pat < 4.5) {                                                                  // planks
          float row = floor(f.y * 4.0);
          float seam = step(fract(f.y * 4.0), 0.14);
          return (0.92 + 0.14 * hash(vec3(row, id.xz))) * (1.0 - 0.28 * seam) * (0.97 + 0.06 * h);
        }
        if (pat < 5.5) return 0.84 + 0.3 * h - (h > 0.93 ? 0.25 : 0.0);                  // leaves
        if (pat < 6.5) {                                                                  // roof tiles
          float row = floor(f.y * 4.0);
          float x = fract(f.x * 2.0 + row * 0.5);
          float edge = max(step(fract(f.y * 4.0), 0.16), step(x, 0.08));
          return (0.95 + 0.08 * h) * (1.0 - 0.3 * edge);
        }
        return 0.96 + 0.08 * h;                                                           // soft
      }

      // copper traces and vias in a 20 cm grid: runs, bends and the odd via
      vec3 pcbOver(vec3 albedo, vec2 q, float perPixel) {
        vec2 cell = floor(q);
        vec2 f = fract(q);
        float h = hash(vec3(cell, 7.0));
        float line = 0.0;
        if (h < 0.3) line = 1.0 - smoothstep(0.05, 0.09, abs(f.y - 0.5));
        else if (h < 0.6) line = 1.0 - smoothstep(0.05, 0.09, abs(f.x - 0.5));
        else if (h < 0.75) line = 1.0 - smoothstep(0.05, 0.09, abs(f.x - f.y) * 0.7071);
        float via = (1.0 - smoothstep(0.1, 0.16, length(f - 0.5))) * step(0.88, hash(vec3(cell, 3.0)));
        float m = max(line, via) * (1.0 - smoothstep(0.18, 0.4, perPixel));
        return mix(albedo, vec3(0.9, 0.58, 0.24), m * 0.8);
      }

      // solar cells: a 6 x 10 grid of dark blue cells with silver busbars and gaps
      vec3 cellsOver(vec3 albedo, vec2 q, float perPixel) {
        vec2 f = fract(q);
        float gap = max(1.0 - smoothstep(0.02, 0.045, min(f.x, 1.0 - f.x)), 1.0 - smoothstep(0.02, 0.045, min(f.y, 1.0 - f.y)));
        float bus = 1.0 - smoothstep(0.012, 0.03, abs(fract(f.x * 3.0) - 0.5) - 0.47);
        float fade = 1.0 - smoothstep(0.3, 0.6, perPixel);  // keep the grid until a cell is ~2 px
        vec3 cell = albedo * (0.85 + 0.3 * hash(vec3(floor(q), 2.0)));
        cell = mix(cell, vec3(0.6, 0.66, 0.76), bus * 0.25 * fade);
        return mix(cell, vec3(0.5, 0.56, 0.66), gap * fade * 0.7);
      }

      vec3 blockColour() {
        float k = floor(vColor.a * 255.0 + 0.5);
        float pat = floor(k / 16.0);
        float glow = mod(floor(k / 8.0), 2.0);
        float cc = mod(floor(k / 2.0), 4.0);
        vec3 albedo = vColor.rgb;
        if (cc < 0.5 && pat > 7.5) {  // traces or solar cells on a plain face, in its own plane
          vec3 n = normalize(cross(dFdx(vLocal), dFdy(vLocal)));
          vec3 an = abs(n);
          vec2 p2 = an.y > 0.5 ? vLocal.xz : (an.x > 0.5 ? vLocal.zy : vLocal.xy);
          if (pat > 8.5) albedo = cellsOver(albedo, p2 / 0.06, length(fwidth(vLocal)) / 0.06);
          else albedo = pcbOver(albedo, p2 / 0.2, length(fwidth(vLocal)) / 0.2);
        }
        if (cc > 0.5) {
          float cell = 0.125 * pow(2.0, cc - 1.0);
          vec3 n = normalize(cross(dFdx(vLocal), dFdy(vLocal)));  // the flat face's own normal
          vec3 id = floor((vLocal - n * 0.5 * cell) / cell);
          float perPixel = length(fwidth(vLocal)) / cell;
          albedo *= 0.93 + 0.14 * hash(id);
          // the painted pixels, faded out once they shrink below a screen pixel
          vec3 an = abs(n);
          vec2 q = (an.y > 0.5 ? vLocal.xz : (an.x > 0.5 ? vLocal.zy : vLocal.xy)) / cell;
          if (pat > 7.5) albedo = pcbOver(albedo, q * 2.0, perPixel * 2.0);
          else if (pat > 0.5) albedo *= mix(1.0, pattern(pat, q, id), 1.0 - smoothstep(0.1, 0.2, perPixel));
          // a bevel: tops catch light along their edges, sides along their top lip
          // (y is up here: glTF turns Blender's z-up into y-up)
          vec3 f = fract(vLocal / cell);
          vec3 e = min(f, 1.0 - f) + an;
          float d = min(min(e.x, e.y), e.z);
          float lip = an.y > 0.5 ? (n.y > 0.0 ? 1.0 - smoothstep(0.05, 0.14, d) : 0.0)
                                 : smoothstep(0.84, 0.9, f.y) * (1.0 - smoothstep(0.95, 0.98, f.y));
          albedo *= 1.0 + 0.1 * lip;
          // seams fade out where a cube shrinks to a few pixels, instead of shimmering
          float strength = 0.24 * (1.0 - smoothstep(0.12, 0.35, perPixel));
          albedo *= 1.0 - strength * (1.0 - smoothstep(0.0, max(0.05, perPixel * 1.5), d));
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
        #ifdef SCAN
        {
          // a survey grid on the terrace tops, and a ring sweeping out from the core every few seconds
          vec3 ln = normalize(cross(dFdx(vLocal), dFdy(vLocal)));
          vec2 g = abs(fract(vLocal.xz / 0.5) - 0.5);
          float grid = (1.0 - smoothstep(0.0, 0.035, min(g.x, g.y))) * step(0.7, ln.y);
          float r = mod(uTime * 1.6, 9.0);
          float ring = exp(-pow((length(vLocal.xz) - r) * 3.0, 2.0)) * (1.0 - r / 9.0);
          col += vec3(0.25, 0.9, 0.85) * (grid * 0.06 + ring * 0.55);
        }
        #endif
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
        // in world units: a quantized mesh's node scale must not thicken the outline
        vec4 w = modelMatrix * vec4(position, 1.0);
        w.xyz += normalize(mat3(modelMatrix) * normal) * uWidth;
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */ `
      uniform vec3 uColor;
      void main() {
        gl_FragColor = vec4(uColor, 1.0);
        #include <colorspace_fragment>
      }`,
  });
}
