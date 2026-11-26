# The tower forge (stage 6, station 'tower' = Systems): an old round tower of dark granite at the foot of the gorge's
# cliff, its crown ruined, a great breach torn in its north-east side (the film flies in through it at 21 m), an arch
# west onto the broken bridge and one east towards the hall cut into the cliff. Inside, the tower is the forge's
# chimney: the forge glowing on a stone floor 6 m up, an anvil on a stump, a quench trough, bellows, a tool rack, a
# treadwheel hoist; stone steps spiral up the wall and break off at the breach; timber galleries, half fallen.
# Our own design (BRIEF.md, Architecture). Local frame: the tower's centre at its foot, z up; the blockout's (TX, TY, tz).
#
#   blender -b -P tower.py -- sheet [seed]          # 4 views on one sheet (out/arch/tower_sheet_<seed>.png)
#   blender -b -P tower.py -- one <view> [seed]     # one view, 1920 x 864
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

H, TW = 10.0, 3.2                  # a square tower: outer half size, wall thickness (Midgard: square, blocky, massive)
C = H - TW / 2                      # the walls' centre lines
RI = H - TW                         # inner half size (the forge's rack hangs on the inner face)
FLOOR, PLINTH = 6.0, 4.0
BREACH = (C - 4.66, 21.0, 4.3, 9.5) # on the north wall: s of its centre, z of its centre, half width, half height
DOOR = (2.1, FLOOR, FLOOR + 5.2)    # half width, sill, lintel underside (west onto the bridge, east into the hall)
TURRET = (-H - 1.2, -H + 3.0, 3.0, 1.2)   # the stair tower on the south-west: centre x, y, half size, wall thickness
HALL = (H - 1.0, H + 32.0, 8.0, 1.6, 17.0)  # x0, x1, half width, wall thickness, eaves
WALLS = {'north': ((C, C), (-C, C)), 'west': ((-C, C), (-C, -C)), 'south': ((-C, -C), (C, -C)), 'east': ((C, -C), (C, C))}   # outer face on the right

