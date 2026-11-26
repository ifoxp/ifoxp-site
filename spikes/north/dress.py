# Zone dressing (stage 4): fills the ground along the camera route with the approved kits, by rules, not by hand.
#   dress(sc, route, land, frames, trees_xy, seed, house=None)  -> list of objects placed
# Layers, nearest first: ground cover (grass, dwarf shrubs, lingonberry, twigs) dense within ~8 m of the lane; snowy
# boulders in clusters and fallen logs within ~25 m; dead snags; one set piece (vignette) every ~25 m of the lane at
# 6-14 m to the side; Viking traces round the house. Only what the camera can see (ahead of it, within the frame's
# width), no two pieces overlapping, nothing on a tree, everything sunk into the terrain at its own footprint.
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import vignettes as vg
import viking, kit, trees, plants, props, boulder
sys.argv = _argv

class Spots:
    """Discs already taken on the ground (x, y, r): nothing new may overlap them."""
    def __init__(self, xy=(), r=.6): self.d = [(float(x), float(y), r) for x, y in xy]
    def free(self, x, y, r): return all((x - a) ** 2 + (y - b) ** 2 > (r + c) ** 2 for a, b, c in self.d)
    def take(self, x, y, r): self.d.append((float(x), float(y), r))

class Pool:
    """A few built variants of each kind; every placement is a linked copy (shared meshes), so hundreds of plants and
    rocks cost the memory of a dozen."""
    def __init__(self, rng): self.rng, self.v = rng, {}
    def get(self, kind, n, build):
        lst = self.v.setdefault(kind, [])
        if len(lst) < n: lst.append(build(int(self.rng.integers(1, 9999))))
        objs, size = lst[int(self.rng.integers(len(lst)))]
        m = {o: o.copy() for o in objs}
        for o, c in m.items():                                         # snow skirts get their own mesh: they are bent onto the terrain
            if c.type == 'MESH' and any(k in o.name for k in ('drift', 'mound', 'bank', 'sheet', 'collar', 'pad')): c.data = o.data.copy()
        for o, c in m.items():
            if o.parent in m: c.parent = m[o.parent]; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        return list(m.values()), size

def visible(route, frames, p, near=1.5, far=40.0, half=math.radians(48)):
    """True when p (x, y) is ahead of the camera, inside the frame's width, near..far m away, at one of the frames."""
    for f in frames:
        c = route[f]; fw = route[min(f + 3, len(route) - 1)] - route[max(f - 3, 0)]; fw = fw[:2] / (np.linalg.norm(fw[:2]) + 1e-9)
        v = np.array(p[:2]) - c[:2]; d = float(np.linalg.norm(v))
        if near < d < far and float(v @ fw) / d > math.cos(half): return True
    return False

def wm(o):
    """World matrix computed from the bases (matrix_world is stale until the depsgraph updates)."""
    return wm(o.parent) @ o.matrix_parent_inverse @ o.matrix_basis if o.parent else o.matrix_basis.copy()

