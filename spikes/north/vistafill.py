# Stage 5 / the owner's plan step 3: fill the world frame 900 (the summit vista, the site's main menu) sees. Rays from
# that camera find the bare snow it sees; there: fir woods in clumps with clearings between (linked copies of the
# scene's fir scans), boulder groups and snags nearer in; never on the water, the stations, or in front of what the
# frame is about (the tower, the bridge, the stones, the portal, the falls, the house: their screen boxes stay clear).
# Density is per square metre of ground, so the far plain fills as well as the near slopes.
#   blw -b out/s5/stage5_flow.blend -P vistafill.py [-P vista.py -P light.py -- film summit]   (VISTA as vista.py)
#   env SAVE5=1: saves out/s5/stage5_fill.blend; FILL_TREES / FILL_ROCKS / FILL_SNAGS caps, FILL_SEED
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import kit, boulder, dress, props
import vignettes as vg
import trees as trees_
import waterfall as wf
sys.argv = _argv

sc = bpy.context.scene; SEED = int(os.environ.get('FILL_SEED', 3)); rng = np.random.default_rng(SEED + 900)
x_, y_, z_, AZ, EL = map(float, os.environ.get('VISTA', '-150.1,34.0,70,24,-9').split(','))
CAM = Vector((x_, y_, z_)); Q = Quaternion((0, 0, 1), -math.radians(AZ)) @ Quaternion((1, 0, 0), math.radians(90 + EL))
LENS, WPX, HPX = float(os.environ.get('SUMMIT_LENS', 20)), 1920, 1080
TX = 18.0 / LENS; TY = TX * HPX / WPX                                       # tan of the half angles (36 mm sensor, horizontal fit)
FWD, RT, UP = Q @ Vector((0, 0, -1)), Q @ Vector((1, 0, 0)), Q @ Vector((0, 1, 0))
def to_px(p):
    d = Vector(p) - CAM; z = d.dot(FWD)
    if z <= .1: return None
    return (WPX / 2 * (1 + d.dot(RT) / z / TX), HPX / 2 * (1 - d.dot(UP) / z / TY), z)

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

# --- what must stay clear: water, the stations, the frame's subjects on screen
water = [o for o in sc.objects if o.type == 'MESH' and (o.name in ('rapids',) or o.name.startswith('pool.')) and not o.hide_render]
wk = []
for o in water:
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[::3]
    mw = np.array(o.matrix_world); wk += list((co @ mw[:3, :3].T + mw[:3, 3])[:, :2])
WK = KDTree(len(wk))
for i, p in enumerate(wk): WK.insert((p[0], p[1], 0.0), i)
WK.balance()
def box(o):
    ms = [c for c in o.children_recursive if c.type == 'MESH' and not c.hide_render] or [o]
    pts = [c.matrix_world @ Vector(b) for c in ms for b in c.bound_box]; return pts
KEEP = {'site.tower': 34, 'site.bridge': 28, 'site.portal': 16, 'site.stones': 18, 'site.house': 16, 'site.falls': 0}
STATIONS, SUBJECTS = [], []
for n, r in KEEP.items():
    o = sc.objects.get(n)
    if not o: continue
    pts = box(o); c = sum(pts, Vector()) / len(pts)
    if r: STATIONS.append((c.x, c.y, r))
    px = [q for q in (to_px(p) for p in pts) if q]
    if px and n != 'site.falls':
        mx_ = {'site.stones': 100, 'site.portal': 80}.get(n, 25)              # the stones and the planks want air round them (the critic)
        SUBJECTS.append((min(q[0] for q in px) - mx_, max(q[0] for q in px) + mx_, min(q[1] for q in px) - 40, max(q[1] for q in px) + 10, min(q[2] for q in px)))
FALLS = [(1300, 1560, 420, 640, 330.0)]                                     # the two drops on screen (frame 900, В3) and their distance
HOUSE = to_px((-118.5, 316.5, 39.5)); SUBJECTS += FALLS + ([(HOUSE[0] - 45, HOUSE[0] + 45, HOUSE[1] - 50, HOUSE[1] + 20, HOUSE[2])] if HOUSE else [])
def blocks(x, y, z, h, r):
    """Would a thing of height h, radius r at (x, y, z) stand in front of one of the frame's subjects?"""
    a, b = to_px((x, y, z)), to_px((x, y, z + h))
    if not a or not b: return False
    w = max(3.0, r / a[2] / TX * WPX / 2)
    for (x0, x1, y0, y1, d) in SUBJECTS:
        if a[2] < d and a[0] + w > x0 and a[0] - w < x1 and a[1] > y0 and b[1] < y1: return True
    return False
