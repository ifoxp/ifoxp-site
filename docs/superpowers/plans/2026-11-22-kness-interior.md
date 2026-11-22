# Kness Island Interior Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Clicking the Kness island opens its own night scene with a guided tour of its projects: four headline districts and the secondary projects along a glowing path, a fox guide, and a case panel per project.

**Architecture:** A second baked scene (`art/scenes/kness_interior.py` → `out/island_ai.glb`) built from the Kness prop kit, with named empties that mark tour stops and the fox's path. The runtime loads it on demand after the fly-in, swaps the overview out, and drives a pure `Tour` (stops, next/prev, deep link) that moves the camera, the fox and the HTML case panel. Project texts live in `content/projects/*.md` and are bundled at build time.

**Tech Stack:** Blender 5.0.1 scripts (bpy/bmesh), three 0.170.0, postprocessing 6.36.4, Vite 5.4.11 (`import.meta.glob` with `?raw`), vitest + jsdom, node:test for art checks, @gltf-transform/cli 4.1.0 (owner approved) for quantization.

**Spec:** `docs/superpowers/specs/2026-11-21-3d-islands-design.md` (see "Addendum 2026-11-22" for the approved Kness interior design).

## Global Constraints

- Work projects: only "Kness Group" is named; no people, clients, internal system names or third-party product names ("the corporate ERP"); no internal URLs or code. Texts are shown to the owner in one batch before they are committed.
- Metrics only as confirmed in `AllInfoProjects/Відповіді власника.md` (≈600 users, 50 people / 4 departments, 15 engineers, ≈10 designers, 4 h → 2 min, ≈100 users, 300 items).
- AI-assisted work wording per the spec's "AI-assisted work" section.
- The fox is an original low-poly character, not a copy of any existing fox or mascot.
- Night light everywhere (spec addendum); the Kness interior keeps the topo-model style (no cubes).
- Island scene budget: 3–6 MB on a phone, up to 10 MB desktop; draw calls < 150 phone.
- The private preview page forbids WebAssembly, blob: fetches and blob: images: no meshopt/draco/KTX decoders; quantization (KHR_mesh_quantization) is decoder-free and allowed.
- `AllInfoProjects/` is never committed or published.
- No new runtime npm dependencies.

## Review Focus

1. Back pressed while the island scene is still downloading → the load is aborted and the overview returns with no error (Task 4 test `abort mid-load returns to the overview`).
2. Portrait phone → the camera stands further back so the stop is not hidden under the bottom-sheet panel (Task 3 test `portrait poses stand further back`).
3. Keyboard only → arrows move through stops, Esc goes back to the islands, focus lands in the panel (Task 5 tests).
4. Island scene fails to load (network, tier 0) → the panel lists the island's projects as plain HTML instead of a blank canvas (Task 4 test `load failure falls back to the project list`).
5. Deep link `?project=<slug>` → the world flies into the right island and opens that stop; an unknown slug opens the first stop (Task 3 tests).

---

### Task 1: Project content files and parser

**Files:**
- Create: `world/src/content.ts`, `world/test/content.test.ts`, `content/projects/*.md` (Kness: 4 headline + 6 secondary)

**Interfaces:**
- Produces: `interface Project { slug: string; island: 'systems'|'ai'|'games'; tier: 'headline'|'secondary'; order: number; kind: string; period: string; stack: string[]; metrics: { uk: string[]; en: string[] }; links: string[]; text: Record<'uk'|'en', { title: string; summary: string; role: string; body: string }> }`; `parseProject(md: string): Project` (throws `Error` naming the missing field); `projectsOf(island): Project[]` sorted by tier then `order`.

File format (front matter `key: value`, lists as `[a, b]`; body split by `# uk` / `# en`):

```
---
slug: ai-chat-platform
island: ai
tier: headline
order: 1
kind: work
period: 2024–2026
stack: [Python, FastAPI, Docker]
links: []
title.uk: Платформа ШІ-агентів
title.en: AI agent platform
summary.uk: …
summary.en: …
role.uk: …
role.en: …
metrics.uk: [≈600 користувачів]
metrics.en: [≈600 users]
---
# uk
## Задача
…
# en
## Task
…
```

- [ ] **Step 1: Write failing tests** — `parses front matter, lists and both language bodies`; `throws naming the missing field when slug is absent`; `projectsOf('ai') puts headline before secondary, by order`; `every shipped Kness file parses and has text in both languages` (globs the real files).
- [ ] **Step 2: Run** `tools/node.sh test` — Expected: FAIL, `content.ts` missing.
- [ ] **Step 3: Implement `parseProject` and `projectsOf`** — files bundled with `import.meta.glob('../../content/projects/*.md', { query: '?raw', import: 'default', eager: true })`; no YAML library.
- [ ] **Step 4: Draft the 10 Kness files** from `AllInfoProjects/Робочі проекти/*` and `AllInfoProjects/Відповіді власника.md`: headline `ai-chat-platform` (open-web-ui-api + kness-agents platform), `team-planning` (open-project), `power-line-tools` (powerline-sag-tool + AutoCADExtensions), `calc-generator` (types-auto-write); secondary `research-assistant` (co-scientist), `meeting-notes` (recall-ai), `company-bot` (kness-bot), `price-search` (searchitems), `erp-agents` (kness-agents in the ERP), `youth-hackathon` (hackathon-2026, public link allowed).
- [ ] **Step 5: Run** `tools/node.sh test` — Expected: PASS.
- [ ] **Step 6: Commit the parser and tests only**; the 10 texts stay uncommitted until the owner approves them (Task 8 sends the batch).

