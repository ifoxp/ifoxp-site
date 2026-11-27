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

def put(name, make, loc, rot=0.0):
    """Build (make() returns its objects) and parent every new root to one empty at loc, turned rot about z: the
    building moves as one. New roots include what the build linked itself and never returned (the portal's pivots:
    left out, its door assembled at the world's origin)."""
    before = set(sc.objects)
    objs = make(); objs = objs[0] if isinstance(objs, tuple) else objs
    e = bpy.data.objects.new(f'site.{name}', None); e.location = loc; e.rotation_euler.z = rot; sc.collection.objects.link(e)
    ak.link(sc, objs); objs = bake(list(set(objs) | (set(sc.collection.objects) - before - {e})))   # only the scene's own members: the masonry's prototype stones live in their own collections (moved, every instanced copy would move)
    for o in objs:
        if o.parent is None and o != e: o.parent = e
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

CROSS = (RX_ + 15.0, TY)                      # the crossing: the middle of the valley rebuilt round the bridge and the tower
RIVX = []                                      # the river's real line (its water mesh), so the new bed lies under the water

def river_x(y):
    if not RIVX:
        w_ = next((o for o in sc.objects if o.type == 'MESH' and o.name.startswith('river') and 'mist' not in o.name), None)
        co = np.array([w_.matrix_world @ v.co for v in w_.data.vertices]) if w_ else np.zeros((0, 3))
        ys = np.arange(TY - 200, TY + 200, 4.0); xs = []
        for y_ in ys:
            sel = np.abs(co[:, 1] - y_) < 3 if len(co) else np.zeros(0, bool)
            xs.append(float(np.median(co[sel, 0])) if sel.any() else np.nan)
        xs = np.array(xs); ok = ~np.isnan(xs)
        RIVX.extend([ys[ok], xs[ok]] if ok.any() else [np.array([TY]), np.array([RX_])])
        print(f'PLACE river line: {int(ok.sum())} samples, x at the bridge {np.interp(TY, *RIVX):.1f}', flush=True)
    return np.interp(y, RIVX[0], RIVX[1])

VX = np.array([-175, -130, -62, -45, -27, -22, -16.5, -9, 0, 9, 11.4, 13, 72, 104, 165.])   # across the valley, from the river's line
VZ = np.array([24, 23.5, 13.5, 11.2, 10.6, 5, 0, -2, -2.6, -2, 4.2, 5, 5.2, 13, 24.])      # (west: the bank, the landing, the long slope up; east: the tower's terrace, a gentle rise)

def valley(x, y):
    """The new valley's ground: the profile above across the river's line, a gentle wander, no walls."""
    lr = x - river_x(y); ly = y - TY
    z = np.interp(lr, VX, VZ)
    calm = (1 - kit.smoothstep(60.0, 76.0, lr)) * kit.smoothstep(10.0, 14.0, lr) * (1 - kit.smoothstep(26.0, 34.0, np.abs(ly)))   # the terrace stays level
    wob = 1.4 * np.sin(x * .061 + y * .023) + .9 * np.sin(x * .17 - y * .11 + 2.0) + .5 * np.sin(y * .29 + x * .07)
    slope = kit.smoothstep(14.0, 30.0, np.abs(lr + 8))                     # none in the river's bed
    return z + wob * slope * (1 - calm)

def gorge(x, y, z):
    """The owner: the gorge's walls by the crossing made no sense - rebuild the land within ~150 m into a valley that
    reads: the river widening, the tower's low terrace on the east bank, a long slope with the road up the west. The
    zone's own gorge comes back gradually past 90-160 m."""
    m = 1 - kit.smoothstep(90.0, 160.0, np.hypot(x - CROSS[0], y - CROSS[1]))
    return road(x - RX_, y - TY, z * (1 - m) + valley(x, y) * m)

if GORGE == 'bridge':
    reshape((CROSS[0] - 165, CROSS[0] + 165, CROSS[1] - 165, CROSS[1] + 165), gorge, fall=4.0)
    cl = [o for o in sc.objects if ('cliff' in o.name.lower() or o.data and 'cliff' in o.data.name.lower() or o.instance_collection and 'cliff' in o.instance_collection.name.lower()) and math.hypot(o.location.x - CROSS[0], o.location.y - CROSS[1]) < 170]
    for o in cl: o.hide_render = True; o.hide_viewport = True          # the gorge's photoscanned cliffs stood on the old V: over the lowered ground they hung in the air
    print(f'PLACE hid {len(cl)} cliffs', flush=True)
    t_z, b_z = TZ, 0.0
else:                                                                      # the zone's gorge: everything up to its east rim
    dz = RIM - 5.0
    for k_ in ('DECK', 'SPRING', 'CORN'): setattr(bridge, k_, getattr(bridge, k_) + dz)
    for k_ in ('FLOOR', 'PLINTH'): setattr(tower, k_, getattr(tower, k_) + dz)
    t_z, b_z = TZ, 0.0
put('bridge', lambda: bridge.build(SEED), (RX_, TY, b_z))
put('tower', lambda: tower.build(SEED), (TX, TY, t_z))

# --- the house, the portal, the rune stones
hide(('house', 'fire'), (HX, HY), 12); put('house', lambda: house.build(SEED), (HX, HY, HZ), HROT)
hide(('portal',), (PX, PY), 15); PZ = ground_z(PX, PY); put('portal', lambda: portal.build(SEED), (PX, PY, PZ))   # on the real ground (the blockout's height buried the fallen planks)
hide(('moss',), (SX, SY), 25)
SX = float(river_x(SY)) + 21.0                 # the row (+-11 m along x) off the water's edge: it stood in the river
print(f'PLACE stones row at x {SX:.1f} (river {float(river_x(SY)):.1f})', flush=True)
put('stones', lambda: runestones.build(SEED), (SX, SY, ground_z(SX, SY)))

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
sc.frame_set(portal.END)                                                   # the stills show the portal awake: its door rebuilt and lit (frame 1 has it fallen)
print('PLACE done, shots', list(shots), flush=True)
if os.environ.get('SAVE5'):                                               # the placed scene, so a light round needn't rebuild five buildings (~3.5 min)
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', f'stage5_{GORGE}.blend'); os.makedirs(os.path.dirname(f_), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('PLACE saved', f_, flush=True)
