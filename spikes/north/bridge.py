# The broken bridge (stage 6, between the tower forge and the falls): a granite viaduct of square piers and corbelled
# openings carrying the road west from the forge door over the river, 11 m up. The span by the tower has fallen into
# the river: its blocks, a lintel and an X-post lie in the shallows, the pier under it snapped off low. Over every
# standing pier the parapet rises into a socket for an X-post of two crossed timbers; braziers on pillars mark the
# west end. Our own design (BRIEF.md, Architecture; refs: the X-post bridges, never their carvings).
# Local frame: x along the bridge (the river's centre line at x = 0, the tower's west face at x = XT), the river
# flowing along y, z up from the water; in the blockout that is (RX_, TY, 0).
#
#   blender -b -P bridge.py -- sheet [seed]          # 6 views on one sheet (out/arch/bridge_sheet_<seed>.png)
#   blender -b -P bridge.py -- one <view> [seed]     # one view, 1920 x 864
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, noise
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import archkit as ak
import masonry, boulder
import vignettes as vg, viking, kit, trees
sys.argv = _argv

W, DECK = 5.2, 11.0                 # the deck's width over the parapets' outer faces; the road over the water (the forge door's sill)
X0, XT = -30.0, 12.2                # the west end, deep in the bank; the tower's west face
PIERS = (-18.0, -8.0, 2.0)         # pier centres, PW wide along the bridge at the springing, battered 5 % below it
PW, BATTER = 3.2, .05
ABUT = (-27.0, 10.4)                # the west abutment's face, the stub's face against the tower
SPRING, CORBEL, LINT, CORN = 7.2, .45, .9, 10.15   # where the corbels start stepping in, how far each of the two steps reaches, the lintels' depth, the cornice's foot
GX = np.array([-90, -40, -34.5, -29.5, -27.4, -22, -16.5, -9, 0, 5, 8, 9.8, 11.4, 13, 60])   # the gorge across the river (x from its centre)
GZ = np.array([26, 21, 11.2, 10.9, 10.0, 5.0, 0.0, -2.0, -2.6, -2.1, -.4, 2.0, 4.2, 4.6, 5.0])
GZ2 = np.array([34, 25, 17.5, 12.5, 10.0, 5.0, 0.0, -2.0, -2.6, -2.1, -.4, 2.0, 4.2, 4.6, 5.0])   # away from the road: no ledge, the slope runs on up

