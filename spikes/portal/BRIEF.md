# Portal: «Усі проєкти» — shared brief for the three variants

## ROUND 2 — the owner's review (overrides anything below that conflicts)
He looked at round 1 live. His verdict: the styles of A «Лапідарій» and B «Кузня» are cool — rework both HEAVILY;
C «Верстат Норн» didn't land (the idea was fine) — replaced by a radically new approach. His four rules:
1. **No mythology in the text.** Tech leads and HR read this, not myth fans. The STYLE stays Norse (materials, light,
   ornament, carved type); every visible word is plain. Remove realm names (Ванагейм…), «Дар / Кування / Вада»,
   «Урд / Верданді / Скульд», «руни рішень», «скарб», kennings, any myth prose. Groups are «Робота в Kness Group»,
   «Системи й інструменти», «Ігри, моди й творчість». Runes only as small aria-hidden ornament, never as labels.
2. **Obvious where to click, and it must hold ~40 projects.** Use `spikes/portal/data/index.uk.json` (all ~40
   projects: id, title, line, group, kind, tier S/A/B/C, rank, year, status, role, proof, stack, links, detail, brief).
   The 5 with `detail: true` have full write-ups in `projects.uk.json` (its group ids work-ai/systems/games map to
   work/systems/games). Every clickable thing must look clickable (clear hover, cursor change, an explicit «Відкрити»
   or arrow where needed). Search by name and filter by technology are expected at 40 items. A project without a
   full write-up opens a short card (line + brief + stack + proof + links), marked plainly as a short description.
3. **A custom cursor that fits the variant's style, and interaction that comes from it** (light, heat, a lens…). The
   cursor must clearly change over clickable things. Touch devices keep native behaviour.
4. **Most important first, then deeper.** Overview: the strongest projects (tier S, by rank) prominent at the top, then
   the full list. Inside a project: layer 1 (first screen) = what it is, my role, period/status, 3–4 headline numbers,
   key stack, links, main media/demo; layer 2 = problem → solution → how it works → architecture; layer 3 = hard
   problems, decisions/trade-offs, all numbers, AI use, what's next. The reader can stop at any layer.
Critics will check these four rules first.

# Round 1 brief

## The page
The owner, Dmytro Chekaliuk (developer: AI agents and engineering tools at Kness Group; in his own time hard
systems work, games and mods), has a portfolio whose main page is a scroll-driven film through our own snowy Norse
world: `spikes/film/` (look at `spikes/film/index.html`, `spikes/film/css/film.css`, the station stills in
`spikes/film/stations/*.jpg`, and `docs/TEXT-MOTION.md` for the motion language). Its station «Портал» has the button
«Увійти в портал → Усі проєкти». This page is where it leads: **the full library of his projects**, a separate web page
with no pre-rendered 3D. It must feel of the same family (Norse, cold world, warm touch) yet stand on its own.

Readers: **tech leads first** — they open a project and read it to the end: what, why, how it works, architecture,
stack with reasons, the hard problems, trade-offs, numbers. Recruiters second — they skim in seconds: title, role,
company, period, one proof.

The owner's words: it must look **incredible, technological, unusual, something nobody has seen yet**, and still give
enough information about everything (what was used and how, stacks, technologies). Photos/videos for most projects
come later, so the design must be stunning **without images** (two of the five projects have none at all).

## What the owner liked and rejected before (read this)
- Rejected (four rounds): big kinetic letters that fight the picture; glass cards; "a programmer's site" look;
  generic dark-mode portfolio; anything templated. He said «не подобається нічого… стиль не гарний» more than once.
- Liked: the film page itself — the rendered world, carved Cormorant titles, letters that burn like paper under a fire
  cursor («Іскра», `spikes/film/js/cursors.js`), cold palette with gold/ember only on touch; the interaction level of
  s1spa.dev (one coherent world, everything reacts, nothing feels like a template).
- His rule: Midgard is the visual theme; **the text is about him and his work**, never fantasy prose. Runes and myth
  names are ornament and structure; every meaning is also in plain words.

## Inputs
- Content: `spikes/portal/data/projects.uk.json` (5 projects, rich fields; see `data/README.md`). Use it as the
  single source; fetch it at runtime (`../data/projects.uk.json`). **Show every field of every project somewhere**
  (problem, solution, how, architecture, stack with "why", deep, decisions, numbers, ai, result, next, links, media).
  Never invent facts or numbers. Illustrative values inside a demo must be labelled as such.
- Media: `spikes/portal/media/<id>/` (webp images, short mp4 clips with `.poster.webp`). Videos: muted, playsinline,
  poster always set (headless screenshots can't play H.264, so the poster is what they show). The NFS screenshots have
  a red "WebGPU" error box in their right half — crop/frame to the left part (object-position / clip) or avoid.
- Research (read both, they are the reason this round exists): `spikes/portal/research/web-frontier.md` and
  `spikes/portal/research/concept-and-content.md` (section C3 = the recommended per-project structure; A17/section on
  God of War = what to avoid).

## Hard rules
- Location: your variant lives in `spikes/portal/<a|b|c>/` — `index.html` + your own css/js files. Do not touch
  other folders except reading. No build step: static HTML, CSS, ES modules.
- Libraries only from `https://cdnjs.cloudflare.com/ajax/libs/...` or `https://cdn.jsdelivr.net/npm/<pkg>@<exact
  version>/...` with an exact pinned version (the page will be published where every other host is blocked).
  Google Fonts allowed. No other network requests.
- Family: fonts Cormorant (variable wght 300..700) / Alegreya SC / Onest / Noto Sans Runic (ornament only, aria-hidden);
  palette tokens from `spikes/film/css/film.css` (bone #ece6da, frost #bcd3e6, rune #8fd0ff, gold #ffc46b, ember #ff8a3d,
  bg #080b10). You may add tokens for your concept's materials. Warm colours appear on touch/attention/arrival only.
  No red as a brand colour. You may reuse the «Іскра» native cursor from `../../film/js/cursors.js` (read its API).
- Never copy God of War: no realm-travel tower/beam, no glowing tree-branch paths, no game logo shapes, no talking
  head, no squirrel, no dwarf characters, no weapon screens. Myth itself is public domain.
- Language: Ukrainian (all UI microcopy too), clean literary, no Russian or surzhyk. Keep UI strings in one small
  dictionary object so English can be added later.
- Must work at 1440×900 desktop **and** 390×844 phone; keyboard reachable; `prefers-reduced-motion` respected; long
  text readable (body ≥ 16px, line length ≤ 75ch, good contrast). GPU effects are an enhancement with a fallback;
  nothing breaks without WebGL/WebGPU.
- A small top bar: «Дмитро Чекалюк» + «← до порталу» (link `../../film/#portal`).
- Lightweight: no giant frameworks; three.js is fine if your concept needs it. No preloader screens.

## Verify before you report (mandatory)
- Screenshot tool: `spikes/portal/tools/shoot.sh spikes/portal/<v> <absolute out dir> [absolute steps.json]` (Docker
  Playwright, SwiftShader GPU — slow but real; see the step format in `tools/shoot.mjs`: scroll, wheel, hover, mouse,
  click, key, eval, wait, full, phone). It prints console errors — get them to zero.
- Look at every screenshot yourself (Read the PNG). Iterate until you would score it 8/10 against this brief.
- Keep a final set of 6–10 screenshots in `spikes/portal/<v>/shots/` (desktop overview, a project open at the top,
  deep sections, a demo/interaction state, phone overview, phone project). Write `spikes/portal/<v>/NOTES.md`: the
  concept in 5 lines, the signature interactions, techniques used, file map, known gaps.
