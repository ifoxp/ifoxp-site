# Viking traces (stage 3, batch 2): small man-made set pieces in the dying forest, our own designs in the spirit of the
# refs (annie-hsu-1: a fence of lashed poles on crossed posts; stephane: stone pillars with iron braziers). Built on the
# vignette kit and test stage (vignettes.py): the same dead wood, snow, drifts, backdrop and camera rules.
#
#   blender -b -P viking.py -- sheet [first_seed] [kind,kind]   # 2 seeds of each kind on one contact sheet
#   blender -b -P viking.py -- one <kind> <seed>               # one piece, large
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, noise

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import vignettes as vg
import kit, trees, woodsnow
from lib import node, textured_bsdf
sys.argv = _argv
OUT = vg.OUT

# ---------------------------------------------------------------- materials
def rope_material():
    """Weathered hemp: grey-brown, matte, a twist in the bump."""
    def make():
        m = bpy.data.materials.new('rope'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L = nt.links.new
        p.inputs['Base Color'].default_value = (.32, .28, .22, 1); p.inputs['Roughness'].default_value = .92
        tc = node(nt, 'ShaderNodeTexCoord'); w = node(nt, 'ShaderNodeTexWave', wave_type='BANDS'); w.inputs['Scale'].default_value = 60.0
        w.inputs['Distortion'].default_value = 2.0; L(tc.outputs['Object'], w.inputs['Vector'])
        b = node(nt, 'ShaderNodeBump', Strength=.5); L(w.outputs['Fac'], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
        return m
    return trees.mat('rope', make)

def iron_material():
    """Black forged iron with rust where water runs: metallic, rough."""
    def make():
        m = bpy.data.materials.new('iron'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L = nt.links.new
        tc = node(nt, 'ShaderNodeTexCoord'); nz = node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=8.0, Roughness=.65); L(tc.outputs['Object'], nz.inputs['Vector'])
        r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = .62; r.inputs['From Max'].default_value = .75   # rust in streaks, mostly black iron
        L(nz.outputs['Fac'], r.inputs['Value'])
        c = node(nt, 'ShaderNodeMix', data_type='RGBA'); ci = [k for k in c.inputs if k.type == 'RGBA']; ci[0].default_value = (.05, .05, .055, 1); ci[1].default_value = (.2, .09, .04, 1)
        L(r.outputs['Result'], c.inputs['Factor']); L([k for k in c.outputs if k.type == 'RGBA'][0], p.inputs['Base Color'])
        mt = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); mt.inputs[0].default_value = .9; L(r.outputs['Result'], mt.inputs[1]); L(mt.outputs[0], p.inputs['Metallic'])
        p.inputs['Roughness'].default_value = .62
        b = node(nt, 'ShaderNodeBump', Strength=.25); L(nz.outputs['Fac'], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
        return m
    return trees.mat('iron', make)

def ember_material():
    """Glowing coals: black char with orange embers breathing through the cracks."""
    def make():
        m = bpy.data.materials.new('embers'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L = nt.links.new
        p.inputs['Base Color'].default_value = (.02, .018, .016, 1); p.inputs['Roughness'].default_value = .95
        tc = node(nt, 'ShaderNodeTexCoord'); v = node(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); v.inputs['Scale'].default_value = 18.0
        L(tc.outputs['Object'], v.inputs['Vector'])
        r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = .08; r.inputs['From Max'].default_value = .0
        L(v.outputs['Distance'], r.inputs['Value'])
        p.inputs['Emission Color'].default_value = (1, .32, .06, 1); L(r.outputs['Result'], p.inputs['Emission Strength'])
        k = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); k.inputs[1].default_value = 14.0; L(r.outputs['Result'], k.inputs[0]); L(k.outputs[0], p.inputs['Emission Strength'])
        return m
    return trees.mat('embers', make)

def flame_material():
    """Fire: emission fading out towards the silhouette (facing), hotter yellow at the core, no hard surface."""
    def make():
        m = bpy.data.materials.new('flame'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
        out = node(nt, 'ShaderNodeOutputMaterial'); lw = node(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .4
        h = node(nt, 'ShaderNodeAttribute', attribute_name='h')
        em = node(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = 6.0
        ramp = node(nt, 'ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (1, .72, .3, 1); ramp.color_ramp.elements[1].color = (.85, .16, .02, 1)
        L(h.outputs['Fac'], ramp.inputs['Fac']); L(ramp.outputs['Color'], em.inputs['Color'])   # yellow at the root, red at the tip
        fade = node(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(lw.outputs['Facing'], fade.inputs[0])
        hp = node(nt, 'ShaderNodeMath', operation='POWER'); hp.inputs[1].default_value = 1.6; L(h.outputs['Fac'], hp.inputs[0]); L(hp.outputs[0], fade.inputs[1])
        tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader')
        L(fade.outputs[0], mx.inputs[0]); L(em.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface'])   # fading at the edges and the tip
        return m
    return trees.mat('flame', make)

def tongue(acc, base, h, r0, rng, n=10, m=10):
    """A tongue of flame: round at the root, pointed at the tip, leaning and licking sideways as it rises; per-vertex
    'h' (0 at the root, 1 at the tip) drives its colour and fade."""
    ph = rng.uniform(0, 100); vs, fs, hs = [], [], []
    for j in range(n + 1):
        t = j / n; r = r0 * math.sin(math.pi * min(1, t * 1.15 + .08)) ** .7 * (1 - t) ** .6 + .002
        c = base + Vector((h * .25 * noise.noise(Vector((t * 2, ph, 0))), h * .25 * noise.noise(Vector((t * 2, ph + 5, 0))), h * t))
        for i in range(m):
            a = 2 * math.pi * i / m; vs.append(c + Vector((math.cos(a) * r, math.sin(a) * r * .7, 0))); hs.append(t)
    for j in range(n):
        for i in range(m): fs.append((j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i))
    acc.add(vs, fs, h=hs)

def stone_material():
    """Dressed granite blocks: the cliff photoscan box-projected, cold grey, a little lichen."""
    def make():
        m = bpy.data.materials.new('blockstone'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = node(nt, 'ShaderNodeOutputMaterial'); tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (.3, .3, .3); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        b = textured_bsdf(nt, mp.outputs['Vector'], 'cliff_side', tint=(.82, .86, .92), saturation=.35, value=.9, normal=1.4)
        nt.links.new(b.outputs[0], out.inputs[0])
        return m
    return trees.mat('blockstone', make)

# ---------------------------------------------------------------- parts
def pole(p0, p1, r, rng, crook=.04, n=8):
    """A rough-hewn pole between two points: a slight crook, a little taper. Returns (points, radii) for trees.tubes."""
    d = p1 - p0; L_ = d.length; side = d.orthogonal().normalized(); up2 = d.cross(side).normalized(); ph = rng.uniform(0, 100)
    pts = [p0 + d * (k / n) + (side * noise.noise(Vector((k * .4, ph, 0))) + up2 * noise.noise(Vector((k * .4, ph + 7, 0)))) * crook * L_ * math.sin(math.pi * k / n) for k in range(n + 1)]
    return pts, [r * (1 - .25 * k / n) for k in range(n + 1)]

def lash(acc, c, a, b, r, rng, turns=(5, 8)):
    """Rope lashed round a joint of two poles (axes a, b, radius r): a figure-of-eight of tight turns."""
    nT = int(rng.integers(*turns)); pts = []; n = nT * 24
    for k in range(n + 1):
        t = k / 24 * 2 * math.pi; ax = a if (k // 24) % 2 == 0 else b                # alternate round each pole
        u = ax.orthogonal().normalized(); v = ax.cross(u).normalized(); s = (k % 24) / 24 - .5
        pts.append(c + (u * math.cos(t) + v * math.sin(t)) * (r * 1.15) + ax * s * r * .9 + Vector(rng.normal(0, .002, 3)))
    acc.append((pts, [.011] * len(pts)))

def fence(seed):
    """A run of 3-5 bays of a lashed-pole fence: each support two poles crossed in an X and lashed, the top rail laid in
    the crotches and lashed, a lower rail on some bays; the posts lean a little, one bay has lost its rail to the snow."""
    rng = np.random.default_rng(seed + 80000); wind, _ = vg.wind_of(rng)
    nb = int(rng.integers(3, 5)); bay = rng.uniform(2.2, 2.7); H = rng.uniform(1.3, 1.55); r = rng.uniform(.08, .1)   # stout poles: it must read at 10 m
    a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0))
    bend = rng.uniform(-.06, .06); broken = int(rng.integers(0, nb)) if rng.random() < .8 else -1
    poles, ropes, tops = [], [], []
    for i in range(nb + 1):
        x = (i - nb / 2) * bay; c = d * x + s * (bend * x * x / bay)
        lean = Vector(rng.normal(0, .05, 3)); lean.z = 0
        spread = rng.uniform(.7, .95); top = c + Vector((0, 0, H)) + lean * H
        f1, f2 = c - d * spread * .5 - Vector((0, 0, .3)), c + d * spread * .5 - Vector((0, 0, .3))   # feet driven 30 cm in
        k1, k2 = f1 + (top - f1) * 1.25, f2 + (top - f2) * 1.25                                          # the ends run on past the cross
        poles += [pole(f1, k1, r * rng.uniform(.9, 1.1), rng), pole(f2, k2, r * rng.uniform(.9, 1.1), rng)]
        lash(ropes, top, (k1 - f1).normalized(), (k2 - f2).normalized(), r, rng); tops.append(top)
    rails = []
    for i in range(nb):
        if i == broken:                                                  # its rail lies in the snow at the foot
            p0 = tops[i] + Vector((0, 0, -H + r)) + s * .3; p1 = tops[i + 1] + Vector((0, 0, -H + r)) + s * .5
            rails.append(pole(p0 - d * .3, p1 + d * .2, r * .9, rng)); continue
        p0, p1 = tops[i] + Vector((0, 0, r * 1.2)), tops[i + 1] + Vector((0, 0, r * 1.2))
        rails.append(pole(p0 - d * .25, p1 + d * .25, r * rng.uniform(.85, 1.0), rng, crook=.02))
        if rng.random() < .5:                                             # a lower rail, lashed lower down the X
            q0, q1 = p0 - Vector((0, 0, H * .45)), p1 - Vector((0, 0, H * .45))
            rails.append(pole(q0 - d * .2, q1 + d * .2, r * .8, rng, crook=.02))
    wood = vg.wood_material('snag', twig=True)
    po = trees.tubes(f'fenceposts.v{seed}', poles, wood); ra = trees.tubes(f'fencerails.v{seed}', rails, wood)
    rp = trees.tubes(f'fencerope.v{seed}', ropes, rope_material())
    objs = [po, ra, rp]
    tmp = vg.joined_copy([ra, rp], f'tmp.rails{seed}')
    cap = woodsnow.loaf(tmp, seed, depth=.06, cover=.45, voxel=.012, island=.02, gaps=.2, end_fade=.05, name=f'fencesnow.v{seed}')   # snow along the rails
    cap.parent = None; bpy.data.objects.remove(tmp); objs.append(cap)
    objs.append(kit.drift(po, seed, height=.22, reach=.6, wind=wind, res=.04, fillet=.05))   # the posts stand in a drift
    vg.litter(objs, seed, nb * bay * .5, keep=vg.bvh_of([po, ra]), clumps=(3, 6))
    return objs, dict(target=(0, 0, H * .55), dist=nb * bay * .42 + 2.2, height=1.5, az=math.degrees(a) + rng.choice([0, 180]) + rng.choice([-1, 1]) * rng.uniform(25, 45), lens=30)   # oblique: the crossed posts read

def block(name, size, seed, bevel=.04):
    """A dressed stone block: a box with chamfered edges and a hand-worked, uneven face."""
    import bmesh
    rng = np.random.default_rng(seed); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES')
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=6, use_grid_fill=True)
    ph = rng.uniform(0, 100)
    for v in bm.verts:
        nrm = v.co.normalized(); v.co += nrm * .012 * noise.noise(v.co * 3 + Vector((ph, 0, 0))) + nrm * .006 * noise.noise(v.co * 11 + Vector((0, ph, 0)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update(); me.materials.append(stone_material())
    return bpy.data.objects.new(name, me)

def lathe(name, prof, mat, n=32):
    """A body of revolution from a profile [(radius, z), ...] round z."""
    vs, fs = [], []
    for j, (r, z) in enumerate(prof):
        for i in range(n): a = 2 * math.pi * i / n; vs.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(prof) - 1):
        for i in range(n): fs.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update(); me.materials.append(mat)
    return bpy.data.objects.new(name, me)

def brazier(seed):
    """A stone pillar of 2-3 dressed blocks, a little out of true, an iron brazier on top: a bowl on three bent legs with
    two forged bands, coals glowing in it, a warm light; snow on the blocks' ledges, none in the bowl."""
    rng = np.random.default_rng(seed + 81000); wind, _ = vg.wind_of(rng)
    objs, z = [], -.15
    w0 = rng.uniform(.6, .75); nbk = int(rng.integers(3, 5))
    for k in range(nbk):
        w = w0 * (1 - .08 * k) * rng.uniform(.95, 1.05); h = rng.uniform(.4, .55) if k < nbk - 1 else rng.uniform(.16, .22)   # a pillar 1.3-2 m, a thin capstone
        b = block(f'pillar.v{seed}.{k}', (w, w * rng.uniform(.9, 1.05), h), seed * 10 + k)
        b.data.transform(Matrix.Translation((rng.normal(0, .015), rng.normal(0, .015), z + h / 2)) @ Matrix.Rotation(rng.normal(0, .04), 4, 'Z')); b.data.update()
        objs.append(b); z += h; wt = w
    top = z; iron = iron_material()
    R = w0 * rng.uniform(.62, .72); bowl = lathe(f'bowl.v{seed}', [(.05, 0), (R * .5, .03), (R * .8, .16), (R * .95, .32), (R * 1.06, .4), (R * 1.08, .42), (R * .98, .41), (R * .86, .3), (R * .7, .14), (R * .4, .06), (.04, .05)], iron)   # a deep forged bowl with a rolled lip
    bowl.data.transform(Matrix.Translation((0, 0, top + .1))); bowl.data.update(); objs.append(bowl)   # low on short legs, a heavy bowl, not a grill
    legs, bands = [], []
    for k in range(3):                                                 # three legs, bent out at the foot
        a = 2 * math.pi * k / 3 + rng.uniform(-.1, .1); o = Vector((math.cos(a), math.sin(a), 0)); fr = min(R * 1.1, wt * .42)   # the feet on the capstone
        legs.append(([o * R * .8 + Vector((0, 0, top + .26)), o * (R * .8 + fr) * .5 + Vector((0, 0, top + .08)), o * fr + Vector((0, 0, top + .01))], [.03, .03, .034]))
    for zz, rr in ((.18, R * .86), (.32, R * .99)):                    # forged bands round the bowl
        bands.append(([Vector((math.cos(t) * rr, math.sin(t) * rr, top + zz)) for t in np.linspace(0, 2 * math.pi, 41)], [.012] * 41))
    objs.append(trees.tubes(f'brazieriron.v{seed}', legs + bands, iron))
    acc = trees.Acc()                                                  # coals heaped in the bowl
    for k in range(int(rng.integers(14, 22))):
        q = Vector((*rng.normal(0, R * .3, 2), 0)); q.z = top + .44 + rng.uniform(0, .08) - q.length * .3
        acc.blob(q, rng.uniform(.04, .08), int(rng.integers(999)), flat=.7, subdiv=1, rough=.4)
    objs.append(acc.build(f'coals.v{seed}', ember_material()))
    fl = trees.Acc()                                                   # flames: soft-edged tongues licking up out of the coals
    for k in range(int(rng.integers(5, 9))):
        tongue(fl, Vector((*rng.normal(0, R * .25, 2), top + .44)), rng.uniform(.18, .42), rng.uniform(.05, .09), rng)
    objs.append(fl.build(f'flames.v{seed}', flame_material()))
    L_ = bpy.data.lights.new(f'fire.v{seed}', 'POINT'); L_.energy = 260; L_.color = (1, .55, .25); L_.shadow_soft_size = .15
    lo = bpy.data.objects.new(f'fire.v{seed}', L_); lo.location = (0, 0, top + .55); objs.append(lo)
    stones = vg.joined_copy(objs[:nbk - 1], f'tmp.pillar{seed}')   # no snow on the capstone under the fire
    cap = kit.snowcap(stones, seed, depth=.06, cover=.5, voxel=.015, island=.03); cap.parent = None
    dr = kit.drift(stones, seed, height=.25, reach=.7, wind=wind, res=.03, fillet=.06); dr.parent = None
    bpy.data.objects.remove(stones); objs += [cap, dr]
    vg.litter(objs, seed, 2.2, keep=vg.bvh_of(objs[:nbk]), clumps=(2, 4))
    return objs, dict(target=(0, 0, top * .75), dist=5.2, height=1.8, az=rng.uniform(0, 360), lens=35)

KINDS = {'fence': fence, 'brazier': brazier}

if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    vg.run_stage(ARGS, OUT, prefix='vik', kinds=KINDS)
