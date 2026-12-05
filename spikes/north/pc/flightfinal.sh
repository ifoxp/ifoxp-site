#!/bin/bash
# The FINAL flight (runs ON the PC, only on the owner's "так"): all 900 frames of the 30 s flight at 1920x1080 from the ONE
# dressed world (stage5_dressed) with the final hops' settings (TRIM_FAR, the coarse volume step everywhere, AGE). No passes:
# the flight is a cutscene. Blocks of 150 frames, a fresh Blender each (VRAM). ~900 x 40-70 s = ~10-17 h.
#   flightfinal.sh [samples=16] [fresh]   -> out/light/film_k<n>.png + G:\Claude\кадри\Проліт\фінал_<samples>\кадр_NNN.png
# Stoppable like the hops: hoppause.sh kills it, flightfinal.sh again resumes (light.py RESUME skips frames saved since the start).
cd /mnt/g/Claude/ff; S=${1:-16}; M=out/site/.flightfinal_t0; LOG=out/site/flightfinal.log
{ [ "$2" = fresh ] || [ ! -f $M ]; } && { touch $M; : > $LOG; echo "FLIGHTFINAL fresh start"; } || echo "FLIGHTFINAL resume"
D="/mnt/g/Claude/кадри/Проліт/фінал_$S"; mkdir -p "$D"
for a in $(seq 0 150 899); do
  b=$((a + 149)); [ $b -gt 899 ] && b=899; F=$(seq -s, $a $b); K=$(echo $F | sed 's/\([0-9]*\)/k\1/g')
  FLIGHT_CAM=1 ROUTE_FRAMES=$F RESUME=$M TRIM_FAR=1500 AGE=1.5 PERF=tex2k,adaptive,nomb,cull,cullwide,nolamp,sub3,volstep VOLSTEP=4 PROFILE=1 SKY=kloppenheim_06_puresky_4k GRADE_NOGLOW=1 CLEAN_SKY=.85 SKY_SOFT=0 RANGE_PULL=.45 RANGE_LOW=.28 RIDGE_K=.6 SUN_AZ=8 SAMPLES=$S RES=1920x1080 VISTA=-150.1,34.0,70,24,-9 SUMMIT_LENS=20 SUMMIT_PITCH=0 CLEAR_TO=-118.5,316.5,39.5 ~/ff/blw -b out/s5/stage5_dressed.blend -P ranges.py -P routeshots.py -P clearline.py -P lenshide.py -P light.py -- film $K < /dev/null >> $LOG 2>&1
  for k in ${K//,/ }; do [ out/light/film_$k.png -nt $M ] && cp -u out/light/film_$k.png "$D/кадр_$(printf %03d ${k#k}).png"; done
  echo "FLIGHTFINAL block $a-$b done $(date +%H:%M)" >> $LOG
done
grep -a "Traceback" -A4 $LOG | head; mv $M out/site/.flightfinal_last; echo "FLIGHTFINAL done: $(ls "$D" | wc -l) frames" | tee -a $LOG
