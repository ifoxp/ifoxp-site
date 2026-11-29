# Languages

Every visible string on the film page has a key. The page reads `i18n/<code>.json` and swaps the strings in place
(no reload). The Ukrainian text inside `index.html` is only the no-JS fallback: the JSON files are the source of truth.

- Text: `<h2 data-i18n="stones.title">…</h2>` — the element holds only that text (wrap mixed text in a `<span>`).
- Attributes: `data-i18n-attr="aria-label:hot.stones.aria; title:house.pdfSoon"`.
- Non-breaking spaces (numbers like `4 год → 2 хв`) are written as ` `.
- Choice: `?lang=en` in the address, else the visitor's last choice (localStorage `ifoxp-lang`), else `<html lang>`.

## Add a language (example: Polish, `pl`)

1. Copy `en.json` to `pl.json` and translate every value. Keep every key; a missing key shows the key itself and
   logs `[i18n] missing` in the console.
2. In `js/i18n.js` add the code: `export const LANGS = ['uk', 'en', 'pl'];`
3. In `index.html`, inside `<div class="lang">`, add a button:
   `<button type="button" data-lang="pl" lang="pl" aria-label="Polski" aria-pressed="false">POL</button>`
4. Check: open `?lang=pl&dev` — the console must show no `[i18n] missing` and no `[layout-shift]` lines.

Check that two files have the same keys:

```
python3 -c "import json,sys;a,b=(set(json.load(open(f))) for f in sys.argv[1:]);print(a^b or 'same keys')" i18n/uk.json i18n/pl.json
```
