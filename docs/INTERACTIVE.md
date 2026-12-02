# Interactive and living world - what moves, how, and what it costs the renders (draft for the owner, 2026-12-02)

The rule that decides it: a station on the site is a **frame** (not a live 3D scene). Anything that moves there is
either **baked** (rendered by Blender: a loop or a short clip) or **site-side** (drawn live in the browser over the
frame: WebGL shaders, particles, CSS). Site-side is cheap and can be added any time **if the render left it the data**
(masks, depth, emission passes). So the render-time decisions are: which passes every station frame exports, which
loops and event clips get rendered, and what animates in the scene during the hops and the flight.

## Living world (idle, every station)

| What | How | Render cost | Decide before |
|---|---|---|---|
| Falling snow, drifting mist | site: particles + fog layers, depth-sorted with the frame's **depth pass** | depth pass per frame (free) | final stills |
| River / falls water flowing | site: flow-map shader on the **water mask** (still -> moving water) | water mask + flow direction pass | final stills |
| Grass, ferns, fir tips swaying | site: small wind distortion on a **vegetation mask** (subtle, 2-4 px) | vegetation mask | final stills |
| Fire, braziers, lantern, portal glow flicker | site: brightness pulse of an **emission pass** | emission pass | final stills |
| Clouds drifting | site: sky mask + slow UV drift | sky mask | final stills |
| Real moving water/grass (if the shader trick is not enough) | baked loop, 3-4 s, rendered only inside a region (render border) | ~10-20 min a station | before final stills |

## Per station

| Station | Idle | Hover | Click | Baked / site |
|---|---|---|---|---|
| Summit (hub) | clouds, snow, river flow | the place's marker and the place itself glow | fly there (hop clip) | site, from masks of each place |
| Stones (Kness) | runes pulse faintly | hovered stone: its runes light up, frost cracks glow | the stone breaks (crust falls) -> its project | glow: site (per-stone emission mask); **break: baked clip per stone** (~30 frames each, region only) |
| Tower (Systems) | forge glow, smoke from the top | windows/forge flare, sparks | - | site (emission mask + particles) |
| Falls (Games) | water flow, spray | **the spray draws the hovered item's shape** (game icon, social logo) | open the link | site: particle/mist shader in the falls mask shaped by an SVG; no render beyond the masks |
| Portal | glow, floating rune motes | glow brightens, motes speed up | **portal opens -> the projects page** | glow: site; **opening: baked clip** (portal.py already animates it) |
| House (contacts) | chimney smoke, window light, snow | lantern brightens on a contact link | copy email / open link | site (emission mask + particles) |

## What this changes in the renders (must be in before the final renders)

1. Every final station frame also writes: depth, an object-index mask (water, falls, sky, vegetation, each stone,
   tower openings, portal, chimney) and an emission pass. Cost: seconds per frame, no extra samples.
2. Event clips: 9 stone breaks (short, region only) + the portal opening: ~1-2 h of render in all.
3. Hops and the flight: the scene animates during them - river and falls shaders on time, wind on the grass
   (a shader/geometry wind keyed to the frame), snow. Must be switched on **before** the hop/flight renders, or they
   would be re-rendered. Cost: ~0 for water (already on time), grass wind needs a test (it must not flicker).
4. Optional baked loops (falls, river) only if the site flow-map looks fake.

## Test site

ifoxp.top/test: the current test build (spikes/film) next to the live site, like /dev/ was for the islands: same
container, its own folder, noindex. Updated by one command after each round.
