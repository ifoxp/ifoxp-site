# C — «Мапа»

## Concept in 5 lines
1. The whole archive is one engraved survey sheet of a cold northern land: three islands = the three groups (Робота в Kness Group · Системи й інструменти · Ігри, моди й творчість).
2. Zoom is the "deeper": overview (groups with counts + the 10 tier-S landmarks with their proof number) → a group (every project: title, one line, year) → a project (the map glides to it, the reading panel opens beside it).
3. The reading panel has three layers: «Коротко» → «Читати повністю» (задача → рішення → як працює → будова → стек і навіщо) → «Ще глибше» (складні задачі, рішення й компроміси, усі цифри, ШІ, результат, що далі, знімки). Short-description projects open a plainly marked «Короткий опис» card.
4. Navigation never hides: the side list «Усі проєкти · 39» (search, technology filter, groups, strongest first), breadcrumbs, +/−/«Уся мапа», keyboard, hash routes (`#kermo`, `#systems`).
5. Frost/bone ink on blue-black; gold only where you touch or arrive. No myth words anywhere in the text; the only map word is «Пн» on the compass.

## Signature interactions
- **Surveyor's loupe (custom cursor over the map).** A compass-ring lens follows the pointer. Inside it the land is magnified (a fisheye, so contour lines bulge around the cursor) and the next level of detail appears: half-interval contours, full hachures, a finer grid, soundings — and every project under the lens opens its label one level deeper (at the overview: names and years of the projects that are only dots; in a group: the headline proof number). Over a marker the lens snaps onto it, shrinks, turns gold and says «Відкрити →»; over land at the overview it says «Наблизити: <група>»; while dragging it tightens and hides the tag. Touch devices keep native behaviour (tap, pinch).
- **List ↔ map sync.** Hovering or focusing a row lights and pulses its marker; hovering a marker highlights its row. A technology chip or search dims everything else, keeps matches labelled, rewrites the group counts («5 з 17») and joins the matches with a dashed survey traverse.
- **Glide.** Group and project changes fly with van Wijk–Nuij smooth zoom (zooms out a little on long trips); wheel zoom is anchored at the cursor; drag has inertia. Reduced motion = instant jumps, no intro.
- **The sheet engraves itself** on first load (real GPU only): sea lines first, then each contour from the shore to the peaks, then hachures, then labels.
- **Architecture in the same survey language**: strata separated by dotted contour rules, components as boxed stations, links as numbered traverse legs explained in a list (hover a list item → its leg and both ends turn gold). NDA projects without media use this plan as their layer-1 visual.

## Techniques
- Deterministic terrain: seeded simplex fBm, domain-warped, three massifs + ridged ranges under a slow mask + a fjord network (|noise| valleys drowned near the coast), open sea at the sheet edge (`js/terrain.js`).
- Marching squares on a 641×401 grid, segments chained into polylines (edge-id adjacency), cut into culling chunks; drawn with quadratic smoothing through midpoints, thinned by zoom.
- Engraved hachures that run from each contour to the next, spaced evenly along it, brighter on slopes facing the north-west light; water-lining offshore; a 16-point compass rose with 32 rhumb lines; summit crosses; soundings when close.
- Cartographic knockouts: the linework stops behind every visible label line (per text line rectangles) — real DOM text stays readable and selectable.
- Layout: tier-S landmarks placed first with overview-scale label boxes, then the group's name plate in the clearest spot (often at sea), then the rest with zoomed-scale boxes; per-project label size estimates; overlap-minimising fallback. A screen-space declutter pass hides lower-priority labels at in-between zooms (priority: selected > hovered > under the loupe > filter match > tier S > rank).
- Rendering: 2D canvas, cached base sheet redrawn only when the view changes; the loupe redraws only its circle. DPR capped at 2. Time-based easing everywhere. Adaptive frame pacing: on an emulated GPU (SwiftShader) or when frames run over ~150 ms, the map draws at most ~3×/s on a software canvas so the browser never queues frames it cannot show.
- No WebGL needed; without canvas (or `?map=0`) the page is the plain searchable list + reading panel.
- Phones (≤820px): map header (expandable to full screen) above the list; tapping a project opens the panel full screen with «← Усі проєкти».

## File map
- `index.html` — shell (top bar, list, map, panel, loupe).
- `css/map.css` — all styles (tokens from the film page; phone rules at the end).
- `js/strings.js` — every UI string (one dictionary, Ukrainian).
- `js/data.js` — loads `data/index.uk.json` + `data/projects.uk.json`, merges, technology counts.
- `js/terrain.js` — height field, contours, hachures, rose, soundings, relief raster.
- `js/layout.js` — project sites, group plates, grid references (А1…Р10).
- `js/render.js` — the canvas sheet, loupe, knockouts, neatline with lettered squares.
- `js/main.js` — view/camera, input, loupe, needle cursor, labels + declutter, site plan, rail, routing, keyboard, phone.
- `js/districts.js` — districts per group and project kinds (hand-written mapping).
- `js/town.js` (spec from data, site, plan for any size + 2D/2.5D), `js/town3d.js` (WebGL), `js/towns/` — «місто проєкту»: `index.js` (`TOWNS`, `townFor(p)`, loads `data/towns.uk.json`) and hand tables for the five towns.
- `js/list.js` — side list, search, technology filter.
- `js/panel.js` — reading panel layers; `js/arch.js` — architecture plan SVG; `js/sym.js` — survey symbols per tier.
- `shots/` — final screenshots; `shots/steps-*.json` — the shoot.sh steps that made them.

## Round 2 (owner's notes first, then the critic's)
- **Gentle loupe.** The lens no longer snaps: within ~24 px of a marker it is pulled a third of the way, and it shrinks a little. Gold «Відкрити →» still appears on hover.
- **Each island has its own terrain and tone.**
  - Kness: a pale, gentle lowland with a surveyed field grid, a power line on pylons and double-ruled roads joining the work projects.
  - Systems: cold slate-blue, sharp high ranges, hatched crag signs.
  - Games: sea-green, a ragged coast with islets and forest drawn as tree marks.
- **Districts.** Each group's island is cut into angular sectors, sized by project count. The district's italic name sits at the sector's heart and its projects gather round it. The name hides only when a tier-S label needs the room. The hierarchy reads group (spaced capitals) > district (italic) > project.
- **Markers say what they are.** Shape = kind (square: work at Kness; circle: my own project; pennant: game jam). Size and fill = tier (S has a filled double outline). The legend shows both. All tier-S and most tier-A projects are labelled on the overview.
- **Labels.**
  - Bigger type.
  - Each label tries four positions (right, left, below, above), then title only, before it hides.
  - Labels are clipped to the frame.
  - Group titles, district names, legend, controls, group card, hint and the site plan are obstacles.
  - In a zoomed group, the neighbouring groups' projects shrink to their names.
- **The open project uses the map.**
  - The list folds to a 60 px rail «Усі проєкти · 39», which opens the list over the map.
  - The reading panel is ~760 px wide.
  - The project's architecture is laid on its own patch of land as an engraved site plan, scaled with the map.
  - Neighbours keep their names around it.
  - Short-description projects show their stack as the plan.
- **The sheet has light.**
  - Lit relief with snowier heights and a faint paper grain.
  - A cold light from above.
  - A vignette.
  - A fine coastline with horizontal hatching in the shallows instead of the glowing double line.
  - Label cut-outs are feathered: the linework fades out under text, the relief stays.
- «з» in small caps read as «3»: counts are now «5 / 17» and «Шар 2 / 3». The search placeholder is «Назва чи технологія».
- «Ще технології» is a scrollable popover (max 260 px) with its own filter. A technology picked there gets its own gold chip.
- Off the map the cursor is a compass needle. It turns gold and tilts, with a gold ring at the tip, over anything clickable.

### District mapping (edit `js/districts.js` to move a project)
| Group | District | Projects |
|---|---|---|
| Робота в Kness Group | ШІ-агенти й чати | ai-platform, research-assistant, meeting-notes, ai-tamagotchi, english-tutor, media-transcribe, ai-portal, ai-analytics, youth-hackathon |
| | Інженерні розрахунки | powerline, calc-generator, price-search |
| | ERP, боти й інтеграції | team-planning, erp-agents, company-bot, corp-app-api, corp-docs |
| Системи й інструменти | Мережі й безпека | kermo, home-server-panel, allalive-bot |
| | Браузер і графіка | nfsu-browser, psp-video-converter |
| | Утиліти для Windows | silica, clearsystem, screenai, alexa, phone-diagnostic, cpp-utilities |
| Ігри, моди й творчість | Моди Minecraft | leyfall, quickstack, magicplagins, minecraft-translations |
| | Ігри й джеми | bulactic, hellrunner, spacerog, ads-slayer, multyversus |
| | ШІ та залізо | ai-racing, nfc-console |

Kinds: `kind: "робочий"` = work (square). Game jams = bulactic and hellrunner (pennant), set by hand in `JAMS`. Everything else = own (circle).

## Round 3: «Місто проєкту» (NFS only, as the owner asked)
- **A deeper zoom level for «NFS у браузері».** Zoom past the group scale at the NFS marker: at view scale 1.2–1.75 the terrain fades under a veil, and the town draws itself in. Streets come first (stroke dash), then buildings one by one, then the words. Zooming out reverses it. Everywhere else the zoom is capped a little past the project scale (1.35), so you never fall into empty land. Near a town the cap is 3.1.
- **How the town is drawn.** It is a flat coloured town plan in the map's ink, and every word comes from `data/projects.uk.json`:
  - Town wall and spaced-capital name = the project.
  - Quarters = architecture layers. Each has a muted tint (bone, frost, slate, sea) and a plain name: «Квартал збірки», «Квартал браузера», «Квартал сервера», «Квартал інфраструктури».
  - Buildings = the 14 nodes. Footprints are tinted and hatched, with ink walls. Their windows are the parts of the node's tech. Hub buildings (3+ links) have a double wall.
  - Streets = the 13 edges, with the edge label written along the street.
  - Signposts = the stack items, grouped by quarter, each with its «why».
  - The monument on the town square = the headline numbers (5 ігор · 617 комітів · 13 546 функцій · 60 fps).
  - On screen, text is ≥ 12 px at the default town zoom.
- **Hover a building:**
  - The building turns gold; its streets light gold and its neighbours light blue.
  - A gold packet drifts along each lit street in the direction the data flows (not with reduced motion).
  - A card lists the tech, each link (→ out, ← in, with the street label) and the stack items that explain it, with their «why».
  - Hovering a signpost shows its «why».
- **Click a building.** The reading panel opens on the matching section, while the town stays beside it: a «Складні задачі» item where the table maps one (`sections`), otherwise the architecture in layer 2. The section flashes gold.
- **Discoverable.** «Відкрити місто» appears under the NFS marker at the group zoom and on hover. Layer 1 of the NFS panel has a «Відкрити місто» button. The route is `#nfsu-browser/misto`. Breadcrumbs read Усі → Системи → NFS у браузері → Місто. Esc goes back to the project, then the group.
- **Phone.** «Відкрити місто» opens the map full-screen at a readable scale; you pan across it. Tapping a building pins its card, and the card's «Читати в панелі →» opens the panel.
- **Code:**
  - `js/town.js` lays out and builds the town from data plus a position table, with all interaction.
  - `js/towns/nfsu-browser.js` is the hand-tuned table: quarter rectangles, building footprints, street waypoints, sign boxes, monument and the panel sections.
  - `js/towns/index.js` registers towns.
  - To add a town for Kermo or another project: write its table and list it in the index.
- **Panel tidy-up** (finished before the scope cut): section heads are numbered 1.1, 1.2 … 3.x instead of stray «·» dots. The apologetic line under short cards and the grid reference in the panel kicker are gone.

### Left for tomorrow (the owner cut the scope to the NFS town)
- Short-project «village» on the map instead of the stack card. `buildVillage` is stubbed in `town.js` but not wired.
- A full sweep for stray glyphs, dots and empty boxes (only the panel section heads were done).
- Search at word starts, distinct legend symbols for «сильний» / «інший», no grid refs in list rows, opaque sticky group headers.
- Town polish:
  - A few street labels overlap where streets run close («потік команд Direct3D» under the Рендер block).
  - The wasm→workers and tests→workers streets run parallel in one corridor.
  - On the phone the controls sit over the infrastructure quarter.
- Towns for the other 4 detailed projects.

