# STATUS — ifoxp.top «Midgard film» site

Read this first in every new session. Keep it short and current; update it before asking the owner to /clear.

## Where things are
- Repo worktree: `/home/ifoxp/my-projects/ifoxp-site-fox`, branch `site-fire-fox` (main checkout `../ifoxp-site` is another agent's 3D-islands branch — do not touch).
- Scene scripts: `spikes/north/` — `lib.py` (noise, materials, `use_gpu`, `append_objects`, `snow_on_materials`, land/water materials), `blockout.py` (the whole world + camera route + stations + modes: `map|hero|intro|hops|encode|all|keys|check|art`; `art` = current art pass; `FILM=1` renders clips).
- Approved blockout page (route, 6 stations, review mode): https://claude.ai/artifact/4ECzFUuRxgGqc9Ur8Msp36 (source `spikes/blockout/`).
- Current art look (critic 4/10): https://claude.ai/artifact/JAVBQiJ5LY85day6ZoJo4m
- GoW reference photos: `/home/ifoxp/my-projects/ifoxp-site/AllInfoProjects/gow/` (private, never commit/publish). Downscaled PNGs were made on the PC in `~/gow/out`.

## The PC (all rendering)
- ssh `pc-render`; work dir `~/ff` (copy scripts there with scp); assets `~/ff/models/<asset>/` (Poly Haven .blend via `~/ff/models/get.py <asset...>`), textures `~/ff/tex`, HDRIs `~/ff/hdri`, real elevation tiles `~/ff/dem`.
- Run Blender via `~/ff/bl` (wrapper: OpenGL through D3D12 → RTX 5070). Cycles uses CUDA (`use_gpu()` in lib.py; OptiX fails). nvidia-smi: `/usr/lib/wsl/lib/nvidia-smi`.
- Contact sheet helper: `/tmp/sheet.py` on the PC (2x2 of 4 PNGs) — recreate if /tmp was cleared.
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

## Next step
Stage 0 — build the tools above; first check = one contact sheet of a snowy boulder with 12 variants.
