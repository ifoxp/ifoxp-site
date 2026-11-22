# The Ford: our own Midgard location in the spirit of God of War. A forest river
# at the first frost of Fimbulwinter, steaming between its banks; a stone bridge
# with carved posts and braziers; an arch of Yggdrasil's roots on the near bank;
# a lone cabin among golden larches; a colossal door carved into the cliff and
# giant chains slung across the gorge; layered fog lit by a low sun.
#
#   blender -b -P ford.py -- <wide|tall> <preview|final> [layer ...]
import bpy, sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['wide', 'preview']
CAM, MODE, ONLY = args[0], args[1], args[2:]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'ford', CAM)
os.makedirs(OUT, exist_ok=True)
FOG = (0.62, 0.68, 0.74)
rng = random.Random(7)
final = MODE == 'final'

# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; use_gpu(sc); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.cycles.volume_step_rate = 3 if not final else 1.5
sc.view_settings.view_transform = 'AgX'
for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
    try: sc.view_settings.look = look; break
    except TypeError: pass
SIZES = {'wide': ((3200, 1440), (960, 432)), 'tall': ((1260, 2240), (360, 640))}
(fw, fh), (pw, ph) = SIZES[CAM]
sc.render.resolution_x, sc.render.resolution_y = (fw, fh) if final else (pw, ph)
sc.cycles.samples = 256 if final else 40
sc.render.film_transparent = final

cam_data = bpy.data.cameras.new('cam'); cam_data.clip_end = 40000
cam = bpy.data.objects.new('cam', cam_data); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -40, 7)
if CAM == 'wide':
    cam_data.lens = 26; cam.rotation_euler = (math.radians(91), 0, math.radians(-5))
else:
    cam_data.lens = 22; cam.rotation_euler = (math.radians(86), 0, math.radians(-12))

layers = {}
def put(obj, lname):
    if lname not in layers:
        c = bpy.data.collections.new(lname); sc.collection.children.link(c); layers[lname] = c
    layers[lname].objects.link(obj)
    return obj

# ---------------------------------------------------------------- the river and the land
def xr(y):            # the river's centre line: from the gorge it swings right, then comes past us on the left
    return -30 + 80 * np.sin((y - 60) / 300)
def half_w(y):
    return 14 + 0.01 * np.maximum(y, 0)
def floor_z(y):
    return 0.012 * y

def land_h(x, y):
    d = np.abs(x - xr(y))
    bank = smooth(half_w(y), half_w(y) + 22, d)
    z = floor_z(y) - 3.6 * (1 - bank)
    z += 0.00035 * np.maximum(d - 45, 0) ** 2 * smooth(45, 160, d) * .6          # slopes rise away from the water
    cliff = smooth(230, 330, d + fbm(x / 120, y / 120, 3, 5) * 80)                 # the gorge walls
    z += cliff * (180 + ridged(x / 160, y / 160, 6, 9) * 160)
    z += bank * (fbm(x / 45, y / 45, 4, 3) * 5 + fbm(x / 9, y / 9, 3, 4) * .8)
    z += smooth(-80, -300, y) * (95 + fbm(x / 80, y / 80, 3, 6) * 30)             # the ridge behind us (the intro flies over it)
    return z

def far_raw(x, y):
    wx = x / 2600 + fbm(x / 3000, y / 3000, 4, 7) * 1.4
    wy = y / 2600 + fbm(x / 3000 + 9, y / 3000, 4, 8) * 1.4
    r = ridged(wx, wy, 9, 11)
    return -100 + (r ** 1.5) * 2600 * smooth(2000, 6000, y)
def far_h(x, y):
    d = 45.0
    return (far_raw(x, y) * 2 + far_raw(x + d, y) + far_raw(x - d, y) + far_raw(x, y + d) + far_raw(x, y - d)) / 6