def build(seed):
    rng = np.random.default_rng(seed); objs = []; ph = rng.uniform(0, 100); recs = []; L = 2 * C
    B = ak.Build(inside=lambda V: ((np.abs(V[:, 0]) < RI + .2) & (np.abs(V[:, 1]) < RI + .2)).astype(float))
    def crown(name):
        def f(s):
            t = 40 + 2.5 * noise.noise(Vector((s * .35, ph, hash(name) % 97))) + 1.2 * noise.noise(Vector((s * 1.3, ph + 3, hash(name) % 89)))
            if name == 'north': t -= 16 * math.exp(-((s - BREACH[0]) / 3.4) ** 2)
            if name == 'west': t -= 13 * math.exp(-((s - L) / 4.5) ** 2)
            if name == 'south': t -= 13 * math.exp(-(s / 4.5) ** 2)
            if name == 'east': t -= 6 * math.exp(-((s - L) / 3.0) ** 2)
            return t
        return f
    def cutter(name):
        def f(layer, s, z, R):
            if layer == 1 and z < FLOOR - .3: return True                 # no inner face below the floor
            if name != 'north': return False
            grow = (1.0, 1.15, 1.08)[layer]
            e = ((s - BREACH[0]) / (BREACH[2] * grow)) ** 2 + ((z - BREACH[1]) / (BREACH[3] * grow)) ** 2 + .4 * noise.noise(Vector((s * .5, z * .5, ph + layer)))
            return e < 1
        return f
    slits = {'west': [(4.0, .17, 14, 15.6), (12.8, .17, 25, 26.6)], 'south': [(5.0, .17, 13, 14.6), (12.0, .17, 24, 25.6), (8.4, .17, 31, 32.6)],
             'east': [(4.0, .17, 19, 20.6), (13.0, .17, 28, 29.6)], 'north': [(13.6, .17, 14, 15.6), (13.0, .17, 31, 32.6)]}
    doors = {'west': [(C, DOOR[0], DOOR[1], DOOR[2] + 1.2)], 'east': [(C, DOOR[0], DOOR[1], DOOR[2] + 1.2)]}
    batter = lambda z: max(0.0, 10 - z) * math.tan(math.radians(10))
    for name, (p0, p1) in WALLS.items():
        holes = doors.get(name, []) + [(sc, hw_, z0, z1 + .45) for (sc, hw_, z0, z1) in slits.get(name, [])]
        recs += ak.stone_wall(B, rng, p0, p1, TW, PLINTH, 44.0, top=crown(name), cut=cutter(name), holes=holes, ext=TW / 2, batter=batter,
                              skin=(1.0, .8), course=(.55, .95), length=(1.1, 2.4), chamfer=.08)
        q0, q1 = Vector(p0) * ((C + .6) / C), Vector(p1) * ((C + .6) / C)        # the plinth: a broader foot of huge blocks
        recs += ak.stone_wall(B, rng, q0, q1, TW + 1.2, -1.0, PLINTH, holes=[], ext=(TW + 1.2) / 2 + .6, skin=(1.3, .9), course=(1.0, 1.4), length=(1.6, 3.0), chamfer=.1)
        b0, b1 = Vector(p0) * ((C + .35) / C), Vector(p1) * ((C + .35) / C)      # a projecting band at mid height, broken where the wall is
        recs += ak.stone_wall(B, rng, b0, b1, TW + .7, 22.0, 22.6, top=crown(name), cut=cutter(name), ext=(TW + .7) / 2 + .35, skin=(1.0, .8), course=(.6, .6), length=(1.4, 2.4), chamfer=.08)
        for (sc, hw_, z0, z1) in doors.get(name, []):
            ak.lintel_opening(B, rng, p0, p1, TW, sc, hw_, z0, z1 - 1.2, lintel_h=1.2)
            M = Matrix.Translation(Vector(p0).lerp(Vector(p1), sc / L).to_3d() + Vector((0, 0, z0 - .12))) @ Matrix.Rotation(math.atan2(p1[1] - p0[1], p1[0] - p0[0]), 4, 'Z')
            ak.cbox(B, 'stone', M, (2 * hw_ + .3, TW + .3, .24), .03, rng.uniform(), rng, tex=1.6, jitter=.01, chips=2, chip=(.05, .15))   # the threshold slab
        for (sc, hw_, z0, z1) in slits.get(name, []):
            ak.lintel_opening(B, rng, p0, p1, TW, sc, hw_, z0, z1, frame=False, lintel_h=.45)
    # the stair tower on the south-west corner, square, taller than the broken crown beside it
    tx, ty, th_, tt = TURRET; tc = th_ - tt / 2
    tw = {'n': ((tx + tc, ty + tc), (tx - tc, ty + tc)), 'w': ((tx - tc, ty + tc), (tx - tc, ty - tc)), 's': ((tx - tc, ty - tc), (tx + tc, ty - tc)), 'e': ((tx + tc, ty - tc), (tx + tc, ty + tc))}
    for name, (p0, p1) in tw.items():
        ttop = lambda s, name=name: 45 + 2 * noise.noise(Vector((s * .5, ph + 11, hash(name) % 31))) - (7 * math.exp(-(s / 2.0) ** 2) if name == 'n' else 0)
        tsl = [(2 * tc * (.3 + .4 * (k % 2)), .14, 9 + 4.5 * k, 10.4 + 4.5 * k) for k in range(8)] if name in ('w', 's') else []
        recs += ak.stone_wall(B, rng, p0, p1, tt, -1.0, 48.0, top=ttop, holes=[(a, b, c_, d_ + .4) for (a, b, c_, d_) in tsl], ext=tt / 2, batter=lambda z: max(0.0, 6 - z) * .12,
                              skin=(.55, .55), course=(.5, .85), length=(.9, 1.8), chamfer=.06)
        for (a, b, c_, d_) in tsl: ak.lintel_opening(B, rng, p0, p1, tt, a, b, c_, d_, frame=False, lintel_h=.4)
    # the hall: stone walls on the east, square windows under lintels with ochre frames, half its roof fallen in
    x0, x1, hw, T, eave = HALL; zf = FLOOR
    def wtop(s, L_):
        f = s / L_; return eave - 6.5 * kit.smoothstep(.55, .95, f) * (.6 + .4 * noise.noise(Vector((s * .3, ph, 5.0)))) + .6 * noise.noise(Vector((s * .8, ph, 6.0)))
    wins = lambda L_: [(4.5 * k + 2.25, .85, zf + 3.6, zf + 7.0) for k in range(int(L_ / 4.5))]
    for (p0, p1) in (((x1, hw), (x0, hw)), ((x0, -hw), (x1, -hw))):
        L_ = abs(x1 - x0)
        def wt(s, L_=L_, rev=(p0[0] > p1[0])): return wtop(L_ - s if rev else s, L_)
        recs += ak.stone_wall(B, rng, p0, p1, T, -1.0, eave, top=wt, holes=[(a, b, c_, d_ + .9) for (a, b, c_, d_) in wins(L_)], ext=T / 2, length=(1.0, 2.2), course=(.55, .9), chamfer=.07,
                              batter=lambda z: max(0.0, 5 - z) * .12)
        for (sc, half, zb_, zs) in wins(L_):
            if zs + 1.0 < wt(sc): ak.lintel_opening(B, rng, p0, p1, T, sc, half, zb_, zs, lintel_h=.9)
    gtop = lambda s: eave + 1.5 + 2.0 * noise.noise(Vector((s * .4, ph, 8.0))) + 2.5 * math.exp(-((s - hw * 1.3) / 2.0) ** 2)   # the gable mostly fallen, one stub standing
    recs += ak.stone_wall(B, rng, (x1, -hw), (x1, hw), T, -1.0, eave + 6, top=gtop, holes=[(hw, 1.4, zf + 3, zf + 8.5)], ext=T / 2, length=(1.0, 2.2), course=(.55, .9), chamfer=.07)
    ak.lintel_opening(B, rng, (x1, -hw), (x1, hw), T, hw, 1.4, zf + 3, zf + 7.6, lintel_h=.9)
    for k in range(int((x1 - x0) / 9.0) + 1):                              # buttresses at every other bay, stepped back twice
        bx = x0 + 9.0 * k + 9.0
        if bx > x1 - 1: continue
        for sy in (-1, 1):
            z = 0.0; ztop = eave - rng.uniform(4.5, 6.5)
            while z < ztop:
                hc = rng.uniform(.6, .9); dep = 2.0 if z < 5 else 1.4 if z < 9 else .9
                ak._block(B, 'stone', Matrix.Translation((bx, sy * (hw + T / 2 + dep / 2 - .1), z + hc / 2)), 0, 1.4, dep, hc, .2 + .5 * rng.random(), .07, rng); z += hc
    for xx in np.arange(x0 + .4, x1 - .2, .9):                              # the hall floor: flags sunk and tilted, some lifted out
        for yy in np.arange(-hw + T / 2 + .4, hw - T / 2 - .2, .9):
            if rng.random() < .04: continue
            ak.cbox(B, 'flags', Matrix.Translation((xx + rng.normal(0, .04), yy + rng.normal(0, .04), zf - .1 - abs(rng.normal(0, .025)))) @ Matrix.Rotation(rng.normal(0, .06), 4, 'Z') @ Matrix.Rotation(rng.normal(0, .025), 4, 'X') @ Matrix.Rotation(rng.normal(0, .025), 4, 'Y'),
                    (.86, .86, .2), .02, rng.uniform(), rng, tex=1.6, jitter=.012, chips=int(rng.integers(0, 3)), chip=(.03, .1))
    gp = math.radians(38); rz = eave + hw * math.tan(gp); inner = hw - T / 2
    trusses = [x0 + 4.5 * k + 4.5 for k in range(int((x1 - x0) / 4.5))]
    for k, tx_ in enumerate(trusses):
        f = (tx_ - x0) / (x1 - x0)
        if f > .62:
            if k % 2: continue
            a0 = rng.uniform(-.5, .5)                                      # a truss come down, lying at a slant across the floor
            ak.beam(B, 'timber', (tx_ - 1.5, -inner + .5, zf + .4), (tx_ + 1.5 * math.cos(a0), inner - .8, zf + 1.6), .42, .45, rng.uniform(), rng, c=.03, jitter=.02, chips=3)
            continue
        ak.beam(B, 'timber', (tx_, -hw, eave - .5), (tx_, hw, eave - .5), .42, .5, rng.uniform(), rng, c=.03, jitter=.015, chips=2)
        for sy in (-1, 1):
            if sy > 0 and .3 < f < .62 and rng.random() < .6:              # a snapped rafter, its broken end hanging into the hall
                mid = Vector((tx_, sy * hw * .45, eave + hw * .55 * math.tan(gp)))
                ak.beam(B, 'timber', (tx_, sy * hw, eave - .3), mid, .36, .42, rng.uniform(), rng, c=.03, jitter=.02, chips=3, up=Vector((0, -sy * math.sin(gp), math.cos(gp))))
                ak.beam(B, 'timber', mid + Vector((rng.normal(0, .2), -.1, -.1)), mid + Vector((rng.normal(0, .4), -.9, -2.6)), .34, .4, rng.uniform(), rng, c=.03, jitter=.02, chips=3)
                continue
            ak.beam(B, 'timber', (tx_, sy * hw, eave - .3), (tx_, 0, rz - .1), .36, .42, rng.uniform(), rng, c=.03, jitter=.015, chips=1, up=Vector((0, -sy * math.sin(gp), math.cos(gp))))
        ak.beam(B, 'timber', (tx_, 0, eave - .3), (tx_, 0, rz - .2), .32, .32, rng.uniform(), rng, c=.03, up=Vector((1, 0, 0)))
    xb = x0 + (x1 - x0) * .6
    for sy in (-1, 1):                                                     # boards on the part still roofed; the north slope holed through
        up = Vector((0, sy * math.sin(gp), math.cos(gp)))
        for xx in np.arange(x0 - .3, xb, .3):
            holed = sy > 0 and (noise.noise(Vector((xx * .25, ph, 2.0))) > .05 or xx > x0 + (x1 - x0) * .35)
            if holed and rng.random() < .85: continue
            ln = 1.0 if not holed else rng.uniform(.2, .6)
            ak.beam(B, 'boards', (xx, 0, rz + .12), Vector((xx, 0, rz + .12)).lerp(Vector((xx, sy * (hw + .6), eave - .6 * math.tan(gp) + .12)), ln), .29, .06, rng.uniform(), rng, c=.008, up=up, jitter=.006)
        if sy < 0:
            objs.append(ak.roof_snow('hallsnow', Vector((x0 - .3, 0, rz + .16)), Vector((1, 0, 0)), Vector((0, sy * math.cos(gp), -math.sin(gp))), xb - x0 + .2, (hw + .6) / math.cos(gp), .3, rng, lip=.22, droop=.1, edge=.6, ridge=False))
    for k in range(40):                                                    # roof debris on the hall floor under the holes
        q = Vector((rng.uniform(x0 + 4, x1 - 3), rng.uniform(-inner + .6, inner - .6), zf + .1)); a = rng.uniform(0, 6.3); ln = rng.uniform(.8, 2.6)
        ak.beam(B, 'boards', q, q + Vector((math.cos(a) * ln, math.sin(a) * ln, rng.uniform(0, .5))), .28, .06, rng.uniform(), rng, c=.008, jitter=.01)
    # rubble: a cone under the breach outside, a heap inside, round the fallen south-west corner, in the hall's far end
    bx_, by_ = C - BREACH[0], H
    for (c, R_, H_, n) in (((bx_, by_ + 4.5, 0), 7.0, 2.8, 260), ((bx_ * .8, RI - 2.4, FLOOR), 2.8, 1.3, 70), ((-H - 2, -H - 2, 0), 5.5, 2.2, 150), ((x1 - 5, 2, zf), 4.5, 1.8, 110), ((x1 - 9, -4, zf), 3.0, 1.0, 50)):
        ak.rubble(B, 'stone', rng, c, R_, H_, n, size=(.3, 1.2))
        objs.append(snow_cone(f'rubblesnow.{n}', c, R_ * .95, H_ * .75, rng))
    # the tower floor: flags sunk and tilted, ash round the forge
    for xx in np.arange(-RI + .45, RI - .3, .9):
        for yy in np.arange(-RI + .45, RI - .3, .9):
            ak.cbox(B, 'flags', Matrix.Translation((xx + rng.normal(0, .04), yy + rng.normal(0, .04), FLOOR - .1 - abs(rng.normal(0, .03)))) @ Matrix.Rotation(rng.normal(0, .06), 4, 'Z') @ Matrix.Rotation(rng.normal(0, .03), 4, 'X') @ Matrix.Rotation(rng.normal(0, .03), 4, 'Y'),
                    (.86, .86, .2), .02, rng.uniform(), rng, tex=1.6, jitter=.012, chips=int(rng.integers(0, 3)), chip=(.03, .1))
    # steps climbing the inner faces in straight flights, cantilevered; broken off where the breach tore the wall away
    per = 8 * RI; p_, z = 0.0, FLOOR
    while z < 31:
        side, t_ = divmod(p_ % per, 2 * RI); side = int(side)
        o = RI - .9; pos = [Vector((-RI + t_, -o, 0)), Vector((o, -RI + t_, 0)), Vector((RI - t_, o, 0)), Vector((-o, RI - t_, 0))][side]
        ang = [0, math.pi / 2, math.pi, -math.pi / 2][side]
        inb = side == 2 and ((C - pos.x - BREACH[0]) / (BREACH[2] * 1.35)) ** 2 + ((z - BREACH[1]) / (BREACH[3] * 1.25)) ** 2 < 1
        near_door = (side in (1, 3)) and abs(pos.y) < 3.2 and z < DOOR[2] + 2
        if not inb and not near_door and .6 < t_ < 2 * RI - .6:
            ak._block(B, 'stone', Matrix.Translation(pos + Vector((0, 0, z + .15))) @ Matrix.Rotation(ang, 4, 'Z'), 0, .5, 1.9, .3, .25 + .5 * rng.random(), .03, rng)
        p_ += .48; z += .29
    ak.beam_stubs(B, rng, [((-RI, RI - .1, 0), (RI, RI - .1, 0), (0, -1, 0)), ((-RI, -RI + .1, 0), (RI, -RI + .1, 0), (0, 1, 0)),
                           ((-RI + .1, -RI, 0), (-RI + .1, RI, 0), (1, 0, 0)), ((RI - .1, -RI, 0), (RI - .1, RI, 0), (-1, 0, 0))], [10.5, 14.5, 18.5, 26.5, 30.5],
                  skip=lambda q: q.y > RI - 1 and abs(C - q.x - BREACH[0]) < 5.5 and 9 < q.z < 32)
    # one gallery still hanging on the west and south faces at 14.5 m, half its boards gone
    for (a, b, inward) in (((-RI, -RI, 0), (-RI, RI - 2, 0), (1, 0, 0)), ((-RI, -RI, 0), (RI - 2, -RI, 0), (0, 1, 0))):
        a, b, inward = Vector(a), Vector(b), Vector(inward)
        for k in range(int((b - a).length / .62)):
            if rng.random() < .45: continue
            q = a.lerp(b, (k + .5) / int((b - a).length / .62)) + Vector((0, 0, 14.75))
            ak.beam(B, 'boards', q, q + inward * rng.uniform(1.2, 2.1), .58, .06, rng.uniform(), rng, c=.008, jitter=.01)
    # a great beam across the top carrying the hoist; a rope down to a hook
    ak.beam(B, 'timber', (-4.5, -RI - 1.0, 34.0), (-4.5, RI + 1.0, 34.0), .55, .6, rng.uniform(), rng, c=.04, jitter=.012, chips=2)
    objs.append(trees.tubes('hoistrope', [([Vector((-4.5, -1.6, 33.7)), Vector((-4.45, -1.62, 20)), Vector((-4.4, -1.6, 9.8))], [.035, .035, .035])], viking.rope_material()))
    ak.lathe_into(B, 'iron', [(0, -.4), (.18, -.3), (.22, 0), (.12, .25), (0, .3)], Matrix.Translation((-4.4, -1.6, 9.5)), rng.uniform(), n=12)
    objs += forge(B, rng)
    for k, q in enumerate(((x0 + 4, -3.5), (x0 + 4, 3.5))):               # braziers on pillars inside the hall's door
        for o in viking.brazier(40 + k)[0]: o.location += Vector((q[0], q[1], zf)); objs.append(o)
    for a, at, rz_, tl in (('cross_pein_hammer', (1.0, -3.0, FLOOR + .92), .3, (math.pi / 2, 0)), ('sledgehammer_01', (-.3, -2.6, FLOOR), .8, (0, .35)),
                           ('wooden_bucket_02', (4.3, .4, FLOOR), 0.0, (0, 0)), ('picke_dirty_01', (-1.4, -4.6, FLOOR), 2.0, (0, .3))):
        objs += ak.scan(a, at=at, rz=rz_, tilt=tl)
    Lk = bpy.data.lights.new('skyfill', 'AREA'); Lk.energy = 900; Lk.size = 8; Lk.color = (.75, .85, 1.0)   # the open top and the breach let the sky in
    lk = bpy.data.objects.new('skyfill', Lk); lk.location = (0, 0, 36); objs.append(lk)
    stone = ak.photo_material('towerstone', 'lichen_rock', tint=(.62, .68, .78), sat=.3, val=.6, normal=1.3, lichen=.2, frost=.1, soot=.6, spread=(.62, 1.22), streaks=.55)
    mats = dict(stone=stone, stoneb=ak.photo_material('towerbreak', 'lichen_rock', tint=(.72, .75, .8), sat=.2, val=.78, normal=1.5, lichen=0, frost=.05, spread=(.85, 1.1)),
                core=ak.photo_material('rubble', 'lichen_rock', tint=(.5, .48, .46), sat=.35, val=.45, normal=1.6, frost=.3),
                coreb=ak.photo_material('rubble', 'lichen_rock', tint=(.5, .48, .46), sat=.35, val=.45, normal=1.6, frost=.3),
                flags=ak.photo_material('towerflags', 'monastery_stone_floor', tint=(.62, .64, .68), sat=.3, val=.7, normal=1.0, frost=.2, soot=.4),
                timber=[ak.photo_material('towertimber', 'rough_wood', tint=(.5, .48, .45), sat=.3, val=.75, frost=.35, soot=.7, checks=.6), ak.endgrain_material()],
                boards=ak.photo_material('towerboards', 'old_planks_02', tint=(.55, .53, .5), sat=.3, val=.8, frost=.35, soot=.6),
                paint=ak.paint_material(color=(.45, .3, .1)),
                iron=viking.iron_material(), char=[viking.char_material(), viking.char_material()],
                leather=ak.photo_material('leather', 'brown_leather', tint=(.45, .36, .28), sat=.6, val=.6, frost=0, wet=0),
                water=water_material())
    built = B.build(f'tower{seed}', mats); objs += built
    Bf = ak.Build()
    objs += ak.snow_tops([o for o in built if o.name.endswith(('.stone', '.core', '.stoneb'))], recs, rng, depth=.12, skip=lambda p: p.z < 1.0, frag=Bf)
    built += Bf.build(f'towerfrag{seed}', dict(stone=stone)); objs += built[-1:]
    for o in built:
        if o.name.endswith(('.stone', '.stoneb')): ak.weather(o, level=2, amp=.05, size=.35, simple=True)   # uneven faces, hard arrises
    return objs

