// What comes when the world already stands: the shapes only seen from close by, the great pictures at their whole size, and
// everything not yet drawn handed to the card a little at a time, so that no flight has to stop for it.
import { T, finer } from '../common.js'; import { B } from '../bake.js'; import { rest } from '../loader.js';
export async function after(ren, scene, { quiet, rich, low, wd }) {
  const nap = (ms) => new Promise((ok) => setTimeout(ok, ms)), free = async () => { do await new Promise((ok) => (window.requestIdleCallback || ((f) => setTimeout(f, 60)))(ok, { timeout: 400 })); while (!quiet() && await nap(200) !== 0); };
  const s = new T.Scene(), m = new T.Mesh(new T.BufferGeometry(), new T.MeshBasicMaterial()), cam = new T.OrthographicCamera(), t = new T.WebGLRenderTarget(1, 1); m.frustumCulled = false; s.add(m); s.matrixWorldAutoUpdate = false;
  const send = (g) => { const { start, count } = g.drawRange; m.geometry = g; g.setDrawRange(0, 3); const o = ren.getRenderTarget(), sh = ren.shadowMap.needsUpdate, a = ren.shadowMap.autoUpdate; ren.shadowMap.needsUpdate = ren.shadowMap.autoUpdate = false; ren.setRenderTarget(t); ren.render(s, cam); ren.setRenderTarget(o); ren.shadowMap.needsUpdate = sh; ren.shadowMap.autoUpdate = a; g.setDrawRange(start, count); };
  try {
    for (const p of [...ren.info.programs]) { await free(); p.getUniforms(); p.getAttributes(); }                  // asked for the first time a program makes the page wait: better now than in a flight
    for (const put of B.late ? await B.late() : []) { await free(); const g = put(); wd.renew?.(g); send(g); }
    const seen = new Set(); wd.each((o) => seen.add(o.geometry)); for (const g of seen) if (Object.values(g.attributes).some((a) => a.array?.length)) { await free(); send(g); }
    const tall = innerHeight * Math.min(devicePixelRatio, 2) > 1150, big = ['stone_d', 'stone_n', 'crag_a', 'crag_b', 'wood_d', 'wood_n']; if (!low) await finer(['barks_d', 'barks_n', 'leaf', 'far_d', 'far_n', 'moss_d', 'moss_n', ...(rich ? big : []), ...(rich && tall ? ['sky', 'range_far'] : [])], free);
  } catch (e) { console.warn('the finer things did not come', e); }                  // the world stands without them
  t.dispose(); m.material.dispose(); rest(); window.__whole = true;
}
