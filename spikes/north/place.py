# Stage 5, step 1: the real buildings at their stations in the zone. Runs on the saved art scene before light.py:
#   blw -b out/blockout/art_scene.blend -P place.py -P light.py -- film gorge,tower,stones,portal,house
# Each building is built by its own script and moved into the blockout's frame (the scripts were drawn in it: the
# bridge's origin is the river under it, the tower stands at bridge x 22.2 with its floor at the deck's sill); the
# blockout's boxes for it are hidden. Station shots are added to sc['shots'] for light.py.
#   env GORGE=bridge (default): the zone's ground round the bridge takes the bridge stage's gorge (west ledge at the
#       road, flat bluff east under the tower and its hall); GORGE=zone: the zone's 24 m V-gorge kept, the bridge deck,
#       the tower's floor and plinth raised to its east rim.  PLACE_SEED (1).
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import archkit as ak, kit
import house, tower, bridge, portal, runestones
sys.argv = _argv

sc = bpy.context.scene
SEED = int(os.environ.get('PLACE_SEED', 1)); GORGE = os.environ.get('GORGE', 'bridge')
RX_, TY = -42.1, 167.4                         # the river under the bridge (the bridge's origin), from blockout.py
TX, TZ = RX_ + bridge.XT + tower.H, 5.03       # the tower's centre and its ground (its floor is the deck's sill)
HX, HY, HZ, HROT = -119.2, 317.2, 34.97, math.radians(-140)
PX, PY, PZ = 85.5, 135.0, 24.82
SX, SY = -16.75, 117.9                         # the rune stones' row (the stones station looks at it from 18 m south)
RIM = 24.6                                     # the zone gorge's east rim at the bridge (GORGE=zone)

GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith('Grid') and len(o.data.vertices) > 100000)]   # the coarse and the fine ground only (a small 'Grid' was the river's water: reshaped, it sank the river)
print('PLACE ground', [(o.name, len(o.data.vertices)) for o in GROUND], flush=True)

def ground_z(x, y):
    """The zone's ground under (x, y): a ray down that skips everything but the ground meshes."""
    dg = bpy.context.evaluated_depsgraph_get(); p = Vector((x, y, 2000.0))
    for _ in range(40):
        hit, loc, _, _, ob, _ = sc.ray_cast(dg, p, Vector((0, 0, -1)))
        if not hit: return 0.0
        if ob in GROUND: return loc.z
        p = loc - Vector((0, 0, .01))
    return 0.0

def hide(kinds, near=None, r=0.0):
    n = 0
    for o in sc.objects:
        if o.get('kind') in kinds and (near is None or math.hypot(o.location.x - near[0], o.location.y - near[1]) < r):
            o.hide_render = True; o.hide_viewport = True; n += 1
    return n

def bake(objs):
    """Apply every placed mesh's modifiers once (remesh, displace, the signs' exact booleans, bevels) and drop the
    cutters: unbaked, Blender re-ran them on the CPU before every frame (a station still took minutes, the GPU at 5 %).
    Geometry-node modifiers (the masonry's instanced stones) stay: realised, they would flood the memory."""
    dg = bpy.context.evaluated_depsgraph_get(); n = 0
    for o in objs:
        if o.type != 'MESH' or not o.modifiers or o.name.endswith('.cut') or any(m.type == 'NODES' for m in o.modifiers): continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); old = o.data; o.modifiers.clear(); o.data = me; n += 1
        if old.users == 0: bpy.data.meshes.remove(old)
    cut = [o for o in objs if o.name.endswith('.cut')]
    for o in cut: bpy.data.objects.remove(o)
    print(f'PLACE baked {n}, dropped {len(cut)} cutters', flush=True)
    return [o for o in objs if o not in cut]

def put(name, objs, loc, rot=0.0):
    """Parent the objects' roots to one empty at loc, turned rot about z: the building moves as one."""
    e = bpy.data.objects.new(f'site.{name}', None); e.location = loc; e.rotation_euler.z = rot; sc.collection.objects.link(e)
    ak.link(sc, objs); objs = bake(objs)
    for o in objs:
        if o.parent is None: o.parent = e
    print(f'PLACE {name}: {len(objs)} objects at {tuple(round(v, 1) for v in loc)}', flush=True)
    return e

