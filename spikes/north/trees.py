# Trees for the near and middle ground, built in code: spruce, scraggly pine, gold larch, dead snag. Own script:
# the helpers it shares with plants.py are copied, not imported, so the approved plants never change.
#
#   blender -b -P trees.py -- sheet [first_seed]    # 3 of each species, side by side
#   blender -b -P trees.py -- one <species> <seed>  # one tree, large
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, noise
from lib import node, textured_bsdf
import kit

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
OUT = os.path.expanduser('~/ff/out/kit'); os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- copied from plants.py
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
    n = int(2 * reach * 3.4 / res) + 1
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=reach * 6.8)
    g = bpy.context.active_object
    for c in list(g.users_collection): c.objects.unlink(g)
    g.name = name + '.mound'; me = g.data; gp, _, _ = kit.mesh_arrays(me)
    wa = np.random.default_rng(seed + 77).uniform(0, 2 * math.pi); along = gp[:, 0] * math.cos(wa) + gp[:, 1] * math.sin(wa)
    stretch = np.where(along > 0, 1.7, 1.0)                      # a tail to leeward
    r = np.hypot(along / stretch, -gp[:, 0] * math.sin(wa) + gp[:, 1] * math.cos(wa)) / (reach * (.7 + .6 * kit.fractal(gp * [1, 1, 0], seed + 9, 1.5 / reach)))
    gp[:, 2] = height * np.exp(-2.5 * r * r) - .006 * kit.smoothstep(1.1, 1.5, r)
    me.vertices.foreach_set('co', gp.astype(np.float32).ravel())
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(r[v.index] > 1.6 for v in f.verts)], context='FACES')   # no flat sheet left to show its edge
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    me.materials.append(kit.snow_material())
    return g

def sheets(name, seed, R0, n, rng, h=(.006, .016), r=(.06, .15)):
    """Thin patches of snow lying over a plant: little mounds that taper to nothing at their edges."""
    out = []
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi); rr = R0 * math.sqrt(rng.random())
        m = mound(f'{name}.sheet{k}', seed * 31 + k, rng.uniform(*r), rng.uniform(*h), res=.01)
        m.location = (rr * math.cos(a), rr * math.sin(a), 0); out.append(m)
    return out

