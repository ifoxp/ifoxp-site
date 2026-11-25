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
    'spruce': ('bark_brown_02', (.62, .55, .5), .75), 'pine': ('pine_bark', (.7, .62, .55), .8),
    'larch': ('pine_bark', (.75, .55, .45), .75), 'snag': ('bark_brown_02', (.45, .38, .32), .38)}
def bark_material(species):
    def make():
        tex, tint, val = BARKS[species]
        m = bpy.data.materials.new(f'bark_{species}'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
        out = node(nt, 'ShaderNodeOutputMaterial')
        tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.4, 1.4, .6)
        oi = node(nt, 'ShaderNodeObjectInfo'); L(oi.outputs['Random'], mp.inputs['Location']); L(tc.outputs['Object'], mp.inputs['Vector'])
        b = textured_bsdf(nt, mp.outputs['Vector'], tex, tint=tint, saturation=.85, value=val, normal=1.8)
        col = b.inputs['Base Color'].links[0].from_socket
        RGBA = lambda n: [k for k in n.inputs if k.type == 'RGBA']; OUTC = lambda n: [k for k in n.outputs if k.type == 'RGBA'][0]
        def mixc(fac, a, c):
            x = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(fac, x.inputs['Factor']); ci = RGBA(x); L(a, ci[0]); ci[1].default_value = (*c, 1); return OUTC(x)
        h = node(nt, 'ShaderNodeAttribute', attribute_name='h')                     # 0 at the root, 1 at the top
        if species == 'pine':                                                         # thin flaking orange bark up the crown
            r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = .45; r.inputs['From Max'].default_value = .7
            L(h.outputs['Fac'], r.inputs['Value'])
            gl = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); gl.inputs[0].default_value = 1.0; L(r.outputs['Result'], gl.inputs[1])
            col = mixc(gl.outputs[0], col, (.20, .18, .16)); col = mixc(r.outputs['Result'], col, (.58, .27, .09))   # grey plates below, orange flakes above
        if species == 'snag':                                                         # bark gone in sheets: silver weathered wood
            nz = node(nt, 'ShaderNodeTexNoise', Scale=.6, Detail=6.0); L(tc.outputs['Object'], nz.inputs['Vector'])
            r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = .5; r.inputs['From Max'].default_value = .56
            L(nz.outputs['Fac'], r.inputs['Value']); col = mixc(r.outputs['Result'], col, (.16, .15, .13))   # weathered grey with warmth, well below snow
        # moss and lichen low on the trunk, on the side away from the sun
        low = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); low.inputs['From Min'].default_value = .08; low.inputs['From Max'].default_value = .0
        L(h.outputs['Fac'], low.inputs['Value'])
        mz = node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=6.0); L(tc.outputs['Object'], mz.inputs['Vector'])
        mm = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); mm.inputs['From Min'].default_value = .45; mm.inputs['From Max'].default_value = .6; L(mz.outputs['Fac'], mm.inputs['Value'])
        mo = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(low.outputs['Result'], mo.inputs[0]); L(mm.outputs['Result'], mo.inputs[1])
        col = mixc(mo.outputs[0], col, (.06, .09, .035))
        col, _ = _snow_dust(nt, col, .7, .5, .85)
        L(col, b.inputs['Base Color'])
        L(b.outputs[0], out.inputs['Surface'])
        return m
    return mat(f'bark_{species}', make)

def trunk(name, centre, radius, H, seed, flare=(4, 7), flare_amp=.7, mat_=None):
    """A lofted trunk along a centreline: radius(t) per ring, root flares spreading at the base, bark noise;
    point attribute h = height share (for bark that changes up the tree). Closed at both ends."""
    rng = np.random.default_rng(seed + 300)
    NT = 48; nl = int(rng.integers(*flare)); la = np.sort(rng.uniform(0, 2 * math.pi, nl)); ls = rng.uniform(.5, 1.3, nl); lw = rng.uniform(.15, .3, nl)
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
            rr = rad * (1 + fl) * (1 + .06 * noise.noise(q * 3 + Vector((seed, 0, 0))) + .03 * abs(noise.noise(Vector((math.cos(t) * 14, math.sin(t) * 14, z * 1.5)))))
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
    c, d = [], Vector((*rng.normal(0, lean, 2), 1)).normalized()
    p = Vector((0, 0, base))
    for k in range(n):
        c.append(p.copy()); d = (d + Vector((*rng.normal(0, wobble, 2), 0))).normalized(); p = p + d * (top - base) / (n - 1)
    return c

