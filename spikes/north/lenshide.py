# Hides whatever the vista camera meets within LENS_CLEAR metres (default 30) - a stump on the knoll under the lens
# read as a dark blot in frame 900. Rays every 16 px over the frame from the VISTA camera (as vista.py); the ground stays.
#   blw -b <blend> -P vista.py -P lenshide.py -P light.py -- film summit
import bpy, os, math
from mathutils import Vector, Quaternion
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
x_, y_, z_, az, el = map(float, os.environ.get('VISTA', '-150.1,34.0,70,24,-9').split(','))
C = Vector((x_, y_, z_)); q = Quaternion((0, 0, 1), -math.radians(az)) @ Quaternion((1, 0, 0), math.radians(90 + el))
f_, rt, up = q @ Vector((0, 0, -1)), q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0)); t = 18.0 / float(os.environ.get('SUMMIT_LENS', 20)); R = float(os.environ.get('LENS_CLEAR', 30))
shown = [o for o in sc.objects if o.hide_viewport and not o.hide_render and o.type == 'MESH' and (o.matrix_world.translation - C).length < 400]
for o in shown: o.hide_viewport = False                                     # ray_cast sees only what the viewport shows: the woods' trees are hidden there
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
gone = set()
for py in range(8, 1080, 16):
    for px in range(8, 1920, 16):
        d = (f_ + rt * (px / 1920 * 2 - 1) * t + up * (1 - py / 1080 * 2) * t * 1080 / 1920).normalized()
        hit, loc, n, i, ob, m = sc.ray_cast(dg, C, d, distance=R)
        if hit and ob.get('kind') != 'ground' and not ob.name.startswith(('Grid', 'snowpatch')): ob.hide_render = True; gone.add(ob.name)
for o in shown: o.hide_viewport = True
for o in sc.objects:                                                        # curves (the snags' bark tubes) never meet a ray_cast: by their bounds
    if o.type in ('CURVE', 'CURVES', 'SURFACE', 'META', 'FONT') and not o.hide_render:
        bb = [o.matrix_world @ Vector(b) for b in o.bound_box]; lo = Vector([min(p[i] for p in bb) for i in range(3)]); hi = Vector([max(p[i] for p in bb) for i in range(3)])
        q_ = Vector([min(max(C[i], lo[i]), hi[i]) for i in range(3)])
        if (q_ - C).length < float(os.environ.get('LENS_CURVES', 60)): o.hide_render = True; gone.add(o.name)
print('LENSHIDE', len(gone), sorted(gone)[:6], flush=True)
