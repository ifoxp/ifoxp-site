// Fetches and opens one file. Runs in a worker; an old browser without module workers calls work() on the page.
import { unpack } from './unpack.js';
export async function work({ do: what, u, quiet }, step) {
  const r = await fetch(u); if (!r.ok) throw new Error(r.status + ' ' + u); let b;
  if (quiet || !r.body?.getReader) { b = await r.arrayBuffer(); if (!quiet) step(b.byteLength); }
  else { const g = r.body.getReader(), l = []; let n = 0, t = 0; for (;;) { const { done, value } = await g.read(); if (done) break; l.push(value); n += value.length; t += value.length; if (t > 65536) { step(t); t = 0; } } step(t); b = new Uint8Array(n); n = 0; for (const c of l) { b.set(c, n); n += c.length; } b = b.buffer; }
  if (what === 'pack') return unpack(b);
  const im = await createImageBitmap(new Blob([b], { type: 'image/' + u.split('.').pop() }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); return [im, [im]];
}
if (typeof document === 'undefined') self.onmessage = async ({ data: m }) => { try { const [r, give] = await work(m, (n) => self.postMessage({ id: m.id, n })); self.postMessage({ id: m.id, r }, give); } catch (e) { self.postMessage({ id: m.id, err: String(e.message || e) }); } };
