# The house (stage 6, station 'house' = CV and contacts; the film opens inside it and flies out of its door).
# A Norse log house of our own design (BRIEF.md, Architecture): laft walls of round logs with projecting corner heads
# on flat sill stones, a 28 deg turf roof on purlins under a thick blanket of snow, wind boards crossing over the ridge,
# a smoke hole over the long hearth; inside: earth floor, plank side platforms with furs, the hearth with a pot on a
# crane arm, a table, a loom, weapons by the door. Local frame = blockout's at_house(): ground z = 0, door on +y.
#
#   blender -b -P house.py -- sheet [seed]          # 4 views on one sheet (out/arch/house_sheet_<seed>.png)
#   blender -b -P house.py -- one <view> [seed]     # one view, 1920 x 864
#   blender -b -P house.py -- close [seed]          # 6 close-ups (wood, gable, eave, footing, hearth, table)
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, noise
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import archkit as ak
import vignettes as vg, viking, kit, trees
sys.argv = _argv

X, Y, R = 4.3, 2.75, .15            # wall log centrelines (gable walls at x = +-X, long walls at y = +-Y), log radius
DZ = .26                            # one course: logs sit .87 of their diameter apart (hewn flat where they meet)
Z0 = .32 + R * .9                   # the bottom log on flat sill stones
COURSES = 9
ZE = Z0 + (COURSES - 1) * DZ + R    # the top of the wall plate: the eave
PITCH = math.radians(28); TN = math.tan(PITCH)
EAVE, GABLE = .55, .8               # roof overhangs past the long walls and past the gable walls
FLOOR = .25
DOOR = (-.5, .5, Z0 + R, 2.45)      # x0, x1, threshold top, lintel underside
WINDOW = (2.1, 2.48, 1.3, 1.6)
WINDOW2 = (-3.55, -2.95, 1.18, 1.66)   # right of the door as seen from the station: open, a curtain inside
HEARTH = (1.75, -.1)                # the long hearth's centre (it runs along x)
LJORE = (1.45, 2.05, .35, 1.0)      # the smoke hole: x0, x1 and the distance down the -y slope from the ridge

def zb(y): return ZE + .02 + (Y - abs(y)) * TN     # underside of the roof boards

