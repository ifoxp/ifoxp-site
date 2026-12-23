// The page's language: ?lang=en|uk, else the one remembered, else Ukrainian. Workers get it through their own URL.
const ok = (l) => (l === 'en' || l === 'uk' ? l : null);
export const LANG = (() => {
  try { const q = ok(new URLSearchParams(self.location.search).get('lang')); if (q) return q; } catch {}
  try { return ok(localStorage.getItem('lang')) || 'uk'; } catch { return 'uk'; }
})();
globalThis.__LANG = LANG;   // towns/index.js may read it to pick towns.<lang>.json
