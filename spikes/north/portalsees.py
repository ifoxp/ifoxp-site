# Which hop frames see the portal (the owner, 2026-12-05: it lies fallen until the visitor arrives - every frame that
# shows it built has to be rendered again with light.py portal_hold). Rays from each hop frame's lens to points of the
# built portal (frame F0): a point counts if it is in the frame and the first thing the ray meets is the portal.
#   blw -b out/s5/stage5_dressed.blend -P ranges.py -P hopshots.py -P portalsees.py
# Prints PORTALSEES <hop> <frames that see it> and writes out/site/portalsees.json {hop: [[frame, points], ...]}.
import bpy, os, json, random
from mathutils import Vector, Quaternion
from bpy_extras.object_utils import world_to_camera_view
sc = bpy.context.scene
OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out')
root = sc.objects['site.portal']; tree = {o.name for o in [root, *root.children_recursive]}
dg = bpy.context.evaluated_depsgraph_get()
pts = []
for o in [root, *root.children_recursive]:
    if o.type != 'MESH' or o.hide_render: continue
    ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world
    pts += [mw @ v.co for v in me.vertices]; ev.to_mesh_clear()
random.seed(1); pts = random.sample(pts, min(600, len(pts)))
print('PORTALSEES', len(pts), 'points', flush=True)
cam = sc.camera; cam.rotation_mode = 'QUATERNION'
lens = sc['shot_lens'].to_dict() if 'shot_lens' in sc else {}
seen = {}
for name, (p_, q_) in sc['shots'].items():
    if not name.startswith('H.'): continue
    cam.location = Vector(p_); cam.rotation_quaternion = Quaternion(q_)
    if name in lens: cam.data.lens = lens[name]
    bpy.context.view_layer.update(); n = 0
    for p in pts:
        v = world_to_camera_view(sc, cam, p)
        if not (0 <= v.x <= 1 and 0 <= v.y <= 1 and v.z > 0): continue
        d = p - cam.location; hit, loc, _, _, ob, _ = sc.ray_cast(dg, cam.location, d.normalized(), distance=d.length + .05)
        if hit and ob.original.name in tree: n += 1
    if n: hop, fr = name[2:].rsplit('.', 1); seen.setdefault(hop, []).append([fr, n])
for hop, fs in seen.items(): print('PORTALSEES', hop, len(fs), 'frames', fs[0], '..', fs[-1], 'max', max(n for _, n in fs), flush=True)
json.dump(seen, open(os.path.join(OUT, 'site', 'portalsees.json'), 'w'))
print('PORTALSEES done', flush=True)
