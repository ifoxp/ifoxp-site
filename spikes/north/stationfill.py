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
FOOT = {'stones': 0.0, 'tower': 14.0, 'falls': 0.0, 'portal': 3.0, 'house': 7.0}   # the place's own ground (nothing grows on it); the stones: an oval round each instead

templates = {}
for o in sc.objects:
    if o.type == 'MESH' and o.name.startswith('tree') and not o.hide_render and o.data.name not in templates: templates[o.data.name] = o
TPL = list(templates.values())
taken = dress.Spots([tuple(o.location[:2]) for o in sc.objects if o.type == 'MESH' and o.name.startswith('tree')], 1.6)
TREES_XY = [tuple(o.matrix_world.translation[:2]) for o in sc.objects if o.name.startswith('tree') and not o.hide_render]
TK = KDTree(max(1, len(TREES_XY)))
for i, p in enumerate(TREES_XY): TK.insert((p[0], p[1], 0.0), i)
TK.balance()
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
    for o in [o for o in objs if any(t_ in o.name for t_ in ('mound', 'sheet', 'drift', 'collar'))]:   # no snow skirts: they read as flat white plates
        objs.remove(o); bpy.data.objects.remove(o)                       # round every plant (the owner, v7); sunk a little deeper instead
    sink += .03
    if target: scale = target / max(size, .05)
    dress.settle(objs, x, y, rng.uniform(0, 2 * math.pi) if rz is None else rz, land, sink, scale); out.extend(objs); taken.take(x, y, r)

FAR = {}                                                              # kind -> [(x, y, z, rz, scale)]: the far tufts, instanced
def far_put(kind, x, y, s, sink=.03): FAR.setdefault(kind, []).append((x, y, gz(x, y) - sink * s, rng.uniform(0, 6.283), s))
SIZED = ('boulder', 'log', 'stump')                                    # their scale is a size in m: divided by the variant's own size
def instance_far(nvar=3):
    """The far cover as Geometry Nodes instances: a point cloud per (kind, variant), each point a whole plant from a
    hidden source collection - 80 000 tufts cost the memory of a few dozen (the object way choked Blender)."""
    src = bpy.data.collections.new('sfill.src'); sc.collection.children.link(src)
    bpy.context.view_layer.layer_collection.children[src.name].exclude = True
    for kind, pts in FAR.items():
        P = np.array(pts, np.float32); part = rng.integers(0, nvar, len(P))
        for v in range(nvar):
            Q_ = P[part == v]
            if not len(Q_): continue
            objs, size = build(kind); col = bpy.data.collections.new(f'sfill.{kind}.{v}'); src.children.link(col)
            if kind in SIZED: Q_ = Q_.copy(); Q_[:, 4] /= max(size, .05)
            for o in objs:
                if any(t_ in o.name for t_ in ('mound', 'sheet', 'drift')): continue   # flat snow skirts float on slopes: the far plants go without
                col.objects.link(o)
            me = bpy.data.meshes.new(f'sfill.pts.{kind}.{v}'); me.vertices.add(len(Q_)); me.vertices.foreach_set('co', Q_[:, :3].ravel())
            for nm, c_ in (('rz', 3), ('sc', 4)): a_ = me.attributes.new(nm, 'FLOAT', 'POINT'); a_.data.foreach_set('value', Q_[:, c_])
            ob = bpy.data.objects.new(f'sfill.far.{kind}.{v}', me); sc.collection.objects.link(ob); out.append(ob)
            ng = bpy.data.node_groups.new(ob.name, 'GeometryNodeTree')
            ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
            N = ng.nodes.new; L = ng.links.new
            gi, go, ip, ci = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeInstanceOnPoints'), N('GeometryNodeCollectionInfo')
            ci.inputs['Collection'].default_value = col; ci.transform_space = 'ORIGINAL'
            ra, sa, cx = N('GeometryNodeInputNamedAttribute'), N('GeometryNodeInputNamedAttribute'), N('ShaderNodeCombineXYZ')
            for a_, nm in ((ra, 'rz'), (sa, 'sc')): a_.data_type = 'FLOAT'; a_.inputs['Name'].default_value = nm
            L(ra.outputs['Attribute'], cx.inputs['Z']); L(gi.outputs[0], ip.inputs['Points']); L(ci.outputs[0], ip.inputs['Instance'])
            L(cx.outputs[0], ip.inputs['Rotation']); L(sa.outputs['Attribute'], ip.inputs['Scale']); L(ip.outputs[0], go.inputs[0])
            ob.modifiers.new('inst', 'NODES').node_group = ng
        print(f'SFILL far {kind}: {len(P)} instances', flush=True)

