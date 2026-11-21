"""The AI-in-business island (Kness Group): bright engineering daylight.
Terraced green land, a field of solar panels, wind turbines, the company
building with lit windows, a small "ERP bridge" carrying request wagons, and a
power line whose wires sag on a true catenary. Reads as an energy company
with every label removed."""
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


def build(root, ctx):
    rnd = random.Random(5)

    # two terraces at the back right, where the turbines stand
    terraces = [
        shapes.beveled_box(6.0, 0.45, 4.2, 0.08, ctx.mat("terrace"), "ai_terrace1", (2.6, 2.6, 0)),
        shapes.beveled_box(3.8, 0.9, 2.6, 0.08, ctx.mat("terrace"), "ai_terrace2", (3.2, 3.2, 0)),
    ]
    _parent(terraces, root)

    # solar field at the front left, every panel tilted toward the sun
    panels = []
    for i in range(4):
        for j in range(3):
            p = shapes.solar_panel(1.25, 0.8, 28, ctx.mat("panel_frame"), ctx.mat("cells"),
                                   location=(-5.0 + i * 1.45, -4.3 + j * 1.25, 0), name=f"ai_panel{i}{j}")
            p.rotation_euler = (0, 0, 0)
            panels.append(p)
    _parent(panels, root)

    # wind turbines on the terraces; rotors are separate so they can spin
    for k, (x, y, z, h, rps) in enumerate(((2.0, 2.0, 0.45, 6.2, "0.2"), (4.6, 1.6, 0.45, 5.4, "0.25"),
                                           (3.4, 3.8, 0.9, 6.8, "0.3"))):
        tower, rotor = shapes.turbine(h, ctx.mat("turbine"), location=(x, y, z), facing_deg=0, name=f"ai_turbine{k}")
        roles.name(rotor, f"spin_z_{rps}")
        tower.parent = root
        rotor.parent = root

    # the company building: a block, a tower, a roof, and lit windows
    hq = [
        shapes.beveled_box(3.2, 2.4, 2.2, 0.06, ctx.mat("building"), "ai_hq", (-1.0, 1.6, 0)),
        shapes.beveled_box(1.5, 4.6, 1.5, 0.06, ctx.mat("building"), "ai_hq_tower", (-1.9, 2.0, 0)),
        shapes.beveled_box(3.3, 0.2, 2.3, 0.04, ctx.mat("roof"), "ai_hq_roof", (-1.0, 1.6, 2.4)),
    ]
    _parent(hq, root)
    windows = []
    for row in range(2):
        for col in range(4):
            windows.append(shapes.beveled_box(0.42, 0.42, 0.05, 0.0, ctx.mat("emit", emission=1.6), f"ai_win{row}{col}",
                                              (-2.15 + col * 0.78, 0.48, 0.55 + row * 0.95)))
    for row in range(4):
        windows.append(shapes.beveled_box(0.5, 0.5, 0.05, 0.0, ctx.mat("emit", emission=1.6), f"ai_twin{row}",
                                          (-1.9, 1.22, 2.7 + row * 0.45)))
    win = shapes._join(windows, (0, 0, 0), "emit_ai_1")
    roles.name(win, "emit_ai_1")
    win.parent = root

    # the ERP bridge: a beam from the building to a data block, with wagons on it
    erp = shapes.beveled_box(1.3, 1.6, 1.3, 0.06, ctx.mat("glass"), "ai_erp", (2.6, -1.6, 0))
    beam = shapes.beveled_box(0.5, 0.16, 3.6, 0.03, ctx.mat("roof"), "ai_erp_beam", (1.0, -0.2, 1.3))
    beam.rotation_euler = (0, 0, math.atan2(-1.6 - 1.2, 2.6 + 0.6) + math.pi / 2)
    wagons = [shapes.beveled_box(0.28, 0.22, 0.4, 0.03, ctx.mat("wagon_a" if k % 2 else "wagon_b"),
                                 f"ai_wagon{k}", (0.1 + k * 0.62, 0.4 - k * 0.55, 1.46)) for k in range(4)]
    _parent([erp, beam] + wagons, root)

    # footpaths between buildings
    path = shapes.beveled_box(0.7, 0.03, 5.0, 0.0, ctx.mat("path"), "ai_path", (0.8, -0.8, 0))
    path.rotation_euler = (0, 0, math.radians(35))
    path.parent = root

    # the power line: four small pylons across the island, wires on a catenary
    scale = 0.62
    h = 5.6
    line_pts = [Vector((-6.2, 4.0, 0)), Vector((-3.4, 5.4, 0)), Vector((-0.4, 6.0, 0)), Vector((2.6, 6.1, 0))]
    tips = []
    for k, base in enumerate(line_pts):
        py = shapes.pylon(h, ctx.mat("pylon"), location=base, name=f"ai_pylon{k}")
        py.scale = (scale, scale, scale)
        py.rotation_euler = (0, 0, math.radians(20))
        py.parent = root
        rot = math.radians(20)
        tips.append([base + Vector((s * 2.4 * scale * math.cos(rot), s * 2.4 * scale * math.sin(rot),
                                    (h * 0.85 - 0.1) * scale)) for s in (-1, 1)])
    wire_path = []
    for side in (0, 1):
        pts = []
        for k in range(len(tips) - 1):
            span = shapes.catenary(tips[k][side], tips[k + 1][side], 0.55, 10)
            pts += span if k == 0 else span[1:]
        w = shapes.rope(pts, 0.025, ctx.mat("wire"), name=f"ai_wire{side}")
        w.parent = root
        if side == 0:
            wire_path = pts
    for i, p in enumerate(wire_path):
        _empty(f"path_powerline_{i:02d}", p, root)

    # a few trees so the land feels alive
    trees = []
    for i, (x, y) in enumerate(((-5.6, 1.0), (-4.4, 2.6), (5.8, -1.2), (0.6, -5.4), (-2.6, -5.8))):
        trees.append(shapes.voxel_tree(rnd.uniform(1.6, 2.2), 300 + i, (ctx.mat("rock"), ctx.mat("ground")),
                                       location=(x, y, 0), name=f"ai_tree{i}"))
    _parent(trees, root)