def reshape(region, target, fall=25.0):
    """Blend the ground meshes to target(x, y, z) inside region = (x0, x1, y0, y1), falling off over `fall` metres; the
    trees and dressed pieces standing there ride along (or go, where a building now stands)."""
    x0, x1, y0, y1 = region; movers = []
    for o in sc.objects:                                                   # what stands on the ground there, measured before
        if o in GROUND or o.parent is not None or o.type not in ('MESH', 'EMPTY') or o.name.startswith('site.'): continue
        if x0 - fall < o.location.x < x1 + fall and y0 - fall < o.location.y < y1 + fall and max(o.dimensions) < 40:
            movers.append((o, ground_z(o.location.x, o.location.y)))
    for g in GROUND:
        me = g.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        w_ = np.array(g.matrix_world); wc = co @ w_[:3, :3].T + w_[:3, 3]
        dx = np.maximum(np.maximum(x0 - wc[:, 0], wc[:, 0] - x1), 0); dy = np.maximum(np.maximum(y0 - wc[:, 1], wc[:, 1] - y1), 0)
        w = 1 - kit.smoothstep(0, fall, np.hypot(dx, dy)); sel = w > 0
        if sel.sum() < 1000: continue                                     # a coarse mesh (the ranges' DEM, ~20 m cells) only lifts a sheet over the river
        wc[sel, 2] = wc[sel, 2] * (1 - w[sel]) + target(wc[sel, 0], wc[sel, 1], wc[sel, 2]) * w[sel]
        co = (wc - w_[:3, 3]) @ np.linalg.inv(w_[:3, :3]).T; me.vertices.foreach_set('co', co.ravel()); me.update()
        print(f'PLACE reshaped {g.name}: {int(sel.sum())} vertices', flush=True)
    gone = 0
    for o, z0 in movers:
        z1 = ground_z(o.location.x, o.location.y)
        lx = o.location.x - RX_
        if TX - RX_ - tower.H - 3 < lx < TX - RX_ + tower.H + 36 and abs(o.location.y - TY) < 14 or abs(o.location.y - TY) < 5 and -35 < lx < 14 or abs(o.location.y - TY) < 16 and ROAD[2] - 10 < lx < ROAD[0] + 2:
            bpy.data.objects.remove(o); gone += 1; continue                # where the tower, its hall and the bridge stand
        o.location.z += z1 - z0
    print(f'PLACE moved {len(movers) - gone} pieces, removed {gone}', flush=True)

# --- the bridge and the tower over the gorge
hide(('tower', 'bridge', 'vine'), (TX, TY), 60); hide(('ruin', 'fire'), (TX, TY), 30)
bridge.tower_stub = lambda *a, **k: None                                  # the real tower stands there now
ROAD = (-30.0, -55.0, -125.0, bridge.DECK, 24.0)   # bridge-local x: the west end, the ledge's end, the ramp's top; the road's height there and on the plateau

def road(lx, ly, z):
    """The road off the bridge's west end (the owner: stepping off the bridge straight into a hill made no sense): a
    level ledge at the deck's height, then a ramp cut into the bank up to the wood's plateau; flat 4 m either side of
    its line, cut slopes out to 14 m; it only cuts, never fills."""
    x0, x1, x2, z0, z2 = ROAD
    zr = z0 + (z2 - z0) * np.clip((x1 - lx) / (x1 - x2), 0, 1) ** 1.2
    wide = 1 + 1.4 * kit.smoothstep(x1 - 10, x0, lx)                     # a broad landing at the bridge's end, narrowing up the ramp
    cut = zr + (z - zr) * kit.smoothstep(6.0 * wide, 22.0 * wide, np.abs(ly))   # gentle cut slopes: steep ones read as a ravine
    on = (lx < x0 + 2) & (lx > x2 - 10)
    return np.where(on & (z > zr), np.minimum(z, cut), z)

def gorge(x, y, z):
    """The bridge stage's gorge in a box round the bridge and the tower's terrace, the zone's own ground outside it; the
    road cut through both. The box's sides are short (8 m): east of the river the terrace (5 m) meets the wood's level
    (24 m) as a rock step behind and beside the tower and its hall, not a long smooth snow ramp (the owner: from the
    tower's side the slopes made no sense)."""
    lx, ly = x - RX_, y - TY
    ex = 4.0 * np.sin(ly * .11 + 1.3) + 2.0 * np.sin(ly * .29 + .4)          # the step's line wanders (a straight box read as a quarry)
    ey = 4.0 * np.sin(lx * .09 + 2.1) + 2.0 * np.sin(lx * .23 + .9)
    r = np.hypot(np.maximum(lx - (52.0 + ex), 0), np.maximum(np.abs(ly) - (16.0 + ey), 0))   # a rounded corner: distance past an inner box
    m = kit.smoothstep(-62.0, -42.0, lx) * (1 - kit.smoothstep(14.0, 22.0, r))
    return road(lx, ly, z * (1 - m) + bridge.ground(lx, ly) * m)