def mound(name, seed, reach, height, res=.015):
    """A smooth low mound of snow round a plant's base (a bank around every blade would be lumpy); its rim tucks
    under the ground snow."""
    n = int(2 * reach * 3.4 / res) + 1
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=reach * 6.8)
    g = bpy.context.active_object
    for c in list(g.users_collection): c.objects.unlink(g)
    g.name = name + '.mound'; me = g.data; gp, _, _ = kit.mesh_arrays(me)
    wa = np.random.default_rng(seed + 77).uniform(0, 2 * math.pi); along = gp[:, 0] * math.cos(wa) + gp[:, 1] * math.sin(wa)
    stretch = np.where(along > 0, 1.7, 1.0)                      # a tail to leeward
    r = np.hypot(along / stretch, -gp[:, 0] * math.sin(wa) + gp[:, 1] * math.cos(wa)) / (reach * (.7 + .6 * kit.fractal(gp * [1, 1, 0], seed + 9, 1.5 / reach)))
    gp[:, 2] = height * np.exp(-2.5 * r * r) - .006 * kit.smoothstep(1.1, 1.5, r)
    me.vertices.foreach_set('co', gp.astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    me.materials.append(kit.snow_material())
    return g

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

def set_h(o, H):
    """Height share as the 'h' attribute, so the bark shader knows where moss and frost belong on branches too."""
    co, _, _ = kit.mesh_arrays(o.data)
    at = o.data.attributes.new('h', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.clip(co[:, 2] / max(H, 1e-6), 0, 1).astype(np.float32))
    return o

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

def fork_snow(splines, rng, chance=.02, r=(.01, .022), salt=0):
    """Clumps of snow caught where twigs angle up from a branch, and a line of it along near-level branches."""
    acc = Acc()
    for pts, rr in splines:
        for i in range(1, len(pts) - 1):
            d = (pts[i + 1] - pts[i - 1]).normalized()
            if abs(d.z) < .35 and rr[i] > .0025 and pts[i].z > .05 and rng.random() < .6:
                for q in range(3):                              # beads that merge into a ridge on top of the branch
                    c = pts[i] + (pts[i + 1] - pts[i]) * q / 3; rad = rr[i] * 1.6 + .003
                    acc.blob(c + Vector((0, 0, rr[i] + rad * .25)), rad, int(rng.integers(0, 999)) + salt, flat=.5, subdiv=1, rough=.2)
            if .15 < d.z < .85 and pts[i].z > .05 and rng.random() < chance:
                rad = rng.uniform(*r) * min(1, rr[i] / .004 + .4)
                acc.blob(pts[i] + Vector((0, 0, rad * .3)), rad, int(rng.integers(0, 999)) + salt, flat=.4, subdiv=2, rough=.35)
    return acc

def needle_material(name, c0, c1):
    """Cut-out needle cards: slanted needles either side of a stem, from the u (across) and v (along) attributes."""
    if True:
        m = leafy_material(name, c0, c1, .15, .45)
        nt = m.node_tree; L = nt.links.new; outn = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); surf = outn.inputs['Surface'].links[0].from_socket
        U = node(nt, 'ShaderNodeAttribute', attribute_name='u'); V = node(nt, 'ShaderNodeAttribute', attribute_name='v')
        a_ = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); L(U.outputs['Fac'], a_.inputs[0]); a_.inputs[1].default_value = .5
        ab = node(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(a_.outputs[0], ab.inputs[0])
        a2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(ab.outputs[0], a2.inputs[0]); a2.inputs[1].default_value = 2.0      # 0 at the stem, 1 at the card edge
        g = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(a2.outputs[0], g.inputs[0]); g.inputs[1].default_value = -1.6
        vv = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(V.outputs['Fac'], vv.inputs[0]); vv.inputs[1].default_value = 26.0
        L(vv.outputs[0], g.inputs[2])
        fr = node(nt, 'ShaderNodeMath', operation='FRACT'); L(g.outputs[0], fr.inputs[0])
        nee = node(nt, 'ShaderNodeMath', operation='LESS_THAN'); L(fr.outputs[0], nee.inputs[0]); nee.inputs[1].default_value = .32   # slanted needles
        edge = node(nt, 'ShaderNodeMath', operation='LESS_THAN'); L(a2.outputs[0], edge.inputs[0]); edge.inputs[1].default_value = .92
        stem = node(nt, 'ShaderNodeMath', operation='LESS_THAN'); L(a2.outputs[0], stem.inputs[0]); stem.inputs[1].default_value = .08
        m1 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(nee.outputs[0], m1.inputs[0]); L(edge.outputs[0], m1.inputs[1])
        al = node(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(m1.outputs[0], al.inputs[0]); L(stem.outputs[0], al.inputs[1])
        tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader')
        L(al.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(surf, mx.inputs[2]); L(mx.outputs[0], outn.inputs['Surface'])
        return m

def needle_cards(acc, hull, pts, ax, rng, sl=(.08, .16), w=(.022, .036), n=2, tone=None, droop=.25):
    """n sprigs of two crossed needle cards at pts, roughly along ax; a blob per sprig into hull for the snow."""
    tone = rng.random() if tone is None else tone
    for _ in range(n):
        L_ = rng.uniform(*sl); W = rng.uniform(*w)
        sd = (ax + Vector(rng.normal(0, .35, 3))).normalized(); c = pts + Vector(rng.normal(0, .015, 3))
        dr = Vector((0, 0, -rng.uniform(0, droop) * L_))
        spine = [c, c + sd * L_ * .5 + dr * .3, c + sd * L_ + dr]
        roll = rng.uniform(0, math.pi)
        for k2 in range(2):
            side = Matrix.Rotation(roll + k2 * math.pi / 2, 3, sd) @ sd.orthogonal().normalized()
            acc.ribbon(spine, [W * .5, W * .5, W * .38], side, rnd=tone, u=[0.0, 1.0] * 3, v=[0.0, 0.0, .5, .5, 1.0, 1.0])
        if hull is not None: hull.blob(c + sd * L_ * .5 + Vector((0, 0, -.01)), L_ * .32, int(rng.integers(0, 999)), flat=.7, subdiv=1, rough=.2)


_mats = {}
def mat(key, fn):
    if key not in _mats: _mats[key] = fn()
    return _mats[key]

# ---------------------------------------------------------------- bark
BARKS = {   # texture, tint, value; the pine also turns orange towards the top, the snag goes silver-grey
    'spruce': ('bark_brown_02', (.46, .41, .37), .5), 'pine': ('pine_bark', (.55, .5, .47), .5),
    'larch': ('pine_bark', (.75, .55, .45), .75), 'snag': ('bark_brown_02', (.5, .49, .47), .5)}
def bark_material(species):
    def make():
        tex, tint, val = BARKS[species]
        m = bpy.data.materials.new(f'bark_{species}'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
        out = node(nt, 'ShaderNodeOutputMaterial')
        tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.4, 1.4, .6)
        oi = node(nt, 'ShaderNodeObjectInfo'); L(oi.outputs['Random'], mp.inputs['Location']); L(tc.outputs['Object'], mp.inputs['Vector'])
        b = textured_bsdf(nt, mp.outputs['Vector'], tex, tint=tint, saturation=.85, value=val, normal=2.6)   # deep furrows: the near trunks carry the frame
        col = b.inputs['Base Color'].links[0].from_socket
        RGBA = lambda n: [k for k in n.inputs if k.type == 'RGBA']; OUTC = lambda n: [k for k in n.outputs if k.type == 'RGBA'][0]
        def mixc(fac, a, c):
            x = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(fac, x.inputs['Factor']); ci = RGBA(x); L(a, ci[0]); ci[1].default_value = (*c, 1); return OUTC(x)
        h = node(nt, 'ShaderNodeAttribute', attribute_name='h')                     # 0 at the root, 1 at the top
        if species == 'pine':                                                         # thin flaking orange bark up the crown
            r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = .45; r.inputs['From Max'].default_value = .7
            L(h.outputs['Fac'], r.inputs['Value'])
            some = node(nt, 'ShaderNodeMath', operation='GREATER_THAN'); L(oi.outputs['Random'], some.inputs[0]); some.inputs[1].default_value = .8
            m_ = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(r.outputs['Result'], m_.inputs[0]); L(some.outputs[0], m_.inputs[1])
            col = mixc(m_.outputs[0], col, (.45, .22, .09))                         # one pine in five keeps an orange top
        if species == 'snag':                                                         # bark gone in sheets: silver weathered wood
            nz = node(nt, 'ShaderNodeTexNoise', Scale=.6, Detail=6.0); L(tc.outputs['Object'], nz.inputs['Vector'])
            r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = .5; r.inputs['From Max'].default_value = .56
            L(nz.outputs['Fac'], r.inputs['Value']); col = mixc(r.outputs['Result'], col, (.27, .27, .26))   # weathered silver-grey, well below snow
        # moss and lichen low on the trunk, on the side away from the sun
        low = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); low.inputs['From Min'].default_value = .08; low.inputs['From Max'].default_value = .0
        L(h.outputs['Fac'], low.inputs['Value'])
        mz = node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=6.0); L(tc.outputs['Object'], mz.inputs['Vector'])
        mm = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); mm.inputs['From Min'].default_value = .45; mm.inputs['From Max'].default_value = .6; L(mz.outputs['Fac'], mm.inputs['Value'])
        mo = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(low.outputs['Result'], mo.inputs[0]); L(mm.outputs['Result'], mo.inputs[1])
        col = mixc(mo.outputs[0], col, (.06, .09, .035))
        col, _ = _snow_dust(nt, col, .7, .5, .85)
        gw = node(nt, 'ShaderNodeNewGeometry'); dw = node(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT'); L(gw.outputs['Normal'], dw.inputs[0]); dw.inputs[1].default_value = (.85, .3, 0)
        wn = node(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=8.0); L(tc.outputs['Object'], wn.inputs['Vector'])
        wa = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(wn.outputs['Fac'], wa.inputs[0]); wa.inputs[1].default_value = .6; L(dw.outputs['Value'], wa.inputs[2])
        wr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); wr.inputs['From Min'].default_value = .95; wr.inputs['From Max'].default_value = 1.2
        wr.inputs['To Max'].default_value = .8; L(wa.outputs[0], wr.inputs['Value'])
        pz = node(nt, 'ShaderNodeTexNoise', Scale=9.0, Detail=6.0); L(tc.outputs['Object'], pz.inputs['Vector'])
        pm = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); pm.inputs['From Min'].default_value = .5; pm.inputs['From Max'].default_value = .58; L(pz.outputs['Fac'], pm.inputs['Value'])
        hf = node(nt, 'ShaderNodeMapRange'); hf.inputs['From Min'].default_value = .1; hf.inputs['From Max'].default_value = .8; hf.inputs['To Min'].default_value = 1.0; hf.inputs['To Max'].default_value = .2
        L(h.outputs['Fac'], hf.inputs['Value'])
        m1 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(wr.outputs['Result'], m1.inputs[0]); L(pm.outputs['Result'], m1.inputs[1])
        zmp = node(nt, 'ShaderNodeMapping'); zmp.inputs['Scale'].default_value = (.05, .05, 1.0); L(tc.outputs['Object'], zmp.inputs['Vector'])
        zn = node(nt, 'ShaderNodeTexNoise', Scale=1.2, Detail=2.0); L(zmp.outputs['Vector'], zn.inputs['Vector'])
        zr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); zr.inputs['From Min'].default_value = .45; zr.inputs['From Max'].default_value = .6; L(zn.outputs['Fac'], zr.inputs['Value'])
        m15 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(m1.outputs[0], m15.inputs[0]); L(zr.outputs['Result'], m15.inputs[1])   # patches 1-2 m tall, not a band
        m2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(m15.outputs[0], m2.inputs[0]); L(hf.outputs['Result'], m2.inputs[1])
        col = mixc(m2.outputs[0], col, (.62, .66, .72))                         # patchy frost plastered by the wind, fading up the trunk
        L(col, b.inputs['Base Color'])
        L(b.outputs[0], out.inputs['Surface'])
        return m
    return mat(f'bark_{species}', make)