def ground(x, y):
    """The gorge: a ledge at road height under the west bank's rising slope, the river bed, the tower's bluff on the
    east; straight under the bridge, bending away up and down stream; rough where it is steep."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    away = kit.smoothstep(8, 30, np.abs(y))
    u = x - (2.0 * np.sin(y * .045) + 3.5 * np.vectorize(lambda b: noise.noise(Vector((b * .04, 1.7, 9.1))))(y)) * away
    ledge = 1 - kit.smoothstep(7, 20, np.abs(y))
    z = np.interp(u, GX, GZ) * ledge + np.interp(u, GX, GZ2) * (1 - ledge)
    slope = np.abs(np.interp(u, (GX[1:] + GX[:-1]) / 2, np.diff(GZ2) / np.diff(GX)))
    fb = np.vectorize(lambda a, b: noise.fractal(Vector((a * .12, b * .12, 3.3)), .5, 2.0, 4))(x, y)
    fine = np.vectorize(lambda a, b: noise.noise(Vector((a * .9, b * .9, 7.7))))(x, y)
    return z + (.12 + 1.1 * np.clip(slope, 0, 1.4)) * fb + .05 * fine

def build(seed):
    rng = np.random.default_rng(seed); objs = []; ph = rng.uniform(0, 100)
    gran = (masonry.granite_material('bridgegranite', dark=(.12, .13, .148), light=(.23, .24, .265), speckle=.25), masonry.granite_material('granitefresh', dark=(.24, .24, .25), light=(.4, .4, .41), fresh=True, speckle=.3))   # stage 7: albedo ~.2   # paler and warmer than the tower's: the refs' bridge stone
    col, info = masonry.library(np.random.default_rng(seed + 101), gran, dressed=True)   # ashlar: chamfered 2-4 cm, true faces
    ak.INST = masonry.Placer(info, np.random.default_rng(seed + 202)); ak.WEAR = .35   # dressed ashlar, sound away from the break
    B = ak.Build()
    def gone(x, z):                                                        # the fallen spans: one shear off the middle pier, the next pier snapped low, a stub left on the tower
        if abs(x - PIERS[2]) < PW / 2 + .6: return z > 1.5 + .5 * noise.noise(Vector((x * .8, ph, 2.0)))
        xb = PIERS[1] + PW / 2 + 1.3 + .2 * (z - SPRING) + .3 * noise.noise(Vector((z * .35, ph, 4.0)))
        xe = ABUT[1] - .4 + .5 * noise.noise(Vector((z * .3, ph, 6.0))) - .1 * (z - 4)
        return xb < x < xe and z > SPRING - .1                              # below the springing the gap is open anyway: the piers there stay sound
    # one set of courses for the whole bridge: the corbels, lintels and cornice sit on course lines
    hs = rng.uniform(.8, 1.0, 12); hs *= (SPRING + 3.6) / hs.sum(); crs, z = [], -3.6
    for hc in list(hs) + [.6, .6, LINT, .85]: crs.append((z, float(hc))); z += hc   # up to the cornice at CORN
    faces = [ABUT[0]] + [e for p in PIERS for e in (p - PW / 2, p + PW / 2)] + [ABUT[1]]
    opens = list(zip(faces[0::2], faces[1::2]))
    holes = []
    for (a, b) in opens:
        c, h = (a + b) / 2 - X0, (b - a) / 2
        holes += [(c, h - BATTER * (SPRING - zc - hc / 2), zc - .01, zc + hc + .01) for (zc, hc) in crs if zc < SPRING - .1]   # the piers battered 5 %
        holes += [(c, h + .8, SPRING, SPRING + .6), (c, h + .6, SPRING + .6, SPRING + 1.2), (c, h - 2 * CORBEL + .5, SPRING + 1.2, SPRING + 1.2 + LINT)]   # the corbels' courses are cut back for the corbel stones
    # the body: two skins of blocks each half the deck deep, no rubble core to show in the reveals; a projecting cornice on top
    ak.stone_wall(B, rng, (X0, 0), (XT, 0), W, -3.6, CORN, cut=lambda layer, s, z, R: gone(X0 + s, z), holes=holes,
                  skin=(1.05, 1.05), keys=('stone', 'stone', 'stone'), courses=crs, length=(1.8, 3.2), chamfer=.06)   # skins as deep as the prototypes (stretched deeper, their chamfers smear into bright bands); a dressed heart between
    for (z0, hc, T) in ((CORN, .25, W + .5), (CORN + .25, DECK - .2 - CORN - .25, W + 1.0)):   # the cornice in two steps, .25 then .5 m proud: a dark band under it in any light
        ak.stone_wall(B, rng, (X0, 0), (XT, 0), T, z0, z0 + hc, cut=lambda layer, s, z, R: gone(X0 + s, z),
                      skin=(1.05, 1.05), keys=('stone', 'stone', 'stone'), courses=[(z0, hc)], length=(1.6, 2.8), chamfer=.05)
    for (a, b) in opens:                                                   # the corbels: one stone per side per course, then the lintel: one monolith set back .12 m from the faces
        c, h = (a + b) / 2, (b - a) / 2; ll = 2 * (h - 2 * CORBEL) + 1.0
        for sd in (-1, 1):
            for k, (back, reach) in enumerate(((.8, CORBEL), (.6, 2 * CORBEL))):
                x0_ = c + sd * (h + back); x1_ = c + sd * (h - reach); zc = SPRING + .6 * k + .3
                if gone((x0_ + x1_) / 2, zc): continue
                ak.cbox(B, 'lintel', Matrix.Translation(((x0_ + x1_) / 2, 0, zc)), (abs(x1_ - x0_) - .02, W - .02, .59), .04, rng.uniform(), rng, tex=1.6, jitter=.004, chips=1, chip=(.03, .08))
        if gone(c, SPRING + 1.6): continue
        M = Matrix.Translation((c, 0, SPRING + 1.2 + LINT / 2 - .005))
        ak.cbox(B, 'lintel', M, (ll - .02, W - .24, LINT - .02), .05, rng.uniform(), rng, tex=1.6, jitter=.004, chips=1, chip=(.04, .1))
    # cutwaters up and down stream of the piers in the water: courses of blocks set diagonally, a capstone; above them a
    # pilaster strip up each pier face to the cornice, 1.4 m wide and .35 m proud
    for px in PIERS:
        ztop = 1.5 if px == PIERS[2] else CORN
        for sy in (-1, 1):
            zp = float(ground(px, sy * W / 2)) - .5
            if px != PIERS[0]:
                for (zc, hc) in crs:
                    if zc > .2: break                                      # capped half a metre over the water
                    if zc + hc > ztop + .3: continue
                    ak._block(B, 'stone', Matrix.Translation((px, sy * W / 2, zc + hc / 2)) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), 0, 2.2, 2.2, hc - .01, .15 + .2 * rng.random(), .08, rng)
                zp = next(zc for (zc, hc) in crs if zc > .2)
                if zp < ztop: ak.cbox(B, 'stone', Matrix.Translation((px, sy * W / 2, zp + .3)) @ Matrix.Rotation(math.pi / 4, 4, 'Z'), (2.35, 2.35, .6), .1, rng.uniform(), rng, tex=1.6, jitter=.01, chips=2, taper=.55)
                zp += .6
            for (zc, hc) in crs:
                if zc + hc <= zp or zc + hc / 2 > ztop: continue
                ak._block(B, 'stone', Matrix.Translation((px, sy * (W / 2 - .1), zc + hc / 2)), 0, 1.4, .9, hc - .01, .1 + .15 * rng.random(), .06, rng)
            if ztop == CORN: pier_mark(B, rng, px, sy)
        if px != PIERS[0]:                                                 # a plinth course .3 m proud round the foot, at the waterline
            wb = PW + 2 * BATTER * SPRING
            ak.cbox(B, 'lintel', Matrix.Translation((px, 0, -.15)), (wb + .6, W + .6, .6), .06, rng.uniform(), rng, tex=1.6, jitter=.006, chips=3, chip=(.04, .12))
    # the parapets on the cornice: one course-pair of blocks the full .7 deep, broken by the pilasters over the piers
    posts = [x for x in (-27.6,) + PIERS if not gone(x, DECK + 1)]
    for sg in (-1, 1):
        y = sg * (W / 2 - .35); p0, p1 = ((X0, y), (XT, y)) if sg < 0 else ((XT, y), (X0, y))
        sx = (lambda s: X0 + s) if sg < 0 else (lambda s: XT - s)
        ph_ = [((x - X0) if sg < 0 else (XT - x), .75, DECK - .3, DECK + 1.6) for x in posts]
        ak.stone_wall(B, rng, p0, p1, .7, DECK - .2, DECK + .95, cut=lambda layer, s, z, R, sx=sx: gone(sx(s), z), holes=ph_,
                      skin=(.7, 0.0), courses=[(DECK - .2, .6), (DECK + .4, .55)], length=(1.4, 2.6), chamfer=.05)
    for px in posts:                                                       # pilasters .35 m proud of the parapet, their caps, and the X-posts in them
        for sg in (-1, 1):
            yc = sg * (W / 2 - .275)
            for (z0, hc) in ((DECK - .2, .85), (DECK + .65, .85)):
                ak._block(B, 'stone', Matrix.Translation((px, yc, z0 + hc / 2)), 0, 1.4, 1.25, hc - .01, .1 + .15 * rng.random(), .06, rng)
            zc = DECK + 1.5
            ak.cbox(B, 'stone', Matrix.Translation((px, yc, zc + .11)), (1.62, 1.45, .22), .05, rng.uniform(), rng, tex=1.6, jitter=.004, chips=1, chip=(.03, .08))
            xpost(B, rng, Vector((px, yc, zc + .22)), lean=rng.normal(0, .02), turn=sg * math.pi / 4)   # half-turned: an X from the road and from the river
    # ochre-painted timber caps along the parapet tops between the pilasters, iron straps every 1.5 m
    for sg in (-1, 1):
        y = sg * (W / 2 - .35); run = []
        for x in np.arange(X0 + 1.4, XT + .01, .2):
            ok = not any(gone(x + d, DECK + .4) for d in (-1.0, 0.0, 1.0)) and all(abs(x - p) > .85 for p in posts) and x < ABUT[1] - 1.0   # only over sound parapet
            if ok: run.append(x)
            if (not ok or x + .2 > XT) and len(run) > 3:
                a, b = run[0], run[-1]
                ak.beam(B, 'paint', (a, y, DECK + 1.11), (b, y, DECK + 1.11), .55, .32, rng.uniform(), rng, c=.03, jitter=.006, chips=3)
                for xn in np.arange(a + .6, b - .3, 4.8):
                    ak.cbox(B, 'iron', Matrix.Translation((xn, y, DECK + 1.11)), (.09, .58, .345), .006, .5, rng)
            if not ok: run = []
    # the road: flagstones between the parapets with a timber sill across over every pier
    ak.flags(B, rng, X0 + .2, ABUT[1] + 1.8, -W / 2 + .7, W / 2 - .7, DECK, skip=lambda x, y: gone(x, DECK - .3) or gone(x + .3, DECK - .3))
    for px in posts[1:]:
        ak.beam(B, 'timber', (px, -W / 2 + .72, DECK - .07), (px, W / 2 - .72, DECK - .07), .38, .18, rng.uniform(), rng, c=.02, jitter=.006, chips=1)
    # at the shear two blocks hang out of the face, tipped
    for (z_, sy) in ((CORN - .4, -1), (SPRING + 1.8, 1)):
        x_ = PIERS[1] + PW / 2 + 1.3 + .2 * (z_ - SPRING) - .3                      # half on the last sound course, half out over the gap
        M = Matrix.Translation((x_, sy * 1.3, z_)) @ Matrix.Rotation(math.radians(rng.uniform(6, 14)), 4, 'Y')
        ak._block(B, 'stone', M, 0, 2.0, 2.5, .85, .8, .06, rng)
    # what fell, fanned out downstream (-y): two heaps, half a dozen great blocks, the lintel broken in two, an X-post
    # with its ochre still on it, lengths of the cap
    ak.rubble(B, 'stone', rng, (-1.0, -3.0, -2.6), 5.0, 2.9, 45, size=(.7, 1.6))
    ak.rubble(B, 'stone', rng, (6.5, -3.5, -1.6), 3.5, 2.3, 25, size=(.6, 1.4))
    for k in range(7):
        for _ in range(40):
            x, y = rng.uniform(-3.0, 9.5), rng.uniform(-10, -2)
            if ground(x, y) > -1.3: break                                  # on the shallows, where they show, half out of the water
        sz = rng.uniform(1.2, 2.0); dims = (sz * rng.uniform(1.3, 1.9), sz * rng.uniform(.8, 1.0), sz * rng.uniform(.6, .8))
        tip = lambda: rng.choice([-1, 1]) * rng.uniform(.17, .6)
        M = Matrix.Translation((x, y, float(ground(x, y)) + dims[2] * .25)) @ Matrix.Rotation(rng.uniform(0, 6.3), 4, 'Z') @ Matrix.Rotation(tip(), 4, 'X') @ Matrix.Rotation(tip(), 4, 'Y')
        ak.INST.add(M, dims, broken=rng.random() < .6); ak.cbox(B, 'proxy', M, dims, .04, .5, rng)
    for (c, rz, ty, tx, sz) in (((-2.6, -4.6, -.3), .35, .3, .1, (3.6, 5.1, .9)), ((1.4, -6.2, -.2), -.4, -.22, .25, (2.8, 5.0, .9))):
        M = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ty, 4, 'Y') @ Matrix.Rotation(tx, 4, 'X')
        ak.cbox(B, 'stone', M, sz, .12, rng.uniform(), rng, tex=1.6, jitter=.01, chips=4, chip=(.08, .3), ragged=.3)
        ak.cbox(B, 'stoneb', M @ Matrix.Translation((sz[0] / 2 + .01, 0, 0)), (.03, sz[1] - .1, sz[2] - .1), .0, .5, rng)   # the fresh break at one end
    xpost(B, rng, Vector((3.8, -7.4, .4)), tumble=(1.0, .5, 2.0))           # fallen across a block, one end up: the collar and plate show
    for (p0, p1) in (((4.2, -2.6, .7), (7.9, -4.6, .2)), ((-4.8, -7.8, .35), (-1.6, -9.6, .9))):
        ak.beam(B, 'paint', p0, p1, .55, .32, rng.uniform(), rng, c=.03, jitter=.012, chips=4)
    # the tower's west wall: enough of it to frame the forge door the film flies out of
    ak.WEAR = 1.0; tower_stub(B, rng, ph)
    for k, q in enumerate(((-29.4, -1.4), (-29.4, 1.4))):              # braziers on pillars at the west end of the road, half as big again as the kit's
        for o in viking.brazier(60 + k)[0]:
            o.matrix_world = Matrix.Translation((q[0], q[1], DECK)) @ Matrix.Scale(1.9, 4) @ o.matrix_world; objs.append(o)
            if o.type == 'LIGHT': o.data.energy *= 4; o.data.shadow_soft_size = .4   # a warm goal at the end of the road
    Lf = bpy.data.lights.new('forgeglow', 'POINT'); Lf.energy = 2200; Lf.color = (1, .48, .2); Lf.shadow_soft_size = 1.2   # the forge beyond the door
    lf = bpy.data.objects.new('forgeglow', Lf); lf.location = (XT + 7.0, -1.0, DECK + 2.0); objs.append(lf)
    mats = dict(stone=gran[0], stoneb=gran[1], proxy=gran[0], quoin=gran[0], quoinb=gran[1],
                core=masonry.granite_material('granitecore', dark=(.05, .055, .065), light=(.13, .14, .15)),
                flags=ak.photo_material('bridgeflags', 'monastery_stone_floor', tint=(.62, .64, .68), sat=.3, val=.7, normal=1.0, frost=.35, soot=.1),
                timber=[ak.photo_material('bridgetimber', 'rough_wood', tint=(.5, .48, .45), sat=.3, val=.75, frost=.35, soot=.2, checks=.6), ak.endgrain_material()],
                paint=ochre_timber(), iron=viking.iron_material(),
                lintel=masonry.granite_material('bridgelintel', dark=(.14, .14, .15), light=(.3, .3, .3), speckle=.25), ochre=ochre_stone())   # corbels and lintels a shade paler: the deliberate stones
    mats['coreb'] = mats['rubwall'] = mats['core']
    built = B.build(f'bridge{seed}', mats); objs += built
    objs.append(ak.INST.build(f'bridgestones{seed}', col)); ak.INST = None
    for o in built:
        if o.name.endswith('.proxy'): o.hide_render = True
        if o.name.endswith(('.stone', '.stoneb', '.lintel')): ak.weather(o, level=2, amp=.012, size=.35, simple=True)
    solid = [o for o in built if o.name.endswith(('.proxy', '.stone', '.lintel', '.timber', '.paint', '.flags', '.core'))]
    pts, rad = ak.snow_points(solid, (-31.0, -11.0, XT + 6.0, 9.0), rng, step=.1, T=(.12, .2), breaks=False, lift=-.1,
                              skip=lambda p: p.z < .05 or (p.x > XT + 3.2 and p.z < DECK + 6))
    objs.append(ak.snow_sdf(f'bridgesnow{seed}', pts, rad, voxel=.04, close=.08, open_=.0, smooth=2))   # 6-12 cm over the stone   # thin balls: offsets past the grid's narrow band (~3 voxels) erase the coat
    return objs

def ochre_timber():
    """Ochre paint on hewn timber: one even coat, worn through to dark wood only on the arrises (pointiness), the grain
    showing through as relief; no blotches."""
    def make():
        m = bpy.data.materials.new('ochretimber'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L_ = nt.links.new; N = ak.node
        g = N(nt, 'ShaderNodeNewGeometry'); tc = N(nt, 'ShaderNodeTexCoord')
        wr = N(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); wr.inputs['From Min'].default_value = .6; wr.inputs['From Max'].default_value = .66
        jn = N(nt, 'ShaderNodeTexNoise', Scale=9.0, Detail=4.0); L_(tc.outputs['Object'], jn.inputs['Vector'])
        ad = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L_(jn.outputs['Fac'], ad.inputs[0]); ad.inputs[1].default_value = .08; L_(g.outputs['Pointiness'], ad.inputs[2])
        L_(ad.outputs[0], wr.inputs['Value'])
        mx = N(nt, 'ShaderNodeMix', data_type='RGBA'); mi = [k for k in mx.inputs if k.type == 'RGBA']; L_(wr.outputs['Result'], mx.inputs['Factor'])
        mi[0].default_value = (.24, .15, .07, 1); mi[1].default_value = (.06, .05, .04, 1)   # weathered ochre, half the chroma (stage 7 critic: saturated plastic)
        L_([k for k in mx.outputs if k.type == 'RGBA'][0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .78
        mp = N(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.6, 14.0, 14.0); L_(tc.outputs['Object'], mp.inputs['Vector'])   # grain along the length
        gn = N(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=8.0); L_(mp.outputs[0], gn.inputs['Vector'])
        bp = N(nt, 'ShaderNodeBump', Strength=.3, Distance=.01); L_(gn.outputs['Fac'], bp.inputs['Height']); L_(bp.outputs['Normal'], p.inputs['Normal'])
        return m
    return trees.mat('ochretimber', make)

def ochre_stone():
    """Ochre paint on stone: flat, a little uneven in value like a brushed coat, no grain."""
    def make():
        m = bpy.data.materials.new('ochrestone'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L_ = nt.links.new
        n = ak.node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=3.0); r = ak.node(nt, 'ShaderNodeValToRGB'); L_(n.outputs['Fac'], r.inputs['Fac'])
        r.color_ramp.elements[0].color = (.15, .095, .05, 1); r.color_ramp.elements[1].color = (.2, .13, .066, 1)
        loss = ak.node(nt, 'ShaderNodeTexNoise', Scale=2.2, Detail=6.0, Roughness=.65); lm = ak.node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        lm.inputs['From Min'].default_value = .6; lm.inputs['From Max'].default_value = .64; L_(loss.outputs['Fac'], lm.inputs['Value'])   # paint flaked off in patches, the stone showing
        mx = ak.node(nt, 'ShaderNodeMix', data_type='RGBA'); mi = [k for k in mx.inputs if k.type == 'RGBA']; L_(lm.outputs['Result'], mx.inputs['Factor'])
        L_(r.outputs['Color'], mi[0]); mi[1].default_value = (.11, .11, .115, 1)
        L_([k for k in mx.outputs if k.type == 'RGBA'][0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .65
        return m
    return trees.mat('ochrestone', make)

def pier_mark(B, rng, px, sy):
    """Our mark on each pier's pilaster, under the cornice: a sunk panel in a stepped stone border, ochre in the panel,
    an iron lozenge boss (the X-posts' plate writ large), an ochre band round the capital."""
    yf = sy * (W / 2 + .35); zc = CORN - 1.55; out = Vector((0, sy, 0))
    for (dx, dz, sx, sz) in ((0, 1.0, 1.3, .15), (0, -1.0, 1.3, .15), (-.58, 0, .15, 1.88), (.58, 0, .15, 1.88)):   # the border, 10 cm proud: the panel sits sunk in it
        ak.cbox(B, 'lintel', Matrix.Translation(Vector((px + dx, yf, zc + dz)) + out * .05), (sx, .1, sz), .025, rng.uniform(), rng, tex=1.6)
    ak.cbox(B, 'ochre', Matrix.Translation(Vector((px, yf, zc)) + out * .005), (1.0, .01, 1.88), .002, .5, rng)
    R = Matrix.Translation(Vector((px, yf, zc)) + out * .04) @ Matrix.Rotation(math.pi / 4, 4, 'Y')
    ak.cbox(B, 'iron', R @ Matrix.Translation(out * .03), (.5, .12, .5), .04, .5, rng); ak.cbox(B, 'iron', R @ Matrix.Translation(out * .1), (.16, .06, .16), .015, .5, rng)   # 12 cm proud, bevelled: it catches the light
    ak.cbox(B, 'ochre', Matrix.Translation((px, sy * (W / 2 + .18), CORN - .18)), (1.46, .4, .3), .02, rng.uniform(), rng, tex=1.0, jitter=.003, chips=1)

def xpost(B, rng, base, lean=0.0, tumble=None, turn=0.0):
    """Two hewn timbers crossed into an X, their feet in the pilaster's cap, bound where they cross by an iron band
    with a lozenge plate (our own mark), an ochre collar at each foot."""
    M = Matrix.Translation(base) @ Matrix.Rotation(turn, 4, 'Z') @ (Matrix.Rotation(tumble[2], 4, 'Z') @ Matrix.Rotation(tumble[1], 4, 'Y') @ Matrix.Rotation(tumble[0], 4, 'X') if tumble else Matrix.Rotation(lean, 4, 'Y'))
    P = lambda x, z, y=0.0: M @ Vector((x, y, z)); up = (M.to_3x3() @ Vector((0, 1, 0))); R = M.to_3x3().to_4x4()
    X = lambda z, d: d * (-.6 + 1.5 * (z + .12) / 2.9)                    # each timber's axis: x at height z; the two cross 1 m up and splay to 1.8 m
    for d in (-1, 1):
        ak.beam(B, 'timber', P(X(-.12, d), -.12), P(X(2.78, d), 2.78), .36, .32, rng.uniform(), rng, c=.05, up=up, jitter=.015, chips=3)
        ak.beam(B, 'paint', P(X(.12, d), .12), P(X(.34, d), .34), .385, .345, rng.uniform(), rng, c=.01, up=up, jitter=.004, chips=1)
    zx = -.12 + .4 * 2.9
    ak.cbox(B, 'iron', Matrix.Translation(P(0, zx)) @ R, (.5, .38, .16), .01, .5, rng)
    for s in (-1, 1):
        ak.cbox(B, 'iron', Matrix.Translation(P(0, zx, s * .2)) @ R @ Matrix.Rotation(math.pi / 4, 4, 'Y'), (.34, .025, .34), .004, .5, rng)
        ak.cbox(B, 'ochre', Matrix.Translation(P(0, zx, s * .215)) @ R @ Matrix.Rotation(math.pi / 4, 4, 'Y'), (.16, .02, .16), .003, .5, rng)

def tower_stub(B, rng, ph):
    """The tower's west wall (outer face at x = XT), its returns north and south falling away, the forge door at road
    height under a lintel in an ochre frame, the floor inside."""
    T = 3.2; C = 8.4; xc = XT + T / 2
    crs, z = [], 2.6
    while z < 26: hc = rng.uniform(.9, 1.25); crs.append((z, hc)); z += hc
    top = lambda s, k: 24 + 2.5 * noise.noise(Vector((s * .18, ph, k * 3.1))) - 2.2 * max(0.0, noise.noise(Vector((s * .4, ph + 5, k))) + .1)
    door = (C, 2.1, DECK, DECK + 5.2 + 1.2)
    walls = (((xc, C), (xc, -C), lambda s: top(s, 1), [door]),
             ((xc, -C), (xc + 9, -C), lambda s: top(s, 2) - 2.2 * s, []),
             ((xc + 9, C), (xc, C), lambda s: top(9 - s, 3) - 2.2 * (9 - s), []))
    for (p0, p1, tp, hl) in walls:
        ak.stone_wall(B, rng, p0, p1, T, 2.6, 26, top=tp, holes=hl, ext=T / 2 - .9, skin=(1.0, .8), length=(1.7, 3.1), chamfer=.07, courses=crs)
    ak.lintel_opening(B, rng, walls[0][0], walls[0][1], T, C, 2.1, DECK, DECK + 5.2, lintel_h=1.2)
    ak.flags(B, rng, XT, XT + 9, -C + T / 2, C - T / 2, DECK)

def terrain(name, half=(52, 60), centre=(-8, 0), res=.4):
    """The gorge's own fine ground in place of the stage's coarse one."""
    nx, ny = int(2 * half[0] / res), int(2 * half[1] / res)
    xs, ys = np.meshgrid(np.linspace(centre[0] - half[0], centre[0] + half[0], nx + 1), np.linspace(centre[1] - half[1], centre[1] + half[1], ny + 1))
    z = ground(xs, ys)
    vs = np.stack([xs, ys, z], -1).reshape(-1, 3); fs = []
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(vs.tolist(), [], fs); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(fs), bool)); me.update(); me.materials.append(vg.ground_material())
    return bpy.data.objects.new(name, me)

