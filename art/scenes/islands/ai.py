"""The AI-in-business island (Kness Group): bright engineering daylight on
rocky terraces. Wind turbines stand on a ridge, a solar field fills the lower
terrace, the company building sits on a plateau with its ERP bridge, a power
line climbs the slope, and a stream falls off the edge (hydro power). Under
the rock: strata, glowing battery cells and hanging pipes."""
import math
import random

import bpy
from mathutils import Vector

from lib import roles, shapes, terrain

TERRACE = 0.8


def _empty(name, location, parent):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    roles.name(e, name)
    e.parent = parent
    e.location = location
    return e


def _height(x, y):
    ridge = 3.6 * math.exp(-((y - 4.0) / 2.0) ** 2) * (0.75 + 0.25 * math.cos(x / 2.6))
    plateau = 0.8 * math.exp(-(((x + 1.0) / 2.4) ** 2 + ((y - 1.2) / 1.6) ** 2))
    h = max(ridge, plateau) + 0.35 * terrain.fbm(x * 0.4, y * 0.4, 2)
    if y < -1.0:  # the solar terrace stays flat
        h = min(h, 0.0)
    return max(0.0, round(h / TERRACE) * TERRACE)


def build(root, ctx):
    rnd = random.Random(5)
    r = ctx.radius
    mats = [ctx.mat("ground"), ctx.mat("grass_hi"), ctx.mat("cliff")]
    mat_fn = lambda z, slope: 2 if slope > 0.45 else (1 if z > 1.5 else 0)
    # the land covers the rock's top edge and sits a hair above it, so the flat
    # rock face underneath never shows (it bakes black, shadowed by the land)
    land = terrain.heightfield(r + 0.15, 0.42, _height, mat_fn, mats, name="ai_land")
    land.location.z = 0.03
    land.parent = root

    # turbines on the ridge, rotors separate so they can spin
    for k, (x, y, rps) in enumerate(((-2.0, 4.4, "0.2"), (0.8, 4.8, "0.25"), (3.4, 4.0, "0.3"))):
        tower, rotor = shapes.turbine(6.6, ctx.mat("turbine"), location=(x, y, _height(x, y)), facing_deg=0, name=f"ai_turbine{k}")
        roles.name(rotor, f"spin_z_{rps}")
        tower.parent = root
        rotor.parent = root

    # the solar field on the flat lower terrace
    for i in range(5):
        for j in range(3):
            p = shapes.solar_panel(1.15, 0.75, 28, ctx.mat("panel_frame"), ctx.mat("cells"),
                                   location=(-5.0 + i * 1.3, -4.6 + j * 1.15, 0), name=f"ai_panel{i}{j}")
            p.parent = root

    # the company building on its plateau
    base_z = _height(-1.0, 1.2)
    hq = [
        shapes.beveled_box(3.0, 2.2, 2.0, 0.06, ctx.mat("building"), "ai_hq", (-1.0, 1.0, base_z)),
        shapes.beveled_box(1.4, 4.2, 1.4, 0.06, ctx.mat("building"), "ai_hq_tower", (-1.9, 1.4, base_z)),
        shapes.beveled_box(3.1, 0.2, 2.1, 0.04, ctx.mat("roof"), "ai_hq_roof", (-1.0, 1.0, base_z + 2.2)),
    ]
    for o in hq:
        o.parent = root
    win = []
    for row in range(2):
        for col in range(4):
            win.append(shapes.beveled_box(0.4, 0.4, 0.05, 0.0, ctx.mat("emit", emission=1.6), f"ai_win{row}{col}",
                                          (-2.1 + col * 0.74, -0.02, base_z + 0.5 + row * 0.9)))
    for row in range(4):
        win.append(shapes.beveled_box(0.48, 0.48, 0.05, 0.0, ctx.mat("emit", emission=1.6), f"ai_twin{row}",
                                      (-1.9, 0.68, base_z + 2.6 + row * 0.42)))
    w = shapes._join(win, (0, 0, 0), "emit_ai_1")
    roles.name(w, "emit_ai_1")
    w.parent = root

    # the ERP bridge with request wagons, from the building to a data block
    erp = shapes.beveled_box(1.2, 1.5, 1.2, 0.06, ctx.mat("glass"), "ai_erp", (2.4, -1.8, 0))
    beam = shapes.beveled_box(0.45, 0.14, 3.4, 0.03, ctx.mat("roof"), "ai_erp_beam", (0.9, -0.5, 1.3))
    beam.rotation_euler = (0, 0, math.atan2(-2.6, 3.1) + math.pi / 2)
    wagons = [shapes.beveled_box(0.26, 0.2, 0.38, 0.03, ctx.mat("wagon_a" if k % 2 else "wagon_b"), f"ai_wagon{k}",
                                 (0.0 + k * 0.6, 0.2 - k * 0.5, 1.44)) for k in range(4)]
    for o in [erp, beam] + wagons:
        o.parent = root

    # the power line climbing from the front up to the ridge
    scale, h = 0.62, 5.6
    bases = [Vector((-6.0, 0.2, 0)), Vector((-5.0, 2.4, 0)), Vector((-3.8, 4.4, 0)), Vector((-1.0, 6.2, 0))]
    tips = []
    for k, b in enumerate(bases):
        b.z = _height(b.x, b.y)
        py = shapes.pylon(h, ctx.mat("pylon"), location=b, name=f"ai_pylon{k}")
        py.scale = (scale, scale, scale)
        py.rotation_euler = (0, 0, math.radians(70))
        py.parent = root
        rot = math.radians(70)
        tips.append([b + Vector((s * 2.4 * scale * math.cos(rot), s * 2.4 * scale * math.sin(rot), (h * 0.85 - 0.1) * scale)) for s in (-1, 1)])
    wire_path = []
    for side in (0, 1):
        pts = []
        for k in range(len(tips) - 1):
            span = shapes.catenary(tips[k][side], tips[k + 1][side], 0.5, 10)
            pts += span if k == 0 else span[1:]
        wire = shapes.rope(pts, 0.025, ctx.mat("wire"), name=f"ai_wire{side}")
        wire.parent = root
        if side == 0:
            wire_path = pts
    for i, p in enumerate(wire_path):
        _empty(f"path_powerline_{i:02d}", p, root)

    # a stream from the ridge down the terraces and off the edge
    stream = [Vector((4.6, 3.0, 0)), Vector((5.2, 1.8, 0)), Vector((5.9, 0.6, 0)), Vector((6.9, -0.2, 0))]
    for p in stream:
        p.z = _height(p.x, p.y) + 0.06
    water = terrain.strip(stream, 0.6, ctx.mat("water", emission=0.35), name="ai_stream")
    fall = terrain.strip([Vector((7.15, -0.35, 0.0)), Vector((7.4, -0.45, -2.0)), Vector((7.55, -0.5, -5.0)), Vector((7.6, -0.55, -8.5))],
                         0.7, ctx.mat("water", emission=0.35), name="ai_fall", up=True)
    for o in (water, fall):
        o.parent = root

    # underneath: glowing battery cells set into the rock, and hanging pipes
    cells = []
    for k in range(10):
        a = 2 * math.pi * k / 10 + rnd.uniform(-0.15, 0.15)
        rho = r * 0.68
        z = -terrain.depth_under(r, rho) + 0.2
        c = shapes.beveled_box(0.7, 1.2, 0.45, 0.04, ctx.mat("battery", emission=3.5), f"ai_cell{k}",
                               (rho * math.cos(a), rho * math.sin(a), z - 0.9))
        c.rotation_euler = (0, 0, a)
        cells.append(c)
    bc = shapes._join(cells, (0, 0, 0), "emit_ai_2")
    roles.name(bc, "emit_ai_2")
    bc.parent = root
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.6
        top = Vector((r * 0.4 * math.cos(a), r * 0.4 * math.sin(a), -4.0))
        pipe = shapes.rope([top, top + Vector((0, 0, -4.5))], 0.12, ctx.mat("pylon"), name=f"ai_pipe{k}")
        pipe.parent = root

    for i, (x, y) in enumerate(((-5.8, -1.6), (5.6, -2.8), (1.4, -5.6), (-3.2, 2.6), (4.8, 2.0))):
        t = shapes.voxel_tree(rnd.uniform(1.5, 2.1), 300 + i, (ctx.mat("rock"), ctx.mat("ground")),
                              location=(x, y, _height(x, y)), name=f"ai_tree{i}")
        t.parent = root
