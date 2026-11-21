# World Foundations and Overview Scene Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A baked-lighting art pipeline and the overview scene of three floating islands, previewable by the owner as a private page on desktop and phone.

**Architecture:** Python scripts in headless Blender (in Docker) build each island procedurally, bake light into one texture atlas per island, and export glTF. A separate Vite + TypeScript bundle loads the glTF with vanilla three.js, applies one shared stylized material, and adds everything that moves (spinning turbines, energy pulses, packets, portal sparks, clouds, bobbing, hover, camera). Behaviour is driven by Blender object names, so art and code meet at a naming convention, not at hand-written coordinates.

**Tech Stack:** Blender 5.0.1 (apt, ubuntu:26.04 container), Python 3 inside Blender; Node 22 (node:22-alpine container), Vite 5.4.11, TypeScript 5.6.3, three 0.170.0, gsap 3.12.5, postprocessing 6.36.4, detect-gpu 5.0.57, vitest 2.1.8; Playwright image `mcr.microsoft.com/playwright:v1.64.0-noble` for screenshots.

**Spec:** `docs/superpowers/specs/2026-11-21-3d-islands-design.md` (sections "The world", "Architecture", "Budgets", "Stages" 0–1). Read it before starting.

**Not in this plan:** content files, list and case pages, CV, recruiter bar, deployment to ifoxp.top, island interiors, the fox. Those are the second plan ("Content, pages and release") and stages 2–4.

## Global Constraints

- The host has no Node, no Blender and no sudo. Every Node command runs through `tools/node.sh`, every Blender command through `art/run.sh`, screenshots through `tools/shoot.sh` (all three wrap `docker run`).
- `AllInfoProjects/` is private and must never be read by build scripts or committed. Every commit in this plan stages explicit paths only (never `git add -A` or `git add .`).
- No React. Renderer is `THREE.WebGLRenderer`; WebGPU is out of scope.
- 1 Blender unit = 1 m. Islands sit on one shared floating-rock silhouette; one sun direction and one sky for the whole world.
- Each island must be recognizable with labels hidden: Systems = night, slate/cyan/amber, hard-surface monoliths and circuit traces; AI in business = bright day, white/teal/solar-blue/green, solar panels, wind turbines, a power line with catenary sag; Games = magic dusk, saturated violet/orange, voxel rocks and trees, rune circle, portal, a small race track.
- Overview scene budget (phone): total download 2–4 MB, under 150 draw calls, 60 fps target and 30 fps floor; device pixel ratio capped at 1.5 on phones and 2 on desktop; bloom only on quality tier ≥ 2, at half resolution.
- All visible text (labels, buttons) is HTML, never drawn into WebGL.
- `prefers-reduced-motion`: no idle drift, no auto animation beyond a still frame; camera moves become a 300 ms fade.
- Camera moves: 1.2–2 s, eased in and out, never roll.
- No asset-pack model is used untouched; anything not built by our scripts is recoloured to the palette and re-baked. (This plan builds everything procedurally.)

## Review Focus

- **WebGL unavailable or context lost** (old phone, blocked GPU): the poster image and HTML stay, no uncaught exception, no blank canvas. Test in Task 3.
- **The glTF fails to load** (404, slow network, aborted): poster stays, an error is logged once, no endless spinner. Test in Task 3.
- **Orientation change or resize mid-animation**: camera framing is recomputed for the new aspect, all three islands stay in frame in portrait. Test in Task 7.
- **Clicking another island during a fly-in, or double-clicking**: the second click is ignored until the move ends; the camera never ends between two targets. Test in Task 8.
- **Tab hidden or canvas scrolled off-screen**: the render loop stops (battery), and resumes without a time jump. Test in Task 4.

---

## File Structure

```
art/
  Dockerfile              Blender 5.0.1 on ubuntu:26.04
  run.sh                  docker wrapper: art/run.sh <script.py> [-- args]
  palette.json            shared palette, one block per island (also read by world/)
  lib/
    palette.py            palette → Principled BSDF materials
    shapes.py             procedural primitives shared by all islands (rock base, bevelled box, voxel tree, monolith, turbine, solar panel, pylon, portal, rune ring, track)
    bake.py               join static meshes per island, UV2 unwrap, Cycles bake, denoise, assign baked image
    export.py             glTF export of the current scene
    roles.py              helpers that name objects by the role convention
  scenes/
    test_object.py        pipeline proof: one bevelled box on a plane
    overview.py           the three islands, bridges, sky dome markers; writes out/overview.glb
    islands/systems.py    builds the Systems island into a collection
    islands/ai.py         builds the AI-in-business island
    islands/games.py      builds the Games island
  tests/
    glb.mjs               tiny glb reader (header + JSON chunk), no dependencies
    test_object.test.mjs
    overview.test.mjs
  out/                    gitignored build output (glb, baked png, preview renders)
world/
  package.json, package-lock.json, tsconfig.json, vite.config.ts, vitest.config.ts
  index.html              dev and preview page: poster, labels layer, canvas
  public/poster.webp      still frame of the overview (generated in Task 9)
  public/detect-gpu/      self-hosted detect-gpu benchmark data
  src/
    main.ts               boot: tier, renderer, load, loop, fallback
    roles.ts              parse object names into roles (pure)
    quality.ts            tier choice and FPS governor (pure)
    loop.ts               render loop gate: visibility, intersection, reduced motion (pure core)
    loader.ts             load glb with meshopt, typed errors
    material.ts           shared stylized material (baked map × rim × height fog, emissive boost)
    rig.ts                camera rig: framing per aspect, idle drift, parallax, fly-to state machine (pure core)
    overview.ts           build the runtime overview from the loaded scene
    fx/spin.ts, fx/pulses.ts, fx/sparks.ts, fx/clouds.ts, fx/bob.ts
    picking.ts            hover and click on islands
    labels.ts             HTML labels projected onto island anchors
    post.ts               bloom and tone mapping by tier
  test/                   vitest specs, one per pure module
tools/
  node.sh                 docker wrapper: tools/node.sh <npm args> (runs in world/)
  shoot.sh, shoot.mjs     Playwright screenshots of world/dist at desktop 1440×900 and phone 390×844
  preview.mjs             turn world/dist into a claude.ai artifact folder
```

