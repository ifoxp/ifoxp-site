# Design status: «Жива типографіка» (the page's design session)

The design chat's own log. The world session's log is `STATUS.md`; don't edit it. Newest entries at the bottom.

## 2026-11-28 — start

- Read `docs/SITE-HANDOFF.md`, the current page `spikes/site/index.html` (v9 of the live prototype),
  `content/projects/*.md`, and the owner's private folder (facts only: answers, top-46 ranking, both overviews, the
  key project descriptions, CV text).
- Finding: **Cormorant is variable on Google Fonts** (`wght` 300..700, Cyrillic included); the page just loads the
  static 600/700 cuts. So idea 1 (weight swells under the cursor) needs no font swap. For weight **and** width:
  `Playfair` (wght 300..900, wdth 87.5..112.5, opsz) or `Roboto Serif` (wdth 50..150) — both have Cyrillic.
- Finding: the tower card «617 · Ігри 2000-х у браузері» reads as 617 games; it is 617 commits (5 games).
- Plan for the kinetic type: JS writes only `--mx/--my` (pointer) on `:root`; each letter knows its centre
  (measured once on load/resize); CSS does the rest with `hypot()`/`exp()` into `font-variation-settings` and colour.
- Station text draft v1: `docs/STATION-TEXTS.md`.
- Waiting on the owner: where to start (ideas 1-5), main visitor, languages.

## 2026-11-28 — owner's answers

- **Languages:** Ukrainian + English with a switch from day one. All text lives under keys, so a new language is
  one more file.
- **Freedom:** fonts and the whole style may be redone from scratch, as long as it ends up beautiful.
- My call on i18n: one dictionary file per language (`i18n/uk.json`, `i18n/en.json`, flat dotted keys like
  `summit.title`), markup carries `data-i18n` keys; the switch swaps text live (the film keeps playing, kinetic
  letters are re-split); a missing key falls back to `uk`. Later the production build bakes a static page per
  language (`/`, `/en/`) for search engines from the same files.

## 2026-11-28 — round 1: three kinetic-type variants of the first screen

- Owner: «surprise me, 3 variants of this style, the first page (about me), scroll allowed but the camera holds».
- Code: `spikes/type/` — `src/{a,b,c}.html` (templates), `i18n/{uk,en}.json` (all text by key), `lib/kinetic.{js,css}`
  (letter split, torch → `--k` per letter via CSS `exp()`, idle drift, language swap hooks), `build.py <round>` bakes
  the default language into `dist/<round>/` and freezes a copy of code, texts and frame per round.
- Variants: A «Жар» (Playfair: hairline caps heat to ember/white-gold under the cursor, sparks, warm light on the
  frame); B «Іній» (frost frames the window from the edges, the cursor thaws it, ice letters in Cormorant melt to
  gold, snow shies away); C «Титри» (Roboto Flex light condensed caps, letterbox + timecode 900, the cursor is a lens:
  letters widen into amber outlines with a glowing rune inside, the name decodes from runes on load/switch).
- Critic: r1 A7 B5 C6 → r2 A7 B6 C8 → r3 A8 B6 C8.5 → B rethought (knock-out letters fought the frame) → r4 B7.
- Screenshots: Playwright Chromium in the scratchpad (libgbm unpacked locally; the Chrome UA must be faked, or
  Google Fonts serves static cuts and the variable axes do nothing).
- Published: https://claude.ai/artifact/HMZEtzypzHsqKoVimKbqgo «Жива типографіка» (rounds page; v1/ holds round 1).

## 2026-11-28 — round 2: the world is the star

- Owner on round 1: «не подобається нічого… стиль не гарний»; same idea (the world reacts), research and make 3 new ones.
- Research: GoW 2018's UI is minimal and blends into the world (the Ragnarök UI lead admitted 2018's type was too small
  to read from a couch). Lesson taken: big kinetic letters fought the frame; let the places in the frame react.