## Round 4: the town is engraved into the map (replaces round 3's SVG town card)
- **Drawn into the sheet.** The town is drawn in map coordinates on the canvas's ink layer, in the map's own lines. Under its wall the contour linework is erased, so it stands on calm ground. The technique follows Watabou's Medieval Fantasy City Generator (borrowed, not copied):
  - an organic wall (a sum of sines) with towers, broken at three gates;
  - wards cut from a polar split (rings × irregular sectors);
  - blocks recursively split into small, slightly twisted lot footprints;
  - main streets laid first, with houses cleared from them;
  - a central square with a monument;
  - fields with ploughed hatching and roads outside the gates.
- **What is data and what is decoration:**
  - wards = architecture layers (soft tints, plain names written outside the wall like district names on old charts);
  - LANDMARKS = the 14 architecture nodes (big halls with a courtyard, hatched; hubs with three or more links have a double wall);
  - main streets = the 13 edges (two fine kerbs, labels along the street);
  - each ward's small square = its stack items with their «why» on hover;
  - the central square = the headline numbers.

  **The small houses, gardens, fields, wall, towers and gates are decoration**, so it reads as a town.
- **True semantic zoom, no buttons, no crossfade.** One continuous drawing whose detail fades in by zoom:
  - From s ≈ 0.3 the town shows as a walled silhouette, already at the overview.
  - From ≈ 0.8 the ward tints appear, and from ≈ 1.0 the ward names.
  - From ≈ 1.2 the landmark names (when they fit).
  - From ≈ 2.0–2.4 the street labels, landmark tech and the stack stalls; the monument's numbers appear when the square is big enough.
  - From s 1.0 the project's own pin and label step aside: the town is the marker. Below that, its label stands just outside the walls.
  - The zoom cap is 1.35 everywhere, and 4.6 inside a town's territory.
- **Interaction.** Hovering a landmark lights its streets in gold and its neighbours in blue, sends gold packets drifting along the streets in the direction data flows, and shows a card (tech, every link with its label, the stack items that explain it, with their «why»). The loupe shows «Читати в панелі →». Clicking opens the panel on the matching section and keeps the town in view. A stall shows its «why». The loupe's magnifier switches off past s 2, so the town stays readable; the ring remains as the cursor.
- **Territory.** Every project with a full write-up gets a disk of radius RT × 1.32 (RT = 105 world units), placed before everything else on its island: on land, empty of other sites and labels. Every other marker, district name and label keeps out (`layout.js`, `territories`). On screen, other labels also treat the town's walls as obstacles.
- «Відкрити місто» buttons are removed. The NFS panel has a quiet link «Показати на мапі →». On a phone it opens the map full-screen at the town; pinch to go deeper, and tap a landmark to open its section.
- Fixed: while panning, labels no longer get text-selected (`user-select: none` on the map, plus a `panning` class while dragging).
- **Code:** `js/town.js` (`makeTown` generates the plan; `drawTown` and `drawPackets` draw it) and `js/towns/nfsu-browser.js` (ward order, tints, names, stalls, gates, panel sections). The other four detailed projects already have territories; they need only a table to get their towns.

### Left after round 4
- The landmarks are polar blocks, not true Voronoi patches. The plan still reads somewhat radial and ring-like; a real Voronoi split would make it more organic.
- Some streets cut across blocks of an inner ring on their way to the ring street. Houses are cleared, but a landmark can sit on a street.
- At deep zoom, long landmark names wrap into 3–4 lines in small inner blocks.
- Stale CSS for the old SVG town (`.town …`, `.city-cta`) is still in `map.css`. It is unused.
- The village for short projects, the glyph sweep and the round-2 quick wins (search at word starts, legend symbols, grid refs) are still for later.

## Round 5: Google-Maps-style detail levels, then a tilted 3D hologram (follows research/zoom-3d-town.md)
Round 4's walled «dartboard» is gone. The plan is rebuilt streets-first, and the town only appears very close.

**Zoom bands** (s = px per world unit; `Z` in `js/town.js`):

| s | What you see |
|---|---|
| < 1.35 | **Marker only**. The NFS marker has a small 3×3 town glyph; the territory stays empty, calm land. |
| 1.35–1.75 | The 13 main streets and faint district tints. The pin steps aside; a dot marks the square. |
| 1.75–2.2 | The plan: block outlines (minor streets are the gaps), the 14 landmarks filled and named, district names, terrain lines erased under the town's irregular outline. |
| 2.2–2.6 | Every filler lot; street labels along the streets; the stack stalls; the monument's numbers. |
| 2.6–3.8 | **The tilt**: pitch 0 → 50°, bearing 0 → −14°, building height 0 → full, all from one smootherstep of the zoom. |
| up to 5.4 | Full-height hologram (cap `S_TOWN`). |

- **Streets-first layout (generic, driven by the graph).** The districts are the architecture layers, laid as bands in data-flow order:
  1. Nodes are ordered by the barycentre of their neighbours, then settled by a small force layout.
  2. Each district has its own street-grid angle; the cells are clipped to the district's band.
  3. Landmarks take whole cells; hubs take two, in U shapes, and others are L shapes or halls. Height follows the node's number of links.
  4. The 13 edges are routed with A* on a lattice. Footprints are forbidden and used cells are cheaper, so streets merge into avenues; the paths are smoothed with Chaikin.
  5. The monument square sits next to the busiest landmark, and each district has one stall square.
  6. Lots come from a recursive split. Lots on a main street are cleared, and the town's edge thins into fields.

  The filler lots, fields and minor streets are decoration.
- **3D (`js/town3d.js`, three.js 0.186.1 from jsDelivr through an import map, loaded lazily only when needed).**
  - The WebGL canvas covers only the free map area, near a town at s ≥ 2.6.
  - The camera has fov 30° and D = (h/2)/tan(15°)/s, so at pitch 0 the ground scale equals the 2D sheet's.
  - The ground is the existing `paint()` of the sheet around the town, as one 2048² anisotropic texture. It dims as the hologram rises and fades into fog at the horizon.
  - Blocks are vertex-coloured tints; the minor and main streets are fat lines (rune blue, with a glow pass).
  - Landmarks and lots are extruded into one merged mesh, drawn with an additive «engraved hologram» shader: frost → bone up the height, alpha 0.05 → 0.2, faint floor rules, roof hatching and a fresnel term.
  - A depth prepass hides back edges. Fat-line edges in rune blue have a faint glow pass. The hovered landmark and its streets turn gold.
  - Buildings grow from the ground when you arrive, over 0.9 s.
  - Labels are upright, projected into an overlay canvas, with their own declutter. In 3D a street is named only when its building is hovered.
  - It renders on demand, the layer is freed 30 s after leaving, and a lost context falls back to 2D.
- **Fallback.** With `SOFT` (SwiftShader), no WebGL2, `?gl=0` or save-data on, the 2D sheet goes on as **2.5D**: roofs lift up the screen by the same ramp, walls facing the viewer are drawn, buildings are sorted back to front, and labels sit on the roofs. `?gl=1` forces WebGL (used for the 3D screenshots in the SwiftShader container).
- **Interaction is unchanged in every mode.** Hovering a landmark lights its streets (gold) and neighbours (blue) and shows a card with tech, links and «why». Clicking opens the panel section. A project opens on its flat plan beside the panel; «Показати на мапі» goes on into the tilt. Under tilt, drag-pan accounts for pitch and bearing, and zoom is about the centre.

