# The blockout: the whole location in plain shapes, the intro flight and the
# flights between the scroll stations. Rendered with Workbench in minutes, so the
# route, its pace and the stations can be changed many times before any art.
# The camera data here is what the final renders will reuse.
#
#   blender -b -P blockout.py -- map              # a labelled top view of the world
#   blender -b -P blockout.py -- intro            # the intro flight, PNG frames
#   blender -b -P blockout.py -- hops             # flights between stations, PNG frames
#   blender -b -P blockout.py -- encode           # frames -> mp4 clips (forward and backward)
import bpy, sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import smooth, fbm
import numpy as np
from mathutils import Vector, Quaternion

MODE = (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['map'])[0]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'blockout')
FPS, W, H = 30, 1280, 576
INTRO_S, HOP_S = 20.0, 2.6
rng = random.Random(4)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS

# ================================================================ the world, in plain shapes
COL = {'ground': (.42, .45, .4), 'rock': (.5, .5, .52), 'snow': (.85, .87, .9), 'tree': (.16, .3, .2), 'trunk': (.3, .22, .15),
       'house': (.55, .36, .2), 'tower': (.62, .58, .5), 'bridge': (.7, .66, .58), 'water': (.2, .45, .65), 'moss': (.3, .5, .25),
       'ruin': (.68, .62, .55), 'portal': (.5, .4, .7), 'vine': (.25, .55, .2), 'fire': (1, .5, .1), 'summit': (.9, .8, .4)}

def colour(o, key):
    o.color = (*COL[key], 1); return o

