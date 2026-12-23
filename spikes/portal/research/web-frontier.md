# Web frontier research: an "All projects" page (Nov 2026)

Brief: a separate project archive for Dmytro Chekaliuk, in the same family as the snowy Norse main page
(bone #ece6da, frost #bcd3e6, rune blue #8fd0ff; warmth only on touch: gold #ffc46b, ember #ff8a3d;
carved serif; letters burn like paper under a fire cursor). Readers: tech leads who read deeply, and recruiters who skim.
Not pre-rendered video. Has to feel like something nobody has seen before.

Method: WebSearch (standard and extended) plus WebFetch, run 30 Nov 2026. Every URL below was opened or appeared
in search results. Codrops (tympanus.net) blocks direct fetching, so Codrops details come from search excerpts.
Support data comes from caniuse.com and Chrome/WebKit/web.dev posts as of late 2026. Verify again before shipping.

---

## 1. References (27)

### A. Award-level sites and studio work

1. **Igloo Inc** by abeto (Awwwards Site of the Year and Developer Site of the Year 2024)
   https://awwwards.com/igloo-inc-case-study.html
   *What's special:* every portfolio company is a procedurally grown ice block. An algorithm simulates ice crystals
   growing inside a base shape, so each block is unique. The links section is a particle sim that changes shape for
   each link, with sound tied to the particle motion.
   *Technique:* Three.js, three-mesh-bvh, Svelte, GSAP; procedural growth; GPU particles with speed-tinted colour.
   *To borrow:* generate each project's "ice artefact" from its own data (services, LOC, years), so no two look
   alike and nothing has to be modelled by hand. This is the closest mood match to our frost world. Don't copy the
   block-in-a-void composition.

2. **Messenger** by abeto (Awwwards Developer Site of the Year 2025)
   https://www.awwwards.com/messenger.html
   *What's special:* a tiny walkable planet where every direction loops back to where you started, with about seven
   themed places. No game engine.
   *Technique:* Three.js + three-mesh-bvh, Houdini and Blender for modelling.
   *To borrow:* a small closed world as an index, where every project is a place and walking the loop is the browse
   order. Shows how much a small, closed space can hold.

3. **Lando Norris** by OFF+BRAND. (Awwwards Site of the Year 2025)
   https://www.awwwards.com/sites/lando-norris
   *What's special:* the "On Track" vs "Off Track" split, reactive blob overlays that follow the cursor, chaptered
   navigation. Built on Webflow plus motion and 3D.
   *To borrow:* a two-register structure. One register is the hard-engineering record (stack, metrics, decisions),
   the other is the story. A visitor can switch between them without leaving the page.

4. **Bruno Simon folio 2025**
   https://tympanus.net/codrops/2025/10/06/self-doubt-and-the-quest-for-fun-how-i-ended-up-turning-my-portfolio-into-a-game/
   *What's special:* his driving-game portfolio rebuilt on three.js WebGPURenderer and TSL. It picks WebGPU
   automatically when available. Rapier physics, Howler audio, MIT-licensed source (brunosimon/folio-2025).
   *To borrow:* evidence that WebGPU+TSL with automatic WebGL2 fallback is production-ready for a personal site.
   The open repo is a reference for renderer setup.

5. **Shopify Spring '26 Edition "Everywhere"**
   https://tympanus.net/codrops/2026/06/26/engineering-the-web-experience-behind-shopifys-spring-26-edition-everywhere/
   *What's special:* the DOM owns content and interaction; WebGL only adds atmosphere (point clouds, volumetric
   light, scroll transitions). Four GPU performance tiers, with static fallbacks at the bottom. Rive for interactive
   motion, video for everything else.
   *To borrow:* the **tiering model** exactly. Long-form text stays real DOM, and the GPU layer degrades from
   WebGPU to WebGL to static frost images.

6. **Mosby's Files** by Tubik (Awwwards Site of the Day, Aug 2026)
   https://www.awwwards.com/sites/mosbys-files · https://tubikstudio.com/works/mosbyfiles
   *What's special:* an archive of American modernist architects. Each one is a coloured physical folder with tabs,
   paper, paperclips and sticky notes, all **CSS-only, no JS**.
   *To borrow:* an archive can be a physical metaphor built in pure CSS. Ours would be carved stone tablets or
   rune-staves rather than folders. The lesson is that this level of craft needs no JS.

