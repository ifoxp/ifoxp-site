"""The Systems island: a city at night on a flat top. Blocks of towers with lit
windows, amber circuit-like streets, an antenna with a red light, a ring road
where a car laps (the browser game ports), a phone and a PC joined by a beam
of data (Kermo). Under the rock: basalt columns, dangling cables and a server
pod with lit windows."""
import math
import random

import bpy
from mathutils import Vector

from lib import roles, shapes, terrain


def _empty(name, location, parent):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    roles.name(e, name)
    e.parent = parent
    e.location = location
    return e


def _path(prefix, pts, root):
    for i, p in enumerate(pts):
        _empty(f"path_{prefix}_{i:02d}", p, root)


def _densify(pts, step):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int((b - a).length / step))
        out += [a.lerp(b, (i + 1) / n) for i in range(n)]
    return out


def build(root, ctx):
    rnd = random.Random(3)
    r = ctx.radius
    pitch = 1.3

    # city blocks: a grid of towers, every third row and column left as a street
    windows = {q: [] for q in range(4)}
    towers = []
    for gi in range(-4, 5):
        for gj in range(-4, 5):
            if gi % 3 == 0 or gj % 3 == 0:
                continue
            x, y = gi * pitch, gj * pitch
            d = math.hypot(x, y)
            if d > 5.3 or (x < -1.8 and y < -2.4):
                continue
            h = max(0.7, 4.2 * math.exp(-(d / 3.6) ** 2) + rnd.uniform(-0.4, 1.0))
            w = rnd.uniform(0.75, 1.0)
            mat = ctx.mat("building_a" if (gi + gj) % 2 else "building_b")
            towers.append(shapes.beveled_box(w, h, w, 0.05, mat, f"sys_tower{gi}_{gj}", (x, y, 0)))
            q = (0 if x >= 0 else 1) + (0 if y >= 0 else 2)
            warm = rnd.random() < 0.6
            for row in range(int(h / 0.55)):
                if rnd.random() < 0.35:
                    continue
                z = 0.35 + row * 0.55
                windows[q].append(shapes.beveled_box(w * 0.7, 0.16, 0.04, 0.0,
                                                     ctx.mat("window_warm" if warm else "window_cyan", emission=2.2),
                                                     f"sys_win{gi}_{gj}_{row}", (x, y - w / 2 - 0.02, z)))
    for t in towers:
        t.parent = root
    for q, parts in windows.items():
        if parts:
            obj = shapes._join(parts, (0, 0, 0), f"emit_systems_{q + 1}")
            roles.name(obj, f"emit_systems_{q + 1}")
            obj.parent = root

    # the antenna at the centre with a red light on top
    mast = shapes.pylon(5.5, ctx.mat("building_b"), location=(0, 0.3, 4.0), name="sys_mast")
    mast.scale = (0.35, 0.35, 1.0)
    mast.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.18, location=(0, 0.3, 10.4))
    beacon = bpy.context.active_object
    beacon.data.materials.append(ctx.mat("red", emission=6.0))
    roles.name(beacon, "emit_systems_5")
    beacon.parent = root

    # amber street traces with data packets on them
    trace_a = [Vector(p) for p in ((-5.4, 0.0, 0.03), (5.4, 0.0, 0.03))]
    trace_b = [Vector(p) for p in ((0.0, -5.4, 0.03), (0.0, 5.4, 0.03))]
    for name, pts in (("a", trace_a), ("b", trace_b)):
        dense = _densify(pts, 0.5)
        line = terrain.strip(dense, 0.12, ctx.mat("trace", emission=1.4), name=f"sys_street_{name}")
        line.parent = root
        _path(f"trace_{name}", [p + Vector((0, 0, 0.05)) for p in dense], root)
    for k, (a, b) in enumerate((((-3.9, -5.0), (-3.9, 5.0)), ((3.9, -5.0), (3.9, 5.0)), ((-5.0, 3.9), (5.0, 3.9)), ((-5.0, -3.9), (5.0, -3.9)))):
        line = terrain.strip(_densify([Vector((*a, 0.03)), Vector((*b, 0.03))], 0.5), 0.07,
                             ctx.mat("trace", emission=0.9), name=f"sys_street_x{k}")
        line.parent = root

    # the ring road and its car
    ring = [Vector((6.1 * math.cos(2 * math.pi * i / 40), 6.1 * math.sin(2 * math.pi * i / 40), 0.04)) for i in range(40)]
    road = shapes.track(ring, 0.6, ctx.mat("road"), name="sys_road")
    road.parent = root
    _path("nightcar", [p + Vector((0, 0, 0.05)) for p in ring], root)
    car = shapes.beveled_box(0.22, 0.2, 0.38, 0.04, ctx.mat("trace", emission=0.8), "car_nightcar_0", ring[0] + Vector((0, 0, 0.02)))
    roles.name(car, "car_nightcar_0")
    car.parent = root

    # Kermo: a PC and a phone in the open plaza, a beam of data arching between
    pc = shapes.beveled_box(0.9, 1.6, 1.3, 0.05, ctx.mat("building_b"), "sys_pc", (-4.4, -3.4, 0))
    screen = shapes.beveled_box(1.4, 0.9, 0.08, 0.02, ctx.mat("window_cyan", emission=2.0), "emit_systems_6", (-3.2, -3.9, 0.7))
    roles.name(screen, "emit_systems_6")
    phone = shapes.beveled_box(0.45, 0.85, 0.07, 0.03, ctx.mat("asphalt"), "sys_phone", (-2.2, -4.6, 0.2))
    phone.rotation_euler = (math.radians(-18), 0, math.radians(-10))
    for o in (pc, screen, phone):
        o.parent = root
    _path("beam", shapes.catenary(Vector((-3.2, -3.9, 1.6)), Vector((-2.2, -4.6, 0.9)), -1.2, 14), root)

    # underneath: hanging basalt, dangling cables, a server pod with lit windows
    cols = terrain.hanging_columns(r, 16, 5, ctx.mat("basalt"), name="sys_hang")
    cols.parent = root
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        p0 = Vector((r * 0.75 * math.cos(a), r * 0.75 * math.sin(a), -1.0))
        p1 = Vector((r * 0.55 * math.cos(a + 0.9), r * 0.55 * math.sin(a + 0.9), -1.6))
        cable = shapes.rope(shapes.catenary(p0, p1, 3.5, 16), 0.07, ctx.mat("asphalt"), name=f"sys_cable{k}")
        cable.parent = root
    pod = shapes.beveled_box(2.8, 1.8, 2.8, 0.08, ctx.mat("building_b"), "sys_pod", (0.4, -0.6, -10.0))
    pod.parent = root
    pod_win = [shapes.beveled_box(0.42, 0.42, 0.05, 0.0, ctx.mat("window_cyan", emission=3.5), f"sys_podwin{k}",
                                  (-0.6 + k * 0.66, -2.02, -9.3)) for k in range(4)]
    pw = shapes._join(pod_win, (0, 0, 0), "emit_systems_7")
    roles.name(pw, "emit_systems_7")
    pw.parent = root
    tether = shapes.rope([Vector((0.4, -0.6, -8.2)), Vector((0.4, -0.6, -4.0))], 0.06, ctx.mat("asphalt"), name="sys_tether")
    tether.parent = root

    for name, colour, power, loc in (("sys_cyan", (0.35, 0.9, 1.0), 380, (-1.5, 1.5, 4.0)),
                                     ("sys_amber", (1.0, 0.65, 0.3), 260, (1.5, -2.0, 3.0)),
                                     ("sys_under", (0.35, 0.9, 1.0), 300, (0.0, 0.0, -7.0))):
        data = bpy.data.lights.new(name, "POINT")
        data.energy = power
        data.color = colour
        data.shadow_soft_size = 1.0
        light = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(light)
        light.parent = root
        light.location = loc
