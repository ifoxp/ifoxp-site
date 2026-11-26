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

RO, RI = 11.0, 7.4                  # outer and inner radius: a 3.6 m wall (1/6 of the diameter), 22 m across
FLOOR = 6.0
BREACH = (math.radians(65), 21.0, 4.2, 9.5)    # centre angle, centre height, half width (m of arc), half height
WEST = (math.pi, 2.4, FLOOR, 9.6, .8)          # the arch onto the bridge: angle, half width, sill, springing, ring
EAST = (0.0, 2.6, FLOOR, 10.0, .8)             # the arch into the hall
TURRET = (math.radians(290), RO + 1.0, 3.1, 1.9)   # the stair turret: angle, distance of its centre, outer and inner radius
HALL = (RO - 2.0, RO + 31.0, 8.0, 1.6, 17.0)   # the hall east of the tower: x0, x1, half width, wall thickness, eaves height

def adiff(a, b): return (a - b + math.pi) % (2 * math.pi) - math.pi

def build(seed):
    rng = np.random.default_rng(seed); objs = []; B = ak.Build(inside=lambda V: (np.hypot(V[:, 0], V[:, 1]) < RI + .3).astype(float))
    ph = rng.uniform(0, 100); recs = []
    def crown(th):                                                         # the ruined crown: ragged, a deep collapse in the south-west, none over the breach
        t = 41 + 3.0 * noise.noise(Vector((math.cos(th) * 2.2, math.sin(th) * 2.2, ph))) + 1.5 * noise.noise(Vector((math.cos(th) * 7, math.sin(th) * 7, ph + 3)))
        t -= 13 * math.exp(-(adiff(th, math.radians(225)) / .5) ** 2)
        t -= 14 * math.exp(-(adiff(th, BREACH[0]) / .42) ** 2)
        return t
    def cut(layer, th, z, R):                                              # the breach: ragged, each layer a little bigger than the one outside it
        s = adiff(th, BREACH[0]) * (R or RO); grow = (1.0, 1.15, 1.08)[layer]
        e = (s / (BREACH[2] * grow)) ** 2 + ((z - BREACH[1]) / (BREACH[3] * grow)) ** 2
        e += .4 * noise.noise(Vector((s * .5, z * .5, ph + layer)))
        if e < 1: return True
        if layer == 1 and z < FLOOR - .3: return True                     # no inner face below the floor
        return False
    slits = []
    for a in (20, 115, 160, 205, 250, 325):                                # arrow slits, staggered up the wall
        for z_ in (13.0, 24.0, 32.0):
            if abs(adiff(math.radians(a), BREACH[0])) < .7 or abs(adiff(math.radians(a), TURRET[0])) < .4 or abs(adiff(math.radians(a), 0)) < .5: continue
            slits.append((math.radians(a + (z_ * 7) % 20 - 10), .16, z_, z_ + 1.6))
    batter = lambda z: 1.0 * max(0.0, 1 - z / 8.0)
    recs += ak.stone_ring(B, rng, RO, RI, -1.0, 38.6, cut=cut, top=lambda th: min(crown(th), 38.6), holes=[WEST, EAST] + slits, batter=batter,
                          skin=(.95, .75), course=(.65, 1.05), length=(1.2, 2.5), chamfer=.08)
    for (th, half, sill, spring, ring) in (WEST, EAST):
        ak.arch(B, rng, 'stone', th, RO, RI, half, spring, ring=ring)
        M = Matrix.Translation((math.cos(th) * (RO + RI) / 2, math.sin(th) * (RO + RI) / 2, sill - .12)) @ Matrix.Rotation(th, 4, 'Z')
        ak.cbox(B, 'stone', M, (RO - RI + .3, 2 * half + .2, .24), .03, rng.uniform(), rng, tex=1.6, jitter=.01, chips=2, chip=(.05, .15))
    # the crown: corbels carrying a parapet that overhangs the wall, broken where the crown fell
    for k in range(int(2 * math.pi * RO / 1.25)):
        th = 2 * math.pi * k / int(2 * math.pi * RO / 1.25)
        if crown(th) < 39.3 + .8 * rng.random(): continue
        for j, (dr, dz, hh) in enumerate(((.35, 37.9, .5), (.7, 38.4, .45))):
            M = Matrix.Translation((math.cos(th) * (RO - .4 + dr), math.sin(th) * (RO - .4 + dr), dz)) @ Matrix.Rotation(th - math.pi / 2, 4, 'Z')
            ak.cbox(B, 'stone', M, (.55, 1.1 + .4 * j, hh), .05, rng.uniform(), rng, tex=1.6, jitter=.01, chips=int(rng.integers(0, 3)), chip=(.04, .12))
    par = lambda th: 41.6 if crown(th) > 39.6 else 0.0
    recs += ak.stone_ring(B, rng, RO + .85, RO - .05, 38.65, 41.6, top=par, skin=(.45, .45), course=(.5, .8), length=(.9, 1.6), chamfer=.06)
    # buttresses round the foot, stepped back twice, capped with sloping slabs
    for a in (35, 110, 150, 200, 245, 330):
        th = math.radians(a)
        if abs(adiff(th, TURRET[0])) < .45: continue
        z = 0.0
        while z < 13:
            hc = rng.uniform(.6, .9); dep = 3.2 if z < 5 else 2.2 if z < 9.5 else 1.3; wid = 2.6 if z < 5 else 2.2 if z < 9.5 else 1.8
            M = Matrix.Translation((math.cos(th) * (RO - .3 + dep / 2), math.sin(th) * (RO - .3 + dep / 2), z + hc / 2)) @ Matrix.Rotation(th - math.pi / 2, 4, 'Z')
            dmg = .2 + .4 * rng.random()
            ak._block(B, 'stone', M, 0, wid, dep, hc, dmg, .07, rng)
            z += hc
    # the stair turret on the south-west, taller than the broken crown beside it, slits spiralling up
    tc = (math.cos(TURRET[0]) * TURRET[1], math.sin(TURRET[0]) * TURRET[1])
    ttop = lambda th: 44 + 2.5 * noise.noise(Vector((math.cos(th) * 3, math.sin(th) * 3, ph + 9))) - 6 * math.exp(-(adiff(th, math.radians(40)) / .6) ** 2)
    tsl = [(math.radians(110 + 75 * k), .13, 8 + 4.2 * k, 9.3 + 4.2 * k) for k in range(8)]
    recs += ak.stone_ring(B, rng, TURRET[2], TURRET[3], -1.0, 47.0, top=ttop, holes=tsl, skin=(.6, .5), course=(.55, .85), length=(.9, 1.6), chamfer=.06, center=tc,
                          cut=lambda layer, th, z, R: math.hypot(tc[0] + math.cos(th) * R, tc[1] + math.sin(th) * R) < RO - .6)
    # the hall: stone walls on the east, half its roof fallen in
    x0, x1, hw, T, eave = HALL; zf = FLOOR
    def wtop(s, L_):                                                       # the long walls' tops: whole by the tower, broken towards the far end
        f = s / L_; return eave - 6.5 * kit.smoothstep(.55, .95, f) * (.6 + .4 * noise.noise(Vector((s * .3, ph, 5.0)))) + .6 * noise.noise(Vector((s * .8, ph, 6.0)))
    wins = lambda L_: [(4.5 * k + 2.25, .95, zf + 3.5, zf + 7.5, .55) for k in range(int(L_ / 4.5))]
    for (p0, p1) in (((x1, hw), (x0, hw)), ((x0, -hw), (x1, -hw))):
        L_ = abs(x1 - x0)
        def wt(s, L_=L_, rev=(p0[0] > p1[0])): return wtop(L_ - s if rev else s, L_)
        recs += ak.stone_wall(B, rng, p0, p1, T, -1.0, eave, top=wt, holes=wins(L_), ext=T / 2, length=(1.0, 2.2), course=(.6, .95), chamfer=.07)
        for (sc, half, zb_, zs, ring) in wins(L_):
            if zs + half + ring < wt(sc): ak.arch_line(B, rng, 'stone', p0, p1, T, sc, half, zs, ring=ring)
    gpitch = math.radians(38)
    gtop = lambda s: eave + (hw - abs(s - hw)) * math.tan(gpitch) - 3.0 * math.exp(-((s - hw * .6) / 2.2) ** 2)
    recs += ak.stone_wall(B, rng, (x1, -hw), (x1, hw), T, -1.0, eave + hw * math.tan(gpitch), top=gtop, holes=[(hw, 1.6, zf + 3, zf + 9, .7)], ext=T / 2, length=(1.0, 2.2), course=(.6, .95), chamfer=.07)
    ak.arch_line(B, rng, 'stone', (x1, -hw), (x1, hw), T, hw, 1.6, zf + 9, ring=.7)
    for k in range(int((x1 - x0) / 9.0) + 1):                              # buttresses at every other bay, stepped back twice
        bx = x0 + 9.0 * k + 9.0
        if bx > x1 - 1: continue
        for sy in (-1, 1):
            z = 0.0; ztop = eave - rng.uniform(4.5, 6.5)
            while z < ztop:
                hc = rng.uniform(.6, .9); dep = 2.0 if z < 5 else 1.4 if z < 9 else .9
                M = Matrix.Translation((bx, sy * (hw + T / 2 + dep / 2 - .1), z + hc / 2))
                ak._block(B, 'stone', M, 0, 1.3, dep, hc, .2 + .5 * rng.random(), .07, rng); z += hc
    # the hall floor and its roof: trusses every 4.5 m, boards and snow over the first half, the rest bare or fallen
    for xx in np.arange(x0 + .4, x1 - .2, .9):
        for yy in np.arange(-hw + T / 2 + .4, hw - T / 2 - .2, .9):
            ak.cbox(B, 'flags', Matrix.Translation((xx + rng.normal(0, .03), yy + rng.normal(0, .03), zf - .1)) @ Matrix.Rotation(rng.normal(0, .04), 4, 'Z'), (.86, .86, .2), .02, rng.uniform(), rng, tex=1.6, jitter=.01, chips=int(rng.integers(0, 2)), chip=(.03, .08))
    rz = eave + hw * math.tan(gpitch); inner = hw - T / 2
    trusses = [x0 + 4.5 * k + 4.5 for k in range(int((x1 - x0) / 4.5))]
    for k, tx in enumerate(trusses):
        fallen = tx > x0 + (x1 - x0) * .62
        if fallen and k % 2: continue
        if fallen:                                                         # a truss come down: lying across the floor at a slant
            a0 = rng.uniform(-.5, .5)
            ak.beam(B, 'timber', (tx - 1.5, -inner + .5, zf + .4), (tx + 1.5 * math.cos(a0), inner - .8, zf + 1.6), .42, .45, rng.uniform(), rng, c=.03, jitter=.02, chips=3, ragged=.3) if False else ak.beam(B, 'timber', (tx - 1.5, -inner + .5, zf + .4), (tx + 1.5 * math.cos(a0), inner - .8, zf + 1.6), .42, .45, rng.uniform(), rng, c=.03, jitter=.02, chips=3)
            continue
        ak.beam(B, 'timber', (tx, -hw, eave - .5), (tx, hw, eave - .5), .42, .5, rng.uniform(), rng, c=.03, jitter=.015, chips=2)
        for sy in (-1, 1): ak.beam(B, 'timber', (tx, sy * hw, eave - .3), (tx, 0, rz - .1), .36, .42, rng.uniform(), rng, c=.03, jitter=.015, chips=1, up=Vector((0, -sy * math.sin(gpitch), math.cos(gpitch))))
        ak.beam(B, 'timber', (tx, 0, eave - .3), (tx, 0, rz - .2), .32, .32, rng.uniform(), rng, c=.03, up=Vector((1, 0, 0)))
    xb = x0 + (x1 - x0) * .55
    for sy in (-1, 1):                                                     # boards and snow on the part still roofed
        up = Vector((0, sy * math.sin(gpitch), math.cos(gpitch))); y = 0.0
        for xx in np.arange(x0 - .3, xb, .3):
            ak.beam(B, 'boards', (xx, 0, rz + .12), (xx, sy * (hw + .6), eave - .6 * math.tan(gpitch) + .12), .29, .06, rng.uniform(), rng, c=.008, up=up, jitter=.006)
        objs.append(ak.roof_snow(f'hallsnow.{sy}', Vector((x0 - .3, 0, rz + .16)), Vector((1, 0, 0)), Vector((0, sy * math.cos(gpitch), -math.sin(gpitch))), xb - x0 + .2, (hw + .6) / math.cos(gpitch), .3, rng, lip=.22, droop=.1, edge=.6))
    # rubble: under the breach outside and in, round the tower's foot, heaped in the hall's fallen end
    for (c, R_, H_, n) in (((math.cos(BREACH[0]) * (RO + 4), math.sin(BREACH[0]) * (RO + 4), 0), 6.0, 2.6, 160), ((math.cos(BREACH[0]) * (RI - 2), math.sin(BREACH[0]) * (RI - 2), FLOOR), 2.6, 1.2, 60),
                           ((math.cos(math.radians(225)) * (RO + 3.5), math.sin(math.radians(225)) * (RO + 3.5), 0), 5.0, 2.0, 120), ((x1 - 5, 2, zf), 4.5, 1.8, 110), ((x1 - 9, -4, zf), 3.0, 1.0, 50)):
        ak.rubble(B, 'stone', rng, c, R_, H_, n, size=(.3, 1.1))
    # the floor: flagstones over the plinth
    for ring_ in np.arange(.0, RI, .8):
        n = max(1, int(2 * math.pi * (ring_ + .4) / .9)); a0 = rng.uniform(0, 6.3)
        for i in range(n):
            a = a0 + 2 * math.pi * i / n; rr = ring_ + .4; L = 2 * math.pi * rr / n - .03
            M = Matrix.Translation((math.cos(a) * rr, math.sin(a) * rr, FLOOR - .1)) @ Matrix.Rotation(a - math.pi / 2, 4, 'Z')
            ak.cbox(B, 'flags', M, (min(L, 1.2), .76, .2), .02, rng.uniform(), rng, tex=1.6, jitter=.01, taper=.76 / (2 * rr) if rr > .5 else 0, chips=int(rng.integers(0, 2)), chip=(.03, .1))
    # steps spiralling up the inner wall, cantilevered; broken off where the breach tore the wall away
    th, z = math.radians(205), FLOOR
    while z < 30:
        rr = RI - .8; s_ = adiff(th % (2 * math.pi), BREACH[0]) * RI
        inb = (s_ / (BREACH[2] * 1.3)) ** 2 + ((z - BREACH[1]) / (BREACH[3] * 1.2)) ** 2 < 1
        if not inb and not (abs(adiff(th, WEST[0])) < .45 and z < WEST[3] + 3) and not (abs(adiff(th, EAST[0])) < .45 and z < EAST[3] + 3):
            M = Matrix.Translation((math.cos(th) * (rr + .25), math.sin(th) * (rr + .25), z + .15)) @ Matrix.Rotation(th - math.pi / 2, 4, 'Z')
            ak._block(B, 'stone', M, 0, .6, 2.0, .3, .25 + .5 * rng.random(), .03, rng)
        th += .55 / rr; z += .29
    # timber galleries on beams socketed into the wall, half of the boards gone; one beam fallen across
    for zg, span in ((14.0, (math.radians(110), math.radians(330))), (26.0, (math.radians(150), math.radians(300)))):
        a = span[0]
        while a < span[1]:
            p0 = Vector((math.cos(a) * (RI + .3), math.sin(a) * (RI + .3), zg)); p1 = Vector((math.cos(a) * (RI - 2.4), math.sin(a) * (RI - 2.4), zg))
            ak.beam(B, 'timber', p0, p1, .3, .34, rng.uniform(), rng, c=.02, jitter=.008, chips=2)
            a += 1.4 / RI
        a = span[0]
        while a < span[1]:
            if rng.random() < .6:
                for rr in (RI - .4, RI - 1.1, RI - 1.8):
                    if rng.random() < .8:
                        q0 = Vector((math.cos(a) * rr, math.sin(a) * rr, zg + .2)); q1 = Vector((math.cos(a + .7 / rr) * rr, math.sin(a + .7 / rr) * rr, zg + .2))
                        ak.beam(B, 'boards', q0 + Vector(rng.normal(0, .02, 3)), q1, .6, .06, rng.uniform(), rng, c=.008, jitter=.006)
            a += .7 / RI
    fb0 = Vector((math.cos(math.radians(200)) * (RI - .2), math.sin(math.radians(200)) * (RI - .2), 14.2)); fb1 = Vector((math.cos(math.radians(320)) * 3.0, math.sin(math.radians(320)) * 3.0, FLOOR + .35))
    ak.beam(B, 'timber', fb0, fb1, .3, .34, rng.uniform(), rng, c=.02, jitter=.012, chips=3)
    # a great beam across the crown carrying the hoist, the chain down to a hook
    hb0 = Vector((-4.5, -RI - .6, 34.0)); hb1 = Vector((-4.5, RI + .6, 34.0))
    ak.beam(B, 'timber', hb0, hb1, .55, .6, rng.uniform(), rng, c=.04, jitter=.012, chips=2)
    for k in range(95):
        z = 33.6 - k * .25; a = (k % 2) * math.pi / 2
        M = Matrix.Translation((-4.5, -1.6, z)) @ Matrix.Rotation(a, 4, 'Z')
        ak.lathe_into(B, 'iron', [(.0, -.09), (.05, -.08), (.06, 0), (.05, .08), (0, .09)], M @ Matrix.Diagonal((1, .25, 1, 1)), rng.uniform(), n=8)
    ak.lathe_into(B, 'iron', [(0, -.4), (.18, -.3), (.22, 0), (.12, .25), (0, .3)], Matrix.Translation((-4.5, -1.6, 33.6 - 95 * .25 - .3)), rng.uniform(), n=12)
    objs += forge(B, rng)
    for k, q in enumerate(((x0 + 4, -3.5), (x0 + 4, 3.5))):               # braziers on pillars inside the hall's door
        for o in viking.brazier(40 + k)[0]: o.location += Vector((q[0], q[1], zf)); objs.append(o)
    for a, at, rz_, tl in (('cross_pein_hammer', (1.0, -3.0, FLOOR + .92), .3, (math.pi / 2, 0)), ('sledgehammer_01', (-.3, -2.6, FLOOR), .8, (0, .35)),
                           ('wooden_bucket_02', (4.3, .4, FLOOR), 0.0, (0, 0)), ('picke_dirty_01', (-1.4, -4.6, FLOOR), 2.0, (0, .3))):
        objs += ak.scan(a, at=at, rz=rz_, tilt=tl)
    mats = dict(stone=ak.photo_material('towerstone', 'lichen_rock', tint=(.62, .68, .78), sat=.3, val=.6, normal=1.3, lichen=.18, frost=.12, soot=.6, spread=(.6, 1.25), streaks=.5),
                core=ak.photo_material('rubble', 'rock_wall_10', tint=(.6, .62, .66), sat=.3, val=.62, normal=1.4, frost=.4),
                flags=ak.photo_material('towerflags', 'monastery_stone_floor', tint=(.62, .64, .68), sat=.3, val=.7, normal=1.0, frost=.2, soot=.4),
                timber=[ak.photo_material('towertimber', 'rough_wood', tint=(.5, .48, .45), sat=.3, val=.75, frost=.35, soot=.7, checks=.6), ak.endgrain_material()],
                boards=ak.photo_material('towerboards', 'old_planks_02', tint=(.55, .53, .5), sat=.3, val=.8, frost=.35, soot=.6),
                iron=viking.iron_material(), char=[viking.char_material(), viking.char_material()],
                leather=ak.photo_material('leather', 'brown_leather', tint=(.45, .36, .28), sat=.6, val=.6, frost=0, wet=0),
                water=water_material())
    built = B.build(f'tower{seed}', mats); objs += built
    Bf = ak.Build()
    objs += ak.snow_tops([o for o in built if o.name.endswith(('.stone', '.core'))], recs, rng, depth=.2, skip=lambda p: p.z < 1.0, frag=Bf)
    built += Bf.build(f'towerfrag{seed}', dict(stone=mats['stone'])); objs += built[-1:]
    for o in built:
        if o.name.endswith('.stone'): ak.weather(o, level=2, amp=.05, size=.35, simple=True)   # uneven faces, hard arrises
    return objs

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
    ra = math.radians(300); rc = Vector((math.cos(ra) * (RI - .15), math.sin(ra) * (RI - .15), FLOOR + 2.0)); td = Vector((-math.sin(ra), math.cos(ra), 0))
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

