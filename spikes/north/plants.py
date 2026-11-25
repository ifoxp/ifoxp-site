# Winter plants for the near foreground, built in code: dry grass tufts and bare bushes (Poly Haven grass is green
# and a million polygons a clump; its shrubs are in leaf). Own script, so tuning plants never touches rocks or wood.
#
#   blender -b -P plants.py -- sheet <first_seed> herbs|shrubs    # a row of 3 per kind
#   herbs: tussock, matted grass, reed plumes, umbellifer stalks, bracken; shrubs: bare, dry-leaved, juniper, wild rose, dwarf mat
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, noise
from lib import node
import kit, woodsnow

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
FIRST = int(ARGS[1]) if len(ARGS) > 1 else 1
OUT = os.path.expanduser('~/ff/out/kit'); os.makedirs(OUT, exist_ok=True)

def _snow_dust(nt, col, amount, lo=.45, hi=.8):
    """Mix snow white into col on faces that look up (broken by noise): the dusting on blades and twigs."""
    L = nt.links.new
    geo = node(nt, 'ShaderNodeNewGeometry'); sz = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sz.inputs['Vector'])
    nz = node(nt, 'ShaderNodeTexNoise', Scale=30.0, Detail=3.0); L(geo.outputs['Position'], nz.inputs['Vector'])
    add = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(nz.outputs['Fac'], add.inputs[0]); add.inputs[1].default_value = .4; L(sz.outputs['Z'], add.inputs[2])
    mr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); mr.inputs['From Min'].default_value = lo + .2; mr.inputs['From Max'].default_value = hi + .2
    mr.inputs['To Max'].default_value = amount; L(add.outputs[0], mr.inputs['Value'])
    mix = node(nt, 'ShaderNodeMix', data_type='RGBA'); ci = [k for k in mix.inputs if k.type == 'RGBA']
    L(mr.outputs['Result'], mix.inputs['Factor']); L(col, ci[0]); ci[1].default_value = (.78, .82, .88, 1)
    return [k for k in mix.outputs if k.type == 'RGBA'][0], mr.outputs['Result']

def mound(name, seed, reach, height, res=.015):
    """A smooth low mound of snow round a plant's base (a bank around every blade would be lumpy); its rim tucks
    under the ground snow."""
    n = int(2 * reach * 1.8 / res) + 1
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=reach * 3.6)
    g = bpy.context.active_object
    for c in list(g.users_collection): c.objects.unlink(g)
    g.name = name + '.mound'; me = g.data; gp, _, _ = kit.mesh_arrays(me)
    r = np.hypot(gp[:, 0], gp[:, 1]) / (reach * (.85 + .3 * kit.fractal(gp * [1, 1, 0], seed + 9, 1.2 / reach)))
    gp[:, 2] = height * np.exp(-2.5 * r * r) - .006 * kit.smoothstep(1.1, 1.5, r)
    me.vertices.foreach_set('co', gp.astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    me.materials.append(kit.snow_material())
    return g

# ---------------------------------------------------------------- dry grass
_grass = None
def grass_material():
    global _grass
    if _grass: return _grass
    m = bpy.data.materials.new('dry_grass'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); p = node(nt, 'ShaderNodeBsdfPrincipled')
    p.inputs['Roughness'].default_value = .65
    rnd = node(nt, 'ShaderNodeAttribute', attribute_name='rnd'); hgt = node(nt, 'ShaderNodeAttribute', attribute_name='s')
    ramp = node(nt, 'ShaderNodeValToRGB'); el = ramp.color_ramp.elements
    el[0].color = (.32, .26, .16, 1); el[1].color = (.78, .66, .42, 1); el.new(.55).color = (.62, .50, .28, 1); el.new(.85).color = (.55, .54, .48, 1)   # straw, gold, a few grey dead blades
    L(rnd.outputs['Fac'], ramp.inputs['Fac'])
    base = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); ci = [k for k in base.inputs if k.type == 'RGBA']
    dark = node(nt, 'ShaderNodeMapRange'); dark.inputs['To Min'].default_value = .45; L(hgt.outputs['Fac'], dark.inputs['Value'])   # darker and damp near the snow
    L(dark.outputs['Result'], base.inputs['Factor']); L(ramp.outputs['Color'], ci[0]); ci[1].default_value = (.5, .45, .4, 1)
    inv = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); inv.inputs[0].default_value = 1.0; L(dark.outputs['Result'], inv.inputs[1])
    L(inv.outputs[0], base.inputs['Factor'])
    col, _ = _snow_dust(nt, [k for k in base.outputs if k.type == 'RGBA'][0], .5, .55, .9)
    L(col, p.inputs['Base Color'])
    tr = node(nt, 'ShaderNodeBsdfTranslucent'); L(ramp.outputs['Color'], tr.inputs['Color'])
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = .3; L(p.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])   # the low sun shines through
    L(mx.outputs[0], out.inputs['Surface'])
    _grass = m
    return m

