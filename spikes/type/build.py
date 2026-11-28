#!/usr/bin/env python3
"""Bake a design round: src/<round>/<variant>.html + i18n/<lang>.json -> dist/<round>/<variant>.html.

Every element with data-i18n="key" and no content gets the default language's text; {{key}} anywhere is
replaced too. The other languages stay as JSON and are fetched by lib/kinetic.js when the visitor switches.
Usage: build.py v1 [lang]
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAME = HERE.parent / 'site' / 'f900.jpg'


def bake(src: str, d: dict) -> str:
    def text(key):
        if key not in d:
            raise SystemExit(f'missing key: {key}')
        return html.escape(d[key], quote=True)

    src = re.sub(r'\{\{([\w.]+)\}\}', lambda m: text(m[1]), src)
    def fill(m):
        t = text(m[3])
        if 'data-rich' in m[1]:  # "[label|ref]" -> a keyword span, same as lib/kinetic.js does at runtime
            t = re.sub(r'\[([^\]|]+)\|([\w-]+)\]', r'<span class="kw" data-ref="\2" tabindex="0">\1</span>', t)
        return m[1] + t + m[4]

    leaf = re.compile(r'(<(\w+)\b[^>]*\bdata-i18n="([\w.]+)"[^>]*>)(</\2>)')
    src = leaf.sub(fill, src)
    return src.replace('lang="uk"', f'lang="{d["meta.lang"]}"', 1)


def main():
    rnd = sys.argv[1] if len(sys.argv) > 1 else 'v1'
    lang = sys.argv[2] if len(sys.argv) > 2 else 'uk'
    d = json.loads((HERE / 'i18n' / f'{lang}.json').read_text())
    # every language must carry every key of the default one
    for f in sorted((HERE / 'i18n').glob('*.json')):
        missing = set(d) - set(json.loads(f.read_text()))
        if missing:
            print(f'warning: {f.name} lacks {sorted(missing)}')
    out = HERE / 'dist' / rnd
    out.mkdir(parents=True, exist_ok=True)
    for f in sorted((HERE / 'src' / rnd).glob('*.html')):
        if f.name.startswith('_'):
            continue
        # <!--include:_part.html--> pulls in a shared fragment from the same round folder
        src = re.sub(r'<!--include:([\w.-]+)-->', lambda m: (f.parent / m[1]).read_text(), f.read_text())
        (out / f.name).write_text(bake(src, d))
        print('baked', out / f.name)
    # each round freezes its own copy of the code, texts and frame, so older rounds keep working as they were
    for sub in ('lib', 'i18n', 'depth'):
        if (HERE / sub).exists():
            shutil.copytree(HERE / sub, out / sub, dirs_exist_ok=True)
    shutil.copy2(FRAME, out / 'f900.jpg')


if __name__ == '__main__':
    main()
