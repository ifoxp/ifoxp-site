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
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import kit, boulder, dress, props, plants
import vignettes as vg
import trees as trees_
import waterfall as wf
sys.argv = _argv

sc = bpy.context.scene; SEED = int(os.environ.get('SFILL_SEED', 5)); STEP = int(os.environ.get('SFILL_STEP', 8))   # 8 px: a quarter of the rays (2 min, not 8); density is per m2, so the look holds
import time; T0 = time.time(); NOGROUND = []
def tick(msg): print(f'SFILL [{time.time() - T0:6.0f} s] {msg}', flush=True)
OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out')
site = json.load(open(os.path.join(OUT, 'site', 'site.json'), encoding='utf-8'))
ONLY = set(filter(None, os.environ.get('ONLY', '').split(',')))
WPX, HPX = 1920, 1080
dg = bpy.context.evaluated_depsgraph_get()
GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]
GROUND += [o for o in sc.objects if o.type == 'MESH' and 'ground' in o.name and o.parent is not None and o.parent.name == 'site.falls']   # the falls' own land (fallground)
GROUND += [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('pitpad') and not o.hide_render]   # the hero piece's snow pad (vignettes.pad, 5 m over the land at k180-k210): plans set under it were buried
GSET = set(GROUND)
BV = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in GROUND]
GZ = {}                                                                # ground heights memoised on a 5 cm grid: settle() asks ~200 points a piece,
def gz(x, y):                                                           # neighbours share cells (placement was 4-5 min of single ray casts)
    key = (round(x * 20), round(y * 20))
    if key in GZ: return GZ[key]
    GZ[key] = v_ = gz_(x, y); return v_
def gz_(x, y):
    best = None
    for t, mw, mi in BV:
        h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if h[0] is not None: z = (mw @ h[0]).z; best = z if best is None else max(best, z)
    return -50.0 if best is None else best
def land(xs, ys):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); return np.array([gz(float(a), float(b)) for a, b in zip(xs.ravel(), ys.ravel())]).reshape(xs.shape)

water = [o for o in sc.objects if o.type == 'MESH' and (o.name in ('rapids',) or o.name.startswith(('pool.', 'river', 'water'))) and not o.hide_render
         and not any(t_ in o.name for t_ in ('mist', 'fog', 'spray'))]   # river_mist is a 26 m fog box: as "water" it made the whole gorge floor wet (bare) and set the river rocks on its top
wk = []
for o in water:
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[::3]
    mw = np.array(o.matrix_world); wk += list((co @ mw[:3, :3].T + mw[:3, 3])[:, :2])
WK = KDTree(max(1, len(wk)))
for i, p in enumerate(wk): WK.insert((p[0], p[1], 0.0), i)
WK.balance()
WBV = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in water]
def water_z(x, y):                                                      # the water's surface over (x, y), or None
    best = None
    for t, mw, mi in WBV:
        h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if h[0] is None: h = t.ray_cast(mi @ Vector((x, y, -3000.0)), (mi.to_3x3() @ Vector((0, 0, 1))).normalized())   # (some water meshes face down)
        if h[0] is not None: z = (mw @ h[0]).z; best = z if best is None else max(best, z)
    return best
def wet(x, y, r):                                                       # on the water (its surface over the land) or within r of its vertices
    w_ = water_z(x, y)
    if w_ is not None and w_ > gz(x, y) - .05: return True
    return bool(wk) and WK.find((x, y, 0.0))[2] < r

def box(o):
    ms = [c for c in o.children_recursive if c.type == 'MESH' and not c.hide_render] or [o]
    return [c.matrix_world @ Vector(b) for c in ms for b in c.bound_box]
PLACE = {'stones': 'site.stones', 'tower': 'site.tower', 'falls': 'site.falls', 'portal': 'site.portal', 'house': 'site.house'}
KEEP = {'stones': ('site.bridge',)}                                     # what else a frame must keep in sight (the stones' old bridge)
FLIGHT_K = [int(f) for f in os.environ.get('FLIGHT_K', '').split(',') if f]   # flight frames dressed like stations: their camera from flight_cam.npz
if FLIGHT_K:
    fc_ = np.load(os.path.join(OUT, 'blockout', 'flight_cam.npz')); FL_LENS = float(os.environ.get('FL_LENS', sc.camera.data.lens if sc.camera else 20.0))
    site['stations'] += [{'id': f'k{f}', 'pos': list(map(float, fc_['pos'][f])), 'quat': list(map(float, fc_['quat'][f])), 'lens': FL_LENS} for f in FLIGHT_K]
    if ONLY: ONLY |= {f'k{f}' for f in FLIGHT_K}                         # the stations named in ONLY dressed too: one world for stills, hops and the flight