def land_material(name, fog_density):
    """Forest floor on the flats, rock on the steep, snow lying in patches over both."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); co = coords(nt, 5)
    ground = textured_bsdf(nt, co, 'forest_ground_04', saturation=.8, value=.8)
    rockc = coords(nt, 30); rock = textured_bsdf(nt, rockc, 'cliff_side', tint=(.72, .74, .76), saturation=.25, value=.8)
    steep = snow_cover(nt, co, .78, .08)                       # 1 on the flats, 0 on cliffs
    base = node(nt, 'ShaderNodeMixShader'); L(steep, base.inputs[0]); L(rock.outputs[0], base.inputs[1]); L(ground.outputs[0], base.inputs[2])
    snow = snow_bsdf(nt, co)
    flat = snow_cover(nt, co, .62, .1)
    patches = node(nt, 'ShaderNodeTexNoise', Scale=.4, Detail=8.0, Roughness=.7); tc = node(nt, 'ShaderNodeTexCoord'); L(tc.outputs['Object'], patches.inputs['Vector'])
    pr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); pr.inputs['From Min'].default_value = .3; pr.inputs['From Max'].default_value = .4
    L(patches.outputs['Fac'], pr.inputs['Value'])
    cover = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(flat, cover.inputs[0]); L(pr.outputs['Result'], cover.inputs[1])
    top = node(nt, 'ShaderNodeMixShader'); L(cover.outputs[0], top.inputs[0]); L(base.outputs[0], top.inputs[1]); L(snow.outputs[0], top.inputs[2])
    L(fog_mix(nt, top.outputs[0], FOG, fog_density), out.inputs['Surface'])
    return m

near_land = land_material('near_land', .0)
mid_land = land_material('mid_land', .00008)
put(grid('land_near', -700, 700, -700, 175, 620, land_h, near_land), 'near')
put(grid('land_mid', -900, 900, 165, 1700, 760, land_h, mid_land), 'mid')
put(grid('far', -11000, 11000, 1600, 9000, 640, far_h, snowy_material('far', 'cliff_side', 400, 0.7, FOG, 0.00012)), 'far')

# the water: a strip along the river, with ice creeping in from the banks
def water_material():
    m = bpy.data.materials.new('water'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); co = coords(nt, 30)
    w = node(nt, 'ShaderNodeBsdfPrincipled'); w.inputs['Base Color'].default_value = (.015, .035, .04, 1); w.inputs['Roughness'].default_value = .04
    rip = node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=4.0); L(co, rip.inputs['Vector'])
    b = node(nt, 'ShaderNodeBump', Strength=.12); L(rip.outputs['Fac'], b.inputs['Height']); L(b.outputs['Normal'], w.inputs['Normal'])
    ice = node(nt, 'ShaderNodeBsdfPrincipled'); ice.inputs['Base Color'].default_value = (.7, .8, .86, 1); ice.inputs['Roughness'].default_value = .25
    cr = node(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', Scale=2.0); L(co, cr.inputs['Vector'])
    ib = node(nt, 'ShaderNodeBump', Strength=.3); L(cr.outputs['Distance'], ib.inputs['Height']); L(ib.outputs['Normal'], ice.inputs['Normal'])
    edge = node(nt, 'ShaderNodeAttribute', attribute_name='edge')
    jag = node(nt, 'ShaderNodeTexNoise', Scale=1.5, Detail=8.0); L(co, jag.inputs['Vector'])
    s = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(jag.outputs['Fac'], s.inputs[0]); s.inputs[1].default_value = .5; L(edge.outputs['Fac'], s.inputs[2])
    mr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); mr.inputs['From Min'].default_value = .95; mr.inputs['From Max'].default_value = 1.02
    L(s.outputs[0], mr.inputs['Value'])
    mx = node(nt, 'ShaderNodeMixShader'); L(mr.outputs['Result'], mx.inputs[0]); L(w.outputs[0], mx.inputs[1]); L(ice.outputs[0], mx.inputs[2])
    L(fog_mix(nt, mx.outputs[0], FOG, .00006), out.inputs['Surface'])
    return m

def river(name, y0, y1, lname, mat):
    ny, nx = 260, 12
    ys = np.linspace(y0, y1, ny); us = np.linspace(-1, 1, nx)
    verts, faces, edge = [], [], []
    for y in ys:
        for u in us:
            verts.append((float(xr(y) + u * (half_w(y) + 6)), float(y), float(floor_z(y) - 1.9))); edge.append(abs(u))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i; faces.append((a, a + 1, a + nx + 1, a + nx))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    at_ = me.attributes.new('edge', 'FLOAT', 'POINT'); at_.data.foreach_set('value', np.array(edge, dtype=np.float32))
    me.materials.append(mat)
    return put(bpy.data.objects.new(name, me), lname)

wm = water_material()
river('river_near', -120, 175, 'near', wm); river('river_mid', 165, 1700, 'mid', wm)

# ---------------------------------------------------------------- carving: a knotwork height map, made here
def knotwork_image(w=256, h=1024, name='knot'):
    """Two ribbons weaving over and under each other inside a border, Urnes-like."""
    x = np.linspace(0, 1, w)[None, :].repeat(h, 0); y = np.linspace(0, 8 * math.pi, h)[:, None].repeat(w, 1)
    f1 = .5 + .32 * np.sin(y); f2 = .5 - .32 * np.sin(y)
    r = .085
    m1 = np.clip(1 - np.abs(x - f1) / r, 0, 1) ** .5; m2 = np.clip(1 - np.abs(x - f2) / r, 0, 1) ** .5
    over = np.cos(y)                                     # which ribbon is on top alternates at each crossing
    h1 = m1 * (.75 + .25 * over); h2 = m2 * (.75 - .25 * over)
    hgt = np.maximum(h1, h2)
    border = ((x < .06) | (x > .94)).astype(float) * .9
    hgt = np.maximum(hgt, border)
    px = np.zeros((h, w, 4), dtype=np.float32); px[..., 0] = px[..., 1] = px[..., 2] = hgt; px[..., 3] = 1
    im = bpy.data.images.new(name, w, h, float_buffer=True); im.pixels.foreach_set(px.ravel()); im.colorspace_settings.name = 'Non-Color'
    return im

KNOT = knotwork_image()

def carved_material(name, tex, tint, saturation, value, knot_scale):
    """Wood or stone with a knotwork band cut into it (bump plus dark grooves)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); co = coords(nt, 1.2)
    b = textured_bsdf(nt, co, tex, tint, saturation, value)
    tc = node(nt, 'ShaderNodeTexCoord'); sepo = node(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sepo.inputs['Vector'])
    u = node(nt, 'ShaderNodeMath', operation='ADD'); L(sepo.outputs['X'], u.inputs[0]); L(sepo.outputs['Y'], u.inputs[1])
    comb = node(nt, 'ShaderNodeCombineXYZ'); L(u.outputs[0], comb.inputs['X']); L(sepo.outputs['Z'], comb.inputs['Y'])
    mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / knot_scale, 1 / (knot_scale * 4), 1); L(comb.outputs['Vector'], mp.inputs['Vector'])
    kt = nt.nodes.new('ShaderNodeTexImage'); kt.image = KNOT; kt.extension = 'REPEAT'; L(mp.outputs['Vector'], kt.inputs['Vector'])
    bump = node(nt, 'ShaderNodeBump', Strength=1.0, Distance=.04); L(kt.outputs['Color'], bump.inputs['Height'])
    # keep the texture's own normal detail under the carving
    L(b.inputs['Normal'].links[0].from_socket, bump.inputs['Normal']) if b.inputs['Normal'].links else None
    L(bump.outputs['Normal'], b.inputs['Normal'])
    dark = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); cin = [s for s in dark.inputs if s.type == 'RGBA']
    L(b.inputs['Base Color'].links[0].from_socket, cin[0])
    gr = node(nt, 'ShaderNodeMapRange'); gr.inputs['To Min'].default_value = .35; L(kt.outputs['Color'], gr.inputs['Value'])
    gcol = node(nt, 'ShaderNodeCombineColor'); L(gr.outputs['Result'], gcol.inputs[0]); L(gr.outputs['Result'], gcol.inputs[1]); L(gr.outputs['Result'], gcol.inputs[2])
    L(gcol.outputs[0], cin[1]); dark.inputs['Factor'].default_value = 1
    L([s for s in dark.outputs if s.type == 'RGBA'][0], b.inputs['Base Color'])
    snow = snow_bsdf(nt, co)
    mx = node(nt, 'ShaderNodeMixShader'); L(snow_cover(nt, co, .8), mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(snow.outputs[0], mx.inputs[2])
    L(fog_mix(nt, mx.outputs[0], FOG, .00008), out.inputs['Surface'])
    return m

wood_carved = carved_material('wood_carved', 'pine_bark', (.42, .3, .22), .5, .55, .55)
stone_carved = carved_material('stone_carved', 'cliff_side', (.7, .72, .75), .2, .75, 1.2)
stone = snowy_material('stone', 'cliff_side', 2.5, .74, FOG, .00008, tint=(.66, .68, .72))

def block(size, loc, mat, lname, rot=(0, 0, 0), rough=.06, seed=0):
    """A hewn block: a finely cut cube with a little noise in its faces."""
    import bmesh
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = unlink_all(bpy.context.active_object)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True); bm.to_mesh(o.data); bm.free()
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    co *= np.array(size)[None, :]
    n = fbm(co[:, 0] * 2 + seed, co[:, 1] * 2 + co[:, 2] * 1.7, 4, seed) - .5
    co += np.sign(co) * n[:, None] * rough
    me.vertices.foreach_set('co', co.ravel()); me.update(); me.materials.append(mat)
    o.location = loc; o.rotation_euler = rot
    return put(o, lname)

