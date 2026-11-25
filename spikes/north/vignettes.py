# Vignettes: small staged scenes (3-12 m) the camera passes, built from the approved kits: a dead tree fallen over
# rocks, a trunk leaning on a snag, a tall broken stump, a torn-up root plate, bedded boulders, a sheltered nook.
# Fallen trunks are built standing (bark plates, root flares) and then bent along a path; the bark keeps its look
# through 'rest' coordinates, and snow and icicles are made afterwards, in the final pose.
#
#   blender -b -P vignettes.py -- sheet [first_seed] [kind,kind]   # 2 seeds of each kind on one contact sheet
#   blender -b -P vignettes.py -- one <kind> <seed>               # one vignette, large
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']          # the kit scripts render their own sheets on import unless told 'lib'
import kit, woodsnow, trees, props, plants, boulder
from lib import append_objects, node, textured_bsdf
sys.argv = _argv
trees.HERO = True                                              # near the camera: round twigs
OUT = os.path.expanduser('~/ff/out/kit'); os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- helpers
def bezier(ctrl, n=240):
    t = np.linspace(0, 1, n)[:, None]; Q = [np.array(c, float) for c in ctrl]
    while len(Q) > 1: Q = [(1 - t) * a + t * b for a, b in zip(Q[:-1], Q[1:])]
    return Q[0]

class Path:
    """A centreline in the world. map() puts upright coordinates (x, y across, z = distance along) onto it with
    parallel-transported frames, so a trunk built standing can lie down, bend over a rock or lean."""
    def __init__(self, P):
        P = np.asarray(P, float); self.P = P
        self.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); self.L = self.s[-1]
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
        n = np.cross(T[0], [0, 0, 1.0])
        if np.linalg.norm(n) < 1e-3: n = np.cross(T[0], [1.0, 0, 0])
        N = np.empty_like(P)
        for i in range(len(P)):
            n = n - T[i] * (n @ T[i]); n /= np.linalg.norm(n); N[i] = n
        self.T, self.N, self.B = T, N, np.cross(T, N)
    def _i(self, A, zc): return np.stack([np.interp(zc, self.s, A[:, k]) for k in range(3)], 1)
    def map(self, co):
        co = np.asarray(co, float); z = co[:, 2]; zc = np.clip(z, 0, self.L)
        T = self._i(self.T, zc); T /= np.linalg.norm(T, axis=1, keepdims=True)
        return self._i(self.P, zc) + T * (z - zc)[:, None] + self._i(self.N, zc) * co[:, :1] + self._i(self.B, zc) * co[:, 1:2]
    def at(self, s):
        zc = np.array([min(max(s, 0), self.L)]); T = self._i(self.T, zc)[0]
        return Vector(self.map([[0, 0, s]])[0]), Vector(T).normalized()

def scene_link(objs):
    col = bpy.context.scene.collection
    for o in objs:
        if col.objects.get(o.name) is not o: col.objects.link(o)

def place(objs, loc, rz=0.0):
    M = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rz, 4, 'Z')
    for o in objs:
        if o.parent is None or o.parent not in objs: o.matrix_world = M @ o.matrix_world

def bvh_of(objs):
    V, F = [], []
    for o in objs:
        M = o.matrix_world; k = len(V)
        V += [M @ v.co for v in o.data.vertices]; F += [[i + k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, F)

def inside(bv, p):
    """p is inside a closed mesh if the first face straight above it faces up."""
    hit = bv.ray_cast(Vector(p), Vector((0, 0, 1)))
    return hit[0] is not None and hit[1].z > 0

def rest_material(m, attr='rest'):
    """A copy of m that reads its texture coordinates from a stored attribute ('rest': the pose it was built in)."""
    key = m.name + '.' + attr
    if key in bpy.data.materials: return bpy.data.materials[key]
    r = m.copy(); r.name = key; nt = r.node_tree
    for l in list(nt.links):
        if l.from_node.type == 'TEX_COORD' and l.from_socket.name == 'Object':
            a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = attr; nt.links.new(a.outputs['Vector'], l.to_socket)
    return r

def greyed(m, sat=.35, val=.85):
    """A copy of m with its base colour pulled towards the grey of weathered dead wood."""
    key = m.name + '.grey'
    if key in bpy.data.materials: return bpy.data.materials[key]
    r = m.copy(); r.name = key; nt = r.node_tree
    for p in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']:
        ln = p.inputs['Base Color'].links
        if not ln: continue
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
        nt.links.new(ln[0].from_socket, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], p.inputs['Base Color'])
    return r

def lit_bark(m, sat=.35, val=3.4):
    """A copy of a photo-bark material with the photo itself lifted to a cool mid-grey (before frost and snow mix in)."""
    key = m.name + '.lit'
    if key in bpy.data.materials: return bpy.data.materials[key]
    r = m.copy(); r.name = key; nt = r.node_tree
    for n in [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and 'Diffuse' in n.image.name]:
        for l in list(n.outputs['Color'].links):
            hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
            nt.links.new(n.outputs['Color'], hs.inputs['Color']); nt.links.new(hs.outputs['Color'], l.to_socket)
    return r