HOP_LANE = np.zeros((0, 3))
if FLIGHT_K and os.environ.get('HOP_CAMS') and os.path.exists(os.environ['HOP_CAMS']):   # hopshots.py HOP_CAMS_OUT: the hops' cameras dressed last (the
    hc_ = json.load(open(os.environ['HOP_CAMS'])); site['stations'] += hc_['cams']; HOP_LANE = np.array(hc_['lane'])   # stations' and the flight's draws
    if ONLY: ONLY |= {c['id'] for c in hc_['cams']}                     # stay theirs) and their lanes kept clear like the flight's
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
HRNG, FAR_N = np.random.default_rng(SEED + 1000), {}                    # the hops' own numbers for their far variants; FAR's sizes before the hops
if vg._srcs is None: vg._srcs = boulder.sources()
LOGS = props.scans(props.LOGS)
if vg._branches is None: vg._branches = props.scans(props.BRANCHES)
GRASS = ['tuft', 'tuft', 'tuft', 'matted', 'matted', 'plume', 'bracken', 'tuft', 'matted', 'plume', 'bracken', 'umbel']   # dry grass leads (the refs: gold tufts through snow); umbels rare (the critic: 80 identical puffs read as tiling)
SHRUB = ['bush', 'juniper', 'rosehip', 'dwarf', 'lingon', 'sapling']
POOLN = {'tuft': 12, 'matted': 6, 'plume': 4, 'umbel': 4, 'bracken': 4, 'bush': 6, 'juniper': 5, 'rosehip': 4, 'dwarf': 4, 'lingon': 4, 'sapling': 3}
def build(kind):
    if kind == 'boulder': return POOL.get('boulder', 10, lambda sd: (lambda r_, ps, sz: ([r_, *ps], sz))(*boulder.boulder(vg._srcs[sd % len(vg._srcs)], sd)))
    if kind == 'twig': return POOL.get('twig', 6, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.branch(vg._branches[sd % len(vg._branches)], sd)))
    if kind == 'log': return POOL.get('log', 4, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.log(LOGS[sd % len(LOGS)], sd)))
    if kind == 'stump': return POOL.get('stump', 3, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.stump(sd)))
    if kind == 'snag': return POOL.get('snag', 4, lambda sd: (lambda tp, H: ([tp[0], *tp[1]], H))(*trees_.SPECIES['snag'](sd % 99 + 1)))
    return POOL.get(kind, POOLN.get(kind, 4), lambda sd, k_=kind: (lambda o, ps, sz: ([o, *ps], sz))(*getattr(plants, k_)(sd)))
ROUTE_K = None
if FLIGHT_K:                                                            # the flight must not hit what we dress for it - but only what rises into its
    PATH = fc_['pos']                                                   # way: the lane is 3D (low cover under the camera is fine; the first lane kept
    ROUTE_K, ROUTE2 = KDTree(len(PATH)), KDTree(len(PATH))              # the whole floor 5 m round the path bare, the wood and the gorge read empty)
    for i_, p_ in enumerate(PATH): ROUTE_K.insert(tuple(p_), i_); ROUTE2.insert((p_[0], p_[1], 0.0), i_)
    ROUTE_K.balance(); ROUTE2.balance()
HOP_K = None
if len(HOP_LANE):                                                       # the hops' lanes: kept clear by the flight's and the hops' own dressing, not the
    HOP_K, HOP2 = KDTree(len(HOP_LANE)), KDTree(len(HOP_LANE))          # stations' (a hop starts at a station's lens - its own grass would go)
    for i_, p_ in enumerate(HOP_LANE): HOP_K.insert(tuple(p_), i_); HOP2.insert((p_[0], p_[1], 0.0), i_)
    HOP_K.balance(); HOP2.balance()
def lane_hit(K3, K2, P, x, y, z, g, r):
    if K3.find((x, y, z))[2] < 1.2 + r: return True
    return any(d_ < 5.0 + r and z > P[i_][2] - min(1.2, .5 * max(0.0, P[i_][2] - g)) for _c, i_, d_ in K2.find_range((x, y, 0.0), 5.0 + r))
def in_lane(x, y, r=0.0, top=None):
    """Would a piece at (x, y) with radius r and top height `top` (world z) stand in the camera's way? Near the path
    in plan (5 m + r) it may stay only if its top is under the camera by half the camera's height over this ground (at
    most 1.2 m); nothing within 1.2 m + r of the lens at all. (4 m, then 2.2 m, swept the hero pad bare at k180, and so
    did a flat 1.2 m: the camera skims 1.2 m over the pad there - nothing at all could stand under it.)"""
    if ROUTE_K is None or CUR['plan']: return False
    g = gz(x, y); z = g if top is None else top
    return lane_hit(ROUTE_K, ROUTE2, PATH, x, y, z, g, r) or (HOP_K is not None and CUR['k'] not in PLACE and lane_hit(HOP_K, HOP2, HOP_LANE, x, y, z, g, r))
