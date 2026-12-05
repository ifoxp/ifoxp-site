# Stage 7, light and grade: opens the built zone (out/blockout/art_scene.blend, made by `ART_SAVE=1 blockout.py -- art`)
# and renders its shots under a light preset, so a light round costs only the renders, never the build.
#
#   blender -b out/blockout/art_scene.blend -P light.py -- [preset] [shot,shot...]   # -> out/light/<preset>_<shot>.png
#   presets: base (the scene as built); gold (low warm sun from the side, cool sky, bloom, teal/gold grade, vignette, DOF)
#   env: SAMPLES (24), HALF=1 (960 x 432 for rounds), SUN_AZ / SUN_EL (degrees: azimuth from +y towards +x, elevation)
import bpy, sys, os, time, math, json
T_START = time.time()
def T(label):                                                         # PROFILE: where the minutes before a render go (the clock, and since light.py began)
    if os.environ.get('PROFILE'): print(f'TIME {time.strftime("%H:%M:%S")} {time.time() - T_START:6.1f} s  {label}', flush=True)
T('light.py starts (the blend read, ranges, routeshots, clearline, lenshide before this)')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import atmos, lib
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
CHECK = bool(ARGS) and ARGS[0] == 'check'                           # `-- check <preset>`: render every shot and measure it
if CHECK: ARGS = ARGS[1:]
PRESET = ARGS[0] if ARGS else 'base'
ONLY = ARGS[1].split(',') if len(ARGS) > 1 else None
OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'light'); os.makedirs(OUT, exist_ok=True)

sc = bpy.context.scene; cam = sc.camera
if not lib.use_gpu(sc): raise SystemExit('NO GPU: the RTX 5070 was not found; refusing to render on the CPU')   # OptiX on the RTX 5070 + persistent data: the saved file had no device in the prefs, so every stage 7 frame rendered on the CPU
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
    try: sock(gl, 'Type').default_value = 'Fog Glow'
    except Exception as e: print('glare type', e)
    for n_, v_ in (('Threshold', 1.0), ('Smoothness', .6), ('Clamp', True), ('Maximum', 6.0), ('Strength', bloom), ('Size', .6), ('Quality', 'High')):   # a clamp: the sun's hot spot can't flood the frame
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
    so.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler(); so.data.color = (1.0, .72, .47); so.data.energy = 6.5; so.data.angle = math.radians(.53)   # ~4000 K, the real sun's disc: crisp shadows
    turn = math.atan2(to_sun.x, to_sun.y) - math.atan2(old.x, old.y)                     # the photographed sky follows its sun
    for n in sc.world.node_tree.nodes:
        if n.type == 'MAPPING': n.inputs['Rotation'].default_value[2] -= turn
    wn = sc.world.node_tree; bg = next(n for n in wn.nodes if n.type == 'BACKGROUND'); src = bg.inputs['Color'].links[0].from_socket
    tint = wn.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; [i for i in tint.inputs if i.name == 'Factor'][0].default_value = 1.0   # the sky's fill cooler: blue shadows on the snow
    wn.links.new(src, [i for i in tint.inputs if i.name == 'A' and i.type == 'RGBA'][0]); [i for i in tint.inputs if i.name == 'B' and i.type == 'RGBA'][0].default_value = (.82, .93, 1.15, 1)
    wn.links.new([o for o in tint.outputs if o.type == 'RGBA'][0], bg.inputs['Color'])
    ps = [Vector(p_) for p_, _ in sc['shots'].values()]; lo = Vector([min(v[i] for v in ps) for i in range(3)]); hi = Vector([max(v[i] for v in ps) for i in range(3)])
    bpy.ops.mesh.primitive_cube_add(size=1); hz = bpy.context.active_object; hz.name = 'wood_haze'   # thin haze where the camera flies: the sun's shafts through the trees
    hz.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + 4); hz.scale = (hi.x - lo.x + 160, hi.y - lo.y + 160, 40)
    hm = bpy.data.materials.new('wood_haze'); hm.use_nodes = True; ht = hm.node_tree; ht.nodes.clear(); vo = ht.nodes.new('ShaderNodeVolumeScatter'); ho = ht.nodes.new('ShaderNodeOutputMaterial')
    vo.inputs['Density'].default_value = float(os.environ.get('WOOD_HAZE', .0025)); vo.inputs['Anisotropy'].default_value = .55; vo.inputs['Color'].default_value = (.85, .9, 1.0, 1)
    ht.links.new(vo.outputs[0], ho.inputs['Volume']); hz.data.materials.append(hm); hm.cycles.volume_step_rate = 4
    grade(sc)
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 11.0      # vistas: deep focus, never a miniature