def trunk(name, centre, radius, H, seed, flare=(4, 7), flare_amp=.7, mat_=None):
    """A lofted trunk along a centreline: radius(t) per ring, root flares spreading at the base, bark noise;
    point attribute h = height share (for bark that changes up the tree). Closed at both ends."""
    rng = np.random.default_rng(seed + 300)
    NT = 96; nl = int(rng.integers(*flare)); la = np.sort(rng.uniform(0, 2 * math.pi, nl)); ls = rng.uniform(.5, 1.3, nl); lw = rng.uniform(.15, .3, nl)
    def angd(a, b): return (a - b + math.pi) % (2 * math.pi) - math.pi
    th = np.linspace(0, 2 * math.pi, NT, endpoint=False)
    verts, hh = [], []
    nR = len(centre)
    for j, (c, rad) in enumerate(zip(centre, radius)):
        d = (centre[min(j + 1, nR - 1)] - centre[max(j - 1, 0)]).normalized(); u = d.orthogonal().normalized(); v = d.cross(u)
        z = c.z
        for t in th:
            g = sum(s_ * math.exp(-(angd(t, a_) / w_) ** 2) for a_, s_, w_ in zip(la, ls, lw))
            fl = flare_amp * g * (math.exp(-max(z, 0) / (.25 + rad)) + .8 * math.exp(-((z + .15) / .2) ** 2))
            q = Vector((math.cos(t), math.sin(t), z * .4))
            plates = abs(noise.noise(Vector((math.cos(t) * 6, math.sin(t) * 6, z * .4)) + Vector((seed, 3, 0)))) - .3   # long vertical bark plates and furrows
            rr = rad * (1 + fl) * (1 + .06 * noise.noise(q * 3 + Vector((seed, 0, 0))) + .06 * plates + .05 * (abs(noise.noise(Vector((math.cos(t) * 18, math.sin(t) * 18, z * .9)) + Vector((seed, 7, 0)))) - .3) + .03 * abs(noise.noise(Vector((math.cos(t) * 14, math.sin(t) * 14, z * 1.5)))))
            verts.append(c + (u * math.cos(t) + v * math.sin(t)) * rr); hh.append(max(0.0, z) / H)
    faces = []
    for j in range(nR - 1):
        for i in range(NT):
            a, b = j * NT + i, j * NT + (i + 1) % NT; faces.append((a, b, b + NT, a + NT))
    nv = len(verts); verts.append(centre[0]); verts.append(centre[-1]); hh += [0.0, 1.0]
    for i in range(NT): faces.append(((i + 1) % NT, i, nv)); faces.append(((nR - 1) * NT + i, (nR - 1) * NT + (i + 1) % NT, nv + 1))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    at = me.attributes.new('h', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(hh, np.float32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    me.materials.append(mat_)
    return bpy.data.objects.new(name, me)

def centreline(H, rng, lean=.02, wobble=.015, n=40, base=-.3, broken=None):
    top = H if broken is None else H * broken
    if rng.random() < .2: lean = rng.uniform(.17, .35)            # some trees lean hard (10-20 degrees)
    a_ = rng.uniform(0, 2 * math.pi); l_ = abs(rng.normal(0, lean))
    c, d = [], Vector((math.cos(a_) * l_, math.sin(a_) * l_, 1)).normalized()
    p = Vector((0, 0, base))
    for k in range(n):
        c.append(p.copy()); d = (d + Vector((*rng.normal(0, wobble, 2), 0))).normalized(); p = p + d * (top - base) / (n - 1)
    return c

def at_height(c, z):
    """The point of the centreline at height z."""
    for j in range(len(c) - 1):
        if c[j + 1].z >= z: f = (z - c[j].z) / max(1e-6, c[j + 1].z - c[j].z); return c[j] + (c[j + 1] - c[j]) * f
    return c[-1]

def limb(p, d, length, rad, rng, segs=8, droop=.0, up_tip=.0, jit=.06, floor=.08):
    pts, rr = [p.copy()], [rad]
    for k in range(1, segs + 1):
        t = k / segs
        d = (d + Vector(rng.normal(0, jit, 3)) + Vector((0, 0, -droop * (1 - t) + up_tip * t * t))).normalized()
        p = p + d * length / segs; p.z = max(p.z, floor); pts.append(p.copy()); rr.append(rad * (1 - .8 * t) + .002)
    return pts, rr

def tier(acc, base, L, drop, rng, z_off=.12):
    """Flat lumps packed over the top surface of one whorl of branches: they fuse into one rough cone the snow
    tool lays a continuous shelf on."""
    r = .25; L *= .85; skip = rng.uniform(0, 2 * math.pi)
    while r < L:
        n = max(5, int(2 * math.pi * r / .3))
        for k in range(n):
            a = 2 * math.pi * (k + rng.random() * .5) / n; rr = r * (1 + rng.normal(0, .06))
            if math.cos(a - skip) > .75 or rng.random() < .12: continue           # gaps: a shelf is never a perfect ring
            acc.blob(base + Vector((math.cos(a) * rr, math.sin(a) * rr, z_off - drop * rr / max(L, 1e-6))), rng.uniform(.18, .28), int(rng.integers(0, 999)), flat=.35, subdiv=1, rough=.25)
        r += .28

def snow_line(hull, pts, rng, r=(.09, .13), frac=.55, lift=.1, clear=None):
    """A line of snow along the top of the outer part of a limb: lumps the snow tool fuses into a ridge."""
    n = len(pts)
    for j in range(max(1, int(n * (1 - frac))), n - 1):
        for q in range(3):
            pq = pts[j] + (pts[j + 1] - pts[j]) * q / 3
            if clear is not None and (pq - clear).length < .6: continue
            hull.blob(pq + Vector((0, 0, lift)), rng.uniform(*r), int(rng.integers(0, 999)), flat=.35, subdiv=1, rough=.2)

def icicles(acc, pts, rng, chance=.4, size=(.05, .25)):
    """Thin hanging cones of ice under a limb."""
    for i in range(1, len(pts)):
        if rng.random() > chance: continue
        c = pts[i] + (pts[i - 1] - pts[i]) * rng.random(); ln = rng.uniform(*size); r = ln * rng.uniform(.06, .1)
        vs = [c + Vector((math.cos(a) * r, math.sin(a) * r, 0)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]] + [c + Vector((*rng.normal(0, .01, 2), -ln))]
        acc.add(vs, [(k, (k + 1) % 6, 6) for k in range(6)] + [tuple(range(5, -1, -1))])

def ice_material():
    def make():
        m = bpy.data.materials.new('ice'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (.8, .9, 1, 1); p.inputs['Roughness'].default_value = .08
        p.inputs['Transmission Weight'].default_value = .85; p.inputs['IOR'].default_value = 1.31
        return m
    return mat('ice', make)

def dead_whorls(splines, c, z0, z1, rng, H, ice=None, rem=None, rem_col=None, step=(.25, .5), n=(3, 6)):
    """Thin dead branches hanging down all along a stretch of trunk, as on the dying spruces of the references;
    a few keep brown needle remnants; icicles under some."""
    z = z0; ph = rng.uniform(0, 100)
    while z < z1:
        t = z / H; base = at_height(c, z)
        dens = noise.noise(Vector((z * .35, ph, 0))) * .5 + .5      # bare stretches and denser clumps up the trunk
        for b in range(int(rng.integers(*n) * (.2 + 1.3 * dens))):
            a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), -math.tan(math.radians(rng.uniform(20, 80))) * .5))
            ln = rng.uniform(.6, 2.6) * (1.2 - t * .7) * (rng.uniform(.15, .4) if rng.random() < .25 else 1)   # some snapped short
            pts, rr = limb(base, d, ln, rng.uniform(.008, .02), rng, segs=5, droop=.25, jit=.18)
            splines.append((pts, rr))
            for j in (2, 3, 4):                                  # bare twigs off it
                if rng.random() < .5: splines.append(limb(pts[j], (d + Vector(rng.normal(0, .6, 3))).normalized(), rng.uniform(.1, .35), .005, rng, segs=2))
            if rem is not None and rng.random() < .25:
                for j in (3, 4, 5): needle_cards(rem, None, pts[j], d, rng, sl=(.15, .25), w=(.08, .12), n=1, droop=.4)
            if ice is not None: icicles(ice, pts, rng, .15)
        z += rng.uniform(*step)

