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

## Done: ground kit (critic 7/10 after 3 rounds, shown to owner 2026-11-25): https://claude.ai/artifact/76GePVwRiJMUpfUt6HMBBR
- `props.py -- sheet <seed>`: a row per kind. Logs (dead_tree_trunk, dead_tree_trunk_02 at 2k) are scaled by diameter (30–50 cm)
  and sunk 20–40 % of it. Branches (dry_branches_medium_01 b, c; 'a' dropped: a 3-D fork that stands up) are laid flat.
  Stumps are procedural (the scanned ones read as boulders): an oval leaning trunk; roots that swell under the snow; bark ridges
  and ragged tears; clumpy moss and crisp lichen; a sawn top (radial checks, bark ring) or a broken one (uneven spikes); a thin
  patchy cap.
- `woodsnow.py` is wood's own copy of the snow tools (owner's rule: tuning one kind must not touch another): lay_flat (lowest
  pose), thickness, loaf (≤0.6× the local diameter, rounded, end fade, gaps, floor, patches, inset), bank (no wind tail).
- `imgdiff.py`: the boulder regression check. The reference is `~/ff/out/kit/ref/boulder_sheet_1.png`; it reads SAME after
  all the wood work.
- Left for 8/10: taper the long logs and add gaps in their loaf; blocky snow on thick stubs; reject branch variants that split
  into islands under the snow; root plates (root_cluster_01) wait for the fallen-tree vignettes.

## Done: plants (critic 7/10 after 3 rounds, shown to owner 2026-11-25): https://claude.ai/artifact/44veCFKHCyqCnnnQmcLTZf
- `plants.py -- sheet <first_seed> herbs|shrubs` (6 kinds per set, 3 seeds per row). Owner's rule: small objects need MORE variety
  than medium ones, so variety is by kind as well as by seed.
- Herbs: tuft (habits upright/fountain/messy), matted (combed, half buried), plume (reed stand), umbel (nodes, side heads, snow
  cushions), bracken (collapsed/snapped fronds), lingon (lingonberry + reindeer lichen, clumped outline).
- Shrubs: bush (dogwood/willow/dark), leafy (winter-kept leaves, tone per bush), juniper (needle cards, column or dome, snow via
  kit.snowcap on an unseen hull), sapling (spruce, some bowed), rosehip, dwarf (heather cushion / dense blueberry).
- Snow: `mound` (irregular, leeward tail), `sheets` (feathered thin patches), `fork_snow` (ridges on level branches, fork clumps).
- Needle cards: `needle_material` cuts needles out of a ribbon by its u/v attributes; renders need transparent_max_bounces ~48.
- Left for 8/10: juniper still a little pine-like; spruce tiers want gaps and flat sprays; umbel side stems are straight wires.

## Trees (stage 2): middle ground done at 7/10, near trunks 5/10 — https://claude.ai/artifact/3FyE57vYvSJEtkwkjgrcRX
- `trees.py -- sheet <seed>` | `-- one <species> <seed>` | `-- bark <species> <seed>` (a near trunk from 2.6 m).
- Owner's rule (2026-11-25): before any asset, look at the GoW refs in `/home/ifoxp/my-projects/ifoxp-site/AllInfoProjects/gow/`
  (private, never commit/publish) and give them to the critic; what they show for trees is in BRIEF.md.
- Reworked to the refs: 70 % of spruces ragged and dying (hairy dead lower crown, live clumps up top, snapped tops,
  icicles), 30 % dense; pines with sparse drooping crowns and stubs; olive-amber larch in flat tiers; grey snags with
  dead twigs hanging all the way up; every tree leans its own way; snow lines on limbs (`snow_line`) and patchy
  wind-plastered frost on trunks.
- Critic rounds: 4 → 6 → 5 → 6 → 6 → 6 (sheets 7, near trunks 5).
- Left: hero trunks for the foreground (deep grey-brown plates 10–20 cm, 2–4 cm relief that breaks the outline, bark
  texture 2× larger and cooler; tapered twigs with collars and splintered ends; frost in the furrows; snag wood silver-
  grey 0.3–0.4 albedo); larch sprays into drooping sub-sprays; spruce snow ridges along upper branchlets.

## Next step
The scatter tool:
- export the camera path from `blockout.py` (intro route + hops + stations: position and look direction per frame) and the
  terrain height function to a JSON/npz the scatter script reads;
- `scatter.py`: candidates along the route, kept only if seen by some camera frame (frustum) within 30 m; clustered (noise
  mask + Poisson-disc spacing per kind), no overlaps, nothing in the camera corridor; output a placement list
  (kind, seed, position, rotation) the art pass instances;
- the props sit on sloped terrain, not z=0: drift/bank/loaf assume flat ground at z=0, so place each asset in its own frame
  and tilt/sink it to the terrain, or rebuild the skirts against the terrain height;
- first zone: the wood by the house, still render, critic, owner. Then trees (4 species: scraggly pine, dead snag, gold birch/larch, spruce).
