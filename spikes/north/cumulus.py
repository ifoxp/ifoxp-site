# Hero cumulus for the Midgard film (stage 7): towering clouds round the low sun, built as volumes.
#
# A cloud is a union of spheres (puffs: a flat-based heap, taller in the middle, each budding smaller puffs on its upper
# side, twice: the cauliflower) made into a fog grid (Points to Volume). A dense grid samples it through a 7-tap blur
# (the edge soft over ~35 m) at positions warped by noise at ~260 m and ~75 m (the billows); the base is cut flat. The
# shader erodes the thin edge with finer noise, scatters with the Mie phase (cloud droplets: a strong forward lobe, so
# the rims toward the sun glow silver) and adds a faint height-graded glow for the light the cut bounces would carry.
# 12 volume bounces light the bodies best; 2 plus a warmer glow come close, and cost the rest of the scene nothing. Grid SDF nodes read 0 outside their narrow band (= on the surface),
# which filled the whole box: hence the fog grid and the blur.
#
# field() places them round the sun on a view layer of their own ('sky'), the land held out there, and lays that layer
# over the film's: they shade themselves but cast no shadow on the land (a cloud over the low sun would shadow the
# stations: true, but not the film). Light linking would be simpler, but Cycles does not link lights to volumes.
import bpy, os, math
import numpy as np
from mathutils import Vector
VOXEL = 15.0                     # the density grid, metres

def puffs(size, rng):
    """(centre, radius) of each puff: a flat-based heap of big puffs, taller in the middle, each budding smaller puffs
    on its upper side, and those smaller again (the cauliflower)."""
    out = []
    for _ in range(int(rng.integers(12, 18))):
        x, y = rng.normal(0, size * .24), rng.normal(0, size * .14)
        mid = max(0.0, 1 - math.hypot(x / size, y / (size * .6)) * 1.6)
        z = rng.uniform(0, 1) * mid * size * .6
        r = size * rng.uniform(.11, .2) * (1 - .3 * z / size)
        out.append(((x, y, z + r * .55), r))
    for gen in range(2):
        kids = []
        for c, r in out[-len(out) if gen == 0 else -len(kids_prev):]:
            for _ in range(int(rng.integers(5, 9))):
                d = rng.normal(0, 1, 3); d[2] = abs(d[2]) * 1.3 + .15; d /= np.linalg.norm(d)   # mostly up and out
                rk = r * rng.uniform(.3, .48); kids.append((tuple(np.array(c) + d * r * rng.uniform(.95, 1.12)), rk))   # standing out of the parent: the silhouette turns lumpy
        kids_prev = kids; out += kids
    return out

