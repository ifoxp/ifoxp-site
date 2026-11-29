# Stage 5, step 2: the waterfall (waterfall.py) into the zone at FALL_Y, in place of the blockout's teal box. Runs on
# the saved stage-5 scene (place.py's buildings already in it):
#   blw -b out/s5/stage5_bridge.blend -P fallsite.py -P groundcheck.py [-P light.py -- film summit,falls]
# The stage's frame is turned to the river's line at the fall (local +y = upstream, its lower pool's water on the
# zone's river below, z - .6). Within R1 of the fall the zone's ground sinks under the stage's own fine patch; out to
# R2 it blends from the stage's ground back to its own. The stage's rivers follow the zone river's line out of the
# patch; the zone's ribbon is cut where the stage's water lies. Trees inside R1 go; the rest round it are re-seated.
#   env SAVE5=1: saves out/s5/stage5_falls.blend
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import archkit as ak, kit
import waterfall as wf
sys.argv = _argv

sc = bpy.context.scene
FALL_Y = 668 * .45                             # blockout.py: the river steps up 45 m here
R1, R2 = 92.0, 165.0                           # the stage's own ground inside R1; blended back to the zone's by R2
ZOFF = -.6                                     # the zone's lower river runs at -0.6
SEED = int(os.environ.get('PLACE_SEED', 1))

GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]
RIB = next(o for o in sc.objects if o.type == 'MESH' and o.name == 'river')
co = np.array([RIB.matrix_world @ v.co for v in RIB.data.vertices])
YS = np.arange(FALL_Y - 260, FALL_Y + 260, 3.0); XS = []
for y_ in YS:
    sel = np.abs(co[:, 1] - y_) < 2.5; XS.append(float(np.median(co[sel, 0])) if sel.any() else np.nan)
XS = np.array(XS); ok = ~np.isnan(XS); YS, XS = YS[ok], XS[ok]
def river_x(y): return np.interp(y, YS, XS)

O = Vector((float(river_x(FALL_Y)), FALL_Y, ZOFF))
U = Vector((float(river_x(FALL_Y + 10) - river_x(FALL_Y - 10)), 20.0, 0)).normalized()   # upstream
RT = Vector((U.y, -U.x, 0))                                                 # local +x
ROT = math.atan2(RT.y, RT.x)
print(f'FALLS at {tuple(round(c, 1) for c in O)}, upstream {tuple(round(c, 3) for c in U)}, turned {math.degrees(ROT):.1f} deg', flush=True)
def to_local(x, y): dx, dy = x - O.x, y - O.y; return dx * RT.x + dy * RT.y, dx * U.x + dy * U.y
def to_world(lx, ly): return O.x + lx * RT.x + ly * U.x, O.y + lx * RT.y + ly * U.y

def zone_lx(ly):
    """The zone river's line in the stage's frame: its local x at local y."""
    wx, wy = to_world(0.0, np.asarray(ly, float)); return to_local(river_x(wy), wy)[0]
_lo = wf.river_lo; _cx = wf.river_cx
wf.river_lo = lambda y: wf.LO['cx'] + (zone_lx(y) - wf.LO['cx']) * wf.sm(wf.LO['pool'][1] - 6, wf.LO['pool'][1] - 60, np.asarray(y, float)) + (_lo(y) - wf.LO['cx']) * .4   # out of the pool onto the zone's river, still wandering a little
wf.river_cx = lambda y: zone_lx(y) * wf.sm(0, 60, np.asarray(y, float)) + _cx(y) * .5

# --- the zone round the fall: what goes, what is re-seated
def hide_near(test, r):
    n = 0
    for o in sc.objects:
        if o.type in ('MESH', 'EMPTY') and o.parent is None and not o.name.startswith('site.') and o not in GROUND and o != RIB and test(o):
            lx, ly = to_local(o.location.x, o.location.y)
            if math.hypot(lx, ly) < r: o.hide_render = True; o.hide_viewport = True; n += 1
    return n
for o in sc.objects:
    if o.type == 'MESH' and o.name.startswith('Plane') and max((o.matrix_world @ Vector(c_)).z for c_ in o.bound_box) > 300: o.hide_render = True   # a stray sheet 420 m up: cut by the clip it hung over the plateau as a dark slab
