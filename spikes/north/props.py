# The ground kit: fallen logs, stumps and dry branches, with their own snow (woodsnow.py, so tuning wood never
# touches the boulders). Logs and branches are Poly Haven scans at 2k made unique by kit.variant; stumps are built
# here (the scanned stumps are rotten mounds that read as boulders): a trunk with root flares, a sawn or broken top.
#
#   blender -b -P props.py -- sheet [first_seed]    # 3 of each kind on one contact sheet (a row per kind)
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import noise, Vector, Matrix
from lib import append_objects, node, textured_bsdf
import kit, woodsnow

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
FIRST = int(ARGS[1]) if len(ARGS) > 1 else 1
OUT = os.path.expanduser('~/ff/out/kit'); os.makedirs(OUT, exist_ok=True)
RES = '2k'
# (root_cluster_01 is a root plate torn out with a tree: alone it reads as a shell, so it waits for the fallen-tree vignettes)
LOGS = [('dead_tree_trunk', ['dead_tree_trunk']), ('dead_tree_trunk_02', ['dead_tree_trunk_02_LOD1'])]
BRANCHES = [('dry_branches_medium_01', [f'dry_branches_medium_01_{c}' for c in 'bc'])]   # 'a' is a 3-D fork: it stands up like a sapling whichever way it lies

def scans(table):
    out = []
    for asset, names in table:
        objs = append_objects(f'{asset}_{RES}', names)
        for n in names:
            if n not in objs: continue
            o = objs[n]; woodsnow.lay_flat(o); o['diam'] = woodsnow.thickness(o)
            for m in o.data.materials: kit.rock_look(m, saturation=(.75, 1.0), value=(.85, 1.1), cool=(1.0, .97, .95), frost=.15)   # wood stays brown
            out.append(o)
    return out

def log(src, seed):
    """A log 30-50 cm thick (scaled by its diameter, not its length), sunk a fifth to two fifths of that."""
    rng = np.random.default_rng(seed + 2000)
    diam = rng.uniform(.3, .5)
    size = min(max(src.dimensions) * diam / src['diam'], 6.0)
    r = kit.variant(src, seed, size, squash=.05, tilt=2, sink=(0, 0))
    r.data.transform(Matrix.Translation((0, 0, -diam * rng.uniform(.2, .4)))); r.data.update()
    return r, [woodsnow.loaf(r, seed, depth=diam * rng.uniform(.15, .25), cover=.4, voxel=diam / 20, island=.03),
               woodsnow.bank(r, seed, height=diam * .2, reach=diam * .6)], size

def branch(src, seed):
    rng = np.random.default_rng(seed + 3000)
    size = rng.uniform(.8, 1.4)
    r = kit.variant(src, seed, size, squash=.08, tilt=3, sink=(.15, .3))
    return r, [woodsnow.loaf(r, seed, depth=.018, cover=.35, voxel=.005, island=.02, gaps=.2)], size

