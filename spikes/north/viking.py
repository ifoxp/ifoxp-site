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
        tc = node(nt, 'ShaderNodeTexCoord'); v = node(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); v.inputs['Scale'].default_value = 34.0
        L(tc.outputs['Object'], v.inputs['Vector'])
        r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = .035; r.inputs['From Max'].default_value = .0   # thin cracks, not a giraffe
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
        em = node(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = 3.5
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
        mp.inputs['Scale'].default_value = (.12, .12, .12); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])   # one block, not stacked slabs
        b = textured_bsdf(nt, mp.outputs['Vector'], 'cliff_side', tint=(.82, .86, .92), saturation=.2, value=.85, normal=1.4)
        col = b.inputs['Base Color'].links[0].from_socket; L = nt.links.new          # granite: the photo's streaks flattened, grey speckle over it
        bc = node(nt, 'ShaderNodeBrightContrast'); bc.inputs['Contrast'].default_value = -.45; L(col, bc.inputs['Color'])
        sp = node(nt, 'ShaderNodeTexVoronoi', Scale=180.0); L(tc.outputs['Object'], sp.inputs['Vector'])
        mx = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs['Factor'].default_value = .35; ci = [k for k in mx.inputs if k.type == 'RGBA']
        L(bc.outputs[0], ci[0]); L(sp.outputs['Color'], ci[1]); L([k for k in mx.outputs if k.type == 'RGBA'][0], b.inputs['Base Color'])
        nt.links.new(b.outputs[0], out.inputs[0])
        return m
    return trees.mat('blockstone', make)

def char_material():
    """Charred wood: black, a little sheen, thin orange cracks glowing only underneath."""
    def make():
        m = bpy.data.materials.new('char'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L = nt.links.new
        p.inputs['Base Color'].default_value = (.018, .016, .015, 1); p.inputs['Roughness'].default_value = .7
        tc = node(nt, 'ShaderNodeTexCoord'); v = node(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); v.inputs['Scale'].default_value = 25.0; L(tc.outputs['Object'], v.inputs['Vector'])
        r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = .025; r.inputs['From Max'].default_value = .0; L(v.outputs['Distance'], r.inputs['Value'])
        g = node(nt, 'ShaderNodeNewGeometry'); z = node(nt, 'ShaderNodeSeparateXYZ'); L(g.outputs['Normal'], z.inputs['Vector'])
        dn = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); dn.inputs['From Min'].default_value = .2; dn.inputs['From Max'].default_value = -.5; L(z.outputs['Z'], dn.inputs['Value'])
        k = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(r.outputs['Result'], k.inputs[0]); L(dn.outputs['Result'], k.inputs[1])
        k2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); k2.inputs[1].default_value = 4.0; L(k.outputs[0], k2.inputs[0])
        p.inputs['Emission Color'].default_value = (1, .3, .05, 1); L(k2.outputs[0], p.inputs['Emission Strength'])
        return m
    return trees.mat('char', make)

