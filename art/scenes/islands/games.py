"""The Games & creativity island: magic dusk. Voxel trees and stepped blocks
(a nod to the Minecraft mods), a glowing rune circle, an upright portal for
the spell videos, a small race track where the learning cars drive, and two
game-jam trophies. Recognizable with every label removed."""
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
    rnd = random.Random(7)
    r = ctx.radius

    # stepped voxel blocks around the rim, like terrain cut into cubes
    blocks = []
    for k in range(14):
        a = 2 * math.pi * k / 14 + rnd.uniform(-0.15, 0.15)
        d = r * rnd.uniform(0.72, 0.9)
        h = rnd.choice((0.5, 0.9, 1.3))
        mat = ctx.mat("stone") if k % 3 == 0 else ctx.mat("ground")
        blocks.append(shapes.beveled_box(1.0, h, 1.0, 0.05, mat, f"games_block{k}",
                                         (d * math.cos(a), d * math.sin(a), 0)))
    _parent(blocks, root)

    # voxel trees, orange and violet leaves
    trees = []
    spots = [(-4.6, 1.8), (-3.6, 3.9), (-1.2, 5.2), (4.9, 2.6), (3.6, 4.6), (-5.2, -1.4), (5.4, -0.4)]
    for i, (x, y) in enumerate(spots):
        leaves = ctx.mat("leaf_a") if i % 2 else ctx.mat("leaf_b")
        trees.append(shapes.voxel_tree(rnd.uniform(2.4, 3.4), 100 + i, (ctx.mat("trunk"), leaves),
                                       location=(x, y, 0), name=f"games_tree{i}"))
    _parent(trees, root)

    # rune circle on the ground
    runes = shapes.rune_ring(1.7, ctx.mat("emit", emission=2.5), location=(-1.6, -0.4, 0))
    roles.name(runes, "emit_games_1")
    runes.parent = root

    # portal standing on a plinth, facing the overview camera (-y)
    plinth = shapes.beveled_box(3.2, 0.5, 1.2, 0.06, ctx.mat("stone"), "games_plinth", (1.6, 2.2, 0))
    ring, core = shapes.portal(1.45, ctx.mat("emit", emission=2.2), ctx.mat("core"), location=(1.6, 2.2, 2.05))
    roles.name(ring, "emit_games_2")
    _parent([plinth, ring, core], root)
    _empty("sparks_games", (1.6, 2.2, 2.05), root)

    # race track with three cars; the path empties trace its centreline
    centre = Vector((1.4, -3.4, 0.06))
    pts = []
    n = 28
    for i in range(n):
        a = 2 * math.pi * i / n
        rx = 2.7 + 0.35 * math.sin(3 * a)
        ry = 1.35 + 0.2 * math.cos(2 * a)
        pts.append(centre + Vector((rx * math.cos(a), ry * math.sin(a), 0)))
    track = shapes.track(pts, 0.62, ctx.mat("track"), name="games_track")
    kerb = shapes.track([centre + (p - centre) * 1.0 + Vector((0, 0, 0.01)) for p in pts], 0.08,
                        ctx.mat("line"), name="games_trackline")
    _parent([track, kerb], root)
    for i, p in enumerate(pts):
        _empty(f"path_track_{i:02d}", p + Vector((0, 0, 0.05)), root)
    for k, colour in enumerate(("car_a", "car_b", "car_c")):
        car = shapes.beveled_box(0.26, 0.22, 0.42, 0.04, ctx.mat(colour), f"car_track_{k}",
                                 pts[k * 9] + Vector((0, 0, 0.02)))
        roles.name(car, f"car_track_{k}")
        car.parent = root

    # two trophies at the back: 7th of ~163 and 3rd of 46
    cups = []
    for k, (x, y, h) in enumerate(((-3.0, -3.6, 1.1), (-2.0, -4.3, 0.85))):
        base = shapes.beveled_box(0.7, 0.35, 0.7, 0.04, ctx.mat("stone"), f"games_cupbase{k}", (x, y, 0))
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.16, radius2=0.42, depth=h,
                                        location=(x, y, 0.35 + h / 2))
        bowl = bpy.context.active_object
        bowl.name = f"games_cup{k}"
        bowl.data.materials.append(ctx.mat("gold"))
        cups += [base, bowl]
    _parent(cups, root)

    # dusk light local to this island: violet from the portal side, orange fill
    for name, colour, power, loc in (("games_violet", (0.62, 0.42, 1.0), 2600, (1.6, 0.5, 5)),
                                     ("games_orange", (1.0, 0.55, 0.25), 1500, (-4, -4, 4))):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.color = colour
        data.size = 4
        light = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(light)
        light.parent = root
        light.location = loc
        light.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
