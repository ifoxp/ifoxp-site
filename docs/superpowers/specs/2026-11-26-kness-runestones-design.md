# Kness station: four rune stones — design (2026-11-26)

## Intent
The Kness station shows the owner's work at Kness Group (an energy company: substations, power lines), where he builds
AI tools: 10 projects, 4 of them headline. Ancient rune stones stand in the snow. As the film reaches them, their runes
wake, the weathered outer layer of each big stone cracks and falls away, and the stone beneath shows a deep-cut sign
of one project, glowing blue like the portal's runes. Each stone then carries that project's card on the site.

## Owner's decisions
- Concept 1, "four stones": 4 big stones = the 4 headline projects; 6 small stones around them = the other projects.
- The crust breaks off **unevenly**: thick, irregular chunks, not a clean skin. The surface underneath is **also rough
  stone** (not polished), just fresher and darker than the weathered outside.
- The project signs are **cut deep into the inner stone**, like the portal's glyphs (a V-groove with blue light in it),
  and glow with the same blue.
- No Kness logo on the stones; the name is only in the card text.

## Goals / non-goals / anti-goals
- Goals: four readable signs at film distance; the reveal feels heavy and ancient (GoW mood), not a VFX shell popping off;
  the energy theme reads (a "power line" of light linking the stones).
- Non-goals now: the HTML project cards and the site wiring (a later site step); the stones' final placement in the
  world (stage 5 assembly).
- Anti-goals: polished sci-fi surfaces under the crust; the game's symbols; clean geometric shells; all four going off at
  once like a single effect.

## Approach (my call; one sensible way)
Same toolkit as the portal (`spikes/north/portal.py`), in a new script `spikes/north/runestones.py` with the same modes
(sheet, anim, strip, close, one). Other ways considered and dropped: a Cell Fracture add-on pass (an extra dependency,
uniform Voronoi shards read as glass, not rock); a texture-only reveal with no falling pieces (no weight, against the
owner's "відвалюється слой").

## Design (builder's details; my calls, owner can correct)
- **Layout:** the 4 big stones (3.4-4.6 m tall menhirs/slabs, each its own silhouette, slightly leaning) in a shallow
  arc facing the camera route, 4-6 m apart; the 6 small stones (1.1-2.0 m) between and behind them; snow, the odd
  boulder from the kit.
- **Two layers per big stone:** an inner core (rough granite, darker and less lichened) and an outer crust 12-25 cm
  thick (lichen, moss, snow caps, shallow worn runes). The crust is split by hand-placed irregular cuts into ~20-35
  chunks of uneven size and thickness. The fracture faces are rough (remesh and displace like the portal stones), and
  the inner face of every chunk matches the core.
- **Signs (our own line-cut designs, one per stone):** power lines — a pylon with a sagging wire; calculation volumes — a
  stack of sheets; the agent platform — a raven of many branches; team planning — a grid of cells. Each is a boolean
  V-groove 4-6 cm deep in the core with an emissive strip at the bottom (portal `strokes()` / `glyph_light()`).
- **Animation (~7 s, stones one after another along the wire):**
  1. The crust's runes wake as a light crawling along the strokes.
  2. Blue light leaks from the cracks between chunks.
  3. The chunks loosen (a small push out, out of sync), then fall with gravity, tumble and land in the snow at the foot
     with a snow puff.
  4. The deep sign draws itself with a pen tip (as the portal's sigil does), then glows steadily.
  5. A thin glowing line runs through the ground to the next stone (the "power line"). The small stones' runes light
     as it passes them; their crust stays.
- **Light and grade:** the same stage as the portal (misty day, dimming as the signs wake), a blue pool at each big
  stone's foot.
- **Gate:** the critic loop to 7/10 (sheet + strip + close-up); then shown to the owner on the history page as v1.

## Left to the builder
The exact silhouettes, chunk layout, sign proportions, timings and light values, tuned in the critic loop.
