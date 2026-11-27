# Stage 7 Light, Atmosphere and Grade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One shared rig (`atmos.py`) gives the whole Midgard film its sun, sky, fog layers, snow response, Cycles
settings and grade. It is tuned on the five zone-1 shots and then applied to every architecture stage.

**Architecture:** `spikes/north/atmos.py` is imported by `light.py` (zone rounds on the saved `art_scene.blend`), by
`archkit.stage` (every building's test stage) and later by blockout art (stage 5). A `check` mode measures the
rendered frames: clipping, exposure, and the blue of the shadows. Critic rounds judge the look.

**Tech Stack:** Blender 5.0.1 Cycles (OptiX) on the PC (`ssh pc-render`, `~/ff/blw`), compositor node groups, numpy.

**Spec:** `docs/superpowers/specs/2026-11-27-stage7-light-design.md`

## Global Constraints
- Look: a warm sun of about 4000 K with a 0.53° disc. Its elevation is as low as the valley walls allow (12-18°); its
  azimuth starts at 60°. The cool sky is the only fill.
- Fog: aerial perspective in the compositor with σ about 3e-4 /m. Valley mist 2e-3 to 1e-2 /m, 20-50 m tall, edges
  faded. Forest shafts 1e-3 to 3e-3 /m with anisotropy 0.6. Volumes are constant density wherever possible.
- Snow: base colour 0.80 at most; random-walk subsurface, radius (0.5, 0.7, 1.0), scale 0.03, near the camera only;
  roughness 0.35-0.5 with noise; sparse glints.
- Grade (one node group; only exposure varies per shot):
  - AgX Medium High Contrast;
  - Fog Glow bloom: threshold 1, clamp at 6, strength 0.4;
  - shadows toward teal (hue about 195°, saturation 0.06), highlights toward gold (hue about 35°, saturation 0.04),
    midtones neutral;
  - greens -20%, global saturation 0.93;
  - vignette 0.3-0.5 stop; chromatic aberration under 1 px; luminance grain about 2%.
- Lens: depth of field f/8-f/16 on vistas (focus never closer than 15 m), f/2.8-4 on station close-ups; motion blur
  with a shutter of 0.25.
- Cycles: diffuse 3, glossy 2, volume 0-1 bounces; clamp indirect 6; caustics off; Filter Glossy 1; 32 spp plus
  denoise; final frames as half-float EXR.
- Falling snow is not rendered (the site overlays it). Our own designs only. Commits end with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus
- Sunlit snow clips to white. `check`: less than 0.5% of pixels above 0.98 luminance in any shot.
- Shadows on snow read grey, not blue. `check`: the mean blue/red ratio of the darkest-third snow pixels is at least 1.08.
- The valley walls hide the sun, leaving shots flat. `check`: the luminance spread (p90 - p10) is at least 0.35 in
  each zone shot.
- A haze or mist box edge shows. Critic item, plus faded edges in code.
- Render time balloons (volumes). `check` prints seconds per shot; a half-resolution round must stay at or under
  60 s a shot.

---

### Task 1: atmos.py rig and the check

**Files:** Create `spikes/north/atmos.py`. Modify `spikes/north/light.py` so that preset `film` calls
`atmos.apply`, and add mode `check`.

**Interfaces:**
- `atmos.apply(sc, cam, sun_az=60.0, sun_el=16.0, exposure=None) -> dict`. It sets the sun, sky tint and Cycles
  settings, calls `grade(sc)` and `aerial(sc)`, and returns the handles (`sun`, `grade` node group).
- `atmos.grade(sc) -> bpy.types.NodeTree`, `atmos.aerial(sc, sigma=3e-4)`. The Mist pass is enabled with
  start 0 and depth 20000; the aerial perspective is mixed in the same node group, before the grade.
- `atmos.focus(sc, cam, fstop=11.0, near=15.0)`: depth of field focused by a ray through the frame centre.
- `light.py -- check [preset]`: renders every shot at half resolution, measures each frame, and prints
  `ATMOS OK` or one `ATMOS FAIL <shot>: <measure>` line per failure (thresholds in the Review Focus).

- [ ] Step 1: Write the `check` measurement in light.py (numpy over the rendered pixels). Run it on preset `base`.
  Expected: FAIL (the base shots are flat and grey).
- [ ] Step 2: Write atmos.py (sun, sky tint, Cycles, grade, aerial, focus). Make `film` call it.
- [ ] Step 3: Run `check film`. Expected: either `ATMOS OK`, or failures that name what to tune. Tune the sun's
  elevation and azimuth and the exposure until it reports OK.
- [ ] Step 4: Commit.

### Task 2: Fog layers and snow response

**Files:** Modify `spikes/north/atmos.py`.

**Interfaces:**
- `atmos.fog(sc, region) -> list[obj]`: valley mist in the gorge (the existing sleeves get re-densified and their edges
  faded), shaft volumes over the wood (around the shot positions), and a thin world haze.
- `atmos.snow(sc)`: every material that has 'snow' in its name, or whose node graph mixes into a snow colour, gets
  its base colour clamped to 0.80. Near-camera snow materials get subsurface and a roughness break-up; all snow
  gets sparse glints.

- [ ] Step 1: Implement both. Run `check film`. Expected: `ATMOS OK`, and render time 60 s a shot or less.
- [ ] Step 2: Send the five shots to the critic, with the spec and the refs. Iterate until the score is 7 or above.
  After 3 rounds without progress, research before more tweaks. Commit after each round.

### Task 2b: Background mountains like the old hero (owner, 2026-11-27)
The owner: the distant mountains must look like the first site's hero, not "just snow". That means stratified grey
rock cliffs with snow on the ledges and in the gullies, sharp peaks, and layers in depth. The source of that look is
`spikes/north/scene.py` (spike c3c4e9c: far range and mid ridges with Poly Haven rock and snow textures; the plates
are in `spikes/north/day/`). The owner's GoW refs from height
(`AllInfoProjects/gow/201842518487_1.jpg`, `images.jpg`) add a blue sky with clouds, cyan depth, and fog lakes in
the valleys.
- [ ] Step 1: Port scene.py's mountain recipe onto the blockout's `ranges` mesh (Grid.002, real Norwegian elevation)
  and the near slopes: rock wherever the slope is steep, strata, snow only on flats and in gullies, sharper ridges.
- [ ] Step 2: Render the summit and the other shots under the rig, then run critic rounds until it scores 7.

### Task 3: Architecture under the rig

**Files:** Modify `spikes/north/archkit.py` (`stage()` calls `atmos.apply`), plus `runestones.py`, `tower.py` and
`bridge.py` for the open items.

- [ ] Step 1: `stage()` applies the rig. Re-render house, tower, bridge, portal and rune stones (sheet/close).
- [ ] Step 2: Fix the open items:
  - rune stones: the raven sign's strip sits inside the rock, the rubble should settle flat with a gap at the foot,
    the glow should be brighter at each blow's centre;
  - tower: the critic v7 list in STATUS;
  - bridge: fresh fractures, icicles, parapet drifts, the gap lip, the brazier pillar.

  Run each script's check where it has one.
- [ ] Step 3: Critic rounds per building, until each scores 7 or above. Commit.

### Task 4: Reference frames, page, hand-off
- [ ] Step 1: Choose one reference frame per station. Publish the zone shots and buildings as "Етап 7" on the review
  page (oldest first).
- [ ] Step 2: Update STATUS.md. Send the Telegram summary.
