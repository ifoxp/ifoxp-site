# Kness Rune Stones Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Blender script that builds the Kness station's four big rune stones and six small ones and animates them.
On each big stone the crust breaks off in rough chunks and a deep-cut, blue-glowing project sign is revealed.

**Architecture:** One new script, `spikes/north/runestones.py`, in the portal's mould (modes: sheet, one, anim, strip,
close, check). It reuses the portal's carving and material helpers by importing `portal` under the `'lib'` argv
trick, the same way `portal.py` imports `archkit`. The crust is a separate shell split by hand-placed bisect cuts.
Every piece is keyframed through an empty and baked once.

**Tech Stack:** Blender 5.0.1 Python (bpy, bmesh, mathutils, numpy); Cycles on the PC (`ssh pc-render`,
`~/ff/blw -b -P runestones.py -- <mode>`); outputs go to `/mnt/g/Claude/ff/out/arch/`.

**Spec:** `docs/superpowers/specs/2026-11-26-kness-runestones-design.md`

## Global Constraints
- Our own designs only, never the game's symbols. No Kness logo on the stones.
- The crust breaks off unevenly in thick, irregular chunks (12-25 cm). The surface beneath is rough stone, fresher and
  darker, never polished.
- Each sign is cut deep into the core as a V-groove, 4-6 cm, with an emissive strip at its bottom. It glows the
  portal's blue, `(.08, .3, 1.0)`.
- Signs: power lines = pylon with a sagging wire; calc volumes = stack of sheets; agent platform = raven of many
  branches; team planning = grid of cells.
- Big stones 3.4-4.6 m tall, in a shallow arc 4-6 m apart. Small stones 1.1-2.0 m, and their crust stays.
- The animation runs about 7 s at 24 fps. The stones go one after another along a glowing ground line.
- Do not touch `../ifoxp-site`. Never commit or publish the GoW refs. Commits end with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Gate: the critic must score 7/10 on the sheet, strip and close-up before the owner sees it.

## Review Focus
- A boolean cut fails silently on a remeshed core and leaves a sign uncut. Guard: `check` asserts that every core lost
  volume to its cutter (its face count grew by more than 50).
- Sky shows through the gaps between crust chunks before the fall. Guard: `check` asserts the chunks cover 95% or more
  of the crust's area, and the chunks get no shrink.
- Chunks pass through the core or the ground as they fall. Guard: `check` samples every 4th frame and asserts that no
  chunk's lowest vertex goes below z = -0.25 and that no chunk's centre enters the core's bounding box after it leaves.
- A sign is unreadable at film distance (~20 m). Guard: the `sheet` front view is at 20 m, and its readability is a
  critic item.