LANE = {}                                                               # kind -> pieces the lane turned away (printed per station)
VIEWS, CUR = {}, {'k': None, 'plan': False}
HOP_OF = lambda k: str(k).startswith('H.')                              # hopshots.py's cameras: H.<a>-<b>.<iii>                                            # the station cameras: one world dresses every station and flight frame, so a
def view_guard(st):                                                     # piece placed for one frame must stay out of the OTHER stations' frames in front
    CAM_ = Vector(st['pos']); Q_ = Quaternion(st['quat']); TX_ = 18.0 / st['lens']; TY_ = TX_ * HPX / WPX   # of their place (the portal's low camera
    F_, R_, U_ = Q_ @ Vector((0, 0, -1)), Q_ @ Vector((1, 0, 0)), Q_ @ Vector((0, 1, 0))                       # saw a wall of umbels; the stones lost their bridge)
    def to_px(p):
        d = Vector(p) - CAM_; z = d.dot(F_)
        return None if z <= .1 else (WPX / 2 * (1 + d.dot(R_) / z / TX_), HPX / 2 * (1 - d.dot(U_) / z / TY_), z)
    po = sc.objects.get(PLACE.get(st['id'], '')); dmax = max([q[2] for q in (to_px(p) for p in (box(po) if po else [])) if q] or [25.0]) + 15.0
    subs = []                                                           # the screen boxes of its place and what it keeps (the stones' bridge)
    for o in [po] + [sc.objects.get(n_) for n_ in KEEP.get(st['id'], ())]:
        q_ = [q for q in (to_px(p) for p in (box(o) if o else [])) if q]
        if q_: subs.append((min(q[0] for q in q_) - 30, max(q[0] for q in q_) + 30, min(q[1] for q in q_) - 30, max(q[1] for q in q_) + 10, max(q[2] for q in q_)))
    def inside(x, y, z, h, r=.5, deep=40.0, subj=False):               # r: the piece's reach - a far plume beside the portal's lens leant its
        if (Vector((x, y, z + h * .5)) - CAM_).length < 2.0 + r + h * .5: return True   # leaves over the frame though its base and top were out
        a_, b_ = to_px((x, y, z)), to_px((x, y, z + h)); qs = [q for q in (a_, b_) if q]
        if not qs: return False
        pad = r * WPX / 2 / TX_ / min(q[2] for q in qs)                 # the reach in pixels at that depth
        if subj:                                                        # another station's own piece: only if it stands in front of this one's place
            return bool(a_ and b_) and any(a_[2] < d and a_[0] + pad > x0 and a_[0] - pad < x1 and b_[1] < y1 and a_[1] > y0 for x0, x1, y0, y1, d in subs)
        if min(q[2] for q in qs) > max(dmax, deep): return False        # plants: 250 m (at 40 the flight's far reeds, 3-4 m at 50-70 m, stood in the portal's frame); trees and rocks 40 (at 250 the stones lost the wood behind their bridge)
        if len(qs) == 2 and abs(qs[0][1] - qs[1][1]) + 2 * pad < 30: return False   # too small there to hide anything (all the tower's grass went, seen far off from the stones)
        return any(-40 - pad < q[0] < WPX + 40 + pad and -40 - pad < q[1] < HPX + 40 + pad for q in qs)
    return inside
def others_see(x, y, z, h, r=.5, deep=40.0):                         # a station's own dressing only keeps off the others' lenses and places (it turned
    if HOP_OF(CUR['k']): deep = 1e9                                     # a hop's dressing keeps out of the stations' frames at any depth (v8: a hop's fir stood in the portal's)
    return any(f(x, y, z, h, r, deep, CUR['k'] in PLACE) for k_, f in VIEWS.items() if k_ != CUR['k'])   # away the hut's stumps, and every draw after shifted)
def put(kind, x, y, r, sink=.02, scale=1.0, rz=None, target=None, mode='min', ground=None):
    h_ = .8 if kind == 'log' else .25 * scale if kind == 'twig' else (target or 1.0 * scale) * .9   # a log's target is its length, a twig lies too (every planned log read as a 9 m post and the lane dropped it)
    if in_lane(x, y, r, gz(x, y) + h_):
        if kind in ('boulder', 'log', 'stump', 'snag', 'juniper', 'sapling') or target or in_lane(x, y, r, gz(x, y) + h_ * .45):
            LANE[kind] = LANE.get(kind, 0) + 1; return
        scale *= .45                                                    # low cover under the camera's path: a smaller tuft, not none (k180: the camera
                                                                        # skims 1.2 m over the hero pad - every tuft there was turned away, the floor read bare)
    if others_see(x, y, gz(x, y), h_, r + .3 * h_, 40.0 if kind in ('boulder', 'log', 'stump', 'snag') else 250.0): LANE['view:' + kind] = LANE.get('view:' + kind, 0) + 1; return
    objs, size = build(kind)                                           # target: the piece's size in m (boulders come in any size)
    for o in [o for o in objs if any(t_ in o.name for t_ in ('mound', 'sheet', 'drift', 'collar'))]:   # no snow skirts: they read as flat white plates
        objs.remove(o); bpy.data.objects.remove(o)                       # round every plant (the owner, v7); sunk a little deeper instead
    sink += .03
    if target: scale = target / max(size, .05)
    dress.settle(objs, x, y, rng.uniform(0, 2 * math.pi) if rz is None else rz, ground or land, sink, scale, mode); out.extend(objs); taken.take(x, y, r)

FAR = {}                                                              # kind -> [(x, y, z, rz, scale)]: the far tufts, instanced
def far_put(kind, x, y, s, sink=.03):
    rz = rng.uniform(0, 6.283)                                          # drawn first: a turned-away tuft must not shift the station's later draws
    if kind == 'plume': s = min(s, 1.8)                                  # the tall reed: at 3-4x (50 m off) it stood 3 m - a reed bed by the stones
    if not in_lane(x, y, s * .3, gz(x, y) + s * .8) and not others_see(x, y, gz(x, y), s * .8, s * .5, 40.0 if kind in ('boulder', 'log', 'stump', 'snag') else 250.0): FAR.setdefault(kind, []).append((x, y, gz(x, y) - sink * s, rz, s))
SIZED = ('boulder', 'log', 'stump')                                    # their scale is a size in m: divided by the variant's own size
def instance_far(nvar=3):
    """The far cover as Geometry Nodes instances: a point cloud per (kind, variant), each point a whole plant from a
    hidden source collection - 80 000 tufts cost the memory of a few dozen (the object way choked Blender)."""
    src = bpy.data.collections.new('sfill.src'); sc.collection.children.link(src)
    bpy.context.view_layer.layer_collection.children[src.name].exclude = True
    for kind, pts in FAR.items():
        P = np.array(pts, np.float32); n0 = FAR_N.get(kind, len(P))     # the hops' points draw their variants apart: the stations' and the flight's keep theirs
        part = np.concatenate([rng.integers(0, nvar, n0), HRNG.integers(0, nvar, len(P) - n0)])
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