def fire(loc, lname, size=1.3, power=2500):
    fm = simple_material('flame', (1, .5, .15), .5, (1, .45, .12), 60)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.45 * size)
    f = unlink_all(bpy.context.active_object); f.scale = (1, 1, 1.8); f.location = loc; f.data.materials.append(fm); put(f, lname)
    lt = bpy.data.lights.new('fire', 'POINT'); lt.energy = power; lt.color = (1, .55, .22); lt.shadow_soft_size = .6
    lo = bpy.data.objects.new('fire', lt); lo.location = (loc[0], loc[1], loc[2] + .6); put(lo, lname)

def carved_post(x, y, height, lname, brazier=False, w=.65):
    z = at(land_h, x, y)
    block((w, w, height / 2), (x, y, z + height / 2 - .3), wood_carved, lname, (0, 0, rng.uniform(-.2, .2)), rough=.015, seed=int(x))
    block((w * 1.35, w * 1.35, .25), (x, y, z + height - .1), wood_carved, lname, rough=.02)      # a cap
    if brazier:
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=w * 1.1, depth=.5)
        bowl = unlink_all(bpy.context.active_object); bowl.location = (x, y, z + height + .35)
        bowl.data.materials.append(simple_material('iron', (.05, .045, .04), .6)); put(bowl, lname)
        fire((x, y, z + height + .9), lname)
        return Vector((x, y, z + height + 1.1))

