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

def antler(p, d, ln, r0, rng, rise=(.15, .45)):
    """A big dead limb as in the refs: out from the trunk, then curving on towards the crown (+z of the standing trunk),
    a kink or two, a slow taper to a snapped end - a fork of an antler, not a thorn."""
    dd = (d + Vector((0, 0, rng.uniform(.1, .4)))).normalized(); pts, rr = [p.copy()], [r0 * 1.15]; n = 8; k = rng.uniform(*rise)
    for j in range(1, n + 1):
        f = j / n
        dd = (dd + Vector((0, 0, k * 2 / n)) + Vector(rng.normal(0, .05, 3))).normalized()
        if rng.random() < .35: dd = (Matrix.Rotation(rng.uniform(-.45, .45), 3, dd.orthogonal()) @ dd).normalized()   # gnarled, not a rib
        p = p + dd * ln / n; pts.append(p.copy()); rr.append(r0 * (1 - .55 * f) + .004)
    return pts, rr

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

def tall_rock(seed, size, h, at=(0, 0), sink=(.05, .12)):
    """A rock at least h metres tall: the first of a run of seeds whose shape stands that high at this size."""
    best = None
    for k in range(40):
        r = rock(seed + 101 * k, size, at, sink=sink)
        score = min(r.dimensions.z / h, 1) + min(max(r.dimensions.x, r.dimensions.y) / (1.5 * r.dimensions.z), 1)   # tall enough, but a block, not a pillar
        if best is None or score > best[0]:
            if best is not None: bpy.data.objects.remove(best[1])
            best = (score, r)
        else: bpy.data.objects.remove(r)
        if best[0] >= 2: break
    best = best[1]
    return best

def bed(rocks, seed, wind, name, island=.05, snow=(.05, .08)):
    """Rocks bedded together as one mesh, so one snow cap rolls over them all and one drift skirts them."""
    scene_link(rocks)
    with bpy.context.temp_override(active_object=rocks[0], selected_editable_objects=rocks, selected_objects=rocks): bpy.ops.object.join()
    r = rocks[0]; r.name = name
    rng = np.random.default_rng(seed + 51000)
    size = max(r.dimensions.x, r.dimensions.y); h = r.dimensions.z
    cap = kit.snowcap(r, seed, depth=min(h * rng.uniform(*snow), .22), cover=rng.uniform(.25, .4), wind=wind, voxel=.03, island=island)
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

def litter(objs, seed, R, keep=None, centre=(0, 0), clumps=(3, 6), avoid=None):
    """The small stuff the references always have round a set piece, in clumps at the feet of things (dense dry
    grass, fallen twigs, a pebble) thinning out to a few loose pieces within R metres of centre.
    keep = a BVH of the set piece: nothing is put inside it and the clumps are found against it."""
    global _branches
    _branches = _branches or props.scans(props.BRANCHES)
    rng = np.random.default_rng(seed + 70000); spots = []
    def free(p):
        if any((p - q).length < .16 for q in spots) or (avoid is not None and avoid(p)): return False
        if keep is None: return True
        hit = keep.find_nearest(p + Vector((0, 0, .1)))
        return not (hit[0] is not None and (hit[3] < .12 or inside(keep, p + Vector((0, 0, .1)))))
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
            if free(p): k += 1; put(p, 'grass' if rng.random() < .85 else 'twig', seed * 100 + k)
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

def dead_trunk(name, L, R0, seed, butt='roots', taper=.55, stubs=(4, 9), longs=2, twigs=True, top=1.0, flare=.7, unwrap=False, jag_max=9.0, spike=None, slope=(30, 50),
               limb_up=None, wood='snag', teeth=None, tooth=1.0, spire_w=(.3, .45)):
    """A dead conifer trunk built standing from z=0 to L: weathered silver-grey dead wood with a few bark remnants (as
    in the refs), a few big antler limbs (towards limb_up, an angle round the standing trunk: the side that ends up on
    top once it lies) and blunt snapped stubs, thin dead twigs, the top torn into splinters, root flares or a snapped butt."""
    rng = np.random.default_rng(seed + 60000)
    z0 = -.3 if butt == 'roots' else 0.0
    zs = np.linspace(z0, L, max(40, int((L - z0) / .06))); ph = rng.uniform(0, 100)
    c = [Vector((.012 * L * noise.noise(Vector((z * .15, ph, 0))), .012 * L * noise.noise(Vector((z * .15, ph + 5, 0))), z)) for z in zs]
    def R(z): zz = min(max(z, 0), L); return R0 * (1 - taper * zz / L) * (1 + (.5 * flare * math.exp(-zz / .5) if butt == 'roots' else 0)) + .02   # a cone smears the box-projected bark
    tr = trees.trunk(name, c, [R(z) for z in zs], L, seed, flare_amp=flare if butt == 'roots' else 0.0, mat_=wood_material(wood),
                     hero=True, plate=.012 if wood == 'spruce' else .006, splits=int(rng.integers(1, 4)), plate_top=L + 1)   # dead wood: shallow checks, not bark plates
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
            if inside(tb, p) and tb.find_nearest(p)[3] > .015: return p   # in the wood, not just touching a wall
            p.z -= .03 * sgn
        print('FLOAT', name, tuple(round(x, 2) for x in p), 'dropped', flush=True)
        return None                                               # never place what cannot sit in the wood
    splines, spl = [], trees.Acc()
    zz = np.sort(rng.uniform(L * .2, max(L * .25, min(L * .97, L - jag - .1)), int(rng.integers(*stubs)))) if stubs[1] > 0 else []   # none on wood the break tore away
    longs_ = set(rng.choice(len(zz), min(longs, len(zz)), replace=False)) if len(zz) else set()
    for k, z in enumerate(zz):
        lng = k in longs_
        a = limb_up + rng.normal(0, .6) if lng and limb_up is not None else rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), 0))
        ln = min(rng.uniform(1.6, 3.0), L / 3) if lng else rng.uniform(.12, .35)   # most are short blunt stubs
        r0 = R0 * rng.uniform(.18, .3) * (1.2 - z / L * .5)
        if lng: pts, rr = antler(trees.at_height(c, z) + d * R(z) * .5, d, ln, r0 * 1.3, rng)
        else:
            pts, rr = trees.stiff(trees.at_height(c, z) + d * R(z) * .5, d, ln, r0, rng, segs=2, kinks=(0, 1), max_dip=35, min_dip=0, collar=1.15)
            rr = [rr[0] * (1 - .35 * j / (len(rr) - 1)) for j in range(len(rr))]   # a stub snaps off thick and blunt, never a thorn
        dd = (pts[-1] - pts[-2]).normalized(); u = dd.orthogonal().normalized()
        for q in range(int(rng.integers(2, 5))):                # splinters on the ring of the break
            o = (Matrix.Rotation(rng.uniform(0, 2 * math.pi), 3, dd) @ u) * rr[-1] * rng.uniform(.3, .9)
            splines.append(([pts[-1] + o, pts[-1] + o + dd * rng.uniform(.05, .2) + Vector(rng.normal(0, .02, 3))], [rr[-1] * .35, .002]))
        splines.append((pts, rr))
        if lng:                                                 # a fork off a long limb, curving the same way
            j = int(rng.integers(3, len(pts) - 2))
            splines.append(antler(pts[j], (dd + Vector(rng.normal(0, .7, 3))).normalized(), ln * rng.uniform(.35, .55), rr[j] * .7, rng))
    if twigs: trees.dead_whorls(splines, c, max(.5, L * .15), L * .95, rng, L, step=(.25, .55), n=(2, 5), twig_len=(.4, 1.4))
    for k in range(int(rng.integers(*teeth)) if teeth else int(rng.integers(3, 5)) if spike else int(rng.integers(4, 8))):   # splinters: the wall carried on up the high side
        pa = a0 + rng.normal(0, .3 if k == 0 else .45); f = min(1, max(0, .55 + .6 * math.cos(pa - a0))) ** .9; out = Vector((math.cos(pa), math.sin(pa), 0))
        ln = L * rng.uniform(*spike) if spike and k == 0 else jag * f * (rng.uniform(.2, .45) if k == 0 else rng.uniform(.1, .3)) * (tooth if k else 1)   # short: a long thin one reads as a pin
        b0 = c[-1] + out * Rt * rng.uniform(.78, .92) + Vector((0, 0, -jag + jag * f - .15)); b1 = rooted(b0)
        if b1 is None: continue
        splinter(spl, b1, Vector((0, 0, 1)), out, ln + .15 + (b0 - b1).length, Rt * (rng.uniform(*spire_w) if spike and k == 0 else rng.uniform(.25, .4)), rng)   # the tall one is a slab of the wall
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
    bow, oval = L * rng.uniform(.02, .035), rng.uniform(1.08, 1.22); ba = rng.uniform(0, 2 * math.pi)   # no dead tree is a beam
    def pre(co):                                                 # a gentle bow along the trunk and an oval section
        co = np.array(co, float); b_ = bow * np.sin(np.pi * np.clip(co[:, 2] / L, 0, 1)); co[:, 0] = co[:, 0] * oval + b_ * math.cos(ba); co[:, 1] += b_ * math.sin(ba); return co
    return dict(tr=tr, splines=splines, spl=spl, fib=fib, R=R, L=L, R0=R0, seed=seed, name=name, pre=pre, peaks=peaks, c=c, unwrap=R0 if unwrap else None, wood=wood)