def box(size, loc, key, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.scale = size; return colour(o, key)

def cyl(r, h, loc, key, verts=12, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    else: bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=loc)
    return colour(bpy.context.active_object, key)

# --- the land. The summit view looks north: the river comes from a waterfall far to the right, swings
# into the left of the frame, then back to the right, and passes just right of centre below us into a tunnel.
K = 0.6   # the layout is drawn at full size and pulled closer, so the flight stays short
RIVER = K * np.array([(420, 760), (330, 700), (300, 650), (150, 525), (-60, 425), (-120, 330), (-40, 230), (60, 150), (72, 80), (62, 25), (50, -60), (40, -160)], float)
FALL_Y = 668 * K                                               # the waterfall, on the far right
def _dense(pl, step=2.0):
    out = [pl[0]]
    for p, q in zip(pl[:-1], pl[1:]):
        n = max(1, int(np.linalg.norm(q - p) / step))
        out += [p + (q - p) * k / n for k in range(1, n + 1)]
    return np.array(out)
RIV = _dense(RIVER)
def river_d(x, y):
    """Distance to the river's centre line, and the y of the nearest point on it (for the river's level)."""
    d = np.full(x.shape, 1e9); ny = np.zeros(x.shape)
    for k in range(0, len(RIV), 400):
        seg = RIV[k:k + 400]
        dd = np.hypot(x[..., None] - seg[:, 0], y[..., None] - seg[:, 1])
        m = dd.min(-1); arg = dd.argmin(-1); better = m < d
        d = np.where(better, m, d); ny = np.where(better, seg[arg, 1], ny)
    return d, ny
def level(ny): return 45 * smooth(FALL_Y - 4, FALL_Y + 4, ny)   # above the fall the river runs 45 m higher
def land(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    d, ny = river_d(x, y)
    xr_, yr_ = x, y
    x, y = x / K, y / K                                         # the features below are laid out at full size
    gorge = smooth(140, 190, y) * smooth(560, 500, y)           # the river runs in a gorge through the middle distance
    base = 8 + 14 * gorge + fbm(x / 70, y / 70, 3, 2) * 5
    base += 45 * smooth(640, 700, y) * smooth(120, 260, x)      # the high ground the waterfall drops from
    base += 80 * smooth(45, 0, np.abs(y + 12)) * smooth(260, 120, np.abs(x - 20))   # the ridge we stand on
    base += 26 * smooth(90, 25, np.hypot(x + 265, y - 705))                        # the knoll the house sits on, above the wood
    base += 260 * smooth(800, 1500, np.hypot(x, y - 350))       # a ring of high ground far off
    w = 12
    x, y = xr_, yr_
    wall = level(ny) + np.maximum(0, d - w) * (1.8 * gorge + .25 * (1 - gorge)) + 1.5
    z = np.minimum(base, wall)
    return np.where(d < w, level(ny) - 2.5, z)

def terrain():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=260, y_subdivisions=260, size=1)
    o = bpy.context.active_object; me = o.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    co[:, 0] = co[:, 0] * 2600; co[:, 1] = co[:, 1] * 2600 + 350
    co[:, 2] = land(co[:, 0], co[:, 1])
    me.vertices.foreach_set('co', co.ravel()); me.update()
    return colour(o, 'ground')
terrain()

# the river as a ribbon of water following its bed, the waterfall, and the tunnel under our ridge
def ribbon():
    verts, faces = [], []
    for i, (x, y) in enumerate(RIV[::3]):
        j = min(len(RIV) - 1, i * 3 + 3); dx, dy = RIV[j] - RIV[max(0, i * 3 - 3)]; n = np.array([-dy, dx]) / (np.hypot(dx, dy) + 1e-9)
        z = float(level(np.array([y]))[0]) - .6
        verts += [(x + n[0] * 13, y + n[1] * 13, z), (x - n[0] * 13, y - n[1] * 13, z)]
        if i: faces.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    me = bpy.data.meshes.new('river'); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new('river', me); sc.collection.objects.link(o); return colour(o, 'water')
ribbon()
box((22, 1.5, 46), (315 * K, FALL_Y, 22), 'water', (0, 0, math.radians(-38)))   # the fall
box((36, 28, 14), (60 * K, 18 * K, 17), 'rock')                                   # the tunnel's mouth: the ridge over the river

# --- the house the intro starts in: far left, its door facing the wood
HX, HY, HROT = -265 * K, 705 * K, math.radians(-140)
hz = float(land(np.array([HX]), np.array([HY]))[0])
def at_house(lx, ly, lz):
    c, s_ = math.cos(HROT), math.sin(HROT); return (HX + lx * c - ly * s_, HY + lx * s_ + ly * c, hz + lz)
for size, loc in [((9, .4, 4), (0, -3, 2)), ((.4, 6, 4), (-4.5, 0, 2)), ((.4, 6, 4), (4.5, 0, 2)), ((3.4, .4, 4), (-2.8, 3, 2)), ((3.4, .4, 4), (2.8, 3, 2)), ((2.2, .4, 1), (0, 3, 3.5))]:
    box(size, at_house(*loc), 'house', (0, 0, HROT))
for sgn in (-1, 1): box((10, 3.6, .3), at_house(0, sgn * 1.5, 5), 'house', (sgn * math.radians(-30), 0, HROT))
cyl(.6, 2, at_house(2, -1, 1), 'fire', 8)

# --- the ruined tower on the right rim of the gorge; the bridge leaves it westwards over the river
TX, TY, TR = -62 * K + 8, 372 * K, 8
tz = float(land(np.array([TX]), np.array([TY]))[0])
WIN = 40      # the window looks north-north-east, towards the wood the camera comes from
for i in range(16):
    a = i / 16 * 2 * math.pi; x, y = TX + math.cos(a) * TR, TY + math.sin(a) * TR
    deg = math.degrees(a) % 360; h = 34 + rng.uniform(-8, 6)
    if abs(((deg - (90 - 25)) + 180) % 360 - 180) < 16:                                  # the window
        box((3.4, 1.5, 18), (x, y, tz + 9), 'tower', (0, 0, a)); box((3.4, 1.5, h - 27), (x, y, tz + 27 + (h - 27) / 2), 'tower', (0, 0, a)); continue
    if abs(((deg - 180) + 180) % 360 - 180) < 16:                                         # the way out, onto the bridge
        box((3.4, 1.5, h - 12), (x, y, tz + 12 + (h - 12) / 2), 'tower', (0, 0, a)); continue
    box((3.4, 1.5, h), (x, y, tz + h / 2), 'tower', (0, 0, a))
box((15, 15, .6), (TX, TY, tz + 6), 'tower')
for i in range(9): box((rng.uniform(1, 2.5),) * 3, (TX + rng.uniform(-5, 5), TY + rng.uniform(-5, 5), tz + 6.8), 'ruin')
for i in range(14):
    a = rng.uniform(0, 6.28); r = rng.uniform(4, 7); cyl(.12, rng.uniform(6, 14), (TX + math.cos(a) * r, TY + math.sin(a) * r, tz + 22), 'vine', 5)
cyl(1.4, 1.2, (TX + 3, TY - 2, tz + 7.2), 'fire', 10)
RX_ = float(np.interp(TY, RIVER[::-1, 1], RIVER[::-1, 0]))                                           # the river under the bridge
for x in np.arange(RX_ - 30, TX - 22, 4): box((4.2, 5, 1), (x, TY, tz + 3), 'bridge')                 # the near end (by the tower) has fallen
rz = float(level(np.array([TY]))[0])
for x in (RX_ + 6, RX_ - 7): cyl(2.2, tz + 3 - rz, (x, TY, rz + (tz + 3 - rz) / 2), 'bridge', 10)
for i in range(6): box((rng.uniform(2, 4),) * 3, (TX - 16 + rng.uniform(-6, 6), TY + rng.uniform(-4, 4), rz + 1.5), 'bridge')

# --- the wood between the house and the gorge
def tree(x, y, s=1.0):
    z = float(land(np.array([x]), np.array([y]))[0])
    for o in (cyl(.5 * s, 4 * s, (x, y, z + 2 * s), 'trunk', 6), cyl(3.2 * s, 13 * s, (x, y, z + 10 * s), 'tree', 8, r2=0)):
        if 'FLAT' in globals(): o.data.materials.append(FLAT)

# --- stations: rune stones by the river below the gorge, ruins by the falls, the portal, the summit
for i in range(5): box((2.2, 1.6, rng.uniform(3, 5)), (-95 * K + 14 + i * 6, 262 * K + rng.uniform(-2, 2), level(np.array([262 * K]))[0] + 2), 'moss', (0, 0, rng.uniform(-.3, .3)))
for i in range(7): box((3, 3, rng.uniform(5, 16)), (250 * K + rng.uniform(-14, 14), 640 * K - 20 + rng.uniform(-10, 10), float(land(np.array([250 * K]), np.array([640 * K - 20]))[0]) + 4), 'ruin', (0, rng.uniform(-.2, .2), 0))
PX, PY = 190 * K, 300 * K
pz = float(land(np.array([PX]), np.array([PY]))[0])
for i in range(10):
    a = i / 10 * 2 * math.pi; box((2.4, 2.4, 2.4), (PX + math.cos(a) * 7, PY, pz + 8 + math.sin(a) * 7), 'portal', (0, a, 0))
SX, SY = 15 * K, -14 * K; sz = float(land(np.array([SX]), np.array([SY]))[0])
cyl(6, 2, (SX, SY, sz), 'summit', 10)

# ================================================================ the camera
def catmull(pts, per=40):
    P = [np.array(p, float) for p in pts]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, per, endpoint=False):
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return np.array(out)