def bend(o, path, pre=None, R=None, unwrap=None):
    co, _, _ = kit.mesh_arrays(o.data)
    rest = co.copy()
    if R is not None:                                            # texture read off a smooth cylinder of radius R(z): every pattern runs
        rad = np.hypot(co[:, 0], co[:, 1])                       # up the wood instead of swirling round flares and torn walls
        rest[:, :2] *= np.where(rad > 1e-3, np.array([R(z) for z in co[:, 2]]) / np.maximum(rad, 1e-4), 1)[:, None]
    at = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', rest.astype(np.float32).ravel())
    w = path.map(pre(co) if pre else co)
    o.data.vertices.foreach_set('co', w.astype(np.float32).ravel()); o.data.update()
    h = o.data.attributes.get('h') or o.data.attributes.new('h', 'FLOAT', 'POINT')
    h.data.foreach_set('value', np.clip(.35 + w[:, 2] / 6, 0, 1).astype(np.float32))      # frost by height in the world, not along the trunk; no green moss on dead wood
    if unwrap:                                                   # the bark unrolled: (u, u, z), u round the trunk in whole tiles, so the
        u = np.arctan2(co[:, 1], co[:, 0]) / (2 * np.pi) * max(1, round(2 * np.pi * unwrap * .7)) / .7   # box projection's X and Y
        uv = np.stack([u, u, co[:, 2]], 1)                                                              # faces read the same strip:
        at = o.data.attributes.new('barkuv', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', uv.astype(np.float32).ravel())   # no mirror, no seam
    for i, m in enumerate(o.data.materials): o.data.materials[i] = rest_material(m, 'barkuv' if unwrap and i == 0 else 'rest')

def joined_copy(objs, name):
    """One temporary mesh object from copies of objs (for the snow tools, which see one object)."""
    cs = []
    for o in objs:
        c = o.copy(); c.data = o.data.copy(); c.parent = None; c.matrix_world = o.matrix_world.copy(); cs.append(c)
    scene_link(cs)
    with bpy.context.temp_override(active_object=cs[0], selected_editable_objects=cs, selected_objects=cs): bpy.ops.object.join()
    cs[0].name = name
    return cs[0]

def icicle(acc, top, ln, rng):
    """A hanging cone of ice with a slight wave down its length."""
    r = ln * rng.uniform(.05, .09) + .004; rings = []
    for t, k in ((0, 1), (.35, .62), (.7, .3)):
        c = top + Vector((*rng.normal(0, r * .15, 2), -ln * t))
        rings.append([c + Vector((math.cos(a) * r * k, math.sin(a) * r * k, 0)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]])
    vs = [p for rg in rings for p in rg] + [top + Vector((*rng.normal(0, r * .3, 2), -ln))]
    fs = [(j * 8 + i, j * 8 + (i + 1) % 8, (j + 1) * 8 + (i + 1) % 8, (j + 1) * 8 + i) for j in range(2) for i in range(8)]
    fs += [(16 + i, 16 + (i + 1) % 8, 24) for i in range(8)] + [tuple(range(7, -1, -1))]
    acc.add(vs, fs)

def splinter(acc, base, axis, out, length, w, rng):
    """A long sliver of torn wood: a flat wedge narrowing to a point, leaning out a little."""
    axis = (axis + out * rng.uniform(.02, .1)).normalized(); u = (out - axis * out.dot(axis)).normalized(); v = axis.cross(u)
    th = w * rng.uniform(.5, .8); rings = []
    for t, k in ((0, 1), (.5, .7), (.85, .3)):
        c = base + axis * length * t + Vector(rng.normal(0, w * .12, 3))
        rings.append([c + v * w * k * sx + u * th * k * sy for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    vs = [p for rg in rings for p in rg] + [base + axis * length + Vector(rng.normal(0, w * .2, 3))]
    fs = [(j * 4 + i, j * 4 + (i + 1) % 4, (j + 1) * 4 + (i + 1) % 4, (j + 1) * 4 + i) for j in range(2) for i in range(4)]
    fs += [(8 + i, 8 + (i + 1) % 4, 12) for i in range(4)] + [(3, 2, 1, 0)]
    acc.add(vs, fs)

# ---------------------------------------------------------------- rocks
_srcs = None
def rock(seed, size, at=(0, 0), sink=(.08, .25)):
    global _srcs
    if _srcs is None: _srcs = boulder.sources()
    r = kit.variant(_srcs[(seed * 7) % len(_srcs)], seed, size, sink=sink)
    r.data.transform(Matrix.Translation((at[0], at[1], 0))); r.data.update()
    return r

def tall_rock(seed, size, h, at=(0, 0)):
    """A rock at least h metres tall: the first of a run of seeds whose shape stands that high at this size."""
    best = None
    for k in range(40):
        r = rock(seed + 101 * k, size, at, sink=(.05, .12))
        score = min(r.dimensions.z / h, 1) + min(max(r.dimensions.x, r.dimensions.y) / (1.5 * r.dimensions.z), 1)   # tall enough, but a block, not a pillar
        if best is None or score > best[0]:
            if best is not None: bpy.data.objects.remove(best[1])
            best = (score, r)
        else: bpy.data.objects.remove(r)
        if best[0] >= 2: break
    best = best[1]
    return best

def bed(rocks, seed, wind, name, island=.05):
    """Rocks bedded together as one mesh, so one snow cap rolls over them all and one drift skirts them."""
    scene_link(rocks)
    with bpy.context.temp_override(active_object=rocks[0], selected_editable_objects=rocks, selected_objects=rocks): bpy.ops.object.join()
    r = rocks[0]; r.name = name
    rng = np.random.default_rng(seed + 51000)
    size = max(r.dimensions.x, r.dimensions.y); h = r.dimensions.z
    cap = kit.snowcap(r, seed, depth=min(h * rng.uniform(.05, .08), .2), cover=rng.uniform(.25, .4), wind=wind, voxel=.03, island=island)
    dr = kit.drift(r, seed, height=min(size * rng.uniform(.03, .05), h * .2), reach=size * rng.uniform(.15, .25), wind=wind, res=.04, fillet=.04)
    return r, [cap, dr]

def foot(bv, ang, off, centre=(0, 0), z=.15):
    """A spot on the ground `off` metres out from the foot of the rocks, in direction ang."""
    d = Vector((math.cos(ang), math.sin(ang), 0)); o = Vector((centre[0], centre[1], z)) + d * 40
    hit = bv.ray_cast(o, -d)
    p = hit[0] if hit[0] is not None else Vector((centre[0], centre[1], 0))
    return Vector((p.x, p.y, 0)) + d * off

_branches = None
def pebble(seed, size):
    """A small snowy rock, as boulder.py makes them (cap and drift by its own rules), at a size we choose."""
    rng = np.random.default_rng(seed + 1000); wind, _ = wind_of(rng)
    r = rock(seed, size); h = r.dimensions.z
    slab = np.interp(h / max(r.dimensions.x, r.dimensions.y), [.25, .45], [.5, 1.0])
    return r, [kit.snowcap(r, seed, depth=max(.02, slab * h * rng.uniform(.05, .08)), cover=rng.uniform(.2, .4), wind=wind),
               kit.drift(r, seed, height=min(size * rng.uniform(.04, .08), h * .25 * slab), reach=slab * size * rng.uniform(.3, .5), wind=wind, fillet=min(.04, h * .12))]

def litter(objs, seed, R, keep=None, centre=(0, 0), clumps=(3, 6)):
    """The small stuff the references always have round a set piece, in clumps at the feet of things (dense dry
    grass, fallen twigs, a pebble) thinning out to a few loose pieces within R metres of centre.
    keep = a BVH of the set piece: nothing is put inside it and the clumps are found against it."""
    global _branches
    _branches = _branches or props.scans(props.BRANCHES)
    rng = np.random.default_rng(seed + 70000); spots = []
    def free(p):
        if any((p - q).length < .16 for q in spots): return False
        if keep is None: return True
        hit = keep.find_nearest(p + Vector((0, 0, .1)))
        return not (hit[0] is not None and (hit[2] < .12 or inside(keep, p + Vector((0, 0, .1)))))
    def put(p, kind, s_):
        spots.append(p)
        if kind == 'grass': o, ps, _ = (plants.tuft if rng.random() < .75 else plants.matted)(s_)
        elif kind == 'twig': o, ps, _ = props.branch(_branches[s_ % len(_branches)], s_)
        else: o, ps = pebble(s_, rng.uniform(.2, .45))
        place([o, *ps], p - Vector((0, 0, .015)), rng.uniform(0, 2 * math.pi)); objs.extend([o, *ps])   # pressed into the snow
    c0 = Vector((centre[0], centre[1], 0)); k = 0
    for cl in range(int(rng.integers(*clumps))):
        a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), 0)); cc = c0 + d * R * rng.uniform(.2, .8)
        if keep is not None:                                      # tuck the clump against the set piece
            hit = keep.ray_cast(cc + d * 30 + Vector((0, 0, .15)), -d)
            if hit[0] is not None: cc = Vector((hit[0].x, hit[0].y, 0)) + d * rng.uniform(.1, .35)
        for j in range(int(rng.integers(3, 8))):
            p = cc + Vector((*rng.normal(0, .3, 2), 0))
            if free(p): k += 1; put(p, 'grass' if rng.random() < .72 else 'twig', seed * 100 + k)
    for j in range(int(rng.integers(3, 7))):                       # a few loose pieces further out
        a = rng.uniform(0, 2 * math.pi); p = c0 + Vector((math.cos(a), math.sin(a), 0)) * R * math.sqrt(rng.uniform(.3, 1))
        if free(p): k += 1; put(p, ['grass', 'twig', 'pebble'][int(rng.choice(3, p=[.4, .4, .2]))], seed * 100 + k)
    return objs

