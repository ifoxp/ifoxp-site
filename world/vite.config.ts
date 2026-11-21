import { defineConfig } from 'vite';

// base './' lets the same build run from ifoxp.top, a subfolder, or a preview page.
export default defineConfig({
  base: './',
  server: { fs: { allow: ['..'] } },
  build: { target: 'es2020', assetsInlineLimit: 0 },
});