def at_height(c, z):
    """The point of the centreline at height z."""
    for j in range(len(c) - 1):
        if c[j + 1].z >= z: f = (z - c[j].z) / max(1e-6, c[j + 1].z - c[j].z); return c[j] + (c[j + 1] - c[j]) * f
    return c[-1]

def limb(p, d, length, rad, rng, segs=8, droop=.0, up_tip=.0, jit=.06):
    pts, rr = [p.copy()], [rad]
    for k in range(1, segs + 1):
        t = k / segs
        d = (d + Vector(rng.normal(0, jit, 3)) + Vector((0, 0, -droop * (1 - t) + up_tip * t * t))).normalized()
        p = p + d * length / segs; pts.append(p.copy()); rr.append(rad * (1 - .8 * t) + .002)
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

# ---------------------------------------------------------------- species
def spruce(seed):
    """Norway spruce 10-22 m: a dense cone of whorls, branches dipping then lifting at the tips, branchlets hanging
    in curtains; heavy shelves of snow on every tier; the lowest metres dead and bare."""
    rng = np.random.default_rng(seed + 20000)
    H = rng.uniform(10, 22); R0 = H * rng.uniform(.013, .019)
    c = centreline(H, rng, lean=.012, wobble=.004); rad = [R0 * (1 - k / len(c)) ** 1.1 + .01 for k in range(len(c))]
    tr = trunk(f'spruce.v{seed}', c, rad, H, seed, mat_=bark_material('spruce'))
    splines, cards, hull = [], Acc(), Acc()
    dead = H * rng.uniform(.08, .2); Lmax = H * rng.uniform(.18, .26); z = dead
    cs = rng.uniform(.9, 1.6)                                    # card size: big trees, big sprigs
    while z < H * .97:
        t = (z - dead) / (H - dead); base = at_height(c, z)
        L = Lmax * (1 - t) ** 1.15 + .12; ct = cs * (1 - .55 * t)          # a slim spire: shorter branches and smaller sprigs up top
        for b in range(int(rng.integers(4, 7))):
            a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), -rng.uniform(.05, .35) * (1 - t) + .15 * t))
            pts, rr = limb(base, d, L * rng.uniform(.8, 1.1) * (1 + .3 * (1 - t) ** 3), max(.01, R0 * .25 * (1 - t) + .008), rng, droop=.16 + .15 * (1 - t), up_tip=.5)   # the comb: sag, then the tips lift
            splines.append((pts, rr))
            for j in range(2, len(pts) - 1):                     # a slab of snow lying along the top of the branch
                for q in range(3):
                    pq = pts[j] + (pts[j + 1] - pts[j]) * q / 3
                    hull.blob(pq + Vector((0, 0, .2 + .12 * ct)), rng.uniform(.18, .26) * (1.15 - j / len(pts) * .5), int(rng.integers(0, 999)), flat=.35, subdiv=1, rough=.2)
            for j in range(2, len(pts)):                         # branchlets hanging in curtains, with needle cards
                ax = (pts[j] - pts[j - 1]).normalized()
                for sgn in (-1, 1):
                    side = ax.cross(Vector((0, 0, 1))).normalized() * sgn
                    bl = L * .28 * (1 - j / len(pts)) + .15
                    bp = [pts[j], pts[j] + (side * .8 + ax * .3 + Vector((0, 0, -.5))).normalized() * bl]
                    splines.append((bp, [.006, .003]))
                    needle_cards(cards, None, bp[0] + (bp[1] - bp[0]) * .5, (bp[1] - bp[0]).normalized(), rng, sl=(.3 * ct, .5 * ct), w=(.14 * ct, .2 * ct), n=3, droop=.4)
                if j < len(pts) - 1 or rng.random() < .5: needle_cards(cards, None, pts[j], ax, rng, sl=(.3 * ct, .45 * ct), w=(.16 * ct, .22 * ct), n=2, droop=.1)   # a thinner outer edge
        z += rng.uniform(.4, .7)                                  # gaps between the tiers
    for z in np.arange(.4, dead, .3):                            # dead stubs on the bare lower trunk
        for b in range(int(rng.integers(2, 5))):
            a = rng.uniform(0, 2 * math.pi); splines.append(limb(at_height(c, z), Vector((math.cos(a), math.sin(a), -.1)), rng.uniform(.15, .6), .012, rng, segs=3))
    return finish(tr, splines, cards, hull, 'spruce', ((.012, .032, .02), (.04, .075, .042)), seed, rng, snow=(.05, .12), voxel=.05), H

