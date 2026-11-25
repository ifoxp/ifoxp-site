# Snowy boulders: photoscanned rocks (Poly Haven) made unique by kit.variant, toned by
# kit.rock_look, capped with real snow and bedded in a drift.
#
#   blender -b -P boulder.py -- sheet [first_seed]    # 12 variants on one contact sheet
#   blender -b -P boulder.py -- one <seed>            # one variant, close and large (for the critic)
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from lib import append_objects
import kit

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
FIRST = int(ARGS[1]) if len(ARGS) > 1 else 1
OUT = os.path.expanduser('~/ff/out/kit'); os.makedirs(OUT, exist_ok=True)

# (asset, objects, saturation range): the warm Namaqualand granite is pulled furthest towards grey
BASES = [('boulder_01', ['boulder_01_LOD1'], (.1, .35)),
         ('rock_moss_set_01', [f'rock_moss_set_01_rock0{i}' for i in (1, 2, 3, 5, 6)], (.1, .35)),   # no rock04: a cube reads as cut stone
         ('rock_moss_set_02', [f'rock_moss_set_02_rock{i:02d}' for i in range(7, 14)], (.1, .35)),
         ('namaqualand_boulder_03', ['namaqualand_boulder_03_LOD1'], (.05, .2)),
         ('namaqualand_boulder_04', ['namaqualand_boulder_04_LOD1'], (.05, .2)),
         ('namaqualand_boulder_05', ['namaqualand_boulder_05_LOD1'], (.05, .2)),
         ('namaqualand_boulder_06', ['namaqualand_boulder_06_LOD1'], (.05, .2))]
RES = '2k'                       # the near foreground needs the sharper textures (models/get.py RES=2k)

def sources():
    out = []
    for asset, names, sat in BASES:
        objs = append_objects(f'{asset}_{RES}', names)
        for n in names:
            if n not in objs: continue
            out.append(objs[n])
            for m in objs[n].data.materials: kit.rock_look(m, saturation=sat)
    return out

def boulder(src, seed):
    """One finished boulder at the origin: the rock, its snow cap and its drift."""
    rng = np.random.default_rng(seed + 1000)
    size = float(np.exp(rng.uniform(math.log(.6), math.log(2.2))))
    wind = (math.cos(a := rng.uniform(0, 2 * math.pi)) * .4, math.sin(a) * .4)
    r = kit.variant(src, seed, size)
    h = r.dimensions.z
    slab = np.interp(h / max(r.dimensions.x, r.dimensions.y), [.25, .45], [.5, 1.0])   # a thin plate gets a thin crust, not a cushion
    cap = kit.snowcap(r, seed, depth=max(.03, slab * min(h * rng.uniform(.05, .08), .12 if size < 1 else .2)), cover=rng.uniform(.2, .4), wind=wind)
    dr = kit.drift(r, seed, height=min(size * rng.uniform(.04, .08), h * .25 * slab), reach=slab * size * rng.uniform(.3, .5), wind=wind, fillet=min(.04, h * .12))
    if os.environ.get("NODRIFT"): bpy.data.objects.remove(dr); return r, [cap], size
    return r, [cap, dr], size

if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    kit.stage(sc)
    srcs = sources()
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    rocks = []
    for seed in range(FIRST, FIRST + (12 if MODE == 'sheet' else 1)):
        r, parts, size = boulder(srcs[(seed * 7) % len(srcs)], seed)
        for o in [r, *parts]: sc.collection.objects.link(o)
        rocks.append((r, parts, size))
        print('boulder', seed, r.name, f'{size:.2f} m', len(parts[0].data.polygons), 'snow faces', flush=True)
    def frame(item):
        r, parts, size = item
        for o, ps, _ in rocks:
            for x in [o, *ps]: x.hide_render = o is not r
        kit.aim(cam, (0, 0, size * .28), size * 1.9 + .5, size * .75 + .35, az=20)
    if MODE == 'sheet': kit.sheet(sc, rocks, frame, os.path.join(OUT, f'boulder_sheet_{FIRST}.png'))
    else: kit.sheet(sc, rocks, frame, os.path.join(OUT, f'boulder_one_{FIRST}.png'), cols=1, size=(1024, 768))
