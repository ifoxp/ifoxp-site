#!/bin/bash
# Hop drafts with the stations looks and the site passes (runs ON the PC): HOPS=stones>tower HOP_STEP=4 ./hopdraft.sh
cd /mnt/g/Claude/ff; LOG=out/site/hops${VOL:+_falls}.log; : > $LOG; touch out/site/.hops_t0${VOL}
H=${HOPS:-stones>tower}; [ -n "$SEL" ] || SEL=$(echo $H | tr , "\n" | sed "s/\(.*\)>\(.*\)/H.\1-\2.*/" | paste -sd,)
HOPS=$H HOP_STEP=${HOP_STEP:-4} PASSES=${PASSES:-1} PERF=tex2k,adaptive,nomb,cull,cullwide,nolamp,sub3${VOL:+,volstep}${VOLSTEP_ALL:+,volstep} VOLSTEP=4 PROFILE=1 SKY=kloppenheim_06_puresky_4k GRADE_NOGLOW=1 CLEAN_SKY=.85 SKY_SOFT=0 RANGE_PULL=.45 RANGE_LOW=.28 RIDGE_K=.6 SUN_AZ=8 SAMPLES=${SAMPLES:-16} RES=${RES:-960x540} VISTA=-150.1,34.0,70,24,-9 SUMMIT_LENS=20 SUMMIT_PITCH=0 AGE=1.5 ~/ff/blw -b out/s5/stage5_dressed.blend -P ranges.py -P hopshots.py -P light.py -- film $SEL < /dev/null >> $LOG 2>&1
~/ff/blw -b --factory-startup -P hopblend.py -- out/light out/site/site.json < /dev/null 2>&1 | grep -a "HOPBLEND\|Error" >> $LOG   # the far rings' dissolve at mid-hop
D="/mnt/g/Claude/кадри/Переходи/${DRAFT:-чернетка}"; mkdir -p "$D"                       # for review: G:\Claude\кадри\Переходи\<draft>\<from>-<to>_<frame>.png
for f in out/light/film_H.*.png; do [ "$f" -nt ${T0:-out/site/.hops_t0${VOL}} ] && n=${f#out/light/film_H.} && cp "$f" "$D/${n%.*}.png"; done
grep -a "Traceback" -A4 $LOG | head; echo "HOPDRAFT done" | tee -a $LOG
