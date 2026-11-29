# Stage 5, step 3: the tunnel. The flight runs 3 m over the river through it (frames ~780-830) and climbs out to the
# summit; in the blockout it was a box over a shallow valley. Now: a rock spur thrown across the river, ~20 m high
# over the water, sinking into the valley's slopes either side, the river through it in a rough arched bore; the same
# stratified granite as the falls and the banks (wet at the water, snow on top and the ledges), icicles off both mouths.
# Built as a solid (the spur's top over the ground, a flat bottom) minus the bore, voxel-remeshed and displaced.
#   blw -b out/s5/stage5_river.blend -P tunnel.py [-P routeshots.py -P light.py -- film k780,k800,k816]
#   env SAVE5=1: saves out/s5/stage5_zones.blend
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import archkit as ak, kit, trees
import waterfall as wf
sys.argv = _argv

sc = bpy.context.scene; SEED = int(os.environ.get('PLACE_SEED', 1)); rng = np.random.default_rng(SEED + 500)
K = .45
A, B = K * np.array([72.0, 80.0]), K * np.array([50.0, -60.0])               # blockout's river either side of the tunnel's mouth (62, 25)
MID = K * np.array([62.0, 25.0]) + np.array([0.0, -6.0])
AX = (B - A) / np.linalg.norm(B - A); AC = np.array([-AX[1], AX[0]])          # the bore's axis (downstream) and across it
LEN, HALF, BORE_W, SPRING, CROWN = 34.0, 60.0, 13.0, 3.0, 9.5               # the spur's thickness along the river, its reach across, the bore
WATER = -.6

GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]
dg = bpy.context.evaluated_depsgraph_get(); BV = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in GROUND]
def gz(x, y):
    best = None
    for t, mw, mi in BV:
        h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if h[0] is not None: z = (mw @ h[0]).z; best = z if best is None else max(best, z)
    return 0.0 if best is None else best
def W(u, v): return MID + AX * u + AC * v
def outward(me):
    import bmesh                                                           # a closed shell built by hand: its faces all turned outwards (inside-out, the boolean and the remesh made rubbish)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()

def solid():
    """The spur as a closed mesh: its top over a grid (the ground 1 m down where the spur is absent, so it hides under
    it), a flat bottom, the sides."""
    us, vs = np.arange(-LEN / 2 - 14, LEN / 2 + 14.01, 1.0), np.arange(-HALF, HALF + .01, 1.0)
    U, V = np.meshgrid(us, vs, indexing='ij'); g = np.vectorize(lambda u, v: gz(*W(u, v)))(U, V)
    ridge = 4 + 19 * kit.smoothstep(LEN / 2 + 8, LEN / 2 - 4, np.abs(U)) * kit.smoothstep(HALF, 18, np.abs(V)) + 2.5 * (wf.fbm(U / 9 + 3, V / 9, 3, SEED + 3) - .5)
    top = np.maximum(g - 1.0, ridge * (ridge > g + .5) + (g - 1.0) * (ridge <= g + .5))
    R, C = U.shape; idx = np.arange(R * C).reshape(R, C); vt = []
    for (u, v, z) in zip(U.ravel(), V.ravel(), top.ravel()): x, y = W(u, v); vt.append((x, y, z))
    base = len(vt)
    for (u, v) in zip(U.ravel(), V.ravel()): x, y = W(u, v); vt.append((x, y, -6.0))
    f = []
    for i in range(R - 1):
        for j in range(C - 1):
            a, b, c, d = idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]
            f.append((a, b, c, d)); f.append((d + base, c + base, b + base, a + base))
    ring = [idx[0, j] for j in range(C)] + [idx[i, C - 1] for i in range(1, R)] + [idx[R - 1, j] for j in range(C - 2, -1, -1)] + [idx[i, 0] for i in range(R - 2, 0, -1)]
    for k in range(len(ring)):
        a, b = ring[k], ring[(k + 1) % len(ring)]; f.append((b, a, a + base, b + base))
    me = bpy.data.meshes.new('spur'); me.from_pydata(vt, [], f); me.update(); me.validate(); outward(me)
    o = bpy.data.objects.new('tunnel.spur', me); sc.collection.objects.link(o); return o

