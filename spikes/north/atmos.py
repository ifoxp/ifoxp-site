# Stage 7: the film's one light rig (docs/superpowers/specs/2026-11-27-stage7-light-design.md). A warm low sun (about
# 4000 K, the real disc) from one direction for the whole film; the photographed sky turned to it, tinted cool, as the
# only fill (blue shadows on the snow); aerial perspective from the Mist pass; a shared grade (Fog Glow bloom, teal
# shadows / gold lights with neutral mids, a little less saturation, vignette, a trace of lens dispersion); Cycles
# settings for snow. Grain and falling snow are left to the site (overlays), so frames stay clean for the encoder.
#   import atmos; atmos.apply(scene, camera, sun_az=60, sun_el=16)
import bpy, math, os
from mathutils import Vector

SUN_COLOR = (1.0, .69, .42)          # ~3800 K: gold on the snow
SKY_TINT = (.7, .89, 1.3)            # the sky's fill pushed cool: blue shadows
FOG_COLOR = (.42, .48, .58)          # the far air, linear, cool (toward the sun it warms in the sky itself)

def sock(node, name, kind=None):
    """A node's input by name (and socket type, where Blender 5 doubles a name for a float and a colour version)."""
    return next(i for i in node.inputs if i.name == name and (kind is None or i.type == kind))

def sun(sc, az, el, energy=6.5):
    """The key: one Sun lamp at azimuth az (degrees from +y towards +x) and elevation el; the sky's photographed sun
    turned to stand behind it."""
    o = bpy.data.objects.get('sun')
    if o is None or o.type != 'LIGHT':
        o = next((x for x in sc.objects if x.type == 'LIGHT' and x.data.type == 'SUN'), None)
    if o is None:
        o = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(o)
    a, e = math.radians(az), math.radians(el)
    to_sun = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    old = o.matrix_world.to_3x3() @ Vector((0, 0, 1))
    o.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler()
    o.data.color = SUN_COLOR; o.data.energy = energy; o.data.angle = math.radians(.53)
    turn = math.atan2(to_sun.x, to_sun.y) - math.atan2(old.x, old.y)
    if sc.world and sc.world.use_nodes:
        for n in sc.world.node_tree.nodes:
            if n.type == 'MAPPING': n.inputs['Rotation'].default_value[2] -= turn
    return o

def sky_tint(sc, tint=SKY_TINT):
    """Multiply the world's colour by a cool tint (once): the sky lights the shadows, so the shadows go blue."""
    wn = sc.world.node_tree; bg = next(n for n in wn.nodes if n.type == 'BACKGROUND')
    if any(n.label == 'skytint' for n in wn.nodes) or not bg.inputs['Color'].links: return
    src = bg.inputs['Color'].links[0].from_socket
    t = wn.nodes.new('ShaderNodeMix'); t.label = 'skytint'; t.data_type = 'RGBA'; t.blend_type = 'MULTIPLY'
    [i for i in t.inputs if i.name == 'Factor'][0].default_value = 1.0
    wn.links.new(src, [i for i in t.inputs if i.name == 'A' and i.type == 'RGBA'][0])
    [i for i in t.inputs if i.name == 'B' and i.type == 'RGBA'][0].default_value = (*tint, 1)
    wn.links.new([o for o in t.outputs if o.type == 'RGBA'][0], bg.inputs['Color'])

def cycles(sc):
    c = sc.cycles
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces = 8, 3, 2, 2, 0
    c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = 1.0; c.sample_clamp_indirect = 6.0
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .25