VIEWS = [('approach', (30, 62, 27), (6, 8, 22), 20), ('breach', (14, 27, 23), (4.6, 10, 21), 24),
         ('hall', (52, -34, 9), (20, 0, 13), 24), ('station', (-4.8, 3.8, 9.5), (3.0, -2.0, 6.8), 20, -.3),
         ('through', (0, 0, 15), (-12, 0, 10), 20, -.3), ('hallin', (9.5, 0, 9), (34, 0, 10), 22, -.3)]
CLOSE = [('edge', (10.5, 17.5, 25), (4.2, 9.6, 25), 30), ('foot', (12, 20, 2.2), (6, 9, 1.5), 28)]

if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    seed = int(ARGS[2] if MODE == 'one' and len(ARGS) > 2 else ARGS[1] if MODE == 'sheet' and len(ARGS) > 1 else 1)
    gr, cam = ak.stage(sc, flat=50, sun_az=115.0, sun_el=16.0, sun_energy=6.0, fog=.004)
    objs = build(seed)
    objs += ak.trees_around(seed, 20, 75, 50, avoid=[(30, 62, 10), (14, 27, 8), (52, -34, 10), (25, 0, 22)])
    ak.link(sc, objs)
    print('tower', seed, len(objs), 'objects', sum(len(o.data.polygons) for o in objs if o.type == 'MESH'), 'faces', flush=True)
    if MODE == 'one':
        v = [x for x in VIEWS + CLOSE if x[0] == ARGS[1]]
        ak.shoot(sc, cam, v, os.path.join(ak.OUT, f'tower_{ARGS[1]}_{seed}.png'), cols=1, size=(1920, 864))
    else: ak.shoot(sc, cam, VIEWS, os.path.join(ak.OUT, f'tower_sheet_{seed}.png'), cols=2, size=(960, 432))