# ---------------------------------------------------------------- the bridge
BY = 150; bx = float(xr(BY)); bz = float(floor_z(BY))
span = 2 * float(half_w(BY)) + 22
def bridge():
    pts = []
    n = 15
    for i in range(n):
        t = i / (n - 1); x = bx - span / 2 + t * span
        z = bz + 2.2 + math.sin(t * math.pi) * 8.5
        a = math.atan2(math.cos(t * math.pi) * 8.5 * math.pi, span)
        block((span / n / 2 * 1.04, 3.2, .9), (x, BY, z), stone, 'mid', (0, -a, 0), seed=i)
        block((span / n / 2 * 1.04, .35, .55), (x, BY - 3.2, z + 1.2), stone, 'mid', (0, -a, 0), seed=i + 40)     # parapets
        block((span / n / 2 * 1.04, .35, .55), (x, BY + 3.2, z + 1.2), stone, 'mid', (0, -a, 0), seed=i + 80)
    for s in (-1, 1):   # abutments sunk into the banks
        block((5, 4.2, 4), (bx + s * (span / 2 + 3), BY, bz + .5), stone, 'mid', seed=s + 5)
    lights = []
    for s in (-1, 1):
        for side in (-1, 1):
            lights.append(carved_post(bx + s * (span / 2 + 1.5), BY + side * 3.6, 5.5, 'mid', brazier=(side == -1)))
    return [l for l in lights if l]
braziers = bridge()

# ---------------------------------------------------------------- the colossus: a door carved into the cliff, and chains across the gorge
GX, GY = 150, 1450                       # at the head of the gorge, facing down it towards us
gz = at(land_h, GX, GY - 60)
def great_door():
    H, W = 150, 80
    for s_ in (-1, 1):
        block((W / 2 * .3, 14, H / 2), (GX + s_ * (W / 2 + 12), GY, gz + H / 2 - 10), stone_carved, 'mid', seed=s_ + 200, rough=.6)
    block((W / 2 + 34, 16, 13), (GX, GY, gz + H + 2), stone_carved, 'mid', seed=210, rough=.6)
    block((W / 2, 3, H / 2), (GX, GY + 8, gz + H / 2 - 10), simple_material('void', (.01, .01, .012), .9), 'mid')
    for k in range(6):
        block((W / 2 + 14 - k * 2, 5 + k * 1.5, 1.8), (GX, GY - 20 - k * 6, gz - 10 + (6 - k) * 1.8), stone, 'mid', seed=220 + k, rough=.3)
    # two colossal guardians: great carved stones flanking the door
    for s_ in (-1, 1):
        block((10, 10, 45), (GX + s_ * (W / 2 + 40), GY - 30, gz + 35), stone_carved, 'mid', (0, 0, s_ * .2), seed=230 + s_, rough=.9)
