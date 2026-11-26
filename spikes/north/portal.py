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
W2, HS, HA, PT = 1.95, 7.0, 8.4, .32    # the door: half width, height at the sides and at the apex (about 1 : 2.2), plank thickness
NP = 7                                  # planks
SIG = (0.0, 4.9, 1.5)                   # the sigil on the door: x, z (above the dais) and outer radius
END = 172                               # frames (24 fps)
KEY = dict(stir=(18, 30), start=42, step=5, fly=8, dur=22, sigil=(126, 144), carve=(134, 152), mist=(138, 162), sparks=(144, 172))

def top(x):
    """The door's rounded head: a circle through the side tops and the apex."""
    R = (W2 ** 2 + (HA - HS) ** 2) / (2 * (HA - HS)); c = HA - R
    return c + math.sqrt(max(R * R - x * x, 0.0))

def plank(k, rng):
    """One plank of the door as its own mesh in door space (on the dais), with 'dp' = its door-space position per vertex
    so the carving and the sigil stay put on the wood however the plank flies; each a little warped and cupped."""
    ws = np.array([1.1, .88, 1.08, .95, 1.14, .9, .95]); ws *= 2 * W2 / ws.sum()   # planks of their own widths
    x0, x1 = -W2 + ws[:k].sum() + .012, -W2 + ws[:k + 1].sum() - .012
    xs = np.linspace(x0, x1, 5); out = [(x0, 0), (x1, 0)] + [(x, top(x) + rng.normal(0, .015)) for x in xs[::-1]]
    bm = bmesh.new(); th = PT * rng.uniform(.88, 1.0); dy = (.004, -.006, .008, -.003, .006, -.008, .003)[k]   # each set a few mm in or out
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