### The role convention (shared contract between art and code)

Object names in Blender, preserved in glTF, parsed by `world/src/roles.ts`:

| Name pattern | Meaning |
|---|---|
| `island_<id>` | root of an island; `<id>` ∈ `systems`, `ai`, `games` |
| `pick_<id>` | invisible proxy mesh used for hover and click on that island |
| `anchor_<id>` | empty above the island where its HTML label is placed |
| `spin_<axis>_<rps>` | rotates about local `x`/`y`/`z` at `<rps>` turns per second, e.g. `spin_z_0.25` |
| `emit_<id>_<n>` | emissive mesh that brightens on hover of island `<id>` |
| `path_<name>_<i>` | ordered empties forming a polyline `<name>`; pulses travel along it |
| `sparks_<id>` | empty marking a particle emitter centre for island `<id>` |
| `bridge_<a>_<b>` | rope bridge mesh between two islands (static, baked) |

Suffixes Blender adds on duplicates (`.001`) are ignored by the parser.

---

### Task 1: Toolchain containers and ignores

**Files:**
- Create: `art/Dockerfile`, `art/run.sh`, `tools/node.sh`, `tools/shoot.sh`, `tools/arttest.sh`
- Modify: `.gitignore`, `.dockerignore`

**Interfaces:**
- Produces: `art/run.sh <script.py> [-- args...]` runs `blender -b --factory-startup -P <script> -- args` with the repo mounted at `/w` and cwd `/w/art`; exit code is Blender's. `tools/node.sh <args...>` runs `npm <args>` in `/w/world` inside `node:22-alpine`, with `world/node_modules` persisted in the repo folder. `tools/shoot.sh <url-or-file> <out-dir>` runs `tools/shoot.mjs` in the Playwright image. `tools/arttest.sh` runs `node --test art/tests/` in `node:22-alpine` from the repo root.

- [ ] **Step 1:** Write `art/Dockerfile`: `FROM ubuntu:26.04`, `apt-get install -y --no-install-recommends blender=5.0.1*` plus `python3`, clean apt lists. Image tag `ifoxp-art:5.0.1`.
- [ ] **Step 2:** Write `art/run.sh` (bash, `set -euo pipefail`): build the image if `docker image inspect ifoxp-art:5.0.1` fails, then run as the host uid/gid so outputs are not root-owned.
- [ ] **Step 3:** Run `art/run.sh --version-check` where the script path `--version-check` is special-cased to `blender --version`. Expected: first line `Blender 5.0.1`.
- [ ] **Step 4:** Write `tools/node.sh`, `tools/shoot.sh` and `tools/arttest.sh` the same way (host uid/gid, repo at `/w`). `shoot.sh` uses the flags that worked on this host: `--enable-unsafe-swiftshader --use-angle=swiftshader`.
- [ ] **Step 5:** Append to `.gitignore`: `art/out/`, `world/node_modules/`, `world/dist/`, `preview/`. Add a trailing newline (the file currently lacks one).
- [ ] **Step 6:** In `.dockerignore`, replace `*.md` with `docs` (already listed) plus `README.md`, `STYLE.md`, `CLOUDFLARE-SETUP.md`, and add `AllInfoProjects`, `art`, `world/node_modules`, `preview`. Verify with `docker build --no-cache -q . >/dev/null && echo OK` that the current site still builds. Expected: `OK`.
- [ ] **Step 7: Commit**

```bash
git add art/Dockerfile art/run.sh tools/node.sh tools/shoot.sh tools/arttest.sh .gitignore .dockerignore
git commit -m "Add containers for Blender, Node and screenshots"
```

### Task 2: Pipeline proof — script, bake, export

**Files:**
- Create: `art/palette.json`, `art/lib/palette.py`, `art/lib/bake.py`, `art/lib/export.py`, `art/lib/roles.py`, `art/scenes/test_object.py`, `art/tests/glb.mjs`, `art/tests/test_object.test.mjs`

