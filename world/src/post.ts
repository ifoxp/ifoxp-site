import {
  AgXToneMapping, HalfFloatType, NoToneMapping,
  type Camera, type Scene, type WebGLRenderer,
} from 'three';
import { BloomEffect, EffectComposer, EffectPass, RenderPass, ToneMappingEffect, ToneMappingMode } from 'postprocessing';
import type { Settings } from './quality';

export interface Post {
  render(dt: number): void;
  setSize(w: number, h: number): void;
  dispose(): void;
}

/**
 * Tone mapping always (AgX, the same view transform as the Blender previews);
 * bloom only where the tier allows, at half resolution, catching just the
 * glowing parts: strips, windows, pulses, sparks, the portal.
 */
export function createPost(renderer: WebGLRenderer, scene: Scene, camera: Camera, s: Settings): Post {
  if (!s.bloom) {
    renderer.toneMapping = AgXToneMapping;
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
    luminanceThreshold: 0.82,
    luminanceSmoothing: 0.12,
    intensity: 1.15,
    mipmapBlur: true,
    resolutionScale: 0.5,
  });
  composer.addPass(new EffectPass(camera, bloom, new ToneMappingEffect({ mode: ToneMappingMode.AGX })));
  return {
    render: (dt) => composer.render(dt),
    setSize: (w, h) => composer.setSize(w, h, false),
    dispose: () => composer.dispose(),
  };
}