### Task 2: Interior scene build and the fox

**Files:**
- Create: `art/scenes/kness_interior.py`, `art/scenes/islands/fox.py`, `art/tests/interior.test.mjs`
- Modify: `art/scenes/islands/ai_kit.py` (ops centre, drafting table, generator machine), `art/run.sh` (quantize step), `world/scripts/copy-assets.mjs` (copies `island_*.glb`)

**Interfaces:**
- Consumes: `ai_kit` props, `lib.bake.bake_island(..., blocks=True)`, `lib.export.glb`, `NIGHT` light from `scenes/overview.py`.
- Produces in `out/island_ai.glb`: empties `stop_<NN>_<slug>` (NN = tour order, 01…; slug from Task 1) at each object's focus point; `path_tour_NN` (≥ 24 points, a loop through every stop at ground level); a node `fox` with children `fox_leg_fl|fr|bl|br`, `fox_tail`, `fox_head` (origins at their joints); live-screen empties `screen_ai_tasks` (ops centre) and `screen_ai_profile` (drafting table); existing roles (`emit_`, `spin_`, `path_`, `car_`, `beacon_`) keep their meaning.

Layout (metres, island radius 14): the AI core at the centre is stop 01 (AI chat platform); the other districts on a ring of radius 7 at 0° (team planning, 02), 180° (power lines, 03), 270° (generator, 04), with 90° (behind the core) left for the turbines and the substation; six secondary objects on radius 10.5 between them (05–10).

- [ ] **Step 1: Write failing art tests** — `the interior has a stop per Kness project in tour order` (10 stops, NN 01..10 contiguous, slugs match Task 1 file names); `the tour path is a loop of at least 24 points`; `the fox has four legs, a tail and a head`; `the interior stays inside 6 MB and 150 primitives`; `positions are quantized (KHR_mesh_quantization)`.
- [ ] **Step 2: Run** `tools/arttest.sh` — Expected: FAIL, `out/island_ai.glb` missing.
- [ ] **Step 3: Model the three new hero props** in `ai_kit` — `ops_centre(at)`, `drafting_table(at)`, `generator_machine(at)` each returning `(body, glow)`; judge each in `scenes/studio.py` and copy original/v1 renders into `AllInfoProjects/порівняння/`.
- [ ] **Step 4: Model the fox** in `fox.py`: `fox(at) -> Object` (≈0.6 m long, faceted orange body, white chest and tail tip, dark paws), parts named as above.
- [ ] **Step 5: Build the scene** in `kness_interior.py` (topo terraces at the larger radius, the props, secondary kit objects, path, stops) and add `npx -y @gltf-transform/cli@4.1.0 quantize` before `tools/pack.mjs` in `art/run.sh`'s pack step.
- [ ] **Step 6: Run** `art/run.sh scenes/kness_interior.py -- --samples 160` then `tools/arttest.sh` — Expected: PASS.
- [ ] **Step 7: Commit.**

### Task 3: Tour model and camera poses

**Files:**
- Create: `world/src/tour.ts`, `world/test/tour.test.ts`

**Interfaces:**
- Produces: `class Tour { constructor(stops: Stop[]); readonly index: number; get current(): Stop; next(): Stop; prev(): Stop; select(slug: string): Stop }` (next/prev wrap; unknown slug → first stop); `interface Stop { order: number; slug: string; at: Vector3 }`; `stopsFrom(root: Object3D): Stop[]` (from `stop_NN_slug`, sorted by NN, via `roleOf`); `stopPose(at: Vector3, centre: Vector3, aspect: number): { pos: Vector3; look: Vector3 }` — camera 6 m out from the island centre beyond the stop, 3.2 m up, looking 0.6 m above the stop; for `aspect < 1` the distance is ×1.45; `projectFromUrl(search: string): string | null` (`?project=<slug>`).
- Modifies: `world/src/roles.ts` — role `{ kind: 'stop'; order: number; slug: string }` for `stop_(\d+)_([a-z0-9-]+)`.

- [ ] **Step 1: Failing tests** — `next and prev wrap round the stops`; `select finds a stop by slug and falls back to the first`; `stopsFrom orders stops by their number`; `portrait poses stand further back` (distance ratio ≥ 1.4); `the camera looks at the stop from outside the island`; `projectFromUrl reads ?project=`; roles test `reads a tour stop`.
- [ ] **Step 2: Run** `tools/node.sh test` — Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit.**

