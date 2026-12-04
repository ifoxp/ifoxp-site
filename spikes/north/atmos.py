# Stage 7: the film's one light rig (docs/superpowers/specs/2026-11-27-stage7-light-design.md). A warm low sun (about
# 4000 K, the real disc) from one direction for the whole film; the photographed sky turned to it, tinted cool, as the
# only fill (blue shadows on the snow); aerial perspective from the Mist pass; a shared grade (Fog Glow bloom, teal
# shadows / gold lights with neutral mids, a little less saturation, vignette, a trace of lens dispersion); Cycles
# settings for snow. Grain and falling snow are left to the site (overlays), so frames stay clean for the encoder.
#   import atmos; atmos.apply(scene, camera, sun_az=60, sun_el=16)
import bpy, math, os
from mathutils import Vector

SUN_COLOR = tuple(float(x) for x in os.environ.get('SUN_RGB', '1,.66,.38').split(','))   # ~3200 K: lit snow cream to amber (AgX bleaches near-white, so the key is deep); the shade's blue comes from FILL_TINT
SKY_TINT = (.9, .95, 1.06)           # the sky's fill a touch cool (shadows blue, the sky not cyan)
SHADOW_TINT = tuple(float(x) for x in os.environ.get('SHADOW_TINT', '.88,.96,1.04').split(','))     # multiplied into the shade (luminance under ~.45)
HIGHLIGHT_TINT = tuple(float(x) for x in os.environ.get('HIGHLIGHT_TINT', '1.06,1.0,.72').split(','))   # into the sunlit snow (over ~.5, full by 2.5)
FILL_TINT = tuple(float(x) for x in os.environ.get('FILL_RGB', '.62,.88,1.25').split(','))   # the sky's light on the land (times SKY_FILL): bluer = bluer shade
CLEAN = []                           # the clean-sky mix amount, set per shot by light.py
WHITE = []                           # the grade's flash mix factor (light.py sets it per k-frame from flightcam.py)
SKY_BLUR = []                        # the sky-grain blur's size socket: off where the sky shows only between needles (it smeared them)
FILL = []                            # (the sky-fill node, its strength): set_fill() retints it per shot
FOG_COLOR = (.42, .48, .58)          # the far air, linear, cool (toward the sun it warms in the sky itself)

def sock(node, name, kind=None):
    """A node's input by name (and socket type, where Blender 5 doubles a name for a float and a colour version)."""
    return next(i for i in node.inputs if i.name == name and (kind is None or i.type == kind))

def sun(sc, az, el, energy=9.2):
    """The key: one Sun lamp at azimuth az (degrees from +y towards +x) and elevation el; the sky's photographed sun
    turned to stand behind it."""
    o = bpy.data.objects.get('sun')
    if o is None or o.type != 'LIGHT':
        o = next((x for x in sc.objects if x.type == 'LIGHT' and x.data.type == 'SUN'), None)
    if o is None:
        o = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(o)
    a, e = math.radians(az), math.radians(el)
    to_sun = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    old = o.rotation_euler.to_matrix() @ Vector((0, 0, 1))              # not matrix_world: stale between calls with no depsgraph update (a sheet's views turned the photo sun wrong)
    o.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler()
    o.data.color = SUN_COLOR; o.data.energy = energy; o.data.angle = math.radians(.53)
    turn = math.atan2(to_sun.x, to_sun.y) - math.atan2(old.x, old.y)
    if sc.world and sc.world.use_nodes:
        for n in sc.world.node_tree.nodes:
            if n.type == 'MAPPING' and n.label == 'skymap' and SKYSUN: n.inputs['Rotation'].default_value = sky_rot(az)[0]   # set afresh: a tilted photo cannot be turned by adding to Z
            elif n.type == 'MAPPING': n.inputs['Rotation'].default_value[2] -= turn
    return o