def wood_material(wood, twig=False):
    """'snag': weathered silver-grey dead wood with hoar frost (the refs' dead trees); 'spruce': the old lifted photo bark."""
    return frosted(trees.bark_material('snag', twig=twig)) if wood == 'snag' else lit_bark(trees.bark_material('spruce', twig=twig))

def frosted(m, val=1.3, frost=.28):
    """A copy of m lifted to the pale grey of sun-bleached wood, with rime on every side but the underside (the refs'
    dead trees are frosted all round, not only snowed on top)."""
    key = m.name + '.frost'
    if key in bpy.data.materials: return bpy.data.materials[key]
    r = m.copy(); r.name = key; nt = r.node_tree; L_ = nt.links.new
    for p in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']:
        ln = p.inputs['Base Color'].links
        if not ln: continue
        hs = node(nt, 'ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .45; hs.inputs['Value'].default_value = val
        bc = node(nt, 'ShaderNodeBrightContrast'); bc.inputs['Contrast'].default_value = -.3; L_(ln[0].from_socket, bc.inputs['Color']); L_(bc.outputs[0], hs.inputs['Color'])   # no zebra grain
        geo = node(nt, 'ShaderNodeNewGeometry'); z = node(nt, 'ShaderNodeSeparateXYZ'); L_(geo.outputs['Normal'], z.inputs['Vector'])
        nz = node(nt, 'ShaderNodeTexNoise', Scale=9.0, Detail=8.0, Roughness=.7); L_(geo.outputs['Position'], nz.inputs['Vector'])
        side = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); side.inputs['From Min'].default_value = -.5; side.inputs['From Max'].default_value = .3
        L_(z.outputs['Z'], side.inputs['Value'])
        spot = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); spot.inputs['From Min'].default_value = .45; spot.inputs['From Max'].default_value = .6
        spot.inputs['To Max'].default_value = frost; L_(nz.outputs['Fac'], spot.inputs['Value'])
        f = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L_(side.outputs['Result'], f.inputs[0]); L_(spot.outputs['Result'], f.inputs[1])
        mx = node(nt, 'ShaderNodeMix', data_type='RGBA'); ci = [k for k in mx.inputs if k.type == 'RGBA']
        L_(f.outputs[0], mx.inputs['Factor']); L_(hs.outputs['Color'], ci[0]); ci[1].default_value = (.72, .76, .82, 1)
        dk = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); dk.inputs['From Min'].default_value = -.9; dk.inputs['From Max'].default_value = .4
        dk.inputs['To Min'].default_value = .45; L_(z.outputs['Z'], dk.inputs['Value'])          # darker underneath: under flat overcast light a log still reads round
        sh = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); sh.inputs['Factor'].default_value = 1.0; si = [k for k in sh.inputs if k.type == 'RGBA']
        L_([k for k in mx.outputs if k.type == 'RGBA'][0], si[0]); cv = node(nt, 'ShaderNodeCombineColor'); L_(dk.outputs['Result'], cv.inputs[0]); L_(dk.outputs['Result'], cv.inputs[1]); L_(dk.outputs['Result'], cv.inputs[2])
        L_(cv.outputs[0], si[1]); L_([k for k in sh.outputs if k.type == 'RGBA'][0], p.inputs['Base Color'])
    return r