print('FALLS hid', hide_near(lambda o: o.get('kind') in ('water', 'ruin', 'fire', 'rock') or 'cliff' in o.name.lower() or (o.data and 'cliff' in getattr(o.data, 'name', '').lower()), R2), 'blockout pieces and cliffs', flush=True)

def gz_ground():
    dg = bpy.context.evaluated_depsgraph_get(); T = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in GROUND]
    def gz(x, y):
        best = None
        for t, mw, mi in T:
            h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
            if h[0] is not None: z = (mw @ h[0]).z; best = z if best is None else max(best, z)
        return best
    return gz
gz0 = gz_ground(); movers = []; gone = 0
for o in list(sc.objects):
    if o.type not in ('MESH', 'EMPTY') or o.parent is not None or o.hide_render or o.name.startswith('site.') or o in GROUND or o == RIB or max(o.dimensions) > 40: continue
    lx, ly = to_local(o.location.x, o.location.y); d = math.hypot(lx, ly)
    if d < R1: bpy.data.objects.remove(o); gone += 1
    elif d < R2 + 5: movers.append((o, gz0(o.location.x, o.location.y)))

# --- the ground: sunk under the stage's patch inside R1, blended back out to R2
for g in GROUND:
    me = g.data; c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3)
    w_ = np.array(g.matrix_world); wc = c @ w_[:3, :3].T + w_[:3, 3]
    lx, ly = to_local(wc[:, 0], wc[:, 1]); d = np.hypot(lx, ly); sel = d < R2
    if sel.sum() < 1000: continue
    ours = wf.ground(lx[sel], ly[sel]) + ZOFF
    w = 1 - wf.sm(R1, R2, d[sel]); inner = d[sel] < R1
    wc[sel, 2] = np.where(inner, ours - .35, wc[sel, 2] * (1 - w) + ours * w)
    c = (wc - w_[:3, 3]) @ np.linalg.inv(w_[:3, :3]).T; me.vertices.foreach_set('co', c.ravel()); me.update()
    print(f'FALLS reshaped {g.name}: {int(sel.sum())} vertices', flush=True)

# --- the zone's ribbon: cut where the stage's water lies; its upper reach lowered to the stage's river (44.4 -> 43.8)
import bmesh
bm = bmesh.new(); bm.from_mesh(RIB.data); mw = RIB.matrix_world
for v in bm.verts:
    p = mw @ v.co
    if p.z > 30: v.co.z -= .6
cut = []
for f in bm.faces:
    pts = [mw @ v.co for v in f.verts]
    if any(math.hypot(*to_local(p.x, p.y)) < R1 - 2 for p in pts): cut.append(f)
bmesh.ops.delete(bm, geom=cut, context='FACES'); bm.to_mesh(RIB.data); bm.free(); print(f'FALLS cut {len(cut)} ribbon faces', flush=True)

# --- the river's fog sleeves (a closed box per segment) step up 45 m with the river at the fall: their edges stood
# against the sky over the plateau. The boxes near the fall go whole (an open box leaks); the stage's mists replace them.
for nm in ('fog_low', 'fog_mid', 'river_mist'):
    fo = sc.objects.get(nm)
    if not fo: continue
    bm = bmesh.new(); bm.from_mesh(fo.data); bm.verts.ensure_lookup_table(); mw = fo.matrix_world; gone_ = []
    seen = set(); boxes = []
    for f in bm.faces:                                                     # the boxes: faces linked through shared vertices
        if f.index in seen: continue
        stack = [f]; box = []
        while stack:
            g = stack.pop()
            if g.index in seen: continue
            seen.add(g.index); box.append(g)
            for v in g.verts: stack += [h for h in v.link_faces if h.index not in seen]
        boxes.append(box)
    for box in boxes:
        c_ = sum((mw @ v.co for g in box for v in g.verts), Vector()) / sum(len(g.verts) for g in box)
        dc = math.hypot(*to_local(c_.x, c_.y))
        if dc < R1 + 15: gone_ += box; continue
        k_ = wf.sm(R1 + 15, R1 + 90, dc)                                   # the next ones taper down to nothing: a cut sleeve's end stood as a grey wall in the valley
        if k_ < 1:
            vs_ = {v for g in box for v in g.verts}; zb = min(v.co.z for v in vs_)
            for v in vs_: v.co.z = zb + (v.co.z - zb) * max(k_, .02)
    bmesh.ops.delete(bm, geom=gone_, context='FACES'); bm.to_mesh(fo.data); bm.free(); print(f'FALLS {nm}: {len(gone_) // 6} boxes cut', flush=True)