# ---------------------------------------------------------------- dead trunks
def tear(o, c, sgn, jag, rng):
    """Break the end of a trunk built along z (sgn=1 the top, -1 the butt) the way wood snaps: the break runs down
    on a slant from a high side to the low side `jag` below it, with small teeth along the rim; the end face is a
    sloped surface of pale broken wood (material slot 1). Returns the angle of the high side."""
    co, _, _ = kit.mesh_arrays(o.data); n = len(co) - 2
    a0 = rng.uniform(0, 2 * math.pi); th = np.arctan2(co[:n, 1] - c.y, co[:n, 0] - c.x)
    f = np.clip(.55 + .6 * np.cos((th - a0 + np.pi) % (2 * np.pi) - np.pi), 0, 1) ** .9   # a broad high side, not a pencil point
    ph = rng.uniform(0, 100)                                     # irregular teeth, not battlements
    teeth = np.array([.22 * abs(noise.noise(Vector((math.cos(t) * 4, math.sin(t) * 4, ph)))) - .08 for t in th])
    zc = jag * np.clip(f + teeth * (.3 + .7 * f), 0, 1.1); end = c.z
    if sgn > 0: co[:n, 2] = np.minimum(co[:n, 2], end - jag + zc); co[n + 1, 2] = end - jag * .55
    else: co[:n, 2] = np.maximum(co[:n, 2], end + jag - zc); co[n, 2] = end + jag * .55
    o.data.vertices.foreach_set('co', co.astype(np.float32).ravel())
    ctr = n + 1 if sgn > 0 else n
    mi = np.zeros(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('material_index', mi)
    for p in o.data.polygons:
        if ctr in p.vertices: mi[p.index] = 1; p.use_smooth = False   # smooth normals over a fan draw a pinwheel
    o.data.polygons.foreach_set('material_index', mi); o.data.update()
    return a0

def dead_trunk(name, L, R0, seed, butt='roots', taper=.55, stubs=(4, 9), longs=2, twigs=True, top=1.0, flare=.7, unwrap=False, jag_max=9.0, spike=None, slope=(30, 50)):
    """A dead conifer trunk built standing from z=0 to L: grey dead-wood bark, limb stubs (some long, all snapped),
    thin dead twigs, the top torn into splinters (top scales them), root flares or a snapped butt."""
    rng = np.random.default_rng(seed + 60000)
    z0 = -.3 if butt == 'roots' else 0.0
    zs = np.linspace(z0, L, max(40, int((L - z0) / .06))); ph = rng.uniform(0, 100)
    c = [Vector((.012 * L * noise.noise(Vector((z * .15, ph, 0))), .012 * L * noise.noise(Vector((z * .15, ph + 5, 0))), z)) for z in zs]
    def R(z): zz = min(max(z, 0), L); return R0 * (1 - taper * zz / L) * (1 + (.5 * flare * math.exp(-zz / .5) if butt == 'roots' else 0)) + .02   # a cone smears the box-projected bark
    tr = trees.trunk(name, c, [R(z) for z in zs], L, seed, flare_amp=flare if butt == 'roots' else 0.0, mat_=lit_bark(trees.bark_material('spruce')),
                     hero=True, plate=.012, splits=int(rng.integers(1, 4)), plate_top=L + 1)   # plates the whole length: no seam
    fu = tr.data.attributes['furrow']; f = np.empty(len(tr.data.vertices), np.float32); fu.data.foreach_get('value', f)
    fu.data.foreach_set('value', f * .35)                        # less snow and dark in the furrows: dust, not spatter
    Rt = R(L); jag = min(2 * Rt * math.tan(math.radians(rng.uniform(*slope))), jag_max)   # a break face sloping 30-50 degrees
    tr.data.materials.append(trees.bark_material('snag'))      # slot 1: pale broken wood on the end faces
    a0 = tear(tr, c[-1], 1, jag, rng); peaks = [(a0, 1.0)]
    if butt == 'snapped': jb = R0 * rng.uniform(.8, 1.4); ab = tear(tr, c[0], -1, jb, rng)
    tb = bvh_of([tr])
    def rooted(p, sgn=1):
        """Slide a splinter's foot back into the trunk until it sits in the wood: nothing may float."""
        p = p.copy()
        for _ in range(120):
            if inside(tb, p) and tb.find_nearest(p)[2] > .015: return p   # in the wood, not just touching a wall
            p.z -= .03 * sgn
        print('FLOAT', name, tuple(round(x, 2) for x in p), 'dropped', flush=True)
        return None                                               # never place what cannot sit in the wood
    splines, spl = [], trees.Acc()
    zz = np.sort(rng.uniform(L * .2, max(L * .25, min(L * .97, L - jag - .1)), int(rng.integers(*stubs)))) if stubs[1] > 0 else []   # none on wood the break tore away
    longs_ = set(rng.choice(len(zz), min(longs, len(zz)), replace=False)) if len(zz) else set()
    for k, z in enumerate(zz):
        a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), 0))
        lng = k in longs_; ln = min(rng.uniform(1.0, 1.8), L / 4) if lng else rng.uniform(.15, .55)   # most are short blunt stubs
        pts, rr = trees.stiff(trees.at_height(c, z) + d * R(z) * .5, d, ln, R0 * rng.uniform(.18, .3) * (1.2 - z / L * .5), rng,
                              segs=6 if lng else 2, kinks=(2, 4) if lng else (0, 1), max_dip=35, min_dip=-25 if lng else 0, collar=1.15)
        rr = [rr[0] * (1 - (.6 if lng else .67) * j / (len(rr) - 1)) for j in range(len(rr))]   # long ones stay stout: a fork, not a thorn
        dd = (pts[-1] - pts[-2]).normalized(); u = dd.orthogonal().normalized()
        for q in range(int(rng.integers(2, 5))):                # splinters on the ring of the break
            o = (Matrix.Rotation(rng.uniform(0, 2 * math.pi), 3, dd) @ u) * rr[-1] * rng.uniform(.3, .9)
            splines.append(([pts[-1] + o, pts[-1] + o + dd * rng.uniform(.05, .2) + Vector(rng.normal(0, .02, 3))], [rr[-1] * .35, .002]))
        splines.append((pts, rr))
        if lng:                                                 # a fork off a long limb
            j = int(rng.integers(2, len(pts) - 1))
            f = trees.stiff(pts[j], (dd + Vector(rng.normal(0, .6, 3))).normalized(), ln * rng.uniform(.3, .5), rr[j] * .6, rng, segs=3, kinks=(1, 2), max_dip=30, min_dip=-30)
            splines.append(f)
    if twigs: trees.dead_whorls(splines, c, max(.5, L * .15), L * .95, rng, L, step=(.25, .55), n=(2, 5), twig_len=(.4, 1.4))
    for k in range(int(rng.integers(3, 5)) if spike else int(rng.integers(4, 8))):   # splinters: the wall carried on up the high side
        pa = a0 + rng.normal(0, .3 if k == 0 else .45); f = min(1, max(0, .55 + .6 * math.cos(pa - a0))) ** .9; out = Vector((math.cos(pa), math.sin(pa), 0))
        ln = L * rng.uniform(*spike) if spike and k == 0 else jag * f * (rng.uniform(.2, .45) if k == 0 else rng.uniform(.1, .3))   # short: a long thin one reads as a pin
        b0 = c[-1] + out * Rt * rng.uniform(.78, .92) + Vector((0, 0, -jag + jag * f - .15)); b1 = rooted(b0)
        if b1 is None: continue
        splinter(spl, b1, Vector((0, 0, 1)), out, ln + .15 + (b0 - b1).length, Rt * (rng.uniform(.3, .45) if spike and k == 0 else rng.uniform(.25, .4)), rng)   # the tall one is a broad slab of the wall
    fib = trees.Acc()
    def fibres(cen, a_, j_, Rr, sgn):
        """Fill a break with torn wood (Houdini's wood fracture, in small): packed slivers standing on the slanted cut, each
        a different height, the tallest towards the hinge (high) side, so the end reads as fibre, not a fan or a shell."""
        pts = []
        for _ in range(400):
            q = rng.uniform(-1, 1, 2) * Rr * .88
            if q @ q < (Rr * .88) ** 2 and all((q - o) @ (q - o) > (Rr * .24) ** 2 for o in pts): pts.append(q)
        for q in pts:
            t = math.atan2(q[1], q[0]); f = min(1, max(0, .55 + .6 * math.cos(t - a_))) ** .9
            out = Vector((q[0], q[1], 0)).normalized() if q @ q > 1e-6 else Vector((1, 0, 0))
            cz = cen.z - sgn * j_ + sgn * j_ * f                # the cut's height above this point
            extra = j_ * (.04 + .35 * f * rng.random() ** 2)
            splinter(fib, Vector((cen.x + q[0], cen.y + q[1], cz - sgn * .12)), Vector((0, 0, sgn)) + out * rng.uniform(0, .25), out, .12 + extra, Rr * rng.uniform(.14, .22), rng)   # broad, leaning a little
    fibres(c[-1], a0, jag, Rt, 1)
    if butt == 'snapped': fibres(c[0], ab, jb, R0, -1)
    if butt == 'snapped':                                        # the torn butt: splinters running on along the trunk, past the break
        for k in range(int(rng.integers(2, 5))):
            pa = ab + rng.normal(0, .5); out = Vector((math.cos(pa), math.sin(pa), 0))
            b1 = rooted(c[0] + out * R0 * rng.uniform(.7, .9) + Vector((0, 0, .15)), -1)
            if b1 is not None: splinter(spl, b1, Vector((0, 0, -1)), out, .15 + jb * rng.uniform(.3, .8), R0 * rng.uniform(.12, .25), rng)
    bow, oval = L * rng.uniform(.015, .04) * rng.choice([-1, 1]), rng.uniform(1.08, 1.22)
    def pre(co):                                                 # a gentle bow along the trunk and an oval section
        co = np.array(co, float); co[:, 0] = co[:, 0] * oval + bow * np.sin(np.pi * np.clip(co[:, 2] / L, 0, 1)); return co
    return dict(tr=tr, splines=splines, spl=spl, fib=fib, R=R, L=L, R0=R0, seed=seed, name=name, pre=pre, peaks=peaks, c=c, unwrap=R0 if unwrap else None)