def settle(objs, x, y, rz, land, sink=.05, scale=1.0, mode='min'):
    """Move a piece built at the origin to (x, y) on the terrain, turned rz and scaled: its lowest contact at the lowest
    ground under its footprint, so no corner floats on a slope (the high side sinks in instead); then every snow skirt
    is bent onto the terrain vertex by vertex (a flat one floats on a slope as a pale sheet)."""
    R = Matrix.Rotation(rz, 4, 'Z') @ Matrix.Diagonal((scale, scale, scale, 1))
    roots = [o for o in objs if o.parent is None or o.parent not in objs]
    for o in roots: o.matrix_basis = R @ o.matrix_basis
    pts = []
    for o in objs:
        if o.type != 'MESH' or o.parent is not None: continue
        M = wm(o); n = len(o.data.vertices)
        pts += [M @ o.data.vertices[i].co for i in range(0, n, max(1, n // 200))]
    if pts:
        xs = np.array([p.x for p in pts]) + x; ys = np.array([p.y for p in pts]) + y
        foot = np.array([p.z for p in pts]) < .3 * scale
        zs_ = land(xs[foot], ys[foot]) if foot.any() else land(np.array([x]), np.array([y]))
        z = float(np.min(zs_) if mode == 'min' else np.median(zs_)) - sink
        hgt = float(max(p.z for p in pts)) + sink
    else: z = float(land(np.array([x]), np.array([y]))[0]); hgt = 0.0
    for o in roots: o.matrix_basis = Matrix.Translation((x, y, z)) @ o.matrix_basis
    for o in objs:
        if o.type != 'MESH' or not any(k in o.name for k in ('drift', 'mound', 'bank', 'sheet', 'collar', 'pad')): continue
        M = wm(o)
        if abs(M[2][0]) + abs(M[2][1]) + abs(M[0][2]) + abs(M[1][2]) > 1e-3: continue   # tilted with its rock: leave it
        Mi = M.inverted(); me = o.data
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        A = np.array(M); w = co @ A[:3, :3].T + A[:3, 3]                 # numpy, not a Python loop per vertex
        flat = co[:, 2] < .012                                         # the apron dives 3 cm under the ground: no edge to see
        w[:, 2] += land(w[:, 0], w[:, 1]) - z - .03 * flat
        B = np.array(Mi); co = w @ B[:3, :3].T + B[:3, 3]; me.vertices.foreach_set('co', co.astype(np.float32).ravel()); me.update()
    return hgt

def clear_view(sc, lines, r=3.5):
    """Remove trees standing within r m of a line of sight (a station's camera to what it looks at)."""
    gone = 0
    for o in [o for o in sc.objects if o.name.startswith('tree')]:
        p = np.array(o.location[:2])
        for a, b in lines:
            a, b = np.array(a[:2]), np.array(b[:2]); t = np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)
            if np.linalg.norm(p - (a + t * (b - a))) < r: bpy.data.objects.remove(o); gone += 1; break
    print('DRESS cleared', gone, 'trees from the views', flush=True)

GROUND_MIX = (['tuft', 'twig', 'matted', 'dwarf', 'juniper', 'bush'], [.36, .26, .15, .13, .05, .05])   # dead grass and twigs lead
POOLN = {'tuft': 10, 'matted': 6, 'twig': 6}

STAMPS = []

def dress(sc, route, land, frames, trees_xy, seed=1, house=None, vignettes=True, views=(), focus=(), cam_fwd=None, house_cam=None):
    """Rules (critic, zone 1 round 1): cover in clumps of 8-20 at the feet of trunks, rocks and logs, 55 %+ of the floor
    clean snow; every trunk near the lane grounded (a snow collar and litter); one set piece in a third of every key
    shot at 7-13 m and a foreground anchor at 2.5-4 m in a lower corner; boulders as one large and 2-4 small, sunk; logs
    sunk and angled; a few snags among the live trees; Viking traces along the flight and round the house."""
    rng = np.random.default_rng(seed); out = []
    def stream(*key):                                                  # every layer (and every key shot) draws from its own stream: a change
        nonlocal rng; rng = np.random.default_rng([seed, *key]); pool.rng = rng   # in one layer never reshuffles the others
    if views: clear_view(sc, views); trees_xy = [tuple(o.location[:2]) for o in sc.objects if o.name.startswith('tree')]
    spots = Spots(trees_xy, .7); pool = Pool(rng); anchors = []; nomat = [False]
    lane = route[frames[0]:frames[-1] + 1]
    if vg._srcs is None: vg._srcs = boulder.sources()                # loaded once: a second append renames them
    if vg._branches is None: vg._branches = props.scans(props.BRANCHES)
    srcs, branches, logs = vg._srcs, vg._branches, props.scans(props.LOGS)
    half = (sc.camera.data.angle if sc.camera else math.radians(70)) / 2
    def tangent(f):
        t = route[min(f + 3, len(route) - 1)] - route[max(f - 3, 0)]; return t[:2] / (np.linalg.norm(t[:2]) + 1e-9)
    def bearing(f, ang, d):
        t = tangent(f); c, s_ = math.cos(ang), math.sin(ang); v = np.array([t[0] * c - t[1] * s_, t[0] * s_ + t[1] * c]); return route[f][:2] + v * d
    def side_point(i, off):
        c = lane[i]; t = lane[min(i + 2, len(lane) - 1)] - lane[max(i - 2, 0)]; t = t[:2] / (np.linalg.norm(t[:2]) + 1e-9)
        n = np.array([-t[1], t[0]]); return c[:2] + n * off + t * rng.uniform(-2, 2)
    def put(objs, x, y, r, rz=None, sink=.05, scale=1.0, anchor=False, mode='min', stamp=True):
        for o in [o for o in objs if o.type == 'MESH' and any(k in o.name for k in ('drift', 'mound', 'bank', 'sheet', 'collar'))]:   # no separate snow skirts: on a slope they
            objs.remove(o); bpy.data.objects.remove(o)                                                    # always show as terraces; sunk deeper instead
        h = settle(objs, x, y, rng.uniform(0, 2 * math.pi) if rz is None else rz, land, sink + .04 * scale, scale, mode)
        spots.take(x, y, r); out.extend(objs); vg.scene_link(objs)
        if r >= .25 and stamp: STAMPS.append((x, y, r, h))              # it gets a drift stamped into the terrain
        if anchor: anchors.append((x, y, r))
    def build(kind):
        if kind == 'boulder': return pool.get('boulder', 10, lambda sd: (lambda r, ps, sz: ([r, *ps], sz))(*boulder.boulder(srcs[sd % len(srcs)], sd)))
        if kind == 'twig': return pool.get('twig', 6, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.branch(branches[sd % len(branches)], sd)))
        if kind == 'log': return pool.get('log', 4, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.log(logs[sd % len(logs)], sd)))
        if kind == 'stump': return pool.get('stump', 4, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.stump(sd)))
        if kind == 'snag': return pool.get('snag', 5, lambda sd: (lambda tp, H: ([tp[0], *tp[1]], H))(*trees.SPECIES['snag'](sd % 99 + 1)))
        if kind == 'collar': return pool.get('collar', 6, lambda sd: ([plants.mound(f'collar{sd}', sd, 1.0, .12, res=.04)], 1.0))
        return pool.get(kind, POOLN.get(kind, 4), lambda sd, k_=kind: (lambda o, ps, sz: ([o, *ps], sz))(*getattr(plants, k_)(sd)))
    def rocks(cx, cy):                                              # one large and 2-4 small, sunk a fifth to two fifths
        objs, size = build('boulder'); k = rng.uniform(1.6, 2.4) / size
        if not spots.free(cx, cy, 1.2 * k * size / 2): return
        put(objs, cx, cy, k * size * .5, sink=k * size * rng.uniform(.06, .12), scale=k, anchor=True)
        for j in range(int(rng.integers(2, 5))):
            a = rng.uniform(0, 2 * math.pi); d = k * size * .5 + rng.uniform(.3, 1.0); x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
            o2, s2 = build('boulder'); k2 = rng.uniform(.45, .9) / s2
            if spots.free(x, y, k2 * s2 * .4): put(o2, x, y, k2 * s2 * .45, sink=k2 * s2 * .1, scale=k2)
    def clump(cx, cy, n, rad, near=False):
        """An oval patch: a dense core and stragglers; near the camera (5-12 m) half of it tall (dead grass, bushes, reeds)."""
        kinds, p = GROUND_MIX; mix = list(rng.choice(kinds, size=int(rng.integers(2, 4)), replace=False, p=p))
        if near: mix += ['tuft', 'bush', 'plume'][:int(rng.integers(2, 4))]
        a = rng.uniform(0, math.pi); ca, sa = math.cos(a), math.sin(a); ex = rng.uniform(1.4, 2.2)
        for j in range(n):
            core = rng.random() < .7; sd = rad * (.35 if core else .8)
            u, v = rng.normal(0, sd * ex / 1.6), rng.normal(0, sd / 1.6)
            x, y = cx + u * ca - v * sa, cy + u * sa + v * ca
            if not spots.free(x, y, .18): continue
            kind = str(rng.choice(mix)); objs, size = build(kind)
            put(objs, x, y, .18, sink=.04 if kind == 'twig' else .01)
    # 1. key shots: a set piece in the left or right third at 7-13 m, a foreground anchor at 2.5-4 m in a lower corner
    stream(1); kinds = ['rootplate', 'tallstump', 'arch', 'cluster', 'lean', 'nook']; rng.shuffle(kinds); kk = 0
    for n_, f in enumerate(focus):
        stream(1, int(f)); kk = n_; sgn = 1 if n_ % 2 == 0 else -1
        if vignettes:
            for _ in range(40):
                x, y = bearing(f, sgn * half * rng.uniform(.45, .65), rng.uniform(8, 13))
                if spots.free(x, y, 3.0): break
            else:                                                       # the wood is too dense there: make room
                x, y = bearing(f, sgn * half * .55, 10.5)
                for o in [o for o in sc.objects if o.name.startswith('tree') and math.hypot(o.location.x - x, o.location.y - y) < 3.5]: bpy.data.objects.remove(o)
                spots.d = [d_ for d_ in spots.d if math.hypot(d_[0] - x, d_[1] - y) > 3.5 + d_[2]]
            if True:
                objs, view = vg.KINDS[kinds[kk % len(kinds)]](int(rng.integers(1, 99)))
                fp = max((max(abs(v_) for v_ in (wm(o) @ o.data.vertices[i].co).xy) for o in objs if o.type == 'MESH' and o.parent is None and len(o.data.vertices)
                          for i in range(0, len(o.data.vertices), max(1, len(o.data.vertices) // 50))), default=3.0)
                c_ = route[f][:2]; dv = np.array([x, y]) - c_; dd = float(np.linalg.norm(dv))
                if dd < fp + 7: x, y = c_ + dv / dd * (fp + 7)             # its nearest part at least 7 m off
                t = tangent(f); rz = math.atan2(t[1], t[0]) + rng.uniform(-.6, .6)
                put(objs, x, y, 3.5, rz=rz, sink=.08, anchor=True); print('DRESS key vignette', kinds[kk % len(kinds)], f, flush=True); kk += 1
        for _ in range(20):                                             # fully in frame: its angular half-width inside the frame's edge
            d = rng.uniform(5, 7); k = rng.uniform(1.4, 1.9)               # and >= 10 % of the frame's width
            ang = -sgn * half * rng.uniform(.45, .65)
            if abs(ang) + math.atan(k * .5 / d) < half * .9 and spots.free(*bearing(f, ang, d), k * .5): x, y = bearing(f, ang, d); break
        else: continue
        objs, size = build('boulder'); put(objs, x, y, k * .5, sink=k * .15, scale=k / size, anchor=True)
    # 1b. 3-5 clumps >= 0.8 m across in the 5-25 m band of every key shot, not hidden behind a trunk
    tr2 = np.array(trees_xy) if len(trees_xy) else np.zeros((0, 2))
    def hidden(c_, p_):
        if not len(tr2): return False
        v = p_ - c_; L2 = float(v @ v); t = np.clip((tr2 - c_) @ v / max(L2, 1e-9), 0, 1)
        return bool(np.any(np.linalg.norm(tr2 - (c_ + t[:, None] * v), axis=1) < .6) & True)
    locked = {int(v) for v in os.environ.get('LOCK', '').split(',') if v.strip()}
    for f in focus:
        stream(2, int(f)); placed = 0; nomat[0] = int(f) not in locked
        for _ in range(60):
            if placed >= int(rng.integers(4, 6)): break
            p_ = bearing(f, rng.uniform(-.8, .8) * half, rng.uniform(5, 25))
            if hidden(route[f][:2], p_) or not spots.free(p_[0], p_[1], .9): continue
            clump(p_[0], p_[1], int(rng.integers(10, 19)), rng.uniform(.8, 1.4), near=float(np.linalg.norm(p_ - route[f][:2])) < 12); placed += 1
        for _ in range(2):                                             # two in the lower third: 4-7 m ahead
            p_ = bearing(f, rng.uniform(-.55, .55) * half, rng.uniform(4, 7))
            if spots.free(p_[0], p_[1], .9): clump(p_[0], p_[1], int(rng.integers(10, 16)), rng.uniform(.9, 1.5), near=True)
    # 2. more set pieces along the lane, one every ~14 m, alternating sides
    stream(3)
    if vignettes:
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(lane[:, :2], axis=0), axis=1))]); s_ = 1
        for at in np.arange(6, L[-1] + 8, 14):
            i = min(int(np.searchsorted(L, at)), len(lane) - 1); s_ = -s_
            for _ in range(20):
                x, y = side_point(i, s_ * rng.uniform(8, 16))
                if spots.free(x, y, 4.0) and visible(route, frames, (x, y), 4, 40): break
            else: continue
            objs, _ = vg.KINDS[kinds[kk % len(kinds)]](int(rng.integers(1, 99))); kk += 1
            put(objs, x, y, 4.0, sink=.08, anchor=True)
        for kind in ('post', 'camp'):                                  # Viking traces along the flight
            for _ in range(30):
                i = int(rng.integers(0, len(lane))); x, y = side_point(i, rng.choice([-1, 1]) * rng.uniform(5, 10))
                if spots.free(x, y, 3.0 if kind == 'camp' else .8) and visible(route, frames, (x, y), 4, 30): break
            else: continue
            objs, _ = (viking.camp if kind == 'camp' else viking.carved_post)(int(rng.integers(1, 99))); put(objs, x, y, 3.0 if kind == 'camp' else .8, sink=.1, stamp=kind != 'camp')
    # 3. boulder groups, sunk logs at an angle, snags among the trees
    stream(5)
    for c in range(int(rng.integers(10, 15))):
        i = int(rng.integers(0, len(lane))); cx, cy = side_point(i, rng.choice([-1, 1]) * rng.uniform(4, 22))
        if visible(route, frames, (cx, cy)): rocks(cx, cy)
    for _ in range(int(rng.integers(10, 15))):
        i = int(rng.integers(0, len(lane))); x, y = side_point(i, rng.choice([-1, 1]) * rng.uniform(3, 20))
        if not (spots.free(x, y, 2.0) and visible(route, frames, (x, y))): continue
        t = lane[min(i + 2, len(lane) - 1)] - lane[max(i - 2, 0)]; rz = math.atan2(t[1], t[0]) + rng.choice([-1, 1]) * math.radians(rng.uniform(15, 40))
        objs, size = build('log'); put(objs, x, y, min(size * .5, 2.5), rz=rz, sink=.12, anchor=True)
    near = [p for p in trees_xy if visible(route, frames, p, 2, 35)]
    for _ in range(int(rng.integers(12, 18))):
        if not near: break
        tx, ty = near[int(rng.integers(len(near)))]; a = rng.uniform(0, 2 * math.pi); x, y = tx + math.cos(a) * 2.5, ty + math.sin(a) * 2.5
        if spots.free(x, y, 1.0): objs, H = build('snag'); put(objs, x, y, 1.0, sink=.2, anchor=True)
    # 4. every trunk near the lane grounded: a snow collar and a little litter at its foot
    for tx, ty in near: anchors.append((tx, ty, .5))                 # trunks are anchors for litter (no collar meshes: they terrace)
    # 5. ground cover: 70 % in clumps of 8-20 at the feet of things, 30 % thin
    for (ax, ay, ar) in list(anchors):
        stream(8, int(ax * 10) % 100000, int(ay * 10) % 100000)
        if rng.random() < .3: continue
        a = rng.uniform(0, 2 * math.pi); d = ar + rng.uniform(.2, .8)
        clump(ax + math.cos(a) * d, ay + math.sin(a) * d, int(rng.integers(8, 21)), rng.uniform(.5, 1.5))
    stream(9)
    for _ in range(int(rng.integers(50, 80))):
        i = int(rng.integers(0, len(lane))); x, y = side_point(i, rng.choice([-1, 1]) * 20 * rng.random() ** 1.5)
        if visible(route, frames, (x, y), 1, 30): clump(x, y, 1, .1)
    # 6. round the house: braziers by the door sunk in, fences along the path, the camp, a woodpile, cover round the dome
    if house is not None:
        stream(10)
        at, hrot = house
        for lx in (-2.6, 2.6):
            objs, _ = viking.brazier(int(rng.integers(1, 99))); p = at(lx, 5.5, 0); put(objs, p[0], p[1], 1.0, sink=.06, anchor=True)
        pa = math.atan2(at(0, 1, 0)[1] - at(0, 0, 0)[1], at(0, 1, 0)[0] - at(0, 0, 0)[0])
        cam_l = np.array([8.0, 22.0]); dl = -cam_l / np.linalg.norm(cam_l); pl_ = np.array([-dl[1], dl[0]])   # the station camera (house-local)
        ca_ = math.atan2(*(np.array(at(*(cam_l + dl), 0)[:2]) - np.array(at(*cam_l, 0)[:2]))[::-1])
        for sgn_, dd_, sd_, tw in ((-1, 12, 11, .0), (1, 13.2, 23, .12)):   # fences either side of the path, not a mirror: other seeds, one set back, turned
            q = cam_l + dl * dd_ + pl_ * 2.8 * sgn_; objs, _ = viking.fence(sd_, angle=0.0); p = at(q[0], q[1], 0)
            put(objs, p[0], p[1], 4.0, rz=ca_ + tw, sink=.05, anchor=True, mode='median')
            for k_ in (-1, 1): pc_ = at(*(q + dl * k_ * 1.6 + pl_ * sgn_ * .5), 0); clump(pc_[0], pc_[1], int(rng.integers(8, 14)), .9)
        wp = []
        for row in range(6):                                           # a woodpile 1.1 m high, 2.3 m long, against the wall
            for k in range(12 - (row > 3)):
                y0 = (k - (11 - (row > 3)) / 2) * .19 + rng.normal(0, .01); z0 = .1 + row * .17
                wp.append((Vector((-.6, y0, z0)), Vector((.6, y0 + rng.normal(0, .02), z0)), rng.uniform(.08, .1)))
        wo = viking.split_logs('woodpile', wp, vg.wood_material('snag'), rng); p = at(5.3, 1.0, 0); put([wo], p[0], p[1], 1.0, rz=hrot, sink=0, anchor=True)
        for q in ([-8, 2], [8, 1], [-11, 5], [10, 6]):                    # the dome's shoulders only: the path and the yard stay clean
            p = at(q[0], q[1], 0)
            clump(p[0], p[1], int(rng.integers(6, 14)), rng.uniform(.6, 1.4))
    # 7. fine detail last (owner: small details are the base of everything): 2-15 m ahead of every key shot, inside the
    #    frame, twigs, pebbles and dead grass in loose drifts, denser nearer; drawn last so nothing above moves
    for f in focus:
        stream(11, int(f)); n = 0; nomat[0] = int(f) not in locked
        for _ in range(900):
            if n >= 220: break
            d = 2 + 13 * rng.random() ** 1.6; p_ = bearing(f, rng.uniform(-.92, .92) * half, d)
            if not spots.free(p_[0], p_[1], .12): continue
            kind = str(rng.choice(['twig', 'pebble', 'tuft', 'matted', 'dwarf'], p=[.38, .22, .25, .08, .07]))
            if kind == 'pebble':
                objs, size = pool.get('pebble', 8, lambda sd: (lambda r_, ps: ([r_, *ps], 1.0))(*vg.pebble(sd, .5)))
                k = rng.uniform(.12, .35); put(objs, p_[0], p_[1], k * .5, sink=k * .25, scale=k / .5)
            else:
                objs, size = build(kind); put(objs, p_[0], p_[1], .12, sink=.04 if kind == 'twig' else .01)
            n += 1
    # 8. unlocked key shots only (LOCK = frames the critic passed: nothing new is drawn there): a foreground boulder
    #    really in frame, then every cell of the frame's lower half (4 columns x 2 rows) holds a clump, a rock or a log;
    #    new clumps vary 0.5-2.5 m, tall dead grass at their core, the flat mat grass at most a quarter
    nomat[0] = True; ntree = len(trees_xy)
    def tall_clump(cx, cy, size):
        n = int(np.clip(size * 9, 5, 24))
        for j in range(n):
            core = rng.random() < .65; sd = size * (.25 if core else .55)
            x, y = cx + rng.normal(0, sd), cy + rng.normal(0, sd)
            if not spots.free(x, y, .15): continue
            kind = str(rng.choice(['tuft', 'plume', 'bush', 'twig', 'matted'], p=[.45, .15, .12, .16, .12] if core else [.4, .05, .08, .25, .22]))
            objs, sz_ = build(kind); put(objs, x, y, .15, sink=.04 if kind == 'twig' else .01)
    def cam_t(f):                                                     # where the camera really looks (it leads the path, smoothed)
        if cam_fwd and int(f) in cam_fwd: v = np.array(cam_fwd[int(f)][:2]); return v / (np.linalg.norm(v) + 1e-9)
        return tangent(f)
    W_, H_ = sc.render.resolution_x, sc.render.resolution_y; vhalf = math.atan(math.tan(half) * H_ / W_)
    def near_edge(pos, fwd3):
        """How far ahead the ground enters the frame's bottom edge (a camera 2.4 m up looking level sees no ground
        closer than ~6 m: anything nearer is below the frame)."""
        f3 = np.array(fwd3, float); f3 /= np.linalg.norm(f3); pitch = math.asin(-f3[2]); a = pitch + vhalf   # march the bottom edge's ray
        hz = np.array([f3[0], f3[1]]) / (np.linalg.norm(f3[:2]) + 1e-9); p0 = np.array(pos, float)            # down to the real ground (a dome
        for t in np.arange(.5, 80, .25):                                                                        # near the house is not flat)
            q = p0[:2] + hz * t; z = p0[2] - t * math.tan(a)
            if z <= float(land(np.array([q[0]]), np.array([q[1]]))[0]): return float(t)
        return 80.0
    def in_locked_view(x, y):
        for g in locked:
            if g not in [int(v) for v in focus]: continue
            v = np.array([x, y]) - route[g][:2]; d = float(np.linalg.norm(v)); t = cam_t(g)
            if d < 20 and abs(math.atan2(t[0] * v[1] - t[1] * v[0], t @ v)) < half + .08: return True   # farther it is small background
        return False
    _put = put
    def put(objs, x, y, *a, **k):                                      # from here on: a locked shot gets nothing new in its view
        if in_locked_view(x, y):
            for o in objs: bpy.data.objects.remove(o)
            return
        _put(objs, x, y, *a, **k)
    def cam_bearing(f, ang, d):
        t = cam_t(f); c_, s_ = math.cos(ang), math.sin(ang); v = np.array([t[0] * c_ - t[1] * s_, t[0] * s_ + t[1] * c_]); return route[f][:2] + v * d
    for f in focus:
        if int(f) in locked: continue
        stream(12, int(f)); c = route[f][:2]; n0 = len(out)
        dmin = near_edge(route[f], cam_fwd[int(f)] if cam_fwd and int(f) in cam_fwd else (*tangent(f), 0)); print('DRESS shot', f, 'ground enters the frame at', round(dmin, 1), 'm', flush=True)
        if True:                                                       # a foreground boulder group, >= 12 % of the frame width, lower corner
            side = rng.choice([-1, 1])
            for d in (dmin * 1.15 + 1.2, dmin * 1.3 + 1.5, dmin * 1.5 + 2):
                k = 2 * d * math.tan(.12 * half * 1.3) * 1.4; ang = side * half * .5
                x, y = cam_bearing(f, ang, d)
                trees_ok = all((x - a_) ** 2 + (y - b_) ** 2 > (k * .45 + .7) ** 2 for a_, b_, _ in spots.d[:ntree])   # only trees block it
                print('DRESS anchor try', f, round(d, 1), 'k', round(k, 2), 'in frame', abs(ang) + math.atan(k * .5 / d) < half * .92, 'trees ok', trees_ok, flush=True)
                if abs(ang) + math.atan(k * .5 / d) < half * .92 and trees_ok:
                    objs, size = build('boulder'); put(objs, x, y, k * .5, sink=k * .12, scale=k / size, anchor=True)
                    for j in range(int(rng.integers(2, 5))):              # 2-4 small sunk stones round it
                        to_cam = math.atan2(c[1] - y, c[0] - x); a_ = to_cam + rng.uniform(-1.1, 1.1)   # on the camera's side: seen, not hidden
                        dd = k * .5 + rng.uniform(.3, 1.1); o2, s2 = build('boulder'); k2 = rng.uniform(.3, .6)
                        put(o2, x + math.cos(a_) * dd, y + math.sin(a_) * dd, k2 * .45, sink=k2 * .3, scale=k2 / s2)
                    break
        stream(13, int(f))
        for row, (d0, d1) in enumerate(((dmin * 1.05, dmin + 4), (dmin + 4, dmin + 12))):
            for col in range(4):
                a0, a1 = -half + col * half / 2, -half + (col + 1) * half / 2
                def inside(px, py):
                    v = np.array([px, py]) - c; d = float(np.linalg.norm(v)); t = cam_t(f)
                    a = math.atan2(t[0] * v[1] - t[1] * v[0], t @ v)
                    return d0 < d < d1 and a0 < a < a1
                if any(inside(d_[0], d_[1]) for d_ in spots.d[ntree:] if d_[2] >= .3): continue
                for _ in range(15):
                    x, y = cam_bearing(f, rng.uniform(a0 + .03, a1 - .03), rng.uniform(d0, d1))
                    if spots.free(x, y, .6): break
                else: continue
                r_ = rng.random()
                if r_ < .6: tall_clump(x, y, rng.uniform(.5, 2.5) if row else rng.uniform(.5, 1.4))
                elif r_ < .85: rocks(x, y)
                else:
                    t = cam_t(f); objs, size = build('log'); put(objs, x, y, 1.2, rz=math.atan2(t[1], t[0]) + rng.uniform(.4, 1.2) * rng.choice([-1, 1]), sink=.12)
        print('DRESS layer 8 shot', f, 'added', len(out) - n0, flush=True)
    # 9. the house station: camp ring in the right third 6-8 m from its camera, fine detail on the dome, clumps at the fences' feet
    if house_cam is not None:
        stream(14); hc = np.array(house_cam[0][:2]); ht = np.array(house_cam[1][:2]) - hc; ht /= np.linalg.norm(ht); rt = np.array([ht[1], -ht[0]])
        hd = near_edge(np.array(house_cam[0]), np.array(house_cam[1]) - np.array(house_cam[0])); dc = hd + 2.5; print('DRESS house ground enters at', round(hd, 1), flush=True)
        p_ = hc + ht * dc + rt * dc * math.tan(half * .5)
        objs, _ = viking.camp(int(rng.integers(1, 99))); put(objs, p_[0], p_[1], 3.0, sink=.02, scale=1.35, anchor=True, mode='median', stamp=False)   # read from 16 m
        print('DRESS house camp at', np.round(p_, 1), 'cam', np.round(hc, 1), 'look', np.round(ht, 2), 'half', round(half, 3), 'objs', len(objs), flush=True)
        feats = [p_ + rt * 1.6, p_ - rt * 1.4]                         # at the camp, the woodpile, the wall corners and the fences' feet
        if house is not None:
            at_, _ = house
            feats += [np.array(at_(*q, 0)[:2]) for q in ((5.6, 2.4), (5.4, -3.4), (-5.4, -3.4), (-5.4, 3.4), (-3.6, 9.5), (3.9, 11))]
        for q in feats:
            if spots.free(q[0], q[1], .5): clump(q[0], q[1], int(rng.integers(9, 16)), rng.uniform(.7, 1.2), near=True)
    vg.feather(out)
    print(f'DRESS done: {len(out)} objects, {len(anchors)} anchors', flush=True)
    return out


