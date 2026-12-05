# STATUS — ifoxp.top «Midgard film» site

Read this first in every new session. Keep it short and current; update it before asking the owner to /clear.

## Where things are
- Repo: `/home/ifoxp/my-projects/ifoxp-site`, branch `site-fire-fox` (since 2026-12-01 the one working folder; the old
  `ifoxp-site-fox` worktree is gone). The old site (branch `master`, still live on ifoxp.top) and the 3D islands
  (branch `redesign-3d-islands`, with their renders and builds) are archived as files in `AllInfoProjects/Архів/`.
- «Усі проєкти» portal page (the main portfolio content now): `spikes/portal/` — chosen variant C «Мапа» in `spikes/portal/c/`;
  state, review page and tomorrow's list in `docs/DESIGN-STATUS.md` (section 2026-11-30); screenshots via `spikes/portal/tools/shoot.sh`.
- Scene scripts: `spikes/north/` — `lib.py` (noise, materials, `use_gpu`, `append_objects`, `snow_on_materials`, land/water materials), `blockout.py` (the whole world + camera route + stations + modes: `map|hero|intro|hops|encode|all|keys|check|art`; `art` = current art pass; `FILM=1` renders clips).
- Approved blockout page (route, 6 stations, review mode): https://claude.ai/artifact/4ECzFUuRxgGqc9Ur8Msp36 (source `spikes/blockout/`).
- Current art look (critic 4/10): https://claude.ai/artifact/JAVBQiJ5LY85day6ZoJo4m
- Dressing kit: `spikes/north/kit.py` (variant, rock_look, snowcap, drift, stage, aim, sheet) + one script per asset (`boulder.py -- sheet <seed>` / `one <seed>`). Critic brief: `spikes/north/BRIEF.md`.
- Snowy boulders (critic 7/10 after 5 rounds, shown to owner 2026-11-25, owner: «ок, давай далі»): https://claude.ai/artifact/XARVvmhqWosgeYJkjSiE4c
- GoW reference photos: `/home/ifoxp/my-projects/ifoxp-site/AllInfoProjects/gow/` (private, never commit/publish). Downscaled PNGs were made on the PC in `~/gow/out`.

## The PC (all rendering) — GPU ONLY, check every run
- ssh `pc-render`. Blender = NATIVE WINDOWS Blender 5.0.1 through the wrapper `~/ff/blw` (runs
  G:/Claude/blender/.../blender.exe from G:/Claude/ff; passes env vars via WSLENV — a NEW env var a script reads must be
  added to the `for n in ...` list in ~/ff/blw or Blender never sees it). Cycles = OptiX on the RTX 5070 (`lib.use_gpu()`
  aborts without the card). The old WSL wrapper `~/ff/bl` (CUDA) is obsolete.
- Scripts live in G:/Claude/ff = /mnt/g/Claude/ff: copy with `scp -q file pc-render:/mnt/g/Claude/ff/`; outputs in
  /mnt/g/Claude/ff/out/<light|arch|s5|...>, fetch with scp. Assets: models/, tex/, hdri/ (kloppenheim_06_puresky), dem/.
- Every run: (1) no stray Blender first: `/mnt/c/Windows/System32/tasklist.exe | grep -i blender` (kill with
  taskkill.exe /IM blender.exe /F; a stopped ssh does NOT stop Windows Blender); (2) the log must show
  `RENDER ON NVIDIA GeForce RTX 5070`; (3) times: zone vistas 16-22 s, forest pass ~31 s, stage-5 stations 20-70 s,
  building sheets 25-110 s; 2x that = something wrong -> PROFILE=1 (light.py) shows where; GPU idle at ~5 % = CPU work
  (unbaked modifiers re-evaluated per frame -> bake them). nvidia-smi: /usr/lib/wsl/lib/nvidia-smi.
- Images: `blw -b -P tojpg.py -- <outdir> <png...>` (no PIL anywhere); contact sheets via kit.sheet (numpy in Blender).
- Pitfalls met: a comment pasted MID-LINE swallows the rest of the statements (hit 4x: unlinked emission/desat, NameError)
  — comments only at the very end of a line; procedural-density volumes black out Cycles 5; never `pkill -f` a pattern
  matching your own ssh command.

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

## Done: trees (stage 2) — 7/10, the whole set ready for a scene (owner chose hero trunks too): https://claude.ai/artifact/3FyE57vYvSJEtkwkjgrcRX
- `trees.py -- sheet <seed>` | `-- one <species> <seed>` | `-- bark <species> <seed>` (near trunk from 2.6 m). `HERO=1` (or bark mode)
  turns on near-camera detail: 192×140 trunk mesh, cellular bark plates (3-D, no seam) 10–20 cm with 3 cm furrows, a
  `furrow` attribute (dark + snow in furrows, windward only), NURBS twigs with round sections.
- Owner's rule (2026-11-25): before any asset, look at the GoW refs in `/home/ifoxp/my-projects/ifoxp-site/AllInfoProjects/gow/`
  (private, never commit/publish) and give them to the critic; what they show is in BRIEF.md.
- Species to the refs: ragged dying spruces (70 %) / dense (30 %), sparse pines, olive-amber larch in flat tiers, grey
  snags (own dead-wood shader: grain, checks, splits, knot holes, grime streaks, ~0.3 albedo) with twigs hanging all
  the way up; `stiff` dead twigs (kinks, hard taper, dip 20–60°, log-normal lengths, a third snapped); snow lines on
  limbs, patchy frost on ledges and in furrows; icicles.
- Critic: trees 4 → 6 → 5 → 6 → 6 → 7; near trunks 5 → 5 → 6 → 6 → 6 → 7 (snag near 6.5).
- Left for a hero shot of a near snag: twig bark texture spirals (align mapping to the twig axis); larch sprays a bit topiary.

## Stage 3: vignettes — in progress (batch 1: natural set pieces), critic 6/10 overall after 8 rounds
- `vignettes.py -- sheet <seed> [kind,kind]` (2 seeds per kind) | `-- one <kind> <seed>`. Kinds: arch (dead tree fallen
  over a waist-high block, icicle curtains), lean (trunk leaning in the torn top of a stout snag, log under its foot),
  tallstump (stout broken stump + its fallen top), rootplate (root_cluster_01 scan on edge + roots + pit), cluster
  (bedded boulders, one pillow), nook (boulder + broken stump + juniper/rosehip + lingonberry). `litter()` adds clumps
  of grass/twigs/pebbles against each set piece. What each looks like in the refs is in BRIEF.md.
- How trunks work: `dead_trunk` builds standing (photo bark bark_brown_02 lifted to ~0.25 albedo via `lit_bark`, plates
  in the geometry), `tear` breaks an end on a 30-50° slant (pale dead wood on the end face = material slot 1), bark
  splinters on the high side are BVH-rooted (prints FLOAT if one cannot be rooted — must stay empty), then `lay` bends
  it along a `Path` (rest coords keep the bark), cuts limbs at ground/rock, hangs icicles, lays woodsnow.loaf, banks.
- Critic per kind at the film's 5-15 m: lean 7 (both seeds), arch 7 at 8-15 m, cluster seed 1 7 at 8-15 m; tallstump 5,
  rootplate 5, nook 5-6. Lessons: rings-by-radius grain marbles on flares (keep flares small, butt swell tied to flare);
  a cap fanned up to tall wall teeth makes floating blades (tall teeth must be solid splinters); trees.trunk got a
  `plate_top` param (default 8 = unchanged) so long trunks have no bark seam.
- Owner chose (2026-11-25) «доробляй пеньки й корені». Rounds 9-10: stump bark unrolled (`barkuv` = angle × radius, whole
  tiles; no mirror/agate), breaks slant with a broad high shoulder and short broad splinters (a tall thin one reads as a
  pin — owner), nook uses the same stump. Critic r10: lean 7, nook 6-6.5 (7 at 8-15 m), tallstump 5.5, arch 6.5,
  cluster 6, rootplate 4 (the root_cluster_01 scan is a long bank, not a disc: the trunk's end shows, it reads narrow).
- Owner 2026-11-25: «процедурно з 0 + прогугли прийоми». Research (Houdini wood fracture, SpeedTree caps, Blender 5.0
  SDF grid nodes, Real Snow, scatter rules) -> done: breaks are packed pale fibre slivers (`fibres()`), not fan caps;
  `rootplate` built from scratch (polar disc in forest_ground_04 soil, 4-7 thick unequal roots gathered on 1-2 sides,
  buried at the centre and rising out of the soil, forks, few fine roots, soil fused round roots by voxel union+smooth,
  past the rim roots bend towards the pit = old 'down'; owner rejected roots from a ring round a central boss and roots
  curling back). Unrootable splinters are dropped (log says FLOAT ... dropped).
- Critic r12: lean 7; arch, cluster s1, nook s2 7 at 8-15 m; tallstump, nook s1 7 at 10-15 m; rootplate s2 ~7 at 12-15 m.
- Root research #2 (owner asked): real wind-thrown spruce plates (Stofko & Kodrik 2008) are ~15x DBH wide, 2-2.5:1,
  stem in the lower third by the hinge, 0.3 m thick at the stem -> 0 at the rim; 3 roots 12-30 cm, ~15 of 3-9, ~50 of
  1-3, hundreds of hairs; the pit-side face is the old underside (mineral soil, stones, snapped sinkers), the back keeps
  moss/litter; pit ~plate-sized, 0.6-1 m deep. `rootplate` now follows this. Critic r13 (before the last fixes): 5-5.5.
  Last fixes: laterals dominant (show .78, halve every 2.2 m, snapped 0.1-0.6 m past the rim), small roots mostly
  buried, thin lip, deeper notches, fewer dull stones, no snow flecks, 3/4 camera. Seed 1 now reads; seed 2's camera
  still sees the plate edge-on (roots hidden) — pick the camera side where the face shows.
- Owner's photo (2026-11-25): a real uprooted tree = the TRUNK spreads at the butt into roots; the separate soil disc
  was wrong. `rootplate` v3: roots are splines in the trunk's standing frame (`td['root_from']`: lay cuts them at the
  ground instead of dropping them), thin + tapering (owner: the thicker blunt ones were worse), torn pale tips, butt
  raised on the crown, pit beside. Soil clumps are placed AFTER the lay and kept only if they overlap wood (log line
  SOIL n clumps, m dropped) — owner caught floating soil spheres. Bug fixed: BVHTree.find_nearest returns (co, normal,
  index, DISTANCE) — [3] is the distance (splinter rooting and litter spacing used the index before).
- Then (owner caught a soil ball hanging on a root): no loose clumps at all; soil = one mass fused (voxel+smooth) with the
  thickened root bases at the butt. Critic r14: overall 6; lean 7 (5-15 m); arch 6.5, cluster s1 6.5, nook s2 6.5 (7 at
  8-15 m); tallstump 6; rootplate 5 (s2 6). Gallery for the owner: https://claude.ai/artifact/Cwvg2aUVzaCB5DdwpRW6Xf
  (source in the session scratchpad; republish from new renders).
- Critic r14 top fixes: rootplate roots 0.5-1.5 m with blunt pale ends, none straight up or stabbing the snow, no snow
  on steep roots, a modest torn soil mass; arch: no snow sleeves on hanging limbs, upward forks; tallstump teeth 1:3
  heights + one shoulder; nook s2 white buttress strip + drift edge fade.