def snow_cone(name, c, R, H, rng, res=.25):
    """A pillow of snow over a heap: a rounded cone with noise, rubble poking through it."""
    c = Vector(c); n = int(2 * R / res); vs, fs = [], []; ph = rng.uniform(0, 50)
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = -R + 2 * R * i / n, -R + 2 * R * j / n; r = math.hypot(x, y) / R
            h = H * max(0.0, 1 - r) ** 1.2 * (1 + .25 * noise.noise(Vector((x * .6, y * .6, ph)))) + .08 * noise.noise(Vector((x * 2, y * 2, ph + 3)))
            vs.append(c + Vector((x, y, max(h, 0.0) - .05 + .04 * (r < 1))))
    for j in range(n):
        for i in range(n): a = j * (n + 1) + i; fs.append((a, a + 1, a + n + 2, a + n + 1))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(fs), bool)); me.update(); me.materials.append(vg.ground_material())
    return bpy.data.objects.new(name, me)

def water_material():
    def make():
        m = bpy.data.materials.new('troughwater'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (.02, .025, .03, 1); p.inputs['Roughness'].default_value = .05
        return m
    return trees.mat('troughwater', make)

def forge(B, rng):
    """The forge: a waist-high stone hearth with a fire pit, a stone bellows shield, the bellows; an anvil on a buried
    stump; a quench trough; a rack of tongs and hammers; a treadwheel for the hoist."""
    objs = []; fx, fy = 2.6, -1.6
    for i, (dx, dy, sx, sy_, h) in enumerate(((0, 0, 2.8, 1.9, .55), (0, 0, 2.6, 1.7, .85))):   # two courses of dressed blocks
        for k in range(4):
            a = k * math.pi / 2; L = sx if k % 2 == 0 else sy_
            c = Vector((fx + math.cos(a) * (sx / 2 - .2) * (k % 2 == 0), fy + math.sin(a) * (sy_ / 2 - .2) * (k % 2 == 1), FLOOR + (h - .3 if i else .27)))
            M = Matrix.Translation(c) @ Matrix.Rotation(a + math.pi / 2, 4, 'Z')
            ak.cbox(B, 'stone', M, (L, .4, .3 if i else .55), .04, rng.uniform(), rng, tex=1.6, jitter=.008, chips=1)
    ak.cbox(B, 'core', Matrix.Translation((fx, fy, FLOOR + .4)), (2.3, 1.3, .8), .02, rng.uniform(), rng, tex=1.6)
    shield = Vector((fx + 1.55, fy, FLOOR + 1.05))                                  # the bellows shield: a tall slab at one end
    ak.cbox(B, 'stone', Matrix.Translation(shield), (.35, 1.4, 2.1), .05, rng.uniform(), rng, tex=1.6, jitter=.01, chips=1)
    acc = trees.Acc()
    for k in range(40):
        q = Vector((fx + rng.normal(0, .45), fy + rng.normal(0, .3), FLOOR + .86 + rng.uniform(0, .1))); acc.blob(q, rng.uniform(.04, .09), int(rng.integers(999)), flat=.6, subdiv=1, rough=.4)
    objs.append(acc.build('forgecoals', viking.coal_material()))
    objs.append(ak.fire_volume('forgefire.vol', (fx, fy, FLOOR + .84), 1.6, .9, 1.1, seed=7))
    Lf = bpy.data.lights.new('forgefire', 'POINT'); Lf.energy = 1500; Lf.color = (1, .42, .12); Lf.shadow_soft_size = .3
    lo = bpy.data.objects.new('forgefire', Lf); lo.location = (fx, fy, FLOOR + 1.5); objs.append(lo)
    # bellows: two boards with leather between, the nozzle at the shield
    bp = Vector((fx + 2.6, fy, FLOOR + .9))
    for zz, tilt in ((-.2, 0.0), (.25, .18)):
        ak.cbox(B, 'timber', Matrix.Translation(bp + Vector((0, 0, zz))) @ Matrix.Rotation(tilt, 4, 'Y'), (1.6, .9, .06), .01, rng.uniform(), rng, tex=1.0)
    ak.cbox(B, 'leather', Matrix.Translation(bp + Vector((0, 0, .02))) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), (.82, 1.5, .42), .1, rng.uniform(), rng, tex=.5, taper=-.35)
    for dy in (-.35, .35): ak.beam(B, 'timber', bp + Vector((-.8, dy, -.9)), bp + Vector((-.8, dy, -.23)), .1, .1, rng.uniform(), rng, c=.01, up=Vector((1, 0, 0)))
    ak.beam(B, 'timber', bp + Vector((.8, 0, .3)), bp + Vector((1.8, 0, 1.6)), .08, .08, rng.uniform(), rng, c=.01)   # the lever
    # the anvil on a stump
    av = Vector((.6, -3.3, FLOOR))
    ak.log(B, 'timber', av, av + Vector((0, 0, .62)), .38, rng.uniform(), rng, n=16, rings=2, wob=.08)
    ak.cbox(B, 'iron', Matrix.Translation(av + Vector((0, 0, .72))), (.45, .22, .2), .02, rng.uniform(), rng)
    ak.cbox(B, 'iron', Matrix.Translation(av + Vector((0, 0, .86))), (.62, .2, .1), .015, rng.uniform(), rng)
    ak.lathe_into(B, 'iron', [(0, 0), (.08, 0), (.05, .18), (.0, .3)], Matrix.Translation(av + Vector((.31, 0, .86))) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), rng.uniform(), n=10)
    ak.beam(B, 'timber', av + Vector((-.2, .05, .91)), av + Vector((-.1, .35, 1.15)), .035, .035, rng.uniform(), rng, c=.008)   # a hammer leant on it
    # the quench trough: a hollowed stone, black water
    tq = Vector((3.4, 1.6, FLOOR))
    for (dx, dy, sx, sy_) in ((0, -.36, 2.0, .14), (0, .36, 2.0, .14), (-.93, 0, .14, .86), (.93, 0, .14, .86)):
        ak.cbox(B, 'stone', Matrix.Translation(tq + Vector((dx, dy, .3))), (sx, sy_, .6), .03, rng.uniform(), rng, tex=1.6, jitter=.006)
    ak.cbox(B, 'water', Matrix.Translation(tq + Vector((0, 0, .5))), (1.75, .6, .02), .0, 0, rng)
    # a tool rack against the wall: a beam on pegs, tongs and hammers hanging
    ra = -math.pi / 2; rc = Vector((3.3, -RI + .15, FLOOR + 2.0)); td = Vector((1, 0, 0))
    ak.beam(B, 'timber', rc - td * 1.4, rc + td * 1.4, .12, .14, rng.uniform(), rng, c=.015)
    for k in range(9):
        q = rc + td * (-1.2 + k * .3) - Vector((math.cos(ra), math.sin(ra), 0)) * .1; ln = rng.uniform(.5, .9)
        ak.beam(B, 'iron', q, q + Vector((0, 0, -ln)), .018, .018, rng.uniform(), rng, c=.003, up=Vector((1, 0, 0)))
        if k % 2: ak.cbox(B, 'iron', Matrix.Translation(q + Vector((0, 0, -ln - .05))), (.12, .06, .08), .01, rng.uniform(), rng)
    # the treadwheel for the hoist, against the south wall
    wc = Vector((-2.2, -3.0, FLOOR + 2.2)); ax = Vector((1, .35, 0)).normalized(); up = Vector((0, 0, 1)); sd = ax.cross(up)
    for side in (-.45, .45):
        pts = [wc + ax * side + (sd * math.cos(a) + up * math.sin(a)) * 2.0 for a in np.linspace(0, 2 * math.pi, 25)]
        for p0, p1 in zip(pts[:-1], pts[1:]): ak.beam(B, 'timber', p0, p1, .14, .12, rng.uniform(), rng, c=.015, up=ax)
        for k in range(8):
            a = k * math.pi / 4; ak.beam(B, 'timber', wc + ax * side, wc + ax * side + (sd * math.cos(a) + up * math.sin(a)) * 1.95, .1, .1, rng.uniform(), rng, c=.01, up=ax)
    for k in range(24):
        a = 2 * math.pi * k / 24; q = wc + (sd * math.cos(a) + up * math.sin(a)) * 1.92
        ak.beam(B, 'boards', q - ax * .5, q + ax * .5, .16, .04, rng.uniform(), rng, c=.005, up=-(sd * math.cos(a) + up * math.sin(a)))
    ak.log(B, 'timber', wc - ax * 1.1, wc + ax * 1.1, .12, rng.uniform(), rng, n=12, rings=2)
    for sgn in (-1, 1):
        f = wc + ax * sgn * 1.0; ak.beam(B, 'timber', f + Vector((0, 0, -2.2)), f, .2, .2, rng.uniform(), rng, c=.02, up=Vector((1, 0, 0)))
    return objs

