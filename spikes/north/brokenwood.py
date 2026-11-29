# The broken wood (the owner, 2026-11-29): between the living wood and the tower the flight crosses a stand a storm
# threw down - trunks lying one way, rootplates torn out with their earth, snapped tall stumps, trunks fallen against
# the standing dead, rocks. Low pieces: the camera's way near the tower stays open, and the zones read apart:
# house -> wood -> broken wood -> tower + bridge -> river. Built from the stage-3 set pieces (vignettes.KINDS) and the
# log scans, linked copies of a few variants each, seated on the ground along the flight's frames BROKEN (240-380).
#   blw -b out/s5/stage5_fill.blend -P brokenwood.py      (SAVE5=1: saves it back to out/s5/stage5_fill.blend)
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import kit, boulder, dress, props
import vignettes as vg
sys.argv = _argv

sc = bpy.context.scene; rng = np.random.default_rng(int(os.environ.get('BROKEN_SEED', 7)) + 4400)
F0, F1 = map(int, os.environ.get('BROKEN', '240-380').split('-'))
WIND = math.radians(float(os.environ.get('BROKEN_WIND', 60)))                 # the storm's way: the trunks lie along it, +-20 degrees
base = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'blockout')
fc = np.load(os.path.join(base, 'flight_cam.npz')) if os.path.exists(os.path.join(base, 'flight_cam.npz')) else None
ROUTE = fc['pos'] if fc is not None else np.load(os.path.join(base, 'route.npy'))

dg = bpy.context.evaluated_depsgraph_get()
GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]
BV = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in GROUND]
def gz(x, y):
    best, nz = None, 1.0
    for t, mw, mi in BV:
        h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if h[0] is not None:
            z = (mw @ h[0]).z
            if best is None or z > best: best, nz = z, (mw.to_3x3() @ h[1]).normalized().z
    return (-50.0, 1.0) if best is None else (best, nz)
def land(xs, ys):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); return np.array([gz(float(a), float(b))[0] for a, b in zip(xs.ravel(), ys.ravel())]).reshape(xs.shape)

# --- what stays clear: the flight's low corridor, the water, the tower and the bridge
FK = KDTree(len(ROUTE))
for i, p in enumerate(ROUTE): FK.insert((p[0], p[1], 0.0), i)
FK.balance()
water = [o for o in sc.objects if o.type == 'MESH' and (o.name == 'rapids' or o.name.startswith('pool.')) and not o.hide_render]
wk = []
for o in water:
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[::4]
    mw = np.array(o.matrix_world); wk += list((co @ mw[:3, :3].T + mw[:3, 3])[:, :2])
WK = KDTree(len(wk) or 1)
for i, p in enumerate(wk): WK.insert((p[0], p[1], 0.0), i)
WK.balance()
KEEP = []
for n_, r_ in (('site.tower', 30.0), ('site.bridge', 24.0), ('site.stones', 16.0)):
    o = sc.objects.get(n_)
    if o:
        ms = [c for c in o.children_recursive if c.type == 'MESH'] or [o]; pts = [c.matrix_world @ Vector(b) for c in ms for b in c.bound_box]
        c = sum(pts, Vector()) / len(pts); KEEP.append((c.x, c.y, r_))
def free(x, y):
    if FK.find((x, y, 0.0))[2] < float(os.environ.get('BROKEN_CORRIDOR', 6.0)): return False
    if WK.find((x, y, 0.0))[2] < 8.0: return False
    return all((x - a) ** 2 + (y - b) ** 2 > r * r for a, b, r in KEEP)

# --- the zone: what the flight sees ahead of it over frames F0..F1
spots = []
for f in range(F0, F1 + 1, 2):
    p = ROUTE[f]; q = fc['quat'][f] if fc is not None else None
    if q is not None:
        from mathutils import Quaternion
        fw = Quaternion(q) @ Vector((0, 0, -1)); yaw = math.atan2(fw.y, fw.x)
    else:
        d = ROUTE[min(f + 3, len(ROUTE) - 1)] - ROUTE[max(f - 3, 0)]; yaw = math.atan2(d[1], d[0])
    for _ in range(int(os.environ.get('BROKEN_TRIES', 30))):
        a = yaw + rng.uniform(-.85, .85); r = rng.uniform(7.0, 55.0)
        x, y = p[0] + math.cos(a) * r, p[1] + math.sin(a) * r; g, nz = gz(x, y)
        if nz > .75 and free(x, y): spots.append((x, y, g))
rng.shuffle(spots)
print(f'BROKEN {len(spots)} candidate spots along frames {F0}-{F1}', flush=True)

# --- the pieces
if vg._srcs is None: vg._srcs = boulder.sources()
LOGS = props.scans(props.LOGS); POOL = dress.Pool(rng); taken = dress.Spots([], .5); out = []
def vignette(kind): return POOL.get(kind, 3, lambda sd, k=kind: (vg.KINDS[k](sd % 97 + 1)[0], 1.0))
MIX = [('rootplate', .26, 5.0), ('tallstump', .22, 3.0), ('log', .24, 3.5), ('lean', .12, 5.0), ('arch', .08, 7.0), ('boulder', .08, 3.0)]
W_ = np.array([m[1] for m in MIX]); W_ /= W_.sum()
counts = {k: 0 for k, _, _ in MIX}; CAP = int(os.environ.get('BROKEN_N', 140))
for (x, y, g) in spots:
    if sum(counts.values()) >= CAP: break
    kind, _, r = MIX[int(rng.choice(len(MIX), p=W_))]
    if not taken.free(x, y, r): continue
    rz = WIND + rng.uniform(-.35, .35) + (math.pi if rng.uniform() < .15 else 0.0)
    try:
        if kind == 'log': objs, size = POOL.get('log', 3, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.log(LOGS[sd % len(LOGS)], sd))); sc_ = 1.0
        elif kind == 'boulder': objs, size = POOL.get('boulder', 5, lambda sd: (lambda r_, ps, sz: ([r_, *ps], sz))(*boulder.boulder(vg._srcs[sd % len(vg._srcs)], sd))); sc_ = rng.uniform(1.4, 2.6) / size
        else: objs, size = vignette(kind); sc_ = float(os.environ.get('BROKEN_SCALE', 1.35))   # p3: at 20-50 m the natural sizes read as twigs
    except Exception as e:
        print('BROKEN build failed', kind, e, flush=True); continue
    dress.settle(objs, x, y, rz, land, .08, sc_); out += objs; taken.take(x, y, r); counts[kind] += 1
# --- the standing firs in the zone mostly went down with it: two in three hidden, the rest stand among the wreck
zone = KDTree(len(spots) or 1)
for i, (x, y, g) in enumerate(spots): zone.insert((x, y, 0.0), i)
zone.balance(); felled = 0
for o in sc.objects:
    if o.type == 'MESH' and o.name.startswith('tree') and not o.hide_render and spots:
        if zone.find((o.location.x, o.location.y, 0.0))[2] < 6.0 and rng.uniform() < .66: o.hide_render = True; felled += 1
root = bpy.data.objects.new('site.broken', None); sc.collection.objects.link(root)
for o in out:
    if not o.users_collection: sc.collection.objects.link(o)
    if o.parent is None: o.parent = root
print(f'BROKEN placed {counts}; felled {felled} standing firs', flush=True)
if os.environ.get('SAVE5'):
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', 'stage5_fill.blend')
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('BROKEN saved', f_, flush=True)