# --- the stage's waterfall, cropped to R1, turned and set on the river
root = bpy.data.objects.new('site.falls', None); root.location = O; root.rotation_euler.z = ROT; sc.collection.objects.link(root)
objs = wf.build(SEED) + wf.rocks(SEED)
def crop(o, r, by_faces=True):
    """Drop the faces of a big stage mesh lying outside r (local): the patch, the walls, the water."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bad = [f for f in bm.faces if all(math.hypot(v.co.x, v.co.y) > r for v in f.verts)]
    bmesh.ops.delete(bm, geom=bad, context='FACES'); bm.to_mesh(o.data); bm.free()
for o in objs:
    if o.type == 'MESH' and (o.name.startswith(('fallground', 'fallwall', 'pool', 'river.above'))): crop(o, R1 + 3 if o.name == 'fallground' else R1 - 2)
for e in ak.trees_around(SEED, 30, R1 - 5, 70, avoid=[(12, -100, 8)]):    # the stage's own trees inside the patch (the zone's there went)
    x, y = e.location.x, e.location.y
    gz = wf.ground(np.array([x - 1, x + 1, x, x]), np.array([y, y, y - 1, y + 1])); steep = math.hypot(gz[1] - gz[0], gz[3] - gz[2]) / 2
    sd1 = float(wf.sdist(np.array([x]), np.array([y]), wf.LO)[0]); sd2 = float(wf.sdist(np.array([x]), np.array([y]), wf.UP)[0]); g0 = float(wf.ground(np.array([x]), np.array([y]))[0])
    if steep > .3 or -4 < sd1 < 6 or -4 < sd2 < 6 or g0 < .8 or (y > -2 and abs(x - float(wf.river_cx(np.array([y]))[0])) < 14) or (sd1 > 0 > sd2 and abs(x - 4) < 18) or abs(x - float(wf.river_lo(np.array([y]))[0])) < 16 and y < 0: continue
    e.location.z = g0 - .2; objs.append(e)
ak.link(sc, objs)
for o in objs:
    if o.parent is None: o.parent = root
bpy.context.view_layer.update()
bpy.context.view_layer.update()
print(f'FALLS placed {len(objs)} objects; removed {gone} zone pieces inside R1', flush=True)

gz1 = gz_ground()
for o, z0 in movers:
    z1 = gz1(o.location.x, o.location.y)
    if z0 is not None and z1 is not None: o.location.z += z1 - z0
print(f'FALLS re-seated {len(movers)} pieces round the patch', flush=True)
EYE = Vector(sc['shots']['summit'][0]); FW = Vector((*to_world(wf.LO['cx'], wf.LO['lip_y'] - 6), 0)); sl = (FW - Vector((EYE.x, EYE.y, 0))); L_ = sl.length; sl.normalize(); cut_ = 0
for o in list(sc.objects):                                                 # the summit's line of sight to the lower drop: firs stood across it
    if o.type not in ('MESH', 'EMPTY') or o.name.startswith('site.') or o in GROUND or (o.parent and o.parent != root) or 'tree' not in o.name.lower() and 'fir' not in o.name.lower(): continue
    p = o.matrix_world.translation; d_ = Vector((p.x - EYE.x, p.y - EYE.y, 0)); a_ = d_.dot(sl)
    if L_ - 260 < a_ < L_ - 5 and (d_ - sl * a_).length < 12: bpy.data.objects.remove(o); cut_ += 1
print(f'FALLS cleared {cut_} trees off the summit\'s line of sight', flush=True)

def shot(p, t): return (tuple(p), tuple((Vector(t) - Vector(p)).to_track_quat('-Z', 'Y')))
def W(lx, ly, z): x, y = to_world(lx, ly); return (x, y, z + ZOFF)
shots = sc['shots'].to_dict(); shots['falls'] = shot(W(57, -82, 22), W(4, -14, 21)); sc['shots'] = shots   # 33 deg off the axis and lower: the drops' profile and the zigzag show
if os.environ.get('SAVE5'):
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', 'stage5_falls.blend')
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('FALLS saved', f_, flush=True)