def measure(path, name, dt):
    """The plan's guards on a rendered frame: no clipped snow, a real spread of light, blue shadows on snow, a sane time."""
    import numpy as np
    im = bpy.data.images.load(path); W_, H_ = im.size; px = np.array(im.pixels[:], np.float32).reshape(H_, W_, 4)[..., :3]; bpy.data.images.remove(im)
    lum = px @ np.array([.2126, .7152, .0722], np.float32); bad = []
    clip = float((lum > .98).mean())
    if clip > .005: bad.append(f'{name}: {clip:.1%} of the frame clipped')
    p10, p90 = np.percentile(lum, (10, 90))
    if p90 - p10 < .35: bad.append(f'{name}: flat, p90-p10 {p90 - p10:.2f}')
    mx, mn = px.max(-1), px.min(-1); snow = (lum > .15) & ((mx - mn) / np.maximum(mx, 1e-4) < .25)   # pale, nearly grey: snow and its shadows
    snow[int(H_ * .6):] = False                                          # the lower 60% only (pixel rows run bottom-up): no sky, no far fog
    if snow.sum() > 500:
        sl = lum[snow]; dark = snow & (lum < np.percentile(sl, 33)); br = float((px[dark][:, 2] / np.maximum(px[dark][:, 0], 1e-4)).mean())
        if br < 1.08: bad.append(f'{name}: snow shadows grey, blue/red {br:.2f}')
    if os.environ.get('HALF') and dt > 60: bad.append(f'{name}: {dt:.0f} s a shot')
    print('MEASURE', name, f'clip {clip:.2%} spread {p90 - p10:.2f} time {dt:.0f}s', flush=True); return bad

BAD = []; RIG = {}
FOG = {'summit': 1.0, 'house': float(os.environ.get('HOUSE_FOG', .1)), 'f120': 1.4, 'f430': 1.0, 'f600': 1.0}   # wood ~8e-3: denser only scatters the blue fill (canopy shade) -> navy
EXPO = {'falls': .3, 'summit': -.35, 'house': -.05, 'f120': .05, 'f430': .2, 'f600': .2, 'gorge': .3, 'tower': .3, 'wide': .3, 'side': .3, 'west': .3, 'stones': -.45, 'portal': .1, 'hut': .1}   # a warm key a stop over the fill: the snow cream, not white   # +1 stop on the old values: those were tuned on frames a muted Sun Beams node had doubled
SUNK = {'f120': 1.15}                                               # the forest's sun stronger: gold pools, not grey
HAZEK = {'house': float(os.environ.get('HOUSE_HAZE', .5))}                                                          # the world haze alone, per shot (thinner only if a shot sees far past 6 km)
DFOG = {'f120': .2, 'stones': .2, 'summit': float(os.environ.get('VISTA_AIR', 0)), 'house': float(os.environ.get('VISTA_AIR', 0))}   # the vistas too: aerial perspective, blue-grey past the near ground (the refs: all far forms lift into the air)
VOLB = {k: int(os.environ.get('VISTA_VB', 2)) for k in ('summit', 'house')}   # volume bounces: the vistas' fog banks soft (single scatter lit them as glowing rims); the passes none (they warmed the wood's shade)
VOLB['falls'] = 1                                                   # the spray lit by the sky too, not only by the sun it rarely sees
DRANGE = {'summit': (350.0, 6000.0), 'house': (150.0, 4000.0), 'stones': (45.0, 500.0)}   # warm air between the trunks; the stones: hill, bridge and tower drop back (the critic: no depth)
PITCH = {'house': 4.0, 'summit': float(os.environ.get('SUMMIT_PITCH', 3 if PRESET == 'film' else 0))}                                              # degrees the camera tilts up: the sun off the top edge, the hero cloud whole
VSUN = {}                                                           # the vistas' sun, per frame, when one needs it moved
SKYK = {'house': float(os.environ.get('HOUSE_SKY', .8))}                                              # more sky fill: the house's shadowed snow pale blue, not navy   # per shot: vistas darker (gold kept), passes brighter (sunny)
SUN = {'f120': (60, 22), 'f430': (60, 22), 'f600': (60, 22)}
STATIONS5 = ('gorge', 'tower', 'stones', 'portal', 'wide', 'side', 'west', 'falls', 'hut') + tuple(f'r{k}' for k in range(1, 8))   # r1..r7: the flight through the tower and over the bridge                   # stage 5's station stills (place.py adds them): they look north,
SUN.update({f'r{k}': (160, 30) for k in range(1, 8)}); SUN.update({'falls': (205, 30), 'gorge': (160, 30), 'tower': (160, 30), 'wide': (160, 30), 'side': (150, 30), 'west': (160, 30), 'stones': (130, 20), 'portal': (130, 16), 'hut': (110, 18)})   # hut = the site's house station from the ground (siteshots.py)   # behind the camera's right shoulder, raking; high enough to reach into the gorge (14 deg left it in night)
LENS = {'falls': 24.0, 'wide': 30.0, 'side': 30.0, 'west': 30.0, 'gorge': 28.0, 'tower': 30.0, 'stones': 32.0, 'portal': 35.0}   # the film camera is 20 mm (the vistas): a 7 m door at 30 m came out a speck
if os.environ.get('SUMMIT_LENS'): LENS['summit'] = float(os.environ['SUMMIT_LENS'])
if 'shot_lens' in sc: LENS.update(sc['shot_lens'].to_dict())                 # siteshots.py: the site's station cameras bring their own lenses   # vista.py's variants of frame 900
SUNRGB = {k: (1.0, .91, .78) for k in ('f120', 'f430', 'f600') + STATIONS5}       # the passes' high sun ~5000 K (the vistas' 3200 K amber turned the wood's snow to sand)
FILLRGB = {k: (.66, .8, 1.12) for k in ('f120', 'f430', 'f600') + STATIONS5}      # and a clearly blue sky in their shade       # per chapter; the vistas keep the rig's sun (-28 / 11, in frame)   # per shot; in the film this becomes a curve keyed along the scroll
def film(sc):
    """The film's rig (atmos.py), deep focus for the zone's vistas."""
    RIG.update(atmos.apply(sc, cam)); cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 11.0; T('film: atmos.apply')
    wood = [Vector(sc['shots'][k][0]) for k in ('f120', 'house') if k in sc['shots']]   # the wood the film flies through
    atmos.shafts(sc, wood); T('film: shafts'); atmos.snow(sc); T('film: snow')
    import backdrop; RIG['clip'] = cam.data.clip_end; RIG['ridges'] = bool(backdrop.ridges(sc, (RIG['az'], RIG['el']))); T('film: ridges')
    if not os.environ.get('NOTUBE'): atmos.tube_sleeves(sc)        # the gorge's stepped fog boxes as one tube
    atmos.bank_lips(sc); T('film: tubes, bank lips')                 # snow on the river banks' bare top rims (a thin dark line along the gorge)
    if os.environ.get('SOFT_FOG'): atmos.soft_box(sc)             # off: a textured density makes the fog heterogeneous, every frame +20 s
    atmos.rim(sc, RIG['az'], RIG['el']); atmos.conifers(sc); T('film: rim, conifers')                    # gold on the backlit crests; teal-green, not black, in the spruces   # the ranges behind the ranges, lighter and bluer

