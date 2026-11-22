"""Hero props of the Games island. Each is built and judged on its own in the
studio (scenes/studio.py) before it goes on the island. Props made of blocks
use quarter-metre cubes, half the island's, and must be placed on multiples
of B so their seams line up."""
import math
import random

import bmesh
import bpy
from mathutils import Vector

from lib import palette, shapes, voxel

B = 0.25
PORTAL_CZ = 11  # the disc's centre, in cubes above the ground


def _m(swatch, emission=0.0):
    return palette.material("games", swatch, emission)


def _b(swatch, emission=0.0, cell=B):
    return voxel.block_material("games", swatch, cell, emission)


def _placed(obj, at, parent):
    obj.location = Vector(obj.location) + Vector(at)
    if parent is not None:
        obj.parent = parent
    return obj


# --- trees -------------------------------------------------------------------

LEAVES = {"oak": "leaf_green", "teal": "leaf_teal", "autumn": "leaf_a", "magic": "leaf_b"}


def tree(kind, seed, at=(0, 0, 0), parent=None, name="tree"):
    """kind: oak, teal, autumn, magic (round canopies; magic hangs lanterns)
    or pine (stacked square tiers)."""
    rnd = random.Random(seed)
    g = voxel.Grid(B)
    if kind == "pine":
        mats = [_b("trunk"), _b("pine"), _b("grass_b")]
        g.box(0, 0, 0, 1, 1, 11, 0)
        z = 3
        for r in (4, 3, 2, 1):
            for layer, rr in enumerate((r, r - 1)):
                for i in range(-rr, rr + 1):
                    for j in range(-rr, rr + 1):
                        if abs(i) == rr and abs(j) == rr and rr > 0:
                            continue
                        g.put(i, j, z + layer, 1 if (i + j + layer) % 5 else 2)
            z += 2
        g.put(0, 0, z, 1)
        return _placed(g.mesh(name, mats), at, parent)

    mats = [_b("trunk"), _b(LEAVES[kind]), _b("lantern", emission=5.0), _b("trunk")]
    h = rnd.randint(5, 7)
    g.box(0, 0, 0, 1, 1, h, 0)
    rx = rnd.choice((3, 4))
    rz = 3
    cz = h + rz - 1
    blobs = [(0, 0, cz, rx, rz)]
    for _ in range(2):
        a = rnd.uniform(0, 2 * math.pi)
        blobs.append((round(math.cos(a) * rx * 0.7), round(math.sin(a) * rx * 0.7), cz - 1, rx - 1, rz - 1))
    for bx, by, bz, r, q in blobs:
        for i in range(-r - 1, r + 2):
            for j in range(-r - 1, r + 2):
                for k in range(-q - 1, q + 2):
                    d = ((i + 0.5) / r) ** 2 + ((j + 0.5) / r) ** 2 + ((k + 0.5) / q) ** 2
                    if d <= 1.0 and not (d > 0.7 and rnd.random() < 0.22):
                        g.put(bx + i, by + j, bz + k, 1)
    # a branch reaching out under the canopy
    a = rnd.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
    for s in (1, 2):
        g.put(a[0] * s, a[1] * s, h - 2 + s // 2, 0)
    if kind == "magic":
        for n in range(5):
            t = 2 * math.pi * (n + rnd.random() * 0.5) / 5
            i, j = round(math.cos(t) * (rx - 1)), round(math.sin(t) * (rx - 1))
            low = min((k for (a_, b_, k) in g.cells if (a_, b_) == (i, j) and k > h - 2), default=None)
            if low is None:
                continue
            g.put(i, j, low - 1, 3)
            g.put(i, j, low - 2, 2)
    return _placed(g.mesh(name, mats), at, parent)


# --- lamp posts -------------------------------------------------------------

def lamp(at=(0, 0, 0)):
    """A wrought-iron lamp post about 1.2 m tall: a footed pole, a collar, and
    a caged lantern under a pointed cap with a finial. Returns (iron, core):
    the core is the lantern's glowing heart, kept apart so it can glow."""
    at = Vector(at)
    iron = _m("anvil")
    parts = [
        shapes.beveled_box(0.2, 0.05, 0.2, 0.015, iron, "foot", (0, 0, 0)),
        shapes.beveled_box(0.12, 0.06, 0.12, 0.01, iron, "plinth", (0, 0, 0.05)),
        shapes.beveled_box(0.045, 0.82, 0.045, 0.0, iron, "pole", (0, 0, 0.1)),
        shapes.beveled_box(0.09, 0.03, 0.09, 0.01, iron, "collar", (0, 0, 0.9)),
        shapes.beveled_box(0.2, 0.025, 0.2, 0.008, iron, "tray", (0, 0, 0.93)),
    ]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(shapes.beveled_box(0.022, 0.22, 0.022, 0.0, iron, "bar", (sx * 0.085, sy * 0.085, 0.955)))
    # the cap: a four-sided pyramid with a ball on top
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.17, radius2=0.0, depth=0.13,
                                    location=(0, 0, 1.24), rotation=(0, 0, math.pi / 4))
    cap = bpy.context.active_object
    cap.data.materials.append(iron)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=0.025, location=(0, 0, 1.33))
    ball = bpy.context.active_object
    ball.data.materials.append(iron)
    parts += [cap, ball, shapes.beveled_box(0.2, 0.02, 0.2, 0.006, iron, "rim", (0, 0, 1.165))]
    frame = shapes._join(parts, at, "lamp")
    core = shapes.beveled_box(0.11, 0.18, 0.11, 0.02, _m("lantern", emission=6.0), "lamp_core", at + Vector((0, 0, 0.965)))
    return frame, core