def lay(td, path, bv=None, standing=False, ice=.5, snow=True, cover=.45, depth=None):
    """Put a dead trunk on its path: bend the trunk and splinters, cut limbs where they meet ground or rock, hang
    icicles under trunk and limbs, then lay the snow along the top in the final pose."""
    rng = np.random.default_rng(td['seed'] + 62000); name = td['name']
    tr = td['tr']; bend(tr, path, td['pre'], unwrap=td['unwrap'])   # photo bark, plates in the geometry: fissures that do not repeat
    sp = td['spl'].build(name + '.splinters', wood_material(td['wood'])); bend(sp, path, td['pre']); sp.parent = tr
    fb = td['fib'].build(name + '.fibres', trees.bark_material('snag')); bend(fb, path, td['pre']); fb.parent = tr   # pale torn wood
    splines = []
    for si, (pts, rr) in enumerate(td['splines']):
        is_root = si >= td.get('root_from', 1 << 30)
        w = path.map(td['pre']([tuple(p) for p in pts]))
        keep = len(w)
        for j, p in enumerate(w):
            if p[2] < .02 + rr[j] * .5 or (bv is not None and inside(bv, p)): keep = j + 1; break   # it dives into the snow here
        up_ = (w[-1] - w[0]) / max(1e-6, np.linalg.norm(w[-1] - w[0]))
        if not standing and not is_root and up_[2] > .7 and np.linalg.norm(w[-1] - w[0]) < .7: continue   # a short stub standing straight up reads as a pin
        if keep == len(w) or keep > len(w) * .6 or (is_root and keep >= 3): splines.append(([Vector(p) for p in w[:keep]], rr[:keep]))   # a limb that meets the ground early would stand as a prop: drop it
    br = trees.tubes(name + '.limbs', splines, wood_material(td['wood'], twig=True)); br.parent = tr   # the trunk's own bark
    h = br.data.attributes.new('h', 'FLOAT', 'POINT'); h.data.foreach_set('value', np.full(len(br.data.vertices), .6, np.float32))   # no moss on dead limbs
    parts = [sp, fb, br]
    # icicles: curtains under the trunk, single ones under the limbs
    acc = trees.Acc(); tb = bvh_of([tr]); ph = rng.uniform(0, 100)
    def hang(q, ln):
        hit = bv.ray_cast(q - Vector((0, 0, .01)), Vector((0, 0, -1))) if bv is not None else (None,)
        room = min(q.z - .05, (hit[3] if hit[0] is not None else 1e9) - .05)
        if room > .06: icicle(acc, q + Vector((0, 0, .02)), min(ln, room * .8, .8), rng)
    if ice > 0:
        for s in np.arange(.4, td['L'] * .97, .025):
            if noise.noise(Vector((s * .7, ph, 0))) < -.15 or rng.random() > ice: continue   # long curtains, short bare stretches
            P, T = path.at(s); dn = Vector((0, 0, -1)) - T * -T.z
            if dn.length < .4: continue                               # a standing trunk sheds its ice
            dn.normalize(); sd = T.cross(dn); o = P + dn * (td['R'](s) + 1.0) + sd * td['R'](s) * rng.normal(0, .3)
            hit = tb.ray_cast(o, -dn)
            if hit[0] is not None and hit[1].z < -.3: hang(hit[0], (.2 + 1.1 * rng.lognormal(-.9, .5)) * (.55 + noise.noise(Vector((s * .7, ph, 0)))))   # curtains 0.3-1 m, as in the ref
        for pts, rr in splines:
            if rr[0] > .03 and rng.random() < .6:
                for j in range(1, len(pts)):
                    if rng.random() < .35: hang(pts[j] - Vector((0, 0, rr[j] * .9)), rng.uniform(.05, .3))
    if acc.v: ic = acc.build(name + '.ice', trees.ice_material()); ic.parent = tr; parts.append(ic)
    if snow:
        thick = [(p, r) for p, r in splines if r[0] > .025 and -.4 < (p[-1] - p[0]).normalized().z < .5]   # no snow sleeve on a limb hanging down or reaching up
        tmp = joined_copy([tr, sp, fb] + ([trees.tubes(name + '.thick', thick, br.data.materials[0])] if thick else []), name + '.tmp')
        cap = woodsnow.loaf(tmp, td['seed'], depth=depth or min(.18, td['R0'] * .32), cover=cover, voxel=max(.015, td['R0'] / 14), island=.03,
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
    """As in the ref (aenok): a huge dead tree snapped high up; its own broken stump still stands, and the top, still
    hinged to it by torn wood, spans across to a granite shelf and rests there, the crown end sagging past it; icicle
    curtains hang from the span."""
    rng = np.random.default_rng(seed + 61000); wind, _ = wind_of(rng)
    L = rng.uniform(9, 12); R0 = rng.uniform(.45, .6); big = rng.uniform(3.6, 4.6)   # the refs' dead trees are massive; the rock is a shelf
    rocks = [tall_rock(seed * 10, big, 1.8, sink=(.15, .22)),
             rock(seed * 10 + 1, big * rng.uniform(.4, .6), (big * rng.uniform(.6, .9), big * rng.uniform(-.4, .4)), sink=(.18, .28))]
    if rng.random() < .6: rocks.append(rock(seed * 10 + 2, big * rng.uniform(.3, .45), (-big * rng.uniform(.5, .8), big * rng.uniform(-.5, .5)), sink=(.18, .28)))
    rk, rparts = bed(rocks, seed, wind, f'outcrop.v{seed}', island=.15); bv = bvh_of([rk])
    ang = rng.uniform(-.4, .4) + (math.pi if rng.random() < .5 else 0); d = Vector((math.cos(ang), math.sin(ang), 0))
    Hr = max(v.co.z for v in rk.data.vertices)
    S = -d * (big * .5 + rng.uniform(3.5, 5.0)); Rs = R0 * 1.15; Hs = Hr * rng.uniform(1.35, 1.7) + .5   # the span runs down to the shelf
    st = dead_trunk(f'archstump.v{seed}', Hs, Rs, seed + 5, butt='roots', taper=.2, stubs=(1, 3), longs=0, twigs=False, flare=.35,
                    unwrap=True, slope=(45, 60), spike=(.2, .3))
    objs = [rk, *rparts, *lay(st, Path([S, S + Vector((0, 0, Hs + 2))]), standing=True, ice=.1, cover=.22)]
    objs.append(kit.drift(st['tr'], seed, height=rng.uniform(.25, .35), reach=Rs * 2.5, wind=wind, res=.04, fillet=.06))   # a drift round the stump's foot, its tail to leeward
    td = dead_trunk(f'arch.v{seed}', L, R0, seed, butt='snapped', stubs=(5, 9), longs=3, twigs=False, limb_up=-math.pi / 2)   # lying, standing -y is world up
    B = S + d * (Rs * .95 + R0 * .3) + Vector((0, 0, Hs - st['R'](Hs) * 1.1))   # the hinge: against the stump's torn top, on the rock's side
    bb = bvh_of([rk, st['tr']])
    up, xs = -1.0, L * .5                                          # rest on the highest point it crosses: the line from the hinge
    for x in np.arange(1.0, L, .05):                               # that touches the shelf and nothing cuts
        q = B + d * x; hit = bv.ray_cast(Vector((q.x, q.y, 60)), Vector((0, 0, -1)))
        if hit[0] is not None and (hit[0].z + td['R'](x) * .9 - B.z) / x > up: up, xs = (hit[0].z + td['R'](x) * .9 - B.z) / x, x
    if up < -.9: up, xs = -.25, L * .6                             # no shelf under it: it falls to the ground
    u = (d + Vector((0, 0, up))).normalized(); droop = rng.uniform(.03, .06); sag = xs * rng.uniform(.1, .14)   # it hangs between its two supports: a curve, not a ramp
    for _ in range(20):
        P = [B + u * t - Vector((0, 0, droop * max(0, t - xs) ** 2 + sag * math.sin(math.pi * min(t / xs, 1)))) for t in np.linspace(0, L + 1, 240)]
        path = Path(P)
        if clearance(path, td['R'], L, bv) >= -.01: break
        droop *= .6; sag *= .7
    objs += lay(td, path, bb, ice=.9)
    mid, _ = path.at(xs * .5)
    litter(objs, seed, L * .55, keep=bvh_of([o for o in objs if o.type == 'MESH' and o.parent is None]), centre=(mid.x, mid.y))
    return objs, dict(target=(mid.x, mid.y, Hr * .5), dist=L * .8 + 3, height=1.6, az=math.degrees(ang) + rng.choice([0, 180]) + rng.uniform(-20, 20), lens=28)

_logs = None
def lean(seed):
    """As in the ref (annie-hsu-1): a long dead trunk fallen against a standing dead tree, leaning 25-40 degrees, resting
    on its side below the first stubs; an older trunk lies under the snow at its foot. The standing tree is a snag from
    the approved tree kit."""
    rng = np.random.default_rng(seed + 63000)
    th = math.radians(rng.uniform(25, 40)); Rl = rng.uniform(.4, .5)   # clearly the main mass, thicker than any limb of the snag
    for k in range(20):                                           # a snag tall enough to hold it
        (sn, sparts), Ht = trees.SPECIES['snag'](seed * 7 + k)
        if Ht > 6: break
        for o in [sn, *sparts]: bpy.data.objects.remove(o)
    objs = [sn, *sparts]
    hc = min(rng.uniform(3.0, 4.5), Ht * .6); D = hc / math.tan(th)
    snr = max((Vector(v.co).xy.length for v in sn.data.vertices if abs(v.co.z - hc) < .15), default=.35); Rl = min(Rl, max(.25, snr * .85))   # never thicker than what holds it
    ga = rng.uniform(0, 2 * math.pi); g = Vector((math.cos(ga), math.sin(ga), 0))
    sb = bvh_of([sn]); hit = sb.ray_cast(Vector((0, 0, hc)) + g * 5, -g)
    rs = 5 - hit[3] if hit[0] is not None else .3
    G = g * (D + rs) + Vector((0, 0, -Rl * .35)); C = g * (rs + Rl * .8) + Vector((0, 0, hc))   # the foot sunk in the snow; the top pressed into the snag's side
    dirn = (C - G).normalized(); L = (C - G).length + Rl * .3
    lt = dead_trunk(f'leaning.v{seed}', L, Rl, seed + 1, butt='snapped', taper=.4, flare=.5, stubs=(3, 6), longs=1, twigs=False, limb_up=-math.pi / 2, spike=(.06, .1))   # torn top, flared butt in the snow; one antler: a second reached the ground like a pole
    objs += lay(lt, Path([G, G + dirn * (L + 1)]), sb, cover=.3, depth=Rl * .16)   # a steep trunk keeps a line of snow, not a sleeve
    objs.append(kit.drift(sn, seed, height=.25, reach=1.0, res=.04, fillet=.06))   # the snag stands in a drift
    litter(objs, seed, D * .6 + 1, keep=bvh_of([o for o in objs if o.type == 'MESH' and o.parent is None]), centre=(g.x * D * .4, g.y * D * .4))
    return objs, dict(target=(g.x * D * .45, g.y * D * .45, hc * .5), dist=max(hc * 1.6, D) + 3.5, height=1.6, az=math.degrees(ga) + rng.choice([0, 180]) + rng.uniform(-30, 30), lens=28)   # side-on: aim() puts the camera across az

def tallstump(seed):
    """A tall broken stump, its top torn into long splinters, the broken-off top lying beside it."""
    rng = np.random.default_rng(seed + 64000)
    R0 = rng.uniform(.42, .55); H = 2 * R0 * rng.uniform(2.2, 2.8)   # stout, and low enough that the camera sees the snow on its break
    st = dead_trunk(f'tallstump.v{seed}', H, R0, seed, butt='roots', taper=.25, stubs=(0, 2), longs=0, twigs=False, flare=.35,
                    unwrap=False, slope=(22, 35), spike=(.14, .22), teeth=(5, 8), tooth=2.2, spire_w=(.16, .24))   # a narrow torn spire among teeth 10-25 cm
    tl = math.radians(rng.uniform(3, 8)); ta = rng.uniform(0, 2 * math.pi)   # a slight lean
    phi = st['peaks'][0][0] + math.pi + rng.uniform(-.6, .6)        # the camera on the break's low side, where its snow shows
    co, _, _ = kit.mesh_arrays(st['tr'].data); ac = phi + rng.uniform(-.5, .5)   # a frost crack down the side it sees: a dark split 4-8 cm deep
    th_ = np.arctan2(co[:, 1], co[:, 0]); dth = (th_ - ac + np.pi) % (2 * np.pi) - np.pi; zr = co[:, 2] / H
    z0_ = (rng.uniform(.4, .6) + .3) / H; k_ = np.exp(-(dth / .022) ** 2) * kit.smoothstep(z0_, z0_ + .12, zr) * rng.uniform(.08, .12)   # 2-4 cm wide, shallow, from the break to ~0.5 m above the snow
    co[:, :2] *= (1 - k_)[:, None]; st['tr'].data.vertices.foreach_set('co', co.astype(np.float32).ravel()); st['tr'].data.update()
    fu = st['tr'].data.attributes['furrow']; f_ = np.empty(len(co), np.float32); fu.data.foreach_get('value', f_); fu.data.foreach_set('value', np.maximum(f_, (k_ > .02).astype(np.float32)))
    objs = lay(st, Path([[0, 0, 0], [math.cos(ta) * math.tan(tl) * (H + 2), math.sin(ta) * math.tan(tl) * (H + 2), H + 2]]), standing=True, ice=.1, cover=.35)   # snow caps on the ledges of the break
    top_ = kit.snowcap(st['tr'], seed, depth=.11, cover=.62, voxel=.02, island=.02, shed=(.45, .65), peaks=0); top_.parent = None; objs.append(top_)   # thick caps with round lips on the teeth and ledges
    import bmesh                                                   # only on the break: lower down it fills the hollows between the flares as a tongue
    bm = bmesh.new(); bm.from_mesh(top_.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < H * .6], context='FACES'); bm.to_mesh(top_.data); bm.free()
    objs.append(kit.drift(objs[0], seed, height=rng.uniform(.32, .42), reach=R0 * 1.8, res=.03, fillet=.1))   # one buttressed foot sunk in a drift, no notch between flares
    a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), 0)); Lt = rng.uniform(2, 4); Rt = st['R'](H) * .95
    tp = dead_trunk(f'fallentop.v{seed}', Lt, Rt, seed + 1, butt='snapped', taper=.8, stubs=(0, 2), longs=0, twigs=False, top=.25, unwrap=True)
    s0 = d * (R0 * 2.4 + .7) + Vector((0, 0, Rt * .45)); s1 = Vector((-d.y, d.x, 0)) * rng.uniform(-.6, .6)   # clear of the stump's drift
    objs += lay(tp, Path([s0, s0 + (d + s1).normalized() * (Lt + 1)]), bvh_of([objs[0]]), ice=.3)
    litter(objs, seed, 3.0, keep=bvh_of([objs[0], tp['tr']]))
    return objs, dict(target=(d.x * .8, d.y * .8, H * .5), dist=H * 1.7 + 2.5, height=H * .9 + .6, az=math.degrees(phi + math.pi / 2), lens=35)   # aim() puts the camera at az - 90 degrees: on the low side of the break

