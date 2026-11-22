# Midgard by day: the hero plates. A ledge with a great arch of Yggdrasil's
# roots on its lip; through the arch, a valley with a frozen lake, a lone cabin
# with smoke and a spruce forest; snowy ranges behind.
#
#   blender -b -P midgard.py -- <wide|tall> <preview|final> [layer ...]
#
# Each layer renders alone with a transparent film; points.json records where
# the arch's opening and the chimney land on screen, for the page's live layers.
import bpy, sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['wide', 'preview']
CAM, MODE, ONLY = args[0], args[1], args[2:]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'midgard', CAM)
os.makedirs(OUT, exist_ok=True)
FOG = (0.60, 0.70, 0.84)
rng = random.Random(5)

# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; use_gpu(sc); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.view_settings.view_transform = 'AgX'
for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
    try: sc.view_settings.look = look; break
    except TypeError: pass
SIZES = {'wide': ((3200, 1440), (800, 360)), 'tall': ((1260, 2240), (360, 640))}
(fw, fh), (pw, ph) = SIZES[CAM]
final = MODE == 'final'
sc.render.resolution_x, sc.render.resolution_y = (fw, fh) if final else (pw, ph)
sc.cycles.samples = 192 if final else 20
sc.render.film_transparent = final

cam_data = bpy.data.cameras.new('cam'); cam_data.clip_end = 40000
cam = bpy.data.objects.new('cam', cam_data); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -60, 30)
if CAM == 'wide':
    cam_data.lens = 30; cam.rotation_euler = (math.radians(87.5), 0, math.radians(8))     # the arch sits right of centre
else:
    cam_data.lens = 26; cam.rotation_euler = (math.radians(77.5), 0, math.radians(1.5))   # the arch high, the ledge below for the text

layers = {}
def put(obj, lname):
    if lname not in layers:
        c = bpy.data.collections.new(lname); sc.collection.children.link(c); layers[lname] = c
    layers[lname].objects.link(obj)
    return obj

# ---------------------------------------------------------------- terrain
def far_raw(x, y):
    wx = x / 2600 + fbm(x / 3000, y / 3000, 4, 7) * 1.4
    wy = y / 2600 + fbm(x / 3000 + 9, y / 3000, 4, 8) * 1.4
    r = ridged(wx, wy, 9, 11)
    back = smooth(2600, 6500, y)
    side = 0.55 + 0.45 * smooth(1200, 5000, np.abs(x + 900))
    return -220 + (r ** 1.5) * 2600 * back * side

def far_h(x, y):
    d = 45.0
    return (far_raw(x, y) * 2 + far_raw(x + d, y) + far_raw(x - d, y) + far_raw(x, y + d) + far_raw(x, y - d)) / 6

def mid_base(x, y):
    wx = x / 900 + fbm(x / 1200, y / 1200, 4, 21) * 1.2
    r = ridged(wx, y / 900, 8, 23)
    valley = 0.25 + 0.75 * smooth(300, 1500, np.abs(x - 60))
    rise = smooth(800, 1900, y)
    return -80 + (r ** 1.3) * 900 * valley * rise   # the valley floor sits high enough to be seen over the lip

LAKE = (-140, 1160, 430, 175)    # centre and radii of the frozen lake
CABIN = (40, 985)                 # the lone cabin on the lake's near shore, seen through the arch
ZL = at(mid_base, LAKE[0], LAKE[1]) + 1.0

def lake_e(x, y):
    return np.sqrt(((x - LAKE[0]) / LAKE[2]) ** 2 + ((y - LAKE[1]) / LAKE[3]) ** 2)

def mid_h(x, y):
    h = mid_base(x, y)
    f = 1 - smooth(0.75, 1.2, lake_e(x, y))
    h = h * (1 - f) + (ZL - 3) * f
    g = 1 - smooth(22, 60, np.hypot(x - CABIN[0], y - CABIN[1]))
    return h * (1 - g) + (ZL + 3) * g

