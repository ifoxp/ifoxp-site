# The ground kit: fallen logs, stumps, dry branches and root plates (Poly Haven scans at 2k),
# made unique by kit.variant, toned by kit.rock_look, with snow caps and drifts by kind.
#
#   blender -b -P props.py -- sheet [first_seed]    # 3 of each kind on one contact sheet (a row per kind)
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from lib import append_objects
import kit

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
FIRST = int(ARGS[1]) if len(ARGS) > 1 else 1
OUT = os.path.expanduser('~/ff/out/kit'); os.makedirs(OUT, exist_ok=True)
RES = '2k'

# kind: sources (asset, objects), size range (m, longest side), squash, tilt (deg), sink (share of height),
#       snow (cover, depth as share of the thinnest side, max m, smallest patch m, shed, peaks: see kit.snowcap), drift (height share of the prop's height, reach share of size)
# (root_cluster_01 is a root plate torn out with a tree: alone it reads as a shell, so it waits for the fallen-tree vignettes)
KINDS = {
    'log':      dict(src=[('dead_tree_trunk', ['dead_tree_trunk']), ('dead_tree_trunk_02', ['dead_tree_trunk_02_LOD1'])],
                     size=(2.0, 4.0), squash=.06, tilt=3, sink=(.15, .3), snow=(.6, .35, .1, .02, (.3, .6), 0), drift=None),   # a drift along a long tilted log becomes a floating plate
    'stump':    dict(src=[('tree_stump_01', ['tree_stump_01']), ('tree_stump_02', ['tree_stump_02'])],
                     size=(.9, 1.6), squash=.1, tilt=4, sink=(.04, .12), snow=(.5, .14, .1, .03, (.6, .85), .4), drift=(.06, .1)),
    'branches': dict(src=[('dry_branches_medium_01', [f'dry_branches_medium_01_{c}' for c in 'abc'])],
                     size=(.7, 1.3), squash=.1, tilt=4, sink=(.15, .3), snow=(.45, .5, .025, .004, (.3, .6), 0), drift=None),
}

def sources(kind):
    out = []
    for asset, names in KINDS[kind]['src']:
        objs = append_objects(f'{asset}_{RES}', names)
        for n in names:
            if n not in objs: continue
            out.append(objs[n])
            for m in objs[n].data.materials: kit.rock_look(m, saturation=(.75, 1.0), value=(.85, 1.1), cool=(1.0, .97, .95), frost=.15)   # wood stays brown
    return out

def prop(kind, src, seed):
    """One finished prop at the origin: the scan, its snow and (for most kinds) a drift."""
    k = KINDS[kind]; rng = np.random.default_rng(seed + 2000)
    size = float(rng.uniform(*k['size']))
    wind = (math.cos(a := rng.uniform(0, 2 * math.pi)) * .4, math.sin(a) * .4)
    r = kit.variant(src, seed, size, squash=k['squash'], tilt=k['tilt'], sink=k['sink'])
    thin = min(r.dimensions)
    cover, share, top, island, shed, peaks = k['snow']
    cap = kit.snowcap(r, seed, depth=max(.015, min(thin * share * rng.uniform(.8, 1.2), top)), cover=cover,
                      voxel=max(.006, min(thin / 14, size / 70)), wind=wind, island=island, shed=shed, peaks=peaks)
    parts = [cap]
    if k['drift'] and not os.environ.get('NODRIFT'):
        hs, rs = k['drift']
        parts.append(kit.drift(r, seed, height=r.dimensions.z * hs * rng.uniform(.7, 1.1), reach=size * rs * rng.uniform(.8, 1.2),
                               wind=wind, fillet=min(.04, r.dimensions.z * .12)))
    return r, parts, size

if MODE == 'sheet':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    kit.stage(sc)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    items = []
    for kind in ('log', 'stump', 'branches'):
        srcs = sources(kind)
        for i in range(3):
            seed = FIRST + len(items)
            r, parts, size = prop(kind, srcs[(seed * 7) % len(srcs)], seed)
            for o in [r, *parts]: sc.collection.objects.link(o)
            items.append((r, parts, size))
            print(kind, seed, r.name, f'{size:.2f} m', len(parts[0].data.polygons), 'snow faces', flush=True)
    def frame(item):
        r, parts, size = item
        for o, ps, _ in items:
            for x in [o, *ps]: x.hide_render = o is not r
        kit.aim(cam, (0, 0, r.dimensions.z * .35), size * 1.1 + .5, size * .4 + .45, az=35)
    kit.sheet(sc, items, frame, os.path.join(OUT, f'props_sheet_{FIRST}.png'), cols=3)
