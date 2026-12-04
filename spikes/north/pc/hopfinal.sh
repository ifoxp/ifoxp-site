#!/bin/bash
# The FINAL hops (runs ON the PC, only on the owner's "так"): every frame of all 18 hops at 1920x1080 with the site
# passes. Both directions are rendered: the world moves along a hop (light.py: frame 114 + i - the rapids flow), so
# B>A is not A>B played backwards (the water would run uphill). 16 samples: on 1:1 crops 32 was barely different, 25 % slower.
# ~660 frames (site.json hops, 25-49 each) + ~190 mid-hop twins on the summit hops (hopblend.py: a quarter of a long hop) at ~55-65 s = ~13-15 h.
#   hopfinal.sh [samples=16]   -> G:\Claude\кадри\Переходи\фінал_<samples>\<a>-<b>.<iii>.png + out/passes/film_H.*.exr
# Stoppable: hoppause.sh kills it (the owner plays on the PC), hopfinal.sh again resumes - the frames saved since the final began
# are skipped (light.py RESUME), the twins already dissolved too (out/site/hopblend_done.txt). "hopfinal.sh 16 fresh" starts over.
cd /mnt/g/Claude/ff; S=${1:-16}; M=out/site/.hopfinal_t0
{ [ "$2" = fresh ] || [ ! -f $M ]; } && { touch $M; : > out/site/hopblend_done.txt; echo "HOPFINAL fresh start"; } || echo "HOPFINAL resume"
export DRAFT=фінал_$S RES=1920x1080 SAMPLES=$S HOP_STEP=1 PASSES=1 RESUME=$M T0=$M VOLSTEP_ALL=1 TRIM_FAR=1500   # far cover past 1.5 km off (specks over the ranges); the coarse volume step on every hop (tower>summit 417 -> 177 s a frame, mean diff 0.6/255)
HOPS="summit>stones,stones>summit,stones>tower,tower>stones,portal>house,house>portal,tower>summit,summit>tower,portal>summit,summit>portal,house>summit,summit>house" ./hopdraft.sh
VOL=1 HOPS="tower>falls,falls>tower,falls>portal,portal>falls,falls>summit,summit>falls" ./hopdraft.sh   # the falls spray: the coarse volume step
mv $M out/site/.hopfinal_last; echo "HOPFINAL done: $(ls "/mnt/g/Claude/кадри/Переходи/фінал_$S" | wc -l) frames"