def build(seed):
    rng = np.random.default_rng(seed); objs = []
    B = ak.Build(inside=lambda V: ((np.abs(V[:, 0]) < X - R * .3) & (np.abs(V[:, 1]) < Y - R * .3)).astype(float))
    rv = lambda: float(rng.uniform(0, 1))
    # ---- walls: laft courses, long walls on the even half-steps, gable walls between them
    def wall_log(p0, p1, gaps=(), axis=0):
        a, b = sorted((p0[axis], p1[axis])); cuts = [(a, b)]; rev = p0[axis] > p1[axis]
        for g0, g1 in gaps:
            nxt = []
            for c0, c1 in cuts:
                if g1 <= c0 or g0 >= c1: nxt.append((c0, c1)); continue
                if g0 > c0: nxt.append((c0, g0))
                if g1 < c1: nxt.append((g1, c1))
            cuts = nxt
        for c0, c1 in cuts:
            q0, q1 = Vector(p0), Vector(p1); q0[axis] = c0; q1[axis] = c1
            if rev: q0, q1 = q1, q0
            if c1 - c0 > .15:
                ak.log(B, 'logs', q0, q1, R * rng.uniform(.87, 1.07), rv(), rng, n=14, taper=.05, rings=8, flat=.1)
                if q0.z > Z0 + .1:                                          # moss stuffed into the joint below, both faces
                    for side in (-1, 1):
                        off = Vector((0, 0, 0)); off[1 - axis] = side * .085
                        m0, m1 = Vector(q0) + off, Vector(q1) + off; m0.z = m1.z = q0.z - DZ / 2 + .005
                        ak.beam(B, 'moss', m0, m1, .05, .045, rv(), rng, c=.015, jitter=.006)
    for k in range(COURSES):
        z = Z0 + k * DZ
        for sy in (-1, 1):                                                  # long walls: heads project .35 past the corners
            gaps = []
            if sy > 0 and DOOR[2] - .05 < z < DOOR[3]: gaps.append((DOOR[0] - .04, DOOR[1] + .04))
            if sy > 0 and WINDOW[2] - .1 < z < WINDOW[3] + .05: gaps.append((WINDOW[0], WINDOW[1]))
            if sy > 0 and WINDOW2[2] - .1 < z < WINDOW2[3] + .05: gaps.append((WINDOW2[0], WINDOW2[1]))
            p0, p1 = (-X - .36, sy * Y, z), (X + .36, sy * Y, z)
            if k % 2: p0, p1 = p1, p0                                       # butt and tip alternate
            wall_log(p0, p1, gaps)
        zg = z + DZ / 2
        if k < COURSES - 1:
            for sx in (-1, 1): wall_log((sx * X, -Y - .36, zg), (sx * X, Y + .36, zg), axis=1)
    zg = Z0 + (COURSES - 1) * DZ + DZ / 2                                    # the gables: shortening logs up to the roof
    while zg + R < zb(0) - .05:
        half = Y - (zg + R - ZE - .02) / TN
        if half < .25: break
        for sx in (-1, 1): ak.log(B, 'logs', (sx * X, -half, zg), (sx * X, half, zg), R * rng.uniform(.9, 1.05), rv(), rng, n=14, taper=.04, rings=6, flat=.1)
        zg += DZ
    for y_ in (0.0, .95, -.95, 1.9, -1.9):                                   # purlins, their ends out under the gable overhang
        r_ = .13 if y_ else .15
        ak.log(B, 'logs', (-X - GABLE + .1, y_, zb(y_) - r_), (X + GABLE - .1, y_, zb(y_) - r_), r_, rv(), rng, n=9, taper=.06, rings=8, flat=.18, wob=.1)   # hewn, faceted
    for x_ in (-1.7, 1.2):                                                   # two tie beams across, carrying the drying poles
        ak.beam(B, 'logs', (x_, -Y - .05, ZE - .12), (x_, Y + .05, ZE - .12), .2, .22, rv(), rng, c=.035, jitter=.012, chips=2)   # adze-hewn square
    # moss chinking in the joints: a dark strip along each long-wall course (seen from inside and out)
    for x_, yy in ((sx * X, None) for sx in (-1, 1)): pass
    STONES = ('boulder_01', 'rock_07', 'stone_01')
    def footing_stone(p, along):                                           # scanned stones, half sunk, packed tight under the bottom log
        a = STONES[int(rng.integers(len(STONES)))]; sz = rng.uniform(.26, .42)
        return ak.scan(a, [f'{a}_LOD2'], at=Vector(p) - Vector((0, 0, sz * .25)), rz=rng.uniform(0, 6.3), tilt=(rng.normal(0, .2), rng.normal(0, .2)), fit=(sz * rng.uniform(1.1, 1.5), sz, sz * rng.uniform(.6, .85)), name=f'footing.{a}')
    for sy in (-1, 1):
        x_ = -X - .15
        while x_ < X + .15:
            w = rng.uniform(.26, .4); objs.extend(footing_stone((x_ + w / 2, sy * Y + rng.normal(0, .03), 0), 0)); x_ += w * .82
    for sx in (-1, 1):
        y_ = -Y
        while y_ < Y:
            w = rng.uniform(.26, .4); objs.extend(footing_stone((sx * X + rng.normal(0, .03), y_ + w / 2, 0), 1)); y_ += w * .82
    for x_, y_ in [(sx * X, sy * Y) for sx in (-1, 1) for sy in (-1, 1)] + [(x_, sy * Y) for x_ in (-X / 2, X / 2) for sy in (-1, 1)]:   # big flat sill stones under the corners and mid-walls
        a = ('boulder_01', 'boulder_01', 'rock_07')[int(rng.integers(3))]; sz = rng.uniform(.5, .7)
        objs.extend(ak.scan(a, [f'{a}_LOD2'], at=(x_ + rng.normal(0, .05), y_ + rng.normal(0, .05), -.12), rz=rng.uniform(0, 6.3), fit=(sz, sz * .85, .42), name='sill'))
    # ---- door: posts, lintel board, an open plank leaf
    x0, x1, zt, zl = DOOR
    for xs in (x0 - .07, x1 + .07):
        ak.beam(B, 'paint', (xs, Y + .02, zt), (xs, Y + .02, zl + .12), .12, .3, rv(), rng, c=.015, up=Vector((0, 1, 0)))
    ak.beam(B, 'paint', (x0 - .2, Y + .02, zl + .06), (x1 + .2, Y + .02, zl + .06), .14, .3, rv(), rng, c=.015)
    hinge = Vector((x0 + .02, Y - R - .04, zt)); leaf_a = math.radians(100)   # swung in against the wall
    d = Vector((math.cos(leaf_a), -math.sin(leaf_a), 0))                     # from the hinge across the leaf, turned in
    for i in range(5):
        c0 = hinge + d * (.11 + i * .2)
        ak.beam(B, 'boards', c0, c0 + Vector((0, 0, zl - zt - .03)), .05, .19, rv(), rng, c=.006, up=d)
    nrm = Vector((d.y, -d.x, 0))
    for hz in (.25, zl - zt - .3):                                           # iron strap hinges across the leaf, on its outer face
        ak.beam(B, 'iron', hinge + Vector((0, 0, hz)) - nrm * .03, hinge + d * .85 + Vector((0, 0, hz)) - nrm * .03, .008, .05, rv(), rng, c=.002, up=Vector((0, 0, 1)))
    # ---- window: a small opening with a frame and a half-open shutter
    wx0, wx1, wz0, wz1 = WINDOW
    for xs in (wx0 - .05, wx1 + .05): ak.beam(B, 'boards', (xs, Y + .03, wz0 - .08), (xs, Y + .03, wz1 + .08), .08, .26, rv(), rng, c=.01, up=Vector((0, 1, 0)))
    for zs in (wz0 - .05, wz1 + .05): ak.beam(B, 'boards', (wx0 - .1, Y + .03, zs), (wx1 + .1, Y + .03, zs), .26, .08, rv(), rng, c=.01)
    hg = Vector((wx1 + .06, Y + .2, (wz0 + wz1) / 2)); a_ = math.radians(9)   # a board shutter hinged on the right, nearly shut
    ak.cbox(B, 'boards', Matrix.Translation(hg + Vector((-math.cos(a_) * .25, math.sin(a_) * .25, 0))) @ Matrix.Rotation(-a_, 4, 'Z'), (.5, .04, wz1 - wz0 + .14), .008, rv(), rng, grain=2, tex=1.2)
    vx0, vx1, vz0, vz1 = WINDOW2
    for xs in (vx0 - .05, vx1 + .05): ak.beam(B, 'paint', (xs, Y + .03, vz0 - .08), (xs, Y + .03, vz1 + .08), .08, .26, rv(), rng, c=.01, up=Vector((0, 1, 0)))
    for zs in (vz0 - .05, vz1 + .05): ak.beam(B, 'paint', (vx0 - .1, Y + .03, zs), (vx1 + .1, Y + .03, zs), .26, .08, rv(), rng, c=.01)
    ak.beam(B, 'boards', (vx0 - .14, Y + .2, vz0 - .1), (vx1 + .14, Y + .2, vz0 - .1), .12, .05, rv(), rng, c=.008)   # a sill board
    for sg, xh in ((-1, vx0 - .06), (1, vx1 + .06)):                         # two shutters swung open against the wall
        a_ = math.radians(rng.uniform(150, 165)); d_ = Vector((-sg * math.cos(math.pi - a_), math.sin(math.pi - a_), 0))
        c_ = Vector((xh, Y + .2, (vz0 + vz1) / 2)) + Vector((sg * .15 * math.cos(math.pi - a_) * 0 + sg * .15, .05, 0))
        ak.cbox(B, 'boards', Matrix.Translation(Vector((xh + sg * .16, Y + .24, (vz0 + vz1) / 2))) @ Matrix.Rotation(sg * math.radians(12), 4, 'Z'), (.32, .035, vz1 - vz0 + .1), .006, rv(), rng, grain=2, tex=1.0)
    cu = Vector(((vx0 + vx1) / 2, Y - R - .12, vz1 + .1)); vs, fs, uvs = [], [], []; n = 16; ph = rng.uniform(0, 9)   # a linen curtain on a rod, drawn to one side
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = i / n, j / n; gather = .55 + .45 * v * .3; x_ = (u - .5) * (vx1 - vx0 + .2) * (1 - .18 * u * (1 - v * .3))
            fold = .025 * math.sin(u * 22 + ph) * (1 - .4 * v) + .01 * noise.noise(Vector((u * 6, v * 6, ph)))
            vs.append(cu + Vector((x_, -fold - .02 * v, -v * (vz1 - vz0 + .25))))
    for j in range(n):
        for i in range(n): a = j * (n + 1) + i; fs.append((a, a + 1, a + n + 2, a + n + 1)); uvs.append([(vs[q].x * 3, vs[q].z * 3) for q in fs[-1]])
    B.add('curtain', vs, fs, uvs, rv(), smooth=True)
    ak.beam(B, 'boards', (vx0 - .2, Y - R - .1, vz1 + .12), (vx1 + .2, Y - R - .1, vz1 + .12), .025, .025, rv(), rng, c=.004)
    # ---- roof: boards from ridge to eave, the smoke hole left open on the -y slope; turf, bark drip edge, eave log
    lx0, lx1, lt0, lt1 = LJORE; ca, sa = math.cos(PITCH), math.sin(PITCH)
    for sy in (-1, 1):
        up = Vector((0, sy * sa, ca)); x = -X - GABLE
        while x < X + GABLE - .05:
            w = rng.uniform(.2, .28); xc = x + w / 2
            spans = [(0.0, Y + EAVE)]
            if sy < 0 and lx0 < xc < lx1: spans = [(0.0, lt0 * ca), (lt1 * ca, Y + EAVE)]
            for a_, b_ in spans:
                p0 = Vector((xc, sy * a_, zb(a_) + .018)); p1 = Vector((xc, sy * b_, zb(b_) + .018))
                ak.beam(B, 'boards', p0, p1, w - .012, .035, rv(), rng, c=.006, up=up, jitter=.003)
            x += w
        # birch bark under the turf, curling down past the eave; the turf; the eave log that holds it
        e = Y + EAVE; zt_ = zb(e) + .035
        ak.cbox(B, 'bark', Matrix.Translation((0, sy * (e + .035), zt_ - .02)) @ Matrix.Rotation(sy * (PITCH + .5), 4, 'X'), (2 * (X + GABLE), .1, .012), .002, rv(), rng, tex=.8)
        tl = (Y + EAVE) / ca
        M = Matrix.Translation((0, sy * (Y + EAVE) / 2, (zb(0) + zb(Y + EAVE)) / 2 + .035 + .07)) @ Matrix.Rotation(-sy * PITCH, 4, 'X')
        M = Matrix.Translation((0, sy * (Y + EAVE - .18) / 2, (zb(0) + zb(Y + EAVE - .18)) / 2 + .035 + .065)) @ Matrix.Rotation(-sy * PITCH, 4, 'X')
        ak.cbox(B, 'turf', M, (2 * (X + GABLE) - .04, (Y + EAVE - .18) / ca, .13), .04, rv(), rng, grain=1, tex=1.5, jitter=.006)   # ends behind the eave log
        ak.log(B, 'logs', (-X - GABLE + .02, sy * (e - .09), zb(e - .09) + .035 + .055), (X + GABLE - .02, sy * (e - .09), zb(e - .09) + .035 + .055), .065, rv(), rng, n=10, taper=.1, rings=10, sweep=.0)
    # the smoke hole's frame
    for sx in (lx0, lx1):
        ak.beam(B, 'boards', (sx, -lt0 * ca, zb(lt0 * ca) + .05), (sx, -lt1 * ca, zb(lt1 * ca) + .05), .06, .22, rv(), rng, c=.01, up=Vector((0, -sa, ca)))
    for sy in (-1, 1):                                                     # dead grass hanging from the turf edges
        for k in range(0):                                                 # (off: read as scattered sticks up close)
            x_ = rng.choice([-1, 1]) * (X + GABLE - .04); t_ = rng.uniform(.2, Y + EAVE - .1); yy = sy * t_; zz = zb(t_) + .19
            base = Vector((x_, yy, zz))
            for f in range(9):
                d = Vector((np.sign(x_) * rng.uniform(.3, 1.0), rng.normal(0, .5), rng.uniform(-1.0, .5))).normalized() * rng.uniform(.06, .16)
                ak.beam(B, 'straw', base, base + d, .004, .002, rv(), rng, c=.0008)
    # ---- wind boards: along both gable edges, crossing above the ridge (ochre, worn)
    for sx in (-1, 1):
        xg = sx * (X + GABLE + .02)
        for sy in (-1, 1):
            ya, yb_ = sy * (Y + EAVE + .05), -sy * .38
            za = ZE + .02 + (Y - sy * ya) * TN + .32; zb_ = ZE + .02 + (Y - sy * yb_) * TN + .32
            ak.beam(B, 'paint', (xg, ya, za), (xg, yb_, zb_), .08, .3, rv(), rng, c=.012, up=Vector((0, sy * sa, ca)), chips=1, jitter=.004)   # thick boards
            d = Vector((0, -sy, TN)).normalized(); q = Vector((xg, yb_, zb_)); hgt = .3
            for k in range(6):                                              # past the crossing the tip curls up and out like a horn
                ang = math.radians(16 * (k + 1)); dd = (d * math.cos(ang) + Vector((0, 0, 1)) * math.sin(ang)).normalized()
                dd = Vector((0, dd.y, dd.z)); q1 = q + dd * .09; hgt *= .84
                ak.beam(B, 'paint', q - dd * .02, q1, .075, hgt, rv(), rng, c=.01, up=Vector((0, -dd.z * sy, abs(dd.y))) if False else Vector((0, sy * sa, ca)))
                q = q1
    # ---- inside: earth floor, the side platforms, the hearth
    ak.cbox(B, 'floor', Matrix.Translation((0, 0, FLOOR / 2)), (2 * X - .1, 2 * Y - .1, FLOOR), .01, rv(), rng, tex=2.0)
    for sy in (-1, 1):
        y_in = sy * (Y - R); y_out = sy * (Y - R - 1.15); top = .62
        for x0_, x1_ in ((-X + R, -.8), (.8, X - R)) if sy > 0 else ((-X + R, X - R),):
            ak.beam(B, 'boards', (x0_, y_out, (FLOOR + top) / 2 - .02), (x1_, y_out, (FLOOR + top) / 2 - .02), .06, top - FLOOR, rv(), rng, c=.008, up=Vector((0, 0, 1)))
            yy = y_out
            while abs(yy - y_in) > .1:
                w = rng.uniform(.18, .26); yc = yy + sy * w / 2
                ak.beam(B, 'boards', (x0_, yc, top - .02), (x1_, yc, top - .02), w - .01, .04, rv(), rng, c=.006, jitter=.002)
                yy += sy * w
                if abs(yy) > abs(y_in): break
    hx, hy = HEARTH; Lh, Wh = 2.5, .85
    for k in range(40):                                                    # on-edge kerb stones round the hearth
        t = k / 40 * 2 * (Lh + Wh);
        if t < Lh: p = Vector((hx - Lh / 2 + t, hy - Wh / 2, 0)); ang = 0
        elif t < Lh + Wh: p = Vector((hx + Lh / 2, hy - Wh / 2 + (t - Lh), 0)); ang = math.pi / 2
        elif t < 2 * Lh + Wh: p = Vector((hx + Lh / 2 - (t - Lh - Wh), hy + Wh / 2, 0)); ang = 0
        else: p = Vector((hx - Lh / 2, hy + Wh / 2 - (t - 2 * Lh - Wh), 0)); ang = math.pi / 2
        if k % 2: continue
        ln = rng.uniform(.26, .4); hgt = rng.uniform(.2, .3)
        M = Matrix.Translation(p + Vector((0, 0, FLOOR + hgt / 2 - .08))) @ Matrix.Rotation(ang + rng.normal(0, .08), 4, 'Z') @ Matrix.Rotation(rng.normal(0, .06), 4, 'X')
        ak.cbox(B, 'stone', M, (ln, rng.uniform(.1, .15), hgt), .03, rv(), rng, tex=1.0, jitter=.012, chips=1)
    ak.cbox(B, 'ash', Matrix.Translation((hx, hy, FLOOR + .01)), (Lh - .1, Wh - .1, .04), .01, rv(), rng, tex=1.0, jitter=.006)
    # the crane arm and the pot
    cp = Vector((hx + Lh / 2 + .35, hy - .55, 0))
    ak.log(B, 'logs', cp + Vector((0, 0, FLOOR)), cp + Vector((0, 0, 2.15)), .07, rv(), rng, n=10, taper=.15, rings=6)
    arm_end = Vector((hx + .35, hy, 1.95))
    ak.beam(B, 'boards', cp + Vector((0, 0, 1.95)), arm_end, .08, .1, rv(), rng, c=.01)
    ak.beam(B, 'boards', cp + Vector((0, 0, 1.5)), cp.lerp(arm_end, .45) + Vector((0, 0, -.07)), .06, .07, rv(), rng, c=.01)
    objs += build_props(B, rng, rv)
    # ---- materials and objects
    mats = dict(logs=[ak.photo_material('logwood', 'rough_wood', tint=(.62, .6, .57), sat=.35, val=.95, normal=1.2, soot=.92, frost=.3, checks=.6), ak.endgrain_material()],
                firewood=[ak.photo_material('splitwood', 'rough_wood', tint=(.85, .72, .55), sat=.5, val=1.0, frost=.2), ak.endgrain_material('fireend', base=(.19, .16, .13)), trees.bark_material('spruce')],
                straw=ak.photo_material('straw', 'forest_ground_04', tint=(.95, .8, .55), sat=.6, val=1.1, frost=.2, wet=0),
                shield=ak.shield_material(c0=(.2, .07, .05), c1=(.36, .27, .12)), leather=ak.photo_material('leather', 'brown_leather', tint=(.5, .4, .32), sat=.6, val=.7, frost=0, wet=0),
                curtain=curtain_material(),
                moss=ak.photo_material('chinkmoss', 'forest_ground_04', tint=(.42, .45, .3), sat=.6, val=.45, normal=1.5, frost=.15, soot=.6),
                soapstone=ak.photo_material('soapstone', 'monastery_stone_floor', tint=(.55, .52, .5), sat=.3, val=.7, frost=0, wet=0),
                wool=ak.photo_material('wool', 'rough_linen', tint=(.32, .33, .36), sat=.5, val=.6, frost=0, wet=0, normal=1.5),
                hessian=ak.photo_material('hessian', 'hessian_230', tint=(.42, .39, .35), sat=.3, val=.6, frost=0, wet=0, normal=1.6),
                herbs=ak.photo_material('herbs', 'forest_ground_04', tint=(.55, .5, .3), sat=.7, val=.6, frost=0, wet=0),
                stone=ak.photo_material('housestone', 'lichen_rock', tint=(.62, .66, .74), sat=.35, val=.5, normal=1.1, lichen=.25, frost=.12),
                boards=ak.photo_material('boardwood', 'rough_wood', tint=(.55, .53, .5), sat=.3, val=.85, normal=1.0, frost=.3, soot=.95),
                paint=ak.paint_material(color=(.42, .29, .11)), floor=ak.photo_material('earthfloor', 'forest_ground_04', tint=(.45, .4, .36), sat=.35, val=.55, frost=0, wet=0),
                turf=ak.photo_material('turf', 'forest_ground_04', tint=(.45, .38, .3), sat=.5, val=.55, normal=1.6, frost=.3, wet=0), bark=trees.bark_material('spruce'), ash=ak.photo_material('ashbed', 'forest_ground_04', tint=(.22, .21, .2), sat=0, val=.5, frost=0, wet=0),
                fur=ak.photo_material('fur', 'curly_teddy_natural', tint=(.3, .24, .18), sat=.7, val=.7, frost=0, wet=0, normal=2.2, rough_add=.2),
                iron=viking.iron_material(), linen=ak.photo_material('linen', 'rough_linen', tint=(.75, .7, .6), sat=.5, val=.9, frost=0, wet=0),
                char=viking.char_material())
    built = B.build(f'house{seed}', mats); objs += built
    for o in built:
        if o.name.endswith('.fur'): ak.fur(o, length=.045, per_m2=7000, hang=.015, melanin=.75, seed=seed)
        if o.name.endswith('.stone'): ak.weather(o, level=2, amp=.02)
    objs += roof_and_snow(rng)
    objs += fire(rng)
    return objs