def grade(sc, sigma=0.0, fog=FOG_COLOR, bloom=.4, lift=(.95, 1.0, 1.07), gain=(1.05, 1.0, .94), sat=.93, vignette=.3):
    """The compositor (a node group in Blender 5): aerial perspective first, in scene light (1 - exp(-sigma z) from the
    Depth pass; the sky itself untouched), then Fog Glow bloom, teal shadows and gold lights (lift / gain, mids neutral),
    a little less saturation, a soft vignette and a trace of dispersion."""
    vl = sc.view_layers[0]; vl.use_pass_z = True                          # depth to the first surface (the Mist pass counts volume scatter: noise)
    ng = bpy.data.node_groups.new('grade', 'CompositorNodeTree'); sc.compositing_node_group = ng; sc.render.use_compositing = True
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); N = ng.nodes.new; L = ng.links.new
    def math_(op, a, b=None):
        n = N('ShaderNodeMath'); n.operation = op
        for k, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[k].default_value = v
            else: L(v, n.inputs[k])
        return n.outputs[0]
    def mix(fac, a, b, blend='MIX'):
        m = N('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = blend; f_ = [i for i in m.inputs if i.name == 'Factor'][0]
        if isinstance(fac, (int, float)): f_.default_value = fac
        else: L(fac, f_)
        for nm, v in (('A', a), ('B', b)):
            s_ = [i for i in m.inputs if i.name == nm and i.type == 'RGBA'][0]
            if isinstance(v, tuple): s_.default_value = (*v, 1)
            else: L(v, s_)
        return [o for o in m.outputs if o.type == 'RGBA'][0]
    rl = N('CompositorNodeRLayers'); go = N('NodeGroupOutput')
    z = rl.outputs['Depth']
    if sigma:                                                                   # off by default: the Depth pass catches volume scatter (speckle); haze() does it in the render
        air = math_('SUBTRACT', 1.0, math_('EXPONENT', math_('MULTIPLY', math_('MINIMUM', z, 60000.0), -sigma)))
        img = mix(math_('MULTIPLY', air, math_('LESS_THAN', z, 1e5)), rl.outputs['Image'], fog)
    else: img = rl.outputs['Image']
    gl = N('CompositorNodeGlare'); L(img, gl.inputs['Image'])
    for n_, v_ in (('Type', 'Fog Glow'), ('Quality', 'High'), ('Threshold', 1.0), ('Smoothness', .6), ('Clamp', True), ('Maximum', 6.0), ('Strength', bloom), ('Size', .6)):
        try: sock(gl, n_).default_value = v_
        except Exception as e: print('atmos glare', n_, e)
    cb = N('CompositorNodeColorBalance'); L(gl.outputs[0], cb.inputs['Image'])
    try: sock(cb, 'Type').default_value = 'Lift/Gamma/Gain'
    except Exception as e: print('atmos balance', e)
    sock(cb, 'Lift', 'RGBA').default_value = (*lift, 1); sock(cb, 'Gain', 'RGBA').default_value = (*gain, 1)
    hs = N('CompositorNodeHueSat'); L(cb.outputs[0], hs.inputs['Image']); hs.inputs['Saturation'].default_value = sat
    em = N('CompositorNodeEllipseMask'); sock(em, 'Size').default_value = (1.3, 1.3)
    bl = N('CompositorNodeBlur'); L(em.outputs[0], bl.inputs['Image'])
    try: sock(bl, 'Size').default_value = (240, 240)
    except Exception as e: print('atmos blur', e)
    vg = mix(vignette, hs.outputs[0], bl.outputs[0], 'MULTIPLY')
    ld = N('CompositorNodeLensdist'); L(vg, ld.inputs['Image'])
    try: sock(ld, 'Dispersion').default_value = .006
    except Exception as e: print('atmos lens', e)
    L(ld.outputs[0], go.inputs[0])
    return ng

def haze(sc, d0=2.5e-4, H=600.0, z0=0.0, color=(.8, .86, .95)):
    """Aerial perspective in the render: the world haze falls off with height, d0 * exp(-(z - z0) / H) (about 15 km
    visibility on the valley floor, thin overhead so the sky stays clear). Uses the scene's big haze cube, or makes one."""
    cube = next((o for o in sc.objects if o.type == 'MESH' and o.active_material and o.active_material.node_tree and max(o.dimensions) > 10000
                 and any(n.type in ('VOLUME_SCATTER', 'PRINCIPLED_VOLUME') for n in o.active_material.node_tree.nodes)), None)
    if cube is None:
        bpy.ops.mesh.primitive_cube_add(size=1); cube = bpy.context.active_object; cube.name = 'haze'; cube.scale = (24000, 24000, 6000); cube.location = (0, 0, 2900)
        cube.data.materials.append(bpy.data.materials.new('haze'))
    m = cube.active_material; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N = nt.nodes.new
    out = N('ShaderNodeOutputMaterial'); vs = N('ShaderNodeVolumeScatter'); gm = N('ShaderNodeNewGeometry'); sp = N('ShaderNodeSeparateXYZ'); L(gm.outputs['Position'], sp.inputs[0])
    a = N('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; L(sp.outputs['Z'], a.inputs[0]); a.inputs[1].default_value = -1.0 / H; a.inputs[2].default_value = z0 / H
    e = N('ShaderNodeMath'); e.operation = 'EXPONENT'; L(a.outputs[0], e.inputs[0])
    d = N('ShaderNodeMath'); d.operation = 'MULTIPLY'; d.use_clamp = False; L(e.outputs[0], d.inputs[0]); d.inputs[1].default_value = d0
    L(d.outputs[0], vs.inputs['Density']); vs.inputs['Color'].default_value = (*color, 1); vs.inputs['Anisotropy'].default_value = .4
    L(vs.outputs[0], out.inputs['Volume']); return cube

def focus(sc, cam, fstop=11.0, near=15.0):
    """Depth of field focused on what the frame's centre sees, never nearer than `near` (vistas: deep, no miniature)."""
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fstop
    hit, loc, *_ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), cam.matrix_world.translation, cam.matrix_world.to_3x3() @ Vector((0, 0, -1)))
    cam.data.dof.focus_distance = max((loc - cam.matrix_world.translation).length, near) if hit else 1000.0

def apply(sc, cam=None, sun_az=None, sun_el=None, exposure=None):
    """The whole rig. sun_az / sun_el default to SUN_AZ / SUN_EL in the environment, else 60 / 22."""
    az = float(sun_az if sun_az is not None else os.environ.get('SUN_AZ', 60)); el = float(sun_el if sun_el is not None else os.environ.get('SUN_EL', 22))   # 22: the valley walls hide anything lower
    s = sun(sc, az, el); sky_tint(sc); cycles(sc); haze(sc, float(os.environ.get('HAZE_D0', 2.5e-4)), float(os.environ.get('HAZE_H', 600))); ng = grade(sc)
    sc.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try: sc.view_settings.look = look; break
        except TypeError: pass
    sc.view_settings.exposure = exposure if exposure is not None else float(os.environ.get('EXPOSURE', -.6))
    return dict(sun=s, grade=ng)
