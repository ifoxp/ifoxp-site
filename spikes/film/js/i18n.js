// Languages: every visible string has a key. Text: data-i18n="key" (the element holds only that text).
// Attributes: data-i18n-attr="aria-label:key; title:key2". Dictionaries: i18n/<lang>.json (see i18n/README.md).
// Choice order: ?lang=xx, then localStorage, then the page's own <html lang>. No reload on switch: the strings are
// swapped in place and onChange listeners re-decorate the changed elements (letter split, torchlight, frost copy).

export const LANGS = ['uk', 'en'];            // add a language: its json + its code here + a button in the HUD
const STORE = 'ifoxp-lang';
const root = document.documentElement;
const cache = {};
let dict = {}, lang = root.lang || 'uk';
const listeners = [];

export const t = (key) => dict[key] ?? key;
export const currentLang = () => lang;
export const onChange = (fn) => listeners.push(fn);

function wanted() {
  const q = new URLSearchParams(location.search).get('lang');
  if (LANGS.includes(q)) return q;
  try { const s = localStorage.getItem(STORE); if (LANGS.includes(s)) return s; } catch { /* storage blocked */ }
  return LANGS.includes(root.lang) ? root.lang : LANGS[0];
}

async function load(code) {
  if (!cache[code]) cache[code] = fetch(`i18n/${code}.json`).then((r) => (r.ok ? r.json() : Promise.reject(r.status)));
  return cache[code];
}

// swap every string; returns the elements whose text changed (they need re-decorating)
function apply() {
  const changed = [];
  for (const el of document.querySelectorAll('[data-i18n]')) {
    const v = dict[el.dataset.i18n];
    if (v == null) { console.warn('[i18n] missing', lang, el.dataset.i18n); continue; }
    if (el.tagName === 'TITLE') continue;                     // the document title follows the station (main.js)
    el.textContent = v; changed.push(el);
  }
  for (const el of document.querySelectorAll('[data-i18n-attr]')) {
    for (const pair of el.dataset.i18nAttr.split(';')) {
      const [attr, key] = pair.split(':').map((s) => s.trim());
      if (attr && dict[key] != null) el.setAttribute(attr, dict[key]);
    }
  }
  root.lang = lang;
  for (const b of document.querySelectorAll('[data-lang]')) b.setAttribute('aria-pressed', String(b.dataset.lang === lang));
  return changed;
}

export async function setLang(code, { remember = false } = {}) {
  if (!LANGS.includes(code)) return;
  try { dict = await load(code); } catch (e) { console.warn('[i18n] cannot load', code, e); return; }
  lang = code;
  if (remember) {
    try { localStorage.setItem(STORE, code); } catch { /* private mode */ }
    const u = new URL(location.href);                       // a ?lang= in the address follows the choice
    if (u.searchParams.has('lang')) { u.searchParams.set('lang', code); history.replaceState(history.state, '', u); }
  }
  const changed = apply();
  for (const fn of listeners) fn(changed, lang);
}

// first run: before the text is revealed (the page waits for it), so the swap never shows as a shift
export async function initI18n() {
  await setLang(wanted());
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-lang]');
    if (b && b.dataset.lang !== lang) setLang(b.dataset.lang, { remember: true });
  });
}
