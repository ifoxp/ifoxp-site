#!/bin/bash
# The 3 hops INTO the portal again (runs ON the PC), the final hops' settings: the portal now lies fallen all the way in
# (light.py portal_hold: the owner, 2026-12-05 - it assembles only at its station, C.portal.rise). The hops out of it stay.
cd /mnt/g/Claude/ff; M=out/site/.portalhops_t0; touch $M; : > out/site/hopblend_done.txt
export DRAFT=портал_впалий RES=1920x1080 SAMPLES=16 HOP_STEP=1 PASSES=1 T0=$M VOLSTEP_ALL=1 TRIM_FAR=1500
HOPS="summit>portal,house>portal" ./hopdraft.sh
VOL=1 HOPS="falls>portal" ./hopdraft.sh
echo "PORTALHOPS done: $(find out/light -name 'film_H.*-portal.*.png' -newer $M | wc -l) frames"
