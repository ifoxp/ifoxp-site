# The portal (stage 6, station 'portal' = About): a ring gateway of ten granite voussoirs in an ochre timber frame on
# a stepped dais. The film finds it fallen: the ring stones and the broken beams lie about the dais in the snow. As the
# viewer scrolls it gathers itself: a stir of light in the carved channels, the pieces lift, fly to their places one by
# one (the feet first, the keystone last), and when the keystone lands the channels ignite round the ring and a swirling
# veil fills it from the rim inwards. Our own design (BRIEF.md, Architecture): the mechanic and mood of a mystic
# gateway, never the game's shapes or symbols; the carving is a concentric channel and lozenges, the light teal and gold.
# Local frame: the ring stands in the x-z plane facing -y (the camera's side), its foot at the origin.
#
#   blender -b -P portal.py -- sheet [seed]          # 8 moments of the animation on one sheet (out/arch/portal_sheet_<seed>.png)
#   blender -b -P portal.py -- one <frame> [seed]    # one frame, 1920 x 864
#   blender -b -P portal.py -- anim [seed]           # the whole animation as an MP4, 960 x 432
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, Quaternion, noise
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import archkit as ak
import masonry, bridge
import vignettes as vg, viking, kit, trees
sys.argv = _argv

HW, OH, T = 3.0, 7.0, 2.2              # the opening's half width and height to the corbels, the gate's depth
DAIS = 1.2                              # the dais' top
JW = 2.4                                # each jamb's width
COURSES = (2.5, 2.4, 2.1)               # the jambs' three courses (the lowest still standing when the film finds it)
CORB, LH = .8, 1.6                      # the corbels' height (reaching .7 into the opening), the lintel's depth
ZL = DAIS + OH + CORB                   # the lintel's underside
END = 150                               # frames (24 fps)
KEY = dict(stir=(18, 40), lift=40, fly=3, dur=22, ignite=(106, 122), veil=(114, 134))