# ---------------------------------------------------------------- species
def spruce(seed):
    """Norway spruce 10-22 m: a dense cone of whorls, branches dipping then lifting at the tips, branchlets hanging
    in curtains; heavy shelves of snow on every tier; the lowest metres dead and bare."""
    rng = np.random.default_rng(seed + 20000)
    ragged = rng.random() < .7                                   # most spruces in the refs are thin, ragged and dying
    H = rng.uniform(18, 30) if ragged else rng.uniform(10, 22); R0 = H * rng.uniform(.013, .019) * (1.4 if ragged else 1)
    c = centreline(H, rng, lean=.012, wobble=.004); rad = [R0 * (1 - k / len(c)) ** 1.1 + .01 for k in range(len(c))]
    tr = trunk(f'spruce.v{seed}', c, rad, H, seed, mat_=bark_material('spruce'))
    splines, cards, hull = [], Acc(), Acc()
    dead = H * (rng.uniform(.3, .55) if ragged else rng.uniform(.08, .2)); Lmax = H * rng.uniform(.18, .26) * (.75 if ragged else 1); z = dead
    cs = rng.uniform(.9, 1.6)                                    # card size: big trees, big sprigs
    top = H * (rng.uniform(.75, .9) if ragged and rng.random() < .2 else .97)   # sometimes the top has snapped off
    ice = Acc()
    while z < top:
        t = (z - dead) / (H - dead); base = at_height(c, z)
        L = Lmax * (1 - t) ** 1.15 + .12; ct = cs * ((1.3 if t > .6 else 1) if ragged else (1 - .55 * t))   # dense: a slim spire; ragged: the live clumps are up top
        for b in range(int(rng.integers(2, 5) if ragged else rng.integers(4, 7))):
            if ragged and rng.random() < .35: continue
            a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), -rng.uniform(.05, .35) * (1 - t) + .15 * t - (.25 if ragged else 0)))
            pts, rr = limb(base, d, L * rng.uniform(.8, 1.1) * (1 + .3 * (1 - t) ** 3), max(.01, R0 * .25 * (1 - t) + .008), rng, droop=(.3 if ragged else .16) + .15 * (1 - t), up_tip=.2 if ragged else .5, floor=.3)   # the comb: sag, then the tips lift
            splines.append((pts, rr))
            snow_line(hull, pts, rng, r=(.11, .16), frac=.6, lift=.17 + .08 * ct, clear=base)   # snow along the outer part of the branch
            for j in range(2, len(pts)):                         # branchlets hanging in curtains, with needle cards
                if ragged and (j < len(pts) * .45 or rng.random() < .4): continue   # ragged: clumps on the outer part only
                ax = (pts[j] - pts[j - 1]).normalized()
                for sgn in (-1, 1):
                    side = ax.cross(Vector((0, 0, 1))).normalized() * sgn
                    bl = L * .28 * (1 - j / len(pts)) + .15
                    bp = [pts[j], pts[j] + (side * .8 + ax * .3 + Vector((0, 0, -.5))).normalized() * bl]
                    splines.append((bp, [.006, .003]))
                    k_ = 1 if ragged else .6                         # dense spruce: short, fine sprays
                    needle_cards(cards, None, bp[0] + (bp[1] - bp[0]) * .5, (bp[1] - bp[0]).normalized(), rng, sl=(.3 * ct * k_, .5 * ct * k_), w=(.14 * ct * k_, .2 * ct * k_), n=3 if ragged else 4, droop=.4)
                if j < len(pts) - 1 or rng.random() < .5: needle_cards(cards, None, pts[j], ax, rng, sl=(.3 * ct, .45 * ct), w=(.16 * ct, .22 * ct), n=2, droop=.1)   # a thinner outer edge
        z += rng.uniform(.4, .7) if ragged else rng.uniform(.28, .45)   # ragged: gaps between the tiers; dense: tiers merge
    if ragged: dead_whorls(splines, c, 1.0, dead + 2, rng, H, ice=ice, rem=cards, step=(.12, .25), n=(4, 8))   # the dead lower crown: a hairy dark mass hanging down the trunk
    else:
        for z in np.arange(.4, dead, .3):                        # dead stubs on the bare lower trunk
            for b in range(int(rng.integers(2, 5))):
                a = rng.uniform(0, 2 * math.pi); splines.append(limb(at_height(c, z), Vector((math.cos(a), math.sin(a), -.1)), rng.uniform(.15, .6), .012, rng, segs=3))
    return finish(tr, splines, cards, hull, 'spruce', ((.012, .032, .02), (.04, .075, .042)), seed, rng, snow=(.04, .07), voxel=.03, ice=ice, cover=.45), H