def timed(keys, seconds):
    """keys: (x, y, z, speed). Positions along a smooth curve, spaced so each stretch runs at its speed."""
    pts = catmull([k[:3] for k in keys]); per = 40
    spd = np.interp(np.arange(len(pts)) / per, np.arange(len(keys)), [k[3] for k in keys])
    for _ in range(3): spd = np.convolve(np.pad(spd, 30, mode='edge'), np.ones(61) / 61, mode='valid')   # no sudden changes of pace
    ds = np.linalg.norm(np.diff(pts, axis=0), axis=1); dt = ds / ((spd[:-1] + spd[1:]) / 2)
    t = np.concatenate([[0], np.cumsum(dt)]); t *= seconds / t[-1]
    frames = int(round(seconds * FPS)); ft = np.linspace(0, seconds, frames)
    return np.stack([np.interp(ft, t, pts[:, k]) for k in range(3)], 1)

def orient(pos, look_at=None, blend=None, bank=1.0):
    """A camera operator's gaze: it looks well ahead along the path, turns with a lag (filtered both ways,
    so there is no delay), and banks gently into turns. Optionally it turns to a target at the end."""
    n = len(pos); ahead = 24
    fwd = np.array([pos[min(n - 1, i + ahead)] - pos[i] for i in range(n)], float)
    for i in range(n):
        if np.linalg.norm(fwd[i]) < 1e-6: fwd[i] = fwd[i - 1] if i else (0, 1, 0)
        fwd[i] /= np.linalg.norm(fwd[i])
    def filt(a, k=.12):
        a = a.copy()
        for i in range(1, len(a)): a[i] = a[i - 1] + (a[i] - a[i - 1]) * k
        for i in range(len(a) - 2, -1, -1): a[i] = a[i + 1] + (a[i] - a[i + 1]) * k
        return a
    fwd = filt(fwd); fwd /= np.linalg.norm(fwd, axis=1)[:, None]
    if look_at is not None and blend is not None:
        tgt = np.array(look_at)[None, :] - pos; tgt /= np.linalg.norm(tgt, axis=1)[:, None]
        w = np.array(blend)[:, None]; fwd = (1 - w) * fwd + w * tgt; fwd /= np.linalg.norm(fwd, axis=1)[:, None]
    yaw = np.unwrap(np.arctan2(fwd[:, 1], fwd[:, 0]))
    rate = np.gradient(yaw) * FPS                                        # radians per second
    roll = filt(np.clip(-rate * .22 * bank, -.32, .32), .06)
    if blend is not None: roll *= (1 - np.array(blend))
    return [Vector(f).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), r) for f, r in zip(fwd, roll)]

