# Stage 5: the flight (out/blockout/route.npy) against the saved scene: per frame the camera's height over the ground
# meshes and the nearest surface of anything (BVH), printed every STEP frames; ROUTE lines. Nothing is changed.
#   blw -b out/s5/stage5_falls.blend -P routecheck.py
import bpy, os, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); base = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'blockout')
route = np.load(os.path.join(base, 'route.npy')); keys = json.load(open(os.path.join(base, 'intro_keys.json'), encoding='utf-8'))
lab = {round(k['t'] * 30): k['label'] for k in keys}
GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]
T = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in GROUND]
def gz(x, y):
    best = None
    for t, mw, mi in T:
        h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if h[0] is not None: z = (mw @ h[0]).z; best = z if best is None else max(best, z)
    return best
step = 5; last = ''
for f in range(0, len(route), step):
    x, y, z = map(float, route[f]); g = gz(x, y)
    hit, loc, *_ = sc.ray_cast(dg, Vector((x, y, z + 50)), Vector((0, 0, -1)))   # the topmost surface over the camera (anything)
    top = loc.z if hit else None
    l_ = next((lab[k] for k in sorted(lab) if k <= f and k > f - 40), '')
    flag = ' UNDER' if g is not None and z < g + .5 else (' COVERED' if top is not None and top > z + .3 and top < z + 45 else '')
    print(f'ROUTE f{f:3d} {l_:14s} cam {z:6.1f}  ground {g if g is None else round(g, 1)}  over {None if g is None else round(z - g, 1)}  top {None if top is None else round(top, 1)}{flag}', flush=True)
