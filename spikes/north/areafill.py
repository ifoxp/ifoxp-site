# The flight's background, fast (the owner: where the flight sees big empty land, a generator lays whole areas - dense
# fir stands, rock fields, dry dead woods - so no frame shows an empty location). From the flight's own cameras over
# AREA_FRAMES ("240-330,780-840"), rays find the bare ground seen beyond AREA_NEAR metres; a 6 m grid keeps each spot
# once; a large noise picks each area's kind; everything is a linked copy of a few variants (cheap on the GPU).
#   AREA_FRAMES=240-330,780-840 blw -b out/s5/stage5_fill.blend -P areafill.py      (SAVE5=1 saves it back)
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Quaternion
from mathutils.kdtree import KDTree

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import kit, boulder, dress
import vignettes as vg
import trees as trees_
import waterfall as wf
sys.argv = _argv

sc = bpy.context.scene; rng = np.random.default_rng(int(os.environ.get('AREA_SEED', 5)) + 7100)
base = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'blockout')
fc = np.load(os.path.join(base, 'flight_cam.npz')); P, Q = fc['pos'], fc['quat']
NEAR, FAR = float(os.environ.get('AREA_NEAR', 35)), float(os.environ.get('AREA_FAR', 650))
for o in sc.objects:
    if o.type == 'MESH' and not o.hide_render: o.hide_viewport = False     # ray_cast sees only what the viewport shows
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
GROUND = set(o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000))
FK = KDTree(len(P))
for i, p in enumerate(P): FK.insert((p[0], p[1], 0.0), i)
FK.balance()
water = [o for o in sc.objects if o.type == 'MESH' and (o.name == 'rapids' or o.name.startswith('pool.')) and not o.hide_render]; wk = []
for o in water:
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[::4]
    mw = np.array(o.matrix_world); wk += list((co @ mw[:3, :3].T + mw[:3, 3])[:, :2])
WK = KDTree(len(wk) or 1)
for i, p in enumerate(wk): WK.insert((p[0], p[1], 0.0), i)
WK.balance()
KEEP = []
for n_, r_ in (('site.tower', 34.0), ('site.bridge', 26.0), ('site.stones', 18.0), ('site.portal', 16.0), ('site.house', 18.0), ('site.tunnel', 0.0)):
    o = sc.objects.get(n_)
    if o and r_:
        ms = [c for c in o.children_recursive if c.type == 'MESH'] or [o]; pts = [c.matrix_world @ Vector(b) for c in ms for b in c.bound_box]
        c = sum(pts, Vector()) / len(pts); KEEP.append((c.x, c.y, r_))

# --- the bare ground the flight sees
cells = {}; T = 18.0 / 20.0
for rule in os.environ.get('AREA_FRAMES', '240-330').split(','):
    a, b = map(int, rule.split('-'))
    for f in range(a, b + 1, 6):
        c = Vector(P[f]); q = Quaternion(Q[f])
        for py in range(-13, 14, 2):
            for px in range(-24, 25, 2):
                d = (q @ Vector((px / 24 * T, py / 13 * T * 9 / 16, -1))).normalized()
                hit, loc, nrm, _, ob, _ = sc.ray_cast(dg, c, d, distance=FAR)
                if not hit or ob not in GROUND or nrm.z < .72: continue
                dist = (loc - c).length
                if dist < NEAR: continue
                key = (int(loc.x // 6), int(loc.y // 6)); cells.setdefault(key, (loc.x, loc.y, loc.z, dist))
def free(x, y):
    if FK.find((x, y, 0.0))[2] < 10.0 or WK.find((x, y, 0.0))[2] < 8.0: return False
    return all((x - a) ** 2 + (y - b) ** 2 > r * r for a, b, r in KEEP)
spots = [v for v in cells.values() if free(v[0], v[1])]
print(f'AREA {len(cells)} cells of bare ground seen, {len(spots)} free', flush=True)

# --- the areas: a large noise splits the land into fir stands, rock fields and dry woods (and open snow between)
def kind(x, y):
    a_ = wf.fbm(np.array([x / 120.0]), np.array([y / 120.0]), 3, 61)[0]; b_ = wf.fbm(np.array([x / 80.0 + 7]), np.array([y / 80.0]), 3, 62)[0]
    if a_ > .5: return 'firs'
    if b_ > .58: return 'rocks'
    if b_ < .4: return 'dry'
    return 'open' if a_ < .4 else 'firs'
templates = {}
for o in sc.objects:
    if o.type == 'MESH' and o.name.startswith('tree') and not o.hide_render and o.data.name not in templates: templates[o.data.name] = o
TPL = list(templates.values())
taken = dress.Spots([tuple(o.location[:2]) for o in sc.objects if o.type == 'MESH' and o.name.startswith('tree') and not o.hide_render], 2.0)
POOL = dress.Pool(rng); out = []; n = {'firs': 0, 'rocks': 0, 'dry': 0}
if vg._srcs is None: vg._srcs = boulder.sources()
def land(xs, ys):
    res = []
    for x_, y_ in zip(np.asarray(xs, float).ravel(), np.asarray(ys, float).ravel()):
        h = sc.ray_cast(dg, Vector((x_, y_, 2000.0)), Vector((0, 0, -1)))
        res.append(h[1].z if h[0] else 0.0)
    return np.array(res).reshape(np.shape(xs))
for (x0, y0, z0, dist) in spots:
    k = kind(x0, y0)
    if k == 'open': continue
    per = {'firs': 4, 'rocks': 2, 'dry': 2}[k]                               # per 36 m2 cell
    for _ in range(per):
        x, y = x0 + rng.uniform(-3, 3), y0 + rng.uniform(-3, 3)
        if k == 'firs':
            s_ = rng.uniform(.8, 1.25)
            if not taken.free(x, y, 2.0 * s_): continue
            t = TPL[int(rng.integers(len(TPL)))]; o = t.copy(); sc.collection.objects.link(o)
            o.location = (x, y, land([x], [y])[0] - .3); o.rotation_euler = (0, 0, rng.uniform(0, 6.28)); o.scale = tuple(v * s_ for v in t.scale)
            out.append(o); taken.take(x, y, 2.0 * s_); n['firs'] += 1
        elif k == 'rocks':
            if not taken.free(x, y, 2.5): continue
            objs, size = POOL.get('boulder', 6, lambda sd: (lambda r_, ps, sz: ([r_, *ps], sz))(*boulder.boulder(vg._srcs[sd % len(vg._srcs)], sd)))
            dress.settle(objs, x, y, rng.uniform(0, 6.28), land, .2, rng.uniform(1.0, 3.0) / size); out += objs; taken.take(x, y, 2.5); n['rocks'] += 1
        else:
            if not taken.free(x, y, 2.5): continue
            objs, H = POOL.get('snag', 5, lambda sd: (lambda tp, H: ([tp[0], *tp[1]], H))(*trees_.SPECIES['snag'](sd % 99 + 1)))
            dress.settle(objs, x, y, rng.uniform(0, 6.28), land, .3, rng.uniform(.8, 1.3)); out += objs; taken.take(x, y, 2.5); n['dry'] += 1
root = bpy.data.objects.new('site.areas', None); sc.collection.objects.link(root)
for o in out:
    if not o.users_collection: sc.collection.objects.link(o)
    if o.parent is None: o.parent = root
print(f'AREA placed {n}', flush=True)
if os.environ.get('SAVE5'):
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', 'stage5_fill.blend')
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('AREA saved', f_, flush=True)
