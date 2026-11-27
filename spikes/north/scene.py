# Photoreal plates for the two hero concepts, rendered in Cycles on the CPU.
# Every layer (sky, far range, mid ridges, the rune gate, the near ledge) is
# rendered alone with a transparent film, so the page can move the plates
# against each other (mouse parallax, the scroll flight) without holes.
#
#   blender -b -P scene.py -- <night|day> <preview|final> [layer ...]
#
# preview renders all layers together into one small opaque frame to judge the
# composition; final writes one WebP per layer into out/<concept>/.
import bpy, sys, math, os, random
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['day', 'preview']
CONCEPT, MODE = args[0], args[1]
ONLY = args[2:]
HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(os.environ.get('FF_ROOT') or os.path.expanduser('~/ff'), 'tex')
OUT = os.path.join(HERE, 'out', CONCEPT)
os.makedirs(OUT, exist_ok=True)
NIGHT = CONCEPT == 'night'

# ---------------------------------------------------------------- noise
def vnoise(x, y, seed):
    xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64)
    xf = x - xi; yf = y - yi
    def h(ix, iy):
        n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xffffffff
        n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
        return ((n ^ (n >> 16)) & 0xffff) / 65535.0
    u = xf * xf * (3 - 2 * xf); v = yf * yf * (3 - 2 * yf)
    a, b, c, d = h(xi, yi), h(xi + 1, yi), h(xi, yi + 1), h(xi + 1, yi + 1)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v

def fbm(x, y, octaves=5, seed=0):
    s, amp, f = 0.0, 0.5, 1.0
    for o in range(octaves):
        s = s + vnoise(x * f, y * f, seed + o) * amp
        f *= 2.03; amp *= 0.5
    return s

def ridged(x, y, octaves=8, seed=0):
    s, amp, f, w = 0.0, 0.55, 1.0, 1.0
    for o in range(octaves):
        r = 1 - np.abs(vnoise(x * f, y * f, seed + o) * 2 - 1)
        r = r * r * w
        w = np.clip(r * 2.2, 0, 1)
        s = s + r * amp
        f *= 2.07; amp *= 0.5
    return s

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sys.path.insert(0, HERE); from lib import use_gpu; use_gpu(sc)   # the GPU only (it was 'CPU' here)
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.view_settings.view_transform = 'AgX'
for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
    try: sc.view_settings.look = look; break
    except TypeError: pass
sc.render.film_transparent = MODE == 'final'
if MODE == 'final':
    sc.render.resolution_x, sc.render.resolution_y = 2400, 1350
    sc.cycles.samples = 96
else:
    sc.render.resolution_x, sc.render.resolution_y = 800, 450
    sc.cycles.samples = 24

cam_data = bpy.data.cameras.new('cam'); cam_data.lens = 38; cam_data.clip_end = 40000
cam = bpy.data.objects.new('cam', cam_data); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, 30, 27)
cam.rotation_euler = (math.radians(89.8), 0, math.radians(6.5))  # the gate sits right, the text left

layers = {}
def layer(name):
    if name not in layers:
        c = bpy.data.collections.new(name); sc.collection.children.link(c); layers[name] = c
    return layers[name]

def link(obj, lname):
    layer(lname).objects.link(obj)
    return obj

# ---------------------------------------------------------------- materials
def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n

def img(nt, name, coord, non_color=False):
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.join(TEX, name + '.jpg'), check_existing=True)
    if non_color: t.image.colorspace_settings.name = 'Non-Color'
    t.projection = 'BOX'; t.projection_blend = 0.25
    nt.links.new(coord, t.inputs['Vector'])
    return t

FOG = (0.012, 0.016, 0.03) if NIGHT else (0.60, 0.70, 0.84)

