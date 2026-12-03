#!/bin/bash
# review stills: every 30th frame of the flight + the last, Full HD, the film's final look, render economy on
cd /mnt/g/Claude/ff; V=${1:-p1}; mkdir -p out/every30/$V
F=$(seq -s, 0 30 870),899; K=$(echo $F | sed 's/\([0-9]*\)/k\1/g')
(while true; do echo "$(date +%T) $(/usr/lib/wsl/lib/nvidia-smi --query-gpu=utilization.gpu,memory.used,power.draw --format=csv,noheader)"; sleep 30; done) > out/every30/$V/gpu.log &
GP=$!
mkdir -p "/mnt/g/Claude/кадри/проліт_кожен_30_$V"; ST=$(date "+%Y-%m-%d %H:%M:%S")
(while true; do for f in $(find out/light -name "film_k*.png" -newermt "$ST"); do cp -u "$f" "/mnt/g/Claude/кадри/проліт_кожен_30_$V/кадр_$(basename $f .png | sed s/film_k//).png"; done; sleep 30; done) &
CP=$!
FLIGHT_CAM=1 ROUTE_FRAMES=$F PERF=tex2k,adaptive,nomb,cull,cullwide,nolamp,sub3 SKY=kloppenheim_06_puresky_4k GRADE_NOGLOW=1 CLEAN_SKY=.85 SKY_SOFT=0 RANGE_PULL=.45 RANGE_LOW=.28 RIDGE_K=.6 SUN_AZ=8 SAMPLES=24 RES=1920x1080 VISTA=-150.1,34.0,70,24,-9 SUMMIT_LENS=20 SUMMIT_PITCH=0 CLEAR_TO=-118.5,316.5,39.5 ~/ff/blw -b out/s5/stage5_slim.blend -P ranges.py -P routeshots.py -P clearline.py -P lenshide.py -P light.py -- film $K < /dev/null > out/every30/$V/render.log 2>&1
kill $GP $CP
grep -E "LIGHT|Traceback" out/every30/$V/render.log | awk '{s+=$4} END {print "EVERY30 frames", NR, "total", s, "s"}'
grep -E "Traceback" -A5 out/every30/$V/render.log | head
L=""; for k in $(echo $K | tr , ' '); do cp out/light/film_$k.png out/every30/$V/$k.png; L="$L G:/Claude/ff/out/every30/$V/$k.png"; done
~/ff/blw -b -P tojpg.py -- G:/Claude/ff/out/every30/$V $L < /dev/null > /dev/null 2>&1
A=$(echo $L | cut -d' ' -f1-16); B=$(echo $L | cut -d' ' -f17-)
~/ff/blw -b -P tile.py -- G:/Claude/ff/out/every30/$V/sheet1.jpg 4 640 360 $A < /dev/null > /dev/null 2>&1
~/ff/blw -b -P tile.py -- G:/Claude/ff/out/every30/$V/sheet2.jpg 4 640 360 $B < /dev/null > /dev/null 2>&1
mkdir -p "/mnt/g/Claude/кадри/проліт_кожен_30_$V"; cp out/every30/$V/k*.jpg "/mnt/g/Claude/кадри/проліт_кожен_30_$V/"
echo EVERY30 DONE
