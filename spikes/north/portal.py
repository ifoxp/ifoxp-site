# The portal (stage 6, station 'portal' = About): a mystic door in the spirit of the refs' gateways (owner's screenshots,
# 2026-11-26): a tall door of weathered grey planks with a rounded head, carved, bound with iron, in an arch of flat
# stones stacked on each side and meeting over it. The film finds it fallen: the planks lie scattered, the stacks
# toppled into heaps. As the viewer scrolls it gathers itself: marks on a few stones stir, the stones fly up and stack
# from the foot to the crown on both sides, the planks rise and close side by side, the iron bands clamp them; then a
# ring sigil draws itself round on the door, the carving fills with light, mist pours off the wood and sparks rise.
# Our own design (BRIEF.md): the archetype only - our carving is a spine of lozenges under an X (the bridge's mark), our
# sigil a double ring with ticks and a lozenge, never the game's tree or rune ring.
# Local frame: the door faces -y (the camera's side), its foot centre on the dais at (0, 0, DAIS).
#
#   blender -b -P portal.py -- sheet [seed]          # 8 moments of the animation on one sheet (out/arch/portal_sheet_<seed>.png)
#   blender -b -P portal.py -- one <frame> [seed]    # one frame, 1920 x 864
#   blender -b -P portal.py -- anim [seed]           # the whole animation as an MP4, 960 x 432
import bpy, bmesh, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, noise
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import archkit as ak
import masonry, bridge
import vignettes as vg, viking, kit, trees
sys.argv = _argv

DAIS = .6                               # the low dais' top
W2, HS, HA, PT = 1.95, 6.2, 7.6, .32    # the door: half width, height at the sides and at the apex, plank thickness
NP = 7                                  # planks
SIG = (0.0, 4.3, 1.45)                  # the sigil on the door: x, z (above the dais) and outer radius
END = 172                               # frames (24 fps)
KEY = dict(stir=(18, 40), start=42, step=5, fly=8, dur=22, sigil=(126, 144), carve=(134, 152), mist=(138, 162), sparks=(144, 172))

def top(x):
    """The door's rounded head: a circle through the side tops and the apex."""
    R = (W2 ** 2 + (HA - HS) ** 2) / (2 * (HA - HS)); c = HA - R
    return c + math.sqrt(max(R * R - x * x, 0.0))

def plank(k, rng):
    """One plank of the door as its own mesh in door space (on the dais), with 'dp' = its door-space position per vertex
    so the carving and the sigil stay put on the wood however the plank flies; each a little warped and cupped."""
    w = 2 * W2 / NP; x0, x1 = -W2 + k * w + .012, -W2 + (k + 1) * w - .012
    xs = np.linspace(x0, x1, 5); out = [(x0, 0), (x1, 0)] + [(x, top(x) + rng.normal(0, .015)) for x in xs[::-1]]
    bm = bmesh.new(); th = PT * rng.uniform(.9, 1.0); dy = rng.normal(0, .015)
    vs = [bm.verts.new((x, -th / 2 + dy, z + DAIS)) for (x, z) in out]; f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=Vector((0, th, 0)), verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1.0], cuts=24)   # rows for the warp
    for v in bm.verts:
        v.co.y += .025 * math.sin(v.co.z * .7 + k) + .5 * (v.co.x - (x0 + x1) / 2) ** 2
    me = bpy.data.meshes.new(f'plank{k}'); bm.to_mesh(me); bm.free()
    co = np.array([v.co for v in me.vertices], np.float32); co[:, 2] -= DAIS
    dp = me.attributes.new('dp', 'FLOAT_VECTOR', 'POINT'); dp.data.foreach_set('vector', co.ravel())
    o = bpy.data.objects.new(f'plank{k}', me); bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = .012; bv.segments = 2
    return o, Vector(((x0 + x1) / 2, 0, DAIS + HS / 2))