great_door()

def chain(p0, p1, sag, link_r=5.5, lname='mid'):
    iron = simple_material('chain', (.08, .07, .065), .45)
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = np.linalg.norm(p1 - p0); n = int(L / (link_r * 1.6))
    bpy.ops.mesh.primitive_torus_add(major_radius=link_r, minor_radius=link_r * .26, major_segments=20, minor_segments=8)
    proto = unlink_all(bpy.context.active_object); proto.data.materials.append(iron); proto.scale = (1, .55, 1)
    for i in range(n):
        t = i / (n - 1); p = p0 + (p1 - p0) * t; p[2] -= sag * 4 * t * (1 - t)
        q = p0 + (p1 - p0) * min(1, t + 1e-3); q[2] -= sag * 4 * min(1, t + 1e-3) * (1 - min(1, t + 1e-3))
        d = Vector(q - p).normalized()
        o = bpy.data.objects.new('link', proto.data); o.scale = proto.scale
        rot = d.to_track_quat('X', 'Z').to_matrix().to_4x4() @ Matrix.Rotation(math.pi / 2 * (i % 2), 4, 'X')
        o.matrix_world = Matrix.Translation(Vector(p)) @ rot @ Matrix.Diagonal((1, .55, 1, 1))
        put(o, lname)
cy = 1100
chain((float(xr(cy)) - 300, cy, at(land_h, float(xr(cy)) - 300, cy) + 40), (float(xr(cy)) + 300, cy + 40, at(land_h, float(xr(cy)) + 300, cy + 40) + 60), 70)
chain((float(xr(cy)) - 290, cy + 70, at(land_h, float(xr(cy)) - 290, cy + 70) + 90), (float(xr(cy)) + 260, cy + 20, at(land_h, float(xr(cy)) + 260, cy + 20) + 30), 55, link_r=2.6)

# ---------------------------------------------------------------- the lone cabin
def cabin(cx, cy_, rot, lname):
    cz = at(land_h, cx, cy_)
    logm = snowy_material('logs', 'pine_bark', 1.2, .85, FOG, .00008, tint=(.55, .42, .32), saturation=.6, value=.7)
    snowm = snowy_material('roof_snow', 'cliff_side', 2, -2, FOG, .00008)
    stonem = snowy_material('chimney', 'cliff_side', 1, .8, FOG, .00008, tint=(.7, .7, .72))
    parts = []
    def cyl(length, r, loc, axis):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=length)
        o = unlink_all(bpy.context.active_object); o.rotation_euler = (0, math.radians(90), 0) if axis == 'x' else (math.radians(90), 0, 0)
        o.location = loc; o.data.materials.append(logm); parts.append(o)
    def box(size, loc, mat, rx=0):
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = unlink_all(bpy.context.active_object); o.scale = size; o.location = loc; o.rotation_euler = (rx, 0, 0); o.data.materials.append(mat); parts.append(o)
    W2, D2, R = 3.6, 2.6, .2
    for i in range(9):
        z = R + i * 2 * R * .9; off = R if i % 2 else 0
        cyl(2 * W2 + .8, R, (0, -D2, z + off), 'x'); cyl(2 * W2 + .8, R, (0, D2, z + off), 'x')
        cyl(2 * D2 + .8, R, (-W2, 0, z + R - off), 'y'); cyl(2 * D2 + .8, R, (W2, 0, z + R - off), 'y')
    top = R + 9 * 2 * R * .9
    for j in range(5):
        ln = 2 * D2 * (1 - (j + 1) / 6) + .4
        for sx in (-W2, W2): cyl(ln, R, (sx, 0, top + j * 2 * R * .9), 'y')
    a = math.radians(33); half = D2 + .5; Lr = half / math.cos(a); ridge = top + half * math.tan(a)
    for s in (-1, 1):
        box((2 * W2 + 1.4, Lr, .25), (0, s * half / 2, ridge - (half / 2) * math.tan(a)), logm, -s * a)
        box((2 * W2 + 1.5, Lr + .1, .35), (0, s * half / 2, ridge - (half / 2) * math.tan(a) + .3), snowm, -s * a)
    box((.9, .9, 3.2), (W2 - 1.2, 1.0, ridge - .2), stonem)
    box((1.0, .1, 2.0), (-1.2, -D2 - R, 1.0), simple_material('door', (.08, .06, .05), .8))
    box((.8, .1, .6), (1.4, -D2 - R, 1.6), simple_material('window', (.9, .6, .3), .4, (1, .6, .28), 28))
    M = Matrix.Translation((cx, cy_, cz)) @ Matrix.Rotation(rot, 4, 'Z')
    for o in parts: o.matrix_world = M @ o.matrix_world; put(o, lname)
    return M @ Vector((W2 - 1.2, 1.0, ridge + 1.4))