FILM_ENV = {'SKY': 'kloppenheim_06_puresky', 'SKY_SUN': '1', 'SKY_EL': '12', 'SKY_STRENGTH': '.385', 'SUMMIT_PITCH': '3'}   # the owner's sky (2026-11-27): its own sun behind a cloud, rays
if PRESET == 'film':
    for k_, v_ in FILM_ENV.items(): os.environ.setdefault(k_, v_)
PRESETS = {'base': lambda sc: None, 'gold': gold, 'film': film}
T('presets defined'); PRESETS[PRESET](sc); T(f'preset {PRESET} done')
for o_ in (sc.objects if os.environ.get('HIDE') else ()):           # tests: HIDE=fog_low,river_mist hides those (by name prefix)
    if o_.name.startswith(tuple(os.environ['HIDE'].split(','))): o_.hide_render = True
HUT_FIRS = 'tree.628,tree.942,tree.262,tree.752,tree.780,tree.1011,tree.568,tree.712,tree.231,tree.2332,tree.2375,tree.2642,tree.884'   # the firs on
HUT_FIRS += ',tree_stump_01.tree_stump_01.039'                          # the summit's black "triangle" over the fog right of the falls (tripix.py: 47 m off the lens)
for o_ in sc.objects:                                                   # the slope between the summit and the hut: it hid whole under them (the owner,
    if o_.name in os.environ.get('HIDE_EXACT', HUT_FIRS).split(','):  # 2026-12-04; hutpix.py: hidden one by one, 0 -> 98 of 1620 rays reach the hut);
        for c_ in [o_, *o_.children_recursive]: c_.hide_render = True  # every render - one world; after hopshots: the hop paths stay