# --- portal ------------------------------------------------------------------

def portal(at=(0, 0, 0), parent=None):
    """An arch of dark blocks round a swirling disc. Returns (frame, runes,
    rim, disc): the frame is static, runes and rim glow (emit roles), the
    disc carries the spiral and spins about its axis (a spin role)."""
    at = Vector(at)
    g = voxel.Grid(B)
    mats = [_b("stone_b"), _b("deep"), _b("stone")]
    cz, r_in, r_out = PORTAL_CZ, 6.8, 9.6
    for i in range(-12, 12):
        for j in range(-4, 4):
            g.put(i, j, 0, 2)  # plinth
    for i in range(-11, 11):
        for j in range(-1, 1):
            for k in range(1, 25):
                x, z = i + 0.5, k + 0.5 - cz
                d = math.hypot(x, z)
                arch = r_in <= d <= r_out
                # the ring stands on the plinth on two short buttresses
                foot = r_in - 1.0 <= abs(x) <= r_out + 1.0 and z < -r_out + 3.5
                if arch or foot:
                    # light outer course, dark inner course: reads as a carved arch
                    g.put(i, j, k, 2 if d > r_out - 1.0 else (1 if d < r_in + 0.8 else 0))
    # steps up to the plinth
    for i in range(-6, 6):
        g.put(i, -5, 0, 2)
    frame = _placed(g.mesh("games_portal", mats), at, parent)

    centre = at + Vector((0, 0, cz * B))
    rm = (r_in + r_out) / 2 * B
    glow = _m("crystal", emission=4.0)
    plates = []
    for n in range(8):
        t = math.radians(22.5 + 45 * n)
        plates.append(shapes.beveled_box(0.2, 0.2, 0.04, 0.0, glow, f"rune{n}",
                                         (math.cos(t) * rm, -0.27, math.sin(t) * rm - 0.1)))
    # the keystone: a crystal floating over the arch
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.22, location=(0, 0, (r_out + 1.6) * B))
    key = bpy.context.active_object
    key.scale = (0.7, 0.7, 1.3)
    key.data.materials.append(glow)
    plates.append(key)
    runes = shapes._join(plates, centre, "games_runes")
    if parent is not None:
        runes.parent = parent

    bpy.ops.mesh.primitive_torus_add(major_radius=r_in * B - 0.03, minor_radius=0.05, major_segments=40,
                                     minor_segments=6, location=centre, rotation=(math.radians(90), 0, 0))
    rim = bpy.context.active_object
    rim.name = "games_rim"
    rim.data.materials.append(_m("emit", emission=4.5))
    if parent is not None:
        rim.parent = parent

    disc = _disc(r_in * B - 0.02, centre)
    if parent is not None:
        disc.parent = parent
    return frame, runes, rim, disc


