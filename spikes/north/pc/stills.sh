#!/bin/bash
# The five station stills from the ONE dressed world (stage5_dressed) with the site passes (runs ON the PC):
#   stills.sh draft|final [shots]   -> out/light/film_<shot>.png + out/passes/film_<shot>.exr
#   -> G:\Claude\кадри\Станції\<shot>_<чернетка|фінал>_vN.png
cd /mnt/g/Claude/ff; LOG=out/site/stills.log; : > $LOG; touch out/site/.stills_t0
case $1 in final) R=1920x1080; SPP=32; TAG=фінал;; *) R=960x540; SPP=16; TAG=чернетка;; esac
SH=${2:-stones,tower,falls,portal,hut}
run() { TRIM_FAR=1500 PASSES=1 PERF=tex2k,adaptive,nomb,cull,cullwide,nolamp,sub3$2 PROFILE=1 SKY=kloppenheim_06_puresky_4k GRADE_NOGLOW=1 CLEAN_SKY=.85 SKY_SOFT=0 RANGE_PULL=.45 RANGE_LOW=.28 RIDGE_K=.6 SUN_AZ=8 AGE=1.5 SAMPLES=$SPP RES=$R ~/ff/blw -b out/s5/stage5_dressed.blend -P ranges.py -P siteshots.py -P light.py -- film $1 < /dev/null >> $LOG 2>&1; }
REST=$(echo ,$SH, | sed 's/,falls,/,/; s/^,//; s/,$//'); [ -n "$REST" ] && run $REST          # the falls alone with the coarse volume step (its spray hung a render once);
[[ ,$SH, == *,falls,* ]] && VOLSTEP=4 run falls ,volstep                        # on the others it thickened the haze (stones v3 vs the approved v14)
D="/mnt/g/Claude/кадри/Станції"; mkdir -p "$D"
for s in ${SH//,/ }; do [ out/light/film_$s.png -nt out/site/.stills_t0 ] || continue; n=1; while [ -e "$D/${s}_${TAG}_v$n.png" ]; do n=$((n+1)); done; cp out/light/film_$s.png "$D/${s}_${TAG}_v$n.png"; done
grep -a "Traceback" -A4 $LOG | head; echo "STILLS $1 done" | tee -a $LOG