def lay(td, path, bv=None, standing=False, ice=.5, snow=True, cover=.45, depth=None):
    """Put a dead trunk on its path: bend the trunk and splinters, cut limbs where they meet ground or rock, hang
    icicles under trunk and limbs, then lay the snow along the top in the final pose."""
    rng = np.random.default_rng(td['seed'] + 62000); name = td['name']
    tr = td['tr']; bend(tr, path, td['pre'], unwrap=td['unwrap'])   # photo bark, plates in the geometry: fissures that do not repeat
    sp = td['spl'].build(name + '.splinters', lit_bark(trees.bark_material('spruce'))); bend(sp, path, td['pre']); sp.parent = tr
    fb = td['fib'].build(name + '.fibres', trees.bark_material('snag')); bend(fb, path, td['pre']); fb.parent = tr   # pale torn wood
    splines = []
    for pts, rr in td['splines']:
        w = path.map(td['pre']([tuple(p) for p in pts]))
        keep = len(w)
        for j, p in enumerate(w):
            if p[2] < .02 + rr[j] * .5 or (bv is not None and inside(bv, p)): keep = j + 1; break   # it dives into the snow here
        up_ = (w[-1] - w[0]) / max(1e-6, np.linalg.norm(w[-1] - w[0]))
        if not standing and up_[2] > .7 and np.linalg.norm(w[-1] - w[0]) < .7: continue   # a short stub standing straight up reads as a pin
        if keep == len(w) or keep > len(w) * .6: splines.append(([Vector(p) for p in w[:keep]], rr[:keep]))   # a limb that meets the ground early would stand as a prop: drop it
    br = trees.tubes(name + '.limbs', splines, lit_bark(trees.bark_material('spruce', twig=True))); br.parent = tr   # the trunk's own bark
    h = br.data.attributes.new('h', 'FLOAT', 'POINT'); h.data.foreach_set('value', np.full(len(br.data.vertices), .6, np.float32))   # no moss on dead limbs
    parts = [sp, fb, br]
    # icicles: curtains under the trunk, single ones under the limbs
    acc = trees.Acc(); tb = bvh_of([tr]); ph = rng.uniform(0, 100)
    def hang(q, ln):
        hit = bv.ray_cast(q - Vector((0, 0, .01)), Vector((0, 0, -1))) if bv is not None else (None,)
        room = min(q.z - .05, (hit[3] if hit[0] is not None else 1e9) - .05)
        if room > .06: icicle(acc, q + Vector((0, 0, .02)), min(ln, room * .8, .8), rng)
    if ice > 0:
        for s in np.arange(.4, td['L'] * .97, .035):
            if noise.noise(Vector((s * .7, ph, 0))) < -.15 or rng.random() > ice: continue   # long curtains, short bare stretches
            P, T = path.at(s); dn = Vector((0, 0, -1)) - T * -T.z
            if dn.length < .4: continue                               # a standing trunk sheds its ice
            dn.normalize(); sd = T.cross(dn); o = P + dn * (td['R'](s) + 1.0) + sd * td['R'](s) * rng.normal(0, .3)
            hit = tb.ray_cast(o, -dn)
            if hit[0] is not None and hit[1].z < -.3: hang(hit[0], (.15 + .7 * rng.lognormal(-.9, .5)) * (.55 + noise.noise(Vector((s * .7, ph, 0)))))
        for pts, rr in splines:
            if rr[0] > .03 and rng.random() < .6:
                for j in range(1, len(pts)):
                    if rng.random() < .35: hang(pts[j] - Vector((0, 0, rr[j] * .9)), rng.uniform(.05, .3))
    if acc.v: ic = acc.build(name + '.ice', trees.ice_material()); ic.parent = tr; parts.append(ic)
    if snow:
        thick = [(p, r) for p, r in splines if r[0] > .025 and (p[-1] - p[0]).normalized().z > -.4]   # no snow sleeve on a limb hanging down
        tmp = joined_copy([tr, sp, fb] + ([trees.tubes(name + '.thick', thick, br.data.materials[0])] if thick else []), name + '.tmp')
        cap = woodsnow.loaf(tmp, td['seed'], depth=depth or min(.16, td['R0'] * .45), cover=cover, voxel=max(.015, td['R0'] / 14), island=.03,
                            gaps=.12, end_fade=0 if standing else .06, floor=(.5, .15) if standing else None, name=name + '.snow')   # no snowballs on the root flares
        cap.parent = tr; bpy.data.objects.remove(tmp); parts.append(cap)
    co, _, _ = kit.mesh_arrays(tr.data)
    if not standing and co[:, 2].min() < .05:                    # where it lies on the ground, snow banks up against it
        parts.append(woodsnow.bank(tr, td['seed'], height=td['R0'] * .45, reach=td['R0'] * 1.4))
    return [tr, *parts]

def clearance(path, R, L, bv, step=.1):
    """How far the trunk stays above the rocks (it may sink 3 cm into their snow) and the ground."""
    worst = 1e9
    for s in np.arange(0, L, step):
        P = path.map([[0, 0, s]])[0]; lo = P[2] - R(s)
        worst = min(worst, P[2] - R(s) * .4)                     # on the ground it sinks up to 60 % of its radius
        if bv is not None:
            hit = bv.ray_cast(Vector((P[0], P[1], 60)), Vector((0, 0, -1)))
            if hit[0] is not None: worst = min(worst, lo - hit[0].z + .03)
    return worst

# ---------------------------------------------------------------- vignettes
def wind_of(rng):
    a = rng.uniform(0, 2 * math.pi); return (math.cos(a) * .4, math.sin(a) * .4), a

