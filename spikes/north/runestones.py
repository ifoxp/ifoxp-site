# The rune stones (stage 6, station 'Kness' = the owner's work at Kness Group, an energy company): four big slabs for
# the four headline projects and six small ones for the rest, standing in a shallow arc in the snow. The film finds them
# weathered: lichen, moss, snow, worn runes. As the viewer scrolls they wake one after another: the runes on the crust
# crawl with light, blue leaks from the cracks, the crust (12-25 cm of it) breaks off in rough chunks and falls into the
# snow, and on the rough, darker stone beneath a sign cut deep into the rock draws itself in blue: a pylon with its
# sagging wire (power lines), a stack of sheets (calculation volumes), a raven of many branches (the agent platform),
# a grid of cells (team planning). A thin line of light runs through the ground to the next stone, like a power line.
# Our own designs (BRIEF.md); no logo. Design: docs/superpowers/specs/2026-11-26-kness-runestones-design.md.
# Local frame: the stones face -y (the camera's side), their feet at z = 0.
#
#   blender -b -P runestones.py -- sheet [seed]          # 8 moments on one sheet (out/arch/runes_sheet_<seed>.png)
#   blender -b -P runestones.py -- one <frame> [seed]    # one frame, 1920 x 864
#   blender -b -P runestones.py -- anim [seed]           # the whole animation as an MP4, 960 x 432
#   blender -b -P runestones.py -- strip [seed]          # every 5th frame, small (for a critic who cannot play video)
#   blender -b -P runestones.py -- close [seed]          # two stones up close
#   blender -b -P runestones.py -- check [seed]          # asserts: every sign cut, the crust whole, the fall clean; prints RUNES OK
import bpy, bmesh, sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, Quaternion
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import archkit as ak
import masonry, kit
import portal as pt                     # the carving toolkit: strokes, glyph_light, stone_material, key_value, bake
sys.argv = _argv

HOT = [None]                            # the white-hot thread's material
CRUST = .18                             # the weathered layer's mean thickness; its chunks run 12-25 cm
END = 200                               # frames (24 fps); animate() sets it
KEY = dict()

# The signs: our own line drawings, strokes (x, z) in metres round the sign's centre, about 1.4 x 1.8 m.
def _sag(a, b, dip, n=5):                                                  # a wire hanging between two points
    pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - dip * 4 * t * (1 - t)) for t in np.linspace(0, 1, n + 1)]
    return list(zip(pts[:-1], pts[1:]))
def _tilt(segs, a, c):                                                     # turn a drawing by a about c
    ca, sa = math.cos(a), math.sin(a); f = lambda p: (c[0] + (p[0] - c[0]) * ca - (p[1] - c[1]) * sa, c[1] + (p[0] - c[0]) * sa + (p[1] - c[1]) * ca)
    return [(f(p), f(q)) for p, q in segs]
SIGNS = {
    'lep': [((-.42, -.85), (-.07, .62)), ((.42, -.85), (.07, .62)), ((-.07, .62), (0, .85)), ((.07, .62), (0, .85)),   # the pylon: legs, peak
            ((-.34, -.5), (.34, -.5)), ((-.2, 0), (.2, 0)), ((-.34, -.5), (.2, 0)), ((.34, -.5), (-.2, 0)),           # cross-bars, braces
            ((-.62, .45), (.62, .45)), ((-.62, .45), (-.62, .33)), ((.62, .45), (.62, .33))]                          # the arm, the insulators
           + _sag((-.62, .33), (-1.08, .36), .2, 4) + _sag((.62, .33), (1.08, .36), .2, 4),                               # the wires sagging away
    'volumes': [s for (x0, x1, z0, a) in ((-.7, .5, -.86, .03), (-.55, .55, -.5, -.07), (-.62, .38, -.12, .05)) for s in _tilt(
                [((x0, z0), (x1, z0)), ((x1, z0), (x1, z0 + .3)), ((x1, z0 + .3), (x0, z0 + .3)), ((x0, z0 + .3), (x0, z0)),   # three thick volumes, stacked askew
                 ((x0, z0 + .3), (x0 + .16, z0 + .42)), ((x0 + .16, z0 + .42), (x1 + .16, z0 + .42)), ((x1 + .16, z0 + .42), (x1, z0 + .3)),   # each one's top
                 ((x1 + .16, z0 + .42), (x1 + .16, z0 + .12)), ((x1 + .16, z0 + .12), (x1, z0)),                       # its side, the pages' edge
                 ((x0 + .2, z0), (x0 + .2, z0 + .3))], a, ((x0 + x1) / 2, z0 + .15))],                                # its strap
    'agents': [((0, -.45), (0, .32)), ((0, .32), (.14, .5)), ((.14, .5), (.36, .44)), ((.36, .44), (.14, .38)),        # body, head, beak
               ((0, .1), (-.78, .58)), ((0, .1), (.78, .58)),                                                          # the wings
               ((-.26, .26), (-.36, -.08)), ((-.52, .42), (-.68, .08)), ((-.78, .58), (-.98, .3)),                    # branches off them
               ((.26, .26), (.36, -.08)), ((.52, .42), (.68, .08)), ((.78, .58), (.98, .3)),
               ((-.36, -.08), (-.5, -.22)), ((.36, -.08), (.5, -.22)), ((-.36, -.08), (-.3, -.26)), ((.36, -.08), (.3, -.26)),   # and twigs off those
               ((-.68, .08), (-.84, -.04)), ((.68, .08), (.84, -.04)), ((-.98, .3), (-1.08, .14)), ((.98, .3), (1.08, .14)),
               ((-.52, .42), (-.6, .7)), ((.52, .42), (.6, .7)),
               ((0, -.45), (-.26, -.7)), ((0, -.45), (.26, -.7)), ((0, -.45), (-.1, -.86)), ((0, -.45), (.1, -.86)),   # the tail, fanned
               ((-.26, -.7), (-.34, -.86)), ((.26, -.7), (.34, -.86))],
    'planning': [((-.48, -.86), (-.44, .84)), ((-.02, -.8), (.04, .88)), ((.44, -.84), (.5, .8)),                 # a board of uneven cells, cut by hand: askew, overshooting
                 ((-.86, -.5), (.84, -.55)), ((-.82, -.02), (.88, -.08)), ((-.84, .44), (.86, .38))]
                + [((-.34, .64), (-.24, .56)), ((.1, .2), (.22, .1)), ((.3, -.34), (.38, -.26)), ((.3, -.18), (.38, -.1)),   # chisel ticks in a few cells: the work marked off
                   ((-.66, -.28), (-.65, -.27)), ((-.26, -.72), (-.25, -.71)), ((.64, .62), (.65, .63))],                # and dots in others
}
# (name, x, y, height, width, depth, lean, sign): left to right in the order they wake (the projects' own order)
BIG = [('agents', -7.6, .9, 4.4, 2.6, .85, .09, 'agents'), ('planning', -2.6, 0, 3.5, 2.05, .8, -.06, 'planning'),
       ('lep', 2.6, 0, 4.7, 2.35, .9, .07, 'lep'), ('volumes', 7.6, .9, 3.8, 2.2, .82, -.11, 'volumes')]
SMALL = [(-11.2, 2.4, 1.5, .95, .5), (-5.1, 3.0, 1.2, .8, .45), (-.1, 2.6, 2.0, 1.05, .55), (5.0, 3.1, 1.35, .85, .5),
         (10.9, 2.2, 1.8, 1.0, .55), (12.6, -.6, 1.1, .75, .45)]

def head(row, rng):
    """A slab's head: its height (cap) and how lopsided it is (tilt)."""
    w = row[4]; return rng.uniform(.25, .45) * w, rng.uniform(-.25, .25) * w