def _disc(radius, centre):
    """A disc in the xz plane, facing -y, painted with a three-armed spiral."""
    bm = bmesh.new()
    c = bm.verts.new((0, 0, 0))
    ring = [bm.verts.new((radius * math.cos(t), 0, radius * math.sin(t)))
            for t in (2 * math.pi * i / 48 for i in range(48))]
    for i in range(48):
        bm.faces.new((c, ring[i], ring[(i + 1) % 48]))  # winding faces -y, towards the camera
    me = bpy.data.meshes.new("games_disc")
    bm.to_mesh(me)
    bm.free()

    mat = bpy.data.materials.new("games_swirl")
    mat.use_nodes = True
    nt = mat.node_tree
    n, ln = nt.nodes, nt.links
    tc = n.new("ShaderNodeTexCoord")
    xyz = n.new("ShaderNodeSeparateXYZ")
    ln.new(tc.outputs["Object"], xyz.inputs["Vector"])

    def m(op, a, b):
        node = n.new("ShaderNodeMath")
        node.operation = op
        for idx, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                node.inputs[idx].default_value = x
            else:
                ln.new(x, node.inputs[idx])
        return node.outputs[0]

    ang = m("ARCTAN2", xyz.outputs["Z"], xyz.outputs["X"])
    rad = m("DIVIDE", m("SQRT", m("ADD", m("MULTIPLY", xyz.outputs["X"], xyz.outputs["X"]),
                                    m("MULTIPLY", xyz.outputs["Z"], xyz.outputs["Z"])), 0), radius)
    arms = m("SINE", m("ADD", m("MULTIPLY", ang, 3.0), m("MULTIPLY", rad, 9.0)), 0)
    # sharpen the arms into thin bright streaks over a dark violet body
    streak = m("POWER", m("ADD", m("MULTIPLY", arms, 0.5), 0.5), 3.0)
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    ln.new(streak, mix.inputs["Factor"])
    mix.inputs["A"].default_value = palette.srgb_to_linear(palette.load()["games"]["swirl_b"])
    mix.inputs["B"].default_value = palette.srgb_to_linear(palette.load()["games"]["swirl_a"])
    # dark eye in the middle, bright towards the rim
    bright = m("ADD", m("MULTIPLY", m("POWER", rad, 1.5), 0.8), 0.12)
    col = n.new("ShaderNodeVectorMath")
    col.operation = "SCALE"
    ln.new(mix.outputs["Result"], col.inputs[0])
    ln.new(bright, col.inputs["Scale"])
    bsdf = n["Principled BSDF"]
    ln.new(col.outputs["Vector"], bsdf.inputs["Base Color"])
    ln.new(col.outputs["Vector"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.8
    me.materials.append(mat)
    obj = bpy.data.objects.new("games_disc", me)
    bpy.context.collection.objects.link(obj)
    obj.location = centre
    return obj


# --- learning cars -----------------------------------------------------------

def car(colour, name="car"):
    """A little race car, nose to -y, with its shadow under it."""
    body = _m(colour)
    tyre = _m("anvil")
    parts = [shapes.beveled_box(0.26, 0.06, 0.46, 0.02, body, f"{name}_chassis", (0, 0, 0.035)),
             shapes.beveled_box(0.16, 0.035, 0.16, 0.012, body, f"{name}_nose", (0, -0.2, 0.035)),
             shapes.beveled_box(0.18, 0.07, 0.18, 0.02, _m("core"), f"{name}_cabin", (0, 0.05, 0.09)),
             shapes.beveled_box(0.3, 0.025, 0.07, 0.008, _m("line"), f"{name}_wing", (0, 0.21, 0.16))]
    for s in (-1, 1):
        parts.append(shapes.beveled_box(0.02, 0.07, 0.02, 0.0, body, f"{name}_strut", (s * 0.09, 0.21, 0.09)))
        for y in (-0.15, 0.15):
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.055, depth=0.05,
                                                location=(s * 0.145, y, 0.055), rotation=(0, math.pi / 2, 0))
            w = bpy.context.active_object
            w.data.materials.append(tyre)
            parts.append(w)
    # its own soft shadow, which travels with it (the island bake leaves cars out)
    bm = bmesh.new()
    c = bm.verts.new((0, 0, 0.004))
    ring = [bm.verts.new((0.2 * math.cos(t), 0.3 * math.sin(t), 0.004)) for t in (2 * math.pi * i / 16 for i in range(16))]
    for i in range(16):
        bm.faces.new((c, ring[i], ring[(i + 1) % 16]))
    me = bpy.data.meshes.new(f"{name}_shadow")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(_m("core"))
    shadow = bpy.data.objects.new(f"{name}_shadow", me)
    bpy.context.collection.objects.link(shadow)
    parts.append(shadow)
    return shapes._join(parts, (0, 0, 0), name)


# --- game-jam trophies -------------------------------------------------------

DIGITS = {
    "3": ("###", "..#", ".##", "..#", "###"),
    "7": ("###", "..#", "..#", ".#.", ".#."),
}


def trophy(place, height_cells, cup_size, at=(0, 0, 0), parent=None, name="trophy"):
    """A block pedestal with its place number in glowing gold on the front
    and a two-handled cup on top. Returns (pedestal, digit, cup); the digit
    is its own object so the island can make it glow."""
    at = Vector(at)
    g = voxel.Grid(B)
    g.box(-2, -2, 0, 2, 2, height_cells, 0)
    g.box(-3, -3, 0, 3, 3, 1, 1)
    ped = _placed(g.mesh(f"{name}_pedestal", [_b("stone_b"), _b("stone"), _b("gold")]), at, parent)

    gold = _m("gold", emission=0.35)
    lit = _m("gold", emission=2.5)
    px = 0.1
    dots = []
    for row, line in enumerate(DIGITS[place]):
        for col, ch in enumerate(line):
            if ch == "#":
                dots.append(shapes.beveled_box(px, px, 0.03, 0.0, lit, "px",
                                               ((col - 1) * px, -2 * B - 0.015, (height_cells * B) * 0.6 + (2 - row) * px)))
    digit = shapes._join(dots, at, f"{name}_digit")
    cup = _cup(cup_size, gold, f"{name}_cup")
    cup.location = at + Vector((0, 0, height_cells * B))
    for o in (digit, cup):
        if parent is not None:
            o.parent = parent
    return ped, digit, cup


def _cup(size, mat, name):
    profile = [(0.0, 0.0), (0.2, 0.0), (0.2, 0.05), (0.07, 0.09), (0.05, 0.24), (0.1, 0.3),
               (0.25, 0.38), (0.3, 0.64), (0.26, 0.64), (0.21, 0.42), (0.0, 0.4)]
    bm = bmesh.new()
    steps = 20
    rings = []
    for r, z in profile:
        if r == 0:
            rings.append([bm.verts.new((0, 0, z * size))] * steps)  # the axis: one vertex
            continue
        rings.append([bm.verts.new((r * size * math.cos(t), r * size * math.sin(t), z * size))
                      for t in (2 * math.pi * s / steps for s in range(steps))])
    for a, b in zip(rings, rings[1:]):
        for s in range(steps):
            q = list(dict.fromkeys((a[s], a[(s + 1) % steps], b[(s + 1) % steps], b[s])))
            bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    cup = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(cup)
    parts = [cup]
    for s in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.1 * size, minor_radius=0.022 * size,
                                         major_segments=16, minor_segments=6,
                                         location=(s * 0.29 * size, 0, 0.5 * size), rotation=(math.radians(90), 0, 0))
        h = bpy.context.active_object
        h.data.materials.append(mat)
        parts.append(h)
    return shapes._join(parts, (0, 0, 0), name)