def door_material():
    """Weathered silver-grey planks (the photo wood, bleached) with our carving cut in: a spine of lozenges down the
    middle under an X, and the sigil ring (double ring, ticks, a lozenge, an eye). Dark grooves when cold; 'carve'
    fills the carving with blue light, 'sigil' draws the ring round from the top."""
    m = ak.photo_material('portalwood', 'rough_wood', tint=(.85, .86, .86), sat=.1, val=1.35, normal=1.4, frost=.2, spread=(.8, 1.1)).copy(); m.name = 'portaldoor'
    nt = m.node_tree; L = nt.links.new; N = ak.node; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    dp = N(nt, 'ShaderNodeAttribute', attribute_name='dp'); s = N(nt, 'ShaderNodeSeparateXYZ'); L(dp.outputs['Vector'], s.inputs[0])
    def M(op, a, b=None, clamp=False):
        n = N(nt, 'ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    u = s.outputs['X']; z = s.outputs['Z']; v = M('SUBTRACT', z, SIG[1]); au = M('ABSOLUTE', u)
    r = M('SQRT', M('ADD', M('MULTIPLY', u, u), M('MULTIPLY', v, v)))
    band = lambda x, c, w: M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', x, c)), w)
    ring = M('MAXIMUM', band(r, SIG[2], .045), band(r, SIG[2] - .3, .03))
    a01 = M('DIVIDE', M('ADD', M('ARCTAN2', u, v), math.pi), 2 * math.pi)   # 0 at the bottom, .5 at the top, round
    ticks = M('MULTIPLY', M('LESS_THAN', M('FRACT', M('MULTIPLY', a01, 24)), .07), M('MULTIPLY', M('GREATER_THAN', r, SIG[2] - .28), M('LESS_THAN', r, SIG[2] - .02)))
    loz = M('MAXIMUM', band(M('ADD', au, M('ABSOLUTE', v)), .62, .03), M('LESS_THAN', r, .1))
    sig = M('MAXIMUM', M('MAXIMUM', ring, ticks), loz)
    spine = M('MULTIPLY', M('LESS_THAN', au, .035), M('MULTIPLY', M('GREATER_THAN', z, .6), M('LESS_THAN', z, SIG[1] - SIG[2] - .05)))
    lz1 = band(M('ADD', au, M('ABSOLUTE', M('SUBTRACT', z, 1.3))), .3, .025); lz2 = band(M('ADD', au, M('ABSOLUTE', M('SUBTRACT', z, 2.3))), .3, .025)
    xm = M('MULTIPLY', M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', au, M('MULTIPLY', M('SUBTRACT', z, SIG[1] + SIG[2] + .45), .8))), .035),
           M('MULTIPLY', M('GREATER_THAN', z, SIG[1] + SIG[2] + .1), M('LESS_THAN', au, .55)))   # an X over the ring
    carving = M('MAXIMUM', M('MAXIMUM', spine, xm), M('MAXIMUM', lz1, lz2))
    nv = N(nt, 'ShaderNodeVectorTransform', vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT'); gm = N(nt, 'ShaderNodeNewGeometry'); L(gm.outputs['Normal'], nv.inputs[0])
    ns = N(nt, 'ShaderNodeSeparateXYZ'); L(nv.outputs[0], ns.inputs[0]); front = M('LESS_THAN', ns.outputs['Y'], -.6)   # the face towards the viewer only
    cut = M('MULTIPLY', M('MAXIMUM', carving, sig), front)
    base = p.inputs['Base Color'].links[0].from_socket
    dk = N(nt, 'ShaderNodeMix', data_type='RGBA'); di = [k for k in dk.inputs if k.type == 'RGBA']; L(cut, dk.inputs['Factor'])
    L(base, di[0]); di[1].default_value = (.012, .011, .01, 1); L([k for k in dk.outputs if k.type == 'RGBA'][0], p.inputs['Base Color'])
    sigv = N(nt, 'ShaderNodeValue'); sigv.name = sigv.label = 'sigil'; carv = N(nt, 'ShaderNodeValue'); carv.name = carv.label = 'carve'
    drawn = M('LESS_THAN', M('FRACT', M('ADD', a01, .5)), sigv.outputs[0])  # drawn round from the top
    lit = M('ADD', M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', sig, front), drawn), 14.0), M('MULTIPLY', M('MULTIPLY', carving, front), M('MULTIPLY', carv.outputs[0], 8.0)))
    p.inputs['Emission Color'].default_value = (.12, .42, 1.0, 1); L(lit, p.inputs['Emission Strength'])
    return m

def stone_material(gran):
    """The stacked stones' granite with a lozenge mark on the marked ones ('mark' 1), lit blue by 'pre' and 'glow'."""
    m = gran.copy(); m.name = 'portalslab'; nt = m.node_tree; L = nt.links.new; N = ak.node; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = N(nt, 'ShaderNodeTexCoord'); s = N(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], s.inputs[0])
    ax = N(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(s.outputs['X'], ax.inputs[0]); az = N(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(s.outputs['Z'], az.inputs[0])
    lz = N(nt, 'ShaderNodeMath', operation='ADD'); L(ax.outputs[0], lz.inputs[0]); L(az.outputs[0], lz.inputs[1])
    l1 = N(nt, 'ShaderNodeMath', operation='COMPARE'); l1.inputs[1].default_value = .16; l1.inputs[2].default_value = .03; L(lz.outputs[0], l1.inputs[0])
    l2 = N(nt, 'ShaderNodeMath', operation='LESS_THAN'); l2.inputs[1].default_value = .05; L(lz.outputs[0], l2.inputs[0])
    mk = N(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(l1.outputs[0], mk.inputs[0]); L(l2.outputs[0], mk.inputs[1])
    mo = N(nt, 'ShaderNodeAttribute', attribute_type='OBJECT', attribute_name='mark'); mm = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(mk.outputs[0], mm.inputs[0]); L(mo.outputs['Fac'], mm.inputs[1])
    nv = N(nt, 'ShaderNodeVectorTransform', vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT'); gm = N(nt, 'ShaderNodeNewGeometry'); L(gm.outputs['Normal'], nv.inputs[0])
    ns = N(nt, 'ShaderNodeSeparateXYZ'); L(nv.outputs[0], ns.inputs[0]); fy = N(nt, 'ShaderNodeMath', operation='LESS_THAN'); fy.inputs[1].default_value = -.7; L(ns.outputs['Y'], fy.inputs[0])
    mf = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(mm.outputs[0], mf.inputs[0]); L(fy.outputs[0], mf.inputs[1])
    pre = N(nt, 'ShaderNodeValue'); pre.name = pre.label = 'pre'; glow = N(nt, 'ShaderNodeValue'); glow.name = glow.label = 'glow'
    pr = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(pre.outputs[0], pr.inputs[0]); pr.inputs[1].default_value = 6.0
    sm = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(glow.outputs[0], sm.inputs[0]); sm.inputs[1].default_value = 12.0; L(pr.outputs[0], sm.inputs[2])
    em = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(sm.outputs[0], em.inputs[0]); L(mf.outputs[0], em.inputs[1])
    p.inputs['Emission Color'].default_value = (.12, .42, 1.0, 1); L(em.outputs[0], p.inputs['Emission Strength'])
    return m

def slab(name, size, rng):
    """A flat field stone for the stacks: a ragged slab, thinning to its edges, lumpy."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    ph = rng.uniform(0, 100)
    for v in bm.verts:
        q = v.co; e = max(abs(q.x) / (size[0] / 2), abs(q.y) / (size[1] / 2))
        q.x *= 1 + .12 * noise.noise(Vector((q.x * .9, q.y * .9, ph))); q.y *= 1 + .12 * noise.noise(Vector((q.y * .9, q.x * .9, ph + 3)))
        q.z *= 1 - .35 * e ** 3 + .1 * noise.noise(Vector((q.x * 1.6, q.y * 1.6, ph + 7)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); ss = o.modifiers.new('sub', 'SUBSURF'); ss.levels = ss.render_levels = 2
    d = o.modifiers.new('lumps', 'DISPLACE'); tx = bpy.data.textures.new(name + '.n', 'CLOUDS'); tx.noise_scale = .35; d.texture = tx; d.strength = .06; d.texture_coords = 'LOCAL'
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    return o

def mist_material():
    """Mist pouring off the door: blue light in turning noise, fading to the edges; 'mist' brings it in."""
    m = bpy.data.materials.new('portalmist'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N = ak.node
    out = N(nt, 'ShaderNodeOutputMaterial'); tc = N(nt, 'ShaderNodeTexCoord'); s = N(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], s.inputs[0])
    tm = N(nt, 'ShaderNodeValue'); tm.name = tm.label = 'time'; mv = N(nt, 'ShaderNodeValue'); mv.name = mv.label = 'mist'
    nz = N(nt, 'ShaderNodeTexNoise', noise_dimensions='4D', Scale=3.0, Detail=5.0, Roughness=.6, Distortion=1.2); L(tc.outputs['Object'], nz.inputs['Vector']); L(tm.outputs[0], nz.inputs['W'])
    def fade(sock, a, b):
        n = N(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b; L(sock, n.inputs['Value']); return n.outputs['Result']
    def inv(sock):
        n = N(nt, 'ShaderNodeMath', operation='SUBTRACT'); n.inputs[0].default_value = 1.0; L(sock, n.inputs[1]); return n.outputs[0]
    def mul(a, b, clamp=False):
        n = N(nt, 'ShaderNodeMath', operation='MULTIPLY', use_clamp=clamp); L(a, n.inputs[0])
        if isinstance(b, float): n.inputs[1].default_value = b
        else: L(b, n.inputs[1])
        return n.outputs[0]
    edges = mul(mul(fade(s.outputs['X'], .1, .35), fade(inv(s.outputs['X']), .1, .35)), fade(inv(s.outputs['Z']), 0, .7))   # heavy at the foot, thin above
    a = mul(mul(mul(fade(nz.outputs['Fac'], .5, .8), edges), mv.outputs[0], True), .3)
    em = N(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (.08, .3, 1.0, 1); em.inputs['Strength'].default_value = 2.5
    tr = N(nt, 'ShaderNodeBsdfTransparent'); mx = N(nt, 'ShaderNodeMixShader'); L(a, mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs['Surface'])
    return m

def sparks(n=260, seed=0):
    """Sparks rising off the door: points with their own speed and phase, carried up and wrapped by Scene Time, drawn as
    tiny glowing spheres; 'amount' (a Value in the node group) scales them in."""
    rng = np.random.default_rng(seed); me = bpy.data.meshes.new('sparks')
    pts = np.stack([rng.uniform(-W2 - .6, W2 + .6, n), rng.uniform(-1.6, -.2, n), rng.uniform(0, 1, n)], -1); me.from_pydata(pts.tolist(), [], [])
    o = bpy.data.objects.new('sparks', me); ng = bpy.data.node_groups.new('sparks', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    Nn = ng.nodes; L = ng.links.new
    def mth(op, a, b=None, c=None):
        n = Nn.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    gi = Nn.new('NodeGroupInput'); go = Nn.new('NodeGroupOutput'); st = Nn.new('GeometryNodeInputSceneTime'); pos = Nn.new('GeometryNodeInputPosition'); sx = Nn.new('ShaderNodeSeparateXYZ'); L(pos.outputs[0], sx.inputs[0])
    idx = Nn.new('GeometryNodeInputIndex'); rv = Nn.new('FunctionNodeRandomValue'); rv.data_type = 'FLOAT'; rv.inputs['Min'].default_value = .004; rv.inputs['Max'].default_value = .012; L(idx.outputs[0], rv.inputs['ID'])
    rise = mth('MULTIPLY_ADD', st.outputs['Frame'], rv.outputs['Value'], sx.outputs['Z'])   # each its own speed, its own phase
    zz = mth('MULTIPLY_ADD', mth('FRACT', rise), HA + 1.5, DAIS)
    xx = mth('MULTIPLY_ADD', mth('SINE', mth('MULTIPLY', rise, 9.0)), .2, sx.outputs['X'])
    cb = Nn.new('ShaderNodeCombineXYZ'); L(xx, cb.inputs['X']); L(sx.outputs['Y'], cb.inputs['Y']); L(zz, cb.inputs['Z'])
    sp = Nn.new('GeometryNodeSetPosition'); L(gi.outputs[0], sp.inputs['Geometry']); L(cb.outputs[0], sp.inputs['Position'])
    amt = Nn.new('ShaderNodeValue'); amt.name = amt.label = 'amount'; amt.outputs[0].default_value = 0.0
    ico = Nn.new('GeometryNodeMeshIcoSphere'); ico.inputs['Radius'].default_value = 1.0; ico.inputs['Subdivisions'].default_value = 1
    iop = Nn.new('GeometryNodeInstanceOnPoints'); L(sp.outputs[0], iop.inputs['Points']); L(ico.outputs[0], iop.inputs['Instance']); L(mth('MULTIPLY', amt.outputs[0], .028), iop.inputs['Scale'])
    m = bpy.data.materials.new('spark'); m.use_nodes = True; pb = m.node_tree.nodes['Principled BSDF']; pb.inputs['Emission Color'].default_value = (.3, .6, 1.0, 1); pb.inputs['Emission Strength'].default_value = 30.0; pb.inputs['Base Color'].default_value = (0, 0, 0, 1)
    sm = Nn.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = m; L(iop.outputs[0], sm.inputs['Geometry']); L(sm.outputs[0], go.inputs[0])
    o.modifiers.new('sparks', 'NODES').node_group = ng
    return o, amt

def build(seed):
    rng = np.random.default_rng(seed); objs = []; pieces = []
    gran = masonry.granite_material('portalgranite', dark=(.06, .065, .075), light=(.15, .155, .165), speckle=.25)
    slabm = stone_material(gran); doorm = door_material()
    mats = dict(stone=gran, stoneb=gran, iron=viking.iron_material())
    B = ak.Build()                                                         # the dais: two low steps of slabs
    for (sx, sy, z0) in ((11.0, 6.0, 0.0), (8.5, 4.4, .3)):
        x = -sx / 2
        while x < sx / 2 - .1:
            L_ = min(rng.uniform(1.4, 2.4), sx / 2 - x)
            for sy_ in (-1, 1): ak.cbox(B, 'stone', Matrix.Translation((x + L_ / 2, sy_ * sy / 4, z0 + .15)), (L_ - .02, sy / 2 - .02, .3), .04, rng.uniform(), rng, tex=1.6, jitter=.006, chips=1, chip=(.03, .08))
            x += L_
    objs += B.build(f'dais{seed}', mats)
    # the stacks: flat stones from the dais up both sides, splaying out, leaning in, meeting over the door
    nl = 11
    for sx_ in (-1, 1):
        for k in range(nl):
            t = k / (nl - 1); zc = DAIS + .3 + t * (HA + .5)
            xin = W2 + .25 - 1.0 * kit.smoothstep(.55, 1.0, t) * (1 + .15 * t)   # their inner ends close round the door's head
            L_ = rng.uniform(1.7, 2.6) * (1 - .25 * t); D = rng.uniform(1.3, 1.8); H = rng.uniform(.5, .8)
            o = slab(f'slab{sx_}{k}', (L_, D, H), rng); o.data.materials.append(slabm)
            o['mark'] = 1.0 if k in ((2, 6, 10) if sx_ < 0 else (4, 8, 11)) else 0.0
            ang = sx_ * (-.15 + .55 * t ** 1.5 + rng.normal(0, .08))           # tipping inward higher up
            Mw = Matrix.Translation((sx_ * (xin + L_ / 2 * math.cos(ang)), rng.normal(0, .08), zc)) @ Matrix.Rotation(ang, 4, 'Y') @ Matrix.Rotation(rng.normal(0, .12), 4, 'Z')
            o.matrix_world = Mw; objs.append(o)
            pieces.append(dict(objs=[o], centre=Mw.translation.copy(), seq=k * .5 + .25 * (sx_ > 0), kind='slab', size=H))
    cap = slab('slabcap', (2.6, 1.5, .55), rng); cap.data.materials.append(slabm); cap['mark'] = 1.0
    Mc = Matrix.Translation((0, 0, DAIS + HA + 1.05)) @ Matrix.Rotation(rng.normal(0, .05), 4, 'Y'); cap.matrix_world = Mc; objs.append(cap)
    pieces.append(dict(objs=[cap], centre=Mc.translation.copy(), seq=nl * .5 + .3, kind='slab', size=.55))
    # the door: planks from the middle outwards, then the iron bands that clamp them
    for k in range(NP):
        o, c = plank(k, rng); o.data.materials.append(doorm); objs.append(o)
        pieces.append(dict(objs=[o], centre=c, seq=nl * .5 + 1.2 + abs(k - NP // 2) * .45, kind='plank', size=.3))
    for k, zb in enumerate((1.4, 5.0)):
        Bb = ak.Build()
        ak.beam(Bb, 'iron', (-W2 - .04, -PT / 2 - .03, DAIS + zb), (W2 + .04, -PT / 2 - .03, DAIS + zb), .05, .2, .5, rng, c=.008)
        for x in np.linspace(-W2 + .2, W2 - .2, NP): ak.cbox(Bb, 'iron', Matrix.Translation((x, -PT / 2 - .07, DAIS + zb)), (.07, .04, .07), .015, .5, rng)   # nail heads
        ob = Bb.build(f'band{k}', mats); objs += ob
        pieces.append(dict(objs=ob, centre=Vector((0, -PT / 2, DAIS + zb)), seq=nl * .5 + 3.0 + .4 * k, kind='band', size=.2))
    # mist cards before the door, the sparks, the light
    mm = mist_material()
    for k, (y, sc_) in enumerate(((-.3, .8), (-.7, 1.0), (-1.2, 1.2))):
        me = bpy.data.meshes.new(f'mist{k}'); w = (W2 + .8) * sc_
        me.from_pydata([(-w, 0, 0), (w, 0, 0), (w, 0, HA + 1.0), (-w, 0, HA + 1.0)], [], [(0, 1, 2, 3)]); me.materials.append(mm)
        mo = bpy.data.objects.new(f'mist{k}', me); mo.location = (0, y, DAIS - .2); objs.append(mo)
    sp, amt = sparks(seed=seed); objs.append(sp)
    Lt = bpy.data.lights.new('doorlight', 'POINT'); Lt.color = (.4, .62, 1.0); Lt.shadow_soft_size = 2.0; Lt.energy = 0
    lt = bpy.data.objects.new('doorlight', Lt); lt.location = (0, -2.2, DAIS + SIG[1]); objs.append(lt)
    animate(pieces, rng, slabm, doorm, mm, amt, Lt)
    return objs

def fallen(p, rng, taken):
    """Where a piece lies when the film finds it: the stones in two toppled heaps beside the dais, the planks strewn
    in front and behind, the bands in the snow."""
    k = p['kind']
    for _ in range(300):
        if k == 'slab':
            side = 1 if p['centre'].x > .1 else -1 if p['centre'].x < -.1 else rng.choice([-1, 1])
            q = Vector((side * rng.uniform(2.6, 6.5), rng.uniform(-2.5, 3.0), 0))
        else:
            a = rng.uniform(0, 2 * math.pi); r = rng.uniform(2.0, 7.5); q = Vector((math.cos(a) * r, math.sin(a) * r * .8, 0))
        if all((q.xy - t.xy).length > (1.1 if k == 'slab' else 1.0) for t in taken): break
    on = abs(q.x) < 5.5 and abs(q.y) < 3.0; z0 = (DAIS if abs(q.x) < 4.25 and abs(q.y) < 2.2 else .3) if on else 0.0
    near = sum(1 for t in taken if (q.xy - t.xy).length < 1.6)              # heaped: a stone on stones rides higher
    taken.append(q)
    if k == 'slab':
        R = Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, 'Z') @ Matrix.Rotation(rng.normal(0, .25), 4, 'X') @ Matrix.Rotation(rng.normal(0, .25), 4, 'Y')
        return Matrix.Translation(q + Vector((0, 0, z0 + .15 + .3 * near))) @ R
    R = Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, 'Z') @ Matrix.Rotation(math.pi / 2 * rng.choice([-1, 1]) + rng.normal(0, .08), 4, 'X')   # a plank on its face
    return Matrix.Translation(q + Vector((0, 0, z0 + .12 + .05 * near))) @ R

def key_value(sock, pts):
    for f, v in pts: sock.default_value = v; sock.keyframe_insert('default_value', frame=f)

def animate(pieces, rng, slabm, doorm, mistm, amt, Lt):
    """The gathering: each piece hangs from an empty at its place; the empty starts where the piece lies fallen,
    trembles while the marks stir, lifts, flies an arc to its place with a little overshoot and settles. Then the light."""
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, END; sc.render.fps = 24
    taken = []
    for i, p in enumerate(pieces):
        e = bpy.data.objects.new(f'piv{i}', None); e.rotation_mode = 'QUATERNION'; F = Matrix.Translation(p['centre'])
        for o in p['objs']: o.parent = e; o.matrix_parent_inverse = F.inverted()
        R0 = fallen(p, rng, taken)
        l0, q0, _ = R0.decompose(); l1, q1, _ = F.decompose()
        s = KEY['start'] + int(p['seq'] * KEY['step']) + int(rng.integers(0, 3)); fly = s + KEY['fly']; land = fly + KEY['dur']
        up = Vector((0, 0, 1.0 + .5 * rng.random()))
        mid = l0.lerp(l1, .45) + Vector((0, -2.0, 2.0 + 2 * p['size']))
        qs = [q0, q0, q0.slerp(q1, .15), q0.slerp(q1, .65), q1, q1]
        ls = [l0, l0, l0 + up, mid, l1 + (l1 - mid).normalized() * .18, l1]
        fs = [0, s - 6, s + 4, (fly + land) // 2, land - 3, land + 4]
        prev = None
        for f, l, q in zip(fs, ls, qs):
            q = q.copy()
            if prev is not None and prev.dot(q) < 0: q.negate()
            prev = q; e.location = l; e.rotation_quaternion = q
            e.keyframe_insert('location', frame=f); e.keyframe_insert('rotation_quaternion', frame=f)
        for f in range(KEY['stir'][0], s - 7, 3):                           # a tremor while the marks stir
            e.location = l0 + Vector(rng.normal(0, .015, 3)); e.keyframe_insert('location', frame=f)
        p['land'] = land; bpy.context.scene.collection.objects.link(e)
    land = max(p['land'] for p in pieces)
    key_value(slabm.node_tree.nodes['pre'].outputs[0], ((0, 0), (KEY['stir'][0], 0), (KEY['stir'][1], .6), (land, .5), (END, .3)))
    key_value(slabm.node_tree.nodes['glow'].outputs[0], ((0, 0), (KEY['carve'][0], 0), (KEY['carve'][1], 1.0), (END, 1.0)))
    key_value(doorm.node_tree.nodes['sigil'].outputs[0], ((0, 0), (KEY['sigil'][0], 0), (KEY['sigil'][1], 1.0), (END, 1.0)))
    key_value(doorm.node_tree.nodes['carve'].outputs[0], ((0, 0), (KEY['carve'][0], 0), (KEY['carve'][1], 1.0), (END, 1.0)))
    key_value(mistm.node_tree.nodes['mist'].outputs[0], ((0, 0), (KEY['mist'][0], 0), (KEY['mist'][1], 1.0), (END, 1.0)))
    key_value(mistm.node_tree.nodes['time'].outputs[0], ((0, 0), (END, 3.0)))
    key_value(amt.outputs[0], ((0, 0), (KEY['sparks'][0], 0), (KEY['sparks'][0] + 10, 1.0), (END, 1.0)))
    for f, v in ((0, 0), (KEY['sigil'][0], 0), (KEY['sigil'][1], 1800), (KEY['carve'][1], 3500), (END, 3500)): Lt.energy = v; Lt.keyframe_insert('energy', frame=f)
    print('PORTAL pieces', len(pieces), 'last landing', land, flush=True)

VIEW = ('front', (-6.5, -23.0, 3.4), (0, 0, 4.6), 30)
MOMENTS = [0, 34, 60, 84, 108, 128, 146, 172]

if MODE in ('sheet', 'one', 'anim'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    seed = int(ARGS[2] if MODE == 'one' and len(ARGS) > 2 else ARGS[1] if MODE in ('sheet', 'anim') and len(ARGS) > 1 else 1)
    gr, cam = ak.stage(sc, flat=40, sun_az=115.0, sun_el=14.0, sun_energy=3.0, fog=.008)
    objs = build(seed)
    objs += ak.trees_around(seed, 18, 90, 80, avoid=[(-6.5, -23, 6)])
    ak.link(sc, objs)
    print('portal', seed, len(objs), 'objects', flush=True)
    _, loc, tgt, lens = VIEW
    cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_start = .05
    if MODE == 'anim':
        sc.render.resolution_x, sc.render.resolution_y = 960, 432; sc.cycles.samples = int(os.environ.get('SAMPLES', 24))
        try: sc.render.image_settings.media_type = 'VIDEO'                 # Blender 5: video is a media type before it is a format
        except (AttributeError, TypeError): pass
        sc.render.image_settings.file_format = 'FFMPEG'; sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'
        sc.render.filepath = os.path.join(ak.OUT, f'portal_anim_{seed}.mp4'); bpy.ops.render.render(animation=True)
    elif MODE == 'one':
        kit.sheet(sc, [int(ARGS[1])], lambda f: sc.frame_set(f), os.path.join(ak.OUT, f'portal_{ARGS[1]}_{seed}.png'), cols=1, size=(1920, 864))
    else: kit.sheet(sc, MOMENTS, lambda f: sc.frame_set(f), os.path.join(ak.OUT, f'portal_sheet_{seed}.png'), cols=2, size=(960, 432))