def slab(h, w, d, rng, cap, tilt, chips=(1, 3)):
    """A rune slab's mass: the convex hull of points on a tapering, flat-faced slab with a lopsided round head, buried
    40 cm. Convex, so its cells cut and cap cleanly."""
    pts = []
    for z in np.linspace(-.4, h - cap, 8):
        f = 1 - .22 * max(z, 0) / h; hw = w / 2 * f * rng.uniform(.96, 1.04); hd = d / 2 * (1 - .2 * max(z, 0) / h)
        for x in np.linspace(-hw, hw, 5):
            for sy in (-1, 1): pts.append((x + rng.normal(0, .015), sy * hd * (.82 if abs(x) > hw * .9 else 1) + rng.normal(0, .01), z))
    hw = w / 2 * (1 - .22 * (h - cap) / h)
    for a in np.linspace(0, math.pi, 9):                                   # the head: a lopsided arc
        for sy in (-1, 1): pts.append((hw * math.cos(a), sy * d / 2 * .72, h - cap + cap * math.sin(a) + tilt * math.cos(a) * math.sin(a)))
    bm = bmesh.new()
    for p in pts: bm.verts.new(p)
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=list({id(g): g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)}.values()), context='VERTS')
    for _ in range(int(rng.integers(*chips))):                            # a shoulder broken off, the top split away: no tombstone arcs
        sx = rng.choice([-1, 1]); co = Vector((sx * hw * rng.uniform(.3, .7), 0, h - cap * rng.uniform(.15, .8)))
        n = Vector((sx * rng.uniform(.5, 1.1), rng.normal(0, .15), rng.uniform(.6, 1.0))).normalized()
        res = bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=n, clear_outer=True)
        cut = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if cut: bmesh.ops.edgeloop_fill(bm, edges=cut)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def shrink(bm, t):
    """Pull every point in along its normal: the core under t metres of crust."""
    bm.normal_update(); moves = [(v, v.normal.copy()) for v in bm.verts]
    for v, n in moves: v.co -= n * t

def along(me, segs):
    """'along' on a strokes() mesh: how far the pen has come (0..1) at each corner, stroke by stroke in the list's order."""
    Ls = [math.dist(a, b) for a, b in segs]; cum = np.concatenate([[0], np.cumsum(Ls)]) / sum(Ls); vals = []
    for k in range(len(segs)): a, b = cum[k], cum[k + 1]; vals += [a, a, b, b, b, b, a, a]   # strokes(): corners (a, a, b, b, b, b, a, a)
    at = me.attributes.new('along', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(vals, np.float32))
    at = me.attributes.new('metres', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(vals, np.float32) * sum(Ls))   # for the blows' rhythm

