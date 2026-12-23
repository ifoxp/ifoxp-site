#!/usr/bin/env bash
# The stability check: adds a fake 40th project and a fake 4th group to copies of the data, and compares every
# project's place, parcel, settlement site and settlement plan with the real data. Prints the differences (none = OK).
set -euo pipefail
WT=/home/ifoxp/my-projects/ifoxp-site; P=$WT/spikes/portal; tmp=$(mktemp -d)
rm -rf "$P/data-test40" "$P/data-test4g"; cp -r "$P/data" "$P/data-test40"; cp -r "$P/data" "$P/data-test4g"
python3 - "$P" <<'PY'
import json, copy, sys
P = sys.argv[1]
for lang in ['uk', 'en']:
    d = json.load(open(f'{P}/data-test40/index.{lang}.json'))
    q = copy.deepcopy([x for x in d['projects'] if x['group'] == 'systems' and x['tier'] == 'B'][0])
    q.update(id='zz-test-fortieth', title='Тестовий сороковий' if lang == 'uk' else 'Test fortieth', rank=20.5); d['projects'].append(q)
    json.dump(d, open(f'{P}/data-test40/index.{lang}.json', 'w'), ensure_ascii=False)
    d = json.load(open(f'{P}/data-test4g/index.{lang}.json'))
    d['groups'].append({'id': 'labs', 'title': 'Лабораторія' if lang == 'uk' else 'Lab', 'line': 'Тестова група' if lang == 'uk' else 'A test group', 'terrain': 'archipelago'})
    for i, s in enumerate([x for x in d['projects'] if x['tier'] in ('B', 'C')][:4]):
        q = copy.deepcopy(s); q.update(id=f'lab-{i}', group='labs', title=('Лаб-проєкт ' if lang == 'uk' else 'Lab project ') + str(i + 1), rank=100 + i); d['projects'].append(q)
    json.dump(d, open(f'{P}/data-test4g/index.{lang}.json', 'w'), ensure_ascii=False)
PY
"$(dirname "$0")/check.sh" "$tmp/runs.json" '?gl=0' '?gl=0&data=data-test40' '?gl=0&data=data-test4g'
rm -rf "$P/data-test40" "$P/data-test4g"
python3 - "$tmp/runs.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); ks = list(d); base = d[ks[0]]['projects']; bad = 0
for k in ks[1:]:
    o = d[k]['projects']
    for f in ['pos', 'parcel', 'site', 'town']:
        diff = [i for i in base if base[i][f] != o[i][f]]
        if diff: bad += 1; print(f'{k}: {f} differs for {", ".join(diff)}')
    new = {i: o[i] for i in o if i not in base}
    print(f'{k}: {len(base)} projects identical in place/parcel/site/town' if not bad else '', '; new:', ', '.join(f"{i} at {v['pos'][:2]} (parcel {v['parcel'] and v['parcel'].split(':')[0]} cells, site {'yes' if v['site'] else 'no'})" for i, v in new.items()), '; errors:', d[k]['errors'] or 'none')
sys.exit(1 if bad else 0)
PY