**Interfaces:**
- Produces (Python, importable after `sys.path.insert(0, "/w/art")`):
  - `palette.material(island: str, swatch: str) -> bpy.types.Material` — reads `art/palette.json`, caches by `(island, swatch)`.
  - `bake.bake_island(collection: bpy.types.Collection, out_png: str, size: int = 2048, samples: int = 64) -> bpy.types.Object` — joins every non-animated mesh in the collection (objects whose names do not start with `spin_`, `pick_`, `emit_`) into one object named `baked_<collection name>`, adds UV map `lightmap`, smart-projects it with 0.02 island margin, bakes Cycles `COMBINED` on CPU into a new image, runs the denoiser, saves PNG to `out_png`, and replaces the object's materials with one emission-free material whose base colour is that image on the `lightmap` UV. Animated and emissive objects keep their palette materials and are baked separately at 512 px into `<out_png stem>_<object>.png`.
  - `export.glb(path: str) -> None` — exports the whole scene, `export_format='GLB'`, `export_apply=True`, `export_extras=False`, images embedded.
  - `roles.name(obj, role: str) -> None` — sets `obj.name` exactly (asserts it is unique).
- Produces (Node): `readGlb(path: string): { json: GltfJson, binLength: number, fileBytes: number }` in `art/tests/glb.mjs`.
- `art/palette.json` shape: `{ "sky": {...}, "systems": {"<swatch>": "#rrggbb", ...}, "ai": {...}, "games": {...} }`. Initial swatches per island: `ground`, `rock`, `accent`, `emit`, `trim`. Values are the builder's choice inside the island palettes in Global Constraints; `world/` reads the same file.

