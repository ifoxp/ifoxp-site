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
INTRO_S, HOP_S = 18.0, 2.6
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

# --- the land: a plateau cut by a gorge (along x), a mountain to the east, the river falling in from the west
GORGE_Y, GORGE_HALF, FLOOR = 310, 30, -45
def floor_at(x): return FLOOR + 33 * smooth(-245, -262, x)          # the upper river, above the waterfall
def land(x, y):
    z = 0 * x
    g = 1 - smooth(GORGE_HALF - 4, GORGE_HALF + 6, np.abs(y - GORGE_Y))
    z = z * (1 - g) + floor_at(x) * g
    z += 115 * smooth(230, 400, x) * smooth(260, 120, np.abs(y - 215)) * smooth(GORGE_Y - 30, GORGE_Y - 60, y)   # the mountain we climb
    z += 260 * smooth(700, 1400, np.hypot(x, y - 250))                                                          # a ring of high ground far off
    z += fbm(x / 60, y / 60, 3, 2) * 3 * (1 - g)
    return z

def terrain():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=220, size=1)
    o = bpy.context.active_object; me = o.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    co[:, 0] = co[:, 0] * 3000 + 150; co[:, 1] = co[:, 1] * 3000 + 250
    co[:, 2] = land(co[:, 0], co[:, 1])
    me.vertices.foreach_set('co', co.ravel()); me.update()
    return colour(o, 'ground')
terrain()

# the river, the waterfall and the tunnel under the mountain's shoulder
box((900, 26, .4), (-250 - 450 + 900 / 2 + 450, GORGE_Y, FLOOR + .5), 'water')
box((450, 26, .4), (-470, GORGE_Y, floor_at(-500) + .5), 'water')
box((1.5, 26, 33), (-253, GORGE_Y, FLOOR + 16.5), 'water')                      # the fall
box((55, 2 * GORGE_HALF + 30, 38), (215, GORGE_Y, FLOOR + 26 + 19), 'rock')     # the tunnel's roof: the river runs under it

# --- the house the intro starts in (hollow, door to the north)
HX, HY = 0, 0
box((9, .4, 4), (HX, HY - 3, 2), 'house'); box((.4, 6, 4), (HX - 4.5, HY, 2), 'house'); box((.4, 6, 4), (HX + 4.5, HY, 2), 'house')
box((3.4, .4, 4), (HX - 2.8, HY + 3, 2), 'house'); box((3.4, .4, 4), (HX + 2.8, HY + 3, 2), 'house'); box((2.2, .4, 1), (HX, HY + 3, 3.5), 'house')
box((10, 3.6, .3), (HX, HY - 1.5, 5), 'house', (math.radians(30), 0, 0)); box((10, 3.6, .3), (HX, HY + 1.5, 5), 'house', (math.radians(-30), 0, 0))
cyl(.6, 2, (HX + 2, HY - 1, 1), 'fire', 8)                                     # the hearth glow inside

# --- the ruined tower on the near rim, with a window towards us and a way out onto the bridge
TX, TY, TR = 0, 255, 8
for i in range(16):
    a = i / 16 * 2 * math.pi; x, y = TX + math.cos(a) * TR, TY + math.sin(a) * TR
    deg = math.degrees(a) % 360
    h = 34 + rng.uniform(-8, 6)                                                 # a ruined, ragged top
    if 255 < deg < 285:                                                        # the window (south side, high)
        box((3.4, 1.5, 18), (x, y, 9), 'tower', (0, 0, a)); box((3.4, 1.5, h - 27), (x, y, 27 + (h - 27) / 2), 'tower', (0, 0, a)); continue
    if 75 < deg < 105:                                                         # the way out (north side, low)
        box((3.4, 1.5, h - 12), (x, y, 12 + (h - 12) / 2), 'tower', (0, 0, a)); continue
    box((3.4, 1.5, h), (x, y, h / 2), 'tower', (0, 0, a))
box((15, 15, .6), (TX, TY, 6), 'tower')                                         # the floor the camera skims
for i in range(9): box((rng.uniform(1, 2.5),) * 3, (TX + rng.uniform(-5, 5), TY + rng.uniform(-5, 5), 6.8), 'ruin')
for i in range(14):                                                            # vines hanging inside
    a = rng.uniform(0, 6.28); r = rng.uniform(4, 7); cyl(.12, rng.uniform(6, 14), (TX + math.cos(a) * r, TY + math.sin(a) * r, 22), 'vine', 5)