FLIGHT = np.load(os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'blockout', 'route.npy'))
low = [p for p in FLIGHT if p[2] - gz(p[0], p[1]) < 35.0]                     # the flight where it skims the ground (the wood, the river, the climb)
FK = KDTree(len(low))
for i, p in enumerate(low): FK.insert((p[0], p[1], 0.0), i)
FK.balance(); CORR = float(os.environ.get('FILL_CORRIDOR', 9.0))
print(f'FILL keeps a {CORR:.0f} m corridor round {len(low)} low flight frames', flush=True)
def blocked_ground(x, y):
    if WK.find((x, y, 0.0))[2] < 6.0: return True
    if FK.find((x, y, 0.0))[2] < CORR: return True                          # never in the camera's way (the first fill planted firs in the wood lane: frames 150-210 went black)
    return any((x - a) ** 2 + (y - b) ** 2 < r * r for a, b, r in STATIONS)

# --- the bare snow the camera sees: a ray every STEP pixels, kept where the first thing hit is the ground
STEP = int(os.environ.get('FILL_STEP', 5)); GSET = set(GROUND); spots = []
pa = (2 * TX / WPX * STEP) ** 2                                              # solid angle of one sample, roughly
for py in range(STEP // 2, HPX, STEP):
    for px in range(STEP // 2, WPX, STEP):
        d = (FWD + RT * ((px / WPX * 2 - 1) * TX) + UP * ((1 - py / HPX * 2) * TY)).normalized()
        hit, loc, nrm, _, ob, _ = sc.ray_cast(dg, CAM, d, distance=1500.0)
        if not hit or ob not in GSET or nrm.z < .7: continue
        dist = (loc - CAM).length; area = pa * dist * dist / max(.15, -d.dot(nrm))   # m2 of ground this sample stands for
        spots.append((loc.x, loc.y, loc.z, dist, area, px, py))
print(f'FILL {len(spots)} bare ground samples in frame', flush=True)

# --- the dressing
templates = {}
for o in sc.objects:
    if o.type == 'MESH' and o.name.startswith('tree') and not o.hide_render and o.data.name not in templates: templates[o.data.name] = o
TPL = list(templates.values())
taken = dress.Spots([tuple(o.location[:2]) for o in sc.objects if o.type == 'MESH' and o.name.startswith('tree')], 2.0)
clump = lambda x, y: wf.fbm(np.array([x / 90.0]), np.array([y / 90.0]), 4, SEED + 1)[0]
POOL = dress.Pool(rng); out = []; n_tree = n_rock = n_snag = 0
CAP_T, CAP_R, CAP_S = int(os.environ.get('FILL_TREES', 2500)), int(os.environ.get('FILL_ROCKS', 160)), int(os.environ.get('FILL_SNAGS', 70))
if vg._srcs is None: vg._srcs = boulder.sources()
LOGS = props.scans(props.LOGS); n_log = 0
order = rng.permutation(len(spots))
for k in order:
    x, y, z, dist, area, px, py = spots[k]
    if blocked_ground(x, y): continue
    x += rng.uniform(-.5, .5) * math.sqrt(area); y += rng.uniform(-.5, .5) * math.sqrt(area)
    c = clump(x, y); wood = kit.smoothstep(.47, .53, c)                    # woods in clumps, clearings between
    if 1700 <= px and 480 <= py <= 620: wood = 1.0                          # a wood on the crest right of the tower (the critic: an empty field there)
    inner = kit.smoothstep(.53, .62, c)                                     # deep in a wood: full size; its edges fade in smaller trees
    dens = (.05 * wood) if dist > 400 else (.035 * wood + .0005)            # far off: belts of wood with meadows, no picket line on the skyline
    if n_tree < CAP_T and rng.uniform() < dens * area and WK.find((x, y, 0.0))[2] > 15.0:   # no tree within 15 m of the water
        z = gz(x, y); s_ = rng.uniform(.75, 1.3) * (.55 + .45 * inner); t = TPL[int(rng.integers(len(TPL)))]
        if taken.free(x, y, 2.2 * s_) and not blocks(x, y, z, 16 * s_, 3 * s_):
            if wood > .5 and dist < 400 and rng.uniform() < .1:                 # a tenth of a wood dead and grey
                objs, H = POOL.get('snag', 4, lambda sd: (lambda tp, H: ([tp[0], *tp[1]], H))(*trees_.SPECIES['snag'](sd % 99 + 1)))
                dress.settle(objs, x, y, rng.uniform(0, 2 * math.pi), land, .3, rng.uniform(.9, 1.3)); out += objs; taken.take(x, y, 2.0); n_snag += 1
            else:
                o = t.copy(); sc.collection.objects.link(o); o.location = (x, y, z - .3); o.rotation_euler = (0, 0, rng.uniform(0, 2 * math.pi)); o.scale = tuple(v * s_ for v in t.scale)
                out.append(o); taken.take(x, y, 2.2 * s_); n_tree += 1
        continue
    if dist > 220: continue                                                 # the rest only where it reads
    if n_rock < CAP_R and rng.uniform() < .012 * area * (1 - wood * .5):
        if taken.free(x, y, 3.0) and not blocks(x, y, gz(x, y), 2.5, 2.5):
            objs, size = POOL.get('boulder', 8, lambda sd: (lambda r_, ps, sz: ([r_, *ps], sz))(*boulder.boulder(vg._srcs[sd % len(vg._srcs)], sd)))
            dress.settle(objs, x, y, rng.uniform(0, 2 * math.pi), land, .15, rng.uniform(1.2, 2.6) / size); out += objs; taken.take(x, y, 3.0); n_rock += 1
    elif n_log < 40 and wood > .3 and rng.uniform() < .006 * area:          # the wood's floor: fallen trunks and stumps
        if taken.free(x, y, 3.0) and not blocks(x, y, gz(x, y), 1.5, 3):
            if n_log % 3 == 2: objs, size = POOL.get('stump', 3, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.stump(sd)))
            else: objs, size = POOL.get('log', 3, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.log(LOGS[sd % len(LOGS)], sd)))
            dress.settle(objs, x, y, rng.uniform(0, 2 * math.pi), land, .1, 1.0); out += objs; taken.take(x, y, 3.0); n_log += 1
    elif n_snag < CAP_S and rng.uniform() < .003 * area:
        if taken.free(x, y, 2.0) and not blocks(x, y, gz(x, y), 12, 1):
            objs, H = POOL.get('snag', 4, lambda sd: (lambda tp, H: ([tp[0], *tp[1]], H))(*trees_.SPECIES['snag'](sd % 99 + 1)))
            dress.settle(objs, x, y, rng.uniform(0, 2 * math.pi), land, .3, rng.uniform(.8, 1.2)); out += objs; taken.take(x, y, 2.0); n_snag += 1