CABIN = (float(xr(420)) + 75, 420)
chimney_top = cabin(*CABIN, math.radians(-25), 'mid')

# ---------------------------------------------------------------- trees: dark firs and golden larches
firs = append_objects('fir_tree_01', ['fir_tree_01_a_LOD2', 'fir_tree_01_b_LOD2', 'fir_tree_01_a_LOD1', 'fir_tree_01_b_LOD1'])
rocks = append_objects('rock_moss_set_01', [f'rock_moss_set_01_rock0{i}' for i in range(1, 7)])
for o in firs.values(): snow_on_materials(o, .3)
for o in rocks.values(): snow_on_materials(o, .55, .8)

def larch_of(mesh):
    """The same tree turned golden: a larch in autumn (its needles yellow before they fall)."""
    me = mesh.copy()
    for i, m in enumerate(me.materials):
        if m and 'twig' in m.name:
            g = m.copy(); nt = g.node_tree; L = nt.links.new
            p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            src = p.inputs['Base Color'].links[0].from_socket
            mix = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='COLOR'); mix.inputs['Factor'].default_value = .92
            cin = [s for s in mix.inputs if s.type == 'RGBA']; L(src, cin[0]); cin[1].default_value = (1.0, .55, .08, 1)
            br = node(nt, 'ShaderNodeHueSaturation'); br.inputs['Value'].default_value = 1.5
            L([s for s in mix.outputs if s.type == 'RGBA'][0], br.inputs['Color']); L(br.outputs['Color'], p.inputs['Base Color'])
            me.materials[i] = g
    return me
far_firs = [firs['fir_tree_01_a_LOD2'].data, firs['fir_tree_01_b_LOD2'].data]
far_larch = [larch_of(m) for m in far_firs]
near_firs = [firs['fir_tree_01_a_LOD1'].data, firs['fir_tree_01_b_LOD1'].data]
near_larch = [larch_of(m) for m in near_firs]

def plant(mesh, x, y, z, s, lname, sink=.5):
    o = bpy.data.objects.new('tree', mesh); o.scale = (s, s, s * rng.uniform(.9, 1.15))
    o.location = (x, y, z - sink); o.rotation_euler = (0, 0, rng.uniform(0, 6.28))
    return put(o, lname)

nr = np.random.default_rng(13)
cx_ = nr.uniform(-650, 650, 60000); cy_ = nr.uniform(-20, 1650, 60000)
cz_ = land_h(cx_, cy_); dd = np.abs(cx_ - xr(cy_))
stands = fbm(cx_ / 140, cy_ / 140, 4, 71)
near_cabin = np.hypot(cx_ - CABIN[0], cy_ - CABIN[1])
ok = (dd > half_w(cy_) + 10) & (dd < 300) & (stands > .44) & (near_cabin > 14) & (np.abs(cy_ - BY) > 12) \
     & ~((cx_ - 40) ** 2 / 40 ** 2 + (cy_ - 95) ** 2 / 40 ** 2 < 1) \
     & ~((cy_ < 175) & (np.abs(cx_ - 15) < 30 + .55 * (cy_ + 40)))        # keep the arch's clearing and our view open
idx = np.flatnonzero(ok)[:7500]
for i in idx:
    x, y, z = cx_[i], cy_[i], cz_[i]
    golden = (dd[i] < 110 and nr.random() < .55) or (near_cabin[i] < 120 and nr.random() < .5) or nr.random() < .12
    near = y < 175
    pool = (near_larch if golden else near_firs) if near else (far_larch if golden else far_firs)
    plant(pool[nr.integers(len(pool))], x, y, z, nr.uniform(.85, 1.6), 'near' if near else 'mid')
