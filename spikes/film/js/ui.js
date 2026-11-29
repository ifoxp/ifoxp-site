// Small UI behaviours: email copy, forge sparks on primary buttons, frost overlays (A3) for thaw words.
import { t } from './i18n.js';

// A3: the frost overlay repeats the word in the same box (::before content: attr(data-text)); again after a language switch
export function frost(el) { if (el.classList.contains('thaw')) el.dataset.text = el.textContent.trim(); }

export function initUI() {
  for (const el of document.querySelectorAll('.thaw')) frost(el);

  // A9: 4 sparks per primary button (decorative; CSS runs them on hover, pointer: fine only)
  for (const b of document.querySelectorAll('.btn.primary')) {
    [18, 38, 62, 80].forEach((x, s) => {
      const i = document.createElement('i');
      i.className = 'spark'; i.setAttribute('aria-hidden', 'true');
      i.style.cssText = `--s:${s};--sx:${x}%;--dx:${(s % 2 ? 1 : -1) * (3 + s * 2)}px`;
      b.append(i);
    });
  }

  // copy the email: two stacked labels cross-fade, so the button never resizes
  const status = document.getElementById('copy-status');
  document.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-copy]'); if (!b) return;
    let ok = true;
    try { await navigator.clipboard.writeText(b.dataset.copy); } catch { ok = false; }
    if (!ok) {   // no clipboard (http, old browser): select the address so Ctrl+C works
      const v = b.parentElement.querySelector('.v');
      if (v) { const r = document.createRange(); r.selectNodeContents(v); getSelection().removeAllRanges(); getSelection().addRange(r); }
      return;
    }
    b.dataset.copied = ''; status.textContent = t('house.copiedStatus');
    clearTimeout(b._t); b._t = setTimeout(() => { delete b.dataset.copied; status.textContent = ''; }, 1800);
  });
}