if GORGE == 'bridge':
    reshape((RX_ + ROAD[2] - 10, RX_ + 80, TY - 45, TY + 45), gorge, fall=6.0)
    cl = [o for o in sc.objects if ('cliff' in o.name.lower() or o.data and 'cliff' in o.data.name.lower() or o.instance_collection and 'cliff' in o.instance_collection.name.lower()) and RX_ - 70 < o.location.x < RX_ + 100 and TY - 60 < o.location.y < TY + 60]
    for o in cl: o.hide_render = True; o.hide_viewport = True          # the gorge's photoscanned cliffs stood on the old V: over the lowered ground they hung in the air
    print(f'PLACE hid {len(cl)} cliffs', flush=True)
    t_z, b_z = TZ, 0.0
else:                                                                      # the zone's gorge: everything up to its east rim
    dz = RIM - 5.0
    for k_ in ('DECK', 'SPRING', 'CORN'): setattr(bridge, k_, getattr(bridge, k_) + dz)
    for k_ in ('FLOOR', 'PLINTH'): setattr(tower, k_, getattr(tower, k_) + dz)
    t_z, b_z = TZ, 0.0
put('bridge', bridge.build(SEED), (RX_, TY, b_z))
put('tower', tower.build(SEED), (TX, TY, t_z))

# --- the house, the portal, the rune stones
hide(('house', 'fire'), (HX, HY), 12); put('house', house.build(SEED), (HX, HY, HZ), HROT)
hide(('portal',), (PX, PY), 15); put('portal', portal.build(SEED), (PX, PY, PZ))
hide(('moss',), (SX, SY), 25)
objs_, stones_ = runestones.build(SEED); put('stones', objs_, (SX, SY, ground_z(SX, SY)))

# --- the flight through the tower and over the bridge (blockout's INTRO keys there): how close it passes the real walls
ROUTE = [(TX + 27.4, TY + 55.3, TZ + 24), (TX + 11.4, TY + 23.3, TZ + 22), (TX + 3.4, TY + 7.3, TZ + 21),   # over the rim to the breach (the blockout's window)
         (TX, TY, TZ + 15), (TX - 9, TY, TZ + 9), (TX - 16, TY + 2, TZ + 6),                                # through the tower, out of its west door onto the broken span
         (RX_ + 10, TY + 5, 8), (RX_ + 2, TY + 7, 3), (RX_ - 7, TY - 7, 3)]                                   # down to the water, round a pier
def route_check(objs, step=.25, near=1.0):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); trees_ = []
    for o in objs:
        if o.type != 'MESH' or o.hide_render: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        if len(me.polygons): trees_.append(BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
        oe.to_mesh_clear()
    pts = [Vector(p) for p in ROUTE]; worst = []
    for a_, b_ in zip(pts, pts[1:]):
        n = max(1, int((b_ - a_).length / step))
        for k in range(n):
            q = a_.lerp(b_, k / n); d = min((t.find_nearest(q)[3] for t in trees_ if t.find_nearest(q)[0] is not None), default=99.0)
            if d < near: worst.append((round(d, 2), tuple(round(c, 1) for c in q)))
    print(f'ROUTE {"OK" if not worst else "TOO CLOSE"}: {len(worst)} samples under {near} m', sorted(worst)[:8], flush=True)
route_check([o for o in sc.objects if o.parent and o.parent.name in ('site.tower', 'site.bridge')])

# --- station shots for light.py (position, quaternion)
def shot(p, t): return (tuple(p), tuple((Vector(t) - Vector(p)).to_track_quat('-Z', 'Y')))
shots = sc['shots'].to_dict() if 'shots' in sc else {}
shots.update(gorge=shot((RX_ + 2, TY - 62, 46), (RX_ + 10, TY, 6)),          # high over the river downstream: down into the gorge, the bridge and the tower
             tower=shot((TX - 6, TY - 42, TZ + 16), (TX + 4, TY, TZ + 12)),
             stones=shot((SX + 6, SY - 14, ground_z(SX + 6, SY - 14) + 3.5), (SX, SY, ground_z(SX, SY) + 2.0)),
             portal=shot((PX - 3, PY - 26, PZ + 6), (PX, PY, PZ + 4)))
for k_, (a_, b_) in enumerate(zip(ROUTE[1:], ROUTE[2:])): shots[f'r{k_ + 1}'] = shot(a_, b_)          # the flight's own views, looking on to the next key
sc['shots'] = shots
print('PLACE done, shots', list(shots), flush=True)
if os.environ.get('SAVE5'):                                               # the placed scene, so a light round needn't rebuild five buildings (~3.5 min)
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', f'stage5_{GORGE}.blend'); os.makedirs(os.path.dirname(f_), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('PLACE saved', f_, flush=True)