def tuft(seed):
    """A clump of dry grass: blades lean out more the further from the centre they start, bend over towards the
    tip; some are broken, some pressed flat by snow. They rise out of the snow from 6 cm below it."""
    rng = np.random.default_rng(seed + 5000)
    n = int(rng.integers(180, 420)); L0 = rng.uniform(.3, .65); R0 = rng.uniform(.05, .13)
    verts, faces, rnd, ss = [], [], [], []
    SEG = 7
    for b in range(n):
        r = R0 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * math.pi)
        base = Vector((r * math.cos(a), r * math.sin(a), -.06))
        length = L0 * rng.uniform(.5, 1.1)
        lean = rng.uniform(.05, .45) + .7 * r / R0
        az = a + rng.normal(0, .5)
        droop = rng.uniform(.4, 2.0)
        if rng.random() < .3: lean, droop = rng.uniform(.9, 1.4), rng.uniform(.2, .8)   # flopped over, pressed down by snow
        broken = rng.random() < .15
        if broken: length *= rng.uniform(.4, .7)
        w = rng.uniform(.004, .009); twist = rng.uniform(0, math.pi); rv = rng.random()
        side = Vector((-math.sin(az), math.cos(az), 0)); side = Matrix.Rotation(twist * .3, 3, Vector((math.cos(az), math.sin(az), 0))) @ side
        p = base.copy(); k0 = len(verts)
        for k in range(SEG + 1):
            s = k / SEG
            th = lean + droop * s * s + (1.6 if broken and k == SEG else 0)
            if k:
                d = Vector((math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th)))
                p = p + d * (length / SEG)
            half = w * (1 - s) ** .7 + .0004
            verts += [tuple(p - side * half), tuple(p + side * half)]; rnd += [rv, rv]; ss += [s, s]
        for k in range(SEG):
            i = k0 + 2 * k; faces.append((i, i + 1, i + 3, i + 2))
    me = bpy.data.meshes.new(f'tuft.v{seed}'); me.from_pydata(verts, [], faces); me.update()
    for name, val in (('rnd', rnd), ('s', ss)):
        at = me.attributes.new(name, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(val, np.float32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    me.materials.append(grass_material())
    o = bpy.data.objects.new(f'tuft.v{seed}', me); o['seed'] = seed
    return o, [mound(o.name, seed, R0 + rng.uniform(.08, .16), rng.uniform(.03, .07))], max(L0, 2 * R0) + .2

# ---------------------------------------------------------------- bare bushes
BARK = {'dogwood': (.30, .05, .035), 'willow': (.26, .24, .15), 'dark': (.10, .075, .06)}   # red stems, grey-olive, near black
_bush = {}
def bush_material(kind):
    if kind in _bush: return _bush[kind]
    m = bpy.data.materials.new(f'twigs_{kind}'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); p = node(nt, 'ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value = .55
    nz = node(nt, 'ShaderNodeTexNoise', Scale=40.0, Detail=4.0); geo = node(nt, 'ShaderNodeNewGeometry'); L(geo.outputs['Position'], nz.inputs['Vector'])
    ramp = node(nt, 'ShaderNodeValToRGB'); c = BARK[kind]
    ramp.color_ramp.elements[0].color = (*(v * .6 for v in c), 1); ramp.color_ramp.elements[1].color = (*(min(1, v * 1.5) for v in c), 1)
    L(nz.outputs['Fac'], ramp.inputs['Fac'])
    col, _ = _snow_dust(nt, ramp.outputs['Color'], .95, .4, .7)
    L(col, p.inputs['Base Color'])
    L(p.outputs[0], out.inputs['Surface'])
    _bush[kind] = m
    return m

_leaf = None
def leaf_material():
    global _leaf
    if _leaf: return _leaf
    m = bpy.data.materials.new('dry_leaf'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); p = node(nt, 'ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value = .6
    rnd = node(nt, 'ShaderNodeAttribute', attribute_name='rnd')
    ramp = node(nt, 'ShaderNodeValToRGB'); el_ = ramp.color_ramp.elements; el_[0].color = (.24, .11, .04, 1); el_[1].color = (.62, .50, .34, 1); el_.new(.45).color = (.50, .28, .10, 1)   # winter-kept beech/oak leaves: dark copper, rust, bleached tan
    L(rnd.outputs['Fac'], ramp.inputs['Fac'])
    col, _ = _snow_dust(nt, ramp.outputs['Color'], .6, .6, .95)
    L(col, p.inputs['Base Color'])
    tr = node(nt, 'ShaderNodeBsdfTranslucent'); L(ramp.outputs['Color'], tr.inputs['Color'])
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = .4; L(p.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs['Surface'])
    _leaf = m
    return m

def bush(seed, leaves=False):
    """A bare shrub 0.6-1.6 m: 3-8 stems from the snow, each branching three or four times, twigs reaching up to
    the light; optional dry leaves kept at the twig ends."""
    rng = np.random.default_rng(seed + 6000)
    H = rng.uniform(.6, 1.6); kind = rng.choice(list(BARK))
    splines, tips = [], []
    def grow(p, d, length, rad, depth):
        pts, rr = [p.copy()], [rad]
        n = 6
        for k in range(1, n + 1):
            jitter = Vector(rng.normal(0, .18, 3))
            d = (d + jitter + Vector((0, 0, .12)) - Vector((0, 0, .06 * (3 - depth)))).normalized()
            p = p + d * (length / n); pts.append(p.copy()); rr.append(rad * (1 - .55 * k / n))
        splines.append((pts, rr))
        if depth == 0:
            tips.append((p, d)); return
        for _ in range(int(rng.integers(3, 6)) if depth > 1 else int(rng.integers(2, 5))):
            i = int(rng.integers(2, n + 1)); pos = pts[i]
            perp = d.orthogonal().normalized(); perp = Matrix.Rotation(rng.uniform(0, 2 * math.pi), 3, d) @ perp
            nd = (d * math.cos(math.radians(rng.uniform(25, 55))) + perp * math.sin(math.radians(rng.uniform(25, 55)))).normalized()
            grow(pos, nd, length * rng.uniform(.4, .65) * (1.2 - i / n * .4), rr[i] * .7, depth - 1)
    for s in range(int(rng.integers(5, 12))):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0, .12)
        tilt = math.radians(rng.uniform(5, 35))
        d = Vector((math.sin(tilt) * math.cos(a), math.sin(tilt) * math.sin(a), math.cos(tilt)))
        grow(Vector((r * math.cos(a), r * math.sin(a), -.08)), d, H * rng.uniform(.6, 1.0), rng.uniform(.008, .016), 3)
    cu = bpy.data.curves.new(f'bush.v{seed}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 1; cu.use_fill_caps = True
    for pts, rr in splines:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for pt, q, r_ in zip(sp.points, pts, rr): pt.co = (*q, 1); pt.radius = max(r_, .001)
    tmp = bpy.data.objects.new('tmp', cu); bpy.context.scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    me.name = f'bush.v{seed}'; me.materials.clear(); me.materials.append(bush_material(kind))
    o = bpy.data.objects.new(f'bush.v{seed}', me); o['seed'] = seed
    parts = [woodsnow.bank(o, seed, height=rng.uniform(.04, .08), reach=.25, res=.02)]
    if leaves:
        lv, lf, lr = [], [], []
        zs = np.array([p.z for p, _ in tips]); zc = np.percentile(zs, 70)
        for (p, d) in tips:
            keep = .5 if p.z < zc else .15                    # marcescent leaves cling to the lower, inner twigs; winter has thinned them
            for _ in range(int(rng.integers(2, 6))):
                if rng.random() > keep: continue
                c = p - d * rng.uniform(0, .12); sz = rng.uniform(.04, .08)
                u = (Vector(rng.normal(0, 1, 3)) * .6 + Vector((0, 0, -1))).normalized()      # they hang
                v = u.cross(Vector(rng.normal(0, 1, 3))).normalized(); nrm = u.cross(v)
                k = len(lv); rv = rng.random(); cl = rng.uniform(.15, .45)
                ring = []
                for a in np.linspace(0, 2 * math.pi, 9)[:-1]:     # an oval, curled along its midrib
                    x, y = (math.cos(a) + 1) * .5, math.sin(a) * .3
                    ring.append(tuple(c + u * sz * x + v * sz * y + nrm * sz * cl * (y / .3) ** 2))
                lv += [tuple(c + u * sz * .5)] + ring
                for j in range(8): lf.append((k, k + 1 + j, k + 1 + (j + 1) % 8))
                lr += [rv] * 9
        lm = bpy.data.meshes.new(f'leaves.v{seed}'); lm.from_pydata(lv, [], lf); lm.update()
        at = lm.attributes.new('rnd', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(lr, np.float32))
        lm.materials.append(leaf_material())
        lo = bpy.data.objects.new(f'leaves.v{seed}', lm); lo.parent = o; parts.append(lo)
    return o, parts, H

# ---------------------------------------------------------------- shared builders for the other kinds
BARK.update({'rose': (.17, .06, .04), 'blueberry': (.11, .19, .045), 'heather': (.16, .07, .07), 'umbel': (.15, .12, .085),
             'juniper_wood': (.12, .09, .07), 'bracken_stem': (.22, .11, .05)})

class Acc:
    """Collects vertices, faces and per-vertex attributes for one mesh."""
    def __init__(self): self.v, self.f, self.a = [], [], {}
    def add(self, verts, faces, **attrs):
        k = len(self.v)
        for name in set(self.a) | set(attrs):
            col = self.a.setdefault(name, [0.0] * k); col += [attrs.get(name, 0.0)] * len(verts) if not isinstance(attrs.get(name), list) else attrs[name]
        self.v += [tuple(v) for v in verts]; self.f += [tuple(i + k for i in f) for f in faces]
    def ribbon(self, pts, halves, side, **attrs):
        """A flat strip along pts; halves = half width per point; side = one vector or one per point."""
        vs, fs = [], []
        for i, (p, h) in enumerate(zip(pts, halves)):
            sd = side[i] if isinstance(side, list) else side
            vs += [p - sd * h, p + sd * h]
        for i in range(len(pts) - 1): fs.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        self.add(vs, fs, **attrs)
    def blob(self, c, r, seed, flat=1.0, subdiv=2, rough=.2, **attrs):
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
        vs = []
        for v in bm.verts:
            q = v.co; k = 1 + rough * noise.noise(q * 2.5 + Vector((seed * 1.3, seed * .7, 0)))
            vs.append(Vector(c) + Vector((q.x * r * k, q.y * r * k, q.z * r * k * flat)))
        fs = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
        self.add(vs, fs, **attrs)
    def build(self, name, mat):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f); me.update()
        for an, val in self.a.items():
            val = val + [0.0] * (len(self.v) - len(val))
            at = me.attributes.new(an, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(val, np.float32))
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
        me.materials.append(mat)
        return bpy.data.objects.new(name, me)

def tubes(name, splines, mat, min_r=.001):
    """Round stems from (points, radii) polylines."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 1; cu.use_fill_caps = True
    for pts, rr in splines:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for pt, q, r_ in zip(sp.points, pts, rr): pt.co = (*q, 1); pt.radius = max(r_, min_r)
    tmp = bpy.data.objects.new('tmp', cu); bpy.context.scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    me.name = name; me.materials.clear(); me.materials.append(mat)
    return bpy.data.objects.new(name, me)

def skeleton(rng, stems, H, tilt, depth, rad, up=.12, grav=.06, jit=.18, kids=(3, 6), angle=(25, 55), arch=0.0, base_r=.12):
    """Branching stems: `stems` from the ground, each `depth` levels deep. arch bends long canes over (a rose)."""
    splines, tips, nodes = [], [], []
    def grow(p, d, length, rad, lvl):
        pts, rr = [p.copy()], [rad]; n = 6
        for k in range(1, n + 1):
            d = (d + Vector(rng.normal(0, jit, 3)) + Vector((0, 0, up)) - Vector((0, 0, grav * (depth - lvl) + arch * k / n))).normalized()
            p = p + d * (length / n); pts.append(p.copy()); rr.append(rad * (1 - .55 * k / n)); nodes.append((p.copy(), d.copy(), lvl))
        splines.append((pts, rr))
        if lvl == 0: tips.append((p, d)); return
        for _ in range(int(rng.integers(*kids))):
            i = int(rng.integers(2, n + 1))
            perp = Matrix.Rotation(rng.uniform(0, 2 * math.pi), 3, d) @ d.orthogonal().normalized()
            a = math.radians(rng.uniform(*angle))
            grow(pts[i], (d * math.cos(a) + perp * math.sin(a)).normalized(), length * rng.uniform(.4, .65) * (1.2 - i / n * .4), rr[i] * .7, lvl - 1)
    for _ in range(stems):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0, base_r); t = math.radians(rng.uniform(*tilt))
        d = Vector((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
        grow(Vector((r * math.cos(a), r * math.sin(a), -.06)), d, H * rng.uniform(.6, 1.0), rad * rng.uniform(.7, 1.3), depth)
    return splines, tips, nodes

def leafy_material(name, c0, c1, translucent=.35, dust=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); p = node(nt, 'ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value = .6
    rnd = node(nt, 'ShaderNodeAttribute', attribute_name='rnd')
    ramp = node(nt, 'ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*c0, 1); ramp.color_ramp.elements[1].color = (*c1, 1)
    L(rnd.outputs['Fac'], ramp.inputs['Fac'])
    col, _ = _snow_dust(nt, ramp.outputs['Color'], dust, .55, .9)
    L(col, p.inputs['Base Color'])
    tr = node(nt, 'ShaderNodeBsdfTranslucent'); L(ramp.outputs['Color'], tr.inputs['Color'])
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = translucent; L(p.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs['Surface'])
    return m

_mats = {}
def mat(key, fn):
    if key not in _mats: _mats[key] = fn()
    return _mats[key]

# ---------------------------------------------------------------- herbs
def matted(seed):
    """Short grass laid flat by snow in a wide patch, poking out of a low drift."""
    rng = np.random.default_rng(seed + 7000)
    R0 = rng.uniform(.15, .35); acc = Acc()
    for b in range(int(rng.integers(150, 350))):
        r = R0 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * math.pi)
        p = Vector((r * math.cos(a), r * math.sin(a), -.03)); length = rng.uniform(.1, .3)
        az = a + rng.normal(0, .9); lean = rng.uniform(.9, 1.45); droop = rng.uniform(.1, .6); w = rng.uniform(.003, .007); rv = rng.random()
        side = Vector((-math.sin(az), math.cos(az), 0)); pts = [p.copy()]
        for k in range(1, 6):
            th = lean + droop * (k / 5) ** 2
            p = p + Vector((math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th))) * length / 5; pts.append(p.copy())
        acc.ribbon(pts, [w * (1 - k / 5) ** .7 + .0004 for k in range(6)], side, rnd=rv, s=[k / 5 for k in range(6) for _ in (0, 1)])
    o = acc.build(f'matted.v{seed}', grass_material())
    return o, [mound(o.name, seed, R0 * 1.1, rng.uniform(.02, .04))], 2 * R0 + .2

def plume(seed):
    """Tall reed grass: a low clump of curled leaves and 5-20 straight flowering stems with drooping pale plumes."""
    rng = np.random.default_rng(seed + 8000)
    acc = Acc(); R0 = rng.uniform(.04, .1); Hs = rng.uniform(.6, 1.2)
    for b in range(int(rng.integers(40, 90))):                  # the leaves at the base
        r = R0 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * math.pi); az = a + rng.normal(0, .5)
        p = Vector((r * math.cos(a), r * math.sin(a), -.05)); length = rng.uniform(.2, .45); lean = rng.uniform(.2, .7) + .5 * r / R0; droop = rng.uniform(.8, 2.2)
        side = Vector((-math.sin(az), math.cos(az), 0)); pts = [p.copy()]
        for k in range(1, 7):
            th = lean + droop * (k / 6) ** 2; p = p + Vector((math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th))) * length / 6; pts.append(p.copy())
        acc.ribbon(pts, [.005 * (1 - k / 6) ** .7 + .0004 for k in range(7)], side, rnd=rng.random() * .6, s=[k / 6 for k in range(7) for _ in (0, 1)])
    for b in range(int(rng.integers(5, 20))):                   # flowering stems with plumes
        r = R0 * .7 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * math.pi); az = a + rng.normal(0, .4)
        p = Vector((r * math.cos(a), r * math.sin(a), -.05)); length = Hs * rng.uniform(.75, 1.1); lean = rng.uniform(.02, .25); bend = rng.uniform(.05, .45)
        side = Vector((-math.sin(az), math.cos(az), 0)); pts = [p.copy()]; dirs = []
        for k in range(1, 11):
            th = lean + bend * (k / 10) ** 3; d = Vector((math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th)))
            p = p + d * length / 10; pts.append(p.copy()); dirs.append(d)
        acc.ribbon(pts, [.0018] * 11, side, rnd=.7 + rng.random() * .2, s=[k / 10 for k in range(11) for _ in (0, 1)])
        head = rng.uniform(.12, .25) * length
        for j in range(int(rng.integers(25, 50))):              # spikelets along the top of the stem, hanging a little
            t = 1 - head / length * rng.random() ** .8; k = min(9, int(t * 10)); base = pts[k] + (pts[k + 1] - pts[k]) * (t * 10 - k)
            ang = rng.uniform(0, 2 * math.pi); out = Matrix.Rotation(ang, 3, dirs[k]) @ dirs[k].orthogonal().normalized()
            sd = (dirs[k] * .5 + out * .6 + Vector((0, 0, -.3))).normalized(); ln = rng.uniform(.015, .04)
            acc.ribbon([base, base + sd * ln * .5, base + sd * ln], [.0015, .0025, .0005], out.cross(sd).normalized(), rnd=.85 + rng.random() * .15, s=[1.0] * 6)
    o = acc.build(f'plume.v{seed}', grass_material())
    return o, [mound(o.name, seed, R0 + .12, rng.uniform(.03, .06))], Hs * .9 + .2

def umbel(seed):
    """Dead umbellifer stalks (hogweed, angelica): 1-5 rigid stems, some snapped and hanging, each topped by a
    spoked seed head; most heads carry a little cap of snow."""
    rng = np.random.default_rng(seed + 9000)
    splines, caps = [], Acc(); H = rng.uniform(.5, 1.4)
    for st in range(int(rng.integers(1, 6))):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0, .08); t = math.radians(rng.uniform(0, 15))
        d = Vector((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
        p = Vector((r * math.cos(a), r * math.sin(a), -.06)); length = H * rng.uniform(.6, 1.05); rad = rng.uniform(.006, .012)
        snap = rng.uniform(.4, .8) if rng.random() < .3 else None
        pts, rr = [p.copy()], [rad]
        for k in range(1, 13):
            s_ = k / 12
            if snap and abs(s_ - snap) < 1 / 24: d = (d + Vector((math.cos(a), math.sin(a), -1.6))).normalized()   # snapped: the top hangs
            d = (d + Vector(rng.normal(0, .03, 3))).normalized(); p = p + d * length / 12; pts.append(p.copy()); rr.append(rad * (1 - .5 * s_))
        splines.append((pts, rr))
        top, up = pts[-1], (pts[-1] - pts[-2]).normalized()
        n_ray = int(rng.integers(9, 17)); rl = rng.uniform(.05, .14); spread = math.radians(rng.uniform(35, 60))
        ends = []
        for j in range(n_ray):                                  # the spokes, a shallow cup
            ang = 2 * math.pi * j / n_ray + rng.normal(0, .15); out = Matrix.Rotation(ang, 3, up) @ up.orthogonal().normalized()
            sp = (up * math.cos(spread) + out * math.sin(spread)).normalized(); e = top + sp * rl * rng.uniform(.8, 1.1)
            splines.append(([top, top + sp * rl * .5 + up * rl * .1, e], [.0018, .0015, .0012])); ends.append(e)
            for q in range(int(rng.integers(4, 8))):            # the little seed clusters at the spoke ends
                ang2 = rng.uniform(0, 2 * math.pi); o2 = Matrix.Rotation(ang2, 3, up) @ up.orthogonal().normalized()
                splines.append(([e, e + (up * .8 + o2 * .5).normalized() * rl * .25], [.0009, .0007]))
        if up.z > .6 and rng.random() < .75:                    # a cap of snow resting on the head
            caps.blob(top + up * rl * .55, rl * rng.uniform(.45, .7), seed + st, flat=.6, subdiv=3, rough=.45)
    o = tubes(f'umbel.v{seed}', splines, bush_material('umbel'))
    parts = [mound(o.name, seed, .2, rng.uniform(.03, .05))]
    if caps.v: c = caps.build(f'umbelcap.v{seed}', kit.snow_material()); c.parent = o; parts.append(c)
    return o, parts, H * .9 + .2

def bracken(seed):
    """Dead bracken: 4-12 rust-gold fronds arching over, the lower ones pressed into the snow."""
    rng = np.random.default_rng(seed + 10000)
    acc = Acc(); stems = []
    for fr in range(int(rng.integers(4, 13))):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0, .12); az = a + rng.normal(0, .4)
        p = Vector((r * math.cos(a), r * math.sin(a), -.06)); length = rng.uniform(.4, .9)
        tilt = rng.uniform(.25, .9); droop = rng.uniform(.8, 2.3); col = rng.random()
        pts, dirs = [p.copy()], []
        for k in range(1, 17):
            th = tilt + droop * (k / 16) ** 1.5; d = Vector((math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th)))
            p = p + d * length / 16
            if p.z < -.02: p.z = -.02 + (p.z + .02) * .2         # pressed onto the snow, not through it
            pts.append(p.copy()); dirs.append(d)
        stems.append((pts, [.004 * (1 - k / 16 * .7) for k in range(17)]))
        side0 = Vector((-math.sin(az), math.cos(az), 0))
        for k in np.linspace(2.5, 15.5, int(rng.integers(22, 32))):   # pinnae on both sides, shorter towards the tip
            i0 = int(k); f_ = k - i0; base = pts[i0] + (pts[i0 + 1] - pts[i0]) * f_; dk = dirs[min(i0, 15)]
            s_ = k / 16; pl = length * (.26 * (1 - s_) ** .8 + .025)
            for sgn in (-1, 1):
                if rng.random() < .12: continue                 # broken off
                curl = rng.uniform(.15, .6); sd = (side0 * sgn + dk * rng.uniform(.2, .5) + Vector((0, 0, -rng.uniform(.1, .4)))).normalized()
                q = base.copy(); pp = [q.copy()]
                for j in range(1, 7):
                    q = q + (sd + Vector((0, 0, -curl * j / 3)) + Vector(rng.normal(0, .08, 3))).normalized() * pl / 6; pp.append(q.copy())
                halves = [(.007 + .003 * (j % 2)) * (1 - j / 6) ** .5 + .0008 for j in range(7)]      # lobed: wide, narrow, wide...
                acc.ribbon(pp, halves, [dk] * 7, rnd=min(1, max(0, col + rng.normal(0, .1))))
    o = acc.build(f'bracken.v{seed}', mat('bracken', lambda: leafy_material('bracken', (.30, .11, .035), (.66, .42, .17), .3, .45)))
    st = tubes(f'brackenstem.v{seed}', stems, bush_material('bracken_stem')); st.parent = o
    return o, [st, mound(o.name, seed, .3, rng.uniform(.03, .05))], 1.0

# ---------------------------------------------------------------- shrubs
def juniper(seed):
    """A low common juniper: dense dark blue-green clumps on spreading branches, snow resting in pillows on top."""
    rng = np.random.default_rng(seed + 11000)
    H = rng.uniform(.4, 1.0)
    splines, tips, nodes = skeleton(rng, int(rng.integers(4, 9)), H, (35, 70), 2, .012, up=.05, grav=.08, kids=(2, 4), base_r=.1)
    acc = Acc()
    for p, d, lvl in nodes:                                     # many small clumps along the branches...
        for _ in range(3):
            acc.blob(p + Vector(rng.normal(0, .03, 3)), rng.uniform(.03, .06), int(rng.integers(0, 999)), flat=.7, subdiv=1, rough=.3)
    def jmat():
        m = leafy_material('juniper', (.02, .045, .03), (.06, .10, .08), .12, .0)
        nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        nz = node(nt, 'ShaderNodeTexNoise', Scale=260.0, Detail=3.0); vo = node(nt, 'ShaderNodeTexVoronoi', Scale=90.0)
        mx = node(nt, 'ShaderNodeMath', operation='ADD'); nt.links.new(nz.outputs['Fac'], mx.inputs[0]); nt.links.new(vo.outputs['Distance'], mx.inputs[1])
        b = node(nt, 'ShaderNodeBump', Strength=1.0, Distance=.004); nt.links.new(mx.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])   # prickly needles
        return m
    raw = acc.build(f'jraw.v{seed}', mat('juniper', jmat)); bpy.context.scene.collection.objects.link(raw)
    rm = raw.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .012              # ...fused into one mass
    me = bpy.data.meshes.new_from_object(raw.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(raw)
    co, nr, _ = kit.mesh_arrays(me)
    rough = (kit.fractal(co, seed, 9.0, 4) - .5) * .05 + (kit.fractal(co, seed + 3, 30.0, 2) - .5) * .02   # craggy, sprig-sized lumps
    me.vertices.foreach_set('co', (co + nr * rough[:, None]).astype(np.float32).ravel())
    rv = me.attributes.new('rnd', 'FLOAT', 'POINT'); rv.data.foreach_set('value', kit.fractal(co, seed + 5, 6.0).astype(np.float32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    me.materials.clear(); me.materials.append(mat('juniper', jmat))
    fol = bpy.data.objects.new(f'juniper.v{seed}', me)
    wood = tubes(f'juniperwood.v{seed}', splines, bush_material('juniper_wood')); wood.parent = fol
    cap = kit.snowcap(fol, seed, depth=rng.uniform(.03, .06), cover=.45, voxel=.018, island=.03)
    return fol, [wood, cap, mound(fol.name, seed, .45 * H + .3, rng.uniform(.04, .07))], H * 1.6 + .3

def rosehip(seed):
    """Wild rose: dark red canes arching over, short side shoots, bright red hips."""
    rng = np.random.default_rng(seed + 12000)
    H = rng.uniform(.7, 1.5)
    splines, tips, nodes = skeleton(rng, int(rng.integers(8, 17)), H, (10, 40), 2, .011, up=.02, grav=.02, jit=.1, kids=(2, 4), angle=(30, 70), arch=.35)
    hips = Acc()
    for p, d, lvl in nodes:
        if (lvl == 0 and rng.random() < .3) or rng.random() < .03:
            for h_ in range(int(rng.integers(1, 4))):           # hips hang in little bunches
                hips.blob(p + Vector(rng.normal(0, .012, 3)) + Vector((0, 0, -.015)), rng.uniform(.009, .014), int(rng.integers(0, 999)), flat=1.35, subdiv=2, rough=.08, rnd=rng.random())
    o = tubes(f'rose.v{seed}', splines, bush_material('rose'))
    def hmat():
        m = bpy.data.materials.new('hips'); m.use_nodes = True; pb = m.node_tree.nodes['Principled BSDF']
        pb.inputs['Base Color'].default_value = (.42, .025, .015, 1); pb.inputs['Roughness'].default_value = .3; pb.inputs['Coat Weight'].default_value = .4
        return m
    parts = [mound(o.name, seed, .3, rng.uniform(.04, .07))]
    if hips.v: h = hips.build(f'hips.v{seed}', mat('hips', hmat)); h.parent = o; parts.append(h)
    return o, parts, H * 1.3 + .2

def dwarf(seed):
    """A mat of dwarf shrubs (blueberry or heather) 15-40 cm high, spreading wide and half under the snow."""
    rng = np.random.default_rng(seed + 13000)
    H = rng.uniform(.2, .45); kind = 'blueberry' if rng.random() < .5 else 'heather'
    splines, tips, nodes = skeleton(rng, int(rng.integers(35, 70)), H, (30, 75), 2, .005, up=.18, grav=.02, jit=.25, kids=(3, 6), base_r=.3)
    o = tubes(f'dwarf.v{seed}', splines, bush_material(kind), min_r=.0007)
    parts = [mound(o.name, seed, .5, rng.uniform(.04, .08))]
    if kind == 'heather':                                       # tiny dry flower spikes at the tips
        acc = Acc()
        for p, d in tips:
            if rng.random() < .6: acc.blob(p, .006, int(rng.integers(0, 999)), flat=2.2, subdiv=1, rough=.3, rnd=rng.random())
        if acc.v: f = acc.build(f'heathertips.v{seed}', mat('heathertips', lambda: leafy_material('heathertips', (.25, .14, .13), (.45, .32, .30), .2, .4))); f.parent = o; parts.append(f)
    return o, parts, .9

HERBS = {'tuft': tuft, 'matted': matted, 'plume': plume, 'umbel': umbel, 'bracken': bracken}
SHRUBS = {'bush': bush, 'leafy': lambda s: bush(s, leaves=True), 'juniper': juniper, 'rosehip': rosehip, 'dwarf': dwarf}

if MODE == 'sheet':
    SET = ARGS[2] if len(ARGS) > 2 else 'herbs'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    kit.stage(sc)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    items = []
    for kind, fn in (HERBS if SET == 'herbs' else SHRUBS).items():
        for i in range(3):
            seed = FIRST + len(items)
            r, parts, size = fn(seed)
            for o in [r, *parts]: sc.collection.objects.link(o)
            items.append((r, parts, size))
            print(kind, seed, r.name, f'{size:.2f} m', len(r.data.polygons), 'faces', flush=True)
    def frame(item):
        r, parts, size = item
        for o, ps, _ in items:
            for x in [o, *ps]: x.hide_render = o is not r
        kit.aim(cam, (0, 0, r.dimensions.z * .4), size * 1.3 + .4, size * .85 + .45, az=35)
    kit.sheet(sc, items, frame, os.path.join(OUT, f'plants_{SET}_{FIRST}.png'), cols=3)
