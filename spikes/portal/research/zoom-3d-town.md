# Zoom to a 3D town: research and plan (spike C «Мапа»)

The owner wants two things:
1. **Google-Maps-like level of detail.** From afar a project is only a marker. Its town (streets, buildings) appears only when you zoom in very close. Today's round walled «dartboard» shows from s ≈ 0.3 and goes away.
2. **A tilt into a holographic 3D town.** Very close, the camera tilts smoothly and the plan extrudes into a holographic 3D city. The reference is the Cyberpunk 2077 map, but we use our own cold palette: bone `#ece6da`, frost `#bcd3e6`, rune `#8fd0ff`, and gold `#ffc46b` only under the cursor.

Current code (read 2026-12-02):
- `main.js`: view `{cx, cy, s}`, linear scale (px per world unit), orthographic 2D, van Wijk flyTo. The caps are `S_CAP` 1.35 and `S_TOWN` 4.6. The overview S0 is 0.33 and the group S1 is 0.64.
- `town.js`: `makeTown` builds polar wards with a wall, and `drawTown` fades its layers in with `sstep` on `s`. RT = 105 world units, territory = RT × 1.32.
- Labels are DOM, with a screen-space declutter.

---

## 1. Sources

**How the big map engines do level of detail and tilt**
- Google Maps JS, vector maps ([developers.google.com/maps/documentation/javascript/vector-map](https://developers.google.com/maps/documentation/javascript/vector-map)):
  - The maximum tilt is a function of zoom: 30° at z ≤ 10, then +3.75°/zoom to 45° at z 14, then +15°/zoom to 67.5° at z ≥ 15.5. Out-of-range tilt is clamped.
  - 3D buildings appear "at close zoom levels".
  - The pattern to copy: **tilt is allowed or driven by zoom, never free.**
- Mapbox GL JS «Display buildings in 3D» ([docs.mapbox.com/mapbox-gl-js/example/3d-buildings](https://docs.mapbox.com/mapbox-gl-js/example/3d-buildings/)):
  - The `fill-extrusion` layer has `minzoom: 15`.
  - Its height is `interpolate(zoom) 15 → 0, 15.05 → height`: buildings grow out of the ground as you cross the threshold instead of popping in.
  - `fill-extrusion-opacity` is 0.6, and the camera has pitch 45 and bearing −17.6.
  - The buildings sit below the label layer.
- MapLibre: the same example ([maplibre.org/…/display-buildings-in-3d](https://www.maplibre.org/maplibre-gl-js/docs/examples/display-buildings-in-3d/)). Stadia's version ramps the height over z 13 → 16 ([docs.stadiamaps.com/…/adding-3d-buildings](https://docs.stadiamaps.com/tutorials/adding-3d-buildings-to-your-maps-with-maplibre/)).
- `fill-extrusion-vertical-gradient` darkens the walls toward the ground. `fill-extrusion-opacity` is per layer, not per feature ([Mapbox iOS FillExtrusionLayer](https://docs.mapbox.com/ios/maps/api/10.10.2/Structs/FillExtrusionLayer.html)).
- Camera: `easeTo`, `flyTo` and `jumpTo` share one CameraOptions (center, zoom, bearing, pitch), and pitch has `minPitch`/`maxPitch` ([maplibre camera.ts](https://app.unpkg.com/maplibre-gl@5.13.0/files/src/ui/camera.ts)).
- Label collision:
  - Placement is global per viewport, with a GridIndex. Priority wins. Variable anchors try several positions in order, and a padded viewport keeps labels stable ([Mapbox blog: label placement](https://blog.mapbox.com/map-label-placement-in-mapbox-gl-c6f843a7caaa), [gl-native wiki: Collision Detection](https://github.com/mapbox/mapbox-gl-native/wiki/Collision-Detection), [optimize label placement](https://docs.mapbox.com/help/troubleshooting/optimize-map-label-placement/)).
  - Our declutter already does this (priority + four anchors). At pitch, MapLibre keeps point labels upright in the viewport (`text-pitch-alignment: viewport`), and we will do the same.
- Three.js inside MapLibre goes through a `custom` layer sharing the GL context ([maplibre add-3d-model](https://www.maplibre.org/maplibre-gl-js/docs/examples/add-3d-model/)).
- Non-Mercator / custom coordinate systems in MapLibre are a **roadmap item**. A game map has to be faked as a small lon/lat box ([maplibre non-mercator roadmap](https://maplibre.org/roadmap/maplibre-gl-js/non-mercator-projection), [discussion #163](https://github.com/maplibre/maplibre/discussions/163)).
- deck.gl `OrthographicView` is a top-down view of the XY plane for non-geo data. Extruded `PolygonLayer` needs a view that can pitch ([orthographic-view](https://deck.gl/docs/api-reference/core/orthographic-view), [polygon-layer](https://deck.gl/docs/api-reference/layers/polygon-layer)).

**Joining a 2D canvas with 3D**
- three.js `CSS3DRenderer` (r186 source): the CSS perspective is `fov = camera.projectionMatrix.elements[5] * heightHalf`, then `perspective(fov px)` and the camera matrix ([CSS3DRenderer.js@0.186.1](https://cdn.jsdelivr.net/npm/three@0.186.1/examples/jsm/renderers/CSS3DRenderer.js)).
- The inverse formula is `fovY = 2·atan(H/2 / perspectivePx)` ([three.js forum: visible width/height at depth](https://discourse.threejs.org/t/functions-to-calculate-the-visible-width-height-at-a-given-z-depth-from-a-perspective-camera/269)).
- Blurry text under CSS perspective:
  - Firefox WebRender rasterises perspective layers off screen at the wrong scale ([bug 1634162](https://bugzilla.mozilla.org/show_bug.cgi?id=1634162), [bug 1764875](https://bugzilla.mozilla.org/show_bug.cgi?id=1764875)).
  - WebKit gets fuzzy text with preserve-3d + rotateX ([webkit 140415](https://bugs.webkit.org/show_bug.cgi?id=140415)).
  - The same happens with CSS3D text ([forum](https://discourse.threejs.org/t/blurry-text-on-css3d/53966)).
- A canvas texture on a tilted plane needs `texture.anisotropy = renderer.capabilities.getMaxAnisotropy()`, and power-of-two sizes help ([forum: plane blurred when rotated](https://discourse.threejs.org/t/the-plane-with-image-texture-blured-when-i-rotate-it/39507), [anisotropy guide](https://salivity.github.io/three.js/article/three-js-anisotropy-improve-texture-clarity-at-angles)).

**The hologram look in three.js**
- [Hologram shader lesson](https://masterallarts.pages.dev/learn/threejs-from-zero/s0-06-hologram-shader/):
  - fresnel `pow(1-dot(n,view),3)`;
  - scanlines `step(.5, fract((y - t*.5)*20))`;
  - stripes `pow(.5+.5 sin(...),3)`;
  - alpha = stripes·.6 + fresnel + scan·.1;
  - `AdditiveBlending`, `transparent`, `DoubleSide`, `depthWrite:false`;
  - a vertex glitch on ~3 % of strips.
- [ektogamat holographic material](https://github.com/ektogamat/threejs-vanilla-holographic-material) is a drop-in, additive by default. Read it, don't import it. [threejs-journey Hologram](https://www.threejs-journey.com/lessons/hologram-shader) is paid.
- Fat edges: `EdgesGeometry` → `LineSegmentsGeometry.fromEdgesGeometry()` → `LineSegments2` + `LineMaterial`. Set `material.resolution` on resize, and use `worldUnits` if wanted. Don't feed EdgesGeometry to LineMaterial directly ([forum: fat lines for edges](https://discourse.threejs.org/t/using-fat-lines-for-edges/7466), [LineSegments2 docs](https://threejs.org/docs/pages/LineSegments2.html), [LineMaterial docs](https://threejs.org/docs/pages/LineMaterial.html)).
- Draw calls: InstancedMesh = one geometry × one material per call. BatchedMesh suits varied geometries but needs `WEBGL_multi_draw`, with CPU-cost reports ([InstancedMesh vs BatchedMesh](https://discourse.threejs.org/t/how-to-choose-between-instancedmesh-and-batchedmesh/81221), [BatchedMesh CPU issue](https://discourse.threejs.org/t/significant-performance-drop-and-high-cpu-usage-with-batchedmesh/67324)). Example: ~4000 instanced buildings in one group ([Round City of Baghdad in three.js](https://dev.to/bingkahu/building-the-round-city-of-baghdad-in-threejs-a-journey-through-history-and-performance-15pf)).
- The Cyberpunk map: the 1.5 patch added zoom-dependent icon levels ([Kotaku](https://kotaku.com/cyberpunk-2077-xbox-series-x-ps5-patch-1-5-map-side-que-1848558365)). There are UI panels by CDPR's UI artist ([Behance](https://www.behance.net/gallery/133185623/Cyberpunk-2077User-Interface-%28Part-2%29)) and a UI critique ([interfaceingame](https://interfaceingame.com/articles/cyberpunk-2077-ux-ui-critique)). I found no technical breakdown of the holo map, so its look is only a mood reference.

**City layout**
- Parish & Müller 2001 ([SIGGRAPH archive](https://history.siggraph.org/?p=116923), [presentation](https://phiresky.github.io/procedural-cities/presentation.html)): streets first (L-system), then blocks from street cycles, then lots by recursive split along the longest roughly parallel edge. Lots without street access are discarded.
- Vanegas et al. 2012, parcels by OBB or straight-skeleton split ([pdf](https://www.cs.purdue.edu/cgvlab/papers/aliaga/eg2012.pdf)), and the [SIGGRAPH 2011 urban layouts course](https://www.cs.purdue.edu/cgvlab/urban/sg_2011_course/umc_SG11_02_urban_layouts.pdf).
- Chen et al. 2008, streets from tensor fields: several grids + a radial field blended ([project](https://www.sci.utah.edu/~chengu/street_sig08/street_project.htm)). ProbableTrain's browser generator does this ([itch](https://probabletrain.itch.io/city-generator)).
- Watabou MFCG: Voronoi wards; the goal is "a nice looking map, not an accurate model". Districts are clusters of wards, and plazas at the gates keep buildings off them ([devlog: answers](https://watabou.itch.io/medieval-fantasy-city-generator/devlog/1579/some-answers-and-comments), [0.7.0 districts](https://watabou.itch.io/medieval-fantasy-city-generator/devlog/85275/070-districts)).
- Lot subdivision write-up: [andrewmanq parcel subdivision](https://andrewmanq.github.io/2020-02-22-parcel-subdivision). Iterated road subdivision: [Rudzicz 2008](https://www.sable.mcgill.ca/~clump/papers/rudzicz-08-iterated.pdf).

**three.js delivery**
- [Installation manual](https://threejs.org/manual/en/installation.html): an import map for `three` and `three/addons/`, all from **one version and one CDN**.
- npm releases: 0.186.0 (2026-09-08), **0.186.1 (2026-09-24)**, 0.187.0 (2026-10-30). r186 dropped older build formats ([cgworld r186](https://cgworld.jp/flashnews/01-202610-Threejs-r186.html)).
- I checked on jsDelivr (2026-12-02):
  - `build/three.module.js` imports `./three.core.js`: about 420 KB gzip for the two together.
  - `three.module.min.js` still imports the *unminified* `three.core.js`.
  - `…/three@0.186.1/+esm` is one minified bundle of about 190 KB gzip. Addons served as `…/examples/jsm/lines/LineSegments2.js/+esm` import exactly `/npm/three@0.186.1/+esm`, so there is a single instance.

---

## 2. Comparing the ways to get 3D

| | (a) three.js ground plane + vector town (recommended) | (b) CSS-tilt the 2D canvas + synced three.js camera | (c) Move to MapLibre / deck.gl |
|---|---|---|---|
| Quality | Crisp vector streets and edges at any tilt; the terrain is a texture (anisotropic), soft at the horizon but only as context | The canvas bitmap is stretched near and squashed far; blurry or aliased at 45–55°; text under perspective is blurry (Firefox/WebKit bugs above) | Excellent GL rendering, but our engraved terrain (contours, hachures, knockouts, loupe) would become a raster image source |
| Effort | Medium: one new module, ~600–900 lines | Seemingly small, really fiddly: the canvas must cover the tilted frustum (larger than the viewport); two compositors to keep in sync | Very large: a rewrite of terrain, labels, loupe and declutter; fake lon/lat; ~800 KB of library |
| Performance | One WebGL canvas only at town zoom, render on demand | A huge canvas raster + a GPU layer; a repaint at every zoom step | Good, but heavy at start for the whole page |
| Labels | DOM labels, upright, positioned with `camera.project()` (MapLibre viewport alignment) | DOM labels inside the tilted container blur; outside it they need the same projection anyway | Its own collision; Cyrillic needs a glyph server |
| Pitfalls | The pitch-0 handoff must be pixel-exact; texture memory on phones | FOV↔perspective matching, DPR, sub-pixel jitter between CSS and GL during easing, `clip-path` and labels | Mercator; the style spec can't do engraving |

**Verdict:** (a), with the 2D sheet staying the truth everywhere else. The 3D layer exists only inside a town's territory at high zoom.

---

## 3. Recommended approach

### 3.1 Zoom thresholds (a town zoom on a log scale, like Google zoom levels)
Let `z = log2(s / 1.35)`, so z 0 = today's project scale and +1 = 2× closer. Raise `S_TOWN` from 4.6 to **5.4** (z = 2). Each band crossfades over its width (`sstep`), and the 3D layer is kept until z < 0.45 (hysteresis).

| s | z | What you see |
|---|---|---|
| < 1.35 | < 0 | **Marker only**: no wall, no rings, no silhouette. The territory stays reserved (empty, calm land). The town project's marker gets a small «town» glyph (a 3×3 block grid in its symbol), and the loupe tag says «Наблизити: місто». |
| 1.35–1.75 | 0–0.37 | **Main streets**: the 13 edges as fine frost double-lines, and the 4 districts as very faint tints. The marker shrinks to a dot on the central plaza (Google: roads before buildings). |
| 1.75–2.2 | 0.37–0.7 | **The plan**: minor streets and block outlines. The 14 landmark footprints are filled (bone at 0.15) with names (declutter priority). District names in italic. The terrain linework is erased softly under the town's outline (not a circle). |
| 2.2–2.6 | 0.7–0.95 | **All buildings flat**: filler lots appear (Google z≈17), street labels along the streets, the stall and monument text. Still the 2D canvas. |
| 2.6–3.8 | 0.95–1.5 | **The tilt**: at s 2.6 the WebGL layer takes over at pitch 0 (pixel-identical). Pitch ramps 0 → 50°, bearing 0 → −14°, and building height 0 → full, all from the same `smootherstep(z)` (Mapbox's height-from-zoom trick, slower). |
| 3.8–5.4 | 1.5–2 | **Hologram**: full height, hover and click, upright labels. Street labels only on hover. |

Notes:
- **Pitch is a function of zoom, not a separate gesture.** Wheel, pinch, +/−, flyTo and Esc all keep working unchanged. Zooming out un-tilts on the way back.
- `flyTo` animates only `(cx, cy, s)`, and pitch follows.
- With reduced motion the jumps stay instant and the tilt stays. There is no flicker, no scan and no build-up animation.

### 3.2 Camera and the 2D → 3D handoff
- **WebGL canvas.** One `<canvas id="town3d">` is absolutely positioned over `area` (not the whole map). It is shown only while s ≥ 2.6 near a town, and it is opaque.
- **Axes.** World x maps to X and world y to Z; Y is up.
- **Camera.** A `PerspectiveCamera` with **fov 30°**: a little distortion, so it reads as a "table model".
  - The camera looks at the target `(cx, 0, cy)` from distance `D = (area.h/2) / tan(fov/2) / s`, so ground scale at the target equals `s` px per world unit.
  - Position: `target + D·(sin(b)·sin(p), cos(p), cos(b)·sin(p))`, with p = pitch and b = bearing.
  - At p = 0 a plane parallel to the image plane projects with uniform scale. The ground therefore matches the 2D orthographic sheet exactly, and heights are 0 at that moment, so **no pop**.
- **Input under tilt.** Wheel anchoring and drag-pan raycast the cursor onto the ground plane (y = 0) before and after the change, and shift the target so the same ground point stays under the cursor. Clamp the pitch to 55° max, so the top ray (55 + 15 = 70° from vertical) still hits ground within the fog.
- **DPR and sizes.**
  - `renderer.setPixelRatio(min(devicePixelRatio, 2))` (as `render.js` does) and `setSize(area.w, area.h)`.
  - `LineMaterial.resolution.set(area.w, area.h)` on every resize, so line widths are in CSS px.
  - `antialias: true`, `alpha: false`, `powerPreference: 'high-performance'`.

### 3.3 What is drawn in 3D
1. **Ground, context.** Paint the territory and its surroundings once, with the existing `MapRenderer.paint()` and a fake view, into an offscreen canvas:
   - 2048² (4096² only if `MAX_TEXTURE_SIZE ≥ 8192 && navigator.deviceMemory ≥ 8`), covering a square of ~3.2 × RT × TERR around the town;
   - drawn with the terrain dimmed (×0.45 brightness) and the town erased;
   - set as a `CanvasTexture` with `anisotropy = max`, `colorSpace = SRGB` and mipmaps.

   Beyond the square, `Fog(#080b10, …)` fades to `--bg`, so the town reads as a lit table in the dark. This matches the hologram idea and hides the texture's edge.
2. **Town ground, vector** (always crisp):
   - block fills (`ShapeGeometry` merged, district tint at ~0.08);
   - main streets as `LineSegments2` (rune `#8fd0ff`, 1.4 px, 0.6) plus a 5 px 0.08 halo pass;
   - minor streets in frost, 0.8 px, 0.35;
   - a faint survey grid on the ground that fades with distance.
3. **Buildings**:
   - The 14 landmarks are `ExtrudeGeometry` from their footprint `Shape` (no bevel), merged into one `BufferGeometry` with a per-vertex `bid` and a `hTop` attribute.
   - The fillers (≤ 500) are one `InstancedMesh` of a unit box, scaled and rotated to each lot's OBB.
   - Heights:
     - landmarks 18–40 world units, by the node's link count (hubs tallest);
     - fillers 3–10, taller toward the centre and the main streets.
4. **Edges**: build `EdgesGeometry` per landmark and for the box, then `LineSegmentsGeometry.fromEdgesGeometry`, all merged into **one** `LineSegments2` (the filler edges are baked per instance on the CPU once; ~500 × 12 segments is fine). Use vertex colours: roof rings bright, verticals dimmer.
5. **Hover.** One extra small `LineSegments2` + mesh for the hot building, in **gold**. Neighbours: their edge colours are bumped to rune. Packets along the lit streets reuse the `drawPackets` idea as small additive sprites.

### 3.4 The holographic material: «engraved hologram», our own, not Cyberpunk's
One `ShaderMaterial` for all building faces, plus one `LineMaterial` for the edges.

The faces shader:
- `transparent`, `blending: AdditiveBlending`, `depthWrite: false`, `side: DoubleSide`.
- Colour = `mix(frost, bone, h)` with h = height / hTop.
- **Height gradient**: alpha `0.05 → 0.20` from base to roof (our version of the vertical gradient).
- **Floor rules instead of scanlines**: thin horizontal lines every ~2.5 world units, `1 - smoothstep(0, fwidth*1.2, abs(fract(y/2.5)-.5)*2.5)` × 0.35. These are the map's contour rules turned vertical. They drift up slowly (0.15 wu/s), and only while a building is hot.
- **Roof hatching**: diagonal engraving lines on top faces (normal.y > 0.9), the same as `town.js` hatch, at 0.25.
- **Fresnel**: `pow(1 - abs(dot(N, V)), 2.0) * 0.35` added. On boxes it only shades faces, so the edges carry the silhouette.
- **Flicker**: per-building hash phase, intensity `0.94 + 0.06·sin`, running only for ~1.2 s after arrival and while hot. Idle is static, so we can render on demand.
- **Build-up on arrival**: a uniform `uGrow` (0 → 1 over 900 ms, staggered by distance from the plaza) clips fragments above `grow·hTop`, and a bright rune line sits at the growth front. This echoes the sheet's "engraves itself" intro.

Edges:
- `LineMaterial` with the rune colour, 1.2 px, 0.9 opacity, plus a second 4 px pass at 0.10 as a fake glow. **No post-processing bloom.**
- A depth prepass on the building mesh (`colorWrite:false, depthWrite:true`) runs before the edges, so back edges are hidden. Optionally add an x-ray pass of hidden edges at 0.12 (`depthFunc: GreaterDepth`).

Gold appears only on the hot building, its card and the cursor.

### 3.5 City layout from the graph: streets first, replacing polar wards and the wall
Deterministic, seeded (`mulberry` already exists). The inputs are 14 nodes, 13 edges, 4 layers, and the node's link count = importance.
1. **Districts as bands along the data flow.**
   - Order the 4 layers like the architecture diagram (build → browser → server → infra) and lay them as four bands across the town. Within a band, order the nodes by the barycentre of their neighbours (a Sugiyama step, which reduces street crossings).
   - Jitter positions by ±15 %, then run ~200 iterations of a small force relaxation: springs on the edges, collision on the footprint radii, and a pull to the band.
   - This reads as a modern city, not a dartboard.
2. **A grid per district.** Each district gets its own grid angle (0°, 12°, −8°, 25°: Chen's "several grid fields") and a spacing of ~2.5 lot depths. Near district borders the angle blends (a tensor-field idea, cheap form).
3. **Main streets = the 13 edges.**
   - A* on a coarse lattice in the district frame (8-way, a 45° step costs √2 × 1.3).
   - Cost: footprints are forbidden, and existing main-street cells cost 0.4, so streets merge into avenues.
   - Smooth with Chaikin ×2, and keep the edge label for the street.
4. **Minor streets.**
   - Lay a jittered grid per district (nodes ±12 % of the spacing) and drop 15 % of the segments for variety.
   - Clip it to the town outline: the union of district hulls buffered by one block, with a noisy edge. **No wall.**
   - Density falls off with distance from the centre: the outer cells get no minor streets and become fields (`fields` exists).
5. **Blocks** = grid cells clipped by main-street corridors (the half-plane `clipHalf` in `town.js` exists), inset by half a street width.
6. **Lots.**
   - Recursive split along the longest edge (Parish & Müller; `split()` exists) to `minA`.
   - Discard lots with no street frontage; they become courtyards and gardens.
   - Landmarks take a whole block (2 × 2 cells for hubs) with an L, U or courtyard footprint by kind, and a plaza on the street side.
7. **Plazas and decoration.** The central plaza with the monument (the headline numbers) sits at the most connected node's block. The stalls (the stack's «why») go on small squares where main streets meet. Roads lead out along the terrain.

Reading check: the plan must look plausible as a Google-Maps tile at z 0.7, top-down and flat. Show that to the critic before any 3D work.

### 3.6 Labels in 3D
- Keep the DOM labels and the existing declutter. Each frame in 3D, project the anchor `(x, roofY + 2, y)` with `camera.project()` to `area` px, and place the label upright (viewport-aligned).
- Priority: hot > landmark (by links) > district > stall.
- Hide labels whose anchor is behind another building only when hovering (a raycast); otherwise rely on the declutter.
- Street labels: flat stage only. In 3D a street gets one upright label at its midpoint on hover.
- Text stays real DOM: crisp, selectable and accessible.

### 3.7 Performance budget
- **three.js**: `import()` lazily when z first passes 0.37 near a town (~190 KB gz, `+esm`). Prefetch with `<link rel="modulepreload">` on hover of the town marker.
- **New code**: `town3d.js` ≤ 30 KB, layout ≤ 40 ms, geometry build ≤ 30 ms, done once per town and cached.
- **GPU**:
  - ≤ 10 draw calls: ground, blocks, streets ×2, buildings, instanced fillers, prepass, edges ×2, hot.
  - ≤ 60k triangles.
  - Textures ≤ 24 MB (2048² + mipmaps).
- **Frames**:
  - render on demand (only when the view, hover or an animation changes);
  - ≤ 4 ms CPU per frame;
  - 60 fps during the tilt on an integrated GPU;
  - 0 fps idle.
- **Dispose** the WebGL context and texture 30 s after leaving the town, and handle `webglcontextlost`: fall back to 2D.

### 3.8 Fallback without WebGL
This applies when `SOFT` (SwiftShader), there is no WebGL2/WebGL, `?gl=0`, the context is lost, or `saveData` is on.
- The 2D canvas continues past s 2.6 with **oblique 2.5D**: each building's roof is offset up the screen by `h·k·sinφ'`, where φ' follows the same zoom ramp.
- Walls are quads between the footprint and the roof, sorted by footprint y (painter's), frost fill at 0.12 with rune edges.
- There is no camera tilt and no perspective, but the town still "rises". The same data and labels are used.
- This also lets the headless `shoot.sh` (SwiftShader) produce frames for the critic; add `?gl=1` to force WebGL when shooting on the PC.

### 3.9 Delivery: the exact URLs
```html
<script type="importmap">{"imports":{
  "three":"https://cdn.jsdelivr.net/npm/three@0.186.1/+esm",
  "three/addons/lines/LineSegments2.js":"https://cdn.jsdelivr.net/npm/three@0.186.1/examples/jsm/lines/LineSegments2.js/+esm",
  "three/addons/lines/LineSegmentsGeometry.js":"https://cdn.jsdelivr.net/npm/three@0.186.1/examples/jsm/lines/LineSegmentsGeometry.js/+esm",
  "three/addons/lines/LineMaterial.js":"https://cdn.jsdelivr.net/npm/three@0.186.1/examples/jsm/lines/LineMaterial.js/+esm",
  "three/addons/utils/BufferGeometryUtils.js":"https://cdn.jsdelivr.net/npm/three@0.186.1/examples/jsm/utils/BufferGeometryUtils.js/+esm"}}</script>
```
- three **0.186.1** (r186, 2026-09-24; over 2 months old), jsDelivr only. Never mix it with cdnjs: one CDN and one version, as the manual says.
- The `+esm` addons import `/npm/three@0.186.1/+esm`, which is the same module instance.
- If `+esm` is unwanted, the fallback is `build/three.module.js` plus `examples/jsm/` (~420 KB gz).

### 3.10 Build order (each step goes past the critic before the next)
1. Remove the walled-town drawing at s < 1.35 and put the marker glyph in.
2. New streets-first `makeTown` and the flat stages z 0–0.95 in 2D. Check: "does it read like a city map?"
3. The 2.5D oblique fallback (proves the heights and composition cheaply).
4. `town3d.js`: camera matching at pitch 0 (diff a 2D and a 3D screenshot), then the tilt ramp, then the hologram material, then hover, labels and input.

---

## 4. Risks
- **A handoff pop at s 2.6** if fov/D, `area` offsets or DPR differ by a pixel. Mitigations:
  - test pitch 0 with a screenshot diff;
  - crossfade 120 ms as a safety net.
- **Additive faces wash out over a bright ground.** Mitigations:
  - keep the ground texture dimmed under the town;
  - cap the summed alpha;
  - test over the snowiest island (Systems).
- **Texture memory and context limits on iOS Safari.** Mitigations:
  - 2048² by default;
  - one context;
  - dispose on leave;
  - context-loss → 2D fallback.
- **Labels over a dense 3D town.** Many projected DOM labels can jitter while easing. Mitigations:
  - round to 0.5 px;
  - update the declutter at most every 100 ms during motion;
  - hide minor labels while moving.
- **Input feel under tilt.** Pan and zoom must raycast the ground. A naive 2D `toWorld` will drift; it is the most likely source of bugs.
- **The headless screenshot pipeline** runs on SwiftShader (the SOFT path), so 3D frames need the PC (RTX) browser or `?gl=1`. Budget time for it.
- **A pinned CDN dependency.** jsDelivr `+esm` is generated on the fly (no SRI). If that matters, vendor the two files into the repo later.
- **Scope.** Only NFS has a town table today. The layout must be generic (driven by the graph), or each of the 5 towns needs hand tuning.
- **Look drift toward Cyberpunk** (cyan-magenta neon). Mitigations:
  - keep the faces bone/frost;
  - rune only on the edges;
  - gold only when hot;
  - no magenta, no glitch displacement.
