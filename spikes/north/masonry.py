# Masonry by prototypes (stage 6): how AAA ruins avoid the "every block bevelled alike" look. A library of ~70 stone
# prototypes in six size classes, each with its own bevel on every edge (bevel weights), a few big spalls, a quarry-
# faced surface in two bands of noise; broken ones with fresh, pale fracture faces (material slot 1). Walls place
# instances of them (Geometry Nodes, Instance on Points from the library collection), flipped 180 deg at random and
# scaled a little, so no bevel ever repeats. The chamfered boxes archkit builds stay as an invisible proxy for snow
# and ray casts. Research 2026-11-26 (80.lv GoW Ragnarok Asgard; Veturheim ruins pipeline).
import bpy, bmesh, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, noise

CLASSES = [(.65, .95, .9), (1.0, .95, .9), (1.4, 1.0, .95), (1.9, 1.0, 1.0), (2.5, 1.05, 1.05), (3.1, 1.1, 1.1)]   # length, depth, height (m)

def _stone(name, size, rng, broken=False, spalls=2, dressed=False):
    """One prototype stone: a box with edges bevelled 0-9 cm each, corners spalled off, faces quarry-dressed; dressed:
    ashlar, edges chamfered 2-4 cm, faces true, only the odd small spall."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    for _ in range((min(spalls, 1) if dressed else spalls) + (3 if broken else 0)):                         # spalls: a jittered plane takes a corner (or, broken, an end) off
        k = Vector(((rng.integers(2) * 2 - 1) * size[0] / 2, (rng.integers(2) * 2 - 1) * size[1] / 2, (rng.integers(2) * 2 - 1) * size[2] / 2))
        if broken and rng.random() < .6: k = Vector((rng.choice([-1, 1]) * size[0] / 2, rng.normal(0, size[1] * .2), rng.normal(0, size[2] * .2)))
        n = (k.normalized() + Vector(rng.normal(0, .35, 3))).normalized(); depth = rng.uniform(.06, .18) * (2.2 if broken else .5 if dressed else 1) * min(size)
        co = k - n * depth
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=n, clear_outer=True)
        cut = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if cut:
            f = bmesh.ops.edgeloop_fill(bm, edges=cut)
            for fc in f['faces']: fc.material_index = 1                       # a fresh break
    bw = bm.edges.layers.float.get('bevel_weight_edge') or bm.edges.layers.float.new('bevel_weight_edge')
    for e in bm.edges: e[bw] = (float(rng.uniform(.5, 1.0)) if dressed else float(rng.uniform(0, 1) ** 1.5)) if e.calc_face_angle(0) > .3 else 0.0
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.limit_method = 'WEIGHT'; bv.width = .04 if dressed else .09; bv.segments = 2 if dressed else int(rng.integers(1, 4)); bv.profile = .7 if dressed else float(rng.uniform(.3, .8)); bv.harden_normals = False
    ss = o.modifiers.new('sub', 'SUBSURF'); ss.subdivision_type = 'SIMPLE'; ss.levels = ss.render_levels = 5   # fine enough that the lumps bend smoothly, not fold like paper
    for amp, sc in ((rng.uniform(.006, .012) if dressed else rng.uniform(.03, .06), rng.uniform(.35, .6)), (rng.uniform(.004, .007) if dressed else rng.uniform(.008, .014), .06)):   # block-sized lumps, then grain (pitting is in the bump)
        tx = bpy.data.textures.new(f'{name}.n{sc:.2f}', 'CLOUDS'); tx.noise_scale = sc; tx.noise_depth = 2
        dm = o.modifiers.new(f'd{sc:.2f}', 'DISPLACE'); dm.texture = tx; dm.strength = amp; dm.mid_level = .5; dm.texture_coords = 'LOCAL'
    dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me2.name = name
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    me2.polygons.foreach_set('use_smooth', np.ones(len(me2.polygons), bool)); me2.update()
    return me2

def library(rng, mats, per_class=10, broken_per_class=3, dressed=False):
    """The prototype stones as objects in one (unlinked) collection; returns (collection, [(class, broken)] per index)."""
    col = bpy.data.collections.new('stoneprotos'); info = []
    for ci, size in enumerate(CLASSES):
        for k in range(per_class + broken_per_class):
            broken = k >= per_class
            me = _stone(f'proto.{ci}.{k}', size, rng, broken=broken, spalls=int(rng.integers(1, 4)), dressed=dressed)
            me.materials.clear(); me.materials.append(mats[0]); me.materials.append(mats[1])
            o = bpy.data.objects.new(f'proto.{ci}.{k}', me); col.objects.link(o); info.append((ci, broken))
    return col, info

class Placer:
    """Collects block placements (matrix, size, broken) and turns them into one instancing object per call to build()."""
    def __init__(self, info, rng): self.info, self.rng, self.items = info, rng, []
    def add(self, M, size, broken=False): self.items.append((M.copy(), tuple(size), broken))
    def build(self, name, col):
        rng = self.rng; pts, rots, scls, idx = [], [], [], []
        by = {}
        for i, (ci, br) in enumerate(self.info): by.setdefault((ci, br), []).append(i)
        for M, size, broken in self.items:
            L, d, h = (abs(x) for x in size)
            ci = min(range(len(CLASSES)), key=lambda c: abs(math.log(max(L, .1) / CLASSES[c][0])))
            pool = by.get((ci, broken)) or by[(ci, False)]
            k = pool[int(rng.integers(len(pool)))]
            fx, fy, fz = (rng.choice([0, math.pi]) for _ in range(3))     # flipped 180 deg about any axis: 8 looks per prototype
            Mf = M @ Matrix.Rotation(fx, 4, 'X') @ Matrix.Rotation(fy, 4, 'Y') @ Matrix.Rotation(fz, 4, 'Z')
            loc, q, _ = Mf.decompose()
            cs = CLASSES[ci]; sc = Vector((L / cs[0], d / cs[1], h / cs[2]))
            sc = Vector((sc.x, sc.y if (fz == 0) == (fx == 0) else sc.y, sc.z))
            if abs(fx - fz) > 1e-6 and False: pass
            pts.append(tuple(loc)); e = q.to_euler(); rots.append((e.x, e.y, e.z)); scls.append(tuple(sc)); idx.append(k)
        me = bpy.data.meshes.new(name); me.from_pydata(pts, [], []); me.update()
        a = me.attributes.new('pidx', 'INT', 'POINT'); a.data.foreach_set('value', np.array(idx, np.int32))
        r = me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT'); r.data.foreach_set('vector', np.array(rots, np.float32).ravel())
        s = me.attributes.new('scl', 'FLOAT_VECTOR', 'POINT'); s.data.foreach_set('vector', np.array(scls, np.float32).ravel())
        o = bpy.data.objects.new(name, me)
        ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
        ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        N = ng.nodes; L_ = ng.links.new
        gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput'); iop = N.new('GeometryNodeInstanceOnPoints'); ci_ = N.new('GeometryNodeCollectionInfo')
        ci_.inputs['Collection'].default_value = col; ci_.inputs['Separate Children'].default_value = True; ci_.inputs['Reset Children'].default_value = True
        ni = N.new('GeometryNodeInputNamedAttribute'); ni.data_type = 'INT'; ni.inputs['Name'].default_value = 'pidx'
        nr = N.new('GeometryNodeInputNamedAttribute'); nr.data_type = 'FLOAT_VECTOR'; nr.inputs['Name'].default_value = 'rot'
        ns = N.new('GeometryNodeInputNamedAttribute'); ns.data_type = 'FLOAT_VECTOR'; ns.inputs['Name'].default_value = 'scl'
        L_(gi.outputs[0], iop.inputs['Points']); L_(ci_.outputs[0], iop.inputs['Instance']); iop.inputs['Pick Instance'].default_value = True
        L_(ni.outputs['Attribute'], iop.inputs['Instance Index']); L_(nr.outputs['Attribute'], iop.inputs['Rotation']); L_(ns.outputs['Attribute'], iop.inputs['Scale'])
        L_(iop.outputs[0], go.inputs[0])
        o.modifiers.new('stones', 'NODES').node_group = ng
        print('MASONRY', name, len(pts), 'stones', flush=True)
        return o

def granite_material(name, dark=(.035, .042, .055), light=(.095, .105, .125), base_z=0.0, fresh=False, speckle=.6):
    """Granite with no direction: a blue-grey ground mottled at ~1.4 m, mineral speckle (biotite black, feldspar pale,
    quartz grey) at 3-8 mm, each stone its own tone and cast (Object Info: Random works per instance), lichen crust on
    tops and north faces, a wet dark band at the foot; fresh breaks paler and clean."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L = nt.links.new
    def nd(kind, **kw):
        n = nt.nodes.new(kind)
        for k, v in kw.items():
            if k in n.inputs: n.inputs[k].default_value = v
            else: setattr(n, k, v)
        return n
    tc = nd('ShaderNodeTexCoord'); g = nd('ShaderNodeNewGeometry'); oi = nd('ShaderNodeObjectInfo')
    ra = nd('ShaderNodeAttribute', attribute_name='rnd'); rs = nd('ShaderNodeMath', operation='ADD'); L(oi.outputs['Random'], rs.inputs[0]); L(ra.outputs['Fac'], rs.inputs[1])
    rr = nd('ShaderNodeMath', operation='FRACT'); L(rs.outputs[0], rr.inputs[0]); rnd = rr.outputs[0]   # per instance, or per piece of a built mesh (its 'rnd')
    mo = nd('ShaderNodeTexNoise', Scale=.7, Detail=3.0, Roughness=.55); L(g.outputs['Position'], mo.inputs['Vector'])
    mr = nd('ShaderNodeValToRGB'); e = mr.color_ramp.elements
    e[0].position = .3; e[0].color = (*dark, 1); e[1].position = .72; e[1].color = (*light, 1); L(mo.outputs['Fac'], mr.inputs['Fac'])
    vx = nd('ShaderNodeTexVoronoi', Scale=110.0); L(tc.outputs['Object'], vx.inputs['Vector'])   # crystals 5-12 mm: they read at a few metres
    xr = nd('ShaderNodeValToRGB'); xr.color_ramp.interpolation = 'CONSTANT'; x = xr.color_ramp.elements
    x[0].position = 0; x[0].color = (.015, .015, .018, 1); x[1].position = .36; x[1].color = (.5, .5, .52, 1)
    x3 = xr.color_ramp.elements.new(.6); x3.color = (.9, .86, .84, 1); L(vx.outputs['Color'], xr.inputs['Fac'])
    sp = nd('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); sp.inputs['Factor'].default_value = speckle; si = [k for k in sp.inputs if k.type == 'RGBA']
    L(mr.outputs['Color'], si[0]); L(xr.outputs['Color'], si[1]); c = [k for k in sp.outputs if k.type == 'RGBA'][0]
    hs = nd('ShaderNodeHueSaturation'); L(c, hs.inputs['Color'])            # per stone: value +-14 %, hue +-0.02
    tv = nd('ShaderNodeMapRange'); tv.inputs['To Min'].default_value = .78; tv.inputs['To Max'].default_value = 1.18; L(rnd, tv.inputs['Value']); L(tv.outputs['Result'], hs.inputs['Value'])
    fr = nd('ShaderNodeMath', operation='FRACT'); mu = nd('ShaderNodeMath', operation='MULTIPLY'); mu.inputs[1].default_value = 7.3; L(rnd, mu.inputs[0]); L(mu.outputs[0], fr.inputs[0])
    th = nd('ShaderNodeMapRange'); th.inputs['To Min'].default_value = .48; th.inputs['To Max'].default_value = .52; L(fr.outputs[0], th.inputs['Value']); L(th.outputs['Result'], hs.inputs['Hue'])
    c = hs.outputs['Color']
    if fresh:
        fm = nd('ShaderNodeMix', data_type='RGBA'); fm.inputs['Factor'].default_value = .55; fi = [k for k in fm.inputs if k.type == 'RGBA']
        L(c, fi[0]); fi[1].default_value = (.42, .42, .44, 1); c = [k for k in fm.outputs if k.type == 'RGBA'][0]
    else:
        sep = nd('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'], sep.inputs['Vector'])      # lichen: crusty patches on tops and north faces
        nf = nd('ShaderNodeMath', operation='MULTIPLY_ADD'); L(sep.outputs['Y'], nf.inputs[0]); nf.inputs[1].default_value = .5; L(sep.outputs['Z'], nf.inputs[2])
        ln = nd('ShaderNodeTexNoise', Scale=2.5, Detail=8.0, Roughness=.65); L(g.outputs['Position'], ln.inputs['Vector'])
        lm = nd('ShaderNodeMath', operation='MULTIPLY_ADD'); L(ln.outputs['Fac'], lm.inputs[0]); lm.inputs[1].default_value = .9; L(nf.outputs[0], lm.inputs[2])
        lr = nd('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); lr.inputs['From Min'].default_value = 1.05; lr.inputs['From Max'].default_value = 1.2; lr.inputs['To Max'].default_value = .5; L(lm.outputs[0], lr.inputs['Value'])
        lc = nd('ShaderNodeMix', data_type='RGBA'); li = [k for k in lc.inputs if k.type == 'RGBA']; L(lr.outputs['Result'], lc.inputs['Factor']); L(c, li[0]); li[1].default_value = (.14, .16, .12, 1)   # dark crust, not decals
        c = [k for k in lc.outputs if k.type == 'RGBA'][0]
        fz = nd('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); fz.inputs['From Min'].default_value = .72; fz.inputs['From Max'].default_value = .95; fz.inputs['To Max'].default_value = .55; L(sep.outputs['Z'], fz.inputs['Value'])   # frost on faces turned up
        fn_ = nd('ShaderNodeTexNoise', Scale=9.0, Detail=6.0); L(g.outputs['Position'], fn_.inputs['Vector'])
        fq = nd('ShaderNodeMath', operation='MULTIPLY'); L(fz.outputs['Result'], fq.inputs[0]); L(fn_.outputs['Fac'], fq.inputs[1])
        fc_ = nd('ShaderNodeMix', data_type='RGBA'); fi_ = [k for k in fc_.inputs if k.type == 'RGBA']; L(fq.outputs[0], fc_.inputs['Factor']); L(c, fi_[0]); fi_[1].default_value = (.62, .66, .72, 1)
        c = [k for k in fc_.outputs if k.type == 'RGBA'][0]
        sz = nd('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], sz.inputs['Vector'])   # the wet foot: darker in the lowest metre, ragged
        wn = nd('ShaderNodeTexNoise', Scale=1.5); L(g.outputs['Position'], wn.inputs['Vector'])
        wz = nd('ShaderNodeMath', operation='MULTIPLY_ADD'); L(wn.outputs['Fac'], wz.inputs[0]); wz.inputs[1].default_value = .8; L(sz.outputs['Z'], wz.inputs[2])
        wr = nd('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); wr.inputs['From Min'].default_value = base_z + 1.9; wr.inputs['From Max'].default_value = base_z + .4; wr.inputs['To Max'].default_value = .6; L(wz.outputs[0], wr.inputs['Value'])
        wm = nd('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); wi = [k for k in wm.inputs if k.type == 'RGBA']; L(wr.outputs['Result'], wm.inputs['Factor']); L(c, wi[0]); wi[1].default_value = (.4, .38, .36, 1)
        c = [k for k in wm.outputs if k.type == 'RGBA'][0]
    L(c, p.inputs['Base Color'])
    rgh = nd('ShaderNodeMapRange'); rgh.inputs['To Min'].default_value = .62; rgh.inputs['To Max'].default_value = .9; L(xr.outputs['Color'], rgh.inputs['Value']); L(rgh.outputs['Result'], p.inputs['Roughness'])
    bn = nd('ShaderNodeTexNoise', Scale=30.0, Detail=8.0); L(tc.outputs['Object'], bn.inputs['Vector'])
    pv = nd('ShaderNodeTexVoronoi', Scale=60.0); L(tc.outputs['Object'], pv.inputs['Vector'])                  # pitting: small cups where crystals fell out
    pc_ = nd('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); pc_.inputs['From Min'].default_value = .0; pc_.inputs['From Max'].default_value = .12; L(pv.outputs['Distance'], pc_.inputs['Value'])
    hm = nd('ShaderNodeMath', operation='MULTIPLY_ADD'); L(bn.outputs['Fac'], hm.inputs[0]); hm.inputs[1].default_value = .6; L(pc_.outputs['Result'], hm.inputs[2])
    b = nd('ShaderNodeBump', Strength=.45, Distance=.008); L(hm.outputs[0], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    return m
