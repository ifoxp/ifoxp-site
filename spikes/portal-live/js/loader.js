// Everything the page is sent comes through here: files with the mark of their contents in the name (js/files.js), fetched
// side by side and opened in workers, so that the page itself only hands the finished numbers to the card.
import F from './files.js';
export const NET = { all: 0, got: 0, k: 0, tell: null };
const at = (u) => new URL(u, document.baseURI).href, wait = new Map(); let id = 0, crew = null, own = null;
const step = (n) => { NET.got += n; const k = Math.min(1, NET.got / Math.max(1, NET.all)); if (k > NET.k) NET.tell?.(NET.k = k); };
function hands() {
  if (crew) return crew; crew = []; const n = Math.max(2, Math.min(6, navigator.hardwareConcurrency || 4));
  try { for (let i = 0; i < n; i++) { const w = new Worker(new URL('./loader.worker.js', import.meta.url), { type: 'module' }); w.busy = 0; w.onmessage = ({ data: m }) => { const q = wait.get(m.id); if (!q) return; if ('n' in m) return step(m.n); wait.delete(m.id); w.busy--; m.err ? q.no(new Error(m.err)) : q.ok(m.r); }; w.onerror = (e) => { e.preventDefault?.(); drop(w); }; crew.push(w); } } catch { crew = []; } return crew;
}
// a worker that cannot start (an old browser) hands its work to the page
function drop(w) { crew = crew.filter((e) => e !== w); w.terminate(); for (const [k, q] of wait) if (q.w === w) { wait.delete(k); alone(q.job).then(q.ok, q.no); } }
async function alone(job) { own ??= import('./loader.worker.js'); return (await (await own).work(job, step))[0]; }
// the first of the workers keeps to the pictures, which are only fetched there and must not wait for the counting of the others
function send(job) { const h = hands(), w = job.do === 'pic' ? h[0] : h.slice(h.length > 1 ? 1 : 0).reduce((a, b) => !a || b.busy < a.busy ? b : a, null); if (!w) return alone(job); return new Promise((ok, no) => { const k = ++id; wait.set(k, { ok, no, w, job }); w.busy++; w.postMessage({ id: k, ...job }); }); }
const twice = (job) => send(job).catch(() => new Promise((ok) => setTimeout(ok, 900)).then(() => send(job)));      // a line that broke is tried once more
export const has = (name) => name in F;
const early = new Map(), get = (what, name, quiet) => { const k = early.get(name); if (k) { early.delete(name); return k; } const [u, n] = F[name]; if (!quiet) NET.all += n; return twice({ do: what, u: at(u), quiet }); };
/** the pictures everyone begins with */
export const FIRST = (low) => Object.keys(F).filter((k) => F[k][0].startsWith('tex/') && !/[+~]$/.test(k) && k !== (low ? 'evfar' : 'evfar_low'));
/** one packed file, open: { h, geos, lists, fields, blobs } */
export const pack = (name, quiet) => get('pack', name, quiet);
/** one picture, unpacked and lying as the card wants it; the older kind of file where the new one cannot be read */
export const picture = (name, quiet) => get('pic', name, quiet).catch((e) => { const o = name.replace('+', '') + '~'; if (!has(o)) throw e; return get('pic', o, quiet); });
/** sent for now, wanted later */
export const ahead = (packs, pics = []) => { packs.forEach((n) => early.set(n, pack(n))); pics.forEach((n) => { const p = picture(n); p.catch(() => {}); early.set(n, p); }); };
/** a wordless goodbye to the workers when all is here */
export function rest() { if (!wait.size && crew) { crew.forEach((w) => w.terminate()); crew = null; } }