def sky(sc, name, az, strength=.55):
    """Rebuild the world on the photographed sky `name` (ff/hdri/<name>.hdr): find its sun (the brightest pixel) and
    turn it to stand at azimuth az, behind the Sun lamp."""
    import numpy as np
    root = os.environ.get('FF_ROOT', os.path.expanduser('~/ff'))
    w = sc.world or bpy.data.worlds.new('world'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputWorld'); bg = N('ShaderNodeBackground'); env = N('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(next(f for f in (os.path.join(root, 'hdri', f'{name}{x}') for x in ('.hdr', '.exr')) if os.path.exists(f)))
    W_, H_ = env.image.size; px = np.empty(W_ * H_ * 4, np.float32); env.image.pixels.foreach_get(px); px = px.reshape(H_, W_, 4); lum = px[..., :3].sum(-1); vy, ux = np.unravel_index(lum.argmax(), lum.shape)   # foreach_get: pixels[:] on the 4k photo was ~35 s of every run's setup
    a_img = -((ux + .5) / W_ - .5) * 2 * math.pi; e_img = ((vy + .5) / H_ - .5) * math.pi
    SKYSUN.update(a=a_img, e=e_img); rot, e_img = sky_rot(az)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.label = 'skymap'; mp.inputs['Rotation'].default_value = rot
    L(tc.outputs['Generated'], mp.inputs['Vector']); L(mp.outputs['Vector'], env.inputs['Vector'])
    cl = N('ShaderNodeMix'); cl.data_type = 'RGBA'; cl.blend_type = 'MIX'; cl.clamp_result = True   # the photographed sun clamped away: only our sun shines
    [i for i in cl.inputs if i.name == 'Factor'][0].default_value = 0.0; L(env.outputs['Color'], [i for i in cl.inputs if i.name == 'A' and i.type == 'RGBA'][0])
    vm = N('ShaderNodeVectorMath'); vm.operation = 'MINIMUM'; L(env.outputs['Color'], vm.inputs[0]); vm.inputs[1].default_value = (4.0, 4.0, 4.0)
    if os.environ.get('SKY_SUN'):                                          # keep the photo's own sun for the eye: its clouds were lit by it (silver linings in the right place)
        lp = N('ShaderNodeLightPath'); cm = N('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.clamp_factor = False   # ...while the land is lit by the lamp alone (no second sun)
        fill = N('ShaderNodeVectorMath'); fill.operation = 'MULTIPLY'; L(vm.outputs[0], fill.inputs[0]); k_ = float(os.environ.get('SKY_FILL', .5)); fill.inputs[1].default_value = tuple(k_ * c for c in FILL_TINT); FILL.append((fill, k_))   # its light on the land, apart from how it looks: a bright photo flattened the snow, and its sunset warmth took the teal from the shadows
        L(lp.outputs['Is Camera Ray'], [i for i in cm.inputs if i.name == 'Factor'][0]); L(fill.outputs[0], [i for i in cm.inputs if i.name == 'A' and i.type == 'RGBA'][0]); L(env.outputs['Color'], [i for i in cm.inputs if i.name == 'B' and i.type == 'RGBA'][0])
        L([o for o in cm.outputs if o.type == 'RGBA'][0], bg.inputs['Color'])
    else: L(vm.outputs[0], bg.inputs['Color'])
    L(bg.outputs[0], out.inputs[0])
    bg.inputs['Strength'].default_value = strength
    for o in sc.objects:                                                   # a painted cloud deck would hide the photographed sky
        if o.type == 'MESH' and any(m and 'cloud' in m.name.lower() for m in o.data.materials): o.hide_render = True
    e_img = math.degrees(e_img)
    print(f'ATMOS sky {name}: its sun at {math.degrees(a_img):.0f}, elevation {e_img:.1f}', flush=True)
    return e_img

SKYSUN = {}                                                                # the photo's own sun (equirect angle, elevation), found by sky()
def sky_rot(az):
    """The sky mapping's rotation that stands the photo's sun at azimuth az (and at SKY_EL, if set); and its elevation."""
    from mathutils import Matrix, Euler
    a_img, e_img = SKYSUN['a'], SKYSUN['e']; a = math.radians(az); phi = math.atan2(math.cos(a), math.sin(a))   # Blender's equirect angle of the key's direction, atan2(y, x) (a sign slip here put a kept photo sun ~56 deg off the lamp)
    rot = (0, 0, a_img - phi + math.radians(float(os.environ.get('SKY_TURN', 0))))   # SKY_TURN: bring its clouds to the sun
    if os.environ.get('SKY_EL'):                                           # tilt the photo so its sun stands at SKY_EL (its horizon hides behind the ranges)
        def u(az_, el_): return Vector((math.cos(el_) * math.cos(az_), math.cos(el_) * math.sin(az_), math.sin(el_)))
        e_t = math.radians(float(os.environ['SKY_EL'])); ax = u(a_img, e_t).cross(u(a_img, e_img)).normalized()
        rot = tuple((Matrix.Rotation(e_t - e_img, 3, ax) @ Euler(rot, 'XYZ').to_matrix()).to_euler('XYZ')); e_img = e_t
    return rot, e_img

def sun_disc(sc, az, el, size=.3, power=15000.0, glow=5.0, aureole=.3):
    """The sun seen in frame: a disc (and a tight glow round it) added to the world, for camera rays only, so it lights
    nothing twice (the Sun lamp is the light); the haze, the clouds' edges and the bloom do the rest."""
    wn = sc.world.node_tree; bg = next(n for n in wn.nodes if n.type == 'BACKGROUND')
    if any(n.label == 'sundisc' for n in wn.nodes) or not bg.inputs['Color'].links: return
    N = wn.nodes.new; L = wn.links.new; a, e = math.radians(az), math.radians(el)
    tc = N('ShaderNodeTexCoord'); nv = N('ShaderNodeVectorMath'); nv.operation = 'NORMALIZE'; L(tc.outputs['Generated'], nv.inputs[0])
    dt = N('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; dt.label = 'sundir'; L(nv.outputs[0], dt.inputs[0]); dt.inputs[1].default_value = (math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))
    c0, c1 = math.cos(math.radians(size * 1.15)), math.cos(math.radians(size))
    dk = N('ShaderNodeMapRange'); dk.interpolation_type = 'SMOOTHSTEP'; dk.inputs['From Min'].default_value = c0; dk.inputs['From Max'].default_value = c1; L(dt.outputs['Value'], dk.inputs['Value'])
    gl = N('ShaderNodeMath'); gl.operation = 'POWER'; mx_ = N('ShaderNodeMath'); mx_.operation = 'MAXIMUM'; L(dt.outputs['Value'], mx_.inputs[0]); mx_.inputs[1].default_value = 0.0
    L(mx_.outputs[0], gl.inputs[0]); gl.inputs[1].default_value = 8000.0                               # a tight glow round the core
    au = N('ShaderNodeMath'); au.operation = 'POWER'; L(mx_.outputs[0], au.inputs[0]); au.inputs[1].default_value = 60.0   # the aureole: ~10 degrees of warm light in the air
    gl2 = N('ShaderNodeMath'); gl2.operation = 'MULTIPLY_ADD'; L(au.outputs[0], gl2.inputs[0]); gl2.inputs[1].default_value = aureole / max(glow - 1.0, 1e-3); L(gl.outputs[0], gl2.inputs[2]); gl = gl2
    k = N('ShaderNodeMath'); k.operation = 'MULTIPLY_ADD'; L(dk.outputs['Result'], k.inputs[0]); k.inputs[1].default_value = power; L(gl.outputs[0], k.inputs[2])
    k2 = N('ShaderNodeMath'); k2.operation = 'MULTIPLY_ADD'; L(gl.outputs[0], k2.inputs[0]); k2.inputs[1].default_value = glow - 1.0; L(k.outputs[0], k2.inputs[2])
    lp = N('ShaderNodeLightPath'); cam_ = N('ShaderNodeMath'); cam_.operation = 'MULTIPLY'; L(k2.outputs[0], cam_.inputs[0]); L(lp.outputs['Is Camera Ray'], cam_.inputs[1])
    col = N('ShaderNodeMix'); col.label = 'sundisc'; col.data_type = 'RGBA'; col.blend_type = 'ADD'; col.clamp_factor = False   # unclamped: the factor IS the sun's radiance (clamped, it was a dull +1 sticker)
    L(cam_.outputs[0], [i for i in col.inputs if i.name == 'Factor'][0])
    src = bg.inputs['Color'].links[0].from_socket; L(src, [i for i in col.inputs if i.name == 'A' and i.type == 'RGBA'][0])
    [i for i in col.inputs if i.name == 'B' and i.type == 'RGBA'][0].default_value = (1.0, .86, .7, 1); L([o for o in col.outputs if o.type == 'RGBA'][0], bg.inputs['Color'])

def beams(sc, cam, az, el):
    """Sun Beams in the grade, aimed at where the sun stands in this frame (muted when it is out of frame)."""
    from bpy_extras.object_utils import world_to_camera_view
    ng = sc.compositing_node_group; b = next((n for n in ng.nodes if n.label == 'beams'), None) if ng else None
    if b is None: return
    a, e = math.radians(az), math.radians(el); p = cam.matrix_world.translation + Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * 5000
    v = world_to_camera_view(sc, cam, p); inside = v.z > 0 and -.1 < v.x < 1.1 and -.1 < v.y < 1.1
    b.mute = not inside                                                  # a muted Glare passes the whole image on as its 'Glare': the add must drop to 0 too
    a_ = next((n for n in ng.nodes if n.label == 'beams_add'), None)      # (it doubled every frame with the sun out of view: +1 stop, now in the exposures)
    if a_: [i for i in a_.inputs if i.name == 'Factor'][0].default_value = 1.0 if inside else 0.0
    if inside: sock(b, 'Sun Position').default_value = (v.x, v.y)

def set_fill(rgb):
    """The sky's light on the land retinted for this shot (a high sun's passes want a bluer fill than the vistas)."""
    for n, k in FILL: n.inputs[1].default_value = tuple(k * c for c in rgb)

def move_sun(sc, az, el):
    """The sun for this part of the film (it may travel between chapters): the lamp and the seen disc."""
    a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    o = bpy.data.objects.get('sun')
    if o: o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    for n in sc.world.node_tree.nodes:
        if n.label == 'sundir': n.inputs[1].default_value = d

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
    c.volume_biased = os.environ.get('VOL_BIASED', '1') == '1'   # ray-marched volumes: Blender 5's unbiased default left salt-and-pepper in the wood's far haze
    c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = 1.0; c.sample_clamp_indirect = 6.0
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .25

def grade(sc, sigma=0.0, fog=FOG_COLOR, bloom=.18, lift=tuple(float(x) for x in os.environ.get('LIFT', '.95,.99,1.03').split(',')), gain=(1.13, 1.03, .81)   # red never above green in the shadows (violet), gold not salmon in the lights
    , sat=float(os.environ.get('GRADE_SAT', 1.18)), vignette=.36):
    """The compositor (a node group in Blender 5): aerial perspective first, in scene light (1 - exp(-sigma z) from the
    Depth pass; the sky itself untouched), then Fog Glow bloom, teal shadows and gold lights (lift / gain, mids neutral),
    a little less saturation, a soft vignette and a trace of dispersion."""
    vl = sc.view_layers[0]; vl.use_pass_z = True                          # depth to the first surface (the Mist pass counts volume scatter: noise)
    if os.environ.get('CLEAN_SKY'): vl.use_pass_environment = True        # the sky as the camera sees it, for CLEAN_SKY below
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
    sb = N('CompositorNodeBlur'); L(img, sb.inputs['Image'])                     # the 8k photo sky's own sensor grain (1:1 at 20 mm, AgX lifts it): softened on the sky alone
    try: sock(sb, 'Size').default_value = (float(os.environ.get('SKY_SOFT', 5.0)),) * 2; SKY_BLUR.append(sock(sb, 'Size'))
    except Exception as e: print('sky blur', e)
    skm = N('CompositorNodeBlur'); L(math_('GREATER_THAN', z, 1e5), skm.inputs['Image'])   # Z is one sample, unfiltered: a hard mask from it salts every needle edge
    try: sock(skm, 'Size').default_value = (3, 3)
    except Exception as e: print('sky mask blur', e)
    img = mix([o for o in skm.outputs if o.type in ('RGBA', 'VALUE')][0], img, [o for o in sb.outputs if o.type == 'RGBA'][0])
    if os.environ.get('CLEAN_SKY'):                                         # the owner: crisp clouds over the fog - the sky put in front of the air (the
        env_ = next((o for o in rl.outputs if o.name in ('Env', 'Environment')), None)   # environment pass, no volume between), CLEAN_SKY of it on the sky's pixels
        if env_:                                                            # the mask from the sky pass itself: bright where the camera sees sky, 0 on any surface, its edges
            bw_ = N('CompositorNodeRGBToBW'); L(env_, bw_.inputs[0])            # antialiased (the Depth mask salted the ranges seen through the fog)
            de_ = N('CompositorNodeDilateErode'); L(math_('MINIMUM', math_('MULTIPLY', bw_.outputs[0], 30.0), 1.0), de_.inputs[0])   # pulled 3 px off every silhouette: the edge
            for k_, v_ in (('Size', -3), ('distance', -3)):                     # pixels (sky x coverage) drew a dark line round the ranges
                try: sock(de_, k_).default_value = v_
                except Exception:
                    try: setattr(de_, k_, v_)
                    except Exception as e: print('atmos erode', k_, e)
            sm_ = N('CompositorNodeBlur'); L(de_.outputs[0], sm_.inputs['Image'])
            try: sock(sm_, 'Size').default_value = (2, 2)
            except Exception as e: print('atmos erode blur', e)
            ck_ = N('ShaderNodeValue'); ck_.outputs[0].default_value = float(os.environ['CLEAN_SKY']); CLEAN.append(ck_.outputs[0])   # per shot (light.py): the menu's crisp sky, not the flight's
            img = mix(math_('MULTIPLY', [o for o in sm_.outputs if o.type in ('RGBA', 'VALUE')][0], ck_.outputs[0]), img, env_)
        else: print('atmos: no environment pass', [o.name for o in rl.outputs], flush=True)
    gl = N('CompositorNodeGlare'); L(img, gl.inputs['Image'])
    for n_, v_ in (('Type', os.environ.get('GLOW_TYPE', 'Fog Glow')), ('Quality', 'High'), ('Threshold', 1.0), ('Smoothness', .6), ('Clamp', True), ('Maximum', 12.0), ('Strength', bloom), ('Size', .6)):   # the sun blooms a little, the snow does not; frame 900 takes GLOW_TYPE Bloom: the Fog Glow FFT drew a pale wedge and a dark wisp at its edge
        try: sock(gl, n_).default_value = v_
        except Exception as e: print('atmos glare', n_, e)
    cb = N('CompositorNodeColorBalance'); L(gl.outputs[0], cb.inputs['Image'])
    try: sock(cb, 'Type').default_value = 'Lift/Gamma/Gain'
    except Exception as e: print('atmos balance', e)
    sock(cb, 'Lift', 'RGBA').default_value = (*lift, 1); sock(cb, 'Gain', 'RGBA').default_value = (*gain, 1)
    bw = N('CompositorNodeRGBToBW'); L(cb.outputs[0], bw.inputs[0])       # split toning by brightness (a global lift tinted everything one colour and milked the blacks)
    def ramp(lo, hi, inv=False):
        r = N('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; L(bw.outputs[0], r.inputs['Value']); r.inputs['From Min'].default_value = lo; r.inputs['From Max'].default_value = hi
        if inv: r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = 1.0, 0.0
        return r.outputs['Result']
    sh = mix(ramp(.03, .45, True), cb.outputs[0], SHADOW_TINT, 'MULTIPLY')   # the shade toward teal-navy, the black floor kept (a multiply)
    cbo = mix(ramp(.5, 2.5), sh, HIGHLIGHT_TINT, 'MULTIPLY')                # the sunlit snow toward gold
    sb = N('CompositorNodeGlare'); sb.label = 'sunbloom'; L(cbo, sb.inputs['Image'])   # the sun alone: a wide warm veiling glare, unclamped
    for n_, v_ in (('Type', os.environ.get('GLOW_TYPE', 'Fog Glow')), ('Quality', 'High'), ('Threshold', 20.0), ('Clamp', False), ('Strength', .8), ('Size', .65), ('Tint', (1.0, .85, .6, 1.0))):
        try: sock(sb, n_).default_value = v_
        except Exception as e: print('atmos sunbloom', n_, e)
    sbo = N('ShaderNodeMix'); sbo.data_type = 'RGBA'; sbo.blend_type = 'ADD'; [i for i in sbo.inputs if i.name == 'Factor'][0].default_value = 1.0
    L(cbo, [i for i in sbo.inputs if i.name == 'A' and i.type == 'RGBA'][0]); L(sb.outputs['Glare'] if 'Glare' in sb.outputs else sb.outputs[0], [i for i in sbo.inputs if i.name == 'B' and i.type == 'RGBA'][0])
    cb_out = [o for o in sbo.outputs if o.type == 'RGBA'][0]
    bm = N('CompositorNodeGlare'); bm.label = 'beams'; L(cb_out, bm.inputs['Image'])   # only the sun's disc is bright enough (threshold): never a fire   # rays from the sun when it is in frame (beams() aims them)
    for n_, v_ in (('Type', 'Sun Beams'), ('Threshold', 100.0), ('Strength', .05), ('Size', .2)):   # faint: stronger drew a plaid round the sun
        try: sock(bm, n_).default_value = v_
        except Exception as e: print('atmos beams', n_, e)
    add_ = N('ShaderNodeMix'); add_.label = 'beams_add'; add_.data_type = 'RGBA'; add_.blend_type = 'ADD'; [i for i in add_.inputs if i.name == 'Factor'][0].default_value = 1.0
    L(cb_out, [i for i in add_.inputs if i.name == 'A' and i.type == 'RGBA'][0]); L(bm.outputs['Glare'] if 'Glare' in bm.outputs else bm.outputs[0], [i for i in add_.inputs if i.name == 'B' and i.type == 'RGBA'][0])   # the rays alone, added
    hs = N('CompositorNodeHueSat'); L([o for o in add_.outputs if o.type == 'RGBA'][0], hs.inputs['Image']); hs.inputs['Saturation'].default_value = sat
    em = N('CompositorNodeEllipseMask'); sock(em, 'Size').default_value = (1.3, 1.3)
    bl = N('CompositorNodeBlur'); L(em.outputs[0], bl.inputs['Image'])
    try: sock(bl, 'Size').default_value = (240, 240)
    except Exception as e: print('atmos blur', e)
    vg = mix(vignette, hs.outputs[0], bl.outputs[0], 'MULTIPLY')
    ld = N('CompositorNodeLensdist'); L(vg, ld.inputs['Image'])
    try: sock(ld, 'Dispersion').default_value = .006
    except Exception as e: print('atmos lens', e)
    ld.mute = not os.environ.get('GRADE_DISP'); gl.mute = bool(os.environ.get('GRADE_NOGLOW'))   # the dispersion node resampled the whole frame: the 'soap' the owner saw (2026-11-28 test: off = as sharp as no grade at all)
    fl_ = N('ShaderNodeMix'); fl_.data_type = 'RGBA'; fl_.blend_type = 'MIX'; fl_.label = 'flash'; WHITE.append([i for i in fl_.inputs if i.name == 'Factor'][0])   # the flight's flash: the frame burnt to white
    L(ld.outputs[0], [i for i in fl_.inputs if i.name == 'A' and i.type == 'RGBA'][0]); [i for i in fl_.inputs if i.name == 'B' and i.type == 'RGBA'][0].default_value = (1.0, .97, .92, 1.0)
    L([o for o in fl_.outputs if o.type == 'RGBA'][0], go.inputs[0])
    return ng

def depth_fog(sc, ng, color=(.72, .84, 1.0), level=.5, near=40.0, far=200.0):   # the air in the shade: pale blue (warm turned the whole wood sepia)
    """Air in the wood, after the render: a second view layer 'clean' renders without volumes (16 spp, no denoise, the mist blurred 4 px) for a
    Mist pass free of volume speckle; the frame mixes toward a warm grey by amount * (1 - (1 - mist)^2), mist 0 at `near`
    and 1 at `far`. The amount lives in a Value node labelled 'dfog' (dfog() sets it per shot; 0 skips the layer)."""
    vl0 = sc.view_layers[0]; vl = sc.view_layers.get('clean') or sc.view_layers.new('clean')
    for lc0, lc in zip(vl0.layer_collection.children, vl.layer_collection.children):   # the same collections as the film's layer
        lc.exclude = lc0.exclude
    vl.use_volumes = False; vl.use_pass_mist = True; vl.samples = int(os.environ.get('CLEAN_SPP', 16)); vl.use = False
    try: vl.cycles.use_denoising = False
    except Exception as e: print('atmos clean denoise', e)
    ms = sc.world.mist_settings; ms.start = near; ms.depth = far - near; ms.falloff = 'LINEAR'
    N = ng.nodes.new; L = ng.links.new
    rl0 = next(n for n in ng.nodes if n.type == 'R_LAYERS'); users = [l.to_socket for l in rl0.outputs['Image'].links]   # every node fed the raw frame (the sky blur, its mask mix, bloom)
    rl = N('CompositorNodeRLayers'); rl.layer = 'clean'
    amt = N('ShaderNodeValue'); amt.label = 'dfog'; amt.outputs[0].default_value = 0.0
    def math_(op, a, b):
        n = N('ShaderNodeMath'); n.operation = op
        for k, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[k].default_value = v
            else: L(v, n.inputs[k])
        return n.outputs[0]
    bl = N('CompositorNodeBlur'); L(rl.outputs['Mist'], bl.inputs['Image'])   # the depth of focus scatters the mist samples: smooth them
    try: sock(bl, 'Size').default_value = (4, 4)
    except Exception as e: print('atmos dfog blur', e)
    inv = math_('SUBTRACT', 1.0, bl.outputs[0]); fac = math_('MULTIPLY', amt.outputs[0], math_('SUBTRACT', 1.0, math_('MULTIPLY', inv, inv)))
    # no sky mask here: the clean layer's Z is one unfiltered sample, and any mask from it salted the far needles (c3/c4)
    m = N('ShaderNodeMix'); m.data_type = 'RGBA'; L(fac, [i for i in m.inputs if i.name == 'Factor'][0])
    L(rl0.outputs['Image'], [i for i in m.inputs if i.name == 'A' and i.type == 'RGBA'][0])
    [i for i in m.inputs if i.name == 'B' and i.type == 'RGBA'][0].default_value = (*(c * level for c in color), 1)
    for u in users: L([o for o in m.outputs if o.type == 'RGBA'][0], u)

def dfog(sc, amount, near=40.0, far=200.0):
    """The depth fog's amount and range for this shot (the wood: 40-200 m; the vistas: hundreds of metres to the
    ranges, their aerial perspective); the clean layer renders only when it is used."""
    sc.view_layers['clean'].use = amount > 0; ms = sc.world.mist_settings; ms.start = near; ms.depth = far - near
    next(n for n in sc.compositing_node_group.nodes if n.label == 'dfog').outputs[0].default_value = amount

def haze(sc, d0=1.2e-4, H=400.0, z0=0.0, color=(.62, .76, .95)):   # blue-grey air: each farther range lighter and bluer
    """Aerial perspective in the render: the world haze falls off with height, d0 * exp(-(z - z0) / H) (about 15 km
    visibility on the valley floor, thin overhead so the sky stays clear). Uses the scene's big haze cube, or makes one."""
    cube = next((o for o in sc.objects if o.type == 'MESH' and o.active_material and o.active_material.node_tree and max(o.dimensions) > 10000
                 and any(n.type in ('VOLUME_SCATTER', 'PRINCIPLED_VOLUME') for n in o.active_material.node_tree.nodes)), None)
    if cube is None:
        bpy.ops.mesh.primitive_cube_add(size=1); cube = bpy.context.active_object; cube.name = 'haze'; cube.scale = (24000, 24000, 6000); cube.location = (0, 0, 2900)
        cube.data.materials.append(bpy.data.materials.new('haze'))
    cube.scale.x *= 30000 / cube.dimensions.x; cube.scale.y *= 30000 / cube.dimensions.y; cube.scale.z *= 7000 / cube.dimensions.z; cube.location = (0, 250, 3400)   # no face of it in any view (the blockout's cube showed its side once the haze thickened)
    m = cube.active_material; m.use_nodes = True; nt = m.node_tree; L = nt.links.new; N = nt.nodes.new
    nt.nodes.clear()                                                       # the old world-wide low layer goes: its flat top cut a line across the far slopes (the gorge keeps its own sleeves)
    out = N('ShaderNodeOutputMaterial'); vs = N('ShaderNodeVolumeScatter'); L(vs.outputs[0], out.inputs['Volume'])
    gm = N('ShaderNodeNewGeometry'); sp = N('ShaderNodeSeparateXYZ'); L(gm.outputs['Position'], sp.inputs[0])
    a = N('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; L(sp.outputs['Z'], a.inputs[0]); a.inputs[1].default_value = -1.0 / H; a.inputs[2].default_value = z0 / H
    e = N('ShaderNodeMath'); e.operation = 'EXPONENT'; L(a.outputs[0], e.inputs[0])
    d = N('ShaderNodeMath'); d.operation = 'MULTIPLY'; d.use_clamp = False; L(e.outputs[0], d.inputs[0]); d.inputs[1].default_value = d0; fog_track(d.inputs[1], d0); HAZE_SCALED.append(d.inputs[1])
    d1 = float(os.environ.get('HAZE_D1', 2e-4)); H1 = float(os.environ.get('HAZE_H1', 200))   # a second, low layer: the ranges' feet stand in thicker air than their crests (c4: near massifs had none)
    a1 = N('ShaderNodeMath'); a1.operation = 'MULTIPLY_ADD'; L(sp.outputs['Z'], a1.inputs[0]); a1.inputs[1].default_value = -1.0 / H1; a1.inputs[2].default_value = z0 / H1
    e1 = N('ShaderNodeMath'); e1.operation = 'EXPONENT'; L(a1.outputs[0], e1.inputs[0])
    m1 = N('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m1.use_clamp = False; L(e1.outputs[0], m1.inputs[0]); m1.inputs[1].default_value = d1; fog_track(m1.inputs[1], d1); HAZE_SCALED.append(m1.inputs[1])
    dd = N('ShaderNodeMath'); dd.operation = 'ADD'; dd.use_clamp = False; L(d.outputs[0], dd.inputs[0]); L(m1.outputs[0], dd.inputs[1])
    L(dd.outputs[0], vs.inputs['Density']); vs.inputs['Color'].default_value = (*color, 1); vs.inputs['Anisotropy'].default_value = float(os.environ.get('HAZE_G', .1))
    ry = N('ShaderNodeVolumeScatter'); ry.inputs['Color'].default_value = (.175, .41, 1.0, 1); ry.inputs['Density'].default_value = float(os.environ.get('RAYLEIGH', 3.3e-5))   # the air itself (Rayleigh, sea level): blue in-scatter, warm what it lets through
    try: ry.phase = 'RAYLEIGH'
    except Exception as e: print('atmos rayleigh phase', e)
    ad = N('ShaderNodeAddShader'); L(vs.outputs[0], ad.inputs[0]); L(ry.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs['Volume']); return cube   # .4 threw a warm veil over the backlit ranges (we look into the sun)

def shafts(sc, centres, r=90.0, top=25.0, dens=4e-3):
    """Thin forward-scattering haze in the wood round the given points: the sun's shafts between the trunks. Its
    density fades out over the last third towards every side, so no box edge shows."""
    out = []
    for k, c in enumerate(centres):
        bpy.ops.mesh.primitive_cube_add(size=2); o = bpy.context.active_object; o.name = f'shafts{k}'; o.location = (c[0], c[1], c[2] - 25 + (top + 8) / 2); o.scale = (r, r, (top + 8) / 2)   # from the forest floor (25 m under the camera) to 8 m over it: the trunks stand in it
        m = bpy.data.materials.new(f'shafts{k}'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N = nt.nodes.new
        out_ = N('ShaderNodeOutputMaterial'); vs = N('ShaderNodeVolumeScatter'); vs.inputs['Anisotropy'].default_value = .5; vs.inputs['Color'].default_value = (1.0, .95, .88, 1)   # warm where the sun lights it
        tc = N('ShaderNodeTexCoord'); ab = N('ShaderNodeVectorMath'); ab.operation = 'ABSOLUTE'; L(tc.outputs['Object'], ab.inputs[0])
        sp = N('ShaderNodeSeparateXYZ'); L(ab.outputs[0], sp.inputs[0]); mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L(sp.outputs['X'], mx.inputs[0]); L(sp.outputs['Y'], mx.inputs[1])
        mx2 = N('ShaderNodeMath'); mx2.operation = 'MAXIMUM'; L(mx.outputs[0], mx2.inputs[0]); L(sp.outputs['Z'], mx2.inputs[1])
        fd = N('ShaderNodeMapRange'); fd.interpolation_type = 'SMOOTHSTEP'; fd.inputs['From Min'].default_value = .66; fd.inputs['From Max'].default_value = 1.0; fd.inputs['To Min'].default_value = dens; fd.inputs['To Max'].default_value = 0.0; fog_track(fd.inputs['To Min'], dens)
        SHAFT_SCALED.append((fd.inputs['To Min'], dens)); L(mx2.outputs[0], fd.inputs['Value']); L(fd.outputs['Result'], vs.inputs['Density']); L(vs.outputs[0], out_.inputs['Volume']); o.data.materials.append(m); out.append(o)
    return out

def snow(sc, near=None, r_near=120.0):
    """Snow's response everywhere: no colour brighter than 0.80 (fresh snow's albedo), so lit snow keeps its texture;
    a little bluish subsurface on the snowy materials (Burley: cheap)."""
    n_clamp = 0
    for m in bpy.data.materials:
        if not (m.use_nodes and m.node_tree): continue
        snowy = 'snow' in m.name.lower() or any(n.type == 'RGB' and min(n.outputs[0].default_value[:3]) > .82 for n in m.node_tree.nodes)
        for n in m.node_tree.nodes:
            socks = [n.outputs[0]] if n.type == 'RGB' else [i for i in n.inputs if i.type == 'RGBA' and not i.links]
            for sk in socks:
                v = sk.default_value
                if len(v) >= 3 and min(v[:3]) > .82 and max(v[:3]) - min(v[:3]) < .12:
                    k = .8 / max(v[:3]); sk.default_value = (v[0] * k, v[1] * k, v[2] * k, *v[3:]); n_clamp += 1
            if snowy and n.type == 'BSDF_PRINCIPLED':
                try:
                    n.subsurface_method = 'BURLEY'; n.inputs['Subsurface Weight'].default_value = max(n.inputs['Subsurface Weight'].default_value, .15)
                    n.inputs['Subsurface Radius'].default_value = (.5, .7, 1.0); n.inputs['Subsurface Scale'].default_value = .03
                except Exception as e: print('atmos snow sss', m.name, e)
    print('ATMOS snow: clamped', n_clamp, 'whites', flush=True)

def lakes(sc, r_in=None, z0=-70.0, top=None, dens=None, amp=None):
    """Fog lakes in the valleys (the refs from height, gow 10): a sea of fog under the peaks, beyond the bowl, its top
    heaped into banks by noise (amp metres up and down) and fading out over the top half, so the valley floors fill
    with white and the trees there sink into it."""
    if bpy.data.objects.get('fog_lakes'): return
    r_in = float(os.environ.get('LAKE_RIN', 400)) if r_in is None else r_in; top = float(os.environ.get('LAKE_TOP', 50)) if top is None else top
    dens = float(os.environ.get('LAKE_D', 7e-3)) if dens is None else dens; amp = float(os.environ.get('LAKE_AMP', 25)) if amp is None else amp
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.active_object; o.name = 'fog_lakes'; o.scale = (40000, 40000, top + amp - z0); o.location = (0, 250, (top + amp + z0) / 2)
    m = bpy.data.materials.new('fog_lakes'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N = nt.nodes.new
    out = N('ShaderNodeOutputMaterial'); vs = N('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = (.84, .9, 1.0, 1); vs.inputs['Anisotropy'].default_value = float(os.environ.get('LAKE_G', .75))   # gold only towards the sun, blue-grey elsewhere
    gm = N('ShaderNodeNewGeometry'); sp = N('ShaderNodeSeparateXYZ'); L(gm.outputs['Position'], sp.inputs[0])
    bk = N('ShaderNodeTexNoise'); bk.inputs['Scale'].default_value = 1 / 350; bk.inputs['Detail'].default_value = 4.0; bk.inputs['Roughness'].default_value = .55; L(gm.outputs['Position'], bk.inputs['Vector'])   # the banks' tops, ~350 m
    zb = N('ShaderNodeMath'); zb.operation = 'MULTIPLY_ADD'; L(bk.outputs['Fac'], zb.inputs[0]); zb.inputs[1].default_value = -2 * amp; L(sp.outputs['Z'], zb.inputs[2])   # z less the bank's rise
    zc = N('ShaderNodeMath'); zc.operation = 'ADD'; L(zb.outputs[0], zc.inputs[0]); zc.inputs[1].default_value = amp
    hz = N('ShaderNodeMapRange'); hz.interpolation_type = 'SMOOTHSTEP'; hz.inputs['From Min'].default_value = top - float(os.environ.get('LAKE_SOFT', 30)); hz.inputs['From Max'].default_value = top; hz.inputs['To Min'].default_value = dens; hz.inputs['To Max'].default_value = 0.0; L(zc.outputs[0], hz.inputs['Value']); fog_track(hz.inputs['To Min'], dens); LAKE_SCALED.append(hz.inputs['To Min'])   # a soft but real top, 30 m deep
    rr = N('ShaderNodeVectorMath'); rr.operation = 'LENGTH'; cxy = N('ShaderNodeCombineXYZ'); L(sp.outputs['X'], cxy.inputs['X']); sub = N('ShaderNodeMath'); sub.operation = 'SUBTRACT'; L(sp.outputs['Y'], sub.inputs[0]); sub.inputs[1].default_value = 250; L(sub.outputs[0], cxy.inputs['Y']); L(cxy.outputs[0], rr.inputs[0])
    ring = N('ShaderNodeMapRange'); ring.interpolation_type = 'SMOOTHSTEP'; ring.inputs['From Min'].default_value = r_in; ring.inputs['From Max'].default_value = r_in + 900; L(rr.outputs['Value'], ring.inputs['Value'])   # none in the bowl itself
    mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(hz.outputs['Result'], mu.inputs[0]); L(ring.outputs['Result'], mu.inputs[1])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .0012; nz.inputs['Detail'].default_value = 3.0; L(gm.outputs['Position'], nz.inputs['Vector'])   # broken into banks, ~800 m
    nr = N('ShaderNodeMapRange'); nr.inputs['From Min'].default_value = .35; nr.inputs['From Max'].default_value = .65; nr.inputs['To Min'].default_value = .3; L(nz.outputs['Fac'], nr.inputs['Value'])
    mu2 = N('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; L(mu.outputs[0], mu2.inputs[0]); L(nr.outputs['Result'], mu2.inputs[1]); L(mu2.outputs[0], vs.inputs['Density'])
    L(vs.outputs[0], out.inputs['Volume']); o.data.materials.append(m)

def banks(sc, n=None, y_edge=1450.0, x_span=(-1350.0, 1350.0), seed=7):
    """Heaped fog banks along the far edge of the snow plateau (its straight rim sat on the horizon like a ruler):
    flattened noisy blobs, 250-500 m across and 40-90 m high, some rising over the rim, forward-scattering so the sun
    side glows gold and the far side and their own undersides stay blue-grey. BANKS = count, BANK_D = density."""
    n = int(os.environ.get('BANKS', 24)) if n is None else n
    if n <= 0 or bpy.data.objects.get('bank0'): return []
    dens = float(os.environ.get('BANK_D', .006)); rng = __import__('random').Random(seed); obs = []
    m = bpy.data.materials.new('fog_banks'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N = nt.nodes.new
    out = N('ShaderNodeOutputMaterial'); vs = N('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = (.84, .9, 1.0, 1); vs.inputs['Anisotropy'].default_value = .8   # cool white: the gold comes from the sun's side alone
    tc = N('ShaderNodeTexCoord'); ln = N('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(tc.outputs['Object'], ln.inputs[0])
    sh = N('ShaderNodeMapRange'); sh.interpolation_type = 'SMOOTHSTEP'; sh.inputs['From Min'].default_value = 1.0; sh.inputs['From Max'].default_value = .35; L(ln.outputs['Value'], sh.inputs['Value'])   # soft all round
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6.0; nz.inputs['Roughness'].default_value = .6; L(tc.outputs['Object'], nz.inputs['Vector'])
    nr = N('ShaderNodeMapRange'); nr.interpolation_type = 'SMOOTHSTEP'; nr.inputs['From Min'].default_value = .38; nr.inputs['From Max'].default_value = .62; L(nz.outputs['Fac'], nr.inputs['Value'])   # billows, not a ball
    sub = N('ShaderNodeMath'); sub.operation = 'SUBTRACT'; L(sh.outputs['Result'], sub.inputs[0]); mi = N('ShaderNodeMath'); mi.operation = 'SUBTRACT'; mi.inputs[0].default_value = 1.0; L(nr.outputs['Result'], mi.inputs[1]); L(mi.outputs[0], sub.inputs[1])
    cl = N('ShaderNodeMath'); cl.operation = 'MAXIMUM'; L(sub.outputs[0], cl.inputs[0]); cl.inputs[1].default_value = 0.0
    dm = N('ShaderNodeMath'); dm.operation = 'MULTIPLY'; L(cl.outputs[0], dm.inputs[0]); dm.inputs[1].default_value = dens; fog_track(dm.inputs[1], dens); BANK_SCALED.append(dm.inputs[1])
    L(dm.outputs[0], vs.inputs['Density']); L(vs.outputs[0], out.inputs['Volume']); m.cycles.volume_step_rate = 2.0
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)   # one sphere shared by all: bpy.ops.mesh.primitive_uv_sphere_add
    me = bpy.data.meshes.new('fog_bank'); bm.to_mesh(me); bm.free(); me.materials.append(m)        # updated the whole 56 000-object scene each call - 35 s of every run
    for i in range(n):
        x = x_span[0] + (x_span[1] - x_span[0]) * (i + rng.uniform(.1, .9)) / n
        o = bpy.data.objects.new(f'bank{i}', me); sc.collection.objects.link(o)
        o.location = (x, y_edge + rng.uniform(-400, 250), 25 + rng.uniform(0, 20)); o.scale = (rng.uniform(300, 560), rng.uniform(220, 420), rng.uniform(55, 110))   # down on the plateau: its far half buried
        o.rotation_euler = (0, 0, rng.uniform(-.4, .4)); obs.append(o)
    return obs

def mist(sc, k=1.0):
    """The gorge's mist sleeves thinner (k), so the rock reads through them."""
    for m in bpy.data.materials:
        if m.name.startswith(('fog_low', 'fog_mid', 'river_mist')) and m.node_tree:
            for n in m.node_tree.nodes:                                    # bright mist, not murk: white, forward scattering, no absorption
                if n.type == 'PRINCIPLED_VOLUME':
                    n.inputs['Color'].default_value = (1, 1, 1, 1); n.inputs['Anisotropy'].default_value = .6
                    try: n.inputs['Absorption Color'].default_value = (0, 0, 0, 1)
                    except KeyError: pass
            for n in m.node_tree.nodes:
                if n.type in ('PRINCIPLED_VOLUME', 'VOLUME_SCATTER') and not n.inputs['Density'].links: n.inputs['Density'].default_value *= k; fog_track(n.inputs['Density'], n.inputs['Density'].default_value)

FOG_SCALED = []                    # (socket, base density): the densities fog_mul() scales
def fog_track(sock_, base):
    FOG_SCALED.append((sock_, base))

HAZE_SCALED = []                   # the world haze alone, which haze_mul() scales on top
BANK_SCALED = []                   # the rim's fog banks, thinned on top of fog_mul() high on a hop (bank_k)
LAKE_SCALED, SHAFT_SCALED = [], []  # the fog lakes and the wood's shafts: the summit has none - a hop to it fades them (lake_k), not a pop at mid-hop
def soft_box(sc, names=('fog_low', 'fog_mid', 'river_mist'), edge=14.0, top=.6):
    """The valley's fog boxes thinned to nothing over `edge` metres at their sides and over the top `top` of their
    height: flying close past one (the climb after the tunnel, 3 m off their faces) their hard faces drew dark lines
    across the sky. The density moves to a Value node, still scaled per shot by fog_mul()."""
    n_ = 0
    for o in sc.objects:
        if not o.name.startswith(names) or o.type != 'MESH' or not o.data.materials: continue
        m = o.data.materials[0]; nt = m.node_tree; L = nt.links.new
        v = next((x for x in nt.nodes if x.type == 'PRINCIPLED_VOLUME'), None)
        if v is None or v.inputs['Density'].links: continue
        d = v.inputs['Density']; val = nt.nodes.new('ShaderNodeValue'); val.outputs[0].default_value = d.default_value
        for i, (s_, base) in enumerate(FOG_SCALED):
            if s_ == d: FOG_SCALED[i] = (val.outputs[0], base)
        tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sp.inputs[0])
        f = val.outputs[0]
        for ax, e_lo, e_hi in (('X', edge / max(o.dimensions.x, 1), edge / max(o.dimensions.x, 1)), ('Y', edge / max(o.dimensions.y, 1), edge / max(o.dimensions.y, 1)), ('Z', 0.0, top)):
            for lo_side, e in ((True, e_lo), (False, e_hi)):
                if e <= 0: continue
                r = nt.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; L(sp.outputs[ax], r.inputs['Value'])
                if lo_side: r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = 0.0, e
                else: r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = 1.0, 1.0 - e
                mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(f, mu.inputs[0]); L(r.outputs['Result'], mu.inputs[1]); f = mu.outputs[0]
        L(f, d); n_ += 1
    print('ATMOS soft fog boxes', n_, flush=True)

def tube_sleeves(sc, names=('fog_low', 'fog_mid', 'river_mist')):
    """The gorge's fog sleeves (blockout.py: one flat box per river segment, each at its own start's height) remade as
    one closed tube along the river: the boxes' tops stepped like stairs and their end faces stood inside the fog, so a
    ray along the river near the tops' height crossed dozens of faces and ran out of transparent bounces - a thin dark
    line along the gorge's banks (k570, k600). Same quads, same density; heights now slope from quad to quad."""
    import bmesh
    n_ = 0
    for o in sc.objects:
        if not o.name.startswith(names) or o.type != 'MESH' or o.get('tube'): continue
        me = o.data; nv = len(me.vertices)
        if nv < 16 or nv % 8 or len(me.polygons) != nv // 8 * 6: print('ATMOS tube: unexpected mesh', o.name, nv, len(me.polygons), flush=True); continue
        co = [v.co.copy() for v in me.vertices]; segs = nv // 8
        quads = [co[8 * i:8 * i + 4] for i in range(segs)] + [co[8 * (segs - 1) + 4:8 * segs]]   # each segment's start (sd -/+, bottom/top) + the last one's end
        bm = bmesh.new(); Q = [[bm.verts.new(p) for p in q] for q in quads]
        for i in range(len(Q) - 1):
            a, b, c, d = Q[i]; A, B, C, D = Q[i + 1]
            for f_ in ((a, c, C, A), (b, B, D, d), (a, A, B, b), (c, d, D, C)): bm.faces.new(f_)
        for a, b, c, d in (Q[0], Q[-1]): bm.faces.new((a, b, d, c))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)             # outward: Cycles reads the normal to tell entering from leaving
        bm.to_mesh(me); bm.free(); me.update(); o['tube'] = 1; n_ += 1
        mw = o.matrix_world; W = [[mw @ p for p in q] for q in quads]      # for tube_fade: each quad's centre, top and half width
        cxy = [((a.x + c.x) / 2, (a.y + c.y) / 2) for a, b, c, d in W]; top = [(b.z + d.z) / 2 for a, b, c, d in W]; half = [(a - c).length / 2 for a, b, c, d in W]
        nt = o.data.materials[0].node_tree if o.data.materials and o.data.materials[0].node_tree else None
        v = next((x for x in nt.nodes if x.type in ('PRINCIPLED_VOLUME', 'VOLUME_SCATTER')), None) if nt else None
        if v is None or v.inputs['Density'].links: continue
        d_ = v.inputs['Density']; mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[0].default_value = d_.default_value; mm.inputs[1].default_value = 1.0
        nt.links.new(mm.outputs[0], d_)                                  # constants only: Cycles folds them, the fog stays homogeneous (no ray-marching)
        for i, (s_, base) in enumerate(FOG_SCALED):
            if s_ == d_: FOG_SCALED[i] = (mm.inputs[0], base)
        TUBES[o.name] = (cxy, top, half, mm.inputs[1])
    print('ATMOS fog sleeves as tubes', n_, flush=True)

TUBES = {}                         # sleeve -> (quad centres, quad tops, half widths, its density's fade socket)
def tube_fade(p, near=1.0, far=6.0):
    """A sleeve's top seen edge-on from just below or above it drew a straight thin line across the gorge (k570, k600:
    the camera 2 m under river_mist's top): the sleeve thins smoothly to nothing as the lens nears its top (within
    `far` m, gone at `near`), and comes back as it leaves - no pop from frame to frame."""
    for nm, (cxy, top, half, sock) in TUBES.items():
        i = min(range(len(cxy)), key=lambda j: (cxy[j][0] - p.x) ** 2 + (cxy[j][1] - p.y) ** 2); f = 1.0
        if math.hypot(cxy[i][0] - p.x, cxy[i][1] - p.y) < half[i] + 10.0:
            t = min(1.0, max(0.0, (abs(p.z - top[i]) - near) / (far - near))); f = t * t * (3 - 2 * t)
        if abs(sock.default_value - f) > 1e-3: sock.default_value = f; print(f'ATMOS tube fade {nm} {f:.2f}', flush=True)

def bank_lips(sc, depth=.6):
    """Snow along the river banks' top rims (riverbanks.py stands each rock face .3 m over the snow, its rim ~60 deg
    steep - too steep for the rock's own snow): seen from the river, that bare rim was a thin dark line along the
    gorge (k570, k600). A 'lip' attribute (1 at a column's top, 0 `depth` m below) turns the rim's rock to snow; the
    falls' cliffs share the material but have no 'lip', so stay as they were."""
    import numpy as np
    n_ = 0
    for o in sc.objects:
        if not o.name.startswith('riverbank.') or o.type != 'MESH' or 'lip' in o.data.attributes: continue
        me = o.data; C = me.polygons[0].vertices[3] if len(me.polygons) else 0   # wf.grid_mesh: face 0 = (0, 1, C + 1, C)
        if C < 2 or len(me.vertices) % C: print('ATMOS lip: not a grid', o.name, flush=True); continue
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); Z = co.reshape(-1, C, 3)[..., 2]
        lip = np.clip(1.0 - (Z.max(0)[None, :] - Z) / depth, 0.0, 1.0) ** 2
        me.attributes.new('lip', 'FLOAT', 'POINT').data.foreach_set('value', lip.astype(np.float32).ravel()); n_ += 1
    m = bpy.data.materials.get('fallrock')
    if n_ and m and m.node_tree and not m.node_tree.nodes.get('lip'):
        nt = m.node_tree; mx = next((x for x in nt.nodes if x.type == 'MIX_SHADER' and x.inputs[0].links), None)
        if mx:
            at = nt.nodes.new('ShaderNodeAttribute'); at.name = 'lip'; at.attribute_name = 'lip'
            mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MAXIMUM'; nt.links.new(mx.inputs[0].links[0].from_socket, mm.inputs[0]); nt.links.new(at.outputs['Fac'], mm.inputs[1])
            nt.links.new(mm.outputs[0], mx.inputs[0])
    print('ATMOS bank lips', n_, flush=True)

def fog_mul(k, haze_k=1.0, bank_k=1.0, lake_k=1.0):
    """Fog strength for this shot (the owner: thick as we fly through, light when the frame opens onto a vista); haze_k
    thins the world haze alone (the summit sees 25 km of it, and thinning it all took the fog lakes too); bank_k the rim's
    banks (from a hop's height they lay along the plateau's edge as a dark wall)."""   # the world haze by haze_k alone: a shot's thin mist must not empty the air
    for s_, base in FOG_SCALED: s_.default_value = base * (haze_k if s_ in HAZE_SCALED else k) * (bank_k if s_ in BANK_SCALED else 1.0) * (lake_k if s_ in LAKE_SCALED else 1.0)
    for s_, base in SHAFT_SCALED: s_.default_value = base * lake_k

def no_light(m):
    """A glow seen, never sampled as a lamp: 1.6 M emitting triangles made every frame twice as slow."""
    for o_ in (getattr(m, 'cycles', None), m):
        if o_ is not None and hasattr(o_, 'emission_sampling'): o_.emission_sampling = 'NONE'; return

def rim(sc, az, el, names=('ranges',), color=(1.0, .6, .28)):
    """A thin gold line along the backlit crests (the refs' low sun behind the peaks): where a surface turns edge-on to
    the camera and its normal leans towards the sun, it glows; the slopes that face us stay dark. RIM = strength."""
    k = float(os.environ.get('RIM', 12.0))
    if k <= 0: return
    a, e = math.radians(az), math.radians(el); to_sun = (math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))
    for m in [m for m in bpy.data.materials if m.name.startswith(names) and m.node_tree]:
        nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); src = out.inputs['Surface'].links[0].from_socket
        geo = N('ShaderNodeNewGeometry'); lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5
        pw = N('ShaderNodeMath'); pw.operation = 'POWER'; L(lw.outputs['Facing'], pw.inputs[0]); pw.inputs[1].default_value = 10.0   # edge-on only: a line, not a wash
        dt = N('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L(geo.outputs['Normal'], dt.inputs[0]); dt.inputs[1].default_value = to_sun
        sd = N('ShaderNodeMapRange'); sd.interpolation_type = 'SMOOTHSTEP'; sd.inputs['From Min'].default_value = .3; sd.inputs['From Max'].default_value = .7; L(dt.outputs['Value'], sd.inputs['Value'])
        mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(pw.outputs[0], mu.inputs[0]); L(sd.outputs['Result'], mu.inputs[1])
        mk = N('ShaderNodeMath'); mk.operation = 'MULTIPLY'; L(mu.outputs[0], mk.inputs[0]); mk.inputs[1].default_value = k
        em = N('ShaderNodeEmission'); em.inputs['Color'].default_value = (*color, 1); L(mk.outputs[0], em.inputs['Strength'])
        ad = N('ShaderNodeAddShader'); L(src, ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs['Surface'])
        no_light(m)

def conifers(sc):
    """The spruces' shade deep teal-green, not black: their needles' light through the leaf (translucency) greener and
    stronger, the needle colour a touch more saturated. CONIFER = strength (0 off)."""
    k = float(os.environ.get('CONIFER', 1.0))
    if k <= 0: return
    tr_gain = (1 - .45 * k, 1 + .5 * k, 1 + .25 * k)
    for m in [m for m in bpy.data.materials if m.name.startswith('fir_tree_01_twig') and m.node_tree]:
        nt = m.node_tree
        for n in [n for n in nt.nodes if n.type == 'BSDF_TRANSLUCENT']:
            ci = n.inputs['Color']
            if ci.links:
                mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
                cs = [i for i in mx.inputs if i.type == 'RGBA']; nt.links.new(ci.links[0].from_socket, cs[0]); cs[1].default_value = (*tr_gain, 1)
                nt.links.new([o for o in mx.outputs if o.type == 'RGBA'][0], ci)
            else: ci.default_value = tuple(c * g for c, g in zip(ci.default_value[:3], tr_gain)) + (1,)
        for n in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED' and n.inputs['Base Color'].links]:
            hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1 + .3 * k; hs.inputs['Hue'].default_value = .5 + .02 * k   # a touch towards teal
            nt.links.new(n.inputs['Base Color'].links[0].from_socket, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], n.inputs['Base Color'])

def clouds(sc, az, el):
    """Hero cumulus round the sun (cumulus.py), seen from the middle of the vistas that face it (summit, house)."""
    import cumulus
    shots = sc.get('shots', {}); ps = [Vector(shots[k][0]) for k in ('summit', 'house') if k in shots]
    return cumulus.field(sc, az, el, sum(ps, Vector()) / len(ps) if ps else Vector((0.0, 250.0, 0.0)))

def focus(sc, cam, fstop=11.0, near=15.0):
    """Depth of field focused on what the frame's centre sees, never nearer than `near` (vistas: deep, no miniature)."""
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fstop
    hit, loc, *_ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), cam.matrix_world.translation, cam.matrix_world.to_3x3() @ Vector((0, 0, -1)))
    cam.data.dof.focus_distance = max((loc - cam.matrix_world.translation).length, near) if hit else 1000.0

def apply(sc, cam=None, sun_az=None, sun_el=None, exposure=None):
    """The whole rig. sun_az / sun_el default to SUN_AZ / SUN_EL in the environment, else -28 / 11."""
    az = float(sun_az if sun_az is not None else os.environ.get('SUN_AZ', -28))   # over the house and the summit view
    el = float(sun_el if sun_el is not None else os.environ.get('SUN_EL', 11))    # low: long blue shadows (the stations sit high)
    import time; t_ = [time.time()]
    def T(label):                                                      # PROFILE: which step of the rig takes the setup's 36 s
        if os.environ.get('PROFILE'): print(f'TIME   atmos {label}: {time.time() - t_[0]:.1f} s', flush=True)
        t_[0] = time.time()
    s = sun(sc, az, el); T('sun')
    if os.environ.get('SKY'):
        e_img = sky(sc, os.environ['SKY'], az, float(os.environ.get('SKY_STRENGTH', .385)))
        if os.environ.get('SKY_SUN'): el = e_img; move_sun(sc, az, el)   # the lamp stands where the photo's sun is (SKY_TURN must stay 0)
    T('sky'); sky_tint(sc); T('sky_tint')
    if not os.environ.get('SKY_SUN'): sun_disc(sc, az, el)                # with the photo's own sun kept, no second disc
    cycles(sc); T('cycles'); haze(sc, float(os.environ.get('HAZE_D0', 1e-4)), float(os.environ.get('HAZE_H', 800))); T('haze'); lakes(sc); T('lakes'); banks(sc); T('banks'); mist(sc); T('mist'); ng = grade(sc); T('grade')   # research: thick enough at the ranges' height (scale height 800 m; 2.5e-4 x 1.2 km milked everything)
    depth_fog(sc, ng, level=float(os.environ.get('DFOG_L', 1.1))); T('depth_fog')
    if os.environ.get('CLOUDS', '0') != '0': clouds(sc, az, el)        # after cycles(): the clouds need their volume bounces (off until the cloud stage passes)
    sc.view_settings.view_transform = 'AgX'
    for look in (os.environ.get('LOOK', 'AgX - High Contrast'), 'AgX - Medium High Contrast', 'Medium High Contrast'):   # Punchy darkened the sky into dusk
        try: sc.view_settings.look = look; break
        except TypeError: pass
    sc.view_settings.exposure = exposure if exposure is not None else float(os.environ.get('EXPOSURE', .4))   # lit snow below white, so AgX keeps its gold
    return dict(sun=s, grade=ng, az=az, el=el)