def pine(seed):
    """Scots pine 12-20 m: a tall, slightly crooked trunk, grey below and orange up the crown; a flat-topped crown
    of a few crooked limbs ending in clouds of blue-green needles; dead stubs below."""
    rng = np.random.default_rng(seed + 21000)
    H = rng.uniform(12, 20); R0 = H * rng.uniform(.022, .03)
    c = centreline(H, rng, lean=.035, wobble=.012)
    rad = [R0 * (1 - k / len(c)) ** .9 + .02 for k in range(len(c))]
    tr = trunk(f'pine.v{seed}', c, rad, H, seed, mat_=bark_material('pine'))
    splines, cards, hull = [], Acc(), Acc()
    cb = H * rng.uniform(.62, .78); cs = rng.uniform(.9, 1.3)
    for k in range(int(rng.integers(5, 9))):                     # crooked limbs, most drooping under snow
        z = cb + (H - cb) * rng.random() ** .9; base = at_height(c, z); t = (z - cb) / (H - cb)
        a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), rng.uniform(-.1, .4)))
        pts, rr = limb(base, d, H * rng.uniform(.27, .45) * (1.1 - t * .5), R0 * rng.uniform(.3, .5), rng, segs=7, droop=rng.uniform(-.04, .12), jit=.25)
        splines.append((pts, rr)); snow_line(hull, pts, rng, r=(.1, .15), frac=.6, lift=rr[3] + .05)
        for j in (2, 3, 4, 5, 6, 7):                             # it splits all along, and each shoot carries a cloud of needles
            if rng.random() > .75: continue
            for q in range(int(rng.integers(1, 4))):
                d2 = ((pts[j] - pts[j - 1]).normalized() + Vector(rng.normal(0, .5, 3)) + Vector((0, 0, .3))).normalized()
                sp_, sr = limb(pts[j], d2, H * rng.uniform(.05, .1), rr[j] * .5, rng, segs=4, jit=.25); splines.append((sp_, sr))
                snow_line(hull, sp_, rng, r=(.07, .1), frac=.8, lift=.06)
                for e in sp_[2:]:                                # drooping twiggy sprays, not puffs
                    for _ in range(int(rng.integers(3, 6))):
                        tw, _r = limb(e, (Vector(rng.normal(0, 1, 3)) + Vector((0, 0, -.6))).normalized(), rng.uniform(.3, .7), .006, rng, segs=3, droop=.2)
                        splines.append((tw, _r))
                        for te in tw[1:]: needle_cards(cards, None, te, (tw[-1] - tw[0]).normalized(), rng, sl=(.18 * cs, .28 * cs), w=(.1 * cs, .14 * cs), n=2, droop=.35)
    dead_whorls(splines, c, 1.5, cb, rng, H, step=(.4, .9), n=(1, 3))   # broken stubs and short dead branches all the way up
    for k in range(int(rng.integers(4, 7))):                     # a few long stubs that read from afar
        z = rng.uniform(2, cb); a = rng.uniform(0, 2 * math.pi)
        splines.append(limb(at_height(c, z), Vector((math.cos(a), math.sin(a), rng.uniform(-.3, .1))), rng.uniform(.3, .8), R0 * .25, rng, segs=3))
    return finish(tr, splines, cards, hull, 'pine', ((.035, .05, .045), (.11, .14, .12)), seed, rng, snow=(.04, .07), voxel=.035), H

