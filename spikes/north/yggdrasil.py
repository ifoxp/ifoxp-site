# The intro: a flight through a hollow root of Yggdrasil. The walls are woven
# from twisting roots; golden sap-light leaks through the gaps; runes and motes
# drift past; the tunnel ends in white light, which the page dissolves into the
# snowy Midgard hero.
#
#   blender -b -P yggdrasil.py -- still <frame> [...]   # small preview frames
#   blender -b -P yggdrasil.py -- frames                # every frame as PNG
#   blender -b -P yggdrasil.py -- encode                # PNG frames -> intro.mp4 (H.264)
import bpy, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['still', '60']
MODE = args[0]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'yggdrasil')
os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)
FPS, FRAMES, SIZE = 30, 120, 1080
rng = random.Random(3)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = FRAMES

if MODE == 'encode':
    # stitch the frames with the sequencer into one small H.264 file
    sc.sequence_editor_create()
    files = sorted(f for f in os.listdir(os.path.join(OUT, 'frames')) if f.endswith('.png'))
    strip = sc.sequence_editor.strips.new_image('f', os.path.join(OUT, 'frames', files[0]), 1, 1) if hasattr(sc.sequence_editor, 'strips') \
        else sc.sequence_editor.sequences.new_image('f', os.path.join(OUT, 'frames', files[0]), 1, 1)
    for f in files[1:]: strip.elements.append(f)
    sc.frame_end = len(files)
    r = sc.render; r.resolution_x = r.resolution_y = SIZE; r.resolution_percentage = 100
    r.image_settings.media_type = 'VIDEO'
    r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'
    r.ffmpeg.constant_rate_factor = 'MEDIUM'; r.ffmpeg.ffmpeg_preset = 'BEST'; r.ffmpeg.gopsize = 15
    r.ffmpeg.audio_codec = 'NONE'
    r.filepath = os.path.join(OUT, 'intro.mp4')
    bpy.ops.render.render(animation=True)
    print('DONE encode'); sys.exit(0)

sc.render.engine = 'CYCLES'; use_gpu(sc); sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.view_settings.view_transform = 'AgX'
for look in ('AgX - Punchy', 'Punchy', 'AgX - Medium High Contrast'):
    try: sc.view_settings.look = look; break
    except TypeError: pass
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.6
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.002, 0.0015, 0.001, 1)

# ---------------------------------------------------------------- the path through the root
LEN = 150.0
def centre(t):
    """Centre line of the tunnel at t in 0..1: a slow S-curve that also rises."""
    return np.array([math.sin(t * 2.4) * 9, t * LEN, math.sin(t * 3.1 + 1) * 4 + t * 6])

def frame_at(t, d=1e-3):
    p = centre(t); f = centre(min(1, t + d)) - centre(max(0, t - d)); f /= np.linalg.norm(f)
    up = np.array([0, 0, 1.0]); side = np.cross(f, up); side /= np.linalg.norm(side); up = np.cross(side, f)
    return p, f, side, up

R = 6.0
barkm = snowy_material('bark', 'bark_brown_02', 1.0, 9, (0, 0, 0), 0, tint=(.55, .42, .32), saturation=.8, value=.55)

def tube(points, radii, name, mat, res=8):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 3; cu.resolution_u = res
    sp = cu.splines.new('NURBS'); sp.points.add(len(points) - 1)
    for p, c, r in zip(sp.points, points, radii): p.co = (*c, 1); p.radius = r
    sp.use_endpoint_u = True; sp.order_u = 4
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o)
    return o

# the woven wall: roots spiralling round the centre line, crossing each other
N = 52
ts = np.linspace(-.05, 1.08, 90)
for k in range(N):
    ph = k / N * 2 * math.pi; twist = rng.choice([-1, 1]) * rng.uniform(1.2, 2.6); wob = rng.uniform(.3, 1.1)
    pts, rr = [], []
    base_r = rng.uniform(.8, 1.6)
    for t in ts:
        p, f, side, up = frame_at(min(max(t, 0), 1))
        p = p + f * (t - min(max(t, 0), 1)) * LEN
        a = ph + t * twist * 2 * math.pi
        rad = R + math.sin(t * 17 + k) * wob + rng.uniform(-.15, .15)
        pts.append(tuple(p + (side * math.cos(a) + up * math.sin(a)) * rad))
        rr.append(base_r * (0.75 + 0.35 * math.sin(t * 11 + k * 1.7)))
    tube(pts, rr, f'root{k}', barkm)

