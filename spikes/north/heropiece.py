# A reason for the flight's turn (the owner: in the wood fly straight, and where it turns put something it has to
# dodge): after flightcam.py's STRAIGHT stretch ends at frame B, a big piece (a rootplate with boulders) stands where
# the straight line would have gone, a little off the real path. Run on the slim scene after flightcam.py:
#   HERO_AT=205 blw -b out/s5/stage5_slim.blend -P heropiece.py      (SAVE5=1 saves it back)
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import boulder, dress
import vignettes as vg
sys.argv = _argv

sc = bpy.context.scene; rng = np.random.default_rng(31)
fc = np.load(os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'blockout', 'flight_cam.npz')); P = fc['pos']
B = int(os.environ.get('HERO_AT', 205)); AHEAD = int(os.environ.get('HERO_AHEAD', 14))
d = P[B, :2] - P[B - 8, :2]; d /= np.linalg.norm(d)
step = np.linalg.norm(P[B, :2] - P[B - 8, :2]) / 8
X = P[B, :2] + d * step * AHEAD                                              # where the straight line would be AHEAD frames on
off = min(np.linalg.norm(P[f, :2] - X) for f in range(B, min(B + 40, len(P))))
dg = bpy.context.evaluated_depsgraph_get()
GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]
BV = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in GROUND]
def gz(x, y):
    best = None
    for t, mw, mi in BV:
        h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if h[0] is not None: z = (mw @ h[0]).z; best = z if best is None else max(best, z)
    return -50.0 if best is None else best
def land(xs, ys):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); return np.array([gz(float(a), float(b)) for a, b in zip(xs.ravel(), ys.ravel())]).reshape(xs.shape)
for o in list(sc.objects):                                                    # clear its spot
    if o.type == 'MESH' and o.name.startswith('tree') and math.hypot(o.location.x - X[0], o.location.y - X[1]) < 5: o.hide_render = True
objs, _ = vg.KINDS['rootplate'](int(os.environ.get('HERO_SEED', 11)))
rz = math.atan2(d[1], d[0]) + math.pi / 2                                    # its plate faces the oncoming camera
dress.settle(objs, X[0], X[1], rz, land, .1, float(os.environ.get('HERO_SCALE', 1.5))); out = list(objs)
if vg._srcs is None: vg._srcs = boulder.sources()
for k in range(3):                                                           # boulders at its foot
    r_, parts, size = boulder.boulder(vg._srcs[k % len(vg._srcs)], 900 + k)
    a = rng.uniform(0, 2 * math.pi); x, y = X[0] + math.cos(a) * rng.uniform(2.5, 4.0), X[1] + math.sin(a) * rng.uniform(2.5, 4.0)
    dress.settle([r_, *parts], x, y, rng.uniform(0, 6.28), land, .2, rng.uniform(1.2, 2.0) / size); out += [r_, *parts]
root = bpy.data.objects.new('site.hero', None); sc.collection.objects.link(root)
for o in out:
    if not o.users_collection: sc.collection.objects.link(o)
    if o.parent is None: o.parent = root
print(f'HERO rootplate at {tuple(np.round(X, 1))}, {off:.1f} m off the real path after frame {B}', flush=True)
if os.environ.get('SAVE5'):
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', 'stage5_slim.blend')
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('HERO saved', f_, flush=True)
