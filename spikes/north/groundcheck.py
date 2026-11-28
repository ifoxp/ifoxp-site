# Stage 5: what hangs in the air (or sinks) in a saved scene. For each placed building: the vertices of its lowest
# 40 cm, a ray down from each to the ground meshes - the gap. For the trees and pieces round the crossing: their
# origin against the ground under it. Prints GROUND lines; nothing is changed.
#   blw -b out/s5/stage5_bridge.blend -P groundcheck.py
import bpy, math
import numpy as np
from mathutils import Vector
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]   # the house stands on the art pass's snowpatch (the fine ground has a hole there)
from mathutils.bvhtree import BVHTree
TREES = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in GROUND]   # rays against the ground alone (stepping past other hits slipped under a sunk base)
def gz(p):
    best = None
    for t, mw, mi in TREES:
        o_ = mi @ Vector((p.x, p.y, 2000.0)); d_ = (mi.to_3x3() @ Vector((0, 0, -1))).normalized()
        hit = t.ray_cast(o_, d_)
        if hit[0] is not None:
            z = (mw @ hit[0]).z; best = z if best is None else max(best, z)
    return best
rng = np.random.default_rng(1)
for site in [o for o in sc.objects if o.name.startswith('site.')]:
    vs = []
    for o in [c for c in site.children_recursive if c.type == 'MESH' and not c.hide_render and not any(m.type == 'NODES' for m in c.modifiers)]:
        if 'mist' in o.name or o.data.materials and any(m and m.node_tree and any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].links for n in m.node_tree.nodes) for m in o.data.materials): continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
        vs += [(mw @ v.co, o.name) for v in me.vertices]; oe.to_mesh_clear()
    if not vs: continue
    zmin = min(v.z for v, _ in vs); low = [(v, n) for v, n in vs if v.z < zmin + .4]
    pick = [low[i] for i in rng.choice(len(low), min(400, len(low)), replace=False)]
    gaps = [(v.z - g, n, tuple(round(c, 1) for c in v)) for v, n in pick if (g := gz(v)) is not None]
    hang = sorted([x for x in gaps if x[0] > .25], reverse=True); sink = sorted([x for x in gaps if x[0] < -1.0])
    print(f'GROUND {site.name}: base z {zmin:.2f}, {len(gaps)} samples, hanging >25 cm: {len(hang)} (max {hang[0][0]:.2f} m {hang[0][1]} at {hang[0][2]})' if hang else f'GROUND {site.name}: base z {zmin:.2f}, {len(gaps)} samples, none hanging', f'; sunk >1 m: {len(sink)}', flush=True)
# trees and pieces round the crossing and the portal
def _at(n_, xy):
    o_ = sc.objects.get(f'site.{n_}'); return (o_.location.x, o_.location.y) if o_ else xy   # the stations may be moved (place.py PORTAL_AT / STONES_AT)
for name, (cx, cy, r) in {'crossing': (-27.1, 167.4, 170), 'portal': (*_at('portal', (85.5, 135.0)), 40), 'stones': (*_at('stones', (-8.4, 117.9)), 30), 'falls': (139.9, 300.6, 170)}.items():
    bad = []
    for o in sc.objects:
        if o.parent is not None or o.hide_render or o.name.startswith('site.') or o in GROUND or o.type not in ('MESH', 'EMPTY'): continue
        if math.hypot(o.location.x - cx, o.location.y - cy) > r or max(o.dimensions) >= 40: continue
        g = gz(o.location)
        if g is not None and abs(o.location.z - g) > .6: bad.append((round(o.location.z - g, 2), o.name, tuple(round(c, 1) for c in o.location)))
    bad.sort(key=lambda b: -abs(b[0]))
    print(f'GROUND pieces near {name}: {len(bad)} off the ground by >60 cm', bad[:6], flush=True)
# every visible object near the crossing whose lowest point is clear of the ground (any size; a box's bottom, not its origin)
fl = []
for o in sc.objects:
    top = o
    while top.parent: top = top.parent
    if o.type != 'MESH' or o.hide_render or o in GROUND or top.name.startswith('site.'): continue
    if any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].links for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes): continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; lo = min(b.z for b in bb); cx = sum(b.x for b in bb) / 8; cy = sum(b.y for b in bb) / 8
    if math.hypot(cx + 27.1, cy - 167.4) > 220: continue
    g = gz(Vector((cx, cy, 0)))
    if g is not None and lo - g > .4: fl.append((round(lo - g, 2), o.name, tuple(round(c, 1) for c in (cx, cy, lo)), round(max(o.dimensions), 1), o.active_material.name if o.active_material else None, o.get('kind')))
fl.sort(reverse=True)
print(f'GROUND floating (bottom over the ground by >40 cm) near the crossing: {len(fl)}', fl[:15], flush=True)