def river_material():
    def make():
        m = bpy.data.materials.new('river'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L_ = nt.links.new; N = ak.node
        out = N(nt, 'ShaderNodeOutputMaterial'); geo = N(nt, 'ShaderNodeNewGeometry')
        mp = N(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, .22, 1.0); L_(geo.outputs['Position'], mp.inputs['Vector'])   # ripples drawn out along the flow
        rip = N(nt, 'ShaderNodeTexNoise', Scale=1.8, Detail=6.0, Roughness=.6); L_(mp.outputs[0], rip.inputs['Vector'])
        bp = N(nt, 'ShaderNodeBump', Strength=.3, Distance=.05); L_(rip.outputs['Fac'], bp.inputs['Height'])
        w = N(nt, 'ShaderNodeBsdfPrincipled'); w.inputs['Base Color'].default_value = (.01, .024, .028, 1); w.inputs['Roughness'].default_value = .05; w.inputs['IOR'].default_value = 1.33
        L_(bp.outputs['Normal'], w.inputs['Normal'])
        ice = N(nt, 'ShaderNodeBsdfPrincipled'); ice.inputs['Base Color'].default_value = (.66, .74, .8, 1); ice.inputs['Roughness'].default_value = .3
        cr = N(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', Scale=.9); L_(geo.outputs['Position'], cr.inputs['Vector'])
        ib = N(nt, 'ShaderNodeBump', Strength=.4, Distance=.03); L_(cr.outputs['Distance'], ib.inputs['Height']); L_(ib.outputs['Normal'], ice.inputs['Normal'])
        dep = N(nt, 'ShaderNodeAttribute', attribute_name='depth')
        jag = N(nt, 'ShaderNodeTexNoise', Scale=.45, Detail=8.0); L_(geo.outputs['Position'], jag.inputs['Vector'])
        s = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L_(jag.outputs['Fac'], s.inputs[0]); s.inputs[1].default_value = -.9; L_(dep.outputs['Fac'], s.inputs[2])
        mr = N(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); mr.inputs['From Min'].default_value = -.12; mr.inputs['From Max'].default_value = -.08
        L_(s.outputs[0], mr.inputs['Value'])
        mx = N(nt, 'ShaderNodeMixShader'); L_(mr.outputs['Result'], mx.inputs[0]); L_(ice.outputs[0], mx.inputs[1]); L_(w.outputs[0], mx.inputs[2])
        L_(mx.outputs[0], out.inputs['Surface'])
        return m
    return trees.mat('river', make)

def river(name, half=(14.0, 70.0), res=.5):
    """The water: a plane at z = 0 across the gorge; 'depth' over the bed lets shore ice form in the shallows."""
    nx, ny = int(2 * half[0] / res), int(2 * half[1] / res)
    xs, ys = np.meshgrid(np.linspace(-3 - half[0], -3 + half[0], nx + 1), np.linspace(-half[1], half[1], ny + 1))
    vs = np.stack([xs, ys, np.zeros_like(xs)], -1).reshape(-1, 3); dep = (-ground(xs, ys)).ravel(); fs = []
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(vs.tolist(), [], fs); me.update()
    at = me.attributes.new('depth', 'FLOAT', 'POINT'); at.data.foreach_set('value', dep.astype(np.float32))
    me.materials.append(river_material())
    return bpy.data.objects.new(name, me)

def mist(name, x0, x1, y0, y1, z1, density):
    """Mist breathing off the open water: a low slab of constant-density volume (procedural densities black Cycles out)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z1 - .2) / 2)); c = bpy.context.active_object; c.name = name   # outward normals: a hand-wound box turned inside out ate the sun
    c.scale = (x1 - x0, y1 - y0, z1 + .2); me = c.data
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = ak.node(nt, 'ShaderNodeOutputMaterial'); v = ak.node(nt, 'ShaderNodeVolumeScatter')
    v.inputs['Color'].default_value = (.85, .88, .92, 1); v.inputs['Density'].default_value = density; v.inputs['Anisotropy'].default_value = .5
    nt.links.new(v.outputs[0], o.inputs['Volume']); me.materials.append(m)
    for col in list(c.users_collection): col.objects.unlink(c)              # linked again with the rest
    return c

def rocks(seed, n=26):
    """Snow-capped boulders from the approved kit along both banks and a few in the stream, bedded in the ground."""
    rng = np.random.default_rng(seed + 31); srcs = vg._srcs or boulder.sources(); out = []   # the brazier's snow has loaded them once already
    for k in range(n):
        for _ in range(60):
            side = rng.choice([-1, 1]) if k > 4 else 0
            x = {-1: rng.uniform(-19.5, -14.0), 1: rng.uniform(6.0, 9.5), 0: rng.uniform(-13, 2)}[side]; y = rng.uniform(-45, 45)
            if abs(y) > 7.5 or side == -1: break
        r, parts, size = boulder.boulder(srcs[int(rng.integers(len(srcs)))], seed * 100 + k)
        for o in parts[1:]: bpy.data.objects.remove(o)
        f = rng.uniform(1.4, 3.6) / size if side else rng.uniform(.9, 1.8) / size
        gz = min(float(ground(x + dx, y + dy)) for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))); a = rng.uniform(0, 2 * math.pi)   # bedded to the low side on a slope
        for o in (r, parts[0]):
            o.matrix_world = Matrix.Translation((x, y, gz - .35 * r.dimensions.z * f)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Scale(f, 4) @ o.matrix_world
            out.append(o)
    return out

VIEWS = [('side', (-4, -34, 2.5), (-8, 0, 7.5), 26), ('door', (13.0, .3, 12.7), (-12, 0, 9.0), 20),
         ('water', (2, -9, 1.6), (-10, 1, 6), 18), ('deck', (-5.2, .9, 12.6), (-28, -.2, 12.6), 22),
         ('upstream', (-26, 34, 18), (-3, 0, 6), 22), ('break', (3.0, -10.5, 8.5), (-4.2, 0, 8.0), 22)]
CLOSE = [('post', (-5.6, -5.4, 13.2), (-8, -2.1, 13.0), 30), ('pier', (-2.5, -9.5, 1.5), (-8, -2.6, 4.0), 28)]

if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    seed = int(ARGS[2] if MODE == 'one' and len(ARGS) > 2 else ARGS[1] if MODE == 'sheet' and len(ARGS) > 1 else 1)
    os.environ.setdefault('STAGE_EL', '24'); os.environ.setdefault('SAMPLES', '64')   # stage 7: down in the gorge a 12 deg sun never reaches the piers; 32 spp smeared the stone
    gr, cam = ak.stage(sc, flat=0, sun_el=18.0, sun_energy=6.0, fog=.004)
    el, az = math.radians(18), math.radians(-60)                          # the sun low in the south-east (+x east, -y downstream): it rakes the downstream face
    sp = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    bpy.data.objects['sun'].rotation_euler = (-sp).to_track_quat('-Z', 'Y').to_euler()
    import bmesh                                                          # the stage ground follows the gorge out to the horizon, with a hole for the fine patch
    bm = bmesh.new(); bm.from_mesh(gr.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(v.co.x + 8) < 50 and abs(v.co.y) < 58 for v in f.verts)], context='FACES')
    bm.to_mesh(gr.data); bm.free()
    gp, _, _ = kit.mesh_arrays(gr.data); gp[:, 2] = ground(gp[:, 0], gp[:, 1])
    gr.data.vertices.foreach_set('co', gp.astype(np.float32).ravel()); gr.data.update()
    objs = build(seed) + [terrain('gorge'), river('river'), mist('mist.low', -17, 11, -70, 70, 1.2, .022), mist('mist.high', -17, 11, -70, 70, 4.5, .005)]
    objs += rocks(seed, n=40)
    for e in ak.trees_around(seed, 15, 90, 160, avoid=[(-4, -34, 6), (-26, 34, 6)]):
        x, y = e.location.x, e.location.y
        gz = ground([x - 1, x + 1, x, x], [y, y, y - 1, y + 1]); steep = math.hypot(gz[1] - gz[0], gz[3] - gz[2]) / 2
        if float(ground(x, y)) < .6 or steep > .3 or (abs(y) < 9 and -35 < x < XT + 12) or (x > XT - 1 and abs(y) < 14): continue   # the trees' snow skirts are flat: level ground only
        e.location.z = float(ground(x, y)) - .2; objs.append(e)
    ak.link(sc, objs)
    print('bridge', seed, len(objs), 'objects', sum(len(o.data.polygons) for o in objs if o.type == 'MESH'), 'faces', flush=True)
    if MODE == 'one':
        v = [x for x in VIEWS + CLOSE if x[0] == ARGS[1]]
        ak.shoot(sc, cam, v, os.path.join(ak.OUT, f'bridge_{ARGS[1]}_{seed}.png'), cols=1, size=(1920, 864))
    else: ak.shoot(sc, cam, VIEWS, os.path.join(ak.OUT, f'bridge_sheet_{seed}.png'), cols=2, size=(960, 432))