def floaters():
    """The owner's artifacts (stones v3): white snow discs round the fill's trunks, and drift slabs hanging off the
    bridge's edges - every snow skirt of the old fill hidden, and any drift whose bottom floats over the land."""
    gone = 0
    for o in sc.objects:
        if o.type != 'MESH' or not any(t_ in o.name for t_ in ('mound', 'drift', 'collar')) or o.hide_render: continue
        top = o
        while top.parent is not None: top = top.parent
        if top.name == 'site.fill' and 'mound' in o.name: o.hide_render = True; gone += 1; continue
        if not top.name.startswith('site.'): continue
        bb = [o.matrix_world @ Vector(b_) for b_ in o.bound_box]; c_ = sum(bb, Vector()) / 8
        if min(p.z for p in bb) - gz(c_.x, c_.y) > .12: o.hide_render = True; gone += 1
    print('SFILL hid', gone, 'floating snow skirts', flush=True)

def bury_cones(cams, near=90.0, d=.45):
    """The fill's firs flare into a white snow cone at the foot (the owner: white wedges at the trunks) - near the
    station cameras they sink 0.45 m, the cone under the ground snow."""
    k_ = 0
    for o in sc.objects:
        if o.name.startswith('tree') and o.parent and o.parent.name == 'site.fill' and any((o.matrix_world.translation - c_).length < near for c_ in cams):
            o.location.z -= d; k_ += 1
    print('SFILL sank', k_, 'fill trees', flush=True)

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
            if not hit or ob not in GSET or nrm.z < .35: continue          # steep slopes too (the hill right of the bridge stood bare)
            dist = (loc - CAM).length; area = pa * dist * dist / max(.15, -d.dot(nrm))
            spots.append((loc.x, loc.y, loc.z, dist, area, px, py))
    print(f'SFILL {k}: {len(spots)} ground samples', flush=True)
    cover = lambda x, y: wf.fbm(np.array([x / 7.0]), np.array([y / 7.0]), 3, SEED + 7)[0]     # tufts gather in patches ~5-10 m
    woods = lambda x, y: wf.fbm(np.array([x / 60.0]), np.array([y / 60.0]), 4, SEED + 11)[0]
    zones = lambda x, y: wf.fbm(np.array([x / 45.0]), np.array([y / 45.0]), 3, SEED + 21)[0]
    rocky = lambda x, y: wf.fbm(np.array([x / 35.0]), np.array([y / 35.0]), 3, SEED + 31)[0]
    stones_ = [(o.matrix_world.translation.x, o.matrix_world.translation.y, max(o.dimensions.x, o.dimensions.y) * .5, o.dimensions.z)
               for o in (po.children_recursive if po else []) if o.type == 'MESH' and o.dimensions.z > .6] if k == 'stones' else []
    def level(x, y):
        """The owner (2026-11-30): detail everywhere in frame, but at different strengths - bare snow, sparse (v1),
        medium (v2), dense (v3) round the ruins - so the land stays a snowfield, not a meadow."""
        zv = zones(x, y); lv = 0 if abs(zv - .5) < .012 else 1 if zv < .47 else 2 if zv < .54 else 3   # bare snow only along thin winding strips (paths); the rest at least sparse
        if math.hypot(x - pc.x, y - pc.y) < FOOT[k] + 12 + (14 if k == 'stones' else 0): lv = max(lv, 2)
        return lv
    def clear(x, y): return any(math.hypot(x - a_, y - b_) < r_ + (1.5 if h_ > 1.6 else 2.6) for a_, b_, r_, h_ in stones_)   # an oval of snow round every stone, wider round the small ones: all nine read
    LEVEL = (0.0, 1.6, 4.0, 7.0)                                        # tufts a m2 inside a patch, per level
    n = dict(grass=0, shrub=0, rock=0, log=0, snag=0, tree=0, twig=0, far=0)
    for i in rng.permutation(len(spots)):
        x, y, z, dist, area, px, py = spots[i]
        x += rng.uniform(-.5, .5) * math.sqrt(area); y += rng.uniform(-.5, .5) * math.sqrt(area)
        if own(x, y) or clear(x, y) or wet(x, y, 2.5 if dist < 40 else 8.0) or dist < 1.2: continue
        lv = level(x, y); patch = .25 + .75 * kit.smoothstep(.42, .58, cover(x, y)) * (1.0 if lv < 3 else 1.6); g_ = LEVEL[lv] * patch   # never quite empty between patches
        rk = kit.smoothstep(.5, .6, rocky(x, y)); wood_floor = TK.find((x, y, 0.0))[2] < 6.0 if TREES_XY else False
        if wood_floor and dist < 120 and rng.uniform() < .08 * area and taken.free(x, y, .5):   # under the trees: junipers, bracken, saplings, deadfall (the critic)
            kind = str(rng.choice(['juniper', 'bracken', 'bracken', 'sapling', 'log', 'dwarf']))
            if dist < 45: put(kind, x, y, .5, .05 if kind == 'log' else .02, 1.0 if kind == 'log' else rng.uniform(.9, 1.4))
            else: far_put(kind, x, y, (rng.uniform(3, 6) if kind == 'log' else min(3.0, 1 + dist / 30) * rng.uniform(.9, 1.3)), .05)
            n['shrub'] += 1; continue
        if dist < 45:
            if n['grass'] < 2500 and rng.uniform() < g_ * area and taken.free(x, y, .16):                      # dry grass, dense in its patches
                put(str(rng.choice(GRASS)), x, y, .16, .01, rng.uniform(.6, 1.5) * (1.0 + dist / 25.0)); n['grass'] += 1; continue   # heights vary 0.2-0.9 m; bigger further off
            if n['shrub'] < 300 and rng.uniform() < .12 * area * (.2 + lv / 3) and taken.free(x, y, .45) and not blocks(x, y, z, .9, .5):
                put(str(rng.choice(SHRUB)), x, y, .45, .02, rng.uniform(.8, 1.3)); n['shrub'] += 1; continue
            if rng.uniform() < .12 * area * (.3 + lv / 3) and taken.free(x, y, .2):
                put('twig', x, y, .2, .04); n['twig'] += 1; continue
            if rng.uniform() < .1 * area * (.4 + lv / 3 + rk) and taken.free(x, y, 2.5) and not blocks(x, y, z, 1.8, 1.5):   # a boulder group: one large, scree round it
                put('boulder', x, y, 2.5, .25, target=rng.uniform(.9, 2.6)); n['rock'] += 1
                for j in range(int(rng.integers(5, 14))):
                    a_, r_ = rng.uniform(0, 6.283), rng.uniform(1.0, 3.0); xx, yy = x + r_ * math.cos(a_), y + r_ * math.sin(a_)
                    if taken.free(xx, yy, .3) and not wet(xx, yy, 2.0) and not clear(xx, yy): put('boulder', xx, yy, .3, .06, target=rng.uniform(.12, .4))
                continue
            if rng.uniform() < .02 * area * (.5 + lv / 3) and taken.free(x, y, 3.0) and not blocks(x, y, z, 1.0, 3.0):
                put('log' if n['log'] % 3 else 'stump', x, y, 3.0, .12); n['log'] += 1; continue
            continue
        s_ = min(5.0, 1.0 + dist / 25.0)                                # far: instanced tufts, scaled so they still read; a little fewer as they grow
        if n['far'] < 80000 and rng.uniform() < 4.0 * g_ * area / s_:
            far_put(str(rng.choice(GRASS)), x, y, s_ * rng.uniform(.7, 1.4)); n['far'] += 1
            continue
        if dist < 300 and rng.uniform() < .1 * area * (.2 + lv / 3) / s_:
            far_put(str(rng.choice(SHRUB)), x, y, min(3.0, s_) * rng.uniform(.8, 1.3)); n['far'] += 1
            continue
        if rng.uniform() < .03 * area * (.15 + rk) and taken.free(x, y, 3.0) and not blocks(x, y, z, 2.0, 2.0):   # stony ground: boulder groups (the owner: our rocks never reached the background)
            far_put('boulder', x, y, rng.uniform(1.0, 2.8), .2); taken.take(x, y, 3.0); n['far'] += 1
            for j in range(int(rng.integers(4, 12))):
                a_, r_ = rng.uniform(0, 6.283), rng.uniform(1.5, 5.0); xx, yy = x + r_ * math.cos(a_), y + r_ * math.sin(a_)
                if not wet(xx, yy, 2.0): far_put('boulder', xx, yy, rng.uniform(.25, .8), .15); n['far'] += 1
            continue
        if rng.uniform() < .03 * area * rk:                               # loose scree on the stony ground
            far_put('boulder', x, y, rng.uniform(.3, .9), .15); n['far'] += 1; continue
        if dist < 200 and rng.uniform() < .004 * area * (.3 + lv / 3) and taken.free(x, y, 3.0) and not blocks(x, y, z, 1.0, 3.0):
            far_put('log' if rng.uniform() < .7 else 'stump', x, y, rng.uniform(3.0, 6.0), .1); taken.take(x, y, 3.0); n['far'] += 1; continue
        if rng.uniform() < .08 * area * patch:
            far_put('twig', x, y, min(3.0, s_) * rng.uniform(.8, 1.2), .04); n['far'] += 1; continue
        if dist < 260:
            w_ = kit.smoothstep(.46, .54, woods(x, y))
            if TPL and rng.uniform() < .03 * area * w_ and taken.free(x, y, 2.2) and not blocks(x, y, z, 18, 3) and not wet(x, y, 12.0):
                t = TPL[int(rng.integers(len(TPL)))]; s2 = rng.uniform(.75, 1.25)
                o = t.copy(); sc.collection.objects.link(o); o.location = (x, y, gz(x, y) - .3); o.rotation_euler = (0, 0, rng.uniform(0, 6.283)); o.scale = tuple(v * s2 for v in t.scale)
                out.append(o); taken.take(x, y, 2.2 * s2); n['tree'] += 1; continue
            if rng.uniform() < .002 * area and taken.free(x, y, 2.0) and not blocks(x, y, z, 12, 1):
                put('snag', x, y, 2.0, .3, rng.uniform(.8, 1.2)); n['snag'] += 1; continue
            if dist < 150 and rng.uniform() < .006 * area and taken.free(x, y, 3.0) and not blocks(x, y, z, 2.5, 2.5):
                put('boulder', x, y, 3.0, .2, target=rng.uniform(1.2, 2.6)); n['rock'] += 1
    for j, (a_, b_, r_, h_) in enumerate(stones_):                        # a drift banked against every stone, longer on the uphill side
        m_ = plants.mound(f'stonedrift{j}', SEED + j, r_ + rng.uniform(.25, .45), rng.uniform(.1, .2) * min(1.0, h_ / 2), res=.05)   # low: the v7 ones rose as dunes
        dress.settle([m_], a_, b_, rng.uniform(0, 6.283), land, .02); out.append(m_)
    # the place sits in the land: cover and rocks in a ring just outside its footprint, on the camera's side
    if FOOT[k]:
        for j in range(140):
            a_ = rng.uniform(0, 6.283); r_ = FOOT[k] + abs(rng.normal(0, 2.2)) - .8
            x, y = pc.x + r_ * math.cos(a_), pc.y + r_ * math.sin(a_)
            if wet(x, y, 2.0) or not taken.free(x, y, .16): continue
            if j % 9 == 0 and not blocks(x, y, gz(x, y), 1.0, .6): put('boulder', x, y, .5, .08, target=rng.uniform(.3, .8))
            else: put(str(rng.choice(GRASS + ['twig'])), x, y, .16, .01, rng.uniform(.9, 1.3))
    print(f'SFILL {k}: ' + ', '.join(f'{v} {q}' for q, v in n.items()), flush=True)

floaters(); bury_cones([Vector(st['pos']) for st in site['stations'] if st['id'] != 'summit' and (not ONLY or st['id'] in ONLY)])
for st in site['stations']:
    if st['id'] == 'summit' or (ONLY and st['id'] not in ONLY) or st['id'] not in PLACE: continue
    station(st)
instance_far()
root = bpy.data.objects.new('site.stationfill', None); sc.collection.objects.link(root)
for o in out:
    if not o.users_collection: sc.collection.objects.link(o)
    if o.parent is None: o.parent = root
print(f'SFILL placed {len(out)} objects in all', flush=True)
if os.environ.get('SAVE_ST'):
    f_ = os.path.join(OUT, 's5', 'stage5_st.blend'); bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('SFILL saved', f_, flush=True)