cyl(1.4, 1.2, (TX + 3, TY - 2, 7.2), 'fire', 10)                               # the forge (station 3)

# --- the half-fallen bridge from the tower across the gorge; its near end has collapsed
for y in np.arange(292, 346, 4): box((5, 4.2, 1), (0, y, 3), 'bridge')
for y in (296, 316, 334): cyl(2.2, 52, (0, y, FLOOR + 22), 'bridge', 10)
for i in range(6): box((rng.uniform(2, 4),) * 3, (rng.uniform(-5, 5), 285 + rng.uniform(-4, 4), FLOOR + 1.5), 'bridge')   # fallen pieces

# --- the forest between the house and the tower, cleared along the camera's line
def tree(x, y, s=1.0):
    z = float(land(np.array([x]), np.array([y]))[0])
    for o in (cyl(.5 * s, 4 * s, (x, y, z + 2 * s), 'trunk', 6), cyl(3.2 * s, 13 * s, (x, y, z + 10 * s), 'tree', 8, r2=0)):
        if 'FLAT' in globals(): o.data.materials.append(FLAT)

# --- stations: rune stones by the river, ruins by the falls, the portal, the summit
for i in range(5): box((2.2, 1.6, rng.uniform(3, 5)), (-75 + i * 7, GORGE_Y + 20 + rng.uniform(-2, 2), FLOOR + 2), 'moss', (0, 0, rng.uniform(-.3, .3)))
for i in range(7): box((3, 3, rng.uniform(5, 16)), (-235 + rng.uniform(-14, 14), GORGE_Y + 48 + rng.uniform(-8, 8), 6), 'ruin', (0, rng.uniform(-.2, .2), 0))
PX, PY = 150, 425
for i in range(10):
    a = i / 10 * 2 * math.pi; box((2.4, 2.4, 2.4), (PX + math.cos(a) * 7, PY, 8 + math.sin(a) * 7), 'portal', (0, a, 0))
SX, SY = 352, 222; sz = float(land(np.array([SX]), np.array([SY]))[0])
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
    ds = np.linalg.norm(np.diff(pts, axis=0), axis=1); dt = ds / ((spd[:-1] + spd[1:]) / 2)
    t = np.concatenate([[0], np.cumsum(dt)]); t *= seconds / t[-1]
    frames = int(round(seconds * FPS)); ft = np.linspace(0, seconds, frames)
    return np.stack([np.interp(ft, t, pts[:, k]) for k in range(3)], 1)

def orient(pos, look_at=None, blend=None, bank=1.0):
    """Look ahead along the path; bank into turns like a rider; optionally turn to look at a target at the end."""
    n = len(pos); rots = []
    for i in range(n):
        a = pos[min(n - 1, i + 6)] - pos[i]
        if np.linalg.norm(a) < 1e-6: a = rots[-1][1] if rots else np.array([0, 1, 0])
        fwd = a / np.linalg.norm(a)
        if look_at is not None and blend is not None:
            w = blend[i]; tgt = np.array(look_at) - pos[i]; tgt /= np.linalg.norm(tgt); fwd = (1 - w) * fwd + w * tgt; fwd /= np.linalg.norm(fwd)
        # the turn rate in the horizontal plane gives the bank angle
        b0 = pos[max(0, i - 4)]; b1 = pos[min(n - 1, i + 4)]
        h0 = math.atan2(*(pos[i] - b0)[:2][::-1]) if np.linalg.norm((pos[i] - b0)[:2]) > 1e-3 else 0
        h1 = math.atan2(*(b1 - pos[i])[:2][::-1]) if np.linalg.norm((b1 - pos[i])[:2]) > 1e-3 else 0
        turn = (h1 - h0 + math.pi) % (2 * math.pi) - math.pi
        roll = max(-.6, min(.6, -turn * 2.2 * bank))
        if look_at is not None and blend is not None: roll *= (1 - blend[i])
        q = Vector(fwd).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), roll)
        rots.append((q, fwd))
    return [r[0] for r in rots]