def pine(seed):
    """Scots pine 12-20 m: a tall, slightly crooked trunk, grey below and orange up the crown; a flat-topped crown
    of a few crooked limbs ending in clouds of blue-green needles; dead stubs below."""
    rng = np.random.default_rng(seed + 21000)
    H = rng.uniform(12, 20); R0 = H * rng.uniform(.022, .03)
    c = centreline(H, rng, lean=.035, wobble=.012)
    rad = [R0 * (1 - k / len(c)) ** .9 + .02 for k in range(len(c))]
    tr = trunk(f'pine.v{seed}', c, rad, H, seed, mat_=bark_material('pine'))
    splines, cards, hull = [], Acc(), Acc()
    cb = H * rng.uniform(.65, .75); cs = rng.uniform(.9, 1.3)
    for k in range(int(rng.integers(6, 11))):                    # heavy crooked limbs that bend up
        z = cb + (H - cb) * rng.random() ** .9; base = at_height(c, z); t = (z - cb) / (H - cb)
        a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), rng.uniform(.15, .5)))
        pts, rr = limb(base, d, H * rng.uniform(.26, .42) * (1.1 - t * .5), R0 * rng.uniform(.35, .55), rng, segs=7, droop=-.06, jit=.22)
        splines.append((pts, rr))
        for j in (2, 3, 4, 5, 6, 7):                             # it splits all along, and each shoot carries a cloud of needles
            if rng.random() > .75: continue
            for q in range(int(rng.integers(1, 4))):
                d2 = ((pts[j] - pts[j - 1]).normalized() + Vector(rng.normal(0, .5, 3)) + Vector((0, 0, .3))).normalized()
                sp_, sr = limb(pts[j], d2, H * rng.uniform(.05, .1), rr[j] * .5, rng, segs=4, jit=.25); splines.append((sp_, sr))
                hull.blob(sp_[-1] + Vector((0, 0, .25)), rng.uniform(.45, .75), int(rng.integers(0, 999)), flat=.35, subdiv=2, rough=.3)   # the top of a needle cloud, for snow
                for e in sp_[2:]:
                    for _ in range(int(rng.integers(22, 36))):     # a dense tuft, part of a flat-bottomed cloud
                        needle_cards(cards, None, e + Vector((*rng.normal(0, .35, 2), abs(rng.normal(0, .18)))), (Vector(rng.normal(0, 1, 3)) + Vector((0, 0, 1.5))).normalized(), rng,
                                     sl=(.18 * cs, .28 * cs), w=(.1 * cs, .14 * cs), n=1, droop=.05)
    for z in np.arange(1.5, cb, .5):                             # dead stubs up the bare trunk
        if rng.random() < .6:
            a = rng.uniform(0, 2 * math.pi); splines.append(limb(at_height(c, z), Vector((math.cos(a), math.sin(a), .1)), rng.uniform(.1, .5), .015, rng, segs=3))
    return finish(tr, splines, cards, hull, 'pine', ((.02, .045, .04), (.07, .11, .10)), seed, rng, snow=(.04, .1), voxel=.06), H