if float(os.environ.get('TRIM_FAR', 0)):                            # the far cover past TRIM_FAR m off the valley: plants 3-4 km out on the far land
    import bmesh                                                        # specked the plain over the ranges from the summit (the owner, 2026-12-04)
    for o_ in sc.objects:
        if o_.type != 'MESH' or not o_.data.name.startswith('sfill.pts.'): continue
        bm = bmesh.new(); bm.from_mesh(o_.data); mw_ = o_.matrix_world; R_ = float(os.environ['TRIM_FAR'])
        gone = [v for v in bm.verts if math.hypot(*((mw_ @ v.co).xy - Vector((0.0, 170.0)))) > R_]
        if gone: bmesh.ops.delete(bm, geom=gone, context='VERTS'); bm.to_mesh(o_.data); print('TRIM_FAR', o_.name, len(gone), 'of', len(gone) + len(bm.verts), flush=True)
        bm.free()
cam.rotation_mode = 'QUATERNION'
PASS_DIR = None
if os.environ.get('PASSES'): import passes; PASS_DIR = passes.setup(sc)   # depth, emission, object index for the site (final stills and hops)
if os.environ.get('PROFILE'):                                       # where a frame's time goes: each change of Blender's render status, timed
    _pf = {'k': None, 't0': time.time()}
    def _stats(st):
        st = st.split('|')[-1].strip(); k_ = ''.join(c for c in st if not c.isdigit())[:28]
        if k_ != _pf['k']: _pf['k'] = k_; print(f'PROF {time.time() - _pf["t0"]:7.1f} s  {st[:90]}', flush=True)
    bpy.app.handlers.render_stats.append(_stats); print(f'PROF setup done after {time.time() - T_START:.1f} s', flush=True)
if os.environ.get('NOVOL'):                                         # profiling: what each part costs
    for vl_ in sc.view_layers: vl_.use_volumes = False
if os.environ.get('NOCOMP'): sc.render.use_compositing = False
if os.environ.get('NOCLEAN') and 'clean' in sc.view_layers: atmos.dfog = lambda sc_, k: None; sc.view_layers['clean'].use = False
sc.cycles.samples = int(os.environ.get('SAMPLES', 24)); sc.cycles.use_denoising = True
PERF = set(filter(None, os.environ.get('PERF', '').split(',')))        # render economy, measured on flight frames (the owner: as good, much faster)
if 'tex2k' in PERF: sc.render.use_simplify = True; sc.cycles.texture_limit_render = '2048'   # image textures at most 2k in the render: the scans' 4-8k ate the VRAM
if 'tex1k' in PERF: sc.render.use_simplify = True; sc.cycles.texture_limit_render = '1024'
if 'nolamp' in PERF:                                                   # a glow seen, never sampled as a lamp (atmos.no_light): the ground's, the water's and
    LAMPS = ('coal', 'char', 'spark', 'flame', 'fire', 'sign', 'glyph', 'line', 'portal')   # the runes' emission made the light tree 1 009 425 emitters
    nl_ = [m.name for m in bpy.data.materials if m.node_tree and not m.name.lower().startswith(LAMPS)   # (Cycles' log, k570) - every frame sampled them all;
           and any(n.type == 'EMISSION' or (n.type == 'BSDF_PRINCIPLED' and (n.inputs['Emission Strength'].links or n.inputs['Emission Strength'].default_value > 0)) for n in m.node_tree.nodes)]
    for n_ in nl_: atmos.no_light(bpy.data.materials[n_])           # the fires, sparks, signs and glyphs still light their corners
    print('PERF nolamp', len(nl_), nl_[:12], flush=True)
if PERF & {'nofill', 'nofar'}:                                         # profiling the dressed world: stationfill's pieces (nofill) / only its instanced far cover (nofar)
    def _fill(o_):
        while o_ is not None:
            if o_.name == 'site.stationfill': return True
            o_ = o_.parent
        return False
    n_ = 0
    for o_ in sc.objects:
        if o_.name.startswith('sfill.far.') or ('nofill' in PERF and _fill(o_)): o_.hide_render = True; n_ += 1
    print('PERF hid', n_, 'fill objects', flush=True)
if 'sub3' in PERF:                                                     # post.v11's subdivision at 4 levels: 7 k -> 1.86 M triangles; 3 is as smooth on screen
    for o_ in sc.objects:
        for m_ in (m_ for m_ in getattr(o_, 'modifiers', []) if m_.type == 'SUBSURF' and m_.render_levels > 3): m_.render_levels = 3; print('PERF sub3', o_.name, flush=True)