SOFT = lambda ob: ob not in GSET and (any(t_ in ob.name.lower() for t_ in ('fog', 'mist', 'haze', 'shaft', 'cloud', 'spray')) or (ob.type == 'MESH' and ob.data.materials and ob.data.materials[0] and ob.data.materials[0].node_tree and any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].links and not n.inputs['Surface'].links for n in ob.data.materials[0].node_tree.nodes)))   # volumes only (never the ground: its material carries a volume output too - every ray went through it, 0 samples)

def station(st):
    k = st['id']; CUR['k'] = k; CAM = Vector(st['pos']); Q = Quaternion(st['quat']); TX = 18.0 / st['lens']; TY = TX * HPX / WPX
    FWD, RT, UP = Q @ Vector((0, 0, -1)), Q @ Vector((1, 0, 0)), Q @ Vector((0, 1, 0))
    def to_px(p):
        d = Vector(p) - CAM; z = d.dot(FWD)
        return None if z <= .1 else (WPX / 2 * (1 + d.dot(RT) / z / TX), HPX / 2 * (1 - d.dot(UP) / z / TY), z)
    po = sc.objects.get(PLACE.get(k, '')); pts = box(po) if po else []
    pc = sum(pts, Vector()) / len(pts) if pts else CAM + FWD * 30
    def sub_box(o, far=False):                                          # the screen box of a thing to keep in sight, and how deep it lies
        px_ = [q for q in (to_px(p) for p in box(o)) if q]
        return (min(q[0] for q in px_) - 30, max(q[0] for q in px_) + 30, min(q[1] for q in px_) - 30, max(q[1] for q in px_) + 10, (max if far else min)(q[2] for q in px_)) if px_ else None
    SUBS = [b_ for b_ in [sub_box(po) if po else None] + [sub_box(sc.objects[n_], True) for n_ in KEEP.get(k, ()) if n_ in sc.objects] if b_]
    def blocks(x, y, z, h, r):                                          # would it stand in front of the place (or what the frame keeps) on screen?
        a, b = to_px((x, y, z)), to_px((x, y, z + h))
        if not a or not b: return False
        w = max(3.0, r / a[2] / TX * WPX / 2)
        return any(a[2] < d and a[0] + w > x0 and a[0] - w < x1 and b[1] < y1 and a[1] > y0 for x0, x1, y0, y1, d in SUBS)
    def own(x, y): return FOOT.get(k, 0) and math.hypot(x - pc.x, y - pc.y) < FOOT[k]
    # the bare ground in frame: a ray every STEP px, kept where the first hit is the ground and not too steep
    spots = []; pa = (2 * TX / WPX * STEP) ** 2
    cache = os.path.join(OUT, 'site', f'rays_{k}_{STEP}.npz'); key = np.array([*CAM, *Q, st['lens'], STEP], np.float64)   # the ray stage takes 8 min:
    hit_ = os.path.exists(cache) and np.allclose(np.load(cache)['key'], key)
    if hit_:                                                 # kept per camera and step
        spots = [tuple(r_) for r_ in np.load(cache)['spots']]; print(f'SFILL {k}: rays from the cache', flush=True)
    for py in (range(STEP // 2, HPX, STEP) if not spots else ()):
        if py % (HPX // 4) < STEP: print(f'SFILL {k}: rays at row {py}/{HPX}', flush=True)
        for px in range(STEP // 2, WPX, STEP):
            d = (FWD + RT * ((px / WPX * 2 - 1) * TX) + UP * ((1 - py / HPX * 2) * TY)).normalized()
            best = None                                                 # the ground itself, straight from its BVH (fog boxes, spray and mist
            for t, mw, mi in BV:                                        # are not in it: the falls' and the portal's cameras sit inside layers of them)
                h = t.ray_cast(mi @ CAM, (mi.to_3x3() @ d).normalized())
                if h[0] is not None:
                    w_ = mw @ h[0]
                    if best is None or (w_ - CAM).length < (best[0] - CAM).length: best = (w_, (mw.to_3x3() @ h[1]).normalized())
            if best is None: continue
            loc, nrm = best
            if nrm.z < .35: continue                                    # steep slopes too (the hill right of the bridge stood bare)
            hit, l2, _n, _i, ob, _m = sc.ray_cast(dg, CAM, d, distance=(loc - CAM).length - .5)   # in front of it: a cliff, a tree, a building?
            if hit and ob not in GSET and not SOFT(ob): continue        # (a fog box in front does not hide it)
            dist = (loc - CAM).length; area = pa * dist * dist / max(.15, -d.dot(nrm))
            spots.append((loc.x, loc.y, loc.z, dist, area, px, py))
    if spots and not hit_: np.savez(cache, key=key, spots=np.array(spots))   # a moved camera (a hop's new path) writes its rays anew
    tick(f'{k}: {len(spots)} ground samples')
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
        if po and math.hypot(x - pc.x, y - pc.y) < FOOT.get(k, 0) + 12 + (14 if k == 'stones' else 0): lv = max(lv, 2)
        return lv
    def clear(x, y): return any(math.hypot(x - a_, y - b_) < r_ + (1.5 if h_ > 1.6 else 2.6) for a_, b_, r_, h_ in stones_)   # an oval of snow round every stone, wider round the small ones: all nine read
    LEVEL = (0.0, .8, 2.5, 5.0)                                         # tufts a m2 inside a patch, per level (v10's left read overgrown: the owner)
    PLAN = None; pf = os.environ.get('PLAN', '').replace('{k}', k)
    if pf and os.path.exists(pf): PLAN = json.load(open(pf, encoding='utf-8')); print(f'SFILL {k}: plan {pf}, {len(PLAN.get("items", []))} items', flush=True)
    def ground_at(px, py):                                              # the plan's pixel -> the ground under it (past trees, fog, plants)
        d = (FWD + RT * ((px / WPX * 2 - 1) * TX) + UP * ((1 - py / HPX * 2) * TY)).normalized(); o_ = CAM.copy()
        for _ in range(30):
            hit, loc, nrm, _i, ob, _m = sc.ray_cast(dg, o_, d, distance=900.0)
            if not hit: return None
            if ob in GSET: return loc
            top_ = ob
            while top_.parent is not None: top_ = top_.parent
            if ob in water: return loc                                 # the water's surface: rocks planned there stand in the river right here (the ray went on to the bed further along)
            soft = any(t_ in ob.name.lower() for t_ in ('fog', 'mist', 'haze', 'shaft', 'cloud', 'spray', 'water', 'pool', 'rapids', 'river'))
            if not soft and nrm.z > .3 and ob.type == 'MESH' and not ob.name.startswith(('tree', 'snag')) and top_.name not in ('site.fill', 'site.stationfill') and ob not in out \
                    and top_.name in ('site.falls', 'site.bridge') and ('ground' in ob.name or nrm.z > .6):   # the falls' own land and the cliff's ledges: ground too
                GSET.add(ob); BV.append((BVHTree.FromObject(ob, dg), ob.matrix_world.copy(), ob.matrix_world.inverted())); GZ.clear(); return loc
            o_ = loc + d * .02
        return None
    PATHS = []                                                          # bare trodden strips, as world segments
    for pl in (PLAN or {}).get('paths', []):
        g_ = [ground_at(*q) for q in pl]; g_ = [q for q in g_ if q]
        PATHS += [(g_[i], g_[i + 1]) for i in range(len(g_) - 1)]
    def on_path(x, y, w=1.1):
        for a_, b_ in PATHS:
            ab = Vector((b_.x - a_.x, b_.y - a_.y)); ap = Vector((x - a_.x, y - a_.y)); t_ = max(0.0, min(1.0, ap.dot(ab) / max(ab.length_squared, 1e-6)))
            if (ap - ab * t_).length < w: return True
        return False
    ZONES_PX = (PLAN or {}).get('density', [])
    def plan_level(px, py):
        for z_ in ZONES_PX:
            if math.hypot(px - z_['px'], py - z_['py']) < z_['radius_px']: return int(z_['level'])
        return 1
    def cluster(kind, x, y, count, spread, dist, sat=True):
        """Gather `count` pieces round (x, y), dense in the middle (the refs: cover gathers at rock feet and trunks)."""
        for _ in range(int(count)):
            for _t in range(6):
                u, v = rng.normal(0, spread * .5), rng.normal(0, spread * .5); xx, yy = x + u, y + v
                if not (clear(xx, yy) or on_path(xx, yy) or wet(xx, yy, 1.5)) and taken.free(xx, yy, .15): break
            else: continue
            kd = str(rng.choice(GRASS)) if kind == 'grass' else 'bracken' if kind == 'fern' else str(rng.choice(SHRUB)) if kind == 'shrubs' else kind
            if kd == 'boulder': put('boulder', xx, yy, .3, .05, target=rng.uniform(.12, .5))
            else: put(kd, xx, yy, .15, .01, rng.uniform(.7, 1.4) * (1.0 + dist / 30.0))
    def tree_at(x, y, H):
        if in_lane(x, y, 2.0, gz(x, y) + H) or others_see(x, y, gz(x, y), H, H * .3): return
        t = max(TPL, key=lambda t_: -abs(t_.dimensions.z - H)) if TPL else None
        if not t: return
        s2 = H / max(t.dimensions.z, 1.0); o = t.copy(); sc.collection.objects.link(o); o.location = (x, y, gz(x, y) - .45)
        o.rotation_euler = (0, 0, rng.uniform(0, 6.283)); o.scale = tuple(v * s2 for v in t.scale); out.append(o); taken.take(x, y, 1.5)
    def hero_fit(objs, base, min_px):
        """A hero must read: at least min_px tall on screen (scaled up round its base, at most x3) and its top seen from
        the lens (raised a third of its height if the slope or a tree hides it). v10's hill rocks came out as pebbles."""
        def box_():
            P_ = [dress.wm(o_) @ Vector(b_) for o_ in objs if o_.type == 'MESH' for b_ in o_.bound_box]
            return P_, max(p_.z for p_ in P_), min(p_.z for p_ in P_)
        roots = [o_ for o_ in objs if o_.parent is None or o_.parent not in objs]
        def move(M_):
            for o_ in roots: o_.matrix_basis = M_ @ o_.matrix_basis
        P_, top, bot = box_(); c_ = sum(P_, Vector()) / len(P_)
        a_, b_ = to_px((c_.x, c_.y, bot)), to_px((c_.x, c_.y, top)); h_px = (a_[1] - b_[1]) if a_ and b_ else 0
        if 0 < h_px < min_px:
            f_ = min(3.0, min_px / h_px); B_ = Vector((base.x, base.y, bot))
            move(Matrix.Translation(B_) @ Matrix.Diagonal((f_, f_, f_, 1)) @ Matrix.Translation(-B_))
            P_, top, bot = box_()
        dg_ = bpy.context.evaluated_depsgraph_get(); tp = Vector((c_.x, c_.y, top - .1)); d_ = (tp - CAM)
        hit, loc, _n, _i, ob, _m = sc.ray_cast(dg_, CAM, d_.normalized(), distance=d_.length - .2)
        if hit and ob in GSET: move(Matrix.Translation((0, 0, (top - bot) / 3)))
        print(f'SFILL hero fit: {h_px:.0f} px tall, x{min_px / h_px if 0 < h_px < min_px else 1:.2f}, hidden {bool(hit and ob in GSET)}', flush=True)
    CUR['plan'] = k in PLACE                                            # a station's own plan beats the flight lane: the flight passes 2.3 m from the
    for it in (PLAN or {}).get('items', []):                            # hut's lens and flattened its framing rocks - the flight rises over them instead
        g = ground_at(it['px'], it['py'])
        if g is None: print('SFILL plan: no ground at', it['px'], it['py'], it['kind'], flush=True); NOGROUND.append((k, it['kind'], it['px'], it['py'])); continue
        if wet(g.x, g.y, 1.5) and not it.get('edge') and it['kind'] not in ('boulder', 'outcrop', 'scree'):   # on the water: to the nearest bank (rocks and edge items stay in it)
            for r_ in np.arange(1.0, 12.0, 1.0):
                bk = next(((g.x + r_ * math.cos(a_), g.y + r_ * math.sin(a_)) for a_ in np.linspace(0, 6.283, 16, endpoint=False) if not wet(g.x + r_ * math.cos(a_), g.y + r_ * math.sin(a_), 1.5)), None)
                if bk: g = Vector((bk[0], bk[1], gz(*bk))); break
        n0 = len(out)
        HT = {'boulder': 1.3, 'outcrop': .8, 'fir': 1.0, 'larch': 1.0, 'snag': 1.0, 'juniper': 1.0}   # top over the ground, x size
        if ROUTE_K is not None and it['kind'] in HT and not wet(g.x, g.y, 1.5):   # a hero in the camera's lane steps aside, away from the path (k180: the camera
            sz_ = float(it.get('size', 1.0)); h_ = HT[it['kind']] * sz_; r_ = sz_ * .4   # flies 2.5 m over the pad - every planned rock there was dropped)
            for _ in range(16):
                if not in_lane(g.x, g.y, r_, gz(g.x, g.y) + h_): break
                q_ = PATH[ROUTE2.find((g.x, g.y, 0.0))[1]]; a_ = Vector((g.x - q_[0], g.y - q_[1])); a_ = a_.normalized() if a_.length > .01 else Vector((1, 0))
                g = Vector((g.x + a_.x * .5, g.y + a_.y * .5, 0)); g.z = gz(g.x, g.y)
            else: print('SFILL plan: no room beside the lane for', it['kind'], it['px'], it['py'], flush=True)
        x, y = g.x, g.y; kd = it['kind']; sz = float(it.get('size', 1.0)); cnt = int(it.get('count', 1)); spr = float(it.get('spread', 0) or 2.0); dist = (g - CAM).length
        wz_ = water_z(x, y) if kd in ('boulder', 'outcrop', 'scree') else None
        if wz_ is not None and wz_ > gz(x, y) - .05:            # a rock in the river: it rises from the bed and stands well out of the water
            sz = max(sz, 1.6); wet_land = lambda xs, ys, w=wz_, k=sz: np.maximum(land(xs, ys), w - .35 * k)
            for j in range(int(rng.integers(2, 5)) if kd != 'boulder' else 1):
                a_, r_ = rng.uniform(0, 6.283), rng.uniform(0, sz * .5 if kd != 'boulder' else 0); put('boulder', x + r_ * math.cos(a_), y + r_ * math.sin(a_), .5, 0, target=sz * rng.uniform(.6, 1.1), mode='median', ground=wet_land)
            print(f'SFILL plan {kd} in the river at {it["px"]},{it["py"]}: water z {wz_:.1f}', flush=True); continue
        if kd == 'boulder':
            put('boulder', x, y, sz * .6, sz * .04, target=sz * 1.3, mode='median'); cluster('grass', x, y, rng.integers(5, 12), sz * 1.2, dist); cluster('boulder', x, y, rng.integers(3, 8), sz * 1.4, dist)   # median, barely sunk: v8's heroes sank to their tops on the slopes
        elif kd == 'outcrop':
            for j in range(int(rng.integers(3, 7))):
                a_, r_ = rng.uniform(0, 6.283), rng.uniform(0, sz * .35); put('boulder', x + r_ * math.cos(a_), y + r_ * math.sin(a_), .3, sz * .03, target=sz * rng.uniform(.4, .8), mode='median')
            cluster('grass', x, y, rng.integers(8, 18), sz * .9, dist); cluster('boulder', x, y, rng.integers(6, 14), sz * 1.0, dist); cluster('shrubs', x, y, rng.integers(1, 4), sz, dist)
        elif kd == 'scree': cluster('boulder', x, y, cnt, spr, dist)
        elif kd in ('log', 'stump', 'snag'):
            rz = None
            if it.get('aim_px') and (ga := ground_at(*it['aim_px'])) is not None: rz = math.atan2(ga.y - y, ga.x - x)   # the trunk points where the plan says
            put(kd, x, y, 1.0, .12 if kd == 'log' else .2, rz=rz, target=sz if kd == 'log' else None); cluster('grass', x, y, rng.integers(4, 10), 1.5, dist)
        elif kd == 'deadfall':
            for j in range(max(2, cnt)): put('log', x + rng.normal(0, spr * .3), y + rng.normal(0, spr * .3), .5, .12, target=rng.uniform(4, 9))
            cluster('fern', x, y, rng.integers(4, 10), spr, dist)
        elif kd in ('fir', 'larch'): tree_at(x, y, sz); cluster('fern' if rng.uniform() < .5 else 'shrubs', x, y, rng.integers(2, 6), 2.5, dist)
        elif kd == 'juniper': put('juniper', x, y, .6, .03, target=sz)
        elif kd in ('shrubs', 'grass', 'fern'): cluster(kd, x, y, cnt, spr, dist)
        elif kd == 'drift':
            rr = [gz(x + r_ * math.cos(a_), y + r_ * math.sin(a_)) for r_ in (sz * .5, sz * 1.7) for a_ in np.linspace(0, 6.283, 12, endpoint=False)]   # the mound's apron reaches 3.4x its radius
            if max(rr) - min(rr) > .35 * sz: print('SFILL plan: drift on a cliff skipped at', it['px'], it['py'], flush=True); continue   # bent onto a cliff it hung down the wall as a white sheet (falls draft)
            m_ = plants.mound(f'plandrift{len(out)}', SEED + len(out), sz * .5, .3, res=.06); dress.settle([m_], x, y, rng.uniform(0, 6.283), land, .02); out.append(m_)
        if kd in ('boulder', 'outcrop') and len(out) > n0: hero_fit(out[n0:], g, 70 if kd == 'outcrop' else 45)
        if kd in ('boulder', 'outcrop', 'log', 'fir', 'larch') and len(out) > n0:
            o_ = out[n0]; bb = [dress.wm(o_) @ Vector(b_) for b_ in o_.bound_box]
            print(f'SFILL plan {kd} at {it["px"]},{it["py"]}: {o_.name} ground z {gz(x, y):.1f}, box z {min(p_.z for p_ in bb):.1f}..{max(p_.z for p_ in bb):.1f}, {len(out) - n0} pieces', flush=True)
    CUR['plan'] = False
    if PLAN: print(f'SFILL {k}: plan placed, {len(PATHS)} path segments', flush=True)
    n = dict(grass=0, shrub=0, rock=0, log=0, snag=0, tree=0, twig=0, far=0)
    for i in rng.permutation(len(spots)):
        x, y, z, dist, area, px, py = spots[i]
        x += rng.uniform(-.5, .5) * math.sqrt(area); y += rng.uniform(-.5, .5) * math.sqrt(area)
        if own(x, y) or clear(x, y) or wet(x, y, 2.5 if dist < 40 else 8.0) or dist < 1.2 or (PLAN and on_path(x, y)): continue
        lv = plan_level(px, py) if PLAN else level(x, y); patch = .25 + .75 * kit.smoothstep(.42, .58, cover(x, y)) * (1.0 if lv < 3 else 1.6); g_ = LEVEL[lv] * patch   # never quite empty between patches
        rk = kit.smoothstep(.5, .6, rocky(x, y)); wood_floor = TK.find((x, y, 0.0))[2] < 6.0 if TREES_XY else False
        if wood_floor and dist < 120 and rng.uniform() < .03 * area * lv / 2 and taken.free(x, y, .5):   # under the trees: junipers, bracken, saplings, deadfall (the critic)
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
            if not PLAN and rng.uniform() < .1 * area * (.4 + lv / 3 + rk) and taken.free(x, y, 2.5) and not blocks(x, y, z, 1.8, 1.5):   # a boulder group: one large, scree round it
                put('boulder', x, y, 2.5, .25, target=rng.uniform(.9, 2.6)); n['rock'] += 1
                for j in range(int(rng.integers(5, 14))):
                    a_, r_ = rng.uniform(0, 6.283), rng.uniform(1.0, 3.0); xx, yy = x + r_ * math.cos(a_), y + r_ * math.sin(a_)
                    if taken.free(xx, yy, .3) and not wet(xx, yy, 2.0) and not clear(xx, yy): put('boulder', xx, yy, .3, .06, target=rng.uniform(.12, .4))
                continue
            if not PLAN and rng.uniform() < .02 * area * (.5 + lv / 3) and taken.free(x, y, 3.0) and not blocks(x, y, z, 1.0, 3.0):
                put('log' if n['log'] % 3 else 'stump', x, y, 3.0, .12); n['log'] += 1; continue
            continue
        s_ = min(5.0, 1.0 + dist / 25.0)                                # far: instanced tufts, scaled so they still read; a little fewer as they grow
        if n['far'] < 80000 and rng.uniform() < 4.0 * g_ * area / s_:
            kf = str(rng.choice(GRASS)); f_ = s_ * rng.uniform(.7, 1.4)    # (the draws in the solo run's order) a far tuft is 1-5x: a reed bed hid the bridge
            if not blocks(x, y, z, f_ * .8, f_ * .4): far_put(kf, x, y, f_); n['far'] += 1
            continue
        if dist < 300 and rng.uniform() < .1 * area * (.2 + lv / 3) / s_:
            kf = str(rng.choice(SHRUB)); f_ = min(3.0, s_) * rng.uniform(.8, 1.3)
            if not blocks(x, y, z, f_ * .8, f_ * .5): far_put(kf, x, y, f_); n['far'] += 1
            continue
        if PLAN: continue                                                 # a plan places the far rocks, logs and trees itself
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
            if TPL and rng.uniform() < .03 * area * w_ and taken.free(x, y, 2.2) and not blocks(x, y, z, 18, 3) and not wet(x, y, 12.0) and not (HOP_OF(k) and others_see(x, y, z, 18, 3)) and not (HOP_K is not None and k not in PLACE and lane_hit(HOP_K, HOP2, HOP_LANE, x, y, gz(x, y) + 18.0, gz(x, y), 3.0)):
                t = TPL[int(rng.integers(len(TPL)))]; s2 = rng.uniform(.75, 1.25)
                o = t.copy(); sc.collection.objects.link(o); o.location = (x, y, gz(x, y) - .3); o.rotation_euler = (0, 0, rng.uniform(0, 6.283)); o.scale = tuple(v * s2 for v in t.scale)
                out.append(o); taken.take(x, y, 2.2 * s2); n['tree'] += 1; continue   # (a tree in a hop's lane sent portal>house 55 -> 171 m up, v8)
            if rng.uniform() < .002 * area and taken.free(x, y, 2.0) and not blocks(x, y, z, 12, 1):
                put('snag', x, y, 2.0, .3, rng.uniform(.8, 1.2)); n['snag'] += 1; continue
            if dist < 150 and rng.uniform() < .006 * area and taken.free(x, y, 3.0) and not blocks(x, y, z, 2.5, 2.5):
                put('boulder', x, y, 3.0, .2, target=rng.uniform(1.2, 2.6)); n['rock'] += 1
    for j, (a_, b_, r_, h_) in enumerate(stones_):                        # a drift banked against every stone, longer on the uphill side
        m_ = plants.mound(f'stonedrift{j}', SEED + j, r_ + rng.uniform(.4, .6), rng.uniform(.22, .35) * min(1.0, h_ / 2), res=.05)   # reads at 30 m (v10's were lost), lower than v7's dunes
        dress.settle([m_], a_, b_, rng.uniform(0, 6.283), land, .02); out.append(m_)
    # the place sits in the land: cover and rocks in a ring just outside its footprint, on the camera's side
    if FOOT.get(k, 0):
        for j in range(140):
            a_ = rng.uniform(0, 6.283); r_ = FOOT[k] + abs(rng.normal(0, 2.2)) - .8
            x, y = pc.x + r_ * math.cos(a_), pc.y + r_ * math.sin(a_)
            if wet(x, y, 2.0) or not taken.free(x, y, .16): continue
            if j % 9 == 0 and not blocks(x, y, gz(x, y), 1.0, .6): put('boulder', x, y, .5, .08, target=rng.uniform(.3, .8))
            else: put(str(rng.choice(GRASS + ['twig'])), x, y, .16, .01, rng.uniform(.9, 1.3))
    print(f'SFILL {k}: ' + ', '.join(f'{v} {q}' for q, v in n.items()) + (f'; the lane turned away {LANE}' if LANE else ''), flush=True); LANE.clear()

floaters(); bury_cones([Vector(st['pos']) for st in site['stations'] if st['id'] != 'summit' and not HOP_OF(st['id']) and (not ONLY or st['id'] in ONLY)])
VIEWS.update({st['id']: view_guard(st) for st in site['stations'] if st['id'] in PLACE and (not ONLY or st['id'] in ONLY)})
RNG0 = rng.bit_generator.state                                         # each station draws the numbers of its own solo run (station.sh, approved): in
for st in site['stations']:                                             # one world the earlier stations' draws had swapped its rocks and reeds
    if st['id'] == 'summit' or (ONLY and st['id'] not in ONLY) or (st['id'] not in PLACE and not FLIGHT_K): continue
    if st['id'] in PLACE: rng.bit_generator.state = RNG0; POOL.v = {}
    if HOP_OF(st['id']) and not FAR_N: FAR_N.update({k_: len(v_) for k_, v_ in FAR.items()}); RNG_HOP = rng.bit_generator.state   # the hops come last: what follows
    tick(f"{st['id']} start"); station(st); tick(f"{st['id']} placed")
if FAR_N: rng.bit_generator.state = RNG_HOP                             # (the far variants) draws as without them - the stations stay as approved
instance_far(); tick('far instances')
root = bpy.data.objects.new('site.stationfill', None); sc.collection.objects.link(root)
for o in out:
    if not o.users_collection: sc.collection.objects.link(o)
    if o.parent is None: o.parent = root
print(f'SFILL placed {len(out)} objects in all', flush=True)
if os.environ.get('SAVE_ST'):
    f_ = os.path.join(OUT, 's5', os.environ.get('SFILL_SAVE', 'stage5_st') + '.blend'); bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('SFILL saved', f_, flush=True)

if os.environ.get('SFILL_CHECK'):                                          # the 1-minute check before a render: is the plan there, did it land
    for st in site['stations']:
        k = st['id']
        if st['id'] == 'summit' or (ONLY and k not in ONLY): continue
        pf = os.environ.get('PLAN', '').replace('{k}', k)
        print(f'CHECK {k}: plan {"found" if pf and os.path.exists(pf) else "MISSING: " + pf}', flush=True)
    print(f'CHECK placed {len(out)} objects; no ground for {len(NOGROUND)} plan items {NOGROUND[:8]}', flush=True)
    raise SystemExit
