# The portal and the rune stones stood in pits (the owner): place.py's pad() levelled their footprint and eased back to
# the slope over 5 m - steep walls, a hollow round them. Here the ground round each site is re-laid as a wide, gentle
# slope: inside the footprint the pad's level, then a smooth ease out to the ground found on a ring PAD_R metres off,
# so no wall and no hollow. Whatever stands in that ring (trees, rocks, fill) moves with the ground under it.
#   blw -b out/s5/stage5_fill.blend -P padsmooth.py      (SAVE5=1 saves it back)
import bpy, os, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sc = bpy.context.scene
SITES = {'portal': (7.5, float(os.environ.get('PAD_R', 26))), 'stones': (14.0, float(os.environ.get('PAD_R', 26)))}   # footprint radius, ease radius
GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def gz_of(trees):
    def gz(x, y):
        best = None
        for t, mw, mi in trees:
            h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
            if h[0] is not None: z = (mw @ h[0]).z; best = z if best is None else max(best, z)
        return best
    return gz
def trees_now():
    dg_ = bpy.context.evaluated_depsgraph_get(); return [(BVHTree.FromObject(g, dg_), g.matrix_world.copy(), g.matrix_world.inverted()) for g in GROUND]
before = gz_of(trees_now())
moves = []
for name, (r0, R) in SITES.items():
    root = sc.objects.get(f'site.{name}')
    if not root: continue
    c = np.array(root.matrix_world.translation[:2]); pz = root.matrix_world.translation.z
    for g in GROUND:
        me = g.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mw = np.array(g.matrix_world); wco = co @ mw[:3, :3].T + mw[:3, 3]
        d = np.hypot(wco[:, 0] - c[0], wco[:, 1] - c[1]); sel = d < R + 4
        if not sel.any(): continue
        ang = np.arctan2(wco[sel, 1] - c[1], wco[sel, 0] - c[0])
        ring = sel & (d > R) & (d < R + 4)                                   # the slope as it was, just outside
        if ring.sum() < 8: continue
        ra = np.arctan2(wco[ring, 1] - c[1], wco[ring, 0] - c[0]); rz = wco[ring, 2]; order = np.argsort(ra)
        zr = np.interp(ang, ra[order], rz[order], period=2 * np.pi)          # the ring's height in each direction
        w = sm(r0, R, d[sel])                                                # 0 on the pad, 1 at the ring
        new = pz - .05 + (zr - pz + .05) * w
        inside = d[sel] <= R
        dz = np.where(inside, new - wco[sel, 2], 0.0)
        wco[np.nonzero(sel)[0], 2] += dz
        co = (wco - mw[:3, 3]) @ np.linalg.inv(mw[:3, :3]).T; me.vertices.foreach_set('co', co.ravel()); me.update()
        print(f'PADSMOOTH {name} on {g.name}: {int(inside.sum())} vertices, max lift {dz.max():.2f} m, max cut {dz.min():.2f} m', flush=True)
    moves.append((c, pz, r0, R))
# what stands on the re-laid ground follows it (the ground's change under each piece, ground meshes only)
after = gz_of(trees_now()); n = 0
for o in sc.objects:
    if o.parent is not None or o.type not in ('MESH', 'EMPTY', 'CURVE') or o.name.startswith(('site.', 'Grid', 'snowpatch')) or o in GROUND: continue
    p = np.array(o.matrix_world.translation[:2])
    for (c, pz, r0, R) in moves:
        if r0 < np.linalg.norm(p - c) < R:
            z0, z1 = before(p[0], p[1]), after(p[0], p[1])
            if z0 is not None and z1 is not None and abs(z1 - z0) > .02: o.location.z += z1 - z0; n += 1
print('PADSMOOTH re-seated', n, 'pieces', flush=True)
if os.environ.get('SAVE5'):
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', 'stage5_fill.blend')
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('PADSMOOTH saved', f_, flush=True)
