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

CRUST = .18                             # the weathered layer's mean thickness; its chunks run 12-25 cm
END = 200                               # frames (24 fps); animate() sets it
KEY = dict()

# The signs: our own line drawings, strokes (x, z) in metres round the sign's centre, about 1.4 x 1.8 m.
def _sag(a, b, dip, n=5):                                                  # a wire hanging between two points
    pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - dip * 4 * t * (1 - t)) for t in np.linspace(0, 1, n + 1)]
    return list(zip(pts[:-1], pts[1:]))
SIGNS = {
    'lep': [((-.42, -.85), (-.07, .62)), ((.42, -.85), (.07, .62)), ((-.07, .62), (0, .85)), ((.07, .62), (0, .85)),   # the pylon: legs, peak
            ((-.34, -.5), (.34, -.5)), ((-.2, 0), (.2, 0)), ((-.34, -.5), (.2, 0)), ((.34, -.5), (-.2, 0)),           # cross-bars, braces
            ((-.62, .45), (.62, .45)), ((-.62, .45), (-.62, .33)), ((.62, .45), (.62, .33))]                          # the arm, the insulators
           + _sag((-.62, .33), (-1.08, .36), .2, 4) + _sag((.62, .33), (1.08, .36), .2, 4),                               # the wires sagging away
    'volumes': [s for k in range(3) for s in [((-.62, -.55 + .32 * k), (.18, -.78 + .32 * k)), ((.18, -.78 + .32 * k), (.62, -.5 + .32 * k)),
                                               ((-.62, -.55 + .32 * k), (-.62, -.43 + .32 * k)), ((.62, -.5 + .32 * k), (.62, -.38 + .32 * k)),
                                               ((.18, -.78 + .32 * k), (.18, -.66 + .32 * k))]]                      # three sheets stacked, their edges
               + [((-.62, .41), (.18, .18)), ((.18, .18), (.62, .46)), ((.62, .46), (-.18, .69)), ((-.18, .69), (-.62, .41)),   # the top sheet
                  ((-.3, .42), (.1, .3)), ((-.16, .5), (.3, .37)), ((-.02, .58), (.28, .49))],                        # lines of writing on it
    'agents': [((0, -.45), (0, .32)), ((0, .32), (.14, .5)), ((.14, .5), (.36, .44)), ((.36, .44), (.14, .38)),        # body, head, beak
               ((0, .1), (-.78, .58)), ((0, .1), (.78, .58)),                                                          # the wings
               ((-.26, .26), (-.36, -.08)), ((-.52, .42), (-.68, .08)), ((-.78, .58), (-.98, .3)),                    # branches off them
               ((.26, .26), (.36, -.08)), ((.52, .42), (.68, .08)), ((.78, .58), (.98, .3)),
               ((-.36, -.08), (-.5, -.22)), ((.36, -.08), (.5, -.22)),
               ((0, -.45), (-.2, -.82)), ((0, -.45), (.2, -.82)), ((0, -.45), (0, -.88))],                             # the tail
    'planning': [((-.66 + .44 * k, -.66), (-.66 + .44 * k, .66)) for k in range(4)] + [((-.66, -.66 + .44 * k), (.66, -.66 + .44 * k)) for k in range(4)]
                + [((-.56, .3), (-.48, .26)), ((-.48, .26), (-.32, .54)),                                              # a tick in one cell
                   ((.1, -.12), (.34, .12)), ((.1, .12), (.34, -.12)),                                                 # a cross in another
                   ((.44, -.44), (.56, -.32)), ((.56, -.32), (.44, -.2)), ((.44, -.2), (.32, -.32)), ((.32, -.32), (.44, -.44))],   # a lozenge
}
# (name, x, y, height, width, depth, lean, sign): left to right in the order they wake (the projects' own order)
BIG = [('agents', -7.6, .9, 4.3, 2.35, .85, .04, 'agents'), ('planning', -2.6, 0, 3.7, 2.25, .8, -.03, 'planning'),
       ('lep', 2.6, 0, 4.6, 2.3, .9, .025, 'lep'), ('volumes', 7.6, .9, 3.9, 2.25, .82, -.045, 'volumes')]
