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

RO, RI = 8.0, 5.0                   # outer and inner radius: the wall is 3 m thick (1/5 of the diameter)
FLOOR = 6.0
BREACH = (math.radians(65), 18.0, 3.4, 10.0)   # centre angle, centre height, half width (m of arc), half height
WEST = (math.pi, 1.9, FLOOR, 8.7, .7)          # the arch onto the bridge: angle, half width, sill, springing, ring
EAST = (0.0, 1.4, FLOOR, 8.3, .6)              # the arch towards the hall

def adiff(a, b): return (a - b + math.pi) % (2 * math.pi) - math.pi

def build(seed):
    rng = np.random.default_rng(seed); objs = []; B = ak.Build(inside=lambda V: (np.hypot(V[:, 0], V[:, 1]) < RI + .3).astype(float))
    ph = rng.uniform(0, 100)
    def top(th):                                                           # the ruined crown: ragged, one deep collapse in the south-west
        t = 31 + 3.0 * noise.noise(Vector((math.cos(th) * 2.2, math.sin(th) * 2.2, ph))) + 1.2 * noise.noise(Vector((math.cos(th) * 7, math.sin(th) * 7, ph + 3)))
        t -= 9 * math.exp(-(adiff(th, math.radians(235)) / .45) ** 2)
        t -= 6 * math.exp(-(adiff(th, BREACH[0]) / .5) ** 2)
        return t
    def cut(layer, th, z, R):                                              # the breach: ragged, each layer a little bigger than the one outside it
        s = adiff(th, BREACH[0]) * R; grow = (1.0, 1.15, 1.08)[layer]
        e = (s / (BREACH[2] * grow)) ** 2 + ((z - BREACH[1]) / (BREACH[3] * grow)) ** 2
        e += .35 * noise.noise(Vector((s * .6, z * .6, ph + layer)))
        if e < 1: return True
        if layer == 1 and z < FLOOR - .3: return True                     # no inner face below the floor
        return False
    batter = lambda z: .7 * max(0.0, 1 - z / 7.0)                          # the foot spreads out
    recs = ak.stone_ring(B, rng, RO, RI, -1.0, 37.0, cut=cut, top=top, holes=[WEST, EAST], batter=batter, keys=('stone', 'stone', 'core'), skin=(.9, .7), course=(.62, 1.0), length=(1.1, 2.3), chamfer=.07)
    for (th, half, sill, spring, ring) in (WEST, EAST):
        ak.arch(B, rng, 'stone', th, RO, RI, half, spring, ring=ring)
        for sg in (-1, 1):                                                 # a dressed threshold slab
            pass
        M = Matrix.Translation((math.cos(th) * (RO + RI) / 2, math.sin(th) * (RO + RI) / 2, sill - .12)) @ Matrix.Rotation(th, 4, 'Z')
        ak.cbox(B, 'stone', M, (RO - RI + .3, 2 * half + .2, .24), .03, rng.uniform(), rng, tex=1.6, jitter=.01)
    # fallen blocks at the foot and on the floor under the breach
    for k in range(40):
        a = BREACH[0] + rng.normal(0, .35) if k < 26 else rng.uniform(0, 2 * math.pi)
        r = RO + rng.uniform(.5, 6) if k % 3 else rng.uniform(.5, RI - .8)
        z = 0 if r > RO else FLOOR
        sz = (rng.uniform(.6, 1.3), rng.uniform(.5, .9), rng.uniform(.4, .65))
        M = Matrix.Translation((math.cos(a) * r, math.sin(a) * r, z + sz[2] * .35)) @ Matrix.Rotation(rng.uniform(0, 6.3), 4, 'Z') @ Matrix.Rotation(rng.normal(0, .25), 4, 'X') @ Matrix.Rotation(rng.normal(0, .25), 4, 'Y')
        ak.cbox(B, 'stone', M, sz, .05, rng.uniform(), rng, tex=1.6, jitter=.01, chips=2)
    # the floor: flagstones over the plinth
    for ring_ in np.arange(.0, RI, .75):
        n = max(1, int(2 * math.pi * (ring_ + .37) / .85)); a0 = rng.uniform(0, 6.3)
        for i in range(n):
            a = a0 + 2 * math.pi * i / n; rr = ring_ + .37
            L = 2 * math.pi * rr / n - .03
            M = Matrix.Translation((math.cos(a) * rr, math.sin(a) * rr, FLOOR - .1)) @ Matrix.Rotation(a - math.pi / 2, 4, 'Z')
            ak.cbox(B, 'flags', M, (min(L, 1.1), .72, .2), .02, rng.uniform(), rng, tex=1.6, jitter=.008, taper=.72 / (2 * rr) if rr > .5 else 0)
    # steps spiralling up the inner wall, cantilevered; broken off where the breach tore the wall away
    th, z = math.radians(205), FLOOR
    while z < 23:
        rr = RI - .7; s_ = adiff(th % (2 * math.pi), BREACH[0]) * RI
        inb = (s_ / (BREACH[2] * 1.25)) ** 2 + ((z - BREACH[1]) / (BREACH[3] * 1.2)) ** 2 < 1
        if not inb and not (abs(adiff(th, WEST[0])) < .45 and z < WEST[3] + 2) and not (abs(adiff(th, EAST[0])) < .4 and z < EAST[3] + 2):
            M = Matrix.Translation((math.cos(th) * (rr + .2), math.sin(th) * (rr + .2), z + .15)) @ Matrix.Rotation(th - math.pi / 2, 4, 'Z')
            ak.cbox(B, 'stone', M, (.55, 1.8, .3), .03, rng.uniform(), rng, tex=1.6, jitter=.01, chips=int(rng.integers(0, 2)), taper=1.8 / (2 * rr))
        th += .52 / rr; z += .29
    # timber galleries on beams socketed into the wall, half of the boards gone; one beam fallen across
    for zg, span in ((14.0, (math.radians(110), math.radians(330))), (24.5, (math.radians(150), math.radians(300)))):
        a = span[0]
        while a < span[1]:
            p0 = Vector((math.cos(a) * (RI + .3), math.sin(a) * (RI + .3), zg)); p1 = Vector((math.cos(a) * (RI - 2.2), math.sin(a) * (RI - 2.2), zg))
            ak.beam(B, 'timber', p0, p1, .26, .3, rng.uniform(), rng, c=.02, jitter=.006, chips=1)
            a += 1.4 / RI
        a = span[0]
        while a < span[1]:
            if rng.random() < .65:
                for rr in (RI - .4, RI - 1.0, RI - 1.6):
                    if rng.random() < .85:
                        q0 = Vector((math.cos(a) * rr, math.sin(a) * rr, zg + .19)); q1 = Vector((math.cos(a + .32 / rr * 2) * rr, math.sin(a + .32 / rr * 2) * rr, zg + .19))
                        ak.beam(B, 'boards', q0 + Vector(rng.normal(0, .02, 3)), q1, .55, .05, rng.uniform(), rng, c=.008, jitter=.005)
            a += .64 / RI
    fb0 = Vector((math.cos(math.radians(200)) * (RI - .2), math.sin(math.radians(200)) * (RI - .2), 14.2)); fb1 = Vector((math.cos(math.radians(320)) * 2.5, math.sin(math.radians(320)) * 2.5, FLOOR + .3))
    ak.beam(B, 'timber', fb0, fb1, .26, .3, rng.uniform(), rng, c=.02, jitter=.01, chips=2)
    # a great beam across the crown carrying the hoist, the chain down to a hook
    hb0 = Vector((-4.0, -RI - .5, 27.0)); hb1 = Vector((-4.0, RI + .5, 27.0))
    ak.beam(B, 'timber', hb0, hb1, .45, .5, rng.uniform(), rng, c=.03, jitter=.01)
    chain = []
    for k in range(70):
        z = 26.7 - k * .25; a = (k % 2) * math.pi / 2
        M = Matrix.Translation((-4.0, -1.2, z)) @ Matrix.Rotation(a, 4, 'Z')
        ak.lathe_into(B, 'iron', [(.0, -.09), (.05, -.08), (.06, 0), (.05, .08), (0, .09)], M @ Matrix.Diagonal((1, .25, 1, 1)), rng.uniform(), n=8)
    ak.lathe_into(B, 'iron', [(0, -.4), (.18, -.3), (.22, 0), (.12, .25), (0, .3)], Matrix.Translation((-4.0, -1.2, 26.7 - 70 * .25 - .3)), rng.uniform(), n=12)
    objs += forge(B, rng)
    mats = dict(stone=ak.photo_material('towerstone', 'lichen_rock', tint=(.62, .68, .78), sat=.3, val=.62, normal=1.2, lichen=.25, frost=.22, soot=.6, spread=(.65, 1.2)),
                core=ak.photo_material('rubble', 'rock_wall_10', tint=(.6, .62, .66), sat=.3, val=.7, normal=1.3, frost=.4),
                flags=ak.photo_material('towerflags', 'monastery_stone_floor', tint=(.62, .64, .68), sat=.3, val=.7, normal=1.0, frost=.2, soot=.4),
                timber=[ak.photo_material('towertimber', 'rough_wood', tint=(.5, .48, .45), sat=.3, val=.8, frost=.35, soot=.7), ak.endgrain_material()],
                boards=ak.photo_material('towerboards', 'old_planks_02', tint=(.55, .53, .5), sat=.3, val=.8, frost=.35, soot=.6),
                iron=viking.iron_material(), char=[viking.char_material(), viking.char_material()],
                leather=ak.photo_material('leather', 'brown_leather', tint=(.45, .36, .28), sat=.6, val=.6, frost=0, wet=0),
                water=water_material())
    built = B.build(f'tower{seed}', mats); objs += built
    objs += ak.snow_tops([o for o in built if o.name.endswith(('.stone', '.core'))], recs, rng, skip=lambda p: p.z < 1.0)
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
    objs.append(viking.flame_cards('forgeflames', Vector((fx, fy, FLOOR + .88)), 1.0, .9, 7))
    objs.append(viking.flame_cards('forgeflames.b', Vector((fx + .4, fy + .2, FLOOR + .88)), .6, .6, 8))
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