if 'adaptive' in PERF: sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(os.environ.get('ADAPT', .02))
if 'scramble' in PERF: sc.cycles.auto_scrambling_distance = True       # neighbouring pixels share random numbers: coherent rays, a GPU works them faster
if 'volstep' in PERF: sc.cycles.volume_step_rate = float(os.environ.get('VOLSTEP', 4.0))   # longer ray-march steps through the soft fog
if 'nomb' in PERF: sc.render.use_motion_blur = False                    # a still has no motion to blur; the flight's own render turns it back on
if 'cull' in PERF:                                                     # small scatter outside the view is not built at all (its shadow off-frame never shows)
    def _in_site(o_):                                                  # a building's own pieces stay (their shadows and the stations' stills)
        while o_ is not None:
            if o_.name.startswith('site.') and o_.name not in ('site.fill', 'site.river', 'site.rapids') + WIDE: return True
            o_ = o_.parent
        return False
    WIDE = ('site.broken', 'site.stationfill') if 'cullwide' in PERF else ()   # cullwide: the broken wood and the dressing at any size - 12 + 6 M unique
    def _wide(o_):                                                     # triangles, all of them built for every frame (k570 sees none of the broken wood)
        while o_ is not None:
            if o_.name in WIDE: return True
            o_ = o_.parent
        return False
    sc.cycles.use_camera_cull = True; sc.cycles.camera_cull_margin = .15; sc.cycles.use_distance_cull = True; sc.cycles.distance_cull_margin = 60.0 if WIDE else 40.0; n_ = 0
    for o_ in sc.objects:
        if o_.type in ('MESH', 'CURVE') and not o_.hide_render and (max(o_.dimensions) < 6.0 or _wide(o_)) and not _in_site(o_):
            o_.cycles.use_camera_cull = True; o_.cycles.use_distance_cull = True; n_ += 1
    print('PERF culling', n_, 'small pieces', flush=True)
if os.environ.get('MEMLOG'):                                           # Cycles' own memory figures, every MEMLOG seconds while it renders
    _ml = {'t': 0.0}
    def _mem(st):
        if 'Peak' in st and time.time() - _ml['t'] > float(os.environ['MEMLOG']): _ml['t'] = time.time(); print('MEM', st[:220], flush=True)
    bpy.app.handlers.render_stats.append(_mem)
if os.environ.get('RES'): sc.render.resolution_x, sc.render.resolution_y = map(int, os.environ['RES'].split('x'))   # RES=1920x1080: the site's Full HD frame
if os.environ.get('HALF'): sc.render.resolution_percentage = 50
SHOT_EXPO = sc['shot_expo'].to_dict() if 'shot_expo' in sc else {}
SHOT_WHITE = sc['shot_white'].to_dict() if 'shot_white' in sc else {}          # flightcam.py's flash, stops per k-frame (routeshots.py FLIGHT_CAM=1)
T('render settings done (perf, culling)')
HOPMIX = json.loads(sc['hop_mix']) if 'hop_mix' in sc else {}          # hopshots.py: {shot: [from, to, t]} - the look blended along a hop
CLIPF = sc['clip_frames'].to_dict() if 'clip_frames' in sc else {}   # a station clip's frame -> its scene frame (portalclip.py)
F0 = sc.frame_current                                                  # the stations' frame (114: the portal built); a hop's frame i is F0 + i
def _want(n_): return not ONLY or n_ in ONLY or any(o_.endswith('*') and n_.startswith(o_[:-1]) for o_ in ONLY)   # H.stones-tower.* : a whole hop
RESUME = os.environ.get('RESUME')                                       # the final hops stopped and started again (the owner plays on the PC):
_BLENDED = set(open(os.path.join(os.environ.get('FF_ROOT', '.'), 'out/site/hopblend_done.txt'), encoding='utf-8').read().split()) if RESUME and os.path.exists(os.path.join(os.environ.get('FF_ROOT', '.'), 'out/site/hopblend_done.txt')) else set()
def _done(n_):                                                          # a frame saved since the final began is not rendered again, nor a twin
    if not RESUME: return False                                         # hopblend.py has already dissolved in and deleted
    f_ = os.path.join(OUT, f'{PRESET}_{n_}.png'); t_ = os.path.join(os.environ.get('FF_ROOT', '.'), RESUME)
    return f'{PRESET}_{n_}' in _BLENDED or (os.path.exists(f_) and os.path.getsize(f_) > 0 and os.path.getmtime(f_) > os.path.getmtime(t_))
def _portal_frame(shot_name):
    fallen_ = int(os.environ.get('PORTAL_FALLEN', 0))
    if shot_name.startswith('C.'): return None if shot_name.split('.')[1] == 'portal' else fallen_   # its own clips: as their script sets it
    if not shot_name.startswith('H.'): return None                     # the stills and the flight: as rendered (the summit still patched: STATUS)
    hop_, i_ = shot_name[2:].rstrip('~').rsplit('.', 1)
    if hop_.startswith('portal-'): return max(fallen_, F0 - int(int(i_) * float(os.environ.get('PORTAL_UNRISE', 3))))
    return fallen_