EDGE = 135
AX, AY = 5, EDGE - 8
def near_h(x, y):
    ripples = fbm(x / 9, y / 4, 4, 31) * 0.9
    swell = fbm(x / 60, y / 60, 4, 33) * 12 + np.abs(fbm(x / 25, y / 90, 3, 37) - .5) * 5   # drifts and wind ridges
    sides = smooth(70, 320, np.abs(x)) * 40
    lip = EDGE + fbm(x / 50, 3.0, 3, 35) * 26
    drop = np.where(y > lip, (y - lip) ** 1.4 * 2.4, 0)
    return -0.03 * y + swell + ripples + sides - drop - 4

rock = lambda name, scale, line, dens: snowy_material(name, 'cliff_side', scale, line, FOG, dens)
put(grid('far', -11000, 11000, 2400, 9000, 640, far_h, rock('far', 400, 0.74, 0.00009)), 'far')
put(grid('mid', -3600, 3600, 600, 2300, 560, mid_h, rock('mid', 120, 0.72, 0.00012)), 'mid')
put(grid('near', -560, 560, -90, 330, 480, near_h, rock('near', 15, 0.62, 0.00035)), 'near')

# ---------------------------------------------------------------- the frozen lake
def ice_material():
    m = bpy.data.materials.new('ice'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); co = coords(nt, 40)
    ice = node(nt, 'ShaderNodeBsdfPrincipled'); ice.inputs['Base Color'].default_value = (0.42, 0.58, 0.68, 1)
    ice.inputs['Roughness'].default_value = 0.12; ice.inputs['Specular IOR Level'].default_value = 0.6
    cr = node(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', Scale=6.0); L(co, cr.inputs['Vector'])
    bump = node(nt, 'ShaderNodeBump', Strength=0.4); L(cr.outputs['Distance'], bump.inputs['Height']); L(bump.outputs['Normal'], ice.inputs['Normal'])
    # wind-blown snow lying over the ice in drifts
    dr = node(nt, 'ShaderNodeTexNoise', Scale=2.2, Detail=6.0); L(co, dr.inputs['Vector'])
    cov = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); cov.inputs['From Min'].default_value = 0.48; cov.inputs['From Max'].default_value = 0.62
    L(dr.outputs['Fac'], cov.inputs['Value'])
    snow = snow_bsdf(nt, co)
    mix = node(nt, 'ShaderNodeMixShader'); L(cov.outputs['Result'], mix.inputs[0]); L(ice.outputs[0], mix.inputs[1]); L(snow.outputs[0], mix.inputs[2])
    L(fog_mix(nt, mix.outputs[0], FOG, 0.00012), out.inputs['Surface'])
    return m

bpy.ops.mesh.primitive_circle_add(vertices=96, radius=1, fill_type='NGON')
lake = unlink_all(bpy.context.active_object); lake.name = 'lake'
lake.scale = (LAKE[2] * .97, LAKE[3] * .97, 1); lake.location = (LAKE[0], LAKE[1], ZL)
lake.data.materials.append(ice_material()); put(lake, 'mid')

