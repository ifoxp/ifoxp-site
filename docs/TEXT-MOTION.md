# Text motion spec: «Жива типографіка» for the Midgard film

Written 2026-11-29. Scope: all text on the film page (`spikes/site/`): the left glass panel, summit minimap markers,
buttons, links, and hotspots over places in the frame. Our own world in the spirit of God of War (2018) / Ragnarök:
never the game's logo, omega, realm sigils, menu frames, fonts or textures.

**The one hard rule: motion never moves other text.** Animate only `transform`, `opacity`, `filter`, `clip-path`,
`mask`, colours/backgrounds, `text-shadow`, `-webkit-text-stroke`, and pseudo-elements or overlays. Never animate
width, height, margin, padding, font-size, letter-spacing, line-height, or `font-weight`/`font-variation-settings` on
text in flow (a weight change alters advance widths and reflows the line). Anything that appears (labels, toasts,
sparks) has its space reserved up front or lives in an absolutely positioned layer.
QA: `PerformanceObserver({type: 'layout-shift'})` must log 0 while hovering and scrolling every station.

## 1. Principles: what makes GoW feel like GoW, and how we translate it

The games barely animate their text: titles and lore simply fade in, and the UI is quiet. The feel comes from the
**world's materials and moments**. So we borrow those, and turn them into *interactions* (hover, reveal, scroll,
click) the game never had: new motion that a GoW player recognises at once.