# behind the wall: a sleeve of golden sap-light that leaks through every gap
sap = bpy.data.materials.new('sap'); sap.use_nodes = True
nt = sap.node_tree; nt.nodes.clear(); L = nt.links.new
out = node(nt, 'ShaderNodeOutputMaterial'); em = node(nt, 'ShaderNodeEmission')
tc = node(nt, 'ShaderNodeTexCoord'); nz = node(nt, 'ShaderNodeTexNoise', Scale=0.35, Detail=6.0); L(tc.outputs['Object'], nz.inputs['Vector'])
ramp = node(nt, 'ShaderNodeValToRGB'); L(nz.outputs['Fac'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].position = .35; ramp.color_ramp.elements[0].color = (.9, .35, .06, 1)
ramp.color_ramp.elements[1].position = .7; ramp.color_ramp.elements[1].color = (1, .86, .5, 1)
L(ramp.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = 2.0
L(em.outputs[0], out.inputs['Surface'])
sleeve = [tuple(centre(t)) for t in np.linspace(0, 1, 40)]
tube(sleeve, [R + 2.2] * 40, 'sap', sap, res=6)

# runes glowing on the inside of the wall, and motes of light drifting in the air
runem = simple_material('rune', (1, .7, .3), .5, (1, .55, .18), 18)
font = bpy.data.fonts.load(os.path.join(TEX, 'runic.ttf'))
GLYPHS = 'ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ'
for i in range(70):
    t = rng.uniform(.03, .92); a = rng.uniform(0, 2 * math.pi)
    p, f, side, up = frame_at(t); n = side * math.cos(a) + up * math.sin(a)
    cu = bpy.data.curves.new('g', 'FONT'); cu.body = rng.choice(GLYPHS); cu.font = font; cu.size = rng.uniform(.9, 1.8); cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.materials.append(runem)
    o = bpy.data.objects.new('g', cu); sc.collection.objects.link(o)
    pos = Vector(p + n * (R - 1.9)); o.location = pos
    o.rotation_euler = Vector(-n).to_track_quat('Z', 'Y').to_euler()   # the glyph faces the centre line
mote = simple_material('mote', (1, .7, .35), .5, (1, .62, .28), 25)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.025)
ball = bpy.context.active_object; ball.data.materials.append(mote); sc.collection.objects.unlink(ball)
for i in range(700):
    t = rng.uniform(0, 1); p, f, side, up = frame_at(t); a = rng.uniform(0, 6.28); r = math.sqrt(rng.uniform(0, 1)) * (R - 1.5)
    o = bpy.data.objects.new('m', ball.data); o.location = tuple(p + (side * math.cos(a) + up * math.sin(a)) * r)
    s = rng.uniform(.5, 2.2); o.scale = (s, s, s); sc.collection.objects.link(o)

# the way out: white light at the end of the root
endm = simple_material('end', (1, 1, 1), .5, (1, .97, .92), 140)
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=R + 3, fill_type='NGON')
gate = bpy.context.active_object; gate.data.materials.append(endm)
p, f, side, up = frame_at(1.0); gate.location = tuple(p + f * 4); gate.rotation_euler = Vector(-f).to_track_quat('Z', 'Y').to_euler()
fill = bpy.data.lights.new('end', 'POINT'); fill.energy = 1.5e5; fill.color = (1, .95, .85); fill.shadow_soft_size = 4
fo = bpy.data.objects.new('endlight', fill); fo.location = tuple(p + f * 2); sc.collection.objects.link(fo)

# warm lamps hidden in the weave model the roots with rim light
for i in range(9):
    t = (i + .5) / 9; p, f, side, up = frame_at(t); a = rng.uniform(0, 6.28)
    lt = bpy.data.lights.new('lamp', 'POINT'); lt.energy = 8000; lt.color = (1, .55, .2); lt.shadow_soft_size = 1.5
    lo = bpy.data.objects.new('lamp', lt); lo.location = tuple(p + (side * math.cos(a) + up * math.sin(a)) * (R - .8)); sc.collection.objects.link(lo)

# ---------------------------------------------------------------- the camera: accelerating, with a slow roll
cd = bpy.data.cameras.new('cam'); cd.lens = 18; cd.clip_end = 1000
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
for fr in range(1, FRAMES + 1):
    u = (fr - 1) / (FRAMES - 1)
    t = 0.02 + 0.98 * (u ** 1.7)              # slow start, then a rush into the light
    p, f, side, up = frame_at(min(t, .999))
    roll = math.sin(u * 2.2) * .35
    upv = up * math.cos(roll) + side * math.sin(roll)
    m = Matrix((side * math.cos(roll) - up * math.sin(roll), upv, -f)).transposed()
    cam.matrix_world = Matrix.Translation(Vector(p)) @ m.to_4x4()
    cam.keyframe_insert('location', frame=fr); cam.keyframe_insert('rotation_euler', frame=fr)

sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.render.image_settings.file_format = 'PNG'
if MODE == 'still':
    sc.render.resolution_percentage = 50; sc.cycles.samples = 16
    for fr in args[1:]:
        sc.frame_set(int(fr)); sc.render.filepath = os.path.join(OUT, f'still_{int(fr):03d}.png')
        bpy.ops.render.render(write_still=True)
else:
    sc.cycles.samples = 48
    sc.render.filepath = os.path.join(OUT, 'frames', 'f_')
    sc.render.use_overwrite = False; sc.render.use_placeholder = True   # resumable
    bpy.ops.render.render(animation=True)
print('DONE', MODE)