def terrain_material(name, scale, snow_line=0.62, fog_density=0.00012, rock_tint=(1, 1, 1)):
    """Snow where the ground is flat enough to hold it, rock on the steep faces,
    and the air between the camera and the surface (aerial perspective)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial')
    tc = node(nt, 'ShaderNodeTexCoord')
    mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / scale,) * 3
    L(tc.outputs['Object'], mp.inputs['Vector'])
    co = mp.outputs['Vector']

    rock = node(nt, 'ShaderNodeBsdfPrincipled')
    rd = img(nt, 'cliff_side_Diffuse', co); rn = img(nt, 'cliff_side_nor_gl', co, True); rr = img(nt, 'cliff_side_Rough', co, True)
    tint = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
    col_in = [s for s in tint.inputs if s.type == 'RGBA']
    tint.inputs['Factor'].default_value = 1.0
    grey = node(nt, 'ShaderNodeHueSaturation'); grey.inputs['Saturation'].default_value = 0.22; grey.inputs['Value'].default_value = 0.85
    L(rd.outputs['Color'], grey.inputs['Color'])
    L(grey.outputs['Color'], col_in[0]); col_in[1].default_value = (*rock_tint, 1)
    L([s for s in tint.outputs if s.type == 'RGBA'][0], rock.inputs['Base Color']); L(rr.outputs['Color'], rock.inputs['Roughness'])
    rnm = node(nt, 'ShaderNodeNormalMap', Strength=1.2); L(rn.outputs['Color'], rnm.inputs['Color']); L(rnm.outputs['Normal'], rock.inputs['Normal'])

    snow = node(nt, 'ShaderNodeBsdfPrincipled')
    snow.inputs['Base Color'].default_value = (0.86, 0.9, 0.96, 1)
    snow.inputs['Subsurface Weight'].default_value = 0.25
    snow.inputs['Subsurface Radius'].default_value = (0.4, 0.55, 0.9)
    snow.inputs['Subsurface Scale'].default_value = 0.05
    sn = img(nt, 'snow_02_nor_gl', co, True); sr = img(nt, 'snow_02_Rough', co, True)
    snm = node(nt, 'ShaderNodeNormalMap', Strength=0.8); L(sn.outputs['Color'], snm.inputs['Color']); L(snm.outputs['Normal'], snow.inputs['Normal'])
    L(sr.outputs['Color'], snow.inputs['Roughness'])

    # snow cover: the geometric normal's Z, broken up by noise so the line is never clean
    geo = node(nt, 'ShaderNodeNewGeometry')
    sep = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sep.inputs['Vector'])
    nz = node(nt, 'ShaderNodeTexNoise', **{'Scale': 3.0, 'Detail': 8.0, 'Roughness': 0.6})
    L(co, nz.inputs['Vector'])
    jitter = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD', **{})
    jitter.inputs[1].default_value = 0.35; jitter.inputs[2].default_value = -0.17
    L(nz.outputs['Fac'], jitter.inputs[0])
    zsum = node(nt, 'ShaderNodeMath', operation='ADD'); L(sep.outputs['Z'], zsum.inputs[0]); L(jitter.outputs[0], zsum.inputs[1])
    cover = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
    cover.inputs['From Min'].default_value = snow_line - 0.06; cover.inputs['From Max'].default_value = snow_line + 0.06
    L(zsum.outputs[0], cover.inputs['Value'])
    surf = node(nt, 'ShaderNodeMixShader'); L(cover.outputs['Result'], surf.inputs[0]); L(rock.outputs[0], surf.inputs[1]); L(snow.outputs[0], surf.inputs[2])

    # aerial perspective: 1 - exp(-distance * density), thicker low in the valleys
    cd = node(nt, 'ShaderNodeCameraData')
    pos = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], pos.inputs['Vector'])
    hz = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); hz.inputs[1].default_value = -1 / 900.0; L(pos.outputs['Z'], hz.inputs[0])
    hexp = node(nt, 'ShaderNodeMath', operation='EXPONENT'); L(hz.outputs[0], hexp.inputs[0])
    dd = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); dd.inputs[1].default_value = -fog_density; L(cd.outputs['View Distance'], dd.inputs[0])
    dh = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(dd.outputs[0], dh.inputs[0]); L(hexp.outputs[0], dh.inputs[1])
    ex = node(nt, 'ShaderNodeMath', operation='EXPONENT'); L(dh.outputs[0], ex.inputs[0])
    inv = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); inv.inputs[0].default_value = 1.0; L(ex.outputs[0], inv.inputs[1])
    fog = node(nt, 'ShaderNodeEmission'); fog.inputs['Color'].default_value = (*FOG, 1); fog.inputs['Strength'].default_value = 1.0
    final = node(nt, 'ShaderNodeMixShader'); L(inv.outputs[0], final.inputs[0]); L(surf.outputs[0], final.inputs[1]); L(fog.outputs[0], final.inputs[2])
    L(final.outputs[0], out.inputs['Surface'])
    return m

def simple_material(name, color, rough=0.5, emit=None, strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rough
    if emit:
        p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = strength
    return m

# ---------------------------------------------------------------- terrain
def grid(name, x0, x1, y0, y1, n, heights, mat, lname):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=1)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    me = o.data
    co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    co[:, 0] = x0 + (co[:, 0] + 0.5) * (x1 - x0)
    co[:, 1] = y0 + (co[:, 1] + 0.5) * (y1 - y0)
    co[:, 2] = heights(co[:, 0].astype(np.float64), co[:, 1].astype(np.float64))
    me.vertices.foreach_set('co', co.ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool))
    me.update(); me.materials.append(mat)
    return link(o, lname)

def far_h(x, y):  # averaged over a small footprint so no needle survives the grid
    d = 45.0
    return (far_raw(x, y) * 2 + far_raw(x + d, y) + far_raw(x - d, y) + far_raw(x, y + d) + far_raw(x, y - d)) / 6

def far_raw(x, y):
    wx = x / 2600 + fbm(x / 3000, y / 3000, 4, 7) * 1.4
    wy = y / 2600 + fbm(x / 3000 + 9, y / 3000, 4, 8) * 1.4
    r = ridged(wx, wy, 9, 11)
    back = smooth(2600, 6500, y)                         # peaks rise towards the back
    side = 0.55 + 0.45 * smooth(1200, 5000, np.abs(x + 900))  # a lower saddle near the centre-left
    return -220 + (r ** 1.5) * 2600 * back * side

def mid_h(x, y):
    wx = x / 900 + fbm(x / 1200, y / 1200, 4, 21) * 1.2
    r = ridged(wx, y / 900, 8, 23)
    valley = 0.25 + 0.75 * smooth(250, 1500, np.abs(x - 120))  # the gate looks down this valley
    rise = smooth(700, 1700, y)
    return -300 + (r ** 1.3) * 900 * valley * rise

EDGE = 215  # where the ledge breaks off into the valley
def near_h(x, y):
    ripples = fbm(x / 9, y / 4, 4, 31) * 0.9               # wind-carved snow
    swell = fbm(x / 70, y / 70, 4, 33) * 9
    sides = smooth(60, 300, np.abs(x)) * 38                 # the ledge rises at the sides of the frame
    lip = EDGE + fbm(x / 60, 3.0, 3, 35) * 40               # a ragged cliff edge
    drop = np.where(y > lip, (y - lip) ** 1.35 * 1.6, 0)
    return -0.035 * y + swell + ripples + sides - drop - 4

far_mat = terrain_material('far', 400, snow_line=0.74, fog_density=0.00009 if not NIGHT else 0.00012)
mid_mat = terrain_material('mid', 120, snow_line=0.72, fog_density=0.00012 if not NIGHT else 0.00016)
near_mat = terrain_material('near', 6, snow_line=0.62, fog_density=0.00035)

grid('far', -11000, 11000, 2400, 9000, 640, far_h, far_mat, 'far')
grid('mid', -3600, 3600, 650, 2300, 520, mid_h, mid_mat, 'mid')
grid('near', -520, 520, 4, 470, 460, near_h, near_mat, 'near')

# ---------------------------------------------------------------- rocks, stones, the gate
rng = random.Random(5)
def boulder(name, loc, size, lname, mat, squash=0.7, seed=0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    me = o.data
    co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    d = 1 + 0.35 * (fbm(co[:, 0] * 1.6 + seed, co[:, 1] * 1.6 + co[:, 2] * 0.7, 5, seed) - 0.5) * 2
    # faceted like split granite: quantise the noise a little
    d = np.round(d * 5) / 5 * 0.5 + d * 0.5
    co *= d[:, None]; co[:, 2] *= squash
    me.vertices.foreach_set('co', co.astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool)); me.update()
    me.materials.append(mat)
    o.scale = (size, size * rng.uniform(.8, 1.2), size); o.location = loc
    o.rotation_euler = (0, 0, rng.uniform(0, 6.28))
    return link(o, lname)

stone_mat = terrain_material('stone', 2.5, snow_line=0.78, fog_density=0.0004, rock_tint=(0.62, 0.64, 0.68))
for i in range(16):
    side = -1 if i % 2 else 1
    y = rng.uniform(60, 205); x = side * rng.uniform(.25, .6) * (y - 30)
    boulder(f'b{i}', (x, y, near_h(np.array([x]), np.array([y]))[0] - .6), rng.uniform(1.0, 3.2) * ((y - 30) / 50) ** .5, 'near', stone_mat, seed=i * 3)

# the rune gate: two standing stones and a lintel, snow on every flat top
GX, GY = 6, 188
gz = near_h(np.array([GX]), np.array([GY]))[0]
def slab(name, loc, dims, seed):
    """A rough-hewn block: a finely cut cube, pushed in and out by noise and left flat-shaded."""
    import bmesh
    bpy.ops.mesh.primitive_cube_add(size=2)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=18, use_grid_fill=True)
    bm.to_mesh(o.data); bm.free()
    me = o.data
    co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    sx, sy, sz = dims
    n = fbm(co[:, 0] * sx * .5 + seed, co[:, 1] * sy * .5 + co[:, 2] * sz * .35, 5, seed) - .5
    chip = np.round(n * 4) / 4
    k = 1 + (n * .5 + chip * .5)[:, None] * np.array([.9 / sx, .9 / sy, .6 / sz])[None, :] * 2
    co *= k
    co *= np.array(dims)[None, :]           # bake the size in, so the rock texture is not stretched
    me.vertices.foreach_set('co', co.astype(np.float32).ravel()); me.update()
    me.polygons.foreach_set('use_smooth', np.zeros(len(me.polygons), dtype=bool))
    me.materials.append(stone_mat)
    o.location = loc; o.rotation_euler = (0, 0, rng.uniform(-.06, .06))
    return link(o, 'gate')
slab('pillarL', (GX - 8.5, GY, gz + 9), (2.8, 2.3, 11.5), 40)
slab('pillarR', (GX + 8.5, GY + 1, gz + 8.6), (2.6, 2.4, 11), 41)
slab('lintel', (GX, GY, gz + 21.2), (13.5, 2.6, 2.4), 42)

def runes(text, loc, size, rot, lname, emit):
    curve = bpy.data.curves.new('runes', 'FONT'); curve.body = text
    curve.font = bpy.data.fonts.load(os.path.join(TEX, 'runic.ttf'), check_existing=True)
    curve.size = size; curve.align_x = 'CENTER'; curve.extrude = 0.04
    o = bpy.data.objects.new('runes', curve); o.location = loc; o.rotation_euler = rot
    if emit: o.data.materials.append(simple_material('rune_fire', (1, .45, .12), .4, (1, .42, .1), 40))
    else: o.data.materials.append(simple_material('rune_cut', (.05, .05, .06), .9))
    return link(o, lname)

runes('ᛁᚠᛟᚲᛊᛈ ᛫ ᛞᛗᛁᛏᚱᛟ', (GX, GY - 2.75, gz + 20.9), 1.35, (math.radians(90), 0, 0), 'gate', NIGHT)
# a standing rune stone on the right of the ledge, close to the camera
RX, RY = 13, 66
rz = near_h(np.array([RX]), np.array([RY]))[0]
rs = slab('runestone', (RX, RY, rz + 2.6), (1.3, 0.75, 3.6), 50); layer('gate').objects.unlink(rs); layer('near').objects.link(rs)
runes('ᚲ\nᛖ\nᚾ', (RX - 0.3, RY - 0.8, rz + 4.6), 0.8, (math.radians(90), 0, math.radians(-8)), 'near', NIGHT)

# ---------------------------------------------------------------- trees (Midgard only)
def fir_mesh():
    import bmesh
    bm = bmesh.new()
    for k in range(6):  # stacked, drooping tiers
        t = k / 6
        bmesh.ops.create_cone(bm, cap_ends=True, segments=9, radius1=0.42 * (1 - t) + 0.06, radius2=0.0, depth=0.32,
                              matrix=__import__('mathutils').Matrix.Translation((0, 0, 0.16 + t * 0.78)))
    me = bpy.data.meshes.new('fir'); bm.to_mesh(me); bm.free()
    m = terrain_material('needles', 1.5, snow_line=0.3, fog_density=0.0002, rock_tint=(0.18, 0.3, 0.22))
    me.materials.append(m)
    return me

if not NIGHT:
    fm = fir_mesh()
    rt = random.Random(9)
    placed = 0
    while placed < 900:
        x = rt.uniform(-3300, 3300); y = rt.uniform(700, 1900)
        z = mid_h(np.array([x]), np.array([y]))[0]
        if z < -150 or z > 200: continue      # forest only on the lower slopes
        o = bpy.data.objects.new('fir', fm); s = rt.uniform(22, 42)
        o.scale = (s * .5, s * .5, s); o.location = (x, y, z - 1); o.rotation_euler = (0, 0, rt.uniform(0, 6.28))
        link(o, 'mid'); placed += 1


# ---------------------------------------------------------------- light and sky
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
wn = world.node_tree; wn.nodes.clear()
wout = wn.nodes.new('ShaderNodeOutputWorld'); bg = wn.nodes.new('ShaderNodeBackground')
wn.links.new(bg.outputs[0], wout.inputs[0])
if NIGHT:
    bg.inputs['Color'].default_value = (0.004, 0.006, 0.014, 1); bg.inputs['Strength'].default_value = 1.0
    moon = bpy.data.lights.new('moon', 'SUN'); moon.energy = 0.38; moon.color = (0.62, 0.72, 1.0); moon.angle = math.radians(0.6)
    mo = bpy.data.objects.new('moon', moon); mo.rotation_euler = (math.radians(72), 0, math.radians(-115)); sc.collection.objects.link(mo)
    # the fire aurora: a huge warm panel of light high above the far range, facing the camera
    aur = bpy.data.lights.new('aurora', 'AREA'); aur.shape = 'RECTANGLE'; aur.size = 14000; aur.size_y = 1400
    aur.energy = 3e8; aur.color = (1.0, 0.42, 0.14)
    ao = bpy.data.objects.new('aurora', aur); ao.location = (0, 12500, 2600); ao.rotation_euler = (math.radians(-80), 0, 0)
    sc.collection.objects.link(ao)
    # light linking: the aurora lights only the mountains, never the snow at our feet
    recv = bpy.data.collections.new('aurora_receivers')
    for lname in ('far', 'mid'):
        for o in layer(lname).objects: recv.objects.link(o)
    ao.light_linking.receiver_collection = recv
    # the fire inside the gate lights the stones from within
    gl = bpy.data.lights.new('gatefire', 'POINT'); gl.energy = 4000; gl.color = (1.0, 0.45, 0.15); gl.shadow_soft_size = 3
    go = bpy.data.objects.new('gatefire', gl); go.location = (GX, GY + 3, gz + 7); sc.collection.objects.link(go)
    sc.view_settings.exposure = 1.0
else:
    sky = wn.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(14); sky.sun_rotation = math.radians(-35); sky.sun_disc = False
    sky.altitude = 1500; sky.air_density = 1.4; sky.aerosol_density = 0.25
    wn.links.new(sky.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.3
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 7.0; sun.color = (1.0, 0.9, 0.78); sun.angle = math.radians(0.55)
    so = bpy.data.objects.new('sun', sun); so.rotation_euler = (math.radians(76), 0, math.radians(-80)); sc.collection.objects.link(so)
    sc.view_settings.exposure = -1.5

# ---------------------------------------------------------------- render
def render(path, visible):
    for n, c in layers.items(): c.hide_render = n not in visible
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

if MODE == 'preview':
    sc.render.image_settings.file_format = 'PNG'
    render(os.path.join(OUT, 'preview.png'), set(layers))
else:
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.quality = 84
    order = (['sky'] if not NIGHT else []) + ['far', 'mid', 'gate', 'near']
    for name in order:
        if ONLY and name not in ONLY: continue
        if name == 'sky':
            sc.render.film_transparent = False
            render(os.path.join(OUT, 'sky.webp'), set())
            sc.render.film_transparent = True
        else:
            render(os.path.join(OUT, f'{name}.webp'), {name})
print('DONE', CONCEPT, MODE)