def bore():
    """The cutter: an arch section (straight walls to SPRING, an elliptic vault to CROWN), wavering along the axis."""
    prof = [(-BORE_W / 2, -7.0)] + [(-BORE_W / 2 * math.cos(t), SPRING + (CROWN - SPRING) * math.sin(t)) for t in np.linspace(0, math.pi, 41)] + [(BORE_W / 2, -7.0)]
    prof = [(p[0], p[1]) for p in prof]; prof[1] = (-BORE_W / 2, SPRING); prof[-2] = (BORE_W / 2, SPRING)
    us = np.linspace(-LEN / 2 - 16, LEN / 2 + 16, 60); vt = []; n = len(prof)
    for u in us:
        w = 1 + .12 * math.sin(u * .23 + 1) ; dz = .8 * math.sin(u * .17)
        mouth = max(0.0, (abs(u) - LEN / 2 + 8) / 10)                       # wilder towards the mouths, where it is seen
        for j, (v, z) in enumerate(prof):
            if z > 0:                                                      # the owner: a clean arch read as man-made - a natural bore, lumpy, lopsided, slumped
                ang = j / len(prof); nz_ = float(wf.fbm(np.array([u / 6 + 3.1]), np.array([ang * 5.0]), 3, SEED + 21)[0]) - .5
                r_ = 1 + (.55 + .5 * mouth) * nz_; sk = .25 * math.sin(u * .11 + 2)          # lumps up to a third of the span, the crown pushed to one side
                v, z = v * r_ + sk * z, SPRING + (z - SPRING) * (1 + .7 * nz_ + .25 * mouth * math.sin(ang * 9 + u))
            x, y = W(u, v * w + .9 * math.sin(u * .13)); vt.append((x, y, z + (dz if z > 0 else 0)))
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(us) - 1) for j in range(n - 1)]
    f += [((i + 1) * n + n - 1, (i + 1) * n, i * n, i * n + n - 1) for i in range(len(us) - 1)]   # the floor closes the ring
    f += [tuple(range(n - 1, -1, -1)), tuple(range((len(us) - 1) * n, len(us) * n))]
    me = bpy.data.meshes.new('bore'); me.from_pydata(vt, [], f); me.update(); me.validate(); outward(me)
    o = bpy.data.objects.new('tunnel.bore', me); sc.collection.objects.link(o); return o

sp = solid(); bo = bore(); print(f'TUNNEL solid {len(sp.data.vertices)} verts, bore {len(bo.data.vertices)}', flush=True)
for o in sc.objects: o.select_set(False)
bpy.context.view_layer.objects.active = sp; sp.select_set(True)
m = sp.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = bo; m.solver = 'EXACT'; bpy.ops.object.modifier_apply(modifier='cut')
bpy.data.objects.remove(bo); print(f'TUNNEL after the cut {len(sp.data.vertices)} verts', flush=True)
rm = sp.modifiers.new('remesh', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .45; bpy.ops.object.modifier_apply(modifier='remesh')
me = sp.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
nr = np.empty(len(me.vertices) * 3); me.vertex_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3)
uu = (co[:, :2] - MID) @ AX; vv = (co[:, :2] - MID) @ AC; z = co[:, 2]
steep = 1 - kit.smoothstep(.55, .85, np.abs(nr[:, 2]))
zz = z / 2.2 + 1.2 * wf.fbm(uu / 14 + vv / 14, 3.3 + 0 * z, 2, SEED + 5); kb = np.floor(zz); fr = zz - kb
band = wf.vnoise(kb * 3.1, (uu + vv) / 9, SEED + 6); band2 = wf.vnoise((kb + 1) * 3.1, (uu + vv) / 9, SEED + 6); band = band + (band2 - band) * kit.smoothstep(.85, 1, fr)
d = steep * (1.3 * band - .5) + .9 * (wf.fbm(co[:, 0] / 2.5 + co[:, 2] / 3, co[:, 1] / 2.5 - co[:, 2] / 4, 3, SEED + 7) - .5)   # strata on the steep faces, lumps everywhere
co = co + nr * d[:, None]; me.vertices.foreach_set('co', co.ravel())
me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
wet = np.clip(1 - (co[:, 2] - WATER) / 2.5, 0, 1); tone = .78 + .45 * wf.vnoise(kb * 7.3, (uu + vv) / 30, SEED + 8)
for k_, v_ in (('wet', wet), ('tone', tone)):
    at = me.attributes.new(k_, 'FLOAT', 'POINT'); at.data.foreach_set('value', v_.astype(np.float32))
me.materials.clear(); me.materials.append(wf.rock_material())
print(f'TUNNEL spur {len(me.vertices)} verts at {tuple(np.round(MID, 1))}, axis {tuple(np.round(AX, 2))}', flush=True)

objs = []
for end in (-1, 1):                                                         # icicles off each mouth's vault
    sel = np.nonzero((np.abs(uu * end - (LEN / 2 - 1)) < 2.0) & (np.abs(vv) < BORE_W / 2 + 1) & (co[:, 2] > SPRING + 2) & (co[:, 2] < CROWN + 2.5) & (nr[:, 2] < -.2))[0]
    if len(sel) < 4: continue
    pts = co[sel][np.argsort(vv[sel])][::3]
    for j, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        if np.linalg.norm(a - b) > 3: continue
        ic = ak.icicles(f'tunnel.icicles.{end}.{j}', Vector(a) + Vector((0, 0, -.05)), Vector(b) + Vector((0, 0, -.05)), rng, every=.3, lmax=2.2, gaps=.4)
        if ic: objs.append(ic)
ak.link(sc, objs)
root = bpy.data.objects.new('site.tunnel', None); sc.collection.objects.link(root)
for o in [sp] + objs: o.parent = root
gone = 0
for o in list(sc.objects):                                                  # the blockout's box, and anything standing inside the spur
    if o.type == 'MESH' and o.get('kind') == 'rock' and o.name.startswith('Cube') and np.linalg.norm(np.array(o.location[:2]) - MID) < 30: o.hide_render = True; o.hide_viewport = True; gone += 1
print(f'TUNNEL placed {len(objs)} icicle runs; hid {gone} blockout boxes', flush=True)
if os.environ.get('SAVE5'):
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', 'stage5_zones.blend')
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('TUNNEL saved', f_, flush=True)