7. **basement.studio lab + machine-readable index**
   https://basement.studio/lab · https://basement.studio/ai · https://basement.studio/llms.txt
   *What's special:* experiments are presented as standalone pieces (WebGL arcade, spline camera rail, Doom in the
   browser, Shader Lab). The studio also publishes a **machine-readable twin** of the site: `/ai`, `llms.txt`, and
   `.md` versions of every page.
   *To borrow:* a "view source of this page" mode. Every case study has a raw Markdown twin. Tech leads (and their
   AI agents) can read it, and our project texts are already one Markdown file per project.

8. **HAOQI.DESIGN** (Codrops case study, Aug 2026)
   https://tympanus.net/codrops/2026/08/15/inside-haoqi-design-letting-dom-and-webgl-share-a-retro-futurist-stage/
   *What's special:* the DOM owns text and layout (CSS Grid). One fixed canvas renders glass and image effects.
   Every project image has a transparent DOM placeholder that is measured and mirrored into the canvas. Scroll is
   shared through one store that WebGL reads each frame.
   *To borrow:* the standard hybrid architecture for a project grid that is readable, accessible and still
   shader-rich.

9. **Paper Shaders "off the background"** by Jesper Landberg (Codrops, Oct 2026)
   https://tympanus.net/codrops/2026/10/19/paper-shaders-off-background/
   *What's special:* Paper's shaders ported to WebGPU and applied to the page's own elements. A paper texture covers
   the whole page so text and images bend with it, a lens distortion follows the cursor over thumbnails, and a torn
   edge between sections widens on scroll.
   *To borrow:* a torn or burnt parchment edge between projects, and frost lens distortion on thumbnails. These
   shaders treat the page itself as the material.

10. **Interactive digital stamp collection** (Codrops, Jun 2026)
    https://tympanus.net/codrops/2026/06/09/building-an-interactive-digital-stamp-collection-with-shaders-postcards-and-playful-inspection/
    *What's special:* browse, then switch to **inspection** with a loupe. The focused item is rebuilt in an
    offscreen canvas and fed to a shader. Dialog focus management and Esc-to-close are kept.
    *To borrow:* a "frost loupe" that defrosts and magnifies a project's real UI screenshots or diagrams.

11. **Mineral Collection** (Codrops, Nov 2026)
    https://tympanus.net/codrops/2026/11/03/mineral-collection/
    *What's special:* an exhibition-style specimen archive that uses dithering, CMYK halftone and pixel overlays as a
    visual language.
    *To borrow:* treat each project as a **specimen**, printed in a single consistent process (rune-blue dither on
    bone paper), so screenshots of very different products read as one family.

12. **Codrops Infinite Canvas** (Edoardo Lunardi)
    https://tympanus.net/codrops/?p=106679
    *What's special:* a pan-anywhere image space with chunk-based rendering and lazy-loaded tiles (R3F).
    *To borrow:* the chunking pattern if we build a spatial "frozen field" index (idea 17 below).

13. **Infinite Liquid Glass Grid** by Shader studio (Codrops, Sep 2026)
    https://tympanus.net/codrops/2026/09/08/building-an-infinite-liquid-glass-grid-with-three-js-webgpu-and-tsl/
    *What's special:* R3F v10 on WebGPURenderer, every material written in TSL.
    *To borrow:* refraction through ice instead of liquid glass, so project tiles sit under a sheet of clear ice.
    Use with care: liquid glass is already a 2025–26 trend (see anti-patterns).

### B. Navigation and index experiments (from the hoverstat.es curation, late 2025 to 2026)
Source list: https://hoverstat.es/

14. **andrewtrousdale.com**: a hybrid node-and-text interface for exploring a career. *To borrow:* a graph that is
    also readable prose, not a bare force-graph.
15. **tiger.exposed**: scattered stacks of content resolve into an ordered list. *To borrow:* a "chaos to ledger"
    switch, where the fun view becomes a strict table for recruiters.
16. **archiveforspace.com**: navigation shows the other levels from where you are, like an architectural section.
    *To borrow:* the Yggdrasil section view, where you see the root, trunk and crown layers of the archive at once.
17. **elisabreyerarchive.com**: work viewed in **layers of detail**, with extra data such as colour and
    dimensions. *To borrow:* the Skim/Read/Deep density control (idea 3).
