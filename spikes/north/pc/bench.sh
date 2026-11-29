#!/bin/bash
# render economy bench: three flight frames, Full HD 24 spp, a variant per run; GPU sampled every 30 s
cd /mnt/g/Claude/ff; mkdir -p out/bench; V=$1; shift
(while true; do echo "$(date +%T) $(/usr/lib/wsl/lib/nvidia-smi --query-gpu=utilization.gpu,utilization.memory,memory.used,power.draw,clocks.sm,clocks.mem,clocks_event_reasons.active --format=csv,noheader)"; sleep 30; done) > out/bench/$V.gpu &
GP=$!
T0=$(date +%s)
env "$@" MEMLOG=20 FLIGHT_CAM=1 ROUTE_FRAMES=120,675,885 GRADE_NOGLOW=1 CLEAN_SKY=.85 SKY_SOFT=0 RANGE_PULL=.45 RANGE_LOW=.28 RIDGE_K=.6 SUN_AZ=8 SAMPLES=24 RES=1920x1080 VISTA=-150.1,34.0,70,24,-9 SUMMIT_LENS=20 SUMMIT_PITCH=0 CLEAR_TO=-118.5,316.5,39.5 ~/ff/blw -b out/s5/${BLEND:-stage5_fill}.blend -P ranges.py -P routeshots.py -P clearline.py -P lenshide.py -P light.py -- film k120,k675,k885 < /dev/null > out/bench/$V.log 2>&1
kill $GP
echo "BENCH $V total $(( $(date +%s) - T0 )) s"; grep -E "LIGHT|PERF|Traceback" out/bench/$V.log; grep MEM out/bench/$V.log | tail -3; echo "gpu samples (time util mem power):"; cat out/bench/$V.gpu
for k in k120 k675 k885; do cp out/light/film_$k.png out/bench/${V}_$k.png; done
