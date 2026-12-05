# Station maps for the living world

From each final station frame's passes (spikes/north/passes.py, exported by out/sitemaps.py on the PC), 960x540, 8 bit:

- `<id>_depth.png` - distance: v = 255 * (1 - log(d) / log(3000)), so d = 3000 ** (1 - v / 255) m; sky = 0. Median-filtered
  7x7 (the pass is one sample a pixel: grass, fog and snow speckle it). For snow/mist behind trees and rock.
- `<id>_ids.png` - object index (nearest-neighbour): 1 water, 2 falls water, 3 vegetation (sways), 20 tower, 30 portal,
  40 house, 50 bridge, 100+i each rune stone - the full table in `ids.json`. 0 = everything else (land, rock, sky).
- `<id>_glow.png` - emission luminance, x / (1 + x): fires, runes, windows, the portal.

The stills themselves (`../<id>.jpg`) are 1920x1080: the five stations at 32 spp, the summit the last frame of the
stones>summit hop's lens at 32 spp, all from the one dressed world (stage5_dressed) the hops render from.

2026-12-05: the portal lies fallen until the visitor arrives (the owner). The summit still's portal (ids 30, ~90 px) was
patched from the flight's last frame (same lens, the portal fallen; colour matched on a ring round it); here its ids 30
are 0 and its glow 0. A summit re-render or the summit's living loop must hold the portal fallen (light.py portal_hold).