print('trees', len(idx))

# mossy boulders along the near banks, half under snow
for i in range(40):
    y = nr.uniform(-25, 150); side = -1 if i % 2 else 1
    x = float(xr(y)) + side * (float(half_w(y)) + nr.uniform(1, 25))
    o = bpy.data.objects.new('rock', rocks[f'rock_moss_set_01_rock0{nr.integers(1, 7)}'].data)
    s = nr.uniform(1.2, 3.5); o.scale = (s, s, s); o.location = (x, y, at(land_h, x, y) - .3 * s); o.rotation_euler = (0, 0, nr.uniform(0, 6.28)); put(o, 'near')

# ---------------------------------------------------------------- the foreground: a carved post at the right edge, a great trunk at the left
fore_fire = carved_post(12.5, -21, 7.5, 'near', brazier=True, w=1.0)
fir_big = firs['fir_tree_01_a_LOD1'].data
plant(fir_big, -19, -8, at(land_h, -19, -8), 2.2, 'near')

# ---------------------------------------------------------------- the arch of Yggdrasil's roots on the near bank
AX, AY = 40, 95
az = at(land_h, AX, AY)
barkm = snowy_material('roots', 'bark_brown_02', 1.4, .5, FOG, .0, tint=(.6, .5, .42), saturation=.7, value=.7)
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
    o = bpy.data.objects[name]; me = o.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    nr_ = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', nr_); nr_ = nr_.reshape(-1, 3)
    co += nr_ * ((fbm(co[:, 0] * 1.3 + co[:, 2] * .4, co[:, 1] * 1.3 + co[:, 2] * .9, 5, 61) - .5) * .8)[:, None]
    me.vertices.foreach_set('co', co.ravel()); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool)); me.materials.clear(); me.materials.append(barkm)
    sc.collection.objects.unlink(o); return o
S = 1.4
main = [(-6.2, 0, -1.5), (-6.5, 0, 4), (-5.6, .3, 8.5), (-3.5, 0, 12), (0, -.3, 13.4), (3.5, 0, 12), (5.8, .3, 8.2), (6.3, 0, 4), (6.0, 0, -1.5)]
main = [(x * S, y * S, z * S) for x, y, z in main]
arch = [root(main, [r * S for r in [1.7, 1.3, 1.05, .95, .9, .95, 1.05, 1.3, 1.7]], 'root_main')]
path, u = resample(main, 44)
for k in range(6):
    ph = k * 1.05; amp = rng.uniform(.9, 1.5) * S; pts = []
    for p, t in zip(path, u):
        rad = np.array([p[0], 0, p[2] - 4 * S]); rad /= (np.linalg.norm(rad) + 1e-6)
        pts.append(p + rad * amp * math.cos(t * 9 + ph) * .8 + np.array([0, amp * math.sin(t * math.pi * rng.uniform(2.6, 3.4) + ph), 0]))
    arch.append(root(pts, [(.42 + .25 * math.sin(t * 7 + k)) * S * (1.3 if t < .08 or t > .92 else 1) for t in u], f'root_{k}'))
for fx in (-6.1 * S, 6.1 * S):
    for j in range(5):
        a = math.radians(rng.uniform(-70, 70)) + (math.pi if fx < 0 else 0); ln = rng.uniform(5, 10)
        d = np.array([math.cos(a), math.sin(a) * .6, 0])
        pts = [np.array([fx, 0, .4]), np.array([fx, 0, .4]) + d * ln * .45 + [0, 0, .3], np.array([fx, 0, -.8]) + d * ln]
        arch.append(root([tuple(p) for p in pts], [.9 * S, .55 * S, .15 * S], f'foot_{fx > 0}_{j}'))
for o in arch:
    o.matrix_world = Matrix.Translation((AX, AY, az)) @ Matrix.Rotation(math.radians(8), 4, 'Z') @ o.matrix_world
    put(o, 'arch')