# --- the workshop (the Minecraft mods) ---------------------------------------

def workshop(at=(0, 0, 0), parent=None):
    """A plank hut with a stepped roof, a furnace glowing beside it, an anvil
    and a stack of chests at the door."""
    at = Vector(at)
    g = voxel.Grid(B)
    plank, log, roof, stone, dark, fire, window, flower, leaf = range(9)
    mats = [_b("plank"), _b("trunk"), _b("roof"), _b("stone"), _b("core"),
            _b("swirl_a", emission=6.0), _b("lantern", emission=3.0), _b("car_a"), _b("leaf_green")]
    g.box(-1, -1, 0, 9, 7, 1, stone)
    g.box(0, 0, 1, 8, 6, 6, plank)
    for i, j in ((0, 0), (7, 0), (0, 5), (7, 5)):
        g.box(i, j, 1, i + 1, j + 1, 6, log)
    g.box(0, 0, 5, 8, 6, 6, log)
    for i in (3, 4):
        for k in (1, 2, 3):
            g.drop(i, 0, k)
            g.put(i, 1, k, dark)
    for i0 in (1, 5):  # two-pane windows in log frames, flower boxes under them
        g.box(i0 - 1 if i0 == 1 else i0, 0, 2, i0 + 3 if i0 == 1 else i0 + 2, 1, 5, log)
        g.box(i0, 0, 3, i0 + 2 if i0 == 1 else i0 + 2, 1, 5, window)
        for i in range(i0, i0 + 2):
            g.put(i, -1, 2, leaf)
            if i % 2:
                g.put(i, -1, 3, flower)
    # a short canopy over the door on two brackets
    g.box(2, -2, 4, 6, 0, 5, roof)
    for i in (2, 5):
        g.put(i, -1, 3, log)
    for t in range(4):
        g.box(-1, t - 1, 6 + t, 9, 7 - t, 7 + t, roof)
    g.box(-1, 2, 10, 9, 4, 11, log)
    # a dormer with a lit window on the front slope
    g.box(3, 0, 7, 6, 2, 10, plank)
    g.box(4, 0, 8, 5, 1, 9, window)
    g.box(2, 0, 10, 7, 2, 11, roof)
    # a tall stone chimney with embers on top
    g.box(6, 4, 6, 8, 6, 13, stone)
    g.box(6, 4, 13, 8, 6, 14, fire)
    # the furnace on the right
    g.box(9, 0, 0, 12, 3, 3, stone)
    g.put(10, 0, 1, fire)
    g.box(10, 1, 3, 11, 2, 6, stone)
    hut = _placed(g.mesh("games_workshop", mats), at, parent)

    parts = []
    wood, band, latch = _m("trunk"), _m("trim"), _m("gold", emission=0.4)
    for k, (x, y, z) in enumerate(((-0.55, -0.45, 0.0), (-0.05, -0.45, 0.0), (-0.3, -0.45, 0.3))):
        parts.append(shapes.beveled_box(0.42, 0.3, 0.3, 0.02, wood, f"chest{k}", (x, y, z)))
        parts.append(shapes.beveled_box(0.43, 0.04, 0.31, 0.0, band, f"band{k}", (x, y, z + 0.17)))
        parts.append(shapes.beveled_box(0.07, 0.08, 0.02, 0.0, latch, f"latch{k}", (x, y - 0.16, z + 0.12)))
    # a hanging sign under the porch: a board with a golden gear
    parts.append(shapes.beveled_box(0.02, 0.14, 0.02, 0.0, _m("anvil"), "chain", (0.4, -0.45, 0.86)))
    parts.append(shapes.beveled_box(0.4, 0.24, 0.05, 0.02, wood, "sign", (0.4, -0.45, 0.62)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.08, depth=0.02, location=(0.4, -0.48, 0.74),
                                        rotation=(math.pi / 2, 0, 0))
    gear = bpy.context.active_object
    gear.data.materials.append(_m("gold", emission=1.5))
    parts.append(gear)
    # a crafting table and a barrel by the door
    parts.append(shapes.beveled_box(0.42, 0.42, 0.42, 0.02, wood, "table", (2.3, -0.6, 0)))
    parts.append(shapes.beveled_box(0.44, 0.04, 0.44, 0.0, _m("plank"), "tabletop", (2.3, -0.6, 0.42)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.17, depth=0.42, location=(-0.95, -0.4, 0.21))
    barrel = bpy.context.active_object
    barrel.data.materials.append(wood)
    parts.append(barrel)
    for zz in (0.08, 0.34):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.172, minor_radius=0.015, major_segments=16, minor_segments=4,
                                         location=(-0.95, -0.4, zz))
        hoop = bpy.context.active_object
        hoop.data.materials.append(_m("anvil"))
        parts.append(hoop)
    iron = _m("anvil")
    parts += [shapes.beveled_box(0.22, 0.08, 0.16, 0.01, iron, "anvil_foot", (1.6, -0.6, 0)),
              shapes.beveled_box(0.1, 0.12, 0.09, 0.0, iron, "anvil_waist", (1.6, -0.6, 0.08)),
              shapes.beveled_box(0.38, 0.09, 0.16, 0.01, iron, "anvil_top", (1.6, -0.6, 0.2))]
    props = shapes._join(parts, at, "games_workshop_props")
    if parent is not None:
        props.parent = parent
    return hut, props