VIEWS = [('approach', (30, 62, 27), (5, 9, 22), 20), ('breach', (14, 27, 23), (4.66, 10, 21), 24),
         ('hall', (52, -34, 9), (20, 0, 13), 24), ('station', (-4.8, 3.8, 9.5), (2.6, -1.6, 6.8), 20, -.3),
         ('through', (0, 0, 15), (-12, 0, 10), 20, -.3), ('hallin', (11.5, 0, 9), (36, 0, 10), 22, -.3)]
CLOSE = [('edge', (10.5, 17.5, 25), (4.66, 10, 24), 30), ('foot', (12, 22, 2.2), (5, 11, 1.5), 28)]

if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    seed = int(ARGS[2] if MODE == 'one' and len(ARGS) > 2 else ARGS[1] if MODE == 'sheet' and len(ARGS) > 1 else 1)
    gr, cam = ak.stage(sc, flat=85, sun_az=115.0, sun_el=16.0, sun_energy=6.0, fog=.004)
    objs = build(seed) + [ak.snow_banks(gr, [(0, 0, H + 1.3, H + 1.3), (TURRET[0], TURRET[1], TURRET[2] + .6, TURRET[2] + .6), ((HALL[0] + HALL[1]) / 2, 0, (HALL[1] - HALL[0]) / 2 + .8, HALL[2] + HALL[3] / 2 + 1.5)], np.random.default_rng(seed + 5), half=(60, 44), centre=(14, 0), res=.25)]
    objs += ak.trees_around(seed, 22, 80, 50, avoid=[(30, 62, 10), (14, 27, 8), (52, -34, 10), (26, 0, 24)])
    ak.link(sc, objs)
    print('tower', seed, len(objs), 'objects', sum(len(o.data.polygons) for o in objs if o.type == 'MESH'), 'faces', flush=True)
    if MODE == 'one':
        v = [x for x in VIEWS + CLOSE if x[0] == ARGS[1]]
        ak.shoot(sc, cam, v, os.path.join(ak.OUT, f'tower_{ARGS[1]}_{seed}.png'), cols=1, size=(1920, 864))
    else: ak.shoot(sc, cam, VIEWS, os.path.join(ak.OUT, f'tower_sheet_{seed}.png'), cols=2, size=(960, 432))
