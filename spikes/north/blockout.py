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
from lib import smooth, fbm, FF
import numpy as np
from mathutils import Vector, Quaternion

MODE = (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['map'])[0]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'blockout')
FPS, W, H = 30, 1280, 576
INTRO_S, HOP_S = 30.0, 2.8
rng = random.Random(4)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS

# ================================================================ the world, in plain shapes
COL = {'ground': (.42, .45, .4), 'rock': (.5, .5, .52), 'snow': (.85, .87, .9), 'tree': (.16, .3, .2), 'trunk': (.3, .22, .15),
       'house': (.55, .36, .2), 'tower': (.62, .58, .5), 'bridge': (.7, .66, .58), 'water': (.2, .45, .65), 'moss': (.3, .5, .25),
       'ruin': (.68, .62, .55), 'portal': (.5, .4, .7), 'vine': (.25, .55, .2), 'fire': (1, .5, .1), 'summit': (.9, .8, .4)}

def colour(o, key):
    o.color = (*COL[key], 1); o['kind'] = key; return o

def box(size, loc, key, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.scale = size; return colour(o, key)

def cyl(r, h, loc, key, verts=12, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    else: bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=loc)
    return colour(bpy.context.active_object, key)

# --- the land. The summit view looks north: the river comes from a waterfall far to the right, swings
# into the left of the frame, then back to the right, and passes just right of centre below us into a tunnel.
K = 0.45  # the layout is drawn at full size and pulled closer, so the flight stays short
RIVER = K * np.array([(420, 760), (330, 700), (300, 650), (150, 525), (-60, 425), (-120, 330), (-40, 230), (60, 150), (72, 80), (62, 25), (50, -60), (40, -160)], float)
FALL_Y = 668 * K                                               # the waterfall, on the far right
def _dense(pl, step=2.0):
    out = [pl[0]]
    for p, q in zip(pl[:-1], pl[1:]):
        n = max(1, int(np.linalg.norm(q - p) / step))
        out += [p + (q - p) * k / n for k in range(1, n + 1)]
    return np.array(out)
RIV = _dense(RIVER)
_KD = None
def river_d(x, y):
    """Distance to the river's centre line, and the y of the nearest point on it (for the river's level)."""
    global _KD
    if x.size > 20000:                                          # big grids: a k-d tree instead of brute force
        from mathutils.kdtree import KDTree
        if _KD is None:
            _KD = KDTree(len(RIV))
            for i, (px, py) in enumerate(RIV): _KD.insert((px, py, 0), i)
            _KD.balance()
        fx, fy = x.ravel(), y.ravel(); idx = np.empty(fx.size, int)
        for i in range(fx.size): idx[i] = _KD.find((fx[i], fy[i], 0))[1]
        P = np.stack([fx, fy], 1); best = np.full(fx.size, 1e9); by = np.zeros(fx.size)
        for o_ in (-1, 0):                                         # the segments either side of the nearest sample
            i0 = np.clip(idx + o_, 0, len(RIV) - 2); A = RIV[i0]; B = RIV[i0 + 1]; AB = B - A
            t = np.clip(((P - A) * AB).sum(1) / np.maximum((AB * AB).sum(1), 1e-9), 0, 1)
            Q = A + AB * t[:, None]; dd = np.hypot(*(P - Q).T); better = dd < best
            best = np.where(better, dd, best); by = np.where(better, Q[:, 1], by)
        return best.reshape(x.shape), by.reshape(x.shape)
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
    base += 45 * smooth(600, 730, y) * smooth(110, 280, x) * smooth(760, 480, x)   # the high ground the waterfall drops from, only near the fall
    base += 80 * smooth(45, 0, np.abs(y + 12)) * smooth(260, 120, np.abs(x - 20))   # the ridge we stand on
    base += 26 * smooth(90, 25, np.hypot(x + 265, y - 705))                        # the knoll the house sits on, above the wood
    base += 15 * smooth(800, 1500, np.hypot(x, y - 350))        # the land rises a little far off; the ranges beyond do the rest
    w = 12
    x, y = xr_, yr_
    t = d - w; lv = level(ny)
    k = 1.8 * gorge + .25 * (1 - gorge)
    hw = np.maximum(t - 4, 0) * k
    hw = hw + (fbm(x / 22, y / 22 + hw / 9, 4, 77) - .5) * 4 * smooth(2, 8, hw) * gorge   # irregular ledges and buttresses
    z = np.where(t < 1, lv - 2.6 + 2.6 * smooth(-w, 1, t),                   # the bed rises to the waterline
        np.where(t < 4, lv + .15 * (t - 1), lv + .45 + hw))                   # a shore, then the wall
    kk = 5.0                                                                  # a rounded rim where the wall meets the plateau
    h = np.clip(.5 + .5 * (base - z) / kk, 0, 1)
    return base * (1 - h) + z * h - kk * h * (1 - h)

def terrain():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=1040, y_subdivisions=1040, size=1)
    o = bpy.context.active_object; me = o.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    co[:, 0] = co[:, 0] * 2600; co[:, 1] = co[:, 1] * 2600 + 350
    co[:, 2] = land(co[:, 0], co[:, 1])
    me.vertices.foreach_set('co', co.ravel()); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool))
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
for i in range(6): box((rng.uniform(2, 4),) * 3, (TX - 16 + rng.uniform(-6, 6), TY + rng.uniform(-4, 4), rz + 1.5), 'bridge')['nudge'] = 1

# --- the wood between the house and the gorge
TREE_MESH = {}
def tree(x, y, s=1.0):
    """Two linked copies of shared meshes (trunk, crown): thousands of these cost almost nothing to prepare."""
    if not TREE_MESH:
        for key, args in (('trunk', (.5, 4, (0, 0, 2), 'trunk', 6)), ('tree', (3.2, 13, (0, 0, 10), 'tree', 8, 0))):
            o = cyl(*args); TREE_MESH[key] = o.data
            if 'FLAT' in globals(): o.data.materials.append(FLAT)
            bpy.data.objects.remove(o)
    z = float(land(np.array([x]), np.array([y]))[0])
    for key in ('trunk', 'tree'):
        o = bpy.data.objects.new(key, TREE_MESH[key]); o.location = (x, y, z); o.scale = (s, s, s); colour(o, key)
        sc.collection.objects.link(o)

# --- stations: rune stones by the river below the gorge, ruins by the falls, the portal, the summit
for i in range(5): box((2.2, 1.6, rng.uniform(3, 5)), (-95 * K + 14 + i * 6, 262 * K + rng.uniform(-2, 2), level(np.array([262 * K]))[0] + 2), 'moss', (0, 0, rng.uniform(-.3, .3)))['nudge'] = 1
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

A_LAT, A_LONG = 14.0, 7.0
PITCH = None    # per frame: how much of the path's slope the gaze follows (set for the intro below)      # m/s^2: how hard the camera may turn and how fast it may change pace

def ground(x, y): return float(land(np.array([x]), np.array([y]))[0])

