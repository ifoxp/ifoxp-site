# Debug: what lies at these pixels of a saved scene's shot (volumes skipped). env PICK="x,y;x,y", PICK_SHOT=<name>, PICK_LENS (20)
import bpy, os, math
from mathutils import Vector, Quaternion
sc = bpy.context.scene; p_, q_ = sc['shots'][os.environ.get('PICK_SHOT', 'falls')]; loc = Vector(p_); q = Quaternion(q_)
lens = float(os.environ.get('PICK_LENS', 20)); f_ = q @ Vector((0, 0, -1)); rt = q @ Vector((1, 0, 0)); up_ = q @ Vector((0, 1, 0))
for o in sc.objects: o.hide_viewport = o.hide_render                    # what the render sees, not the viewport
for o in sc.objects:
    if o.type == 'MESH' and any(m and m.node_tree and any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].links for n in m.node_tree.nodes) for m in o.data.materials): o.hide_viewport = True
dg = bpy.context.evaluated_depsgraph_get()
for pp in os.environ['PICK'].split(';'):
    px, py = map(float, pp.split(',')); d_ = (f_ + rt * (px / 1920 - .5) * 36 / lens + up_ * (.5 - py / 864) * 16.2 / lens).normalized()
    hit, hl, _, _, ob, _ = sc.ray_cast(dg, loc, d_)
    print('PICK', pp, ob.name if hit else None, ob.get('kind') if hit else '', tuple(round(c, 1) for c in hl) if hit else '', ob.parent.name if hit and ob.parent else '', flush=True)