def arch(seed):
    """A big dead tree fallen across a granite outcrop, bowed over it; icicle curtains hang from its underside."""
    rng = np.random.default_rng(seed + 61000); wind, _ = wind_of(rng)
    L = rng.uniform(7, 10); R0 = rng.uniform(.3, .42); big = rng.uniform(2.4, 3.2)
    rocks = [tall_rock(seed * 10, big, 1.0),
             rock(seed * 10 + 1, big * rng.uniform(.4, .6), (big * rng.uniform(.6, .9), big * rng.uniform(-.4, .4)))]
    if rng.random() < .6: rocks.append(rock(seed * 10 + 2, big * rng.uniform(.3, .45), (-big * rng.uniform(.5, .8), big * rng.uniform(-.5, .5))))
    rk, rparts = bed(rocks, seed, wind, f'outcrop.v{seed}', island=.15); bv = bvh_of([rk])
    td = dead_trunk(f'arch.v{seed}', L, R0, seed, butt='snapped', stubs=(8, 14), longs=3, twigs=False)   # lying root flares read as a ship's bow
    ang = rng.uniform(-.4, .4) + (math.pi if rng.random() < .5 else 0); d = Vector((math.cos(ang), math.sin(ang), 0))
    B = -d * L * rng.uniform(.3, .4) + Vector((0, 0, td['R'](0) * .45))
    # the butt on the ground, the trunk resting on the highest point of the rock it crosses, the crown end
    # sagging a little past that support
    for _ in range(30):                                          # a fallen tree, not a leaning one: at most ~24 degrees
        up, xs = 0.0, L * .5
        for x in np.arange(.5, L, .05):
            q = B + d * x; hit = bv.ray_cast(Vector((q.x, q.y, 60)), Vector((0, 0, -1)))
            if hit[0] is not None and (hit[0].z + td['R'](x) * .9 - B.z) / x > up: up, xs = (hit[0].z + td['R'](x) * .9 - B.z) / x, x
        if up < .45: break
        B -= d * .4
    u = (d + Vector((0, 0, up))).normalized(); droop = rng.uniform(.02, .05)
    for _ in range(20):
        P = [B + u * t - Vector((0, 0, droop * max(0, t - xs) ** 2)) for t in np.linspace(0, L + 1, 240)]
        path = Path(P)
        if clearance(path, td['R'], L, bv) >= -.01: break
        droop *= .6
    objs = [rk, *rparts, *lay(td, path, bv, ice=.9)]
    mid, _ = path.at(L * .5)
    litter(objs, seed, L * .55, keep=bvh_of([o for o in objs if o.type == 'MESH' and o.parent is None]), centre=(mid.x, mid.y))
    return objs, dict(target=(mid.x, mid.y, mid.z * .6), dist=L * .7 + 2.5, height=1.4, az=math.degrees(ang) + rng.uniform(-25, 25), lens=30)

_logs = None
def lean(seed):
    """A long dead trunk leaning 20-35 degrees on a standing broken snag, a log under the snow at its foot."""
    rng = np.random.default_rng(seed + 63000)
    th = math.radians(rng.uniform(25, 40)); Lc = rng.uniform(4.5, 6.5); Rs = rng.uniform(.4, .5); Rl = rng.uniform(.22, .32)
    hc = Lc * math.sin(th); H = hc + 1.2 * (Rs * .65 + .02)      # a stout broken snag, as tall as the trunk needs
    st = dead_trunk(f'standing.v{seed}', H, Rs, seed, butt='roots', taper=.35, stubs=(3, 7), longs=0, twigs=False, top=1.0, flare=.15)   # tall splinters hold it
    objs = lay(st, Path([[0, 0, 0], [0, 0, H + 2]]), standing=True, ice=.15)
    objs.append(trees.mound(st['name'], seed, Rs * 3 + .5, rng.uniform(.06, .12), res=.04))
    pa = st['peaks'][0][0]; sv = Vector((math.cos(pa), math.sin(pa), 0))   # the tallest spire: the trunk passes beside it, not through
    ga = pa + math.pi / 2 * rng.choice([-1, 1]) + rng.uniform(-.3, .3); g = Vector((math.cos(ga), math.sin(ga), 0)); D = hc / math.tan(th)
    off = -sv * st['R'](H) * .45
    G = g * D + off + Vector((0, 0, Rl * .25)); C = Vector((0, 0, hc + Rl * .3)) + off   # the foot half buried; the top wedged in the torn snag
    dirn = (C - G).normalized(); L = (C - G).length + rng.uniform(1.5, 2.5)
    lt = dead_trunk(f'leaning.v{seed}', L, Rl, seed + 1, butt='snapped', stubs=(3, 7), longs=1, twigs=False)
    bv = bvh_of([objs[0]])
    objs += lay(lt, Path([G, G + dirn * (L + 1)]), bv)
    if True:                                                      # an older trunk lying across the foot
        Lg = rng.uniform(3, 5); Rg = rng.uniform(.18, .28); b_ = ga + (math.pi / 2 + rng.uniform(-.5, .5)) * rng.choice([-1, 1])
        e = Vector((math.cos(b_), math.sin(b_), 0)); o_ = g * (D - .8) + off - e * Lg * rng.uniform(.45, .55) + Vector((0, 0, Rg * .4))   # under the low end: it rests on it
        ft = dead_trunk(f'lying.v{seed}', Lg, Rg, seed + 2, butt='snapped', stubs=(1, 4), longs=0, twigs=False)
        objs += lay(ft, Path([o_, o_ + e * (Lg + 1)]))
    litter(objs, seed, D * .6 + 1, keep=bvh_of([o for o in objs if o.type == 'MESH' and o.parent is None]), centre=(g.x * D * .4, g.y * D * .4))
    return objs, dict(target=(g.x * D * .45, g.y * D * .45, H * .35), dist=max(H, D) * 1.0 + 3, height=1.6, az=math.degrees(ga) + rng.uniform(-30, 30), lens=28)

def tallstump(seed):
    """A tall broken stump, its top torn into long splinters, the broken-off top lying beside it."""
    rng = np.random.default_rng(seed + 64000)
    R0 = rng.uniform(.3, .45); H = 2 * R0 * rng.uniform(3, 4)   # stout: 3-4 diameters tall
    st = dead_trunk(f'tallstump.v{seed}', H, R0, seed, butt='roots', taper=.25, stubs=(0, 2), longs=0, twigs=False, flare=.15,
                    unwrap=True, slope=(40, 55))   # big flares marble the grain; no tall spike: on its own it reads as a rod stuck in
    tl = math.radians(rng.uniform(3, 8)); ta = rng.uniform(0, 2 * math.pi)   # a slight lean
    objs = lay(st, Path([[0, 0, 0], [math.cos(ta) * math.tan(tl) * (H + 2), math.sin(ta) * math.tan(tl) * (H + 2), H + 2]]), standing=True, ice=.1, cover=.22)   # snow off the steep break
    objs.append(trees.mound(st['name'], seed, R0 * 3 + .4, rng.uniform(.08, .14), res=.03))
    a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), 0)); Lt = rng.uniform(2, 4); Rt = st['R'](H) * .95
    tp = dead_trunk(f'fallentop.v{seed}', Lt, Rt, seed + 1, butt='snapped', taper=.8, stubs=(0, 2), longs=0, twigs=False, top=.25, unwrap=True)
    s0 = d * (R0 * 1.6 + .3) + Vector((0, 0, Rt * .45)); s1 = Vector((-d.y, d.x, 0)) * rng.uniform(-.6, .6)
    objs += lay(tp, Path([s0, s0 + (d + s1).normalized() * (Lt + 1)]), bvh_of([objs[0]]), ice=.3)
    litter(objs, seed, 3.0, keep=bvh_of([objs[0], tp['tr']]))
    return objs, dict(target=(d.x * .8, d.y * .8, H * .5), dist=H * 1.7 + 2.5, height=1.4, az=math.degrees(a) + rng.choice([0, 180]) + rng.uniform(-25, 25), lens=35)   # the fallen top seen from its side