def larch(seed):
    """Larch 12-20 m in late autumn: a sparse cone, branches level then drooping, long hanging branchlets with
    short golden needles; snow sits lightly on them."""
    rng = np.random.default_rng(seed + 22000)
    H = rng.uniform(16, 26); R0 = H * rng.uniform(.014, .02)
    c = centreline(H, rng, lean=.03, wobble=.02); rad = [R0 * (1 - k / len(c)) ** 1.1 + .01 for k in range(len(c))]
    tr = trunk(f'larch.v{seed}', c, rad, H, seed, mat_=bark_material('larch'))
    splines, cards, hull = [], Acc(), Acc()
    z = H * rng.uniform(.3, .4); Lmax = H * rng.uniform(.15, .22); cs = rng.uniform(1.0, 1.5); dens = rng.uniform(.7, 1.4)
    dead_whorls(splines, c, 1.0, z, rng, H, step=(.3, .6), n=(1, 4))   # a bare lower trunk with dead twigs
    while z < H * .97:
        t = z / H; base = at_height(c, z); L = Lmax * (1 - t) ** .9 + .3
        for b in range(int(rng.integers(2, 5))):
            if rng.random() < .25: continue                      # dropout: sparse tiers, sky between them
            a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), rng.uniform(.0, .35)))
            pts, rr = limb(base, d, L * rng.uniform(.8, 1.2), max(.01, R0 * .22 * (1 - t) + .007), rng, droop=.04, up_tip=.15, jit=.1)
            splines.append((pts, rr)); snow_line(hull, pts, rng, r=(.08, .12), frac=.5, lift=.08)
            for j in range(2, len(pts), 2):
                for q in range(int(rng.integers(2, 4) * dens)):  # long hanging branchlets
                    hl = rng.uniform(.5, 1.1) * (1 - j / len(pts) * .5); out_ = (pts[j] - base).normalized() * .9   # flat sprays, barely drooping
                    hp = [pts[j], pts[j] + (out_ + Vector((*rng.normal(0, .5, 2), -.15))).normalized() * hl * .5, pts[j] + (out_ + Vector((*rng.normal(0, .6, 2), -.3))).normalized() * hl]
                    splines.append((hp, [.005, .004, .003]))
                    for e in hp: needle_cards(cards, None, e, (hp[-1] - hp[0]).normalized(), rng, sl=(.32 * cs, .52 * cs), w=(.2 * cs, .28 * cs), n=3, droop=.3)   # bigger sprays
        z += rng.uniform(.9, 1.6)                                 # gaps between the tiers
    return finish(tr, splines, cards, hull, 'larch', ((.17, .12, .04), (.42, .32, .09)), seed, rng, snow=(.02, .05), voxel=.06, glow=.55), H