def curtain_material():
    """Undyed linen, thin enough to glow with the fire light behind it."""
    def make():
        m = ak.photo_material('curtain.base', 'rough_linen', tint=(.85, .78, .62), sat=.5, val=1.0, frost=0, wet=0).copy(); m.name = 'curtain'; nt = m.node_tree
        p = nt.nodes['Principled BSDF']; p.inputs['Subsurface Weight'].default_value = 0.0
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(p.inputs['Base Color'].links[0].from_socket, tr.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .4; out = next(x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL')
        nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
        return m
    return trees.mat('curtain', make)

def build_props(B, rng, rv):
    objs = []; Lh_ = 2.5
    # furs on the platforms: lumpy sheets hanging over the front edge
    for x_, sy, w, l in ((-3.0, 1, 1.6, 1.1), (2.6, 1, 1.3, 1.0), (-2.4, -1, 1.7, 1.15), (.4, -1, 1.2, 1.0), (3.2, -1, 1.1, .9)):
        c = Vector((x_, sy * (Y - R - .6), .64)); vs, fs, uvs = [], [], []; n = 10; ph = rng.uniform(0, 100)
        for j in range(n + 1):
            for i in range(n + 1):
                u, v = (i / n - .5) * w, (j / n - .5) * l; p = c + Vector((u, sy * v, 0))
                over = -sy * (p.y - sy * (Y - R - 1.15))                      # past the platform's front edge
                z = .025 + .03 * noise.noise(Vector((u * 2, v * 2, ph))) + .015 * noise.noise(Vector((u * 7, v * 7, ph)))
                if over > 0: p.y += sy * min(over, .05) * 0; z -= over * 1.6
                vs.append(Vector((p.x, p.y, c.z + max(z, -.35))))
        for j in range(n):
            for i in range(n):
                a = j * (n + 1) + i; fs.append((a, a + 1, a + n + 2, a + n + 1))
                uvs.append([(vs[q].x, vs[q].y) for q in fs[-1]])
        B.add('fur', vs, fs, uvs, rv(), smooth=True)
    # the table and two benches, left of the aisle
    tx, ty = -2.3, -.05
    for dx in (-.75, .75):
        for dy in (-.3, .3): ak.beam(B, 'boards', (tx + dx, ty + dy, FLOOR), (tx + dx, ty + dy, .76), .08, .08, rv(), rng, c=.01, up=Vector((1, 0, 0)))
    for dy in (-.22, .0, .22): ak.beam(B, 'boards', (tx - 1.0, ty + dy, .78), (tx + 1.0, ty + dy, .78), .21, .05, rv(), rng, c=.008)
    for sy in (-1, 1):
        for dx in (-.7, .7): ak.beam(B, 'boards', (tx + dx, ty + sy * .7, FLOOR), (tx + dx, ty + sy * .7, .46), .07, .07, rv(), rng, c=.01, up=Vector((1, 0, 0)))
        ak.beam(B, 'boards', (tx - .95, ty + sy * .7, .48), (tx + .95, ty + sy * .7, .48), .26, .05, rv(), rng, c=.008)
    objs += ak.scan('wooden_bowl_01', at=(tx - .6, ty + .1, .805), scale=.62, rz=rng.uniform(0, 6))   # bowls, a spoon, a plate, a board, a candle
    objs += ak.scan('wooden_bowl_01', at=(tx - .15, ty - .17, .805), scale=.5, rz=rng.uniform(0, 6))
    objs += ak.scan('wooden_spoon', at=(tx - .35, ty - .05, .805), rz=.7)
    objs += ak.scan('carved_wooden_plate', at=(tx + .2, ty + .15, .805), rz=rng.uniform(0, 6))
    objs += ak.scan('wooden_cutting_board', at=(tx + .62, ty - .12, .805), rz=.15)
    lamp = Vector((tx + .55, ty + .1, .805)); objs += ak.scan('wooden_candlestick', at=lamp, scale=1.0)
    objs.append(trees.tubes('candle', [([lamp + Vector((0, 0, .2)), lamp + Vector((0, 0, .3))], [.016, .015])], ak.photo_material('wax', 'rough_linen', tint=(.9, .85, .7), sat=.2, val=1.0, frost=0, wet=0)))
    objs.append(viking.flame_cards('lampflame', lamp + Vector((0, 0, .3)), .025, .06, 11))
    Lp = bpy.data.lights.new('lamp', 'POINT'); Lp.energy = 25; Lp.color = (1, .55, .2); Lp.shadow_soft_size = .02
    lo = bpy.data.objects.new('lamp', Lp); lo.location = lamp + Vector((0, 0, .36)); objs.append(lo)

    # the loom against the left gable wall
    lx = -X + R + .35
    for dy in (-.75, .75): ak.beam(B, 'boards', (lx + .05, dy, FLOOR), (lx - .3, dy, 2.2), .09, .09, rv(), rng, c=.01, up=Vector((0, 1, 0)))
    ak.log(B, 'logs', (lx - .27, -.95, 2.1), (lx - .27, .95, 2.1), .06, rv(), rng, n=10, rings=4)
    ak.log(B, 'logs', (lx - .1, -.85, 1.1), (lx - .1, .85, 1.1), .03, rv(), rng, n=8, rings=3)
    for k in range(34):                                                    # warp threads and their stone weights
        yk = -.7 + 1.4 * k / 33; top_ = Vector((lx - .26, yk, 2.04)); bot = Vector((lx - .06, yk + rng.normal(0, .01), .62 + rng.uniform(-.04, .04)))
        ak.beam(B, 'linen', top_, bot, .004, .004, rv(), rng, c=.001, up=Vector((1, 0, 0)))
        if k % 2 == 0: ak.lathe_into(B, 'stone', [(0, 0), (.04, .0), (.045, .03), (.04, .06), (0, .06)], Matrix.Translation(bot + Vector((0, 0, -.07))), rv(), n=10)
    ak.cbox(B, 'wool', Matrix.Translation((lx - .22, 0, 1.75)) @ Matrix.Rotation(-math.atan2(.35, 2.0), 4, 'Y'), (.01, 1.4, .55), .003, rv(), rng, grain=2, tex=.5)   # woven cloth so far
    # weapons on the wall right of the door: a round shield, a spear, an axe
    sc_ = Vector((1.35, Y - R - .12, 1.55))
    Ms = Matrix.Translation(sc_) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Rotation(rng.uniform(0, 6), 4, 'Z')
    ak.disc(B, 'shield', Ms, .41, .02, rv())
    ak.lathe_into(B, 'leather', [(.395, -.016), (.425, -.012), (.432, 0), (.425, .012), (.395, .016)], Ms, rv(), n=40)
    ak.lathe_into(B, 'iron', [(0, 0), (.09, 0), (.08, .04), (.05, .07), (0, .075)], Matrix.Translation(sc_ + Vector((0, -.02, 0))) @ Matrix.Rotation(math.pi / 2, 4, 'X'), rv(), n=16)
    ak.log(B, 'boards', (2.05, Y - R - .1, .3), (2.25, Y - R - .1, 2.3), .016, rv(), rng, n=8, rings=2)
    ak.cbox(B, 'iron', Matrix.Translation((2.26, Y - R - .1, 2.42)) @ Matrix.Rotation(-.1, 4, 'Y'), (.04, .02, .3), .004, rv(), rng)
    # barrels and a chest by the door
    objs += ak.scan('wooden_barrels_01', ['wooden_barrels_01_barrel01'], at=(.95, 2.0, FLOOR), rz=rng.uniform(0, 6), scale=.82)   # scanned props near the camera
    objs += ak.scan('wine_barrel_01', ['wine_barrel_01', 'wine_barrel_01_Lid'], at=(1.55, 2.15, FLOOR), rz=rng.uniform(0, 6), scale=.78)
    objs += ak.scan('wooden_bucket_01', at=(.42, 2.35, FLOOR), rz=rng.uniform(0, 6), scale=.95)
    objs += ak.scan('wooden_broom', at=(-.78, 2.5, FLOOR), rz=math.pi / 2, tilt=(.0, .12))
    cx = -1.55; cy = Y - R - .45
    objs += ak.scan('wooden_crate_02', at=(cx, cy, .62), rz=-math.pi / 2, scale=.78)   # its stencilled side to the wall
    # firewood stacked outside along the front wall right of the window, under the eave: on two poles, row on row,
    # each billet resting on what is under it (a height map along the wall), the front ends flush, the backs ragged
    x0w, x1w, step = 2.82, X + .1, .01
    for yy in (Y + .3, Y + .56): ak.log(B, 'logs', (x0w - .06, yy, .07), (x1w + .06, yy, .07), .06, rv(), rng, n=10, rings=3, wob=.1)
    tops = np.full(int((x1w - x0w) / step) + 1, .12)
    for row in range(16):
        if tops.mean() > 1.5: break
        x = x0w + rng.uniform(0, .04)
        while True:
            kind = rng.choice(['half', 'quarter', 'third', 'round'], p=[.4, .3, .18, .12]); r_ = rng.uniform(.05, .085) * (1.2 if kind == 'quarter' else 1)
            a0 = {'half': (0.0 if (row + int(x * 20)) % 3 else math.pi), 'round': 0.0}.get(kind, rng.uniform(0, 2 * math.pi)) + rng.normal(0, .12)
            raw, c = ak.billet(kind, r_, rng, a0)
            xs_ = np.array([-(a - c[0]) for a, b in raw]); zs_ = np.array([b - c[1] for a, b in raw]); w = xs_.max() - xs_.min()
            if x + w > x1w: break
            i = int((x - x0w) / step); i1_ = min(len(tops), i + int(w / step) + 1)
            cx = x - xs_.min(); prof = []
            for jj in range(i, i1_):                                        # rest on the highest point under the billet's lower outline
                xx = x0w + jj * step - cx; near = np.abs(xs_ - xx) < max(step * 1.5, w / 10)
                prof.append((jj, zs_[near].min() if near.any() else zs_.min(), zs_[near].max() if near.any() else zs_.max()))
            cz = max(tops[jj] - lo for jj, lo, hi in prof) - .003
            if cz + zs_.max() > 1.7: x += w; continue
            for jj, lo, hi in prof: tops[jj] = max(tops[jj], cz + hi)
            front = Y + .67 + rng.normal(0, .008); L_ = rng.uniform(.38, .46)
            ak.split_log(B, 'firewood', (cx, front - L_, cz), (cx, front, cz), r_, rv(), rng, kind=kind, sec=(raw, c))
            x += w + rng.uniform(.0, .008)
    cb = Vector((2.2, Y + 2.3, 0))                                         # a chopping block with an axe in it, chips round it
    objs += ak.scan('tree_stump_01', at=cb - Vector((0, 0, .08)), rz=rng.uniform(0, 6), scale=(.4, .4, .95))
    objs += ak.scan('wooden_axe_02', at=cb + Vector((.42, .1, 0)), rz=.4, tilt=(0, -.3))
    for k in range(6):
        a = rng.uniform(0, 2 * math.pi); q = cb + Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(.35, .7)
        ak.cbox(B, 'boards', Matrix.Translation(q + Vector((0, 0, .015))) @ Matrix.Rotation(rng.uniform(0, 6), 4, 'Z'), (rng.uniform(.05, .14), rng.uniform(.02, .05), .01), .002, rv(), rng)
    # a shelf over the left platform with soapstone pots and wooden bowls
    sy_ = Y - R - .2
    ak.beam(B, 'boards', (-2.75, sy_, 1.9), (-1.35, sy_, 1.9), .26, .04, rv(), rng, c=.006)
    for x_ in (-2.6, -1.5): ak.beam(B, 'boards', (x_, Y - R - .05, 1.88), (x_, sy_ - .08, 1.74), .04, .05, rv(), rng, c=.006, up=Vector((1, 0, 0)))
    for k, x_ in enumerate(np.arange(-2.65, -1.4, .24)):
        hgt = rng.uniform(.14, .26); rr = rng.uniform(.07, .11)
        prof = [(0, 0), (rr * .7, 0), (rr, hgt * .35), (rr * .9, hgt * .85), (rr * .75, hgt), (rr * .7, hgt * .97), (0, hgt * .9)]
        ak.lathe_into(B, 'soapstone' if k % 3 else 'boards', prof, Matrix.Translation((x_ + rng.normal(0, .02), sy_ + rng.normal(0, .03), 1.92)), rv(), n=16)
    # a cloak on a peg left of the door; a coil of rope
    cl = Vector((-.95, Y - R - .1, 1.75)); vs, fs, uvs = [], [], []; n = 12; ph = rng.uniform(0, 9)
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = (i / n - .5), j / n; fold = .05 * math.sin(u * 14 + ph) * v + .02 * noise.noise(Vector((u * 5, v * 5, ph)))
            vs.append(cl + Vector((u * (.35 + .25 * v), -.03 - fold - .05 * v, -v * 1.25)))
    for j in range(n):
        for i in range(n): a = j * (n + 1) + i; fs.append((a, a + 1, a + n + 2, a + n + 1)); uvs.append([(vs[q].x * 2, vs[q].z * 2) for q in fs[-1]])
    B.add('wool', vs, fs, uvs, rv(), smooth=True)
    ak.beam(B, 'boards', (-.95, Y - R + .02, 1.77), (-.95, Y - R - .14, 1.8), .03, .03, rv(), rng, c=.005)
    # herbs and dried fish hanging from the purlins
    for k in range(10):
        y_ = (1.9 if k % 2 else -1.9); x_ = -3.6 + k * .62 + rng.normal(0, .1); ztop = zb(y_) - .26
        drop = rng.uniform(.3, .6); tip = Vector((x_, y_, ztop - drop))
        ak.beam(B, 'linen', (x_, y_, ztop), tip + Vector((0, 0, .02)), .006, .006, rv(), rng, c=.001, up=Vector((1, 0, 0)))
        if k % 3 == 2:
            for f in range(3): ak.lathe_into(B, 'char', [(0, 0), (.025, .03), (.04, .12), (.03, .26), (.0, .3)], Matrix.Translation(tip + Vector((f * .07 - .07, 0, -.3))), rv(), n=8)
        else:
            for f in range(14):
                d = Vector((rng.normal(0, .25), rng.normal(0, .25), -1)).normalized() * rng.uniform(.22, .38)
                ak.beam(B, 'herbs', tip, tip + d, .01, .01, rv(), rng, c=.002, up=Vector((1, 0, 0)))
    # by the hearth: a fur on the floor, two stump stools, split firewood heaped, a basket, sacks
    hx, hy = HEARTH
    c = Vector((hx - .2, hy - 1.0, FLOOR + .01)); vs, fs, uvs = [], [], []; n = 9; ph = rng.uniform(0, 9)
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = (i / n - .5) * 1.4, (j / n - .5) * .9; k_ = 1 - .25 * (abs(2 * u / 1.4) ** 4 + abs(2 * v / .9) ** 4)
            vs.append(c + Vector((u * k_, v, .02 + .015 * noise.noise(Vector((u * 4, v * 4, ph))))))
    for j in range(n):
        for i in range(n): a = j * (n + 1) + i; fs.append((a, a + 1, a + n + 2, a + n + 1)); uvs.append([(vs[q].x, vs[q].y) for q in fs[-1]])
    B.add('fur', vs, fs, uvs, rv(), smooth=True)
    for q in ((hx - 1.15, hy - 1.0), (hx + 1.9, hy + .95)): objs += ak.scan('wooden_stool_02', at=(q[0], q[1], FLOOR), rz=rng.uniform(0, 6), scale=2.2)
    objs += ak.scan('ceramic_pot', at=(hx - 1.6, hy + .55, FLOOR), rz=rng.uniform(0, 6), scale=.7)
    for k in range(16):
        q = Vector((hx + Lh_ / 2 + .55 + rng.normal(0, .15), hy + .55 + rng.normal(0, .12), FLOOR + .06 + (k // 5) * .1)); a = rng.normal(.0, .25)
        d = Vector((math.cos(a), math.sin(a), 0)) * .25
        ak.split_log(B, 'firewood', q - d, q + d, rng.uniform(.05, .08), rv(), rng)
    objs += ak.scan('wicker_basket_01', at=(-3.6, Y - R - .45, .62), rz=.3, scale=1.3)
    hes = ak.photo_material('hessian', 'hessian_230', tint=(.42, .39, .35), sat=.3, val=.6, frost=0, wet=0, normal=1.6)
    for k, q in enumerate(((-.95, -Y + R + .5), (-.45, -Y + R + .42), (-3.9, Y - R - .4))):   # sacks: cloth-simulated, tied at the neck
        objs.append(ak.cloth_sack(f'sack{k}', Vector((q[0], q[1], .62)), .22, rng.uniform(.5, .62), int(rng.integers(999)), hes))
    for k, q in ():
        hs_ = rng.uniform(.5, .62); prof = [(0, 0), (.18, 0), (.24, .1), (.25, hs_ * .45), (.2, hs_ * .78), (.08, hs_ * .93), (.045, hs_ * .96), (.05, hs_ * 1.02), (.09, hs_ * 1.1), (.0, hs_ * 1.08)]
        M = Matrix.Translation((q[0], q[1], .61)) @ Matrix.Rotation(rng.normal(0, .12), 4, 'X') @ Matrix.Rotation(rng.uniform(0, 6), 4, 'Z') @ Matrix.Diagonal((1.15, .85, 1, 1))
        ph_ = rng.uniform(0, 50)
        def slump(q, a, hs_=hs_, ph_=ph_):                                   # cloth: lumpy, creased into folds towards the neck, sagging
            f = q.z / hs_; r_ = q.xy.length
            k = 1 + .09 * noise.noise(Vector((q.x * 6, q.y * 6, q.z * 6 + ph_))) + .07 * math.sin(a * 9 + ph_) * max(0, f - .45) * 2
            return Vector((q.x * k, q.y * k, q.z * (1 - .12 * (r_ / .25) ** 2 * (1 - f)))) + Vector((.05 * f * f, 0, 0))
        ak.lathe_into(B, 'hessian', prof, M, rv(), n=28, tex=.4, deform=slump)
        ak.lathe_into(B, 'linen', [(.05, hs_ * .93), (.06, hs_ * .95), (.06, hs_ * .99), (.05, hs_ * 1.0)], M, rv(), n=12)
    # on the back wall: pelts on pegs, a bow, a coil of rope, an axe
    for k, x_ in enumerate((-3.6, -2.7, -1.3)):
        c = Vector((x_, -Y + R + .06, 2.2)); vs, fs, uvs = [], [], []; w_, h_ = rng.uniform(.24, .42), rng.uniform(.42, .66); ph = rng.uniform(0, 99)
        N, m = 72, 8
        def rim(t):                                                        # a stretched hide: body, four legs, the neck up, a tail down, ragged
            r_ = 1 + .12 * noise.noise(Vector((math.cos(t) * 3, math.sin(t) * 3, ph)))
            for la in (math.radians(35), math.radians(145), math.radians(215), math.radians(325)): r_ += .42 * math.exp(-((math.atan2(math.sin(t - la), math.cos(t - la))) / .14) ** 2)
            r_ += .22 * math.exp(-((math.atan2(math.sin(t - math.pi / 2), math.cos(t - math.pi / 2))) / .2) ** 2) + .45 * math.exp(-((math.atan2(math.sin(t + math.pi / 2), math.cos(t + math.pi / 2))) / .07) ** 2)
            return r_
        vs.append(c + Vector((0, .05, -h_))); 
        for j in range(1, m + 1):
            for i in range(N):
                t = 2 * math.pi * i / N; k = j / m; r_ = rim(t) * k
                q = Vector((math.cos(t) * r_ * w_, .02 + .05 * (1 - k * k) + .015 * noise.noise(Vector((math.cos(t) * k * 4, math.sin(t) * k * 4, ph))), -h_ + math.sin(t) * r_ * h_))
                q.z -= .07 * (1 - abs(math.cos(t))) * k * max(0, math.sin(t)) * 1.5   # sags between the two nails at the top
                q.y += .03 * k ** 3 * (1 + math.sin(t * 3 + ph))                          # the edges curl off the wall
                vs.append(c + q)
        for i in range(N): fs.append((0, 1 + i, 1 + (i + 1) % N)); uvs.append([(vs[q].x * 2, vs[q].z * 2) for q in fs[-1]])
        for j in range(m - 1):
            for i in range(N):
                a = 1 + j * N + i; b = 1 + j * N + (i + 1) % N; fs.append((a, b, b + N, a + N)); uvs.append([(vs[q].x * 2, vs[q].z * 2) for q in fs[-1]])
        B.add('fur', vs, fs, uvs, rv(), smooth=True)
        ak.beam(B, 'boards', (x_, -Y + R - .02, 2.18), (x_, -Y + R + .14, 2.2), .03, .03, rv(), rng, c=.005)
    bow = [Vector((-.4 + .8 * t, -Y + R + .08 + .18 * math.sin(math.pi * t), 1.0 + .9 * t)) for t in np.linspace(0, 1, 9)]
    objs.append(trees.tubes('bow', [(bow, [.012 + .01 * math.sin(math.pi * t) for t in np.linspace(0, 1, 9)])], ak.photo_material('bowwood', 'rough_wood', tint=(.5, .35, .2), sat=.6, val=.6, frost=0, wet=0)))
    objs.append(trees.tubes('bowstring', [([bow[0], bow[-1]], [.002, .002])], viking.rope_material()))
    coil = [Vector((.35 + .14 * math.cos(a), -Y + R + .1 + .02 * math.sin(a * 7), 1.55 + .2 * math.sin(a))) for a in np.linspace(0, 2 * math.pi * 3.2, 80)]
    objs.append(trees.tubes('ropecoil', [(coil, [.012] * len(coil))], viking.rope_material()))
    objs += ak.scan('hatchet', at=(.95, -Y + R + .06, 1.3), rz=math.pi / 2, tilt=(0, .15), scale=1.3)
    # straw strewn on the floor along the platforms and by the door
    for c in range(16):                                                    # in drifts against the platforms' fronts and in the door's corners
        side = rng.choice([-1, 1]); cc = Vector((rng.uniform(-X + .5, X - .5), side * (Y - R - 1.2), FLOOR))
        if c < 3: cc = Vector((rng.choice([-.6, .6]), Y - R - .25, FLOOR))
        for k in range(int(rng.integers(18, 40))):
            q = cc + Vector((rng.normal(0, .22), -side * abs(rng.normal(0, .12)) if c >= 3 else rng.normal(0, .15), .004 + k * .0012))
            a = rng.uniform(0, 2 * math.pi); d = Vector((math.cos(a), math.sin(a), rng.uniform(0, .06))) * rng.uniform(.08, .2)
            ak.beam(B, 'straw', q, q + d, .004, .003, rv(), rng, c=.0008)
    return objs

def roof_and_snow(rng):
    objs = []; ca, sa = math.cos(PITCH), math.sin(PITCH); top = .035 + .14
    for sy in (-1, 1):
        o = Vector((-X - GABLE, 0, zb(0) + top)); v = Vector((0, sy * ca, -sa))
        holes = [(LJORE[0] + X + GABLE, LJORE[1] + X + GABLE, LJORE[2], LJORE[3])] if sy < 0 else []
        holes = [(h[0] - .25, h[1] - .25, h[2], h[3]) for h in holes]
        objs.append(ak.roof_snow(f'roofsnow.{sy}', o + Vector((.25, 0, 0)), Vector((1, 0, 0)), v, 2 * (X + GABLE) - .5, (Y + EAVE) / ca - .02, .32, rng, lip=.2, droop=.1, holes=holes))   # inset: boards, turf and wind boards show
        e = Y + EAVE + .06
        for a_, b_ in ([(-1.4, 1.7)] if sy > 0 else [(.6, 2.9)]):           # only where heat escapes: over the door and lantern, over the hearth
            ic = ak.icicles(f'eaveice.{sy}.{a_}', (a_, sy * e, zb(e) - .02), (b_, sy * e, zb(e) - .02), rng, every=.1, lmax=.45, gaps=.6)
            if ic: objs.append(ic)

    tw = Vector((2.85, Y + .16, .3 + 9 * .15 + .02))                       # a little snow on the woodpile's top row
    objs.append(ak.roof_snow('woodsnow', tw, Vector((1, 0, 0)), Vector((0, 1, -.05)), X + .1 - 2.85, .45, .1, rng, lip=.04, droop=.03, res=.04, edge=.2, ridge=False))
    return objs

def snow_ground(gr, rng, wind=(.4, -.2), H=.48, reach=1.7, half=(12, 10), res=.08):
    """The snow round the house as a heightfield patch in place of the stage ground under it (no skirt meshes: their
    rims comb and terrace): banked up against the walls, stretched to the lee, a path trodden out from the door."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(gr.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().x) < half[0] - .01 and abs(f.calc_center_median().y) < half[1] - .01], context='FACES')
    bm.to_mesh(gr.data); bm.free(); gr.data.update()
    nx, ny = int(2 * half[0] / res), int(2 * half[1] / res)
    xs, ys = np.meshgrid(np.linspace(-half[0], half[0], nx + 1), np.linspace(-half[1], half[1], ny + 1))
    qx, qy = np.abs(xs) - (X + .4), np.abs(ys) - (Y + .4)
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)     # signed distance to the footprint
    w = np.array(wind) / np.linalg.norm(wind); lee = (xs * w[0] + ys * w[1]) / np.hypot(xs, ys).clip(.1)
    R = reach * (1 + .9 * np.clip(lee, 0, 1) - .35 * np.clip(-lee, 0, 1))
    nz = np.array([[noise.noise(Vector((x * .45, y * .45, 3.3))) for x in xs[0]] for y in ys[:, 0]])
    h = H * (1 + .3 * nz) * (1 - kit.smoothstep(0, 1, d / R)) ** 2.2 * (.85 + .15 * kit.smoothstep(0, .55, d))   # less right under the eaves
    path = (ys > Y) & (np.abs(xs) < 1.6)
    h = np.where(path, h * kit.smoothstep(.7, 1.5, np.abs(xs)) - .06 * (1 - kit.smoothstep(.3, .9, np.abs(xs))), h)   # trodden down along the door's path
    for k in range(40):                                                    # footprints along the path, the snow pressed down in them
        fy = Y + .6 + k * .33; fx = (.14 if k % 2 else -.14) + .08 * math.sin(k * .7)
        g = np.exp(-(((xs - fx) / .07) ** 2 + ((ys - fy) / .13) ** 2)); h = h - .05 * g
    fine = np.array([[noise.noise(Vector((x * 2.2, y * 2.2, 7.7))) for x in xs[0]] for y in ys[:, 0]])
    edge = kit.smoothstep(0, 1.5, np.minimum(half[0] - np.abs(xs), half[1] - np.abs(ys)))
    z = (h + .025 * fine) * edge
    z = np.where(d < -.05, -.05, z)
    vs = np.stack([xs, ys, z], -1).reshape(-1, 3); fs = []
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new('snowground'); me.from_pydata(vs.tolist(), [], fs); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(fs), bool)); me.update(); me.materials.append(vg.ground_material())
    return bpy.data.objects.new('snowground', me)

def fire(rng):
    """Split logs burning in the hearth, coals, flame cards, a warm light that does not light its own wood; a cool
    beam down through the smoke hole; warm smoky haze filling the room."""
    hx, hy = HEARTH; objs = []; B = ak.Build()
    for k in range(5):
        a = rng.uniform(-.5, .5) + (k % 2) * math.pi / 2 * .4; c = Vector((hx + rng.normal(0, .15), hy + rng.normal(0, .08), FLOOR + .07 + k * .03)); d = Vector((math.cos(a), math.sin(a), rng.normal(0, .15))) * .32
        ak.log(B, 'char', c - d, c + d, rng.uniform(.05, .07), .5, rng, n=7, rings=2)
    objs += B.build('hearthwood', dict(char=[viking.char_material(), viking.char_material()]))
    acc = trees.Acc()
    for k in range(24):
        q = Vector((hx + rng.normal(0, .25), hy + rng.normal(0, .1), FLOOR + .04)); acc.blob(q, rng.uniform(.03, .06), int(rng.integers(999)), flat=.6, subdiv=1, rough=.4)
    objs.append(acc.build('hearthcoals', viking.coal_material()))
    objs.append(ak.fire_volume('hearthfire.vol', (hx, hy, FLOOR + .04), 1.0, .5, .9, seed=3))   # an emitting volume: soft tongues
    Lf = bpy.data.lights.new('hearthfire', 'POINT'); Lf.energy = 950; Lf.color = (1, .42, .12); Lf.shadow_soft_size = .1
    lo = bpy.data.objects.new('hearthfire', Lf); lo.location = (hx, hy, FLOOR + .55); objs.append(lo)
    # the smoke-hole shaft: a thicker column of haze down the beam, lit by the cold light only (the fire skips it)
    ca, sa = math.cos(PITCH), math.sin(PITCH); lc0 = Vector(((LJORE[0] + LJORE[1]) / 2, -(LJORE[2] + LJORE[3]) / 2 * ca, zb((LJORE[2] + LJORE[3]) / 2 * ca)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.24, depth=lc0.z - FLOOR, location=(lc0.x, lc0.y + .25, (lc0.z + FLOOR) / 2)); sh_ = bpy.context.active_object; sh_.name = 'shaft'
    sh_.rotation_euler = (math.radians(-6), 0, 0); bpy.context.scene.collection.objects.unlink(sh_)
    msh = bpy.data.materials.new('shaft'); msh.use_nodes = True; nt_ = msh.node_tree; nt_.nodes.clear(); vo = nt_.nodes.new('ShaderNodeVolumeScatter'); vo.inputs['Density'].default_value = .02
    oo = nt_.nodes.new('ShaderNodeOutputMaterial'); nt_.links.new(vo.outputs[0], oo.inputs['Volume']); sh_.data.materials.append(msh); objs.append(sh_)
    try:
        rc = bpy.data.collections.new('hearthwood'); [rc.objects.link(o) for o in objs if o.name.startswith(('hearthwood', 'hearthcoals', 'shaft'))]
        lo.light_linking.receiver_collection = rc
        for co_ in rc.collection_objects: co_.light_linking.link_state = 'EXCLUDE'
    except Exception as e: print('light linking unavailable:', e, flush=True)
    ca, sa = math.cos(PITCH), math.sin(PITCH); lc = Vector(((LJORE[0] + LJORE[1]) / 2, -(LJORE[2] + LJORE[3]) / 2 * ca, zb((LJORE[2] + LJORE[3]) / 2 * ca) + .6))
    Ls = bpy.data.lights.new('ljore', 'AREA'); Ls.energy = 2500; Ls.color = (.72, .83, 1.0); Ls.size = .55; Ls.spread = math.radians(10)
    ls = bpy.data.objects.new('ljore', Ls); ls.location = lc; ls.rotation_euler = (math.radians(-12), 0, 0); objs.append(ls)
    Ld = bpy.data.lights.new('doorday', 'AREA'); Ld.energy = 110; Ld.color = (.72, .83, 1.0); Ld.shape = 'RECTANGLE'; Ld.size = .95; Ld.size_y = 1.9   # cold daylight in through the door
    ld = bpy.data.objects.new('doorday', Ld); ld.location = (0, Y + .7, 1.45); ld.rotation_euler = (math.radians(-90), 0, 0); objs.append(ld)
    # a thin plume out of the smoke hole
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.6, depth=5, location=(lc.x, lc.y + .3, lc.z + 2.0)); smo = bpy.context.active_object; smo.name = 'smoke'
    bpy.context.scene.collection.objects.unlink(smo)
    msm = bpy.data.materials.new('smoke'); msm.use_nodes = True; nt = msm.node_tree; nt.nodes.clear(); L = nt.links.new
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); pv = nt.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = (.55, .55, .58, 1)
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.2; nz.inputs['Detail'].default_value = 4.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    gr_ = nt.nodes.new('ShaderNodeTexGradient'); gr_.gradient_type = 'SPHERICAL'; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / .6, 1 / .6, 1 / 2.5); L(tc.outputs['Object'], mp.inputs['Vector']); L(mp.outputs['Vector'], gr_.inputs['Vector'])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(nz.outputs['Fac'], mu.inputs[0]); L(gr_.outputs['Fac'], mu.inputs[1])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .15; mr.inputs['From Max'].default_value = .5; mr.inputs['To Max'].default_value = .6; L(mu.outputs[0], mr.inputs['Value'])
    L(mr.outputs['Result'], pv.inputs['Density']); L(pv.outputs[0], o_.inputs['Volume']); smo.data.materials.append(msm); smo.rotation_euler = (math.radians(-12), 0, 0); objs.append(smo)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 2.2)); hz = bpy.context.active_object; hz.name = 'haze'; hz.scale = (2 * X - .3, 2 * Y - .3, 3.8)
    bpy.context.scene.collection.objects.unlink(hz)
    m = bpy.data.materials.new('haze'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); v_ = nt.nodes.new('ShaderNodeVolumeScatter'); v_.inputs['Color'].default_value = (.9, .85, .8, 1)
    v_.inputs['Density'].default_value = .006; v_.inputs['Anisotropy'].default_value = .35; nt.links.new(v_.outputs[0], o_.inputs['Volume']); hz.data.materials.append(m)
    objs.append(hz)
    # the lantern by the door, outside
    Ll = bpy.data.lights.new('lantern', 'POINT'); Ll.energy = 60; Ll.color = (1, .55, .22); Ll.shadow_soft_size = .05
    ll = bpy.data.objects.new('lantern', Ll); ll.location = (DOOR[1] + .55, Y + .45, 2.0); objs.append(ll)
    Bl = ak.Build(); lr = np.random.default_rng(9)
    objs += ak.scan('wooden_lantern_01', at=(ll.location.x, ll.location.y, 1.78), rz=.4)
    ak.beam(Bl, 'iron', (ll.location.x, Y + .02, 2.3), (ll.location.x, ll.location.y, 2.3), .02, .02, .5, lr, c=.003)
    ak.beam(Bl, 'iron', (ll.location.x, ll.location.y, 2.3), (ll.location.x, ll.location.y, 2.17), .01, .01, .5, lr, c=.002, up=Vector((1, 0, 0)))
    objs += Bl.build('lantern', dict(iron=viking.iron_material()))
    objs.append(viking.flame_cards('lanternflame', Vector((ll.location.x, ll.location.y, 1.86)), .04, .1, 3))
    return objs

VIEWS = [('station', (8, 22, 5), (0, 0, 2.5), 32), ('door', (3.2, 8.5, 1.8), (0, 2.6, 1.5), 28),
         ('start', (0, -2.2, 1.7), (0, 3, 1.55), 20, -1.4), ('inside', (.45, 1.35, 1.65), (-2.7, -1.3, .9), 20, -1.4)]

CLOSE = [('wood', (3.0, Y + 2.0, 1.2), (3.65, Y + .4, .95), 35), ('gable', (7.8, 3.6, 5.2), (X + GABLE, 0, ZE + 1.6), 35),
         ('eave', (.9, Y + 2.2, 2.3), (0, Y + .5, 2.75), 28), ('footing', (-2.2, Y + 1.7, .55), (-1.6, Y, .25), 35),
         ('hearth', (.2, -1.7, 1.35), (1.75, -.1, .35), 24, -1.4), ('table', (-1.0, -1.3, 1.45), (-2.3, -.05, .8), 30, -1.4)]

if MODE == 'close':
    MODE = 'sheet'; VIEWS = CLOSE
if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    seed = int(ARGS[2] if MODE == 'one' and len(ARGS) > 2 else ARGS[1] if MODE == 'sheet' and len(ARGS) > 1 else 1)
    gr, cam = ak.stage(sc, flat=22, sun_az=115.0, sun_el=13.0, sun_energy=6.0, fog=.004)
    objs = build(seed) + [snow_ground(gr, np.random.default_rng(seed + 5))]
    objs += ak.trees_around(seed, 12, 45, 26, avoid=[(8, 22, 9), (3, 9, 5), (0, 0, 9)], fixed=[(-2.5, 15), (2.8, 21), (-6, 26)])
    ak.link(sc, objs)
    print('house', seed, len(objs), 'objects', sum(len(o.data.polygons) for o in objs if o.type == 'MESH'), 'faces', flush=True)
    if MODE == 'one':
        v = [x for x in VIEWS + CLOSE if x[0] == ARGS[1]]
        ak.shoot(sc, cam, v, os.path.join(ak.OUT, f'house_{ARGS[1]}_{seed}.png'), cols=1, size=(1920, 864))
    else: ak.shoot(sc, cam, VIEWS, os.path.join(ak.OUT, f'house_{"close" if VIEWS is CLOSE else "sheet"}_{seed}.png'), cols=2, size=(960, 432))