def portal_hold(shot_name):                                          # (the owner, 2026-12-05) the portal lies fallen until the visitor arrives: every hop
    f_ = _portal_frame(shot_name)                                       # and every other station's clip sees it at frame PORTAL_FALLEN (0) while the world
    if f_ is None: return []                                            # moves on (F0 + i); a hop OUT of it sees it fall apart again behind the lens (its
    root_ = sc.objects.get('site.portal')                               # rise played back, PORTAL_UNRISE frames a hop frame). Each animated block of the portal
    if not root_: return []                                             # (pieces, door, materials, lights) is evaluated there, then its action set aside so
    f_now = sc.frame_current; sc.frame_set(f_); blocks_ = []            # the frame change leaves it
    for o_ in [root_, *root_.children_recursive]:
        blocks_ += [o_, o_.data] + [b_ for s_ in o_.material_slots if s_.material for b_ in (s_.material, s_.material.node_tree)]
    held = []
    for b_ in dict.fromkeys(b_ for b_ in blocks_ if b_ is not None and getattr(b_, 'animation_data', None) and b_.animation_data.action):
        ad_ = b_.animation_data; held.append((ad_, ad_.action, getattr(ad_, 'action_slot', None))); ad_.action = None
    sc.frame_set(f_now); print('PORTAL held at', f_, shot_name, len(held), 'blocks', flush=True)
    return held
def portal_release(held):
    for ad_, act_, slot_ in held:
        ad_.action = act_
        if slot_ is not None and hasattr(ad_, 'action_slot'): ad_.action_slot = slot_