- Next (critic's list): rootplate face lumpier with stones/root holes, ragged overhanging top edge; tallstump crowns with
  one dominant shoulder + uneven teeth, pale inner faces; icicles clustered, varied; nook s2 white buttress strip; drift
  edge fade. Untried idea from research: Blender 5.0 GN SDF nodes (Mesh to SDF Grid, Offset, Fillet) for snow and soil.
- Then batch 2 (Viking traces: lashed fence, carved post, stone pillar + brazier, camp ring), scatter + zone 1.

(done for batch 1) First look at the GoW refs again (`/home/ifoxp/my-projects/ifoxp-site/AllInfoProjects/gow/`, the whole folder) and write what
each vignette looks like there into BRIEF.md before building it; give the critic the ref paths.
Candidates seen in the refs (10–15 to build, each a script function with seeds, built from the existing kits):
- a fallen dead tree arching over rocks with icicles hanging from it (aenok-en-oh-mid-03);
- leaning and fallen trunks across each other, snow lines on top (annie-hsu-1, aenok);
- a tall broken stump with long splinters, snow cap (annie-hsu-1 right);
- a fallen tree with its root plate torn up (root_cluster_01 + a log);
- a Viking fence of lashed poles and posts with rope bindings, snow on the rails (annie-hsu-1 centre);
- a carved wooden post with knotwork (stephane-gaudette-bridgeforest05 right) — our own design, never the game's;
- a stone pillar with an iron brazier (stephane);
- a campfire ring with logs and crates (annie-hsu-1);
- boulders with a stump and lingonberry/lichen in the lee; a rose or juniper against a rock;
- a cluster of boulders bedded together with a shared drift.
Then: the scatter tool + zone 1 (wood by the house), still, critic, owner.

## Review of stage 3 (2026-11-25, fresh look + web research, owner asked)
Differences from the GoW refs (all 17 readable refs re-checked):
- Rootplate has NO reference in the folder: no uprooted tree in any GoW ref — we built it blind, hence the plateau.
- Presentation: refs never show a lone prop; every set piece leans on a big rock mass, in fog, overcast blue-grey, ground with
  bare dark patches, dry grass, twigs. Our renders = one object on an empty white plain under a sunset = product shot.
- Dead wood in GoW: massive (0.6-1.2 m), weathered silver-grey debarked wood, frost on ALL sides + thin top line; thick
  pillows only on wide flat tops. Ours: thin dark-brown photo-bark logs with a separate white slab on top.
- Branches in GoW: few, thick, curved, antler-like, splintered ends. Ours: many thin straight spikes (read as thorns).
- Arch in GoW rests on a rock SHELF/outcrop, base still standing; ours is a log on a small boulder (seesaw).
- Tallstump in GoW: one dominant splinter, pale inner wood, weathered grey; ours: crown of equal teeth, dark.
- We already have CC0 scans on the PC (~/ff/models: pine_roots, root_cluster_01, tree_stump_01/02, dead_tree_trunk/_02,
  dry_branches_medium_01) — vignettes use none of them (all procedural).
Research (pros): hero organic props near camera are scan/sculpt + procedural glue, never parameters alone (SpeedTree's
Scruggs, Unity Book of the Dead); roots = skeleton + Perlin x2 + bark height, joints fused (Blender 5 SDF grid nodes);
snow = one world-up shader mask everywhere + modeled caps only where they change the silhouette; uprooted spruce = thin
near-vertical disc 3-5x DBH, roots snapped blunt at the rim, fine-root/soil/stone underside, pit beside it.
Owner approved the plan (2026-11-25 23:38), then (2026-11-26) said: work all night, never ask; critic loop to 7/10, then
the next stage; after 3 runs under 7 research (web + agents). Show results only when he writes.
### Stage 3 rework state (vignettes.py)
- Context stage (CONTEXT=1 default): misty HDRI tinted blue, weak gold sun, fog = low slab volume (520 x 520 x 18 m,
  density .012: a tall box blacks out the scene), ground snow with sparse brown bare patches, `backdrop()` = a granite wall
  behind and aside + 6-9 instanced trees from `tree_pool()` (mostly snags).
- Dead wood = `wood_material('snag')` = tree kit snag + `frosted()` (lifted grey, rime on all but the underside, darker
  underside so logs read round). `antler()` limbs (few, thick, curving towards the crown) towards `limb_up` (-pi/2 = world
  up for a lying trunk); blunt short stubs. Bow in a random direction. Snow loaf depth min(.18, R0*.32). Icicles 0.3-1 m.
- arch: own broken stump (tall, spike) + top hinged at its break spanning down to a granite shelf, sagging (aenok ref).
- lean: long trunk fallen against a tall snag from trees.SPECIES['snag'], resting on its side (raycast contact).
- rootplate (research: Stofko & Kodrik 2008): root_cluster_01 scan stretched to 2.3:1, stood 80-85 deg, greyed podzol,
  ragged outline (polar rim pulled in + 2-3 bites), snapped laterals in the plate plane with splinters, rootlet fringe,
  butt a third up BEHIND the back face (raycast), snow-filled pit (berm only). Critic: 4 -> 4.5 before this rebuild.
- Critic scores: r2 5.3, r3 5.5 (arch 6, lean 5.5, tallstump 5.5, rootplate 4.5, cluster 6, nook 5).
- Critic r4 5.8, r5 6.2, r6 6.5, r7 6.7, r8 6.8, r9 6.9: arch, lean, rootplate, cluster, nook at 7; tallstump 6.5 (r10 pending).
- Later changes: lean = trunk against a tree-kit snag (side contact, snapped butt sunk 35%); rootplate on a local snow pad
  (`pad()`: lifts the piece .5-.6 m, a bowl pit with a berm; plate foot below the pit floor), rim snow bead tapering, face
  stubs/stones/rootlets, trunk angled off the line of sight; nook = stump tucked against a tall rock + a log closing the
  pocket; tallstump: camera on the break's low side, thin frost crack, narrow spire + long teeth, cap only above 0.6 H.
- Pitfalls found: trees.mound's wide flat skirt shows a hard pale edge in a low sun (use kit.drift for stumps); skirts on
  a wavy stage ground hover as black slits (stage ground flat to 32-48 m); kit.snowcap `peaks` scoops caps off stump tops
  (peaks=0); never put a `# comment` in the middle of a `;`-joined line when patching (it silently drops the rest).
- r10: tallstump 7 -> ALL SIX at 7+ (batch 1 done 2026-11-26 02:10). Gallery for the owner (show it when he writes):
  https://claude.ai/artifact/Q1xLfdEz6Jrzn58Nq3HbBf
- Batch 2 started 2026-11-26 ~02:30 in `spikes/north/viking.py` (kinds fence, brazier, post, camp; `vignettes.run_stage`
  shared; renders `vik_*`). Critic (fresh agent, stricter) round 2: fence 6, brazier 5.5, post 4.5, camp 4.
  Its fixes: poles tapered 12->8 cm + broken rail hanging at 15 deg + figure-8 lashing round crossing AND rail; brazier
  warm 1900 K light 10 cm over the bowl, flames 1.3-1.5x bowl height, band cut into all 4 faces, granite texture 2-3x
  larger, drift via a dense outline (box/post drifts comb); post band inset in grey wood (no red), chamfered cap + notched
  neck, no floating bead ring; camp: char black with thin ember cracks only, orange flames, light 1900 K -40%, thin bench
  snow, crates in a plank material (snag rings make them read as stumps).
- Batch 2 DONE 2026-11-26 ~05:00: fence 7 (r3), brazier 7 (r5), post 7 (r6), camp 7 (r7). STAGE 3 COMPLETE.
  Gallery (both batches, show the owner when he writes): https://claude.ai/artifact/Q1xLfdEz6Jrzn58Nq3HbBf
  Fire recipe that worked (research): crossed cards (`flame_cards`, `flame_card_material`: UV gradient warped by 4D
  noise Color, eroded by a 2nd noise, blackbody 1100-2300 K, Emission ADDED to Transparent, emission sampling NONE,
  visible_shadow/visible_diffuse False); coals `coal_material(ashy)`: warped Voronoi cracks gated by noise, only on
  undersides, blackbody; char dead matte (specular .08) or the lit snow's sheen turns it tan. Fire light linking: the
  brazier bowl excluded as blocker (`light_linking.blocker_collection`, `collection_objects[0].light_linking.link_state
  = 'EXCLUDE'`), the campfire's own wood excluded as receiver. Carving = shader pattern on a stored 'carve' attribute +
  12 mm displacement (material displacement BOTH) on a SIMPLE subsurf level 4. Drifts round boxes/posts: `outline_drift`
  from a dense outline (kit.drift combs on sparse feet).
  Polish left (not blocking): camp fire on a melted dark ring + ember bed; crates greyer; brazier arrises chipped.
- NEXT = stage 4: zone 1 (the wood by the house) fully dressed along the camera route with the approved kits
  (boulders, trees, plants, props, vignettes incl. viking traces near the house) -> still -> critic -> owner.
- Zone 1 map (blockout.py): metres x K=.45; `land(x,y)` vectorised height, `ground(x,y)` scalar; house HX,HY,HROT
  (L131) ~(-119.25, 317.25), `at_house(lx,ly,lz)`, door on local +y (world ~(.64,-.77)); camera route `route =
  timed(INTRO...)` (L354, 900 frames, 30 fps) leaves the house through the door, wood lane = `WOOD` (u 3.2/25..7.4/25,
  eye 2.4 m); stills in `art` = route[F1/F2/F3] (default 120/430/600) -> out/blockout/art_<name>.png 1920x864, EEVEE
  default, ENGINE=cycles; house station `STATIONS['house']` = at_house(8,22,5) looking at at_house(0,0,2.5).
  Hook for dressing: art branch after `print('trees placed', swapped)` (~L566), before `groundm = land_material`.
  Trees in wood: kept 14 m from house, 4.5 m from the lane.
- OWNER DECISIONS 2026-11-26 07:30: (1) when zone 1 reaches 7 -> render a 2-3 s test of the wood flight in two
  qualities (EEVEE 1280x576 vs Cycles 1920x864) for him to compare + a time estimate for the full film (~1300 frames);
  (2) NEW ORDER of stages: 6 architecture (each building on its own, own critic loop) -> 7 final light/grade -> 5 dress
  the other zones (with architecture also filling empty places). (3) Before stage 7: cache the heavy pieces (vignettes,
  boulder/plant pools) in a library .blend and save the built scene, so light rounds only re-render.
- Zone 1 critic: r1 4, r2 4.5, r3 4.5 (f160 6.5 best). Research (props in snow): NO separate skirt meshes (fine skirt on the
  0.8 m terrain always terraces); stamp drifts INTO the terrain heightfield: H = land + drift stamps (R = 2-2.5 r, peak
  .2-.3 h <= .3 m, smoothstep falloff, 1.5-2x stretched to lee, -5 cm windward scoop, smooth-max combine) + tree wells
  (-.2..-.4 m within .7 crown, deepest downhill); terrain 0.2-0.25 m near the camera; bury rocks 20-35 % h, logs 30-50 %
  diam; later: prop bottoms blend to ground (Data Transfer normals, ground_dz attribute). r4 = skirts removed (interim).
- RENDER ON WINDOWS (2026-11-26): Blender 5.0.1 portable at G:\Claude\blender, work folder G:\Claude\ff (owner's choice).
  Same zone-1 frame: EEVEE 1280x576 46 s in WSL (Mesa d3d12) -> 17 s native; Cycles 1920x864 64 spp OptiX 35 s, CUDA 75 s.
  Full film ~1300 frames: EEVEE native ~6 h, Cycles OptiX ~12.5 h. EEVEE animation leaks memory -> chunks per process
  (blockout CLIP_SAVE=1 saves the keyed scene; pack textures before moving it to G:). TODO: port the scripts' ~/ff paths
  to a root variable so Windows Blender runs them directly; then WSL memory can go down to ~8 GB.
- DONE same day: scripts read FF (lib.FF = FF_ROOT env or ~/ff); wrapper `~/ff/blw` (in WSL) runs Windows Blender in
  G:/Claude/ff with FF_ROOT and the known env vars via WSLENV. Copy scripts with `scp *.py pc-render:/mnt/g/Claude/ff/`.
  use_gpu picks OptiX on Windows; art mode = Cycles 32 spp + OptiX denoise by default (owner: test and final in Cycles).
  A zone-1 round (build + 4 stills 1920x864) now takes 4 min (was 9.5-15).
- PC: WSL now has 24 GB (owner set .wslconfig); all 4 zone stills in ONE process: ~9.5 min a round (peak 17 GB).
- 2026-11-26 11:25: zone 1 stopped at critic 6/10 (f160 7; owner agreed: re-dressed in stage 5 after architecture and
  light). Test flight done (frames 130-205): EEVEE vs Cycles page https://claude.ai/artifact/Ln5uWryv1q8mZJgR9VR2q8 ; zone-1
  stills page https://claude.ai/artifact/11xUeyJ2LE3XkaNxfY9voV . Owner: render everything in Cycles OptiX 32 spp 1920x864.
  WSL memory now 8 GB (Blender runs on Windows).
- NEXT = STAGE 6 ARCHITECTURE, each building alone with its own critic loop to 7 (Cycles, test stage like the vignettes):
  1 house (CV/contacts station; now a grey box), 2 tower-forge (Systems), 3 X-post bridge + falls ruins (Games),
  4 portal (About), 5 rune stones (Kness). Look at the GoW refs first (use-references), our own designs, no game symbols.
  Then stage 7 light/grade (tuned for Cycles), then stage 5 dress all zones (+ architecture in empty places).
- Then (old plan) batch 2 (Viking traces:
  lashed fence, carved post, stone pillar + brazier, camp ring), then scatter + zone 1.

## Stage 6 architecture — in progress (2026-11-26)
- Research (agents): Norse laft/turf-roof/longhouse facts and AAA modular-kit + snow-on-architecture practice -> BRIEF.md
  'Architecture'. Poly Haven CC0: textures in tex/ (tex/texget.py <id...>: lichen_rock, rock_wall_10/16, broken_wall,
  monastery_stone_floor, rough_wood, weathered_planks, old_planks_02, medieval_wood, dark_wooden_planks, rough_linen,
  hessian_230, brown_leather, curly_teddy_natural); scanned props in models/ (barrels, buckets, basket, bowls, spoon,
  ceramic_pot, crate, stools, table, axes, hammers, lantern, candlestick, plate, broom, board, stump, pickaxe, mountainside).
- `archkit.py`: Build (per-material meshes, per-piece UV frame + 'rnd', 'hag', 'ins'), cbox (chamfered box, wedge taper,
  chips), beam, log (end grain slot 1, sweep), split_log, lathe_into(deform), disc, stone_ring (two skins + rubble core,
  holes fitted to jambs/arch backs, cut() for ragged breaches, top() ruined crown, batter), arch (voussoirs), snow_tops
  (pillows where a ray up is free), roof_snow (lumpy, sagging, scoured ridge, broken cornice face, holes), icicles (+ice
  ridge), photo_material (tone/wet base/soot indoors/frost outdoors/lichen/checks), paint/shield/endgrain materials,
  scan() (linked copies of a Poly Haven scan, aged), fur() (particle hair), cloth_sack() (cloth sim), weather()
  (subsurf+displace for stones), stage(), trees_around(), shoot() (per-view exposure).
- `house.py -- sheet|one <view> [seed]`: laft log house 9 x 6 m (door +y), turf roof 28 deg + snow, wind boards, two
  windows (owner asked for the open one with a curtain, right of the door from the station), dry-stone footing, snow
  heightfield round it with a trodden path and footprints; interior: platforms, furs with hair, long hearth + crane,
  table + candle, loom, shelf, sacks, hides, weapons, straw, haze, smoke-hole shaft. Critic 4 -> 4.5 -> 5 -> 5.5 -> 5.5
  -> 5.5 (plateau; at 960 px cells under test light). Shown to the owner at full res: https://claude.ai/artifact/MvzXAedcft9tMVoezmdKfL
- `tower.py`: round tower R 8/5 m, breach at 65 deg (z 8-28), arches west/east, forge, anvil, trough, bellows, rack,
  treadwheel, spiral steps broken at the breach, galleries, hoist. First pass only. Plan: cliff behind it (east, +20 m in
  the blockout) with a rock-cut hall (facade, doors, lit interior), a courtyard with braziers, snow on all ledges.
- Pitfall: the Telegram inbox is shared by all sessions; my watcher swallowed two of the owner's [admin] answers.

### Stage 6 update (2026-11-26 evening)
- House v2 after the owner's close-ups (`house.py -- close`): firewood stacked row on row (billets with pith-centred
  end grain), wind boards 8x30 cm with horned tips, scanned stone footing, volume fire (`ak.fire_volume`). Owner: «будинок не поганий».
- Tower: owner asked for broken stones + a much bigger complex; then chose the Midgard style (square, massive) over the
  round "castle". v2 round 22 m (critic 4) -> v3 square 20x20 m, plinth, batter, band, lintels, turret, hall 33x16 m (5)
  -> v4 shared courses, quoins, slanted breach, gallery (5) -> v5 granite, snow ridges (5) -> research (2 agents) ->
  v6 `masonry.py` (~80 prototype stones as GN instances, own bevels/spalls/fresh breaks; directionless granite) + snow
  as ONE SDF mass (`ak.snow_points` + `ak.snow_sdf`: Points to SDF Grid, close/open/Laplacian, Grid to Mesh) (5) ->
  v7 finer stones, speckle, snow-mass shader (5). Owner chose: one close-up round, then move on; back to the tower in
  stage 7 with the light. Open (critic v7): snow caps flat-topped with a wind edge and matte (not tubes), inner
  masonry same granite/courses, per-block tone, frost blotches on vertical faces, Midgard ochre/iron/knotwork visible,
  gable board texture, forge props sooty. Best cell: hall from the SE (6).
- Owner's rule: the review page keeps EVERY version as images (v1 -> vN, what changed, critic score):
  https://claude.ai/artifact/MvzXAedcft9tMVoezmdKfL (early shots stored in https://claude.ai/artifact/Aqhp4oDdSpYS8Jox6mVPTy).
- NEXT: bridge (X posts, falls ruins), portal, rune stones; then scattered structures (large/medium) in the refs' style.
- OWNER'S ORDER (2026-11-26, confirmed): finish stage 6 (bridge + falls ruins, portal, rune stones, scattered
  large/medium structures) -> stage 7 final light/grade (back to the tower there) -> stage 5 generate the whole location
  -> a REVIEW stage: walk through everything together (stills along the route) and list what is missing, then fix.
  Next session starts with the BRIDGE (look at the refs first: stephane-gaudette-bridgeforest05, q7sz5ekv9dv2).

## Stage 6: bridge done (2026-11-26, critic 7/10)
- spikes/north/bridge.py: granite viaduct, tower forge door -> west bank, deck 11 m over the river (local frame: x along
  the bridge, river centre x=0, tower west face XT=12.2; blockout RX_, TY). 3 piers (-18, -8, +2), 5% batter, corbels +
  monolithic lintels, 2-step cornice, pilasters with our mark (sunk ochre panel, iron lozenge), ochre-timber cap with
  straps, X-posts half-turned 45 deg, braziers (kit x1.9) at the west end; span by the tower fallen (shear above the
  springing, pier +2 snapped), debris fan downstream. Versions v1-v5 on the history page (Version 9).
- Lessons: a hand-wound volume box with inverted normals swallowed the sun (use primitive_cube_add); SDF snow offsets must
  stay inside the narrow band (~3 voxels) or a thin coat vanishes - sink the balls (snow_points lift<.35) instead;
  instanced prototypes stretched >2x in depth smear their chamfers into bright bands (keep skins ~1 m, dressed heart);
  photo_material 'wet' patches read as blotches on paint - bridge has its own ochre_timber/ochre_stone.
- New kit switches: masonry.library(dressed=True), granite_material(speckle=), per-piece 'rnd' tone; archkit.WEAR,
  snow_points(breaks=, lift=), paint_material(wear=), flags(skip=). snowmass SSS cut to .35 (was pink in warm sun).
- Bridge polish left for assembly/light: fresh fracture faces + spalls, icicles under cornice/lintels, drifts at parapet
  feet, door-view gap lip, brazier pillar. NEXT: portal (About), then rune stones, then scattered structures.

## Stage 6: portal done (2026-11-26, critic 7.2/10, shown to owner as v10)
- spikes/north/portal.py: mystic plank door (7 planks, carved spine/X/sigil cut 3 cm by boolean) in a hand-laid stone
  arch (tables LEFT/HEAD/RIGHT, glyph V-grooves with an emissive strip inside), two-step dais. Modes: sheet, anim, close,
  strip (every 5th frame, for a critic who cannot play video), one <frame>. Default = owner's pick: VARIANT 'rewind'
  (the collapse simulated forwards, played back at SL=.72) with 'glide' planks (eased, one turn about X; yaw squared to
  the slot first, middle-out order -> planks never cross). Other variants kept: wave/heavy/vortex, hinge/flip.
- Activation: stir 0.4 s -> gather ~1.8 s -> sigil drawn (pen tip, white core in blue rim) -> pulse when the ring closes ->
  carving + frame glyphs wake ring-outwards (object attr 'delay') -> low blue-grey mist rolling out, sparks born on the
  lines. Sun and sky dim to 62%. Pool spot on the steps, jamb grazing lights. ~4.8 s.
- Lessons: bake() modifiers once before animating (10 s -> 1 s a frame, the GPU was idle); recalc normals after the
  boolean bake (black blobs); Blender 5 video needs image_settings.media_type='VIDEO' before FFMPEG; the last key exactly
  at home or pieces land with a residual twist; check spot directions (the pool was lighting the door, burning it out).