- A frame takes over 3 s to render (the portal's unbaked-modifier trap). Guard: `bake()` runs before animating, and
  `check` prints the seconds per frame for one frame.

---

### Task 1: Script skeleton, layout and the cut signs (static)

**Files:**
- Create: `spikes/north/runestones.py`

**Interfaces:**
- Consumes from `portal` (imported with `sys.argv = [argv0, '--', 'lib']`):
  - `strokes(name, segs, y0, y1, w, centre=(0,0), vee=1.0)`
  - `glyph_light()`, which honours the object property `'delay'`
  - `stone_material(gran)`
  - `_math(nt)`
  - `key_value(sock, pts)`
  - `bake(objs)`, which must also accept names starting with `'rune'`. Generalise its prefix tuple and keep the
    portal's behaviour.
- Consumes from `archkit`: `stage`, `link`, `shoot`, `trees_around`, `OUT`. From `kit`: `sheet`, `smoothstep`. From
  `masonry`: `granite_material`.
- Produces:
  - `SIGNS: dict[str, list[tuple[tuple[float, float], tuple[float, float]]]]`, with keys `'lep'`, `'volumes'`,
    `'agents'`, `'planning'`. Each sign is a set of 2-D stroke segments in metres, centred, about 1.4 x 1.8 m.
  - `BIG = [(name, x, y, height, width, depth, lean, sign_key)]`, 4 rows. `SMALL = [(x, y, height, width, depth)]`,
    6 rows.
  - `core(row, rng) -> (obj, light_objs)`: a rough menhir, with the sign cut by a boolean V-groove (depth .05, w .10,
    vee .15) and the light strip at the bottom of the groove.
  - `build(seed) -> (objs, stones)`, where `stones` is a list of dicts: `{'core', 'crust_shell', 'lights', 'row'}`.

- [ ] **Step 1:** Write the skeleton: header comment in the portal's style, argv and imports, the modes
  `sheet|one|anim|strip|close|check`, `VIEW = ('front', (0, -20, 2.4), (0, 0, 2.2), 32)`, and the `close` views.
- [ ] **Step 2:** Write `SIGNS` (our own line drawings, each readable as a silhouette), `BIG`, `SMALL` and `core()`.
  The core uses the portal stone recipe: bevel, remesh .03 and displace. The face carrying the sign is flattened just
  enough for the groove.
- [ ] **Step 3:** Run `close`. Expected: four stones, each with a crisp, readable deep-cut sign that already glows at
  full strength (temporarily keyed on). No black blobs, no uncut signs.
- [ ] **Step 4:** Commit: `Rune stones: layout and the four deep-cut project signs`.

### Task 2: The crust and its chunks

**Files:**
- Modify: `spikes/north/runestones.py`

**Interfaces:**
- Produces:
  - `crust(core_obj, row, rng) -> list[obj]`: the shell is the core offset outwards by `rng.uniform(.12, .25)` per
    region. It is cut into 20-35 chunks by hand-placed planes, jittered per stone, and every chunk's fracture faces are
    roughened (remesh plus displace). Each chunk carries the attribute `'inner'`, which is 1 on faces touching the core.
  - The outer material: `stone_material` with lichen and snow pushed up, shallow worn runes, and a `'leak'` value that
    lights the cracks blue.
  - `check` mode, which asserts each item in the Review Focus and prints `RUNES OK` or the failing item.

- [ ] **Step 1:** Write `check` with its assertions (face growth > 50 per core; chunk cover ≥ 95%; the fall bounds
  come in Task 3 and are skipped here). Run it before `crust()` exists. Expected: FAIL on cover.
- [ ] **Step 2:** Implement `crust()` and the outer material.
- [ ] **Step 3:** Run `check`. Expected: `RUNES OK` for cuts and cover. Run `one 0`. Expected: whole weathered stones,
  with no seams of sky.
- [ ] **Step 4:** Commit: `Rune stones: the crust, cut by hand into rough chunks`.

### Task 3: The animation

**Files:**
- Modify: `spikes/north/runestones.py`

**Interfaces:**
- Produces `animate(stones, rng) -> None`, which sets `KEY` and `END` the way the portal does. Per big stone `i`,
  starting at `t0 = 6 + 34*i` frames:
  1. Crust runes crawl, `t0 → t0+10`.
  2. The crack leak rises, `t0+6 → t0+14`.
  3. The chunks loosen, out of sync: an outward push of 2-6 cm with a small wobble, `t0+10 → t0+18`.
  4. The chunks fall ballistically (`g = 9.81/576` per frame²) and tumble, with one bounce, landing at the foot,
     `t0+16 → t0+40`. A snow puff (a small additive card) plays at each landing.
  5. The sign draws with a pen tip along its strokes, then glows steadily, `t0+30 → t0+46`.
  6. The ground line runs to the next stone, `t0+40 → t0+52`. The small stones' runes light as it passes.
- The day dims to 62% across the whole sequence. A blue pool light sits at each big stone's foot.

- [ ] **Step 1:** Extend `check` with the fall assertions: no vertex below -0.25, no chunk re-entering the core's box.
  Run it. Expected: FAIL, because there is no animation yet.
- [ ] **Step 2:** Implement `animate()`, the ground line (a thin emissive groove mesh following the arc, revealed by
  a keyed object-space mask) and the snow puffs.
- [ ] **Step 3:** Run `check`. Expected: `RUNES OK`, with seconds per frame ≤ 3. Run `sheet`, `strip` and `anim`.
  Expected: the MP4 is about 7 s long.
- [ ] **Step 4:** Commit: `Rune stones: the crust falls, the signs draw themselves, the line runs on`.

### Task 4: Critic gate, page, hand-off

**Files:**
- Modify: `STATUS.md` (a new section "Stage 6: rune stones").
- Modify: the review page `scratchpad/archpage/index.html`. Add a new section "Руностійки Kness", oldest version first.

- [ ] **Step 1:** Send the sheet, strip and close-up to the critic, together with the spec and the owner's taste.
  Repeat rounds until the score is 7/10 or more. After 3 rounds without progress, research how professionals do this
  before tweaking further.
- [ ] **Step 2:** Publish v1 (and any later versions) on the page. Update STATUS.md. Commit.
- [ ] **Step 3:** Send the Telegram summary with the page link.