def plank_material():
    """Split boards: grey weathered planks, the grain running along them, dark seams."""
    def make():
        m = bpy.data.materials.new('planks'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L = nt.links.new
        tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2, 60, 2); L(tc.outputs['Object'], mp.inputs['Vector'])
        nz = node(nt, 'ShaderNodeTexNoise', Scale=1.0, Detail=10.0, Roughness=.7); L(mp.outputs['Vector'], nz.inputs['Vector'])
        ramp = node(nt, 'ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (.09, .085, .08, 1); ramp.color_ramp.elements[1].color = (.28, .27, .26, 1)
        L(nz.outputs['Fac'], ramp.inputs['Fac']); L(ramp.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .9
        b = node(nt, 'ShaderNodeBump', Strength=.4); L(nz.outputs['Fac'], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
        return m
    return trees.mat('planks', make)

def square(n):
    """n points round the unit square (corners at +-1)."""
    out = []
    for k in range(n):
        t = 4 * k / n; side, f = int(t), t % 1 * 2 - 1
        out.append([(f, -1), (1, f), (-f, 1), (-1, -f)][side])
    return out

def outline_drift(pts, seed, height, reach, wind):
    """A drift from a dense outline at the ground (a box or a post's foot gives too few vertices there: the rim combs)."""
    me = bpy.data.meshes.new('tmp.outline'); vs = []
    for q in pts: vs += [q + Vector((.01, 0, 0)), q + Vector((0, .01, 0)), q + Vector((-.01, 0, 0))]
    me.from_pydata(vs, [], [(i, i + 1, i + 2) for i in range(0, len(vs), 3)]); o = bpy.data.objects.new('tmp.outline', me)
    dr = kit.drift(o, seed, height=height, reach=reach, wind=wind, res=.03, fillet=.05); dr.parent = None; dr.name = f'outlinedrift.{seed}'
    bpy.data.objects.remove(o)
    return dr

# ---------------------------------------------------------------- parts
def pole(p0, p1, r, rng, crook=.04, n=8):
    """A rough-hewn pole between two points: a slight crook, a little taper. Returns (points, radii) for trees.tubes."""
    d = p1 - p0; L_ = d.length; side = d.orthogonal().normalized(); up2 = d.cross(side).normalized(); ph = rng.uniform(0, 100)
    pts = [p0 + d * (k / n) + (side * noise.noise(Vector((k * .4, ph, 0))) + up2 * noise.noise(Vector((k * .4, ph + 7, 0)))) * crook * L_ * math.sin(math.pi * k / n) for k in range(n + 1)]
    return pts, [r * (1 - .35 * k / n) for k in range(n + 1)]   # tapered, 12 -> 8 cm on a post

def lash(acc, c, a, b, r, rng, turns=(5, 8)):
    """Rope lashed round a joint of two poles (axes a, b, radius r): a figure-of-eight of tight turns."""
    nT = int(rng.integers(*turns)); pts = []; n = nT * 24
    for k in range(n + 1):
        t = k / 24 * 2 * math.pi; ax = a if (k // 24) % 2 == 0 else b                # alternate round each pole
        u = ax.orthogonal().normalized(); v = ax.cross(u).normalized(); s = (k % 24) / 24 - .5
        pts.append(c + (u * math.cos(t) + v * math.sin(t)) * (r * 1.12) + ax * s * r * 2.2 + Vector(rng.normal(0, .002, 3)))   # wraps spread along each pole
    acc.append((pts, [.016] * len(pts)))
    tail = [c + (a.cross(b).normalized() if a.cross(b).length > 1e-3 else Vector((1, 0, 0))) * r * 1.2]   # a frayed tail hanging off the knot
    for k in range(5): tail.append(tail[-1] + Vector((*rng.normal(0, .01, 2), -.04)))
    acc.append((tail, [.014, .013, .011, .009, .007, .005]))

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
        lash(ropes, top + Vector((0, 0, r * 1.2)), d, (k1 - f1).normalized(), r, rng, turns=(4, 6))   # and the rail bound into the crotch
    rails = []
    for i in range(nb):
        if i == broken:                                                  # its rail has slipped off one post: one end still up, the other in the snow
            p0 = tops[i] + Vector((0, 0, r * 1.2)); p1 = tops[i + 1] + Vector((0, 0, -H + r * .8)) + s * .25
            rails.append(pole(p0 - d * .25, p1 + d * .1, r * .9, rng)); continue
        p0, p1 = tops[i] + Vector((0, 0, r * 1.2)), tops[i + 1] + Vector((0, 0, r * 1.2))
        rails.append(pole(p0 - d * rng.uniform(.2, .4), p1 + d * rng.uniform(.2, .4), r * rng.uniform(.8, 1.15), rng, crook=.035))
        if rng.random() < .5:                                             # a lower rail, lashed lower down the X
            q0, q1 = p0 - Vector((0, 0, H * .45)), p1 - Vector((0, 0, H * .45))
            rails.append(pole(q0 - d * .2, q1 + d * .2, r * .8, rng, crook=.02))
    wood = vg.wood_material('snag', twig=True)
    po = trees.tubes(f'fenceposts.v{seed}', poles, wood); ra = trees.tubes(f'fencerails.v{seed}', rails, wood)
    rp = trees.tubes(f'fencerope.v{seed}', ropes, rope_material())
    objs = [po, ra, rp]
    tmp = vg.joined_copy([ra, rp, po], f'tmp.rails{seed}')
    cap = woodsnow.loaf(tmp, seed, depth=.09, cover=.5, voxel=.012, island=.02, gaps=.15, end_fade=.05, name=f'fencesnow.v{seed}')   # a pillow along the rails, caps on the post ends
    cap.parent = None; bpy.data.objects.remove(tmp); objs.append(cap)
    line = bpy.data.meshes.new('tmp.line'); vs = []                    # one continuous drift along the whole fence line, not a cone per post
    for x in np.arange(-nb / 2 * bay, nb / 2 * bay, .05):
        c = d * x + s * (bend * x * x / bay); vs += [c + s * .03, c - s * .03, c + s * .03 + d * .05, c - s * .03 + d * .05]
    line.from_pydata(vs, [], [(i, i + 1, i + 3, i + 2) for i in range(0, len(vs), 4)]); lo_ = bpy.data.objects.new('tmp.line', line)
    dr = kit.drift(lo_, seed, height=rng.uniform(.2, .32), reach=.9, wind=wind, res=.04, fillet=.05); dr.parent = None; dr.name = f'fencedrift.v{seed}'
    bpy.data.objects.remove(lo_); objs.append(dr)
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
    w0 = rng.uniform(.55, .68); nbk = 3
    for k in range(nbk):                                               # a wide plinth, a tall chamfered monolith, a thin capstone
        w = (w0 * 1.35, w0, w0 * 1.15)[k]; h = (rng.uniform(.22, .3), rng.uniform(1.0, 1.35), rng.uniform(.14, .2))[k]
        b = block(f'pillar.v{seed}.{k}', (w, w * rng.uniform(.92, 1.0), h), seed * 10 + k, bevel=(.05, .07, .04)[k])
        b.data.transform(Matrix.Translation((rng.normal(0, .015), rng.normal(0, .015), z + h / 2)) @ Matrix.Rotation(rng.normal(0, .04), 4, 'Z')); b.data.update()
        objs.append(b); z += h; wt = w
    top = z; iron = iron_material(); bx, by = 1.0, objs[1].dimensions.y / objs[1].dimensions.x
    zb = objs[0].dimensions.z - .15 + objs[1].dimensions.z * rng.uniform(.55, .7); wb = w0 / 2; band = []   # our own carved band: three strands braided round the monolith
    for k in range(3):
        pts = []
        for t in np.linspace(0, 1, 300):
            th = 2 * math.pi * 3 * t + k * 2 * math.pi / 3; c_, s_ = math.cos(th), math.sin(th); rq = wb / max(abs(c_), abs(s_)) ** .9 * 1.0
            pts.append(Vector((c_ * rq * bx, s_ * rq * by, zb + .07 * math.sin(2 * math.pi * 3 * t * 3 + k * 2.1))))   # sunk half into each face
        band.append((pts, [.02] * len(pts)))
    objs.append(trees.tubes(f'pillarband.v{seed}', band, stone_material()))
    R = w0 * rng.uniform(.62, .72); bowl = lathe(f'bowl.v{seed}', [(.05, 0), (R * .5, .03), (R * .8, .16), (R * .95, .32), (R * 1.06, .4), (R * 1.08, .42), (R * .98, .41), (R * .86, .3), (R * .7, .14), (R * .4, .06), (.04, .05)], iron)   # a deep forged bowl with a rolled lip
    bowl.data.transform(Matrix.Translation((0, 0, top + .1))); bowl.data.update(); objs.append(bowl)   # low on short legs, a heavy bowl, not a grill
    legs, bands = [], []
    for k in range(3):                                                 # three legs, bent out at the foot
        a = 2 * math.pi * k / 3 + rng.uniform(-.1, .1); o = Vector((math.cos(a), math.sin(a), 0)); fr = min(R * 1.1, wt * .42)   # the feet on the capstone
        legs.append(([o * R * .8 + Vector((0, 0, top + .26)), o * (R * .8 + fr) * .5 + Vector((0, 0, top + .08)), o * fr + Vector((0, 0, top + .01))], [.03, .03, .034]))
    for zz, rr in ((.18, R * .86), (.32, R * .99)):                    # forged bands round the bowl
        bands.append(([Vector((math.cos(t) * rr, math.sin(t) * rr, top + zz)) for t in np.linspace(0, 2 * math.pi, 41)], [.016] * 41))
    for k in range(int(rng.integers(9, 13))):                          # a cage of bars rising out of the rim, curling out
        a = 2 * math.pi * k / 12 + rng.uniform(-.05, .05); o = Vector((math.cos(a), math.sin(a), 0))
        bands.append(([o * R * 1.0 + Vector((0, 0, top + .4)), o * R * 1.08 + Vector((0, 0, top + .55)), o * R * 1.2 + Vector((0, 0, top + .66))], [.014, .013, .011]))
    objs.append(trees.tubes(f'brazieriron.v{seed}', legs + bands, iron))
    acc = trees.Acc()                                                  # coals heaped in the bowl
    for k in range(int(rng.integers(14, 22))):
        q = Vector((*rng.normal(0, R * .3, 2), 0)); q.z = top + .44 + rng.uniform(0, .08) - q.length * .3
        acc.blob(q, rng.uniform(.04, .08), int(rng.integers(999)), flat=.7, subdiv=1, rough=.4)
    objs.append(acc.build(f'coals.v{seed}', ember_material()))
    fl = trees.Acc()                                                   # flames: soft-edged tongues licking up out of the coals
    for k in range(int(rng.integers(7, 11))):                         # flames 1.3-1.5x the bowl's height, filling its width
        tongue(fl, Vector((*rng.normal(0, R * .3, 2), top + .46)), rng.uniform(.4, .65), rng.uniform(.06, .1), rng)
    objs.append(fl.build(f'flames.v{seed}', flame_material()))
    L_ = bpy.data.lights.new(f'fire.v{seed}', 'POINT'); L_.energy = 420; L_.color = (1, .47, .16); L_.shadow_soft_size = .15   # ~1900 K
    lo = bpy.data.objects.new(f'fire.v{seed}', L_); lo.location = (0, 0, top + .62); objs.append(lo)
    stones = vg.joined_copy(objs[:nbk - 1], f'tmp.pillar{seed}')   # no snow on the capstone under the fire
    cap = kit.snowcap(stones, seed, depth=.08, cover=.5, voxel=.015, island=.03, peaks=0); cap.parent = None
    dr = outline_drift([Vector((x * objs[0].dimensions.x / 2 * 1.02, y * objs[0].dimensions.y / 2 * 1.02, 0)) for x, y in square(80)], seed, height=.28, reach=.7, wind=wind)
    bpy.data.objects.remove(stones); objs += [cap, dr]
    vg.litter(objs, seed, 2.2, keep=vg.bvh_of(objs[:nbk]), clumps=(2, 4))
    return objs, dict(target=(0, 0, top * .75), dist=5.2, height=1.8, az=rng.uniform(0, 360), lens=35)

def carved_material():
    """The carved band: the post's dead wood a little darker in the cuts, with old red ochre left in the grooves."""
    def make():
        m = vg.wood_material('snag').copy(); m.name = 'carved'; nt = m.node_tree; L = nt.links.new
        p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); src = p.inputs['Base Color'].links[0].from_socket
        tc = node(nt, 'ShaderNodeTexCoord'); nz = node(nt, 'ShaderNodeTexNoise', Scale=9.0, Detail=6.0); L(tc.outputs['Object'], nz.inputs['Vector'])
        r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = .45; r.inputs['From Max'].default_value = .6
        r.inputs['To Max'].default_value = .3; L(nz.outputs['Fac'], r.inputs['Value'])
        mx = node(nt, 'ShaderNodeMix', data_type='RGBA'); ci = [k for k in mx.inputs if k.type == 'RGBA']
        L(r.outputs['Result'], mx.inputs['Factor']); L(src, ci[0]); ci[1].default_value = (.34, .1, .06, 1)
        L([k for k in mx.outputs if k.type == 'RGBA'][0], p.inputs['Base Color'])
        return m
    return trees.mat('carved', make)

def carved_post(seed):
    """A carved wooden post of our own design: a squared, weathered timber 2.2-2.8 m, leaning a little, its top cut to
    a low pyramid; a band of two interlaced strands winds round its upper third, over and under, with old ochre in the
    cuts; a cap of snow on the top, a drift at its foot."""
    import bmesh
    rng = np.random.default_rng(seed + 82000); wind, _ = vg.wind_of(rng)
    H = rng.uniform(2.2, 2.8); w = rng.uniform(.26, .34)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=Vector((w, w * rng.uniform(.85, 1), H)), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector((0, 0, H / 2 - .3)), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.02, segments=2, affect='EDGES')
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=10, use_grid_fill=True)
    ph = rng.uniform(0, 100); top = H - .3
    for v in bm.verts:
        if v.co.z > top - w * .3: v.co.xy *= max(.15, (top + w * .2 - v.co.z) / (w * .5))     # the top cut to a low pyramid
        elif top - w * .3 - .26 < v.co.z < top - w * .3 - .16: v.co.xy *= .86                 # a notched neck below the cap
        n_ = Vector((v.co.x, v.co.y, 0)).normalized()
        v.co += n_ * (.006 * noise.noise(v.co * 4 + Vector((ph, 0, 0))) - .01 * abs(noise.noise(Vector((v.co.z * 3, ph, 0)))))   # adzed, checked
    me = bpy.data.meshes.new(f'post.v{seed}'); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update(); me.materials.append(vg.wood_material('snag'))
    po = bpy.data.objects.new(f'post.v{seed}', me)
    strands = []; z0, z1 = top - w * .4 - H * .18, top - w * .4; turns = rng.uniform(3.0, 3.6)
    for k in range(3):                                                 # two strands, half sunk in the wood, crossing over and under
        pts, rr = [], []
        for t in np.linspace(0, 1, 260):
            th = 2 * math.pi * turns * t + k * 2 * math.pi / 3; c_, s_ = math.cos(th), math.sin(th)
            rq = .5 * w / max(abs(c_), abs(s_)) ** .85                     # round the squared section
            rq = rq * .975 + .008 * math.sin(2 * math.pi * turns * 3 * t + k * 2.1)   # sunk into the wood, over and under at every crossing
            pts.append(Vector((c_ * rq, s_ * rq, z0 + (z1 - z0) * (.5 + .45 * math.sin(2 * math.pi * turns * t * .5 + k * 2.1))))); rr.append(.017)
        strands.append((pts, rr))
    pass                                                               # (no bead lines: a circle round a square post floats at its corners)

    band = trees.tubes(f'postband.v{seed}', strands, carved_material())
    tl = Matrix.Rotation(math.radians(rng.uniform(2, 6)), 4, Vector((*rng.normal(0, 1, 2), 0)).normalized())
    for o in (po, band): o.data.transform(tl); o.data.update()
    objs = [po, band]
    cap = kit.snowcap(po, seed, depth=.05, cover=.55, voxel=.012, island=.02, peaks=0); cap.parent = None; objs.append(cap)
    objs.append(outline_drift([Vector((x * w / 2 * 1.05, y * w / 2 * 1.05, 0)) for x, y in square(40)], seed, height=.2, reach=.5, wind=wind))   # a wind drift, not a cone
    vg.litter(objs, seed, 1.8, keep=vg.bvh_of([po]), clumps=(2, 4))
    return objs, dict(target=(0, 0, H * .55), dist=3.6, height=1.6, az=rng.uniform(0, 360), lens=35)

def crate(name, size, seed):
    """A plank crate with two iron straps."""
    import bmesh
    rng = np.random.default_rng(seed); objs = []
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.012, segments=2, affect='EDGES'); bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=8, use_grid_fill=True)
    for v in bm.verts:                                                  # plank seams: grooves every ~12 cm round the sides
        if abs(v.co.z) < size[2] / 2 - .01: v.co += Vector((v.co.x, v.co.y, 0)).normalized() * -.006 * (abs(math.sin(v.co.z / .12 * math.pi)) < .15)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.update(); me.materials.append(plank_material())
    objs.append(bpy.data.objects.new(name, me)); st = []
    for x in (-size[0] * .3, size[0] * .3):
        pts = [Vector((x, -size[1] / 2 - .006, -size[2] / 2)), Vector((x, -size[1] / 2 - .006, size[2] / 2 + .006)), Vector((x, size[1] / 2 + .006, size[2] / 2 + .006)), Vector((x, size[1] / 2 + .006, -size[2] / 2))]
        st.append((pts, [.008] * 4))
    objs.append(trees.tubes(name + '.straps', st, iron_material()))
    return objs

