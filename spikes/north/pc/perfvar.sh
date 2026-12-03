#!/bin/bash
# What makes the dressed flight slow (runs ON the PC): the draft render of FRAMES (default 180,570) once per variant,
# each in its own Blender, with the time per frame (light.py's LIGHT line) and the GPU memory peak (nvidia-smi, 5 s).
#   perfvar.sh [variant ...]   variants: base novol nofar nofill tex1k notube (default: all but notube)
#   -> out/perf/<variant>.log, a table at the end of out/perf/summary.txt
cd /mnt/g/Claude/ff; mkdir -p out/perf; SUM=out/perf/summary.txt; F=${FRAMES:-180,570}; K=$(echo $F | sed 's/\([0-9]*\)/k\1/g')
VARS=${@:-base novol nofar nofill tex1k}; SMI=/usr/lib/wsl/lib/nvidia-smi
echo "== $(date +%F\ %H:%M) ${SCENE:-stage5_dressed} frames $F, ${RES:-960x540} ${SAMPLES:-16} spp" >> $SUM
for v in $VARS; do
  P=tex2k,adaptive,nomb,cull; X=""
  case $v in novol) X="NOVOL=1";; nofar) P=$P,nofar;; nofill) P=$P,nofill;; tex1k) P=${P/tex2k/tex1k};; nolamp) P=$P,nolamp;; wide) P=$P,nolamp,cullwide,sub3;; notube) X="NOTUBE=1";; esac
  LOG=out/perf/current.log; echo "TIME $(date +%H:%M:%S) run starts" > $LOG; t0=$(date +%s)   # one log for renderwatch.sh; kept per variant below
  ( while sleep 2; do $SMI --query-gpu=memory.used --format=csv,noheader,nounits; done ) > out/perf/$v.mem & MP=$!
  env $X FLIGHT_CAM=1 ROUTE_FRAMES=$F PERF=$P PROFILE=1 SKY=kloppenheim_06_puresky_4k GRADE_NOGLOW=1 CLEAN_SKY=.85 SKY_SOFT=0 RANGE_PULL=.45 RANGE_LOW=.28 RIDGE_K=.6 SUN_AZ=8 SAMPLES=${SAMPLES:-16} RES=${RES:-960x540} VISTA=-150.1,34.0,70,24,-9 SUMMIT_LENS=20 SUMMIT_PITCH=0 CLEAR_TO=-118.5,316.5,39.5 ~/ff/blw -b out/s5/${SCENE:-stage5_dressed}.blend -P ranges.py -P routeshots.py -P clearline.py -P lenshide.py -P light.py -- film $K $CYARGS < /dev/null >> $LOG 2>&1
  kill $MP; cp $LOG out/perf/${SCENE:-dressed}_$v.log; for k in ${K//,/ }; do cp out/light/film_$k.png out/perf/${k}_${SCENE:-dressed}_$v.png 2>/dev/null; done; peak=$(sort -n out/perf/$v.mem | tail -1)
  echo "$v: $(grep -a '^LIGHT' $LOG | awk '{print $3, $4 "s"}' | paste -sd' ') | VRAM peak ${peak} MiB | whole run $(( $(date +%s) - t0 )) s" | tee -a $SUM
done
echo "PERFVAR done" | tee -a $SUM