def sign_light(hot=False):
    """The light in a sign's cut, drawn by a pen: the object's colour R is the pen's progress (0..1, keyed per sign); lit
    behind the pen, white-hot at its tip, the portal's blue after."""
    m = bpy.data.materials.new('signhot' if hot else 'signlight'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N = ak.node; M = pt._math(nt)
    out = N(nt, 'ShaderNodeOutputMaterial'); em = N(nt, 'ShaderNodeEmission'); at = N(nt, 'ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name='along')
    oi = N(nt, 'ShaderNodeObjectInfo'); sp = N(nt, 'ShaderNodeSeparateColor'); L(oi.outputs['Color'], sp.inputs[0]); prog = sp.outputs[0]
    behind = M('SUBTRACT', prog, at.outputs['Fac']); drawn = M('GREATER_THAN', behind, 0.0)
    tip = M('MULTIPLY', drawn, M('SUBTRACT', 1.0, M('MINIMUM', M('DIVIDE', behind, .05), 1.0)))
    mx = N(nt, 'ShaderNodeMix', data_type='RGBA'); i = [k for k in mx.inputs if k.type == 'RGBA']; i[0].default_value = (.7, .85, 1.0, 1) if hot else (.1, .3, 1.0, 1); i[1].default_value = (.75, .88, 1.0, 1)   # research: (.2,.6,2) keeps its blue through AgX, the core whitens by itself
    L(tip, mx.inputs['Factor']); L([k for k in mx.outputs if k.type == 'RGBA'][0], em.inputs['Color'])   # #2f7dff, white only at the pen and in the thread
    mt = N(nt, 'ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name='metres')   # brighter at each blow's centre (blows every 22 cm), dimmer where two meet
    blow = M('POWER', M('ADD', .5, M('MULTIPLY', .5, M('COSINE', M('MULTIPLY', mt.outputs['Fac'], 2 * math.pi / .22)))), 2.0)
    nz = N(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=2.0)              # and unevenly along each stroke (.6-1; the 1D noise on 'metres' came out black)
    var = M('MULTIPLY', M('ADD', .55, M('MULTIPLY', blow, .9)), M('MULTIPLY_ADD', nz.outputs['Fac'], .8, .2))
    L(M('MULTIPLY', M('ADD', M('MULTIPLY', drawn, 40.0 if hot else 8.0), M('MULTIPLY', tip, 30.0)), var), em.inputs['Strength']); L(em.outputs[0], out.inputs['Surface'])   # the thread ~5x the groove's light (research); both above the sunlit granite
    return m

def core_material():
    """The stone under the crust: the same granite, darker and fresher (no lichen, no snow), crevices black."""
    m = masonry.granite_material('runecore', dark=(.085, .095, .11), light=(.19, .205, .23), speckle=.25).copy(); m.name = 'runecore'
    nt = m.node_tree; L = nt.links.new; N = ak.node; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    base = p.inputs['Base Color'].links[0].from_socket
    ao = N(nt, 'ShaderNodeAmbientOcclusion', Distance=.25); L(base, ao.inputs['Color'])
    mx = N(nt, 'ShaderNodeMix', data_type='RGBA'); i = [k for k in mx.inputs if k.type == 'RGBA']; L(ao.outputs['Color'], i[0]); i[1].default_value = (.008, .009, .01, 1)
    inv = N(nt, 'ShaderNodeMath', operation='SUBTRACT'); inv.inputs[0].default_value = 1.0; L(ao.outputs['AO'], inv.inputs[1]); L(inv.outputs[0], mx.inputs['Factor'])
    L([k for k in mx.outputs if k.type == 'RGBA'][0], p.inputs['Base Color'])
    pn = N(nt, 'ShaderNodeTexNoise', Scale=1.8, Detail=6.0, Roughness=.65); tc = N(nt, 'ShaderNodeTexCoord'); L(tc.outputs['Object'], pn.inputs['Vector'])
    pr = N(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); pr.inputs['From Min'].default_value = .5; pr.inputs['From Max'].default_value = .62; L(pn.outputs['Fac'], pr.inputs['Value'])
    m2 = N(nt, 'ShaderNodeMix', data_type='RGBA'); j = [k for k in m2.inputs if k.type == 'RGBA']; L(p.inputs['Base Color'].links[0].from_socket, j[0]); j[1].default_value = (.022, .024, .028, 1)
    hf = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); hf.inputs[1].default_value = .5; L(pr.outputs['Result'], hf.inputs[0]); L(hf.outputs[0], m2.inputs['Factor'])   # calm: stone, not stucco
    gm_ = N(nt, 'ShaderNodeNewGeometry'); wr = N(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); wr.inputs['From Min'].default_value = .51; wr.inputs['From Max'].default_value = .58; L(gm_.outputs['Pointiness'], wr.inputs['Value'])
    hs = N(nt, 'ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = 1.7; L([k for k in m2.outputs if k.type == 'RGBA'][0], hs.inputs['Color']); L(wr.outputs['Result'], hs.inputs['Fac'])
    L(hs.outputs['Color'], p.inputs['Base Color'])                         # darker fresh patches, the grain's veins, the arrises worn pale
    rr = N(nt, 'ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .55; rr.inputs['To Max'].default_value = .88; L(pn.outputs['Fac'], rr.inputs['Value']); L(rr.outputs['Result'], p.inputs['Roughness'])
    oi = N(nt, 'ShaderNodeObjectInfo'); sp = N(nt, 'ShaderNodeSeparateColor'); L(oi.outputs['Color'], sp.inputs[0])   # G: the light leaking through the crust's cracks
    p.inputs['Emission Color'].default_value = (.08, .3, 1.0, 1); mu = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); mu.inputs[1].default_value = 3.0
    L(sp.outputs[1], mu.inputs[0]); L(mu.outputs[0], p.inputs['Emission Strength'])
    return m

def place(o, row):
    name, x, y, h, w, d, lean, sk = row
    o.location = (x, y, 0); o.rotation_euler = (0, lean, math.atan2(x, 20.0) * .6)   # leaning a little, turned half towards the camera

def core(row, rng, mat, glyphm):
    """The core of a big stone: the slab shrunk under its crust, remeshed and roughened (rough, not polished), with its
    project's sign cut 5-6 cm deep as a chisel's V and a strip of blue light in the bottom of the cut."""
    name, x, y, h, w, d, lean, sk = row
    cap, tilt = head(row, rng); bm = slab(h, w, d, rng, cap, tilt); bm.to_mesh(me0 := bpy.data.meshes.new(f'rune{name}.solid')); shrink(bm, CRUST)
    fy = -d / 2 + CRUST; zc = h * .52; sw = min(1.0, (w - 2 * CRUST - .45) / 2.0)   # the front face, the sign's centre and scale
    sign_pts = [Vector((x * sw, fy, zc + z * sw)) for sg in SIGNS[sk] for (x, z) in sg]
    for _ in range(3):                                                     # big planar breaks on the corners: large form that catches the light
        n = Vector((rng.choice([-1, 1]) * rng.uniform(.6, 1.0), -rng.uniform(.2, .7), rng.uniform(-.3, .5))).normalized()
        top_ = max(n.dot(v.co) for v in bm.verts); off = top_ - rng.uniform(.06, .14)
        off = max(off, max(n.dot(q) for q in sign_pts) + .2)              # never through the sign (the raven's wing sank into a break)
        if off >= top_ - .02: continue
        res = bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=n * off, plane_no=n, clear_outer=True)
        cut = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if cut: bmesh.ops.edgeloop_fill(bm, edges=cut)
    pts_ = [v.co.copy() for v in bm.verts]; bm.free(); bm = bmesh.new()    # still convex after the breaks: hull its points afresh, so the core is clean and closed
    for q in pts_: bm.verts.new(q)
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=list({id(g): g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)}.values()), context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); inner_vol = bm.calc_volume()
    me = bpy.data.meshes.new(f'rune{name}'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(f'rune{name}', me); place(o, row); o.data.materials.append(mat); o['solid'] = me0.name; o['cap'], o['tilt'] = cap, tilt; o['inner_vol'] = inner_vol
    rm_ = o.modifiers.new('remesh', 'REMESH'); rm_.mode = 'VOXEL'; rm_.voxel_size = .03
    o.vertex_groups.new(name='rough'); ve = o.modifiers.new('all', 'VERTEX_WEIGHT_EDIT'); ve.vertex_group = 'rough'; ve.use_add = True; ve.default_weight = 1.0; ve.add_threshold = .5
    ctr = bpy.data.objects.new(f'rune{name}.signc.cut', None); ctr.parent = o; ctr.location = (0, fy, zc)
    vp = o.modifiers.new('calm', 'VERTEX_WEIGHT_PROXIMITY'); vp.vertex_group = 'rough'; vp.target = ctr; vp.proximity_mode = 'OBJECT'
    vp.min_dist = 1.15 * sw + .1; vp.max_dist = 1.15 * sw + .7; vp.falloff_type = 'SMOOTH'   # the sign's face calm, rough beyond it
    for amp, sc, grp in ((.08, .7, ''), (.035, .22, ''), (.012, .05, ''), (.08, .7, 'rough'), (.035, .22, 'rough')):   # fresh broken rock: half its relief everywhere, all of it off the sign
        tx = bpy.data.textures.new(f'rune{name}.n{sc}', 'CLOUDS'); tx.noise_scale = sc; tx.noise_depth = 2
        dm = o.modifiers.new(f'd{sc}', 'DISPLACE'); dm.texture = tx; dm.strength = amp; dm.texture_coords = 'LOCAL'; dm.vertex_group = grp
    tx = bpy.data.textures.new(f'rune{name}.facets', 'VORONOI'); tx.noise_scale = .32; tx.weight_1, tx.weight_2 = -1.0, 1.0   # F2-F1: flat chisel facets with ridges
    for grp in ('', 'rough'): dm = o.modifiers.new('facets' + grp, 'DISPLACE'); dm.texture = tx; dm.strength = .035; dm.texture_coords = 'LOCAL'; dm.vertex_group = grp
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    segs = [(tuple(Vector(a) * sw), tuple(Vector(b) * sw)) for a, b in SIGNS[sk]]
    cutter = bpy.data.objects.new(f'rune{name}.cut', bpy.data.meshes.new(f'rune{name}.cut')); bmc = bmesh.new()
    for sg in segs:                                                        # each stroke cut in short blows: its own width at each, the mouth chipped
        a_, b_ = Vector(sg[0]), Vector(sg[1]); nb = max(1, int((b_ - a_).length / .22)); nrm = Vector((-(b_ - a_).y, (b_ - a_).x)).normalized() if (b_ - a_).length > 1e-6 else Vector((1, 0))
        for j in range(nb):
            p0, p1 = a_.lerp(b_, j / nb), a_.lerp(b_, (j + 1) / nb); off = nrm * rng.normal(0, .008)
            t_ = pt.strokes('tmp', [(tuple(p0 + off), tuple(p1 + off))], fy - .35, fy + .12, rng.uniform(.13, .19), centre=(0, zc), vee=.12); bmc.from_mesh(t_.data); bpy.data.meshes.remove(t_.data)
    bmc.to_mesh(cutter.data); bmc.free(); cutter.hide_render = True; cutter.display_type = 'WIRE'; cutter.parent = o
    bo = o.modifiers.new('sign', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'; bo.object = cutter   # cut after the roughening: crisp walls in rough rock
    try: bo.use_self = True
    except AttributeError: pass
    rim = o.modifiers.new('rim', 'BEVEL'); rim.width = .01; rim.segments = 2; rim.limit_method = 'ANGLE'
    light = pt.strokes(f'rune{name}.light', segs, fy + .09, fy + .092, .02, centre=(0, zc)); light.data.materials.append(glyphm); light.parent = o   # where the V is still wider than the light: walls stay stone
    along(light.data, segs)
    hot = pt.strokes(f'rune{name}.hot.light', segs, fy + .1, fy + .102, .008, centre=(0, zc)); hot.data.materials.append(HOT[0]); hot.parent = o; along(hot.data, segs)
    return o, [light, hot, cutter]

def cells(bm0, seeds, wts):
    """The slab cut into power-diagram cells (Voronoi with a weight per seed: uneven sizes, still a clean partition):
    each cell is the slab bisected by the plane between its seed and every other, capped."""
    out = []
    for i, si in enumerate(seeds):
        bm = bm0.copy()
        for j, sj in enumerate(seeds):
            if j == i or not bm.verts: continue
            dv = sj - si; L_ = dv.length; n = dv / L_; c = (sj.length_squared - si.length_squared + wts[i] - wts[j]) / (2 * L_)
            res = bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=n * c, plane_no=n, clear_outer=True)
            cut = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
            if cut and bm.verts:
                try: bmesh.ops.edgeloop_fill(bm, edges=cut)
                except Exception: bmesh.ops.holes_fill(bm, edges=cut)
        if len(bm.verts) >= 4:                                             # sliver edges and doubled points from the many cuts break the boolean
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
            bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); out.append(bm)
        else: bm.free()
    return out

