# Stage 7, light and grade: opens the built zone (out/blockout/art_scene.blend, made by `ART_SAVE=1 blockout.py -- art`)
# and renders its shots under a light preset, so a light round costs only the renders, never the build.
#
#   blender -b out/blockout/art_scene.blend -P light.py -- [preset] [shot,shot...]   # -> out/light/<preset>_<shot>.png
#   presets: base (the scene as built); gold (low warm sun from the side, cool sky, bloom, teal/gold grade, vignette, DOF)
#   env: SAMPLES (24), HALF=1 (960 x 432 for rounds), SUN_AZ / SUN_EL (degrees: azimuth from +y towards +x, elevation)
import bpy, sys, os, time, math
from mathutils import Vector, Quaternion
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PRESET = ARGS[0] if ARGS else 'base'
ONLY = ARGS[1].split(',') if len(ARGS) > 1 else None
OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'light'); os.makedirs(OUT, exist_ok=True)

sc = bpy.context.scene; cam = sc.camera
def sock(node, name, kind=None):
    """A node's input by name (and socket type, where Blender 5 doubles a name for a float and a colour version)."""
    return next(i for i in node.inputs if i.name == name and (kind is None or i.type == kind))

def grade(sc, bloom=.45, lift=(.965, 1.0, 1.045), gain=(1.06, 1.0, .93), vignette=.28):
    """The film's grade in the compositor (Blender 5: a node group): bloom off the highlights, teal in the shadows and
    gold in the lights (lift / gain), a soft vignette."""
    ng = bpy.data.node_groups.new('grade', 'CompositorNodeTree'); sc.compositing_node_group = ng; sc.render.use_compositing = True
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); N = ng.nodes.new; L = ng.links.new
    rl = N('CompositorNodeRLayers'); go = N('NodeGroupOutput')
    gl = N('CompositorNodeGlare'); L(rl.outputs['Image'], gl.inputs['Image'])
    try: sock(gl, 'Type').default_value = 'Bloom'
    except Exception as e: print('glare type', e)
    for n_, v_ in (('Threshold', 1.0), ('Strength', bloom), ('Size', .6), ('Quality', 'High')):
        try: sock(gl, n_).default_value = v_
        except Exception as e: print('glare', n_, e)
    cb = N('CompositorNodeColorBalance'); L(gl.outputs[0], cb.inputs['Image'])
    try: sock(cb, 'Type').default_value = 'Lift/Gamma/Gain'
    except Exception as e: print('balance type', e)
    sock(cb, 'Lift', 'RGBA').default_value = (*lift, 1); sock(cb, 'Gain', 'RGBA').default_value = (*gain, 1)
    em = N('CompositorNodeEllipseMask'); sock(em, 'Size').default_value = (1.25, 1.25)
    bl = N('CompositorNodeBlur'); L(em.outputs[0], bl.inputs['Image'])
    try: sock(bl, 'Size').default_value = (220, 220)
    except Exception as e: print('blur', e)
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    fa = [i for i in mx.inputs if i.name == 'Factor'][0]; fa.default_value = vignette
    A = [i for i in mx.inputs if i.name == 'A' and i.type == 'RGBA'][0]; B = [i for i in mx.inputs if i.name == 'B' and i.type == 'RGBA'][0]
    L(cb.outputs[0], A); L(bl.outputs[0], B); L([o for o in mx.outputs if o.type == 'RGBA'][0], go.inputs[0])

def gold(sc):
    """A low warm sun raking from the side (shafts through the wood, long blue shadows), the sky turned to match it."""
    az, el = math.radians(float(os.environ.get('SUN_AZ', 60))), math.radians(float(os.environ.get('SUN_EL', 16)))
    to_sun = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    so = bpy.data.objects['sun']; old = so.matrix_world.to_3x3() @ Vector((0, 0, 1))      # the old direction towards the sun
    so.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler(); so.data.color = (1.0, .66, .38); so.data.energy = 6.5
    turn = math.atan2(to_sun.x, to_sun.y) - math.atan2(old.x, old.y)                     # the photographed sky follows its sun
    for n in sc.world.node_tree.nodes:
        if n.type == 'MAPPING': n.inputs['Rotation'].default_value[2] -= turn
    grade(sc)
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0

PRESETS = {'base': lambda sc: None, 'gold': gold}
PRESETS[PRESET](sc)
cam.rotation_mode = 'QUATERNION'
sc.cycles.samples = int(os.environ.get('SAMPLES', 24)); sc.cycles.use_denoising = True
if os.environ.get('HALF'): sc.render.resolution_percentage = 50
for name, (p_, q_) in sc['shots'].items():
    if ONLY and name not in ONLY: continue
    cam.location = Vector(p_); cam.rotation_quaternion = Quaternion(q_)
    if cam.data.dof.use_dof:                                       # focus on what sits in the middle of the frame
        hit, loc_, *_ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), cam.location, cam.rotation_quaternion @ Vector((0, 0, -1)))
        cam.data.dof.focus_distance = (loc_ - cam.location).length if hit else 1000.0
    sc.render.filepath = os.path.join(OUT, f'{PRESET}_{name}.png'); t0 = time.time(); bpy.ops.render.render(write_still=True)
    print('LIGHT', PRESET, name, round(time.time() - t0, 1), 's', flush=True)