def camp(seed):
    """A camp ring: 9-13 stones round a small fire of charred logs, embers and a few flames; a log laid as a bench and
    two crates by it; the snow trodden back from the fire."""
    rng = np.random.default_rng(seed + 83000); wind, _ = vg.wind_of(rng)
    objs = []; Rr = rng.uniform(.55, .75); n = int(rng.integers(9, 14))
    for k in range(n):                                                  # the ring of stones
        a = 2 * math.pi * k / n + rng.normal(0, .08); o, ps = vg.pebble(seed * 40 + k, rng.uniform(.3, .45))
        vg.place([o, *ps], (math.cos(a) * Rr, math.sin(a) * Rr, 0), rng.uniform(0, 6.3)); objs += [o, *ps]
    char = char_material()
    logs = []
    for k in range(int(rng.integers(3, 5))):                            # charred logs, ends to the middle
        a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), 0)); L_ = rng.uniform(.5, .8)
        logs.append(vg.pole(d * Rr * .9 + Vector((0, 0, .06)), -d * .05 + Vector((0, 0, .1 + .04 * k)), rng.uniform(.04, .06), rng) if hasattr(vg, 'pole') else pole(d * Rr * .9 + Vector((0, 0, .06)), -d * .05 + Vector((0, 0, .1 + .04 * k)), rng.uniform(.04, .06), rng))
    objs.append(trees.tubes(f'camplogs.v{seed}', logs, char))
    acc = trees.Acc()
    for k in range(int(rng.integers(10, 16))):
        q = Vector((*rng.normal(0, Rr * .3, 2), .03)); acc.blob(q, rng.uniform(.03, .06), int(rng.integers(999)), flat=.6, subdiv=1, rough=.4)
    objs.append(acc.build(f'campcoals.v{seed}', ember_material()))
    fl = trees.Acc()
    for k in range(int(rng.integers(5, 8))): tongue(fl, Vector((*rng.normal(0, .1, 2), .1)), rng.uniform(.3, .55), rng.uniform(.06, .1), rng)
    objs.append(fl.build(f'campflames.v{seed}', flame_material()))
    Lf = bpy.data.lights.new(f'campfire.v{seed}', 'POINT'); Lf.energy = 130; Lf.color = (1, .47, .16); Lf.shadow_soft_size = .2   # ~1900 K, not blowing out the snow
    lo = bpy.data.objects.new(f'campfire.v{seed}', Lf); lo.location = (0, 0, .6); objs.append(lo)
    az = rng.uniform(0, 360); ca = math.radians(az); a = math.atan2(math.cos(ca), -math.sin(ca)) + rng.uniform(-.6, .6)   # the bench beyond the fire from the camera
    d = Vector((math.cos(a), math.sin(a), 0)); sd = Vector((-d.y, d.x, 0))
    Lb = rng.uniform(2.2, 3.0); Rb = rng.uniform(.18, .24); c = d * (Rr + 1.0) - sd * Lb / 2 + Vector((0, 0, Rb * .6))
    bt = vg.dead_trunk(f'campbench.v{seed}', Lb, Rb, seed + 7, butt='snapped', stubs=(0, 2), longs=0, twigs=False, top=.3)
    objs += vg.lay(bt, vg.Path([c, c + sd * (Lb + 1)]), ice=0, depth=.05)   # a thin cap: the log shows
    for k in range(int(rng.integers(1, 3))):                            # crates stacked by the bench
        sz = (rng.uniform(.45, .6), rng.uniform(.38, .48), rng.uniform(.35, .45)); q = d * (Rr + 1.0 + k * .1) + sd * (Lb * .5 + .45 + k * .6) * rng.choice([-1, 1])   # by the bench's end, beyond the fire
        cr = crate(f'crate.v{seed}.{k}', sz, seed * 9 + k); M = Matrix.Translation(q + Vector((0, 0, sz[2] / 2 - .03 + k * 0))) @ Matrix.Rotation(rng.uniform(0, 6.3), 4, 'Z')
        for o in cr: o.data.transform(M); o.data.update()
        tmpc = vg.joined_copy(cr[:1], f'tmp.crate{seed}{k}'); cc = kit.snowcap(tmpc, seed + k, depth=.05, cover=.5, voxel=.012, island=.02, peaks=0); cc.parent = None
        bpy.data.objects.remove(tmpc); objs += cr + [cc]
    vg.litter(objs, seed, 2.8, keep=vg.bvh_of([o for o in objs if o.type == 'MESH' and o.parent is None]), clumps=(2, 4), avoid=lambda p: p.xy.length < Rr + .3)
    return objs, dict(target=(0, 0, .35), dist=3.8, height=1.5, az=az, lens=32)

KINDS = {'fence': fence, 'brazier': brazier, 'post': carved_post, 'camp': camp}

if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    vg.run_stage(ARGS, OUT, prefix='vik', kinds=KINDS)
