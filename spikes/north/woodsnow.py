# Snow for wood (logs, branches, stumps). A copy of kit.snowcap/kit.drift reworked for wood, so tuning it can
# never change the approved boulders:
#   lay_flat(obj)            turn a scan so its longest axis lies level (a branch must not stand up like a sapling)
#   thickness(obj)           median wood diameter, measured by rays through the wood
#   loaf(obj, seed, ...)     a rounded loaf along the top: never thicker than ~0.6x the local diameter, fading out
#                            towards the ends and over thin twigs, broken by a few gaps; no cornice
#   bank(obj, seed, ...)     a low snow bank along both sides of the contact line, no wind tail
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix, kdtree
from mathutils.bvhtree import BVHTree
from kit import smoothstep, mesh_arrays, laplace, fractal, snow_material
from lib import unlink_all

def lay_flat(obj):
    """Rotate obj's mesh so it lies flat: its thinnest principal axis vertical, so the long axis and any fork are level."""
    co, _, _ = mesh_arrays(obj.data)
    c = co - co.mean(0)
    w, v = np.linalg.eigh(c.T @ c); thin = Vector(v[:, 0]).normalized()       # the axis it is flattest along
    if thin.z < 0: thin = -thin
    obj.data.transform(thin.rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4()); obj.data.update()   # ...becomes vertical: it lies down, forks and all
    co, _, _ = mesh_arrays(obj.data); c = co - co.mean(0)
    w, v = np.linalg.eigh(c.T @ c); long_ = Vector(v[:, -1]).normalized()
    best = min(range(24), key=lambda k: np.ptp(c @ np.array(Matrix.Rotation(k * math.pi / 12, 3, long_))[2]))   # roll about the long axis: the lowest pose, so no stub props an end up
    obj.data.transform(Matrix.Rotation(best * math.pi / 12, 4, long_)); obj.data.update()

def _bvh(obj):
    return BVHTree.FromPolygons([v.co for v in obj.data.vertices], [p.vertices for p in obj.data.polygons])

def _through(bvh, co, nr):
    """Distance from each surface point straight through the wood to the far side (the local diameter)."""
    out = np.full(len(co), np.inf)
    for i in range(len(co)):
        hit = bvh.ray_cast(Vector(co[i] - nr[i] * 1e-3), Vector(-nr[i]))
        if hit[0] is not None: out[i] = hit[3]
    return out

def thickness(obj, samples=600):
    co, nr, _ = mesh_arrays(obj.data)
    idx = np.random.default_rng(0).choice(len(co), min(samples, len(co)), replace=False)
    t = _through(_bvh(obj), co[idx], nr[idx])
    return float(np.median(t[np.isfinite(t)]))

