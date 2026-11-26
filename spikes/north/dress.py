# Zone dressing (stage 4): fills the ground along the camera route with the approved kits, by rules, not by hand.
#   dress(sc, route, land, frames, trees_xy, seed, house=None)  -> list of objects placed
# Layers, nearest first: ground cover (grass, dwarf shrubs, lingonberry, twigs) dense within ~8 m of the lane; snowy
# boulders in clusters and fallen logs within ~25 m; dead snags; one set piece (vignette) every ~25 m of the lane at
# 6-14 m to the side; Viking traces round the house. Only what the camera can see (ahead of it, within the frame's
# width), no two pieces overlapping, nothing on a tree, everything sunk into the terrain at its own footprint.
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector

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

def settle(objs, x, y, rz, land, sink=.05):
    """Move a piece built at the origin to (x, y) on the terrain: its lowest contact at the lowest ground under its
    footprint, so no corner floats on a slope (the high side sinks in instead)."""
    vg.place(objs, (0, 0, 0), rz)
    pts = [o.matrix_world @ o.data.vertices[i].co for o in objs if o.type == 'MESH' and o.parent is None for i in range(0, len(o.data.vertices), max(1, len(o.data.vertices) // 200))]
    if pts:
        xs = np.array([p.x for p in pts]) + x; ys = np.array([p.y for p in pts]) + y
        foot = np.array([p.z for p in pts]) < .3                     # what touches the ground
        zs = land(xs[foot], ys[foot]) if foot.any() else land(np.array([x]), np.array([y]))
        z = float(np.min(zs)) - sink
    else: z = float(land(np.array([x]), np.array([y]))[0])
    for o in objs:
        if o.parent is None: o.location += Vector((x, y, z))
    for o in objs:                                                    # snow skirts follow the terrain vertex by vertex: on a slope a flat
        if o.type != 'MESH' or not any(k in o.name for k in ('drift', 'mound', 'bank', 'sheet')): continue   # one floats as a pale sheet
        M = o.matrix_world; Mi = M.inverted(); me = o.data
        if any(abs(M[i][j] - (1 if i == j else 0)) > 1e-4 for i in range(3) for j in range(3) if i == 2 or j == 2): continue   # tilted: leave it
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        w = np.array([M @ Vector(c) for c in co])
        w[:, 2] += land(w[:, 0], w[:, 1]) - z
        co = np.array([Mi @ Vector(c) for c in w]); me.vertices.foreach_set('co', co.astype(np.float32).ravel()); me.update()

def clear_view(sc, lines, r=3.5):
    """Remove trees standing within r m of a line of sight (a station's camera to what it looks at)."""
    gone = 0
    for o in [o for o in sc.objects if o.name.startswith('tree')]:
        p = np.array(o.location[:2])
        for a, b in lines:
            a, b = np.array(a[:2]), np.array(b[:2]); t = np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)
            if np.linalg.norm(p - (a + t * (b - a))) < r: bpy.data.objects.remove(o); gone += 1; break
    print('DRESS cleared', gone, 'trees from the views', flush=True)

def dress(sc, route, land, frames, trees_xy, seed=1, house=None, vignettes=True, views=(), focus=()):
    rng = np.random.default_rng(seed); out = []
    if views: clear_view(sc, views); trees_xy = [tuple(o.location[:2]) for o in sc.objects if o.name.startswith('tree')]
    spots = Spots(trees_xy, .7); pool = Pool(rng)
    lane = route[frames[0]:frames[-1] + 1]
    def side_point(i, off):
        c = lane[i]; t = lane[min(i + 2, len(lane) - 1)] - lane[max(i - 2, 0)]; t = t[:2] / (np.linalg.norm(t[:2]) + 1e-9)
        n = np.array([-t[1], t[0]]); return c[:2] + n * off + t * rng.uniform(-2, 2)
    def put(objs, x, y, r, rz=None, sink=.05):
        settle(objs, x, y, rng.uniform(0, 2 * math.pi) if rz is None else rz, land, sink)
        spots.take(x, y, r); out.extend(objs); vg.scene_link(objs)
    # 1. set pieces along the lane: one every ~25 m, alternating sides, 6-14 m out
    if vignettes:
        kinds = ['arch', 'rootplate', 'tallstump', 'cluster', 'lean', 'nook']; rng.shuffle(kinds); k = 0; s_ = 1
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(lane[:, :2], axis=0), axis=1))])
        for at in np.arange(8, L[-1] + 10, 12):
            i = min(int(np.searchsorted(L, at)), len(lane) - 1); s_ = -s_
            for _ in range(20):
                x, y = side_point(i, s_ * rng.uniform(7, 16))
                if spots.free(x, y, 4.5) and visible(route, frames, (x, y), 4, 40): break
            else: continue
            objs, _ = vg.KINDS[kinds[k % len(kinds)]](int(rng.integers(1, 99))); k += 1
            put(objs, x, y, 4.5, sink=.08); print('DRESS vignette', kinds[(k - 1) % len(kinds)], round(x, 1), round(y, 1), flush=True)
    # 2. boulders in clusters of 1-4, 3-25 m from the lane
    if vg._srcs is None: vg._srcs = boulder.sources()                # loaded once: a second append renames them
    srcs = vg._srcs; nb = 0
    for c in range(int(rng.integers(25, 35))):
        i = int(rng.integers(0, len(lane))); cx, cy = side_point(i, rng.choice([-1, 1]) * rng.uniform(3, 25))
        if not visible(route, frames, (cx, cy)): continue
        for j in range(int(rng.integers(1, 5))):
            x, y = cx + rng.normal(0, 1.2), cy + rng.normal(0, 1.2)
            if not spots.free(x, y, 1.0): continue
            objs, size = pool.get('boulder', 10, lambda sd: (lambda r, ps, sz: ([r, *ps], sz))(*boulder.boulder(srcs[sd % len(srcs)], sd)))
            put(objs, x, y, size * .5, sink=0); nb += 1
    # 3. dead wood: fallen logs and a few snags
    logs = props.scans(props.LOGS); nl = 0
    for _ in range(int(rng.integers(12, 18))):
        i = int(rng.integers(0, len(lane))); x, y = side_point(i, rng.choice([-1, 1]) * rng.uniform(3, 20))
        if not (spots.free(x, y, 2.0) and visible(route, frames, (x, y))): continue
        objs, size = pool.get('log', 4, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.log(logs[sd % len(logs)], sd))); put(objs, x, y, min(size * .5, 2.5), sink=0); nl += 1
    ns = 0
    for _ in range(int(rng.integers(8, 12))):
        i = int(rng.integers(0, len(lane))); x, y = side_point(i, rng.choice([-1, 1]) * rng.uniform(5, 28))
        if not (spots.free(x, y, 1.2) and visible(route, frames, (x, y), 4, 45)): continue
        objs, H = pool.get('snag', 4, lambda sd: (lambda tp, H: ([tp[0], *tp[1]], H))(*trees.SPECIES['snag'](sd % 99 + 1))); put(objs, x, y, 1.2, sink=.2); ns += 1
    # 4. ground cover: clumps of grass, dwarf shrubs, lingonberry, twigs; densest near the lane
    if vg._branches is None: vg._branches = props.scans(props.BRANCHES)
    branches = vg._branches; ng = 0
    for c in range(int(rng.integers(220, 280))):
        i = int(rng.integers(0, len(lane))); off = rng.choice([-1, 1]) * (20 * rng.random() ** 2)   # densest on and beside the lane
        cx, cy = side_point(i, off)
        if not visible(route, frames, (cx, cy), 1.0, 30): continue
        kind = rng.choice(['tuft', 'tuft', 'matted', 'dwarf', 'lingon', 'twig', 'juniper', 'bush'], p=[.25, .15, .15, .12, .1, .1, .07, .06])
        for j in range(int(rng.integers(2, 6)) if kind in ('tuft', 'matted', 'twig') else 1):
            x, y = cx + rng.normal(0, .5), cy + rng.normal(0, .5)
            if not spots.free(x, y, .3): continue
            build = (lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.branch(branches[sd % len(branches)], sd))) if kind == 'twig' else \
                    (lambda sd, k_=kind: (lambda o, ps, sz: ([o, *ps], sz))(*getattr(plants, k_)(sd)))
            objs, size = pool.get(kind, {'tuft': 10, 'matted': 6, 'twig': 6}.get(kind, 4), build)
            put(objs, x, y, max(.25, size * .4), sink=.01); ng += 1
    # 4b. extra cover in front of the key shots, 2-15 m from the camera
    for f in focus:
        c = route[f]; fw = route[min(f + 3, len(route) - 1)] - route[max(f - 3, 0)]; fw = fw[:2] / (np.linalg.norm(fw[:2]) + 1e-9); sd = np.array([-fw[1], fw[0]])
        for _ in range(60):
            d = rng.uniform(2, 15); cx, cy = c[:2] + fw * d + sd * rng.uniform(-.75, .75) * d
            kind = rng.choice(['tuft', 'matted', 'dwarf', 'lingon', 'twig', 'boulder'], p=[.35, .15, .15, .12, .13, .1])
            if not spots.free(cx, cy, .4): continue
            if kind == 'boulder': objs, size = pool.get('boulder', 10, lambda sd_: (lambda r, ps, sz: ([r, *ps], sz))(*boulder.boulder(srcs[sd_ % len(srcs)], sd_)))
            elif kind == 'twig': objs, size = pool.get('twig', 6, lambda sd_: (lambda o, ps, sz: ([o, *ps], sz))(*props.branch(branches[sd_ % len(branches)], sd_)))
            else: objs, size = pool.get(kind, {'tuft': 10, 'matted': 6}.get(kind, 4), lambda sd_, k_=kind: (lambda o, ps, sz: ([o, *ps], sz))(*getattr(plants, k_)(sd_)))
            put(objs, cx, cy, max(.3, size * .45), sink=0 if kind == 'boulder' else .01); ng += 1
    # 5. Viking traces round the house: braziers by the door, a carved post where the path enters the wood, the camp
    if house is not None:
        at, hrot = house
        for lx in (-2.6, 2.6):
            objs, _ = viking.brazier(int(rng.integers(1, 99))); p = at(lx, 5.5, 0); put(objs, p[0], p[1], 1.0, sink=.1)
        objs, _ = viking.carved_post(int(rng.integers(1, 99))); p = at(3.5, 16, 0); put(objs, p[0], p[1], .6, sink=.1)
        objs, _ = viking.camp(int(rng.integers(1, 99))); p = at(-11, 9, 0); put(objs, p[0], p[1], 3.0, sink=.05)
        objs, _ = viking.fence(int(rng.integers(1, 99))); p = at(11, 6, 0); put(objs, p[0], p[1], 5.0, rz=hrot + math.pi / 2, sink=.1)
    vg.feather(out)
    print(f'DRESS done: {nb} boulders, {nl} logs, {ns} snags, {ng} ground-cover pieces, {len(out)} objects', flush=True)
    return out
