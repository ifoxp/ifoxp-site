# Critic, round 1 — C «Мапа»

My own run: 17 desktop + 6 phone screenshots (overview, loupe on land, loupe on a marker, row hover, search «бот», «Ще технології», Python filter, group «Ігри», wheel zoom, Kermo layers 1/2/arch/3/bottom, short card, Tab focus; phone first screen, list, project, layer 2, short card, expanded map). Console: 0 errors, 0 warnings.

## The owner's four rules
1. No myth words: **pass** (grep of html/js/css is clean; the only map word is «Пн»).
2. Obvious clicks, 40 projects, search/filter: **pass**. Rows show «Відкрити →» on hover, markers get the gold loupe with «Відкрити →», breadcrumbs, «Короткий опис» is marked plainly. It does not repeat the loom's failure: the list is plain and readable. Two weak spots: the unlabeled dots at the overview, and the «+101» drawer (see problem 3).
3. Custom cursor with its own interaction: **pass, with a caveat**. The loupe is a real idea: it magnifies the land, turns gold and snaps onto markers. It exists only over the map, though; the list and panel use the native cursor.
4. Most important first: **pass**. All 10 tier-S projects are labelled with their proof number on the overview. The panel goes layer 1 → 2 → 3.

## Scores
1. Wow / novelty: **7**. An engraved survey sheet with semantic zoom and a loupe is rare and technological. It is strongest at the overview and dead once a project is open.
2. Beauty and craft: **6**. The overview reads well. But the coastlines are thick glowing double strokes that look like neon rather than engraving. The label knockouts show as dark boxes over the islands (NFC-Console, Kermo), and the whole sheet is one dark navy with no light.
3. Family fit: **6**. The palette and type match. It reads as a nautical chart, not the luminous snowy north of the summit frame.
4. Information for tech leads: **8**. Every field is reachable, the architecture uses numbered legs, there are decisions and all the numbers, and short cards are honest.
5. Readability and usability: **6**.
6. Technical: **6**. No errors, but labels escape the frame and declutter misses obstacles. Real-GPU performance has not been measured.

**Overall: 6.5**

## The 3 biggest problems
1. **When a project opens, the map turns into a 490 px strip of anonymous terrain** while the reading panel is about 600 px. The signature dies exactly when a tech lead reads. Fix (`main.js` open state + `map.css`): collapse the list to a slim rail, and engrave the project's architecture plan (from `arch.js`, already in survey language) onto the zoomed land as a "site plan" with its neighbours labelled. Or give the panel about 760 px and the map about 330 px.
2. **Labels and type bugs.**
   - Labels spill outside the neatline and under the list: «Генератор розрахункових томів» with the Python filter on, SpaceRog, MagicPlagins and HellRunner after a zoom, «Українізація збірок Minecraft» under the +/− buttons.
   - With search on, «Хакатон…» lands on the group plate.
   - In Alegreya SC small caps, «з» looks like «3»: «3 з 17» reads «3 3 17» and «Шар 2 з 3» reads «ШАР 2 3 3».

   Fix: clip `.labels` to the neatline rectangle. Add the plates, legend, controls and cartouche to the declutter obstacles. Write the counts as «3 / 17» and «Шар 2 / 3», or set «з» in Onest lowercase (`strings.js`).
3. **«Ще технології» drops 101 chips into the list column** and pushes every project below the fold. The search placeholder is also cut off («…технолог»). Fix: make the drawer a scrollable popover (max-height about 260 px) with its own type-to-filter. Shorten the placeholder to «Назва чи технологія».

## Keep
- List ↔ map sync, the filter rewriting counts («5 з 17» — fix the glyph) and the dashed traverse joining matches.
- The loupe snapping gold with «Відкрити →» / «Наблизити: група».
- The three-layer panel with numbered architecture legs, plain words throughout, and the clearly marked «Короткий опис».

## Single change that raises the score most
Make the open-project state use the map: the project's architecture engraved as a site plan on its own patch of land, with a wider panel. That is the "never seen" moment, and right now it is empty.
