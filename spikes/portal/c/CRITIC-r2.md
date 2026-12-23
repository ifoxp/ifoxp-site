# Critic, round 2 — C «Мапа»

I took 30 screenshots myself: 24 desktop and 6 phone. They cover:
- the overview;
- the loupe over land in all three regions, 16 px from a marker, and on a marker;
- the needle cursor over a list row;
- «Ще технології», the Python filter and the search «бот»;
- the three groups zoomed in, and a wheel zoom into a group;
- Kermo at layers 1, 2 (with the architecture) and 3, NFS layer 1, and the Silica short card;
- the rail list open over a project;
- on the phone: the first screen, the list, the expanded map, Kermo layers 1 and 2, and the QuickStack short card.

Console: 0 errors, 0 warnings.

## The owner's two notes
1. **Magnet: fixed.** In the code the pull only starts within 24 px of a marker and moves the lens at most about 2 px (`main.js:179`). On screen the lens stays under the pointer both at 16 px from a marker and right on it. It only shrinks a little and turns gold with «Відкрити →». That is gentle now. The risk has flipped: the snap is almost invisible, but the gold ring and the tag carry the cue, so that is fine.
2. **Map readability: largely fixed.** The three regions now differ at a glance:
   - Kness is a pale lowland with a field grid, roads and a power line;
   - Systems is slate-blue with sharp ridges;
   - Games is sea-green with forest marks.

   The italic district names read as a second level under the spaced capitals of the groups. The marker shapes are clear: square for work at Kness, circle for an own project, pennant for a game jam. The labels have a real hierarchy. Two things are still weak:
   - The **tier** symbols in the legend look almost the same: «сильний» and «інший» are both a ring with a dot.
   - Kness reads foggy, as if a grey selection layer sits on it, next to the crisp Systems relief.

## The four rules
All four pass.
1. No myth words: I grepped the whole visible text and found none.
2. Obvious clicks and 40 projects: search, filter, «Відкрити →» and the «Короткий опис» label are all there.
3. Cursor: the loupe works over the map, and the compass needle elsewhere turns gold over anything clickable.
4. Most important first: tier S is labelled on the overview, and the panel goes layer 1 → 2 → 3.

## Scores
1. Wow / novelty: **7.5**. The overview is now a genuinely beautiful engraved sheet. The open-project state is still weaker.
2. Beauty and craft: **7.5**.
3. Family fit: **6.5**. It is still a dark night chart next to the bright snowy summit.
4. Information for tech leads: **8.5**.
5. Readability and usability: **7**.
6. Technical quality: **7**.

**Overall: 7.5** (round 1: 6.5)

## Remaining problems for tomorrow, in priority order
1. **The site plan is a translucent UI card on top of the map, not land.**
   - Its text is about 8 px and unreadable.
   - It is an exact duplicate of the architecture diagram in layer 2, and the two show side by side.
   - «LibreHardwareMonitor» spills out of its box, and leg 11 is hidden under the boxes.
   - No neighbours are visible around it, so the reader loses where they are.

   Fix: draw the plan into the terrain with no box and no fill: strata as contour bands, components as station symbols with one-word labels at 12 px or more. Keep 3–4 neighbour names around it. Make it interactive: hovering a station highlights the matching card in layer 2.
2. **Search is noisy.** «бот» finds 6 projects, and 3 of them only match because «робота» and «роботу» contain «бот»: Хакатон, Утиліти C++/CLI, HellRunner. Fix in `list.js` `matches()`: match at word starts, and rank title and stack matches above brief text.
3. **Sticky group headers in the list let rows bleed through** above and below. You can see it with the filter on and after scrolling. Fix: give the header an opaque background, `z-index`, and a bottom shadow.
4. **Tier symbols in the legend are not distinguishable.** Fix: separate them by size plus fill, for example S = filled, A = double ring, B = ring, C = dot.
5. **Grid references are noise.** «2026 · Г7» in every list row means nothing to a recruiter. «Квадрат И3» in Alegreya SC reads as «Из». Fix: replace the grid reference in rows with role or status, and keep it only on the map.
6. **Label collisions remain.** The «Leyfall» label is run over by the Ads Slayer marker, and the «Пн» of the compass is orphaned between the islands. In the Games group the compass sits under the group card.
7. **Wheel zoom goes too deep.** Three notches on a group end on empty land with one label. Fix: cap the maximum zoom near the project-open scale.
8. **Phone.**
   - «Розгорнути мапу» frames only the Kness island, with empty sea above and below.
   - The hint «Торкніться позначки» runs through the neatline.
   - The project view has no map at all.
9. **Family fit.** Kness looks foggy and the whole sheet is night-dark. Try a lighter «paper/snow» value for the land, so it stands closer to the summit frame.

## Keep
- The three distinct regions, the districts and the marker shapes.
- The gentle loupe with the gold «Відкрити →».
- List ↔ map sync, the filter traverse and the «5 / 17» counts.
- The three-layer panel: the headline numbers and the decisions table («Обрав / Замість / Чому»).
- The «Короткий опис» label.
- The compass-needle cursor.

## The single change that would raise the score most
Turn the site plan into real engraved land, with readable station names, neighbours around it, and a hover link to layer 2. That replaces a duplicated, unreadable card with the signature moment.
