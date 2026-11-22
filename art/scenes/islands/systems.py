"""The Systems island (complex things taken to release), built like a
motherboard on basalt: hexagonal basalt columns whose tops form a flat
circuit plateau in the middle and a crown of taller columns round the edge;
underneath the columns hang down like organ pipes, a few glowing at their
tips. Amber circuit traces run across the plateau from each landmark to the
servers: the server monoliths with the mast (the home server and its admin
panel), the phone and the computer with a data beam between them (remote
control from a phone), the neon night track (browser game ports), and the
sensor board.

Builds its own base (OWN_BASE), so the overview skips the shared rock."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

from lib import roles, shapes, terrain
from scenes.islands import systems_kit as kit

OWN_BASE = True
HEX = 0.5           # column radius, centre to corner
PLATEAU = 5.0       # the flat circuit plateau's radius
SERVERS = Vector((-0.6, 2.6, 0))
PHONE = Vector((2.9, 0.4, 0))
PC = Vector((-1.6, -0.2, 0))
TRACK = Vector((-2.6, -3.3, 0))
BOARD = Vector((2.4, -3.0, 0))
LINKS = []


GROW = 1.5  # landmarks scaled up to hold the plateau


def _grow(obj, at, s=GROW):
    """Bakes an object's transform into its mesh, then scales it about `at`."""
    obj.data.transform(obj.matrix_basis)
    obj.matrix_basis = Matrix.Identity(4)
    obj.data.transform(Matrix.Translation(at) @ Matrix.Scale(s, 4) @ Matrix.Translation(-Vector(at)))
    return obj


def _empty(name, location, parent):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    roles.name(e, name)
    e.parent = parent
    e.location = location
    return e


def _cells(r):
    """Hex cell centres (pointy-top) inside the island's outline."""
    out = []
    n = int(r / HEX) + 2
    for q in range(-n, n + 1):
        for s in range(-n, n + 1):
            x = HEX * math.sqrt(3) * (q + s / 2)
            y = HEX * 1.5 * s
            theta = math.atan2(y, x)
            rim = r * (0.96 + 0.06 * noise.noise(Vector((math.cos(theta) * 1.7, math.sin(theta) * 1.7, 3.1))))
            if math.hypot(x, y) < rim:
                out.append((x, y))
    return out


def _top(x, y, rnd, r):
    """Column top: the plateau at 0 (a hair of variation), rising into a
    crown towards the rim, taller at the back; flat where bridges land."""
    rho, theta = math.hypot(x, y), math.atan2(y, x)
    if rho < PLATEAU:
        return rnd.choice((0.0, 0.0, 0.0, 0.02, -0.02))
    for a in LINKS:
        if abs((theta - a + math.pi) % (2 * math.pi) - math.pi) < 0.3:
            return 0.0
    t = (rho - PLATEAU) / (r - PLATEAU)
    back = max(0.0, math.sin(theta))  # a crown behind, a low lip in front where the camera looks in
    h = (0.15 + (0.25 + 2.4 * back) * t) * (0.6 + 0.8 * rnd.random())
    return round(h / 0.15) * 0.15


def _bottom(x, y, rnd, r):
    rho = math.hypot(x, y)
    t = max(0.0, 1 - rho / r)
    return -(0.8 + 9.0 * t ** 1.2 + rnd.uniform(0, 2.2) * (0.4 + t))