def timed(keys, seconds, clear=None, warp=None):
    """keys: (x, y, z, top speed). A smooth curve through them, flown like a cinematic drone: slower where it
    bends (lateral acceleration capped), easing in and out (longitudinal acceleration capped), then evened to
    the requested length. clear(x, y) may give a minimum height above the ground for each point."""
    pts = catmull([k[:3] for k in keys], 60)
    for _ in range(2):                                                    # take the kinks out of the curve
        pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4
    if clear is not None:
        for i, p in enumerate(pts):
            c = clear(p[0], p[1], i / (len(pts) - 1))
            if c is not None: pts[i][2] = ground(p[0], p[1]) + c if c > 0 else max(p[2], ground(p[0], p[1]) - c)
        for _ in range(6): pts[1:-1, 2] = (pts[:-2, 2] + 2 * pts[1:-1, 2] + pts[2:, 2]) / 4
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); s_ = np.concatenate([[0], np.cumsum(seg)])
    cap = np.interp(np.arange(len(pts)) / 60, np.arange(len(keys)), [k[3] for k in keys])
    # curvature from neighbouring points (spread a few samples apart so it is not noisy)
    k = np.zeros(len(pts)); h = 6
    for i in range(h, len(pts) - h):
        a_, b_, c_ = pts[i - h], pts[i], pts[i + h]
        ab, bc, ca = np.linalg.norm(b_ - a_), np.linalg.norm(c_ - b_), np.linalg.norm(a_ - c_)
        area = np.linalg.norm(np.cross(b_ - a_, c_ - a_)) / 2
        k[i] = 4 * area / max(ab * bc * ca, 1e-6)
    v = np.minimum(cap, np.sqrt(A_LAT / np.maximum(k, 1e-6)))
    v[0], v[-1] = cap[0], cap[-1]
    for i in range(1, len(v)): v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * A_LONG * seg[i - 1]))    # speeding up gently
    for i in range(len(v) - 2, -1, -1): v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * A_LONG * seg[i]))  # and slowing down
    t = np.concatenate([[0], np.cumsum(seg / ((v[:-1] + v[1:]) / 2))])
    print(f'flight: {s_[-1]:.0f} m in {t[-1]:.1f} s at its own pace, evened to {seconds} s')
    if seconds is None or os.environ.get('NATURAL'): seconds = float(t[-1])   # keep the flight's own pace
    if os.environ.get('LEGS'):
        idx = np.arange(0, len(pts), 60); print('legs (m, s):', [(round(s_[j] - s_[i]), round(t[j] - t[i], 1)) for i, j in zip(idx[:-1], idx[1:])])
    if warp is not None:
        u = np.arange(len(pts)) / (len(pts) - 1); w0, w1 = warp
        inside = smooth(w0 - .01, w0 + .01, u) * smooth(w1 + .01, w1 - .01, u)
        dt = np.diff(t); um = (u[:-1] + u[1:]) / 2; ins = (inside[:-1] + inside[1:]) / 2
        rest, climb = (dt * (1 - ins)).sum(), (dt * ins).sum()
        squeeze = max(.33, (seconds * .97 - rest) / max(climb, 1e-6))   # squeeze the climb first
        dt = dt * (1 - ins) + dt * ins * squeeze
        t = np.concatenate([[0], np.cumsum(dt)])
        print(f'climb squeezed x{1 / squeeze:.1f}')
    t *= seconds / t[-1]
    global KEY_T; KEY_T = [float(t[i]) for i in range(0, len(pts), 60)]
    frames = int(round(seconds * FPS)); ft = np.linspace(0, seconds, frames)
    return np.stack([np.interp(ft, t, pts[:, j]) for j in range(3)], 1)

def orient(pos, look_at=None, blend=None, bank=1.0):
    """The gaze leads the path by a fixed time (it plans ahead), is smoothed both ways like a damped spring,
    and the camera banks like a coordinated turn: tan(roll) = v^2 * curvature / g, taken gently."""
    n = len(pos); lead = int(.8 * FPS)
    vel = np.gradient(pos, axis=0) * FPS; speed = np.linalg.norm(vel, axis=1) + 1e-6
    fwd = np.array([pos[min(n - 1, i + lead)] - pos[i] for i in range(n)], float)
    for i in range(n):
        if np.linalg.norm(fwd[i]) < 1e-6: fwd[i] = fwd[i - 1] if i else (0, 1, 0)
    fwd /= np.linalg.norm(fwd, axis=1)[:, None]
    def filt(a, tau):
        k = 1 - math.exp(-1 / (tau * FPS)); a = a.copy()
        for i in range(1, len(a)): a[i] = a[i - 1] + (a[i] - a[i - 1]) * k
        for i in range(len(a) - 2, -1, -1): a[i] = a[i + 1] + (a[i] - a[i + 1]) * k
        return a
    fwd[:, 2] *= np.array(PITCH if PITCH is not None and len(PITCH) == n else np.full(n, .45))   # keep the horizon steady
    fwd /= np.linalg.norm(fwd, axis=1)[:, None]
    fwd = filt(fwd, .35); fwd /= np.linalg.norm(fwd, axis=1)[:, None]
    if look_at is not None and blend is not None:
        tgt = np.array(look_at)[None, :] - pos; tgt /= np.linalg.norm(tgt, axis=1)[:, None]
        w = np.array(blend)[:, None]; fwd = (1 - w) * fwd + w * tgt; fwd /= np.linalg.norm(fwd, axis=1)[:, None]
    head = np.unwrap(np.arctan2(vel[:, 1], vel[:, 0]))
    turn = filt(np.gradient(head) * FPS, .25)                                  # heading change, rad/s
    roll = filt(np.clip(-np.arctan(speed * turn / 9.81) * .55 * bank, -.38, .38), .3)
    if blend is not None: roll *= (1 - np.array(blend))
    return [Vector(f).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), r) for f, r in zip(fwd, roll)]

WX, WY = TX + math.cos(math.radians(65)) * TR, TY + math.sin(math.radians(65)) * TR       # the tower's window
INTRO = [  # x, y, z, speed (m/s): gentle at the start and the end, fast where the land is open
    (*at_house(0, -2.2, 1.7)[:2], hz + 1.7, 2.5), (*at_house(0, 1.5, 1.8)[:2], hz + 1.8, 5), (*at_house(0, 5.5, 2)[:2], hz + 2, 8), (*at_house(0, 14, 2.4)[:2], hz + 2.4, 12),
    # the wood lies on the line from the door to the tower; the lane weaves through it at eye height
    *[(*(np.array(at_house(0, 13, 0)[:2]) + (np.array([WX + 30, WY + 60]) - np.array(at_house(0, 13, 0)[:2])) * f + np.array([-.35, .94]) * w),
       ground(*(np.array(at_house(0, 13, 0)[:2]) + (np.array([WX + 30, WY + 60]) - np.array(at_house(0, 13, 0)[:2])) * f + np.array([-.35, .94]) * w)) + 2.4, 16)
      for f, w in [(.12, 0), (.27, 4), (.42, -4), (.56, 3)]],
    (WX + 24, WY + 48, tz + 24, 34), (WX + 8, WY + 16, tz + 22, 20), (WX, WY, tz + 21, 14),                  # over the gorge's rim to the window
    (TX, TY, tz + 15, 9), (TX - TR - 1, TY, tz + 9, 11), (TX - 16, TY + 2, tz + 6, 15),                         # through the tower and out onto the broken bridge
    (RX_ + 10, TY + 5, 8, 18), (RX_ + 2, TY + 7, 3, 16), (RX_ - 7, TY - 7, 3, 22),                           # down to the water, round one pier
    *[(x, y, 3.2, 40) for x, y in RIVER[5:9]],                                                                 # downstream
    (RIVER[9][0], RIVER[9][1], 3.5, 38), (RIVER[10][0], RIVER[10][1], 4, 32),                                 # through the tunnel
    (RIVER[10][0] - 6, RIVER[10][1] - 16, 20, 26), (SX - 10, SY - 8, sz + 45, 16), (SX, SY + 10, sz + 60, 5)]       # straight up and round to the view
VIEW = (-58 * K, 500 * K, 60)           # high enough that the sky shows above the hills
INTRO_LABELS = ['у хатині', 'поріг хатини', 'двері', 'галявина', 'ліс', 'ліс', 'ліс', 'ліс', 'над ущелиною', 'підліт до вікна', 'вікно вежі',
                'всередині вежі', 'вихід на міст', 'обвалений міст', 'пірнання до ріки', 'опора мосту', 'за опорою',
                'вздовж ріки', 'вздовж ріки', 'вздовж ріки', 'вздовж ріки', 'вхід у тунель', 'вихід з тунелю', 'зліт', 'розворот', 'вид з вершини']                                                                       # what the summit looks at: the whole location

