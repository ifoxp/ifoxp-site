#!/bin/bash
# a review round: refill (corridor), slim, the flight camera (height bands, roll), every 30th frame
cd /mnt/g/Claude/ff; V=$1
SAVE5=1 VISTA=-150.1,34.0,70,24,-9 ~/ff/blw -b out/s5/stage5_flow.blend -P vistafill.py < /dev/null > out/fill/$V.log 2>&1; grep -E "FILL (placed|keeps)|Traceback" out/fill/$V.log
SAVE5=1 ~/ff/blw -b out/s5/stage5_fill.blend -P brokenwood.py < /dev/null > out/fill/${V}_broken.log 2>&1; grep -E "BROKEN (placed|[0-9]+ cand|build)|Traceback" out/fill/${V}_broken.log; grep -A5 Traceback out/fill/${V}_broken.log | head -8
SAVE5=1 ~/ff/blw -b out/s5/stage5_fill.blend -P slim.py < /dev/null 2>&1 | grep -E "SLIM|Traceback"
CLEAR="40-110:1.8-2.8,110-240:2.0-3.2" ~/ff/blw -b out/s5/stage5_slim.blend -P ranges.py -P flightcam.py < /dev/null 2>&1 | grep -E "FLIGHTCAM|Traceback"
bash every30.sh $V