def loaf(obj, seed, depth=.08, cover=.55, voxel=None, island=.01, gaps=.25, end_fade=.25, floor=None, patches=0.0, inset=0.0, name=None):
    """The snow along the top of a log or branch. depth is the most it gets anywhere; locally it is also held
    under 0.6x the wood's diameter there, so thin twigs get a thin line and the loaf rounds over the top."""
    co0, _, _ = mesh_arrays(obj.data)
    size = (co0.max(0) - co0.min(0)).max()
    voxel = voxel or max(.006, size / 90)
    tmp = bpy.data.objects.new('tmp', obj.data); bpy.context.scene.collection.objects.link(tmp)
    rm = tmp.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = voxel
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -.2], context='FACES')
    wood = _bvh(obj)
    for v in bm.verts:
        hit = wood.find_nearest(v.co)
        if hit[0] is not None: v.co = hit[0]
    bm.to_mesh(me); bm.free(); me.update()
    co, nr, ed = mesh_arrays(me); n = len(co)
    # where snow lies: the upper part of the wood, not under another branch
    hold = smoothstep(1 - cover - .1, 1 - cover + .1, nr[:, 2])
    for i in np.nonzero(hold > 0)[0]:
        if wood.ray_cast(Vector(co[i] + nr[i] * voxel * 1.5), Vector((0, 0, 1)))[0] is not None: hold[i] = 0
    for _ in range(2): hold = laplace(hold, ed, n, .5)
    # the local diameter caps the thickness; the patch edge rounds it across the top
    diam = _through(wood, co, nr); diam[~np.isfinite(diam)] = size        # no far wall (an open end): no limit
    for _ in range(4): diam = laplace(diam, ed, n, .5)
    cap = np.minimum(depth, .6 * diam)
    el = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1)
    R = .5 * max(depth, voxel * 3)
    dist = np.where(hold > .5, 1e9, 0.0)
    for _ in range(int(R / voxel) + 3):
        nd = dist.copy(); np.minimum.at(nd, ed[:, 0], dist[ed[:, 1]] + el); np.minimum.at(nd, ed[:, 1], dist[ed[:, 0]] + el)
        dist = nd
    round_ = np.sqrt(smoothstep(0, np.maximum(.5 * diam, voxel * 2), np.minimum(dist, R * 4)))   # a round loaf, not a flat slab
    # fade towards the ends of the log (along its main axis) and break the loaf into a few pieces
    c = co - co.mean(0); w_, v_ = np.linalg.eigh(c.T @ c); ax = v_[:, -1]
    t = c @ ax; ends = np.minimum(t - t.min(), t.max() - t)
    fade = smoothstep(0, end_fade * (t.max() - t.min()), ends) if end_fade > 0 else 1.0
    brk = smoothstep(gaps, gaps + .12, fractal((t[:, None] * ax[None, :]), seed, 1.6 / max(size, 1e-6) * 3)) if gaps > 0 else 1.0
    d = cap * round_ * fade * brk * (.85 + .3 * fractal(co, seed + 7, 4 / size))
    d *= smoothstep(.002, .01, diam)                           # nothing on hair-thin twigs
    d *= smoothstep(.0, .03, co[:, 2])                          # wood under the ground snow carries none (no white lumps without wood)
    if patches > 0: d *= smoothstep(patches, patches + .12, fractal(co * [1, 1, .3], seed + 11, 5 / size))   # bare patches, a broken edge
    if inset > 0: d *= smoothstep(inset * .5, inset * 1.5, dist)                         # a lip of wood shows round the rim
    if floor: d *= floor[1] + (1 - floor[1]) * smoothstep(floor[0] - .05, floor[0], co[:, 2])   # below floor[0] only a thin crust (a stump's roots)
    for _ in range(3): d = laplace(d, ed, n, .5)
    # islands: bits shorter than a few voxels go
    md = np.where(d > .1 * depth, d, 0)
    for _ in range(int(island / voxel) + 2): np.maximum.at(md, ed[:, 0], md[ed[:, 1]].copy()); np.maximum.at(md, ed[:, 1], md[ed[:, 0]].copy())
    d *= smoothstep(.15 * depth, .3 * depth, md)
    # lift straight up; where it thins out it dives under the bark, so the rim is a clean line
    rim = smoothstep(0, max(depth * .1, voxel * .5), d)
    p = co + np.array([0, 0, 1.0]) * d[:, None] + nr * (voxel * (1.2 * rim - .7))[:, None]
    q = p.copy(); wgt = rim[:, None]
    for _ in range(4): q = wgt * laplace(q, ed, n, .4) + (1 - wgt) * p
    mv = q - p; ln = np.linalg.norm(mv, axis=1); lim = d * .4 + voxel * .2
    p = p + mv * np.minimum(1, lim / np.maximum(ln, 1e-9))[:, None]
    me.vertices.foreach_set('co', p.astype(np.float32).ravel())
    under = rim < .02
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(under[v.index] for v in f.verts)], context='FACES')
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    me.materials.clear(); me.materials.append(snow_material())
    s = bpy.data.objects.new(name or obj.name + '.snow', me); s.parent = obj
    return s

def bank(obj, seed, height=.08, reach=.25, res=.025):
    """A low bank of snow along wherever obj meets the ground (z=0), the same on both sides; its rim tucks
    a few millimetres under the ground snow."""
    co, _, _ = mesh_arrays(obj.data)
    band = co[np.abs(co[:, 2]) < max(.02, (co[:, 2].max() - co[:, 2].min()) * .05)]
    if len(band) < 8: band = co[np.argsort(np.abs(co[:, 2]))[:200]]
    kd = kdtree.KDTree(len(band))
    for i, q in enumerate(band): kd.insert((q[0], q[1], 0), i)
    kd.balance()
    lo = band[:, :2].min(0) - reach * 2; hi = band[:, :2].max(0) + reach * 2
    nx, ny = (np.ceil((hi - lo) / res).astype(int) + 1)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=nx, y_subdivisions=ny, size=1)
    g = unlink_all(bpy.context.active_object); g.name = obj.name + '.bank'
    me = g.data; gp, _, _ = mesh_arrays(me)
    gp[:, 0] = lo[0] + (gp[:, 0] + .5) * (hi[0] - lo[0]); gp[:, 1] = lo[1] + (gp[:, 1] + .5) * (hi[1] - lo[1])
    dist = np.array([kd.find((x, y, 0))[2] for x, y in gp[:, :2]])
    amp = height * (.75 + .5 * fractal(gp * [1, 1, 0], seed + 3, 1.5 / reach))
    t = dist / (reach * (.8 + .4 * fractal(gp * [1, 1, 0], seed + 5, 1 / reach)))
    gp[:, 2] = amp * np.exp(-3 * t * t) - .006 * smoothstep(1.2, 1.6, t)
    me.vertices.foreach_set('co', gp.astype(np.float32).ravel())
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(t[v.index] > 1.6 for v in f.verts)], context='FACES')
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    me.materials.append(snow_material()); g.parent = obj
    return g