INTRO = [  # x, y, z, speed (m/s)
    (0, -1.5, 1.7, 3), (0, 3.5, 1.8, 9), (0, 14, 2.2, 16),                                   # out of the door, a breath of open ground
    (-3, 28, 2.4, 22), (3.5, 42, 2.6, 24), (-2.5, 56, 2.8, 24), (3.5, 70, 3, 24), (-1.5, 86, 3.4, 24), (2.5, 102, 4.5, 24),  # weaving through the trees
    (0, 125, 9, 26), (0, 175, 16, 30), (0, 232, 19, 24), (0, 247, 19, 14),                   # out of the wood, up to the tower's window
    (0, 255, 15, 12), (0, 263, 9, 14),                                                      # inside, down to the way out
    (0, 275, 5, 18), (0, 287, -14, 24), (-6, 294, -36, 22),                                  # onto the broken bridge, over the edge, down to the river
    (5, 306, -39, 20), (-5, 322, -40, 20), (12, 326, -40, 22),                              # round the piers
    (45, 314, -41, 30), (120, 310, -41, 34), (190, 310, -40, 34), (240, 310, -39, 30),       # downstream, into the tunnel and out
    (285, 300, -18, 26), (312, 266, 48, 22), (336, 238, 92, 16), (SX, SY, sz + 10, 6)]       # up the mountain to the summit
VIEW = (-40, 300, -10)                                                                     # what the summit looks at: the whole location

STATIONS = {   # name: (camera position, look at)
    'summit': ((SX, SY, sz + 10), VIEW),
    'stones': ((-40, GORGE_Y + 2, FLOOR + 6), (-62, GORGE_Y + 20, FLOOR + 3)),
    'tower':  ((TX - 2, TY - 5, 11), (TX + 3, TY - 2, 7)),
    'falls':  ((-196, GORGE_Y + 36, 10), (-250, GORGE_Y + 8, -22)),
    'portal': ((PX - 6, PY - 30, 7), (PX, PY, 8)),
    'house':  ((HX + 10, HY - 22, 6), (HX, HY, 3)),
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
for i in range(1400):
    x = rng.uniform(-260, 260); y = rng.uniform(12, 245)
    if fbm(np.array([x / 70]), np.array([y / 70]), 3, 9)[0] < .42 and abs(x) > 30: continue   # glades and ragged edges
    if (x / 18) ** 2 + ((y - 255) / 18) ** 2 < 1: continue                    # not inside the tower
    d = np.min(np.hypot(route[:, 0] - x, route[:, 1] - y) + np.where(route[:, 2] < 12, 0, 50))
    if d < 2.6 + (0 if y < 110 else 6): continue                                # a corridor: tight in the wood, wider after
    tree(x, y, rng.uniform(.8, 1.3))
for i in range(500):                                                           # the far bank and the slopes are wooded too
    x = rng.uniform(-400, 420); y = rng.uniform(350, 700)
    if math.hypot(x - PX, y - PY) < 25: continue
    tree(x, y, rng.uniform(.9, 1.4))

if MODE == 'map':
    cd.type = 'ORTHO'; cd.ortho_scale = 900; cam.location = (60, 300, 900); cam.rotation_euler = (0, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = 1400, 1400
    # the route, drawn as a line of small markers
    for p in route[::6]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=2.2, location=(p[0], p[1], max(p[2], 0) + 60)); colour(bpy.context.active_object, 'fire')
    font = None
    labels = {'хатина': (HX, HY), 'ліс': (0, 70), 'вежа': (TX, TY), 'міст': (0, 320), 'тунель': (215, 310), 'водоспад': (-253, 310),
              'камені': (-60, 330), 'руїни': (-235, 360), 'портал': (PX, PY), 'вершина': (SX, SY)}
    for t, (x, y) in labels.items():
        cu = bpy.data.curves.new(t, 'FONT'); cu.body = t; cu.size = 22; cu.align_x = 'CENTER'
        o = bpy.data.objects.new(t, cu); o.location = (x, y + 18, 120); o.color = (0, 0, 0, 1); sc.collection.objects.link(o)
    os.makedirs(OUT, exist_ok=True); sc.render.filepath = os.path.join(OUT, 'map.png'); bpy.ops.render.render(write_still=True)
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