# ---------------------------------------------------------------- the lone cabin
def cabin(cx, cy, rot):
    cz = at(mid_h, cx, cy)
    logm = snowy_material('logs', 'pine_bark', 1.2, 0.85, FOG, 0.00012, tint=(0.55, 0.42, 0.32), saturation=0.6, value=0.7)
    snowm = snowy_material('roof_snow', 'cliff_side', 2, -2, FOG, 0.00012)
    stonem = snowy_material('chimney', 'cliff_side', 1, 0.8, FOG, 0.00012, tint=(0.7, 0.7, 0.72))
    parts = []
    def cyl(length, r, loc, axis):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=length)
        o = unlink_all(bpy.context.active_object)
        o.rotation_euler = (0, math.radians(90), 0) if axis == 'x' else (math.radians(90), 0, 0)
        o.location = loc; o.data.materials.append(logm); parts.append(o)
    def box(size, loc, mat, rx=0):
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = unlink_all(bpy.context.active_object); o.scale = size; o.location = loc; o.rotation_euler = (rx, 0, 0)
        o.data.materials.append(mat); parts.append(o)
    W2, D2, R = 3.6, 2.6, 0.2
    for i in range(9):
        z = R + i * 2 * R * .9
        off = R if i % 2 else 0
        cyl(2 * W2 + .8, R, (0, -D2, z + off), 'x'); cyl(2 * W2 + .8, R, (0, D2, z + off), 'x')
        cyl(2 * D2 + .8, R, (-W2, 0, z + R - off), 'y'); cyl(2 * D2 + .8, R, (W2, 0, z + R - off), 'y')
    top = R + 9 * 2 * R * .9
    for j in range(5):  # the gables
        ln = 2 * D2 * (1 - (j + 1) / 6) + .4
        for sx in (-W2, W2): cyl(ln, R, (sx, 0, top + j * 2 * R * .9), 'y')
    a = math.radians(33); half = D2 + .5; Lr = half / math.cos(a); ridge = top + half * math.tan(a)
    for s in (-1, 1):
        box((2 * W2 + 1.4, Lr, .25), (0, s * half / 2, ridge - (half / 2) * math.tan(a)), logm, -s * a)
        box((2 * W2 + 1.5, Lr + .1, .35), (0, s * half / 2, ridge - (half / 2) * math.tan(a) + .3), snowm, -s * a)
    box((.9, .9, 3.2), (W2 - 1.2, 1.0, ridge - .2), stonem)
    box((1.0, .1, 2.0), (-1.2, -D2 - R, 1.0), simple_material('door', (.08, .06, .05), .8))
    box((.8, .1, .6), (1.4, -D2 - R, 1.6), simple_material('window', (.9, .6, .3), .4, (1, .6, .28), 28))
    for o in parts:
        o.matrix_world = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot, 4, 'Z') @ o.matrix_world
        put(o, 'mid')
    return Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot, 4, 'Z') @ Vector((W2 - 1.2, 1.0, ridge + 1.4))

chimney_top = cabin(*CABIN, math.radians(-12))

# ---------------------------------------------------------------- trees and rocks from Poly Haven
firs = append_objects('fir_tree_01', ['fir_tree_01_a_LOD2', 'fir_tree_01_b_LOD2', 'fir_tree_01_a_LOD1'])
saps = append_objects('fir_sapling_medium', ['fir_sapling_medium_a_LOD1', 'fir_sapling_medium_b_LOD1'])
rocks = append_objects('boulder_01', ['boulder_01_LOD1'])
for o in [*firs.values(), *saps.values(), *rocks.values()]: snow_on_materials(o, 0.3 if 'boulder' not in o.name else 0.45)
far_meshes = [firs['fir_tree_01_a_LOD2'].data, firs['fir_tree_01_b_LOD2'].data]

def plant(mesh, x, y, z, s, lname, sink=0.5):
    o = bpy.data.objects.new('tree', mesh); o.scale = (s, s, s * rng.uniform(.9, 1.15))
    o.location = (x, y, z - sink); o.rotation_euler = (0, 0, rng.uniform(0, 6.28))
    return put(o, lname)

# candidates in one numpy batch: a close stand round the cabin, then the valley
nr = np.random.default_rng(11)
ang = nr.uniform(0, 6.28, 900); rad = nr.uniform(26, 150, 900)
cx = np.concatenate([CABIN[0] + np.cos(ang) * rad * 1.6, nr.uniform(-1700, 1700, 60000)])
cy = np.concatenate([CABIN[1] + np.sin(ang) * rad, nr.uniform(620, 2100, 60000)])
cz = mid_h(cx, cy); d = 6.0
sl = np.degrees(np.arctan(np.hypot(mid_h(cx + d, cy) - mid_h(cx - d, cy), mid_h(cx, cy + d) - mid_h(cx, cy - d)) / (2 * d)))
stands = fbm(cx / 260, cy / 260, 4, 71); stands[:900] = 1   # forests grow in masses with clearings between
ok = (stands > .47 + nr.uniform(-.04, .04, cx.size)) & (lake_e(cx, cy) > 1.12) & (np.hypot(cx - CABIN[0], cy - CABIN[1]) > 24) & (cz < ZL + 220 + nr.uniform(-60, 60, cx.size)) & (sl < 34)
idx = np.flatnonzero(ok)[:9000]
for i in idx: plant(rng.choice(far_meshes), cx[i], cy[i], cz[i], rng.uniform(.9, 1.7), 'mid')
placed = len(idx)
print('trees', placed)