def earth_patch(name, seed, c, rx, ry, d):
    """The pit the roots came out of: dark torn earth low in the middle, a rim of thrown earth round it and a soft
    bank of snow over the rim, so it reads as a hollow even on flat ground."""
    import bmesh
    s_ = Vector((-d.y, d.x, 0)); out = []
    for kind in ('earth', 'snow'):
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=90, y_segments=90, size=1.0)
        half = max(abs(v.co.x) for v in bm.verts); rr = []
        for v in bm.verts:
            u, w = v.co.x / half * 1.7, v.co.y / half * 1.7
            r = math.hypot(u, w) / (1 + .22 * noise.noise(Vector((u * 2.5, w * 2.5, seed))))
            if kind == 'earth': z = .01 + .12 * math.exp(-((r - .85) / .16) ** 2) + .015 * noise.noise(Vector((u * 9, w * 9, seed + 3)))
            else: z = .26 * math.exp(-((r - 1.1) / .22) ** 2) * (.7 + .5 * noise.noise(Vector((u * 4, w * 4, seed + 5)))) - .03
            v.co = c + d * u * rx + s_ * w * ry + Vector((0, 0, z)); rr.append(r)
        lo, hi = (0, 1.0) if kind == 'earth' else (.82, 1.6)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(lo <= rr[v.index] <= hi for v in f.verts)], context='FACES')
        me = bpy.data.meshes.new(f'{name}.{kind}'); bm.to_mesh(me); bm.free()
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
        me.materials.append(soil_material('pitsoil', .4) if kind == 'earth' else kit.snow_material())
        out.append(bpy.data.objects.new(f'{name}.{kind}', me))
    rng = np.random.default_rng(seed + 71000); acc = trees.Acc()   # clods thrown out on the rim and the snow
    for k in range(int(rng.integers(14, 26))):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(.75, 1.5); rad = rng.uniform(.04, .12)
        rad = .03 + .1 * rng.lognormal(-1, .6) * .5   # angular clods of mixed sizes, half sunk
        acc.blob(c + d * math.cos(a) * r * rx + s_ * math.sin(a) * r * ry + Vector((0, 0, .12 * math.exp(-((r - .95) / .25) ** 2) - rad * .2)), rad, int(rng.integers(999)), flat=rng.uniform(.4, .8), subdiv=1, rough=.5)
    out.append(acc.build(f'{name}.clods', soil_material()))
    return out