- `lib/world.js`: station places as fractions of the 2560x1440 still (stones .575/.80, tower .715/.585,
  falls .755/.48, portal .91/.707, house .32/.46), mapped through the image's own object-fit crop; `WORLD.focus(id)`.
- `lib/kinetic.js`: `[label|ref]` keyword markup in strings (`data-rich`, also baked by build.py); the dictionary is
  loaded before the ready hook; `torch.goal` steers the idle torch. Sources moved to `src/<round>/`.
- Variants: A «Головне меню» (Forum caps, rune emblem, glow selector, waypoint beam + ring on the place, ↑↓/Enter,
  idle walk); B «Мапа світу» (rune markers on stems at the real places, proximity opens cards, parallax; phones pan
  the world with a rune compass); C «Пролог» (game subtitles one line per scroll step, Alegreya Sans, the line looks
  at its place, amber ◆ keywords open a card hung from the place's beam).
- Critic: A 7 → 7.5, B 6 → 7, C 8 → 8.5. Published as round 2 on the same artifact (round 1 kept below).

## 2026-11-28 — round 3: a portfolio about me

- Owner on round 2: search more; this is a portfolio — Midgard is only the visual theme and must stay out of the text
  (the text is about him); 3 new concepts where text or something else reacts to the mouse; fresh ideas.
- Research: 2025–26 trends — Apple's Liquid Glass on the web (SVG feDisplacementMap as backdrop, Chromium only),
  physics typography (matter.js tiles you can throw), portfolios that answer questions about their author.
- Text: new keys `p.*`, `proj.<id>.{t,n,d,tag}` (8 projects), `skills.list|key`, dialogue `q.N`, `q.N.kw`, `a.N`.
  No world/place wording anywhere in these keys.
- Variants: A «Рідке скло» (glass cards refract the frame at their rims, tilt + highlight toward the cursor, a glass
  drop magnifies under the cursor; name and intro straight on the frame); B «Розмова» (RPG dialogue choices 1–6 +
  typed questions routed by keyword stems to written answers, subtitle answers with ◆ projects opening cards, a quiet
  project row top right, light shifts per topic); C «Стос» (matter.js 0.19.0 from cdnjs: 8 project cards + 8 skill
  pills fall, drag/throw, cursor sweeps them, click opens a project).
- Critic: B 8, C 7.5, A 7; fixes applied (B project row + softer card, C fewer/glassier tiles, A no big pane, magnifier).
- Published as round 3 (rounds 1–2 kept below).

## 2026-11-28 — round 4: five text layers on the film page

- Owner on round 3: «чесно, не подобається». Reference for the background: the world session's «Макет Мідгарду»
  (https://claude.ai/artifact/4ECzFUuRxgGqc9Ur8Msp36). «Forget everything, research again, make 5 variants that
  surprise me», placed into exactly that page.
- Research: 2026 "majestic" film title cards (large light hollow caps over footage; environmental type, Severance),
  Snow Fall's restraint, museum label hierarchy, game UI.
- `lib/film.js` + `lib/film.css`: the film page's mechanics (intro, flight clips between 6 stations, dissolve on far
  jumps, preload) with the text drawn by each variant's `window.RENDER`; station data, project meta (stack, year,
  tier); `?shot=<station>` for headless shots over `posters/<id>.jpg` (last frames of the clips, local only:
  headless Chromium can't play H.264). `src/v4/_body.html` is shared via `<!--include:…-->` in build.py.
- Variants: A «Титульна картка» (Tenor Sans hollow caps, credits spine, cursor fills letters) 8.5; D «Ретроспектива»
  (exhibition poster + matte object labels, spotlight) 8; C «Журнал» (Literata long-read column, facts box, a huge
  outlined pull figure) 7.5; B «У просторі» (planes in depth, signs with thickness, set turns with the cursor) 7;
  E «Інвентар» (character sheet, tiered item cards, achievement toast, skill tree, quest) 7.
- Published as round 4 (clips copied server side from the reference artifact; rounds 1–3 kept below).

## 2026-11-28 — study: s1spa.dev (the owner's reference for interaction)

- One three.js scene (0.160, no framework); motion mostly in vertex shaders, one loop sets uniforms.
- Wheel hijacked into stop-to-stop "flights": deltaY sums to 25 → one step; 220 ms lock after a flight eats trackpad
  inertia; cosine ease, duration clamp(1000 + dist·5, 1300, 2400) ms; camera path = centripetal Catmull-Rom for
  position and look-at, look-at lags (damp rate 6). `damp(a,b,r,dt)=a+(b-a)(1-e^(-r·dt))` everywhere.
- Text panels only at rest (within 0.36 of a stop): opacity + blur(8px)→0 + translateX(-24px), cubic-bezier(.16,1,.3,1);
  clip-path wipe with a glowing caret; typing with the untyped tail `visibility:hidden`; scramble 45 ms per glyph.
- Mouse: camera parallax ±1.6/±0.9 smoothed (rate 3), off after 2.5 s idle; ground ripple and wall bulge at the cursor
  ray; hover on 3D objects turns the camera toward them and wakes them; HTML link hover drives the same 3D reaction.
- Post: bloom + one pass (band glitch, radial chromatic aberration, scanlines, grain, vignette); glitch strength =
  camera speed. Sound: ambient through a lowpass that drops to ~800 Hz while passing the wall; synth blips on hover.
- Gate: fake progress to 92% while compiling; cursor flashlight via CSS vars + mask; the enter click unlocks audio.
- Perf: DPR cap 1.5, adaptive DPR/effects by fps every 3 s, reduced-motion runs time at 0.35x.
- For our film page: wheel → snap flight (we have clips; an image sequence on canvas would scrub), text only at rest,
  speed-driven grain/aberration over the video, cursor parallax on the video layer, menu hover ↔ frame reaction,
  lowpass sound during flights, gate flashlight, hash route per station.

## 2026-11-28 — round 5: a living layer over the film (s1spa-level interaction)

- Owner: research everything, google new ideas, 3 new designs with s1spa's ideas, quality equal or better, in his theme;
  rework the site if the pre-rendered 3D gets in the way.
- Answer: keep the renders as the beauty layer; add `lib/fx.js` — one WebGL2 pass over the film (the playing clip or the
  station still as a texture): depth parallax from `depth/<station>.png` (Depth Anything V2 Small, CPU, made in the
  scratchpad; white = near), a cursor torch that relights by depth, 3 depths of procedural snow parted by the cursor,
  a push-in toward a place (`FX.focusPlace`) with the rest dimmed, radial smear + chromatic split + grain by flight speed.
- `lib/film.js`: `data-wheel` → one flight per wheel notch (threshold 25, lock while flying + 220 ms), arrows/PgDn;
  `flying` class; `FILM.go(id)`; hash per station; waits for the gate. `lib/fxui.js`: gate flashlight + enter (unlocks
  sound), WebAudio wind (brown noise, gusting band-pass) muffled by a low-pass while flying, hover chimes, text at rest
  (`data-rv` blur-in / wipe with a caret, `data-decode` titles decoding out of runes).
- Designs: B «Глибина» 8.5 (rune rail on the summit → push-in + beam + number on the real place; stone tablets with
  grain and edges tilting to the cursor), A «Смолоскип» 8 (round 4's title cards alive, strong torch), C «Компас» 7
  (compass bar of rune markers that turns with the flight, objective + codex).
- Depth maps for the station posters are temporary (cube blockout); real renders need their own (or a Z pass).

## 2026-11-30 — the «Усі проєкти» portal page (spikes/portal/)

- Owner: the portal is now the main portfolio content (forget the 3D islands); a separate page, Norse in style, for tech
  leads first. Everything lives in `spikes/portal/`: `BRIEF.md` (shared brief; its ROUND 2 section = the owner's four rules),
  `CRITIC.md` (critic brief), `data/index.uk.json` (39 projects) + `data/projects.uk.json` (5 full write-ups: nfsu-browser,
  kermo, ai-platform, powerline, leyfall), `media/` (webp + short mp4, 7.7 MB), `research/` (web-frontier, concept-and-content),
  `tools/shoot.sh` (Docker Playwright screenshots; SwiftShader is slow — wait 3 s+ after moves).
- Review page (all variants, every round kept): https://claude.ai/artifact/BMUYpDBtB59CGjep6v4kxa (staged from the
  scratchpad: variants copied under portal/, back links rewritten to the hub).
- Owner's rules (memory: portal-page-rules): no myth words in visible text; obvious clicks and ~40 projects with search and
  a technology filter; a custom cursor that fits and interacts; most important first, then deeper.
- Variants: A «Лапідарій» (carved stones, torch cursor; critic 5 → 7; paused), B «Кузня» (forged rods, live demos per project,
  tongs cursor; 6 → 6.5 → 7 → 7.5, r5 polish; paused), old C «Верстат Норн» (loom; rejected, archived in `c-loom/`).
- **Chosen: C «Мапа»** (owner: «просто імба»): an engraved survey map with semantic zoom (overview → region → project
  panel in three layers), a loupe cursor, a synced side list. r1 critic 6.5; r2 did the owner's notes (gentle magnet;
  distinct terrain per group; themed districts in `c/js/districts.js`, owner can move a project by one line) + the critic's
  (site plan on the map when a project is open, wide panel, label clipping, tech popover, compass cursor off the map).
  Remaining problems for tomorrow: `c/CRITIC-r2.md`.
- Data doubts to raise with the owner: Kermo «108 завантажень» on the film's tower station is mostly update checks (7 real
  downloads); several public repos still have leaked keys in history (Alexa, SpaceRog, minecraft-translations) — links
  left empty until revoked.