for name, (p_, q_) in sc['shots'].items():
    if not _want(name): continue
    if _done(name): print('RESUME skip', name, flush=True); continue
    T(f'shot {name}: prep starts')
    shot_name = name                                                # the flight's frames after the flash cut are the summit view settling: they take its look
    if name[:1] == 'k' and name[1:].isdigit() and int(name[1:]) >= int(os.environ.get('FLASH_CUT', 858)): name = 'summit'
    if shot_name.startswith('C.'): name = shot_name.split('.')[1]      # a station's clip frame (C.<station>.<clip>.<iii>, e.g. portalclip.py): its station's look
    hop_ = HOPMIX.get(shot_name)
    if hop_: name = hop_[0] if (hop_[2] < .5) != shot_name.endswith('~') else hop_[1]   # a hop frame: what shows and hides from the nearer station (its numbers
    if hop_: sc.frame_set(F0 + int(shot_name.rsplit('.', 1)[1].rstrip('~')))   # blended below); a '~' twin from the farther one - hopblend.py dissolves the two (the summit's
                                                                    # far rings and clip: switched at mid-hop the ranges popped); the world moves along a hop (the owner)
    held_ = portal_hold(shot_name)
    if shot_name in CLIPF: sc.frame_set(int(CLIPF[shot_name]))       # its own scene frame (sc['clip_frames']), then the clip script's own touch (its shot_hook)
    if bpy.app.driver_namespace.get('shot_hook'): bpy.app.driver_namespace['shot_hook'](sc, shot_name)
    RIG.setdefault('lens', cam.data.lens); cam.data.lens = LENS.get(shot_name, LENS.get(name, RIG['lens']))   # a hop frame's own blended lens (hopshots.py)
    cam.location = Vector(p_); cam.rotation_quaternion = Quaternion(q_) @ Quaternion((1, 0, 0), math.radians(PITCH.get(shot_name, 0.0))); bpy.context.view_layer.update()   # the matrix the rays are aimed with (stale: a streak off the last shot's sun)
    look_ = 'k*' if name[:1] == 'k' and name[1:].isdigit() else shot_name if hop_ else name   # the flight's frames share one look: set it once, not before every frame (each set re-synced Cycles: 5-15 s of idle GPU a frame)
    same = RIG.get('look') == look_; RIG['look'] = look_
    if RIG:                                                        # the sun of this chapter: low in frame at the vistas, high and raking in the passes
        saz, sel = tuple(map(float, os.environ['SUN_OVR'].split(','))) if os.environ.get('SUN_OVR') else SUN.get(name, VSUN.get(name, (RIG['az'], RIG['el'])))   # SUN_OVR='az,el': try a sun on every shot
        if not same: atmos.move_sun(sc, saz, sel)
        atmos.beams(sc, cam, saz, sel)
        if name in SUN or os.environ.get('NOBEAMS') or look_ == 'k*': atmos.beams(sc, cam, saz, -90)   # the passes and the flight: no rays (with the sun just off frame they drew dark lines across the sky)
        RIG.setdefault('expo0', sc.view_settings.exposure); sc.view_settings.exposure = EXPO.get(name, RIG['expo0']) + float(os.environ.get('EXPO_SHIFT', 0)) + float(SHOT_EXPO.get(shot_name, 0.0))   # from the rig's, never the last shot's (the flash would pile up)
        so_ = bpy.data.objects.get('sun'); RIG.setdefault('energy', so_.data.energy)
        if not same: so_.data.energy = RIG['energy'] * SUNK.get(name, 1.0); so_.data.color = SUNRGB.get(name, atmos.SUN_COLOR); atmos.set_fill(FILLRGB.get(name, atmos.FILL_TINT))
        for w_ in atmos.WHITE: w_.default_value = float(SHOT_WHITE.get(shot_name, 0.0))
        for b_ in (atmos.SKY_BLUR if not same else ()): b_.default_value = (0.0, 0.0) if name in SUN else (float(os.environ.get('SKY_SOFT', 5.0)),) * 2
        if look_ == 'k*' and not same:                              # the flight: the photo sky's grain softened, no crisp clean sky (the menu's look starts at the cut)
            for b_ in atmos.SKY_BLUR: b_.default_value = (3.0, 3.0)
        for c_ in (atmos.CLEAN if not same else ()): c_.default_value = 0.0 if look_ == 'k*' else float(os.environ.get('CLEAN_SKY', 0))
        bg_ = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); RIG.setdefault('sky', bg_.inputs['Strength'].default_value)
        if not same: bg_.inputs['Strength'].default_value = RIG['sky'] * SKYK.get(name, 1.0)
    if RIG.get('ridges'): import backdrop; cam.data.clip_end = backdrop.CLIP if name in ('summit', 'house') else RIG['clip']   # the far rings: the vistas only
    if RIG.get('ridges') and not same:                             # the ranges' copy cut for the summit's eye shows its cut face from anywhere else (a dark slab over the falls)
        for o_ in [o_ for o_ in sc.objects if o_.name.endswith('_cut')]:
            vista_ = name in ('summit', 'house'); o_.visible_camera = vista_; src_ = sc.objects.get(o_.name[:-4])
            if src_: src_.visible_camera = not vista_
        for o_ in sc.objects:
            if o_.name.startswith('ridge') and not o_.name.endswith('_cut'): o_.visible_camera = name in ('summit', 'house')   # the rings round the summit's eye: half cut by a pass's clip they stood as a slab in the sky
    if RIG and not same: import cumulus; cumulus.show(sc, (name not in SUN or (hop_ and any(e_ not in SUN for e_ in hop_[:2]))) and look_ != 'k*')   # a hop: the clouds all along if either end has them   # the flight under the summit: no cloud plane (from the valley it showed edge-on as a line across the sky, k600/k810)
    for o_ in (sc.objects if not same else ()):
        if o_.name.startswith('shafts'): o_.hide_render = name == 'summit' and not hop_   # the wood's sun shafts read from the summit as a glowing blot (the owner)
        if o_.name.startswith('fog_lakes'): o_.hide_render = name == 'summit' and not hop_   # its box's edge passes 20-40 m from the summit's lens: a pale wedge and a dark wisp in the corner (a hop fades both: lake_k)
    if RIG and not same: sc.cycles.volume_bounces = max(VOLB.get(e_, 0) for e_ in (hop_[:2] if hop_ else (name,))); sc.cycles.max_bounces = 8 + sc.cycles.volume_bounces            # clouds only at the vistas (the passes see no sky)
    T(f'shot {name}: look set'); atmos.tube_fade(cam.location)                                  # the gorge's fog sleeves thin as the lens nears their tops (edge-on, a line across the frame)
    if look_ == 'k*':                                              # a fog box whose face passes within 8 m of the lens shows that face edge-on as
        for o_ in sc.objects:                                         # a dark line across the sky (k600, k810): such a box sits this frame out
            if o_.type != 'MESH' or not o_.name.startswith(('fog_low', 'fog_mid', 'river_mist', 'fog_lakes')) or o_.name.startswith(tuple(filter(None, os.environ.get('HIDE', '').split(',')))) and os.environ.get('HIDE'): continue
            lc = o_.matrix_world.inverted() @ cam.location; bb = [Vector(b_) for b_ in o_.bound_box]
            lo_, hi_ = Vector([min(b_[i] for b_ in bb) for i in range(3)]), Vector([max(b_[i] for b_ in bb) for i in range(3)])
            sc_ = o_.matrix_world.to_scale(); near = min(min(abs(lc[i] - lo_[i]), abs(hi_[i] - lc[i])) * sc_[i] for i in range(3))
            inside = all(lo_[i] - 8 / sc_[i] < lc[i] < hi_[i] + 8 / sc_[i] for i in range(3))
            hide_ = inside and near < 8.0
            if o_.hide_render != hide_: o_.hide_render = hide_
    if RIG and look_ == 'k*':                                      # the climb out of the valley: its fog boxes thin away (flown 3 m past, their faces drew lines in the sky); back at the cut, under the flash
        kf_ = int(shot_name[1:]); fk_ = 1.0 - min(1.0, max(0.0, (kf_ - 795) / 35.0))
        if RIG.get('fogk') != fk_: RIG['fogk'] = fk_; atmos.fog_mul(FOG.get(name, 1.0) * fk_, HAZEK.get(name, 1.0))
    elif RIG: RIG['fogk'] = None
    if RIG and not same: atmos.fog_mul(FOG.get(name, 1.0), HAZEK.get(name, 1.0)); atmos.dfog(sc, float(os.environ.get('DFOG', DFOG.get(name, 0.0))), *DRANGE.get(name, (40.0, 200.0)))                      # thick in the passes, light on the vistas
    if hop_ and RIG:                                                # the hop's light: every number from one station's to the next's (no jump at mid-hop)
        a_, b_, t_ = hop_[:3]
        def mix_(D, dflt):
            va, vb = D.get(a_, dflt), D.get(b_, dflt)
            return va + (vb - va) * t_ if isinstance(va, (int, float)) else tuple(x + (y - x) * t_ for x, y in zip(va, vb))
        def sun_(k_): return SUN.get(k_, VSUN.get(k_, (RIG['az'], RIG['el'])))
        sa_, sb_ = sun_(a_), sun_(b_); daz = (sb_[0] - sa_[0] + 180) % 360 - 180
        saz, sel = sa_[0] + daz * t_, sa_[1] + (sb_[1] - sa_[1]) * t_; atmos.move_sun(sc, saz, sel)
        atmos.beams(sc, cam, saz, sel if any(e_ not in SUN for e_ in (a_, b_)) and not os.environ.get('NOBEAMS') else -90)   # all along the hop, or none
        sc.view_settings.exposure = mix_(EXPO, RIG['expo0']) + float(os.environ.get('EXPO_SHIFT', 0))
        so_ = bpy.data.objects.get('sun'); so_.data.energy = RIG['energy'] * mix_(SUNK, 1.0); so_.data.color = mix_(SUNRGB, tuple(atmos.SUN_COLOR))
        atmos.set_fill(mix_(FILLRGB, tuple(atmos.FILL_TINT))); bg_.inputs['Strength'].default_value = RIG['sky'] * mix_(SKYK, 1.0)
        atmos.fog_mul(mix_(FOG, 1.0), mix_(HAZEK, 1.0), 1.0 - min(1.0, hop_[3] / 40.0) if len(hop_) > 3 else 1.0, 1.0 - (t_ if b_ == 'summit' else 1.0 - t_ if a_ == 'summit' else 0.0)); atmos.dfog(sc, mix_(DFOG, 0.0), *mix_(DRANGE, (40.0, 200.0)))   # the rim's banks thin as the hop climbs (hop_[3]: metres over the line)
    T(f'shot {name}: fog rules done')
    if cam.data.dof.use_dof:                                       # focus on what sits in the middle of the frame
        hit, loc_, *_ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), cam.location, cam.rotation_quaternion @ Vector((0, 0, -1)))
        cam.data.dof.focus_distance = max((loc_ - cam.location).length, 15.0) if hit else 1000.0   # never on a post a step away
    T(f'shot {name}: focus done, render starts')
    sc.render.filepath = os.path.join(OUT, f'{PRESET}_{shot_name}.png'); t0 = time.time()
    if not os.environ.get('MEASURE_ONLY'):
        if PASS_DIR: passes.shot(sc, f'{PRESET}_{shot_name}')
        bpy.ops.render.render(write_still=True)
    portal_release(held_)
    dt = time.time() - t0; print('LIGHT', PRESET, shot_name, round(dt, 1), 's', flush=True)
    if CHECK: BAD += measure(sc.render.filepath, shot_name, dt)
if CHECK: print('ATMOS OK' if not BAD else '\n'.join('ATMOS FAIL ' + b for b in BAD), flush=True)
