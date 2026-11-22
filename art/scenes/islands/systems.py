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
HEX = 0.58          # column radius, centre to corner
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
            a = math.radians(60 + 60 * k)  # the side between corners k and k+1 faces 60 + 60k degrees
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
    mats[3]["pattern"] = 8  # some column tops carry fine circuit traces, drawn by the runtime (material.ts)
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
    body, screen = kit.phone(at=PHONE, facing=math.radians(-35))  # turned to the visitor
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

    # live screens (world/src/screens.ts): the computer's terminal and the phone's app
    for name, at, facing, grow, centre, size in (
            ("screen_systems_terminal", PC, -20, 1.8, Vector((0, 0.0, 1.22)), (0.86, 0.5)),
            ("screen_systems_phone", PHONE, -35, 2.0, Vector((0, -0.07, 0.7)), (0.52, 1.0))):
        rot = Matrix.Rotation(math.radians(facing), 4, "Z")
        mark = _empty(name, at + (rot @ centre) * grow, root)
        mark.rotation_euler = (0, 0, math.radians(facing))
        mark.scale = (size[0] * grow, 1.0, size[1] * grow)
    _mast(root, ctx)
    runs = _traces(root, ctx)
    _components(root, ctx, rnd, runs, [(x, y, z1) for x, y, z0, z1, _ in columns if z1 < 0.35])
    _beam(root)
    _track(root, ctx)

    for name, colour, power, loc in (("systems_rim", (0.3, 0.9, 1.0), 400, (-7.0, -5.0, 3.0)),
                                     ("systems_warm", (1.0, 0.7, 0.45), 180, (6.0, -6.0, 4.0)),
                                     ("systems_pool", (1.0, 0.62, 0.3), 260, (0.0, 0.0, 3.0)),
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


def _flat(w, length, mat, centre, angle, z=0.006):
    """A trace as a flat glowing strip: two triangles instead of a box."""
    bm = bmesh.new()
    d = Vector((math.cos(angle), math.sin(angle), 0)) * (length / 2)
    n = Vector((-math.sin(angle), math.cos(angle), 0)) * (w / 2)
    c = Vector((centre[0], centre[1], z))
    bm.faces.new([bm.verts.new(v) for v in (c - d - n, c + d - n, c + d + n, c - d + n)])
    me = bpy.data.meshes.new("strip")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new("strip", me)
    bpy.context.collection.objects.link(obj)
    return obj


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
            strips.append(_flat(0.11, d.length + 0.11, ctx.mat("amber", emission=3.5), mid, math.atan2(d.y, d.x), 0.014))
        for p in pts:
            strips.append(_flat(0.24, 0.24, ctx.mat("amber", emission=3.5), p, math.pi / 4, 0.018))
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
            strips.append(_flat(0.055, d.length, mat, (p + q) / 2, ang, 0.008))
            p = q
        strips.append(_flat(0.15, 0.15, mat, p, math.pi / 4, 0.01))
    glow = shapes._join(strips, (0, 0, 0), "emit_systems_5")
    roles.name(glow, "emit_systems_5")
    glow.parent = root
    keep_clear = [pts for pts in runs.values()]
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
    return keep_clear


def _near_runs(p, runs, gap):
    for pts in runs:
        for a, b in zip(pts, pts[1:]):
            ab = (b - a).to_2d()
            t = max(0.0, min(1.0, (p - a.to_2d()).dot(ab) / max(ab.length_squared, 1e-6)))
            if (p - (a.to_2d() + ab * t)).length < gap:
                return True
    return False


LANDMARKS = [(SERVERS, 2.0), (PHONE, 1.5), (PC, 2.2), (TRACK, 2.3), (BOARD, 1.8)]


def _components(root, ctx, rnd, runs, tops):
    """The top filled like a motherboard seen as a city: on most low columns
    a component the size of a small building (memory banks, capacitor
    towers, finned heat sinks, chips, mini server racks), each with a light
    on its roof, wherever traces and landmarks leave room."""
    body, glow = [], []
    dark, steel, gold = ctx.mat("chip"), ctx.mat("steel"), ctx.mat("amber")
    leds = [ctx.mat(c, emission=4.0) for c in ("led_green", "neon_cyan", "amber", "red")]
    for x, y, z in tops:
        p = Vector((x, y))
        if any((p - c.to_2d()).length < rr for c, rr in LANDMARKS) or _near_runs(p, runs, 0.35) or rnd.random() < 0.45:
            continue
        kind = rnd.choice(("ram", "caps", "sink", "chip", "chip", "rack"))
        parts, h = [], 0.0
        if kind == "ram":
            for k in range(4):
                parts.append(shapes.beveled_box(0.62, 0.5, 0.05, 0.0, dark, "ram", (0, -0.18 + k * 0.12, 0)))
            parts.append(shapes.beveled_box(0.6, 0.04, 0.42, 0.0, gold, "contacts", (0, 0, 0)))
            h = 0.5
        elif kind == "caps":
            for k in range(rnd.randint(2, 4)):
                hh = rnd.uniform(0.35, 0.75)
                bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.12, depth=hh,
                                                    location=((k % 2) * 0.28 - 0.14, (k // 2) * 0.28 - 0.14, hh / 2))
                c = bpy.context.active_object
                c.data.materials.append(steel)
                parts.append(c)
                h = max(h, hh)
        elif kind == "sink":
            parts.append(shapes.beveled_box(0.7, 0.06, 0.7, 0.0, steel, "base", (0, 0, 0)))
            for k in range(7):
                parts.append(shapes.beveled_box(0.035, 0.4, 0.66, 0.0, steel, "fin", (-0.3 + k * 0.1, 0, 0.06)))
            h = 0.46
        elif kind == "chip":
            w = rnd.uniform(0.45, 0.7)
            parts.append(shapes.beveled_box(w, 0.12, w, 0.02, dark, "chip", (0, 0, 0)))
            parts.append(shapes.beveled_box(w + 0.08, 0.03, w + 0.08, 0.0, gold, "legs", (0, 0, 0)))
            h = 0.12
        else:  # a mini rack: a slim tower with a lit seam
            hh = rnd.choice((0.5, 0.8, 1.3))
            parts.append(shapes.beveled_box(0.42, hh, 0.42, 0.02, ctx.mat("monolith"), "rack", (0, 0, 0)))
            glow.append(shapes.beveled_box(0.03, hh * 0.7, 0.02, 0.0, rnd.choice(leds[1:3]), "seam", (x, y - 0.22, z + hh * 0.15)))
            h = hh
        obj = shapes._join(parts, (0, 0, 0), "component")
        obj.rotation_euler = (0, 0, rnd.choice((0, math.pi / 2)))
        obj.location = Vector(obj.location) + Vector((x, y, z))
        body.append(obj)
        glow.append(shapes.beveled_box(0.07, 0.04, 0.07, 0.0, rnd.choice(leds), "led", (x + 0.12, y + 0.12, z + h)))
    shapes._join(body, (0, 0, 0), "systems_components").parent = root
    lit = shapes._join(glow, (0, 0, 0), "emit_systems_10")
    roles.name(lit, "emit_systems_10")
    lit.parent = root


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