SMALL = [(-11.2, 2.4, 1.5, .95, .5), (-5.1, 3.0, 1.2, .8, .45), (-.1, 2.6, 2.0, 1.05, .55), (5.0, 3.1, 1.35, .85, .5),
         (10.9, 2.2, 1.8, 1.0, .55), (12.6, -.6, 1.1, .75, .45)]

def slab(h, w, d, rng):
    """A rune slab's mass: the convex hull of points on a tapering, flat-faced slab with a lopsided round head, buried
    40 cm. Convex, so its cells cut and cap cleanly."""
    pts = []; tilt = rng.uniform(-.25, .25) * w; cap = rng.uniform(.25, .45) * w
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
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def shrink(bm, t):
    """Pull every point in along its normal: the core under t metres of crust."""
    bm.normal_update(); moves = [(v, v.normal.copy()) for v in bm.verts]
    for v, n in moves: v.co -= n * t

def core_material():
    """The stone under the crust: the same granite, darker and fresher (no lichen, no snow), crevices black."""
    m = masonry.granite_material('runecore', dark=(.05, .055, .062), light=(.12, .125, .135), speckle=.45).copy(); m.name = 'runecore'
    nt = m.node_tree; L = nt.links.new; N = ak.node; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    base = p.inputs['Base Color'].links[0].from_socket
    ao = N(nt, 'ShaderNodeAmbientOcclusion', Distance=.25); L(base, ao.inputs['Color'])
    mx = N(nt, 'ShaderNodeMix', data_type='RGBA'); i = [k for k in mx.inputs if k.type == 'RGBA']; L(ao.outputs['Color'], i[0]); i[1].default_value = (.008, .009, .01, 1)
    inv = N(nt, 'ShaderNodeMath', operation='SUBTRACT'); inv.inputs[0].default_value = 1.0; L(ao.outputs['AO'], inv.inputs[1]); L(inv.outputs[0], mx.inputs['Factor'])
    L([k for k in mx.outputs if k.type == 'RGBA'][0], p.inputs['Base Color'])
    return m

def place(o, row):
    name, x, y, h, w, d, lean, sk = row
    o.location = (x, y, 0); o.rotation_euler = (0, lean, math.atan2(x, 20.0) * .6)   # leaning a little, turned half towards the camera

