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
    "games": (6.8, 90, 1.5, 37, games),  # 1.5: block seams land on world multiples of 0.5 m
}
CIRCLE = 15.0
# Each island is baked under its own time of day: one sun direction for the
# whole world, but its strength and colour, and the sky, change per bake.
LIGHTING = {
    "systems": {"sun": 0.9, "sun_colour": (0.55, 0.68, 1.0), "sky": "night_sky", "sky_strength": 0.85},
    "ai": {"sun": 3.2, "sun_colour": (1.0, 0.97, 0.92), "sky": "day_sky", "sky_strength": 1.0},
    "games": {"sun": 1.25, "sun_colour": (1.0, 0.6, 0.38), "sky": "dusk_sky", "sky_strength": 0.55},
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


# Lighting variants for choosing the world's light (world/src/look.ts): one
# mood for every island, and the sun's azimuth. Without --mood each island
# keeps its own time of day (LIGHTING).
MOODS = {
    # fill: how much of the Games island's own fill lights stays on; low, so the sun's direction shows
    "day": {"sun": 4.0, "sun_colour": (1.0, 0.97, 0.92), "elevation": 42, "sky": "#8fb8e0", "sky_strength": 0.6, "fill": 0.25},
    "dusk": {"sun": 1.8, "sun_colour": (1.0, 0.6, 0.38), "elevation": 18, "sky": "#5a4470", "sky_strength": 0.4, "fill": 0.3},
    # the moon: cool and faint, just enough to read the forms; the rest is the islands' own lights
    "night": {"sun": 0.35, "sun_colour": (0.55, 0.66, 1.0), "elevation": 38, "sky": "#1c2244", "sky_strength": 0.22,
              "fill": 0.12},
}


def args():
    """--only <island> rebuilds one island in full; --samples N sets bake
    quality; --mood day|dusk|night with --sun <azimuth> bakes a lighting
    variant into out/overview-<mood>-<sun>.glb."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 64
    mood = argv[argv.index("--mood") + 1] if "--mood" in argv else None
    sun = int(argv[argv.index("--sun") + 1]) if "--sun" in argv else 135
    return only, samples, mood, sun


def island_centre(island):
    r, angle, h, _, _ = ISLANDS[island]
    a = math.radians(angle)
    return Vector((CIRCLE * math.cos(a), CIRCLE * math.sin(a), h))


def build(only=None, samples=64, mood=None, sun_az=135):
    stage.empty_scene()
    m = MOODS.get(mood)
    stage.add_sun(azimuth=sun_az, elevation=m["elevation"] if m else None)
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
        # local directions of the links, so an island keeps its edge whole where a bridge lands
        ctx.links = [math.atan2(*reversed((island_centre(o) - centre).to_2d())) for o in ISLANDS if o != island]
        full = only is None or only == island
        if not (full and getattr(builder, "OWN_BASE", False)):
            rock = shapes.rock_base(radius, seed, ctx.mat("ground"), ctx.mat("rock"), name=f"{island}_rock",
                                    band_mat=ctx.mat("rock_dark"))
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
        anchor.location = (0, 0, {"systems": 12.0, "ai": 11.0, "games": 9.5}[island])

        if full:
            builder.build(root, ctx)

    _bridges()
    if mood:
        for light in (o for o in bpy.data.objects if o.type == "LIGHT" and o.name.startswith("games_")):
            light.data.energy *= MOODS[mood]["fill"]
    if mood == "night":
        _night_lights()

    for island in ISLANDS:
        _light_for(island, mood)
        # Games is blocks: light only in the image, the runtime draws the cubes sharp
        bake.bake_island(bpy.data.collections[island], f"out/overview_{island}.png", size=2048, samples=samples,
                         blocks=island == "games")
    _light_for("ai", mood)
    bake.bake_each([o for o in bpy.data.collections["bridges"].objects if o.type == "MESH"], "out/overview", size=512, samples=samples)

    if mood:
        export.glb(f"out/overview-{mood}-{sun_az}.glb")
        return
    export.glb("out/overview.glb")
    stage.preview("out/overview.png", location=CAMERA, target=TARGET, size=(1600, 900))
    if only:  # and a close look at the island being worked on
        c = island_centre(only)
        stage.preview(f"out/close_{only}.png", location=c + Vector((-6.0, -19.0, 7.0)), target=c + Vector((0, 0, -1.0)),
                      size=(1280, 760))


def _emission(mat):
    """(strength, linear rgb) a material glows with, or (0, None)."""
    if mat is None:
        return 0.0, None
    if "emit" in mat:  # a block material (lib/voxel.py)
        return float(mat["emit"]), list(mat["albedo"])
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.use_nodes else None
    if bsdf is None:
        return 0.0, None
    strength = bsdf.inputs["Emission Strength"].default_value
    socket = bsdf.inputs["Emission Color"]
    rgb = list(socket.default_value)[:3] if not socket.is_linked else [0.62, 0.42, 1.0]
    return strength, rgb


def _night_lights(cell=2.0, factor=30.0, cap=400.0):
    """At night an island is lit by its own lights: every patch of glowing
    surface (gathered on a 2 m grid) gets a point light of its colour, as
    strong as its area times its glow. The glowing parts stop casting
    shadows, so a lamp inside a lantern lights the path, not its own box."""
    from mathutils import Vector

    patches = {}
    for obj in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("emit_", "flow_"))]:
        obj.visible_shadow = False
        mw = obj.matrix_world
        for poly in obj.data.polygons:
            slot = obj.material_slots[poly.material_index] if obj.material_slots else None
            strength, rgb = _emission(slot.material if slot else None)
            if strength <= 0:
                continue
            centre = mw @ poly.center
            area = poly.area * mw.to_scale().x ** 2
            key = tuple(int(c // cell) for c in centre)
            p = patches.setdefault(key, {"area": 0.0, "at": Vector(), "rgb": Vector(), "power": 0.0})
            p["area"] += area
            p["at"] += centre * area
            p["rgb"] += Vector(rgb) * area * strength
            p["power"] += area * strength
    for n, p in enumerate(patches.values()):
        if p["area"] <= 0:
            continue
        data = bpy.data.lights.new(f"night_{n}", "POINT")
        data.energy = min(cap, max(8.0, p["power"] * factor))
        rgb = p["rgb"] / max(1e-6, max(p["rgb"]))
        data.color = tuple(rgb)
        data.shadow_soft_size = 0.25
        lamp = bpy.data.objects.new(f"night_{n}", data)
        bpy.context.scene.collection.objects.link(lamp)
        lamp.location = p["at"] / p["area"]
    print(f"night lights: {len(patches)}")


def _light_for(island, mood=None):
    cfg = MOODS[mood] if mood else LIGHTING[island]
    sun = bpy.data.objects["sun"].data
    sun.energy = cfg["sun"]
    sun.color = cfg["sun_colour"]
    bg = bpy.context.scene.world.node_tree.nodes["Background"]
    sky = cfg["sky"] if mood else palette.load()[island][cfg["sky"]]
    bg.inputs["Color"].default_value = palette.srgb_to_linear(sky)
    bg.inputs["Strength"].default_value = cfg["sky_strength"]


def _bridges():
    """Each link is dressed for the two islands it joins: a power-and-data
    cable (Systems-AI), a proper suspension bridge (AI-Games) and floating rune
    stones (Games-Systems)."""
    col = bpy.data.collections.new("bridges")
    bpy.context.scene.collection.children.link(col)
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children["bridges"]

    def ends(a, b, inset=0.6):
        ca, cb = island_centre(a), island_centre(b)
        d = (cb - ca).normalized()
        return ca + d * (ISLANDS[a][0] - inset), cb - d * (ISLANDS[b][0] - inset), d

    # Systems - AI: a thick sagging cable between two masts, pulses run on it
    s, e, d = ends("systems", "ai")
    mat = palette.material("systems", "asphalt")
    parts = []
    for p in (s, e):
        parts.append(shapes.beveled_box(0.35, 2.6, 0.35, 0.04, mat, "link_mast", p))
    cable_pts = shapes.catenary(s + Vector((0, 0, 2.4)), e + Vector((0, 0, 2.4)), 3.2, 30)
    parts.append(shapes.rope(cable_pts, 0.1, palette.material("systems", "asphalt"), name="link_cable"))
    link = shapes._join(parts, (0, 0, 0), "bridge_systems_ai")
    roles.name(link, "bridge_systems_ai")
    for i, p in enumerate(cable_pts):
        e_ = bpy.data.objects.new("p", None)
        col.objects.link(e_)
        roles.name(e_, f"path_link_{i:02d}")
        e_.location = p

    # AI - Games: a suspension bridge with posts, rails, hangers and a plank deck
    s, e, d = ends("ai", "games")
    wood = palette.material("games", "trunk")
    rope_mat = palette.material("games", "dirt")
    side = Vector((-d.y, d.x, 0)) * 0.75
    deck = shapes.catenary(s, e, 1.6, 36)
    parts = []
    for p in (s, e):
        for sgn in (1, -1):
            parts.append(shapes.beveled_box(0.18, 1.5, 0.18, 0.02, wood, "post", p + side * sgn))
    rails = []
    for sgn in (1, -1):
        rail = [p + side * sgn + Vector((0, 0, 1.0)) for p in shapes.catenary(s + Vector((0, 0, 0.45)), e + Vector((0, 0, 0.45)), 1.25, 36)]
        rails.append(rail)
        parts.append(shapes.rope(rail, 0.045, rope_mat, name="rail"))
    yaw = math.atan2(d.y, d.x)
    for i in range(len(deck) - 1):
        a, b = deck[i], deck[i + 1]
        mid = (a + b) / 2
        plank = shapes.beveled_box(0.34, 0.07, 1.5, 0.01, wood, "plank", mid - Vector((0, 0, 0.035)))
        pitch = math.atan2(b.z - a.z, (b - a).to_2d().length)
        plank.rotation_euler = (0, -pitch, yaw)
        plank.rotation_mode = "ZYX"
        plank.rotation_euler = (0, -pitch, yaw)
        parts.append(plank)
        if i % 3 == 0:
            for k, sgn in enumerate((1, -1)):
                parts.append(shapes.rope([mid + side * sgn, rails[k][i]], 0.02, rope_mat, name="hanger"))
    bridge = shapes._join(parts, (0, 0, 0), "bridge_ai_games")
    roles.name(bridge, "bridge_ai_games")

    # Games - Systems: stepping stones with glowing runes, floating on a gentle arc
    s, e, d = ends("games", "systems", inset=0.2)
    stone = palette.material("games", "rock")
    glow = palette.material("games", "crystal", emission=4.0)
    parts = []
    n = 11
    for i in range(n):
        t = (i + 0.5) / n
        p = s.lerp(e, t) + Vector((0, 0, math.sin(math.pi * t) * 1.2 - 0.6))
        size = 0.9 if i % 2 else 0.75
        st = shapes.beveled_box(size, 0.35, size, 0.08, stone, "stone", p)
        st.rotation_euler = (0, 0, i * 0.7)
        rune = shapes.beveled_box(size * 0.62, 0.05, size * 0.62, 0.0, glow, "rune", p + Vector((0, 0, 0.36)))
        rune.rotation_euler = (0, 0, i * 0.7)
        parts += [st, rune]
    stones = shapes._join(parts, (0, 0, 0), "bridge_games_systems")
    roles.name(stones, "bridge_games_systems")


if __name__ == "__main__":
    import time
    started = time.time()
    build(*args())
    print(f"overview built in {time.time() - started:.1f} s")
