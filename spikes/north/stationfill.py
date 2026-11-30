# The site's station frames dressed (the critic 2026-11-30, docs/STATION-DRESSING.md: "no ground cover, hard contacts,
# no depth"). For every station camera (out/site/site.json): rays find the bare ground the frame sees, and there, by
# distance - grass and twigs in clumps with clean snow between (the near band dense), shrubs, boulder groups with scree,
# fallen logs and stumps, dead snags; firs (a sixth larch-gold, vistafill's tint) further off in clumps; and at the
# place's feet a ring of cover and rocks so it sits IN the land. Nothing tall in front of the place on screen, nothing
# on the water, nothing on the place's own footprint. Linked copies (dress.Pool): hundreds of plants cost a dozen.
#   blw -b out/s5/stage5_fill.blend -P ranges.py -P stationfill.py [-P siteshots.py -P light.py -- film <shots>]
#   env ONLY=stones,portal (stations), SFILL_SEED, SFILL_STEP (px between rays, 4), SAVE_ST=1 -> out/s5/stage5_st.blend
import bpy, sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import kit, boulder, dress, props, plants
import vignettes as vg
import trees as trees_
import waterfall as wf
sys.argv = _argv

sc = bpy.context.scene; SEED = int(os.environ.get('SFILL_SEED', 5)); STEP = int(os.environ.get('SFILL_STEP', 4))
OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out')
site = json.load(open(os.path.join(OUT, 'site', 'site.json'), encoding='utf-8'))
ONLY = set(filter(None, os.environ.get('ONLY', '').split(',')))
WPX, HPX = 1920, 1080
dg = bpy.context.evaluated_depsgraph_get()
GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]
GSET = set(GROUND)
BV = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in GROUND]
def gz(x, y):
    best = None
    for t, mw, mi in BV:
        h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if h[0] is not None: z = (mw @ h[0]).z; best = z if best is None else max(best, z)
    return -50.0 if best is None else best
def land(xs, ys):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); return np.array([gz(float(a), float(b)) for a, b in zip(xs.ravel(), ys.ravel())]).reshape(xs.shape)

water = [o for o in sc.objects if o.type == 'MESH' and (o.name in ('rapids',) or o.name.startswith(('pool.', 'river', 'water'))) and not o.hide_render]
wk = []
for o in water:
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[::3]
    mw = np.array(o.matrix_world); wk += list((co @ mw[:3, :3].T + mw[:3, 3])[:, :2])
WK = KDTree(max(1, len(wk)))
for i, p in enumerate(wk): WK.insert((p[0], p[1], 0.0), i)
WK.balance()
def wet(x, y, r): return bool(wk) and WK.find((x, y, 0.0))[2] < r

def box(o):
    ms = [c for c in o.children_recursive if c.type == 'MESH' and not c.hide_render] or [o]
    return [c.matrix_world @ Vector(b) for c in ms for b in c.bound_box]
PLACE = {'stones': 'site.stones', 'tower': 'site.tower', 'falls': 'site.falls', 'portal': 'site.portal', 'house': 'site.house'}
FOOT = {'stones': 9.0, 'tower': 14.0, 'falls': 0.0, 'portal': 3.0, 'house': 7.0}   # the place's own ground (nothing grows on it)

templates = {}
for o in sc.objects:
    if o.type == 'MESH' and o.name.startswith('tree') and not o.hide_render and o.data.name not in templates: templates[o.data.name] = o
TPL = list(templates.values())
taken = dress.Spots([tuple(o.location[:2]) for o in sc.objects if o.type == 'MESH' and o.name.startswith('tree')], 1.6)
rng = np.random.default_rng(SEED); POOL = dress.Pool(rng); out = []
if vg._srcs is None: vg._srcs = boulder.sources()
LOGS = props.scans(props.LOGS)
if vg._branches is None: vg._branches = props.scans(props.BRANCHES)
GRASS = ['tuft', 'tuft', 'matted', 'plume', 'umbel', 'bracken']            # dry grass leads (the refs: gold tufts through snow)
SHRUB = ['bush', 'juniper', 'rosehip', 'dwarf', 'lingon', 'sapling']
POOLN = {'tuft': 12, 'matted': 6, 'plume': 4, 'umbel': 4, 'bracken': 4, 'bush': 6, 'juniper': 5, 'rosehip': 4, 'dwarf': 4, 'lingon': 4, 'sapling': 3}
def build(kind):
    if kind == 'boulder': return POOL.get('boulder', 10, lambda sd: (lambda r_, ps, sz: ([r_, *ps], sz))(*boulder.boulder(vg._srcs[sd % len(vg._srcs)], sd)))
    if kind == 'twig': return POOL.get('twig', 6, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.branch(vg._branches[sd % len(vg._branches)], sd)))
    if kind == 'log': return POOL.get('log', 4, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.log(LOGS[sd % len(LOGS)], sd)))
    if kind == 'stump': return POOL.get('stump', 3, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.stump(sd)))
    if kind == 'snag': return POOL.get('snag', 4, lambda sd: (lambda tp, H: ([tp[0], *tp[1]], H))(*trees_.SPECIES['snag'](sd % 99 + 1)))
    return POOL.get(kind, POOLN.get(kind, 4), lambda sd, k_=kind: (lambda o, ps, sz: ([o, *ps], sz))(*getattr(plants, k_)(sd)))
