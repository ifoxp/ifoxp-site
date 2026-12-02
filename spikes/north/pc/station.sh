#!/bin/bash
# One station, one command (runs ON the PC, in /mnt/g/Claude/ff):
#   station.sh <station> check   - plan found? items landed? (~2 min, no render)
#   station.sh <station> dress   - dress it and save the light scene out/site/st_<station>.blend (no render)
#   station.sh <station> draft   - render st_<station>.blend at 960x540, 16 spp (~1-2 min) -> кадри/<Folder>/..._чернетка_vN.png
#   station.sh <station> final   - render it at 1920x1080, 32 spp -> кадри/<Folder>/..._vN.png
#   station.sh <station> redo    - dress + draft (the usual round after a plan change)
# Stations: stones tower falls portal house. Log: out/site/st_<station>.log (watch it with renderwatch.sh).
cd /mnt/g/Claude/ff
K=$1; MODE=$2; LOG=out/site/st_$K.log
declare -A SHOT=([house]=hut); declare -A DIR=([stones]=Руни [tower]=Вежа [falls]=Водоспад [portal]=Портал [house]=Хата); declare -A UA=([stones]=руни [tower]=вежа [falls]=водоспад [portal]=портал [house]=хата)
S=${SHOT[$K]:-$K}
LOOK="SKY=kloppenheim_06_puresky_4k GRADE_NOGLOW=1 CLEAN_SKY=.85 SKY_SOFT=0 RANGE_PULL=.45 RANGE_LOW=.28 RIDGE_K=.6 SUN_AZ=8 PROFILE=1 AGE=1.5"
PERF="PERF=tex2k,adaptive,nomb,cull"; [ $K = falls ] && PERF="PERF=tex2k,adaptive,nomb,cull,volstep VOLSTEP=4"   # the falls spray hung a render once without it
LOOK="$LOOK $PERF"
FILL="ONLY=$K PLAN=G:/Claude/ff/out/site/plan_{k}.json"
AGE=""; case $K in stones|tower) AGE="-P agebridge.py";; esac
dress() { env $LOOK $FILL $1 ~/ff/blw -b out/s5/stage5_fill.blend -P ranges.py -P stationfill.py $AGE ${2:-} < /dev/null >> $LOG 2>&1; }
render() {
  env $LOOK RES=$1 SAMPLES=$2 ~/ff/blw -b out/site/st_$K.blend -P siteshots.py -P light.py -- film $S < /dev/null >> $LOG 2>&1
  D="/mnt/g/Claude/кадри/${DIR[$K]}"; mkdir -p "$D"; n=1; while [ -e "$D/${UA[$K]}_$3_v$n.png" ]; do n=$((n+1)); done
  cp out/light/film_$S.png "$D/${UA[$K]}_$3_v$n.png" && echo "STATION saved $D/${UA[$K]}_$3_v$n.png" | tee -a $LOG
}
: > $LOG
case $MODE in
  check) dress SFILL_CHECK=1; grep -a "^CHECK\|Traceback" $LOG;;
  dress) dress "" "-P stslim.py";;
  draft) render 960x540 16 чернетка;;
  final) render 1920x1080 32 прикрашання;;
  redo)  dress "" "-P stslim.py" && render 960x540 16 чернетка;;
esac
grep -a "Traceback" -A4 $LOG | head; echo "STATION $K $MODE done" | tee -a $LOG
