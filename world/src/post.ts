import {
  ACESFilmicToneMapping, HalfFloatType, NoToneMapping,
  type Camera, type Scene, type WebGLRenderer,
} from 'three';
import {
  BloomEffect, DepthOfFieldEffect, EffectComposer, EffectPass, RenderPass, ToneMappingEffect, ToneMappingMode, VignetteEffect,
} from 'postprocessing';
import type { Settings } from './quality';

export interface Post {
  /** Inside an island: keep this world point sharp. */
  focus?(at: import('three').Vector3): void;
  render(dt: number): void;
  setSize(w: number, h: number): void;
  dispose(): void;
}

/**
 * Tone mapping always (ACES filmic: AgX on top of an already lit bake washed
 * the islands out to pastel; ACES keeps the dusk colours deep);
 * bloom only where the tier allows, at half resolution, catching just the
 * glowing parts: strips, windows, pulses, sparks, the portal.
 */
/** The passes a frame goes through: none without bloom; depth of field only inside an island. */
export function postEffects(s: Settings, opts: { island: boolean }): string[] {
  if (!s.bloom) return [];
  return ['bloom', 'vignette', ...(opts.island ? ['dof'] : []), 'tonemap'];
}

export function createPost(renderer: WebGLRenderer, scene: Scene, camera: Camera, s: Settings, opts = { island: false }): Post {
  const names = postEffects(s, opts);
  if (!names.length) {
    renderer.toneMapping = ACESFilmicToneMapping;
    return {
      render: () => renderer.render(scene, camera),
      setSize: () => {},
      dispose: () => {},
    };
  }
  renderer.toneMapping = NoToneMapping;
  const composer = new EffectComposer(renderer, { frameBufferType: HalfFloatType });
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new BloomEffect({
    luminanceThreshold: 0.88,
    luminanceSmoothing: 0.12,
    intensity: 0.8,
    mipmapBlur: true,
    resolutionScale: 0.5,
  });
  // darker corners pull the eye in (the overview has no tilt-shift: its islands
  // fill the frame top to bottom, so it blurred them)
  const vignette = new VignetteEffect({ offset: 0.3, darkness: 0.55 });
  // inside an island: real depth of field, focused on the stop (focus()); the whole
  // diorama stays sharp (blur ramps in over the range, so a board 2 m nearer than the stop
  // was already a little soft at 7 m), beyond it things soften
  const dof = names.includes('dof')
    ? new DepthOfFieldEffect(camera, { worldFocusRange: 12, bokehScale: 4, resolutionScale: 0.5 })
    : null;
  if (dof) composer.addPass(new EffectPass(camera, dof));
  composer.addPass(new EffectPass(camera, bloom, vignette, new ToneMappingEffect({ mode: ToneMappingMode.ACES_FILMIC })));
  return {
    render: (dt) => composer.render(dt),
    setSize: (w, h) => composer.setSize(w, h, false),
    dispose: () => composer.dispose(),
    focus: (at) => { if (dof) dof.target = at.clone(); },
  };
}