18. **anygivenmoment.co**: a mechanical dial that ticks through projects. *To borrow:* a rune-wheel (Futhark ring)
    as a chronological dial.
19. **threezerofive.studio**: typography driven by live wind speed. *To borrow:* real data driving the mood. The
    frost or heat of a project card could follow its live commit activity, or the snow could follow real weather in
    Ukraine.
20. **beckmans.college/2024/sv**: an exhibition written in the language and layout of a spreadsheet. *To borrow:*
    proof that a data-dense table can be the hero instead of a fallback.

### C. Technical explainers tech people love

21. **Bartosz Ciechanowski**: https://ciechanow.ski/archives/ (latest: Moon, Dec 2024; Airfoil, Feb 2024)
    *What's special:* dozens of small, live, hand-written WebGL diagrams inside the prose, each with one slider. The
    reader manipulates the idea itself.
    *To borrow:* one live widget per case study that shows the core mechanism, for example a queue, a cache or a
    sync protocol. One is enough; the whole page doesn't need to be interactive.

22. **Red Blob Games, the making-of posts**: https://www.redblobgames.com/making-of/diagram-design/
    *What's special:* the diagram pipeline (controls, input, algorithm, output, visualisation) and the rule "build the
    diagrams first, then update every diagram when any control changes". Amit also warns that interactive is not
    always better.
    *To borrow:* a shared state bus, so one control on the page (say "load ×10") updates every architecture diagram
    in the case study at once.

23. **Josh Comeau, scroll-driven animations**: https://joshwcomeau.com/animation/scroll-driven-animations
    MDX with live React widgets in the middle of posts: https://joshwcomeau.com/blog/how-i-built-my-blog-v2
    *To borrow:* MDX-style "widgets in prose" for our per-project Markdown files.