| In the game | What it feels like | Our translation |
|---|---|---|
| Lore markers: tall stones covered in **blue runes**, powered up to be read ([TheGamer][lore]) | cold rune glow waking | idle runes breathe cold blue; they light on approach/hover (A8, §4) |
| **Atreus reads the runes** and the text goes into the Codex ([TheGamer][lore], [Journal][jrnl]); even the 2018 intro hides a runic line ([GamesRadar][runes]) | script becoming meaning | titles show as runes, then translate into Cyrillic (A2) |
| **Jötnar shrines**: three carved, painted panels telling one story ([Gamerguides][shrine]) | carved relief, story in panels | titles chiselled in (A1); cards as carved panels (A12) |
| **Leviathan Axe** frost: rime, Frost runic attacks ([PowerPyx][axe]) | cold, crisp, crackling | idle text under faint frost, exits frost over (A3, A11) |
| **Blades of Chaos** embers and fire; the dwarves' forge | heat, sparks, glow trails | warmth only under the hand: ember underline, forged numbers, sparks (A4, A5, A6, A9) |
| Gold leaf / brass on dark leather and iron (owner's `gow/` refs, menus) | precious, worn, heavy | gold-leaf sheen on numbers and card titles (A12) |
| **Bifröst** realm travel, light of the realms ([GoW wiki][bif]) | a sweep of prismatic light | far jumps between stations (A11b) |
| "Region discovered" under the compass ([Prima][prima]); one message at a time ([80.lv][80lv]) | quiet, earned discovery | one "place found" line per station (A10) |
| Mimir's tales / Atreus's journal pages | ink on parchment, spoken lore | panel paragraphs settle like ink as you scroll (A7) |

Ground rules from the studio and critics:
- **Two voices.** Ragnarök's UI uses exactly two fonts: a heavy display header face and a humanist sans for body
  ([80.lv, Zach Bohn][80lv]). We: a carved serif for titles, a calm sans for reading, runes as ornament only.
- **Readable first.** The team's post-mortem: 2018's small text was unreadable from the couch; Ragnarök added text
  scaling and a high-contrast HUD ([80lv], [PlayStation accessibility][psacc]). We: body ≥ 15px, labels ≥ 12px.
- **Stripped-down, one continuous shot.** The minimal HUD was praised, the stat-heavy menus called "nothing like the
  cinematic and stripped-down style" ([Tampere Playlab][tuni]); 2018 is one unbroken camera take ([Wikipedia][wiki]).
  We: the frame is the hero; text never pops or cuts, it carves, thaws, settles or fades.
- **Cold world, warm touch.** Snow and stone are blue-grey; the only warm light is fire. Text idles cold (bone,
  frost, rune-blue) and warms to gold/ember only where the visitor touches it. No red (the game's logo colour).

## 2. Type system

Checked against the Google Fonts metadata (2026-11-29): all ship `cyrillic` + `cyrillic-ext` (і ї є ґ), OFL.

| Role | Font | Why | Limit |
|---|---|---|---|
| Titles, numbers | **Cormorant** `wght 300..700` (variable on GF now; the handoff's "not variable" is outdated) | chiselled serifs, fine Cyrillic | never below 24px |
| Small caps: labels, markers, eyebrow, stone names | **Alegreya SC** 500/700 | inscriptional, sturdy at 12–15px | — |
| Body, cards, buttons | **Onest** `wght 400..700` | Ukrainian-designed, crisp small | — |
| Ornament only (`aria-hidden`) | **Noto Sans Runic** | Elder Futhark, public heritage | never for meaning |

Rejected: Marcellus, Cinzel (no Cyrillic); Ruslan Display (Old-Slavonic, churchy); Yeseva One (fashion didone);
Philosopher (soft sans); Forum (one weight; eyebrow fallback only).

```css
/* fonts.googleapis.com/css2?family=Cormorant:wght@300..700&family=Alegreya+SC:wght@500;700
   &family=Onest:wght@400..700&family=Noto+Sans+Runic&display=swap */
:root {
  --f-carve: "Cormorant", Georgia, serif;  --f-label: "Alegreya SC", serif;
  --f-body: "Onest", system-ui, sans-serif; --f-rune: "Noto Sans Runic", sans-serif;
  --fs-hero: clamp(44px, 6.5vw, 92px); --fs-h2: clamp(32px, 4.2vw, 54px);   /* Cormorant 650/600, caps, ls .02em */
  --fs-num: clamp(28px, 2.6vw, 36px);  /* Cormorant 700, lining tabular nums */
  --fs-label: 13px; --ls-label: .12em; --fs-body: 16px; --fs-card: 15px; --fs-small: 13.5px;
  --bone: #ece6da; --bone-dim: #b9b2a5;          /* ink */
  --frost: #bcd3e6; --frost-deep: #6f8ba3;       /* rime */
  --rune: #8fd0ff;                               /* cold rune glow (lore-marker blue, our own shade) */
  --gold: #ffc46b; --gold-deep: #b8873a; --ember: #ff8a3d; --ember-hot: #ffe2a8;   /* only on touch/arrival */
  --char: rgb(10 13 18 / .62); --edge: rgb(188 211 230 / .16);                     /* iron-dark glass, hairline */
  --lift: 0 1px 2px rgb(0 0 0 / .65), 0 0 18px rgb(0 0 0 / .35);                  /* legibility over film */
  --ease-carve: cubic-bezier(.2, .7, .1, 1); --ease-out: cubic-bezier(.25, 1, .5, 1);
  --ease-in: cubic-bezier(.5, 0, .75, 0);    --ease-breathe: cubic-bezier(.45, 0, .55, 1);
  --t-tap: 120ms; --t-hover: 280ms; --t-cool: 900ms; --t-carve: 900ms; --t-settle: 1400ms;
}
@property --heat   { syntax: "<number>"; inherits: true; initial-value: 0; }
@property --reveal { syntax: "<percentage>"; inherits: false; initial-value: 0%; }
html[lang="uk"] { text-wrap: pretty; }  h1, h2 { text-wrap: balance; }
```
Everything ≤ 15px is Onest or Alegreya SC, never Cormorant. Warm tokens appear only via `--heat` or an arrival.

## 3. Animation catalogue

Arrival: the film JS sets `html[data-at="tower"]` when the camera settles; CSS does the rest. Exit: `data-leaving`.

**A1 · Shrine carve (Різьба)** — *borrows: carved Jötnar-shrine relief, a chisel on stone.* Station arrival, the
title. A soft-edged mask sweeps left→right while a 2px ember chisel line rides the edge, then goes out.
900ms `--ease-carve`, 150ms after the panel lands; the line fades over its last 250ms.
```css
h2 { position: relative; mask: linear-gradient(90deg, #000 calc(var(--reveal) - 6%), #0000 var(--reveal)); }
[data-at] .here h2 { animation: carve var(--t-carve) var(--ease-carve) .15s both; }
@keyframes carve { from { --reveal: 0% } to { --reveal: 106% } }
h2::after { content: ""; position: absolute; inset-block: 8%; width: 2px; left: var(--reveal);
  background: var(--ember-hot); box-shadow: 0 0 12px var(--ember); }   /* absolute: zero layout */
```

**A2 · Rune reading (Прочитання рун)** — *borrows: Atreus reading a lore marker.* First arrival at a station. Each
letter stands as a rune-blue Futhark glyph (fixed Cyrillic→rune map), which dims and blurs away as the Cyrillic
letter condenses in; 45ms stagger, 500ms per letter, ≤ 1.4s total. Same for the eyebrow rune row: runes light one
by one (`clip-path` with `steps(N)`, 600ms). Split **at build time** in `build.mjs` (no runtime JS); runes are an
absolute overlay centred on each letter, so glyph widths never matter. Plays once per session per station.
```html
<h2 aria-label="Кузня систем"><span aria-hidden="true"><i style="--i:0" data-r="ᚲ">К</i><i style="--i:1" data-r="ᚢ">у</i>…</span></h2>
```
```css
h2 i { position: relative; font-style: normal; animation: letter-in .5s var(--ease-out) calc(var(--i)*45ms) both; }
h2 i::before { content: attr(data-r); position: absolute; left: 50%; translate: -50% 0; font-family: var(--f-rune);
  color: var(--rune); text-shadow: 0 0 10px var(--rune); animation: rune-out .5s var(--ease-in) calc(var(--i)*45ms) both; }
@keyframes letter-in { from { opacity: 0; filter: blur(6px); } }
@keyframes rune-out  { to { opacity: 0; filter: blur(4px); transform: scale(1.15); } }
```

**A3 · Rime and thaw (Іній)** — *borrows: frost on the Leviathan Axe; warming hands at a fire.* Hover/focus on any
interactive word (links, card titles, stone names). At rest a faint frost: a duplicate of the text in `--frost`,
masked by a noise texture. Under the cursor the rime melts and the ink warms to gold. Thaw 280ms; refreeze 900ms.
The overlay is the same text in the same box, so wrapping is identical.
```css
.thaw { position: relative; color: color-mix(in oklab, var(--bone), var(--gold) calc(var(--heat) * 100%));
  transition: --heat var(--t-cool) var(--ease-out); }
.thaw::after { content: attr(data-text); position: absolute; inset: 0; color: var(--frost); pointer-events: none;
  mask: url(frost-noise.webp) 0 0 / 180px; opacity: calc(.45 * (1 - var(--heat))); }
.thaw:is(:hover, :focus-visible) { --heat: 1; transition-duration: var(--t-hover); }
```

**A4 · Torchlight (Смолоскип)** — *borrows: Blades of Chaos firelight raking across carvings.* Pointer over a title
(`pointer: fine`). The owner's idea 1 without reflow: letters near the cursor swell and warm. Weight is faked with
`-webkit-text-stroke` (0–1.4px ≈ +150 wght) plus glow and a 2px lift; **no wght animation**. CSS-only falloff via
`:has()` on the A2 spans: hovered 1, neighbours .55, next .25; `--heat` in 240ms, out 700ms, so a wave trails.
```css
h2 i { display: inline-block; transition: --heat .7s var(--ease-out); paint-order: stroke fill;
  -webkit-text-stroke: calc(var(--heat) * 1.4px) currentColor;
  color: color-mix(in oklab, var(--bone), var(--gold) calc(var(--heat) * 100%));
  text-shadow: var(--lift), 0 0 calc(var(--heat) * 22px) rgb(255 138 61 / calc(var(--heat) * .55));
  transform: translateY(calc(var(--heat) * -2px)); }
h2 i:hover { --heat: 1; transition-duration: .24s; }
h2 i:has(+ i:hover), h2 i:hover + i { --heat: .55; }
h2 i:has(+ i + i:hover), h2 i:hover + i + i { --heat: .25; }
```

**A5 · Chain ember (Жарина)** — *borrows: the glowing trail of the Blades' chains.* Hover/focus on links and nav. An
ember line burns in under the word from the left with a hot head; on leave it burns out to the right.
In 260ms `--ease-out`, out 380ms `--ease-in`.
```css
a.ember { position: relative; text-decoration: none; }
a.ember::after { content: ""; position: absolute; inset-inline: 0; bottom: -.12em; height: 1.5px;
  background: linear-gradient(90deg, var(--ember), var(--ember-hot)); transform: scaleX(0);
  transform-origin: right; transition: transform .38s var(--ease-in); }
a.ember:is(:hover, :focus-visible)::after { transform: scaleX(1); transform-origin: left; transition-duration: .26s; }
```

**A6 · Forged number (Кування)** — *borrows: the dwarves' forge, metal pulled white-hot and cooling.* Arrival, stat
numbers (≈600, 4 год → 2 хв). No counting (digits change width and spam screen readers). The number arrives
white-hot and cools to gold: colour, glow 24px → 0, blur 3px → 0. 1400ms `--ease-out`, 120ms stagger, after A1.
```css
.num { animation: forge var(--t-settle) var(--ease-out) calc(1.05s + var(--n) * 120ms) both; }
@keyframes forge { from { color: var(--ember-hot); filter: blur(3px); text-shadow: 0 0 24px var(--ember), 0 0 4px #fff; } }
```

**A7 · Ink settle (Чорнило)** — *borrows: Atreus's journal pages, Mimir's tales.* Scrolling inside the panel.
Paragraphs and cards settle like ink soaking into parchment as they enter the scrollport: blur 5px → 0, opacity,
12px rise, a warm-sepia tint that clears to bone. Scroll-driven `view()` (Baseline since Firefox 159,
[web.dev][webdev], [WebKit][webkit]); the scroller's top/bottom 28px are a static mask fade.
```css
@supports (animation-timeline: view()) {
  .panel :is(p, .card, li) { animation: ink linear both; animation-timeline: view(); animation-range: entry 0% entry 70%; }
}
@keyframes ink { from { opacity: 0; transform: translateY(12px); filter: blur(5px) sepia(.6); } }
.panel-scroll { mask: linear-gradient(#0000, #000 28px, #000 calc(100% - 28px), #0000); }
```

**A8 · Rune marker (Мітка)** — *borrows: a lore marker powering up.* Summit minimap markers over the real places.
Idle: a rune in a thin ring breathes rune-blue (opacity .55 ↔ 1, 3.2s `--ease-breathe`, offset `--k * -0.8s` so
none pulse in sync). Hover/focus: the ring flares (scale .7 → 1, 220ms) and shifts blue → gold, the Alegreya SC
label (absolute, under the marker) unrolls from its centre, a 1px leader line draws down. 300ms in, 200ms out.
```css
.marker .label { position: absolute; top: 100%; left: 50%; translate: -50% 10px; white-space: nowrap;
  clip-path: inset(0 50%); opacity: 0; transition: clip-path .2s var(--ease-in), opacity .2s; }
.marker:is(:hover, :focus-visible) .label { clip-path: inset(0 0); opacity: 1; transition: clip-path .3s var(--ease-out), opacity .15s; }
.marker::before { transform: scale(.7); transition: transform .22s var(--ease-out); }   /* ring */
```

**A9 · Forge spark (Горн)** — *borrows: sparks off the anvil when a weapon is upgraded.* Primary buttons.
Hover: molten gradient slides through the fill (600ms), inner heat rises, 3–5 sparks (absolute
`<i aria-hidden>`) rise and fade, 700–1100ms, `pointer: fine` only. Press: `scale(.98)` 120ms. «Скопійовано»
swaps by cross-fading two labels stacked in one grid cell, so the button never resizes.
```css
.btn { display: inline-grid; position: relative; transition: background-position .6s var(--ease-out), box-shadow .3s;
  background: linear-gradient(100deg, var(--gold) 40%, var(--ember-hot) 50%, var(--gold) 60%) 0 0 / 250% 100%; }
.btn:hover { background-position: 100% 0; box-shadow: inset 0 -8px 18px rgb(255 138 61 / .45); }
.btn > span { grid-area: 1 / 1; transition: opacity .2s, transform .2s; }
.btn .spark { position: absolute; animation: rise 1s var(--ease-out) calc(var(--s) * 140ms) infinite paused; }
.btn:hover .spark { animation-play-state: running; }
```

**A10 · Place found (Знайдено)** — *borrows: "region discovered" under the compass.* First arrival per session.
Fixed top-centre line (no flow): `ᚲ · ВЕЖА-КУЗНЯ · ᚲ`, Alegreya SC 13px `--frost`. Two hairlines draw outward from
the centre (scaleX, 600ms), text fades in (400ms, 200ms delay), holds 2.4s, fades 600ms. One at a time.
```css
.found { position: fixed; top: 64px; left: 50%; translate: -50% 0; pointer-events: none; opacity: 0; }
[data-found] .found { animation: found 3.6s linear both; }
.found::before, .found::after { transform: scaleX(0); animation: rule .6s var(--ease-out) both; }
```

**A11 · Frost-over / Bifröst (Зима / Міст)** — *borrows: frost spreading from the axe; Bifröst realm travel.*
Leaving a station. **Near hop:** panel text cools and drifts up: colour → `--frost-deep`, blur 0 → 4px, opacity → 0,
`translateY(-10px)`, 450ms `--ease-in` (half the entry time). **Far jump** (the film cross-fades): a thin prismatic
band (`conic-gradient` in a `::before` over the panel) sweeps top→bottom by `clip-path` in 700ms while old text
fades out and the new title carves in (A1). Wire both with `document.startViewTransition` (the film JS already
runs): `view-transition-name: panel-title / panel-body`, keyframes on `::view-transition-old/new(...)`. View
transitions animate snapshots, so live text never moves.

**A12 · Gold leaf (Сусальне золото)** — *borrows: gold tooling on dark leather and iron.* Card numbers and card titles
are gold leaf: `background-clip: text` with a brushed gradient (`--gold-deep → --gold → --ember-hot → --gold`).
Hovering the card runs one sheen across the leaf (`background-position` 0 → 100%, 700ms `--ease-out`, once per
hover); the card's hairline border warms (`border-color`, same box). Cards read as Jötnar-shrine panels: still,
carved, one story each.
```css
.card strong { background: linear-gradient(100deg, var(--gold-deep), var(--gold) 45%, var(--ember-hot) 50%,
  var(--gold) 55%, var(--gold-deep)) 0 0 / 300% 100%; background-clip: text; color: transparent;
  transition: background-position .7s var(--ease-out); }
.card:is(:hover, :focus-within) strong { background-position: 100% 0; }
```

**Reduced motion** (`prefers-reduced-motion: reduce`): A1/A2/A6 → 200ms opacity fade; A7 off (content visible);
A4, A9 sparks and A12 sheen off; A8 breathing off (static .85); A3/A5 keep colour change, no frost noise; A10 text
without rules; A11 → 150ms cross-fade. Phones (`pointer: coarse`): no A4/A9 sparks; A3/A5 on `:active`/`:focus-visible`.

## 4. How rune stones and places say "touch me"

Borrowed from lore markers: a carved stone with cold rune glow says "read me" without any arrow. The places sit
in the right half of a pre-rendered still, so the interactive layer is HTML over the frame:
- **Hotspots** are real `<a>`/`<button>`s placed in % of the still (coords per still in a small JSON the world
  session exports from Blender), locked to the frame's `object-fit/position`. Keyboard focus = hover.
- **Idle:** one small rune on each stone breathes rune-blue (as A8), staggered. On arrival the first stone flares
  once (1.2s) to teach the gesture. No "click here".
- **Hover:** the runes go blue → gold and warm light pools on that object only, through a region-mask pass from
  the world session: `.glow[data-id] { mask: url(stones-mask-3.webp) center/cover; mix-blend-mode: screen;
  opacity: 0 → .55, 300ms }`. Its name label unrolls as in A8.
- **Two-way link with the panel, CSS only:** `body:has(.card[data-id="3"]:hover) .glow[data-id="3"] { opacity: .55 }`
  and `body:has(.hot[data-id="3"]:hover) .card[data-id="3"] { --heat: 1 }` (the card title thaws, A3).
- **Touch:** labels always shown dim; first tap focuses, second opens.
- **Sleeping stones / the portal:** `inert` until the film wakes them, so nothing invites a hover that does nothing.

## 5. Build order

1. **Tokens + fonts:** `Cormorant:wght@300..700`, add Alegreya SC, apply the size floors. Fixes small Cyrillic now.
2. **A7 Ink settle** (pure CSS, scroll-driven) + the **reduced-motion branch** for everything.
3. **A1 Shrine carve + A6 Forged number** on arrival: the cinematic first impression.
4. **A3 Rime and thaw + A5 Chain ember + A9 Forge spark + A12 Gold leaf:** every hover target alive, all CSS.
5. **A8 rune markers + §4 hotspots** with the `:has()` card↔stone link (needs coords and masks from the world
   session; ask the owner to pass the request on).
Then A2 Rune reading (build-time split), A4 Torchlight (reuses A2 spans), A10, A11 with view transitions.

[80lv]: https://80.lv/articles/a-deep-dive-into-god-of-war-ragnar-k-s-user-interface
[psacc]: https://www.playstation.com/en-gb/games/god-of-war-ragnarok/accessibility/
[tuni]: https://blogs.tuni.fi/playlab/features/menu-madness-in-god-of-war/
[wiki]: https://en.wikipedia.org/wiki/God_of_War_(2018_video_game)
[prima]: https://primagames.com/eguides/god-of-war-eguide/the-basics/user-interface
[jrnl]: https://gamerguides.com/god-of-war-2018/guide/basics/gameplay-primer/the-journal
[lore]: https://www.thegamer.com/god-of-war-where-to-find-all-lore-markers/
[shrine]: https://www.gamerguides.com/god-of-war-2018/guide/collectibles/joetnar-shrines
[runes]: https://gamesradar.com/god-of-war-has-a-secret-intro-in-ancient-runes-this-is-the-story-of-a-bear-and-a-wolf
[axe]: https://www.powerpyx.com/god-of-war-all-runic-attack-locations-runes/
[bif]: https://godofwar.fandom.com/wiki/Bifr%C3%B6st
[webdev]: https://web.dev/blog/web-platform-10-2026
[webkit]: https://www.webkit.org/blog/17101/a-guide-to-scroll-driven-animations-with-just-css/
