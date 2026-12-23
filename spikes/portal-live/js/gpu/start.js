// The same world, drawn through WebGPU (gl.js speaks WebGL to three.js and WebGPU to the card).
import { T, rate } from '../common.js'; import { GL, device } from './gl.js';
export async function start(cv) {
  const d = await device(); if (!d) return null; const P = await (await fetch('js/gpu/wgsl.json')).json(); const c = document.createElement('canvas'), r = new T.WebGLRenderer({ canvas: c, powerPreference: 'high-performance' }); const card = rate(r); r.dispose(); r.forceContextLoss();
  const g = new GL(cv, d, P); g.card = card; window.__gl = g; d.lost.then((e) => { if (e.reason !== 'destroyed') console.warn('GPU lost', e.message); }); return g;
}