STATIONS = {   # name: (camera position, look at)
    'summit': ((SX, SY + 10, sz + 60), VIEW),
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
    for f in os.listdir(folder): os.remove(os.path.join(folder, f))
    cam.animation_data_clear(); cam.rotation_mode = 'QUATERNION'
    for f, (p, q) in enumerate(zip(pos, rots)):
        cam.location = Vector(p); cam.rotation_quaternion = q
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
    sc.frame_start, sc.frame_end = 0, len(pos) - 1
    sc.render.filepath = os.path.join(folder, 'f_')            # Blender appends the frame number: f_0000.png
    bpy.ops.render.render(animation=True)

if MODE == 'map':
    # trees only here and below so the map shows them too
    pass

# plant the forest (after the camera route is known, so it can keep a corridor open)
WOOD = (3.2 / (len(INTRO) - 1), 7.4 / (len(INTRO) - 1))   # the share of the curve that runs through the wood
def clearance(x, y, u):
    if WOOD[0] <= u <= WOOD[1]: return 2.4                     # eye height above the ground
    return -1.8                                                # elsewhere: at least 1.8 m above it
CLIMB = ((len(INTRO) - 3.6) / (len(INTRO) - 1), (len(INTRO) - 1.5) / (len(INTRO) - 1))   # from the tunnel's mouth to just before the view
route = timed(INTRO, INTRO_S, clearance, CLIMB)
_n = len(route); _u = np.arange(_n) / (_n - 1)
assert len(INTRO_LABELS) == len(INTRO)
os.makedirs(OUT, exist_ok=True)
json.dump([{'t': round(t_, 3), 'label': l} for t_, l in zip(KEY_T, INTRO_LABELS)], open(os.path.join(OUT, 'intro_keys.json'), 'w'), ensure_ascii=False)
for o in [o for o in sc.objects if o.get('nudge')]:
    c = np.array(o.location[:2]); r = max(o.dimensions[:2]) * .75
    d = np.linalg.norm(route[:, :2] - c, axis=1); i = int(d.argmin())
    if d[i] < r + 1.5 and abs(route[i, 2] - o.location.z) < max(o.dimensions) + 2:
        away = c - route[i, :2]; away = away / (np.linalg.norm(away) + 1e-6)
        o.location.x, o.location.y = route[i, :2] + away * (r + 1.5)
        o.location.z = float(land(np.array([o.location.x]), np.array([o.location.y]))[0]) + o.dimensions.z * .35
np.save(os.path.join(OUT, 'route.npy'), route); np.save(os.path.join(OUT, 'route_q.npy'), np.array([tuple(q_) for q_ in orient(route)]))   # the flight per frame (stage 5 dresses the zones on a saved scene)
if MODE == 'keys': print('DONE keys'); sys.exit(0)
def collisions(path, label, near=1.2):
    """Every frame where the camera comes closer than `near` metres to anything but the ground: frame, distance, object."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); hits = []
    lo, hi = path.min(0) - 20, path.max(0) + 20
    for o in sc.objects:
        if o.type != 'MESH' or o.name.startswith('Grid'): continue
        c = o.matrix_world.translation
        if not all(lo[j] - 30 < c[j] < hi[j] + 30 for j in range(2)): continue
        d0 = np.min(np.linalg.norm(path[:, :2] - np.array(c[:2]), axis=1))
        if d0 > max(o.dimensions) + 8: continue
        bvh = BVHTree.FromObject(o, dg); inv = o.matrix_world.inverted()
        for i, p in enumerate(path):
            hit = bvh.find_nearest(inv @ Vector(p))
            if hit[0] is None: continue
            d = (o.matrix_world @ hit[0] - Vector(p)).length
            if d < near: hits.append((i, round(d, 2), o.name))
    hits.sort(); print(f'COLLISIONS {label}:', hits[:60] if hits else 'none')
_vz = np.gradient(route[:, 2]) * FPS
PITCH = np.convolve(np.where(_vz < -6, .95, .45), np.ones(15) / 15, mode='same')    # where it dives on purpose, the gaze dives too
for i in range(3400):
    x = rng.uniform(-550, 200) * K; y = rng.uniform(420, 870) * K
    zz = float(land(np.array([x]), np.array([y]))[0])
    if river_d(np.array([x]), np.array([y]))[0][0] < 26 or math.hypot(x - HX, y - HY) < 14 or math.hypot(x - TX, y - TY) < 16: continue   # not by the river, the house or the tower
    if fbm(np.array([x / 60]), np.array([y / 60]), 3, 9)[0] < .4: continue                        # glades
    d = np.min(np.hypot(route[:, 0] - x, route[:, 1] - y) + np.where(route[:, 2] - zz < 14, 0, 60))
    if d < 4.5: continue                                                                          # the camera's lane through the wood
    tree(x, y, rng.uniform(.8, 1.3))
for i in range(700):                                                                              # woods elsewhere
    x = rng.uniform(-830, 830) * K; y = rng.uniform(-130, 1160) * K
    zz = float(land(np.array([x]), np.array([y]))[0])
    if river_d(np.array([x]), np.array([y]))[0][0] < 26 or (x - SX) ** 2 + (y - SY) ** 2 < 40 ** 2 or math.hypot(x - PX, y - PY) < 20: continue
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
elif MODE in ('look_cycles', 'look_eevee'):
    # step 1 of the art pass: real light, air and surfaces on the blockout's shapes
    import time
    from lib import snowy_material, simple_material, snow_on_materials, node
    FOGC = (.66, .72, .8)
    mats = {
        'ground': snowy_material('ground', 'cliff_side', 10, .55, FOGC, 0),
        'rock': snowy_material('rockm', 'cliff_side', 3, .72, FOGC, 0, tint=(.75, .77, .8)),
        'house': snowy_material('logs', 'pine_bark', 1.2, .85, FOGC, 0, tint=(.55, .42, .32), saturation=.6, value=.7),
        'water': simple_material('water', (.02, .05, .06), .04),
        'tree': simple_material('needles', (.035, .09, .055), .85), 'trunk': simple_material('bark', (.12, .08, .05), .9),
        'fire': simple_material('fire', (1, .5, .15), .5, (1, .45, .12), 30), 'vine': simple_material('vine', (.08, .2, .06), .8),
        'moss': snowy_material('mossy', 'cliff_side', 2, .8, FOGC, 0, tint=(.45, .6, .35), saturation=.6),
    }
    for k in ('tower', 'bridge', 'ruin', 'summit', 'portal'): mats[k] = mats['rock']
    snow_on_materials(type('o', (), {'material_slots': [type('s', (), {'material': mats['tree']})()]})(), .25)
    for o in sc.objects:
        k = o.get('kind')
        if k in mats and o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(mats[k])
    # the sky and a low sun behind the valley, so the air glows and the rays come towards us
    w = sc.world; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'; sky.sun_elevation = math.radians(9); sky.sun_rotation = math.radians(20); sky.sun_disc = True
    sky.altitude = 300; sky.air_density = 1.4; sky.aerosol_density = 2.5
    nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = .6
    for o in [o for o in sc.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 5; sun.color = (1, .83, .62); sun.angle = math.radians(.6)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
    so.rotation_euler = Vector((-.35, -.93, -.16)).to_track_quat('-Z', 'Y').to_euler()
    # layered fog: dense low in the valley, thin above
    bpy.ops.mesh.primitive_cube_add(size=1); fog = bpy.context.active_object; fog.scale = (1400, 1400, 260); fog.location = (0, 250, 110)
    fm = bpy.data.materials.new('fog'); fm.use_nodes = True; ft = fm.node_tree; ft.nodes.clear()
    fo = ft.nodes.new('ShaderNodeOutputMaterial'); vol = ft.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (.92, .94, .98, 1); vol.inputs['Anisotropy'].default_value = .6
    geo = ft.nodes.new('ShaderNodeNewGeometry'); sep = ft.nodes.new('ShaderNodeSeparateXYZ'); ft.links.new(geo.outputs['Position'], sep.inputs[0])
    m1 = ft.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m1.inputs[1].default_value = -1 / 28; ft.links.new(sep.outputs['Z'], m1.inputs[0])
    ex = ft.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; ft.links.new(m1.outputs[0], ex.inputs[0])
    nz = ft.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .012; nz.inputs['Detail'].default_value = 3; ft.links.new(geo.outputs['Position'], nz.inputs['Vector'])
    m2 = ft.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; ft.links.new(ex.outputs[0], m2.inputs[0]); ft.links.new(nz.outputs['Fac'], m2.inputs[1])
    m3 = ft.nodes.new('ShaderNodeMath'); m3.operation = 'MULTIPLY_ADD'; m3.inputs[1].default_value = .012; m3.inputs[2].default_value = .0006; ft.links.new(m2.outputs[0], m3.inputs[0])
    ft.links.new(m3.outputs[0], vol.inputs['Density']); ft.links.new(vol.outputs[0], fo.inputs['Volume'])
    fog.data.materials.append(fm)
    sc.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try: sc.view_settings.look = look; break
        except TypeError: pass
    sc.view_settings.exposure = -.6
    q = Vector(np.array(VIEW) - np.array(STATIONS['summit'][0])).to_track_quat('-Z', 'Y')
    cam.location = STATIONS['summit'][0]; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q
    sc.render.resolution_x, sc.render.resolution_y = 1920, 864
    if MODE == 'look_cycles':
        sc.cycles.samples = 96; sc.cycles.max_bounces = 6; sc.cycles.volume_step_rate = 2
    else:
        sc.render.engine = 'BLENDER_EEVEE'
        ee = sc.eevee
        for attr, val in (('use_raytracing', True), ('volumetric_tile_size', '4'), ('volumetric_samples', 96), ('volumetric_end', 2500.0),
                          ('use_volumetric_shadows', True), ('taa_render_samples', 64), ('use_shadows', True)):
            try: setattr(ee, attr, val)
            except Exception as e: print('eevee setting', attr, e)
    os.makedirs(OUT, exist_ok=True); sc.render.filepath = os.path.join(OUT, MODE + '.png')
    t0 = time.time(); bpy.ops.render.render(write_still=True); print('RENDER TIME', MODE, round(time.time() - t0, 1), 's')
elif MODE == 'art':
    # art pass, step 2 with the light fixes: detailed ground, patchy snow, water, a waterfall, sun, valley fog, clouds
    import time
    from lib import land_material, water_material, snowy_material, simple_material, snow_on_materials, node, ridged, mountain_material
    FOGC = (.70, .75, .82)
    # 1. the coarse ground drops 0.6 m and a fine one (0.8 m cells) covers everywhere the camera goes
    grid_o = next(o for o in sc.objects if o.get('kind') == 'ground')   # same height as the fine ground: no step at the seam
    X0, X1, Y0, Y1, NX, NY = -380, 380, -260, 720, 950, 1225
    import bmesh
    bm = bmesh.new(); bm.from_mesh(grid_o.data)                     # cut the coarse ground away under the fine one
    gone = [f for f in bm.faces if all(X0 + 3 < v.co.x < X1 - 3 and Y0 + 3 < v.co.y < Y1 - 3 for v in f.verts)]
    bmesh.ops.delete(bm, geom=gone, context='FACES'); bm.to_mesh(grid_o.data); bm.free()
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=NX, y_subdivisions=NY, size=1)
    fine = bpy.context.active_object; me = fine.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    co[:, 0] = X0 + (co[:, 0] + .5) * (X1 - X0); co[:, 1] = Y0 + (co[:, 1] + .5) * (Y1 - Y0)
    t0 = time.time(); z = land(co[:, 0], co[:, 1]); d_, _ = river_d(co[:, 0], co[:, 1])
    bank = smooth(12, 20, d_)
    z += bank * (fbm(co[:, 0] / 7, co[:, 1] / 7, 4, 41) - .5) * 1.0 + (fbm(co[:, 0] / 2.2, co[:, 1] / 2.2, 3, 43) - .5) * .25
    co[:, 2] = z; me.vertices.foreach_set('co', co.ravel()); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool))
    def fine_h(x_, y_):                                              # the fine ground's own height (land + bank and small noise): props sit on it
        x_, y_ = np.asarray(x_, float), np.asarray(y_, float); dd_, _ = river_d(x_, y_)
        return land(x_, y_) + smooth(12, 20, dd_) * (fbm(x_ / 7, y_ / 7, 4, 41) - .5) * 1.0 + (fbm(x_ / 2.2, y_ / 2.2, 3, 43) - .5) * .25
    print('fine ground', len(me.vertices), 'verts in', round(time.time() - t0, 1), 's')
    # photoscanned cliffs line the gorge, faces to the river (the scan's face looks down its -Y, origin at its foot)
    from lib import append_objects, snow_on_materials as _snow
    cliffs = append_objects('coastal_cliff_01', ['coastal_cliff_01_LOD2'])['coastal_cliff_01_LOD2']
    _snow(cliffs, .5, .9)
    from mathutils import Matrix as _M
    rr = random.Random(21); placed_c = 0
    for side in (-1, 1):
        acc = 0.0
        for i in range(2, len(RIV) - 2):
            acc += float(np.linalg.norm(RIV[i] - RIV[i - 1]))
            if acc < 48: continue
            acc = 0.0
            x, y = RIV[i]
            if not (85 < y < 232): continue                               # only where the river runs in its gorge
            t = RIV[i + 2] - RIV[i - 2]; t = t / np.linalg.norm(t); n = np.array([-t[1], t[0]])
            Y = Vector((n[0] * side, n[1] * side, 0)); Z = Vector((0, 0, 1)); X = Y.cross(Z)
            sy = rr.uniform(1.3, 1.8); sx = rr.uniform(.62, .82)
            top = float(land(np.array([x + n[0] * side * 40]), np.array([y + n[1] * side * 40]))[0])
            lv = float(level(np.array([y]))[0])
            sz = max(1.5, (top - lv + 6.5) / 10.3) * rr.uniform(.95, 1.12)
            d0 = 12 + 4.5 + 4.8 * sy                                       # the scan's face lands just behind the shore
            pos = Vector((x + n[0] * side * d0, y + n[1] * side * d0, lv - 4.5))   # the scan's ragged foot goes under the shore
            ends = [np.array(pos[:2]) + np.array(X[:2]) * k_ * 46 * sx for k_ in np.linspace(-1, 1, 9)]
            near_route = min(float(np.min(np.hypot(route[:, 0] - e[0], route[:, 1] - e[1]))) for e in ends)
            if near_route < 9 or math.hypot(pos.x - TX, pos.y - TY) < 38: continue   # keep the camera's line and the tower clear
            R = _M((X, Y, Z)).transposed().to_4x4() @ _M.Rotation(rr.uniform(-.08, .08), 4, 'Z')
            o_ = bpy.data.objects.new('cliff', cliffs.data); o_.matrix_world = _M.Translation(pos) @ R @ _M.Diagonal((sx, sy, sz, 1))
            sc.collection.objects.link(o_); placed_c += 1
    print('cliffs placed', placed_c)
    if os.environ.get('CHECK'): collisions(route, 'intro+cliffs')
    fir_objs = append_objects('fir_tree_01', ['fir_tree_01_a_LOD1', 'fir_tree_01_b_LOD1', 'fir_tree_01_a_LOD2', 'fir_tree_01_b_LOD2'])
    for o_ in fir_objs.values(): _snow(o_, .3)
    def larch_of(mesh):
        me_ = mesh.copy()
        for i_, m_ in enumerate(me_.materials):
            if m_ and 'twig' in m_.name:
                g_ = m_.copy(); t_ = g_.node_tree
                pb = next(n_ for n_ in t_.nodes if n_.type == 'BSDF_PRINCIPLED'); src = pb.inputs['Base Color'].links[0].from_socket
                mx_ = t_.nodes.new('ShaderNodeMix'); mx_.data_type = 'RGBA'; mx_.blend_type = 'COLOR'; mx_.inputs['Factor'].default_value = .9
                cin = [k for k in mx_.inputs if k.type == 'RGBA']; t_.links.new(src, cin[0]); cin[1].default_value = (1.0, .7, .16, 1)   # gold, not rust
                t_.links.new([k for k in mx_.outputs if k.type == 'RGBA'][0], pb.inputs['Base Color']); me_.materials[i_] = g_
        return me_
    near_m = [fir_objs['fir_tree_01_a_LOD1'].data, fir_objs['fir_tree_01_b_LOD1'].data]
    far_m = [fir_objs['fir_tree_01_a_LOD2'].data, fir_objs['fir_tree_01_b_LOD2'].data]
    def decimated(mesh, ratio):                                     # a light copy for trees far from the camera
        o_ = bpy.data.objects.new('dec', mesh.copy()); sc.collection.objects.link(o_)
        md = o_.modifiers.new('d', 'DECIMATE'); md.ratio = ratio
        dg_ = bpy.context.evaluated_depsgraph_get(); me_ = bpy.data.meshes.new_from_object(o_.evaluated_get(dg_))
        bpy.data.objects.remove(o_); return me_
    xfar_m = [decimated(m_, .12) for m_ in far_m]
    near_l, far_l = [larch_of(m_) for m_ in near_m], [larch_of(m_) for m_ in far_m]
    xfar_l = [larch_of(m_) for m_ in xfar_m]
    rt_ = random.Random(31); swapped = 0
    for o_ in [o_ for o_ in sc.objects if o_.get('kind') in ('tree', 'trunk')]:
        if o_.get('kind') == 'trunk': bpy.data.objects.remove(o_); continue
        x_, y_, z_ = o_.location; s_ = o_.scale.x
        clump = float(fbm(np.array([x_ / 35]), np.array([y_ / 35]), 3, 57)[0])
        if clump < .44 and float(np.min(np.hypot(route[:, 0] - x_, route[:, 1] - y_))) > 12 and rt_.random() < .7:
            bpy.data.objects.remove(o_); continue                     # loners go: the wood stands in clumps with ragged edges
        s_ *= .75 + (clump - .4) * 1.6
        dr = float(river_d(np.array([x_]), np.array([y_]))[0][0])
        golden = (dr < 70 and rt_.random() < .45) or (math.hypot(x_ - HX, y_ - HY) < 80 and rt_.random() < .5) or rt_.random() < .1
        dist_ = float(np.min(np.hypot(route[:, 0] - x_, route[:, 1] - y_)))
        pool = (near_l if golden else near_m) if dist_ < 35 else (far_l if golden else far_m) if dist_ < 110 else (xfar_l if golden else xfar_m)
        n_ = bpy.data.objects.new('tree', pool[rt_.randrange(2)]); n_.location = (x_, y_, z_ - .4)
        k_ = s_ * rt_.uniform(.85, 1.25); n_.scale = (k_, k_, k_ * rt_.uniform(.9, 1.15)); n_.rotation_euler = (0, 0, rt_.uniform(0, 6.28))
        sc.collection.objects.link(n_); bpy.data.objects.remove(o_); swapped += 1
    print('trees placed', swapped)
    if os.environ.get('DRESS', '1') == '1':                       # stage 4: the ground along the wood lane dressed with the approved kits
        import dress
        hgt = route[:, 2] - land(route[:, 0], route[:, 1]); wood_f = np.nonzero(np.abs(hgt - 2.4) < .35)[0]
        txy = [tuple(o_.location[:2]) for o_ in sc.objects if o_.name.startswith('tree')]
        _dressed = []
        if len(wood_f): _dressed = dress.dress(sc, route, fine_h, list(range(int(wood_f[0]), int(wood_f[-1]) + 1, 4)), txy, int(os.environ.get('DRESS_SEED', 1)),
                                    house=(lambda lx, ly, lz: at_house(lx, ly, float(land(np.array([at_house(lx, ly, 0)[0]]), np.array([at_house(lx, ly, 0)[1]]))[0])), HROT),
                                    cam_fwd={int(f_): tuple(q_ @ Vector((0, 0, -1))) for f_, q_ in enumerate(orient(route)) if f_ in (int(os.environ.get('F1', 120)), int(os.environ.get('F2', 430)), int(os.environ.get('F3', 600)))},
                                    house_cam=STATIONS['house'],
                                    views=[STATIONS['house']], focus=[int(os.environ.get(k_, d_)) for k_, d_ in (('F1', 120), ('F2', 430), ('F3', 600)) if int(wood_f[0]) <= int(os.environ.get(k_, d_)) <= int(wood_f[-1])])
        print('DRESS wood frames', int(wood_f[0]) if len(wood_f) else None, int(wood_f[-1]) if len(wood_f) else None, flush=True)
    groundm = land_material('ground', 0, FOGC)
    if os.environ.get('DRESS', '1') == '1' and dress.STAMPS:           # drifts stamped into the ground itself round the dressed pieces
        _lx = np.array([p_[0] for p_ in dress.STAMPS]); _ly = np.array([p_[1] for p_ in dress.STAMPS])
        dress.stamp_terrain(fine, fine_h, (float(_lx.min()) - 6, float(_lx.max()) + 6, float(_ly.min()) - 6, float(_ly.max()) + 6),
                            [tuple(o_.location[:2]) for o_ in sc.objects if o_.name.startswith('tree')], groundm)
    for o_ in (_dressed if os.environ.get('DRESS', '1') == '1' else []):   # snow skirts wear the ground's own material: no pale paper cut-outs
        if o_.type == 'MESH' and any(k_ in o_.name for k_ in ('drift', 'mound', 'bank', 'sheet', 'collar', 'pad')):
            for i_ in range(len(o_.data.materials)): o_.data.materials[i_] = groundm
    fine.data.materials.append(groundm)
    grid_o.data.materials.clear(); grid_o.data.materials.append(snowy_material('far_ground', 'cliff_side', 30, .55, FOGC, 0))   # far slopes: whole snow, rock only on the steep
    # 2. the river: ice creeping from the banks; 3. the waterfall: a curved, streaming curtain with mist at its foot
    bpy.data.objects.remove(sc.objects['river'])                    # a fine ribbon: short steps along, many strips across
    verts, faces, edge = [], [], []; NA = 14
    pts_ = RIV[::1]
    for i, (x, y) in enumerate(pts_):
        j0, j1 = max(0, i - 2), min(len(pts_) - 1, i + 2)
        dx, dy = pts_[j1] - pts_[j0]; n = np.array([-dy, dx]) / (np.hypot(dx, dy) + 1e-9)
        z = float(level(np.array([y]))[0]) - .6
        for k in range(NA + 1):
            u = k / NA * 2 - 1; verts.append((x + n[0] * 15 * u, y + n[1] * 15 * u, z)); edge.append(abs(u) * 15 / 13)
        if i:
            for k in range(NA):
                a0 = (i - 1) * (NA + 1) + k; b0 = i * (NA + 1) + k; faces.append((a0, a0 + 1, b0 + 1, b0))
    rme = bpy.data.meshes.new('river'); rme.from_pydata(verts, [], faces); rme.update()
    rme.attributes.new('edge', 'FLOAT', 'POINT').data.foreach_set('value', np.array(edge, np.float32))
    riv = bpy.data.objects.new('river', rme); sc.collection.objects.link(riv); riv['kind'] = 'water'
    riv.data.materials.clear(); riv.data.materials.append(water_material(FOGC))
    fall_old = next(o for o in sc.objects if o.get('kind') == 'water' and o.name != 'river'); bpy.data.objects.remove(fall_old)
    # 4. stones, wood, water's company: the same as step 1
    mats = {'rock': snowy_material('rockm', 'cliff_side', 3, .72, FOGC, 0, tint=(.75, .77, .8)),
            'house': snowy_material('logs', 'pine_bark', 1.2, .85, FOGC, 0, tint=(.55, .42, .32), saturation=.6, value=.7),
            'tree': simple_material('needles', (.035, .09, .055), .85), 'trunk': simple_material('bark', (.12, .08, .05), .9),
            'fire': simple_material('fire', (1, .5, .15), .5, (1, .45, .12), 30), 'vine': simple_material('vine', (.08, .2, .06), .8),
            'moss': snowy_material('mossy', 'cliff_side', 2, .8, FOGC, 0, tint=(.45, .6, .35), saturation=.6)}
    for k in ('tower', 'bridge', 'ruin', 'summit', 'portal'): mats[k] = mats['rock']
    snow_on_materials(type('o', (), {'material_slots': [type('s', (), {'material': mats['tree']})()]})(), .25)
    for o in sc.objects:
        k = o.get('kind')
        if k in mats and o.type == 'MESH': o.data.materials.clear(); o.data.materials.append(mats[k])
    # 5. the sun from the side and behind (about 20 degrees up): warm on the slopes facing us, blue in the shadows
    w = sc.world; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'; sky.sun_elevation = math.radians(7); sky.sun_rotation = math.radians(float(os.environ.get('SKY_ROT', -15))); sky.sun_disc = False
    sky.altitude = 400; sky.air_density = 1.0; sky.aerosol_density = .6
    nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = .3
    HDRI = os.environ.get('HDRI', 'kloppenheim_06_puresky')
    if HDRI:   # a photographed sky: find its sun, then turn the sky so the sun stands where we want it
        nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
        env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(FF, f'hdri/{HDRI}.hdr'))
        W_, H_ = env.image.size; px = np.array(env.image.pixels[:], dtype=np.float32).reshape(H_, W_, 4)
        lum = px[..., :3].sum(-1); vy, ux = np.unravel_index(lum.argmax(), lum.shape)
        az = -((ux + .5) / W_ - .5) * 2 * math.pi; el = ((vy + .5) / H_ - .5) * math.pi
        target = 1.5611                                 # the sky's sun goes where the key light comes from
        tcd = nt.nodes.new('ShaderNodeTexCoord'); mp_ = nt.nodes.new('ShaderNodeMapping'); mp_.inputs['Rotation'].default_value = (0, 0, az - target)
        nt.links.new(tcd.outputs['Generated'], mp_.inputs['Vector']); nt.links.new(mp_.outputs['Vector'], env.inputs['Vector'])
        nt.links.new(env.outputs['Color'], bg.inputs['Color']); nt.links.new(bg.outputs[0], out.inputs[0])
        bg.inputs['Strength'].default_value = float(os.environ.get('HDRI_STRENGTH', .55))   # the sky is the cool fill; the key is a sun lamp
        print(f'HDRI sun at azimuth {math.degrees(az):.0f}, elevation {math.degrees(el):.0f}; turned by {math.degrees(az - target):.0f}')
    for o in [o for o in sc.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = float(os.environ.get('SUN', 7.0)); sun.color = (1, .56, .28); sun.angle = math.radians(1.5)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
    so.rotation_euler = Vector(tuple(float(v) for v in os.environ.get('SUNV', '-0.010,-0.994,-0.105').split(','))).to_track_quat('-Z', 'Y').to_euler()   # low in the valley notch ahead: backlight, long shadows towards us
    # 6. fog that lies in the valleys and over the water, thin above
    bpy.ops.mesh.primitive_cube_add(size=1); fog = bpy.context.active_object; fog.scale = (24000, 24000, 6000); fog.location = (0, 250, 2900)   # the whole world and every peak, so haze never has an edge
    fmt = bpy.data.materials.new('fog'); fmt.use_nodes = True; ft = fmt.node_tree; ft.nodes.clear(); L = ft.links.new
    fo = node(ft, 'ShaderNodeOutputMaterial'); vol = node(ft, 'ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (.95, .96, 1, 1); vol.inputs['Anisotropy'].default_value = .7
    geo = node(ft, 'ShaderNodeNewGeometry'); sep = node(ft, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], sep.inputs[0])
    ex = node(ft, 'ShaderNodeMapRange', interpolation_type='SMOOTHERSTEP')   # thick at the water, gone 30 m up
    ex.inputs['From Min'].default_value = -3; ex.inputs['From Max'].default_value = 12   # only in the gorge: the plateau (about 22 m) stays clear so the low sun reaches it
    ex.inputs['To Min'].default_value = 1; ex.inputs['To Max'].default_value = 0; L(sep.outputs['Z'], ex.inputs['Value'])
    nz = node(ft, 'ShaderNodeTexNoise', Scale=.015, Detail=3.0); L(geo.outputs['Position'], nz.inputs['Vector'])
    wisp = node(ft, 'ShaderNodeMapRange'); wisp.inputs['From Min'].default_value = .35; wisp.inputs['From Max'].default_value = .7; L(nz.outputs['Fac'], wisp.inputs['Value'])
    m2 = node(ft, 'ShaderNodeMath', operation='MULTIPLY'); L(ex.outputs['Result'], m2.inputs[0]); L(wisp.outputs['Result'], m2.inputs[1])
    m3 = node(ft, 'ShaderNodeMath', operation='MULTIPLY_ADD'); m3.inputs[1].default_value = float(os.environ.get('FOG_K', .14)); m3.inputs[2].default_value = float(os.environ.get('FOG_BASE', .000018)); L(m2.outputs[0], m3.inputs[0])   # fog in the low ground only; the sun must reach the slopes
    vol.inputs['Density'].default_value = float(os.environ.get('HAZE', .00005)); L(vol.outputs[0], fo.inputs['Volume']); fog.data.materials.append(fmt)
    # constant densities only: Cycles integrates them analytically instead of ray-marching a 6 km volume for every ray
    def sleeve(half, top, dens, name):
        bm3 = bmesh.new(); pts_ = RIV[::3]
        for i in range(len(pts_) - 1):
            (x0, y0), (x1, y1) = pts_[i], pts_[i + 1]; zf = float(level(np.array([y0]))[0]) - 3
            t = np.array([x1 - x0, y1 - y0]); t /= np.linalg.norm(t) + 1e-9; n = np.array([-t[1], t[0]])
            vs = [bm3.verts.new((px + n[0] * sd * half, py + n[1] * sd * half, zf + hz)) for (px, py) in ((x0, y0), (x1, y1)) for sd in (-1, 1) for hz in (0, top)]
            for f_ in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6)): bm3.faces.new([vs[k] for k in f_])
        me3 = bpy.data.meshes.new(name); bm3.to_mesh(me3); bm3.free()
        m3_ = bpy.data.materials.new(name); m3_.use_nodes = True; t3 = m3_.node_tree; t3.nodes.clear()
        o3 = t3.nodes.new('ShaderNodeOutputMaterial'); v3 = t3.nodes.new('ShaderNodeVolumePrincipled')
        v3.inputs['Density'].default_value = dens; v3.inputs['Anisotropy'].default_value = .6; v3.inputs['Color'].default_value = (.95, .96, 1, 1)
        t3.links.new(v3.outputs[0], o3.inputs['Volume']); me3.materials.append(m3_); sc.collection.objects.link(bpy.data.objects.new(name, me3))
    sleeve(22, 10, .008, 'fog_low'); sleeve(45, 22, .003, 'fog_mid')
    fmt.cycles.volume_step_rate = float(os.environ.get('FOGSTEP', 12))   # smooth fog needs no fine steps
    sc.cycles.volume_max_steps = 4096
    if os.environ.get('NOFOG'): bpy.data.objects.remove(fog)
    bm2 = bmesh.new()
    for i in range(0, len(RIV) - 3, 3):
        (x0, y0), (x1, y1) = RIV[i], RIV[i + 3]; zf = float(level(np.array([y0]))[0])
        t = np.array([x1 - x0, y1 - y0]); t /= np.linalg.norm(t) + 1e-9; n = np.array([-t[1], t[0]])
        vs = [bm2.verts.new((px + n[0] * sd * 13, py + n[1] * sd * 13, zf + hz)) for (px, py) in ((x0, y0), (x1, y1)) for sd in (-1, 1) for hz in (-.5, 4.5)]
        for f_ in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6)): bm2.faces.new([vs[k] for k in f_])
    me2 = bpy.data.meshes.new('river_mist'); bm2.to_mesh(me2); bm2.free()
    mm2 = bpy.data.materials.new('river_mist'); mm2.use_nodes = True; t2 = mm2.node_tree; t2.nodes.clear()
    o2 = t2.nodes.new('ShaderNodeOutputMaterial'); v2 = t2.nodes.new('ShaderNodeVolumePrincipled'); v2.inputs['Density'].default_value = .025
    v2.inputs['Anisotropy'].default_value = .6; t2.links.new(v2.outputs[0], o2.inputs['Volume']); me2.materials.append(mm2)
    sc.collection.objects.link(bpy.data.objects.new('river_mist', me2))
    # distant ranges so the bowl's rim is never a clean line against the sky
    # real mountains: elevation tiles of a Norwegian valley (AWS Terrain Tiles, terrarium encoding), laid around our bowl
    tiles = {}
    for ty_ in range(1128, 1133):
        for tx_ in range(2134, 2139):
            im_ = bpy.data.images.load(os.path.join(FF, f'dem/t_{tx_}_{ty_}.png'))
            a_ = np.array(im_.pixels[:], dtype=np.float32).reshape(256, 256, 4)[::-1]            # rows top-down
            tiles[(tx_, ty_)] = (a_[..., 0] * 255 * 256 + a_[..., 1] * 255 + a_[..., 2] * 255 / 256) - 32768
    dem = np.vstack([np.hstack([tiles[(tx_, ty_)] for tx_ in range(2134, 2139)]) for ty_ in range(1128, 1133)])   # 1280 x 1280, north up
    FULL = not os.environ.get('RANGES_LOW')                                                    # stage 7: the full 35 m tiles, crags on the steep (the owner: mountains like the first hero)
    if not FULL: dem = dem[::2, ::2]
    dem -= np.percentile(dem, 5)
    PIX = 35.0 if FULL else 70.0; NDEM = dem.shape[0]; half = NDEM * PIX / 2
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=NDEM, y_subdivisions=NDEM, size=1)
    rg = bpy.context.active_object; rme_ = rg.data
    rc_ = np.empty(len(rme_.vertices) * 3); rme_.vertices.foreach_get('co', rc_); rc_ = rc_.reshape(-1, 3)
    gx = np.clip(((rc_[:, 0] + .5) * (NDEM - 1)).round().astype(int), 0, NDEM - 1); gy = np.clip(((.5 - rc_[:, 1]) * (NDEM - 1)).round().astype(int), 0, NDEM - 1)
    rc_[:, 0] = rc_[:, 0] * 2 * half; rc_[:, 1] = rc_[:, 1] * 2 * half + 250
    r_ = np.hypot(rc_[:, 0], rc_[:, 1] - 250)
    rc_[:, 2] = dem[gy, gx] * float(os.environ.get('DEM_SCALE', 1.35)) * smooth(1600, 3600, r_) - 60 * (1 - smooth(1400, 1700, r_))
    if FULL:                                                                                 # the first hero's peaks (scene.py far_raw): warped ridged noise, sharp crests, over 40% of the real valley
        X_, Y_ = rc_[:, 0], rc_[:, 1] - 250
        wx = X_ / 2600 + fbm(X_ / 3000, Y_ / 3000, 4, 7) * 1.4; wy = Y_ / 2600 + fbm(X_ / 3000 + 9, Y_ / 3000, 4, 8) * 1.4
        rn = ridged(wx, wy, 9, 11); rn = rn ** (1.5 + .7 * smooth(.6, 1.0, rn))                 # sharper crests in the top third
        peaks = rn * float(os.environ.get('PEAKS', 1800)) * smooth(2500, 7000, r_)                # far off, rising towards the back
        rc_[:, 2] = rc_[:, 2] * .4 + peaks - 60 * (1 - smooth(1400, 1700, r_))
        n1 = NDEM + 1; zz = rc_[:, 2].reshape(n1, n1); gy2, gx2 = np.gradient(zz, PIX); steep = smooth(.6, 1.0, np.hypot(gx2, gy2)).ravel()   # > ~35 degrees
        STEP = 25.0; q = rc_[:, 2] / STEP; t = q - np.floor(q); terr = (np.floor(q) + smooth(.7, 1.0, t)) * STEP              # ledges: 25 m steps, soft risers
        rc_[:, 2] = rc_[:, 2] + (terr - rc_[:, 2]) * steep * smooth(2500, 4000, r_)                                         # snow settles on them
    rme_.vertices.foreach_set('co', rc_.ravel()); rme_.update(); rme_.polygons.foreach_set('use_smooth', np.ones(len(rme_.polygons), dtype=bool))
    rme_.materials.append(mountain_material('ranges', 250, .83) if FULL else snowy_material('ranges', 'cliff_side', 160, .82, FOGC, .00006, spread=.22))   # a soft snow line on the far slopes   # rock shows wherever the real slopes steepen
    # 7. clouds: a high sheet, broken by noise into wisps and heavier banks over the hills
    bpy.ops.mesh.primitive_plane_add(size=1); cl = bpy.context.active_object; cl.scale = (8000, 8000, 1); cl.location = (0, 2500, 420)
    cm = bpy.data.materials.new('clouds'); cm.use_nodes = True; ct = cm.node_tree; ct.nodes.clear(); L = ct.links.new
    co_ = node(ct, 'ShaderNodeOutputMaterial'); ctc = node(ct, 'ShaderNodeTexCoord')
    cmp = node(ct, 'ShaderNodeMapping'); cmp.inputs['Scale'].default_value = (1 / 700, 1 / 260, 1); L(ctc.outputs['Object'], cmp.inputs['Vector'])
    cn = node(ct, 'ShaderNodeTexNoise', Scale=2.5, Detail=10.0, Roughness=.62); L(cmp.outputs['Vector'], cn.inputs['Vector'])
    cr = node(ct, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); cr.inputs['From Min'].default_value = .42; cr.inputs['From Max'].default_value = .6; L(cn.outputs['Fac'], cr.inputs['Value'])
    cw = node(ct, 'ShaderNodeBsdfPrincipled'); cw.inputs['Base Color'].default_value = (1, .97, .94, 1); cw.inputs['Roughness'].default_value = 1
    cw.inputs['Emission Color'].default_value = (1, .86, .72, 1); cw.inputs['Emission Strength'].default_value = .6
    ctr = node(ct, 'ShaderNodeBsdfTransparent'); cmx = node(ct, 'ShaderNodeMixShader'); L(cr.outputs['Result'], cmx.inputs[0]); L(ctr.outputs[0], cmx.inputs[1]); L(cw.outputs[0], cmx.inputs[2])
    L(cmx.outputs[0], co_.inputs['Surface']); cl.data.materials.append(cm)
    if os.environ.get('NOCLOUD') or os.environ.get('HDRI'): bpy.data.objects.remove(cl)
    # grade: a touch of contrast; warmth and cold come from the lights themselves
    sc.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try: sc.view_settings.look = look; break
        except TypeError: pass
    sc.view_settings.exposure = float(os.environ.get('EXPOSURE', -1.0))
    # renders: the summit and three moments of the flight
    sc.render.engine = 'BLENDER_EEVEE' if os.environ.get('ENGINE', 'cycles') == 'eevee' else 'CYCLES'   # Cycles on OptiX by default (owner, 2026-11-26)
    if sc.render.engine == 'BLENDER_EEVEE':
        for attr, val in (('use_raytracing', True), ('volumetric_tile_size', '4'), ('volumetric_samples', 128), ('volumetric_end', 3000.0),
                          ('use_volumetric_shadows', True), ('taa_render_samples', 64), ('use_shadows', True)):
            try: setattr(sc.eevee, attr, val)
            except Exception as e: print('eevee setting', attr, e)
    else:
        from lib import use_gpu; use_gpu(sc)
        sc.cycles.samples = int(os.environ.get('SAMPLES', 32)); sc.cycles.use_denoising = True; sc.cycles.adaptive_threshold = .03
        try: sc.cycles.denoiser = 'OPTIX' if sys.platform == 'win32' else 'OPENIMAGEDENOISE'
        except Exception: pass
        sc.cycles.max_bounces = 6; sc.cycles.volume_step_rate = 2
        sc.cycles.volume_biased = True        # Blender 5's unbiased volumes go black on our procedural valley fog; ray marching does not
    sc.render.resolution_x, sc.render.resolution_y = 1920, 864
    if os.environ.get('FILM'):   # the art pass flown: intro and station flights, rendered as clips into out/film
        OUT = os.path.join(os.path.dirname(OUT), 'film'); os.makedirs(OUT, exist_ok=True)
        sc.render.engine = 'BLENDER_EEVEE' if os.environ.get('FILM_ENGINE') == 'eevee' else 'CYCLES'
        if sc.render.engine == 'BLENDER_EEVEE':
            for attr, val in (('use_raytracing', True), ('volumetric_tile_size', '8'), ('volumetric_samples', 64), ('volumetric_end', 6000.0),
                              ('use_volumetric_shadows', True), ('taa_render_samples', int(os.environ.get('FILM_SAMPLES', 24))), ('use_shadows', True)):
                try: setattr(sc.eevee, attr, val)
                except Exception as e: print('eevee setting', attr, e)
        sc.cycles.samples = int(os.environ.get('FILM_SAMPLES', 16)); sc.cycles.max_bounces = 3
        sc.cycles.transparent_max_bounces = int(os.environ.get('TB', 3))      # twig cards: a few layers of needles are enough
        sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 1; sc.cycles.volume_bounces = 0
        sc.cycles.adaptive_threshold = .05
        if os.environ.get('FILM_FRAMES'): route = route[:int(os.environ['FILM_FRAMES'])]; ORDER = ORDER[:1]
        if os.environ.get('STATS'):
            import time as _t
            _last = [None, _t.time()]
            def _st(txt):
                head = txt.split('|')[-1].strip()[:60]
                if head != _last[0]: print(f'STAT {_t.time() - _last[1]:6.1f}s -> {head}', flush=True); _last[0] = head; _last[1] = _t.time()
            bpy.app.handlers.render_stats.append(_st)
        sc.render.resolution_x, sc.render.resolution_y = W, H
        MODE = 'all'
    rots = orient(route)
    if os.environ.get('CLIP'):                                     # a test piece of the flight: CLIP=a:b, CLIP_Q=eevee|cycles -> out/clip_<q>/ + mp4
        a_, b_ = (int(v_) for v_ in os.environ['CLIP'].split(':')); q_ = os.environ.get('CLIP_Q', 'eevee')
        if q_ == 'eevee':
            sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1280, 576
            try: sc.eevee.taa_render_samples = int(os.environ.get('CLIP_SAMPLES', 32))
            except Exception as e: print('eevee setting', e)
        else:
            sc.render.engine = 'CYCLES'; sc.render.resolution_x, sc.render.resolution_y = 1920, 864
            sc.cycles.samples = int(os.environ.get('CLIP_SAMPLES', 64)); sc.cycles.use_denoising = True; sc.cycles.adaptive_threshold = .03
            sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transparent_max_bounces = 8
        folder = os.path.join(OUT, f'clip_{q_}'); t0 = time.time()
        if os.environ.get('CLIP_SAVE'):                            # save the built scene with the camera keyed; render it in chunks of frames,
            cam.animation_data_clear(); cam.rotation_mode = 'QUATERNION'   # one process per chunk (EEVEE leaks memory frame by frame)
            for f_, (p_, qq_) in enumerate(zip(route[a_:b_], rots[a_:b_])):
                cam.location = Vector(p_); cam.rotation_quaternion = qq_
                cam.keyframe_insert('location', frame=f_); cam.keyframe_insert('rotation_quaternion', frame=f_)
            sc.frame_start, sc.frame_end = 0, b_ - a_ - 1; os.makedirs(folder, exist_ok=True); sc.render.filepath = os.path.join(folder, 'f_')
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'clip_{q_}.blend'), compress=False)
            print('CLIP SAVED', os.path.join(OUT, f'clip_{q_}.blend'), round(time.time() - t0), 's', flush=True); sys.exit(0)
        shoot(route[a_:b_], rots[a_:b_], folder)
        print(f'CLIP {q_} {b_ - a_} frames in {time.time() - t0:.0f} s = {(time.time() - t0) / (b_ - a_):.1f} s/frame', flush=True)
        s2 = bpy.data.scenes.new('enc'); s2.render.fps = FPS; s2.sequence_editor_create()
        files = sorted(f_ for f_ in os.listdir(folder) if f_.endswith('.png'))
        seqs = s2.sequence_editor.strips if hasattr(s2.sequence_editor, 'strips') else s2.sequence_editor.sequences
        st_ = seqs.new_image('f', os.path.join(folder, files[0]), 1, 1)
        for f_ in files[1:]: st_.elements.append(f_)
        s2.frame_start, s2.frame_end = 1, len(files)
        r_ = s2.render; r_.resolution_x, r_.resolution_y = sc.render.resolution_x, sc.render.resolution_y; r_.image_settings.media_type = 'VIDEO'
        r_.ffmpeg.format = 'MPEG4'; r_.ffmpeg.codec = 'H264'; r_.ffmpeg.constant_rate_factor = 'HIGH'; r_.ffmpeg.gopsize = 10; r_.ffmpeg.audio_codec = 'NONE'
        r_.filepath = os.path.join(OUT, f'clip_{q_}.mp4')
        with bpy.context.temp_override(scene=s2): bpy.ops.render.render(animation=True, scene=s2.name)
        print('CLIP DONE', r_.filepath, flush=True); sys.exit(0)
    shots = {} if os.environ.get('FILM') else {'summit': (STATIONS['summit'][0], Vector(np.array(VIEW) - np.array(STATIONS['summit'][0])).to_track_quat('-Z', 'Y'))}
    for f in (() if os.environ.get('FILM') else (int(os.environ.get('F1', 120)), int(os.environ.get('F2', 430)), int(os.environ.get('F3', 600)))):
        shots[f'f{f:03d}'] = (tuple(route[f]), rots[f])
    if not os.environ.get('FILM'):                                 # the house station: where the film ends
        hp, hl = STATIONS['house'][0], STATIONS['house'][1]
        shots['house'] = (hp, Vector(np.array(hl) - np.array(hp)).to_track_quat('-Z', 'Y'))
    if os.environ.get('ONLY'): shots = {k_: v_ for k_, v_ in shots.items() if k_ in os.environ['ONLY'].split(',')}
    os.makedirs(OUT, exist_ok=True); cam.rotation_mode = 'QUATERNION'
    if os.environ.get('ART_SAVE'):                                 # stage 7: keep the built zone and its shots, so light rounds only re-render (light.py)
        sc['shots'] = {k_: [list(p_), list(q_)] for k_, (p_, q_) in shots.items()}
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'art_scene.blend'), compress=False)
        print('ART SAVED', os.path.join(OUT, 'art_scene.blend'), list(shots), flush=True); sys.exit(0)
    for name, (p_, q_) in shots.items():
        cam.location = p_; cam.rotation_quaternion = q_
        sc.render.filepath = os.path.join(OUT, f'art_{name}.png'); t0 = time.time(); bpy.ops.render.render(write_still=True)
        print('RENDER', name, round(time.time() - t0, 1), 's')
elif MODE == 'hero':
    q = Vector(np.array(VIEW) - np.array(STATIONS['summit'][0])).to_track_quat('-Z', 'Y')
    cam.location = STATIONS['summit'][0]; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q
    os.makedirs(OUT, exist_ok=True); sc.render.filepath = os.path.join(OUT, 'hero.png'); bpy.ops.render.render(write_still=True)
elif MODE == 'all':
    MODE_ALL = True
if MODE == 'check':
    collisions(route, 'intro')
if MODE in ('intro', 'all'):
    n = len(route); blend = [max(0, (i - (n - 105)) / 105) for i in range(n)]; blend = [b * b * (3 - 2 * b) for b in blend]
    shoot(route, orient(route, VIEW, blend), os.path.join(OUT, 'intro'))
if MODE in ('hops', 'all'):
    for a, b in zip(ORDER, ORDER[1:]):
        pos, rots = hop(a, b); shoot(pos, rots, os.path.join(OUT, f'{a}-{b}'))
if MODE in ('encode', 'all'):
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
    json.dump({'order': ORDER, 'fps': FPS, 'intro_s': len(route) / FPS, 'hop_s': HOP_S}, open(os.path.join(OUT, 'stations.json'), 'w'))
print('DONE', MODE)