def snag(seed):
    """A dead conifer 6-16 m: the top snapped off in splinters, broken branch stubs, bark gone in sheets to silver
    wood, beard lichen hanging from the stubs."""
    rng = np.random.default_rng(seed + 23000)
    H = rng.uniform(8, 18); brk = rng.uniform(.5, .85); R0 = H * rng.uniform(.02, .028)
    c = centreline(H, rng, lean=.04, wobble=.03, broken=brk); Ht = H * brk
    rad = [R0 * (1 - k / len(c) * brk * .7) * (1 + .5 * math.exp(-k / 3)) + .03 for k in range(len(c))]   # a flared butt, a slow taper
    tr = trunk(f'snag.v{seed}', c, rad, Ht, seed, mat_=bark_material('snag'))
    splines, lich = [], Acc()
    zs = np.sort(rng.uniform(.8, Ht * .95, int(rng.integers(8, 22))))   # stubs at irregular heights
    longs = set(rng.choice(len(zs), min(2, len(zs)), replace=False))
    for n_, z in enumerate(zs):
        t = z / Ht; a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), rng.uniform(-.6, .15)))
        ln = rng.uniform(2.0, 4.0) if n_ in longs else rng.uniform(.2, 1.0)
        pts, rr = limb(at_height(c, z), d, ln, rng.uniform(.08, .14) * (1.2 - t * .5), rng, segs=4 if ln < 1.5 else 8, droop=.1 if ln < 1.5 else .25, jit=.15)
        rr[-1] = rr[-2] * .8                                      # a broken end, not a point
        splines.append((pts, rr))
        if True:
            if rng.random() < .6:                                # beard lichen
                e = pts[-1]
                for s in range(int(rng.integers(10, 25))):
                    o = pts[int(rng.integers(1, len(pts)))] + Vector(rng.normal(0, .04, 3)); ln = rng.uniform(.15, .4)
                    lich.ribbon([o, o + Vector((0, 0, -ln * .5)) + Vector(rng.normal(0, .02, 3)), o + Vector((0, 0, -ln)) + Vector(rng.normal(0, .04, 3))],
                                [.008, .006, .002], Vector(rng.normal(0, 1, 3)).normalized(), rnd=rng.random())
    ice = Acc()
    dead_whorls(splines, c, .8, Ht * .95, rng, H, ice=ice, step=(.15, .35), n=(3, 7))   # thin dead twigs hanging all the way up
    for pts, rr in splines[:]:
        if rr[0] > .06 and rng.random() < .5: icicles(ice, pts, rng, .5, (.1, .4))
    top = c[-1]                                                  # splinters standing up from the break
    for s in range(int(rng.integers(5, 10))):
        a = rng.uniform(0, 2 * math.pi); r0 = rad[-1] * rng.uniform(.3, .9)
        b0 = top + Vector((math.cos(a) * r0, math.sin(a) * r0, -.1)); splines.append(([b0, b0 + Vector((0, 0, rng.uniform(.3, 1.4))) + Vector(rng.normal(0, .08, 3))], [rad[-1] * .35, .015]))
    br = set_h(tubes(f'snagbranches.v{seed}', splines, bark_material('snag')), Ht); br.parent = tr
    parts = [br, mound(tr.name, seed, rad[0] * 3 + .4, rng.uniform(.06, .12), res=.04)]
    if lich.v: l_ = lich.build(f'beard.v{seed}', mat('beard', lambda: leafy_material('beard', (.42, .46, .36), (.62, .66, .52), .3, .1))); l_.parent = tr; parts.append(l_)
    cap = kit.snowcap(tr, seed, depth=.05, cover=.3, voxel=max(.02, rad[-1] / 6), island=.05); parts.append(cap)   # snow on the broken top
    if ice.v: ic = ice.build(f'snagice.v{seed}', ice_material()); ic.parent = tr; parts.append(ic)
    return (tr, parts), Ht

