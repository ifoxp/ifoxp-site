# Stage 7: light, atmosphere and grade — design (2026-11-27)

## Intent
One look for the whole Midgard film. It covers sun and sky, fog and haze, snow's response, practical lights, the
grade, and the lens. The look is defined once in code and applied everywhere: the zone stills, every architecture
test stage, and later the whole location (stage 5). The owner asked that this stage cover "everything — fog, light
and so on", researched first. Research of 2026-11-27 (four agents) is summarised in the decisions below.

## Goals / non-goals / anti-goals
- Goals:
  - the "teal + gold" look of the refs: a warm low sun, sky-blue shadows on the snow, layered haze with depth, shafts
    through the forest, and restrained bloom;
  - every station readable, with its point of interest the brightest place in the frame;
  - one shared rig, so stage 5 inherits it.
- Non-goals now: dressing the other zones (stage 5); the site's player.
- Anti-goals:
  - grey and flat ("all gray and brown! We need color!", Barlog, GoW 2018);
  - an over-saturated "filter" grade;
  - clipped white snow;
  - a miniature look from shallow focus on vistas;
  - per-shot hacks that stage 5 can't reuse.

## Decisions (from the research; numbers are the starting values, tuned in critic rounds)
1. **One rig module** `spikes/north/atmos.py`: `apply(scene, preset)` sets the sun, sky, fog, Cycles settings and
   the compositor. blockout art, light.py and archkit.stage all call it.
2. **Sun.**
   - One direction for the whole film. Change it only at chapter cuts, if ever.
   - Warm, about 4000 K, with a 0.53° disc for crisp shadows.
   - Elevation is as low as the valley walls allow (aim 12-18°).
   - Azimuth is chosen so that most stations get side or three-quarter back light. The zone shots head -8, 116, -92,
     161 and -20 degrees; the first try is azimuth 60, which puts four of the five shots at 56-101° from the sun.
3. **Sky.** The photographed HDRI stays, for its clouds, turned so its sun matches the lamp. It is tinted cool and is
   the only fill, which is what makes shadows on snow blue. The HDRI's own sun is not used as the key.
4. **Fog in layers.**
   - (a) Aerial perspective in the compositor from the Mist pass: the frame mixes toward the sky's horizon colour by
     1 - exp(-σ·d), with σ about 3e-4 /m (about 13 km visibility). It is warmer toward the sun and cooler away from
     it. It costs nothing to render and can be tuned after rendering.
   - (b) Valley mist volumes in the gorge: density 2e-3 to 1e-2, height 20-50 m, edges faded with a smoothstep.
   - (c) Local shaft volumes in the wood: density 1e-3 to 3e-3, anisotropy 0.6. Shafts need occluders and the sun
     behind them, not more density.
   - (d) The existing world haze cube stays thin.
   - Volumes stay constant density wherever possible. Cycles 5 renders volumes unbiased, with no step artefacts.
5. **Falling snow** is a 2-3 layer 2D overlay done live on the site (WebGL/CSS), not rendered. Spindrift on ridges
   and breath come later, as small volumes or cards, where a station needs them.
6. **Snow shader** (one shared material, used everywhere):
   - base colour 0.80 linear, never 1.0;
   - random-walk subsurface, radius (0.5, 0.7, 1.0), scale 0.03 m, near the camera only (plain diffuse far away);
   - roughness 0.35-0.5, broken up by noise;
   - sparse glints.
7. **Practical lights.**
   - Fires at 1900 K, made of 3-4 small point lights that flicker ±25%.
   - Runes glow blue (emission 3-10) and get a small linked light that pools on their own stone.
   - Each station's light pool marks its focal point.
8. **Grade**, one shared compositor node group; only exposure varies per shot:
   - AgX, Medium High Contrast;
   - Fog Glow bloom: threshold 1, clamp at 6, strength about 0.4;
   - split toning: shadows toward teal (hue about 195°, saturation 0.06), highlights toward gold (hue about 35°,
     saturation 0.04), midtones neutral;
   - greens desaturated 20% and global saturation 0.93;
   - vignette 0.3-0.5 stop;
   - chromatic aberration under 1 px;
   - luminance grain about 2%, new every frame. It also dithers against banding.
9. **Lens.**
   - Depth of field f/8-f/16 on vistas, f/2.8-4 on station close-ups, never focused closer than 15 m on vistas.
   - Motion blur on, with a shutter of 0.25.
10. **Cycles.**
    - Bounces: diffuse 3, glossy 2, volume 0 (1 for dense mist).
    - Clamp indirect 6, caustics off, Filter Glossy 1.0.
    - 32 spp plus denoise.
    - Render to half-float EXR, so the grade can be redone without rendering again.
11. **Web delivery** (noted for the site stage): ship 10-bit AV1/AVIF, keep grain as dither, and check skies and fog
    after encoding.

## Process
1. Build atmos.py and run critic rounds on the five zone-1 shots (light.py, half resolution, about 3.5 minutes a
   round) until the critic gives 7.
2. Apply it to the architecture stages: house, tower, bridge, portal and rune stones. Fix the open items here:
   - rune-stone items: the raven sign, rubble lying flat, uneven glow, raking light;
   - the tower's critic list;
   - bridge polish.
3. Choose a reference frame per station and keep it on the review page. Show the owner at 7 or above.

## Left to the builder
The exact sun azimuth and elevation, densities, grade values and exposures, all tuned in critic rounds.
