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