VIEWS = [('approach', (27.4, 55.3, 24), (3.4, 7.3, 19), 20), ('breach', (11.4, 23.3, 22), (3.4, 7.3, 20), 24),
         ('station', (-3.2, 2.6, 9.5), (2.4, -1.8, 6.8), 20, -.3), ('through', (0, 0, 15), (-9, 0, 10), 20, -.3)]

if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    seed = int(ARGS[2] if MODE == 'one' and len(ARGS) > 2 else ARGS[1] if MODE == 'sheet' and len(ARGS) > 1 else 1)
    gr, cam = ak.stage(sc, flat=30, sun_az=115.0, sun_el=16.0, sun_energy=6.0, fog=.004)
    objs = build(seed)
    objs += ak.trees_around(seed, 16, 60, 40, avoid=[(27, 55, 10), (11, 23, 8)])
    ak.link(sc, objs)
    print('tower', seed, len(objs), 'objects', sum(len(o.data.polygons) for o in objs if o.type == 'MESH'), 'faces', flush=True)
    if MODE == 'one':
        v = [x for x in VIEWS if x[0] == ARGS[1]]
        ak.shoot(sc, cam, v, os.path.join(ak.OUT, f'tower_{ARGS[1]}_{seed}.png'), cols=1, size=(1920, 864))
    else: ak.shoot(sc, cam, VIEWS, os.path.join(ak.OUT, f'tower_sheet_{seed}.png'), cols=2, size=(960, 432))
