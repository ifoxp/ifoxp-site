# STATUS — ifoxp.top «Midgard film» site

Read this first in every new session. Keep it short and current; update it before asking the owner to /clear.

## Where things are
- Repo worktree: `/home/ifoxp/my-projects/ifoxp-site-fox`, branch `site-fire-fox` (main checkout `../ifoxp-site` is another agent's 3D-islands branch — do not touch).
- Scene scripts: `spikes/north/` — `lib.py` (noise, materials, `use_gpu`, `append_objects`, `snow_on_materials`, land/water materials), `blockout.py` (the whole world + camera route + stations + modes: `map|hero|intro|hops|encode|all|keys|check|art`; `art` = current art pass; `FILM=1` renders clips).
- Approved blockout page (route, 6 stations, review mode): https://claude.ai/artifact/4ECzFUuRxgGqc9Ur8Msp36 (source `spikes/blockout/`).
- Current art look (critic 4/10): https://claude.ai/artifact/JAVBQiJ5LY85day6ZoJo4m
- Dressing kit: `spikes/north/kit.py` (variant, rock_look, snowcap, drift, stage, aim, sheet) + one script per asset (`boulder.py -- sheet <seed>` / `one <seed>`). Critic brief: `spikes/north/BRIEF.md`.
- Snowy boulders (critic 7/10 after 5 rounds, shown to owner 2026-11-25, owner: «ок, давай далі»): https://claude.ai/artifact/XARVvmhqWosgeYJkjSiE4c
- GoW reference photos: `/home/ifoxp/my-projects/ifoxp-site/AllInfoProjects/gow/` (private, never commit/publish). Downscaled PNGs were made on the PC in `~/gow/out`.

## The PC (all rendering)
- ssh `pc-render`; work dir `~/ff` (copy scripts there with scp); assets `~/ff/models/<asset>/` (Poly Haven .blend via `~/ff/models/get.py <asset...>`; `RES=2k` → `<asset>_2k/`, used for near-camera props), textures `~/ff/tex`, HDRIs `~/ff/hdri`, real elevation tiles `~/ff/dem`.
- Run Blender via `~/ff/bl` (wrapper: OpenGL through D3D12 → RTX 5070). Cycles uses CUDA (`use_gpu()` in lib.py; OptiX fails). nvidia-smi: `/usr/lib/wsl/lib/nvidia-smi`.
- Contact sheets: `kit.sheet` (no PIL on the PC or here; it tiles with numpy inside Blender). Renders land in `~/ff/out/kit/`; a 12-variant sheet takes ~10 s.
- Pitfalls met: comments pasted into code lines broke links (black fog, black frames); procedural-density volumes black out Cycles 5 — use constant densities; settings blocks must come after the code that would overwrite them; never `pkill -f` a pattern that matches your own ssh command.

## Decisions (owner)
- Site = scroll-driven film in our own God-of-War-like Midgard (never copy the game). Intro + 6 stations: summit/hero → rune stones (Kness) → tower forge (Systems) → falls ruins (Games) → portal (About) → house (CV/contacts). 3D islands shelved.
- Owner no longer needs the rendered flight for review — still screenshots are enough.
- Critic gate: a critic agent scores renders 1-10 vs the step goal + style; show the owner only at 7+ (milestones only, to save tokens).
- Token economy: one asset = one small script; variants by code (seed/params); one contact sheet (≈960 px, up to 12 variants) per check; style brief in one file; this STATUS.md as the hand-off. Tell the owner when to run /clear or /compact.

## Why the world looks empty (diagnosis)
Only large + one medium scale exist (terrain, one fir species ×1600, cubes). Missing the small/micro layers near the camera: snow as volume (pillow caps, drifts, wells), dry grass tufts, bushes, twigs, pebbles, fallen logs, stumps, snags, varied trees (scraggly pine, dead snag, gold birch), boulders with snow, icicles, ice shelves, Viking traces (fences, carved posts, braziers, ruins), falling snow, foreground framers.

## Plan (approved 2026-11-25)
0. Tools: asset library `.blend` on the PC; `sheet` tool (grid of variants); snow-cap tool (upward faces → noisy pillow, icicles on down edges); variation tool (seed, break/strip, non-uniform scale, tilt, per-instance hue/value, snow amount); rule-based scatter along the camera route (dense ≤30 m, clustered, no overlaps, frustum only); style brief file for the critic.
1. Ground kit: boulders (photoscans → ~30 snowy variants), logs/stumps/branches, dry grass tufts, bare bushes.
2. Trees: 4 species from a generator (Modular Tree / Easy Tree — check Blender 5.0 compatibility), ~8 seeds each + broken versions.
3. Vignettes: 10–15 clusters.
4. First zone fully dressed (the wood by the house) → still → critic → owner.
5. Other zones. 6. Architecture kit (tower, X-post bridge, portal, rune stones, cabin, braziers). 7. Light/grade (teal + gold, DOF, sun bloom).

## Open
- BlenderKit API key (free account) would give many photoreal trees/bushes — owner not answered yet. If given, store it only in a secrets file, never in the repo or chat.

## Done in stage 0 (2026-11-25)
- Tools: variation, snow cap (voxel copy pulled onto the rock, depth from distance-to-edge and slope, islands dropped, holes closed, relaxed surface), drift skirt (short windward side, leeward tail, contact fillet, world-space snow texture so no seam), stage, contact sheet, critic brief.
- Boulders: 7 Poly Haven scans (17 meshes, the cube rock_moss_set_01_rock04 dropped) at 2k, 24 seeds checked. Critic rounds 4 → 6 → 7 → 6 → 7 (the owner asked for the cheap 8/10 items: slope falloff, peak dusting, slab crusts, taller tails done).
- Lessons: hole closing must stay off steep faces (a 25 cm closing on 78° faces made blankets); a drift rim a few mm above the ground reads as a dark crack, so tuck it under.
- Left for 8/10: a visible leeward cornice/wind crest on cap tops (needs a geometry pass; do it in the scene under real light), a few small holes on sloped faces, one fully buried flat slab.

## In progress: ground kit (`spikes/north/props.py -- sheet <seed>`, a row per kind: log, stump, branches)
Assets on the PC at 2k: dead_tree_trunk, dead_tree_trunk_02, tree_stump_01/02, dry_branches_medium_01 (a/b/c), root_cluster_01
(root plate: dropped until the fallen-tree vignettes, alone it reads as a shell). kit.snowcap now takes `island` (smallest patch),
`shed` (slope falloff) and `peaks` (dusting on convex tops); its relax step can't move a vertex further than the layer's depth (no webs).
**Owner's rule (2026-11-25):** what works for one kind must not get worse while tuning another. So wood gets its own copy:
`woodsnow.py` (a copy of kit.snowcap/drift, reworked for wood: a loaf along the axis, at most ~0.6× the local diameter,
no cornice, side banks instead of tails) used by props.py; boulders keep `kit.snowcap` untouched. Before every commit
re-render `boulder.py -- sheet 1` and check it is unchanged (a pixel diff against a saved reference).
Critic round 1: **4/10**. To fix, most important first:
1. Stumps read as boulders: the Poly Haven stumps are rotten conical mounds with no cut top. Options: a procedural stump
   (a bark cylinder from `pine_bark`/`bark_brown_02` with a flat or splintered top + 4–6 root flares), or cut the bottom of
   dead_tree_trunk_02 upright. It needs a real cap on top and a small skirt that doesn't bury the roots.
2. The loaf on logs/branches is a flat slab, sometimes wider than the wood: limit depth to ~0.6× the local diameter, round it,
   taper it at the ends and over thin parts, break it into a few gaps.
3. Snow runs past the wood (a free strip off a branch tip): almost certainly the leeward cornice `lip` in snowcap. Add a
   `cornice` parameter (1 for rocks, 0 for wood).
4. Logs too thin: scale logs by diameter (30–50 cm), not by length.
5. Contact: sink logs 20–40 % of their diameter and add a low bank along both sides (a drift with no tail, e.g. a `tail` parameter);
   keep branches partly buried.
6. One branch stands upright like a sapling: align the longest axis horizontal before the tilt.

## Next step
Fix the ground kit (above) until the critic gives 7+, then show the owner. Then the scatter tool:
- export the camera path from `blockout.py` (intro route + hops + stations: position and look direction per frame) and the
  terrain height function to a JSON/npz the scatter script reads;
- `scatter.py`: candidates along the route, kept only if seen by some camera frame (frustum) within 30 m; clustered (noise
  mask + Poisson-disc spacing per kind), no overlaps, nothing in the camera corridor; output a placement list
  (kind, seed, position, rotation) the art pass instances;
- first zone: the wood by the house, still render, critic, owner.