## 2026-12-01 — «Мапа»: the project town (NFS first)

- Repo moved: everything is in `/home/ifoxp/my-projects/ifoxp-site` (branch site-fire-fox). Variants A, B and the loom were
  deleted (copies in `/home/ifoxp/my-projects/_backup_ifoxp-site-fox_2026-12-01/spikes/portal/`); only `spikes/portal/c/`.
- Test page that opens straight into the map: https://claude.ai/artifact/2SLuAxF8g8q2cLzaRev7z7 (staged in the scratchpad:
  a redirect root page → portal/c/index.html; back links point to it).
- `shoot.sh` now uses its own `spikes/portal/tools/node_modules/playwright-core@1.64.0` (world/node_modules is gone).
- New zoom level (owner's idea): past the project level the NFS marker opens a drawn town — quarters = architecture layers,
  buildings = nodes (tech in the windows), streets = edges with labels, signposts = stack with «why», a monument with
  the headline numbers. `#nfsu-browser/misto`; `js/town.js` + a hand-tuned table `js/towns/nfsu-browser.js`;
  `js/towns/index.js` lists towns. Zoom elsewhere now stops a little past project level.
- Panel: stray «·» before headings → numbers 1.1…3.x; the apologetic «Повного розбору…» line and grid ref in the header gone.
- My own read: the town is legible but looks like a tidy architecture diagram (rectangular blocks on a grid), not yet a
  drawn town — next: freer footprints, irregular street lines, ink texture.
- Left (owner said: tomorrow): short-project «village» on the map (builder stub in town.js, not wired); a full sweep for
  stray glyphs / empty boxes; search at word starts; distinct legend symbols «сильний»/«інший»; no grid refs in list rows;
  solid sticky group headers; town label overlaps («потік команд Direct3D»), two streets sharing a corridor, phone +/−
  over the infrastructure quarter; towns for Kermo, AI platform, powerline, Leyfall. Nothing committed yet.
- Owner's notes on the town (evening 2026-12-01), START TOMORROW WITH THESE:
  1. The town is too simple and not beautiful; it must belong to the map — the same engraved style, drawn INTO the terrain,
     not a dark diagram card laid over it.
  2. Towns must never overlap other projects on the map (his shot: the NFS town under «Панель домашнього сервера» and Alexa).
     Each project gets its own territory; its town fits inside it.
  3. No button: pure wheel zoom. Zooming in, the town appears small in the terrain at the project's spot, and grows into the
     full town as you keep zooming — the town lives in map coordinates (true semantic zoom).
  4. Bug in his shot: labels get selected (blue highlight) while dragging the map — `user-select: none` on map labels
     during pan.

## 2026-12-02 — «Мапа» r4: the town engraved into the map

- Done (owner's four notes): the NFS town is drawn on the map canvas in its ink (wall with towers and gates, districts =
  architecture layers, landmarks = 14 nodes, main streets = 13 edges with labels, stack squares with «why», monument with
  the numbers; filler houses/fields are decoration). Every detailed project has a reserved territory (layout.js), nothing
  overlaps. Pure wheel zoom: silhouette → district names → landmark names → streets, tech, stack, monument. «Відкрити
  місто» removed («Показати на мапі →» in the panel). Labels no longer get selected while panning. Test page updated (v3).
- Weak: the plan reads radial (polar split, like a dartboard) — a true Voronoi ward split would look more like a town;
  long landmark names wrap to 3–4 lines; a landmark can sit on a street; dead CSS from the old town in map.css.

## 2026-12-02 — «Мапа» r5: Google-like LOD + 3D hologram town

- Owner disliked the r4 «dartboard» at group zoom; wants Google-Maps LOD and a tilt into a 3D hologram up close (mood ref:
  Cyberpunk 2077 map, our palette). Research: `spikes/portal/research/zoom-3d-town.md`.
- Built: marker only below s 1.35 → main streets → plan with 14 landmarks → all buildings flat → s 2.6–3.8 pitch 0→50°,
  bearing 0→−14°, heights 0→full (zoom cap 5.4). Streets-first layout in `js/town.js` (districts as bands by data flow,
  A* streets merging into avenues, landmarks on whole blocks). 3D in `js/town3d.js` (three 0.186.1 from jsDelivr via an
  import map, lazy): terrain texture ground, additive engraved-hologram shader, rune-blue fat-line edges, gold hover,
  DOM labels projected. Without WebGL2 / SwiftShader / ?gl=0: 2.5D fallback in the 2D canvas. Test page v4.
- Gaps: 2D→3D hand-off not pixel-identical (150 ms fade); pan/zoom under tilt approximate (no ground raycast); flat plan
  still a grid of square blocks; no hover flicker; real-GPU performance unmeasured; only NFS has a town.

## 2026-12-02 — «Мапа» r6: towns on terrain parcels, adaptive cursor, clean 3D

- Owner: the town must sit logically on the land; a script splits each island by terrain into a parcel per project, the
  town fits inside. Built `js/parcels.js` (terrain-cost split, borders on ridges/shores, bigger parcels for detailed and
  S/A projects; faint survey lines at group zoom); NFS town on its largest flat terrace, streets along contours, nothing on
  water/slopes, marker at the town centre.
- Cursor near towns: a small ring with a dot (gold over a building); the card sits beside the building, the click hint is
  its last line; the building's floating name hides while the card shows.
- 3D fixes: depth prepass (no see-through), antialiased/faded floor rules and hatching (no moiré), labels on own roofs and
  hidden when occluded, gaps between buildings.
- Weak: the NFS terrace is a narrow ridge, so the town is a long thin hill village, smaller than r5; streets bunch in
  the middle and flat-plan labels crowd. Options: a terrace minimum size (pick/flatten a wider site), or allow two
  terraces joined by stairs. Parcel lines are stepped. Test page v5.

## 2026-12-02 — «Мапа» r7: NFS town as a Norse settlement (direction В + warmth from А)

- Critic on r6: 5/10, «a glass downtown, not our world» (`spikes/portal/c/CRITIC-town.md`, three directions). Owner chose
  В «Креслення, що встає з гравюри» + silhouettes and warm lights from А.
- Built: longhouses with steep gabled roofs (links → longer, not taller), huts for filler, one watchtower (tests), palisade
  with 3 gates on a hatched plinth, the widest flat terrace in the parcel; engraved log courses/roof hatching, rune-blue
  edges, paper-tone fog; amber windows, thin smoke, sparse snow, amber lights along streets in data-flow order (gold on
  hover); a faint main road build → browser → server → infrastructure; district names on the ground; labels on posts.
  2.5D fallback matches. Test page v6.
- Weak: the settlement is small on its terrace (huts tiny until close), plinth top has no texture, smoke reads as dotted
  columns in stills, real-GPU performance not measured (lights/smoke/snow redraw every frame while the town is on screen).

## 2026-12-02 — «Мапа» r8: critic items 1–4 (CRITIC-town-r2.md, 6.5/10 on r7)

- Farmsteads (yard + 2–3 outbuildings + wattle fence + path to the street; huts cluster near them, far land = fields);
  plinth ground (snow stipple, drifts, low stone walls between districts); the heart: «Потоки гри» as the central hall,
  square with a fire and a runestone «5 ігор · 617 комітів · 13 546 функцій · 60 fps»; a winding cobbled story road from
  the gate «Вхід: копія гри гравця» to the sea gate (`story: [...]` in towns/nfsu-browser.js); long detours rerouted
  the short way (Потоки гри → Рендер fixed). Test page v7.
- My read: the snow stipple is too dense/bright and reads as noise from afar — tone it down. Next: critic items 5–8
  (shore and jetty by the server district, building types per district, spruces/rocks/roof snow, light pools, softer
  smoke, rocky plinth edge); then towns for Kermo, AI platform, powerline, Leyfall; village for short projects.

## 2026-12-02 — «Мапа» r9: critic items 1–8 → critic 8/10 (CRITIC-town-r4.md)

- Built: calmer snow, untangled lines around the hall, shore + jetty + boats + racks at the sea gate («Сервер віддає
  модулі й сейви гравцям»), gates as structures with torches, a runestone stela with the numbers on a plaque, low uneven
  stone walls, district faces (smithies / storehouses on stilts / workshops / longhouses), spruces, boulders, roof snow,
  rocky terraced plinth edge, ribbon smoke, warm light pools. Test page v8.
- Critic r4: 8/10 — «a Norse settlement on a fjord now; ready to move on to the other towns after a short polish pass».
  Polish (all S): spruces darker with snow tips and engraved stroke, smaller than longhouses; thinner wind-bent smoke;
  every gate sits in the palisade with a road through it (remove the stray north gate); on the plan hide tech under names
  until hover, thinner streets by the hall; hut edges half as bright as the 14 landmarks; story road without the loop.
  Then: moonlight (one lit roof slope, soft shadows on snow, M); then the Kermo town to test the generator on another graph.
- r10 (polish, owner + critic r4): smoke only from real chimneys (smithies, the hall's smoke hole), short, thin, wind-bent;
  spruces placed only on flat ground outside the palisade with clearance (no clipping), dark with snow tips; only the two
  road gates remain, in the palisade; the road without the loop; tech under names only on hover; hut edges half as bright.
  Side effect: spruces are now sparse small specks (no groves) and the smoke is very faint in stills — one number each.
  Test page v9.
- Owner on r10: «тепер шікарно». Agreed plan: (1) fix the hitches/blank frames while a town loads (prefetch three.js +
  prebuild in idle time, no blank frame at the 2D→3D hand-off); (2) measure performance on the PC's RTX 5070 (Windows
  Chrome via CDP / WSL) + 4× CPU throttle, fix the worst; (3) then «такий світ для всього»: generalise the generator —
  full towns for Kermo, AI platform, powerline, Leyfall; small hamlets for the 34 short projects; one critic pass each.
- r11 (perf, measured in real Windows Chrome on the RTX 5070 via `spikes/portal/tools/perf/run.sh`): towns prefetch and
  prebuild in idle slices (ready ~0.6 s after the town is on screen), no blank frame at 2D→3D; quality tiers
  (`?tier=low|mid|high`, auto by GPU/RAM/cores, auto step-down); zero idle work (3D idle CPU 62 % → 1 %); 2D pan reuses the
  last painting, cached contour paths. Worst frames ~200 → 30 ms at 1×; at 6× CPU still 50–115 ms hitches (terrain on the
  main thread at load; sea hatching/fields/forest/borders not cached). Test page v10. r12 sent: worker/precomputed terrain,
  cache the rest, trace and kill the remaining long frames, transfer sizes.
- Parallel agents (owner: «зроби 2-3 агента», 2026-12-02): «Мапа» (perf; owns render/terrain/main/town3d/parcels/map.css),
  «Генератор міст» (owns town.js + towns/; towns for kermo, ai-platform, powerline, leyfall; villages/hamlets),
  «Дані» (done: `data/towns.uk.json` — 5 towns, 11 villages, 23 hamlets; doubts in `data/towns.README.md`).
- r12 perf: terrain/layout/parcels in a worker (`js/terrain-gen.js`, `js/terrain-worker.js`), all map layers cached,
  repaint sliced over frames, labels measured up front. 6× first frame 5.7 → 1.9 s; 1× smooth; 6× still 50–158 ms hitches
  (native canvas raster on the main thread). Transfer: page 134 kB brotli, three.js +169 kB near a town.
  r13 sent: whole 2D map in an OffscreenCanvas worker, canvas labels while moving.
- Town generator done (town.js + towns/): every project gets a settlement from data (town/village/hamlet); NFS plan
  unchanged. Live page still needs renderer integration (town3d dispose bug; villages/hamlets in main/worker) — queued to
  the perf agent after r13. Critic on new settlements (`c/CRITIC-towns-all.md`): Kermo 6.5, AI platform 6, powerline 6,
  Leyfall 6, Alexa 6.5, hamlet 7/5 — all «the same round pie». Generator now doing: shape from terrain/story, per-project
  signatures (pylons+wires / bridge / standing stones / mill / relay station), island decor, label budget, density.
  «Дані» agent: English data files (index/projects/towns .en.json).
- English data done: `data/index.en.json`, `projects.en.json`, `towns.en.json` (same ids/keys; check script in the
  scratchpad `check_en.py`). Code changes needed for EN mode later: `kind` values translated (districts.js:22 checks
  'робочий'; panel.js prints «… проєкт»); layer names translated (NFS ward table keyed by Ukrainian names — match by
  position); entry signs «Entry: ». Unsure terms (power-line jargon, Leyfall spell names) in its report — owner to check.
- Generator r13 done: town shapes from terrain/story (NFS kept via `legacy: true`), signatures in the plan (powerline
  pylons+wires, Kermo ditch+bridge, Leyfall standing stones, Alexa mill, AI-platform post station), island decor (Kness
  fields/hedges, Systems scarps, Games forest), label budget (*Full fields for hover), ~900 units²/building. 3D of the
  signatures/fields + stela + `w.hidden` + a proof-label bug in villages queued to the perf agent. Test page v11 (all 39
  settlements, smoke-tested, 0 console errors).
- r13 (perf agent): the 2D map renders in an OffscreenCanvas worker (`js/render-worker.js`, `?ow=0` fallback); all 39
  settlements built in the worker; renderer lists integrated (signatures in 3D, fields/hedges/scarps in the ground,
  rounded stela, sizes, fading neighbours, full texts on hover). 6× wheel-into-town long tasks 26 → 3; pan at 6× still
  3–4 frames of 60–170 ms (DOM label/list/panel layout). Test page v12.
- Film page now links to the map: «Увійти в портал» and the portal hotspot → `../portal/c/index.html`; the old
  placeholder `spikes/film/portal/index.html` redirects there. The map's «← до порталу» goes back to `../../film/#portal`.
- Running: perf r14 (canvas labels while moving, content-visibility, lazy settlements, УКР/ENG switch), generator (Alexa
  label bug, language-neutral towns), critic on all towns in live 3D.
- Owner bugs/ideas (2026-12-02, afternoon), queued to the perf/render agent:
  1. Zooming into a town shows 2.5D first, then 3D ~2 s later → decide the mode once at load; prepare 3D right after the
     first frame; in 3D mode never draw 2.5D (hold the tilt on the flat plan until GL is ready).
  2. The hover card flickers while the mouse moves over the tower → sticky hover with hysteresis, card placed once.
  3. Close-up must be a continuous world like Google Maps: tiled ground streamed around the view, neighbouring settlements
     streamed/disposed, panning moves into the next town (no grey void, no fall-back to the map), and the flat plan = the
     same GL scene at pitch 0 (no 2D/3D picture swap). Exit close mode only by zooming out.
- r14 (render agent) DONE: continuous close-zoom world (`js/world3d.js`): one GL layer from s 2.2 (exit only by zooming
  out < 2.08), tiled engraved ground painted by the render worker (512 px, 4 levels, coarser floor 1.6× the view, LRU
  80/64/48 tiles), settlements streamed nearest-first incl. hamlets (3D now), plan = same GL scene at pitch 0, current
  settlement follows the view centre. Owner bugs fixed: mode decided once (0 frames of 2.5D in 3D mode on cold load;
  3D ready ~2 s at 1×), hover flicker (0 card moves on the same building). УКР/ENG toggle (reload keeps the view).
  Perf 1×: first frame ~730 ms, 150+ fps, pan across 3 towns 0 long tasks; 6× wheel-in still has frames > 50 ms.
  Left: canvas labels while moving; soft/heavy ground tiles at s 5+; grid letters Cyrillic in EN; 3D ready faster.
  Test page v13.
- Owner (evening 2026-12-02): overview declutter (only group names + a few tier-S titles; more info on zoom); then
  stable layout by id (new projects never move existing ones), islands from data (`groups[].terrain`, a 4th group →
  a 4th island), c/HOW-TO-ADD.md; the map frame as a fixed overlay (now swims while dragging); no blurry half-res
  draft while panning (full-res tiles translated). All queued to the render agent.
- r14b + UI polish + r15 DONE (2026-12-02 evening), test page v15:
  - overview declutter (3 label levels), crisp 1-px halos, small-screen overlay avoidance, fixed frame overlay, no
    half-res draft while panning; UI agent: opaque sticky headers, one symbol system + full legend («#» = full write-up
    and a town), compact controls on short screens, list/panel polish, EN rows without Cyrillic grid letters; EN «» → “”.
  - Stable layout: `data/pins.json` pins every place/parcel; new projects take reserved land by id-hash, existing ones
    never move (diff-checked with a fake 40th project and a fake 4th island); islands from data (`groups[].terrain`);
    `c/HOW-TO-ADD.md`; tools `tools/stable/{pins,check,diff}.sh`. One-time change: 11 small settlements lost edge decor,
    the home-server hamlet moved; the five towns unchanged.
  - Opening any project (list, marker, address) flies to its settlement with the panel beside; the old stack site-plan
    card is gone; «Показати на мапі» on every project.
  - Open: 6× wheel-into-town still 7 long tasks (55–175 ms).