def larch(seed):
    """Larch 12-20 m in late autumn: a sparse cone, branches level then drooping, long hanging branchlets with
    short golden needles; snow sits lightly on them."""
    rng = np.random.default_rng(seed + 22000)
    H = rng.uniform(12, 20); R0 = H * rng.uniform(.011, .015)
    c = centreline(H, rng, lean=.03, wobble=.02); rad = [R0 * (1 - k / len(c)) ** 1.1 + .01 for k in range(len(c))]
    tr = trunk(f'larch.v{seed}', c, rad, H, seed, mat_=bark_material('larch'))
    splines, cards, hull = [], Acc(), Acc()
    z = H * rng.uniform(.08, .2); Lmax = H * rng.uniform(.15, .35); cs = rng.uniform(1.0, 1.5); dens = rng.uniform(.7, 1.4)
    while z < H * .97:
        t = z / H; base = at_height(c, z); L = Lmax * (1 - t) ** .9 + .3
        for b in range(int(rng.integers(3, 7))):
            if rng.random() < .3: continue                       # dropout: sky shows between the tiers
            a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), rng.uniform(.0, .35)))
            pts, rr = limb(base, d, L * rng.uniform(.8, 1.2), max(.01, R0 * .22 * (1 - t) + .007), rng, droop=.04, up_tip=.15, jit=.1)
            splines.append((pts, rr))
            for j in range(2, len(pts)):
                for q in range(int(rng.integers(2, 4) * dens)):  # long hanging branchlets
                    hl = rng.uniform(.4, 1.0) * (1 - j / len(pts) * .5)
                    hp = [pts[j], pts[j] + Vector((*rng.normal(0, .15, 2), -.5)) * hl * .5, pts[j] + Vector((*rng.normal(0, .25, 2), -1)) * hl]
                    splines.append((hp, [.005, .004, .003]))
                    for e in hp: needle_cards(cards, hull if rng.random() < .4 else None, e, (hp[-1] - hp[0]).normalized(), rng, sl=(.2 * cs, .32 * cs), w=(.12 * cs, .17 * cs), n=3, droop=.3)
        z += rng.uniform(.4, .8)
    return finish(tr, splines, cards, hull, 'larch', ((.50, .30, .02), (.95, .68, .12)), seed, rng, snow=(.02, .05), voxel=.06, glow=.7), H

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
    top = c[-1]                                                  # splinters standing up from the break
    for s in range(int(rng.integers(5, 10))):
        a = rng.uniform(0, 2 * math.pi); r0 = rad[-1] * rng.uniform(.3, .9)
        b0 = top + Vector((math.cos(a) * r0, math.sin(a) * r0, -.1)); splines.append(([b0, b0 + Vector((0, 0, rng.uniform(.3, 1.4))) + Vector(rng.normal(0, .08, 3))], [rad[-1] * .35, .015]))
    br = tubes(f'snagbranches.v{seed}', splines, bark_material('snag')); br.parent = tr
    parts = [br, mound(tr.name, seed, rad[0] * 3 + .4, rng.uniform(.06, .12), res=.04)]
    if lich.v: l_ = lich.build(f'beard.v{seed}', mat('beard', lambda: leafy_material('beard', (.42, .46, .36), (.62, .66, .52), .3, .1))); l_.parent = tr; parts.append(l_)
    cap = kit.snowcap(tr, seed, depth=.05, cover=.3, voxel=max(.02, rad[-1] / 6), island=.05); parts.append(cap)   # snow on the broken top
    return (tr, parts), Ht

def finish(tr, splines, cards, hull, species, needle_cols, seed, rng, snow=(.04, .1), voxel=.05, glow=None):
    """Branches as tubes, needles as cards, snow from kit.snowcap over an unseen hull round the foliage."""
    br = tubes(f'{species}branches.v{seed}', splines, bark_material(species)); br.parent = tr
    def nm():
        m = needle_material(f'needles_{species}', *needle_cols)
        if glow is not None:                                   # backlit larch needles glow
            mx = next(n for n in m.node_tree.nodes if n.type == 'MIX_SHADER' and not n.inputs[0].links)   # the leaf/translucent mix
            mx.inputs[0].default_value = glow
        return m
    nd = cards.build(f'{species}needles.v{seed}', mat(f'needles_{species}', nm)); nd.parent = tr
    hobj = hull.build(f'{species}hull.v{seed}', kit.snow_material())
    cap = kit.snowcap(hobj, seed, depth=rng.uniform(*snow), cover=.5, voxel=voxel, island=.1); cap.parent = None
    bpy.data.objects.remove(hobj)
    return tr, [br, nd, cap, mound(tr.name, seed, rng.uniform(1.5, 2.5), rng.uniform(.08, .16), res=.05)]

SPECIES = {'spruce': spruce, 'pine': pine, 'larch': larch, 'snag': snag}

def frame_tree(cam, tr, H):
    kit.aim(cam, (0, 0, H * .45), H * 1.25 + 3, H * .3 + 1.6, az=30, lens=35)

if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    kit.stage(sc); sc.cycles.transparent_max_bounces = 64
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_end = 2000
    jobs = [(ARGS[1], int(ARGS[2]))] if MODE == 'one' else [(k, int(ARGS[1] if len(ARGS) > 1 else 1) + i) for k in SPECIES for i in range(3)]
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
        frame_tree(cam, tr, H)
    if MODE == 'one': kit.sheet(sc, items, frame, os.path.join(OUT, f'tree_{ARGS[1]}_{ARGS[2]}.png'), cols=1, size=(768, 1024))
    else: kit.sheet(sc, items, frame, os.path.join(OUT, f'trees_sheet_{jobs[0][1]}.png'), cols=6, size=(240, 360))