WX, WY = TX + math.cos(math.radians(65)) * TR, TY + math.sin(math.radians(65)) * TR       # the tower's window
INTRO = [  # x, y, z, speed (m/s): gentle at the start and the end, fast where the land is open
    (*at_house(0, -1.5, 1.7)[:2], hz + 1.7, 3), (*at_house(0, 3.8, 1.9)[:2], hz + 1.9, 7), (*at_house(0, 15, 2.6)[:2], hz + 2.6, 13),
    (*at_house(-4, 40, 3)[:2], hz + 3.2, 17), (*at_house(4, 75, 3)[:2], hz + 3.6, 18), (*at_house(-3, 110, 3)[:2], hz + 4.5, 19),
    (*at_house(2, 150, 3)[:2], hz + 7, 22),
    (WX + 30, WY + 60, tz + 26, 24), (WX + 9, WY + 18, tz + 22, 15), (WX, WY, tz + 21, 11),                  # over the gorge's rim to the window
    (TX, TY, tz + 15, 9), (TX - TR - 1, TY, tz + 9, 11), (TX - 16, TY + 2, tz + 6, 15),                         # through the tower and out onto the broken bridge
    (RX_ + 12, TY + 6, 9, 18), (RX_ + 4, TY + 8, 3, 16), (RX_ - 3, TY - 6, 3, 15), (RX_ - 12, TY - 14, 3, 18),   # down to the water, round the piers
    *[(x, y, 3.2, 30) for x, y in RIVER[5:9]],                                                                 # downstream
    (RIVER[9][0], RIVER[9][1], 3.5, 30), (RIVER[10][0], RIVER[10][1], 4, 26),                                 # through the tunnel
    (RIVER[10][0] - 10, RIVER[10][1] - 40, 22, 20), (SX - 45, SY - 55, sz + 45, 16), (SX - 25, SY - 10, sz + 80, 9), (SX, SY + 12, sz + 85, 2.5)]
VIEW = (-35, 300, 8)                                                                       # what the summit looks at: the whole location

