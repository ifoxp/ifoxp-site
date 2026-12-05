#!/bin/bash
# The hop frames that see the portal again, with it fallen (runs ON the PC; the owner, 2026-12-05: it lies fallen until
# the visitor arrives, assembles at its station - C.portal.rise - and falls apart behind a hop leaving it). The frames come
# from portalsees.py (out/site/portalsees.json), 3 more each side, a frame's mid-hop twin (~) with it; the final hops' settings.
#   portalfix.sh [list]  -> prints the shots and stops;   portalfix.sh  -> renders them, then hopblend, then G:\Claude\кадри\Переходи\портал_впалий
cd /mnt/g/Claude/ff; M=out/site/.portalfix_t0
SH=$(python3 - <<'PY'
import json
seen = json.load(open('out/site/portalsees.json')); n = json.load(open('out/site/site.json'))['hops']
out = []
for hop, fs in seen.items():
    ks = sorted({int(f.rstrip('~')) for f, _ in fs}); N = n[hop.replace('-', '>')]
    if hop.endswith('-portal') or hop.startswith('portal-'): ks = range(N)      # by the portal: the whole hop (its light on the land round it)
    want = sorted({k for k0 in ks for k in range(max(0, k0 - 3), min(N, k0 + 4))})
    out += [f'H.{hop}.{k:03d}{t}' for k in want for t in ('', '~')]
print(','.join(out))
PY
)
for hop in house-portal falls-portal portal-house portal-falls; do echo ",$SH," | grep -q "H.$hop." || SH="$SH,$(python3 -c "import json;N=json.load(open('out/site/site.json'))['hops']['${hop/-/>}'];print(','.join(f'H.$hop.{k:03d}{t}' for k in range(N) for t in ('','~')))")"; done
HOPS_ALL=$(echo "$SH" | tr , "\n" | sed 's/^H\.\([a-z]*\)-\([a-z]*\)\..*/\1>\2/' | sort -u | paste -sd,)
echo "PORTALFIX $(echo "$SH" | tr , "\n" | grep -vc '~$') frames (+ twins) in $HOPS_ALL"
[ "$1" = list ] && { echo "$SH" | tr , "\n" | sed 's/\.[0-9~]*$//' | sort | uniq -c; exit; }
touch $M; : > out/site/hopblend_done.txt
export DRAFT=портал_впалий RES=1920x1080 SAMPLES=16 HOP_STEP=1 PASSES=1 T0=$M VOLSTEP_ALL=1 TRIM_FAR=1500
FALLS=$(echo $HOPS_ALL | tr , "\n" | grep falls | paste -sd,); REST=$(echo $HOPS_ALL | tr , "\n" | grep -v falls | paste -sd,)
SEL_OF() { echo "$SH" | tr , "\n" | grep -E "^H\.($(echo $1 | tr , "\n" | tr '>' - | paste -sd'|'))\." | paste -sd,; }
[ -n "$REST" ] && SEL=$(SEL_OF $REST) HOPS=$REST ./hopdraft.sh
[ -n "$FALLS" ] && VOL=1 SEL=$(SEL_OF $FALLS) HOPS=$FALLS ./hopdraft.sh
mv $M out/site/.portalfix_last; echo "PORTALFIX done: $(find out/light -name 'film_H.*.png' -newer out/site/.portalfix_last 2>/dev/null | wc -l) new since"