def earth_patch(name, seed, c, rx, ry, d, filled=False):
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
            elif kind == 'fill': z = .05 + .04 * noise.noise(Vector((u * 3, w * 3, seed + 7)))
            else: z = .26 * math.exp(-((r - 1.1) / .22) ** 2) * (.7 + .5 * noise.noise(Vector((u * 4, w * 4, seed + 5)))) - .03
            v.co = c + d * u * rx + s_ * w * ry + Vector((0, 0, z)); rr.append(r)
        lo, hi = {'earth': (0, 1.0), 'fill': (0, .5), 'snow': (.82, 1.6)}[kind]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(lo <= rr[v.index] <= hi for v in f.verts)], context='FACES')
        me = bpy.data.meshes.new(f'{name}.{kind}'); bm.to_mesh(me); bm.free()
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
        me.materials.append(cold_soil() if kind == 'earth' and not filled else kit.snow_material())   # filled: snow in the hollow, the rim berm shows it   # filled: snow in the hollow, torn soil at its rim
        out.append(bpy.data.objects.new(f'{name}.{kind}', me))
    rng = np.random.default_rng(seed + 71000); acc = trees.Acc()   # clods thrown out on the rim and the snow
    for k in range(int(rng.integers(14, 26))):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(.75, 1.5); rad = rng.uniform(.04, .12)
        rad = .03 + .1 * rng.lognormal(-1, .6) * .5   # angular clods of mixed sizes, half sunk
        acc.blob(c + d * math.cos(a) * r * rx + s_ * math.sin(a) * r * ry + Vector((0, 0, .12 * math.exp(-((r - .95) / .25) ** 2) - rad * .2)), rad, int(rng.integers(999)), flat=rng.uniform(.4, .8), subdiv=1, rough=.5)
    out.append(acc.build(f'{name}.clods', cold_soil()))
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

def cold_soil():
    """Podzol under conifers: grey-brown, ash-grey streaks, never chocolate (for clods and the pit's torn wall)."""
    def make():
        m = bpy.data.materials.new('coldsoil'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = node(nt, 'ShaderNodeOutputMaterial'); tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.3, 1.3, 1.3); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        b = textured_bsdf(nt, mp.outputs['Vector'], 'forest_ground_04', tint=(.6, .62, .66), saturation=.35, value=1.0, normal=1.6)   # mid grey: never a black hole
        nt.links.new(b.outputs[0], out.inputs[0])
        return m
    return trees.mat('coldsoil', make)