def stamp_terrain(fine, height, box, trees_xy, mat, wind=(.8, .6), res=.25, cut=None):
    """Snow drifts stamped into the ground itself (research: separate skirt meshes always terrace on a coarse grid):
    a 0.25 m patch over box replaces the fine ground there; around every placed piece (STAMPS: x, y, footprint r,
    height h) a drift R = 2.2 r, peak min(.3, .25 h), stretched 1.8x to the lee and scooped 5 cm on the windward side,
    combined by max (no stacking); a well under every tree crown, deepest downhill."""
    import bmesh, time
    t0 = time.time(); X0, X1, Y0, Y1 = box
    nx, ny = int((X1 - X0) / res), int((Y1 - Y0) / res)
    xs, ys = np.meshgrid(np.linspace(X0, X1, nx + 1), np.linspace(Y0, Y1, ny + 1))
    base = height(xs.ravel(), ys.ravel()).reshape(xs.shape); add = np.zeros_like(base)
    wv = np.array(wind) / np.linalg.norm(wind)
    for x, y, r, h in STAMPS:
        if not (X0 < x < X1 and Y0 < y < Y1): continue
        R = 2.2 * min(r, 1.6); peak = min(.3, .25 * h, .12 * R)           # a wide flat piece (a camp, a fence) is not buried
        i0, i1 = int((x - X0 - R * 2) / res), int((x - X0 + R * 2) / res) + 1; j0, j1 = int((y - Y0 - R * 2) / res), int((y - Y0 + R * 2) / res) + 1
        i0, j0 = max(i0, 0), max(j0, 0); i1, j1 = min(i1, nx + 1), min(j1, ny + 1)
        if i1 <= i0 or j1 <= j0: continue
        dx, dy = xs[j0:j1, i0:i1] - x, ys[j0:j1, i0:i1] - y
        along = dx * wv[0] + dy * wv[1]; across = -dx * wv[1] + dy * wv[0]
        d = np.hypot(np.where(along > 0, along / 1.8, along), across) / R      # stretched to the lee
        dr = peak * np.clip(1 - d, 0, 1) ** 2 * (3 - 2 * np.clip(1 - d, 0, 1))
        scoop = -.05 * np.exp(-((along + r * 1.3) / (r * .8)) ** 2 - (across / (r * 1.5)) ** 2) * (along < 0)
        add[j0:j1, i0:i1] = np.maximum(add[j0:j1, i0:i1], dr) + np.minimum(0, scoop)
    gx, gy = np.gradient(base, res)
    for tx, ty in trees_xy:
        if not (X0 + 3 < tx < X1 - 3 and Y0 + 3 < ty < Y1 - 3): continue
        i0, i1 = int((tx - X0 - 2.5) / res), int((tx - X0 + 2.5) / res) + 1; j0, j1 = int((ty - Y0 - 2.5) / res), int((ty - Y0 + 2.5) / res) + 1
        dx, dy = xs[j0:j1, i0:i1] - tx, ys[j0:j1, i0:i1] - ty
        g = np.array([gx[j0:j1, i0:i1].mean(), gy[j0:j1, i0:i1].mean()]); g = g / (np.linalg.norm(g) + 1e-9)
        d = np.hypot(dx, dy) / 1.9; down = np.clip(-(dx * g[0] + dy * g[1]) / 1.9, 0, 1)
        add[j0:j1, i0:i1] -= (.22 + .12 * down) * np.clip(1 - d, 0, 1) ** 2
    z = base + add
    bm = bmesh.new()
    vs = [bm.verts.new((float(a), float(b), float(c))) for a, b, c in zip(xs.ravel(), ys.ravel(), z.ravel())]
    W = nx + 1
    for j in range(ny):
        for i in range(nx): bm.faces.new((vs[j * W + i], vs[j * W + i + 1], vs[(j + 1) * W + i + 1], vs[(j + 1) * W + i]))
    me = bpy.data.meshes.new('snowpatch'); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update(); me.materials.append(mat)
    o = bpy.data.objects.new('snowpatch', me); bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(fine.data)                          # the fine ground goes under the patch
    gone = [f for f in bm.faces if all(X0 + .9 < v.co.x < X1 - .9 and Y0 + .9 < v.co.y < Y1 - .9 for v in f.verts)]
    bmesh.ops.delete(bm, geom=gone, context='FACES'); bm.to_mesh(fine.data); bm.free()
    print('DRESS snow patch', len(me.vertices), 'verts,', len(STAMPS), 'stamps in', round(time.time() - t0, 1), 's', flush=True)
    return o