- Left: keystone shard vs dressed wedge (owner's call), irregular worn glyph edges, the sigil reveal stroke still wide.
- NEXT: rune stones (Kness station), then scattered large/medium structures; then stage 7 light/grade.

## Stage 6: rune stones done (2026-11-26, critic 7.1/10, shown to owner as v1) — STAGE 6 COMPLETE
- spikes/north/runestones.py (spec docs/superpowers/specs/2026-11-26-kness-runestones-design.md, plan
  docs/superpowers/plans/2026-11-26-kness-runestones.md). Kness station: 4 big slabs (agents raven, planning board,
  power-line pylon, calc volumes books) + 6 small. Modes: sheet, one, anim, strip, close, check (`check` asserts: signs
  cut, crust chunks fill the layer, chunks over the sign fall, none re-enter the core or sink >25 cm; prints RUNES OK).
- Build: convex slab hull with 1-3 bisect breaks; core = hull shrunk 18 cm + 3 planar breaks, re-hulled; crust =
  power-diagram cells minus core (boolean MANIFOLD; EXACT dropped whole cells), remeshed + one shared GLOBAL RGB vector
  field (breaks stay matched). Sign: chisel blows (13-19 cm, jittered) cut 12 cm; blue strip where the V is wider than
  it + white 0.8 cm thread; per-object timing via object colour (pen R, core leak G, puff alpha A).
- Anim: t0 = 6 + 36 i; band crawl rune row by row -> leak -> top-first slide-off -> sign draws -> jagged branching crack
  with halo + under-snow lights runs to the next stone; ~7.5 s (END ~180).
- Known, for the light stage: raven sign partly sunk (strip inside rock after the planar breaks), rubble stands in an
  upright ring (settle flat, gap at the foot), even glow per stroke (brighter blow centres), raking side key light.
- Lessons: a comment pasted mid-line ate the rest of a statement (lights at the origin) - put comments at line end;
  re-hulling a cut bmesh in place doubles geometry - hull fresh points; a light strip wider than its V reads as a tube.

## NEXT (owner's order, confirmed 2026-11-26)
1. Stage 7 light and grade: teal + gold key, DOF, sun bloom; raking light on the stones/portal/tower; fix the
   rune-stone list above and the tower issues; bridge polish (fresh fractures, icicles, parapet drifts, gap lip, brazier).
2. Stage 5: generate the whole location (all zones dressed along the camera route, stations placed).
3. Review stage: walk through everything with the owner and list what is missing.

## Stage 7 in progress (2026-11-27)
- Spec docs/superpowers/specs/2026-11-27-stage7-light-design.md, plan docs/superpowers/plans/2026-11-27-stage7-light.md.
  `atmos.py` = the one rig (sun 60/22, sky, height haze, shafts, snow, grade); `light.py -- [check] film` renders the
  saved zone (`ART_SAVE=1 blockout.py -- art` -> out/blockout/art_scene.blend) in ~3.5 min a round (HALF=1).
- Owner 2026-11-27: (1) the world from height should look like his GoW refs AllInfoProjects/gow/201842518487_1.jpg and
  images.jpg (blue sky with clouds, cyan depth, golden light, valley fog lakes) -> SKY=kloofendal_48d_partly_cloudy_puresky
  (Poly Haven, now in ff/hdri); the painted 'clouds' plane is hidden. (2) A fog line across the mountains = the old
  world-wide low fog layer's flat top -> removed (height haze instead). (3) BACKGROUND MOUNTAINS must look like the first
  site's hero (stratified grey rock cliffs, snow on ledges/gullies, sharp peaks), not "just snow": recipe in
  spikes/north/scene.py (spike c3c4e9c, plates in spikes/north/day/) -> plan Task 2b.
- Scattered large/medium structures (owner's stage-6 list) moved to stage 5 (placed when the location is generated).
- Owner 2026-11-27 (later): (4) the WATERFALL needs a lot of work -> moved to the next stage (stage 5), not stage 7.
  (5) CLOUDS must be breathtaking: towering, voluminous sunlit cumulus with silver edges against deep blue (his ref: a
  photo of big white cumulus over a hill) -> research running; then a sky pass (volumetric hero clouds / better plate).
- Stage 7 critic: r1 5, r2 6 (zone shots). Mountains: hero peaks (warped ridged, sharper crests), 25 m ledges on
  slopes >35 deg, rock texture at 250 m (60 m tiled into stripes), fog lakes broken by noise.
- Owner 2026-11-27 (later): (6) test frames looked soapy -> they are HALF res 24 spp + denoise + jpg; full quality shown
  (1920x864, 64 spp). (7) The SUN must be seen in frame, above all in the last main frame (house) -> sun at az -28,
  el 14 (in the sky gap over the house and in the summit view), a camera-only sun disc in the world, Sun Beams from
  the disc alone (threshold 100). (8) Fog thick while flying through, light on the big vistas -> per-shot fog_mul
  (summit .25, house .5, passes 1.0); in the film: a fog curve keyed along the scroll / driven by camera height.
- PERF: full-res 64 spp frames now take 4.5-5.5 min (heterogeneous haze/shafts/lakes); the film needs <=40 s ->
  optimise before the film render (constant-density slabs, fewer volumes, 32 spp, Biased volume test).
- Sky/sun (owner, 2026-11-27): sun SMALLER with a real sun effect (not a flat layer) -> camera-only disc .22 deg, x6000,
  tight glow + faint aureole, Fog Glow max 12, Sun Beams .2 (round, soft glow now). MORE and BIGGER clouds, some over the
  sun, some lit by it (silver/gold rims, rays) -> sky sunflowers_puresky (more clouds than DaySkyHDRI040B) + hero
  volumetric clouds (atmos.clouds, CLOUDS=1): first tries failed (shader noise in metres -> blocky; clouds on the
  sun line shadowed the stations; 9 dense clouds -> dark grey lumps and square cut-offs at the volume grid bounds).
  One try showed the wanted silver rim. NEXT: build the cloud on its own test stage (GN Points to Volume / SDF falloff,
  density 4e-3-8e-3, two-lobe phase, 8-16 bounces, noise in hundreds of metres), then place 6-9 round the sun.
  Research briefs (sun, clouds): JangaFX EmberGen cloud VDBs are CC0; avoid the Disney (CC BY-SA) and Intel clouds.
- Stage 7 honest critic (GoW 2018 brief, light/sun/clouds/fog/grade/mountains only): r1 4 -> 5 -> 6 -> 6 -> 6.5 -> 6.5
  -> 6.5 -> 6 (r8) -> fixed after r8. Sun now 7/10 (bug: the disc went through a CLAMPED Mix factor = a dull +1 sticker;
  clamp_factor=False). Current light.py presets: SKY=sunflowers_puresky SKY_STRENGTH=.385 SKY_TURN=120 (clouds round the
  sun), sun per chapter (vistas -28/11 in frame; passes 60/22), per-shot FOG/EXPO/SUNK/SKYK dicts in light.py,
  exposure vistas -0.6 (AgX whitens near-white: lit snow lost its gold at -0.3), lift (.9,.97,1.03) (red>green = violet),
  gain (1.1,1.03,.85). Wood haze box must sit on the forest floor (it floated above the trunks); denser wood haze only
  goes navy (canopy shade scatters the blue fill).
- NEXT in stage 7: (1) forest depth via a compositor depth fog from a SECOND view layer without volumes (clean Mist/Z),
  warm grey (.85,.82,.75), 10 -> 80 m; (2) snow on the mountain ledges + range value steps; (3) volumetric hero clouds on
  their own test stage (SDF falloff, low density, rims, one clipping the sun); (4) perf: full-res frames 4.5 min (owner 2026-11-27: earlier frames took ~18 s; TALK TO HIM before tuning perf);
  (5) then Task 3: the rig on the architecture stages (+ rune-stone, tower, bridge open items).

## Stage 7 sky decision (2026-11-27, later)
- Volumetric clouds (procedural puffs, then JangaFX CC0 Cloud Pack VDBs in ff/clouds_vdb on the PC) never beat the photo
  sky: critic 5-6. Owner: "one cloud only, research and do the best". Research: GoW skies = painted/photo domes + mist.
- Now: SKY=kloppenheim_06_puresky (Poly Haven CC0, 8k in ff/hdri) with SKY_SUN=1 (its own sun kept for camera rays,
  clamped for lighting x SKY_FILL .6), SKY_EL=12 (photo tilted so its sun stands at 12 deg, lamp aligned), SUMMIT_PITCH=3,
  house PITCH 4. Critic r31: sky 7, overall 5.5 (land grade bleached, mountains flat, f120 cyan). Page v6 at full quality.
  Command: SUMMIT_PITCH=3 SKY_EL=12 SKY_SUN=1 SKY=kloppenheim_06_puresky SKY_STRENGTH=.385 ./blw -b .../art_scene.blend -P light.py -- film
- Bugs fixed: sky() equirect angle sign (a kept photo sun stood ~56 deg off the lamp); a muted Sun Beams Glare passed the
  whole image to the add, doubling every frame with the sun out of view (+1 stop now in EXPO); stale camera matrix aimed
  the beams at the previous shot; Total bounces 8 capped volume bounces.
- OWNER 2026-11-27: the sky is great; the sun behind the cloud with rays is cool -> keep. These are now light.py film
  defaults (FILM_ENV). NEXT: land grade (warm lights/teal shadows, less bleach), mountains aerial layering, f120 warmth +
  fog shafts.

## Stage 7 grade rounds after the sky (2026-11-27, evening)
- Critic r31 5.5 -> r33 5.5 -> r35 5.5 -> r37 5.5 -> r38 6.0 (sky 7.5, light 6, grade 6, mountains 6, fog 4.5, sun 6).
  House is the best frame. Frames: scratchpad s7t/r38 (half res). Defaults now (atmos/light): SUN_RGB 1,.55,.28 (~3000 K),
  SKY_FILL .4 tinted (.72,.96,1.12), LOOK 'AgX - High Contrast', EXPO summit -.35 house -.05 f120 .05, HAZE_G .1 (world
  haze forward scatter; .4 veiled the backlit ranges), LIFT .95,.99,1.03, split toning by luminance in grade()
  (SHADOW_TINT .72,.9,1.12 under ~.45; HIGHLIGHT_TINT 1.08,.94,.76 over .5..2.5), DFOG f120 .15 pale blue.
- Round knobs (env, passed by blw): EXPO_SHIFT, LOOK, SUN_RGB, SKY_FILL, LIFT, HAZE_G, SHADOW_TINT, HIGHLIGHT_TINT,
  SKY_EL, SKY_SUN, SUMMIT_PITCH, GRADE_SAT, CLOUDS (volumetric heroes, off), CLOUD_VD.
- NEXT (critic r38 list): (1) the split in the LIGHT: sun ~4000 K gold, sky fill clearly blue (~10000 K) so lit-but-shaded
  snow in f120 goes blue (luminance split misses mid-bright shade); (2) aerial perspective: farther ranges lighter/bluer,
  2-3 more receding ridges behind the summit range, f120 back to blue-grey; (3) valley fog lake: soft top, warm sun-side
  top, cool underside, tree bases sinking in; (4) backlit ridges: thin gold rim on ridgelines/snow ledges; (5) shadow
  chroma: conifer masses deep teal-green, not crushed black; f120 saturation. Then full-res set, page v7, owner.
- PERF FOUND (2026-11-27): light.py never called use_gpu(); PC Blender prefs had no device -> stage 7 rendered on the CPU
  (3-7 min/frame). Now GPU only (use_gpu aborts without the RTX 5070). OptiX full res 32 spp: summit 15.8 s, house 16.7 s,
  f120 30.9 s (the 'clean' depth-fog layer doubles it); whole 3-shot run 72 s incl. loading the 1.2 GB file. PROFILE=1
  prints each render phase. Page v7 = these frames.

## Stage 7 autonomous run (2026-11-27, night; owner's rule: critic after each change, research every 3 fails,
## park at >=6 after 7 tries, come back at the end)
- Light split in the light itself: SUN_RGB 1,.57,.3; FILL_RGB (sky fill tint, new knob) .62,.88,1.25; SHADOW_TINT
  .88,.96,1.04 (the grade's teal now light, the light carries it); HIGHLIGHT_TINT 1.1,.95,.74; GRADE_SAT 1.18; SKYK house 1.3.
- backdrop.py (new): 3 matte ridge layers at 6.95 / 8.4 / 10 km DEPTH along the summit camera's axis (Blender's clip is
  planar depth, not distance: a radial cut sank the hero horn), mixed with a blue-grey air emission (.4/.58/.75); the
  vistas' clip goes to 11.5 km (light.py, summit+house only). The DEM is duplicated: the camera sees a copy sunk past
  6 km depth, the whole one (visible_camera off) still casts its shadows (without them the near ranges' feet went
  white); the haze cube stays whole (the sun's long path through it browns the far feet). The first build's cloud
  sheet ('Plane', material 'clouds', 420 m up) is hidden: the 6 km clip used to hide it.
- Fog lakes: top heaped by noise (LAKE_TOP 35, LAKE_AMP 25, LAKE_RIN 1500, LAKE_D 6e-3); 70 m tops hazed the massif.
- atmos.rim(): gold emission where facing^10 * smoothstep(.3,.7, N.sun) on 'ranges'/'ridge*' (RIM 6); atmos.no_light():
  emission_sampling NONE, else 1.6 M emitting triangles become a lamp and every frame took 2x.
- atmos.conifers(): fir twig translucency x(1-.45k, 1+.5k, 1+.25k), needle colour sat 1+.3k (CONIFER 1.5).
- Times after all this (OptiX, full res 32 spp): summit 16.1 s, f120 29.1 s, house 15.0 s.
- Critic attempts (this run): c1 6.4 (fog 5, f120 sand, ridges cutouts, house range lit); c2 6.5 (f120 6.8 done; fog 5,
  house range still tan); c3 pending.
- c1->c2: per-shot sun colour (passes SUNRGB 1,.88,.7 + FILLRGB .5,.78,1.4; atmos.set_fill), sun 1,.6,.3, ridges a flat
  air-mixed blue-grey mass (ridge_material), lakes from 700 m, top 60 (the 'straight edge' is the land Grid's flat
  plateau at z 25 ending at y 1650, seen edge-on from z 61, not fog). House HOUSE_HAZE .25, HOUSE_SKY .8.
- c2->c3: atmos.banks(): 16 noisy forward-scattering fog blobs on the plateau edge (BANK_D .016) - the line breaks; the
  house range's warm wash was the gorge mist sleeves lit from behind -> HOUSE_FOG .1 (dark silhouette); house sky grain =
  the 8k photo's own noise (not samples: NOVOL and 96 spp kept it) -> compositor blur on sky only (Depth > 1e5,
  SKY_SOFT 2.5 px); rim off the ridges (they glowed white); HIGHLIGHT_TINT 1.06,1,.72; CONIFER 1.0; f120 FOG 1.4,
  DFOG .1. The teal box right of the summit frame is the waterfall placeholder (geometry, stage 5).
- c3 6.6 (fog 5.3). 3 fails -> RESEARCH (agent, web + GoW refs): fog blobs at .016/m are optical depth 3-5, with
  volume_bounces 0 they light as glowing rims -> thinner (.006) + 2 bounces on the vistas (VOLB in light.py; passes 0);
  aerial perspective must be in the render, thick at the ranges' height: haze 1e-4/m, scale height 800 m (2.5e-4 x
  1.2 km milked all), + Rayleigh scatter 3.3e-5 (.175,.41,1, phase RAYLEIGH); haze cube forced to 30x30x7 km at (0,250)
  (the blockout's own cube showed its side face). Refs: GoW lifts every far form into blue-grey air.
- Bugs found: depth_fog() hooked the first node after the frame, which became the sky blur -> its fog went to the sky
  only (f120 lost its depth haze, needles smeared). Now relinks every user of the raw frame; masked off the sky. Compositor
  depth fog for vistas tried (VISTA_AIR, DRANGE per shot) -> flat pale mass, off (0). Sky blur off for the passes.
- fog_mul: the world haze is scaled by HAZEK alone now (HOUSE_HAZE .5), the shot's FOG no longer empties it.
- Times c4 (full res): summit 19.6 s (2 volume bounces, +20 %), f120 31.4 s, house 17.2 s.
- c4 6.8 (sky 8.2, light 7, fog 5.6, f120 6.5: speckle). The f120 speckle = the dfog sky mask from the clean layer's
  Z (one unfiltered sample; volume_biased and NOVOL changed nothing, DFOG=0 removed it) -> mask dropped; the sky-blur mask
  (main layer Z) now blurred 3 px. volume_biased on (VOL_BIASED, no visible change, kept). Second low haze term HAZE_D1
  2e-4 / HAZE_H1 200 (the near massifs' feet). Banks: 24, y 1450 -400/+250, z 25-45, 300-560 x 220-420 x 55-110 m,
  cool white (.88,.93,1). f120 sun 1,.91,.78. Times c5: summit 21.8 s, f120 32.2 s, house 18.4 s.
- c5 6.9 (fog 5.8, forest 6.9 clean). The visible summit plain is 240-1200 m away (20 mm, pitch 3: horizon ~y 488);
  the fog started past it. -> LAKE_RIN 400, LAKE_D 7e-3, LAKE_TOP 50, lake colour .84,.9,1 with LAKE_G .75; banks g .8;
  SUN_RGB 1,.66,.38, SKY_FILL .5; passes FILLRGB .66,.8,1.12, DFOG f120 .2. Times c6: summit 22.5 s, f120 31.9 s, house 19.3 s.
- c6 7.0 PASS (sky 8.2, light 7.1, grade 7.0, mountains 6.8, fog 6.0, sun 7.2, forest 7.1). Page v8 published
  (Version 29), owner notified in Telegram. Frames: scratchpad s7t/c6.
- POLISH LIST for the end of stage 7 (owner's rule: come back to what is weakest): fog top edge still straight at y~455
  (noise on the slab top, +-15-30 m at 300-600 m); ridge planes stepping >=0.5 stop lighter/bluer each; vista black point
  (darks ~.03-.05 linear, gentle S-curve, haze sat -10 %); house plain/fog a stop down and cooler, rim on the spire;
  f120 top-left khaki haze (shafts colour neutral-cool), lit snow whiter (R-B < 8 %).
- NEXT (stage 7 task 3): apply the rig (atmos.apply + backdrop + rim/conifers + per-shot dicts) to the architecture test
  stages: house, tower, bridge, portal, rune stones, each with its own critic loop and open items (rune stones: raven
  sign, rubble, uneven glow; tower critic v7 list; bridge: fractures, icicles, drifts). Then stage 5.

## Stage 7 task 3: the rig on the building stages (2026-11-27, late)
- archkit.stage() -> rig(): photo sky (kloppenheim_06, its own sun for the eye), gold lamp, fill ~8000 K (STAGE_FILL
  .85,.95,1.1), grade (highlights 1,.99,.9; shadows .84,.95,1.1; lift 1.005,1.015,1.05; sat 1.1), camera sky hue +13 deg
  sat .7, stage fog x.7 cool, exposure STAGE_EXPO -.5, 4 diffuse bounces. RIG=0 = old stage light.
- view_sun(): per view the sun stands STAGE_SIDE 130 deg off the view axis, STAGE_EL 12 up, on the side that lights the
  walls the camera aims at (15 rays). Used by ak.shoot and by portal/runestones' own sheets. atmos.sky_rot(az) sets the
  sky mapping afresh (a tilted photo's sun can't be turned by adding to Z; it showed in front while the lamp was behind).
- Research (agent, AgX tested in OCIO, GoW refs sampled): pink snow = saturated blue fill + gold sun, not AgX; keep
  G-B >= .65(R-B) in highlights; GoW lit snow ~sRGB 212,198,186, shade stone ~75,78,85, sky sat .25-.37; granite albedo
  ~.2 (ours .07-.1 read black) -> tower/bridge/runes granites raised; rune glow edge (.2,.6,2), core ~6x, uneven.
- Rune stones: breaks keep off the signs, rubble tips flat clear of the foot, glow per blow (RUNES OK). Portal sigil
  hand-cut (wobble, chips, widths). Bridge ochre half chroma; bridge STAGE_EL 24 + 64 spp (gorge).
- Critic (whole set): r1 5.5, r2 6, r3 6.5 (house 7, portal 7 PASS; tower 5.5, bridge 5.5, runes 6) -> research ->
  r4 6 (warm drift, rune glow disconnected by a mid-line comment) -> r5 6.5 (rig itself ~7; materials hold it) -> r6 5.5
  (Box Sharpen banded skies, haloed edges: removed) -> r7 6.5: rig light+grade 7.5; house 7/7 PASS; tower 7/6,
  bridge 7/6, portal 7/6.5, runes 6.5/6 -> PARKED at r7 (7 tries, all >=6; owner's rule) with the material items below.
  Page v9 published (Version 30): https://claude.ai/artifact/MvzXAedcft9tMVoezmdKfL; frames out/arch/v9 on the PC.
- PARKED (return at the end of everything, with research 2's numbers): tower ashlar variety/chips/joints + inside snow;
  bridge snow banks (wind edges, sastrugi) + ochre trim; portal big sigil (break the ring); rune stones: crust albedo to
  match the bridge granite, small stones' floor >= .08 (or no band darkening), signs redrawn as rune-staves; house roof
  snow ripples (0.2-0.5 m, stronger). Plus the zone-1 POLISH LIST above.
- NEXT: stage 5 (generate the whole location: all zones dressed along the camera route, stations placed, the waterfall,
  scattered large/medium structures).
- PITFALL hit 3x this run: a comment appended mid-line swallows the rest of the statements (sign emission unlinked, sky
  desat unlinked, crust nt undefined). Put comments ONLY at the very end of a line; grep '#[^']*; L(' after edits.
- Research 2 (materials; for the return to the parked items): granite ashlar length .6-1.8x, courses 1-2 heights, corner
  blocks 1.5x, blocks +-1-3 cm proud/recessed and +-1-2 deg, joints recessed 2-4 cm with 40-60% AO dirt within 3 cm,
  chipped edges .5-3 cm on 15-30% of edge length (not even bevels), albedo cool sat<=.05 +-12% value/+-4 deg hue per block,
  speckle 2-6 mm, streaks under ledges (noise 1:8), lichen/moss only on tops (n.z>.6) or north faces, 10-20%.
  Snow: plane-clip SDF tops (2-5 deg), leeward cornice lip 10-25% past the edge tapering to ~1 cm (subtract a cylinder),
  wind erosion d += k max(0, n.-wind) k 2-4 cm, hard contact with walls (smooth-min k<=2 cm), voxels <=2 cm, droop 3-8 cm,
  sastrugi ridged noise 1:6, 1-3 cm; shader albedo .85, rough .35-.5, bumps 5 cm + 3 mm, sparkle top .3-.5% Voronoi.
  Runes as rune-staves: only vertical staves + diagonals 35-55 deg, no horizontals, no curves; branches start on a stave
  .3-.5 H; grid = two staves with an X-lattice; pylon = a stave with 2-3 tiers of downward chevrons; books = 3 stacked
  diagonals tied to a stave; width .08-.12 H; chisel-cut ends; jitter 1.5% H / 2 deg; ~10% strokes chipped; a two-line
  straight frame band; emission inside the groove only.
- Open material items: house roof snow a smooth slab; tower bricks too even, inside snow 'toothpaste'; runes glyph
  style 'neon', small stones dark; portal big sigil still clean at distance.

## Stage 5: the whole location (started 2026-11-27, night, autonomous)
Plan (my decisions, owner's rule: critic after each change, research every 3 fails, park >=6 after 7):
1. place.py: the real buildings at their stations in the art pass, blockout boxes hidden: house at (HX, HY, HROT);
   tower + bridge at (TX, TY) over the river (RX_; bridge local x along the span, river centre x=0); portal at (PX, PY);
   rune stones at the 'stones' station. The route passes THROUGH the tower and out over the broken bridge: re-check
   blockout.collisions() and adjust route keys if the square 20 m tower differs from the round 8 m blockout one.
   Then station stills with the stage-7 rig (light.py film + station shots), critic per station.
2. Waterfall (owner: needs a lot of work): own test stage first (waterfall.py), then into the zone (FALL_Y).
3. Dress every zone along the route (dress.py does only the wood frames now): per-zone rules.
4. Scattered large/medium structures in the refs' style along the route.
5. Page + Telegram at milestones; then back to the parked stage 7 items.
- OWNER 2026-11-27 (night, at the terminal): may ask him while he is here (not fully autonomous then); stage 5 gets
  its OWN review page (new artifact, not the architecture history page). Order: buildings into the zone first.
  Gorge at the bridge: he wants BOTH variants shown as stills from the tower station: (A) zone terrain blended to the
  bridge stage's gorge (ledge west at 11 m, flat bluff east at 5 m) within ~60 m; (B) zone gorge kept (24 m V both
  sides): tower + hall on the east rim, bridge raised to it.
- Probe: the bridge script's frame IS the zone's: bridge local origin = (RX_, TY, 0) = (-42.1, 167.4, 0), river level
  0 both; tower centre = bridge x 22.2 = TX -19.9, floor 6 over tz 5.03 = deck 11. Zone west bank ~matches the
  stage (10.7 at -26, 23.6 at -38); the east differs: the zone rises to 24 m by x+34 (the hall would be buried).
  House (-119.2, 317.2, 35.0) rot -140 deg = house.py's frame (station view (8,22,5)->(0,0,2.5) same in both);
  portal (85.5, 135.0, 24.8); stones station cam (-16.75, 99.9, 7) -> (-16.75, 117.9, 2.5).
- Stage 5 v1 (page https://claude.ai/artifact/MrNVKSoafyNi8FfSYP1zLD, own page as the owner asked): place.py puts all
  5 buildings, bakes their modifiers (unbaked: CPU re-ran remesh/booleans before every frame, GPU at 5 %, 6-7 min a
  run), saves out/s5/stage5_<GORGE>.blend (SAVE5=1); reshot.py re-aims shots in a saved scene; light.py STATIONS5 =
  gorge/tower/stones/portal (own SUN, LENS, EXPO). Full res 32 spp: portal 19 s, tower 34 s, stones 56 s, gorge 69 s.
  reshape(): only fine meshes (>=1000 verts in the region) - the ranges' DEM (Grid.002, ~20 m cells) lifted a sheet
  over the river. Waiting: the owner's pick A/B for the gorge.
- OWNER (stage 5): "we have the flight (proliot) and the path: build to them; the gorge may change a little to look
  logical; the low-poly flight renders exist" -> variant A (deck 11 = the route's height), B dropped. place.py
  ROUTE = blockout INTRO keys from the rim to the pier; route_check() (BVH, <1 m = too close) -> tower DOOR now
  (2.4, FLOOR, FLOOR+6.4) (the route passed 0.6 m under the old lintel); ROUTE OK. Cliff scans in the reshaped area
  hidden. reshot.py adds 'wide' and 'side'; place.py adds r1..r7 (the flight's own views). Page v2 published.
  Low-poly flight clips: ~/ff/out/film/intro (WSL home on the PC), labels out/blockout/intro_keys.json.
  NEXT: station framing/light per station, then the waterfall (own stage), then dressing all zones.
- Stage 5 v3-v5 (owner: the gorge by the crossing made no sense; 'you may rebuild ~150 m of relief, it must look
  logical'): place.py gorge() now rebuilds a VALLEY within 90-160 m of CROSS (RX_+15, TY): profile VX/VZ across the
  river's real line (river_x from the water mesh): west bank -> landing 11 m at the bridge -> long slope to 24 m by
  -130 with the road (ROAD: ledge to -55, ramp to 24 m at -125, cut only); east: the tower's terrace 5 m to +72, a
  gentle rise to 24 m by +165; sine wobble off the terrace; cliff scans within 170 m hidden. Page v5.
- Stage 5 v6 (owner: "це краще, продовжуй"): stones row centred 21 m east of the river's real line (stood in the
  water); portal seated on ground_z and shown awake (sc.frame_set(portal.END)); put(name, make, loc) now adopts every
  new root the build linked into sc.collection (the portal's animation pivots were left at the world origin) but not
  objects in other collections (masonry prototypes). Page v6. Known: faint mist-box edges at the portal's base; small
  rune stones dark (parked stage 7 item); stones still 'moss' blockout boxes hidden ok.
- NEXT (stage 5): 2. the WATERFALL on its own test stage (waterfall.py) - research first (GoW-like falls: layered
  sheets, foam, spray volume, wet rock, ice), then into the zone at FALL_Y (the teal placeholder box); 3. dressing
  every zone along the route; 4. scattered structures. Run: SAVE5=1 GORGE=bridge blw -b out/blockout/art_scene.blend
  -P place.py -P reshot.py -P light.py -- film <shots> (~4-5 min); light-only rounds on out/s5/stage5_bridge.blend.
- Stage 5 v7 (owner: "part of it just hangs in the air; check your own work honestly"): groundcheck.py (run after
  place.py EVERY time, before any render is shown): per building 400 base samples -> gap to the ground; every free
  object within 220 m -> its bbox bottom vs the ground. Fixes: ground_z() rays hit the ground meshes only (BVH; the
  old step-through ray fell to the ranges' DEM at -84 m and threw trees 100 m up); pad() levels the ground under the
  tower+hall, house, portal dais, rune row; settle() drops floating small pieces (and the blockout's big rocks);
  blockout ruin boxes hidden within 170 m; the east bank slopes (no shelf) past 30-60 m from the tower. Result: max
  hang 0.37 m (the dais' lower step edge); 9 natural ones (stump splinters, snag ice). Page v7.
  Run: SAVE5=1 GORGE=bridge blw -b out/blockout/art_scene.blend -P place.py -P groundcheck.py [-P reshot.py -P light.py -- film ...]
- Stage 5 WATERFALL (2026-11-28, owner at the terminal; he asked: judge it from the SITE's far frame too, it must read and
  look beautiful from afar, maybe a fall in two steps):
  research (subagent): layered curved sheets (glassy lip -> aerated white, dark gaps, torn alpha edges), boil + foam
  ring, nested constant-density mist ellipsoids (burst + plume), wet rock x.35 albedo + low roughness + coat glaze, ice
  white where bubbly; fakes: uniform width, no churn/mist, glassy or white everywhere, unstretched noise.
  waterfall.py (own stage; `-- sheet|one <view>|one summit|one map`, PICK="x,y;.." to name what is at a pixel):
  two cliff bands (UP: 15 m chute off the plateau, LO: 30 m fanning drop, its lip 8 m to the side), strata/pillar
  walls (a displaced sheet on each band's foot line), bench only round the fall (bench()), valley sides rising to the
  plateau (SIDES) so the cliff stands only at the valley head, 4 sheets + strands per drop, boil mound, churn,
  mists (plume behind the landing), wet halo, icicle curtains, rime, boulders, own dark-teal upper river.
  Critic: stage r1 4, r2 station 5 / afar 4.
  fallsite.py (on out/s5/stage5_bridge.blend -> SAVE5: stage5_falls.blend): the stage turned onto the zone river at
  FALL_Y (ZOFF -.6), zone ground sunk under the patch inside R1 92 m and blended out to R2 165 m, the stage's rivers
  follow the zone's line (river_lo/river_cx hooks), ribbon cut (upper reach -.6), fog sleeves cut near the fall and
  tapered (their box ends stood as walls/slabs), stray 420 m Plane hidden, zone trees inside R1 removed, ring re-seated,
  shot 'falls' (sun 205/30, lens 24). groundcheck: falls none hanging.
  light.py: SUN_OVR='az,el' (try a sun); summit's cut ranges copy and rings only in the vistas (from elsewhere their cut
  face stood as a slab). PITFALL hit a 5th time (a comment pasted mid-line ate move_sun/beams for EVERY shot):
  lintcomments.py now - run it before every render round.
  Zone rounds r3-r7 (critic): summit 5 -> 6 -> 6 -> 6 -> 6.5; station 4 -> 5 -> 6 -> 6 -> 7. What moved it: the summit's
  line of sight cleared of firs, cold self-light in the aerated water and the spray, SOFT spray = many overlapping
  ellipsoids with a QUADRATIC_SPHERE gradient density (procedural density works in Cycles 5 here; constant ones showed
  hard spheres/seams; volume_step_rate 4: falls 187 -> ~110 s, summit ~85 s), the falls shot's sun 205/30, camera 33 deg
  off-axis and lower. Page v8 published (stage 5 page). Remaining (owner's review list): summit fall cold, not tied to
  the gold light; both lips read as straight bars from afar; the ice columns beside the sheet don't read; a cardboard
  ice-spire mountain at the station's top-left.
  Run: SAVE5=1 blw -b out/s5/stage5_bridge.blend -P fallsite.py -P groundcheck.py -P light.py -- film summit,falls (~6 min)
- OWNER 2026-11-28 10:24 (Telegram): waterfall v8 accepted ('Добре, далі обставляти зони') -> NEXT: step 3, dress every zone along the route.
- STEP 3 (dress every zone along the route) - starting notes: dress.dress(sc, route, land, frames, trees_xy, ...) is
  built for the wood lane (blockout.py art mode, frames where the camera flies 2.4 m over the ground); `route` is NOT
  saved in the blend - blockout.py computes it: route = timed(INTRO, INTRO_S, clearance, CLIMB) (line ~354), labels in
  INTRO_LABELS / out/blockout/intro_keys.json. Plan: dresszones.py on out/s5/stage5_falls.blend: rebuild `route`
  without the scene (factor the route maths out of blockout.py or recompute from INTRO), land = ground_z over the
  reshaped GROUND (BVH), then per zone (gorge/valley over the crossing, the river run, the tunnel mouths, the climb, the
  summit ridge; stations: stones, portal, tower terrace, falls valley) its own rules (river: shore ice, wet boulders,
  driftwood; valley slopes: scree, snags; summit: rock outcrops, wind-blown snow) + rocks on the new valley banks
  (the 7 m earthen banks). Each zone: critic per zone frame, groundcheck, page v9+.
- STEP 3 progress (2026-11-28): blockout.py keys mode now saves out/blockout/route.npy + route_q.npy (the flight per
  frame; 900 frames, labels in intro_keys.json); routeshots.py adds k<frame> stills off the flight to a saved scene;
  routecheck.py: camera height over the new ground per frame (the fog sleeves read as 'COVERED' at 19 m - ignore).
  Found: the river run (f500-780) flew between bare 7 m snow banks; the tunnel was the blockout's box over a shallow
  valley; a snow hill across the water below the bridge (place.py valley() used x - river_x(y): the river turns 45 deg
  there) -> place.py river_off(): signed distance to the river polyline.
  riverbanks.py (on stage5_falls -> stage5_river.blend): stratified granite banks (waterfall.strata_face, k .45) where
  a bank stands > 2.5 m, wet at the waterline, thick shore-ice plates, 44 boulders.
  tunnel.py (stage5_river -> stage5_zones.blend): a rock spur ~20 m over the water across the river, an arched bore
  (exact boolean + voxel remesh .45 + strata displacement; shells need recalc_face_normals), icicles off both mouths.
  waterfall.wall's rock face is now waterfall.strata_face(P2, n, s, z0, zt, seed, k, lean).
  Judge the flight frames with SUN_OVR=160,30 (the k shots otherwise take the vista's sun in front: all backlit).
- STEP 3 state (2026-11-28, later): chain (PC, chain.sh / chain2.sh in G:/Claude/ff): place.py (valley: the bridge's
  frame within 25-45 m of TY, river_off() beyond) -> fallsite.py -> riverbanks.py (banks + ice + boulders + slope
  dressing via dress.Pool/settle: grass clumps, shrubs, boulder groups, logs, stumps, snags; 950 objects) -> tunnel.py.
  groundcheck: tower .37, portal dais .37 (as before), river/tunnel/falls none hanging. NOTE Blender exits 0 on a
  Python error: check the logs for Traceback, `set -e` does not catch it.
  Honest state of the river frames (k573-k723, SUN_OVR 160,30): rock banks read; the slopes are still big blank snow
  (grass clumps too small from 3 m over the water) -> next: bigger elements on the slopes (fir groups, rock outcrops,
  snags), the snow hill at k573 (old profile near the bridge's bend), the passes' gold haze is heavy, the tunnel spur
  reads as a smooth dome from the side (craggier top). Then: the climb/summit, the stations' surroundings.

## OWNER'S PLAN for the rest of stage 5 (2026-11-28, replaces "step 3 zone by zone")
1. Frame 900 (the summit vista = the site's main-menu background): show its framing, owner OKs the angle.
2. The river: a FAST, rough river, not a calm ribbon. Refs (private, never commit):
   AllInfoProjects/Реф/{D4050C42-...}.png - a churning turquoise torrent between steep dark banks, white water over
   the whole width, standing waves; and at moments {E06E19DA-...}.png - a shallow mountain stream over a boulder bed,
   white water broken around many wet rocks, rocky shores.
3. Fill the world seen in frame 900 so it looks good from the height. Show it on the site artifact
   https://claude.ai/artifact/4ECzFUuRxgGqc9Ur8Msp36 : add the pre-rendered frame (Full HD 1920x1080) as the main
   menu's background WITHOUT changing anything else, plus a toggle that hides the hero card (name, text, buttons) so
   the owner can look at the whole frame.
4. When frame 900 is approved: render every 30th frame from frame 1 (30 stills of the 30 s flight), the owner reviews;
   every still must be full of detail (use the kits we already built). Grass etc. only where the camera passes close,
   not where it never comes near.
5. Then the full flight render. Later: the fly-off frames when the mouse turns the view (more than 900 frames).
RENDER NOTE (owner): render only what the camera sees, keep the shadows of things behind it. Cycles: Simplify >
Culling > Camera Culling (+ Distance Culling) with a margin, enabled per object (cycles culling flags) ONLY on small
scatter (grass, shrubs, small rocks, debris) whose shadows don't matter off-frame; big casters (trees, cliffs,
buildings) stay unculled so their shadows still fall into the frame. Measure the gain on a few k-frames.
- FRAME 900 ANGLE CHOSEN by the owner (2026-11-28): variant В3 = camera (-150.1, 34.0, 70.0), look az 24 (from +y
  towards +x), el -9, lens 20, 1920x1080, scene frame 0 (portal fallen, stones asleep):
  VISTA=-150.1,34.0,70,24,-9 SUMMIT_PITCH=0 SUMMIT_LENS=20 RES=1920x1080 blw -b out/s5/stage5_zones.blend -P vista.py -P light.py -- film summit
  (copies in G:/Claude/кадри/кадр900_в3.jpg). The tower in 3/4 on the right third, the bridge to its west door, the
  falls behind it, the river bend with the stones. The route's last frames must end on this camera (now they don't).
  The house (-119, 317, 35..44) is NOT seen: 18 deg left of centre, ~6 deg down, 286 m - hidden by the forest band
  (ray blocked by tree.942 / tree.628 ~194 m out), and that spot (x ~620 px, y ~470 px) is under the hero card.
- SOAP FIXED (2026-11-28): the owner asked why the Full HD frames look soapy. Tests on frame 900 (tower crop 1:1):
  no grade = sharp; no volumes = still soft; no Fog Glow = still soft; no Lens Distortion (dispersion .006) = sharp.
  The Lensdist node resampled the whole frame. atmos.grade now mutes it (GRADE_DISP=1 brings it back);
  GRADE_NOGLOW=1 mutes the fog glow for tests. 24 vs 128 samples made no difference (not the denoiser).
- STATIONS MOVED for frame 900 (2026-11-28): place.py PORTAL_AT="x,y,turn" / STONES_AT="x,y,turn" (station shots
  turn with them; groundcheck follows site.* roots). Now used: PORTAL_AT=38,135,-45 (the far bank right of the tower,
  facing SW; in frame 900 at ~(1740,765), fallen planks = asleep) and STONES_AT=-85,135,-15 (a row by the way to the
  bridge's west end - runestones stood by bridges and roads; in frame 900 bottom centre ~(1100,870), right of the
  hero card). Rebuild: PC G:/Claude/ff/chain900.sh. groundcheck: portal dais hangs .37 m max (as before), stones none.
  The rune power lines had no keys in the stage scene (lit at every frame): runestones.sleep_keys() keys them dark
  at 0, run at the scene's end (place.py calls it).
- RESEARCH (2026-11-28, owner asked: a rough river + a living, seamlessly looping main frame + trees in wind):
  river = our own procedural build, not a FLIP sim (FLIP: CPU-only, whitewater doubles bake time, a 300 m river is
  huge, a sim doesn't loop). Rapids' standing waves sit still (USGS Grand Canyon report): the SHAPE is fixed
  geometry (waves behind rocks/narrows, holes below drops, boulder gardens in the shallows), only the surface
  texture flows -> flow-map two-phase blending (Valve, Portal 2) loops exactly when its period divides the loop.
  Loop rule: every moving thing has a period that divides LOOP (noise: W on a circle via sin/cos; falling snow,
  mist, smoke, spindrift: periodic drift; tree sway: sin with periods dividing LOOP, only on near trees). Deliver as
  video, not GIF: WebM + MP4, autoplay muted loop playsinline, poster = the still; 1080p 4-8 s ~1-4 MB. Render as a
  cinemagraph: the static plate once + only the moving layers per frame (no denoiser shimmer on still parts).
- RIVER (2026-11-28, in progress): spikes/north/riverflow.py on stage5_zones -> stage5_flow.blend (PC: rflow.sh vN
  rebuilds + renders frame 900 + k573/613/675/723 into out/rf). 336 m from the falls' pool to past the tunnel; centre
  recentred between the real banks; 145 rocks in the water (90 added in boulder gardens); static standing waves
  + 'foam'/'speed'/'ss'/'tt' attributes; material 'rapids' = two-phase flow (PERIOD = LOOP/3, time = a driver on
  #frame), thin/thick foam. Rounds: v1 staircase of ruled rollers + zebra foam; v2 all white (a snowfield); v3
  turquoise + flat paint-like foam; v4 more white + lumpier. Critic round pending.
- RIVER rounds v5-v9 (critic agent vs the owner's refs): v5 close 5/10 far 3; v6 close 5 far 4 (cyan hue right,
  foam = hard decals); v7 spray .45 = a fog wall over the run (spray now .06); v8 too white; v9 the real cause found:
  the shader's foam noise spanned +-1.5 and drowned the 'foam' layout (foam fell at random) -> +-0.6. Rocks along the
  flight line (route frames 500-790), no snow caps, wet copies of their materials; two forced white bands at the
  bend (RIVER_BANDS world points). Stills judge foam as snow; the motion is the point -> loopshot.py: a 60-frame
  (one flow period) region loop of frame 900 straight to MP4 (MEASURE_ONLY=1 light.py, every keyed action frozen).
- RIVER ACCEPTED by the owner (2026-11-28, «чотко, давай наступний етап») at v10: up to 8 m/s, boils (4D noise on a
  circle, BOIL = LOOP/3), loop test G:/Claude/кадри/тест_петлі_річки_вигин_2с_бурхливіше.mp4 (seam checked 59->0).
  Chain: tunnel.py -> riverflow.py (SAVE5: stage5_flow.blend). NEXT: owner's plan step 3 - fill frame 900's world.
- FILL (2026-11-28): spikes/north/vistafill.py on stage5_flow -> stage5_fill.blend (PC fill.sh vN; lenshide.py hides
  what the lens meets within 30 m - a house stump on the knoll). Critic: bare 4.5 -> f1 5.5 -> f2 6/10. f6: ~2450 firs
  (linked scans, clumped woods, belts past 400 m, smaller trees at wood edges, none within 15 m of the water), 54
  snags, 24 logs/stumps, boulders, crown snow (fir materials key 'crownsnow'; 'snowed' was taken by an older pass).
  Render time varies 106-480 s for frame 900 (PC load?) - watch it. Open: far skyline still a picket line, crown
  snow barely reads, river pale from afar, house smoke, portal base. Shown on the site:
  https://claude.ai/artifact/4ECzFUuRxgGqc9Ur8Msp36 v7 (f900.jpg over the blockout at the summit + «Сховати текст»).
- OWNER RULE (2026-11-28): light and atmosphere may differ per shot - the flight's frames and the menu/station
  stills are rendered separately, so an effect can be on in the flight and off in the menu (first use: the wood's
  sun shafts 'shafts*' hidden for 'summit' in light.py). «такий фокус можна по всюду юзати».
- FRAME 900 v7 (2026-11-28): ranges.py RANGE_PULL=.6 RANGE_LOW=.38 (closer: 1.7x, lower: 2.6x) + backdrop RIDGE_K=.6
  (the rings bow with them; at 1.0 they stood as pale cardboard triangles) -> the sky shows, the plain closes, the
  house is seen through the clearing. Render 2560x1440 SAMPLES=48 (sharper on hi-dpi screens).
  GPU CHECK: OptiX on the RTX 5070, 99 % busy while sampling (2.7 GHz, but only ~70 W of 250 W: memory-bound -
  volumes and a heavy scene), VRAM 11.2 of 12.2 GB (near full: the 300-480 s outliers likely spills). Times for
  frame 900 at 2560x1440/48 spp: ~60 s load + scene prep with the GPU idle, 28 s sync/BVH, 179 s sampling = ~4 min.
  For the flight: one Blender session renders all frames (load once). To cut: LOD2 fir meshes far off, camera
  culling for small scatter (the owner's note), fewer volume bounces.
- OWNER (2026-11-28): frame 900 (menu) renders at 2560x1440 / 48 spp like v7 (sharper); the flight (cutscene) may be
  Full HD. Next v8: mountains closer still (RANGE_PULL .45, RANGE_LOW .28 keeps their height on screen), the sky
  photo's sun with its clouds and rays brought into frame (SUN_AZ=8: the rig turns the photo so its sun stands there).
- FRAME 900 v8 (2026-11-28): RANGE_PULL=.45 RANGE_LOW=.28 RIDGE_K=.6 SUN_AZ=8 (the photo's sun, clouds and rays in
  frame, upper left over the card) - G:/Claude/кадри/кадр900_v8_сонце_гори_ближче.jpg, on the site v9. 737 s to render
  (v7 240 s): check the VRAM before the flight. Left to fix: a pale diagonal streak in the top-left corner, a dark
  wisp at the left edge, a dark puff right of the tower.
- FRAME 900 v9 (2026-11-28): CLEAN_SKY=.85 SKY_SOFT=0 - atmos.grade lays the environment pass (the sky as the camera
  sees it, no air in front) over the sky, masked by that pass itself (bright on sky, 0 on surfaces), eroded 3 px and
  softened 2 px (a Depth mask salted the ranges seen through fog; the raw edge drew a dark line round them). Crisp
  clouds, the valley fog untouched. Full command (2560x1440):
  CLEAN_SKY=.85 SKY_SOFT=0 RANGE_PULL=.45 RANGE_LOW=.28 RIDGE_K=.6 SUN_AZ=8 SAMPLES=24|48 VISTA=-150.1,34.0,70,24,-9
  SUMMIT_LENS=20 SUMMIT_PITCH=0 RES=2560x1440 CLEAR_TO=-118.5,316.5,39.5 blw -b out/s5/stage5_fill.blend
  -P ranges.py -P vista.py -P clearline.py -P lenshide.py -P light.py -- film summit
  Still to fix: a pale wedge in the top-left corner, a dark wisp at the left edge (~y 200), a dark puff right of
  the tower; render time 135-430 s at 24 spp (unstable: VRAM).
- OWNER 2026-11-28: frame 900 v9 accepted («Гарно, мені подобається»). Next (plan step 4): fix the corner wedge and
  the left wisp, end the route on the В3 camera, cut VRAM/time (LOD2 far firs, culling of small scatter), then render
  every 30th frame of the flight at Full HD for review.
- STOPPED for the day (2026-11-28, owner). Frame 900 v9 is approved and on the site (v10). OPEN for tomorrow:
  the pale wedge in the top-left corner (x<60, y<160 of 2560x1440) and a dark wisp at the left edge (~y 250).
  Ruled out: the sun beams glare, every volume (NOVOL), lenshide (trees, stump, curves), the sky photo's ground
  (its sun's natural elevation is 4.6 deg, SKY_EL tilts it to 12: horizon stays low). Without the compositor
  the wedge is faint and the wisp gone; with GRADE_NOGLOW=1 (Fog Glow muted) both vanish -> the Fog Glow
  glare (FFT) draws them. atmos.py now takes GLOW_TYPE (default 'Fog Glow'); GLOW_TYPE=Bloom did NOT change the
  result - check whether 'Bloom' is the type's name in Blender 5 (no error was printed), or mute the glow for the
  summit only / crop. lenshide.py now also unhides viewport-hidden trees and checks curves by bounds.
  Also open: VRAM near full (render 135-740 s), end the route on the В3 camera, then every 30th flight frame.
- OWNER 2026-11-29: NEVER render the whole flight without his OK (ask first). The route ends elsewhere than the
  new В3 camera; instead of re-routing, hide the jump behind a light flash (засвіт): either (1) flash entering the
  tunnel, then ~0.5 s of the camera settling into В3, or (2) flash at the top of the climb after the tunnel. Asked
  which; recommended (2): the camera rises over the crest into the low sun (SUN_AZ 8) - a natural flare.
- OWNER 06:54 (Telegram): option (2) - the flash at the top of the climb after the tunnel, then settle into В3.
- FRAME 900 v10 (2026-11-29): the corner wedge + wisp are in the tilted sky photo itself (crisp under CLEAN_SKY;
  glow or not). Fixed by retouch.py after the render: the corner (150 x 300 px of 2560x1440) replaced by the sky
  right of it, mirrored, feathered 14 px - for the still and every loop frame. v10 = GRADE_NOGLOW=1 + retouch.
  VRAM (owner's Task Manager): 11.2/12 GB dedicated + 2.0 GB spilled to shared memory -> renders slow 2-3x.
- FLASH CUT (owner chose option 2): flightcam.py writes out/blockout/flight_cam.npz (route to 857, cut at 858 to
  7 m behind and 2.5 m under В3, ease-out settle to В3 by 899; flash +3.5 stops 842-874). routeshots.py
  FLIGHT_CAM=1 uses it (and sc['shot_expo']); light.py gives k-frames >= FLASH_CUT the summit's look and adds the
  flash stops to the rig's base exposure.
- RENDER ECONOMY (2026-11-29), 3 flight frames (k120 wood, k675 river, k885 settle) Full HD 24 spp:
  base 387/1061/277 s (30.6 min) -> PERF=tex2k,adaptive,nomb,cull + SKY=..._4k: 112/78/111 (6.6 min) -> + slim.py
  (stage5_slim.blend: 96 duplicate image loads merged, 74 snow skirts + 2 heavy meshes 13.1 M -> 0.6 M tris):
  70/55/53 (4.5 min) -> owner turned his GPU undervolt off: 63/49/~100 (k885 = summit look: clouds, rings, volume
  bounces; varies 53-100 s with VRAM at 11.2 GB). scramble + volstep: no gain (dropped). Same pictures at 1:1.
  Plain-scene GPU reference: 103 W @2690 MHz undervolted -> 141 W @2880 MHz stock, 10 % faster; Cycles path
  tracing never fills a GPU (latency bound): ~140 W of 250 is its ceiling here, our scene 50-90 W.
  Estimate for the whole flight now: ~15-17 h. Next cuts: half-float 16-bit maps, 16 spp, 1600x900 (owner's call).
  Tools: scenecost.py (triangles/images/volumes), slim.py, bench.sh (PC, GPU every 30 s), gpuref.py (scratchpad).
- PC run scripts now kept in spikes/north/pc/ (bench.sh, every30.sh, gpuref.py; copy them to G:/Claude/ff).
  Review render started: every30.sh p1 = frames 0..870 step 30 + 899, Full HD 24 spp, final look + economy,
  out/every30/p1 + G:/Claude/кадри/проліт_кожен_30_p1.
- OWNER (2026-11-29, watching every30 p1): finish the 31 stills, then go through EACH frame's problem; the route
  may need fixing (black frames = the camera inside an object/texture; after leaving the house the drone flies
  too high over the ground); fill the big empty places; re-render the same 30 frames (~30 s each) and show before/
  after - several rounds are fine. Found so far: k150/k180/k210 near-black (the first vistafill planted firs in
  the wood lane - vistafill now keeps a 9 m corridor round the low flight, FILL_CORRIDOR); light.py now sets a
  shot's look once per run of same-look shots (idle-GPU gaps between frames).
- OWNER IDEA (2026-11-29): a "broken wood" zone before the tower (~frames 240-400): windthrown trunks lying one
  way, rootplates torn out with earth, snapped snags with split tops, rocks and torn-out blocks, logs under snow -
  the flight then runs house -> living wood -> broken wood -> tower + bridge -> river; low pieces keep the camera's
  way open near the tower (no tall firs there). Build it from the stage-3 vignettes kit after the route fix.
- REVIEW p1 (2026-11-29, 31 stills, 19 min): per-frame problems in the chat log; routecheck: the camera ran 0-1.9 m
  UNDER the reshaped wood's ground on frames 135-225 (black k150-210), 4-5 m over the slope after the house
  (owner: too high), 1-3 m off the bridge's pier (k480/k510 blurred dark snow), the climb banked hard (k810/k840),
  dark lines in the sky = Sun Beams glare with the sun just off frame (k810), the portal awake (k870/k899), the
  photo sky's grain under CLEAN_SKY on flight frames. Round p2 fixes: flightcam.py CLEAR height bands (needs the
  scene) + ROLL_KEEP .35 from 795; routeshots FLIGHT_CAM -> frame 0; light.py: no beams on k-frames, sky blur 3 and
  no clean sky before the cut (atmos.CLEAN per shot); vistafill corridor. PC: round.sh V (fill, slim, flightcam,
  every30 with live copies to G:/Claude/кадри/проліт_кожен_30_V). Next round: the broken wood, river banks, the pier.
- REVIEW p2 (2026-11-29): the wood frames 150-210 fixed (camera lifted up to 4 m); the portal asleep in the flight;
  still wrong: dark straight lines across the sky at k810 = the faces of fog_low / fog_mid / river_mist seen 3 m off
  (not the sun beams) -> atmos.soft_box fades those boxes over 14 m at the sides and the top 60 % (density moved to a
  Value node, still scaled by fog_mul); the climb's roll still strong -> ROLL_KEEP .12. Round p3 adds the broken
  wood (brokenwood.py: rootplates, tall stumps, logs, leaning trunks, arches, boulders along frames 240-380, the
  trunks along BROKEN_WIND 60 deg, two in three standing firs there felled). PC: round.sh p3.
- OWNER REVIEW of p2 (2026-11-29), to do (in this order of rounds):
  * 120-210 the wood: the camera weaves with nothing to dodge -> fly straight, and near the end put a hero piece
    (a rock / a fallen tree / a big trunk) it visibly swerves round; more small detail round the lane.
  * 240-330: much empty space -> fill; the background can come from a fast generator of areas (dense firs, rock
    fields, dead/dry wood stands); fill and re-render only the frames that see it.
  * 450 (leaving the tower) and 510: the bank cliffs by the bridge look awful -> nicer rock, and rocks + all our grass
    kinds over them and along the flight there.
  * water: fine.
  * 600: triangles and a line in the air -> artefact (find it).
  * the tunnel (720): an obviously artificial clean arch -> a natural, irregular bore; grass on the cliff, trees and
    detail behind it.
  * 780 (out of the tunnel): nothing there -> a wood you can't see through and other dressing, no empty location.
  * 810: artefacts again (p3 has the soft fog boxes - check).
- ROUND p3 stopped at k360 (frames 40-50 s: soft_box made the fog heterogeneous, +20 s a frame -> replaced by a fog
  fade on the climb, light.py: fog_mul x (1 - (f-795)/35) on k-frames, back at the cut under the flash; SOFT_FOG=1
  keeps the old way). Broken wood read as twigs at 20-50 m -> x1.35, up to 140 pieces.
  ROUND p4 (REBUILD_RIVER=1 round.sh p4): riverbanks from above the bridge (RB_FROM 30), the tunnel's bore natural
  (lumpy, lopsided, wilder at the mouths, displacement x2), riverflow, vistafill, brokenwood, areafill (flight
  cameras over 240-330 and 780-840: fir stands / rock fields / dry woods by a large noise), slim, flightcam
  STRAIGHT 110-205, heropiece (a rootplate with boulders where the straight line would go after 205), every30.
- OWNER (2026-11-29): design the site's STRUCTURE now, then finish the world under it. Stations in scroll order,
  each hop short (80-150 m), fast and smooth (1.5-2 s, eased, no sharp turns), both directions pre-rendered; the
  station's background must look good. Ideas: rune stones that collapse = Kness projects; the portal opens into a
  separate (maybe 2D) projects scene; the waterfall (green it) - hovering a social link makes the falls' spray form
  its icon; the house and the tower + bridge interactive too; an old tree with carving in its bark. Test cheaply:
  place stations + cameras, render the hops with main structures only (Eevee, no wood/fog/fill), put them on the
  blockout page artifact, owner scrolls, then dress the world. Owner may send a reference site.
- OWNER (2026-11-29): hops between neighbouring stations 0.5-1 s (s1spa: 1.3-2.4 s) -> 15-30 frames a hop, so the
  stations must stand close and each hop be a smooth eased line/arc. s1spa.dev structure (analysed): gate -> hero ->
  services -> a FORK (about | projects) -> projects as 3D objects + an archive corridor (one monitor per project,
  prev/next, fullscreen, esc back) -> contact; HUD "SEC 0x/05". Our plan: the portal is our fork - "далі" keeps
  flying, "увійти" opens a separate 2D page with all projects (rich UI); the portal itself carries some info.
- OWNER PLAN (2026-11-29, agreed): 1) texts first (docs/STATION-TEXTS.md v1 by the design chat is the base; the
  portal carries the stack + "enter -> all projects"; long text: the wheel scrolls the panel while the frame holds,
  at its end the next notch flies on); 2) frame 900 = a minimap: markers on the real places (screen positions from
  the В3 camera), hover lights the place, click flies there; 3) any-to-any: neighbours by direct hops (0.5-1 s),
  far jumps via the summit hub (each station: a "rise" and a "dive" clip ~0.5 s); HUD counter + rune rail;
  4) test build: stations placed, hops rendered low-res/low-fps with main structures only, put on the site with
  FINAL texts and FINAL UI (design chat); 5) then restore the world, finish it under the stations, final render.
  Round p4's every30 render skipped (GPU for the structure test); its world steps are kept.
- OWNER (2026-11-29): station framing - the place on the RIGHT, the text on the LEFT (stations.py SUBJECT_X .66);
  later: the rune stones should show they can be hovered. The 900-frame flight is NOT needed now: first place the
  stations and make the text, its placement and its animations FINAL. Text animation style: Midgard / God of War;
  research it (agents allowed); animations must never move other text (no reflow on hover: transforms/opacity only).
- TEST BUILD (2026-11-29): spikes/film/ (page by an agent: final texts v2, TEXT-MOTION A1/A3/A5/A6/A7/A8/A9/A11/A12,
  wheel scrolls the panel then hops, hub jumps via the summit, HUD + rail, minimap, hotspots, copy email; zero layout
  shift checked) + stations.py (6 stations, place framed right; minimap and spots exported) + 18 hop clips rendered
  in Cycles 8 spp 960x540 with persistent data (2.5 s a frame; Eevee re-synced 8000 objects: 55 s) on the simplified
  world; padsmooth.py levelled the pits round the portal and the stones (pad eased out over 26 m); lite.py ->
  out/s5/stage5_lite.blend (only ground + buildings: opens in ~27 s). Published on the site artifact v12.
  Known: the summit still is the real frame 900 while the hops start from the simplified world (a jump at the summit).
- SITE TEST v20-v24 (2026-11-29/30): fire text - one ignition per letter from the hand (it re-lit on every stroke
  sample: letters flashed through), titles x0.22 slower; burnt = pale ash readable on the dark panel (card titles'
  color-mix ink came back as oklab numbers -> 'dark' -> black ash; colours now read through a 1px canvas); DOM
  hand-over waits for the letter's own slow front; cursor = «Іскра» (js/cursors.js, 5 designs, ?cur=1..5); panel
  scrollbar hidden. Headless burn check: ?dev&go=<id>&burnsel=<css>&burnskip=<s>.
- STATION CAMERAS (owner, 2026-11-30): falls (210, 80 m, aim -1, 4 m over the land), portal (230, 19 m, aim 1.6,
  0.6 m over the snow) - low, looking up. stations.py `gh` (7th LAYOUT value) = height over the land by ray cast;
  CAM_TRY='{name: [station, az, dist, up, lens, aim, sx, gh]}' renders options to out/site/try. "Lower" = nearer the
  ground (memory camera-lower-means-ground). Hops NOT re-rendered (the owner: dress the map first, render after).
- NEXT (owner, 2026-11-30): 1) dress every station frame (baseline: PREVIEW_FULL=1 STILLS_ONLY=1 stations.py on
  stage5_fill -> out/site/full/), critic per station >= 7; 2) then the flight zones (areafill speed, banks/grass at
  the bridge, tunnel detail, fill after the tunnel exit); 3) re-render stills + hops, then the flight - only with
  the owner's OK.
- BASELINE (2026-11-30): six station stills from the FULL world (stage5_fill, PREVIEW_FULL, 32 spp 1920x1080,
  ~1 min each; one run hit "out of GPU memory" at once, the retry went through) -> out/site/full/, sheet
  G:\Claude\кадри\станції_повний_світ_до_прикрашання_v1.png. ZFIX pins the falls (z 3.8) and portal (z 6.1) cameras
  (a ray cast hit the fog boxes and threw them into the sky). What each frame needs:
  * all: the scene's flat grey light -> the station light/grade (light.py look per shot, the per-shot rule);
  * stones: a bare flat snowfield foreground, the wood edge a dark wall -> drifts, rocks, dead grass, a few snags;
  * tower: bare snow slope in front -> rubble from the tower, broken wood (the owner's idea), drifts;
  * falls: a grey spray-volume blob left of the falls (bad), cliffs flat dark, plain pool -> real spray/mist, ice
    on the pool, rocks at the foot, light on the water;
  * portal: good start (trees, sky) -> foreground snow bare: rune stones / footprints / rocks near it;
  * house: seen from above over a plain -> fence, woodpile, path, smoke from the chimney;
  * summit: the site uses the approved frame 900 (v10) - untouched.
- STATION DRESSING (2026-11-30, stones first): stationfill.py (-P after ranges.py, before siteshots.py + light.py film)
  dresses a station frame. Random noise scatter (v1-v7) was rejected by the owner: "a lot of objects but they don't
  read, thrown about anyhow - it must be BEAUTIFUL"; the owner wants detail everywhere 15-500 m but at different
  strengths (bare / v1 sparse / v2 medium / v3 dense round the ruins), big rocks visible, nothing as random noise.
  NEW WAY: an art-director agent writes a placement plan in frame pixels (spikes/north/plans/plan_<station>.json:
  items {kind, px, py, size, count, spread, aim_px}, paths, density zones) from the lit undressed frame + the GoW
  refs; stationfill PLAN="G:/Claude/ff/out/site/plan_{k}.json" casts each pixel to the ground and places heroes
  (outcrops, boulders, logs, firs/larches, drifts) with clusters of grass/fern/scree round them; the ambient fill
  follows the plan's zones, nothing on the paths. Hero rocks: settle mode 'median', barely sunk (v8 buried them to
  their tops on slopes). Fixed on the way: white snow plates under plants (no skirts now), white cones at the fill's
  trunks (trees sunk 0.45 m near the cameras), floating drift slabs at the bridge (hidden), dunes at the stones.
  Last: a quick check (SFILL_STEP=40, 960x540, 8 spp) -> G:\Claude\кадри\руни_план_камені_проба_v9.png: the rocks
  read now. NEXT: full run of the plan (SFILL_STEP=4, Full HD 32 spp ~20 min), whole-frame review + critic, the owner;
  then plans for tower, falls, portal, hut the same way. The ray stage (8 min) could be cached per station.
  Watchdog: pc/renderwatch.sh with every render (memory render-watchdog); renders with PROFILE=1.
  OWNER (2026-11-30, end of day): "кадр v9 гарний" - the plan approach is the way; finish it tomorrow (full run).
- STONES DONE-ish (2026-12-02): v12 the owner "мені подобається"; v13/v14 the bridge aged (agebridge.py, AGE=1.5:
  streaks, grime, moss/lichen, worn edges, silver timbers, faded ochre, blocks settled + a few top stones gone);
  owner on v14 "по візуалу кайф". Known: a horizontal fog-box line across the hill behind the bridge (fix later).
  The owner's red/green marks on v11 applied to plans/plan_stones.json. Ray stage cached (out/site/rays_<k>_<step>.npz).
  NEXT: the same method for tower, falls, portal, hut (memory station-dressing-method).
- ALL STATIONS DRESSED (2026-12-02, the owner: "все виглядає чотко"): stones v14 (aged bridge), tower v1, falls draft v4,
  portal draft v2, hut draft v2 - frames in G:\Claude\кадри\<Руни|Вежа|Водоспад|Портал|Хата>. Fast rounds via
  pc/station.sh (memory fast-station-rounds): ~6 min a station instead of ~20. Plans in spikes/north/plans/.
  Open small items: the fog-box line on the hill behind the bridge (stones); the blue rune seam under the stones
  (owner to decide); falls cliff top a bit bare (4 plan items found no ground).
  NEXT (plan step 2): the flight zones - dress what the flight camera sees (banks/grass at the bridge, the tunnel,
  the wood after the tunnel exit, the per-frame review notes), check with every-30th-frame drafts.
- TEST SITE (2026-12-02): https://ifoxp.top/test/ -> /test/film/ (spikes/film) and /test/portal/c/ (the projects page
  of the other session; the portal's "enter" links there, it links back). noindex, no cache. Update: tools/deploy-test.sh
  (builds FROM ifoxp-site:prev = the live image before the test, adds /test, recreates the app container; ~1 min).
  WARNING: `docker compose build` in this folder would now fail (world/dist went to the archive) - deploy only via
  tools/deploy-test.sh until the new site replaces the old one. The test page still shows the old lite-world stills
  and hops; refresh them when the final stills/hops exist. Interactive plan: docs/INTERACTIVE.md (owner agreed:
  masks + depth + emission passes in every final still, tiers for weak hardware).
- SITE LIFE (2026-12-02): js/life.js on the film page - snow (far motes + tumbling unique crystals, travelling gusts,
  brightness-aware, pointer parallax, faint trail on the nearest), drifting mist, tiers ?life=0|1|2. PROMISED to the
  owner once the final stills export depth: far flakes hidden behind nearer trees/rock by depth, and a snow veil
  thickening with distance (docs/INTERACTIVE.md).
- FLIGHT ZONES round 5 (2026-12-02, evening; STOPPED - the owner wants the PC free, no renders until he says):
  FRAMES=180,210,570,600,630,660,690,810 ./flightdraft.sh dress with the 3D height-aware lane. Done: k180 131 s,
  k210 78 s, k570 114 s, k600 24 s -> G:\Claude\кадри\Проліт\чернетка_v7 (only these 4; stale copies removed).
  k630 hung at "Sample 0/16" for 12+ min (GPU 100%, 10 GB, ~50 W, Blender 15.5 GB RAM) -> killed blender.exe only.
  Not clean, not shown: k180 the wood floor still bare snow (the lane fix alone did not bring cover - check the plan
  pixels / ground hits there); k570 gorge floor still mostly bare + a thin dark line across the frame (rope/edge?).
  NEXT when the PC is free: 1) k630 hang - likely the gorge mist volume around the lens (as the falls spray hang):
  try volstep / hide river_mist for k* frames within ~15 m, render k630 alone with PROFILE=1 + watchdog;
  2) k180/210 floor + k570 gorge floor (pixprobe the plan pixels); 3) rerun 630/660/690/810; show only when clean.
  Then: final stills from stage5_dressed with masks/depth/emission, hops overnight, the 900-frame flight on OK.
- FLIGHT ZONES rounds 6-9 (2026-12-02, 19:40-22:25), last: G:\Claude\кадри\Проліт\чернетка_v11 - NOT clean, not shown.
  Fixed: river_mist counted as water (stationfill `water` list) -> the whole gorge floor "wet" (bare) and river rocks
  set on the mist's top; the hero pad (pitpad.v11, 5 m over the land at k180-k210) not in GROUND -> plan heroes buried
  under it; lane: nothing within 1.2 m + r of the lens (4 m swept everything under the camera); fog sleeves rebuilt as
  one tube (atmos.tube_sleeves) + fade near their tops (tube_fade); snow on the bank rims (atmos.bank_lips);
  banksnow.py lifts the land behind the bank rims (the trench there, <= 2 m); renderwatch exits on a stuck sample
  (HANG, k630 sat on Sample 0 for 12 min once - alone it renders in ~70 s); flightdraft copies only this run's frames.
  Tests: HIDE=fog_low and NOCOMP=1 both still show the line -> not fog, not the compositor.
  STILL OPEN: 1) the thin dark line along the gorge bank (k570 y~235/540, k600 along the right bank's top): sits on
  Grid.001 just above riverbank.R0's rim (probe: rows 466-471 Grid nz .7, 472+ riverbank); the trench under the rim
  (land 3.53 under a 5.02 rim) was filled and the line stayed -> next: render k570 with riverbank.R* hidden (HIDE=
  riverbank) to see if the line is the rim itself; if yes, look at the rim from the side (a thin back-facing strip?).
  2) k180's foreground still bare (134 grass placed somewhere else): pixprobe after the round, see where the fill
  spots on pitpad go (ray cache key has no ground set; check spots on pitpad exist; maybe plan_level 0 there).
  Tools: scratchpad crop.py / shadowprobe.py / bboxprobe.py / stackprobe.py were ad hoc (copies on the PC in ff/).
- FLIGHT ZONES round 10 (2026-12-03 morning) -> G:\Claude\кадри\Проліт\чернетка_v15 (all 8; v12-v14 = line tests).
  THE DARK LINE along the gorge banks FIXED: it was riverbank's own top quad strip - strata_face tucks the face back
  into the land with a smoothstep, whose end is level, so the last row stood ~60 deg steep facing off the low sun
  (HIDE=riverbank: gone; riverbanks with no shadow: still there; probes: line rows = the first riverbank rows).
  Now u^2 (flattest at the rim): strata_face(round_top=True) in riverbanks.py, and banksnow.round_tops() re-shapes the
  existing faces (o['rounded']). The falls' wall keeps the old profile.
  k180: the camera skims only 1.2 m over the hero pad (path z 15.9, pad 14.7), so the lane's flat "1.2 m under the
  camera" left nothing - now half the camera's height over the ground (<= 1.2 m); logs' target is a length (they read
  as 9 m posts), twigs lie (.25 m); plan heroes in the lane step aside (up to 8 m) instead of being dropped; stationfill
  prints what the lane turned away per frame. NOT yet in stage5_dressed (next dress).
  k630 hung again in the 8-frame batch (VRAM 10.8-11.5 of 12 GB) - alone it renders. renderwatch HANG 240 -> 600 s
  (Cycles logs nothing between "Sample 0" and "Finished": slow frames looked hung).
  Still to fix: flat dark-blue patches on the snowy river (k570, k600, k660 - submerged rocks?), k810 a dark blob along
  the bottom edge + 2 black specks in the sky top-left.
  SPEED (the owner: "find what slows it"): dressed drafts 960x540 16 spp take 60-146 s a frame (the undressed world
  did Full HD 24 spp in 50-100 s) -> pc/perfvar.sh: k180 + k570 per variant base/novol/nofar/nofill/tex1k, time and
  VRAM peak -> out/perf/summary.txt (light.py PERF tokens nofill, nofar, tex1k added; blw passes NOTUBE).
- SPEED + VRAM (2026-12-03, 10:00-11:00; the owner: "find what slows it, the scene must fit the card"):
  measured with pc/perfvar.sh (variants, VRAM trace every 2 s) + Cycles' own stats (`-- film kNNN --cycles-print-stats`
  goes AFTER `--`; CYARGS= in perfvar). Found: (1) the scene did not fit (Cycles 12.4 GB, 11.5-11.7 of 12 GB on the
  card, times jumping 2-8x run to run); (2) 1 009 425 emitters in the light tree - the ground's, the water's and the
  runes' glow sampled as lamps; (3) the broken wood (1276 unique pieces, 12 M tris) and stationfill (5.8 M) never culled
  (light.py's _in_site counted them as stations); (4) post.v11 subdivided x4 (7 k -> 1.86 M); (5) 54 duplicate image
  loads; (6) setup: lenshide 4 min per run (k frames far from the summit don't need it), atmos.banks 35 s (24 x
  bpy.ops sphere_add in a 56 000-object scene). An empty cube scene takes 2.2 GB (0.9 GB is Windows).
  Fixed: slim.py `-- heavy=60000 target=30000 save=...` (protects riverbank/pitpad/fallground, x4 within 12 m of the
  path) now runs at the end of flightdraft.sh dress; light.py PERF tokens nolamp / cullwide / sub3 (+ nofill nofar tex1k
  for profiling) - flightdraft + every30 use cull,cullwide,nolamp,sub3 (station.sh NOT yet: check the runes first);
  lenshide skips shots < k800; atmos.banks via bmesh + bpy.data; atmos.sky reads the HDRI with foreach_get; light.py /
  atmos.apply print TIME lines with PROFILE=1. All checked pixel-to-pixel (pixdiff: mean <1.2/255, worst blocks = noise)
  and by eye; pairs for the owner in G:\Claude\кадри\Оптимізація\ (до / після / поруч).
  Results (960x540 16 spp): k180 104 -> 48 s, k570 42 -> 16 s (2nd frame in a run; the 1st pays ~35 s of sync);
  times now steady (k180 48.3/49.3/49.4); one-frame test run 477 s -> 97 s. Cycles k570: geometry 1.40 GB, textures
  1.62 GB, the rest (OptiX BVH, path states - bigger with volumes -, denoiser, context) ~6 GB; VRAM peak k570 11.65 ->
  10.06 GB with cullwide; k180 (beside the broken wood) still 11.59 - the next lever if it hangs: decimate the broken
  wood's far pieces.
- AUTONOMOUS (owner, 2026-12-03 ~11:00, away): "в автономному плані доходь до 5 - переходи між станціями, рендер
  уночі". No questions; critic >= 7 before anything is shown; research every 3 failed tries; park at 6+ after 7.
  Order: (1) flight round 11 (dress 10:58 with slim + k180 lane, 8 frames) -> review + critic; (2) fix the flat blue
  patches on the snowy river (k570/600/660) and k810's dark bottom blob + 2 sky specks; (3) Full HD 24 spp timing:
  3-5 consecutive frames in the wood (k180..) and the gorge -> the flight's real estimate + VRAM at FHD; (4) station
  stills from stage5_dressed (final, with masks/depth/emission passes) - check nolamp on the runes (stones) before
  station.sh gets the new PERF; (5) the hops from stage5_dressed overnight (stations.py; old 18 clips were on the
  simplified world, Cycles 8 spp 960x540 persistent data). Telegram summary at the end.
  OWNER (2026-12-03 ~11:05) refined: the site first (stations + hops), the 900-frame flight video LAST. Do NOT render
  the FINAL hops without his OK - prepare everything, test drafts + critic, then ask in Telegram. Hops MUST carry the
  masks for a living site (depth; water / grass / snow / emission masks) like the final stills. Hops cross two
  stations' looks (light.py SUN / EXPO / DFOG / LENS per station): blend the look along the hop, no jump.
- FLIGHT ROUND 12 (2026-12-03 11:24, all 8 frames in one Blender, no hang: k180 55 s first, others 4.6-17 s) ->
  G:\Claude\кадри\Проліт\чернетка_v17. Lane: low cover under the path (scale x.45 instead of none). Line + blue holes in
  570/600 gone. CRITIC 5.6/10 (690: 7; 180 5, 210 6, 570 5, 600 6, 630 6, 660 6, 810 4). PARKED (the owner: site
  first, flight last) - the critic's list for the return: (1) flat unshaded "holes": 660 blue spoon 695-915,475-540 +
  rock tail 535-605,415-450; 810 black trapezoid 80-460,510-540 (= rapids water in shade, probe: rapids at 32-44 m,
  normals down); 180 black leaf/stick cards 250-830,270-500 (smaller, brown, buried); (2) the river reads as a white
  snow road in 570/660 - carry the ice/water channel of 630/690 down the gorge; 570 bank wall = stockade striations,
  world edge 0-40,180-230; same-blob rocks; (3) 810: 2/3 empty sky, grass band = hedge (vary height); (4) forest
  left halves crushed black (180/210: thin mist/bounce); smooth pillow mound 10-215,370-540 (180); translucent tuft
  840-940,340-470; (5) a hollow "barrel" log with a pink inside (600 555-605,155-190; 570 95-155,165-200); pyramid
  low-poly far peaks (600/630); 630 flat snow slab with a dark rectangle 683-700,155-185 + red dots ~930,30; 690 black
  cave mouth, a vertical seam x~690 y230-275, oversaturated red specks; 210 log end face flat pale orange.
- HOPS + PASSES (2026-12-03, autonomous): passes.py (PASSES=1 in light.py): z, emit, object index -> out/passes/
  <preset>_<shot>.exr (half DWAA multilayer, Render Result save_render) + out/passes/ids.json (1 water, 2 falls water,
  3 vegetation, 10+i each runestone with its crust, 20 tower, 30 portal, 40 house, 50 bridge); passview.py (OIIO) ->
  .depth/.emit/.index/.idN PNGs. hopshots.py: site.json's hops (stations.py's eased line + lift arc, slerp, lens) as
  light.py shots H.<a>-<b>.<iii> + sc['hop_mix'] (JSON) -> light.py blends sun / exposure / sun colour+energy / fill /
  sky / fog / haze / depth-fog / lens along the hop; show/hide logic from the nearer station. light.py ONLY takes
  'H.stones-tower.*' prefixes. PC: hopdraft.sh (HOPS=a>b,c>d HOP_STEP=4 SAMPLES RES PASSES) -> out/light/film_H.*.png;
  blw passes PASSES HOPS HOP_STEP NOTUBE. OPEN for the owner: scene time during hops (water shaders on #frame, grass
  wind) - frame_set per hop frame would also move the portal's assembly animation (stations.py renders it at 150).
- ONE-WORLD STILLS (2026-12-03 afternoon, autonomous): stills.sh renders the 5 stations from stage5_dressed (falls alone
  with volstep - on the others it thickened the haze). stationfill: VIEWS/others_see - a piece dressed for one frame
  stays out of the OTHER stations' frames (counted as 'view:<kind>'), with its reach (a far plume beside the portal's lens
  leant over the frame: v2 blocked) and a 2 m+ zone round each lens, but pieces under 30 px there stay (all the tower's
  grass had gone); KEEP = {'stones': site.bridge} - the own far tufts (1-5x) may not cover it (a reed bed did, v3);
  a station's own PLAN beats the flight lane (CUR['plan']): the flight passes 2.3 m from the hut's lens (frame 59, path
  1.3 m over the ground) and had flattened its framing rocks. FLIGHT TODO at the return: lift the path over the hut's
  corner rocks (frames ~40-70). Critic v3: portal 8, tower 7, falls 7, stones 6, hut 6.
- OWNER 2026-12-03: before any final render, compare 1920x1080 at 16 vs 32 samples (time + quality side by side) on a
  station and a hop frame; he picks.
- STATION ROUNDS v1-v7 (2026-12-03, one world): critic v7 tower 7, falls 7, portal 7, hut 7 -> showable; STONES 6 after
  7 tries -> PARKED with the critic's list: bottom-left boulder too tall with a blown-out snow pillow (0-215,340-540),
  dry grass/seedhead clump behind the stones (350-470,140-270; plan density level 2 at 840,440 px asks for grass there),
  over-bright snow wedge top centre (640-770,10-140, the wood behind the bridge is gone since v6), small clutter left
  mid-ground, the rune line broken in three. (The haze is NOT the perf switches: hazetest without cullwide/nolamp/sub3 is
  identical.) Station drafts: G:\Claude\кадри\Станції\<shot>_чернетка_v7.png. Next: hop drafts (hopdraft.sh: DRAFT=,
  VOL=1 for the falls hops -> G:\Claude\кадри\Переходи\<draft>\<a>-<b>.<iii>.png; B>A = A>B mirrored).
- HOPS round (2026-12-03 evening, autonomous; the owner: "autonomous until the final hops start", 16 samples, the world
  moves along a hop). hopshots.py: the path solver raises the arc over every solid box the lens would enter (1.5 m
  clearance; pieces under 1.2 m ignored), tries steeper "crane" arcs (sin^e, e 1/.7/.5/.35) and sideways bends (+-30/60/90 m)
  and keeps the cheapest clear one (height + .7 x bend): portal>house 48 m with a 30 m bend (was 110 m over the tower),
  falls>portal 30 m; the extra height tilts the view down (atan(extra/120)); hop_mix carries the metres over the line ->
  light.py thins the rim's fog banks (atmos BANK_SCALED, fog_mul bank_k = 1 - .67 min(1, up/40)): from a hop's height they
  lay as a dark wall along the plateau's edge (test: BANKS=0 clean, BANK_D .002 soft). The fog lakes are NOT it (LAKE_SOFT
  env added, no change). light.py: a hop's frame i renders at scene frame 114 + i (the rapids flow, the sparks fly;
  the portal is built by 114) -> B>A is no longer A>B reversed: hopfinal.sh renders all 18 (434 frames, 16 samples).
  Samples test (G:\Claude\кадри\Тест_семплів): 16 vs 32 nearly equal at 1:1, 32 is 15-30 % slower -> 16.
  sheet.py: contact sheets of hop drafts (OIIO). pixprobe.py takes H.<a>-<b>.<iii> after hopshots.py.
  Critic v1-4 hops 4-7: systemic = bank wall (fixed now), white snow wedge = fallground + terrain slope by the falls
  canyon (untextured, open), ground-to-height jumps at ground stations, red smoke wisp in the western sky (open).
- HOPS round v6 -> v7 (2026-12-03 night, autonomous). v6 findings: (1) the hop cameras' dressing changed the approved
  stations (portal got a fir and bracken; tower/stones 5-10 % pixels) - stationfill: hop cams (ids 'H.*') keep out of
  the stations' frames at ANY depth, their trees too (template trees had no view guard at all); their far points draw
  variants from their own rng (HRNG) and the main rng is restored after them (FAR_N/RNG_HOP), so instance_far gives the
  stations' and the flight's points the same variants as without hops; bury_cones skips hop cams; the ray cache is
  rewritten when a camera moved (was: only when missing -> every hop cam re-cast, 27 x 2.5 min = most of the dress hour).
  (2) The drafts were EVERY frame, not every 4th: the dressed blend keeps the dress run's sc['shots'] - hopshots now
  drops a hop's old frames first, so HOP_STEP works. (3) The hops were 16-31 frames at 30 fps (0.5-1 s, ~230 m/s):
  frame to frame a cut. stations.py + site.json: n = clip(d/5, 24, 48) -> 25-49 frames, 660 for all 18 (was 434).
  hopshots.py now: horizontal ease5 ("crane": up first) or ease ("sideways"); out-and-back courses (cubic: off along
  a's view axis, onto b backing out along b's, k .5/1 x the subject depth <= 40 m) with optional level ends (g .12: the
  first/last 12 % a dolly at lens height - the hut's lens sits under a fir's crown, nothing reaches it from above);
  clearance 2.5 m, but by a lens .5 + dist/6; collisions are real surfaces (closest_point_on_mesh; boxes alone made
  portal>house rise 330-499 m: a crown is a cone), faceless objects (towerstones1 instances) still by box; the view keeps
  the departure's subject (look-at blend, 1 -> 0 over t 0-.4) and finds the destination's (0 -> 1 over .6-1), exactly the
  station's own view at both ends. Solved: portal>house 101 m out-and-back level (over the tower), house>summit 41 m,
  falls>portal 27, tower>falls 27, others as before. HOP_DEBUG=1/2 prints every option / the worst sample.
  light.py on a hop: fog lakes + wood shafts stay and fade toward the summit (atmos LAKE_SCALED/SHAFT_SCALED, fog_mul
  lake_k), clouds/beams/volume bounces the same all along the hop (either end's), and where the far rings + clip switch
  (every summit hop, at m = ceil(n/2)) frames m-3..m+3 render twice ('<shot>~' with the other end's state) and
  hopblend.py dissolves them (hopdraft.sh runs it). Final estimate: 660 frames x ~72 s (FHD 16 spp) = ~13 h.
  NOTE: never pipe a PC blw run into `head` - Blender keeps running after the pipe closes (a 13 GB stray one).
- Round v7 (dress 22:37 -> 00:10, stills 00:16, hops 00:17 -> ~01:35): station stills v9 vs v7 still differ 2.5-5 % px
  (portal 5.0, tower 4.5, stones 2.5; falls/hut ~0) - grass/bracken/shrubs swapped places, not new pieces (v8 vs v7 was
  5-10 %, so the hop guard helped). Cause NOT found: the diff c8d9a2e..HEAD leaves the stations' draws alone (RNG0 reset,
  stations first in the loop, ray cache hit, VIEWS = PLACE only, the hop lane only for non-PLACE frames); the v7 dress
  log is gone (flight.log is overwritten - keep flight_dress_last.log per run). Rule meanwhile: the FINAL stills and the
  FINAL hops render from ONE stage5_dressed.blend (never re-dress between them) - then each hop's ends match its stills.
  A watchdog on hops.log false-alarms when hopdraft moves on to hops_falls.log - watch each log in turn.
- Critic on hops v7 (sheets, step 2): summit-stones 6, stones-tower 5, tower-falls 6, falls-portal 4, portal-house 3,
  tower-summit 6, portal-summit 5, house-summit 4, falls-summit 6 - none at 7. Main faults: whip turns (30-60 deg in a
  frame where the look-at blends handed over; portal-house 036->038 a drop + swing in 1/15 s), staring at blank slopes,
  the flat plain (portal-house, house-summit), the mid-hop dissolve too short (7 frames = a grade step). Fixes (v8):
  hopshots - node-built pieces with no faces (towerstones1: 7302 stones; bridgestones1) collide per instance box, not
  one 60 m box (portal>house 101 -> 55 m, straight); the view looks at ONE point gliding from a's subject to b's
  (sstep .05-.95, never nearer than 25 m), each end's roll slerped in -> exactly the stills at both ends; 12 smoothing
  passes, then a local cap of 3 deg/frame (HOP_CAP; the dry run had 6-10 deg by the lenses); it prints turn/climb maxima
  per hop. TWIN 3 -> 6 with a smoothstep share (hopblend.py). Final now ~660 + ~130 twins = ~790 renders x 72 s = ~16 h.
  Open (asset pass): the teal rectangle = the end of 'rapids' (water, index 1) poking out of the snow at (-23, 221)
  ~130 m from the tower's lens; the red HDRI wisp; far range white rim; the tower's flat grey stones; milky falls haze.
- Critic on hops v8: summit-stones 6, stones-tower 6, tower-falls 6, falls-portal 5, tower-summit 6, portal-summit 5,
  house-summit 5, falls-summit 6 (portal-house not judged: dressing put trees tree.5011/5015 into its lane and the
  render-time solver rose to 171 m). Whips gone. Its "arrival pop" claim was wrong (house-summit 046 vs 048 identical:
  sheets mislead - check full frames). The mid-hop "grade step" is the far ranges rising into the sky as the camera
  sinks (their cut-out look - asset pass), NOT the clip: a long clip on hops changed nothing (tested, reverted).
  v9: stationfill keeps template trees out of the hop lanes (non-station frames); hopshots: the gliding point reaches
  b's subject by t=.6 (HOP_GLIDE), mid-hop never more than 25 deg down (HOP_DOWN), clearance 5 m (HOP_CLEAR; by a lens
  still .5 + dist/6), turn angle q/-q fixed (351 deg was 9). Round v9 launched 07:2x (PC clock).
- 2026-12-04, the owner's rule: dress the world ONCE (stage5_dressed, saved 09:01 Kyiv by the v9 dress) - hops, flight and
  stills all render from it; no re-dress per round (~87 min each: stations 18 min + 27 hop points 68 min).
- Critic v9: summit-stones 7, stones-tower 7, tower-falls 7, tower-summit 7 (FROZEN on their v9 paths, both ways:
  HOP_FROZEN), falls-portal 3, portal-house 5, portal-summit 6, house-summit 5, falls-summit 6.
- v10 (the weak five only): the frame-0 whip was the look point sliding past the camera (falls>portal flipped 104 deg in a
  frame, the smoothing smeared it to 13.6 everywhere) - now the bearing turns (yaw/pitch interpolated), look points 40 m
  out on the lens axes, push-in arrivals from behind b's lens (k < 0; k > 0 flew into a's subject), quaternion signs
  aligned, raw view kept at the ends; where looking at the subjects turns a full circle (falls>portal, house>portal: both
  lenses face one way) the headings blend instead. HOP_DEBUG=3 prints the turns per stage. Critic v10: falls-portal 6,
  portal-summit 6, falls-summit 6, house-summit 5, portal-house 4 (the hut sits low among firs: every arrival comes down
  over the roof or rises 100+ m; needs a hand-made path). A ray-grid screen check (hopshots crowd()) finds nothing within
  20 m on these paths - kept, 24 m max. All 18 directions dry: turn max <= 3.8 deg/frame.
- The owner (13:xx): final now, as is, no motion blur. Clean layer at 4 spp (identical by eye; ~4 s instead of 10-46 s).
  blw forwards only listed env vars - CLEAN_SPP, HOP_*, RESUME added (the first samples test silently ran at 16).
  The far-ring dissolve is a quarter of a long hop (portal-summit 10, house/falls-summit 12; the 25-frame ones keep 6).
- The final is stoppable: G:\Claude\Пауза рендеру.bat / Продовжити рендер.bat (or pc/hoppause.sh, hopfinal.sh again):
  frames saved since out/site/.hopfinal_t0 are skipped (light.py RESUME), dissolved twins too (hopblend_done.txt);
  "hopfinal.sh 16 fresh" starts over. Tested: paused after 3 renders, the resume skipped 3, rendered 5, blended 3.
- SOUND (2026-12-04, film page): real field recordings (public domain, radio aporee/Internet Archive: spikes/film/sound/
  LICENSES.md) + a quiet theme composed note by note from real instrument samples (VSCO 2 CE, CC0; sound/THEME.md;
  re-render: /home/ifoxp/.cache/ifoxp-theme/build.sh), NO AI audio (the owner). js/sound.js: 3D - the falls, brook,
  hearth and rune hum are HRTF panners at their world spots, the listener = the station's camera (gliding on a move), air
  low-pass by distance; wind/forest a quiet bed; VOLUME .3 + limiter; ?theme=a|b. The owner (evening): still "noisy",
  and the crackle (the hand's fire crackle and/or the hearth) - not sure he likes it; "think about it later". Open:
  cleaner/quieter nature beds (or fewer layers), drop or soften the crackle, his pick of theme A/B.
- Test site also has: phone pass (sideways layout, «Далі», 44 px targets, touch ignores the fire hand), the station stills
  from the dressed world (v11 drafts 960x540), hop clips OFF until the final hops. Deploy: FILM_ONLY=1 tools/deploy-test.sh
- 2026-12-04 evening (autonomous): the hut opened to the summit - light.py HUT_FIRS hides 13 firs on the slope (hutpix.py),
  TRIM_FAR=1500 drops far cover 3-4 km out (the specks over the ranges); VOLSTEP_ALL on every hop (tower>summit 417 ->
  177 s a frame, mean diff 0.6/255). All 6 stills redone (FHD 32 spp, one Blender per still - in one process the stones
  hung at 11/12 GB VRAM), JPGs + maps (stations/maps, README) on the test site; the living layer (js/living.js) live.
  The final hops restarted FRESH at 17:24 Kyiv (stills and hops one world); publish_hops.py (scratchpad) puts each finished
  hop on the test site every 20 min; renderreport.py sends the owner a status every 15 min.
- 2026-12-04 ~19:00, the owner on the summit: "only the falls move, a little". From the summit every plant is 100-300 m
  off and swayed under a pixel; now sway 2-5 px at 1080p (floor .45 of 5 px at any depth), falls at least .35 speed,
  clouds 2x (the strict ridge mask kept - a looser one set the far ranges trembling). Under the render load life.js may
  drop the tier (fps test): ?life=2&alive=2 forces it. A black "triangle" over the fog right of the falls in the summit
  still = a tiny plant (ids 3, 40-110 m from the lens, still px ~1541-1553 x 349-359): RETOUCHED in summit.jpg + maps
  only - TODO before the flight: find it by a ray from the summit lens and hide it in the world. House marker lifted
  above the roof (site.json minimap.house .3255,.4285; was on the hut).
- 2026-12-04 evening, the owner's ORDER: final hops -> the flight -> then the 3-second living loops per station (real
  Blender animation: trees bending in the wind, the falls/river flowing, fire) - the 2D living layer is a stopgap; the
  owner wanted "motion like in the game". ?tune=1 on the film page = TEMPORARY sliders for the 2D sway (remove later).
- Waterbending at the falls (js/water.js): hovering each of the 5 game cards, a stream leaves the big fall and draws the
  project's sign in the fall's own water (its foam carried along the rope, owner: "має виглядати як з водопаду") -
  Leyfall ring + block, ai_racing circuit + racing drop, NFC cartridge + waves, QuickStack arrow into a chest, jams cup +
  star; leaving the card it falls. The falls' «Ігри» hotspot removed (owner: not needed).
- 2026-12-04 19:54 the owner chose «Робимо в Blender пізніше» for the falls water: the real thing = a 3D liquid in the
  falls scene itself (Blender: per card a 3-4 s clip - streams peel off the sheet with its flow at several places and
  draw the sign, a holding loop, the fall-back), played over the still on hover; js/water.js (WebGL screen-space fluid,
  v2) stays on the test site as the stand-in until then. QUEUE on the PC: final hops -> the flight -> the station loops
  -> the falls water clips. Render reports now only at 50 / 75 / 100 % (renderreport.py).
- 2026-12-05 04:55 FINAL HOPS DONE: all 18 (660 frames, 1920x1080 16 spp from stage5_dressed, summit hops with their
  dissolved twins) are on /test/film as 1280x720 crf 23 clips; checked: every hop starts/ends on its station still, no
  flat or jumping frames (contact sheets of 6 frames a hop). The overnight publisher (scratchpad publish_hops.py) wrote
  its mp4s to a path not mounted in the ffmpeg container, so nothing went out until morning - lesson: write into the
  mounted dir and check the file exists before git add. Frames cached in ~/.cache/hopframes/<hop>/. NEXT on the PC,
  on the owner's «так» only: hide the summit «triangle» plant in the world -> the flight -> station loops -> falls water.
- 2026-12-05 ~05:30 the owner: «запускай проліт», reports every 30 min (switchable to 1 h / 2 h). The summit "triangle"
  = tree_stump_01.tree_stump_01.039 at 47 m (spikes/north/tripix.py, rays through the still's px) -> light.py hides it on
  every render (with HUT_FIRS). pc/flightfinal.sh: all 900 frames 1920x1080 16 spp from stage5_dressed, the final hops'
  settings (TRIM_FAR 1500, volstep everywhere, AGE 1.5), blocks of 150 (a fresh Blender each), RESUME; log
  out/site/flightfinal.log, frames G:\Claude\кадри\Проліт\фінал_16\кадр_NNN.png. Pause/resume: the same two .bat on G:
  (hoppause.sh now stops flightfinal.sh too; «Продовжити рендер.bat» resumes the flight). Reports: scratchpad
  flightreport.py, the interval in flightreport.every (minutes) - the buttons under each report switch it.
  NOTE: the flight renders at scene frame 0 (routeshots: the portal fallen) - the water does not flow along the flight.
- 2026-12-05 07:40 the owner: "the hops look worse than the stills" -> hops/*.mp4 now 1920x1080 crf 18 -tune film (136 MB
  for 18, from ~/.cache/hopframes/<hop>/), hops/sd/*.mp4 the 720p crf 23 copies for phones (min screen side < 600 px).
  js/film.js: a download queue - arrive() puts the ways out of the station first (main.js exits()), hovering/focusing a
  [data-go] primes that clip decoded in the <video> (click -> plays at once), a clip not in memory races sd vs hd.
  The flight video: encode it at 1080p the same way.
- 2026-12-05 ~09:50 THE OWNER'S LIST (autonomous, easiest first; what needs the PC after the flight render; plan so
  nothing has to be re-rendered later). Order:
  1. DONE: the place markers only from the summit (the stations' in-frame .hot gone).
  2. Portal, browser part: hover on the portal's pixels (maps portal_ids = 30) -> it starts to glow (glow map boost);
     click -> it opens -> an entry transition -> navigate to ../portal/c/ (the panel's «Увійти в портал» does the same).
  3. Rune stones, browser part: a hint that they can be pointed at (a slow glow wave along the runes from the glow map,
     a rune-cursor over them); pointing at a card in the text lights its stone.
  4. AFTER the flight render (~13:00 Kyiv): check all 900 frames, k899 vs summit.jpg (must cut seamlessly), encode
     1080p crf 18 + 720p sd, the intro on the page (first visit: the flight plays, then the summit; skip button; replay).
  5. PC: portal clips - the 3 hops INTO the portal re-rendered with the assembly along the hop (default = fallen, as
     in the flight at scene frame 0), the 3 out of it collapsing back; the «enter» clip (push into the ring, flash).
  6. PC: rune crumble clips (per stone, stones' lens, rigid-body fracture, ~1 s, played backwards to rebuild).
  7. Tower + house interactions: design (ideas: tower - the beacon fire lights on top, sparks, ravens; house - the
     window warms, chimney smoke, the door opens -> contacts) -> PC clips.
  8. PC: falls - on hover the water sheet PARTS like a curtain and the card's picture forms in the gap (the owner).
  9. PC: the living loops per station (3 s, 90 frames: trees, water, fire).
  NO RE-RENDER RULE: every interaction clip renders from stage5_dressed at its station's lens + look, wind OFF, as an
  RGBA overlay (alpha = where it differs from the still), so it lays over the still AND over the later living loop.
- 2026-12-05 ~10:30 progress on the list: (1) markers only from the summit - LIVE; (2) portal in the frame - LIVE
  (js/spots.js: hover = its lit pixels x2.2 + halo + blue spill; click / «Увійти в портал» = text off, zoom x4.5 into the
  ring, flash, ../portal/c/); (3) runes - LIVE (wave along the rune lines every 7 s; stone hover = rim light + its card;
  card hover = its stone; CARD_STONE c1..c5 = 111,103,110,108,107 - runeagents 101 hides behind the panel).
  READY, not live: js/intro.js (first visit plays video/flight.mp4 | flight-sd.mp4, poster video/flight0.jpg, «Пропустити»,
  ?intro=1/0; remembered only when it played) - waits for the flight video. light.py: portal_hold (hops H.*-portal.* see
  the portal at PORTAL_FALLEN=0, its actions set aside), C.<station>.<clip>.<iii> shots (sc['clip_frames'], the
  station's look, bpy.app.driver_namespace['shot_hook']). portalclip.py (rise 0..114 + enter 45 frames: planks open like
  blinds, light behind, push-in). pc/clips.sh (draft 960 8 spp RISE_STEP 6 | final), pc/portalhops.sh. blw += RISE_STEP
  ENTER_N CLIP_CHECK PORTAL_FALLEN (backup ~/ff/blw.bak_1205). light.py NOT yet on the PC (the flight is rendering).
  DESIGN tower: hover = the forge inside wakes (its gaps and slits glow ember, warm light on the snow at its foot) - an
  alt-state still from Blender cross-faded; card hover = its level. house: hover = lights on inside (window, door, lantern
  stronger), chimney smoke (later in its living loop); click on the door = the door opens (clip), warm light out.
  PC QUEUE (superseded below).
- 2026-12-05 ~12:40 Kyiv, PAUSED: the owner took the PC ("паузь, мені пк треба"); Blender killed, nothing running.
  DONE: the flight finished 11:53 (900 frames, checked: only the designed white burn 854-861), on the test site as the
  intro (video/flight.mp4 1080p crf23 51 MB, flight-sd.mp4 720p 22 MB, flight0.jpg; intro.js: remembered once it plays,
  3 s stalled ends it; live-checked in WebKit). The flight's end shows the portal FALLEN: the summit still + its ids/glow
  maps patched from k899 (the only station that sees the portal; maps README). light.py portal_hold now: EVERY hop and
  every other station's C.* clip holds the portal at frame 0; hops OUT of the portal see it fall apart (frame F0 - i *
  PORTAL_UNRISE=3; blw forwards it). sceneprobe.py ran (out/site/probe.log: tower = forgecoals/forgefire/forgeshaft/
  forgeglow lights, braziers v40/v41; house = doorday light, candle, boulders; the rune stones have crust children .cN;
  portal = stoneL/R/H* 'portalslab' + .light 'glyphlight', plank0-2 'portaldoor', pivN empties animated).
  portalsees.py first run: the 10 summit hops see the portal (summit>X frames 0..~20, X>summit the last ~10-20) but it
  found NONE in house>portal/falls>portal - rays stopped on objects the lens does not see; fixed (rays pass through
  hidden/volume/bounds objects), the re-run was killed by the pause. NOTE: `tasklist.exe` is not on the PC's PATH -
  use /mnt/c/Windows/System32/tasklist.exe (the earlier "0 Blenders" checks were empty).
  RESUME QUEUE (one Blender at a time, renderwatch on each):
  1. portalsees.py again (~15 min): blw -b out/s5/stage5_dressed.blend -P ranges.py -P hopshots.py -P portalsees.py
  2. clips.sh portalclip.py 'C.portal.rise.*,C.portal.enter.*' draft -> critic
  3. portalfix.sh list, then portalfix.sh (~6-7 h: only the hop frames that see the portal +-3, twins with them, the
     4 portal hops whole; replaces portalhops.sh) -> fetch, re-encode those hops (hd + sd), deploy
  4. runecrumble CRUMBLE_CHECK, draft -> overlay/pack.py -> overlay.js wired in spots.js -> critic
  5. tower/house alt-lit stills -> portal clips final -> house door -> falls water parting -> living loops
     (the summit's loop must hold the portal fallen).
