#!/bin/bash
# A station's clips from the ONE dressed world (runs ON the PC), the stills' settings, the station's own look:
#   clips.sh <clip script> '<shots>' [draft|final]     e.g. clips.sh portalclip.py 'C.portal.rise.*,C.portal.enter.*' draft
#   -> out/light/film_C.<station>.<clip>.<iii>.png + G:\Claude\кадри\Кліпи\<clip script>_<чернетка|фінал>_vN\
# draft: 960x540 8 spp (RISE_STEP=6 by default: every 6th frame of the rise); final: 1920x1080 16 spp, every frame.
cd /mnt/g/Claude/ff; LOG=out/site/clips.log; : > $LOG; touch out/site/.clips_t0
case $3 in final) R=1920x1080; SPP=16; TAG=фінал; RS=${RISE_STEP:-1};; *) R=960x540; SPP=8; TAG=чернетка; RS=${RISE_STEP:-6};; esac
RISE_STEP=$RS TRIM_FAR=1500 AGE=1.5 PERF=tex2k,adaptive,nomb,cull,cullwide,nolamp,sub3,volstep VOLSTEP=4 PROFILE=1 SKY=kloppenheim_06_puresky_4k GRADE_NOGLOW=1 CLEAN_SKY=.85 SKY_SOFT=0 RANGE_PULL=.45 RANGE_LOW=.28 RIDGE_K=.6 SUN_AZ=8 SAMPLES=$SPP RES=$R ~/ff/blw -b out/s5/stage5_dressed.blend -P ranges.py -P siteshots.py -P $1 -P light.py -- film "$2" < /dev/null >> $LOG 2>&1
D="/mnt/g/Claude/кадри/Кліпи"; n=1; while [ -e "$D/${1%.py}_${TAG}_v$n" ]; do n=$((n+1)); done; D="$D/${1%.py}_${TAG}_v$n"; mkdir -p "$D"
for f in out/light/film_C.*.png; do [ "$f" -nt out/site/.clips_t0 ] && cp "$f" "$D/${f#out/light/film_C.}"; done
grep -a "Traceback" -A6 $LOG | head -20; echo "CLIPS $1 $3 done -> $D ($(ls "$D" | wc -l) frames)" | tee -a $LOG