def pad(name, seed, lift, c, rx, ry, R=11.0, res=.06):
    """Local ground: a snow pad `lift` m above the stage ground, feathered down to it over the last metres (too gentle
    to see), with a bowl at c (radii rx, ry) dropping back to the stage ground and a berm of thrown-out snow round it."""
    import bmesh
    n = int(2 * R / res); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=R)
    ph = seed * 1.37; cut = []
    for v in bm.verts:
        x, y = v.co.x, v.co.y; r = math.hypot(x, y)
        u, w = (x - c.x) / rx, (y - c.y) / ry; e = math.hypot(u, w) / (1 + .15 * noise.noise(Vector((u * 2, w * 2, ph))))
        z = lift * (1 - float(kit.smoothstep(R * .55, R * .98, r)))
        z -= lift * .85 * float(kit.smoothstep(1.0, .5, e)) * (.9 + .1 * noise.noise(Vector((u * 3, w * 3, ph + 4))))   # the bowl, its floor just above the stage ground
        z += .13 * math.exp(-((e - 1.08) / .16) ** 2) * (.7 + .5 * noise.noise(Vector((u * 4, w * 4, ph + 7))))     # the berm
        v.co.z = z + .004 - .016 * float(kit.smoothstep(R * .9, R * .99, r)); cut.append(r > R * .99)   # the edge tucks under the stage ground: no step
    bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(cut[v.index] for v in f.verts)], context='FACES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update(); me.materials.append(ground_material())
    return bpy.data.objects.new(name, me)