### Left after round 5
- At the handoff (s 2.6) the 3D frame is close to the flat sheet but not pixel-identical: the 2D flat town isn't in the ground texture, so it is redrawn as vector lines and pitch-0 extrusions, and a 150 ms opacity fade covers the swap.
- Pan and zoom under tilt are approximations, not a raycast onto the ground (the brief's §3.2): the anchor drifts a little at 50°.
- The flat plan still reads as a grid of square blocks; landmarks stand out by tint and shape more than by size.
- There is no flicker or rising floor rules on hover (static on purpose; render on demand). There is no x-ray pass of hidden edges.
- Real-GPU performance is not measured; only SwiftShader in Docker.
- Only NFS has a town table; the layout is generic, so the other four need only a table each.
- Deferred as before: the short-project village, the glyph sweep and the round-2 quick wins. The unused CSS from the round-3 town (`.town …`, `.city-cta`) is still in `map.css`.

## Round 6: the town sits logically on the land; precise cursor; clean hologram
- **Parcels (`js/parcels.js`).** Each island is split among its projects by a terrain-weighted geodesic Voronoi (Dijkstra on the height grid):
  - Walking costs distance plus 1000 world units per unit of height change; water is impassable.
  - Each project's distance is divided by its weight: 3 for the 5 with write-ups, 1.4 for tier S, 1.15 for tier A, 1 for the rest.
  - So borders settle on ridges and shores. The result is deterministic.
  - At group zoom the borders show as faint survey property lines (stepped, like cadastral lines). They fade out before the streets appear.
- **Buildable zone.** Inside the NFS parcel, the best site is the centre whose terrace is largest: land, slope < 0.005, one height band (±0.12).
  - The zone is the connected terrace around it, flood-filled, smoothed and clipped to the town radius. The limits relax step by step if the terrace is too small; otherwise the largest one found is kept.
  - The NFS marker moves to that site, so marker and town are one place.
  - The NFS zone is a ridge-top terrace of ~13 200 world units², so the town is a narrow hill town on its peninsula.
- **Fitting the town.**
  - The town's long axis follows the terrace (its principal axis), and the district bands share out its length.
  - Each district's street grid takes the local contour direction, and each block turns a little more toward its own contour (±0.3 rad).
  - A block survives only if it lies in the zone. Lots off the zone are dropped, so nothing is built over water, a steep slope or the parcel line.
  - Landmarks take the flattest blocks near their graph position.
  - A* main streets avoid steep cells, so avenues bend with the land.
  - Lot footprints are shrunk to 0.76, and any lot touching a landmark is dropped (no intersections).
  - The terrain lines are erased only under the zone, so the town's edge is the terrace's outline.
- **Cursor and card** (the owner's note). From the plan level on, and in 2.5D and 3D:
  - The loupe becomes a small reticle: a thin ring with a centre dot, gold over a building. The big lens and the floating tag are gone, and the lens returns when you zoom out.
  - The hover card is placed beside the building, on the side scored for free room. It never covers the building, keeps clear of its linked buildings and streets, and stays inside the frame. It stays put while the same building is hovered (no jitter) and re-places itself when the map moves.
  - «Клік по будівлі — розділ у панелі →» is the card's bottom line.
  - While the card shows, the building's floating name is hidden and other labels keep out of the card's box.
- **GL fixes** (the owner's note):
  - The depth prepass has a polygon offset; faces, edges and the gold outline all depth-test, so buildings behind no longer show through. The hologram stays translucent only within each building.
  - Floor rules and roof hatching are antialiased with `fwidth`, and faded out where they would alias (dense or grazing).
  - Labels are anchored on their own roof and hidden when another building stands in front (a raycast against the bodies). District names show only where their ground is visible. Street labels avoid the hovered building.

### Left after round 6
- The NFS terrace is narrow, so the town is a thin, dense ridge village; its main streets crowd in the narrow middle.
- The terrace finder prefers one connected height band. A town spread over two terraces joined by a stair street isn't supported.
- Parcel lines are cell-stepped, not smoothed.
- The other four detailed projects have parcels but no town table yet.
- Still deferred: the short-project village, the glyph sweep and the round-2 quick wins.

## Round 7: «Креслення, що встає з гравюри» with Norse silhouettes and warm lights (owner's choice after CRITIC-town.md)
- **Silhouettes (`town.js`: `obb`, `house`).**
  - Landmarks (the 14 components, plain names) are longhouses with a steep gabled ridge; height ≤ width. More links make a house LONGER (length = width × (1.35 + 0.32 × links)), never taller.
  - Filler lots are low huts. The empty transparent squares are gone from 3D.
  - The town has one watchtower: «Автотести на справжній грі» (pyramid roof).
  - A palisade runs along the terrace edge (ray-marched from the zone and smoothed), with posts, a rail and 3 gates.
  - The site search now covers the whole parcel (radius RT × 2.4) and takes its widest flat terrace, for readability.
- **Material (`town3d.js`, replaces the glass hologram).** The map's own engraving rises into the buildings:
  - opaque paper-tone bodies with antialiased line work: log courses on walls, hatching down the roofs (fading where it would alias);
  - each district has its own stroke tone, and edges are rune blue (like the portal door);
  - edges and faces are depth-tested, so nothing shows through.
- **Ground.**
  - The terrace is a plinth, lifted with the tilt, its sides flaring and hatched down the slope.
  - Fog and clear colour are the map's paper navy, not black. The engraved sheet stays visible around and under the town (it dims only 20 %).
- **Warmth and life** (all off under reduced motion; render continues only while life is on):
  - dim amber windows in the key buildings (2+ links, and the tower);
  - thin smoke from up to 4 warm roofs;
  - ~260 sparse snowflakes;
  - two slow amber lights per street moving in the data-flow direction, gold on the hovered building's streets.
- **Story.**
  - A faint main road runs through the districts in data-flow order (build → browser → server → infrastructure); 2D draws it as a soft band.
  - District names lie on the ground in spaced capitals, shown where their ground is visible.
- **Labels.** Each landmark name stands on a short post from its own ridge, and is hidden when another building is in front. 2.5D uses the same posts.
- **2.5D fallback** (`drawTown`): the same longhouses, huts and tower, with walls facing the viewer, amber window dots, roof slopes hatched down the slope, and the palisade with posts.

### Left after round 7
- The NFS town is still small on its terrace; huts are tiny at the overview of the town.
- The 2.5D rise is modest compared with WebGL.
- The plinth top has no texture of its own (plain paper tone).
- Smoke is point sprites (reads as dotted columns when static in screenshots).
- Not done: real-GPU performance check; towns for the other four projects; the short-project village; the glyph sweep; the round-2 quick wins.

## Round 8: farmsteads, a living plinth, the town's heart, the story road (CRITIC-town-r2.md items 1–4)
- **Farmsteads** (`town.js`, step 6). Every component except the tower gets a fenced yard:
  - The yard sits on the side away from the nearest street, and the house door faces the street.
  - It holds 2 outbuildings (3 for hubs) and a wattle fence.
  - A trodden path (double line) runs from the door to the nearest street.
  - Huts appear only in blocks near a farmstead and cluster there. Blocks far from any farmstead become fields.
- **Plinth ground** (`town3d.js` shader + 2D):
  - engraved snow stipple, antialiased and fading where it would alias;
  - drift skirts against every house and a drift band along the palisade;
  - low double stone walls on the district borders (the architecture-layer borders), broken where streets pass.
- **The heart.** The busiest component («Потоки гри») is the town's hall: wider and longer.
  - The square in front of it has a fire: an amber glow, rising embers in 3D and a glow in 2D.
  - Lanes radiate from the fire to the nearest houses.
  - A runestone stands on the square with the plain numbers «5 ігор · 617 комітів · 13 546 функцій · 60 fps». Its label sits under the stone on a post. This replaces the separate monument.
- **Story road.** A winding cobbled road (two kerbs and a row of setts) follows the data from the player's copy to the server: `story: ['exe', 'analyze', 'lifter', 'wasm', 'workers', 'server']` in `towns/nfsu-browser.js`.
  - It enters through a gate labelled «Вхід: копія гри гравця» and leaves through a gate chosen toward the sea.
  - The palisade gates are now the road's gates plus one more.
- **Routing bug fixed.** A link routed through the avenue discount is re-routed without it when it comes out longer than 1.5× the straight distance. A* streets are no longer blocked by slope, only by the zone edge. «Потоки гри → Рендер» now goes the short way.

### Left after round 8 (items 5–8 of CRITIC-town-r2.md come later)
- No shore or jetty, no district-specific building types (smithy, stores on stilts), no spruces, rocks or snow ridges on roofs; the smoke is still dots; the plinth edge is still straight-walled.
- In the flat plan the lanes from the fire and the paths add many fine lines around the hall; it is busy at s 2.5.
- The gate label can lose to building names in the declutter at some zooms.

## Round 9: CRITIC-town-r3.md items 1–8
1. **Snow tamed.** The stipple covers 12 % of cells on the plinth (was 40 %), 30 % in the lee drifts by walls, at about a third of the old contrast. It fades out completely with distance (from 0.9 × the camera distance) and where it would alias. The drift band at the palisade is half as wide.
2. **Lines untangled.**
   - The story road is the one wide cobbled way: kerbs 1.35 × wider, setts and a soft band.
   - Link streets are thinner and fainter (3D 0.8 px at 0.4; 2D 0.8 px at 0.55).
   - Paths are short (only to a street within 0.9 block) and faint. There are 3 rays from the fire.
   - On the plan the stack stalls show only for the district under the hand.
   - The runestone's numbers sit on a plaque at its foot, with their own collision box.
3. **Shore and jetty.** At the sea gate:
   - a plank jetty on posts runs out over the water, with 3 boats and fish-drying racks inside the gate;
   - the sign «Сервер віддає модулі й сейви гравцям» (`seaSign` in the table) stands by it;
   - the story road ends at that gate.
4. **Gates and stela.** Each gate is two small towers with a crossbeam and a warm torch on each tower; the palisade gap is one post wide. The runestone is a taller pale stela, with the numbers on a framed plaque at its foot.
5. **Living walls.** The district walls are low dry-stone blocks of uneven height. They wander gently (sine offsets), have random gaps and have snow drifts on the lee side.
6. **District faces** (`faces` in `towns/nfsu-browser.js`):
   - build = smithies with a stone chimney and an orange forge glow at the door;
   - server = storehouses on stilts;
   - infrastructure = low workshops next to the watchtower;
   - browser stays longhouses.
7. **Spruces, rocks, snow, plinth edge.**
   - Spruces grow in groves outside the palisade (instanced, snow-tipped), with boulders among them.
   - Every roof has a white snow ridge (3D and 2.5D).
   - The plinth edge is rocky and terraced: a broken upper scarp, a ledge, then a lower slope, each jittered.
8. **Smoke and light.** The smoke is a soft ribbon (34 overlapping soft puffs that fade in and out per column). Warm light pools lie on the snow in front of lit doors, more orange at the smithies.

### Left after round 9
- The concave notch in the north of the terrace stays (spruces now fill it outside the palisade).
- The trees and boulders have no engraved edges.
- In 2.5D the jetty and boats are flat outlines.
- The town is still NFS only.

## Round 10: polish (the owner's two notes and CRITIC-town-r4.md)
- **Smoke.** It rises only from real sources: the smithies' stone chimneys (`chimTop`) and the hall's smoke hole at the middle of its ridge, at most 5 columns. Each column is short (9 units, about half the old height), thin (11 px puffs), more transparent (peak alpha 0.16), bends with the wind (quadratic drift) and dissolves.
- **Spruces.** Each tree's footprint is checked:
  - outside the zone and outside the plinth's foot (outline × 1.17), clear of it by its own radius + 3 units;
  - on gentle ground (slope < 0.03);
  - clear of the jetty and boats, and of other trees.

  Bases sit on the ground plane (y = 0), and no tree touches the plinth slope, the palisade, walls, buildings or the jetty. Spruces are 3.6–5.8 units tall (below a longhouse ridge), with dark needles, white only on the top tip, and an engraved rune-blue stroke (one merged line set). Boulders keep the same clearances.
- **Gates.** There are only the road's two gates (entrance and sea), set in the palisade with the road passing through; the stray third gate is gone.
- **Road.** Stops that would make the road double back are dropped, and the bends are gentler, so the loop and crossing in the browser district are gone.
- **Plan (≈2.4).** Tech under building names shows only on hover. Link streets are thinner (2D 0.6 px at 0.4; 3D 0.6 px at 0.35). Hut edges are half as bright as the 14 landmarks' (separate edge sets in 3D).

## Round 11: loading without hitches, and performance for an office laptop
**Loading the town ahead of need** (`main.js`: `prepare3D`, `groundChunked`; `town3d.js`: `warm`).
- **When it starts:** as soon as a town project is on screen at the group zoom, or its marker is under the hand, the 3D town is prepared in idle time.
- **What is prepared, in order:**
  1. three.js is imported (jsDelivr, lazy).
  2. The ground texture is painted in 256-px tiles, one per `requestIdleCallback` slice.
  3. The geometry is built.
  4. The shaders are compiled: `compileAsync` where `KHR_parallel_shader_compile` exists, else `compile`. One hidden frame is drawn.
- **The hand-off:**
  - The 2D plan keeps drawing until the GL frame is ready.
  - Then the GL layer fades in over the 2D town for about 0.2 s, and only after that does the 2D town stop. No blank frame.
- **Fonts:** the label fonts (Cormorant, Alegreya SC, Onest) are loaded explicitly before the first paint.

**Quality tiers** (`TIERS` in `main.js`, forced with `?tier=low|mid|high`):

| tier | when | pixel ratio cap | ground texture | snow | smoke | moving lights | embers |
|---|---|---|---|---|---|---|---|
| high | discrete GPU | 2 | 2048² | 260 | yes | yes | yes |
| mid | ≤ 4 GB RAM or ≤ 4 cores | 1.5 | 2048² | 120 | yes | yes | no |
| low | Intel/UHD/Iris, Mali, Adreno, PowerVR, Apple GPU, software, unknown | 1 | 1024² | 0 | no | no | no |

The tier steps down at run time (high → mid → low) if 3D frames stay above ~45 ms while the view moves.

**Zero work when idle.**
- There is no animation loop when nothing moves.
- The ambient life (snow, smoke, lights, embers, packets) runs only after recent input: ~30 fps through a timer, and it stops 8 s after the last input.
- It also stops when the tab is hidden, because rAF pauses.

**Cheap 2D map.**
- While the map moves, the last full painting (with 160 px of overscan) is only transformed. When it no longer covers the view, a half-resolution draft is painted instead. A full repaint happens once, when the motion ends.
- Contours and hachures are cached as world-space `Path2D` per 400-unit tile, or per bucket and band, so a repaint does no per-point JS work.
- The label declutter runs at most every 100 ms while moving.
- Label measuring is batched: three layouts instead of three per label.

**Measurements: real GPU.** Windows Chrome on the owner's PC (RTX 5070, ANGLE D3D11), window 1920×1080, DPR 1, driven over CDP from WSL (`spikes/portal/tools/perf/`). The «before» run is the start of this round, which already had the round-11 idle prefetch: there was no copy of the r10 code to measure.

| | before, 1× CPU | after, 1× CPU | after, 6× CPU (high) | after, 6× CPU (`?tier=low`) |
|---|---|---|---|---|
| first map frame | 874 ms | 664 ms | 5.7 s | 5.3 s |
| idle overview, CPU | 0 % | 0 % | 0 % | 0 % |
| pan + wheel on overview: fps / p95 / worst frame | 114 / 24 ms / 230 ms | 152 / 12 ms / 30 ms | 73 / 30 ms / 115 ms | 71 / 30 ms / 109 ms |
| wheel into the town: fps / p95 / worst | 113 / 12 ms / 194 ms | 164 / 6 ms / 12 ms | 43 / 61 ms / 115 ms | 61 / 49 ms / 109 ms |
| long tasks during pan | — | none | 8, 50–115 ms | 7, 50–108 ms |
| 3D town ready after it came on screen | 1.0 s | 0.6 s | 3.7 s | 3.2 s |
| idle in the 3D town, CPU (first 8 s) | **62 %** (165 fps, non-stop) | 5 % | 13 % | 0 % |
| idle in the 3D town after 10 s, CPU | 62 % | 1 % | 4 % | 0 % |
| JS heap | 28 MB | 25 MB | 25 MB | 25 MB |
| console errors | 0 | 0 | 0 | 0 |

Notes on the table:
- **CPU 6× before:** that run happened while another job held the GPU at 100 %, so it is not comparable and is left out.
- **What 6× throttling stands for:** it is harsher than a 4-core mobile CPU, which is roughly 2–3× slower than this desktop. The 6× long tasks of 50–115 ms correspond to about 20–40 ms there.
- **Bytes over the wire** (local server, no compression): JS 257 kB (our code plus three.js), JSON 160 kB, CSS 52 kB.
- **Boot at 1×:**
  - modules and terrain 362 ms;
  - layout 121 ms;
  - parcels 49 ms;
  - towns 60 ms;
  - first frame 664 ms.

### Left after round 11
- At load, the terrain (height field, contours, hachures) is still computed on the main thread before the first frame: ~0.35 s on this desktop, ~2.5 s at 6×. A Web Worker or a precomputed binary would remove it.
- At 6× a few repaints still take 50–115 ms. More `Path2D` caching is possible for the remaining per-point layers: sea hatching, fields, forest, borders, soundings text.
- The «before» CPU-6× figure is missing because the GPU was busy.

## Генератор міст (round 12): a settlement for every project, from data
**One generator, every size.** `js/town.js` now builds a town, a village or a hamlet for ANY project from its data and
its parcel. Nothing is hand-tuned per town except words the data can't hold.
- **Spec** (`townSpec(p, table)`): every source is normalised to one shape: size, layers, wards (tint, name, face, stack squares),
  nodes, edges, story, tower, entry, exit, stone, stack, sections.
  - Precedence: hand table `towns/<id>.js` > `data/towns.uk.json` (via `table.data`) > derived from `projects.uk.json` / `index.uk.json`.
  - Derived fallbacks:
    - the story is the richest simple path along the data flow (nodes + layers + hall, penalised for steps back across the bands);
    - stack squares are the items each district's tech names;
    - faces come from the layer name;
    - the tower is a «tests / guard / relay / entrance» node;
    - the stone is the headline numbers or the proof cut at a phrase end;
    - without any architecture, the houses are the stack items.
  - Data faces `longhouse` / `storehouse` map to the renderer's `long` / `stilts`.
  - A data district with the face `tower` gets the watchtower (a «tests» node first), and its other houses become workshops.
  - `stone: null` → the stone shows only the project's name (no invented number).
- **Sizes** (`SIZES`):
  | size | radius | landmarks | block pitch | appears from s | walls |
  |---|---|---|---|---|---|
  | town | RT (105) | all | 1 | 1.35 | palisade, 2 gates |
  | village | 0.62 RT | ≤ 8 | 0.88 | 1.45 | palisade, 2 gates |
  | hamlet | 0.42 RT | ≤ 5 | 0.74 | 1.6 | wattle fence, 1 gate |

  Houses keep their size; only the settlement shrinks.
- **Site** (`siteFor(p, table, parcels, k)`):
  - The five towns use `townSite` exactly as before.
  - A village whose parcel is too small steps down to a hamlet.
  - A hamlet with no terrace takes the gentlest ground on its parcel (`looseSite`, slope limit relaxed 0.02 → 0.08). screenai's parcel is only 525 units², so it is a tiny hamlet with small houses.
  - `compact()` keeps at most `nodes × 1150` units² of the terrace (an ellipse along the terrace's axes). Wide terraces no longer leave an empty plinth; NFS (14 300 for 14 nodes) is unchanged.
  - With `opt.inParcel`, the palisade outline is pulled back onto the parcel, and trees and rocks stay on it. NFS keeps its approved grove: `groveOverLine` in its table.
- **Faces in the plan** (the renderer needs nothing new to show them):
  - hall: wider, higher roof;
  - market: low open stalls;
  - mill: a squat, tall body with a short ridge;
  - boathouse: a roof down almost to the ground.

  smithy, stilts, workshop and tower are as before. In village data without architecture, each technology picks its own face.
- **Shore only over real water.** The jetty is built only when the water starts within 12–30 units beyond the exit gate. Otherwise the exit gate carries a label (`gateOut`, `gateOutText`). In 2D, long gate words wrap into 240 px lines.
- **New plan fields** (added, nothing renamed): `size, R, Z` (zoom bands for this size), `edges, stack` (the hover card), `title, fence, gateOut, gateOutText`. Nodes keep the data's `role`.
- **NFS diff-check.** The NFS plan was compared field by field against the pre-change code: C, landmarks, houses, streets, road, gates, outline, trees, rocks, walls, yards, paths, fields, fire, stone, texts, shore, squares and wards are all identical. This holds both on today's path and on the patched path with `inParcel`.
- **The 4 new towns** go through main.js unchanged, because they are in `TOWNS`. Their tables (`towns/kermo.js`, `ai-platform.js`, `powerline.js`, `leyfall.js`) hold only the districts' plain genitive names and the panel sections. Everything else comes from `towns.uk.json`.
- **All 39 checked offline** (Node harness, the same code as the page):
  - every settlement gets all its landmarks, and every edge is routed;
  - outlines and trees stay on their own parcel (except screenai's tiny parcel, by ≤ 5 units);
  - towns take 30–90 ms each, villages and hamlets 3–11 ms.
- `towns/index.js` fetches `data/towns.uk.json` (flag `HAS_TOWN_DATA`, so a missing file never logs a 404) and exports `townFor(p)`, a table for any project.

### Для рендера (needs main.js, terrain-worker.js, town3d.js; not edited by me)
1. **Bug, town3d.js `dispose()`:** `host.innerHTML = ''` also deletes the canvases of the town that is replacing it, because `prepare3D` creates the new town before it disposes the old one. Today any second town shows no 3D: the screen stays blank at s ≥ 2.6. Fix: `canvas.remove(); labels.remove();`.
2. **Villages and hamlets for all 39** (main.js, terrain-worker.js). Tested as an overlay; the screenshots below use it.
   - Imports: `siteFor` from town.js; `townFor` from towns/index.js.
   - Sites, in the worker and in main's fallback: loop over `data.projects`, `site = siteFor(p, townFor(p), parcels, k)`.
     - Move the marker only when `site.size === 'town'`.
     - The worker serialises `size` and `loose` too, and main restores them: `Object.assign(siteFrom(d), { size: d.size, loose: d.loose })`.
   - `townQueue = data.projects.map((p) => [p.id, townFor(p)])`.
   - `makeTown(..., sites.get(id), { inParcel: (x, y) => parcels.at(x, y) === k })`.
   - Use `T0.R || RT` instead of `RT` in four places: `sMaxAt`, the label-obstacle ring, `townView` and the `townNow` radius.
   - Use `(T0.Z || Z).streets` in `placeTowns`: the marker steps aside, and that size's town becomes `townNow`.
   - `townNow` = the town nearest the view centre, not the last one in the loop.
   - Prefetch 3D only for `T0.size === 'town'`.
   - Hover card: use `T0.edges` / `T0.stack` instead of `T0.p.full…`, which is null for short projects. Show `n.role` under the tech.
   - Opening a short project's panel shouldn't fly into its hamlet: `towns.get(id)?.size === 'town'` in the route.
3. **3D by size** (town3d.js): `T.fence` → a low wattle fence, not the palisade. Gate posts without towers or torches. A lower plinth for hamlets (PL 5 is heavy under 5 houses). Snow and grove radii from `T.R`.
4. **3D words:** draw `T.gateOutText` at `T.gateOut`, like `gateText`; wrap long gate and stone words. The new data's entry/exit lines run up to ~70 characters.
5. **Faces with their own parts:**
   - mill: sails on the gable;
   - market: awnings or open stall fronts;
   - boathouse: a slipway when it is near water.

   Today the plan's proportions carry them.
6. The `tglyph` town glyph on markers stays for the five towns only (`TOWNS[p.id]`). That is right: villages and hamlets appear only up close.

The exact replacement pairs, which apply cleanly to main.js as of 10:12, are in a script:
`/tmp/claude-1000/-home-ifoxp-my-projects-ifoxp-site/339604f0-9020-4566-8a73-a635347b48ae/scratchpad/towngen/patch.py <outdir>`.
It writes patched copies and never touches the repo.

### Screenshots (`shots/towns/`, steps in `shots/towns/steps-towns.json`)
- **Overview:** no settlements.
- **NFS:** the plan, unchanged.
- **The four new towns:** each plan (s 2.4) and tilt (s 5.2), plus the hover card for Kermo's «Агент на ПК».
- **Village «Alexa»:** the plan and the tilt.
- **Hamlet «ШІ-нотатки зустрічей»:**
  - the plan, with its neighbours: the AI-platform town and the hackathon hamlet;
  - the hover card with the data's `role`;
  - the tilt.

Shots 03–16 were taken with the «Для рендера» patch mounted over main.js, terrain-worker.js and town3d.js. On the unpatched page, a town's 3D after another town's prefetch is blank (the dispose bug, item 1), and villages and hamlets don't exist yet.

Console: 0 errors in both runs. Every PNG was looked at.

## Round 12: performance, part 2 (target: no hitch over 50 ms at 6× CPU — **not fully met**, see below)
**What changed** (look unchanged; the loading state is new):
- **Terrain off the main thread.** `terrain-gen.js` (the old generator, moved) runs in a module worker (`terrain-worker.js`). Its line work comes back in one transferable `Float32Array` (typed arrays become views), together with the height/owner/blob grids and the relief pixels.
  - The same worker then lays out the 39 projects, computes the parcels and the town sites, using the same code and seed as before, so the result is byte-identical.
  - `terrain.js` is now a light mirror whose arrays are filled from the worker. If workers fail, it falls back to the main thread.
  - While the worker runs, the sheet's frame and survey grid draw themselves with «Мапа креслиться…».
- **Town plans** (`makeTown`) are built after the first frame, one per quiet idle slot, or at once when a route needs them.
- **Background work is polite:** town plans and the 3D preparation wait for an idle slot with no input for 0.6 s.
- **Cached `Path2D`** for the remaining per-repaint layers: sea hatching, Kness fields, forest (per zoom band), group borders (world-space dashes), parcel lines, survey grid, rhumb lines. Depth figures are skipped in the moving draft.
- **Banded repaint.** The full-quality repaint arrives in three bands over three frames into a back buffer and is then swapped in. Drafts during motion are banded the same way into a second draft buffer, so the last painting stays on screen.
- **Layout reads at frame start.** Label measuring and the UI-obstacle rectangles are read at the start of the next frame (clean layout), not mid-frame. The «other group» label sizes are measured up front, so panning across groups no longer forces a new measuring pass.
- **3D:** `renderer.debug.checkShaderErrors = false` removes the synchronous `getProgramInfoLog` stalls (~270 ms at 1×) while the shaders compile.

**Measurements** (PC harness, RTX 5070, Windows Chrome, 1920×1080, DPR 1; GPU load checked before and after each run, ≤ 8 %):

| | r11 1× | **r12 1× high** | **r12 1× low** | r11 6× high | **r12 6× high** | r11 6× low | **r12 6× low** |
|---|---|---|---|---|---|---|---|
| first map frame | 664 ms | **771 ms** | **744 ms** | 5.7 s | **1.9 s** | 5.3 s | **2.0 s** |
| idle overview, CPU | 0 % | 4 % | 6 % | 0 % | 14 % | 0 % | 8 % |
| pan + wheel: fps / p95 / worst | 152 / 12 / 30 ms | **143 / 12 / 55 ms** | **149 / 12 / 18 ms** | 73 / 30 / 115 ms | **73 / 36 / 139 ms** | 71 / 30 / 109 ms | **75 / 36 / 127 ms** |
| long tasks in pan (> 50 ms) | 0 | 0 | 0 | 8 | 5 (50–138) | 7 | 4 (52–129) |
| wheel into a town: fps / p95 / worst | 164 / 6 / 12 ms | **159 / 6 / 49 ms** | **161 / 6 / 18 ms** | 43 / 61 / 115 ms | **38 / 61 / 158 ms** | 61 / 49 / 109 ms | **67 / 49 / 158 ms** |
| idle in the 3D town, CPU (first 8 s → after 10 s) | 5 % → 1 % | 5 % → 0 % | 0 % → 0 % | 13 % → 4 % | 3 % → 2 % | 0 % | 0 % → 2 % |
| JS heap | 25 MB | 22 MB | 22 MB | 25 MB | 21 MB | 25 MB | 21 MB |

The «idle overview» CPU is the 4 s right after load; the town plans and the ground textures are still being prepared in the background then.

**Transfer size** of everything the page downloads (our files raw / gzip / brotli; three.js as served by jsDelivr):
- page: HTML, CSS, all JS modules and the two data JSONs: 513 kB / 155 kB / **134 kB**;
- three.js `+esm` plus the four add-ons: 214 kB gzip / **169 kB brotli**, loaded lazily, only when a town is near;
- fonts: Google Fonts, Cormorant + Alegreya SC + Onest woff2, cached across sites; not counted.
- **Total for the overview: ≈ 134 kB brotli. With the 3D town: ≈ 303 kB.**

**Why the 50 ms bar at 6× is not met yet:**
- At 6× an ordinary frame during wheel zoom already costs 50–70 ms. Profile, 4 s of pan at 6×:
  - native canvas rasterisation and compositing, about 4.5 s;
  - `paint` JS 0.5–0.7 s;
  - canvas text 0.25 s;
  - label measuring and placing 0.3–0.4 s;
  - `drawTown` (the 2D/2.5D town in `town.js`) 0.1 s.
- The remaining spikes of 125–158 ms are a draft band coinciding with a label pass, plus the one-off 3D preparation steps (geometry about 195 ms and shaders about 220 ms at 6×) when they run while the view is still moving.
- At 1× (this desktop) no frame exceeds 55 ms and the low tier stays under 20 ms.
- Next steps that would close the gap:
  1. **OffscreenCanvas.** Move the whole 2D sheet painting into a worker; the main thread then only composites a bitmap. This is the biggest remaining item.
  2. **Bitmap tiles.** Cache the 2D town drawing as tiles per zoom band. This needs `town.js`; see below.
  3. **No DOM labels during motion.** Draw them in the canvas while moving, and swap the DOM labels back in at rest.

### Для генератора міст (requests from the perf work, town.js is not mine)
- `drawTown` is called on every repaint band and draft. A way to draw the static part of a town (blocks, houses, streets) once into a cached bitmap per zoom band would save about 0.1 s per 4 s of interaction at 6×.
- `makeTown` runs on the main thread (about 100–400 ms per town at 6×). If its output stays plain data (no functions), it could be built in `terrain-worker.js` with the parcels. Please keep the result structured-clone-friendly.


## Генератор міст, round 13: shape, a sign, the island, a label budget (CRITIC-towns-all.md, top 5)
NFS is the approved reference and stays exactly as it was. Its table carries `legacy: true`: whole terrace, its grove, scenery and words. Its plan was diff-checked field by field again, on today's path and on the patched path, and is identical.
1. **Shape from terrain and story, not an ellipse** (`compact`).
   - The town keeps about `nodes × 900` units² of its terrace. It is grown by a walk over the terrace's own cells (Dijkstra), starting from a spine through the centre.
   - Steeper and rougher cells come later, so the outline is the terrace's own ragged edge.
   - The spine lies along the terrace, and its length follows the story's steps.
   - When the parcel touches water, the spine points at the water. The exit gate then faces it, and the jetty is built out to wherever the water begins (`shore.b` reaches the first wet point + 14).
   - Result: Kermo is a long ridge town; AI platform is a narrow street town; the power-line town runs down to the river with a jetty; Leyfall is a long town under the forest.
2. **A sign per project** (`signature` in `towns/<id>.js`; the generator places it; `T.signature`; 2D and 2.5D draw it):

   | project | sign | plan data |
   |---|---|---|
   | power line | lattice pylons beside the story road, with sagging wires, leaving through both gates into the fields | `{kind:'pylons', pts, h}` |
   | Kermo | a ditch across the town and a timber bridge where the road crosses it, by «Міст до Rust» | `{kind:'bridge', ditch, w, deck:[A,B], dw, at}` |
   | Leyfall | a ring of 9 standing stones on the clearest cell by «Дослідження й головоломка» | `{kind:'stones', c, r, stones:[{c,h,w,a}]}` |
   | Alexa (`towns/alexa.js`) | four sails on the gable of the voice district's mill | `{kind:'sails', on, c, ax, hub, r}` |
   | AI platform | a post station just inside the entrance: a stable, a hitching rail, a signpost with a lantern | `{kind:'post', c, ax, rail, sign}` |

   The post station's stable is a real house in `houses`, so it already stands in 3D. Huts in a sign's way are removed.
3. **Island character** (`islandDecor`, by `p.group`; `T.island = {group, farmland, hedges, cliffs}`). Trees and rocks go into the existing `trees` / `rocks`, so 3D shows them today.
   - Kness: ploughed strips of about 24 × 20 units in two rows round the palisade (the road's sector left open), hedges, a few hedgerow trees.
   - Systems: scarps where the ground breaks away, boulders below them, sparse spruce.
   - Games: dense forest from a grove field (≤ 380 trees), with a clearing where the road comes in.
4. **Label budget:**
   - The stone shows at most 3 numbers and about 45 characters (`stoneText`). The full line is in `stoneFull`.
   - Gate and jetty words are ≤ 40 characters, cut at a word end with «…». The full text is in `gateTextFull`, `gateOutTextFull` and `shore.textFull`.
   - A hamlet shows no district names; a village shows at most 2 (the districts with the most buildings). A hidden district has `w.hidden = true` and a zero-width name, so today's 3D draws nothing.
   - Each district name lies on its district's emptiest inner cell, away from the building names.
5. **Density:**
   - 900 units² per node.
   - Huts gather within 2.6 blocks of a farmstead (was 1.8).
   - Every leftover block on land becomes a ploughed garden (2D). Before, only edge blocks did, and the rest stayed empty snow.

### Для рендера, round 13
Already integrated by the perf agent: the round-12 list (fence, plinth height by size, exit words, dispose, faded neighbours).
1. **The signs in 3D** (`T.signature`):
   - pylons: lattice towers ~10 high, with wires sagging between their cross-arms;
   - bridge: the ditch cut into the plinth top as a dark water strip, and a deck with rails over the road;
   - stones: upright slabs (h 2.2–3.6, w ~1);
   - sails: four lattice sails on a hub at `hub` height on the mill's gable (they could turn slowly when life is on);
   - post: the rail posts and a signpost with a warm lantern (the stable is already a house).
2. **Island scenery in 3D:** `T.island.farmland` (ploughed strips with furrows), `hedges` (low dark bands), `cliffs` (a broken scarp line with hatching down the fall). These lie outside the plinth on the ground plane, so painting them into the ground texture would do: `groundChunked` paints the sheet with `towns: null` today.
3. **Full words on hover:** show `stoneFull`, `gateTextFull`, `gateOutTextFull` and `shore.textFull` when the stone, a gate or the jetty sign is under the hand.
4. **Hidden districts:** honour `w.hidden` instead of relying on the zero-width name.
5. **The stela:** a dressed stone with a rounded top, not a white slab (the critic's note).
6. **Marker words over a village:** the marker's proof label still shows inside a village. In Alexa, «16 навичок-плагінів» stands in the middle of the plan at s 3.2 (`main.js`; the pin hides, the words don't).

### Screenshots, round 13 (`shots/towns/`; round 12's set is in `shots/towns/r1/`; steps in `steps-towns.json`)
Taken on the live page: the renderer had already integrated round 12.
- 01 overview, with no settlements.
- 02 / 03 NFS plan and tilt, unchanged.
- For Kermo 04–06, AI platform 07–09, power line 10–12, Leyfall 13–15 and Alexa 16–18: plan (s 2.6), the sign in 2D/2.5D (`?gl=0`), and the 3D tilt.
- 19 / 20 hamlet «ШІ-нотатки зустрічей», plan and tilt.

Console: 0 errors. Every PNG was looked at.

## Round 13: the 2D map painted in a worker; all 39 settlements; the generator's renderer list
**Painting off the main thread** (`js/render-worker.js`).
- When `transferControlToOffscreen` exists, the sheet canvas is handed to a module worker. That worker computes the land (`terrain-gen.js`), the layout, the parcels and the sites, and then paints every frame from the view state the page sends (`frame` messages): sheet, drafts and bands, loupe, towns, packets, and the 3D ground texture tiles.
- The page only gets the grids and layout it needs for interaction, the towns' hit shapes after each painting, and the first-frame signal.
- `?ow=0` or no OffscreenCanvas falls back to the previous main-thread painter (`render.js` on the page).
- **Fonts:** the page fetches the Google Fonts CSS (from the HTTP cache) and hands the `@font-face` sources to the worker (`FontFace`), so canvas text matches the page. The worker waits at most 1.5 s for them.
- **Labels while moving:** the DOM label and plate layers follow the map with a single transform during motion (they sit in clip wrappers). They are re-placed and decluttered once when it rests, or when the zoom drifts past ±40 %.
  - I chose this over drawing the labels into the canvas because it has no font-metric jump and no crossfade, and costs one style write per frame.
- **Settlements are built in the worker:** all 39 (towns first, NFS first), one per worker tick after the first frame. Each goes to the page as plain data (functions dropped; nothing on the page calls them).
  - The page no longer runs `makeTown` at all in worker mode, and a route waits for its settlement.
  - The 3D ground texture now carries the island scenery of that town (farmland, hedges, scarps) through a stub plan with only `island`.
- **Label measuring:** sizes are cached per label state (zoom band classes, reading mode, filter). Hiding a marker behind its town no longer forces a re-measure.

**The generator's «Для рендера» lists (rounds 12 and 13)**, integrated:
- **Bugs and sizes:**
  - `dispose()` removes only its own canvases (a second town's 3D was blank).
  - Villages and hamlets exist for all 39 (`siteFor` / `townFor`, sizes and loose sites passed through both workers), and the generator's `T0.R` / `T0.Z` are used.
  - The current town is the one nearest the view centre. Only towns are prefetched for 3D.
  - The hover card uses `T0.edges` / `T0.stack` and shows `n.role`.
  - A short project's panel does not fly into its hamlet.
- **3D by size:** plinth 5 for a town, 3 for a village, 1.4 for a hamlet (a `uPL` uniform). A hamlet gets a low wattle fence and gate posts without towers or torches.
- **Stela:** a dressed stone with a rounded top, bevelled and dark. Long stone and gate lines wrap.
- **Words:** the exit gate label (`gateOutText`) is drawn. Hovering the stone, a gate or the jetty sign shows its full text (`*Full`). `w.hidden` districts are skipped.
- **Face parts:** mill sails on the gable, market awnings along a long side, a boathouse slipway.
- **Signatures in 3D:**
  - pylons: lattice legs, cross-arm, sagging wires in rune blue;
  - bridge: the ditch as a rune-blue water line, plus a timber deck with rails;
  - stones: dressed standing slabs;
  - sails: four lattice sails on the hub;
  - post: hitching rail and signpost with a warm lantern.
- **Neighbours in focus:** while one settlement is in focus, the others are drawn as quiet silhouettes (≤ plan stage, 55 % alpha, no words).
- **Spruces** are drawn without fog tint, so they stay dark on the pale islands.
- **Not mine:** Alexa's «16 навичок-плагінів» in the middle of the 2.5D plan is not the marker (it is hidden, opacity 0). It is drawn by `town.js` (the sails signature's label in `drawSign` / plan words) — see «Для генератора міст».

**Measurements, r13** (PC harness, RTX 5070, 1920×1080, DPR 1; GPU idle ≤ 5 % before and after each run):

| | r12 1× high | **r13 1× high** | **r13 1× low** | r12 6× high | **r13 6× high** | r12 6× low | **r13 6× low** |
|---|---|---|---|---|---|---|---|
| first map frame | 771 ms | 1.0 s | 1.0 s | 1.9 s | 2.3 s | 2.0 s | 2.3 s |
| pan + wheel: fps / p95 / worst | 143 / 12 / 55 | **148 / 12 / 36** | **148 / 12 / 18** | 73 / 36 / 139 | **84 / 24 / 139** | 75 / 36 / 127 | **83 / 18 / 139** |
| long tasks in pan | 0 | 0 | 0 | 5 | 4 (66–138) | 4 | 4 (64–139) |
| wheel into a town: fps / p95 / worst | 159 / 6 / 49 | **162 / 6 / 24** | **163 / 6 / 12** | 38 / 61 / 158 | **78 / 36 / 115** | 67 / 49 / 158 | **93 / 30 / 109** |
| long tasks in the wheel | 0 | 0 | 0 | 26 | 3 (50–114) | 16 | 2 (57–113) |
| idle in 3D town, CPU (8 s → after 10 s) | 5 → 0 % | 5 → 0 % | 0 → 0 % | 3 → 2 % | 5 → 0 % | 0 → 2 % | 0 → 0 % |
| idle overview, 4 s after load | 4 % | 12 % | 26 % | 14 % | 19 % | 8 % | 25 % |
| JS heap | 22 MB | 21 MB | 21 MB | 21 MB | 20 MB | 21 MB | 20 MB |

- **Why first frame and early idle rose:** the worker now also builds all 39 settlements right after the first frame. «Idle overview» is measured during that build, which is CPU in the worker, not on the main thread.
- **Variance:** a repeat at 6× gave pan worst 170/152 ms (3–4 long tasks) and wheel 170/67 ms. The 6× numbers vary ±30 % between runs.

**The 6× target (no frame over 50 ms, idle 0 %) is still not met.**
- The wheel into the town went from 16–26 long tasks to 2–3, and its fps doubled. The pan still has 3–4 tasks of 60–170 ms.
- On the main thread the profile is now almost all native «(program)» (~4.9 s of 4 s × 6 throttle): style, layout and compositing of the DOM labels and panel, plus message handling. JS is under 0.4 s (`measureSizes` on the first visit to a zoom band ~0.12 s, `tick` 0.09 s).
- Idle settles to 0 % about 10 s after load, once the settlements are built; it is not 0 % in the first seconds.

**Next steps** would be:
- labels in the canvas during motion, with the DOM labels hidden (`display:none`) instead of transformed;
- `content-visibility` on the list and panel;
- pre-measuring the three zoom bands in the worker with `OffscreenCanvas` text metrics. My attempt to pre-measure on the page made things worse and was reverted.

### Для генератора міст (round 13 follow-ups)
- Alexa (2.5D, s 3.2): the wrapped «16 навичок-плагінів» in the middle of the plan comes from `town.js`. The DOM marker is hidden there (`town-own`, opacity 0). Probably the sails signature `label` or the plan words; please check `drawSign` / the plan labels.


## Генератор міст, round 14: languages, quiet names, hamlets on bare land, signs with light (CRITIC-towns-all-r2.md)
- **Alexa's doubled «16 навичок-плагінів».** It was not the stone twice: the data has a building named «16 навичок-плагінів» (node `plugins`) whose name repeats the stone's number. A building whose name only repeats a number on the stone now stands unnamed on the map (`L.mapLabel = ''`); its card keeps the full name. 2D honours `mapLabel`.
- **Language-neutral towns.**
  - Districts and faces in the hand tables are matched by **position** in the data's `layers`, not by Ukrainian name. Words are `{ uk, en }`: district names («Квартал телефона» / «Phone quarter»), NFS's gate word and jetty sign, and each sign's hover.
  - `towns/index.js` loads `towns.uk.json` + `towns.en.json` and `index.en.json` (titles); each table gets `byLang`.
  - `makeTown(p, table, landAt, site, { lang })`: `lang` defaults to `globalThis.__LANG` (set by `lang.js`), so the worker's current call already speaks the page's language. The geometry is always built from the Ukrainian (canonical) data; another language only swaps the words.
  - Words swapped, by node id, edge ends and district position: building names, tech and role; street labels; district names; the stack and stalls with their «why»; the stone; gate, exit and jetty words; the title; the sign's hover.
  - `townInLang(T, table, lang)` re-words an existing plan in place, without rebuilding it.
  - **Diff-check:** for NFS, Kermo, Alexa and the «ШІ-нотатки» hamlet, the uk and en builds have identical geometry. Compared: C, landmarks, houses, streets, road, gates, outline, trees, rocks, walls, yards, fields, fire, stone, shore, squares, ward spots, sign, island and markets. NFS is still identical to the approved plan.
- **District names on truly empty cells.**
  - Before the huts are placed, each shown district reserves a block for its name (`use: 'label'`): no building within 0.75 block, at least 2.4 blocks from another name, near its district's middle, not on the edge. No hut is built there.
  - `w.box` = that block's bounding box (world units), so the renderer can hide a name that would still run onto a building's name.
- **Hamlets on bare land.**
  - `T.noPlinth = true`, `T.noRing = true`, `T.gates = []`: no plinth, palisade or fence ring.
  - Each farmstead's yard is one wattle fence round the house, its outbuildings and its yard (`Y.closed`; the open side is the gate). Lanes between farmyards are the streets, and the leftover blocks are fields.
  - The town is looser: 1500 units² per node. In 2D, only the farmyards erase the contours, and there are no block tints.
- **AI platform's empty middle** (all non-NFS towns and villages):
  - the free inner block nearest the centre becomes a market square (`T.markets`) with stalls round it (houses with `kind: 'market'`, `stall: true`);
  - every other free inner block gets huts.
- **Signs 1.5–2× bigger, each with a warm light and a hover line:**
  - pylons 14 high;
  - a 18-unit bridge deck 6 wide over a 8-unit ditch;
  - a stone ring of radius 10 with stones 3.6–5.8 high;
  - sails of radius ≥ 7;
  - a 12 × 5.6 stable.

  Each sign carries `glow` [x, y] + `glowH` (a lantern, the fire in the stone ring, the warning lamp on the last pylon, the lamp at the mill door, the lantern on the bridge's end post) and `hover` (plain words, per language). 2D draws the glow.

### Для рендера, round 14
1. Draw a building's map name from `l.mapLabel ?? l.n.label`, and skip it when it is `''`.
2. Hide a district name whose text box crosses a building's name. `w.box` is its free block.
3. When `T.noPlinth` / `T.noRing` are set: no plinth, no palisade or fence on the outline. Draw the yards (`Y.closed`) as full wattle fences with the gap on side q1→q0.
4. `T.markets[]`: a trodden square (`P`); its stalls are already in `houses`.
5. Signs: a warm point light at `signature.glow`, height `glowH`. Show `signature.hover` when the sign is under the hand.
6. Language switch: the worker can re-word the towns with `townInLang(T, townFor(p), lang)` instead of rebuilding them.
7. `window.__map.townAt(id)` throws when that town has not arrived from the worker yet («reading 'C'»; happens right after a reload with `?gl=1` or `?lang=en`). Wait for it, or ignore it until it arrives.
8. The hamlet at s 5.4 with `?gl=1` stayed 2D after 20 s (no 3D for hamlets yet, or it was still loading).

Screenshots, round 14 (`shots/towns/`; rounds 12 and 13 are in `r1/` and `r2/`):
- 01 Alexa at 2.5D: the doubled words are gone; mill sails with their light.
- 02 Alexa, tilt.
- 03 / 04 NFS in English, plan and tilt.
- 05 Kermo in English, plan.
- 06 Kermo, tilt: the district names are apart.
- 07 / 08 AI platform, plan and tilt: the middle is filled, with a market square.
- 09 Leyfall's stone ring with its fire.
- 10 / 11 the «ШІ-нотатки» hamlet, plan and tilt: farmyards with their own fences, fields, no ring.

0 console errors on the page itself. The only page errors were the `townAt` race (item 7) in four test steps, which were re-shot with a delay.


## Генератор міст, round 15: a farmed ring on Kness, scarps on Systems, no scenery over a neighbour's line
- **Kness: a farmed ring round every settlement.**
  - Rows of strips follow the palisade, up to three rows out to 73 units, with the road's sector left open.
  - The strips' kind comes from the ground: `plough` (furrows along the contour) where the slope is < 0.03; `terrace` (stepped strips with risers) up to 0.075; `meadow` (hay stipple and 2–3 haystacks, `F.stacks`) by water.
  - Where the parcel is tight, a second pass lays smaller crofts (55 %, from 5 units out).
  - Result: 15 of the 17 Kness settlements have fields; team-planning, which had none, now has 5 meadows + 5 ploughed strips. On their tight parcels, calc-generator gets none and youth-hackathon gets 1.
- **Systems: scarps along the real breaks of slope.** Twice as many rays, marched out to 2.6 × the outline + 30. Every place the slope jumps (> 0.014 and > 1.35 × the running slope) is a hit, so there can be several rings. Hits of neighbouring rays with matching radii chain into scarp lines, and a boulder field of 1–3 stones per stretch lies below each scarp. Kermo has 4 scarps (65 points, 59 rocks); Alexa 6; the home-server panel 9.
- **No scenery over the line.** Trees, rocks, field corners, edge middles and centres, and hedge points must lie on the settlement's own parcel, with the tree's or stone's radius + 1 clear of the line. A stream of neighbouring settlements therefore never overlaps.
  - Counted for all 39: 0 scenery points on a foreign parcel.
  - The exception is NFS's one approved spruce (`legacy`).
- NFS is unchanged (diff-checked against the approved plan). The uk and en builds still have identical geometry.
- **Renderer:** field kinds `F.kind` (`plough | terrace | meadow`) and `F.stacks` are drawn by `drawIsland`, which the 3D ground already uses. In 3D, the haystacks could be small cones.
- **Screenshots** (`shots/towns/`; the round-14 set is in `r3/`):
  - 01 NFS, unchanged;
  - 02 team-planning with meadows and strips;
  - 03 the Kness middle at s 1.9 (streets only at that zoom);
  - 04 Kermo, scarps and boulder fields;
  - 05 the home-server panel;
  - 06 Kermo, tilt.

## Round 14: one continuous close-zoom world, languages, the two owner bugs, faster first frame

### The close zoom is one continuous GL world (`js/world3d.js`, new)
- Past `Z.lots` (s 2.2) the GL layer covers the whole map area; it gives the view back to the sheet only when you zoom out below s 2.08. Panning never leaves it. Once past the project scale the deep zoom stays open everywhere (`sMaxAt`), so you can pan from a town to its neighbour at s 3–5.
- **Ground = streamed tiles** of the same engraved sheet, painted in the render worker (`tile` message: `MapRenderer.paint` with `tile: true`, so no view light, vignette or neatline; the islands' scenery from the settlements' stubs). 512 px tiles (256 on the low tier) at 4 levels (512/256/128/64 world units). The finest level is picked by pixel density. A floor one level coarser covers 1.6× the view, so there is never a grey void. Under the tilt the needed rect grows towards the far side. At most 3 tiles are in flight. Up to 2 upload per frame (`renderer.initTexture`, so nothing is left for the first visible frame). Tiles least recently needed are evicted over a budget (80 high / 64 mid / 48 low).
- **Settlements are streamed too.** Every settlement whose territory is within reach of the view is built nearest first and dropped when far. Hamlets and villages are included, so a hamlet at s 5.4 is now 3D. Builds are sliced: `createTown3DSteps` is a generator that yields between its ~20 stages, and the world runs it at 6 ms (4 ms low) per frame. While the world is still hidden, a finished settlement is warmed: its programs compile in parallel (`compileAsync`), then one hidden draw is made in slices, then the words are measured once. Before the close zoom, only the settlement under the view centre is built ahead.
- **One scene from plan to tilt.** At s 2.2–2.6 you see the GL scene at pitch 0 (the flat plan). From 2.6 it tilts continuously in the same scene. There is no 2D town drawing in 3D mode once the world is on (`gl: true`), and the 2D sheet rests under it (no frames are sent).
- The current settlement (breadcrumb, card, `#id/misto`) follows the view centre. Under the tilt, its on-screen test uses the tilted footprint.
- **Wheel under the tilt zooms about the ground point under the hand** (`world.groundAt`, a ray to the ground plane), not about the screen centre. The town you aim at stays under the cursor.
- **Labels:** one canvas for all settlements, the one nearest the centre first. Occlusion uses one slab test per building box instead of a ray against all triangles (that ray used to cost ~1.8 s of main thread over one wheel-in at 6×). Text widths and line wraps are cached.
- Group card and legend hide in close mode (`html.g3`). The loupe's «Відкрити →» tag is cleared on entering.

### Owner bug 1: decided once, never a 2.5D → 3D swap
`TOWN_MODE` is decided at load: `3d` when WebGL2 is present and not SwiftShader (or `?gl=1`), otherwise `25d`; `?gl=0` forces 2.5D. It changes only on a lost context. In `3d` mode, until the world is ready the sheet shows the **flat plan** (capped below `tilt0`), and the tilt eases in over 0.7 s once the GL frame is there. three.js and the world load right after the first frame (in idle). The PC run logs the mode on every frame (`perf14.mjs` → `modes`):
- 1×: 2D flat until s 2.73, then GL;
- 6×: 2D flat until s 2.10–2.17, then GL;
- **0 frames of 2.5D in any 3D-mode run.**
- Frame shots are in `shots/pc-r14/wheel-*.png`.

### Owner bug 2: hover flicker
Sticky hover: the building stays while the pointer is within its shape + 10 px, and a miss hides the card only after 150 ms. The card is placed once per building. In 3D the worker's 2D hit shapes are ignored; that stale picking was the cause. Scripted sweep over the tower and two longhouses on the PC (31 steps per leg):
- GL, 1× and 6×: card shown 2×, hidden 1×, 0 moves while on the same building;
- 2.5D (`?gl=0`): shown 3×, hidden 2×, 0 moves.

### Language
- The «УКР | ENG» toggle sits in the top bar. `?lang=` and `localStorage` both work, `<html lang>` is set, and the UI dictionary is in `strings.js`.
- The layout always runs on the Ukrainian data, so the map is identical in both languages.
- Switching reloads the page and keeps the view (sessionStorage).
- Towns come in the page's language from the generator (`makeTown` reads `globalThis.__LANG`).
- English group names get tighter tracking (they are longer than the layout's Ukrainian ones), and every group name is kept inside the frame, clear of the zoom buttons.

### Renderer items (CRITIC-towns-all-r2 + generator r14/r15 lists)
- Signs: a warm point at `signature.glow`/`glowH`; `signature.hover` in the card.
- Stela: dark dressed stone (0x232c3a), no light of its own. Its height is set by size (town 1.5 × stoneH, village 1.1 ×, hamlet ≈ the highest ridge).
- Boulders are faceted dark stones (jittered dodecahedra) with bone edge strokes.
- Building names are drawn before district names, so a district name that would cross a building name gives way (district names sit on `w.c` = the centre of the generator's free block `w.box`).
- `mapLabel ?? n.label`; an empty one is skipped.
- `noPlinth`: no terrace and no skirt. `noRing`: no palisade. Closed farmyards get a full wattle fence with the gap on q1→q0.
- Market squares: a paler trodden patch with a dotted edge.
- Haystacks: small straw cones with a snow cap.
- Language switch: the page reloads and the worker builds the towns in the new language (`makeTown(…, lang)`), not via `townInLang` in place. The geometry is the same anyway.
- `__map.townAt` waits for a town that has not arrived yet.

### Performance (PC: RTX 5070, Windows Chrome, 1920×1080, cache cleared before every run)
| | first frame | wheel into NFS: fps / p95 / max / frames > 50 ms / long tasks | close-zoom pan across 3 settlements: fps / p95 / max / > 50 ms | idle after 10 s |
|---|---|---|---|---|
| 1× high | 713–752 ms | 154–157 / 6 / 24–67 / 0–1 / 0–1 (65 ms) | 160–162 / 6 / 12–18 / 0 | 0 % |
| 6× high | ~2.5 s | 48–64 / 48–60 / 230–285 / 13–23 / 11–22 (50–280) | 44–52 / 30–36 / 36–91 / 0–4 | 0 % |
| 6× low | ~2.4 s | 87 / 36 / 248 / 11 / 11 | 68 / 36 / 182 / 21 | 1 % |
| 1× `?gl=0` | 1.26 s | 163 / 6 / 13 / 0 / none | 165 / 6 / 12 / 0 | 0 % |

- **First frame (1×, cold): from 1.23 s to 0.71–0.75 s.**
  - The painter worker now starts from a classic inline script in `<head>`, before the stylesheets. It used to wait for main.js and the font CSS, about 190 ms.
  - The canvas fonts start loading at boot, and only the 12 faces the canvas uses (Latin + Cyrillic) go to the worker, instead of all of them after `document.fonts.ready`.
  - Settlements were already built after the first frame, in the worker.
- **3D ready:** at 1× the world is ready and shown about 2 s after the first frame during a continuous wheel. At 6× it is 3.0–3.6 s, because the preload waits for 0.6 s without input. The tilt is held flat meanwhile.
- **Streaming (1×, pan NFS → PSP → AllAlive, 14–17 s):**
  - 36 tiles painted on demand (2.1–2.6 tiles/s while panning; ~4.6 ms per tile round trip). The worker paints a 512² tile in 0.4 ms of 2D work; the rest is bitmap transfer.
  - The budget holds 80 tiles = 107 MB of textures (22 MB on low).
  - 1 settlement built during the pan, in slices. Builds take 3–19 ms in total at 1× (46–224 ms at 6×, in ≤ 6 ms slices; the largest single stage is 46–59 ms at 6×, Kermo stage 4).
  - nvidia-smi total GPU memory stayed flat (1556 → 1545 MB). Chrome had already reserved it.
- **Not met: no frame > 50 ms at 6× on the wheel-in.** The remaining long tasks are:
  - the 2D group-zoom part of the wheel (as in round 13);
  - the first visible GL frame (88 ms GL + 74 ms words at 6×, about 13 ms at 1×);
  - single build stages.

  Pan in close mode at 6× high meets it in 2 of 4 runs (max 36–48 ms); the others had 1–4 frames of 51–91 ms.
- Overview at 6× (`perf.mjs`): pan 77–110 fps with 2–10 long tasks (54–128 ms); wheel into the town 59–80 fps with 8–9. The profile is ~95 % native "(program)" (style/paint).
  - The labels layer is now composited while it moves (`will-change` only during motion, crisp again at rest), and a re-place happens only past ×0.62–×1.7 of zoom.
  - Canvas-painted labels during motion (item A1) were **not done**: the DOM labels' layer moves as one composited transform instead. Painting all label kinds (markers, proof lines, district names) in the worker with no jump on restore needs its own round.
- `content-visibility: auto` on the list rows and on the panel's layers 2–3.

### Tools
`tools/perf/run14.sh <label> [query] [throttle]` runs `perf14.mjs` on the PC with a cleared cache:
- cold load and wheel into NFS (per-frame mode log, frame shots);
- hover sweep;
- pan across 3 settlements (tiles/s, builds, GPU memory);
- idle.

`perf.mjs` now clears the cache too (it used to get stale files after `perf14` runs).

### Screenshots, round 14 (`shots/`; round 13's are in `shots/r13/`)
- 01: overview, Ukrainian. 13: the English overview.
- 02 / 03 / 04: NFS at pitch 0 (the GL plan), half tilt and full tilt, at the same centre.
- 05 / 06: panning from NFS to PSP and on to AllAlive without leaving.
- 07: Kermo with its neighbours, faceted boulders and the dark stela.
- 08: the Alexa village.
- 09: the AI platform with fields.
- 10: Powerline's pylons with their light.
- 11: team-planning with meadows and haystacks.
- 12: the AllAlive hamlet without a plinth.
- 14 / 15 / 16: English town, project and group.
- 17: 2.5D with `?gl=0`.
- `pc-r14/`: the PC cold-load wheel frames, the hover sweep and the pan.

### Для генератора міст (round 14)
- The 3D renderer now reads `signature.glow/glowH/hover`, `w.box` (through `w.c`), `mapLabel`, `noPlinth`, `noRing`, `yards[].closed`, `markets[]` and `island.farmland[].stacks`.
- It would help to have:
  - a per-building `nameBox` for the 3D district-name check (today it uses the screen boxes of the drawn names);
  - the stela height by size as a field (`stoneH` is 7 for all; the renderer derives it).

### Round 14b: a quieter overview, crisp words, the frame, sharp panning (the owner's notes)
- **Level of detail** (`main.js` `TOP` set, `lodOf`, `map.css` «level of detail»). There are three levels: overview < `tA` (0.47) ≤ group < `tC` (0.86) ≤ closer.
  - Whole map: the three group names with their counts, and only the two strongest projects of each island by rank (class `.star`, title only). Everything else is a bare marker. No district names. The legend is a small «Умовні позначки +» button, which opens on click or hover.
  - Group: every title, proof lines for S/A, and the district names. A group opens at this level (its zoom is capped below `tC`).
  - Closer: the description, proof and year for all. Then the towns as before.
  - The loupe shows the next level under the cursor. Names fade (0.4 s, `transition-behavior: allow-discrete` + `@starting-style`). Sizes are measured with the fades off (a fading line no longer takes room), and every marker's symbol is an obstacle for the other labels.
- **Crisp words.** The `--halo` is a 1-px paper-coloured outline (no blur). Knockouts break only the lines under each word's own box, with no feathered erase.
- **Small screens.** Group names scale with the viewport (`clamp(15px, 1.6vw − 1px, 23px)`) and are clamped inside the frame. The whole-map fit leaves room for the zoom buttons and the hint. Group plates take the smallest move that clears the overlays (legend, zoom buttons, hint, group card). Checked at 1280×720, 1366×768, 1440×900, 1920×1080 and on a phone.
- **The frame is a fixed overlay** (`canvas.frame`, `drawNeatline` from `render.js`, redrawn only when the view changes). It no longer moves with the dragged sheet; only the ticks and letters follow the view. It hides in the GL close zoom.
- **Panning is sharp.**
  - While panning (no zoom) the sheet never shows a half-resolution draft.
  - The full painting has a 256-px margin (it was 160). A new full-resolution painting, in 3 bands and centred ahead of the motion, starts when 40 % of the margin is used.
  - Drafts remain only for the wheel or flight zoom, and sharpen when it settles.
  - PC drag at the group zoom: 1× 163 fps, max 12 ms; 6× 118 fps, p95 12 ms, one long task of 73 ms. Overview pan + wheel at 6×: 93 fps, 1 long task (88 ms).
  - Mid-drag shots: `shots/r14b/12–14`.
- `css/ui.css` (owned by the UI agent) is linked after `map.css`.
- Screenshots: `shots/r14b/`.

### Not done yet (the owner's next list, item 1: a stable layout and islands from data)
Positions, parcels and sites still come from the data order (`layout.js` walks the groups' projects in order; `makeParcels` is one weighted Voronoi over all of them). Islands are the three fixed `REGIONS` in `terrain-gen.js`. The plan:
- **Pins.** Snapshot today's positions/sides/sites into `data/pins.json` (by id) so nothing existing moves.
- **New projects.** A new project is placed by its seeded id hash into the free part of its island.
- **Parcels.** Grow the pinned projects' parcels first with a cap (a "reserve" ring stays unowned). A new project then takes cells only from the reserve, so its neighbours' parcels are unchanged byte for byte.
- **Islands from data.** Optional `groups[].terrain` (lowland | highland | coast | archipelago) maps to the per-island character mix in `heightAt`. A 4th group gets a REGION placed around the sea by project count. The current three are pinned as today.
- **Verification and docs.** A diff check with a fake 40th project, and `HOW-TO-ADD.md`.

## UI polish (the chrome: list, legend, overlays, panel; `css/ui.css` + `js/list.js`, `js/panel.js`, `js/sym.js`, `js/strings.js`)
The owner's four findings first, then a pass over everything in those files. `css/ui.css` loads after `map.css` and only overrides it.

### 1. Sticky group headers in the side list
- The strip above «Системи й інструменти · 11 проєктів» was the list body's 4 px top padding: Chrome sticks `top: 0` inside the scroller's padding, so rows showed through above the header.
- Now: no top padding, opaque header (`rgb(7 11 17)` plus a 2 px shadow of the same colour upwards), `z-index: 2`, a 40 px minimum height. Checked for all three groups in both languages.
- The same bug was in the reading panel. Its sticky tab bar stopped 4 px short of both edges (−40/−44 margins against 44/48 padding), so it now runs edge to edge.
- Phones:
  - The top bar left with the first screen because `body { height: 100% }` capped its sticky range. The body now grows.
  - The list's title scrolls away under the (now opaque) top bar. Search and the chips stay pinned under it (`top: calc(var(--top-h) - 49px)`).
- English group names use tighter tracking (13.5 px, .06em), so «Games, mods and creative work» stays on one line beside its count.

### 2. One plain symbol system, every variant in the legend (`js/sym.js`)
- **Shape = what the project is:** square = work at Kness, circle = my own, pennant = game jam.
- **Fill and size = how important it is:**
  - головний (tier S) = one big **filled** shape;
  - сильний (A) = ring with a dot;
  - інший (B) = smaller ring with a dot;
  - малий (C) = small open ring.
  - The old S mark was a double outline, which the owner read as a mystery «double square». It is gone.
- **«#» inside = повний опис і місто на мапі.** It marks the five projects with a full write-up and a town: NFS, Kermo, AI platform, Powerline, Leyfall.
  - main.js still draws the glyph on the map. sym.js exports the same path (`TOWN_GLYPH`) and `symSVG(tier, size, kind, { full })`.
  - The list rows now carry it too.
  - On an open marker (Leyfall, tier A) the «#» used to be drawn ink on ink and was invisible. It is now bone, and gold on hover.
- **The legend** («Умовні позначки», a small button: click, or hover with a mouse) has three parts:
  - «Що це» (3 shapes);
  - «Важливість» (4 tiers, drawn at their **real sizes**; map.css squeezed every sample into 20×18, so A, B and C looked identical);
  - «повний опис і місто на мапі» and «лінія між знайденими» (was «маршрут фільтра»), then the relief note.
- English: «What it is», «Importance», «full write-up and a town on the map», «line through the matches».
- The legend body is `legendHTML()` in sym.js. list.js swaps it into `#legend-b` once main.js has built the button (see «Для рендера»).
- Phones: the legend button also shows on the expanded map (top left).
- The overview card no longer says «Трикутники — головні проєкти»; nothing is a triangle.

### 3. Overlays that never collide (owner's laptop: map area ~1310×740)
- **Zoom buttons:** + and − are joined into one block 38 px high, with «Уся мапа» under them.
  - On short screens (`max-height: 860px`) they form one row in the bottom-right corner: «Уся мапа» [−][+]. That is 38 px of height instead of 130.
  - While a project is open (the map is the narrow strip beside the panel) they stand in a column again.
- **Hint:**
  - Shorter: «Колесо або клік — наблизити · тягніть — посунути» / «Scroll or click to zoom in · drag to move». The town hint is shorter too.
  - It sits on its own dark backing with a 1 px rule (no more «— … —» dashes over the linework).
  - It is never wider than the room between the corner overlays (`100vw − ax − ar − 420px`), and it ends with «…» if that room is too small.
  - It hides:
    - after the first wheel, drag or click on the map (`.map.used`, set by list.js; clicks on the legend, the group card, the town card or the phone toggle don't count);
    - while the legend is open;
    - in desktop windows narrower than 1180 px (town hints stay).
  - While reading, it sits at the left of the strip and may wrap to two lines.
- **Legend and group card:** 28 px insets on short screens. The group card's description is clamped to 3 lines (2 below 700 px of height) and gets a `max-width` that follows the free area.
- **Overlay rects for the renderer:** nothing new was needed. `computeUi()` in main.js already reads the real rects of `#legend`, `#controls`, `#cartouche` and `#hint`, and every rule above changes only their CSS box. A hidden hint is `display: none`, so `offsetWidth` is 0 and it stops being an obstacle.

### 4. The pass over everything else
- **List rows:**
  - The symbol sits in its own gutter.
  - The year floats at the top right, so a long title wraps under the year and uses the full width on its second line instead of a three-line column.
  - On hover or focus, «Відкрити →» takes the year's place, so it never covers the description.
  - Descriptions are clamped to 2 lines with «…».
  - Keyboard focus is a gold inset outline.
  - Rows for projects with a full write-up carry the «#» plus a screen-reader text.
  - All 39 rows are laid out up front. `content-visibility: auto` on them left the list **blank** after a jump (search, scroll to a group) in a test run, and 39 rows cost next to nothing.
- **English rows show no grid square.** The sheet's letters are Cyrillic in both languages, so «Д7» in an English row was noise. Ukrainian rows keep «2026 · Д7».
- **Group headers:**
  - On hover or focus, the count gives way to «Наблизити +» in gold, so it is obvious that the header zooms the map.
  - `aria-label` = «<group>: наблизити».
- **Technologies:**
  - In the «Ще технології» popover, names end with «…» and the counts are never clipped (the right column used to lose its numbers to the scrollbar). It is a plain list now, with no false `role="listbox"`.
  - A technology picked there gets a chip «<name> ×» with an `aria-label`.
- **Empty search:** under «Нічого не знайдено…» there is now a «Скинути пошук і фільтр» button.
- **Panel:**
  - The short card had «Короткий опис» twice: a lone «1 Короткий опис» tab, plus a badge in the kicker. Now there is one quiet label with a diamond, and no number.
  - The tier mark in the kicker follows the new symbols (filled for «головний»).
  - The inline style on the architecture note is now a class.
  - Long values break instead of overflowing (`overflow-wrap: anywhere` on facts, numbers and neighbour links).
  - Focus offsets are set on tabs, ×, links, «Читати повністю» and the prev/next links.
- **«Показати на мапі →»** is in the panel of every project (full and short cards), since `#id/misto` works for all 39; the five hand-made towns also keep their one-line note.
- **Top bar:** long breadcrumbs end with «…» instead of pushing the language switch. On phones the bar is opaque and «← до порталу / to the portal» is set tighter, so the English bar fits in 390 px.
- **Strings:** the unused, apologetic `shortNote` («Повного розбору … ще немає») is deleted.
- **Already right, kept:**
  - thin scrollbars (list, panel, popover);
  - the global reduced-motion rule (the row hover swap has no fade under it either);
  - contrast: the dimmest text, `--frost-deep` on the list background, is about 5:1.

### shoot.mjs (shared tool, backward compatible)
- `{"viewport":[w,h]}` resizes the current page. Add `"goto":"?"` or `"goto":"?lang=en"` in the same step to reload at that size.
- `{"log":"<expr>"}` prints a value.
- `"noshot": true` skips the picture.

### Screenshots (`shots/ui/`, steps in `shots/ui/steps-desk.json`, `steps-phone.json` and `steps-focus.json`)
- 1366×768: overview; legend open; sticky header with a hovered row; group; Kermo town while reading; short card.
- 1280×720: overview; games group.
- 1658×792 (the owner's map area): overview; group with the legend open.
- 1440×900: overview; technology popover; filter; keyboard focus.
- 1920×1080: overview.
- English 1366: overview with the legend; sticky header and header hover; empty search; AI platform, layers 1–2.
- 390×844: top; scrolled list (sticky search); expanded map with the legend; Kermo panel; short card; English top and list.
- Console: 0 errors, 0 warnings in the final runs.

### Для рендера (UI polish; main.js, render.js and the data are not mine)
- ~~Legend swap~~ done: main.js inserts `legendHTML()` itself; the swap in `List.chrome()` is removed.
- **Town mark:** main.js can draw its «#» with `symSVG(p.tier, 0, p.kindK, { full: !!TOWNS[p.id] })` instead of inserting its own path. map.css rules for `.ring.outer` are dead now (no symbol has an outer ring).
- **Grid letters in English:**
  - Marker labels still show `year · grid` with Cyrillic letters on the English map (main.js, the `.yr` line).
  - Either letter the neatline with Latin in EN (`colName` / `gridRef` in layout.js and render.js), or drop the grid from the English labels as the list now does.
  - If the neatline gets Latin letters, `List.renderRows` can show them again: remove the `LANG === 'uk'` check.
- **Obstacle cache:** `uiCache` is reset when the legend button is clicked and on `pointerenter`, but not when the hover-open legend closes on `pointerleave`, nor when `.map.used` hides the hint. A stale, larger obstacle stays until the next chrome change. A `ResizeObserver` on the four overlays, or a reset on `pointerleave`, would fix it.
- **Group plates:** the plates («11 проєктів») are clamped only on x. Near the bottom edge they can still sit under the hint or the zoom row; they should treat the overlay rects as obstacles on y too.
- **Phone:** on the expanded phone map, group names run under the +/− buttons.
- **Data (`data/*.en.json`):** a few English lines use «» quotes (ClearSystem «Safe»…, Silica «PC passport»). English text should use “ ”.
- **Possible headless artefact:** one SwiftShader screenshot (English AI platform while the panel smooth-scrolled) showed a ghost copy of the zoom buttons and the hint ~250 px higher on the map. It did not repeat; worth a look on the PC if it ever shows on a real GPU.

## Round 15: a stable layout, islands from data, projects open on their settlements

### Stable places (`js/stable.js`, `js/world.js`, `data/pins.json`)
- **Pins.** `data/pins.json` keeps each project's laid-out place `[x, y, side, layer]`, every group's name position and its district names, and `order` (the parcels' seed order). Pinned things come back exactly where they were; no layout runs for them.
- **New projects** (no pin) on an existing island go into its **reserve**: land no pinned parcel took. The spot comes from a hash of the `id`, near its district's name, with room for its settlement. Their parcel grows from the reserve only.
- **Parcels in layers** (`layeredParcels`). Each layer's Voronoi grows only over land earlier layers left free.
  - It stops at a weighted cost of 150 (`?reach=`).
  - It always keeps a disk of radius `search + 1.0 × R × k + 60` round the project (`protectOf`, `?prot=`).
  - So every island keeps a reserve: Kness 13 %, Systems 7 %, Games 27 %.
  - **One-time change** against round 14: 11 small settlements lose scenery at their parcel's far edge, and the home-server panel's hamlet site moved. The five towns (NFS, Kermo, AI platform, Powerline, Leyfall) are unchanged.
- **Islands from data** (`world.js`, top-level await on `index.uk.json`).
  - The first three groups are pinned exactly (`work` lowland, `systems` highland, `games` coast).
  - Any other group gets an island east of them, past a strait. Its size comes from the project count (~34 000 sq units each). Its character comes from `groups[].terrain` (`lowland | highland | coast | archipelago`, default `coast`).
  - The sheet widens by whole 200-unit squares; grid letters go on С, Т, У…
  - On the pinned sheet (x ≤ 3200) the height field runs exactly the old arithmetic, so nothing there changes by a bit. Soundings and forest keep their old random streams.
  - Ploughed fields go on new lowland islands, forest on coast/archipelago, crags on highland.
- **Roads** on Kness are built layer by layer: a new project adds one road and changes none.
- **Checks** (`tools/stable/diff.sh`, in the Playwright container, `?gl=0`):
  - a fake 40th project in Systems, with rank 20.5 so it shifts every index after it;
  - a fake 4th group «Лабораторія» (archipelago, 4 projects).

  Result:

  | Run | Existing 39 projects | New |
  |---|---|---|
  | Fake 40th project | **identical** in place, parcel (cell set by grid coordinates), settlement site and settlement plan | at (2634, 924), 620 parcel cells, with a site and a hamlet |
  | Fake 4th group | **identical**; sheet 4600 wide | its island at (3900, 1000), 420×324, with 4 settlements |

  0 page errors.
- **Tools.**
  - `tools/stable/pins.sh` rewrites `data/pins.json` from the page and keeps `pins.prev.json`. New projects become the next layer.
  - `tools/stable/check.sh` takes fingerprints for any queries.
  - `window.__stable()` fingerprints places, parcels, sites and plans.
  - `?pins=0` ignores the pins. `?data=data-xyz` loads a sibling data folder.
- **`c/HOW-TO-ADD.md`**: how to add a project or an island, in plain Ukrainian.

### Opening a project = flying to its settlement (the owner's request)
- The engraved «site plan» card with the stack boxes is **removed**: `buildPlan`/`placePlan`, `#siteplan` and its CSS.
- Every project (town, village or hamlet) opened from the list, a marker or the address now flies to its settlement at close zoom, framed in the free area beside the panel. Towns are shown at s ≤ 2.55; small settlements at up to 3.1, a first tilt.
- In «3d» this is the GL world, the same as wheeling in.
- Closing the panel (× or Esc) keeps the view. The address becomes `#id/misto`, or the group.
- On a phone the panel is full screen. `#id/misto` opens the settlement for any project.

### UI-polish items folded in
- The legend body is `legendHTML()` from sym.js. main.js builds it once, so the swap in `List.chrome()` is now redundant (list.js — the UI agent's, may drop it).
- The «#» comes from `symSVG(…, { full })`. The dead `.ring.outer` rules are removed.
- English map labels have no grid square.
- A ResizeObserver on the legend, the controls, the group card and the hint resets the overlay rects.
- Group plates avoid overlays on x and y, and are clamped only when their anchor is on screen. That fixes the expanded phone map, where an off-screen island's name was pulled into view under +/−.

### Для UI (panel.js is yours)
- «Показати на мапі» (`data-act="town"`) is rendered only for `TOWNS[p.id]`. Please show it for every project (`#id/misto` works for all 39 now). On the phone it is the way to the settlement. **Done** (UI polish follow-up): every panel, full and short, has the link.

### Not done this round
- The 6× wheel-into-town long tasks (7 × 55–175 ms) were not worked on. The cheap candidates seen in round 14's profile: the 2D group-zoom part of the wheel, and the first GL frame's words.

## Verification
`spikes/portal/tools/shoot.sh spikes/portal/c <abs out> <abs steps>` with `shots/steps.json` and `steps-b.json` (round 11). Earlier rounds are kept in `shots/r1/`–`r10/`. Performance: `spikes/portal/tools/perf/run.sh <label> [query] [cpuThrottle]` (needs `ssh pc-render`). Console: 0 errors and 0 warnings in the final runs. Every PNG in `shots/` was looked at.

## Known gaps
- Performance on a real GPU was not measured here (only SwiftShader in a heavily loaded container, where swaps take seconds); the intro reveal is skipped in headless, so no screenshot shows it.
- Grid squares and positions are generated from the data order: adding projects moves sites (deterministic, but not stable across data edits).
- Knockouts are rectangles; near coastlines they read as clean breaks in the line, which is the engraving convention but may look boxy to some.
- At some in-between zooms lower-priority labels are hidden by the declutter (markers stay); a zoomed group can crop an edge label at 1440×900.
- Tab walks all 39 map markers in rank order (no roving tabindex); arrow keys pan the map; the list is first in DOM order.
- Pinch zoom and inertia on touch are implemented but were only checked in code, not in a device emulator; video playback not verified (posters shown).
- At the overview a few labels still give way in the crowded systems island (e.g. «Панель домашнього сервера» can lose its proof line, and one district name may hide behind a landmark). The loupe shows them.
- The site plan is a translucent sheet over the terrain, not true engraving into the land. Projects near the sheet's edge get their plan beside the edge.
- Kness roads are a spanning tree between projects (decoration), not real data.
