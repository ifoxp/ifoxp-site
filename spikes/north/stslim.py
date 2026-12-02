# One station's dressed scene, light: what its camera can't see is deleted (not hidden - hidden objects still load and
# sync), then saved as out/site/st_<station>.blend. Renders of that station then open a small file, fit the 12 GB
# (the full scene spilled into shared memory: 3-8 min a frame instead of 1-2) and need no re-dressing for light tweaks.
# Kept: the ground, the sky/world, lights, anything big (its shadow may cross the frame), the station's own buildings,
# and every piece whose box is in the camera's view (with a margin) within 1.2 km.
#   blw -b out/s5/stage5_fill.blend -P ranges.py -P stationfill.py -P stslim.py      (ONLY=<one station>)
import bpy, os, json, math
from mathutils import Vector, Quaternion
sc = bpy.context.scene; OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out')
K = os.environ['ONLY'].split(',')[0]
st = next(s for s in json.load(open(os.path.join(OUT, 'site', 'site.json'), encoding='utf-8'))['stations'] if s['id'] == K)
CAM = Vector(st['pos']); Q = Quaternion(st['quat']); TX = 18.0 / st['lens'] * 1.25; TY = TX * 1080 / 1920 * 1.25   # 25 % margin round the frame
F, R, U = Q @ Vector((0, 0, -1)), Q @ Vector((1, 0, 0)), Q @ Vector((0, 1, 0))
def seen(o):
    pts = [o.matrix_world @ Vector(b) for b in o.bound_box]; c = sum(pts, Vector()) / 8; rad = max((p - c).length for p in pts)
    d = c - CAM; z = d.dot(F)
    if z < -rad or z - rad > 1200.0: return False
    zz = max(z, .1); return abs(d.dot(R)) - rad <= zz * TX and abs(d.dot(U)) - rad <= zz * TY
def top(o):
    while o.parent is not None: o = o.parent
    return o
bpy.context.view_layer.update()                                         # the dressing set matrix_basis only: matrix_world was stale (at the
gone = []                                                               # origin) and every new piece read as out of view - the drafts lost them
for o in sc.objects:
    if o.type in ('CAMERA', 'LIGHT') or o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')): continue
    if o.type == 'EMPTY' or max(o.dimensions) > 40.0: continue          # roots and the big shadow casters stay
    if any(c.name.startswith('sfill.') for c in o.users_collection): continue   # the far cover's instance sources (hidden collection)
    if top(o).name.startswith('site.') and top(o).name not in ('site.fill', 'site.stationfill'): continue
    if o.type in ('MESH', 'CURVE', 'VOLUME') and not seen(o): gone.append(o)
n0 = len(sc.objects)
bpy.data.batch_remove(gone); bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
print(f'STSLIM {K}: removed {len(gone)} of {n0} objects out of view, {len(sc.objects)} left', flush=True)
f_ = os.path.join(OUT, 'site', f'st_{K}.blend'); bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True, compress=False); print('STSLIM saved', f_, flush=True)