# the ledge: boulders, saplings, and big firs framing the right side
spots = [(rng.uniform(10, EDGE - 10), -1 if i % 2 else 1, rng.uniform(2.5, 6)) for i in range(14)]
spots += [(118, 1, 9), (122, 1, 6), (112, -1, 7), (126, -1, 11), (40, -1, 13), (58, 1, 10)]   # clusters by the arch and big outcrops
for y, side, base in spots:
    x = side * rng.uniform(.25, .7) * (y + 60) if base < 7 else AX + side * rng.uniform(18, 34) if y > 100 else side * rng.uniform(.55, .75) * (y + 60)
    o = bpy.data.objects.new('boulder', rocks['boulder_01_LOD1'].data); s = base * ((y + 60) / 120) ** .6
    o.scale = (s, s, s * .8); o.location = (x, y, at(near_h, x, y) - .25 * s); o.rotation_euler = (0, 0, rng.uniform(0, 6.28)); put(o, 'near')
for x, y, s in [(52, 70, 1.25), (70, 105, 1.4), (88, 40, 1.15), (-75, 95, .9)]:
    plant(firs['fir_tree_01_a_LOD1'].data, x, y, at(near_h, x, y), s, 'near')
for x, y in [(-40, 40), (-58, 75), (34, 30), (-22, 105), (60, 125)]:
    plant(rng.choice(list(saps.values())).data, x, y, at(near_h, x, y), rng.uniform(.8, 1.3), 'near', .3)

# ---------------------------------------------------------------- the arch of Yggdrasil's roots
az = at(near_h, AX, AY)
barkm = snowy_material('roots', 'bark_brown_02', 1.4, 0.5, FOG, 0.0003, tint=(0.75, 0.68, 0.6), saturation=0.7, value=0.8)

def resample(pts, n):
    pts = np.array(pts, dtype=float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    t = np.concatenate([[0], np.cumsum(seg)]); t /= t[-1]; u = np.linspace(0, 1, n)
    return np.stack([np.interp(u, t, pts[:, k]) for k in range(3)], 1), u

def root(points, radii, name):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 5; cu.resolution_u = 10
    sp = cu.splines.new('NURBS'); sp.points.add(len(points) - 1)
    for p, c, r in zip(sp.points, points, radii): p.co = (*c, 1); p.radius = r
    sp.use_endpoint_u = True; sp.order_u = 4
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o)
    with bpy.context.temp_override(selected_objects=[o], selected_editable_objects=[o], active_object=o, object=o):
        bpy.ops.object.convert(target='MESH')
    o = bpy.data.objects[name] if name in bpy.data.objects else o
    me = o.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    nr = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', nr); nr = nr.reshape(-1, 3)
    bumps = (fbm(co[:, 0] * 1.3 + co[:, 2] * .4, co[:, 1] * 1.3 + co[:, 2] * .9, 5, 61) - .5) * .9
    co += nr * bumps[:, None]
    me.vertices.foreach_set('co', co.ravel()); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool))
    me.materials.clear(); me.materials.append(barkm)
    sc.collection.objects.unlink(o)
    return o