FIELD = []                              # the rock's one displacement field: chunks share it, so their breaks stay matched
def field():
    if not FIELD:
        for amp, sc in ((.16, .6), (.07, .18), (.024, .05)):            # weathered hollows, eroded facets, grain - as a vector field
            tx = bpy.data.textures.new(f'runefield{sc}', 'CLOUDS'); tx.noise_scale = sc; tx.noise_depth = 2; tx.cloud_type = 'COLOR'; FIELD.append((tx, amp))
    return FIELD

def crust(o, row, rng, mat):
    """The weathered layer of a big stone in 20-35 chunks: the full slab cut into uneven cells, the core cut out of each
    (leaving 12-25 cm of crust), remeshed and pushed by the shared field, so every break is rough and still fits its
    neighbour. The chunks keep the stone's frame (their object space is the stone's: the rune band maps through it)."""
    name = row[0]; bm0 = bmesh.new(); bm0.from_mesh(bpy.data.meshes[o['solid']]); bm0.normal_update()
    faces = [f for f in bm0.faces if f.normal.z > -.7]; area = np.array([f.calc_area() for f in faces]); area /= area.sum()
    n = int(rng.integers(24, 32)); seeds = []
    for fi in rng.choice(len(faces), n, replace=False, p=area):
        f = faces[fi]; vs = [v.co for v in f.verts]; b = rng.dirichlet(np.ones(len(vs)))
        seeds.append(sum((v * float(k) for v, k in zip(vs, b)), Vector()) - f.normal * CRUST * .5)
    wts = rng.uniform(0, .35, n) ** 2                                      # a few big slabs among the small
    inner = bpy.data.objects.new(f'rune{name}.inner.cut', o.data.copy()); inner.hide_render = True; inner.display_type = 'WIRE'; place(inner, row)
    out = []
    for k, bm in enumerate(cells(bm0, seeds, wts)):
        me = bpy.data.meshes.new(f'rune{name}.c{k}'); bm.to_mesh(me); bm.free()
        c = bpy.data.objects.new(me.name, me); place(c, row); c.data.materials.append(mat)
        bo = c.modifiers.new('core', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.solver = 'MANIFOLD'; bo.object = inner   # EXACT drops whole cells here
        rm_ = c.modifiers.new('remesh', 'REMESH'); rm_.mode = 'VOXEL'; rm_.voxel_size = .03
        for tx, amp in field():
            dm = c.modifiers.new(tx.name, 'DISPLACE'); dm.texture = tx; dm.strength = amp; dm.texture_coords = 'GLOBAL'; dm.direction = 'RGB_TO_XYZ'
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); out.append(c)
    bm0.free(); return out, inner