arch_heart = Vector((AX, AY, az + 6.5 * S))
# runes glowing faintly on the arch
font = bpy.data.fonts.load(os.path.join(TEX, 'runic.ttf'))
cu = bpy.data.curves.new('runes', 'FONT'); cu.body = 'ᚠᛖᚺᚢ ᛁᚠᛟᚲᛊᛈ'; cu.font = font; cu.size = 1.1; cu.align_x = 'CENTER'
cu.materials.append(simple_material('rune', (1, .7, .3), .5, (1, .58, .2), 12))
rn = bpy.data.objects.new('runes', cu); rn.location = (AX, AY - 2.3, az + 17.6); rn.rotation_euler = (math.radians(90), 0, math.radians(8)); put(rn, 'arch')

# ---------------------------------------------------------------- fog: one slab of air per layer, thicker low over the water
def fog_box(name, y0, y1, density, lname, height=40.0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = unlink_all(bpy.context.active_object); o.name = name
    o.scale = (1800, y1 - y0, 420); o.location = (0, (y0 + y1) / 2, 160)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); vol = node(nt, 'ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (.9, .93, .97, 1); vol.inputs['Anisotropy'].default_value = .55
    geo = node(nt, 'ShaderNodeNewGeometry'); sep = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], sep.inputs['Vector'])
    hz = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); hz.inputs[1].default_value = -1 / height; L(sep.outputs['Z'], hz.inputs[0])
    ex = node(nt, 'ShaderNodeMath', operation='EXPONENT'); L(hz.outputs[0], ex.inputs[0])
    nz = node(nt, 'ShaderNodeTexNoise', Scale=.01, Detail=3.0); L(geo.outputs['Position'], nz.inputs['Vector'])
    wisp = node(nt, 'ShaderNodeMapRange'); wisp.inputs['To Min'].default_value = .35; wisp.inputs['To Max'].default_value = 1.4; L(nz.outputs['Fac'], wisp.inputs['Value'])
    d1 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(ex.outputs[0], d1.inputs[0]); L(wisp.outputs['Result'], d1.inputs[1])
    d2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); d2.inputs[1].default_value = density; L(d1.outputs[0], d2.inputs[0])
    L(d2.outputs[0], vol.inputs['Density']); L(vol.outputs[0], out.inputs['Volume'])
    o.data.materials.append(m); put(o, lname)
fog_box('fog_near', -60, 175, .01, 'near', 9)
fog_box('fog_mid', 175, 1700, .0045, 'mid', 60)

# ---------------------------------------------------------------- light: a low sun ahead and to the left, so the fog glows and the rays come at us
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
wn = world.node_tree; wn.nodes.clear()
wout = wn.nodes.new('ShaderNodeOutputWorld'); bg = wn.nodes.new('ShaderNodeBackground'); wn.links.new(bg.outputs[0], wout.inputs[0])
sky = wn.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
sky.sun_elevation = math.radians(18); sky.sun_rotation = math.radians(160); sky.sun_disc = False
sky.altitude = 400; sky.air_density = 1.6; sky.aerosol_density = 2.2
wn.links.new(sky.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = .5
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 6.0; sun.color = (1.0, .82, .6); sun.angle = math.radians(.6)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
sdir = Vector((.1, -.93, -.33)).normalized()     # the light runs down the gorge towards us
so.rotation_euler = sdir.to_track_quat('-Z', 'Y').to_euler()
sc.view_settings.exposure = -.4

# ---------------------------------------------------------------- where things land on screen
bpy.context.view_layer.update()
pts = {}
for k, v in {'arch': arch_heart, 'chimney': chimney_top, **{f'fire{i}': b for i, b in enumerate(braziers)}, 'fire_fore': fore_fire}.items():
    p = world_to_camera_view(sc, cam, v); pts[k] = [round(p.x, 4), round(1 - p.y, 4)]
json.dump(pts, open(os.path.join(OUT, 'points.json'), 'w')); print('POINTS', pts)

def render(path, visible):
    for n, c in layers.items(): c.hide_render = n not in visible
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

if not final:
    sc.render.image_settings.file_format = 'PNG'; render(os.path.join(OUT, 'preview.png'), set(layers))
else:
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.quality = 86
    for name in ['sky', 'far', 'mid', 'arch', 'near']:
        if ONLY and name not in ONLY: continue
        if name == 'sky':
            sc.render.film_transparent = False; render(os.path.join(OUT, 'sky.webp'), set()); sc.render.film_transparent = True
        else:
            render(os.path.join(OUT, f'{name}.webp'), {name})
print('DONE', CAM, MODE)