### Task 4: Entering and leaving the island

**Files:**
- Create: `world/src/island.ts`, `world/test/island.test.ts`
- Modify: `world/src/main.ts` (replace the "opens at the next stage" card for `ai`), `world/index.html` (loader reuse, panel markup), `world/src/rig.ts` (`flyToPose(pos, look)`)

**Interfaces:**
- Consumes: `loadScene(url, signal, onProgress)`, `Tour`, `stopsFrom`, `stopPose`, `createPanel` (Task 5), `createScreens`, `buildOverview`'s material swap (export the per-mesh swap as `stylize(root, palette, settings)` from `overview.ts` so both scenes share it).
- Produces: `enterIsland(id: IslandId, ctx): Promise<IslandSession | null>` — loads `./scenes/island_<id>.glb` (or `.gltf.json` when the page's meta points at JSON), shows progress in `.world-loader`, hides the overview root, adds the island, starts the tour at `projectFromUrl` or stop 1; returns `null` and shows the project list in the panel when loading fails. `IslandSession { tour: Tour; goTo(slug|'next'|'prev'): void; update(t, dt): void; leave(): void }`. Only `ai` is enterable; the other islands keep today's card.

- [ ] **Step 1: Failing tests** (jsdom, `loadScene` injected) — `abort mid-load returns to the overview`; `load failure falls back to the project list`; `entering starts at the deep-linked stop`; `leave restores the overview and removes the island`.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement** `island.ts`; wire it in `main.ts` after the fly-in to `ai` completes; Back calls `leave()` then `rig.flyTo('overview')`.
- [ ] **Step 4: Run** `tools/node.sh test` and `tools/node.sh run build` — Expected: PASS, build OK.
- [ ] **Step 5: Commit.**

### Task 5: Case panel

**Files:**
- Create: `world/src/panel.ts`, `world/test/panel.test.ts`
- Modify: `world/index.html` (panel styles: right-side card on landscape, bottom sheet on portrait)

**Interfaces:**
- Produces: `createPanel(root: HTMLElement, nav: { next(): void; prev(): void; back(): void }): { show(p: Project, lang: 'uk'|'en', pos: { index: number; total: number }): void; list(ps: Project[], lang): void; hide(): void }`. Shows title, summary, metrics as a row of chips, role, stack, body (rendered from the restricted Markdown: headings, paragraphs, lists, links), "1 / 10", Back / Next / "До островів".

- [ ] **Step 1: Failing tests** — `shows title, summary and metrics of a project`; `Next and Back buttons call the navigation`; `ArrowRight / ArrowLeft move and Escape goes back`; `focus moves into the panel when a project opens`; `body markdown renders headings, lists and links, and escapes HTML`; `list shows every project as a link`.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit.**

### Task 6: Life in the island — fox, live screens, motion

**Files:**
- Create: `world/src/fox.ts`, `world/test/fox.test.ts`
- Modify: `world/src/screens.ts` (screens `tasks`, `profile`), `world/src/island.ts`

**Interfaces:**
- Produces: `createFox(node: Object3D, path: Vector3[]): { runTo(target: Vector3): void; update(t: number, dt: number): void; readonly moving: boolean }` — walks along `path_tour` to the path point nearest the target at 2.2 m/s, legs swing ±0.6 rad at 9 rad/s while moving, idle tail sway; `SCREENS.tasks` (a kanban with three columns whose cards move every few seconds) and `SCREENS.profile` (a power-line route profile that draws itself, with the sag curve).
- [ ] **Step 1: Failing tests** — `the fox reaches the stop and stops moving`; `the fox takes the shorter way round the loop`; `screens include tasks and profile`.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement**; the island session calls `fox.runTo(stop.at)` on every tour move.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit.**

### Task 7: Island look and critic loop

**Files:**
- Modify: `world/src/post.ts` (`createPost(..., { dof: boolean })` — tilt-shift only in island mode), `art/scenes/kness_interior.py`, `ai_kit.py`

- [ ] **Step 1: Failing test** — `post.test.ts`: `island mode adds the tilt-shift pass, the overview does not` (count passes/effects).
- [ ] **Step 2: Run** — Expected: FAIL. **Step 3: Implement. Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Screenshot the island** (every stop, desktop and phone) with a script like `art/out/shots.mjs`, have the critic (sonnet) judge against the reference sites, fix the top items; at most 3 rounds; before/after into `AllInfoProjects/порівняння/острови/`.
- [ ] **Step 6: Commit.**

### Task 8: Release to the owner

- [ ] **Step 1:** Run the whole suite (`tools/node.sh test`, `tools/arttest.sh`, `tools/node.sh run build`), repack the preview (`tools/preview.mjs` must also inline `island_*.glb`), check it under the strict CSP, publish to the same artifact.
- [ ] **Step 2:** Send the owner the 10 case texts as one batch (Telegram summary + the files' paths); commit the texts only after his approval.
- [ ] **Step 3:** Final whole-branch review by a fresh reviewer on the most capable model; fix Critical/Important with tests.