def band_image(o, row, rng, style, res=(512, 1024)):
    """The crust's worn rune band as a mask: a border band following the slab's edge up, over the head and down, filled
    with staves and twigs of our own, rasterised with numpy. Mapped through the stone's object space (x, z)."""
    name, x, y, h, w, d, lean, sk = row; cap, tilt = o['cap'], o['tilt']; W, H = res; img = np.zeros((H, W), np.float32)
    X0, X1, Z0, Z1 = -w / 2 - .1, w / 2 + .1, -.4, h + .1; sx, sz = W / (X1 - X0), H / (Z1 - Z0)
    def seg(a, b, r):
        ax, az, bx, bz = (a[0] - X0) * sx, (a[1] - Z0) * sz, (b[0] - X0) * sx, (b[1] - Z0) * sz; rp = r * sx
        i0, i1 = int(max(0, min(ax, bx) - rp - 2)), int(min(W, max(ax, bx) + rp + 2)); j0, j1 = int(max(0, min(az, bz) - rp - 2)), int(min(H, max(az, bz) + rp + 2))
        if i1 <= i0 or j1 <= j0: return
        X, Z = np.meshgrid(np.arange(i0, i1) + .5, np.arange(j0, j1) + .5); dx, dz = bx - ax, bz - az; L2 = dx * dx + dz * dz + 1e-9
        t = np.clip(((X - ax) * dx + (Z - az) * dz) / L2, 0, 1); dd = np.hypot(X - ax - t * dx, Z - az - t * dz)
        img[j0:j1, i0:i1] = np.maximum(img[j0:j1, i0:i1], np.clip(1.2 - dd / rp, 0, 1))
    def path(inset):                                                      # the front face's edge, inset: up the left, over the head, down the right
        hw = lambda z: w / 2 * (1 - .22 * max(z, 0) / h) - inset
        pts = [(-hw(z), z) for z in np.linspace(.25, h - cap, 10)]
        top = w / 2 * (1 - .22 * (h - cap) / h) - inset
        pts += [(top * math.cos(a), h - cap + (cap - inset) * math.sin(a) + tilt * math.cos(a) * math.sin(a)) for a in np.linspace(math.pi, 0, 15)[1:-1]]
        return pts + [(hw(z), z) for z in np.linspace(h - cap, .25, 10)]
    def runes(mid, gap=(.2, .4), start=.35):                              # runes along a path, upright to it, spaced unevenly, words split by dots
        L = [0.0] + list(np.cumsum([math.dist(a, b) for a, b in zip(mid[:-1], mid[1:])])); s_ = start
        while s_ < L[-1] - start * .7:
            k = min(int(np.searchsorted(L, s_)) - 1, len(mid) - 2); t = (s_ - L[k]) / max(L[k + 1] - L[k], 1e-6)
            p0 = Vector(mid[k]).lerp(Vector(mid[k + 1]), t); tg = (Vector(mid[k + 1]) - Vector(mid[k])).normalized(); nm = Vector((-tg.y, tg.x))
            if rng.random() < .15: seg(p0, p0 + tg * .01, .022)             # a word divider
            else:
                hgt = rng.uniform(.06, .09); seg(p0 - nm * hgt, p0 + nm * hgt, .014)   # the stave
                kind = rng.integers(0, 4)
                for _ in range(int(rng.integers(1, 4))):
                    a = p0 + nm * rng.uniform(-hgt, hgt) * .8; sd = rng.choice([-1, 1])
                    if kind == 0: seg(a, a + nm * .05 + tg * sd * .06, .012)       # a twig up
                    elif kind == 1: seg(a, a - nm * .05 + tg * sd * .06, .012)     # a twig down
                    elif kind == 2: seg(a - tg * .05, a + tg * .05, .012)          # a bar across
                    else: seg(a, a + nm * .04 + tg * .05, .012); seg(a, a + nm * .04 - tg * .05, .012)   # a fork
            s_ += rng.uniform(*gap)
    if style == 'band':                                                    # a framed band up the edge, over the head, down
        for inset in (.12, .36):
            p_ = path(inset)
            for a, b in zip(p_[:-1], p_[1:]): seg(a, b, .018)
        runes(path(.24))
    elif style == 'single':                                                # one border, the runes inside it
        p_ = path(.12)
        for a, b in zip(p_[:-1], p_[1:]): seg(a, b, .02)
        runes(path(.26), (.24, .45))
    else:                                                                  # short rows at odd heights, no frame
        for z in sorted(rng.uniform(.5, h - cap - .2, int(rng.integers(3, 6)))):
            hw = w / 2 * (1 - .22 * z / h) - min(.25, w * .15); x0 = rng.uniform(-hw, -hw * .3); x1 = rng.uniform(hw * .2, hw)
            runes([(x, z) for x in np.linspace(x0, x1, 6)], (.18, .3), start=.1)
    im = bpy.data.images.new(f'runeband{name}', W, H); px = np.ones((H, W, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = img
    im.pixels.foreach_set(px.ravel()); im.pack(); return im, (X0, X1, Z0, Z1)

def crust_material(gran, o, row, rng, style):
    """The crust's skin: the portal's ten-thousand-winters granite (lichen, moss, streaks, snow), with this stone's rune
    band cut shallow and worn (dark, bumped) and 'crawl' running a blue light up it, foot to head."""
    m = pt.stone_material(gran, lichen=.4, lichen_rgb=(.2, .22, .21), rust=.3, moss_top=.5); m.name = f'runecrust{row[0]}'; nt = m.node_tree; L = nt.links.new; N = ak.node; M = pt._math(nt)   # stage 7: grey granite, not tan (the portal's lichen and moss to 2.4 m covered the stones)
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); im, (X0, X1, Z0, Z1) = band_image(o, row, rng, style)
    tc = N(nt, 'ShaderNodeTexCoord'); sp = N(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
    cb = N(nt, 'ShaderNodeCombineXYZ'); L(M('DIVIDE', M('SUBTRACT', sp.outputs['X'], X0), X1 - X0), cb.inputs['X']); L(M('DIVIDE', M('SUBTRACT', sp.outputs['Z'], Z0), Z1 - Z0), cb.inputs['Y'])
    tx = N(nt, 'ShaderNodeTexImage'); tx.image = im; tx.extension = 'CLIP'; L(cb.outputs[0], tx.inputs['Vector'])
    nv = N(nt, 'ShaderNodeVectorTransform', vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT'); gm = N(nt, 'ShaderNodeNewGeometry'); L(gm.outputs['Normal'], nv.inputs[0])
    ns = N(nt, 'ShaderNodeSeparateXYZ'); L(nv.outputs[0], ns.inputs[0]); front = M('LESS_THAN', ns.outputs['Y'], -.55)
    mask = M('MULTIPLY', tx.outputs['Color'], front)
    base = p.inputs['Base Color'].links[0].from_socket; mx = N(nt, 'ShaderNodeMix', data_type='RGBA'); i = [k for k in mx.inputs if k.type == 'RGBA']
    L(M('MULTIPLY', mask, .35), mx.inputs['Factor']); L(base, i[0]); i[1].default_value = (.04, .045, .055, 1);   # the worn band a shade down, not soot: the small stones are mostly band and read pitch black
    L([k for k in mx.outputs if k.type == 'RGBA'][0], p.inputs['Base Color'])
    bp = N(nt, 'ShaderNodeBump', Strength=.7, Distance=.012, invert=True); L(mask, bp.inputs['Height'])
    if p.inputs['Normal'].links: L(p.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
    L(bp.outputs['Normal'], p.inputs['Normal'])
    cr = N(nt, 'ShaderNodeValue'); cr.name = cr.label = 'crawl'                # 0 dark .. 1 lit to the head
    zq = M('DIVIDE', M('FLOOR', M('MULTIPLY', sp.outputs['Z'], 3.0)), 3.0)  # rune by rune (a third of a metre at a time), not a smooth wipe
    up = M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', M('MULTIPLY', cr.outputs[0], row[3] + 1.0), zq), 6.0), 0.0), 1.0)
    p.inputs['Emission Color'].default_value = (.08, .3, 1.0, 1); L(M('MULTIPLY', M('MULTIPLY', mask, up), 2.5), p.inputs['Emission Strength'])
    return m

def build(seed):
    rng = np.random.default_rng(seed); objs = []; stones = []
    cm = core_material(); glyphm = sign_light(); HOT[0] = sign_light(hot=True)
    gran = masonry.granite_material('runegranite', dark=(.11, .12, .14), light=(.21, .225, .255), speckle=.25)   # stage 7: albedo ~.2
    for row in BIG:
        o, extras = core(row, rng, cm, glyphm); crm = crust_material(gran, o, row, rng, ('band', 'rows', 'single', 'rows')[len(stones)]); chunks, inner = crust(o, row, rng, crm)
        objs += [o] + extras + chunks + [inner]
        stones.append(dict(core=o, lights=[x for x in extras if x.name.endswith('.light')], row=row, chunks=chunks, mat=crm))
    small = []
    for k, (x, y, h, w, d) in enumerate(SMALL):                           # the small stones: whole, their crust stays; only their band wakes
        row = (f'small{k}', x, y, h, w, d, rng.normal(0, .04), None); cap, tilt = head(row, rng)
        bm = slab(h, w, d, rng, cap, tilt, (2, 4)); me = bpy.data.meshes.new(f'rune{row[0]}'); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(me.name, me); place(o, row); o['cap'], o['tilt'] = cap, tilt
        rm_ = o.modifiers.new('remesh', 'REMESH'); rm_.mode = 'VOXEL'; rm_.voxel_size = .03
        for tx, amp in field():
            dm = o.modifiers.new(tx.name, 'DISPLACE'); dm.texture = tx; dm.strength = amp * .7; dm.texture_coords = 'GLOBAL'; dm.direction = 'RGB_TO_XYZ'
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); mt = crust_material(gran, o, row, rng, 'rows'); o.data.materials.append(mt)
        objs.append(o); small.append(dict(obj=o, mat=mt, row=row))
    lines = ground_lines(stones, rng); objs += lines
    for s_ in stones: s_['small'], s_['lines'] = small, lines
    return objs, stones

def ground_lines(stones, rng):
    """The power line: a thin ribbon of light lying in the snow from each big stone's foot to the next, wavering a
    little; 'along' runs 0..1 down each, and the object's colour R is how far the light has run (keyed per line)."""
    m = bpy.data.materials.new('linelight'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N = ak.node; M = pt._math(nt)
    out = N(nt, 'ShaderNodeOutputMaterial'); em = N(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (.08, .3, 1.0, 1)
    at = N(nt, 'ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name='along'); oi = N(nt, 'ShaderNodeObjectInfo'); sp = N(nt, 'ShaderNodeSeparateColor'); L(oi.outputs['Color'], sp.inputs[0])
    behind = M('SUBTRACT', sp.outputs[0], at.outputs['Fac']); tip = M('MULTIPLY', M('GREATER_THAN', behind, 0.0), M('SUBTRACT', 1.0, M('MINIMUM', M('DIVIDE', behind, .12), 1.0)))
    L(M('ADD', M('MULTIPLY', M('GREATER_THAN', behind, 0.0), 1.4), M('MULTIPLY', tip, 10.0)), em.inputs['Strength']); L(em.outputs[0], out.inputs['Surface'])
    hm = bpy.data.materials.new('linehalo'); hm.use_nodes = True; nt = hm.node_tree; nt.nodes.clear(); L = nt.links.new; M = pt._math(nt)   # the halo in the snow round the crack
    out = N(nt, 'ShaderNodeOutputMaterial'); em = N(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (.15, .4, 1.0, 1); tr = N(nt, 'ShaderNodeBsdfTransparent'); ad = N(nt, 'ShaderNodeAddShader')
    at = N(nt, 'ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name='along'); ac = N(nt, 'ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name='across')
    oi = N(nt, 'ShaderNodeObjectInfo'); sp = N(nt, 'ShaderNodeSeparateColor'); L(oi.outputs['Color'], sp.inputs[0])
    fall = M('POWER', M('SUBTRACT', 1.0, M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', ac.outputs['Fac'], 2.0), 1.0))), 2.5)
    L(M('MULTIPLY', M('MULTIPLY', fall, M('GREATER_THAN', M('SUBTRACT', sp.outputs[0], at.outputs['Fac']), 0.0)), .5), em.inputs['Strength'])
    L(tr.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs['Surface'])
    out_ = []
    for a, b in zip(stones[:-1], stones[1:]):
        pa = Vector((a['row'][1], a['row'][2] - a['row'][5] / 2 - .7)); pb = Vector((b['row'][1], b['row'][2] - b['row'][5] / 2 - .7))
        pts = [pa]
        while (pb - pts[-1]).length > .4:                                  # a jagged crack: short straight runs, kinked, drawn on towards the next stone
            d_ = (pb - pts[-1]).normalized(); an = rng.normal(0, .5); pts.append(pts[-1] + Vector((d_.x * math.cos(an) - d_.y * math.sin(an), d_.x * math.sin(an) + d_.y * math.cos(an))) * rng.uniform(.15, .35))
        pts.append(pb); cum = np.concatenate([[0], np.cumsum([(q1 - q0).length for q0, q1 in zip(pts[:-1], pts[1:])])]); cum /= cum[-1]
        strands = [(pts, list(cum), [.006 + .012 * rng.random() for _ in pts], .025)]
        for k in rng.choice(np.arange(2, len(pts) - 2), min(6, len(pts) - 4), replace=False):   # hairline branches off it
            d_ = (pts[k + 1] - pts[k]).normalized(); an = rng.choice([-1, 1]) * rng.uniform(.6, 1.2); q = pts[k]; br = [q]
            for j in range(int(rng.integers(2, 5))):
                an += rng.normal(0, .3); q = q + Vector((d_.x * math.cos(an) - d_.y * math.sin(an), d_.x * math.sin(an) + d_.y * math.cos(an))) * rng.uniform(.1, .2); br.append(q)
            strands.append((br, [cum[k] + .012 * j for j in range(len(br))], [.005 * (1 - j / len(br)) + .002 for j in range(len(br))], .024))
        halo = [(q, cum[k], .45) for k, q in enumerate(pts)]
        vs, fs, al, ac, mi = [], [], [], [], []
        for (ps, als, ws, z) in strands + [([q for q, _, _ in halo], [c_ for _, c_, _ in halo], [w_ for _, _, w_ in halo], .012)]:
            b0 = len(vs)
            for k, q in enumerate(ps):
                tg = (ps[min(k + 1, len(ps) - 1)] - ps[max(k - 1, 0)]).normalized(); sd = Vector((-tg.y, tg.x)) * ws[k]
                vs += [(*(q - sd), z), (*(q + sd), z)]; al += [als[k]] * 2; ac += [0.0, 1.0]
                if k: fs.append((b0 + 2 * k - 2, b0 + 2 * k - 1, b0 + 2 * k + 1, b0 + 2 * k)); mi.append(1 if z < .02 else 0)
        me = bpy.data.meshes.new(f'runeline{len(out_)}'); me.from_pydata(vs, [], fs); me.materials.append(m); me.materials.append(hm)
        me.polygons.foreach_set('material_index', np.array(mi, np.int32))
        for nm_, vals in (('along', al), ('across', ac)): at_ = me.attributes.new(nm_, 'FLOAT', 'POINT'); at_.data.foreach_set('value', np.array(vals, np.float32))
        n_ = len(pts) - 1; lo = bpy.data.objects.new(me.name, me); lo['pts'] = [(pts[int(n_ * t)].x, pts[int(n_ * t)].y) for t in (.25, .5, .75)]; out_.append(lo)   # where the glow under the snow sits
    return out_

G = 9.81 / 576.0                        # gravity, metres per frame squared at 24 fps

def snow_puff_material():
    """A puff of snow dust kicked up where a chunk lands: a soft round card, lit like snow; its object colour's alpha
    fades it out."""
    m = bpy.data.materials.new('runepuff'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N = ak.node; M = pt._math(nt)
    out = N(nt, 'ShaderNodeOutputMaterial'); tc = N(nt, 'ShaderNodeTexCoord'); s_ = N(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], s_.inputs[0])
    dx, dz = M('SUBTRACT', s_.outputs['X'], .5), M('SUBTRACT', s_.outputs['Z'], .5); r = M('MULTIPLY', M('SQRT', M('ADD', M('MULTIPLY', dx, dx), M('MULTIPLY', dz, dz))), 2.0)
    nz = N(nt, 'ShaderNodeTexNoise', Scale=9.0, Detail=8.0, Roughness=.75); L(tc.outputs['Object'], nz.inputs['Vector']); oi = N(nt, 'ShaderNodeObjectInfo')   # grainy, not cotton
    a = M('MULTIPLY', M('MULTIPLY', M('MAXIMUM', M('SUBTRACT', 1.0, r), 0.0), M('MULTIPLY', nz.outputs['Fac'], 1.6)), oi.outputs['Alpha'], clamp=True)
    df = N(nt, 'ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (.85, .88, .93, 1); tr = N(nt, 'ShaderNodeBsdfTransparent')
    mx = N(nt, 'ShaderNodeMixShader'); L(a, mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(df.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface'])
    return m

def key_color(o, pts, ch=0):
    """Key one channel of an object's colour (Object Info reads it in the materials)."""
    for f, v in pts:
        c = list(o.color); c[ch] = v; o.color = c; o.keyframe_insert('color', frame=f)

def sleep_keys(objs, awake):
    """A placed row without its own animation (place.py): the power lines dark at frame 0 (frame 900 of the film sees
    the stones asleep) and fully run at frame `awake` (the station's stills)."""
    n = 0
    for o in objs:
        if o.name.startswith('runeline'): key_color(o, ((0, 0.0), (awake, 1.0)), 0); n += 1
    return n

def animate(stones, rng):
    """The stones wake one after another (t0 = 6 + 36 i): the band's runes crawl with light (t0..t0+8), blue leaks from
    the cracks (t0+3..t0+10), the chunks loosen out of sync and fall - ballistic, tumbling outwards, one bounce, a puff
    of snow - (from t0+8), the sign draws itself (t0+22..t0+36), the line runs on to the next stone (t0+30..t0+38)."""
    global END
    sc = bpy.context.scene; puffm = snow_puff_material(); Z = Vector((0, 0, 1)); last = 0
    for i, s in enumerate(stones):
        t0 = 6 + 36 * i; o = s['core']; s['t0'] = t0; mw = o.matrix_world; inv = mw.inverted(); s['lean_to'] = Vector((rng.choice([-1, 1]), -.5, 0)).normalized()
        bb = [Vector(c_) for c_ in o.bound_box]; blo = Vector([min(v[k] for v in bb) for k in range(3)]); bhi = Vector([max(v[k] for v in bb) for k in range(3)])
        inside = lambda p: all(blo[k] - .05 < (inv @ p)[k] < bhi[k] + .05 for k in range(3))
        pt.key_value(s['mat'].node_tree.nodes['crawl'].outputs[0], ((0, 0), (t0, 0), (t0 + 8, 1.0), (t0 + 16, 1.0), (t0 + 32, 0)))   # the fallen chunks go dark again
        key_color(o, ((0, 0), (t0 + 3, 0), (t0 + 9, 1.0), (t0 + 11, .7), (t0 + 15, 0)), 1)   # the leak through the cracks, out before the core is bare
        for c in s['chunks']:
            vs = [c.matrix_world @ v.co for v in c.data.vertices]; cen = sum(vs, Vector()) / len(vs)
            if cen.z < .3 or min(v.z for v in vs) < -.1: continue           # the foot, and what the snow holds, stay
            loc = mw.inverted() @ cen                                      # in the stone's frame: which face it sits on
            if min((inv @ v).y for v in vs[::20]) > 0 and rng.random() < .25: continue   # a few wholly on the back hang on (a cell can wrap round to the front)
            c['loose'] = 1
            out = Vector((loc.x * .6, loc.y * 1.6, 0))
            if out.length < .2: out = Vector((0, -1 if loc.y < 0 else 1, 0))
            n = (mw.to_3x3() @ out).normalized(); n.z = 0; n.normalize(); nb = (n + s['lean_to'] * .8).normalized(); n = nb if nb.dot(n) > .4 else n   # most of it falls one way, never back across its stone
            e = bpy.data.objects.new(c.name + '.pivot', None); e.location = cen; e.rotation_mode = 'QUATERNION'; sc.collection.objects.link(e)
            c.parent = e; c.matrix_parent_inverse = Matrix.Translation(-cen)
            sample = [v - cen for v in vs[::max(1, len(vs) // 80)]]
            tl = t0 + 7 + (1 - min(loc.z / s['row'][3], 1.0)) * 9 + rng.uniform(0, 4); tf = tl + 2 + rng.uniform(0, 3)   # the top lets go first
            ax = Z.cross(n).normalized(); w = rng.uniform(.02, .06); push = rng.uniform(.015, .04)
            def key(f, p, q): e.location = p; e.rotation_quaternion = q; e.keyframe_insert('location', frame=f); e.keyframe_insert('rotation_quaternion', frame=f)
            key(0, cen, Quaternion()); key(int(tl), cen, Quaternion())
            for f in range(int(tl) + 1, int(tf) + 1):                       # loosening: out a few cm, trembling
                u = (f - tl) / (tf - tl); key(f, cen + n * push * u + Vector(rng.normal(0, .006, 3)), Quaternion(ax, .02 * u))
            p_ = cen + n * push; q = Quaternion(ax, .02); v = n * rng.uniform(.018, .035) + Vector((0, 0, rng.uniform(-.005, .008))); bounced = False   # sliding off, not thrown
            if rng.random() < .1: v = n * rng.uniform(.05, .075) + Vector((0, 0, .02)); w *= 1.6                  # a few flung a metre or two
            sink = rng.uniform(.06, .15)                                   # how deep it beds into the snow (the check allows 25 cm)
            for f in range(int(tf) + 1, int(tf) + 70):
                v.z -= G; p_ = p_ + v; q = Quaternion(ax, w) @ q
                low = min((q @ x).z for x in sample) + p_.z
                if low < -sink:                                            # into the snow
                    p_.z += -sink - low
                    if not bounced and v.z < -.06:
                        bounced = True; v = Vector((v.x * .45, v.y * .45, -v.z * .22)); w *= .35
                        if len(vs) > 2500:
                            pf = bpy.data.objects.new(c.name + '.puff', bpy.data.meshes.new(c.name + '.puff')); pf.data.from_pydata([(-.5, 0, 0), (.5, 0, 0), (.5, 0, 1), (-.5, 0, 1)], [], [(0, 1, 2, 3)])
                            pf.data.materials.append(puffm); pf.location = (p_.x, p_.y - .3, -.05); sc.collection.objects.link(pf)
                            for ff, sz, al, up_ in ((f - 1, .01, 0.0, 0), (f, .3, .55, 0), (f + 4, .75, .4, .15), (f + 12, 1.05, 0.0, .4)):   # up and gone in half a second
                                pf.scale = (sz, sz, sz * .7); pf.location.z = -.05 + up_; pf.keyframe_insert('scale', frame=ff); pf.keyframe_insert('location', frame=ff); key_color(pf, ((ff, al),), 3)
                    else:                                                  # at rest: a shell of crust tips over onto its face, clear of the foot
                        key(f, p_, q); nw = q @ n; up = Z if nw.z >= 0 else -Z; qf = nw.rotation_difference(up) @ q
                        sink_f = min(sink, .05); p0_ = p_.copy()
                        for k_ in range(1, 9):
                            u = k_ / 8; u = u * u * (3 - 2 * u); qq = q.slerp(qf, u); pp = p0_ + n * .25 * u
                            pp.z = -sink_f - min((qq @ x).z for x in sample); f += 1; key(f, pp, qq)
                        p_, q = pp, qq
                        for _ in range(25):
                            if not inside(p_ - n * .2): break              # a hand's width of snow between it and the stone
                            f += 1; p_ = p_ + n * .04; key(f, p_, q)
                        last = max(last, f); break
                key(f, p_, q)
        for l in s['lights']: key_color(l, ((0, 0), (t0 + 22, 0), (t0 + 36, 1.05)), 0)
        Lp = bpy.data.lights.new(f'pool{i}', 'POINT'); Lp.color = (.2, .45, 1.0); Lp.shadow_soft_size = .8
        lp = bpy.data.objects.new(Lp.name, Lp); lp.location = mw @ Vector((0, -s['row'][5] / 2 - 1.7, .5)); sc.collection.objects.link(lp)
        for f, v_ in ((0, 0), (t0 + 22, 0), (t0 + 36, 110)): Lp.energy = v_; Lp.keyframe_insert('energy', frame=f)
        if i < len(s['lines']):
            ln = s['lines'][i]; key_color(ln, ((0, 0), (t0 + 30, 0), (t0 + 38, 1.1)), 0)
            for k, (qx, qy) in enumerate(ln['pts']):                       # the glow under the snow, waking as the pulse passes
                Lg = bpy.data.lights.new(f'{ln.name}.g{k}', 'POINT'); Lg.color = (.2, .45, 1.0); Lg.shadow_soft_size = .4
                lg = bpy.data.objects.new(Lg.name, Lg); lg.location = (qx, qy, .12); sc.collection.objects.link(lg); tp = t0 + 30 + 8 * (k + 1) / 4
                for f, v_ in ((0, 0), (int(tp) - 1, 0), (int(tp) + 1, 40), (int(tp) + 10, 12)): Lg.energy = v_; Lg.keyframe_insert('energy', frame=f)
            for sm in s['small']:                                          # a small stone wakes as the line passes it
                xa, xb = s['row'][1], stones[i + 1]['row'][1]; x = sm['row'][1]
                if min(xa, xb) <= x < max(xa, xb): tp = t0 + 30 + 8 * (x - xa) / (xb - xa); pt.key_value(sm['mat'].node_tree.nodes['crawl'].outputs[0], ((0, 0), (int(tp), 0), (int(tp) + 10, 1.0)))
    for sm in stones[0]['small']:                                          # the ones beyond the ends wake with their nearest stone
        if not sm['mat'].node_tree.nodes['crawl'].outputs[0].default_value and not (sm['mat'].node_tree.animation_data and sm['mat'].node_tree.animation_data.action):
            t = stones[0]['t0'] + 6 if sm['row'][1] < stones[0]['row'][1] else stones[-1]['t0'] + 30
            pt.key_value(sm['mat'].node_tree.nodes['crawl'].outputs[0], ((0, 0), (t, 0), (t + 10, 1.0)))
    END = max(last, stones[-1]['t0'] + 36) + 18; sc.frame_start, sc.frame_end = 0, END; sc.render.fps = 24
    KEY.update(first=stones[0]['t0'], last=stones[-1]['t0'])
    sun = bpy.data.lights.get('sun'); bgs = sc.world.node_tree.nodes['Background'].inputs['Strength'] if sc.world else None   # the day dims as the stones wake
    e0 = sun.energy if sun else 0; b0 = bgs.default_value if bgs else 0   # dim from what the light is (the stage 7 rig's sun is 9.2, the old stage's 3)
    for f, k_ in ((0, 1.0), (stones[0]['t0'] + 10, 1.0), (stones[1]['t0'] + 20, .7), (END, .62)):
        if sun: sun.energy = e0 * k_; sun.keyframe_insert('energy', frame=f)
        if bgs: bgs.default_value = b0 * k_; bgs.keyframe_insert('default_value', frame=f)
    print('RUNES end', END, flush=True)

def check_fall(stones, bad):
    """After animate(): every loose chunk leaves its core and never goes back in; nothing sinks under the snow."""
    sc = bpy.context.scene
    for s in stones:
        o = s['core']; bb = [Vector(c) for c in o.bound_box]; lo = Vector([min(v[i] for v in bb) for i in range(3)]); hi = Vector([max(v[i] for v in bb) for i in range(3)]); inv = o.matrix_world.inverted()   # the core's own box
        loose = [c for c in s['chunks'] if c.get('loose')]; inv0 = o.matrix_world.inverted()
        for c in s['chunks']:                                              # every chunk over the sign's face falls: the sign is bared
            cl = inv0 @ (sum((c.matrix_world @ v.co for v in list(c.data.vertices)[::50]), Vector()) / len(list(c.data.vertices)[::50]))
            if c.parent is None and cl.y < -s['row'][5] / 4 and cl.z > .8: bad.append(f"{c.name}: stays on the sign's face")
        state = {c.name: [False, False] for c in loose}                       # left the core, came back
        for f in range(0, END + 1, 4):
            sc.frame_set(f)
            for c in loose:
                p = inv @ (c.matrix_world.translation if c.parent is None else c.parent.matrix_world.translation)
                inside = all(lo[i] + .05 < p[i] < hi[i] - .05 for i in range(3)); st = state[c.name]   # 5 cm in: a centre on the box's skin is not inside
                if not inside: st[0] = True
                elif st[0]: st[1] = True
                vs = c.data.vertices; low = min((c.matrix_world @ vs[i].co).z for i in range(0, len(vs), max(1, len(vs) // 60)))
                if low < -.25: bad.append(f"{c.name}: sinks to {low:.2f} at frame {f}"); break
        for n_, (left, back) in state.items():
            if not left: bad.append(f"{n_}: never leaves its core")
            if back: bad.append(f"{n_}: falls back into its core")

def check(objs, stones):
    """The guards of the plan's Review Focus; each failure is printed by name."""
    dg = bpy.context.evaluated_depsgraph_get(); bad = []
    for s in stones:                                                       # every sign really cut: the boolean adds faces
        o = s['core']; n1 = len(o.evaluated_get(dg).data.polygons); bo = o.modifiers.get('sign')
        if bo is None: bad.append(f"{o.name}: no sign cut"); continue
        bo.show_viewport = False; dg.update(); n0 = len(o.evaluated_get(dg).data.polygons); bo.show_viewport = True; dg.update()
        if n1 - n0 <= 50: bad.append(f"{o.name}: sign cut added only {n1 - n0} faces")
    def vol(o):
        bm = bmesh.new(); bm.from_mesh(o.evaluated_get(dg).to_mesh()); v = bm.calc_volume(signed=False); bm.free(); o.evaluated_get(dg).to_mesh_clear(); return v
    for s in stones:                                                       # the crust whole: 20-35 chunks filling the layer between slab and core
        n = len(s['chunks'])
        if not 20 <= n <= 35: bad.append(f"{s['core'].name}: {n} chunks"); continue
        bm = bmesh.new(); bm.from_mesh(bpy.data.meshes[s['core']['solid']]); vb = bm.calc_volume(); vc = s['core']['inner_vol']; bm.free()
        cover = sum(vol(c) for c in s['chunks']) / (vb - vc)
        if not .93 <= cover <= 1.12: bad.append(f"{s['core'].name}: chunks fill {cover:.2f} of the crust")
    return bad

def report(bad):
    print('RUNES OK' if not bad else 'RUNES FAIL\n  ' + '\n  '.join(bad[:20]), flush=True)
    if bad: sys.exit(1)

VIEW = ('front', (0, -20, 2.4), (0, 0, 2.2), 32)
CLOSE = [('lep', (4.2, -6.2, 2.0), (2.6, 0, 2.4), 30), ('agents', (-6.4, -6.4, 2.2), (-7.6, .9, 2.4), 30)]

if MODE in ('sheet', 'one', 'anim', 'close', 'strip', 'check'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    seed = int(ARGS[2] if MODE == 'one' and len(ARGS) > 2 else ARGS[1] if len(ARGS) > 1 and MODE != 'one' else 1)
    if MODE == 'check':
        objs, stones = build(seed); ak.link(sc, objs); bad = check(objs, stones); pt.bake(objs, ('rune',))
        animate(stones, np.random.default_rng(seed + 7))
        t = time.time(); sc.frame_set(60); print('RUNES frame set', round(time.time() - t, 2), 's', flush=True)
        check_fall(stones, bad); report(bad)
    else:
        gr, cam = ak.stage(sc, flat=40, sun_az=115.0, sun_el=14.0, sun_energy=3.0, fog=.008)
        objs, stones = build(seed)
        objs += ak.trees_around(seed, 22, 90, 80, avoid=[(0, -18, 9)])
        ak.link(sc, objs); keep = [o for o in objs if not o.name.endswith('.cut')]; pt.bake(objs, ('rune',)); objs = keep
        animate(stones, np.random.default_rng(seed + 7))
        _, loc, tgt, lens = VIEW
        cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_start = .05
        ak.view_sun(sc, loc, tgt)
        if MODE == 'anim':
            sc.render.resolution_x, sc.render.resolution_y = 960, 432; sc.cycles.samples = int(os.environ.get('SAMPLES', 24))
            try: sc.render.image_settings.media_type = 'VIDEO'             # Blender 5: video is a media type before it is a format
            except (AttributeError, TypeError): pass
            sc.render.image_settings.file_format = 'FFMPEG'; sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'
            sc.render.filepath = os.path.join(ak.OUT, f'runes_anim_{seed}.mp4'); bpy.ops.render.render(animation=True)
        elif MODE == 'strip':
            sc.cycles.samples = 16; kit.sheet(sc, list(range(0, END + 1, 6)), lambda f: sc.frame_set(f), os.path.join(ak.OUT, f'runes_strip_{seed}.png'), cols=4, size=(480, 216))
        elif MODE == 'sheet':
            t0 = KEY['first']; MOMENTS = [0, t0 + 6, t0 + 14, t0 + 26, t0 + 40, KEY['last'] + 14, KEY['last'] + 36, END]; print('MOMENTS', MOMENTS, flush=True)
            kit.sheet(sc, MOMENTS, lambda f: sc.frame_set(f), os.path.join(ak.OUT, f'runes_sheet_{seed}.png'), cols=2, size=(960, 432))
        elif MODE == 'close':
            sc.frame_set(END); ak.shoot(sc, cam, CLOSE, os.path.join(ak.OUT, f'runes_close_{seed}.png'), cols=2, size=(960, 864))
        elif MODE == 'one':
            kit.sheet(sc, [int(ARGS[1])], lambda f: sc.frame_set(f), os.path.join(ak.OUT, f'runes_{ARGS[1]}_{seed}.png'), cols=1, size=(1920, 864))