def put(kind, x, y, r, sink=.02, scale=1.0, rz=None, target=None):
    objs, size = build(kind)                                           # target: the piece's size in m (boulders come in any size)
    if target: scale = target / max(size, .05)
    dress.settle(objs, x, y, rng.uniform(0, 2 * math.pi) if rz is None else rz, land, sink, scale); out.extend(objs); taken.take(x, y, r)

def station(st):
    k = st['id']; CAM = Vector(st['pos']); Q = Quaternion(st['quat']); TX = 18.0 / st['lens']; TY = TX * HPX / WPX
    FWD, RT, UP = Q @ Vector((0, 0, -1)), Q @ Vector((1, 0, 0)), Q @ Vector((0, 1, 0))
    def to_px(p):
        d = Vector(p) - CAM; z = d.dot(FWD)
        return None if z <= .1 else (WPX / 2 * (1 + d.dot(RT) / z / TX), HPX / 2 * (1 - d.dot(UP) / z / TY), z)
    po = sc.objects.get(PLACE[k]); pts = box(po) if po else []
    pc = sum(pts, Vector()) / len(pts) if pts else CAM + FWD * 30
    px_ = [q for q in (to_px(p) for p in pts) if q]
    SUB = (min(q[0] for q in px_) - 30, max(q[0] for q in px_) + 30, min(q[1] for q in px_) - 30, max(q[1] for q in px_) + 10, min(q[2] for q in px_)) if px_ else None
    def blocks(x, y, z, h, r):                                          # would it stand in front of the place on screen?
        if not SUB: return False
        a, b = to_px((x, y, z)), to_px((x, y, z + h))
        if not a or not b: return False
        w = max(3.0, r / a[2] / TX * WPX / 2)
        x0, x1, y0, y1, d = SUB
        return a[2] < d and a[0] + w > x0 and a[0] - w < x1 and b[1] < y1 and a[1] > y0
    def own(x, y): return FOOT[k] and math.hypot(x - pc.x, y - pc.y) < FOOT[k]
    # the bare ground in frame: a ray every STEP px, kept where the first hit is the ground and not too steep
    spots = []; pa = (2 * TX / WPX * STEP) ** 2
    for py in range(STEP // 2, HPX, STEP):
        if py % (HPX // 4) < STEP: print(f'SFILL {k}: rays at row {py}/{HPX}', flush=True)
        for px in range(STEP // 2, WPX, STEP):
            d = (FWD + RT * ((px / WPX * 2 - 1) * TX) + UP * ((1 - py / HPX * 2) * TY)).normalized()
            hit, loc, nrm, _, ob, _ = sc.ray_cast(dg, CAM, d, distance=900.0)
            if not hit or ob not in GSET or nrm.z < .55: continue
            dist = (loc - CAM).length; area = pa * dist * dist / max(.15, -d.dot(nrm))
            spots.append((loc.x, loc.y, loc.z, dist, area, px, py))
    print(f'SFILL {k}: {len(spots)} ground samples', flush=True)
    cover = lambda x, y: wf.fbm(np.array([x / 7.0]), np.array([y / 7.0]), 3, SEED + 7)[0]     # grass patches ~5-10 m, clean snow between
    woods = lambda x, y: wf.fbm(np.array([x / 60.0]), np.array([y / 60.0]), 4, SEED + 11)[0]
    n = dict(grass=0, shrub=0, rock=0, log=0, snag=0, tree=0, twig=0)
    for i in rng.permutation(len(spots)):
        x, y, z, dist, area, px, py = spots[i]
        x += rng.uniform(-.5, .5) * math.sqrt(area); y += rng.uniform(-.5, .5) * math.sqrt(area)
        if own(x, y) or wet(x, y, 2.5 if dist < 40 else 8.0) or dist < 1.2: continue
        c = cover(x, y); patch = kit.smoothstep(.44, .56, c)           # ~45 % of the floor is grass patches
        near = dist < 45
        if near:
            if n['grass'] < 1800 and rng.uniform() < 5.0 * area * patch and taken.free(x, y, .16):                      # dry grass, dense in its patches
                kind = str(rng.choice(GRASS)); put(kind, x, y, .16, .01, rng.uniform(.8, 1.35) * (1.0 + dist / 25.0)); n['grass'] += 1; continue   # bigger further off: a 0.4 m tuft at 35 m is a speck
            if n['shrub'] < 260 and rng.uniform() < .25 * area * (.3 + patch) and taken.free(x, y, .45) and not blocks(x, y, z, .9, .5):
                put(str(rng.choice(SHRUB)), x, y, .45, .02, rng.uniform(.8, 1.3)); n['shrub'] += 1; continue
            if rng.uniform() < .3 * area * patch and taken.free(x, y, .2):
                put('twig', x, y, .2, .04); n['twig'] += 1; continue
            if rng.uniform() < .12 * area and taken.free(x, y, 2.5) and not blocks(x, y, z, 1.8, 1.5):   # a boulder group: one large, scree round it
                put('boulder', x, y, 2.5, .25, target=rng.uniform(1.1, 2.0)); n['rock'] += 1
                for j in range(int(rng.integers(3, 7))):
                    a_, r_ = rng.uniform(0, 6.283), rng.uniform(1.2, 3.0); xx, yy = x + r_ * math.cos(a_), y + r_ * math.sin(a_)
                    if taken.free(xx, yy, .35) and not wet(xx, yy, 2.0): put('boulder', xx, yy, .35, .06, target=rng.uniform(.15, .45))
                continue
            if rng.uniform() < .05 * area and taken.free(x, y, 3.0) and not blocks(x, y, z, 1.0, 3.0):
                put('log' if n['log'] % 3 else 'stump', x, y, 3.0, .12); n['log'] += 1; continue
        elif dist < 260:
            w_ = kit.smoothstep(.46, .54, woods(x, y))
            if TPL and rng.uniform() < .03 * area * w_ and taken.free(x, y, 2.2) and not blocks(x, y, z, 18, 3) and not wet(x, y, 12.0):
                t = TPL[int(rng.integers(len(TPL)))]; s_ = rng.uniform(.75, 1.25)
                o = t.copy(); sc.collection.objects.link(o); o.location = (x, y, gz(x, y) - .3); o.rotation_euler = (0, 0, rng.uniform(0, 6.283)); o.scale = tuple(v * s_ for v in t.scale)
                out.append(o); taken.take(x, y, 2.2 * s_); n['tree'] += 1; continue
            if rng.uniform() < .002 * area and taken.free(x, y, 2.0) and not blocks(x, y, z, 12, 1):
                put('snag', x, y, 2.0, .3, rng.uniform(.8, 1.2)); n['snag'] += 1; continue
            if dist < 120 and rng.uniform() < .004 * area and taken.free(x, y, 3.0) and not blocks(x, y, z, 2.5, 2.5):
                put('boulder', x, y, 3.0, .2, target=rng.uniform(1.2, 2.4)); n['rock'] += 1
    # the place sits in the land: cover and rocks in a ring just outside its footprint, on the camera's side
    if FOOT[k]:
        for j in range(140 if k != 'falls' else 0):
            a_ = rng.uniform(0, 6.283); r_ = FOOT[k] + abs(rng.normal(0, 2.2)) - .8
            x, y = pc.x + r_ * math.cos(a_), pc.y + r_ * math.sin(a_)
            if wet(x, y, 2.0) or not taken.free(x, y, .16): continue
            if j % 9 == 0 and not blocks(x, y, gz(x, y), 1.0, .6): put('boulder', x, y, .5, .08, target=rng.uniform(.3, .8))
            else: put(str(rng.choice(GRASS + ['twig'])), x, y, .16, .01, rng.uniform(.9, 1.3))
    print(f'SFILL {k}: ' + ', '.join(f'{v} {q}' for q, v in n.items()), flush=True)

for st in site['stations']:
    if st['id'] == 'summit' or (ONLY and st['id'] not in ONLY) or st['id'] not in PLACE: continue
    station(st)
root = bpy.data.objects.new('site.stationfill', None); sc.collection.objects.link(root)
for o in out:
    if not o.users_collection: sc.collection.objects.link(o)
    if o.parent is None: o.parent = root
print(f'SFILL placed {len(out)} objects in all', flush=True)
if os.environ.get('SAVE_ST'):
    f_ = os.path.join(OUT, 's5', 'stage5_st.blend'); bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('SFILL saved', f_, flush=True)