S = 2.2   # the arch is monumental: about 34 m high
main = [(-6.2, 0, -1.5), (-6.5, 0, 4), (-5.6, .3, 8.5), (-3.5, 0, 12), (0, -.3, 13.4), (3.5, 0, 12), (5.8, .3, 8.2), (6.3, 0, 4), (6.0, 0, -1.5)]
main = [(x * S, y * S, z * S) for x, y, z in main]
radii = [1.7, 1.3, 1.05, .95, .9, .95, 1.05, 1.3, 1.7]
arch = [root(main, [r * S for r in radii], 'root_main')]
path, u = resample(main, 44)
for k in range(6):   # thinner roots twisting round the main one
    ph = k * 1.05; amp = rng.uniform(.9, 1.5) * S
    pts = []
    for p, t in zip(path, u):
        rad = np.array([p[0], 0, p[2] - 4 * S]); rad /= (np.linalg.norm(rad) + 1e-6)
        w = math.sin(t * math.pi * rng.uniform(2.6, 3.4) + ph)
        pts.append(p + rad * amp * math.cos(t * 9 + ph) * .8 + np.array([0, amp * w, 0]))
    rr = [(.42 + .25 * math.sin(t * 7 + k)) * S * (1.3 if t < .08 or t > .92 else 1) for t in u]
    arch.append(root(pts, rr, f'root_{k}'))
for fx in (-6.1 * S, 6.1 * S):   # roots spreading from the feet into the snow
    for j in range(5):
        a = math.radians(rng.uniform(-70, 70)) + (math.pi if fx < 0 else 0); ln = rng.uniform(5, 11)
        d = np.array([math.cos(a), math.sin(a) * .6, 0])
        pts = [np.array([fx, 0, .4]), np.array([fx, 0, .4]) + d * ln * .45 + [0, 0, .3], np.array([fx, 0, -.8]) + d * ln]
        arch.append(root([tuple(p) for p in pts], [.9 * S, .55 * S, .15 * S], f'foot_{fx > 0}_{j}'))
for o in arch:
    o.matrix_world = Matrix.Translation((AX, AY, az)) @ Matrix.Rotation(math.radians(-6), 4, 'Z') @ o.matrix_world
    put(o, 'arch')
arch_heart = Vector((AX, AY, az + 6.5 * S))

# ---------------------------------------------------------------- light and sky
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
wn = world.node_tree; wn.nodes.clear()
wout = wn.nodes.new('ShaderNodeOutputWorld'); bg = wn.nodes.new('ShaderNodeBackground'); wn.links.new(bg.outputs[0], wout.inputs[0])
sky = wn.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
sky.sun_elevation = math.radians(14); sky.sun_rotation = math.radians(-35); sky.sun_disc = False
sky.altitude = 1500; sky.air_density = 1.4; sky.aerosol_density = 0.25
wn.links.new(sky.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.3
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 7.0; sun.color = (1.0, 0.9, 0.78); sun.angle = math.radians(0.55)
so = bpy.data.objects.new('sun', sun); so.rotation_euler = (math.radians(76), 0, math.radians(-80)); sc.collection.objects.link(so)
sc.view_settings.exposure = -1.5

# ---------------------------------------------------------------- where things land on screen
bpy.context.view_layer.update()
pts = {}
for k, v in {'arch': arch_heart, 'chimney': chimney_top}.items():
    p = world_to_camera_view(sc, cam, v); pts[k] = [round(p.x, 4), round(1 - p.y, 4)]
json.dump(pts, open(os.path.join(OUT, 'points.json'), 'w')); print('POINTS', pts)

# ---------------------------------------------------------------- render
def render(path, visible):
    for n, c in layers.items(): c.hide_render = n not in visible
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

if not final:
    sc.render.image_settings.file_format = 'PNG'
    render(os.path.join(OUT, 'preview.png'), set(layers))
else:
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.quality = 86
    for name in ['sky', 'far', 'mid', 'arch', 'near']:
        if ONLY and name not in ONLY: continue
        if name == 'sky':
            sc.render.film_transparent = False; render(os.path.join(OUT, 'sky.webp'), set()); sc.render.film_transparent = True
        else:
            render(os.path.join(OUT, f'{name}.webp'), {name})
print('DONE', CAM, MODE)