_plate = None
def rootplate(seed):
    """A wind-thrown spruce, built to the forestry numbers (Stofko & Kodrik 2008: plates ~2.3:1 wide to tall, 0.3 m thick,
    the stem axis a third of the way up, the lower third down in the pit; thick laterals snapped at the rim). The plate
    is the root_cluster_01 photoscan stretched to those proportions and stood at 80-85 degrees, greyed to a podzol; snapped
    laterals run out of its rim in the plate's plane and droop, ending in splinters; a fringe of fine rootlets hangs from
    the lower rim; the trunk's flared butt sits in its back a third of the way up; the pit in front is snowed in."""
    global _plate
    rng = np.random.default_rng(seed + 65000)
    if _plate is None:
        _plate = append_objects('root_cluster_01_2k', ['root_cluster_01'])['root_cluster_01']
        for i, m in enumerate(_plate.data.materials): _plate.data.materials[i] = frosted(m, val=1.7, frost=.3)   # soil, not rock: no lichen or moss; greyed, rimed
    L = rng.uniform(7, 10); R0 = rng.uniform(.3, .38)
    lift = rng.uniform(.5, .6); W = 2 * R0 * rng.uniform(6, 7); Hg = W / rng.uniform(1.4, 1.7) + lift * .7; sink = lift * .92 + Hg * .05   # its foot below the pit floor: a soil wall, no gap   # forestry says 2.3:1, but that low it reads as a boulder
    pl = _plate.copy(); pl.data = _plate.data.copy(); pl.name = f'rootplate.v{seed}'
    kx, kh = W / 4.1, Hg / 3.07                                   # the scan: 4.1 m across, its slab 3.07 m from hinge to top
    tilt = math.radians(rng.uniform(52, 57))                       # scanned at ~28 degrees: stand it at 80-85
    R = Matrix.Rotation(rng.normal(0, .06), 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X')
    pl.data.transform(Matrix.Translation((0, 0, -sink)) @ R @ Matrix.Diagonal((kx, kh, kh, 1)) @ Matrix.Translation((0, 1.69, 0))); pl.data.update()
    co, _, _ = kit.mesh_arrays(pl.data); Pc = Vector(co.mean(0))
    a1 = (R.to_3x3() @ Vector((1, 0, 0))).normalized(); a2 = (R.to_3x3() @ Vector((0, 2.68, 1.51))).normalized()   # across, and up the plate
    nrm = a1.cross(a2).normalized(); nrm = -nrm if nrm.y > 0 else nrm            # the face, towards the pit
    hinge = Vector((0, 0, -sink)) + R.to_3x3() @ Vector((0, 0, -.05))
    # the outline in the plate's plane: how far the soil reaches at each angle round the centre
    rel = co - np.array(Pc); u_, w_ = rel @ np.array(a1), rel @ np.array(a2); ang = np.arctan2(w_, u_); rad = np.hypot(u_, w_)
    # a torn outline, not a shield: the rim pulled in by low noise round the plate and 2-3 bites out of the upper half
    nb = 180; bi = ((ang + np.pi) / (2 * np.pi) * nb).astype(int) % nb
    rim0 = np.zeros(nb); np.maximum.at(rim0, bi, rad); rim0 = np.maximum(rim0, np.roll(rim0, 1)); rim0 = np.maximum(rim0, np.roll(rim0, -1))
    tb = (np.arange(nb) + .5) / nb * 2 * np.pi - np.pi; ph = rng.uniform(0, 100)
    pull = np.array([.2 * (noise.noise(Vector((math.cos(t) * 1.6, math.sin(t) * 1.6, ph))) + .5) + .05 * noise.noise(Vector((math.cos(t) * 6, math.sin(t) * 6, ph + 9))) for t in tb])   # no straight side anywhere
    for _ in range(int(rng.integers(2, 4))):
        tc_ = rng.uniform(.4, math.pi - .4); wd = rng.uniform(.25, .4) / max(rim0.max(), 1)
        pull += rng.uniform(.25, .4) / max(rim0.max(), 1) * np.exp(-(((tb - tc_ + np.pi) % (2 * np.pi) - np.pi) / wd) ** 2)
    rim1 = rim0 * np.clip(1 - pull, .55, 1); inner = rim0 * .45; rv, rv1, iv = rim0[bi], rim1[bi], inner[bi]
    k_ = np.where(rad > iv, (rv1 - iv) / np.maximum(rv - iv, 1e-6), 1.0); nr_ = np.where(rad > iv, iv + (rad - iv) * k_, rad)
    sc_ = np.where(rad > 1e-6, nr_ / np.maximum(rad, 1e-6), 1.0)
    co = np.array(Pc) + rel - (u_ * (1 - sc_))[:, None] * np.array(a1) - (w_ * (1 - sc_))[:, None] * np.array(a2)
    pl.data.vertices.foreach_set('co', co.astype(np.float32).ravel()); pl.data.update()
    rel = co - np.array(Pc); u_, w_ = rel @ np.array(a1), rel @ np.array(a2); ang = np.arctan2(w_, u_); rad = np.hypot(u_, w_)
    def rim(t):
        sel = np.abs((ang - t + np.pi) % (2 * np.pi) - np.pi) < .07
        return float(rad[sel].max()) if sel.any() else float(rad.max()) * .8
    wood = wood_material('snag', twig=True); racc, fine, fib = [], [], trees.Acc()
    def root(t, r0, ext):
        e = (a1 * math.cos(t) + a2 * math.sin(t)).normalized(); rr_ = rim(t)
        if rr_ * math.sin(t) + Pc.z < .05: return                  # that part of the rim is under the snow
        q = Pc + e * rr_ * .9; dd = (Matrix.Rotation(rng.normal(0, .25), 3, nrm) @ e).normalized()   # radial, +-15 degrees
        side = nrm.cross(dd).normalized(); n_ = 7; ln = rr_ * .14 + ext; ph = rng.uniform(0, 6.3); wav = rng.uniform(2, 3)
        pts, rr = [q.copy()], [r0]
        for j in range(1, n_ + 1):
            f = j / n_; droop = math.radians(5 + 15 * f) * min(1, ln / .6)
            dj = (dd * math.cos(droop) - Vector((0, 0, math.sin(droop)))).normalized()
            q = q + dj * ln / n_; pts.append(q + side * .04 * ln * math.sin(ph + wav * 2 * math.pi * f)); rr.append(r0 * (1 - .5 * f))   # stubby, tapering to a snapped end
        return pts, rr, dj
    ts = list(np.concatenate([rng.normal(-.2, .3, 3), rng.normal(math.pi + .2, .3, 3), rng.normal(math.pi / 4, .3, 3), rng.normal(3 * math.pi / 4, .3, 3), rng.normal(math.pi / 2, .4, 2)]))   # all round the rim
    for k, t in enumerate(ts):                                     # thick laterals and medium roots
        thick = k % 2 == 0
        r = root(t, rng.uniform(.035, .075) if thick else rng.uniform(.012, .028), min(.6, .18 * rng.lognormal(.4, .4)) if thick else rng.uniform(.12, .35))
        if r is None: continue
        pts, rr, dj = r; racc.append((pts, rr))
        if thick:                                                  # torn, never cut: slivers fanning off the end
            for _ in range(int(rng.integers(3, 7))):
                o = dj.orthogonal().normalized(); o = (Matrix.Rotation(rng.uniform(0, 6.3), 3, dj) @ o).normalized()
                splinter(fib, pts[-1] - dj * .03 + o * rr[-1] * rng.uniform(0, .6), (dj + o * rng.uniform(.15, .45)).normalized(), o,
                         rng.uniform(.05, .2), rr[-1] * rng.uniform(.4, .8), rng)
    for _ in range(int(rng.integers(90, 140))):                    # the fringe of fine rootlets hanging from the sides and the lower rim
        t = rng.choice([rng.uniform(-.7, .5), rng.uniform(math.pi - .5, math.pi + .7)]); e = a1 * math.cos(t) + a2 * math.sin(t)
        q = Pc + e * rim(t) * rng.uniform(.9, 1.0) + nrm * rng.uniform(-.05, .1)
        if q.z < .03: continue
        ln = rng.uniform(.1, .4); pts = [q]
        for j in range(4): pts.append(pts[-1] + Vector((*rng.normal(0, .025, 2), -ln / 4)))
        fine.append((pts, [.004, .0035, .003, .0025, .002]))
    # the face: snapped root stubs standing out of the soil, stones lifted with the plate, a fringe of rootlets along the bottom
    pb0 = bvh_of([pl]); stones = []
    def face_point(u, w):
        o = Pc + a1 * u + a2 * w; hit = pb0.ray_cast(o + nrm * 3, -nrm)
        return hit[0] if hit[0] is not None and hit[1].dot(nrm) > .2 else None
    for _ in range(int(rng.integers(6, 10))):                      # stubs 12-35 cm out of the face, drooping, torn ends
        t = rng.uniform(0, 2 * math.pi); q = face_point(*(np.array([math.cos(t), math.sin(t) * .8]) * rim(t) * rng.uniform(.2, .7)))
        if q is None or q.z < .15: continue
        e = (a1 * math.cos(t) + a2 * math.sin(t)).normalized(); dd = (nrm * .75 + e * .45 - Vector((0, 0, .2))).normalized()
        r0 = rng.uniform(.035, .07); ln = rng.uniform(.12, .35); pts = [q - nrm * .06, q + dd * ln * .5, q + dd * ln - Vector((0, 0, ln * .1))]
        racc.append((pts, [r0 * 1.2, r0 * .85, r0 * .6]))
        for _ in range(int(rng.integers(2, 5))):
            o = dd.orthogonal().normalized(); o = (Matrix.Rotation(rng.uniform(0, 6.3), 3, dd) @ o).normalized()
            splinter(fib, pts[-1] - dd * .02 + o * r0 * .5 * rng.random(), (dd + o * .3).normalized(), o, rng.uniform(.04, .12), r0 * rng.uniform(.4, .7), rng)
    for k in range(int(rng.integers(4, 8))):                       # stones 12-30 cm, half sunk in the soil
        u, w = rng.uniform(-.6, .6) * W * .5, rng.uniform(-.5, .3) * Hg * .5; q = face_point(u, w)
        if q is None or q.z < .15: continue
        sz = rng.uniform(.12, .3); st_ = rock(seed * 50 + k, sz, sink=(0, 0)); st_.data.transform(Matrix.Translation(q + nrm * sz * .12 - Vector((0, 0, sz * .45)))); st_.data.update(); stones.append(st_)
        stones.append(kit.snowcap(st_, seed + k, depth=.03, cover=.45, voxel=.01, island=.01)); stones[-1].parent = None   # a rim of snow: a stone, not a hole
    for _ in range(int(rng.integers(60, 100))):                    # rootlets hanging off the lower face
        u, w = rng.uniform(-.8, .8) * W * .5, rng.uniform(-.7, -.2) * Hg * .5; q = face_point(u, w)
        if q is None or q.z < .1: continue
        ln = rng.uniform(.08, .3); pts = [q + nrm * .01]
        for j in range(4): pts.append(pts[-1] + Vector((*rng.normal(0, .02, 2), -ln / 4)) + nrm * .008)
        fine.append((pts, [.0045, .004, .0035, .003, .0025]))
    roots = trees.tubes(f'rimroots.v{seed}', racc + fine, wood); objs = [pl, roots, *stones]
    if fib.v: objs.append(fib.build(f'rootends.v{seed}', trees.bark_material('snag')))
    tmp = joined_copy([pl, roots], f'tmp.plate{seed}')
    cap = kit.snowcap(tmp, seed, depth=.09, cover=.5, voxel=.022, island=.025); cap.parent = None   # a bead on the top rim, lines on the roots
    bpy.data.objects.remove(tmp); objs.append(cap)   # its foot is in the pad's bowl and berm, no drift sheet over the pit
    import bmesh                                                    # no cap on the hinge lip down in the pit: it shows as a white card
    bm = bmesh.new(); bm.from_mesh(cap.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < .25], context='FACES'); bm.to_mesh(cap.data); bm.free()
    tops = sorted(t for t in np.linspace(.15, math.pi - .15, 60))                 # a rounded bead of snow along the top rim (a near-vertical plate
    bead = [(Pc + (a1 * math.cos(t) + a2 * math.sin(t)) * rim(t) * .985 + Vector((0, 0, .03)), (.04 + .11 * math.sin(t) ** 3) * (.75 + .5 * (noise.noise(Vector((t * 3, seed, 0))) + .5))) for t in tops]   # thick on top, thinning to nothing down the sides
    bead = [(p, r) for p, r in bead if p.z > .3]
    gaps = rng.uniform(.3, math.pi - .3, int(rng.integers(2, 4)))   # broken in 2-3 places
    runs, cur = [], []
    for t, (p, r) in zip(tops, bead):
        if p.z > .3 and r > .045 and all(abs(t - g) > .09 for g in gaps): cur.append((p, r))
        elif len(cur) > 3: runs.append(cur); cur = []
        else: cur = []
    if len(cur) > 3: runs.append(cur)
    def taper(run): n = len(run); return [r * min(1, (min(i, n - 1 - i) / 3) ** .7) + .004 for i, (_, r) in enumerate(run)]   # each piece feathers out, no cut ends
    if runs: objs.append(trees.tubes(f'rimsnow.v{seed}', [([p for p, _ in run], taper(run)) for run in runs], kit.snow_material()))
    td = dead_trunk(f'rootfall.v{seed}', L, R0, seed, butt='roots', stubs=(4, 8), longs=1, twigs=False, flare=.45, unwrap=True, top=.6, limb_up=-math.pi / 2)
    az = rng.choice([-1, 1]) * rng.uniform(20, 35); ta = math.radians(rng.uniform(30, 45)) * np.sign(az)   # the trunk angles to the camera's side: off the line of sight, it shows past the plate
    d = Vector((math.sin(ta), math.cos(ta), 0))
    Q = hinge + a2 * max(Hg * .33, R0 * 1.7 + .2 + sink); pb = bvh_of([pl]); f1 = pb.ray_cast(Q + nrm * 3, -nrm)   # the butt in the plate's back, a third of the way up (never so low the trunk is buried):
    f2 = pb.ray_cast(f1[0] - nrm * .01, -nrm) if f1[0] is not None else (None,)        # find the back face, so the flares end in the soil
    back = f2[0] if f2[0] is not None and f2[3] < .8 else (f1[0] - nrm * .3 if f1[0] is not None else Q - nrm * .3)
    B = back - nrm * (R0 * .9 + .3)                               # the whole butt behind the back face: the flares spread along it, never through
    for drop in np.arange(0, 3, .05):
        path = Path(bezier([B, B + d * L * .35, B + d * L * 1.02 - Vector((0, 0, B.z + drop - td['R'](L) * .5))]))
        if path.map([[0, 0, L]])[0][2] < td['R'](L) * .6: break
    objs += lay(td, path)
    litter(objs, seed, L * .45, keep=bvh_of([td['tr'], pl]), centre=(0, L * .2), avoid=lambda p: ((p.x / (W * .5)) ** 2 + ((p.y + .75) / 1.15) ** 2) < 1)   # nothing in the pit: it would float over the bowl
    place(objs, (0, 0, lift))
    objs.append(pad(f'pitpad.v{seed}', seed, lift, Vector((0, -.75, 0)), W * .45, 1.0))   # the pit: a bowl with a berm, its inner wall in shadow
    # (az chosen with the trunk's direction above: nearly face-on, the pit reads)
    Ht = max(v.co.z for v in pl.data.vertices)
    return objs, dict(target=(0, .4, Ht * .45 + lift), dist=W * .9 + 3.5, height=1.6 + lift, az=az, lens=30)   # the face in three-quarter, the trunk going away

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
    big = rng.uniform(2.0, 2.8); rocks = [rock(seed * 10, big, sink=(.18, .28))]   # bedded a fifth deep
    for i in range(1, int(rng.integers(3, 6))):
        sz = big * rng.uniform(.5, .9); a = rng.uniform(0, 2 * math.pi); r_ = (big * .25 + sz * .2) * rng.uniform(.8, 1.0)   # bedded: they overlap
        rocks.append(rock(seed * 10 + i, sz, (math.cos(a) * r_, math.sin(a) * r_), sink=(.15, .3)))
    rk, parts = bed(rocks, seed, wind, f'cluster.v{seed}', island=.2, snow=(.08, .12)); bv = bvh_of([rk]); objs = [rk, *parts]   # holes closed across the joints: one pillow
    litter(objs, seed, big * 1.4, keep=bv)
    return objs, dict(target=(0, 0, big * .3), dist=big * 1.15 + 1.6, height=big * .5 + .5, az=rng.uniform(0, 360), lens=35)

