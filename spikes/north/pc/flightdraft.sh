#!/bin/bash
# The flight, every 30th frame + the last, as quick drafts (960x540, 16 spp) for the zone review (runs ON the PC):
#   flightdraft.sh rebuild   - stage5_fill (+ padsmooth, as the stations use it) -> slim -> hero piece -> stage5_slim
#   flightdraft.sh dress     - stage5_slim + every station's plan + the flight frames' plans (plans/plan_k<frame>.json)
#                              + the aged bridge -> stage5_dressed (one world for the stills, the hops and the flight)
#   flightdraft.sh draft     - render the drafts (SCENE=stage5_dressed by default if it exists)
#                              -> G:\Claude\кадри\Проліт\чернетка_vN\кадр_NNN.png
# Log out/site/flight.log.
cd /mnt/g/Claude/ff; LOG=out/site/flight.log; : > $LOG; touch out/site/.flight_t0   # frames older than this run never reach the draft folder
if [ "$1" = rebuild ]; then
  [ -f out/s5/stage5_slim_p4.blend ] || cp out/s5/stage5_slim.blend out/s5/stage5_slim_p4.blend
  SAVE5=1 ~/ff/blw -b out/s5/stage5_fill.blend -P slim.py < /dev/null >> $LOG 2>&1
  SAVE5=1 HERO_AT=205 ~/ff/blw -b out/s5/stage5_slim.blend -P heropiece.py < /dev/null >> $LOG 2>&1
fi
if [ "$1" = dress ]; then
  KEYS=$(ls out/site/plan_k*.json | sed 's/.*plan_k\([0-9]*\).json/\1/' | sort -n | paste -sd,)
  HOPS="summit>stones,stones>tower,tower>falls,falls>portal,portal>house,tower>summit,falls>summit,portal>summit,house>summit" HOP_CAMS_OUT=G:/Claude/ff/out/site/hop_cams.json HOP_CAMS=G:/Claude/ff/out/site/hop_cams.json \
  SAVE_ST=1 SFILL_SAVE=stage5_dressed ONLY=stones,tower,falls,portal,house FLIGHT_K=$KEYS PLAN=G:/Claude/ff/out/site/plan_{k}.json AGE=1.5 PROFILE=1 ~/ff/blw -b out/s5/stage5_slim.blend -P banksnow.py -P hopshots.py -P stationfill.py -P agebridge.py -P slim.py -- heavy=60000 target=30000 save=stage5_dressed < /dev/null >> $LOG 2>&1   # slim: the dressed world light enough for the GPU (2026-12-03)
fi
SCENE=${SCENE:-stage5_slim}; [ -z "$SCENE_SET" ] && [ -f out/s5/stage5_dressed.blend ] && SCENE=stage5_dressed
if [ "$1" = draft ] || [ "$1" = rebuild ] || [ "$1" = dress ]; then
  F=${FRAMES:-$(seq -s, 0 30 870),899}; K=$(echo $F | sed 's/\([0-9]*\)/k\1/g')   # FRAMES=180,210,...: only those (a targeted round)
  FLIGHT_CAM=1 ROUTE_FRAMES=$F PERF=tex2k,adaptive,nomb,cull,cullwide,nolamp,sub3 PROFILE=1 SKY=kloppenheim_06_puresky_4k GRADE_NOGLOW=1 CLEAN_SKY=.85 SKY_SOFT=0 RANGE_PULL=.45 RANGE_LOW=.28 RIDGE_K=.6 SUN_AZ=8 SAMPLES=16 RES=960x540 VISTA=-150.1,34.0,70,24,-9 SUMMIT_LENS=20 SUMMIT_PITCH=0 CLEAR_TO=-118.5,316.5,39.5 ~/ff/blw -b out/s5/$SCENE.blend -P ranges.py -P routeshots.py -P clearline.py -P lenshide.py -P light.py -- film $K < /dev/null >> $LOG 2>&1
  D="/mnt/g/Claude/кадри/Проліт"; n=1; while [ -e "$D/чернетка_v$n" ]; do n=$((n+1)); done; mkdir -p "$D/чернетка_v$n"
  for k in $(echo $K | tr , ' '); do [ out/light/film_$k.png -nt out/site/.flight_t0 ] && cp out/light/film_$k.png "$D/чернетка_v$n/кадр_$(printf %03d ${k#k}).png"; done
  echo "FLIGHT saved $D/чернетка_v$n" | tee -a $LOG
fi
grep -a "Traceback" -A4 $LOG | head; echo "FLIGHT $1 done" | tee -a $LOG