n_bank = 0
for k in order:                                                             # the river's edge: dark granite groups on both banks, 6-12 m off the water
    x, y, z, dist, area, px, py = spots[k]
    if n_bank >= 8: break
    if dist > 220 or not (6.0 < WK.find((x, y, 0.0))[2] < 20.0) or blocked_ground(x, y): continue
    if taken.free(x, y, 6.0) and not blocks(x, y, gz(x, y), 2.5, 3):
        for j in range(int(rng.integers(2, 4))):
            objs, size = POOL.get('boulder', 8, lambda sd: (lambda r_, ps, sz: ([r_, *ps], sz))(*boulder.boulder(vg._srcs[sd % len(vg._srcs)], sd)))
            dress.settle(objs, x + rng.uniform(-2.5, 2.5), y + rng.uniform(-2.5, 2.5), rng.uniform(0, 2 * math.pi), land, .2, rng.uniform(1.0, 2.2) / size); out += objs
        taken.take(x, y, 6.0); n_bank += 1
def snow_firs():
    """Snow on the fir scans' crowns (upward faces, broken), and a sixth of the trees tinted olive-amber like larch -
    the critic: summer firs on snow. The scans' own materials, so every fir in the world gets it."""
    n = 0
    for m in bpy.data.materials:
        if not m.name.startswith('fir_tree_01') or m.get('crownsnow') or not m.node_tree: continue   # (Blender 5: use_nodes reads False on every material)
        nt = m.node_tree; L = nt.links.new
        for p in [q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED']:
            bc = p.inputs['Base Color']
            if bc.links: src = bc.links[0].from_socket
            else: rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = bc.default_value; src = rgb.outputs[0]
            oi = nt.nodes.new('ShaderNodeObjectInfo'); lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; L(oi.outputs['Random'], lt.inputs[0]); lt.inputs[1].default_value = .17
            tn = nt.nodes.new('ShaderNodeMix'); tn.data_type = 'RGBA'; tn.blend_type = 'MULTIPLY'; ci = [k for k in tn.inputs if k.type == 'RGBA']
            L(lt.outputs[0], tn.inputs['Factor']); L(src, ci[0]); ci[1].default_value = (1.35, 1.05, .45, 1)
            amt = .7 if ('twig' in m.name or 'dead' in m.name) else .35
            col, _ = trees_._snow_dust(nt, [k for k in tn.outputs if k.type == 'RGBA'][0], amt, .3, .65); L(col, bc)
        m['crownsnow'] = 1; n += 1
    return n
print('FILL snowed fir materials:', snow_firs(), flush=True)
near = 0
for o in sc.objects:                                                        # whatever stands on the knoll right under the lens (a stump 11 m off read as a dark blot)
    if o.type == 'MESH' and o not in GSET and not o.hide_render and max(o.dimensions) < 30 and (o.matrix_world @ (sum((Vector(b_) for b_ in o.bound_box), Vector()) / 8) - CAM).length < 20.0: o.hide_render = True; near += 1   # by its bounds' centre: a house prop's origin sits at the house
print('FILL hid', near, 'pieces within 20 m of the lens', flush=True)
root = bpy.data.objects.new('site.fill', None); sc.collection.objects.link(root)
for o in out:
    if not o.users_collection: sc.collection.objects.link(o)              # the pool's copies come unlinked
    if o.parent is None: o.parent = root
print(f'FILL placed {n_tree} trees, {n_rock} boulder groups, {n_snag} snags, {n_log} logs/stumps, {n_bank} bank groups ({len(TPL)} fir scans)', flush=True)
if os.environ.get('SAVE5'):
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', 'stage5_fill.blend')
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('FILL saved', f_, flush=True)