def nook(seed):
    """A boulder with a stump, lingonberry and a juniper or rosehip sheltered in its lee."""
    rng = np.random.default_rng(seed + 67000); wind, wa = wind_of(rng); lee = wa + math.pi
    rk, parts = bed([tall_rock(seed * 10, rng.uniform(2.0, 2.8), 1.2)], seed, wind, f'nookrock.v{seed}', island=.2, snow=(.07, .1)); bv = bvh_of([rk]); objs = [rk, *parts]   # a sheltering rock, one continuous cap
    def put(fn, s, a, off):
        o, ps, _ = fn(s); place([o, *ps], foot(bv, a, off), rng.uniform(0, 6.3)); objs.extend([o, *ps]); return o
    def stump(s_):                                                 # a low broken stump with the same slanted break as the snags
        r_ = np.random.default_rng(s_ + 68000); H = r_.uniform(.9, 1.6); R0 = r_.uniform(.25, .38)   # a snapped trunk, not a sawn stump
        td = dead_trunk(f'nookstump.v{s_}', H, R0, s_, butt='roots', taper=.15, stubs=(0, 2), longs=0, twigs=False, top=.5, flare=.2,
                        unwrap=True, jag_max=H * .55, spike=(.15, .25))   # unrolled bark: straight grain, never agate
        os_ = lay(td, Path([[0, 0, 0], [0, 0, H + 2]]), standing=True, ice=0, cover=.45, depth=.08)   # caps on the teeth
        return os_[0], [*os_[1:], kit.drift(os_[0], s_, height=r_.uniform(.12, .2), reach=R0 * 1.6, res=.03, fillet=.05)], R0 * 4   # a drift, not a mound: a mound's wide flat skirt shows its edge in a low sun
    sg = rng.choice([-1, 1]); st = put(stump, seed, lee - sg * rng.uniform(.1, .4), .12)   # tucked against the rock
    la_ = lee + sg * rng.uniform(.5, .7); p0 = foot(bv, la_, .05); dv = Vector((math.cos(la_), math.sin(la_), 0))   # a log run out from the rock past the stump: the pocket's other wall
    Lg = rng.uniform(2.4, 3.4); Rg = rng.uniform(.26, .34); lg = dead_trunk(f'nooklog.v{seed}', Lg, Rg, seed + 3, butt='snapped', stubs=(1, 3), longs=0, twigs=False, top=.3)   # a short tear: no stray shards
    objs += lay(lg, Path([p0 + Vector((0, 0, Rg * .5)), p0 + Vector((0, 0, Rg * .5)) + (dv - Vector((-dv.y, dv.x, 0)) * sg * .45).normalized() * (Lg + 1)]), bv)   # turning in towards the stump
    put(plants.juniper if rng.random() < .5 else plants.rosehip, seed, lee + rng.uniform(.7, 1.3) * rng.choice([-1, 1]), .3)
    la = lee + rng.uniform(-1, 1)                                  # lingonberry in one patch against the rock
    for k in range(int(rng.integers(2, 4))): put(plants.lingon, seed * 7 + k, la + rng.uniform(-.35, .35), rng.uniform(.02, .25))
    litter(objs, seed, 2.2, keep=bvh_of([rk, st]), clumps=(2, 4))
    return objs, dict(target=(math.cos(lee) * .6, math.sin(lee) * .6, .5), dist=4.8, height=1.6, az=math.degrees(lee) + 90 + rng.uniform(-35, 35), lens=35)

KINDS = {'arch': arch, 'lean': lean, 'tallstump': tallstump, 'rootplate': rootplate, 'cluster': cluster, 'nook': nook}

# ---------------------------------------------------------------- context (the refs never show a prop alone)
def ground_material():
    """The stage snow with dark patches of bare earth and flattened grass showing through, as on every ref's floor."""
    def make():
        m = kit.snow_material().copy(); m.name = 'groundsnow'; nt = m.node_tree; L_ = nt.links.new
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); snow = out.inputs['Surface'].links[0].from_socket
        geo = node(nt, 'ShaderNodeNewGeometry'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.7, .7, .7)
        L_(geo.outputs['Position'], mp.inputs['Vector'])
        soil = textured_bsdf(nt, mp.outputs['Vector'], 'forest_ground_04', tint=(.7, .6, .42), saturation=.75, value=.95, normal=1.2)   # matted dead grass and earth
        nz = node(nt, 'ShaderNodeTexNoise', Scale=1.6, Detail=8.0, Roughness=.65); L_(geo.outputs['Position'], nz.inputs['Vector'])   # small patches, not decals
        r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = .67; r.inputs['From Max'].default_value = .685
        L_(nz.outputs['Fac'], r.inputs['Value'])
        mx = node(nt, 'ShaderNodeMixShader'); L_(r.outputs['Result'], mx.inputs[0]); L_(snow, mx.inputs[1]); L_(soil.outputs[0], mx.inputs[2])
        L_(mx.outputs[0], out.inputs['Surface'])
        return m
    return trees.mat('groundsnow', make)

