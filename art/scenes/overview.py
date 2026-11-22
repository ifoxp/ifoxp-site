"""The overview: three floating islands over a sea of clouds, joined by rope
bridges. Run: art/run.sh scenes/overview.py [-- --only games]

--only rebuilds one island in full and leaves the others as bare rocks, for
fast iteration on a single island."""
import math
import os
import sys

# the art folder, wherever it was copied: /w/art in Docker, ~/ifoxp/art on the PC
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import bake, export, palette, roles, shapes, stage  # noqa: E402
from scenes.islands import ai, games, systems  # noqa: E402

ISLANDS = {
    # id: (radius m, angle on the 15 m circle, height m, seed, builder)
    "systems": (7.0, 200, -1.6, 11, systems),
    "ai": (7.6, 340, 0.0, 23, ai),
    "games": (6.8, 90, 1.6, 37, games),
}
CIRCLE = 15.0
# Each island is baked under its own time of day: one sun direction for the
# whole world, but its strength and colour, and the sky, change per bake.
LIGHTING = {
    "systems": {"sun": 0.35, "sun_colour": (0.6, 0.72, 1.0), "sky": "night_sky", "sky_strength": 0.45},
    "ai": {"sun": 3.2, "sun_colour": (1.0, 0.97, 0.92), "sky": "day_sky", "sky_strength": 1.0},
    "games": {"sun": 1.5, "sun_colour": (1.0, 0.6, 0.38), "sky": "dusk_sky", "sky_strength": 0.75},
}
# The browser's default overview camera uses the same numbers (world/src/rig.ts):
# 62 m away, 22 m up, looking 4 m below the origin, 42 degree vertical field of
# view. The rocks hang about 12 m below their tops, so the target sits low.
CAMERA = (0.0, -62.0, 22.0)
TARGET = (0.0, 0.0, -4.0)


class Ctx:
    """What an island builder gets: its id, radius, and palette shortcuts."""

    def __init__(self, island, radius):
        self.island = island
        self.radius = radius

    def mat(self, swatch, emission=0.0):
        return palette.material(self.island, swatch, emission)


def args():
    """--only <island> rebuilds one island in full; --samples N sets bake quality."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 64
    return only, samples


def island_centre(island):
    r, angle, h, _, _ = ISLANDS[island]
    a = math.radians(angle)
    return Vector((CIRCLE * math.cos(a), CIRCLE * math.sin(a), h))


def build(only=None, samples=64):
    stage.empty_scene()
    stage.add_sun()
    stage.set_world()
    scene = bpy.context.scene

    for island, (radius, _, _, seed, builder) in ISLANDS.items():
        col = bpy.data.collections.new(island)
        scene.collection.children.link(col)
        bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[island]
        centre = island_centre(island)

        root = bpy.data.objects.new("root", None)
        col.objects.link(root)
        roles.name(root, f"island_{island}")
        root.location = centre

        ctx = Ctx(island, radius)
        rock = shapes.rock_base(radius, seed, ctx.mat("ground"), ctx.mat("rock"), name=f"{island}_rock")
        rock.parent = root

        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=3, location=(0, 0, 0.5))
        pick = bpy.context.active_object
        roles.name(pick, f"pick_{island}")
        pick.parent = root
        pick.hide_render = True

        anchor = bpy.data.objects.new("anchor", None)
        col.objects.link(anchor)
        roles.name(anchor, f"anchor_{island}")
        anchor.parent = root
        anchor.location = (0, 0, 13)

        if only is None or only == island:
            builder.build(root, ctx)

    _bridges()

    for island in ISLANDS:
        _light_for(island)
        bake.bake_island(bpy.data.collections[island], f"out/overview_{island}.png", size=2048, samples=samples)
    _light_for("ai")
    bake.bake_each(list(bpy.data.collections["bridges"].objects), "out/overview", size=512, samples=samples)

    export.glb("out/overview.glb")
    stage.preview("out/overview.png", location=CAMERA, target=TARGET, size=(1600, 900))


def _light_for(island):
    cfg = LIGHTING[island]
    sun = bpy.data.objects["sun"].data
    sun.energy = cfg["sun"]
    sun.color = cfg["sun_colour"]
    bg = bpy.context.scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = palette.srgb_to_linear(palette.load()[island][cfg["sky"]])
    bg.inputs["Strength"].default_value = cfg["sky_strength"]


def _bridges():
    col = bpy.data.collections.new("bridges")
    bpy.context.scene.collection.children.link(col)
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children["bridges"]
    rope_mat = palette.material("test", "rock")
    plank_mat = palette.material("test", "trim")
    pairs = [("systems", "ai"), ("ai", "games"), ("games", "systems")]
    for a, b in pairs:
        ca, cb = island_centre(a), island_centre(b)
        d = (cb - ca).normalized()
        side = Vector((-d.y, d.x, 0)) * 0.7
        start = ca + d * (ISLANDS[a][0] - 0.4)
        end = cb - d * (ISLANDS[b][0] - 0.4)
        parts = []
        deck = shapes.catenary(start, end, 2.4, 24)
        for s in (1, -1):
            rail = [p + side * s + Vector((0, 0, 0.9)) for p in shapes.catenary(start, end, 2.1, 24)]
            parts.append(shapes.rope(rail, 0.05, rope_mat, name=f"rail_{a}_{b}_{s}"))
        for i, p in enumerate(deck[1:-1:1]):
            plank = shapes.beveled_box(1.6, 0.08, 0.32, 0.0, plank_mat, f"plank_{a}_{b}_{i}", p)
            plank.rotation_euler = (0, 0, math.atan2(d.y, d.x) + math.pi / 2)
            parts.append(plank)
        bridge = shapes._join(parts, (0, 0, 0), f"bridge_{a}_{b}")
        roles.name(bridge, f"bridge_{a}_{b}")


if __name__ == "__main__":
    import time
    started = time.time()
    build(*args())
    print(f"overview built in {time.time() - started:.1f} s")
