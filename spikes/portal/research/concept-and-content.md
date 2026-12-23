# "All projects" page: concept material and content structure

Research for the page that opens through the portal. Three parts: A myth and material culture as UI metaphors,
B four ways to map the owner's three project groups onto myth, C what tech leads and recruiters read,
and a recommended per-project structure. D at the end puts A–C together as candidate page concepts.

Written 2026-11-30. Sources are linked inline. Wikipedia is used for quick facts that come from the Eddas; where
sources disagree or a "fact" is really a later reading, that is said.

---

## 0. In short

- The best material is **things that hold text in layers**: runestones (a serpent band that *is* the inscription),
  Gotland picture stones (stacked panels telling one story), tablet-woven bands (threads running through every
  band), and the Eddas (verse summary + prose explanation). These map directly onto "skim layer + deep dive".
- The best mappings for the three groups: **roots and wells** (depth = abstraction level), **realms by who lives
  there** (Vanaheim seers / Svartalfheim smiths / Jotunheim's game of illusions), **the smiths' contest** (every
  treasure has a flaw = the honest failure story), **the three Norns** (past / present / future).
- Tech leads read for **decisions, trade-offs, ownership, evidence that can fail, and limits**; recruiters read the
  **title, role, dates, company, one outcome** in the first few seconds. One page can carry both if every project
  has a fixed "90-second" head and a "10-minute" body.
- Avoid the God of War trademarks of *presentation*: the talking head guide, the realm-travel tower, the Yggdrasil
  branch path, painted wooden triptychs, three-rune puzzle chests, glowing ravens, a squirrel character, the
  game's logo shapes. The myths themselves are public domain; the game's staging of them is not ours.

---

## A. Norse cosmology and material culture → UI language

Each entry: what the sources say (short), then what it can become on a page that lists projects, then risk notes.

### A1. The nine realms

The realms hang on or around Yggdrasil; the lists of nine differ between sources and scholars do not agree on a
single canonical set or layout ([World History Encyclopedia](https://www.worldhistory.org/article/1305/nine-realms-of-norse-cosmology/),
[Wikipedia: Norse cosmology](https://en.wikipedia.org/wiki/Norse_cosmology)). That uncertainty is useful: we are
free to choose our own nine, or only three.

| Realm | Character in the sources | Visual language for us | What it could hold |
|---|---|---|---|
| **Asgard** | Home of the Æsir, joined to Midgard by Bifröst ([WHE](https://www.worldhistory.org/article/1305/nine-realms-of-norse-cosmology/)). Valhalla is here (A15). | Halls, order, assembly, law. Architecture of timber halls. | Index / "hall of all projects"; stack overview. |
| **Vanaheim** | The Vanir: fertility, wisdom, foresight; Freyja taught the Æsir the Vanir's magic (*Ynglinga saga*); little else is said about the realm itself ([Wikipedia: Vanir](https://en.wikipedia.org/wiki/Vanir)). | Fertile, green-grey, fields, harvests, seeress practice (seeing ahead). | **AI in business**: prediction, prosperity, "seeing" documents. |
| **Alfheim** | Given to Freyr as a tooth-gift (*Grímnismál* 5); light elves "fairer to look upon than the sun" (*Gylfaginning* 17) ([Wikipedia: Álfheimr](https://en.wikipedia.org/wiki/%C3%81lfheimr)). | Light, glass, high key, bloom. | Creative / art work; "light" = rendering, shaders. |
| **Midgard** | Humans; the middle. | Our existing world (snow, stone). | Where the visitor came from; the portal's other side. |
| **Jotunheim** | Giants. Home of Útgarða-Loki, whose hall tricks Thor with contests that are illusions (A-extra below). | Mountains, scale, wilderness, trickery. | **Games**: rules, illusion, play. |
| **Svartalfheim / Nidavellir** | Dark elves / dwarves; Snorri seems to merge the two ([WHE](https://www.worldhistory.org/article/1305/nine-realms-of-norse-cosmology/)). Dwarves forge the gods' treasures (A13). | Underground, forges, sparks, metal, precise mechanisms. | **Systems programming**, hardware, security. |
| **Niflheim** | Ice and mist; holds the spring Hvergelmir "from which all rivers come" ([WHE](https://www.worldhistory.org/article/1305/nine-realms-of-norse-cosmology/)). | Frost, fog, source water. Already our palette (frost #bcd3e6). | The lowest layer: kernels, binaries, the source of everything. |
| **Muspelheim** | Fire, ruled by Surtr; sparks from it meet the ice of Niflheim in Ginnungagap; later accounts say sparks became the sun, moon and stars ([Wikipedia: Muspelheim](https://en.wikipedia.org/wiki/Muspelheim)). | Ember on black; sparks that become stars. | The forge heat; "ember" #ff8a3d on touch. |
| **Helheim / Hel** | Realm of the dead; whether it is separate from Niflheim is unclear, and some scholars see Hel-as-place as partly a later idea ([WHE](https://www.worldhistory.org/article/1305/nine-realms-of-norse-cosmology/)). Reached over **Gjallarbrú**, a bridge "thatched with glittering gold", guarded by Móðguðr, road "downwards and to the north" ([Wikipedia: Gjallarbrú](https://en.wikipedia.org/wiki/Gjallarbr%C3%BA)). | Grey, quiet, archival. | **Archive of retired / dead projects** (honest graveyard, "what I'd do differently"). |

Note on the creation myth: ice (Niflheim) + fire (Muspelheim) meeting in the void (Ginnungagap) makes the world
([Wikipedia: Muspelheim](https://en.wikipedia.org/wiki/Muspelheim)). Our palette is already frost + ember. A page that
literally runs **frost by default, ember on touch** has a mythic reason, not just a style rule.

**Extra: Útgarða-Loki's games (Jotunheim).** In *Gylfaginning* Thor's party loses every contest in the giant's hall;
each contest is an illusion: Loki's eating rival is wildfire, Þjálfi's running rival is thought, the drinking horn is
joined to the ocean, the "cat" is the world serpent, the old woman who wrestles Thor is Old Age
([Wikipedia: Útgarða-Loki](https://en.wikipedia.org/wiki/%C3%9Atgar%C3%B0a-Loki)). This is the best myth for **games and
simulations**: a game is a ruleset that hides a deeper system. A games section where each project card "reveals what it
really was" (the cat → the serpent; the racing game → an RL agent's reward function) is a strong interaction.

### A2. Yggdrasil, its three roots and wells

*Gylfaginning*: three roots; under the root to the Æsir (heaven) is the holy well **Urðarbrunnr**, where the gods hold
court, riding over Bifröst every day; the Norns water the tree from it so the branches do not decay. Under the root to the
frost giants is **Mímisbrunnr**, the well of wisdom, kept by Mímir. Under the root in Niflheim is the spring
**Hvergelmir**, where Níðhöggr gnaws the root ([Wikipedia: Urðarbrunnr](https://en.wikipedia.org/wiki/Ur%C3%B0arbrunnr),
[Mímisbrunnr](https://en.wikipedia.org/wiki/M%C3%ADmisbrunnr), [Hvergelmir](https://en.wikipedia.org/wiki/Hvergelmir)).

- **Page language:** a vertical cross-section. The visitor enters at the trunk and goes *down*. Three roots = three
  groups; each root ends in a well = the group's flagship project. Depth on the page = depth in the stack
  (business AI near the surface, binaries and hardware at the bottom).
- **Interaction:** scroll is descent; the roots are the navigation (sticky, thin lines in rune blue). A well is a
  circular "reflection" frame; hovering shows the project's own image in the water (ember/gold only on touch).
- **The Norns watering the tree** = maintenance. A small "still tended / archived" mark per project (last commit date).
- **Níðhöggr gnawing the root** = the security / reverse-engineering angle: the attacker at the base of the system.

### A3. The Norns

*Völuspá* 20: three maidens come from the water under the tree, Urðr, Verðandi and Skuld; they "carved on wood"
(*skáru á skíði*), set laws and chose lives. The poem does not name runes or weaving; the weaving image is a later and
popular reading ([Wikipedia: Norns](https://en.wikipedia.org/wiki/Norns), [Urðr](https://en.wikipedia.org/wiki/Ur%C3%B0r),
[WHE: Norns](https://www.worldhistory.org/Norns/)). Urðr ≈ "what has come to be / fate", Verðandi ≈ "what is happening",
Skuld ≈ "debt / what shall be" ([Wikipedia: Verðandi](https://en.wikipedia.org/wiki/Ver%C3%B0andi)).

- **Page language:** time. Three columns or three bands: what was built (Urðr), what is running now (Verðandi),
  what is being learned / next (Skuld). Skuld = "debt" is a quiet joke for tech debt in the "what I'd do differently" block.
- **Carving on wood:** a project's timeline as notches on a stave (commit cadence, milestones) — a factual, honest
  sparkline in carved form.
- Use the carving image (it is in the text); if we use weaving, frame it as our reading, not "the myth says".

### A4. Bifröst

Three colours; "built with art and skill"; the red in it is burning fire that keeps the frost and mountain giants out;
Heimdallr guards it; it will break when the sons of Muspell ride over it (*Gylfaginning*); *Grímnismál* calls it Bilröst
and says Ásbrú "burns all with flames" ([Wikipedia: Bifröst](https://en.wikipedia.org/wiki/Bifr%C3%B6st)).

- **Page language:** the transition itself (portal → page) as a short three-band light sweep, not a rainbow; in our
  palette: frost / rune blue / ember-red. It is the *entry*, not a navigation system.
- **Guarded bridge** = a filter bar: the bridge only lets certain travellers across → the stack filter that lets only
  projects with a given technology through.
- **Avoid:** a Bifröst beam that teleports you between realms from a central room is the God of War realm-travel
  mechanic. Keep Bifröst as a one-off threshold.

### A5. Huginn and Muninn, Ratatoskr, Níðhöggr

*Grímnismál* 20: Odin's ravens fly over the world each day; he fears for Huginn ("thought") and more for Muninn
("memory"). *Grímnismál* 32: the squirrel Ratatoskr runs up and down the ash carrying words between the eagle at the top
and Níðhöggr below ([Wikipedia: Huginn and Muninn](https://en.wikipedia.org/wiki/Huginn_and_Muninn),
[Ratatoskr](https://en.wikipedia.org/wiki/Ratatoskr)).

- **Huginn / Muninn** = two reading modes: *Thought* (the argument: decisions, trade-offs) and *Memory* (the record:
  dates, numbers, commits). A toggle between "story" and "facts" for the same project. Also: Muninn = the AI meeting-notes
  and research-assistant projects (memory for a company).
- **Ratatoskr** = the messenger between top and bottom: a scroll-position indicator that runs along a vertical trunk.
  **Risk:** God of War 2018 has Ratatoskr as an on-screen character. Use the idea (a marker that runs the trunk), never a
  squirrel figure.
- **Ravens risk:** GoW scatters glowing Odin's-raven collectibles. Don't hide ravens to "collect"; if ravens appear,
  as two small static marks only.

### A6. Runes and the rune poems

Elder Futhark: 24 runes in three ættir ("families") of eight; the meaning of the grouping is unknown. Rune names are
reconstructed; meanings come from later rune poems (Old English, Old Norwegian, Icelandic), which describe the Younger
Futhark / Futhorc, not the Elder set ([Wikipedia: Elder Futhark](https://en.wikipedia.org/wiki/Elder_Futhark),
[norse-mythology.org: Runes](https://norse-mythology.org/runes/)). Odin wins the runes by hanging nine nights on the
windy tree (*Hávamál* 138–139) ([Wikipedia: Hávamál](https://en.wikipedia.org/wiki/H%C3%A1vam%C3%A1l)).

- **Three ættir of eight** = a native grid: 3 groups × up to 8 projects. That is close to the real numbers (10 Kness
  projects, several systems, several games). A strict 3×8 index board is a good, quiet index.
- **Rune as project glyph:** each project gets one rune chosen by meaning (e.g. ᚱ raidō "ride/journey" for the racing
  recompiler; ᚨ ansuz "god / mouth / speech" for chat and voice AI; ᚲ kaunan "torch/ulcer" for the forge; ᛗ mannaz
  "man" for the HR/people tools). Shown in Noto Sans Runic as an ornament with the Latin name next to it. Never encode
  content only in runes.
- **Rune-poem stanza format** = the skim line. Each rune poem is a three-line gloss per rune; our per-project
  one-liner can follow that rhythm: *what it is / what it does / the cost*.
- **Odin's nine nights** = the long-hard-problem story ("nine nights on the tree" for the hardest bug). Use as a
  heading label, not imagery of hanging.

### A7. Runestones and serpent-band ornament

- **The text runs inside the serpent.** Many late Uppland stones carve the inscription in the body of a rune serpent;
  the runemaster Öpir often used a single serpent looped like an 8, and signed his name on the serpent itself
  (U 181) ([Wikipedia: Öpir](https://en.wikipedia.org/wiki/%C3%96pir), [U 1014](https://en.wikipedia.org/wiki/Uppland_Runic_Inscription_1014),
  [U 181](https://en.wikipedia.org/wiki/Uppland_Runic_Inscription_181)). About 50 signed stones plus ~50 attributed.
- **Styles** ([Science Nordic](https://www.sciencenordic.com/photo-gallery-six-styles-viking-art),
  [WHE: Viking Art](https://www.worldhistory.org/Viking_Art/), [Wikipedia: Runestone styles](https://en.wikipedia.org/wiki/Runestone_styles)):
  **Mammen** (c. 950–1000): heavy asymmetric beasts, spiral hips. **Ringerike** (c. 990–1050): dense plant tendrils,
  named after runestones north of Oslo; runestone classes Pr1–Pr2. **Urnes** (c. 1050–1125): thin, elegant, geometric
  loops of slim serpents, little foliage; Pr3–Pr5.
- **Jelling stone (DR 42):** three faces, one inscription, one great beast with a serpent, one Christ entangled in
  vines; Mammen style; called Denmark's "birth/baptismal certificate" ([National Museum of Denmark](https://en.natmus.dk/historical-knowledge/denmark/prehistoric-period-until-1050-ad/the-viking-age/the-monuments-at-jelling/the-jelling-stone),
  [Wikipedia: Jelling stones](https://en.wikipedia.org/wiki/Jelling_stones)).
- **Catalogue convention:** runic inscriptions have signa like *U 344* (U = Uppland) or *DR 42* (DR = Denmark) in the
  Scandinavian Runic-text Database (Rundata), with location, transliteration, translations, dating and style group
  ([Wikipedia: Rundata](https://en.wikipedia.org/wiki/Rundata)). Inscription pages present the text in layers:
  transliteration → Old Norse transcription → English translation (see U 1014 above).

Page language:
- **"Each project is a runestone whose serpent band is the stack."** The serpent's body carries the technologies as an
  inscription in Latin small caps (Alegreya SC) running along a looped path (SVG `textPath`); the face of the stone holds
  the title and one line. Hover warms the band from rune blue to gold, like paint on a carved groove.
- **Style as a scale of complexity**, not decoration: a small tool gets a simple Urnes single loop; a big system gets a
  dense Ringerike knot. Or the three groups get the three styles (Kness AI = clean Urnes, systems = tense Mammen beast,
  games = lush Ringerike tendrils).
- **The three faces of Jelling** = three tabs per project: inscription (facts), beast (the hard problem), figure (the
  person: role and ownership).
- **Rundata layers = reading layers.** *Translation* = plain-language summary for recruiters; *transcription* =
  architecture and decisions; *transliteration* = the raw evidence (code, commits, numbers). A real, honest reason to
  build three depths.
- **Signatures:** Öpir signed his stones; our version is a clear "carved by: me / in a team of N, I owned X" line.
  Ownership is the first thing a tech lead checks (C1).
- **Signum IDs:** projects get catalogue numbers in our own scheme (e.g. `KN 07`, `SY 03`, `GA 12`): scannable,
  linkable (`#KN-07`), and they read like a museum catalogue.

### A8. Gotland picture stones

Raised mostly on Gotland; Viking-age stones (c. 700–1100) carry ships with checkered sails and scenes in stacked fields;
Stora Hammars III has several horizontal panels, a ship with warriors at the bottom; Tängelgårda I has scenes read as
the cult of Odin ([Wikipedia: Picture stone](https://en.wikipedia.org/wiki/Picture_stone),
[Stora Hammars stones](https://en.wikipedia.org/wiki/Stora_Hammars_stones),
[Tängelgårda stones](https://en.wikipedia.org/wiki/T%C3%A4ngelg%C3%A5rda_stone)).

- **Page language:** the keyhole-shaped stone with **stacked horizontal panels** is a natural long-scroll case study:
  panel 1 problem, panel 2 architecture, panel 3 the fight (hardest bug), bottom panel the ship = what shipped.
  Each panel is a frame with a single relief-style diagram (line drawing, one colour, low relief by CSS shadows).
- **Risk:** God of War's Jötnar shrines are *painted wooden triptychs* that tell giant lore. Keep ours as **carved stone,
  stacked vertically, uncoloured line relief**. No hinged panels, no painted figures, no three-part triptych.

### A9. Tablet weaving and Viking textiles

Tablet-woven bands with brocade (a supplementary weft, often silver or gold thread) are among the richest Viking finds;
Birka has the largest cache of brocaded bands, Oseberg the most important textile find, with 48 tablet-woven bands
sorted by technique; patterns are formed by turning cards and raising warp threads
([Wikipedia: Birka textiles](https://en.wikipedia.org/wiki/The_Birka_textiles),
[EXARC: Oseberg band](https://exarc.net/ark:/88735/10649), [UiO on Oseberg silk](https://www.uio.no/english/research/research-news/apollon/articles/2013/vikings.html)).
*Darraðarljóð* (in *Njáls saga* ch. 157): twelve valkyries weave the outcome of the battle of Clontarf on a grim loom
([Wikipedia: Darraðarljóð](https://en.wikipedia.org/wiki/Darra%C3%B0arlj%C3%B3%C3%B0)) — useful as precedent for "weaving decides
fate", but its imagery (entrails, heads as weights) is not for us.

- **"A loom where each project is a woven band; threads = technologies."** The warp runs the full height of the page:
  one vertical thread per technology (Rust, TypeScript, Python, C, WebAssembly, LLM APIs…). Each project is a horizontal
  band; where it uses a technology, the thread comes to the surface as a brocade float. Gold/silver brocade appears only
  under the pointer (our "warmth only on touch").
- **Interaction:** click a thread → every band that uses it lights up and the rest go matte. That is a stack filter that
  *shows* how skills connect across the three groups — the thing a list cannot show. Click a band → it unrolls into the
  case study.
- **Card turning** = the band's pattern changes as you scroll (CSS scroll-driven animation shifting a repeating SVG
  pattern), cheap and on-brand with the "CSS-first" rule.
- Very low God-of-War risk: the game has no textile language.

### A10. Kennings and heiti

A kenning is a two-part circumlocution (base-word + determinant) for an unstated noun ("icicle of red shields" = sword);
a heiti is a single poetic synonym; *Skáldskaparmál* catalogues them (sea = "road of fishes", "drink of whales")
([Wikipedia: Kenning](https://en.wikipedia.org/wiki/Kenning), [Heiti](https://en.wikipedia.org/wiki/Heiti),
[Skaldic Project: kennings](https://skaldic.abdn.ac.uk/m.php?p=kennings)). The famous "whale-road" is Old English
(*Beowulf*), not Old Norse.

- **Page language:** each project gets a kenning as a section title, with the plain name *right beside it*:
  "Forge of old roads — x86→WebAssembly recompiler", "Mouth of the ledger — AI agents in the ERP".
  The kenning is the poetry, the plain name is for the reader. A kenning alone would hurt recruiters and SEO.
- **Interaction:** a kenning can "resolve": on hover/focus the base-word and determinant split and the referent fades in.
  This doubles as a nice small motion moment, and it teaches the reader the device once.

### A11. The Eddas as structure

- **Poetic Edda (Codex Regius):** 11 mythological poems then 20 heroic lays, in eddic metres (fornyrðislag, málaháttr,
  ljóðaháttr) ([Wikipedia: Poetic Edda](https://en.wikipedia.org/wiki/Poetic_Edda)).
- **Prose Edda:** Prologue, *Gylfaginning* (King Gylfi asks questions, three figures answer — the whole cosmology as Q&A),
  *Skáldskaparmál* (the language of poetry), *Háttatal* (a catalogue of verse forms)
  ([Wikipedia: Prose Edda](https://en.wikipedia.org/wiki/Prose_Edda)).
- **Prosimetrum** (verse embedded in prose) is the sagas' normal form: a stanza sums up, the prose explains.

Page language:
- **Gylfaginning = a Q&A case study.** Gylfi's questions are exactly a tech lead's questions: *why this stack? what broke?
  what would you change? how do you know it works?* A project page as a series of asked-and-answered questions (with the
  questions as sticky headings) is both on-theme and the most readable format there is.
- **Verse + prose** = skim + deep: a four-line "stanza" (title, role, outcome, stack) on top, prose below.
- **Mythological poems vs heroic lays** = shipped-at-work projects (the "lays" of deeds with others) vs personal
  explorations. Or: the codex order as a reading order.

### A12. Navigation: sunstone and sun compass

Sagas mention a *sólarsteinn* used to find the hidden sun; Iceland spar works as a polariser and 2011 experiments located
the sun within a few degrees in overcast skies, but no Viking-age sunstone has been found (the Alderney crystal is
16th-century); the Uunartoq disc (Greenland, found 1948) is read by many as a sun compass, though disputed
([Wikipedia: Sunstone](https://en.wikipedia.org/wiki/Sunstone_(medieval)), [Royal Society 2011](https://royalsociety.org/news/2011/mysteries-of-the-viking-sunstone/),
[Wikipedia: Uunartoq disc](https://en.wikipedia.org/wiki/Uunartoq_disc)).

- **Page language:** a **bearing dial** as the filter/sort control: a circular dial with the three groups as directions
  and technologies as bearing marks; rotating it sorts the list. A polariser effect (two crossed layers; rotate one to
  reveal a hidden image) is a lovely, cheap CSS trick for revealing a project's diagram "through the stone".
- Keep claims honest if we label anything: "said in the sagas", not "how Vikings navigated".

### A13. The dwarves' treasures

*Skáldskaparmál*: after Loki crops Sif's hair, the sons of Ívaldi make her golden hair, Odin's spear **Gungnir** and
Freyr's folding ship **Skíðblaðnir**; Loki bets the brothers Brokkr and Sindri (Eitri) can't do better; they make the
boar **Gullinbursti**, the ring **Draupnir** and the hammer **Mjölnir**; Loki as a gadfly bites Brokkr, the bellows
stop for a moment, and Mjölnir's handle comes out short; the gods still judge Mjölnir the best
([Wikipedia: Sindri](https://en.wikipedia.org/wiki/Sindri_(mythology)), [Eitri](https://en.wikipedia.org/wiki/Eitri),
[Sons of Ívaldi](https://en.wikipedia.org/wiki/%C3%8Dvaldi)). Each treasure has a known property: Gungnir never misses,
Skíðblaðnir always has fair wind and folds into a pouch, Draupnir drips eight equal rings every ninth night, Mjölnir
returns to the hand, Gullinbursti glows in the dark.

- **Page language:** a **judging of treasures**. Each project is presented as a forged object with three fields:
  *its gift* (what it does), *its making* (how), *its flaw* (the gadfly: what went wrong, what's short). The flaw is
  mandatory — which is exactly the failure story tech leads trust most (C1). This myth gives us a reason to always
  show it.
- Property metaphors that fit real projects: Draupnir (self-replicating output) = a recompiler / code generator /
  calculator generator; Skíðblaðnir (huge ship that folds into a pouch) = a whole PC game in a browser tab or a
  meshopt-compressed scene; Mjölnir (always returns) = the remote-control app that always reconnects; Gungnir (never
  misses) = a precise document checker; Gullinbursti (lights the dark) = a research assistant.
- **Risk:** God of War makes Brok and Sindri characters and Mjölnir/Leviathan-axe weapons central. Use the *treasures as
  objects in a catalogue*, never dwarf characters, never a weapon-upgrade screen look.

### A14. Mímir: the well and the head

Odin pledged an eye at Mímisbrunnr to drink wisdom (*Völuspá*); in *Ynglinga saga* the Vanir behead Mímir and Odin
embalms the head with herbs and charms so it speaks and tells him secrets
([Wikipedia: Mímir](https://en.wikipedia.org/wiki/M%C3%ADmir), [Britannica: Mimir](https://www.britannica.com/topic/Mimir)).

- **As metaphor** the head that answers questions is perfect for LLM work (retrieval, a "counsellor" model), and the
  **eye pledged for wisdom** is a fine image for "cost paid for knowledge" (tokens, latency, privacy trade-off).
- **High risk:** Mímir as a talking head companion is God of War's most recognisable invention (he narrates, sits on the
  hero's belt). **Do not** put a head, a talking guide or a narrator persona on the page. If used at all: the *well*
  (Mímisbrunnr), and the pledged eye as an abstract circle in the water.

### A15. Valhalla

*Grímnismál*: spear-shafts for rafters, a roof of shields, mail coats on the benches (st. 9); a wolf before the west door,
an eagle above (st. 10); 540 doors, 800 warriors through each (st. 23)
([Wikipedia: Valhalla](https://en.wikipedia.org/wiki/Valhalla)).

- **Page language:** a **hall with many doors** = an index of all projects as doorways in a long hall; shields on the
  roof = a grid of round "shield" thumbnails, each painted with the project's glyph. 540 × 800 is an amusing scale
  reference for any "big numbers" panel.
- Use sparingly: Valhalla carries "warriors / death in battle" connotations; God of War Ragnarök also has a Valhalla
  mode. Better as one view (the index) than as the whole page.

### A16. Public-domain and original reference material

- Eddic and saga texts in old translations (Bellows 1923, Brodeur 1916 Prose Edda) are public domain; the
  [Skaldic Project](https://skaldic.abdn.ac.uk/) and Rundata are the scholarly catalogues.
- **Yggdrasil in AM 738 4to** (Icelandic manuscript, 1680) — the classic tree with animals; see the University of
  Victoria's catalogue [myndir.uvic.ca](https://myndir.uvic.ca/AM738-043r-01.html). Old illustrations (W. G. Collingwood
  1908, Lorenz Frølich) are PD by age.
- Runestones and picture stones: photographs from Swedish/Danish heritage bodies are often openly licensed (check each);
  better: **draw our own** serpent paths from the real loop logic (8-loop, head and tail interlaced) as SVG.
- Fonts already chosen: Noto Sans Runic (OFL) is fine for ornament.

### A17. God of War: what to avoid (presentation, not myth)

| Avoid | Why it reads as GoW | Our alternative |
|---|---|---|
| A talking severed head guide / narrator | Mimir is GoW's companion character | No characters at all; the well, not the head |
| Central rotating tower / temple room that sends you to realms by a light beam | GoW 2018 Realm Travel Room in Týr's Temple ([fandom](https://godofwar.fandom.com/wiki/T%C3%BDr%27s_Temple)) | Bifröst only as one entry threshold; navigation is plain scroll + index |
| Walking along a glowing Yggdrasil branch between realms; cloth map of the tree with realms on branches | GoW Ragnarök Mystic Gateways and its cloth map ([GamingBolt](https://gamingbolt.com/god-of-war-ragnarok-jotnar-editions-cloth-map-showcases-all-9-realms-teases-surtr)) | Tree in cross-section (roots, wells) or no tree at all |
| Painted wooden triptychs that unfold a giant's story | GoW Jötnar shrines ([Prima](https://primagames.com/tips/god-war-all-jotnar-shrine-locations)) | Carved stone panels stacked vertically, no colour |
| Puzzle chests with three rune locks; collectible glowing ravens; "lore markers" to collect | GoW collectible loops | No collectibles or gamified hunting; content is plain to find |
| Dwarf smith characters, weapon upgrade screens, glowing axe/blades | Brok, Sindri, Leviathan Axe | Treasures as catalogue objects |
| A squirrel character | GoW 2018 Ratatoskr | A plain marker running along a line |
| Omega symbol, the GoW logo's serpent ring with a rune in the middle, red facial tattoo stripe | Brand marks | Our own sigil from the portal door |
| The "Lake of Nine" world-serpent-in-a-lake composition | GoW's signature vista | Not needed |

---

## B. Mapping the three project groups (4 ways)

Groups: **(1) AI in business** at Kness Group (10 project texts: ERP agents, company bot, AI chat platform, meeting
notes, research assistant, price search, calc generator, team planning, power-line tools, youth hackathon);
**(2) systems / security / reverse-engineering** (x86→WebAssembly recompiler for 2000s racing games, Rust encrypted
PC remote with Noise + QUIC, hardware tools); **(3) games, mods, creative** (Minecraft magic mod with 112 spells, game
jams, RL driving agent).

### B1. "Under the roots": the three wells (depth = abstraction level)

| Group | Well | Rationale |
|---|---|---|
| AI in business | **Urðarbrunnr** (the gods' court, where the Norns tend the tree) | Closest to the people and the institution; daily use; "tending" = maintained production services. The court = the company. |
| Games & creative | **Mímisbrunnr** (wisdom, paid for with an eye) | Learning by playing; the RL agent literally pays (reward) to learn; the mod's 112 spells are a body of lore. |
| Systems | **Hvergelmir** in Niflheim, with Níðhöggr at the root | The source all rivers come from = binaries, CPU, protocols; Níðhöggr gnawing = attacker / reverser at the base. |

- Strength: one diagram (tree cross-section) explains the whole portfolio; vertical scroll = going deeper in the stack.
- Weakness: puts AI "on top" of games, which might read as a ranking. Alternative: swap AI to Mímisbrunnr (wisdom,
  the head that answers = LLMs) and games to Urðarbrunnr (fate, stories).

### B2. "Who lives there": three realms by their inhabitants

| Group | Realm | Rationale |
|---|---|---|
| AI in business | **Vanaheim** | The Vanir: fertility, prosperity, foresight. Business AI is about yield and seeing ahead (reports, forecasts, document checks). Also the only realm the sources leave almost blank — room to be ours. |
| Systems | **Svartalfheim / Nidavellir** | The smiths who forge the gods' treasures under the mountain: precision, hidden mechanisms, metal. |
| Games & creative | **Jotunheim**, Útgarða-Loki's hall | Every contest is an illusion over a real system: a game hides its rules. Giants = scale, wildness, play. |

- Strength: three strongly different moods (green-grey fields / black-and-ember underground / white mountain scale) in
  one coherent palette; the realm *is* the section, so it's easy to skim.
- Each realm gets one "native" device: Vanaheim — seeress reading (documents read and answered), Svartalfheim — the
  forge ledger (treasures with gift/making/flaw), Jotunheim — the reveal ("the cat was the serpent").

### B3. "The smiths' contest": objects, not places

The whole page is the judging in *Skáldskaparmál*: projects are laid before the judges as treasures. Groups = three
forges/makers:

| Group | Treasure family | Rationale |
|---|---|---|
| AI in business | **Gungnir** (never misses) + **Gullinbursti** (lights the dark) | Tools that must be precise and that illuminate information. |
| Systems | **Mjölnir** (always returns) + **Draupnir** (drips copies) | Returning connection (remote app), self-replicating translation (recompiler). |
| Games & creative | **Skíðblaðnir** (a ship that folds into a pouch) + **Sif's golden hair** (living gold that grows) | Whole worlds packed small; a mod that keeps growing (112 spells). |

- Strength: every entry has a mandatory **flaw** (the short handle) → honest failure stories become the theme's
  signature. Tech leads value exactly this.
- Weakness: object-catalogue look risks a "loot screen" feel; keep it museum-like (labels, plinths, catalogue numbers).

### B4. "The three Norns": time

| Group | Norn | Rationale |
|---|---|---|
| Systems | **Urðr** — what has come to be | The recompiler brings 2000s games back; reverse engineering reads the past. |
| AI in business | **Verðandi** — what is happening | Production AI running at the company now. |
| Games & creative | **Skuld** — what shall be / debt | Learning, experiments, the RL agent that learns to drive; "debt" = what is still owed (honest limits). |

- Strength: gives the page a timeline axis and a natural "current focus" marker (Verðandi in the middle, brightest).
- Weakness: forces each group into one tense; some games are old, some AI is experimental. Works best as a *lens*
  (a toggle that re-sorts by tense) rather than the main structure.

**Recommendation:** B2 (realms by inhabitants) as the structural spine for a realms-themed variant; B3's
"gift / making / flaw" as the content device inside *any* variant; B1 for a vertical, single-diagram variant.

---

## C. What tech leads and recruiters actually read

### C1. Findings

1. **Portfolios are a late tie-breaker, read fast.** For senior roles, outcomes are driven by track record and
   referrals; the portfolio is a tie-breaker, skimmed in under ~30 s for "a reason to keep going, and a reason to bail";
   managers often check GitHub first to confirm the CV is real ([standout.work](https://standout.work/blog/portfolio-for-senior-software-engineers)).
   Consequence: the head of every project must answer "is this real, is it theirs, is it hard" in seconds.
2. **Ownership.** Reviewers want to tell what the author built vs adapted vs reused, and work credited that the repo
   doesn't show is a red flag ([samuelfaj.com](https://www.samuelfaj.com/en/blog/evaluate-software-engineer-portfolio-evidence/));
   a staff-level case study should say what you owned and what you were explicitly not accountable for
   ([Interview Copilot](https://interviewcopilot.co/blog/staff-engineer-technical-portfolio-2026)).
   The Kness texts already do this ("the platform frame was built by colleagues; here — my own parts") — keep it.
3. **Decisions and rejected alternatives.** Each choice should connect to a risk, constraint or rejected alternative; a
   list of tools doesn't answer that ([samuelfaj.com](https://www.samuelfaj.com/en/blog/evaluate-software-engineer-portfolio-evidence/)).
   Google-style design docs treat "alternatives considered" as one of the most important sections and the design doc as
   "the place to write down the trade-offs" ([Malte Ubl, Design docs at Google](https://www.industrialempathy.com/posts/design-docs-at-google/)).
   ADRs give the micro-format: context → decision → status → consequences, listing negative consequences too
   ([Martin Fowler: ADR](https://martinfowler.com/bliki/ArchitectureDecisionRecord.html)).
4. **Evidence that could fail.** A command, test, demo or example that lets a reader challenge the main claim; not
   "open the link and trust it" ([samuelfaj.com](https://www.samuelfaj.com/en/blog/evaluate-software-engineer-portfolio-evidence/)).
5. **Baseline → result, with the measurement stated.** Baseline, measurement window and result explicit; mark which
   numbers are estimates; date the case study ([Interview Copilot](https://interviewcopilot.co/blog/staff-engineer-technical-portfolio-2026)).
   Julia Evans' brag-document advice applies: make the work sound "only as good as it is"
   ([jvns.ca](https://jvns.ca/blog/brag-documents/)).
6. **Failure and limits.** A post-mortem of what broke and "what I'd do differently" are repeatedly named as the
   strongest maturity signals ([Dev Weekends case-study guide](https://resources.devweekends.com/case-studies/guide),
   [DEV checklist](https://dev.to/_d7eb1c1703182e3ce1782/developer-portfolio-checklist-20-things-hiring-managers-look-for-388p));
   separate *not implemented*, *not verified*, *out of scope* ([samuelfaj.com](https://www.samuelfaj.com/en/blog/evaluate-software-engineer-portfolio-evidence/)).
7. **Depth over count.** 3–5 strong documented projects beat many weak ones; every entry needs at least one concrete
   detail (scale, performance, a real decision) ([DEV checklist](https://dev.to/_d7eb1c1703182e3ce1782/developer-portfolio-checklist-20-things-hiring-managers-look-for-388p)).
   Over-designed sites where visitors can't find the work are a named failure mode
   ([NortheasternISE](https://northeasternise.substack.com/p/hiring-managers-look-at-three-things)).
   → For us: the theme must never hide the list; the index of all projects must be readable as plain text.
8. **Three lengths.** A good case study supports a 90-second, a 10-minute and a 30-minute version
   ([Interview Copilot](https://interviewcopilot.co/blog/staff-engineer-technical-portfolio-2026)). This is our layer model.
9. **Recruiters.** Resume eye-tracking: ~7.4 s initial screen; ~80 % of gaze on name, titles, companies, dates,
   education; clear sections and headings win ([TheLadders 2018 study PDF](https://www.bu.edu/com/files/2018/10/TheLadders-EyeTracking-StudyC2.pdf)).
   No portfolio-specific eye-tracking study exists; transferring this is an inference. HN hiring managers: some read
   code deeply, others "simply won't have the time and are looking to get a good overview"; a clear README per project
   ([Ask HN](https://news.ycombinator.com/item?id=23780236)).
10. **NDA work.** When code can't be shown, publish architecture explainers, teardowns and decision retrospectives
    ([standout.work](https://standout.work/blog/portfolio-for-senior-software-engineers)) — exactly the Kness case.

### C2. Engineering write-ups worth studying (for form, not theme)

- **Tailscale, "How NAT traversal works"** — explains a hard networking problem from first principles with simple
  diagrams; ideal model for the Noise + QUIC remote app write-up ([tailscale.com](https://tailscale.com/blog/how-nat-traversal-works/)).
- **Figma, "WebAssembly cut Figma's load time by 3x"** (Evan Wallace, 2017) — one claim, one number, the browser bugs
  hit along the way; model for the recompiler's performance section ([figma.com](https://www.figma.com/blog/webassembly-cut-figmas-load-time-by-3x/)).
- **N64Recomp README / wiki** — how a static recompiler is explained to the public: split binary into functions, literal
  instruction-to-C translation, delay slots, indirect jumps via runtime lookup ([GitHub](https://github.com/N64Recomp/N64Recomp),
  [Hackaday](https://hackaday.com/2024/05/21/static-recompilation-brings-new-life-to-n64-games)). Closest public peer to
  the x86→Wasm project; the case study should position against it (static vs dynamic, what differs on x86).
- **Fabien Sanglard** — code reviews and *Game Engine Black Book* (Wolfenstein 3D, Doom): hardware-first explanation of
  old game engines, hand-drawn diagrams ([fabiensanglard.net](https://fabiensanglard.net/)). Perfect tone for "running
  2000s racing games in the browser".
- **Bartosz Ciechanowski** — long interactive explanations with live diagrams ([ciechanow.ski](https://ciechanow.ski/)).
  Model for one interactive figure per flagship (e.g. step through one x86 instruction becoming Wasm).
- **Factorio Friday Facts** — a decade of weekly dev posts mixing deep technical posts with game design
  ([factorio.com/blog](https://factorio.com/blog/)). Model for the Minecraft mod and RL agent write-ups.

### C3. Recommended per-project structure

Built on the existing content schema (`title`, `summary`, `role`, `period`, `stack`, `metrics`, sections *Task / How it
works / Interesting decisions / Result*). Additions are marked **new**.

**Layer 1 — the head (above the fold, the "90-second version"; also all a recruiter needs)**

1. Catalogue ID + glyph (ornament) · **Title (plain words)** · kenning (optional, small, beside the title).
2. **One-line what-it-is** (`summary`) — subject, verb, user. No adjectives.
3. **Role line** (`role`) with **ownership** — **new** fields `team` (solo / team of N) and `owned` (one line:
   what was mine). Recruiter and tech lead both read this first.
4. **Period + status** — **new** `status`: in production / shipped / archived / experiment.
5. **One proof** — **new** `proof`: the single strongest verifiable fact (a number with its unit and context, a live
   demo, a video, a repo). Marked `≈` if estimated.
6. **Stack line** — keywords exactly as job listings spell them (ATS-friendly), each with a hover/focus "why"
   (**new** `stack_why`).
7. **Links** — Live · Code · Write-up / Video (or "internal, NDA" said plainly).
8. **One image** — a real screenshot or the architecture diagram, not a mood picture.

**Layer 2 — the case study ("10-minute version"), in this order**

1. **Problem & constraints** (`Task`) — who has the problem, why it's hard, scale; **non-goals** (one line).
2. **How it works** — one system diagram (boxes and arrows, SVG, theme-colored) + 3–6 lines walking the data flow.
3. **Decisions** (`Interesting decisions`) — 2–4 decision cards, ADR-shaped: *context → options (incl. the rejected one)
   → choice → consequence (incl. the cost)*. This is the core of the page for tech leads.
4. **The hardest problem** — **new**: one story of what broke or fought back, how it was found, how it was fixed
   (the "gadfly" / "nine nights").
5. **Code excerpt** — **new**, optional: ≤ 25 lines of the most characteristic code with 2–3 margin notes. Not for NDA
   projects (use pseudo-code or a schema instead).
6. **Result** — before / after with how it was measured and when; usage (who uses it, how often); honest if
   unmeasured.
7. **Limits & what I'd do differently** — **new**: not implemented / not verified / next; one "if I started today".
8. **How to check** — **new**: repo path, demo, test command, or "ask me to walk through it" for NDA work.

**Layer 3 — the "30-minute version"**: links out (repo, full ADRs, talk, devlog). Not on the page itself.

**Index and skim layer (for recruiters, and for everyone's first visit)**

- Top of page: a plain **"In brief" strip** — name, current role & company, years, three headline facts (e.g. "10
  AI tools in production at an energy company", "x86→Wasm recompiler", "Minecraft mod, 112 spells"), CV download,
  contact. This strip must be text, not art.
- **Index view** = a table/grid of every project: ID · title · one line · role · period · status · 3 stack keywords.
  Sortable by group and by technology. This is the single most important element for recruiters, and also how tech
  leads pick what to open.
- **Flagships first**: 3–5 projects with full Layer 2 (`tier: primary`); the rest compact (head + 3 short paragraphs).
- **Every project is deep-linkable** (`/projects#SY-01`) so the owner can send one project to one person.
- **Language toggle** (uk/en) and a **print / plain mode** (no ornament) — a recruiter pasting into notes gets clean text.
- **Accessibility**: runes and kennings are always decorative or paired with plain text; reduced-motion respected;
  every themed control has a plain fallback (thread filter = also a checkbox list).

**Copy rules that follow from C1**: verbs, not adjectives; numbers with units and windows; say "estimate" when it is;
"we" vs "I" used precisely; date each case study.

---

## D. Candidate page concepts (three radically different, plus two spares)

All share C3's content structure and the In-brief strip + index; they differ in metaphor, layout and interaction.

### D1. "The Lapidarium" — runestone catalogue (monumental, typographic)

- **Setting:** a field of carved stones in snow-light (could be Jotunheim at dusk); flat, high-contrast, almost a
  museum catalogue. Bone #ece6da stone faces on deep slate.
- **Unit:** each project = a stone. Face: ID (Rundata-style signum `SY 01`), glyph rune, title, one line, signature
  ("carved by: Dmytro, solo"). The serpent band loops around the face with the stack as its inscription (SVG
  `textPath`), rune blue at rest, gold on hover.
- **Depth:** the three Rundata layers as three tabs — *Translation* (plain summary, recruiter), *Transcription*
  (architecture + decisions), *Transliteration* (code excerpt, numbers, links). Groups = three ornament styles
  (Urnes / Mammen / Ringerike).
- **Case study page:** a Gotland picture-stone layout — stacked carved panels (problem → design → hardest problem →
  shipped).
- **Why it's strong:** the most "carved serpent band" identity, ties straight to the main page's rune stones; the
  layered-reading idea is genuinely native to how runic inscriptions are published.
- **Risk:** stone UI can feel heavy; keep stones as flat line drawings, text large.

### D2. "The Loom" — threads of the stack (systemic, connective)

- **Setting:** a weaving hall (Vanaheim's soft light, frost-grey linen); horizontal bands on a vertical warp.
- **Unit:** each project = a woven band with its own small pattern; technologies = warp threads running the full page
  height. Brocade floats show where a project uses a technology; metal-thread gold appears only on hover.
- **Interaction:** click a thread → every band using it lights up (filter by tech, shown as a picture of the whole
  skill graph); click a band → it unrolls into the case study. Pattern shifts with scroll (CSS scroll-driven).
- **Why it's strong:** it *shows* what a list can't: Rust, TypeScript, LLMs, C running through AI, systems and games at
  once — the "one engineer, three worlds" story. Almost zero God-of-War overlap.
- **Risk:** the matrix (projects × technologies) must stay legible on phones → collapse to a band list with thread chips.

### D3. "Under the Roots" — vertical descent (spatial, single diagram)

- **Setting:** from the portal you drop beneath Midgard into a cross-section of the tree: roots in rune-blue line work,
  three wells glowing at the bottom of three roots (B1).
- **Unit:** projects sit along each root as knots/stones; the well at the end of a root is the group's flagship.
  Depth on the page = depth in the stack. A thin marker runs the trunk as the scroll indicator.
- **Case study page:** the well as a circular frame; the project's diagram "reflected" in water.
- **Why it's strong:** continuous with the scroll-film of the main page (still a descent, but 2D and fast); one picture
  explains the whole portfolio.
- **Risk:** closest of the three to God of War's tree imagery — keep it a roots-and-wells *cross-section*, no branches,
  no glowing path, no realms hanging on boughs.

### Spare D4. "The Codex" — the Edda as a book (most readable)

- Vellum page, rubricated initials, two columns; each project a "poem": a four-line verse head (title / role /
  outcome / stack) then prose. Case studies in *Gylfaginning* Q&A form: the visitor's questions as headings.
  Kennings resolve on hover. Best for long reading; least spectacular.

### Spare D5. "The Judging of Treasures" — the smiths' contest (object catalogue)

- Black-and-ember forge ledger; each project a treasure on a plinth with *gift / making / flaw*. Groups by maker (B3).
  Strong honesty device; risk of a "loot screen" feel.

---

## E. Open questions for the owner

1. Should the realms be named on the page (Vanaheim / Svartalfheim / Jotunheim) or only felt through mood? Naming
   helps the theme, hurts nothing for recruiters if the plain group names sit next to them.
2. Which 3–5 projects are flagships with full case studies? (Likely: x86→Wasm recompiler, Rust remote, ERP agents,
   Minecraft mod, RL driving agent.)
3. Which numbers are allowed for Kness projects (NDA)? Without numbers, use usage facts (departments, daily use).