24. **Sam Rose, "Quantization from the ground up"** (ngrok, Mar 2026): https://ngrok.com/blog/quantization
    (context: https://simonwillison.net/2026/Mar/26/quantization-from-the-ground-up/)
    *What's special:* about 6K words in which bit-level visuals of floating-point numbers sit next to real benchmark
    runs, so the explanation is backed by measurement.
    *To borrow:* every claim in a case study ("p95 dropped 4×") gets its real chart or trace inline.

25. **Dithering Part 1/2** by visualrambling.space (Pudding Cup 2025 winner):
    https://visualrambling.space/dithering-part-1/
    *What's special:* a Three.js visual essay in which the whole argument is the image transforming as you scroll.
    *To borrow:* a dither or halftone treatment as both visual language and teaching device (see refs 11 and 26).

26. **TigerBeetle VOPR simulator in the browser**: https://docs.tigerbeetle.com/about/vopr (live at sim.tigerbeetle.com)
    https://tigerbeetle.com/blog/2023-07-11-we-put-a-distributed-database-in-the-browser
    *What's special:* the real database code compiled to WASM runs in the browser with simulated network and disk.
    Users inject faults. It is deterministic from a seed, and the graphics are WebGL via nanovg.
    *To borrow:* the strongest "tech lead" proof possible: **run the actual project** (or a deterministic replay of
    real traces) in the page instead of describing it.

27. **Oxide RFDs**: https://rfd.shared.oxide.computer/rfd/1 · https://oxide.computer/blog/a-tool-for-discussion
    **Factorio Friday Facts**: https://factorio.com/blog/search/Friday%20Facts/1
    *What's special:* numbered, stateful decision documents (prediscussion through committed or abandoned) with
    hover previews between documents, and long-running numbered dev logs that engineers read for years.
    *To borrow:* each project as an **RFD-like record**: a number, a state (shipped, live, archived), and decisions
    with links between projects ("see RFD-07: why we moved to queues").

Also useful:
- Maxime Heckel's blog, essays with playgrounds (TSL, compute pipelines, dithering, volumetrics):
  https://blog.maximeheckel.com/
- Linear "Now" design essays (calm UI, invisible details): https://linear.app/now/behind-the-latest-design-refresh

### D. Technique references (code-level)
- **Shape-aware ASCII renderer**, three passes on the GPU, each cell matched against 95 glyphs by a 6-D shape vector
  (Codrops, Sep 2026):
  https://tympanus.net/codrops/2026/09/04/beyond-the-luminance-ramp-a-shape-aware-ascii-renderer-in-three-js/
  We could swap the 95 ASCII glyphs for 24 Elder Futhark runes plus box-drawing strokes.
- **WebGPU "Gommage"**, MSDF text dissolving into dust and petals with TSL, bloom via MRT, three-msdf-text-utils
  (Codrops, Jan 2026):
  https://tympanus.net/codrops/2026/01/28/webgpu-gommage-effect-dissolving-msdf-text-into-dust-and-petals-with-three-js-tsl/
- **Responsive, SEO-friendly WebGL text**: the DOM text stays the source of truth, and WebGL mirrors its computed
  styles (Codrops, Jun 2025):
  https://tympanus.net/codrops/2025/06/05/how-to-create-responsive-and-seo-friendly-webgl-text/
- **WebGPU fluids** (Codrops, Jan 2025):
  https://tympanus.net/codrops/2025/01/29/particles-progress-and-perseverance-a-journey-into-webgpu-fluids/
- **HTML-in-Canvas demos** (Chrome origin trial): real, accessible DOM drawn into WebGL/WebGPU textures. Demos
  include a deformable HTML page, a 3D book with page curl, and Fluid Prism text: https://chrome.dev/html-in-canvas/ ·
  https://chrome.dev/html-in-canvas/demos/fluid-prism-text.html · https://developer.chrome.com/blog/html-in-canvas-ot-changes

---

## 2. New browser features: status late 2026

Sources: caniuse (fetched 30 Nov 2026), Chrome "What's new in web UI" from I/O 2026
(https://developer.chrome.com/blog/new-in-web-ui-io26), modern-css.com/whats-new-in-css-2026, web.dev Interop 2026,
and the WebKit scroll-driven guide. "FF" means Firefox. Version numbers are the first stable version supporting the
feature by default.

| Feature | What it does for us | Chromium | Firefox | Safari | Fallback note |
|---|---|---|---|---|---|
| **WebGPU** (+ three.js WebGPURenderer / TSL) | Compute shaders: GPU particles, fluids, procedural ice, rune ASCII pass | 113+ desktop; Android 158 | Windows 141+, Apple Silicon macOS 145+; Linux and Android still off (caniuse marks FF "disabled by default") | 26+ (caniuse: partial on macOS, full on iOS 26) | three.js WebGPURenderer falls back to WebGL2 by itself. Write TSL once. |
| **Cross-document View Transitions** | Index card morphs into the case-study header across real page loads (MPA) | 126+ | 144+ partial | 18.2+ | Without it the link just navigates. Zero cost. |
| Same-document VT / element-scoped VT | Filter and re-sort the ledger with animated reflow; animate one subtree only | 111+ / scoped 147+ | 144+ / – | 18+ / – | Instant change |
| **Scroll-driven animations** (`animation-timeline: scroll()/view()`) | Heat/frost progress, diagram build-up, chapter reveals, no JS | 115+ | 159+ | 26+ | Static final state. Baseline now, and in Interop 2026. |
| Scroll-triggered animations (`animation-trigger`) | Fire a timed animation when a boundary is crossed (rune ignites once) | 146+ | – | – | IntersectionObserver |
| `scroll-target-group` + `:target-current` | Native scroll-spy for a case-study table of contents | 140+ | – | – | Small IO script |
| Scroll-state queries | Style on stuck, snapped or scroll direction (hide/show header) | 133+ (scroll direction is newer) | – | – | Ignore |
| **Anchor positioning** | Tooltips, footnotes and margin notes tethered to words; diagram labels pinned to nodes | 125+ (partial) | 147+ (partial) | 27+ full (26 partial) | Floating UI library, or inline notes |
| **Interest invokers** (`interestfor`) | Hover/focus previews of a project or term without JS | 142 shipped; caniuse marks full from 149 | – | – | Popover on click |
| Popover + `<dialog closedby>` | Inspection overlays and light dismiss | Baseline | Baseline | Baseline (closedby: check) | – |
| **`@property`** | Animatable typed custom properties (heat 0 to 1, frost radius) | 85+ | 128+ | 16.4+ | Baseline |
| **`sibling-index()` / `sibling-count()`** | CSS-only stagger and radial layouts (rune ring, Futhark dial) | 138+ | 154+ | 26.2+ | Inline `--i` style |
| **`corner-shape`** (bevel, notch, scoop, squircle) | Chiselled stone, bevelled corners on chips and cards; borders and shadows follow | 139+ | 164 | 27.3 | Plain border-radius |
| `shape()` | Responsive clip paths for torn or broken-stone edges and rune silhouettes | 135+ | 148+ | 18.4+ | Baseline 2026 |
| `border-shape` | Non-rectangular borders using shape syntax | experimental | – | – | clip-path + pseudo |
| **`text-box-trim` / `text-box-edge`** | Exact cap-height alignment of carved serif titles in rune frames | 133+ | 154+ | 18.2+ | Baseline |
| **CSS `if()`** | Inline conditionals for density modes (skim/read/deep) | 137+ | – | 27.3 | Container style queries or classes |
| `@function` | Reusable CSS functions (e.g. heat-to-colour) | Chromium (2025–26) | – | – | Repeated calc |
| Container queries + units / style queries | Cards adapt to their own width; style queries drive "mode" | Baseline (size); style queries 111+ | size yes; style: check | size yes; style 18+ | – |
| `:has()` | Highlight every project using the hovered tech, with no JS | Baseline | Baseline | Baseline | – |
| **Grid Lanes** (`display: grid-lanes`, native masonry) | Uneven-height specimen wall | flag only (140+) | flag | 26.4+ | Columns or a regular grid |
| Gap decorations (`row-rule` / `column-rule` in grid) | Carved ledger lines between rows and columns without extra DOM | 149+ | – | – | Borders on cells |
| `reading-flow` | Keyboard and reader order follows the visual order in grid layouts | 137+ | – | – | Keep DOM order sane |
| Custom Highlight API | Highlight ranges with no DOM change (ember "read" marks, search hits) | 105+ | 140+ | 17.2+ | `<mark>` |
| `@starting-style` + `transition-behavior: allow-discrete` | Enter/exit animations for popovers and dialogs | Baseline 2026 | yes | yes | – |
| `contrast-color()` | Auto-readable text on generated rune colours | 147+ | 146+ | 26+ | Precomputed |
| `text-fit` | Titles scale to fill the line exactly | experimental | – | – | JS fit-text |
| Houdini Paint API (`paint()`) | Procedural frost or crack backgrounds as CSS images | Chromium only | – | – | SVG or static |
| SVG filters (`feTurbulence` + `feDisplacementMap`) | Heat haze, frost edges, burning-paper masks on real DOM text | all | all | all (slower) | Safe everywhere; test cost |
| Variable fonts (custom axes) | Weight/"chisel depth"/optical-size animation | all | all | all | – |
| MSDF text in WebGL (three-msdf-text-utils, troika) | Sharp GPU titles that can burn, dissolve or shatter | (WebGL) | (WebGL) | (WebGL) | DOM text stays underneath |
| **HTML-in-Canvas** (`content="drawable"`, `drawElementImage`, `texElementSubImage2D`, `queue.drawElementImageToTexture`) | Real accessible DOM rendered through shaders: frost or burn applied to actual text | Origin trial to 160 | – | – | The HAOQI-style DOM mirror |
| `moveBefore()` | Move nodes without resetting iframes, video or animation (reparent live demos) | Chromium 133+ | check | check | appendChild |
| `<meta name="text-scale">` | Respect OS text size | new (I/O 26) | – | – | – |

Bottom line: CSS covers scroll-driven animation, view transitions, `:has`, `@property`, `sibling-index`, `shape()`,
`text-box-trim`, the highlight API and container queries in every engine. Chromium-only extras (`if()`,
`interestfor`, `corner-shape`, gap rules, scroll triggers, scroll-target-group) are fine as progressive enhancement.
WebGPU is real but still needs the WebGL2 path (Linux and Android Firefox, older Macs).

---

## 3. Twenty ideas for the archive, ranked by wow per effort

Legend: **[CSS]** pure CSS/HTML; **[CSS+]** CSS plus under 100 lines of JS; **[SVG]** SVG filters/paths;
**[GL]** WebGL2 is enough; **[GPU]** WebGPU (with WebGL2 fallback). Every idea keeps long-form text as real DOM.

1. **The Rune Ledger.** **[CSS]**
   The hero is a dense, carved index table: number, name, year, role, stack runes, status (Forged / Burning / Frozen).
   Gap-decoration rules look like chisel cuts, `corner-shape: bevel` and `notch` chips look like stone, and
   `text-box-trim` keeps the serif exactly in its cell. Recruiters get everything in one screen, and tech leads see
   the shape of the whole body of work (beckmans, ref 20).

2. **Stack lights the ledger.** **[CSS]**
   Hovering or focusing a tech rune (Postgres, Rust, Three.js…) lights up every project row that uses it, and
   everything else cools to frost, using `:has()` only. An ember glow travels via `@property --heat`. Zero JS,
   instant, and it answers the recruiter's question "has he used X?" by touch.

3. **Skim · Read · Deep, one page at three densities.** **[CSS]** (`if()` / style queries, class fallback)
   A three-position rune switch. Skim shows 3 lines and metrics for recruiters. Read shows the narrative. Deep shows
   the ADRs, diagrams, code excerpts and failure post-mortems. The same Markdown carries all three, and nobody
   leaves the page (elisabreyerarchive, ref 17).

4. **Forge heat as the reading progress.** **[CSS]**
   Inside a case study, a scroll-driven timeline slowly heats the margin rune-stave from frost blue to ember as you
   read. Headings you have passed keep a faint ember underline (Custom Highlight). It rewards reading without a
   progress bar, and it is the main page's "warmth on touch" rule turned into "warmth on attention".

5. **Index to case study as a cross-document carve.** **[CSS]**
   With cross-document View Transitions, the project's row title is chiselled out of the ledger and grows into the
   case-study H1. Frost on the new page thaws via a `feTurbulence` mask animated with `@property`. Real MPA pages,
   so SEO, back button and readability all work.

6. **Data-born bindrunes.** **[SVG]** (generated at build time)
   Each project gets a unique bindrune sigil composed from its data: staves for the languages, branches for
   services, a bar for each year alive. It is an identity, a favicon and a skim-able fingerprint, so two projects
   with the same stack visibly share staves. Cheap and personal, and nobody else can have it.

7. **Margin sagas: anchored notes.** **[CSS+]** (anchor positioning + `interestfor`)
   Technical terms in the prose have side notes anchored in the margin, like runes carved beside a saga: "why not
   Kafka?", benchmark numbers, links to the commit. On narrow screens they collapse to inline popovers. Tech leads
   get depth without losing the reading line.

8. **The living architecture stave (Ciechanowski-style).** **[CSS+]** (sticky SVG + view timelines)
   A sticky architecture diagram sits beside the text. As each paragraph enters, its node "ignites" and the data
   path draws (`stroke-dashoffset` on a view timeline). One shared control, such as "×10 traffic", updates every
   diagram on the page (Red Blob pattern, ref 22).

9. **Decision runes: ADR records like Oxide RFDs.** **[CSS]** (a content format)
   Every key decision is a numbered, stateful card: Context, Options, Decision, Consequences, and a hindsight line.
   A filter shows all decisions across all projects ("every time I chose a queue"). Tech leads value honest
   trade-offs most, and this format is rare in portfolios.

10. **"View as Markdown" twin plus llms.txt.** **[CSS]**
    A toggle shows each case study's raw source Markdown in a monospaced frost panel, with the same content and
    nothing hidden. We also publish `/projects.md`, `/llms.txt` and JSON-LD (basement `/ai`, ref 7). It is cheap,
    feels very current to developers, and helps the agents recruiters now use.

11. **Rune-ASCII specimen plates.** **[GL/GPU]**
    Project screenshots render through a shape-aware glyph shader (ref D) whose glyph set is the Elder Futhark plus
    box-drawing strokes, in rune blue on bone. The plate resolves into the true screenshot under the fire cursor.
    One visual process unifies very different products, like the specimen printing in ref 11.

12. **Burnt-edge project transitions.** **[GL]**, with an **[SVG]** fallback
    Between projects the page itself burns: a noise-threshold dissolve with an ember edge band reveals the next
    project, continuing the main page's burning letters. Paper Shaders show how to put this on the page's own
    elements (ref 9). Fallback is an animated `feTurbulence` + `feDisplacementMap` mask.

13. **Frost loupe for inspection.** **[GL]**
    Clicking a screenshot or diagram opens an inspection mode (stamp-collection pattern, ref 10): a round loupe
    defrosts and magnifies, with a refraction rim. Dialog keyboard and focus rules stay intact. Uses HTML-in-Canvas
    where the origin trial is available, so a real DOM diagram can be loupe'd too.

14. **Commit river: a frozen timeline.** **[CSS+]** (SVG, data from git at build time)
    A horizontal river of all years. Ice thickness shows commits per week and cracks mark big releases. Scrubbing it
    re-sorts the ledger by "what was I building then". Real data makes it trustworthy, and tech leads can read
    sustained output at a glance.

15. **Seiðr shell: a command line that is also a filter.** **[CSS+]**
    A thin terminal line under the ledger: `ls --stack rust --since 2023`, `open kness`, `cat kness/decisions`,
    `diff before after`. Every command has a visible button equivalent, so recruiters never need it. Fun for devs,
    and it drives the same `:has()` and data-attribute filters.

16. **Chisel-depth typography.** **[CSS]**
    Carved serif headings use a variable font whose weight and optical size are animated by `@property` on view
    timelines, so letters "cut deeper" as their section becomes active and relax after. `sibling-index()` staggers
    the letters like hammer strikes. This keeps the main page's carved titles alive without big kinetic letters.

17. **Ice-grown artefacts on a frozen field.** **[GPU]**
    An optional spatial view: a pan-anywhere field (chunked, ref 12) where each project is a procedurally grown ice
    crystal (Igloo-style, ref 1). Size comes from scope, facets from services, cloudiness from age. Clicking zooms
    into the ledger row. High wow, high effort, so it should be a toggle and not the default.

18. **Run the thing.** **[GPU or WASM]**
    For one or two flagship projects, embed the real core running deterministically in the browser, or a replay of
    real recorded traces: requests flow through the architecture, and the reader can inject a fault or raise load
    and watch the system respond (TigerBeetle VOPR, ref 26). This is the strongest proof for a tech lead.

19. **Titles to snow.** **[GPU]** (MSDF + TSL particles)
    When a project scrolls away its title dissolves into snow that drifts upward. When it enters, the snow freezes
    back into letters (Gommage technique, ref D). The DOM text stays underneath and selectable. Use it once per
    page, not on every element.

20. **Forge-and-ice sound, opt-in.** **[CSS+]** (Web Audio)
    A muted-by-default rune toggle. Filtering is a soft anvil tap, opening a case study is an ice crack, and the
    burn transition is a hiss. Procedural Web Audio with no files, under 1 KB. Igloo shows that paired sound
    multiplies the perceived craft (ref 1).

Suggested split for the three variants:
- **A, "Runestone Ledger"** (CSS-first, fastest, most readable): ideas 1–10, 14, 15.
- **B, "Forge Codex"** (long-form saga with live diagrams and shaders): ideas 3, 4, 7, 8, 9, 11, 12, 13, 16, 18.
- **C, "Frozen Field"** (spatial and GPU): ideas 6, 17, 19, 20, with the ledger (1) as the accessible fallback view.

---

## 4. Anti-patterns that read as templated or dated in 2026

1. **The fake OS desktop.** macOS or XP windows, a dock and draggable folders. By 2025–26 there are dozens of these
   ("macfolio", Bolt and v0 templates), so it now signals a template. A physical metaphor only works when it is
   specific to the subject (Mosby's folders are architecture archives; ours would be rune-stones).
2. **Bento grid of glass cards with gradient blobs and logo walls.** Glassmorphism, liquid-glass refraction on
   everything, an icon-logo "tech stack" strip and 3D tilt on hover all look like SaaS templates. Show the stack as
   data (which projects, how deep), not as logos.
3. **Scroll-jacking with a smooth-scroll lib, horizontal pin sections and giant kinetic marquee letters.** It fights
   the reader (fatal for tech leads reading 2,000 words), breaks find-in-page and keyboard use, and the owner has
   already ruled out big kinetic letters. Use native scroll plus CSS scroll-driven animation.
4. **Infinite WebGL image gallery with RGB-split or wave distortion and a percent preloader.** This was the 2021–23
   Codrops default. It shows pictures and says nothing about engineering, and a preloader before a text index is
   hostile. Content must be readable at first paint; the GPU layer arrives later.
5. **"Hacker terminal" cosplay and AI-slop visuals.** Green-on-black typing effects, fake `sudo` jokes, and
   generated hero art or particle "neural nets". If there is a terminal it must be a real, useful filter (idea 15),
   and every visual must come from real project data (bindrunes, commit river, real traces).