def _math(nt):
    """A small expression helper for node math: M('ADD', a, b) with sockets or numbers."""
    def M(op, a, b=None, c=None, clamp=False):
        n = ak.node(nt, 'ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    return M

def door_material():
    """Weathered silver-grey planks (the photo wood, bleached) with our carving cut in: a spine of lozenges down the
    middle under an X, and the sigil (a double ring with ticks, a lozenge, an eye). Cut into the wood when cold (dark,
    in relief); 'carve' fills the carving with blue light, 'sigil' draws the ring round from the top with a bright tip,
    a soft halo behind it."""
    m = ak.photo_material('portalwood', 'rough_wood', tint=(.85, .86, .86), sat=.1, val=1.35, normal=1.4, frost=.2, spread=(.8, 1.1)).copy(); m.name = 'portaldoor'
    nt = m.node_tree; L = nt.links.new; N = ak.node; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); M = _math(nt)
    tco = N(nt, 'ShaderNodeTexCoord'); dpv = N(nt, 'ShaderNodeVectorMath', operation='SUBTRACT'); dpv.inputs[1].default_value = (0, 0, DAIS); L(tco.outputs['Object'], dpv.inputs[0])
    s = N(nt, 'ShaderNodeSeparateXYZ'); L(dpv.outputs[0], s.inputs[0])   # door space: a plank's object space is the door's (it sits at the origin), and it flies with it
    u = s.outputs['X']; z = s.outputs['Z']; v = M('SUBTRACT', z, SIG[1]); au = M('ABSOLUTE', u)
    r = M('SQRT', M('ADD', M('MULTIPLY', u, u), M('MULTIPLY', v, v)))
    band = lambda x, c, w: M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', x, c)), w)
    R = SIG[2]; ring = M('MAXIMUM', band(r, R, .07), band(r, R - .34, .05))
    a01 = M('DIVIDE', M('ADD', M('ARCTAN2', u, v), math.pi), 2 * math.pi)   # 0 at the bottom, .5 at the top, round
    ticks = M('MULTIPLY', M('LESS_THAN', M('FRACT', M('MULTIPLY', a01, 16)), .11), M('MULTIPLY', M('GREATER_THAN', r, R - .3), M('LESS_THAN', r, R - .04)))
    loz = M('MAXIMUM', band(M('ADD', au, M('ABSOLUTE', v)), .7, .045), M('LESS_THAN', r, .12))
    sig = M('MAXIMUM', M('MAXIMUM', ring, ticks), loz)
    spine = M('MULTIPLY', M('LESS_THAN', au, .045), M('MULTIPLY', M('GREATER_THAN', z, .6), M('LESS_THAN', z, SIG[1] - R - .05)))
    lz1 = band(M('ADD', au, M('ABSOLUTE', M('SUBTRACT', z, 1.4))), .32, .035); lz2 = band(M('ADD', au, M('ABSOLUTE', M('SUBTRACT', z, 2.5))), .32, .035)
    xm = M('MULTIPLY', M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', au, M('MULTIPLY', M('SUBTRACT', z, SIG[1] + R + .5), .8))), .045),
           M('MULTIPLY', M('GREATER_THAN', z, SIG[1] + R + .12), M('LESS_THAN', au, .6)))   # an X over the ring
    carving = M('MAXIMUM', M('MAXIMUM', spine, xm), M('MAXIMUM', lz1, lz2))
    nv = N(nt, 'ShaderNodeVectorTransform', vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT'); gm = N(nt, 'ShaderNodeNewGeometry'); L(gm.outputs['Normal'], nv.inputs[0])
    ns = N(nt, 'ShaderNodeSeparateXYZ'); L(nv.outputs[0], ns.inputs[0]); front = M('LESS_THAN', ns.outputs['Y'], -.6)   # the face towards the viewer only
    cut = M('MULTIPLY', M('MAXIMUM', carving, sig), front)
    base = p.inputs['Base Color'].links[0].from_socket
    oi = N(nt, 'ShaderNodeObjectInfo'); pt = N(nt, 'ShaderNodeHueSaturation'); L(base, pt.inputs['Color']); L(M('MULTIPLY_ADD', oi.outputs['Random'], .3, .85), pt.inputs['Value'])   # each plank its own grey
    gv = N(nt, 'ShaderNodeHueSaturation'); gv.inputs['Value'].default_value = .62; L(pt.outputs['Color'], gv.inputs['Color'])   # the groove floor: the same wood in shadow
    dk = N(nt, 'ShaderNodeMix', data_type='RGBA'); di = [k for k in dk.inputs if k.type == 'RGBA']; L(cut, dk.inputs['Factor'])
    L(pt.outputs['Color'], di[0]); L(gv.outputs['Color'], di[1]); c = [k for k in dk.outputs if k.type == 'RGBA'][0]
    def mix(f, a, b):                                                      # ten thousand winters on the wood
        n = N(nt, 'ShaderNodeMix', data_type='RGBA'); i = [k for k in n.inputs if k.type == 'RGBA']; L(f, n.inputs['Factor']); L(a, i[0]); i[1].default_value = (*b, 1)
        return [k for k in n.outputs if k.type == 'RGBA'][0]
    def ramp(sock, a, b):
        n = N(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b; L(sock, n.inputs['Value']); return n.outputs['Result']
    cm = N(nt, 'ShaderNodeMapping'); cm.inputs['Scale'].default_value = (26.0, 26.0, .9); L(dpv.outputs[0], cm.inputs['Vector'])
    cn = N(nt, 'ShaderNodeTexNoise', Scale=1.0, Detail=3.0); L(cm.outputs[0], cn.inputs['Vector'])
    crack = M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', cn.outputs['Fac'], .5)), .012)   # long splits down the grain
    c = mix(M('MULTIPLY', crack, .95), c, (.012, .011, .01))
    rot = ramp(M('SUBTRACT', 1.1, z), 0, .9); c = mix(M('MULTIPLY', rot, .8), c, (.06, .062, .05))   # rotted dark at the foot
    mz = N(nt, 'ShaderNodeTexNoise', Scale=2.2, Detail=5.0); L(dpv.outputs[0], mz.inputs['Vector'])
    c = mix(M('MULTIPLY', M('MULTIPLY', ramp(M('SUBTRACT', 1.6, z), 0, .8), ramp(mz.outputs['Fac'], .5, .6)), .9), c, (.07, .1, .045))   # moss creeping up from the snow
    ln = N(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=8.0, Roughness=.75); L(dpv.outputs[0], ln.inputs['Vector'])
    c = mix(M('MULTIPLY', ramp(ln.outputs['Fac'], .64, .68), .6), c, (.3, .32, .26))   # grey-green lichen spots
    L(c, p.inputs['Base Color'])
    bp = N(nt, 'ShaderNodeBump', Strength=1.0, Distance=.012, invert=True); L(crack, bp.inputs['Height'])
    if p.inputs['Normal'].links: L(p.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
    L(bp.outputs['Normal'], p.inputs['Normal'])
    sigv = N(nt, 'ShaderNodeValue'); sigv.name = sigv.label = 'sigil'; carv = N(nt, 'ShaderNodeValue'); carv.name = carv.label = 'carve'
    ang = M('FRACT', M('ADD', a01, .5))                                    # 0 at the top, round
    drawn = M('LESS_THAN', ang, sigv.outputs[0])
    drawing = M('MULTIPLY', M('GREATER_THAN', sigv.outputs[0], .002), M('LESS_THAN', sigv.outputs[0], .995))
    ph = M('MULTIPLY', sigv.outputs[0], 2 * math.pi); rr = R - .17                # the pen: a round point riding the ring, a soft glow round it
    tx, tz = M('SUBTRACT', u, M('MULTIPLY', M('SINE', ph), rr)), M('SUBTRACT', v, M('MULTIPLY', M('COSINE', ph), rr))
    td = M('SQRT', M('ADD', M('MULTIPLY', tx, tx), M('MULTIPLY', tz, tz)))
    tip = M('MULTIPLY', M('ADD', M('MULTIPLY', M('SUBTRACT', 1.0, M('MINIMUM', M('DIVIDE', td, .09), 1.0)), 20.0), M('MULTIPLY', M('SUBTRACT', 1.0, M('MINIMUM', M('DIVIDE', td, .45), 1.0)), 2.5)), drawing)
    trail = M('MULTIPLY', M('MULTIPLY', sig, drawn), M('MULTIPLY', M('MAXIMUM', M('SUBTRACT', 1.0, M('DIVIDE', M('SUBTRACT', sigv.outputs[0], ang), .15)), 0.0), drawing))   # white-hot behind the pen, cooling to blue
    halo = M('MULTIPLY', band(r, R - .17, .45), M('MULTIPLY', drawn, sigv.outputs[0]))
    lit = M('ADD', M('ADD', M('MULTIPLY', M('MULTIPLY', sig, drawn), 8.0), M('MULTIPLY', halo, 1.1)), M('ADD', M('ADD', tip, M('MULTIPLY', trail, 10.0)), M('MULTIPLY', carving, M('MULTIPLY', carv.outputs[0], 5.0))))
    p.inputs['Emission Color'].default_value = (.15, .45, 1.0, 1); L(M('MULTIPLY', lit, front), p.inputs['Emission Strength'])
    return m

def stone_material(gran):
    """The frame's granite after ten thousand winters: crevices dark (AO), hairline cracks, grey-green and the odd rust
    lichen, rain streaks down the faces, moss low down, worn pale arrises, snow lying on every up-face."""
    m = gran.copy(); m.name = 'portalslab'; nt = m.node_tree; L = nt.links.new; N = ak.node; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); M = _math(nt)
    gm = N(nt, 'ShaderNodeNewGeometry'); tc = N(nt, 'ShaderNodeTexCoord'); base = p.inputs['Base Color'].links[0].from_socket
    def mix(f, a, b):
        n = N(nt, 'ShaderNodeMix', data_type='RGBA'); i = [k for k in n.inputs if k.type == 'RGBA']; L(f, n.inputs['Factor'])
        for s_, v in zip(i, (a, b)):
            if isinstance(v, tuple): s_.default_value = (*v, 1)
            else: L(v, s_)
        return [k for k in n.outputs if k.type == 'RGBA'][0]
    def ramp(sock, a, b):
        n = N(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b; L(sock, n.inputs['Value']); return n.outputs['Result']
    wear = ramp(gm.outputs['Pointiness'], .52, .6)
    hs = N(nt, 'ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = 1.5; L(base, hs.inputs['Color']); L(wear, hs.inputs['Fac']); c = hs.outputs['Color']   # worn pale arrises
    ao = N(nt, 'ShaderNodeAmbientOcclusion', Distance=.3); L(c, ao.inputs['Color']); c = mix(M('SUBTRACT', 1.0, ao.outputs['AO']), c, (.012, .013, .014))   # crevices and joints black with age
    st = N(nt, 'ShaderNodeMapping'); st.inputs['Scale'].default_value = (7.0, 7.0, .5); L(tc.outputs['Object'], st.inputs['Vector'])
    sn_ = N(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=6.0, Roughness=.7); L(st.outputs[0], sn_.inputs['Vector'])
    c = mix(M('MULTIPLY', ramp(sn_.outputs['Fac'], .55, .75), .55), c, (.02, .021, .02))   # rain streaks down the faces
    vo = N(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', Scale=.9, Randomness=1.0); L(tc.outputs['Object'], vo.inputs['Vector'])
    cm_ = N(nt, 'ShaderNodeTexNoise', Scale=1.3, Detail=2.0); L(tc.outputs['Object'], cm_.inputs['Vector'])
    crack = M('MULTIPLY', M('LESS_THAN', vo.outputs['Distance'], .008), M('GREATER_THAN', cm_.outputs['Fac'], .56))   # a few cracks, broken off, not a paving
    c = mix(M('MULTIPLY', crack, .9), c, (.008, .008, .009))
    lnz = N(nt, 'ShaderNodeTexNoise', Scale=5.0, Detail=8.0, Roughness=.75); L(gm.outputs['Position'], lnz.inputs['Vector'])
    lich = ramp(lnz.outputs['Fac'], .55, .62); c = mix(M('MULTIPLY', lich, .75), c, (.24, .26, .2))   # grey-green crust lichen
    rnz = N(nt, 'ShaderNodeTexNoise', Scale=11.0, Detail=4.0); L(gm.outputs['Position'], rnz.inputs['Vector'])
    c = mix(M('MULTIPLY', ramp(rnz.outputs['Fac'], .7, .72), .9), c, (.42, .22, .07))     # the odd rust-orange lichen
    zs = N(nt, 'ShaderNodeSeparateXYZ'); L(gm.outputs['Position'], zs.inputs[0]); mz = N(nt, 'ShaderNodeTexNoise', Scale=1.6, Detail=5.0); L(gm.outputs['Position'], mz.inputs['Vector'])
    moss = M('MULTIPLY', ramp(M('SUBTRACT', DAIS + 2.4, zs.outputs['Z']), 0, 1.4), ramp(mz.outputs['Fac'], .46, .6)); c = mix(M('MULTIPLY', moss, .9), c, (.07, .1, .045))   # moss low down
    pit = N(nt, 'ShaderNodeTexVoronoi', Scale=28.0); L(tc.outputs['Object'], pit.inputs['Vector'])   # weathering pits
    pb = N(nt, 'ShaderNodeBump', Strength=.35, Distance=.006); L(pit.outputs['Distance'], pb.inputs['Height'])
    if p.inputs['Normal'].links: L(p.inputs['Normal'].links[0].from_socket, pb.inputs['Normal'])
    bp = N(nt, 'ShaderNodeBump', Strength=.6, Distance=.01, invert=True); L(crack, bp.inputs['Height']); L(pb.outputs['Normal'], bp.inputs['Normal'])
    L(bp.outputs['Normal'], p.inputs['Normal'])
    wz = N(nt, 'ShaderNodeSeparateXYZ'); L(gm.outputs['Normal'], wz.inputs[0]); nz = N(nt, 'ShaderNodeTexNoise', Scale=2.5, Detail=4.0); L(gm.outputs['Position'], nz.inputs['Vector'])
    sn = ramp(M('MULTIPLY_ADD', nz.outputs['Fac'], .12, wz.outputs['Z']), .8, .92)   # clean caps, a soft edge
    L(mix(sn, c, (.8, .84, .9)), p.inputs['Base Color'])
    return m

def glyph_light():
    """The light in the bottom of a cut glyph: blue, with 'pre' (the stir) and 'glow' (the activation) as its strength."""
    m = bpy.data.materials.new('glyphlight'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N = ak.node; M = _math(nt)
    out = N(nt, 'ShaderNodeOutputMaterial'); em = N(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (.15, .45, 1.0, 1)
    pre = N(nt, 'ShaderNodeValue'); pre.name = pre.label = 'pre'; glow = N(nt, 'ShaderNodeValue'); glow.name = glow.label = 'glow'
    L(M('ADD', M('MULTIPLY', glow.outputs[0], 3.0), M('MULTIPLY', pre.outputs[0], 3.0)), em.inputs['Strength']); L(em.outputs[0], out.inputs['Surface'])
    return m

GLYPHM = [None]   # the glyph light material, for animate()
GLYPHS = {1: [((0, .26), (.26, 0)), ((.26, 0), (0, -.26)), ((0, -.26), (-.26, 0)), ((-.26, 0), (0, .26)), ((-.05, 0), (.05, 0))],   # lozenge with an eye
          2: [((-.24, -.24), (.24, .24)), ((-.24, .24), (.24, -.24))],                                                         # cross
          3: [((0, -.32), (0, .32)), ((-.15, .16), (.15, .16)), ((-.15, -.16), (.15, -.16))]}                                 # barred stave

def strokes(name, segs, y0, y1, w, centre=(0, 0)):
    """Boxes along 2-D strokes (x, z) from y0 to y1: the cutter of a carving, or (y0 ~ y1) its strip of light."""
    vs, fs = [], []
    for (a, b) in segs:
        a, b = Vector(a) + Vector(centre), Vector(b) + Vector(centre); d = (b - a); L_ = d.length
        u = d / L_ if L_ > 1e-6 else Vector((1, 0)); n = Vector((-u.y, u.x)) * w / 2; a, b = a - u * w / 2, b + u * w / 2
        k = len(vs)
        for p in (a - n, b - n, b + n, a + n):
            for y in (y0, y1): vs.append((p.x, y, p.y))
        fs += [(k, k + 2, k + 4, k + 6), (k + 1, k + 7, k + 5, k + 3), (k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4), (k + 4, k + 5, k + 7, k + 6), (k + 6, k + 7, k + 1, k)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); me.validate(); return bpy.data.objects.new(name, me)

def ring(name, rings, ticks, centre, y0, y1, n=72):
    """Cutters of the sigil: annuli (r_in, r_out) and radial ticks round centre (x, z)."""
    vs, fs = [], []
    for (ri, ro) in rings:
        k = len(vs)
        for i in range(n):
            a = 2 * math.pi * i / n; ca, sa = math.sin(a), math.cos(a)
            for r in (ri, ro):
                for y in (y0, y1): vs.append((centre[0] + ca * r, y, centre[1] + sa * r))
        for i in range(n):
            j = (i + 1) % n; A = [k + i * 4 + q for q in range(4)]; B_ = [k + j * 4 + q for q in range(4)]   # (ri,y0) (ri,y1) (ro,y0) (ro,y1)
            fs += [(A[0], B_[0], B_[2], A[2]), (A[1], A[3], B_[3], B_[1]), (A[0], A[1], B_[1], B_[0]), (A[2], B_[2], B_[3], A[3])]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    o = bpy.data.objects.new(name, me)
    if ticks:
        t = strokes(name + '.t', ticks, y0, y1, .055, centre); bm = bmesh.new(); bm.from_mesh(me); bm.from_mesh(t.data); bm.to_mesh(me); bm.free()
    return o

# The frame, laid by hand: every stone is a row of this table, walked round the door's edge from the left foot, up,
# over the head and down to the right foot. Each stone fills its stretch of the edge (its 'along' length) tight to the
# door, its joints with its neighbours on the edge's normals (level courses up the sides, wedges round the head), and
# reaches out ra / rm / rb metres at its lower joint, middle and upper joint, so the outer silhouette steps from stone
# to stone like a laid frame. depth through the frame, dy pushed forward (-) or back (+), mark = our lozenge on it.
#            along   ra    rm    rb   depth   dy   mark  clip at the lower/upper outer corner
LEFT = [    (1.00, 2.35, 2.45, 2.10, 1.70,  .06, 0,   .10, .30),     # the foot stone, its top corner knocked off
            ( .62, 1.65, 1.80, 1.90, 1.40, -.12, 0,   .25, .05),
            ( .78, 2.05, 2.15, 1.75, 1.55,  .08, 1,   .05, .35),
            ( .55, 1.45, 1.60, 1.70, 1.30, -.05, 0,   .20, .10),
            ( .72, 1.90, 1.85, 1.60, 1.50,  .14, 0,   .00, .25),
            ( .60, 1.50, 1.70, 1.62, 1.35, -.10, 2,   .30, .05),
            ( .80, 1.75, 1.65, 1.42, 1.45,  .05, 0,   .05, .30),
            ( .58, 1.35, 1.52, 1.55, 1.30, -.08, 0,   .15, .10),
            ( .70, 1.60, 1.55, 1.38, 1.40,  .10, 3,   .05, .25),
            ( .65, 1.32, 1.45, 1.40, 1.30, -.06, 0,   .20, .10)]     # up to the springing of the head
HEAD = [    (1.00, 1.45, 1.60, 1.30, 1.45,  .06, 0,   .10, .25),     # round the head, left to right
            ( .70, 1.20, 1.40, 1.35, 1.30, -.08, 0,   .20, .05),
            ( .85, 1.35, 1.45, 1.20, 1.40,  .10, 3,   .05, .20),
            ( .90, 1.55, 1.95, 1.55, 1.65, -.14, 1,   .25, .25),     # the keystone, standing proud, pointed
            ( .75, 1.25, 1.40, 1.30, 1.35, -.02, 0,   .15, .05),
            ( .80, 1.40, 1.50, 1.25, 1.40,  .09, 2,   .05, .25),
            ( .95, 1.30, 1.50, 1.50, 1.50, -.06, 0,   .20, .10)]
RIGHT = [   ( .95, 2.25, 2.40, 2.00, 1.70, -.05, 0,   .05, .30),     # the right side, foot upwards: its own stones, not a mirror
            ( .70, 1.80, 2.00, 1.90, 1.45,  .10, 0,   .25, .10),
            ( .58, 1.85, 1.80, 1.55, 1.35, -.08, 0,   .00, .20),
            ( .82, 1.70, 1.95, 1.85, 1.55,  .06, 2,   .30, .05),
            ( .52, 1.55, 1.60, 1.45, 1.30, -.12, 0,   .10, .15),
            ( .75, 1.60, 1.85, 1.70, 1.50,  .07, 0,   .20, .25),
            ( .66, 1.65, 1.60, 1.35, 1.40, -.04, 1,   .05, .30),
            ( .80, 1.40, 1.62, 1.55, 1.45,  .09, 0,   .25, .05),
            ( .57, 1.55, 1.45, 1.30, 1.30, -.07, 0,   .10, .20),
            ( .65, 1.35, 1.52, 1.45, 1.35,  .05, 3,   .25, .10)]
GAP, JOINT = .045, .025                 # the stones stand this far off the door, and off each other at the joints

def edge(s):
    """The door's edge as a path from the left foot (s = 0) up, over the head and down to the right foot: the point
    (x, z above the dais) and its outward normal; at the springings the normal is the bisector."""
    R = (W2 ** 2 + (HA - HS) ** 2) / (2 * (HA - HS)); c = HA - R; th = math.asin(W2 / R); arc = 2 * R * th
    if s <= HS: p, n = Vector((-W2, s)), Vector((-1, 0))
    elif s >= HS + arc: p, n = Vector((W2, HS - (s - HS - arc))), Vector((1, 0))
    else:
        ph = -th + (s - HS) / R; p, n = Vector((R * math.sin(ph), c + R * math.cos(ph))), Vector((math.sin(ph), math.cos(ph)))
    for sk, nk in ((HS, Vector((-1, 0))), (HS + arc, Vector((1, 0)))):
        if abs(s - sk) < 1e-6: n = (n + nk).normalized()
    return p, n, arc

def carving_cutter():
    """The door's carving as one cutter in door space (on the dais): the spine with its lozenges, the X over the ring,
    the sigil's two rings, its ticks, its lozenge and eye; 3 cm into the planks' face."""
    y0, y1 = -PT / 2 - .2, -PT / 2 + .03; z = lambda h: h + DAIS; R_ = SIG[2]; zs = SIG[1]
    segs = [((0, z(.6)), (0, z(zs - R_ - .05)))]
    for zc in (1.4, 2.5):
        segs += [((0, z(zc + .32)), (.32, z(zc))), ((.32, z(zc)), (0, z(zc - .32))), ((0, z(zc - .32)), (-.32, z(zc))), ((-.32, z(zc)), (0, z(zc + .32)))]
    z0 = zs + R_ + .5; segs += [((-.3, z(z0 - .38)), (.6, z(z0 + .75))), ((.3, z(z0 - .38)), (-.6, z(z0 + .75)))]
    segs += [((0, z(zs + .7)), (.7, z(zs))), ((.7, z(zs)), (0, z(zs - .7))), ((0, z(zs - .7)), (-.7, z(zs))), ((-.7, z(zs)), (0, z(zs + .7))), ((-.06, z(zs)), (.06, z(zs)))]
    o = strokes('doorcarve', segs, y0, y1, .08)
    ticks = [((math.sin(a) * (R_ - .3), math.cos(a) * (R_ - .3)), (math.sin(a) * (R_ - .04), math.cos(a) * (R_ - .04))) for a in np.linspace(0, 2 * math.pi, 17)[:-1]]
    rg = ring('doorring', [(R_ - .07, R_ + .07), (R_ - .39, R_ - .29)], ticks, (0, z(zs)), y0, y1)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.from_mesh(rg.data); bm.to_mesh(o.data); bm.free()
    o.hide_render = True; o.display_type = 'WIRE'
    return o

def frame_stone(name, s0, s1, ra, rm, rb, depth, dy, cl, ch, mark, rng):
    """One stone of the frame: its inner face follows the door's edge from s0 to s1, its joints run out along the
    edge's normals, its outer face steps through ra, rm, rb; three corners spalled off by age, chamfered, remeshed and
    dented; a marked stone has its glyph cut 5-10 cm into the face with a strip of light in the bottom of the cut.
    Its origin sits at its middle (the glyph is centred there). Returns the stone, its place and the cutter and light."""
    a, b = s0 + JOINT, s1 - JOINT; n_in = max(3, int((b - a) / .08))
    inner = [edge(s)[0] + edge(s)[1] * GAP for s in np.linspace(a, b, n_in)]
    q1, q3 = a + .22 * (b - a), b - .22 * (b - a)                        # the outer face: full out between, its corners clipped
    outer = [edge(s)[0] + edge(s)[1] * r for s, r in ((b, rb - ch), (q3, rb), ((a + b) / 2, rm), (q1, ra), (a, ra - cl))]
    poly = inner + outer; c2 = sum(poly, Vector((0, 0))) / len(poly)
    bm = bmesh.new(); vs = [bm.verts.new((q.x - c2.x, -depth / 2, q.y - c2.y)) for q in poly]; f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=Vector((0, depth, 0)), verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    outs = [Vector((q.x - c2.x, q.y - c2.y)) for q in outer]
    for _ in range(3):                                                     # corners spalled off by ten thousand winters
        q = outs[int(rng.integers(len(outs)))]; ys = rng.choice([-1, 1]); k = Vector((q.x, ys * depth / 2, q.y))
        n = (Vector((q.x, 0, q.y)).normalized() + Vector((0, ys * .9, 0)) + Vector(rng.normal(0, .3, 3))).normalized(); dd = rng.uniform(.12, .28)
        res = bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=k - n * dd, plane_no=n, clear_outer=True)
        cut = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if cut: bmesh.ops.edgeloop_fill(bm, edges=cut)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = .035; bv.segments = 2; bv.limit_method = 'ANGLE'
    rm_ = o.modifiers.new('remesh', 'REMESH'); rm_.mode = 'VOXEL'; rm_.voxel_size = .03
    for amp, sc in ((.13, .45), (.05, .16), (.014, .05)):               # weathered hollows, eroded facets, grain
        tx = bpy.data.textures.new(f'{name}.n{sc}', 'CLOUDS'); tx.noise_scale = sc; tx.noise_depth = 2
        d = o.modifiers.new(f'd{sc}', 'DISPLACE'); d.texture = tx; d.strength = amp; d.texture_coords = 'LOCAL'                 # the dents fly with the stone
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    extras = []
    if mark:                                                               # the glyph, cut in after the dents so its walls stay crisp
        cutter = strokes(f'{name}.cut', GLYPHS[mark], -depth / 2 - .25, -depth / 2 + .1, .08); cutter.hide_render = True; cutter.display_type = 'WIRE'
        bo = o.modifiers.new('glyph', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'; bo.object = cutter
        try: bo.use_self = True
        except AttributeError: pass
        light = strokes(f'{name}.light', GLYPHS[mark], -depth / 2 + .088, -depth / 2 + .09, .055)
        extras = [cutter, light]
    return o, Vector((c2.x, dy, c2.y + DAIS)), extras

def mist_material():
    """Mist pouring off the door: soft round puffs of blue light (a radial falloff times turning noise, no card edges),
    each puff its own noise (Object Info Random); 'mist' brings them in."""
    m = bpy.data.materials.new('portalmist'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N = ak.node; M = _math(nt)
    out = N(nt, 'ShaderNodeOutputMaterial'); tc = N(nt, 'ShaderNodeTexCoord'); s = N(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], s.inputs[0])
    oi = N(nt, 'ShaderNodeObjectInfo'); tm = N(nt, 'ShaderNodeValue'); tm.name = tm.label = 'time'; mv = N(nt, 'ShaderNodeValue'); mv.name = mv.label = 'mist'
    nz = N(nt, 'ShaderNodeTexNoise', noise_dimensions='4D', Scale=2.2, Detail=5.0, Roughness=.6, Distortion=.9); L(tc.outputs['Object'], nz.inputs['Vector'])
    L(M('MULTIPLY_ADD', oi.outputs['Random'], 20.0, tm.outputs[0]), nz.inputs['W'])
    dx, dz = M('SUBTRACT', s.outputs['X'], .5), M('SUBTRACT', s.outputs['Z'], .5)
    r = M('MULTIPLY', M('SQRT', M('ADD', M('MULTIPLY', dx, dx), M('MULTIPLY', dz, dz))), 2.0)
    fall = N(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); fall.inputs['From Min'].default_value = 1.0; fall.inputs['From Max'].default_value = .25; L(r, fall.inputs['Value'])
    dens = N(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); dens.inputs['From Min'].default_value = .38; dens.inputs['From Max'].default_value = .72; L(nz.outputs['Fac'], dens.inputs['Value'])
    a = M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', dens.outputs['Result'], fall.outputs['Result']), mv.outputs[0], clamp=True), .85)
    em = N(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (.2, .45, 1.0, 1); em.inputs['Strength'].default_value = 1.2
    tr = N(nt, 'ShaderNodeBsdfTransparent'); ad = N(nt, 'ShaderNodeAddShader'); L(tr.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])   # additive: light on top of what is behind
    mx = N(nt, 'ShaderNodeMixShader'); L(a, mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(ad.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs['Surface'])
    return m

def sparks(n=150, seed=0):
    """Sparks rising off the door: points with their own speed and phase, carried up and wrapped by Scene Time, drawn as
    tiny glowing spheres; 'amount' (a Value in the node group) scales them in."""
    rng = np.random.default_rng(seed); me = bpy.data.meshes.new('sparks')
    pts = np.stack([rng.uniform(-W2 + .1, W2 - .1, n), rng.uniform(-.6, -.18, n), rng.uniform(0, 1, n)], -1); me.from_pydata(pts.tolist(), [], [])   # off the door's face only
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
    zz = mth('MULTIPLY_ADD', mth('FRACT', rise), HA * .8, DAIS + .3)
    xx = mth('MULTIPLY_ADD', mth('SINE', mth('MULTIPLY', rise, 9.0)), .2, sx.outputs['X'])
    cb = Nn.new('ShaderNodeCombineXYZ'); L(xx, cb.inputs['X']); L(sx.outputs['Y'], cb.inputs['Y']); L(zz, cb.inputs['Z'])
    sp = Nn.new('GeometryNodeSetPosition'); L(gi.outputs[0], sp.inputs['Geometry']); L(cb.outputs[0], sp.inputs['Position'])
    amt = Nn.new('ShaderNodeValue'); amt.name = amt.label = 'amount'; amt.outputs[0].default_value = 0.0
    ico = Nn.new('GeometryNodeMeshIcoSphere'); ico.inputs['Radius'].default_value = 1.0; ico.inputs['Subdivisions'].default_value = 1
    rs = Nn.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'; rs.inputs['Min'].default_value = .6; rs.inputs['Max'].default_value = 1.6; rs.inputs['Seed'].default_value = 7; L(idx.outputs[0], rs.inputs['ID'])
    fadeout = mth('SUBTRACT', 1.0, mth('POWER', mth('FRACT', rise), 3.0))   # dying as they rise
    iop = Nn.new('GeometryNodeInstanceOnPoints'); L(sp.outputs[0], iop.inputs['Points']); L(ico.outputs[0], iop.inputs['Instance']); sv = Nn.new('ShaderNodeCombineXYZ'); s1 = mth('MULTIPLY', mth('MULTIPLY', amt.outputs[0], .022), mth('MULTIPLY', rs.outputs['Value'], fadeout)); L(s1, sv.inputs['X']); L(s1, sv.inputs['Y']); L(mth('MULTIPLY', s1, 3.0), sv.inputs['Z']); L(sv.outputs[0], iop.inputs['Scale'])   # streaked upwards
    m = bpy.data.materials.new('spark'); m.use_nodes = True; pb = m.node_tree.nodes['Principled BSDF']; pb.inputs['Emission Color'].default_value = (.2, .5, 1.0, 1); pb.inputs['Emission Strength'].default_value = 25.0; pb.inputs['Base Color'].default_value = (0, 0, 0, 1)
    sm = Nn.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = m; L(iop.outputs[0], sm.inputs['Geometry']); L(sm.outputs[0], go.inputs[0])
    o.modifiers.new('sparks', 'NODES').node_group = ng
    return o, amt

def build(seed):
    rng = np.random.default_rng(seed); objs = []; pieces = []
    gran = masonry.granite_material('portalgranite', dark=(.06, .065, .075), light=(.15, .155, .165), speckle=.25)
    slabm = stone_material(gran); doorm = door_material(); glyphm = glyph_light(); GLYPHM[0] = glyphm
    mats = dict(stone=slabm, stoneb=slabm, iron=viking.iron_material())   # the dais too: snow in its joints
    B = ak.Build()                                                         # the dais: two low steps of slabs
    for (sx, sy, z0) in ((11.0, 6.0, 0.0), (8.5, 4.4, .3)):
        x = -sx / 2
        while x < sx / 2 - .1:
            L_ = min(rng.uniform(1.4, 2.4), sx / 2 - x)
            for sy_ in (-1, 1): ak.cbox(B, 'stone', Matrix.Translation((x + L_ / 2, sy_ * sy / 4, z0 + .15)), (L_ - .02, sy / 2 - .02, .3), .04, rng.uniform(), rng, tex=1.6, jitter=.006, chips=1, chip=(.03, .08))
            x += L_
    objs += B.build(f'dais{seed}', mats)
    # the frame: the hand-laid stones of the table, tight round the door
    arc = edge(0)[2]; total = 2 * HS + arc; hs = sum(r[0] for r in HEAD)
    runs = [('L', [(sum(r[0] for r in LEFT[:k]), r) for k, r in enumerate(LEFT)]),
            ('H', [(HS + sum(r[0] for r in HEAD[:k]) * arc / hs, (r[0] * arc / hs,) + r[1:]) for k, r in enumerate(HEAD)]),
            ('R', [(total - sum(r[0] for r in RIGHT[:k + 1]), r) for k, r in enumerate(RIGHT)])]
    for side, rows in runs:
        for k, (s0, (al, ra, rm, rb, depth, dy, mark, cl, ch)) in enumerate(rows):
            if side == 'R': ra, rb, cl, ch = rb, ra, ch, cl                # the right side runs foot upwards in the table, downwards along the edge
            o, c, extras = frame_stone(f'stone{side}{k}', s0, s0 + al, ra, rm, rb, depth, dy, cl, ch, mark, rng)
            o.location = c; o.data.materials.append(slabm); objs.append(o)
            for x in extras:
                x.parent = o; objs.append(x)
                if x.name.endswith('.light'): x.data.materials.append(glyphm)
            seq = {'L': k * .5, 'R': k * .5 + .25, 'H': 5.2 + .5 * min(k, len(HEAD) - 1 - k) + .2 * (k > len(HEAD) // 2)}[side]
            pieces.append(dict(objs=[o], centre=c.copy(), seq=seq, kind='slab', size=.6))
    nl = 13                                                                # the door after the frame's last stone
    # the door: planks from the middle outwards, then the iron bands that clamp them; the carving cut 3 cm into them
    door_cutter = carving_cutter()
    for k in range(NP):
        o, c = plank(k, rng); o.data.materials.append(doorm); objs.append(o)
        cu = bpy.data.objects.new(f'plank{k}.cut', door_cutter.data); cu.parent = o; cu.hide_render = True; cu.display_type = 'WIRE'; objs.append(cu)   # the carving, cut into the wood
        bo = o.modifiers.new('carving', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'; bo.object = cu
        try: bo.use_self = True
        except AttributeError: pass
        pieces.append(dict(objs=[o], centre=c, seq=nl * .5 + 1.2 + abs(k - NP // 2) * .45, kind='plank', size=.3))
    for k, zb in enumerate((1.4, SIG[1] + SIG[2] + .35)):                # the upper band clear of the sigil
        Bb = ak.Build()
        ak.beam(Bb, 'iron', (-W2 + .03, -PT / 2 - .07, DAIS + zb), (W2 - .03, -PT / 2 - .07, DAIS + zb), .05, .19, .5, rng, c=.006, jitter=.004, chips=2)
        for x in np.linspace(-W2 + .2, W2 - .2, NP): ak.cbox(Bb, 'iron', Matrix.Translation((x, -PT / 2 - .105, DAIS + zb)), (.07, .03, .07), .02, .5, rng)   # rivet heads
        if k == 0:                                                         # a ring handle hanging from a boss on the lower band
            hc = Vector((W2 - .7, -PT / 2 - .08, DAIS + zb - .32)); ak.cbox(Bb, 'iron', Matrix.Translation(hc + Vector((0, .02, .3))), (.12, .05, .12), .03, .5, rng)
            pts = [hc + Vector((math.sin(a) * .17, 0, math.cos(a) * .17)) for a in np.linspace(0, 2 * math.pi, 17)]
            for p0, p1 in zip(pts[:-1], pts[1:]): ak.beam(Bb, 'iron', p0, p1, .035, .035, .5, rng, c=.008, up=Vector((0, 1, 0)))
        ob = Bb.build(f'band{k}', mats); objs += ob
        pieces.append(dict(objs=ob, centre=Vector((0, -PT / 2, DAIS + zb)), seq=nl * .5 + 3.0 + .4 * k, kind='band', size=.2))
    # mist: puffs before the door, thickest at the threshold, spilling past its edges and down the steps
    mm = mist_material(); puffs = []
    for k, (x, y, z, w, h) in enumerate(((0, -.25, DAIS - .1, 3.2, 2.6), (-1.3, -.55, DAIS - .2, 2.4, 2.0), (1.4, -.6, DAIS, 2.6, 2.2), (0, -.9, DAIS - .3, 3.6, 1.6),
                                         (-2.6, -.4, DAIS - .1, 1.8, 1.6), (2.7, -.5, DAIS - .15, 1.9, 1.5), (-.8, -1.6, .1, 2.6, 1.0), (1.0, -1.9, 0.0, 2.4, .9),
                                         (0, -.35, DAIS + 2.0, 2.8, 2.4))):
        me = bpy.data.meshes.new(f'mist{k}'); me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [], [(0, 1, 2, 3)]); me.materials.append(mm)
        mo = bpy.data.objects.new(f'mist{k}', me); mo.location = (x, y, z); objs.append(mo); puffs.append(mo)
    sp, amt = sparks(seed=seed); objs.append(sp)
    Lt = bpy.data.lights.new('doorlight', 'POINT'); Lt.color = (.2, .45, 1.0); Lt.shadow_soft_size = 1.5; Lt.energy = 0
    lt = bpy.data.objects.new('doorlight', Lt); lt.location = (0, -2.2, DAIS + SIG[1]); objs.append(lt)
    Ls = bpy.data.lights.new('doorspill', 'AREA'); Ls.color = (.2, .45, 1.0); Ls.size, Ls.energy = 3.4, 0; Ls.shape = 'RECTANGLE'; Ls.size_y = 7.0   # the door's light thrown on the arch's inner faces
    ls_ = bpy.data.objects.new('doorspill', Ls); ls_.location = (0, -.45, DAIS + HS / 2); ls_.rotation_euler = (-math.pi / 2, 0, 0); objs.append(ls_)
    animate(pieces, rng, slabm, doorm, mm, amt, Lt, puffs, Ls)
    return objs

def fallen(p, rng, taken):
    """Where a piece lies when the film finds it: the stones in two toppled heaps beside the dais, the planks strewn
    in front and behind, the bands in the snow."""
    k = p['kind']
    for _ in range(300):
        if k == 'slab':
            side = 1 if p['centre'].x > .1 else -1 if p['centre'].x < -.1 else rng.choice([-1, 1])
            q = Vector((side * rng.uniform(2.4, 8.5), rng.uniform(-4.5, 5.0), 0))   # rolled off the dais, some far into the snow
        else:
            a = rng.uniform(0, 2 * math.pi); r = rng.uniform(2.0, 7.5); q = Vector((math.cos(a) * r, math.sin(a) * r * .8, 0))
        if all((q.xy - t.xy).length > (1.1 if k == 'slab' else 1.0) for t in taken): break
    on = abs(q.x) < 5.5 and abs(q.y) < 3.0; z0 = (DAIS if abs(q.x) < 4.25 and abs(q.y) < 2.2 else .3) if on else 0.0
    near = sum(1 for t in taken if (q.xy - t.xy).length < 1.6)              # heaped: a stone on stones rides higher
    taken.append(q)
    if k == 'slab':
        edge_on = rng.random() < .3                                        # some lie on edge, half buried
        R = Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, 'Z') @ Matrix.Rotation((math.pi / 2 if edge_on else 0) + rng.normal(0, .25), 4, 'X') @ Matrix.Rotation(rng.normal(0, .25), 4, 'Y')
        return Matrix.Translation(q + Vector((0, 0, z0 + (.1 if edge_on else .15) + .3 * near - rng.uniform(0, .3)))) @ R
    R = Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, 'Z') @ Matrix.Rotation(rng.normal(0, .35), 4, 'Y') @ Matrix.Rotation(math.pi / 2 * rng.choice([-1, 1]) + rng.normal(0, .12), 4, 'X')   # a plank on its face, askew
    return Matrix.Translation(q + Vector((0, 0, z0 + .12 + .05 * near))) @ R

def key_value(sock, pts):
    for f, v in pts: sock.default_value = v; sock.keyframe_insert('default_value', frame=f)

def animate(pieces, rng, slabm, doorm, mistm, amt, Lt, puffs, Ls):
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
        if p['kind'] == 'plank':                                           # a plank stands up beside the door first, then slides in to close it
            sd = 1 if l1.x > 0 else -1 if l1.x < 0 else rng.choice([-1, 1])
            mid = Vector((l1.x + sd * 1.7, l1.y - 2.2, l1.z + .25))         # well in front of the arch, clear of its stones
            qs = [q0, q0, q0.slerp(q1, .4), q1, q1, q1]
            ls = [l0, l0, l0 + up, mid, l1 - Vector((sd * .04, 0, .03)), l1]   # it lands a hair past and snaps back
        else:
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
            e.location = l0 + Vector((rng.normal(0, .02), rng.normal(0, .02), abs(rng.normal(.025, .012)))); e.keyframe_insert('location', frame=f)   # lifting a little off the snow
        p['land'] = land; bpy.context.scene.collection.objects.link(e)
    land = max(p['land'] for p in pieces)
    key_value(GLYPHM[0].node_tree.nodes['pre'].outputs[0], ((0, 0), (KEY['stir'][0], 0), (KEY['stir'][0] + 6, 1.0), (KEY['stir'][1] + 4, .3), (KEY['start'] + 10, .03), (END, .03)))   # the stir: a pulse, then barely an ember
    key_value(GLYPHM[0].node_tree.nodes['glow'].outputs[0], ((0, 0), (KEY['carve'][0], 0), (KEY['carve'][1], 1.0), (END, 1.0)))
    key_value(doorm.node_tree.nodes['sigil'].outputs[0], ((0, 0), (KEY['sigil'][0], 0), (KEY['sigil'][1], 1.0), (END, 1.0)))
    key_value(doorm.node_tree.nodes['carve'].outputs[0], ((0, 0), (KEY['carve'][0], 0), (KEY['carve'][1], 1.0), (END, 1.0)))
    key_value(mistm.node_tree.nodes['mist'].outputs[0], ((0, 0), (KEY['mist'][0], 0), (KEY['mist'][1], 1.0), (END, 1.0)))
    key_value(mistm.node_tree.nodes['time'].outputs[0], ((0, 0), (END, 3.0)))
    for mo in puffs:                                                       # the puffs rise and spread as the door wakes
        l = mo.location.copy(); out = 1 if l.x > .1 else -1 if l.x < -.1 else 0
        for f, d, s in ((KEY['mist'][0], 0.0, 1.0), (END, 1.0, 1.3)):
            mo.location = l + Vector((out * .35 * d, -.15 * d, .3 * d)); mo.scale = (s, s, s)
            mo.keyframe_insert('location', frame=f); mo.keyframe_insert('scale', frame=f)
    for f, v in ((0, 0), (KEY['sigil'][0], 0), (KEY['carve'][1], 260), (END, 260)): Ls.energy = v; Ls.keyframe_insert('energy', frame=f)
    key_value(amt.outputs[0], ((0, 0), (KEY['sparks'][0], 0), (KEY['sparks'][0] + 10, 1.0), (END, 1.0)))
    for f, v in ((0, 0), (KEY['sigil'][0], 0), (KEY['sigil'][1], 500), (KEY['carve'][1], 1100), (END, 1100)): Lt.energy = v; Lt.keyframe_insert('energy', frame=f)
    print('PORTAL pieces', len(pieces), 'last landing', land, flush=True)

def bake(objs):
    """Apply the stones' and planks' modifiers (chamfer, remesh, dents, the cut glyphs and carving) once, and drop the
    cutters: unbaked, every frame re-ran them on the CPU (10 s a frame with the GPU idle) just because the pieces move."""
    dg = bpy.context.evaluated_depsgraph_get(); n = 0
    for o in objs:
        if o.type != 'MESH' or not o.modifiers or not o.name.startswith(('stone', 'plank')) or o.name.endswith(('.cut', '.light')): continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old); n += 1
    for o in [o for o in objs if o.name.endswith('.cut')]: bpy.data.objects.remove(o)
    print('PORTAL baked', n, flush=True)

VIEW = ('front', (-6.5, -24.5, 3.6), (0, 0, 5.1), 30)
MOMENTS = [0, 34, 60, 84, 108, 128, 146, 172]
CLOSE = [('three', (-7.5, -8.5, 2.6), (-.5, 0, 4.4), 26), ('head', (2.2, -6.0, 7.4), (0, 0, 8.4), 30)]   # the finished frame up close, frame 124

if MODE in ('sheet', 'one', 'anim', 'close'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    seed = int(ARGS[2] if MODE == 'one' and len(ARGS) > 2 else ARGS[1] if MODE in ('sheet', 'anim', 'close') and len(ARGS) > 1 else 1)
    gr, cam = ak.stage(sc, flat=40, sun_az=115.0, sun_el=14.0, sun_energy=3.0, fog=.008)
    objs = build(seed)
    objs += ak.trees_around(seed, 18, 90, 80, avoid=[(-6.5, -23, 6)])
    ak.link(sc, objs); keep = [o for o in objs if not o.name.endswith('.cut')]; bake(objs); objs = keep
    print('portal', seed, len(objs), 'objects', flush=True)
    _, loc, tgt, lens = VIEW
    cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_start = .05
    if MODE == 'anim':
        sc.render.resolution_x, sc.render.resolution_y = 960, 432; sc.cycles.samples = int(os.environ.get('SAMPLES', 24))
        try: sc.render.image_settings.media_type = 'VIDEO'                 # Blender 5: video is a media type before it is a format
        except (AttributeError, TypeError): pass
        sc.render.image_settings.file_format = 'FFMPEG'; sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'
        sc.render.filepath = os.path.join(ak.OUT, f'portal_anim_{seed}.mp4'); bpy.ops.render.render(animation=True)
    elif MODE == 'close':
        sc.frame_set(124); ak.shoot(sc, cam, CLOSE, os.path.join(ak.OUT, f'portal_close_{seed}.png'), cols=2, size=(960, 864))
    elif MODE == 'one':
        kit.sheet(sc, [int(ARGS[1])], lambda f: sc.frame_set(f), os.path.join(ak.OUT, f'portal_{ARGS[1]}_{seed}.png'), cols=1, size=(1920, 864))
    else: kit.sheet(sc, MOMENTS, lambda f: sc.frame_set(f), os.path.join(ak.OUT, f'portal_sheet_{seed}.png'), cols=2, size=(960, 432))
