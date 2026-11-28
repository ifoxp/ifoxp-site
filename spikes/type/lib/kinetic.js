// Kinetic type core, shared by every variant.
// - i18n: every text node lives under a key (data-i18n); one JSON file per language in i18n/.
//   The build bakes the default language into the HTML; the switch fetches the other file and swaps live.
// - Letters: [data-k] elements are split into .w (word) > .l (letter) spans; each letter gets its centre
//   (--cx/--cy, page px, unitless) once per layout. JS writes only the torch position (--px/--py) on :root;
//   CSS turns the distance into --k (0..1) with exp(), and every variant styles letters from --k.
// - With no pointer for a while the torch drifts on its own, so the page lives on phones and in thumbnails.
(() => {
  const root = document.documentElement;
  const base = root.dataset.base || './';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) root.classList.add('rm');

  const RUNES = {
    a: 'ᚨ', b: 'ᛒ', c: 'ᚲ', d: 'ᛞ', e: 'ᛖ', f: 'ᚠ', g: 'ᚷ', h: 'ᚺ', i: 'ᛁ', j: 'ᛃ', k: 'ᚲ', l: 'ᛚ', m: 'ᛗ',
    n: 'ᚾ', o: 'ᛟ', p: 'ᛈ', q: 'ᚲ', r: 'ᚱ', s: 'ᛊ', t: 'ᛏ', u: 'ᚢ', v: 'ᚹ', w: 'ᚹ', x: 'ᛉ', y: 'ᛃ', z: 'ᛉ',
    а: 'ᚨ', б: 'ᛒ', в: 'ᚹ', г: 'ᚷ', ґ: 'ᚷ', д: 'ᛞ', е: 'ᛖ', є: 'ᛖ', ж: 'ᛉ', з: 'ᛉ', и: 'ᛁ', і: 'ᛁ', ї: 'ᛁ',
    й: 'ᛃ', к: 'ᚲ', л: 'ᛚ', м: 'ᛗ', н: 'ᚾ', о: 'ᛟ', п: 'ᛈ', р: 'ᚱ', с: 'ᛊ', т: 'ᛏ', у: 'ᚢ', ф: 'ᚠ', х: 'ᚺ',
    ц: 'ᛊ', ч: 'ᚲ', ш: 'ᛊ', щ: 'ᛊ', ь: 'ᛇ', ю: 'ᛃ', я: 'ᛃ', "'": '᛫', '’': '᛫',
  };
  const rune = (ch) => RUNES[ch.toLowerCase()] || ch;

  const KT = (window.KT = { lang: root.lang || 'uk', rune, hooks: {}, frameFns: [] });
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } },
  };

  // ---------- letters ----------
  let letters = [];
  function split(el) {
    const text = el.textContent;
    el.setAttribute('aria-label', text);
    el.textContent = '';
    let i = 0;
    text.split(/(\s+)/).forEach((part) => {
      if (!part) return;
      if (/^\s+$/.test(part)) { el.append(' '); return; }
      const w = document.createElement('span');
      w.className = 'w';
      w.setAttribute('aria-hidden', 'true');
      for (const ch of part) {
        const l = document.createElement('span');
        l.className = 'l';
        l.textContent = ch;
        l.dataset.ch = ch;
        l.dataset.rune = rune(ch);
        l.style.setProperty('--i', i++);
        w.append(l);
      }
      el.append(w);
    });
    el.style.setProperty('--n', i);
  }
  function measure() {
    const sx = scrollX, sy = scrollY;
    letters = [...document.querySelectorAll('[data-k] .l')];
    // read all, then write all: one layout pass
    const rects = letters.map((l) => l.getBoundingClientRect());
    letters.forEach((l, i) => {
      const r = rects[i];
      l.style.setProperty('--cx', Math.round(r.left + r.width / 2 + sx));
      l.style.setProperty('--cy', Math.round(r.top + r.height / 2 + sy));
    });
    root.style.setProperty('--u', (Math.min(innerWidth, innerHeight) / 100).toFixed(2));
    // the torch's reach scales with the type: data-r em (default 1.3) of the element's font size
    document.querySelectorAll('[data-k]').forEach((el) => {
      const fs = parseFloat(getComputedStyle(el).fontSize);
      el.style.setProperty('--r', Math.max(110, Math.round(fs * (parseFloat(el.dataset.r) || 1.3))));
    });
  }
  KT.measure = measure;
  KT.splitAll = () => document.querySelectorAll('[data-k]').forEach(split);

  // ---------- i18n ----------
  const cache = {};
  async function dict(lang) {
    if (!cache[lang]) cache[lang] = fetch(`${base}i18n/${lang}.json`).then((r) => r.json());
    return cache[lang];
  }
  function apply(d) {
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const v = d[el.dataset.i18n];
      if (v == null) return;
      if ('rich' in el.dataset) rich(el, v); else el.textContent = v;
    });
    document.querySelectorAll('[data-i18n-attr]').forEach((el) => {
      el.dataset.i18nAttr.split(';').forEach((pair) => {
        const [attr, key] = pair.split(':');
        if (d[key] != null) el.setAttribute(attr.trim(), d[key]);
      });
    });
    root.lang = d['meta.lang'];
    document.title = d['meta.title'];
    KT.dict = d;
  }
  // "[label|ref]" in a string becomes <span class="kw" data-ref="ref">label</span> (no HTML is parsed)
  function rich(el, v) {
    el.textContent = '';
    v.split(/(\[[^\]|]+\|[\w-]+\])/).forEach((part) => {
      const m = part.match(/^\[([^\]|]+)\|([\w-]+)\]$/);
      if (!m) { if (part) el.append(part); return; }
      const k = document.createElement('span'); k.className = 'kw'; k.dataset.ref = m[2]; k.tabIndex = 0; k.textContent = m[1];
      el.append(k);
    });
  }
  KT.rich = rich;
  async function setLang(lang, animate = true) {
    if (lang === KT.lang && KT.dict) return;
    const d = await dict(lang).catch(() => null);
    if (!d) return;
    const swap = () => { apply(d); KT.splitAll(); measure(); };
    if (animate && !reduce && KT.hooks.swap) await KT.hooks.swap(swap);
    else swap();
    KT.lang = lang;
    store.set('kt-lang', lang);
    KT.hooks.afterSwap?.();
  }
  KT.setLang = setLang;

  // ---------- the torch ----------
  const t = { x: innerWidth * 0.3, y: innerHeight * 0.6, cx: 0, cy: 0, speed: 0, last: -1e9, idle: true };
  KT.torch = t;
  const onPoint = (x, y) => {
    t.speed = Math.min(1, Math.hypot(x - t.x, y - t.y) / 40);
    t.x = x; t.y = y; t.last = performance.now();
  };
  addEventListener('pointermove', (e) => onPoint(e.clientX, e.clientY), { passive: true });
  addEventListener('touchmove', (e) => onPoint(e.touches[0].clientX, e.touches[0].clientY), { passive: true });
  addEventListener('touchstart', (e) => onPoint(e.touches[0].clientX, e.touches[0].clientY), { passive: true });

  let raf = 0, t0 = performance.now();
  function tick(now) {
    const idleFor = now - t.last;
    t.idle = idleFor > 2600;
    if (t.idle && !reduce) {
      // a slow wandering path over the hero's text block
      // a page may set t.goal (a point to visit); otherwise a slow wandering path over the hero
      const s = (now - t0) / 1000;
      const tx = t.goal ? t.goal.x : innerWidth * (0.32 + 0.22 * Math.sin(s * 0.21) + 0.06 * Math.sin(s * 0.77));
      const ty = t.goal ? t.goal.y : innerHeight * (0.56 + 0.14 * Math.sin(s * 0.29 + 1.3));
      t.x += (tx - t.x) * 0.04; t.y += (ty - t.y) * 0.04;
    }
    t.speed *= 0.92;
    const torch = reduce ? 0 : t.idle ? 0.7 : 1;
    root.style.setProperty('--px', Math.round(t.x + scrollX));
    root.style.setProperty('--py', Math.round(t.y + scrollY));
    root.style.setProperty('--vx', `${Math.round(t.x)}px`);
    root.style.setProperty('--vy', `${Math.round(t.y)}px`);
    root.style.setProperty('--torch', torch);
    for (const fn of KT.frameFns) fn(now, t);
    raf = requestAnimationFrame(tick);
  }
  KT.onFrame = (fn) => KT.frameFns.push(fn);

  // ---------- controls ----------
  function wire() {
    document.querySelectorAll('[data-lang-switch]').forEach((b) =>
      b.addEventListener('click', () => setLang(KT.lang === 'uk' ? 'en' : 'uk')));
    document.querySelectorAll('[data-hide]').forEach((b) =>
      b.addEventListener('click', () => {
        const on = root.classList.toggle('clean');
        b.setAttribute('aria-pressed', String(on));
        const key = on ? 'ui.show' : 'ui.hide';
        b.dataset.i18n = key;
        if (KT.dict?.[key]) b.textContent = KT.dict[key];
      }));
    document.querySelectorAll('[data-copy]').forEach((b) =>
      b.addEventListener('click', async () => {
        const text = b.dataset.copy;
        try { await navigator.clipboard.writeText(text); }
        catch {
          const r = document.createRange(); r.selectNodeContents(b.previousElementSibling || b);
          getSelection().removeAllRanges(); getSelection().addRange(r);
        }
        const k = 'ui.copied'; const was = b.textContent;
        b.textContent = KT.dict?.[k] || '✓'; setTimeout(() => (b.textContent = was), 1400);
      }));
  }

  async function boot() {
    KT.splitAll();
    wire();
    KT.dict = await dict(KT.lang).catch(() => null);
    await document.fonts.ready;
    measure();
    root.classList.add('ready');
    KT.hooks.ready?.();
    const saved = store.get('kt-lang');
    if (saved && saved !== KT.lang) setLang(saved, false);
    requestAnimationFrame(tick);
  }
  let rt = 0;
  addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(measure, 120); });
  // the page's own scroll moves letters relative to the viewport; --px/--py are page coords, so nothing to do
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