def cumulus_nodes():
    """GN: puffs (mesh vertices with a 'radius' attribute) -> SDF grid -> a dense 'density' grid over the box given by
    the modifier's inputs Min / Max / Res."""
    ng = bpy.data.node_groups.get('cumulus')
    if ng: return ng
    ng = bpy.data.node_groups.new('cumulus', 'GeometryNodeTree'); N = ng.nodes.new; L = ng.links.new
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Source', in_out='INPUT', socket_type='NodeSocketObject')
    for nm, t in (('Min', 'NodeSocketVector'), ('Max', 'NodeSocketVector'), ('Res X', 'NodeSocketInt'), ('Res Y', 'NodeSocketInt'), ('Res Z', 'NodeSocketInt'), ('Base', 'NodeSocketFloat'), ('Scale', 'NodeSocketFloat')):
        ng.interface.new_socket(nm, in_out='INPUT', socket_type=t)
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = N('NodeGroupInput'); go = N('NodeGroupOutput')
    rad = N('GeometryNodeInputNamedAttribute'); rad.data_type = 'FLOAT'; rad.inputs['Name'].default_value = 'radius'
    oi = N('GeometryNodeObjectInfo'); oi.transform_space = 'ORIGINAL'; L(gi.outputs['Source'], oi.inputs['Object'])   # the puffs live on a hidden mesh: Cycles renders a volume only on a Volume object
    m2p = N('GeometryNodeMeshToPoints'); L(oi.outputs['Geometry'], m2p.inputs['Mesh']); L(rad.outputs['Attribute'], m2p.inputs['Radius'])
    def m(op, a, b):
        n = N('ShaderNodeMath'); n.operation = op
        for k, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[k].default_value = v
            else: L(v, n.inputs[k])
        return n.outputs[0]
    p2v = N('GeometryNodePointsToVolume'); L(m2p.outputs['Points'], p2v.inputs['Points']); L(rad.outputs['Attribute'], p2v.inputs['Radius'])   # the union of the puffs, 1 inside (0 outside, the grid's background)
    p2v.inputs['Resolution Mode'].default_value = 'Size'; p2v.inputs['Voxel Size'].default_value = 12.0; p2v.inputs['Density'].default_value = 1.0
    gg = N('GeometryNodeGetNamedGrid'); L(p2v.outputs['Volume'], gg.inputs['Volume']); gg.inputs['Name'].default_value = 'density'
    pos = N('GeometryNodeInputPosition')
    up = N('ShaderNodeVectorMath'); up.operation = 'DIVIDE'; L(pos.outputs[0], up.inputs[0]); cs = N('ShaderNodeCombineXYZ')
    for k in range(3): L(gi.outputs['Scale'], cs.inputs[k])
    L(cs.outputs[0], up.inputs[1])                                      # the billows scale with the cloud (Scale = size / 1600 m)
    wn = N('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 1 / 260; wn.inputs['Detail'].default_value = 4.0; wn.inputs['Roughness'].default_value = .55; L(up.outputs[0], wn.inputs['Vector'])   # billows: the lookup warped by noise in the hundreds of metres
    wc = N('ShaderNodeVectorMath'); wc.operation = 'SUBTRACT'; L(wn.outputs['Color'], wc.inputs[0]); wc.inputs[1].default_value = (.5, .5, .5)
    def scaled(v):
        a_ = N('ShaderNodeVectorMath'); a_.operation = 'SCALE'; a_.inputs[0].default_value = v; L(gi.outputs['Scale'], a_.inputs['Scale']); return a_.outputs[0]
    ws = N('ShaderNodeVectorMath'); ws.operation = 'MULTIPLY_ADD'; L(wc.outputs[0], ws.inputs[0]); L(scaled((240.0, 240.0, 170.0)), ws.inputs[1]); L(pos.outputs[0], ws.inputs[2])
    fw = N('ShaderNodeTexNoise'); fw.inputs['Scale'].default_value = 1 / 75; fw.inputs['Detail'].default_value = 3.0; L(up.outputs[0], fw.inputs['Vector'])   # the small billows on the big ones
    fc = N('ShaderNodeVectorMath'); fc.operation = 'SUBTRACT'; L(fw.outputs['Color'], fc.inputs[0]); fc.inputs[1].default_value = (.5, .5, .5)
    fs = N('ShaderNodeVectorMath'); fs.operation = 'MULTIPLY_ADD'; L(fc.outputs[0], fs.inputs[0]); L(scaled((120.0, 120.0, 120.0)), fs.inputs[1]); L(ws.outputs[0], fs.inputs[2])
    acc = None
    for off in ((0, 0, 0), (18, 0, 0), (-18, 0, 0), (0, 18, 0), (0, -18, 0), (0, 0, 18), (0, 0, -18)):   # a 7-tap blur: the edge soft over ~35 m
        o_ = N('ShaderNodeVectorMath'); o_.operation = 'ADD'; L(fs.outputs[0], o_.inputs[0]); o_.inputs[1].default_value = off
        sg = N('GeometryNodeSampleGrid'); L(gg.outputs['Grid'], sg.inputs['Grid']); L(o_.outputs[0], sg.inputs['Position'])
        acc = sg.outputs[0] if acc is None else m('ADD', acc, sg.outputs[0])
    dens = m('MULTIPLY', acc, 1 / 7)
    d = m('MULTIPLY', m('SUBTRACT', .5, dens), 50.0)                  # as a signed distance: 0 at half density, ~ +-25 m across the blur
    sz = N('ShaderNodeSeparateXYZ'); L(pos.outputs[0], sz.inputs[0])
    d = m('ADD', d, m('MULTIPLY', m('MAXIMUM', m('SUBTRACT', gi.outputs['Base'], sz.outputs['Z']), 0.0), 3.0))   # the flat base
    mr = N('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; L(d, mr.inputs['Value']); mr.inputs['From Min'].default_value = 20.0; mr.inputs['From Max'].default_value = -20.0
    vc = N('GeometryNodeVolumeCube'); L(mr.outputs['Result'], vc.inputs['Density']); vc.inputs['Background'].default_value = 0.0
    for nm in ('Min', 'Max', 'Res X', 'Res Y', 'Res Z'):
        L(gi.outputs[nm], vc.inputs[nm.replace('Res', 'Resolution')])
    sm = N('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = cloud_material(float(os.environ.get('CLOUD_D', .02))); L(vc.outputs['Volume'], sm.inputs['Geometry'])   # a volume made in nodes has no slots of its own
    L(sm.outputs['Geometry'], go.inputs['Geometry'])
    return ng

def cloud_material(dens):
    m = bpy.data.materials.get('cumulus')
    if m: return m
    m = bpy.data.materials.new('cumulus'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    o_ = N('ShaderNodeOutputMaterial'); at = N('ShaderNodeAttribute'); at.attribute_name = 'density'
    tc = N('ShaderNodeTexCoord'); fn = N('ShaderNodeTexNoise'); fn.inputs['Scale'].default_value = 1 / 35; fn.inputs['Detail'].default_value = 4.0; fn.inputs['Roughness'].default_value = .55; L(tc.outputs['Object'], fn.inputs['Vector'])
    k = N('ShaderNodeMapRange'); L(fn.outputs['Fac'], k.inputs['Value']); k.inputs['From Min'].default_value = .3; k.inputs['From Max'].default_value = .75; k.inputs['To Max'].default_value = .6   # erosion threshold, 0..0.6
    k2 = N('ShaderNodeMath'); k2.operation = 'ADD'; L(k.outputs['Result'], k2.inputs[0]); k2.inputs[1].default_value = .35
    er = N('ShaderNodeMapRange'); er.interpolation_type = 'SMOOTHSTEP'; L(at.outputs['Fac'], er.inputs['Value']); L(k.outputs['Result'], er.inputs['From Min']); L(k2.outputs[0], er.inputs['From Max'])   # thin edge eaten, the core kept
    dd = N('ShaderNodeMath'); dd.operation = 'MULTIPLY'; L(er.outputs['Result'], dd.inputs[0]); dd.inputs[1].default_value = dens
    sc_ = N('ShaderNodeVolumeScatter'); sc_.phase = 'MIE'; sc_.inputs['Diameter'].default_value = 20.0; sc_.inputs['Color'].default_value = (1, 1, 1, 1); L(dd.outputs[0], sc_.inputs['Density'])
    em = N('ShaderNodeEmission'); em.inputs['Color'].default_value = (.86, .82, .8, 1)   # the light bounced many times inside (the paths we cut): the body grey, not navy
    zs = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], zs.inputs[0])
    zr = N('ShaderNodeMapRange'); L(zs.outputs['Z'], zr.inputs['Value']); zr.inputs['From Min'].default_value = 0.0; zr.inputs['From Max'].default_value = 900.0; zr.inputs['To Min'].default_value = .3   # dim under the base, bright up top (the sky above feeds it)
    es0 = N('ShaderNodeMath'); es0.operation = 'MULTIPLY'; L(er.outputs['Result'], es0.inputs[0]); L(zr.outputs['Result'], es0.inputs[1])
    es = N('ShaderNodeMath'); es.operation = 'MULTIPLY'; L(es0.outputs[0], es.inputs[0]); es.inputs[1].default_value = float(os.environ.get('CLOUD_AMB', .0022)); L(es.outputs[0], em.inputs['Strength'])
    ad = N('ShaderNodeAddShader'); L(sc_.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
    L(ad.outputs[0], o_.inputs['Volume'])
    return m

def cumulus(sc, centre, size, seed, dens):
    """One cloud of about `size` metres across, its base at `centre`: a hidden puff mesh and the Volume object built from it."""
    rng = np.random.default_rng(seed); ps = puffs(size, rng)
    me = bpy.data.meshes.new(f'cumulus{seed}'); me.vertices.add(len(ps)); me.vertices.foreach_set('co', np.array([c for c, _ in ps], np.float32).ravel())
    a = me.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.array([r for _, r in ps], np.float32))
    src = bpy.data.objects.new(f'puffs{seed}', me); src.location = centre; src.hide_render = True; sc.collection.objects.link(src)
    o = bpy.data.objects.new(f'cumulus{seed}', bpy.data.volumes.new(f'cumulus{seed}')); o.location = centre; sc.collection.objects.link(o); o.data.materials.append(cloud_material(dens))
    lo = np.min([np.array(c) - r for c, r in ps], 0) - 200; hi = np.max([np.array(c) + r for c, r in ps], 0) + 200; lo[2] = -40
    md = o.modifiers.new('cumulus', 'NODES'); md.node_group = cumulus_nodes()
    ids = {it.name: it.identifier for it in md.node_group.interface.items_tree if getattr(it, 'in_out', '') == 'INPUT'}
    md[ids['Source']] = src; md[ids['Min']] = tuple(float(v) for v in lo); md[ids['Max']] = tuple(float(v) for v in hi); md[ids['Base']] = 0.0; md[ids['Scale']] = size / 1600
    vox = max(VOXEL, size / 140)                                       # ~140 voxels across: big far clouds stay cheap
    for ax, k in zip('XYZ', range(3)): md[ids[f'Res {ax}']] = int((hi[k] - lo[k]) / vox)
    return o

SPOTS = [(-2.6, -1.6, 8000, 1300), (-13, 4, 9000, 2400), (11, 1, 8500, 2200), (-25, 7, 11000, 3200), (22, 6, 10000, 3000),
         (-38, 3, 12000, 3000), (35, 2, 12000, 2800), (6, 13, 10000, 2400), (-6, 19, 9000, 2000)]
# (azimuth and elevation off the sun, distance, size): the first clips the disc. They stand behind the near ranges, so
# the film camera sees to 25 km (field() sets it).

def field(sc, az, el, origin, spots=SPOTS, dens=None):
    """The clouds round the sun at (az, el) seen from `origin`, on their own view layer (layer())."""
    dens = float(os.environ.get('CLOUD_D', .02)) if dens is None else dens
    keep = bpy.data.collections.new('clouds'); sc.collection.children.link(keep)
    out = []
    for k, (da, de, dist, size) in enumerate(spots[:int(os.environ.get('CLOUD_N', len(spots)))]):
        a, e = math.radians(az + da), math.radians(el + de)
        c = Vector(origin) + Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * dist - Vector((0, 0, size * .25))
        o = cumulus(sc, c, size, 11 + k, dens)
        for col in list(o.users_collection): col.objects.unlink(o)
        keep.objects.link(o); out.append(o)
    if sc.camera: sc.camera.data.clip_end = max(sc.camera.data.clip_end, float(os.environ.get('CAM_CLIP', 25000)))
    layer(sc, keep)
    show(sc, True)
    return out

def layer(sc, clouds):
    """The clouds on their own view layer 'sky' (the land held out, the air volumes left out), laid over the film's layer
    in the compositor; the film's layer leaves them out and takes its sky from the Environment pass (film transparent)."""
    land = bpy.data.collections.new('land'); sc.collection.children.link(land)
    for o in list(sc.collection.objects):                              # a view layer holds out collections, not the scene root
        if o.type not in ('LIGHT', 'CAMERA'): sc.collection.objects.unlink(o); land.objects.link(o)
    air = bpy.data.collections.new('airvol'); sc.collection.children.link(air)
    for o in list(sc.objects):
        ms = [m for m in getattr(o.data, 'materials', []) if m and m.node_tree]
        if o.type == 'MESH' and any(n.type in ('VOLUME_SCATTER', 'PRINCIPLED_VOLUME', 'VOLUME_ABSORPTION') for m in ms for n in m.node_tree.nodes):
            for c in list(o.users_collection): c.objects.unlink(o)
            air.objects.link(o)
    vl0 = sc.view_layers[0]; sky = sc.view_layers.new('sky')
    for lc in sky.layer_collection.children:
        lc0 = next((x for x in vl0.layer_collection.children if x.name == lc.name), None)
        if lc.name == clouds.name: lc.exclude = False
        elif lc.name == air.name: lc.exclude = True
        else: lc.exclude = lc0.exclude if lc0 else False; lc.holdout = True
    for vl in sc.view_layers:
        if vl != sky: next(x for x in vl.layer_collection.children if x.name == clouds.name).exclude = True
    vl0.use_pass_environment = True; sc.render.film_transparent = True
    ng = sc.compositing_node_group; N = ng.nodes.new; L = ng.links.new
    rl0 = next(n for n in ng.nodes if n.type == 'R_LAYERS' and n.layer == vl0.name); rls = N('CompositorNodeRLayers'); rls.layer = 'sky'
    uses = [l.to_socket for l in rl0.outputs['Image'].links]
    env = next(o for o in rl0.outputs if o.name in ('Env', 'Environment'))
    a1 = N('CompositorNodeAlphaOver'); L(env, a1.inputs['Background']); L(rl0.outputs['Image'], a1.inputs['Foreground'])   # the sky under the land (and its haze)
    hz = N('ShaderNodeMix'); hz.data_type = 'RGBA'; hz.blend_type = 'MIX'; [i for i in hz.inputs if i.name == 'Factor'][0].default_value = float(os.environ.get('CLOUD_HAZE', .3))   # the air in front of them (the air volumes are left out of their layer)
    L(rls.outputs['Image'], [i for i in hz.inputs if i.name == 'A' and i.type == 'RGBA'][0])
    pm = N('ShaderNodeMix'); pm.data_type = 'RGBA'; pm.blend_type = 'MULTIPLY'; [i for i in pm.inputs if i.name == 'Factor'][0].default_value = 1.0   # premultiplied: the haze colour times the clouds' alpha
    [i for i in pm.inputs if i.name == 'A' and i.type == 'RGBA'][0].default_value = (.62, .7, .82, 1); L(rls.outputs['Alpha'], [i for i in pm.inputs if i.name == 'B' and i.type == 'RGBA'][0])
    L([o for o in pm.outputs if o.type == 'RGBA'][0], [i for i in hz.inputs if i.name == 'B' and i.type == 'RGBA'][0])
    sa = N('CompositorNodeSetAlpha'); L([o for o in hz.outputs if o.type == 'RGBA'][0], sa.inputs['Image']); L(rls.outputs['Alpha'], sa.inputs['Alpha'])
    a2 = N('CompositorNodeAlphaOver'); L(a1.outputs['Image'], a2.inputs['Background']); L(sa.outputs['Image'], a2.inputs['Foreground'])   # the clouds over both
    for s_ in uses: L(a2.outputs['Image'], s_)

def show(sc, on):
    """The cloud layer renders only where the sky is in view, and only then do volumes bounce: the bounces are the whole
    scene's, and they warmed the wood's shadows and doubled the gorge's time."""
    if 'sky' not in sc.view_layers: return
    sc.view_layers['sky'].use = on; sc.cycles.volume_bounces = int(os.environ.get('VOL_BOUNCES', 2)) if on else 0