- [ ] **Step 1: Write the failing test** `art/tests/test_object.test.mjs` (Node's `node:test`):

```js
test('test_object.glb has one baked mesh with a lightmap image', () => {
  const { json, fileBytes } = readGlb('art/out/test_object.glb');
  const names = json.nodes.map(n => n.name);
  assert.ok(names.includes('baked_test'));
  assert.equal(json.images.length, 1);
  assert.ok(json.meshes[0].primitives[0].attributes.TEXCOORD_0 !== undefined);
  assert.ok(fileBytes < 1_500_000);
});
```

- [ ] **Step 2:** Run `tools/arttest.sh`. Expected: FAIL, file not found.
- [ ] **Step 3:** Implement the library functions above and `art/scenes/test_object.py`: clear the factory scene, add a 2 m bevelled box on a 6 m plane in collection `test`, one sun lamp at the world's sun direction (azimuth 135°, elevation 35°; reuse this constant in `overview.py`), world colour from `palette.json["sky"]["horizon"]`, call `bake_island`, then `export.glb("out/test_object.glb")`, and also render a 960×540 Eevee preview to `out/test_object.png`.
- [ ] **Step 4:** Run `art/run.sh scenes/test_object.py`, then the test. Expected: PASS. Open `art/out/test_object.png` and check that the box casts a soft shadow onto the plane (baked AO visible in the corners).
- [ ] **Step 5: Commit**

```bash
git add art/palette.json art/lib art/scenes/test_object.py art/tests
git commit -m "Prove the Blender bake and glTF export pipeline"
```

### Task 3: World bundle scaffold — load and show a baked glTF

**Files:**
- Create: `world/package.json`, `world/tsconfig.json`, `world/vite.config.ts`, `world/vitest.config.ts`, `world/index.html`, `world/src/main.ts`, `world/src/loader.ts`, `world/src/material.ts`, `world/src/roles.ts`, `world/test/roles.test.ts`, `world/test/loader.test.ts`, `world/test/boot.test.ts`, `tools/shoot.mjs`

**Interfaces:**
- Produces:
  - `parseRole(name: string): Role | null` where `type Role = { kind: 'island'|'pick'|'anchor'|'emit'|'sparks', island: IslandId } | { kind: 'spin', axis: 'x'|'y'|'z', rps: number } | { kind: 'path', path: string, index: number } | { kind: 'bridge', a: IslandId, b: IslandId }` and `type IslandId = 'systems'|'ai'|'games'`.
  - `loadScene(url: string, signal?: AbortSignal): Promise<THREE.Group>`; rejects with `LoadError` (`class LoadError extends Error { cause: 'network'|'parse'|'aborted' }`).
  - `createStylizedMaterial(map: THREE.Texture, opts?: { fogColor: THREE.Color; fogNear: number; fogFar: number; rim: number }): THREE.ShaderMaterial` with uniform `uEmissiveBoost: { value: number }`.
  - `type Palette` and `palette: Palette` in `world/src/palette.ts`, imported from `../../art/palette.json` (set Vite `server.fs.allow: ['..']`), so art and code share one file.
  - `boot(root: HTMLElement): Promise<'running'|'fallback'>` in `main.ts`; `'fallback'` leaves the poster visible and adds class `world--fallback` to `root`.
- `world/index.html`: a full-viewport `<div id="world">` containing `<img class="world-poster" src="/poster.webp" alt="">`, `<canvas>`, and `<div class="world-labels">`; the canvas fades in (opacity transition 600 ms) when `boot` resolves `'running'`.
- Vite `base: './'` so the build works from any folder.

- [ ] **Step 1:** `package.json` with the exact versions in Tech Stack and scripts `dev`, `build` (`tsc --noEmit && vite build`), `test` (`vitest run`). Run `tools/node.sh install`. Expected: lockfile created, exit 0.
- [ ] **Step 2: Write failing tests**

```ts
// roles.test.ts
expect(parseRole('spin_z_0.25')).toEqual({ kind: 'spin', axis: 'z', rps: 0.25 });
expect(parseRole('pick_games.001')).toEqual({ kind: 'pick', island: 'games' });
expect(parseRole('path_powerline_07')).toEqual({ kind: 'path', path: 'powerline', index: 7 });
expect(parseRole('bridge_ai_games')).toEqual({ kind: 'bridge', a: 'ai', b: 'games' });
expect(parseRole('pick_moon')).toBeNull();
expect(parseRole('baked_systems')).toBeNull();
// loader.test.ts
await expect(loadScene('/missing.glb')).rejects.toMatchObject({ cause: 'network' });
const ac = new AbortController(); ac.abort();
await expect(loadScene('/x.glb', ac.signal)).rejects.toMatchObject({ cause: 'aborted' });
// boot.test.ts (jsdom, canvas.getContext returns null)
expect(await boot(root)).toBe('fallback');
expect(root.classList.contains('world--fallback')).toBe(true);
```

- [ ] **Step 3:** Run `tools/node.sh test`. Expected: FAIL (modules missing).
- [ ] **Step 4:** Implement `roles.ts`, `loader.ts` (GLTFLoader + MeshoptDecoder; map fetch failures and HTTP ≥ 400 to `network`, loader parse errors to `parse`), `material.ts` (fragment: `texture(map, vUv) * (1.0 + rim * pow(1.0 - dot(N, V), 3.0))`, then mix toward `fogColor` by view-space depth between `fogNear`/`fogFar`, plus `uEmissiveBoost` added to the result), and `boot` (WebGL check, renderer, load `./scenes/test_object.glb`, replace every baked mesh's material with the stylized one, render one frame; any `LoadError` or missing context → fallback, logged once with `console.error`).
- [ ] **Step 5:** Run `tools/node.sh test`. Expected: PASS.
- [ ] **Step 6:** Copy `art/out/test_object.glb` to `world/public/scenes/` from a `prebuild` npm script (`node scripts/copy-scenes.mjs`, copies every `art/out/*.glb`; `world/public/scenes/` is gitignored). Run `tools/node.sh run build`, then `tools/shoot.sh world/dist out/shots/task3`. Write `tools/shoot.mjs` to serve `world/dist` on a local port, open it at 1440×900 and 390×844, wait for `#world:not(.world--fallback) canvas` with opacity 1, and save PNGs. Expected: both PNGs show the baked box, not the poster.
- [ ] **Step 7: Commit**

```bash
git add world/package.json world/package-lock.json world/tsconfig.json world/vite.config.ts world/vitest.config.ts world/index.html world/src world/test world/scripts tools/shoot.mjs .gitignore
git commit -m "Scaffold the world bundle and render a baked glTF"
```

### Task 4: Quality tiers and the render loop gate

**Files:**
- Create: `world/src/quality.ts`, `world/src/loop.ts`, `world/test/quality.test.ts`, `world/test/loop.test.ts`, `world/public/detect-gpu/` (benchmark JSON copied from the `detect-gpu` package at install time by `scripts/copy-scenes.mjs` → rename to `scripts/copy-assets.mjs`)
- Modify: `world/src/main.ts`

**Interfaces:**
- Produces:
  - `type Tier = 0|1|2|3`; `initialTier(gpu: { tier: number; isMobile: boolean } | null, reducedMotion: boolean): Tier` — `null` or reduced motion → 0; otherwise the detect-gpu tier, capped at 2 when `isMobile`.
  - `class FpsGovernor { constructor(tier: Tier); sample(dtSeconds: number): Tier }` — keeps a 2-second window; drops one tier when the window's average fps < 30, raises one tier (never above the initial tier) after 10 s above 55; never changes more than once per 5 s.
  - `settingsFor(tier: Tier): { dpr: number; bloom: boolean; sparks: number; clouds: number }` — tier 1: dpr 1, no bloom; tier 2: dpr 1.5, bloom; tier 3: dpr 2, bloom. Particle and cloud counts are the builder's call, monotonic in tier.
  - `class LoopGate { visible: boolean; onScreen: boolean; shouldRender(): boolean; elapsed(nowMs: number): number }` — `elapsed` returns seconds of animation time and does not advance while `shouldRender()` is false (no jump on resume).
- Tier 0 means `boot` returns `'fallback'` without creating a renderer.

- [ ] **Step 1: Write failing tests**

```ts
expect(initialTier(null, false)).toBe(0);
expect(initialTier({ tier: 3, isMobile: true }, false)).toBe(2);
expect(initialTier({ tier: 3, isMobile: false }, true)).toBe(0);
// governor: 3 s at 20 fps from tier 2 -> 1
const g = new FpsGovernor(2); let t: Tier = 2;
for (let i = 0; i < 60; i++) t = g.sample(1 / 20);
expect(t).toBe(1);
// gate: hidden for 10 s does not advance time
const gate = new LoopGate(); gate.visible = true; gate.onScreen = true;
gate.elapsed(0); gate.elapsed(1000);
gate.visible = false; gate.elapsed(11000);
gate.visible = true;
expect(gate.elapsed(11016)).toBeCloseTo(1.016, 2);
```

- [ ] **Step 2:** Run `tools/node.sh test`. Expected: FAIL.
- [ ] **Step 3:** Implement. In `main.ts`, call `getGPUTier({ benchmarksURL: './detect-gpu' })`, wire `document.visibilitychange` and an `IntersectionObserver` on `#world` into the gate, apply `settingsFor` on start and whenever the governor changes tier.
- [ ] **Step 4:** Run `tools/node.sh test`. Expected: PASS.
- [ ] **Step 5: Commit**

```bash
git add world/src/quality.ts world/src/loop.ts world/src/main.ts world/test/quality.test.ts world/test/loop.test.ts world/scripts
git commit -m "Choose a quality tier and stop rendering when not visible"
```

### Task 5: Shared shapes and the overview layout

**Files:**
- Create: `art/lib/shapes.py`, `art/scenes/overview.py`, `art/tests/overview.test.mjs`

**Interfaces:**
- Produces (Python):
  - `shapes.rock_base(radius: float, seed: int) -> bpy.types.Object` — the shared floating-rock silhouette: flat top disc, tapered faceted underside about 1.7 × radius deep, seed varies the facets only.
  - `shapes.beveled_box(w, h, d, bevel=0.06, mat=None)`, `shapes.voxel_tree(height, seed, mats)`, `shapes.monolith(h, mat_body, mat_emit)`, `shapes.turbine(height, mat) -> (tower, rotor)` (rotor is a separate object at the hub, local z = rotor axis), `shapes.solar_panel(w, d, tilt_deg, mat_frame, mat_cells)`, `shapes.pylon(height, mat)`, `shapes.catenary(a: Vector, b: Vector, sag: float, n: int) -> list[Vector]`, `shapes.rope(points, radius, mat)`, `shapes.portal(radius, mat_ring, mat_core)`, `shapes.rune_ring(radius, mat_emit)`, `shapes.track(points, width, mat)`.
  - `overview.build(only: str | None = None)` — places the three island roots `island_systems`, `island_ai`, `island_games` on a circle of radius 15 m at heights −1.6, 0, +1.6 m (systems, ai, games); adds `pick_<id>` (a hidden cylinder matching the rock top) and `anchor_<id>` (empty 13 m above the top) per island; adds `bridge_systems_ai`, `bridge_ai_games`, `bridge_games_systems` as rope meshes on `shapes.catenary` with 2.4 m sag; calls the island builders from Tasks 6a–6c (stubs that only place the rock base until those tasks land); bakes each island collection with `bake.bake_island`; exports `out/overview.glb`; renders `out/overview.png` (1600×900) from the default overview camera position (Task 7 copies these numbers: camera at distance 50 m, 20 m up, looking at the origin, 42° vertical FOV).
- Command: `art/run.sh scenes/overview.py -- --only games` rebuilds one island for fast iteration (others are left as bare rocks).

- [ ] **Step 1: Write the failing test** `overview.test.mjs`:

```js
const { json, fileBytes } = readGlb('art/out/overview.glb');
const names = new Set(json.nodes.map(n => n.name));
for (const id of ['systems', 'ai', 'games']) {
  for (const p of ['island_', 'pick_', 'anchor_']) assert.ok(names.has(p + id), p + id);
}
for (const b of ['bridge_systems_ai', 'bridge_ai_games', 'bridge_games_systems']) assert.ok(names.has(b));
assert.ok(fileBytes <= 4 * 1024 * 1024, `overview.glb is ${fileBytes} bytes`);
const prims = json.meshes.reduce((n, m) => n + m.primitives.length, 0);
assert.ok(prims <= 120, `${prims} primitives`);
```

- [ ] **Step 2:** Run `art/run.sh scenes/overview.py` then `tools/arttest.sh`. Expected: FAIL (script missing).
- [ ] **Step 3:** Implement `shapes.py` and `overview.py` with stub island builders.
- [ ] **Step 4:** Run both again. Expected: PASS. Look at `art/out/overview.png`: three rocks of the same family at three heights, bridges sagging between them.
- [ ] **Step 5: Commit**

```bash
git add art/lib/shapes.py art/scenes/overview.py art/scenes/islands art/tests/overview.test.mjs
git commit -m "Lay out the three floating islands and their bridges"
```

### Task 6a: The Games island (first, by the owner's choice)

**Files:**
- Create: `art/scenes/islands/games.py`
- Modify: `art/tests/overview.test.mjs`, `art/palette.json`

**Interfaces:**
- Consumes: `shapes.*`, `palette.material('games', …)`, `roles.name`.
- Produces: `games.build(root: bpy.types.Object) -> None` populating collection `games` under `island_games` with: voxel-flavoured rock top and 5–8 voxel trees; a rune circle `emit_games_1`; a portal (ring `emit_games_2`, dark core) with `sparks_games` at its centre; a small closed race track with a few car blocks; two trophy shapes; ordered empties `path_track_00…path_track_NN` along the track centreline (cars will be animated along it).

- [ ] **Step 1:** Extend the test: names include `emit_games_1`, `emit_games_2`, `sparks_games`, and at least 12 `path_track_` empties.
- [ ] **Step 2:** Run `art/run.sh scenes/overview.py -- --only games` and `tools/arttest.sh`. Expected: FAIL.
- [ ] **Step 3:** Implement `games.build`. Dusk lighting comes from the shared sun plus a violet area light and an orange fill local to the island (included in its bake only).
- [ ] **Step 4:** Run both. Expected: PASS. Review `out/overview.png` cropped to the island with labels absent: it must read as "magic and games" without text (portal, runes, voxel trees, track). If it doesn't, iterate before committing.
- [ ] **Step 5: Commit**

```bash
git add art/scenes/islands/games.py art/tests/overview.test.mjs art/palette.json
git commit -m "Build the Games island for the overview"
```

### Task 6b: The AI-in-business island

**Files:**
- Create: `art/scenes/islands/ai.py`
- Modify: `art/tests/overview.test.mjs`, `art/palette.json`

**Interfaces:**
- Produces: `ai.build(root)` populating collection `ai`: terraced green top; a field of 8–16 solar panels (instanced via linked duplicates before the bake join); 2–3 wind turbines whose rotors are separate objects named `spin_z_0.2`, `spin_z_0.25`, `spin_z_0.3` (rotor local z along the hub axis); a company building and a small bridge with wagon blocks; a power line of 3–4 pylons with wires on `shapes.catenary` (sag 1.2–2 m); ordered empties `path_powerline_00…` along one wire; `emit_ai_1` on the building windows.

- [ ] **Step 1:** Extend the test: at least two `spin_z_` nodes, `emit_ai_1`, at least 12 `path_powerline_` empties.
- [ ] **Step 2:** Run `art/run.sh scenes/overview.py -- --only ai` and `tools/arttest.sh`. Expected: FAIL.
- [ ] **Step 3:** Implement. Bright daylight: the shared sun at full strength, sky-blue world fill.
- [ ] **Step 4:** Run both. Expected: PASS. Review the render with labels absent: it must read as "energy company / engineering" (panels, turbines, power line).
- [ ] **Step 5: Commit**

```bash
git add art/scenes/islands/ai.py art/tests/overview.test.mjs art/palette.json
git commit -m "Build the AI-in-business island for the overview"
```

### Task 6c: The Systems island

**Files:**
- Create: `art/scenes/islands/systems.py`
- Modify: `art/tests/overview.test.mjs`, `art/palette.json`

**Interfaces:**
- Produces: `systems.build(root)` populating collection `systems`: angular basalt or hex-column top; 4–6 server monoliths with emissive strips `emit_systems_1…`; circuit-trace grooves on the ground with ordered empties `path_trace_a_00…` and `path_trace_b_00…`; a phone slab and a PC block with `path_beam_00…` between them (Kermo); a small night track loop with one car block and `path_nightcar_00…`.

- [ ] **Step 1:** Extend the test: at least four `emit_systems_` nodes, paths `trace_a`, `trace_b`, `beam`, `nightcar` each with ≥ 8 points.
- [ ] **Step 2:** Run `art/run.sh scenes/overview.py -- --only systems` and `tools/arttest.sh`. Expected: FAIL.
- [ ] **Step 3:** Implement. Night: the shared sun dimmed to a moonlight strength for this island's bake, cyan and amber local lights.
- [ ] **Step 4:** Run the full build `art/run.sh scenes/overview.py` and the whole test file. Expected: PASS, including the 4 MB and 120-primitive limits for the complete scene. Review: "night tech" without labels.
- [ ] **Step 5: Commit**

```bash
git add art/scenes/islands/systems.py art/tests/overview.test.mjs art/palette.json
git commit -m "Build the Systems island and finish the overview scene"
```

### Task 7: Runtime overview — motion and camera framing

**Files:**
- Create: `world/src/overview.ts`, `world/src/rig.ts`, `world/src/fx/spin.ts`, `world/src/fx/pulses.ts`, `world/src/fx/sparks.ts`, `world/src/fx/clouds.ts`, `world/src/fx/bob.ts`, `world/test/rig.test.ts`, `world/test/fx.test.ts`
- Modify: `world/src/main.ts` (load `./scenes/overview.glb` instead of the test object)

**Interfaces:**
- Consumes: `parseRole`, `loadScene`, `createStylizedMaterial`, `settingsFor`, `LoopGate`.
- Produces:
  - `buildOverview(scene: THREE.Group, palette: Palette, s: ReturnType<typeof settingsFor>): Overview` where `interface Overview { root: THREE.Object3D; islands: Record<IslandId, { root: THREE.Object3D; pick: THREE.Mesh; anchor: THREE.Object3D; emissive: THREE.ShaderMaterial[] }>; update(t: number, dt: number): void; dispose(): void }`.
  - `framing(aspect: number): { distance: number; height: number; fov: number }` — landscape returns distance 50, height 20, fov 42; portrait (aspect < 1) widens fov and distance so that all three island tops (circle radius 15 m + rock radius 7.6 m) fit horizontally with 8% margin.
  - `class CameraRig { constructor(camera: THREE.PerspectiveCamera); setAspect(a: number): void; update(t: number, pointer: { x: number; y: number }): void }` — idle drift: azimuth oscillates ±0.12 rad over ~40 s, pointer parallax ±0.08 rad azimuth and ±1.5 m height, eased 5% per frame; disabled under reduced motion.
  - `pointsAlong(points: THREE.Vector3[], u: number): THREE.Vector3` (u wraps in [0, 1)) used by pulses and cars.
- Motion per role: `spin_*` rotates at its rps; `path_powerline`, `path_trace_*`, `path_beam` carry 4–8 additive glow sprites each; `path_track`, `path_nightcar` move the car blocks; `sparks_games` emits orbiting violet/orange sprites; every `island_*` bobs ±0.5 m with a phase per island; a sea of clouds below the islands is instanced soft sprites (count from settings). Sky: a screen-space vertical gradient from `palette.sky`; fog colour = `palette.sky.horizon`.

- [ ] **Step 1: Write failing tests**

```ts
const land = framing(16 / 9); expect(land).toEqual({ distance: 50, height: 20, fov: 42 });
const port = framing(390 / 844);
const halfW = Math.tan((port.fov * Math.PI / 180) / 2) * port.distance * (390 / 844);
expect(halfW).toBeGreaterThanOrEqual((15 + 7.6) * 1.08);
const pts = [new Vector3(0,0,0), new Vector3(10,0,0)];
expect(pointsAlong(pts, 0.5).x).toBeCloseTo(5);
expect(pointsAlong(pts, 1.25).x).toBeCloseTo(2.5);
```

- [ ] **Step 2:** Run `tools/node.sh test`. Expected: FAIL.
- [ ] **Step 3:** Implement. On `resize` and `orientationchange`, call `rig.setAspect` and resize the renderer in the same frame.
- [ ] **Step 4:** Run tests. Expected: PASS. Build, then `tools/shoot.sh world/dist out/shots/task7`. Expected: desktop and phone shots show all three islands fully in frame, clouds below, turbines and pulses visible (shots taken 3 s after load).
- [ ] **Step 5: Commit**

```bash
git add world/src/overview.ts world/src/rig.ts world/src/fx world/src/main.ts world/test/rig.test.ts world/test/fx.test.ts
git commit -m "Bring the overview to life: motion, clouds and camera framing"
```

### Task 8: Hover, click, labels and the fly-in

**Files:**
- Create: `world/src/picking.ts`, `world/src/labels.ts`, `world/test/flyto.test.ts`, `world/test/picking.test.ts`
- Modify: `world/src/rig.ts`, `world/src/main.ts`, `world/index.html`

**Interfaces:**
- Consumes: `Overview`, `CameraRig`.
- Produces:
  - `CameraRig.flyTo(target: IslandId | 'overview', island?: { position: THREE.Vector3; radius: number }): boolean` — returns `false` and does nothing while a move is in progress; duration 1.6 s (300 ms opacity fade instead under reduced motion), `power2.inOut`, no roll; `CameraRig.state: 'idle' | 'flying' | 'focused'`. The move is a paused GSAP timeline that `rig.update(t)` advances by elapsed animation time, so the loop gate pauses it and tests drive it by calling `update`.
  - `createPicker(camera, overview, el: HTMLElement, on: { hover(id: IslandId | null): void; select(id: IslandId): void })` — raycasts only the three `pick_*` meshes; hover raises the island 0.6 m and ramps its emissive boost to 0.6 over 250 ms; keyboard: the three HTML labels are focusable buttons, Enter selects.
  - `createLabels(container: HTMLElement, anchors: Record<IslandId, THREE.Object3D>, text: Record<IslandId, { title: string; line: string }>)` — absolutely positioned buttons updated each frame from projected anchors, hidden when behind the camera.
  - In stage 1, `select(id)` flies in and then dispatches `CustomEvent('world:island', { detail: { id } })` on `#world`; the second plan turns that into opening the island's list. The preview page shows a small HTML card "Острів <title> відкриється на наступному етапі" with a back button that calls `flyTo('overview')`.
- Label copy (Ukrainian for the preview; the second plan moves it into locale files): systems "Системи" / "Складне, доведене до релізу"; ai "ШІ в бізнесі · Kness Group" / "Інженерія й агенти в енергетиці"; games "Ігри й творчість" / "Моди, ШІ, що вчиться, гейм-джеми".

- [ ] **Step 1: Write failing tests**

```ts
const rig = new CameraRig(cam);
expect(rig.flyTo('games', { position: new Vector3(10,0,0), radius: 7 })).toBe(true);
expect(rig.state).toBe('flying');
expect(rig.flyTo('ai', { position: new Vector3(-10,0,0), radius: 7 })).toBe(false);
rig.update(0, { x: 0, y: 0 }); rig.update(1.7, { x: 0, y: 0 });
expect(rig.state).toBe('focused');
expect(cam.up.y).toBeCloseTo(1); // no roll
```

and in `picking.test.ts`: a ray through the centre of `pick_ai` returns `'ai'`; a ray hitting nothing returns `null`.

- [ ] **Step 2:** Run `tools/node.sh test`. Expected: FAIL.
- [ ] **Step 3:** Implement and wire into `main.ts`.
- [ ] **Step 4:** Run tests. Expected: PASS. Manual check in the built page: double-clicking an island flies once; clicking another island mid-flight does nothing; Tab reaches the three labels in order.
- [ ] **Step 5: Commit**

```bash
git add world/src/picking.ts world/src/labels.ts world/src/rig.ts world/src/main.ts world/index.html world/test/flyto.test.ts world/test/picking.test.ts
git commit -m "Hover, select and fly to an island"
```

### Task 9: Post-processing, poster and budgets

**Files:**
- Create: `world/src/post.ts`, `world/scripts/budget.mjs`, `world/scripts/poster.mjs`
- Modify: `world/src/main.ts`, `world/package.json`

**Interfaces:**
- Produces:
  - `createPost(renderer, scene, camera, s: ReturnType<typeof settingsFor>): { render(dt: number): void; setSize(w: number, h: number): void; dispose(): void }` — always ACES filmic tone mapping; `BloomEffect` (luminance threshold so only emissive/pulse/spark pixels bloom) at half resolution when `s.bloom`; otherwise renders directly.
  - `npm run budget` — fails (exit 1) when `dist` exceeds: total JS gzipped 500 KB, `scenes/overview.glb` 4 MB, everything under `dist` 6 MB; prints a table.
  - `npm run poster` — runs after a build inside the Playwright container, loads the page at 1600×900 with `?still=1` (freezes `t` at 4 s), saves `public/poster.webp` (quality 80, ≤ 120 KB).
- Modify `package.json`: `build` becomes `tsc --noEmit && vite build && node scripts/budget.mjs`.

- [ ] **Step 1:** Run `tools/node.sh run build` before the change and note the budget table (expected to pass already).
- [ ] **Step 2:** Implement `post.ts`, `budget.mjs`, `poster.mjs`; wire `post` into the loop.
- [ ] **Step 3:** Run `tools/node.sh test && tools/node.sh run build`. Expected: tests PASS, budget table printed, exit 0.
- [ ] **Step 4:** Generate the poster, rebuild, screenshot with `tools/shoot.sh`. Expected: desktop shot shows bloom on pulses and the portal; phone shot (tier capped at 2) also renders; the poster file exists and is ≤ 120 KB.
- [ ] **Step 5: Commit**

```bash
git add world/src/post.ts world/src/main.ts world/scripts/budget.mjs world/scripts/poster.mjs world/package.json world/public/poster.webp
git commit -m "Add bloom by tier, a poster frame and download budgets"
```

### Task 10: Private preview for the owner

**Files:**
- Create: `tools/preview.mjs`

**Interfaces:**
- Produces: `node tools/preview.mjs` → folder `preview/` with `index.html` (the built page without `<!doctype>`, `<html>`, `<head>`, `<body>` wrappers, keeping `<title>Острови ifoxp</title>`, the stylesheet link and the module script) and every other file from `world/dist` at the same relative paths. `.glb` files are copied as `.glb` and listed for publishing with content type `model/gltf-binary`.

- [ ] **Step 1:** Implement and run `tools/node.sh exec -- node ../tools/preview.mjs`. Expected: `preview/index.html` has no `<html` and no `<!doctype`.
- [ ] **Step 2:** Publish with the Artifact tool: `file_path` = `preview/index.html`, `files` mapping each other file in `preview/` to its own relative path (glb with `contentType: "model/gltf-binary"`), icon `globe`. If the publish refuses the `.glb` type, change `preview.mjs` to copy scenes as `.bin` (content type `application/octet-stream`) and have `loadScene` fetch the ArrayBuffer and call `GLTFLoader.parse`; republish.
- [ ] **Step 3:** Open the published page in the Artifact viewer and confirm the world runs (not the fallback). Send the owner the link via `tg-notify.sh` with a `--link` button and ask for feedback on the overview. Iterate on Tasks 6a–9 from the owner's notes; each round republishes to the same artifact path.
- [ ] **Step 4: Commit**

```bash
git add tools/preview.mjs
git commit -m "Package the world as a private preview page"
```

Stage 1 is done when the owner says the overview is what they want. Shipping it to ifoxp.top happens in the second plan, together with the content pages.
