import {
  ACESFilmicToneMapping, HalfFloatType, NoToneMapping,
  type Camera, type Scene, type WebGLRenderer,
} from 'three';
import {
  BloomEffect, EffectComposer, EffectPass, RenderPass, ToneMappingEffect, ToneMappingMode, VignetteEffect,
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
export function createPost(renderer: WebGLRenderer, scene: Scene, camera: Camera, s: Settings): Post {
  if (!s.bloom) {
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
  // darker corners pull the eye in. (A tilt-shift blur was tried and dropped:
  // the overview's islands fill the frame top to bottom, so it blurred them;
  // it belongs to the close island scenes.)
  const vignette = new VignetteEffect({ offset: 0.3, darkness: 0.55 });
  composer.addPass(new EffectPass(camera, bloom, vignette, new ToneMappingEffect({ mode: ToneMappingMode.ACES_FILMIC })));
  return {
    render: (dt) => composer.render(dt),
    setSize: (w, h) => composer.setSize(w, h, false),
    dispose: () => composer.dispose(),
  };
}