def fog(density=.012, size=520, top=18.0):
    """Valley fog: a low slab of constant-density volume over the whole stage, so distance fades into it while the sun
    and sky above still come through (a tall box or a world volume blacks the scene out)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, top / 2 - 1)); c = bpy.context.active_object; c.name = 'fog'
    c.scale = (size, size, top + 1)
    m = bpy.data.materials.new('fog'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = node(nt, 'ShaderNodeOutputMaterial'); v = node(nt, 'ShaderNodeVolumeScatter')
    v.inputs['Color'].default_value = (.78, .84, .93, 1); v.inputs['Density'].default_value = density; v.inputs['Anisotropy'].default_value = .4
    nt.links.new(v.outputs[0], o.inputs['Volume']); c.data.materials.append(m)
    return c

_pool = None
def tree_pool():
    """A few finished trees from the approved tree kit, each a collection to place as instances behind the vignettes."""
    global _pool
    if _pool is None:
        _pool = []
        for kind, s in (('snag', 3), ('snag', 7), ('spruce', 2), ('snag', 13), ('snag', 11)):
            (tr, parts), H = trees.SPECIES[kind](s)
            col = bpy.data.collections.new(f'pool.{kind}.{s}')
            for o in [tr, *parts]: col.objects.link(o)
            _pool.append((col, H))
    return _pool

def backdrop(seed, v):
    """What stands behind a vignette in the refs: a granite wall a few metres back, dead and living trees fading into
    the fog, all on the far side of the set piece from the camera."""
    rng = np.random.default_rng(seed + 90000); wind, _ = wind_of(rng)
    a = math.radians(v['az']); fwd = Vector((-math.sin(a), math.cos(a), 0)); side = Vector((fwd.y, -fwd.x, 0))
    T = Vector((v['target'][0], v['target'][1], 0)); objs = []
    big = rng.uniform(7, 10); wc = T + fwd * (v['dist'] * .8 + big * .6) + side * rng.choice([-1, 1]) * rng.uniform(5, 9)   # behind and aside: never one silhouette with the set piece
    w = tall_rock(seed * 31 + 5, big, 3.2, at=(wc.x, wc.y), sink=(.15, .25))   # bedded deep: a wall, never a slab hovering
    cap = kit.snowcap(w, seed, depth=.22, cover=.35, voxel=.07, wind=wind, island=.25)
    dr = kit.drift(w, seed, height=.35, reach=1.6, wind=wind, res=.04, fillet=.08)   # fine enough that its rim does not comb
    objs += [w, cap, dr]
    pool = tree_pool(); placed = []
    for k in range(int(rng.integers(6, 10))):
        for _ in range(30):
            d_ = rng.uniform(5, 26); s_ = rng.uniform(-.9, .9) * (d_ * .55 + 2)
            p = T + fwd * d_ + side * s_
            if all((p - q).length > 2.5 for q in placed) and (p - wc).length > big * .6: break
        placed.append(p)
        col, H = pool[int(rng.integers(len(pool)))]
        e = bpy.data.objects.new(f'bg.{seed}.{k}', None); e.instance_type = 'COLLECTION'; e.instance_collection = col
        e.location = p; e.rotation_euler.z = rng.uniform(0, 2 * math.pi); objs.append(e)
    return objs

def feather(objs, h=.06):
    """Snow skirts (drifts, mounds, banks, pads) meet the stage ground with a crease of shading where their slope meets
    its flat; bend their normals to straight up as they thin out to the ground, so the seam disappears."""
    for o in objs:
        if o.type != 'MESH' or not o.data.materials or not any(m and m.name.startswith(('snow', 'groundsnow')) for m in o.data.materials): continue
        if not any(k in o.name for k in ('drift', 'mound', 'bank', 'pad')): continue
        M = o.matrix_world; me = o.data
        if 'mound' in o.name:                                       # no wide band a few millimetres over the ground: it shows as a hard-edged pale patch
            dz = (M.to_3x3().inverted_safe() @ Vector((0, 0, 1)))
            for v in me.vertices:
                z = (M @ v.co).z
                if z < .012: v.co -= dz * (.02 * (1 - max(z, 0) / .012))
            me.update()
        up = (o.matrix_world.to_3x3().inverted_safe() @ Vector((0, 0, 1))).normalized()
        ns = []
        for v in me.vertices:
            z = (M @ v.co).z; w = float(kit.smoothstep(.003, h, z))
            ns.append((up.lerp(v.normal, w)).normalized())
        me.normals_split_custom_set_from_vertices(ns)
        for i, m in enumerate(me.materials):                       # a skirt is a thin sheet over the ground: random-walk SSS through the two
            if m and m.name == 'snow': me.materials[i] = skirt_snow()   # overlapping surfaces lights it up as a pale patch with a hard edge

_skirt = None
def skirt_snow():
    global _skirt
    if _skirt is None:
        _skirt = kit.snow_material().copy(); _skirt.name = 'snowskirt'
        for n in _skirt.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED': n.inputs['Subsurface Weight'].default_value = 0.0
    return _skirt

CONTEXT = os.environ.get('CONTEXT', '1') == '1'

def run_stage(ARGS, OUT, prefix='vig', kinds=None):
    """Build the test stage, every job's set piece (+ backdrop) and render them: one large shot or a contact sheet."""
    KINDS_ = kinds or KINDS; MODE = ARGS[0]
    sc = bpy.context.scene
    gr = kit.stage(sc, hdri='kloofendal_28d_misty_puresky' if CONTEXT else 'kloppenheim_06_puresky', sun_el=22.0 if CONTEXT else 16.0)
    sc.cycles.transparent_max_bounces = 48; sc.cycles.sample_clamp_indirect = 2.5   # no fireflies off the ice
    if CONTEXT:                                                  # the refs' light: overcast blue-grey, a weak gold sun, fog in depth
        sun = bpy.data.lights['sun']; sun.energy = 2.2; sun.color = (1, .9, .8); sun.angle = math.radians(5)
        wn = sc.world.node_tree; bg_ = wn.nodes['Background']; bg_.inputs['Strength'].default_value = .6
        tint = wn.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1.0
        ti = [k for k in tint.inputs if k.type == 'RGBA']; wn.links.new(wn.nodes['Environment Texture'].outputs['Color'], ti[0]); ti[1].default_value = (.62, .76, 1.0, 1)
        wn.links.new([k for k in tint.outputs if k.type == 'RGBA'][0], bg_.inputs['Color'])
        if os.environ.get('GROUND', '1') == '1': gr.data.materials[0] = ground_material()
        fog()
    gp, _, _ = kit.mesh_arrays(gr.data); gp[:, 2] *= kit.smoothstep(32, 48, np.hypot(gp[:, 0], gp[:, 1]))   # flat under a vignette and its backdrop: skirts on waves hover as black slits
    gr.data.vertices.foreach_set('co', gp.astype(np.float32).ravel()); gr.data.update()
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    if MODE == 'one': jobs = [(ARGS[1], int(ARGS[2]))]
    else:
        first = int(ARGS[1]) if len(ARGS) > 1 else 1
        kinds = ARGS[2].split(',') if len(ARGS) > 2 else list(KINDS_)
        jobs = [(k, first + i) for k in kinds for i in range(2)]
    items = []
    for kind, seed in jobs:
        objs, view = KINDS_[kind](seed)
        if CONTEXT: objs += backdrop(seed * 13 + len(items), view)
        hide = os.environ.get('HIDE')
        if hide: objs = [o for o in objs if not any(k in o.name for k in hide.split(','))]   # debugging: leave out objects by name
        scene_link(objs); feather(objs); items.append((objs, view))
        print(kind, seed, len(objs), 'objects', sum(len(o.data.polygons) for o in objs if o.type == 'MESH' and not o.name.startswith(('bg.', 'tallrock'))), 'faces', flush=True)
    def frame(item):
        objs, v = item
        for os_, _ in items:
            for o in os_: o.hide_render = os_ is not objs
        kit.aim(cam, v['target'], v['dist'], v['height'], az=v['az'], lens=v['lens'])
    if MODE == 'one': kit.sheet(sc, items, frame, os.path.join(OUT, f'{prefix}_{ARGS[1]}_{ARGS[2]}.png'), cols=1, size=(1200, 800))
    else: kit.sheet(sc, items, frame, os.path.join(OUT, f'{prefix}_sheet_{jobs[0][1]}.png'), cols=4, size=(480, 320))


if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    run_stage(ARGS, OUT)