_bark = None
def bark_material():
    """Old stump: pine bark, peeled in places down to silver-grey weathered wood, moss low down and in the
    root crotches, pale lichen spots; the sawn face grey-brown with soft rings, a dark bark ring at its edge."""
    global _bark
    if _bark: return _bark
    m = bpy.data.materials.new('stump'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    RGBA = lambda n: [k for k in n.inputs if k.type == 'RGBA']
    OUTC = lambda n: [k for k in n.outputs if k.type == 'RGBA'][0]
    def mixc(fac, a, b):
        x = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(fac, x.inputs['Factor']); ci = RGBA(x)
        (L(a, ci[0]) if not isinstance(a, tuple) else setattr(ci[0], 'default_value', (*a, 1)))
        (L(b, ci[1]) if not isinstance(b, tuple) else setattr(ci[1], 'default_value', (*b, 1)))
        return OUTC(x)
    def mask(vec, scale, lo, hi, detail=6.0):
        nz = node(nt, 'ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=.6); L(vec, nz.inputs['Vector'])
        r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = lo; r.inputs['From Max'].default_value = hi
        L(nz.outputs['Fac'], r.inputs['Value']); return r.outputs['Result']
    out = node(nt, 'ShaderNodeOutputMaterial')
    tc = node(nt, 'ShaderNodeTexCoord'); ob = tc.outputs['Object']
    oi = node(nt, 'ShaderNodeObjectInfo')
    mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.6, 1.6, 1.0); L(ob, mp.inputs['Vector'])
    L(oi.outputs['Random'], mp.inputs['Location'])                            # every stump shows a different piece of bark
    b = textured_bsdf(nt, mp.outputs['Vector'], 'pine_bark', tint=(.9, .84, .78), saturation=.75, value=.85, normal=1.6)
    bark_col = b.inputs['Base Color'].links[0].from_socket
    # peeled bark: silver-grey wood with vertical grain
    grain = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='Z'); grain.inputs['Scale'].default_value = 3.0
    grain.inputs['Distortion'].default_value = 6.0; grain.inputs['Detail'].default_value = 8.0; L(ob, grain.inputs['Vector'])
    gw = node(nt, 'ShaderNodeValToRGB'); gw.color_ramp.elements[0].color = (.17, .15, .12, 1); gw.color_ramp.elements[1].color = (.30, .27, .23, 1)
    L(grain.outputs['Fac'], gw.inputs['Fac'])
    pa = node(nt, 'ShaderNodeAttribute', attribute_name='peel'); peel = pa.outputs['Fac']   # the same tears the geometry has
    col = mixc(peel, bark_col, gw.outputs['Color'])
    # moss: low down (first 25 cm above the snow) and patchy, deep green-brown
    sep = node(nt, 'ShaderNodeSeparateXYZ'); L(ob, sep.inputs['Vector'])
    low = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); low.inputs['From Min'].default_value = .28; low.inputs['From Max'].default_value = .02
    L(sep.outputs['Z'], low.inputs['Value'])
    mm = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(low.outputs['Result'], mm.inputs[0]); L(mask(ob, 9.0, .5, .56, 8.0), mm.inputs[1])   # moss in clumps
    col = mixc(mm.outputs[0], col, (.07, .10, .035))
    lich = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(mask(ob, 40.0, .70, .715, 3.0), lich.inputs[0]); lich.inputs[1].default_value = .8
    col = mixc(lich.outputs[0], col, (.52, .55, .45))                         # pale crust lichen spots
    L(col, b.inputs['Base Color'])
    # the sawn face
    top = node(nt, 'ShaderNodeBsdfPrincipled'); top.inputs['Roughness'].default_value = .9
    rings = node(nt, 'ShaderNodeTexWave', wave_type='RINGS', rings_direction='Z'); rings.inputs['Scale'].default_value = 14.0
    rings.inputs['Distortion'].default_value = 9.0; rings.inputs['Detail'].default_value = 6.0; rings.inputs['Detail Scale'].default_value = 1.5
    L(ob, rings.inputs['Vector'])
    ramp = node(nt, 'ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (.27, .23, .18, 1); ramp.color_ramp.elements[1].color = (.40, .36, .30, 1)
    L(rings.outputs['Fac'], ramp.inputs['Fac'])
    face = mixc(mask(ob, 3.0, .45, .75), ramp.outputs['Color'], (.47, .46, .43))   # weathered silver in patches
    edge = node(nt, 'ShaderNodeAttribute', attribute_name='rim')
    face = mixc(edge.outputs['Fac'], face, (.12, .09, .07))                   # the bark ring around the cut
    L(face, top.inputs['Base Color'])
    crack = node(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); crack.inputs['Scale'].default_value = 7.0; L(ob, crack.inputs['Vector'])
    bump = node(nt, 'ShaderNodeBump', Strength=.5); L(crack.outputs['Distance'], bump.inputs['Height']); L(bump.outputs['Normal'], top.inputs['Normal'])
    at = node(nt, 'ShaderNodeAttribute', attribute_name='top')                # the cut face only, never the root flares
    mix = node(nt, 'ShaderNodeMixShader'); L(at.outputs['Fac'], mix.inputs[0]); L(b.outputs[0], mix.inputs[1]); L(top.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs['Surface'])
    _bark = m
    return m

def stump(seed):
    """A conifer stump. Sawn ones are low (0.25-0.55 m), broken ones taller (0.5-0.9 m) with a few uneven spikes and
    one tall splinter. An oval, slightly leaning trunk with bark ridges and a couple of tears down to grey wood;
    3-6 distinct root lobes running out under the snow. Closed underneath 15 cm below the ground."""
    rng = np.random.default_rng(seed + 4000)
    broken = rng.random() < .4
    rad = rng.uniform(.2, .38); h = rng.uniform(.5, .9) if broken else rng.uniform(.25, .55)
    oval, oang = rng.uniform(.8, 1.0), rng.uniform(0, math.pi)
    nl = int(rng.integers(3, 7))
    lob_a = np.sort(rng.uniform(0, 2 * math.pi, nl)); lob_s = rng.uniform(.5, 1.4, nl); lob_w = rng.uniform(.12, .24, nl)
    lean, ldir = rng.normal(0, .06), rng.uniform(0, 2 * math.pi)
    tilt, tdir = math.radians(rng.normal(0, 7)), rng.uniform(0, 2 * math.pi)
    checks = rng.uniform(0, 2 * math.pi, int(rng.integers(2, 6)))
    ns = int(rng.integers(3, 7)); sp_a = rng.uniform(0, 2 * math.pi, ns); sp_h = rng.uniform(.05, .3, ns) * h; sp_h[0] = rng.uniform(.35, .6) * h
    sp_w = rng.uniform(.08, .3, ns)
    tears = [(rng.uniform(0, 2 * math.pi), rng.uniform(.25, .6), rng.uniform(.05, .6) * h, rng.uniform(.1, .3) * h) for _ in range(int(rng.integers(1, 3)))]
    NT, NZ, NC = 144, 44, 12
    th = np.linspace(0, 2 * math.pi, NT, endpoint=False)
    off = Vector((seed * 3.1, seed * 1.7, 0))
    def angd(a, b): return (a - b + math.pi) % (2 * math.pi) - math.pi
    def top_z(t):
        z = h + math.tan(tilt) * rad * math.cos(t - tdir)
        if broken:
            z += sum(hk * max(0.0, 1 - abs(angd(t, ak)) / wk) ** 1.5 for ak, hk, wk in zip(sp_a, sp_h, sp_w))   # splinters
            z += .04 * h * noise.noise(Vector((math.cos(t) * 12, math.sin(t) * 12, seed + 5)))                 # torn fibres
        return z
    tops = np.array([top_z(t) for t in th])
    verts, peel = [], []
    for j in range(NZ):                       # the trunk, from under the ground up to the top rim
        u = j / (NZ - 1)
        for i, t in enumerate(th):
            z = -.15 + u * (tops[i] + .15)
            g = sum(s_ * math.exp(-(angd(t, a_) / w_) ** 2) for a_, s_, w_ in zip(lob_a, lob_s, lob_w))
            flare = g * (math.exp(-max(z, 0) / .16) + 1.4 * math.exp(-((z + .1) / .09) ** 2))      # a ridge up the trunk; the root swells out under the snow, so it dives in instead of standing on a point
            ov = 1 / math.sqrt(math.cos(t - oang) ** 2 + (math.sin(t - oang) / oval) ** 2)
            q = Vector((math.cos(t), math.sin(t), z))
            ridges = .035 * abs(noise.noise(Vector((math.cos(t) * 26, math.sin(t) * 26, z * 2.2)) + off))     # bark plates break the outline
            bump_ = .08 * noise.noise(q * Vector((2, 2, 2.5)) + off) + ridges
            ragged = .45 * noise.noise(q * Vector((5, 5, 7)) + off) + .2 * noise.noise(q * 18 + off)     # torn bark has ragged edges
            tear = max(float(np.clip((1 - max(abs(angd(t, ta)) / (tw / 2), abs(z - tz) / (tl / 2)) + ragged) * 4, 0, 1)) for ta, tw, tz, tl in tears)
            rr = rad * ov * (1 + flare) * (1 + bump_) - .015 * tear - .03 * rad * tear
            peel.append(tear)
            verts.append((rr * math.cos(t) + lean * max(z, 0) * math.cos(ldir), rr * math.sin(t) + lean * max(z, 0) * math.sin(ldir), z))
    rim = np.array(verts[-NT:])
    cx, cy = lean * h * math.cos(ldir), lean * h * math.sin(ldir)
    for c in range(1, NC):                    # the top, ring by ring in to the heart
        f = 1 - c / NC
        for i, t in enumerate(th):
            x, y, z = rim[i]
            if broken: zc = h + (min(z, h + .08 * h) - h) * f ** .7 - .12 * h * (1 - f) ** 2      # splinters stay at the rim, a rotten dip at the heart
            else: zc = h + (z - h) * f - sum(.025 * math.exp(-(angd(t, a_) / .04) ** 2) for a_ in checks) * (1 - abs(f - .5) * 2) ** .5   # radial checks
            verts.append((cx + (x - cx) * f, cy + (y - cy) * f, zc)); peel.append(0.0)
    verts.append((cx, cy, h - (.1 * h if broken else 0))); peel.append(0.0)
    nv = len(verts)
    verts.append((0, 0, -.15)); peel.append(0.0)                         # closed underneath
    faces = []
    for j in range(NZ + NC - 2):
        for i in range(NT):
            a, b = j * NT + i, j * NT + (i + 1) % NT
            faces.append((a, b, b + NT, a + NT))
    last = (NZ + NC - 2) * NT
    for i in range(NT): faces.append((last + i, last + (i + 1) % NT, nv - 1))
    for i in range(NT): faces.append(((i + 1) % NT, i, nv))
    me = bpy.data.meshes.new(f'stump.v{seed}'); me.from_pydata(verts, [], faces); me.update()
    flag = np.zeros(len(verts), np.float32); flag[(NZ - 1) * NT:nv] = 1
    if broken: flag[(NZ - 2) * NT:(NZ - 1) * NT] = .5                         # raw wood just under the torn rim
    rimf = np.zeros(len(verts), np.float32); rimf[(NZ - 1) * NT:NZ * NT] = 1; rimf[NZ * NT:(NZ + 1) * NT] = .5
    for name, val in (('top', flag), ('rim', rimf), ('peel', np.array(peel, np.float32))):
        a_ = me.attributes.new(name, 'FLOAT', 'POINT'); a_.data.foreach_set('value', val)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    me.materials.append(bark_material())
    o = bpy.data.objects.new(f'stump.v{seed}', me); o['seed'] = seed
    cap = woodsnow.loaf(o, seed, depth=rng.uniform(.04, .07), cover=.35, voxel=rad / 24, island=.05, gaps=-1, end_fade=0,
                        floor=(h * .6, 0), patches=rng.uniform(.3, .45), inset=.03)
    return o, [cap, *([] if os.environ.get("NOBANK") else [woodsnow.bank(o, seed, height=.06, reach=.3)])], 2 * rad * 2.2

if MODE == 'sheet':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    kit.stage(sc)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    items = []
    logs, branches = scans(LOGS), scans(BRANCHES)
    for kind in ('log', 'stump', 'branches'):
        for i in range(3):
            seed = FIRST + len(items)
            if kind == 'log': r, parts, size = log(logs[seed % len(logs)], seed)
            elif kind == 'stump': r, parts, size = stump(seed)
            else: r, parts, size = branch(branches[seed % len(branches)], seed)
            for o in [r, *parts]: sc.collection.objects.link(o)
            items.append((r, parts, size))
            print(kind, seed, r.name, f'{size:.2f} m', len(parts[0].data.polygons), 'snow faces', flush=True)
    def frame(item):
        r, parts, size = item
        for o, ps, _ in items:
            for x in [o, *ps]: x.hide_render = o is not r
        kit.aim(cam, (0, 0, max(r.dimensions.z * .35, .1)), size * 1.0 + .6, size * .4 + .55, az=35)
    kit.sheet(sc, items, frame, os.path.join(OUT, f'props_sheet_{FIRST}.png'), cols=3)
