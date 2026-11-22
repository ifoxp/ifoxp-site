import {
  ACESFilmicToneMapping, HalfFloatType, NoToneMapping,
  type Camera, type Scene, type WebGLRenderer,
} from 'three';
import {
  BloomEffect, EffectComposer, EffectPass, RenderPass, TiltShiftEffect, ToneMappingEffect, ToneMappingMode, VignetteEffect,
} from 'postprocessing';
import type { Settings } from './quality';

export interface Post {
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
/** The passes a frame goes through: none without bloom; tilt-shift only inside an island. */
export function postEffects(s: Settings, opts: { island: boolean }): string[] {
  if (!s.bloom) return [];
  return ['bloom', 'vignette', ...(opts.island ? ['tilt'] : []), 'tonemap'];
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
  // inside an island the camera is close: a miniature's soft top and bottom edges
  const tilt = names.includes('tilt') ? [new TiltShiftEffect({ focusArea: 0.6, feather: 0.3, resolutionScale: 0.5 })] : [];
  composer.addPass(new EffectPass(camera, bloom, vignette, ...tilt, new ToneMappingEffect({ mode: ToneMappingMode.ACES_FILMIC })));
  return {
    render: (dt) => composer.render(dt),
    setSize: (w, h) => composer.setSize(w, h, false),
    dispose: () => composer.dispose(),
  };
}