def block(name, size, at, axis, order):
    """One stone of the gate as its own mesh (a chamfered box, origin at its middle); 'axis' 0 runs its carved channel
    up the face, 1 along it; 'ord' is how far it is from the lintel, where the light starts."""
    me = bpy.data.meshes.new(name); sx, sy, sz = (v / 2 for v in size)
    me.from_pydata([(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.update(); o = bpy.data.objects.new(name, me)
    bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = .07; bv.segments = 2; bv.profile = .7
    o['ord'] = float(order); o['axis'] = float(axis)
    return o, Matrix.Translation(at)

def glyph_stone(gran):
    """The gate's granite with our carving: a channel along the middle of each stone's faces and a lozenge at its
    centre, dark when cold; lit gold (emission) by 'pre' (a faint stir) and by 'glow' running down from the lintel."""
    m = gran.copy(); m.name = 'portalstone'; nt = m.node_tree; L = nt.links.new; N_ = ak.node
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = N_(nt, 'ShaderNodeTexCoord'); sx = N_(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sx.inputs[0])
    ax_ = N_(nt, 'ShaderNodeAttribute', attribute_type='OBJECT', attribute_name='axis')
    azx = N_(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(sx.outputs['X'], azx.inputs[0]); azz = N_(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(sx.outputs['Z'], azz.inputs[0])
    sel = N_(nt, 'ShaderNodeMix', data_type='FLOAT'); L(ax_.outputs['Fac'], sel.inputs['Factor']); L(azx.outputs[0], sel.inputs['A']); L(azz.outputs[0], sel.inputs['B'])
    ch = N_(nt, 'ShaderNodeMath', operation='LESS_THAN'); ch.inputs[1].default_value = .06; L(sel.outputs['Result'], ch.inputs[0])   # the channel, up or along the stone
    lz = N_(nt, 'ShaderNodeMath', operation='ADD'); L(azx.outputs[0], lz.inputs[0]); L(azz.outputs[0], lz.inputs[1])
    l1 = N_(nt, 'ShaderNodeMath', operation='COMPARE'); l1.inputs[1].default_value = .5; l1.inputs[2].default_value = .055; L(lz.outputs[0], l1.inputs[0])   # the lozenge's outline
    l2 = N_(nt, 'ShaderNodeMath', operation='LESS_THAN'); l2.inputs[1].default_value = .16; L(lz.outputs[0], l2.inputs[0])   # and its eye
    mk = N_(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(ch.outputs[0], mk.inputs[0]); L(l1.outputs[0], mk.inputs[1])
    mk2 = N_(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(mk.outputs[0], mk2.inputs[0]); L(l2.outputs[0], mk2.inputs[1])
    nv = N_(nt, 'ShaderNodeVectorTransform', vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT')
    gm = N_(nt, 'ShaderNodeNewGeometry'); L(gm.outputs['Normal'], nv.inputs[0]); ns = N_(nt, 'ShaderNodeSeparateXYZ'); L(nv.outputs[0], ns.inputs[0])
    ny = N_(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(ns.outputs['Y'], ny.inputs[0])
    fc = N_(nt, 'ShaderNodeMath', operation='GREATER_THAN'); fc.inputs[1].default_value = .8; L(ny.outputs[0], fc.inputs[0])   # on the two broad faces only
    mask = N_(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(mk2.outputs[0], mask.inputs[0]); L(fc.outputs[0], mask.inputs[1])
    base = p.inputs['Base Color'].links[0].from_socket                     # the channel cut dark into the stone
    dk = N_(nt, 'ShaderNodeMix', data_type='RGBA'); di = [k for k in dk.inputs if k.type == 'RGBA']; L(mask.outputs[0], dk.inputs['Factor'])
    L(base, di[0]); di[1].default_value = (.015, .014, .013, 1); L([k for k in dk.outputs if k.type == 'RGBA'][0], p.inputs['Base Color'])
    pre = N_(nt, 'ShaderNodeValue'); pre.name = pre.label = 'pre'; pre.outputs[0].default_value = 0.0
    glow = N_(nt, 'ShaderNodeValue'); glow.name = glow.label = 'glow'; glow.outputs[0].default_value = 0.0
    od = N_(nt, 'ShaderNodeAttribute', attribute_type='OBJECT', attribute_name='ord')
    sc_ = N_(nt, 'ShaderNodeMath', operation='MULTIPLY'); sc_.inputs[1].default_value = 4.5; L(glow.outputs[0], sc_.inputs[0])
    run = N_(nt, 'ShaderNodeMath', operation='SUBTRACT', use_clamp=True); L(sc_.outputs[0], run.inputs[0]); L(od.outputs['Fac'], run.inputs[1])
    lv = N_(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(run.outputs[0], lv.inputs[0]); lv.inputs[1].default_value = 30.0
    pr = N_(nt, 'ShaderNodeMath', operation='MULTIPLY'); pr.inputs[1].default_value = 2.5; L(pre.outputs[0], pr.inputs[0]); L(pr.outputs[0], lv.inputs[2])
    em = N_(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(lv.outputs[0], em.inputs[0]); L(mask.outputs[0], em.inputs[1])
    p.inputs['Emission Color'].default_value = (1.0, .62, .26, 1); L(em.outputs[0], p.inputs['Emission Strength'])
    return m

def veil_material():
    """The veil: a disc of swirling light, teal at heart and gold at the rim, filling the ring from the rim inwards
    as 'veil' runs 0 -> 1; 'spin' turns the swirl."""
    m = bpy.data.materials.new('portalveil'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N_ = ak.node
    out = N_(nt, 'ShaderNodeOutputMaterial'); tc = N_(nt, 'ShaderNodeTexCoord'); sx = N_(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sx.inputs[0])
    cx = N_(nt, 'ShaderNodeCombineXYZ'); L(sx.outputs['X'], cx.inputs['X']); L(sx.outputs['Z'], cx.inputs['Y'])
    ln = N_(nt, 'ShaderNodeVectorMath', operation='LENGTH'); L(cx.outputs[0], ln.inputs[0])
    r0 = N_(nt, 'ShaderNodeMath', operation='DIVIDE'); r0.inputs[1].default_value = HW; L(ln.outputs['Value'], r0.inputs[0])   # polar, for the swirl
    bx = N_(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(sx.outputs['X'], bx.inputs[0]); bxs = N_(nt, 'ShaderNodeMath', operation='DIVIDE'); bxs.inputs[1].default_value = HW; L(bx.outputs[0], bxs.inputs[0])
    bz = N_(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(sx.outputs['Z'], bz.inputs[0]); bzs = N_(nt, 'ShaderNodeMath', operation='DIVIDE'); bzs.inputs[1].default_value = (OH + CORB) / 2; L(bz.outputs[0], bzs.inputs[0])
    r = N_(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(bxs.outputs[0], r.inputs[0]); L(bzs.outputs[0], r.inputs[1])   # 0 at the heart, 1 at the jambs and lintel
    an = N_(nt, 'ShaderNodeMath', operation='ARCTAN2'); L(sx.outputs['Z'], an.inputs[0]); L(sx.outputs['X'], an.inputs[1])
    spin = N_(nt, 'ShaderNodeValue'); spin.name = spin.label = 'spin'
    tw = N_(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(r0.outputs[0], tw.inputs[0]); tw.inputs[1].default_value = -3.5; L(an.outputs[0], tw.inputs[2])   # the swirl tightens inwards
    a2 = N_(nt, 'ShaderNodeMath', operation='ADD'); L(tw.outputs[0], a2.inputs[0]); L(spin.outputs[0], a2.inputs[1])
    co = N_(nt, 'ShaderNodeMath', operation='COSINE'); L(a2.outputs[0], co.inputs[0]); si = N_(nt, 'ShaderNodeMath', operation='SINE'); L(a2.outputs[0], si.inputs[0])
    cr = N_(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(co.outputs[0], cr.inputs[0]); L(r0.outputs[0], cr.inputs[1])
    sr = N_(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(si.outputs[0], sr.inputs[0]); L(r0.outputs[0], sr.inputs[1])
    pv = N_(nt, 'ShaderNodeCombineXYZ'); L(cr.outputs[0], pv.inputs['X']); L(sr.outputs[0], pv.inputs['Y']); L(r0.outputs[0], pv.inputs['Z'])
    nz = N_(nt, 'ShaderNodeTexNoise', noise_dimensions='4D', Scale=2.6, Detail=6.0, Roughness=.6, Distortion=.8); L(pv.outputs[0], nz.inputs['Vector']); L(spin.outputs[0], nz.inputs['W'])
    veil = N_(nt, 'ShaderNodeValue'); veil.name = veil.label = 'veil'
    rim = N_(nt, 'ShaderNodeMath', operation='SUBTRACT'); rim.inputs[0].default_value = 1.0; L(veil.outputs[0], rim.inputs[1])   # the front: 1 -> 0 (rim -> centre)
    mr = N_(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); L(r.outputs[0], mr.inputs['Value']); L(rim.outputs[0], mr.inputs['From Min'])
    fm = N_(nt, 'ShaderNodeMath', operation='ADD'); L(rim.outputs[0], fm.inputs[0]); fm.inputs[1].default_value = .12; L(fm.outputs[0], mr.inputs['From Max'])
    edge = N_(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); edge.inputs['From Min'].default_value = .82; edge.inputs['From Max'].default_value = 1.0; L(r.outputs[0], edge.inputs['Value'])
    cr_ = N_(nt, 'ShaderNodeValToRGB'); L(nz.outputs['Fac'], cr_.inputs['Fac']); e = cr_.color_ramp.elements
    e[0].position = .35; e[0].color = (.004, .03, .06, 1); e[1].position = .8; e[1].color = (.1, .6, .85, 1)
    gold = N_(nt, 'ShaderNodeMix', data_type='RGBA'); gi = [k for k in gold.inputs if k.type == 'RGBA']; L(edge.outputs['Result'], gold.inputs['Factor'])
    L(cr_.outputs['Color'], gi[0]); gi[1].default_value = (1.0, .66, .28, 1)
    st = N_(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(nz.outputs['Fac'], st.inputs[0]); st.inputs[1].default_value = 5.0; st.inputs[2].default_value = .4
    st2 = N_(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(st.outputs[0], st2.inputs[0]); L(mr.outputs['Result'], st2.inputs[1])
    emi = N_(nt, 'ShaderNodeEmission'); L([k for k in gold.outputs if k.type == 'RGBA'][0], emi.inputs['Color']); L(st2.outputs[0], emi.inputs['Strength'])
    al = N_(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(nz.outputs['Fac'], al.inputs[0]); al.inputs[1].default_value = .4; al.inputs[2].default_value = .62
    al2 = N_(nt, 'ShaderNodeMath', operation='MULTIPLY', use_clamp=True); L(al.outputs[0], al2.inputs[0]); L(mr.outputs['Result'], al2.inputs[1])
    tr = N_(nt, 'ShaderNodeBsdfTransparent'); mx = N_(nt, 'ShaderNodeMixShader'); L(al2.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(emi.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs['Surface'])
    return m

def timber_piece(name, segs, mats, rng):
    """A piece of the frame (hewn ochre beams with iron straps) as objects in world space, and its centroid."""
    B = ak.Build()
    for (p0, p1, w, h) in segs:
        ak.beam(B, 'paint', p0, p1, w, h, rng.uniform(), rng, c=.05, jitter=.012, chips=3)
        d = (Vector(p1) - Vector(p0)); L_ = d.length; u = d / L_
        for t in np.arange(.6, L_ - .4, 2.2):                              # iron straps round it
            q = Vector(p0) + u * t; ak.beam(B, 'iron', q - u * .05, q + u * .05, w + .03, h + .03, .5, rng, c=.006)
    objs = B.build(name, mats)
    c = sum((Vector(p0) + Vector(p1) for (p0, p1, w, h) in segs), Vector()) / (2 * len(segs))
    return objs, c

def build(seed):
    rng = np.random.default_rng(seed); objs = []; pieces = []
    gran = masonry.granite_material('portalgranite', dark=(.07, .072, .078), light=(.17, .17, .175), speckle=.25)
    stone = glyph_stone(gran)
    mats = dict(stone=gran, stoneb=gran, paint=bridge.ochre_timber(), iron=viking.iron_material(), timber=gran)
    mats['timber'] = mats['paint']; mats['ochre'] = bridge.ochre_stone()
    # the dais: three steps of dressed slabs
    B = ak.Build()
    for k, (sx, sy, z0) in enumerate(((19.0, 8.0, 0.0), (16.5, 6.4, .4), (14.0, 4.8, .8))):
        x = -sx / 2
        while x < sx / 2 - .1:
            L_ = min(rng.uniform(1.6, 2.8), sx / 2 - x)
            for sy_ in (-1, 1):
                ak.cbox(B, 'stone', Matrix.Translation((x + L_ / 2, sy_ * sy / 4, z0 + .2)), (L_ - .02, sy / 2 - .02, .4), .04, rng.uniform(), rng, tex=1.6, jitter=.005, chips=1, chip=(.03, .08))
            x += L_
    objs += B.build(f'dais{seed}', mats)
    # the stones: two jambs of three courses (the lowest still standing), a corbel on each, the lintel last
    xj = HW + JW / 2; z = DAIS
    for c, hc in enumerate(COURSES):
        for sx_ in (-1, 1):
            o, M = block(f'jamb{c}{sx_}', (JW - .03, T, hc - .03), (sx_ * xj, 0, z + hc / 2), 0, 4 - c)
            o.data.materials.append(stone); o.matrix_world = M; objs.append(o)
            if c: pieces.append(dict(objs=[o], centre=M.translation.copy(), seq=c - 1 + .3 * (sx_ > 0), kind='stone', size=hc))
        z += hc
    for sx_ in (-1, 1):
        o, M = block(f'corbel{sx_}', (JW + .7 - .03, T, CORB - .03), (sx_ * (xj - .35), 0, DAIS + OH + CORB / 2), 1, 1)
        o.data.materials.append(stone); o.matrix_world = M; objs.append(o); pieces.append(dict(objs=[o], centre=M.translation.copy(), seq=2.2 + .3 * (sx_ > 0), kind='stone', size=CORB))
    o, M = block('lintel', (2 * (HW + JW) + .4, T + .1, LH - .02), (0, 0, ZL + LH / 2), 1, 0)
    o.data.materials.append(stone); o.matrix_world = M; objs.append(o); pieces.append(dict(objs=[o], centre=M.translation.copy(), seq=4.2, kind='stone', size=LH))
    # the timber frame set in the opening's front (posts and head, each broken in two) and the crown: a cap beam on the
    # lintel with an X of horns over it, the bridge's mark
    yf = -T / 2 + .35; zh = DAIS + OH - .25
    segs = [((-HW + .22, yf, DAIS), (-HW + .22, yf, DAIS + 3.1)), ((-HW + .22, yf, DAIS + 3.1), (-HW + .22, yf, zh + .2)),
            ((HW - .22, yf, DAIS), (HW - .22, yf, DAIS + 3.8)), ((HW - .22, yf, DAIS + 3.8), (HW - .22, yf, zh + .2)),
            ((-HW - .1, yf, zh), (.5, yf, zh)), ((.5, yf, zh), (HW + .1, yf, zh))]
    for k, (p0, p1) in enumerate(segs):
        ob, c = timber_piece(f'frame{k}', [(p0, p1, .42, .42)], mats, rng)
        pieces.append(dict(objs=ob, centre=c, seq=(.5, 1.5, .5, 1.5, 3.2, 3.2)[k], kind='timber', size=.5)); objs += ob
    Bc = ak.Build(); ak.beam(Bc, 'paint', (-HW - JW - .1, 0, ZL + LH + .16), (HW + JW + .1, 0, ZL + LH + .16), .6, .32, rng.uniform(), rng, c=.04, jitter=.01, chips=3)
    bridge.xpost(Bc, rng, Vector((0, 0, ZL + LH + .3))); ob = Bc.build('crown', mats)
    pieces.append(dict(objs=ob, centre=Vector((0, 0, ZL + LH + 1.2)), seq=5.0, kind='timber', size=1.5)); objs += ob
    # the veil filling the opening (stepped in under the corbels), the lights
    h2 = (OH + CORB) / 2; hc_ = HW - .7
    me = bpy.data.meshes.new('veil'); me.from_pydata([(-HW, 0, -h2), (HW, 0, -h2), (HW, 0, OH - h2), (hc_, 0, OH - h2), (hc_, 0, h2), (-hc_, 0, h2), (-hc_, 0, OH - h2), (-HW, 0, OH - h2)], [], [tuple(range(8))])
    me.materials.append(veil_material()); veil = bpy.data.objects.new('veil', me); veil.location = (0, .1, DAIS + h2); objs.append(veil)
    Lt = bpy.data.lights.new('veillight', 'POINT'); Lt.color = (.45, .85, 1.0); Lt.shadow_soft_size = 3.0; Lt.energy = 0
    lt = bpy.data.objects.new('veillight', Lt); lt.location = (0, -1.4, DAIS + h2); objs.append(lt)
    Lg = bpy.data.lights.new('gateglow', 'POINT'); Lg.color = (1.0, .6, .25); Lg.shadow_soft_size = 4.0; Lg.energy = 0
    lg = bpy.data.objects.new('gateglow', Lg); lg.location = (0, -3.0, ZL + .8); objs.append(lg)
    animate(pieces, rng, stone, veil.data.materials[0], Lt, Lg)
    return objs

def fallen(p, rng, taken):
    """Where a piece lies when the film finds it: in the snow round the dais (or on its steps), turned onto a broad
    face, tipped, half sunk."""
    for _ in range(200):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(4.0, 12.0) if p['kind'] == 'stone' else rng.uniform(3.0, 13.0)
        q = Vector((math.cos(a) * r * 1.2, math.sin(a) * r * .8 - 1.0, 0))
        if q.y < -2.6 and abs(q.x) < 8 and r < 6: continue                # keep the front steps mostly clear
        if all((q - t).length > (3.2 if p['kind'] == 'stone' else 1.6) for t in taken): break
    taken.append(q)
    on = abs(q.x) < 9.5 and abs(q.y) < 4.0; z0 = (DAIS if abs(q.x) < 7 and abs(q.y) < 2.4 else .8 if abs(q.x) < 8.25 and abs(q.y) < 3.2 else .4) if on else 0.0
    if p['kind'] == 'stone':
        R = Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, 'Z') @ Matrix.Rotation(math.pi / 2 + rng.normal(0, .2), 4, 'X') @ Matrix.Rotation(rng.normal(0, .15), 4, 'Y')
        lift = T / 2 - .35                                                 # lying on a broad face, a third of it in the snow
    else:
        R = Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, 'Z') @ Matrix.Rotation(rng.normal(0, .12), 4, 'X')
        d = p['objs'][0].dimensions; lift = .15
        R = R @ (Matrix.Rotation(math.pi / 2, 4, 'Y') if d.z > max(d.x, d.y) else Matrix.Identity(4))   # a post lies down
    return Matrix.Translation(q + Vector((0, 0, z0 + lift))) @ R

def animate(pieces, rng, stone, veilmat, Lt, Lg):
    """The gathering: each piece hangs from an empty at its place in the finished gateway; the empty starts where the
    piece lies fallen, stirs, lifts, flies an arc to its place with a little overshoot, and settles. Then the light."""
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, END; sc.render.fps = 24
    taken = [Vector((-HW - JW / 2, 0, 0)), Vector((HW + JW / 2, 0, 0))]   # the standing stumps
    for i, p in enumerate(pieces):
        e = bpy.data.objects.new(f'piv{i}', None); e.rotation_mode = 'QUATERNION'; F = Matrix.Translation(p['centre'])
        for o in p['objs']:
            o.parent = e; o.matrix_parent_inverse = F.inverted()
        p['empty'] = e
        R0 = fallen(p, rng, taken) @ Matrix.Translation(-p['centre']) @ F  # the fallen pose of the piece's pivot
        l0, q0, _ = R0.decompose(); l1, q1, _ = F.decompose()
        s = KEY['lift'] + 2 + int(p['seq'] * 2 * KEY['fly']) + int(rng.integers(0, 3)); fly = s + 8
        land = fly + KEY['dur']; up = Vector((0, 0, 1.2 + .4 * rng.random()))
        mid = l0.lerp(l1, .45) + Vector((0, -2.5, 3.0 + .5 * p['size']))   # the arc bows out towards the viewer and up
        qs = [q0, q0, q0.slerp(q1, .12), q0.slerp(q1, .6), q1, q1]
        ls = [l0, l0, l0 + up, mid, l1 + (l1 - mid).normalized() * .22, l1]
        fs = [0, s - 6, s + 4, (fly + land) // 2, land - 3, land + 4]
        prev = None
        for f, l, q in zip(fs, ls, qs):
            q = q.copy()
            if prev is not None and prev.dot(q) < 0: q.negate()
            prev = q; e.location = l; e.rotation_quaternion = q
            e.keyframe_insert('location', frame=f); e.keyframe_insert('rotation_quaternion', frame=f)
        for f in range(KEY['stir'][0], s - 4, 3):                           # a tremor while the stir runs
            e.location = l0 + Vector(rng.normal(0, .02, 3)); e.keyframe_insert('location', frame=f)
        p['land'] = land
        bpy.context.scene.collection.objects.link(e)
    nt = stone.node_tree; pre, glow = nt.nodes['pre'].outputs[0], nt.nodes['glow'].outputs[0]
    for f, v in ((0, 0), (KEY['stir'][0], 0), (KEY['stir'][1], .5), (KEY['ignite'][0] - 30, .35), (KEY['ignite'][0], .6), (END, .9)): pre.default_value = v; pre.keyframe_insert('default_value', frame=f)
    for f, v in ((0, 0), (KEY['ignite'][0], 0), (KEY['ignite'][1], 1.0), (END, 1.0)): glow.default_value = v; glow.keyframe_insert('default_value', frame=f)
    vn = veilmat.node_tree; vv, sp = vn.nodes['veil'].outputs[0], vn.nodes['spin'].outputs[0]
    for f, v in ((0, 0), (KEY['veil'][0], 0), (KEY['veil'][1], 1.0), (END, 1.0)): vv.default_value = v; vv.keyframe_insert('default_value', frame=f)
    for f, v in ((0, 0), (END, 9.0)): sp.default_value = v; sp.keyframe_insert('default_value', frame=f)
    land = max(p['land'] for p in pieces)
    for f, v in ((0, 0), (land - 1, 0), (land + 2, 9000), (land + 10, 1500), (KEY['veil'][0], 1500), (KEY['veil'][1], 6000), (END, 5000)): Lt.energy = v; Lt.keyframe_insert('energy', frame=f)
    for f, v in ((0, 0), (KEY['stir'][0], 0), (KEY['stir'][1], 300), (KEY['ignite'][0], 400), (KEY['ignite'][1], 2500), (END, 2500)): Lg.energy = v; Lg.keyframe_insert('energy', frame=f)
    print('PORTAL pieces', len(pieces), 'last landing', land, flush=True)

VIEW = ('front', (-9.0, -31.0, 4.5), (0, 0, 6.0), 30)
MOMENTS = [0, 36, 56, 76, 96, 114, 126, 150]

if MODE in ('sheet', 'one', 'anim'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    seed = int(ARGS[2] if MODE == 'one' and len(ARGS) > 2 else ARGS[1] if MODE in ('sheet', 'anim') and len(ARGS) > 1 else 1)
    gr, cam = ak.stage(sc, flat=40, sun_az=115.0, sun_el=14.0, sun_energy=4.0, fog=.006)
    objs = build(seed)
    objs += ak.trees_around(seed, 24, 90, 70, avoid=[(-9, -31, 8)])
    ak.link(sc, objs)
    print('portal', seed, len(objs), 'objects', flush=True)
    _, loc, tgt, lens = VIEW
    cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_start = .05
    if MODE == 'anim':
        sc.render.resolution_x, sc.render.resolution_y = 960, 432; sc.cycles.samples = int(os.environ.get('SAMPLES', 24))
        sc.render.image_settings.file_format = 'FFMPEG'; sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'
        sc.render.filepath = os.path.join(ak.OUT, f'portal_anim_{seed}.mp4'); bpy.ops.render.render(animation=True)
    elif MODE == 'one':
        sc.frame_set(int(ARGS[1])); kit.sheet(sc, [int(ARGS[1])], lambda f: sc.frame_set(f), os.path.join(ak.OUT, f'portal_{ARGS[1]}_{seed}.png'), cols=1, size=(1920, 864))
    else: kit.sheet(sc, MOMENTS, lambda f: sc.frame_set(f), os.path.join(ak.OUT, f'portal_sheet_{seed}.png'), cols=2, size=(960, 432))