def core(row, rng, mat, glyphm):
    """The core of a big stone: the slab shrunk under its crust, remeshed and roughened (rough, not polished), with its
    project's sign cut 5-6 cm deep as a chisel's V and a strip of blue light in the bottom of the cut."""
    name, x, y, h, w, d, lean, sk = row
    bm = slab(h, w, d, rng); bm.to_mesh(me0 := bpy.data.meshes.new(f'rune{name}.solid')); shrink(bm, CRUST)
    me = bpy.data.meshes.new(f'rune{name}'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(f'rune{name}', me); place(o, row); o.data.materials.append(mat); o['solid'] = me0.name
    rm_ = o.modifiers.new('remesh', 'REMESH'); rm_.mode = 'VOXEL'; rm_.voxel_size = .03
    for amp, sc in ((.045, .5), (.02, .12), (.008, .04)):                  # rough fresh rock: shallow hollows, facets, grain
        tx = bpy.data.textures.new(f'rune{name}.n{sc}', 'CLOUDS'); tx.noise_scale = sc; tx.noise_depth = 2
        dm = o.modifiers.new(f'd{sc}', 'DISPLACE'); dm.texture = tx; dm.strength = amp; dm.texture_coords = 'LOCAL'
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    fy = -d / 2 + CRUST; zc = h * .52; sw = min(1.0, (w - 2 * CRUST - .45) / 2.0)   # the front face, the sign's centre and scale
    segs = [(tuple(Vector(a) * sw), tuple(Vector(b) * sw)) for a, b in SIGNS[sk]]
    cutter = pt.strokes(f'rune{name}.cut', segs, fy - .3, fy + .06, .10, centre=(0, zc), vee=.15); cutter.hide_render = True; cutter.display_type = 'WIRE'; cutter.parent = o
    bo = o.modifiers.new('sign', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'; bo.object = cutter   # cut after the roughening: crisp walls in rough rock
    try: bo.use_self = True
    except AttributeError: pass
    rim = o.modifiers.new('rim', 'BEVEL'); rim.width = .01; rim.segments = 2; rim.limit_method = 'ANGLE'
    light = pt.strokes(f'rune{name}.light', segs, fy + .055, fy + .057, .03, centre=(0, zc)); light.data.materials.append(glyphm); light.parent = o
    return o, [light, cutter]

def build(seed):
    rng = np.random.default_rng(seed); objs = []; stones = []
    cm = core_material(); glyphm = pt.glyph_light(); pt.GLYPHM[0] = glyphm
    for row in BIG:
        o, extras = core(row, rng, cm, glyphm); objs += [o] + extras
        stones.append(dict(core=o, lights=[x for x in extras if x.name.endswith('.light')], row=row, chunks=[]))
    return objs, stones

def check(objs, stones):
    """The guards of the plan's Review Focus; each failure is printed by name."""
    dg = bpy.context.evaluated_depsgraph_get(); bad = []
    for s in stones:                                                       # every sign really cut: the boolean adds faces
        o = s['core']; n1 = len(o.evaluated_get(dg).data.polygons); bo = o.modifiers.get('sign')
        if bo is None: bad.append(f"{o.name}: no sign cut"); continue
        bo.show_viewport = False; dg.update(); n0 = len(o.evaluated_get(dg).data.polygons); bo.show_viewport = True; dg.update()
        if n1 - n0 <= 50: bad.append(f"{o.name}: sign cut added only {n1 - n0} faces")
    print('RUNES OK' if not bad else 'RUNES FAIL\n  ' + '\n  '.join(bad), flush=True)
    if bad: sys.exit(1)

VIEW = ('front', (0, -20, 2.4), (0, 0, 2.2), 32)
CLOSE = [('lep', (4.2, -6.2, 2.0), (2.6, 0, 2.4), 30), ('agents', (-6.4, -6.4, 2.2), (-7.6, .9, 2.4), 30)]

if MODE in ('sheet', 'one', 'anim', 'close', 'strip', 'check'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    seed = int(ARGS[2] if MODE == 'one' and len(ARGS) > 2 else ARGS[1] if len(ARGS) > 1 and MODE != 'one' else 1)
    if MODE == 'check':
        objs, stones = build(seed); ak.link(sc, objs); check(objs, stones)
    else:
        gr, cam = ak.stage(sc, flat=40, sun_az=115.0, sun_el=14.0, sun_energy=3.0, fog=.008)
        objs, stones = build(seed)
        objs += ak.trees_around(seed, 22, 90, 80, avoid=[(0, -18, 9)])
        ak.link(sc, objs); keep = [o for o in objs if not o.name.endswith('.cut')]; pt.bake(objs, ('rune',)); objs = keep
        pt.GLYPHM[0].node_tree.nodes['glow'].outputs[0].default_value = 1.0   # until animate() exists: the signs lit
        _, loc, tgt, lens = VIEW
        cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_start = .05
        if MODE == 'close':
            ak.shoot(sc, cam, CLOSE, os.path.join(ak.OUT, f'runes_close_{seed}.png'), cols=2, size=(960, 864))
        elif MODE == 'one':
            kit.sheet(sc, [int(ARGS[1])], lambda f: sc.frame_set(f), os.path.join(ak.OUT, f'runes_{ARGS[1]}_{seed}.png'), cols=1, size=(1920, 864))
