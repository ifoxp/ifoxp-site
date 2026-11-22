"""The Games & creativity island: magic dusk over voxel mountains. A peak of
stacked cubes (the Minecraft mods) with a crystal cap, a portal at its foot
for the spell videos, a glowing river that runs from the portal and falls off
the edge into the clouds, a valley with the learning-car track, game-jam
trophies, and violet crystals hanging under the rock."""
import math
import random

import bpy
from mathutils import Vector

from lib import roles, shapes, terrain

CELL = 0.6
STEP = 0.45
PORTAL = Vector((0.6, 0.9, 0.0))


def _empty(name, location, parent):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    roles.name(e, name)
    e.parent = parent
    e.location = location
    return e


def _height(x, y):
    peak = 6.6 * math.exp(-(((x - 0.4) / 2.3) ** 2 + ((y - 3.4) / 1.9) ** 2))
    side = 4.0 * math.exp(-(((x + 3.2) / 1.7) ** 2 + ((y - 2.0) / 1.6) ** 2))
    knoll = 2.2 * math.exp(-(((x - 4.4) / 1.3) ** 2 + ((y - 1.4) / 1.3) ** 2))
    h = max(peak, side, knoll) + 0.5 * terrain.fbm(x * 0.35, y * 0.35, 4)
    # keep the portal mouth, the river bed and the valley open
    if math.hypot(x - PORTAL.x, y - PORTAL.y) < 1.7:
        h = min(h, 0.0)
    if y < -1.2:
        h = min(h, 0.45 * max(0.0, terrain.fbm(x * 0.6, y * 0.6, 9)))
    return h


def build(root, ctx):
    rnd = random.Random(7)
    r = ctx.radius
    mats = [ctx.mat("ground"), ctx.mat("dirt"), ctx.mat("stone"), ctx.mat("snow", emission=0.4)]
    top = lambda h: 3 if h > 5.0 else (2 if h > 2.6 else 0)
    land, hmap = terrain.voxel_columns(r, CELL, STEP, _height, top, 2, mats, name="games_land")
    land.parent = root
    hz = lambda x, y: terrain.column_height(hmap, r, CELL, x, y)

    # trees on the lower slopes and in the valley
    for i, (x, y) in enumerate(((-4.6, 0.4), (-3.0, -0.4), (3.6, -0.2), (4.9, -1.6), (-5.0, -2.2),
                                (2.6, 3.9), (-1.6, 4.6), (-4.2, 3.8), (5.2, 2.8))):
        leaves = ctx.mat("leaf_a") if i % 2 else ctx.mat("leaf_b")
        t = shapes.voxel_tree(rnd.uniform(1.8, 2.8), 100 + i, (ctx.mat("trunk"), leaves),
                              location=(x, y, hz(x, y)), name=f"games_tree{i}")
        t.parent = root

    # the portal at the mountain's foot, facing the overview camera (-y)
    plinth = shapes.beveled_box(3.0, 0.4, 1.3, 0.06, ctx.mat("stone"), "games_plinth", (PORTAL.x, PORTAL.y, 0))
    ring, core = shapes.portal(1.35, ctx.mat("emit", emission=2.2), ctx.mat("core"),
                               location=(PORTAL.x, PORTAL.y, 1.75))
    roles.name(ring, "emit_games_2")
    for o in (plinth, ring, core):
        o.parent = root
    _empty("sparks_games", (PORTAL.x, PORTAL.y, 1.75), root)

    # a glowing river from the portal to the edge, then a fall into the clouds
    river_pts = [Vector(p) for p in ((PORTAL.x - 0.2, PORTAL.y - 0.7, 0.05), (-0.8, -0.3, 0.05), (-2.4, -0.9, 0.05),
                                     (-3.8, -1.2, 0.05), (-5.4, -1.5, 0.05), (-6.55, -1.7, 0.05))]
    river = terrain.strip(river_pts, 0.7, ctx.mat("river", emission=1.6), name="games_river")
    fall_pts = [Vector((-6.7, -1.75, 0.0)), Vector((-6.95, -1.8, -1.5)), Vector((-7.1, -1.85, -4.0)), Vector((-7.15, -1.9, -7.5))]
    fall = terrain.strip(fall_pts, 0.75, ctx.mat("river", emission=1.6), name="games_fall", up=True)
    magic = shapes._join([river, fall], (0, 0, 0), "emit_games_3")
    roles.name(magic, "emit_games_3")
    magic.parent = root

    # rune circle in the valley
    runes = shapes.rune_ring(1.15, ctx.mat("emit", emission=2.5), location=(-1.6, -2.6, 0))
    roles.name(runes, "emit_games_1")
    runes.parent = root

    # the learning-car track on the valley floor
    centre = Vector((2.5, -3.5, 0.06))
    pts = []
    for i in range(28):
        a = 2 * math.pi * i / 28
        pts.append(centre + Vector(((2.1 + 0.25 * math.sin(3 * a)) * math.cos(a), (1.05 + 0.12 * math.cos(2 * a)) * math.sin(a), 0)))
    track = shapes.track(pts, 0.55, ctx.mat("track"), name="games_track")
    line = shapes.track([p + Vector((0, 0, 0.01)) for p in pts], 0.07, ctx.mat("line"), name="games_trackline")
    track.parent = root
    line.parent = root
    for i, p in enumerate(pts):
        _empty(f"path_track_{i:02d}", p + Vector((0, 0, 0.05)), root)
    for k, colour in enumerate(("car_a", "car_b", "car_c")):
        car = shapes.beveled_box(0.24, 0.2, 0.4, 0.04, ctx.mat(colour), f"car_track_{k}", pts[k * 9] + Vector((0, 0, 0.02)))
        roles.name(car, f"car_track_{k}")
        car.parent = root

    # two game-jam trophies on pedestals
    for k, (x, y, h) in enumerate(((-2.9, -4.4, 1.0), (-1.9, -5.0, 0.8))):
        base = shapes.beveled_box(0.7, 0.35, 0.7, 0.04, ctx.mat("stone"), f"games_cupbase{k}", (x, y, 0))
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.15, radius2=0.4, depth=h, location=(x, y, 0.35 + h / 2))
        cup = bpy.context.active_object
        cup.name = f"games_cup{k}"
        cup.data.materials.append(ctx.mat("gold"))
        base.parent = root
        cup.parent = root

    # underneath: violet crystals and loose voxel chunks
    cr = terrain.crystals(r, 9, 21, ctx.mat("crystal", emission=1.8), name="emit_games_4")
    roles.name(cr, "emit_games_4")
    cr.parent = root
    for k in range(7):
        a = rnd.uniform(0, 2 * math.pi)
        d = r * rnd.uniform(1.05, 1.35)
        s = rnd.uniform(0.5, 1.1)
        chunk = shapes.beveled_box(s, s, s, 0.05, ctx.mat("stone" if k % 2 else "ground"), f"games_chunk{k}",
                                   (d * math.cos(a), d * math.sin(a), rnd.uniform(-5.0, -1.0)))
        chunk.rotation_euler = (rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(0, 1))
        chunk.parent = root

    for name, colour, power, loc in (("games_violet", (0.62, 0.42, 1.0), 2600, (0.6, -1.0, 4.5)),
                                     ("games_orange", (1.0, 0.55, 0.25), 1800, (-4.5, -4.5, 4)),
                                     ("games_under", (0.6, 0.4, 1.0), 900, (0.0, 0.0, -9))):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.color = colour
        data.size = 4
        light = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(light)
        light.parent = root
        light.location = loc
        light.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
