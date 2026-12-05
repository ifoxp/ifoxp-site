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
_OPQ = {}
def opaque(o):
    if o.name not in _OPQ:
        vol = False
        for s_ in o.material_slots:
            nt = s_.material.node_tree if s_.material and s_.material.node_tree else None
            out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) if nt else None
            if out and out.inputs['Volume'].is_linked and not out.inputs['Surface'].is_linked: vol = True
        _OPQ[o.name] = o.visible_camera and not o.hide_render and not vol and o.display_type not in ('BOUNDS', 'WIRE')
    return _OPQ[o.name]
cam = sc.camera; cam.rotation_mode = 'QUATERNION'; sc.render.resolution_x, sc.render.resolution_y, sc.render.pixel_aspect_x = 1920, 1080, 1   # the hops' frame (the camera's own sensor)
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
        d = p - cam.location; o_, left = cam.location.copy(), d.length + .05
        while True:                                                       # through what the lens does not see (fog boxes, colliders, hidden)
            hit, loc, _, _, ob, _ = sc.ray_cast(dg, o_, d.normalized(), distance=left)
            if not hit or ob.original.name in tree or opaque(ob.original): break
            left -= (loc - o_).length + .01; o_ = loc + d.normalized() * .01
        if hit and ob.original.name in tree: n += 1
    if n: hop, fr = name[2:].rsplit('.', 1); seen.setdefault(hop, []).append([fr, n])
for hop, fs in seen.items(): print('PORTALSEES', hop, len(fs), 'frames', fs[0], '..', fs[-1], 'max', max(n for _, n in fs), flush=True)
json.dump(seen, open(os.path.join(OUT, 'site', 'portalsees.json'), 'w'))
print('PORTALSEES done', flush=True)
