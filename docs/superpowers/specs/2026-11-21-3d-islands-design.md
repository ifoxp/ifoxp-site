# ifoxp.top — the three-islands redesign

Date: 2026-11-21
Status: approved by the owner on 2026-11-21
Supersedes: the visual direction in `STYLE.md` and the "near-zero motion" rule in
`2026-09-18-ifoxp-site-design.md`. The SEO, routing, bilingual and deployment
decisions of that spec still stand unless this document says otherwise.

## Why

The current site works but does not hold attention: the owner calls it boring.
Meanwhile the owner's body of work has grown to dozens of projects (personal,
open source, game jams, and production work at an energy-engineering company),
and adding one to the site means editing four files and hand-writing a canvas
animation, so the site stopped being updated.

The redesign has three jobs, in this order:

1. **First impression.** A visitor's reaction on landing should be "holy sh*t".
   The reference level is award-winning WebGL portfolios (Bruno Simon, Abeto's
   Messenger, Igloo Inc, Merci-Michel's Coastal World), not template sites.
2. **Serve two readers.** A recruiter decides in under a minute: who is this,
   what level, what have they built, how do I reach them. A technical reviewer
   then spends minutes on depth: decisions, architecture, numbers.
3. **Stay easy to update.** A new project is one content file. The world places
   it without new 3D work, unless it is promoted to a headline project.

## Goals

- An interactive 3D world: an **overview scene** of three stylized floating
  islands, each of which can be **entered** to reveal its own detailed scene.
- Each island has an art style recognizable **with all labels removed**, inside
  one coherent world. A future fourth island gets its own style without
  repeating any existing one.
- Recruiters never get lost: name, role, CV, contacts and a plain list of all
  projects are reachable in one tap from any state, and readable before any 3D
  loads.
- Every project has an indexable HTML case page in Ukrainian and English.
- Works on a mid-range phone, degrading gracefully to a static poster plus list.

## Non-goals

- A CMS, a blog, analytics, comments, a contact form (unchanged from the
  original spec).
- Physics, a drivable vehicle, or game mechanics. The world is explored by
  camera, not by an avatar. (A Bruno-Simon-style car would read as a copy.)
- Shipping a Unity WebGL build.

## Anti-goals (failure even if it technically works)

- **Template or AI-generated look**: purple-blue gradients, glassmorphism
  cards, bento grids, emoji bullets, untouched asset-pack models, generic copy.
- **A recruiter who can't find the CV** within a few seconds.
- **A half-finished world live on the domain.** Every stage that ships must be
  complete in itself.
- **Leaking confidential work information.** See "Work projects" below.
- **Borrowed identities**: no Anthropic/Claude mascot or logo, no EA branding
  used as decoration, no copy of another portfolio's signature idea.
- **A download that makes a phone wait** before anything readable appears.

## Constraints

- **Hosting is unchanged:** static files from nginx in Docker behind a
  Cloudflare Tunnel (`Dockerfile`, `nginx.conf`, `docker-compose.yml`).
  Fingerprinted assets get long cache lifetimes; HTML gets `no-cache`.
- **The build server has no GPU** (12 CPU cores, 10 GB RAM, Linux). Blender
  baking runs on CPU; headless Chrome renders WebGL through SwiftShader for
  screenshot checks.
- **The repository is public.** The folder `AllInfoProjects/` (raw project
  descriptions, the owner's answers, screenshots and videos) is gitignored and
  must never be committed. Content files derived from it are written for
  publication and reviewed against the work-project rules before commit.
- **Bilingual:** Ukrainian and English, each at its own URL, as today. The
  build fails on a missing translation, as today.
- **The builder is an AI coding agent.** It writes code and scripts and can run
  headless tools, but cannot sculpt in a GUI. Visual quality is verified by the
  agent rendering preview images and headless-browser screenshots and looking
  at them, and by the owner reviewing on desktop and phone.

## Approaches considered

| | Approach | Trade-off |
|---|---|---|
| **A** | **Baked world.** Island geometry, buildings, turbines, panels, pylons and props are built by Python scripts in headless Blender; lighting and ambient occlusion are baked in Cycles into textures; three.js adds what moves (water, grass, wind, particles, energy pulses). Free CC0 models allowed for filler only, always recoloured to the palette and re-baked. | Best image quality and lightest runtime; reproducible from scripts. Slowest start: the pipeline must be built first, and CPU baking is slow. |
| B | Everything procedural in three.js with real-time lighting, no Blender. | Faster start and tiny downloads, but flatter, closer to the throwaway sketches; the "holy sh*t" bar is hard to reach. |
| C | Ready-made CC0 packs plus AI 3D generators (Meshy, Tripo). | Fastest to fill islands, but recognizable models and inconsistent styles; commercial licence costs about $20/month. |

**The owner chose A** (2026-11-21). Research across the reference sites showed
that baked or faked lighting, one palette system, motion everywhere and
deliberate camera work are what separate premium from amateur, and A is the
only option that delivers baked lighting. If a hero model (for example the
mascot) cannot reach the bar through scripting, commissioning one to three hero
models from an artist remains open, to the same palette and triangle budget.

## The world

### Overview scene

Three floating islands over a sea of clouds, under one sky. All three are in
frame at once with a one-line label each; the scene drifts gently and reacts a
little to the pointer, but needs no rotating to be understood. Hovering an
island lifts it slightly and switches on its accent light. Clicking flies the
camera into that island (1.2–2 s, eased, no roll). Rope bridges between the
islands are world-building only: they tie the three into one place.

Lineage between projects (PcControlle → Kermo, MagicPlagins → Leyfall) lives
inside an island, as a path or cable between the two objects, driven by the
`related` field. A technical reviewer will notice; nobody else has to.

### The three islands

Each island differs in silhouette vocabulary, palette, light, motion, particles
and sound. Silhouette and colour carry recognition.

| | Systems | AI in business · Kness Group | Games & creativity |
|---|---|---|---|
| Time of day | Night | Bright day | Magic dusk |
| Shapes | Hard-surface, angular basalt or hex columns, monoliths | Clean engineering forms, terraced green land | Chunky voxel-flavoured rock and trees, rune circles |
| Palette | Slate, cyan, amber emissives | White, teal, solar blue, green | Saturated violet and orange |
| Signature objects | Glowing server monoliths; circuit-trace light paths on the ground; a beam of data between a phone and a PC (Kermo); a night race track with a moving car (browser game ports); a sensor board (Silica) | A field of solar panels catching light; wind turbines turning; a power line whose wires sag on a true catenary; the company building and an "ERP bridge" with wagons carrying requests; the fox mascot (below) walking around doing small jobs, standing in for the AI agents | A portal showing the Leyfall spell videos; a training ground where little cars learn to drive (ai_racing), their tracks getting cleaner each generation; game-jam trophies; an NFC-cartridge shrine |
| Motion and particles | Data packets travelling along traces | Turbines, pulses along the power line, the mascot | Magic sparks, rune glow |
| Sound | Low hum | Wind and birds | Playful ambient |

**The mascot is a fox**, chosen by the owner because it fits the handle
`ifoxp`. It is an original character in the world's low-poly style, not a
copy or near-copy of any existing fox character or of any company's mascot.
On the AI island it is the helper that carries documents, fixes a turbine,
watches a dashboard. The same fox also appears once on each island as a quiet
guide (a recurring signature across the whole world), dressed for that
island's job.

### Inside an island

The camera settles on the island. **Headline projects** are unique objects;
**secondary projects** are smaller objects from the island's kit (houses,
signposts, crates in the island's style); **minor work** appears only in the
island's list. Hovering an object shows its name; clicking opens a **case
panel** (HTML, side sheet on desktop, bottom sheet on phone) with the project's
summary, role, numbers, media and a link to its full case page. Each island has
an "All projects on this island" list and a way back to the overview.

### Project placement (initial)

Headline projects get their own object and, where available, video.

- **Systems** — headline: NFS in the browser (video; no link to the live
  site), Kermo, the home-server panel. Secondary: Silica, Alexa, ScreenAI,
  ClearSystem, PhoneDiagnostic, PcControlle (as Kermo's first version).
- **AI in business · Kness Group** — headline: team-capacity board integrated
  with the corporate ERP; AI-agent platform for the corporate AI chat; power-line
  calculations plus the AutoCAD plugin; calculation-volume generator. Secondary:
  research assistant, meeting notetaker, company bot, price search, agents
  inside the ERP, youth hackathon (public link allowed). One line: tutor, audio
  transcription, tools portal, analytics dashboard, chat fork, mobile API
  modules, Telegram mini-app.
- **Games & creativity** — headline: Leyfall (spell videos), ai_racing
  (training video), game jams (7th of ~163 and 3rd of 46, led the team both
  times). Secondary: QuickStack, NFC-Console, MagicPlagins, SpaceRog.
- **Not shown:** MaxPC, LightOFF, AI_EPC, abandoned prototypes, coursework.

This list is complete. The source of truth is the owner's set of 25 personal
repositories and 21 work projects; anything not named above is dropped,
including repositories from the old spec's starting set that are no longer in
that set. HellRunner (repository `GameJam2025June`, the June 2025 jam, 3rd of 46) and
Bulactic (`Game_Jam_2025`, Global Game Jam 2025, team captain, 7th) appear
under "game jams"; the hackathon's browser LLM
experiment appears inside the youth-hackathon entry.

### Existing site content (builder's call, owner may override)

- **Technical notes** (the ~20 decision write-ups with live canvas demos)
  become their own content type, attached to the project they come from: they
  render inside that project's case page under "interesting decisions", and
  the list view has a "Notes" filter. Demos are kept and lazy-loaded.
- **About and Skills** move into the recruiter layer: a short "About" panel
  and the CV.
- The six current project animations in `viz.js` are retired; their projects
  are represented by island objects.

## Recruiter layer

- A fixed bar on every state of the world and every page: name, role
  ("developer · Kness Group"), **CV**, **List view**, **Contact**. It is HTML,
  visible in the first frame, before the 3D loads.
- **CV:** written by the builder from the content files and the owner's
  materials (an old CV, a new photo, answers), in Ukrainian and English, as an
  HTML page plus a PDF rendered from it with headless Chrome. The owner
  approves the text before it is published. It replaces the outdated CV
  (bachelor's now finished; master's through early 2028).
- **Contact:** the email address and the owner's two phone numbers as plain
  text with copy buttons, plus Telegram, GitHub and Discord. The owner approved
  publishing the phone numbers; their values live in the private answers file,
  not in this document.
- **Personal data:** only what the owner approves in the CV review goes
  public: name, photo, email, phone numbers, education, employer, profiles.
- **List view** (`/uk/projects/`, `/en/projects/`) is a plain page of all
  projects grouped by island, with filters. It is what search engines index and
  what tier-0 devices and `prefers-reduced-motion` users get by default.
- **Case pages** (`/uk/projects/<slug>/`, `/en/projects/<slug>/`): task, role,
  how it works, the interesting decisions, results with numbers, stack, media.
  Deep-linkable; the world opens a case panel when entered through one.
- The landing page's first frame is HTML text plus a poster image of the
  overview; the canvas fades in over the poster when ready.

## Content model

One file per project, in the repository, e.g. `content/projects/<slug>.md`,
with front-matter and a Markdown body per language. Fields (names are the
builder's call):

- `slug`, `island` (`systems` | `ai-business` | `games`), `tier`
  (`headline` | `secondary` | `line`), `order`
- `title`, `summary` (one sentence for a recruiter), per language
- `kind` (work / personal / open source / mod / jam), `period`, `status`
- `role`, `stack`, `metrics` (only confirmed numbers), `links` (public only)
- `media` (images, videos, posters), `related` (lineage for bridges)
- `object` (for headline projects: which 3D object represents it)
- body sections: task, role, how it works, interesting decisions, result

Adding a secondary project = adding one file; the island places it in its next
free slot using a kit object. Promoting a project to headline additionally
needs its 3D object.

### Work projects

- The employer may be named: **Kness Group**. Everything else is anonymous: no
  people's names, no client names, no internal system names, no third-party
  product names (the ERP is "the corporate ERP"), no internal URLs or code.
- Public titles are descriptive; repository names containing the company name
  never appear.
- No screenshots of real data. Visuals are the island's abstract objects,
  diagrams, or recreated UI with invented data.
- Numbers come only from the owner's confirmed answers.
- **The owner reviews every work-project content file in one batch before
  any of them is committed.** A leak into a public repository cannot be undone.

### AI-assisted work

Copy describes it truthfully and consistently with what git history shows:
the owner designs the system, makes the decisions and verifies the result, and
uses AI agents where the volume exceeds one person (analysing lifted code in
the NFS ports, working out streaming protocols in Kermo, translations and story
in Leyfall).

### NFS in the browser

Shown as a technical case with video only. No link to the live site, which
serves EA game data. The Carbon clip with a Russian interface is not used.

## Architecture

- **Pages:** extend the existing dependency-free `build.mjs` (or replace it
  with an equally small generator) to render the landing page, list pages and
  case pages for both locales from the content files. Keep the build-time
  checks (missing translations, unreplaced placeholders, CSS validation).
- **World:** a separate TypeScript bundle built with Vite: vanilla three.js
  (WebGLRenderer), GSAP for camera and UI tweens, Howler for audio, pmndrs
  `postprocessing` for bloom on capable devices. Dynamically imported after
  first paint. Rationale: the largest body of examples for an AI builder, and
  the stack used by the reference sites; no React. A move to WebGPU/TSL is not
  required and can be revisited later.
- **Art pipeline:** Python scripts run in headless Blender (5.x, installed on
  the server or in a container) build each scene's meshes, unwrap a second UV
  set, bake lighting and AO with Cycles on CPU, and export glTF. `gltf-transform`
  then applies meshopt compression and KTX2 textures. The scripts are committed
  and are the source of truth; generated `.glb`/`.ktx2` files are build outputs.
  The agent renders preview PNGs at each step and reviews them.
- **Style system:** one shared stylized shader (baked light × palette colour,
  3-step toon ramp, rim light, height fog), one palette texture with a row per
  island, one sun direction and sky, one scale (1 unit = 1 m, fixed mascot
  size), one outline width, one floating-rock base silhouette. Written down as
  the new style guide that replaces `STYLE.md` and that every new island
  follows.
- **Loading:** HTML first; the 3D bundle on idle or first interaction; island
  detail scenes prefetched on hover and cached; shaders compiled during the
  camera fly-in; island assets disposed on leaving (iOS memory limits).
- **Quality tiers:** starting tier from `detect-gpu` (benchmark data
  self-hosted), then adjusted by measured frame rate. Tier 0, no WebGL, or
  `prefers-reduced-motion` gets the poster and list; camera flights become
  fades under reduced motion.
- **Audio:** off by default, one clear toggle; one ambient bed per island.
- **Deploy:** unchanged pipeline; the Docker build gains the Vite and asset
  steps (Blender baking runs ahead of time, not inside the image build).
  `.dockerignore` currently excludes `*.md`, which would drop the content
  files; it must be narrowed, and `AllInfoProjects/` added to it.
- **Media:** only files chosen for publication are copied out of
  `AllInfoProjects/`, transcoded (H.264 MP4 plus a poster frame, short loops
  around 1–3 MB each, images as WebP/AVIF) and committed under the content
  tree, since they become public anyway. They are self-hosted through nginx,
  same origin, so videos can play on in-world surfaces. No YouTube. Media
  counts against the island budgets and loads only when its island or case is
  opened.
- **Owner review before going live:** each stage is first published as a
  private preview page the owner can open on desktop and phone (a claude.ai
  artifact holding the built bundle), so nothing unfinished reaches the
  domain and no new Cloudflare hostname is needed. A `preview.ifoxp.top`
  hostname can be added later if a review needs the real server.

## Budgets

Rules of thumb for a mid-range phone; the build should warn when exceeded.

| Item | Phone | Desktop |
|---|---|---|
| HTML + CSS + poster before 3D | < 300 KB | < 300 KB |
| 3D JS, gzipped | 300–500 KB | same |
| Overview scene | 2–4 MB | up to 6 MB |
| Each island scene, on demand | 3–6 MB | up to 10 MB |
| Draw calls per frame | < 150 | < 300 |
| Texture GPU memory | < 150 MB | larger |
| Frame rate | 60 target, 30 floor | 60 |
| Post-processing | at most half-resolution bloom | bloom, grading, DOF in transitions |

## Stages

Each stage ships only when complete, and the current site stays live until
stage 1 ships.

0. **Foundations.** Content files for all shown projects (both languages),
   list and case pages, recruiter bar, the art pipeline proven end to end on a
   test object (script → bake → glTF → compressed → rendered in the browser),
   the shared shader and palette.
1. **Overview scene** with the three islands at final quality, iterated until
   the owner loves it. Islands are not yet enterable; clicking one opens its
   list. Ships together with stage 0.
2. **Games & creativity island** fully enterable: headline objects, kit
   objects, case panels, sound. (Owner's choice: its videos exist and it is the
   most visual.)
3. **Second island.**
4. **Third island.**

The order of the second and third islands is decided when stage 2 ships.

## Verification

- Build checks: translations complete, no placeholders, content files valid,
  no `AllInfoProjects` path staged, budgets reported.
- Visual: headless-Chrome screenshots at desktop and phone sizes for every
  scene state, reviewed by the agent before showing the owner; the owner
  reviews on a real phone.
- Performance: frame rate measured on the owner's phone; Lighthouse on the
  landing, list and a case page.
- Accessibility: all text in HTML, keyboard reachable case panels and list,
  visible focus, reduced-motion path.

## Left to the builder

Exact models and their construction, shader code, camera paths, the slot
layout on each island, sound sources (CC0), file and module layout, the
content file format details, and the generator choice (extend or replace
`build.mjs`).

## Addendum 2026-11-22: decisions taken while building the overview

- **Light:** night for the whole world (chosen from twelve baked variants). The
  "Time of day" row in the island table is superseded; each island keeps its
  own palette and its own lights.
- **Island styles as built:** Games — voxel blocks; AI in business · Kness —
  a night topographic model / digital twin (contour terraces, teal lines, a
  scan ring), no cubes; Systems — a motherboard on hexagonal basalt columns.
- **Order of the island interiors:** Kness first (its projects are the
  strongest in the portfolio), Systems second, Games last. This replaces
  stage 2's "Games first".
- **Kness interior, approved design:** entering the island loads its own scene
  on demand. A guided tour, not free movement: four headline districts round
  the AI core joined by a glowing path; secondary projects as smaller objects
  along it; the fox guide runs to whichever stop is chosen; clicking an
  object (or Next / Back) glides the camera there and opens the project's case
  panel (recruiter summary, numbers, role, stack, media); "Back to the
  islands" returns to the overview. Districts:
  1. AI-agent platform and the corporate AI chat (≈600 users) — the AI core;
  2. team planning instead of Jira, integrated with the corporate ERP (50
     people, 4 departments) — an operations centre with a live task board and
     the ERP bridge with wagons;
  3. power-line calculations and the AutoCAD plugin (15 engineers / ≈10
     designers) — a line of pylons and a holographic drafting table where the
     route profile draws itself;
  4. calculation-volume generator (4 h → 2 min) — a machine that turns a
     stack of papers into a finished document.
- Case-panel texts for work projects are written from the owner's answers,
  anonymised (only Kness Group is named), and shown to the owner in one batch
  before they are committed.

## Addendum 2026-11-22 (later): the Kness interior, redesigned after the owner's review

The first interior (the topo model at street level) was rejected: "the visuals
are terrible, the fox is the worst". The owner's direction:

- Clicking the island: about 1.5 s, then a beautiful transition into the
  island's own world (it need not reuse the overview's textures).
- Every project is a recognisable little scene about itself: the company bot is
  a robot answering messages, the anchor-span calculator is a power line whose
  wire sags with numbers on it, and so on; the world is densely filled.
- The fox is stylised (chibi / Funko-Pop proportions), animated, **flies by
  magic** (glows and levitates, sparkles), and at every project interacts with
  that project's 3D model.
- Builder's calls: ten diorama districts round a central plaza; the camera and
  the fox fly between them; the case panel stays; the transition is a camera
  dive plus a radial "magic" iris over the screen.