def earth_material():
    def make():
        m = bpy.data.materials.new('earth'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L = nt.links.new
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 16; nz.inputs['Detail'].default_value = 10
        L(tc.outputs['Object'], nz.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB'); L(nz.outputs['Fac'], ramp.inputs['Fac'])
        ramp.color_ramp.elements[0].position = .7; ramp.color_ramp.elements[0].color = (.03, .026, .022, 1)
        ramp.color_ramp.elements[1].position = .9; ramp.color_ramp.elements[1].color = (.3, .31, .33, 1)   # crumbs of snow in the dirt
        L(ramp.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .95
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; L(nz.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], p.inputs['Normal'])
        return m
    return trees.mat('earth', make)

def soil_material(name='soil', value=.55):
    """Torn forest soil: the forest_ground_04 photoscan, darker and colder, box-projected on object coordinates."""
    def make():
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = node(nt, 'ShaderNodeOutputMaterial'); tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.3, 1.3, 1.3); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        b = textured_bsdf(nt, mp.outputs['Vector'], 'forest_ground_04', tint=(.6, .55, .5), saturation=.55, value=value, normal=1.6)
        nt.links.new(b.outputs[0], out.inputs[0])
        return m
    return trees.mat(name, make)

def rootplate(seed):
    """A wind-thrown spruce: its shallow root plate torn out and stood on edge, built to the measurements of real ones
    (Stofko & Kodrik 2008: plate ~15x the trunk diameter wide, ~2.3:1 wide to tall, the stem in the lower third by the
    hinge, 0.3 m thick at the stem thinning to nothing at the rim). The face towards the pit is the old underside:
    mineral soil in clumps, 10-30 stones, sinker stubs snapped off, 3-5 thick laterals rising out of the soil and running
    past the rim to pale splintered ends, ~15 medium and ~50 small roots off them, tufts of hair roots; notches between
    the laterals. The back keeps the mossy litter of the old forest floor. Snow only on what faces up."""
    rng = np.random.default_rng(seed + 65000)
    L = rng.uniform(7, 10); R0 = rng.uniform(.17, .24); D = 2 * R0
    W = D * rng.uniform(5, 6.5); Hh = 2 * W / rng.uniform(2, 2.5); UP, DN = .67 * Hh, .33 * Hh; T0 = rng.uniform(.26, .34)
    a = math.radians(215 + rng.uniform(-40, 40)); d = Vector((math.cos(a), math.sin(a), 0)); s_ = Vector((-d.y, d.x, 0)); up = Vector((0, 0, 1))
    C = Vector((0, 0, DN * .85)); ph = rng.uniform(0, 100)
    lat = np.sort(rng.uniform(0, 2 * math.pi, int(rng.integers(3, 6))))   # the laterals' directions in the plate
    def gap(t):                                                     # 1 midway between two laterals that are far apart (a notch), 0 on a lateral
        dd = np.abs((t - lat + np.pi) % (2 * np.pi) - np.pi); k = np.argsort(dd)[:2]; sp = dd[k[0]] + dd[k[1]]
        return kit.smoothstep(.6, 1.6, sp) * (1 - abs(dd[k[0]] - dd[k[1]]) / max(sp, 1e-6))
    def rim(t):
        c_, s2 = math.cos(t), math.sin(t); b = UP if s2 > 0 else DN
        e = 1 / math.sqrt((c_ / W) ** 2 + (s2 / b) ** 2)           # a wide fan, the stem low in it
        return e * (1 - .45 * gap(t) + .1 * noise.noise(Vector((c_ * 2.5, s2 * 2.5, ph))) + .04 * noise.noise(Vector((c_ * 9, s2 * 9, ph + 3))))
    def thick(rho): return T0 * max(0, 1 - rho) ** .7 + .03
    def wf(r, t):
        u, v = r * math.cos(t), r * math.sin(t); rho = min(r / rim(t), 1)
        return -(.75 * thick(rho) + .07 * noise.noise(Vector((u * 2, v * 2, ph + 7))) + .03 * noise.noise(Vector((u * 6, v * 6, ph + 9))))
    def wb(r, t):
        u, v = r * math.cos(t), r * math.sin(t); rho = min(r / rim(t), 1)
        return .25 * thick(rho) + .02 * noise.noise(Vector((u * 2, v * 2, ph + 11)))
    def at(r, t, w): return C + s_ * (r * math.cos(t)) + up * (r * math.sin(t)) + d * w
    NR, NS = 26, 140; ts = np.linspace(0, 2 * math.pi, NS, endpoint=False); vs, fs = [at(0, 0, wf(0, 0))], []
    for i in range(1, NR + 1):
        for t in ts: r = rim(t) * i / NR; vs.append(at(r, t, wf(r, t) if i < NR else (wf(r, t) + wb(r, t)) / 2))
    for i in range(NR - 1, 0, -1):
        for t in ts: r = rim(t) * i / NR; vs.append(at(r, t, wb(r, t)))
    vs.append(at(0, 0, wb(0, 0))); ring = lambda k: 1 + k * NS
    for k in range(NS): fs.append((0, ring(0) + (k + 1) % NS, ring(0) + k))
    for j in range(2 * NR - 2):
        for k in range(NS): fs.append((ring(j) + k, ring(j) + (k + 1) % NS, ring(j + 1) + (k + 1) % NS, ring(j + 1) + k))
    for k in range(NS): fs.append((len(vs) - 1, ring(2 * NR - 2) + k, ring(2 * NR - 2) + (k + 1) % NS))
    me = bpy.data.meshes.new(f'rootplate.v{seed}'); me.from_pydata([tuple(v) for v in vs], [], fs); me.update()
    pl = bpy.data.objects.new(f'rootplate.v{seed}', me); objs = [pl]
    splines, tips = [], []
    def root(t, r_from, r0, past, re, wander=.08, keep_t=False, show=.55, halve=1.0):
        """A root from radius r_from out to `past` metres beyond the rim: under the soil until re, then in and out of
        it; diameter halves every metre; past the rim it carries on and bends towards the pit (old 'down')."""
        pts, rr = [], []; n_ = 18; wr = None; Rr = rim(t) + past; php = rng.uniform(0, 100)
        for j in range(n_):
            f = j / (n_ - 1); r = r_from + (Rr - r_from) * f; t += rng.normal(0, wander / 4)
            w_ = r0 * .5 ** ((r - r_from) / halve) + .003
            expo = kit.smoothstep(re - .1, re + .1, r) * (show + .2 * noise.noise(Vector((r * 3, php, 0))))
            if r <= rim(t): w = wf(r, t) - w_ * (expo - .5) - .1 * (r / W) ** 2; wr = w; p = at(r, t, w)
            else: p = at(r, t, (wr if wr is not None else wf(rim(t), t)) - .6 * (r - rim(t))) - up * .04 * (r - rim(t)) ** 2
            pts.append(p); rr.append(w_)
        return pts, rr
    mids = []
    for t0 in lat:                                                  # 3-5 laterals 10-25 cm thick
        r0 = rng.uniform(.06, .12); past = rng.uniform(.2, .6) if math.sin(t0) < .5 else rng.uniform(.1, .35)   # dominant, in strong relief, snapped short
        pts, rr = root(t0, 0, r0, past, W * rng.uniform(.06, .2), show=.78, halve=2.2); splines.append((pts, rr)); tips.append((pts, rr))
        for m in range(int(rng.integers(2, 5))):                    # ~15 medium roots, 3-9 cm, off the laterals
            rb = rng.uniform(.2, .8) * rim(t0); tt = t0 + rng.choice([-1, 1]) * rng.uniform(.25, .7)
            q, qr = root(tt, rb, rng.uniform(.015, .045), rng.uniform(.05, .3), rb, show=.6, halve=1.5); splines.append((q, qr)); mids.append((tt, rb, q, qr))
            if rng.random() < .5: tips.append((q, qr))
    for k in range(int(rng.integers(20, 30))):                      # small roots, 1-3 cm, near the rim, mostly in the soil (more read as worms)
        t = rng.uniform(0, 2 * math.pi); rb = rim(t) * rng.uniform(.7, .92)
        q, qr = root(t, rb, rng.uniform(.005, .012), rng.uniform(0, .15), rb + .05, wander=.05, show=.35); splines.append((q, qr))
    for k in range(int(rng.integers(8, 14))):                       # sinker roots snapped off: stubs pointing into the pit
        t0 = lat[k % len(lat)] + rng.normal(0, .15); r = rim(t0) * rng.uniform(.15, .6); p0 = at(r, t0, wf(r, t0) + .03); w_ = rng.uniform(.012, .035)
        dn = (-d + Vector(rng.normal(0, .25, 3))).normalized(); ln = rng.uniform(.1, .4)
        q = [p0, p0 + dn * ln * .5 + Vector(rng.normal(0, .015, 3)), p0 + dn * ln]; splines.append((q, [w_, w_ * .8, w_ * .6])); tips.append((q, [w_, w_ * .8, w_ * .6]))
    for k in range(int(rng.integers(10, 18))):                      # tufts of hair roots hanging from the lower and side rim and the face
        t = rng.uniform(math.pi * 1.05, math.pi * 1.95) if rng.random() < .65 else rng.uniform(0, 2 * math.pi)
        p0 = at(rim(t) * rng.uniform(.75, 1.0), t, wf(rim(t), t) * .7)
        for h_ in range(int(rng.integers(4, 9))):
            ln = min(p0.z - .15, rng.uniform(.06, .22))   # short tufts, never wires down to the snow
            if ln < .05: continue
            o = p0 + Vector(rng.normal(0, .03, 3)); q = [o]
            for m_ in range(1, 4): q.append(o + Vector((*(rng.normal(0, .015, 2) + np.array(-d.xy) * .03 * m_), -ln * m_ / 3)))
            splines.append((q, [.005, .004, .003, .0015]))
    rt = trees.tubes(f'roots.v{seed}', splines, lit_bark(trees.bark_material('spruce', twig=True), .4, 1.6)); objs.append(rt)
    h = rt.data.attributes.new('h', 'FLOAT', 'POINT'); h.data.foreach_set('value', np.full(len(rt.data.vertices), .6, np.float32))
    pale = trees.Acc()                                              # snapped ends: pale splintered wood
    for pts, rr in tips:
        e, dd = pts[-1], (pts[-1] - pts[-2]).normalized()
        for q in range(int(rng.integers(2, 4))):
            u_ = dd.orthogonal().normalized(); o = (Matrix.Rotation(rng.uniform(0, 2 * math.pi), 3, dd) @ u_) * rr[-1] * rng.uniform(0, .6)
            splinter(pale, e - dd * .03 + o, dd, o.normalized() if o.length > 1e-6 else u_, rng.uniform(.04, .14) + rr[-1], max(.004, rr[-1] * rng.uniform(.5, .9)), rng)
    pw = pale.build(f'roottips.v{seed}', rest_material(trees.bark_material('snag'))); objs.append(pw)
    clumps = trees.Acc()                                            # soil clinging in clumps and overhangs, not smooth clay
    for k in range(int(rng.integers(50, 80))):
        t = rng.uniform(0, 2 * math.pi); r = rim(t) * math.sqrt(rng.uniform(.02, .95)); rad = rng.uniform(.05, .18) * (1 - .6 * kit.smoothstep(.7, 1, r / rim(t)))   # the lip stays thin
        clumps.blob(at(r, t, wf(r, t) + rad * .3), rad, int(rng.integers(999)), flat=rng.uniform(.5, .9), subdiv=2, rough=.45)
    cl = clumps.build('tmp.clumps', soil_material())
    core = [(pts, [x * .8 for x in rr_]) for pts, rr_ in splines if rr_[0] > .012]
    ct = trees.tubes('tmp.core', core, soil_material()); tmp = joined_copy([pl, cl, ct], 'tmp.soil')
    rm = tmp.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .022
    sm = tmp.modifiers.new('s', 'SMOOTH'); sm.factor = .7; sm.iterations = 4
    me2 = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(tmp)
    me2.materials.clear(); me2.materials.append(soil_material()); me2.materials.append(litter_material())
    nr = np.empty(len(me2.polygons) * 3); me2.polygons.foreach_get('normal', nr); nr = nr.reshape(-1, 3)
    me2.polygons.foreach_set('material_index', (nr @ np.array(d) > .35).astype(np.int32))   # the back keeps the old forest floor
    me2.polygons.foreach_set('use_smooth', np.ones(len(me2.polygons), bool)); me2.update(); pl.data = me2
    for k in range(int(rng.integers(6, 14))):                       # stones the roots tore out, half sunk in the face
        st_ = rock(seed * 50 + k, rng.uniform(.05, .2)); co_, _, _ = kit.mesh_arrays(st_.data)
        t = rng.uniform(0, 2 * math.pi); r = rim(t) * math.sqrt(rng.uniform(.05, .85))
        st_.data.transform(Matrix.Translation(at(r, t, wf(r, t) + .03) - Vector(co_.mean(0)))); objs.append(st_)
        for m_ in st_.data.materials: st_.data.materials[st_.data.materials.find(m_.name)] = greyed(m_, .3, .55)   # dull, soiled
    td = dead_trunk(f'rootfall.v{seed}', L, R0, seed, butt='roots', stubs=(4, 8), longs=0, twigs=False, flare=.3, unwrap=True, top=.6)
    B = C + d * (wb(0, 0) + .05)
    for drop in np.arange(0, 3, .05):
        path = Path(bezier([B, B + d * L * .35, B + d * L * 1.02 - Vector((0, 0, B.z + drop - td['R'](L) * .5))]))
        if path.map([[0, 0, L]])[0][2] < td['R'](L) * .6: break
    objs += lay(td, path, bvh_of([pl]))
    tmp = joined_copy([pl, rt], 'tmp.plate')                        # snow only on what faces up: the top rim and root tops
    cap = kit.snowcap(tmp, seed, depth=.07, cover=.4, voxel=.03, island=.1); cap.parent = None; bpy.data.objects.remove(tmp); objs.append(cap)   # no flecks
    objs += earth_patch(f'pit.v{seed}', seed, -d * (Hh * .3 + T0), Hh * .35, W * .9, d)   # the pit under the face, as wide as the plate
    litter(objs, seed, L * .5, keep=bvh_of([pl, td['tr']]), centre=(d.x * L * .3, d.y * L * .3))
    return objs, dict(target=(d.x * L * .1, d.y * L * .1, C.z + UP * .2), dist=W * 2.2 + 3, height=1.7, az=math.degrees(a) - 90 + rng.choice([-1, 1]) * rng.uniform(50, 65), lens=30)   # three-quarter: the trunk always shows

def litter_material():
    """The old forest floor on the back of a root plate: moss and needle litter (the soil photo tinted olive)."""
    def make():
        m = bpy.data.materials.new('litterfloor'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = node(nt, 'ShaderNodeOutputMaterial'); tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (2, 2, 2); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        b = textured_bsdf(nt, mp.outputs['Vector'], 'forest_ground_04', tint=(.55, .6, .38), saturation=.8, value=.7, normal=1.2)
        nt.links.new(b.outputs[0], out.inputs[0])
        return m
    return trees.mat('litterfloor', make)

def cluster(seed):
    """Three to five boulders bedded together under one pillow of snow, dry grass at their foot."""
    rng = np.random.default_rng(seed + 66000); wind, wa = wind_of(rng)
    big = rng.uniform(2.0, 2.8); rocks = [rock(seed * 10, big)]
    for i in range(1, int(rng.integers(3, 6))):
        sz = big * rng.uniform(.5, .9); a = rng.uniform(0, 2 * math.pi); r_ = (big * .25 + sz * .2) * rng.uniform(.8, 1.0)   # bedded: they overlap
        rocks.append(rock(seed * 10 + i, sz, (math.cos(a) * r_, math.sin(a) * r_)))
    rk, parts = bed(rocks, seed, wind, f'cluster.v{seed}', island=.2); bv = bvh_of([rk]); objs = [rk, *parts]   # holes closed across the joints: one pillow
    litter(objs, seed, big * 1.4, keep=bv)
    return objs, dict(target=(0, 0, big * .3), dist=big * 1.15 + 1.6, height=big * .5 + .5, az=rng.uniform(0, 360), lens=35)

def nook(seed):
    """A boulder with a stump, lingonberry and a juniper or rosehip sheltered in its lee."""
    rng = np.random.default_rng(seed + 67000); wind, wa = wind_of(rng); lee = wa + math.pi
    rk, parts = bed([rock(seed * 10, rng.uniform(1.3, 2.1))], seed, wind, f'nookrock.v{seed}'); bv = bvh_of([rk]); objs = [rk, *parts]
    def put(fn, s, a, off):
        o, ps, _ = fn(s); place([o, *ps], foot(bv, a, off), rng.uniform(0, 6.3)); objs.extend([o, *ps]); return o
    def stump(s_):                                                 # a low broken stump with the same slanted break as the snags
        r_ = np.random.default_rng(s_ + 68000); H = r_.uniform(.5, 1.1); R0 = r_.uniform(.22, .36)
        td = dead_trunk(f'nookstump.v{s_}', H, R0, s_, butt='roots', taper=.15, stubs=(0, 2), longs=0, twigs=False, top=.5, flare=.4,
                        unwrap=True, jag_max=H * .35)   # root buttresses into the snow   # a low stump: the break only takes its top third
        os_ = lay(td, Path([[0, 0, 0], [0, 0, H + 2]]), standing=True, ice=0, cover=.22, depth=.05)   # a thin cap: the break shows
        return os_[0], [*os_[1:], trees.mound(td['name'], s_, R0 * 3 + .3, r_.uniform(.05, .1), res=.03)], R0 * 4
    st = put(stump, seed, lee + rng.uniform(-.6, .6), .6)
    put(plants.juniper if rng.random() < .5 else plants.rosehip, seed, lee + rng.uniform(.7, 1.3) * rng.choice([-1, 1]), .3)
    la = lee + rng.uniform(-1, 1)                                  # lingonberry in one patch against the rock
    for k in range(int(rng.integers(2, 4))): put(plants.lingon, seed * 7 + k, la + rng.uniform(-.35, .35), rng.uniform(.02, .25))
    litter(objs, seed, 2.2, keep=bvh_of([rk, st]), clumps=(2, 4))
    return objs, dict(target=(math.cos(lee) * .6, math.sin(lee) * .6, .5), dist=4.8, height=1.6, az=math.degrees(lee) + 90 + rng.uniform(-35, 35), lens=35)

KINDS = {'arch': arch, 'lean': lean, 'tallstump': tallstump, 'rootplate': rootplate, 'cluster': cluster, 'nook': nook}

if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    gr = kit.stage(sc); sc.cycles.transparent_max_bounces = 48
    gp, _, _ = kit.mesh_arrays(gr.data); gp[:, 2] *= kit.smoothstep(10, 16, np.hypot(gp[:, 0], gp[:, 1]))   # flat under a whole vignette
    gr.data.vertices.foreach_set('co', gp.astype(np.float32).ravel()); gr.data.update()
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    if MODE == 'one': jobs = [(ARGS[1], int(ARGS[2]))]
    else:
        first = int(ARGS[1]) if len(ARGS) > 1 else 1
        kinds = ARGS[2].split(',') if len(ARGS) > 2 else list(KINDS)
        jobs = [(k, first + i) for k in kinds for i in range(2)]
    items = []
    for kind, seed in jobs:
        objs, view = KINDS[kind](seed)
        scene_link(objs); items.append((objs, view))
        print(kind, seed, len(objs), 'objects', sum(len(o.data.polygons) for o in objs if o.type == 'MESH'), 'faces', flush=True)
    def frame(item):
        objs, v = item
        for os_, _ in items:
            for o in os_: o.hide_render = os_ is not objs
        kit.aim(cam, v['target'], v['dist'], v['height'], az=v['az'], lens=v['lens'])
    if MODE == 'one': kit.sheet(sc, items, frame, os.path.join(OUT, f'vig_{ARGS[1]}_{ARGS[2]}.png'), cols=1, size=(1200, 800))
    else: kit.sheet(sc, items, frame, os.path.join(OUT, f'vig_sheet_{jobs[0][1]}.png'), cols=4, size=(480, 320))
