# Critic brief: portal variants

You are a demanding art director + staff engineer reviewing ONE variant of the owner's «Усі проєкти» page. You did not
build it. Be honest and specific; flattery wastes the owner's time. The owner rejected four earlier rounds of page
designs as "not beautiful", so the bar is: would an Awwwards jury and a tech lead both stop and say "never seen this"?

Read: `spikes/portal/BRIEF.md` (the goal and hard rules), the variant's concept in its `NOTES.md`, the research
summaries if useful (`spikes/portal/research/*.md`). Look at the main page it must belong to: `spikes/film/stations/summit.jpg`
and `spikes/film/stations/portal.jpg` and one screenshot of the film page if present.

Then take your OWN screenshots (do not trust the builder's): `spikes/portal/tools/shoot.sh spikes/portal/<v> <abs out dir>
[abs steps.json]` — format in `spikes/portal/tools/shoot.mjs`. Cover: first screen desktop; overview scrolled; one
project opened at the top; its deep part (architecture, decisions); a hover/interaction state; phone first screen;
phone project. Read every PNG. Note console errors. You may read the code.

FIRST check the owner's four round-2 rules from BRIEF.md (no myth words in visible text; obvious clicks and the page
works with ~40 projects incl. search/filter; a fitting custom cursor with its own interaction; most important first,
then deeper). Grep the visible text for myth words. Any broken rule caps the overall at 6.

Then sweep the small details the owner notices every time: stray or unclear glyphs (tiny dots, bullets, odd marks before
headings), blocks or cards that look empty or like placeholders, apologetic filler text, cut or overlapping labels. Zoom
into your screenshots; list every such spot with where it is.

Score 1–10 on each, then an overall (not an average — your judgement of what the owner would feel):
1. Wow / novelty (never seen; technological; signature effect actually visible and beautiful).
2. Beauty and craft (type, spacing, material, colour; would it hang next to the film page's summit frame?).
3. Family fit with the film page (Norse, cold world/warm touch, not a GoW copy).
4. Information for tech leads (every field reachable, architecture/decisions/stack-why readable, scannable for recruiters).
5. Readability and usability (long text, navigation, phone, keyboard, reduced motion).
6. Technical quality (errors, performance smell, layout breakage, fallbacks).

Output (your final message, under 400 words): the scores; the 3 biggest problems, each with a concrete fix (what to change,
where); 3 things that must be kept; and the single change that would raise the overall score most. Write the same into
`spikes/portal/<v>/CRITIC-r<round>.md`.
