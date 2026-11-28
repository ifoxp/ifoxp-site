# Hides whatever the vista camera meets within LENS_CLEAR metres (default 30) - a stump on the knoll under the lens
# read as a dark blot in frame 900. Rays every 16 px over the frame from the VISTA camera (as vista.py); the ground stays.
#   blw -b <blend> -P vista.py -P lenshide.py -P light.py -- film summit
import bpy, os, math
from mathutils import Vector, Quaternion
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
x_, y_, z_, az, el = map(float, os.environ.get('VISTA', '-150.1,34.0,70,24,-9').split(','))
C = Vector((x_, y_, z_)); q = Quaternion((0, 0, 1), -math.radians(az)) @ Quaternion((1, 0, 0), math.radians(90 + el))
f_, rt, up = q @ Vector((0, 0, -1)), q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0)); t = 18.0 / float(os.environ.get('SUMMIT_LENS', 20)); R = float(os.environ.get('LENS_CLEAR', 30))
gone = set()
for py in range(8, 1080, 16):
    for px in range(8, 1920, 16):
        d = (f_ + rt * (px / 1920 * 2 - 1) * t + up * (1 - py / 1080 * 2) * t * 1080 / 1920).normalized()
        hit, loc, n, i, ob, m = sc.ray_cast(dg, C, d, distance=R)
        if hit and ob.get('kind') != 'ground' and not ob.name.startswith(('Grid', 'snowpatch')): ob.hide_render = True; gone.add(ob.name)
print('LENSHIDE', len(gone), sorted(gone)[:6], flush=True)
