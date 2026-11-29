#!/bin/bash
# a review round: refill (corridor), slim, the flight camera (height bands, roll), every 30th frame
cd /mnt/g/Claude/ff; V=$1
if [ -n "$REBUILD_RIVER" ]; then                                             # the banks (from above the bridge), feeding the tunnel and the rest
  SAVE5=1 RB_FROM=${RB_FROM:-30} ~/ff/blw -b out/s5/stage5_falls.blend -P riverbanks.py < /dev/null 2>&1 | grep -E "RIVER (run|placed|saved)|Traceback"; REBUILD_TUNNEL=1
fi
if [ -n "$REBUILD_TUNNEL" ]; then                                            # the tunnel and the river after it (they feed stage5_flow)
  SAVE5=1 ~/ff/blw -b out/s5/stage5_river.blend -P tunnel.py < /dev/null 2>&1 | grep -E "TUNNEL (spur|placed|saved)|Traceback"
  SAVE5=1 ~/ff/blw -b out/s5/stage5_zones.blend -P riverflow.py < /dev/null 2>&1 | grep -E "RIVERFLOW (surface|saved)|Traceback"
fi
SAVE5=1 VISTA=-150.1,34.0,70,24,-9 ~/ff/blw -b out/s5/stage5_flow.blend -P vistafill.py < /dev/null > out/fill/$V.log 2>&1; grep -E "FILL (placed|keeps)|Traceback" out/fill/$V.log
SAVE5=1 ~/ff/blw -b out/s5/stage5_fill.blend -P brokenwood.py < /dev/null > out/fill/${V}_broken.log 2>&1; grep -E "BROKEN (placed|[0-9]+ cand|build)|Traceback" out/fill/${V}_broken.log; grep -A5 Traceback out/fill/${V}_broken.log | head -8
SAVE5=1 AREA_FRAMES=${AREA_FRAMES:-240-330,780-840} ~/ff/blw -b out/s5/stage5_fill.blend -P areafill.py < /dev/null > out/fill/${V}_area.log 2>&1; grep -E "AREA|Traceback" out/fill/${V}_area.log; grep -A5 Traceback out/fill/${V}_area.log | head -8
SAVE5=1 ~/ff/blw -b out/s5/stage5_fill.blend -P slim.py < /dev/null 2>&1 | grep -E "SLIM|Traceback"
STRAIGHT=${STRAIGHT:-110-205} CLEAR="40-110:1.8-2.8,110-240:2.0-3.2" ~/ff/blw -b out/s5/stage5_slim.blend -P ranges.py -P flightcam.py < /dev/null 2>&1 | grep -E "FLIGHTCAM|Traceback"
SAVE5=1 HERO_AT=205 ~/ff/blw -b out/s5/stage5_slim.blend -P heropiece.py < /dev/null 2>&1 | grep -E "HERO|Traceback"
bash every30.sh $V
