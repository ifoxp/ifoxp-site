"""The Systems island: night and hard surfaces. Basalt hex columns, server
monoliths with cyan strips, amber circuit traces in the ground, a phone and a
PC joined by a beam of data (Kermo), a sensor board (Silica), and a small night
track where a car laps (the browser game ports)."""
import math
import random

import bpy
from mathutils import Vector

from lib import roles, shapes


def _empty(name, location, parent):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    roles.name(e, name)
    e.parent = parent
    e.location = location
    e.empty_display_size = 0.2
    return e


def _parent(objs, root):
    for o in objs:
        o.parent = root


def _hex_column(radius, height, mat_side, mat_top, location, name):
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=radius, depth=height,
                                        location=(location[0], location[1], location[2] + height / 2))
    col = bpy.context.active_object
    col.name = name
    col.data.materials.append(mat_side)
    col.data.materials.append(mat_top)
    for p in col.data.polygons:
        p.use_smooth = False
        if p.normal.z > 0.9:
            p.material_index = 1
    return col


def _path(prefix, pts, root):
    for i, p in enumerate(pts):
        _empty(f"path_{prefix}_{i:02d}", p, root)


def build(root, ctx):
    rnd = random.Random(3)
    r = ctx.radius

    # basalt hex columns crowding the rim
    cols = []
    for k in range(22):
        a = 2 * math.pi * k / 22 + rnd.uniform(-0.1, 0.1)
        d = r * rnd.uniform(0.74, 0.92)
        cols.append(_hex_column(rnd.uniform(0.45, 0.7), rnd.uniform(0.4, 2.2), ctx.mat("column"), ctx.mat("column_top"),
                                (d * math.cos(a), d * math.sin(a), 0), f"sys_col{k}"))
    _parent(cols, root)

    # server monoliths with glowing strips
    for k, (x, y, h) in enumerate(((-2.6, 2.4, 3.6), (-1.0, 3.4, 4.6), (0.8, 3.0, 3.2), (-3.8, 0.6, 2.8), (2.4, 3.8, 4.0))):
        body, strip = shapes.monolith(h, ctx.mat("monolith"), ctx.mat("emit", emission=3.0), location=(x, y, 0),
                                      name=f"sys_mono{k}")
        roles.name(strip, f"emit_systems_{k + 1}")
        _parent([body, strip], root)

    # circuit traces: two amber lines that turn at right angles, like a board
    trace_a = [Vector(p) for p in ((-5.4, -1.0, 0.03), (-3.0, -1.0, 0.03), (-3.0, -2.6, 0.03), (-0.4, -2.6, 0.03),
                                   (-0.4, 0.4, 0.03), (1.8, 0.4, 0.03), (1.8, 2.0, 0.03), (2.4, 2.6, 0.03))]
    trace_b = [Vector(p) for p in ((5.4, -0.6, 0.03), (3.6, -0.6, 0.03), (3.6, 1.2, 0.03), (0.6, 1.2, 0.03),
                                   (0.6, 2.2, 0.03), (-1.0, 2.2, 0.03), (-1.0, 2.9, 0.03), (-1.0, 3.2, 0.03))]
    for name, pts in (("a", trace_a), ("b", trace_b)):
        dense = _densify(pts, 0.5)
        line = shapes.rope(dense, 0.05, ctx.mat("trace", emission=1.2), name=f"sys_trace_{name}")
        line.scale = (1, 1, 0.4)
        line.parent = root
        _path(f"trace_{name}", dense, root)

    # a PC block and a phone slab, with a beam of data arching between them (Kermo)
    pc = shapes.beveled_box(1.0, 1.9, 1.6, 0.05, ctx.mat("pc"), "sys_pc", (-4.4, -3.4, 0))
    screen = shapes.beveled_box(1.9, 1.2, 0.08, 0.02, ctx.mat("pc"), "sys_monitor", (-3.0, -3.8, 0.9))
    phone = shapes.beveled_box(0.55, 1.05, 0.08, 0.03, ctx.mat("phone"), "sys_phone", (0.6, -4.6, 0.25))
    phone.rotation_euler = (math.radians(-18), 0, math.radians(-10))
    _parent([pc, screen, phone], root)
    glow = shapes.beveled_box(1.7, 1.0, 0.02, 0.0, ctx.mat("emit", emission=2.0), "emit_systems_6", (-3.0, -3.85, 1.0))
    roles.name(glow, "emit_systems_6")
    glow.parent = root
    beam = shapes.catenary(Vector((-2.6, -3.8, 1.8)), Vector((0.6, -4.5, 1.0)), -1.6, 16)
    _path("beam", beam, root)

    # a sensor board on a stand (Silica)
    board = shapes.beveled_box(1.6, 1.1, 0.1, 0.03, ctx.mat("board"), "sys_board", (3.4, -2.8, 0.8))
    leg = shapes.beveled_box(0.12, 0.8, 0.12, 0.0, ctx.mat("column"), "sys_board_leg", (3.4, -2.8, 0))
    dots = [shapes.beveled_box(0.12, 0.12, 0.03, 0.0, ctx.mat("trace", emission=2.5), f"sys_led{k}",
                               (2.9 + (k % 4) * 0.32, -2.87, 1.05 + (k // 4) * 0.3)) for k in range(8)]
    leds = shapes._join(dots, (0, 0, 0), "emit_systems_7")
    roles.name(leds, "emit_systems_7")
    _parent([board, leg, leds], root)

    # the night track: a tight loop with one car lapping
    centre = Vector((3.2, 0.6, 0.05))
    loop = []
    for i in range(20):
        a = 2 * math.pi * i / 20
        loop.append(centre + Vector((1.5 * math.cos(a) + 0.3 * math.cos(2 * a), 1.0 * math.sin(a), 0)))
    track = shapes.track(loop, 0.5, ctx.mat("track"), name="sys_track")
    track.parent = root
    _path("nightcar", [p + Vector((0, 0, 0.05)) for p in loop], root)
    car = shapes.beveled_box(0.36, 0.2, 0.22, 0.04, ctx.mat("car", emission=0.6), "car_nightcar_0",
                             loop[0] + Vector((0, 0, 0.02)))
    roles.name(car, "car_nightcar_0")
    car.parent = root

    # local night lights: cyan from the servers, amber low over the traces
    for name, colour, power, loc in (("sys_cyan", (0.35, 0.9, 1.0), 260, (-1.2, 2.0, 3.5)),
                                     ("sys_amber", (1.0, 0.65, 0.3), 160, (0.5, -1.5, 2.5))):
        data = bpy.data.lights.new(name, "POINT")
        data.energy = power
        data.color = colour
        data.shadow_soft_size = 1.0
        light = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(light)
        light.parent = root
        light.location = loc


def _densify(pts, step):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int((b - a).length / step))
        out += [a.lerp(b, (i + 1) / n) for i in range(n)]
    return out