STATIONS = {   # name: (camera position, look at)
    'summit': ((SX, SY + 12, sz + 85), VIEW),
    'stones': ((-95 * K + 26, 262 * K - 18, 7), (-95 * K + 26, 262 * K, 2.5)),
    'tower':  ((TX + 2, TY - 4, tz + 11), (TX + 3, TY - 2, tz + 7)),
    'falls':  ((250 * K - 10, 640 * K - 70, 30), (315 * K, FALL_Y, 20)),
    'portal': ((PX - 4, PY - 34, pz + 8), (PX, PY, pz + 8)),
    'house':  (at_house(8, 22, 5), at_house(0, 0, 2.5)),
}
ORDER = ['summit', 'stones', 'tower', 'falls', 'portal', 'house']

def hop(a, b):
    """A short flight between two stations: up and over, then settle; the view turns from one subject to the next."""
    (pa, la), (pb, lb) = STATIONS[a], STATIONS[b]
    pa, pb = np.array(pa), np.array(pb); mid = (pa + pb) / 2; mid[2] = max(pa[2], pb[2]) + 25 + np.linalg.norm(pb - pa) * .12
    keys = [(*pa, 4), (*(pa * .7 + mid * .3), 30), (*mid, 45), (*(pb * .7 + mid * .3), 30), (*pb, 4)]
    pos = timed(keys, HOP_S)
    n = len(pos); w = np.array([.5 - .5 * math.cos(math.pi * i / (n - 1)) for i in range(n)])
    rots = []
    for i in range(n):
        ta = np.array(la) - pos[i]; tb = np.array(lb) - pos[i]
        fwd = (1 - w[i]) * ta / np.linalg.norm(ta) + w[i] * tb / np.linalg.norm(tb); fwd /= np.linalg.norm(fwd)
        rots.append(Vector(fwd).to_track_quat('-Z', 'Y'))
    return pos, rots

# ================================================================ render
cd = bpy.data.cameras.new('cam'); cd.lens = 20; cd.clip_end = 6000
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
# Cycles on the card with a handful of samples: Workbench gets no GPU under WSL and crawls
from lib import use_gpu
sc.render.engine = 'CYCLES'; use_gpu(sc); sc.cycles.samples = 6; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 2
flat = bpy.data.materials.new('flat'); flat.use_nodes = True
oi = flat.node_tree.nodes.new('ShaderNodeObjectInfo'); flat.node_tree.links.new(oi.outputs['Color'], flat.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
flat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
for o in sc.objects:
    if o.type in ('MESH', 'FONT'):
        o.data.materials.clear(); o.data.materials.append(flat)
FLAT = flat
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.62, .72, .85, 1); sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .9
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.5; sun.angle = math.radians(2)
so = bpy.data.objects.new('sun', sun); so.rotation_euler = (math.radians(55), 0, math.radians(-30)); sc.collection.objects.link(so)
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.image_settings.file_format = 'PNG'

def shoot(pos, rots, folder):
    os.makedirs(folder, exist_ok=True)
    for f, (p, q) in enumerate(zip(pos, rots)):
        cam.location = Vector(p); cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q
        sc.render.filepath = os.path.join(folder, f'f_{f:04d}.png'); bpy.ops.render.render(write_still=True)

if MODE == 'map':
    # trees only here and below so the map shows them too
    pass

# plant the forest (after the camera route is known, so it can keep a corridor open)
route = timed(INTRO, INTRO_S)
for i in range(3400):
    x = rng.uniform(-330, 120); y = rng.uniform(250, 520)
    zz = float(land(np.array([x]), np.array([y]))[0])
    if zz < 20 or math.hypot(x - HX, y - HY) < 40 or math.hypot(x - TX, y - TY) < 16: continue   # not in the gorge, by the house or the tower
    if fbm(np.array([x / 60]), np.array([y / 60]), 3, 9)[0] < .4: continue                        # glades
    d = np.min(np.hypot(route[:, 0] - x, route[:, 1] - y) + np.where(route[:, 2] - zz < 14, 0, 60))
    if d < 4.5: continue                                                                          # the camera's lane through the wood
    tree(x, y, rng.uniform(.8, 1.3))
for i in range(700):                                                                              # woods elsewhere
    x = rng.uniform(-500, 500); y = rng.uniform(-80, 700)
    zz = float(land(np.array([x]), np.array([y]))[0])
    if zz < 12 or (x - SX) ** 2 + (y - SY) ** 2 < 70 ** 2 or math.hypot(x - PX, y - PY) < 20: continue
    if fbm(np.array([x / 80]), np.array([y / 80]), 3, 12)[0] < .45: continue
    tree(x, y, rng.uniform(.9, 1.4))