def _prisms(cells, name, mats):
    """One mesh of hex prisms: (x, y, bottom, top, top_mat) per column. A
    side face is built only where it can be seen: above a shorter neighbour
    or below a shallower one, never where two columns stand flush."""
    key = lambda x, y: (round(x * 100), round(y * 100))
    span = {key(x, y): (z0, z1) for x, y, z0, z1, _ in cells}
    step = HEX * math.sqrt(3)
    bm = bmesh.new()
    for x, y, z0, z1, mt in cells:
        ring = [(x + HEX * math.cos(math.radians(30 + 60 * k)), y + HEX * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
        bm.faces.new([bm.verts.new((px, py, z1)) for px, py in ring]).material_index = mt
        bm.faces.new([bm.verts.new((px, py, z0)) for px, py in ring][::-1]).material_index = 2
        for k in range(6):
            a = math.radians(60 * k)  # the neighbour across side k (between corners k and k+1)
            nb = span.get(key(x + step * math.cos(a), y + step * math.sin(a)))
            parts = [(z0, z1)] if nb is None else [(z0, min(z1, nb[0])), (max(z0, nb[1]), z1)]
            (ax, ay), (bx, by) = ring[k], ring[(k + 1) % 6]
            for lo, hi in parts:
                if hi - lo < 1e-3:
                    continue
                f = bm.faces.new((bm.verts.new((ax, ay, lo)), bm.verts.new((bx, by, lo)),
                                  bm.verts.new((bx, by, hi)), bm.verts.new((ax, ay, hi))))
                f.material_index = 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def build(root, ctx):
    rnd = random.Random(11)
    LINKS[:] = getattr(ctx, "links", [])
    r = ctx.radius
    cells = _cells(r)
    columns, tips = [], []
    for x, y in cells:
        z1 = _top(x, y, rnd, r)
        z0 = _bottom(x, y, rnd, r)
        columns.append((x, y, z0, z1, rnd.choice((0, 0, 3, 4))))
        if rnd.random() < 0.12:
            tips.append((x, y, z0 - 0.12, z0, 0))
    mats = [ctx.mat("basalt_top"), ctx.mat("basalt_side"), ctx.mat("basalt_low"), ctx.mat("basalt_top_b"), ctx.mat("basalt_top_c")]
    _prisms(columns, "systems_columns", mats).parent = root
    glow_tips = _prisms(tips, "emit_systems_8", [ctx.mat("neon_cyan", emission=4.0)] * 3)
    roles.name(glow_tips, "emit_systems_8")
    glow_tips.parent = root

    for maker, at, role, extra in ((kit.server_cluster, SERVERS, "emit_systems_1", {}),
                                   (kit.sensor_board, BOARD, "emit_systems_4", {})):
        body, glow = maker(at=at, **extra)
        _grow(body, at)
        _grow(glow, at)
        body.parent = root
        roles.name(glow, role)
        glow.parent = root
    body, screen = kit.phone(at=PHONE, facing=math.radians(-120))
    _grow(body, PHONE, 2.0)
    _grow(screen, PHONE, 2.0)
    body.parent = root
    roles.name(screen, "emit_systems_2")
    screen.parent = root
    body, glow = kit.pc_station(at=PC, facing=math.radians(-20))
    _grow(body, PC, 1.8)
    _grow(glow, PC, 1.8)
    body.parent = root
    roles.name(glow, "emit_systems_3")
    glow.parent = root

    _mast(root, ctx)
    _traces(root, ctx)
    _beam(root)
    _track(root, ctx)

    for name, colour, power, loc in (("systems_rim", (0.3, 0.9, 1.0), 400, (-7.0, -5.0, 3.0)),
                                     ("systems_warm", (1.0, 0.7, 0.45), 500, (6.0, -6.0, 4.0)),
                                     ("systems_under", (1.0, 0.6, 0.3), 900, (0.0, -3.0, -12.0))):
        data = bpy.data.lights.new(name, "AREA")
        data.energy, data.color, data.size = power, colour, 6
        light = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(light)
        light.parent = root
        light.location = loc
        light.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def _mast(root, ctx):
    """A lattice antenna mast behind the servers, its tip a blinking beacon."""
    base = SERVERS + Vector((0.0, 1.4, 0))
    py = shapes.pylon(5.0, ctx.mat("steel"), location=base, name="systems_mast")
    py.scale = (0.32, 0.32, 1.0)
    py.parent = root
    _empty("beacon_systems_0", base + Vector((0, 0, 5.1)), root)


def _manhattan(a, b, z=0.012):
    """A circuit trace from a to b: straight runs joined by a 45-degree bend."""
    d = b - a
    run = abs(d.x) - abs(d.y)
    if run > 0:
        mid = Vector((a.x + math.copysign(run, d.x), a.y, z))
    else:
        mid = Vector((a.x, a.y + math.copysign(-run, d.y), z))
    return [Vector((a.x, a.y, z)), mid, Vector((b.x, b.y, z))]


def _traces(root, ctx):  # noqa: C901
    """Amber traces on the plateau from each landmark to the servers, with
    pulses on two of them (trace_a, trace_b) and solder pads at the joints."""
    hub = SERVERS + Vector((0, -0.6, 0))
    runs = {"a": _manhattan(TRACK + Vector((0.8, 1.2, 0)), hub), "b": _manhattan(BOARD + Vector((-0.4, 0.8, 0)), hub),
            "c": _manhattan(PHONE + Vector((-0.4, 0.4, 0)), hub + Vector((0.4, 0, 0))),
            "d": _manhattan(PC + Vector((0.6, 0.5, 0)), hub + Vector((-0.4, 0, 0)))}
    strips = []
    for name, pts in runs.items():
        dense = []
        for p, q in zip(pts, pts[1:]):
            steps = max(2, int((q - p).length / 0.2))
            dense += [p.lerp(q, i / steps) for i in range(steps)]
        dense.append(pts[-1])
        for p, q in zip(pts, pts[1:]):
            d = q - p
            if d.length < 1e-3:
                continue
            mid = (p + q) / 2
            box = shapes.beveled_box(0.11, 0.014, d.length + 0.11, 0.0, ctx.mat("amber", emission=3.5), "trace", mid)
            box.rotation_euler = (0, 0, math.atan2(d.y, d.x) - math.pi / 2)
            strips.append(box)
        for p in pts:
            strips.append(shapes.beveled_box(0.22, 0.018, 0.22, 0.02, ctx.mat("amber", emission=3.5), "pad", p))
        if True:  # pulses run along every main trace
            for i, p in enumerate(dense):
                _empty(f"path_trace_{name}_{i:02d}", p + Vector((0, 0, 0.04)), root)
    # the rest of the board: a lattice of dim traces ending in vias, in 45-degree runs
    rnd = random.Random(21)
    dim = [ctx.mat("amber", emission=1.6), ctx.mat("neon_cyan", emission=1.6)]
    for _ in range(46):
        a = rnd.uniform(0, 2 * math.pi)
        p = Vector((math.cos(a), math.sin(a), 0)) * rnd.uniform(0.8, PLATEAU - 0.5)
        mat = rnd.choice(dim)
        for leg in range(rnd.randint(1, 3)):
            ang = math.radians(45 * rnd.randrange(8))
            q = p + Vector((math.cos(ang), math.sin(ang), 0)) * rnd.uniform(0.4, 1.4)
            if q.length > PLATEAU - 0.3:
                break
            d = q - p
            box = shapes.beveled_box(0.055, 0.008, d.length, 0.0, mat, "lane", (p + q) / 2 + Vector((0, 0, 0.004)))
            box.rotation_euler = (0, 0, ang - math.pi / 2)
            strips.append(box)
            p = q
        strips.append(shapes.beveled_box(0.14, 0.014, 0.14, 0.03, mat, "via", p + Vector((0, 0, 0.004))))
    glow = shapes._join(strips, (0, 0, 0), "emit_systems_5")
    # chip footprints on the board: dark packages with pin rows and a glowing ring
    chips, rings = [], []
    for x, y, w in ((0.6, -1.0, 0.7), (-3.2, 0.9, 0.5), (1.0, 2.0, 0.55), (-0.4, -2.6, 0.45)):
        chips.append(shapes.beveled_box(w, 0.1, w, 0.02, ctx.mat("chip"), "package", (x, y, 0)))
        for side in range(4):
            for k in range(5):
                t = -w / 2 + w * (k + 0.5) / 5
                px, py = [(t, -w / 2 - 0.06), (w / 2 + 0.06, t), (t, w / 2 + 0.06), (-w / 2 - 0.06, t)][side]
                chips.append(shapes.beveled_box(0.04, 0.03, 0.04, 0.0, ctx.mat("pin"), "pin", (x + px, y + py, 0)))
        rings.append(shapes.beveled_box(w * 0.5, 0.012, w * 0.5, 0.0, ctx.mat("neon_cyan", emission=2.5), "core", (x, y, 0.1)))
    shapes._join(chips, (0, 0, 0), "systems_chips").parent = root
    ring = shapes._join(rings, (0, 0, 0), "emit_systems_9")
    roles.name(ring, "emit_systems_9")
    ring.parent = root
    roles.name(glow, "emit_systems_5")
    glow.parent = root


def _beam(root):
    """The arc a data beam flies along between the phone and the computer."""
    a = PHONE + Vector((-0.2, -0.4, 1.8))
    b = PC + Vector((0.18, 0.18, 2.05))
    for i in range(24):
        t = i / 23
        p = a.lerp(b, t) + Vector((0, 0, math.sin(math.pi * t) * 1.6))
        _empty(f"path_beam_{i:02d}", p, root)


def _track(root, ctx):
    """A neon night track (the browser game ports): a dark loop with pink and
    cyan edges and a street racer lapping it."""
    pts = []
    for n in range(32):
        a = 2 * math.pi * n / 32
        pts.append(TRACK + Vector((1.9 * math.cos(a) + 0.25 * math.sin(2 * a), 1.1 * math.sin(a), 0.015)))
    road = shapes.track(pts, 0.5, ctx.mat("road"), name="systems_track")
    road.parent = root
    edges = []
    for sgn, colour in ((1, "neon_pink"), (-1, "neon_cyan")):
        rim = []
        for i, p in enumerate(pts):
            t = (pts[(i + 1) % 32] - pts[i - 1]).normalized()
            rim.append(p + Vector((-t.y, t.x, 0)) * 0.27 * sgn + Vector((0, 0, 0.01)))
        edges.append(shapes.track(rim, 0.03, ctx.mat(colour, emission=4.0), name="edge"))
    glow = shapes._join(edges, (0, 0, 0), "emit_systems_6")
    roles.name(glow, "emit_systems_6")
    glow.parent = root
    for i, p in enumerate(pts):
        _empty(f"path_nightcar_{i:02d}", p + Vector((0, 0, 0.02)), root)
    car = kit.neon_car("car_nightcar_0")
    roles.name(car, "car_nightcar_0")
    car.parent = root
    car.location = pts[0]