def finish(tr, splines, cards, hull, species, needle_cols, seed, rng, snow=(.04, .1), voxel=.05, glow=None, ice=None, cover=.5):
    """Branches as tubes, needles as cards, snow from kit.snowcap over an unseen hull round the foliage."""
    br = set_h(tubes(f'{species}branches.v{seed}', splines, bark_material(species)), tr.dimensions.z); br.parent = tr
    def nm():
        m = needle_material(f'needles_{species}', *needle_cols)
        if glow is not None:                                   # backlit larch needles glow
            mx = next(n for n in m.node_tree.nodes if n.type == 'MIX_SHADER' and not n.inputs[0].links)   # the leaf/translucent mix
            mx.inputs[0].default_value = glow
        return m
    nd = cards.build(f'{species}needles.v{seed}', mat(f'needles_{species}', nm)); nd.parent = tr
    hobj = hull.build(f'{species}hull.v{seed}', kit.snow_material())
    cap = kit.snowcap(hobj, seed, depth=rng.uniform(*snow), cover=cover, voxel=voxel, island=.1); cap.parent = None
    bpy.data.objects.remove(hobj)
    parts = [br, nd, cap, mound(tr.name, seed, rng.uniform(1.5, 2.5), rng.uniform(.08, .16), res=.05)]
    if ice is not None and ice.v: ic = ice.build(f'{species}ice.v{seed}', ice_material()); ic.parent = tr; parts.append(ic)
    return tr, parts

SPECIES = {'spruce': spruce, 'pine': pine, 'larch': larch, 'snag': snag}

def frame_tree(cam, tr, H):
    kit.aim(cam, (0, 0, H * .45), H * 1.25 + 3, H * .3 + 1.6, az=30, lens=35)

if MODE in ('sheet', 'one', 'bark'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    kit.stage(sc); sc.cycles.transparent_max_bounces = 64
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_end = 2000
    jobs = [(ARGS[1], int(ARGS[2]))] if MODE in ('one', 'bark') else [(k, int(ARGS[1] if len(ARGS) > 1 else 1) + i) for k in SPECIES for i in range(3)]
    items = []
    for kind, seed in jobs:
        (tr, parts), H = SPECIES[kind](seed)
        for o in [tr, *parts]: sc.collection.objects.link(o)
        items.append((tr, parts, H))
        print(kind, seed, f'{H:.1f} m', sum(len(o.data.polygons) for o in [tr, *parts] if o.type == 'MESH'), 'faces', flush=True)
    def frame(item):
        tr, parts, H = item
        for o, ps, _ in items:
            for x in [o, *ps]: x.hide_render = o is not tr
        if MODE == 'bark': kit.aim(cam, (0, 0, 1.4), 2.6, 1.5, az=30, lens=35)   # a near trunk, 2-5 m of it
        else: frame_tree(cam, tr, H)
    if MODE == 'bark': kit.sheet(sc, items, frame, os.path.join(OUT, f'bark_{ARGS[1]}_{ARGS[2]}.png'), cols=1, size=(1024, 768))
    elif MODE == 'one': kit.sheet(sc, items, frame, os.path.join(OUT, f'tree_{ARGS[1]}_{ARGS[2]}.png'), cols=1, size=(768, 1024))
    else: kit.sheet(sc, items, frame, os.path.join(OUT, f'trees_sheet_{jobs[0][1]}.png'), cols=6, size=(240, 360))