if MODE == 'map':
    cd.type = 'ORTHO'; cd.ortho_scale = 620; cam.location = (0, 230, 900); cam.rotation_euler = (0, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = 1400, 1400
    # the route, drawn as a line of small markers
    for p in route[::6]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=2.2, location=(p[0], p[1], max(p[2], 0) + 60)); colour(bpy.context.active_object, 'fire')
    font = None
    labels = {'хатина': (HX, HY), 'ліс': (-110, 400), 'вежа': (TX, TY), 'міст': (RX_, TY - 14), 'тунель': (60 * K, 18 * K), 'водоспад': (315 * K, FALL_Y),
              'камені': (-95 * K + 26, 262 * K), 'руїни': (250 * K, 640 * K - 20), 'портал': (PX, PY), 'вершина': (SX, SY)}
    for t, (x, y) in labels.items():
        cu = bpy.data.curves.new(t, 'FONT'); cu.body = t; cu.size = 14; cu.align_x = 'CENTER'
        o = bpy.data.objects.new(t, cu); o.location = (x, y + 12, 160); o.color = (0, 0, 0, 1); sc.collection.objects.link(o)
    os.makedirs(OUT, exist_ok=True); sc.render.filepath = os.path.join(OUT, 'map.png'); bpy.ops.render.render(write_still=True)
elif MODE == 'hero':
    q = Vector(np.array(VIEW) - np.array(STATIONS['summit'][0])).to_track_quat('-Z', 'Y')
    cam.location = STATIONS['summit'][0]; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q
    os.makedirs(OUT, exist_ok=True); sc.render.filepath = os.path.join(OUT, 'hero.png'); bpy.ops.render.render(write_still=True)
elif MODE == 'intro':
    n = len(route); blend = [max(0, (i - (n - 75)) / 75) for i in range(n)]; blend = [b * b * (3 - 2 * b) for b in blend]
    shoot(route, orient(route, VIEW, blend), os.path.join(OUT, 'intro'))
elif MODE == 'hops':
    for a, b in zip(ORDER, ORDER[1:]):
        pos, rots = hop(a, b); shoot(pos, rots, os.path.join(OUT, f'{a}-{b}'))
elif MODE == 'encode':
    def encode(folder, out, reverse=False):
        s2 = bpy.data.scenes.new('enc'); s2.render.fps = FPS; s2.sequence_editor_create()
        files = sorted(f for f in os.listdir(folder) if f.endswith('.png'))
        if reverse: files = files[::-1]
        seqs = s2.sequence_editor.strips if hasattr(s2.sequence_editor, 'strips') else s2.sequence_editor.sequences
        st = seqs.new_image('f', os.path.join(folder, files[0]), 1, 1)
        for f in files[1:]: st.elements.append(f)
        s2.frame_start, s2.frame_end = 1, len(files)
        r = s2.render; r.resolution_x, r.resolution_y = W, H; r.image_settings.media_type = 'VIDEO'
        r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'MEDIUM'; r.ffmpeg.gopsize = 10; r.ffmpeg.audio_codec = 'NONE'
        r.filepath = out
        with bpy.context.temp_override(scene=s2): bpy.ops.render.render(animation=True, scene=s2.name)
    encode(os.path.join(OUT, 'intro'), os.path.join(OUT, 'intro.mp4'))
    for a, b in zip(ORDER, ORDER[1:]):
        encode(os.path.join(OUT, f'{a}-{b}'), os.path.join(OUT, f'{a}-{b}.mp4'))
        encode(os.path.join(OUT, f'{a}-{b}'), os.path.join(OUT, f'{b}-{a}.mp4'), reverse=True)
    json.dump({'order': ORDER, 'fps': FPS, 'intro_s': INTRO_S, 'hop_s': HOP_S}, open(os.path.join(OUT, 'stations.json'), 'w'))
print('DONE', MODE)
