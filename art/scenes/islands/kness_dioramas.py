"""The ten project dioramas of the Kness interior, one recognisable little
scene per project, each on its own round plinth. A builder returns a dict:
body (static mesh), glow (emissive mesh or None), and optional marks the
scene turns into empties: screens [(name, centre, rotation_z, (w, h))],
paths {name: [points]}, spins [(role, object)]. Everything is built facing
-y (towards the plaza's camera side); the scene rotates the whole diorama."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from lib import palette, shapes
from scenes.islands import ai_kit as kit


def _m(swatch, emission=0.0):
    return palette.material("ai", swatch, emission)


def _cyl(r, h, mat, at, verts=16, name="cyl"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(at[0], at[1], at[2] + h / 2))
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    return o


def _ball(r, mat, at, name="ball"):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=r, location=at)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def plinth(radius=1.9, accent="teal"):
    """The round stage every diorama stands on: a dark base, a top tinted with
    the district's accent colour, a lit rim and a couple of potted plants."""
    body = [_cyl(radius, 0.1, _m("dark_steel"), (0, 0, 0), verts=48, name="base"),
            _cyl(radius - 0.08, 0.05, _m(accent), (0, 0, 0.1), verts=48, name="top")]
    bpy.ops.mesh.primitive_torus_add(major_radius=radius - 0.04, minor_radius=0.025, major_segments=48, minor_segments=4,
                                     location=(0, 0, 0.15))
    rim = bpy.context.active_object
    rim.data.materials.append(_m(accent, emission=3.0))
    for a in (2.3, 3.9):
        p = Vector((math.cos(a) * (radius - 0.35), math.sin(a) * (radius - 0.35), 0.15))
        body += [_cyl(0.11, 0.18, _m("concrete"), p, verts=10, name="pot"),
                 _ball(0.16, _m("plant"), p + Vector((0, 0, 0.32)), "leaves")]
    return body, [rim]


def chair(at, turn=0.0):
    """A small office chair: seat, back, a column on a star base."""
    parts = [shapes.beveled_box(0.34, 0.06, 0.32, 0.02, _m("dark_steel"), "seat", (0, 0, 0.42)),
             shapes.beveled_box(0.32, 0.36, 0.05, 0.02, _m("dark_steel"), "back", (0, 0.15, 0.48)),
             _cyl(0.025, 0.4, _m("steel"), (0, 0, 0.02), verts=8, name="column"),
             shapes.beveled_box(0.34, 0.03, 0.06, 0.0, _m("steel"), "foot", (0, 0, 0)),
             shapes.beveled_box(0.06, 0.03, 0.34, 0.0, _m("steel"), "foot", (0, 0, 0))]
    c = shapes._join(parts, (0, 0, 0), "chair")
    c.rotation_euler = (0, 0, turn)
    c.location = Vector(at)
    return c


def laptop(at, turn=0.0, screen="holo"):
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(turn, 4, "Z")
    base = shapes.beveled_box(0.3, 0.02, 0.2, 0.005, _m("steel"), "base", (0, 0, 0))
    lid = shapes.beveled_box(0.3, 0.2, 0.012, 0.005, _m("dark_steel"), "lid", (0, 0.1, 0.02))
    glow = shapes.beveled_box(0.26, 0.16, 0.005, 0.0, _m(screen, emission=2.5), "screen", (0, 0.092, 0.04))
    for o in (lid, glow):
        o.rotation_euler = (math.radians(-12), 0, 0)
    for o in (base, lid, glow):
        o.matrix_world = m @ o.matrix_world
    return [base, lid], [glow]


def robot(at, scale=1.0, face="holo", accent="acc_bot"):
    """A chibi robot: a big rounded head with a screen face (two eyes and a
    smile), a small body with an accent belly panel, arms with ball hands,
    and an antenna with a light."""
    at = Vector(at)
    s = scale
    head = _ball(0.3 * s, _m("robot"), at + Vector((0, 0, 0.86 * s)), "head")
    head.scale = (1.15, 1.0, 0.92)
    body = [head,
            _ball(0.22 * s, _m("robot"), at + Vector((0, 0, 0.36 * s)), "torso"),
            shapes.beveled_box(0.2 * s, 0.16 * s, 0.03 * s, 0.03 * s, _m(accent), "belly", at + Vector((0, -0.2 * s, 0.3 * s))),
            _cyl(0.17 * s, 0.14 * s, _m("dark_steel"), at, verts=16, name="base"),
            _cyl(0.014 * s, 0.22 * s, _m("steel"), at + Vector((0, 0, 1.1 * s)), verts=6, name="antenna"),
            shapes.beveled_box(0.42 * s, 0.26 * s, 0.03 * s, 0.06 * s, _m("dark_steel"), "visor", at + Vector((0, -0.29 * s, 0.73 * s)))]
    for sx in (-1, 1):
        arm = shapes.beveled_box(0.06 * s, 0.24 * s, 0.06 * s, 0.02 * s, _m("steel"), "arm", at + Vector((sx * 0.25 * s, 0, 0.2 * s)))
        arm.rotation_euler = (0.5, 0, sx * 0.35)
        body += [arm, _ball(0.06 * s, _m(accent), at + Vector((sx * 0.33 * s, -0.12 * s, 0.37 * s)), "hand")]
    glow = [_ball(0.05 * s, _m("bar_hot", emission=4.0), at + Vector((0, 0, 1.35 * s)), "tip")]
    for sx in (-1, 1):
        glow.append(shapes.beveled_box(0.07 * s, 0.09 * s, 0.01, 0.03 * s, _m(face, emission=4.0), "eye",
                                       at + Vector((sx * 0.09 * s, -0.31 * s, 0.83 * s))))
    glow.append(shapes.beveled_box(0.12 * s, 0.025 * s, 0.01, 0.01, _m(face, emission=4.0), "smile", at + Vector((0, -0.31 * s, 0.72 * s))))
    return body, glow


def person(at, shirt="shirt_a", turn=0.0, scale=1.0, pose="stand"):
    """A little low-poly person for the users of a project: two legs in
    shoes, a shirt, arms with hands, a face with eyes under one of three
    haircuts (a crop, a bun, long hair), picked by where they stand so a
    crowd varies. Poses: stand, phone (reading a lit phone), wave (right arm
    up), sit (on a seat 0.36 above `at`). Faces -y before `turn`."""
    at = Vector(at)
    s = scale
    skin, hair, dark = _m("skin"), _m("hair"), _m("dark_steel")
    parts = []
    for sx in (-1, 1):
        if pose == "sit":  # thighs forward on the seat, shins down to the floor
            thigh = _ball(0.056 * s, dark, (sx * 0.062 * s, -0.12 * s, 0.36 * s), "leg")
            thigh.scale = (1.0, 1.0, 2.1)
            thigh.rotation_euler = (math.pi / 2, 0, 0)
            shin = _ball(0.052 * s, dark, (sx * 0.062 * s, -0.25 * s, 0.2 * s), "leg")
            shin.scale = (1.0, 1.0, 2.9)
            parts += [thigh, shin]
            foot_at = (sx * 0.062 * s, -0.29 * s, 0.04 * s)
        else:
            leg = _ball(0.056 * s, dark, (sx * 0.062 * s, 0, 0.2 * s), "leg")
            leg.scale = (1.0, 1.0, 3.1)
            parts.append(leg)
            foot_at = (sx * 0.062 * s, -0.025 * s, 0.03 * s)
        shoe = _ball(0.055 * s, _m("hair"), foot_at, "shoe")
        shoe.scale = (0.95, 1.45, 0.6)
        parts.append(shoe)
        if pose == "wave" and sx > 0:  # the right arm up, waving
            arm = _ball(0.048 * s, _m(shirt), (0.2 * s, -0.01 * s, 0.77 * s), "arm")
            arm.rotation_euler = (0, -0.35, 0)
            hand = (0.25 * s, -0.02 * s, 0.9 * s)
        elif pose == "phone" and sx > 0:  # the right forearm up, a lit phone in the hand
            arm = _ball(0.048 * s, _m(shirt), (0.12 * s, -0.1 * s, 0.52 * s), "arm")
            arm.rotation_euler = (0.9, 0, 0.3)
            hand = (0.07 * s, -0.18 * s, 0.57 * s)
            phone = shapes.beveled_box(0.06 * s, 0.1 * s, 0.012 * s, 0.005, _m("holo", emission=3.0), "phone", (0.06 * s, -0.2 * s, 0.56 * s))
            phone.rotation_euler = (-0.6, 0, 0)
            parts.append(phone)
        else:  # a soft sleeve close to the body
            arm = _ball(0.048 * s, _m(shirt), (sx * 0.152 * s, -0.01 * s, 0.5 * s), "arm")
            arm.rotation_euler = (0.12, sx * -0.14, 0)
            hand = (sx * 0.172 * s, -0.03 * s, 0.37 * s)
        arm.scale = (0.8, 0.8, 2.7)
        parts.append(arm)
        parts.append(_ball(0.04 * s, skin, hand, "hand"))
        parts.append(_ball(0.015 * s, _m("hair"), (sx * 0.045 * s, -0.117 * s, 0.85 * s), "eye"))
    torso = _ball(0.15 * s, _m(shirt), (0, 0, 0.55 * s), "torso")
    torso.scale = (1.0, 0.72, 1.18)
    parts += [torso, _ball(0.125 * s, skin, (0, 0, 0.84 * s), "head")]
    cap = _ball(0.132 * s, hair, (0, 0.028 * s, 0.885 * s), "hair")  # over the top and back: the face shows
    cap.scale = (1.03, 1.0, 0.72)
    parts.append(cap)
    style = int(abs(at.x * 7.3 + at.y * 13.1) * 10) % 3
    if style == 1:
        parts.append(_ball(0.055 * s, hair, (0, 0.09 * s, 0.97 * s), "bun"))
    elif style == 2:
        long = _ball(0.12 * s, hair, (0, 0.075 * s, 0.78 * s), "long_hair")
        long.scale = (1.05, 0.55, 1.25)
        parts.append(long)
    p = shapes._join(parts, (0, 0, 0), "person")
    p.rotation_euler = (0, 0, turn)
    p.location = at
    return p


def _icon(kind, at, size=0.28):
    """A glowing 3D icon of an agent's tool: a document, a slide with a chart,
    a globe for translation, a magnifier for search."""
    at = Vector(at)
    parts = []
    if kind == "doc":
        parts.append(shapes.beveled_box(size * 0.75, size, 0.02, 0.01, _m("paper", emission=1.2), "page", (0, 0, -size / 2)))
        for k in range(4):
            parts.append(shapes.beveled_box(size * 0.5, 0.02, 0.025, 0.0, _m("holo", emission=3.0), "line", (0, -0.012, size * (0.25 - k * 0.15))))
    elif kind == "slide":
        parts.append(shapes.beveled_box(size * 1.2, size * 0.75, 0.02, 0.01, _m("acc_hack", emission=1.5), "slide", (0, 0, -size * 0.37)))
        for k, h in enumerate((0.2, 0.35, 0.5)):
            parts.append(shapes.beveled_box(size * 0.16, size * h, 0.03, 0.0, _m("bar_ok", emission=3.0), "bar",
                                            (-size * 0.3 + k * size * 0.3, -0.015, -size * 0.3)))
    elif kind == "globe":
        parts.append(_ball(size * 0.5, _m("acc_lab", emission=1.6), (0, 0, 0), "globe"))
        bpy.ops.mesh.primitive_torus_add(major_radius=size * 0.55, minor_radius=0.012, major_segments=24, minor_segments=4,
                                         location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
        ring = bpy.context.active_object
        ring.data.materials.append(_m("holo", emission=3.0))
        parts.append(ring)
    else:  # magnifier
        bpy.ops.mesh.primitive_torus_add(major_radius=size * 0.35, minor_radius=0.03, major_segments=20, minor_segments=6,
                                         location=(0, 0, size * 0.1), rotation=(math.pi / 2, 0, 0))
        lens = bpy.context.active_object
        lens.data.materials.append(_m("bar_mid", emission=3.0))
        handle = shapes.beveled_box(0.05, size * 0.4, 0.05, 0.0, _m("bar_mid", emission=3.0), "handle", (size * 0.25, 0, -size * 0.55))
        handle.rotation_euler = (0, 0.7, 0)
        parts += [lens, handle]
    return shapes._join(parts, at, f"icon_{kind}")


def _tool(kind, at, face):
    """A chunky 3D icon of one of the agents' tools, facing out along `face`
    (radians): a document with a folded corner, a slide deck on a stand, a
    globe with two crossed rings, a magnifier with a lit glass."""
    parts = []
    if kind == "doc":
        parts.append(shapes.beveled_box(0.3, 0.4, 0.06, 0.015, _m("paper", emission=1.6), "page", (0, 0, -0.2)))
        corner = shapes.beveled_box(0.09, 0.09, 0.07, 0.0, _m("holo", emission=2.0), "fold", (0.12, 0, 0.13))
        corner.rotation_euler = (0, math.radians(45), 0)
        parts.append(corner)
        for k in range(4):
            parts.append(shapes.beveled_box(0.2 - 0.04 * (k == 3), 0.025, 0.02, 0.0, _m("holo", emission=2.5), "line", (-0.02, -0.035, 0.08 - k * 0.08)))
    elif kind == "slide":
        parts.append(shapes.beveled_box(0.42, 0.28, 0.06, 0.015, _m("acc_hack", emission=1.4), "slide", (0, 0, -0.05)))
        for k, (h, c) in enumerate(((0.08, "bar_ok"), (0.14, "bar_ok"), (0.2, "bar_ok"))):
            parts.append(shapes.beveled_box(0.07, h, 0.02, 0.0, _m(c, emission=3.0), "bar", (-0.11 + k * 0.11, -0.035, -0.02)))
        parts.append(shapes.beveled_box(0.03, 0.18, 0.03, 0.0, _m("steel"), "stand", (0, 0.01, -0.23)))
        parts.append(shapes.beveled_box(0.18, 0.025, 0.08, 0.01, _m("steel"), "foot", (0, 0.01, -0.25)))
    elif kind == "globe":
        parts.append(_ball(0.17, _m("holo", emission=1.6), (0, 0, 0), "globe"))
        for rot in ((math.pi / 2, 0, 0),):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.21, minor_radius=0.014, major_segments=28, minor_segments=4,
                                             location=(0, 0, 0), rotation=rot)
            ring = bpy.context.active_object
            ring.data.materials.append(_m("paper", emission=3.0))
            parts.append(ring)
        for q in ((0.1, -0.11, 0.06), (-0.12, -0.09, -0.05), (0.02, -0.15, -0.09)):
            land = _ball(0.06, _m("bar_ok", emission=1.2), q, "land")
            land.scale = (1.0, 0.45, 0.7)
            parts.append(land)
    else:  # magnifier
        bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.03, major_segments=24, minor_segments=6,
                                         location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
        rim = bpy.context.active_object
        rim.data.materials.append(_m("bar_mid", emission=2.5))
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.12, depth=0.04, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
        glass = bpy.context.active_object
        glass.data.materials.append(_m("holo", emission=2.5))
        handle = shapes.beveled_box(0.05, 0.2, 0.05, 0.01, _m("bar_mid", emission=2.5), "handle", (0.12, 0, -0.29))
        handle.rotation_euler = (0, 0.7, 0)
        parts += [rim, glass, handle]
    o = shapes._join(parts, (0, 0, 0), f"tool_{kind}")  # the first part sits at the origin: it is the pivot
    o.scale = (1.375, 1.375, 1.375)
    o.rotation_euler = (0, 0, face + math.pi / 2)
    o.location = at
    return o


def _drone(at, face):
    """One of the platform's agents: a round robot head with a dark visor,
    two lit eyes and a thruster glowing under it; faces out along `face`."""
    parts = [_ball(0.22, _m("paper", emission=0.3), (0, 0, 0), "drone"),  # pale, so it shows against the night
             shapes.beveled_box(0.3, 0.14, 0.1, 0.05, _m("dark_steel"), "visor", (0, -0.17, -0.06))]
    eyes = [_ball(0.03, _m("holo", emission=4.0), (sx, -0.225, 0.01), "eye") for sx in (-0.06, 0.06)]
    thrust = _cyl(0.05, 0.12, _m("bar_mid", emission=4.0), (0, 0, -0.32), verts=10, name="thruster")  # amber, like the heart
    parts += eyes + [thrust]
    o = shapes._join(parts, (0, 0, 0), "drone")
    o.scale = (0.82, 0.82, 0.82)
    o.rotation_euler = (0, -0.26, face + math.pi / 2)  # leaning into its flight round the orbit
    o.location = at
    return o


def _ai_hub(at):
    """The platform's home: a low rounded hall with a glass front onto its
    racks, a dish and tripod on the roof that hold up the levitation rings,
    and the AI core (a heart in a hologram cage with two orbit rings) over
    them, so hall, rings and core read as one object. Returns (body, glow,
    core centre)."""
    at = Vector(at)
    dark, steel, teal = _m("dark_steel"), _m("steel"), _m("holo", emission=2.0)
    body = [shapes.beveled_box(2.6, 0.6, 1.6, 0.25, dark, "hall", (0, 0, 0)),
            shapes.beveled_box(1.7, 0.5, 0.04, 0.02, _m("glass_dark"), "glass", (0, -0.8, 0.06))]
    glow = []
    for k in range(4):  # rack fronts behind the glass, rows of lights on each
        x = -0.6 + 0.4 * k
        body.append(shapes.beveled_box(0.04, 0.5, 0.03, 0.0, steel, "mullion", (x - 0.2, -0.825, 0.06)))
        for r in range(6):
            glow.append(shapes.beveled_box(0.22, 0.018, 0.012, 0.0, _m("led" if (r + k) % 3 else "holo", emission=4.0),
                                           "rackled", (x, -0.83, 0.12 + r * 0.07)))
    body.append(shapes.beveled_box(0.04, 0.5, 0.03, 0.0, steel, "mullion", (0.8, -0.825, 0.06)))
    body.append(shapes.beveled_box(0.6, 0.2, 0.2, 0.03, steel, "louvre", (0, 0.88, 0.25)))  # a louvre on the back wall
    for k in range(3):
        body.append(shapes.beveled_box(0.52, 0.025, 0.04, 0.0, dark, "slat", (0, 0.985, 0.28 + 0.06 * k)))
    # a teal strip round the whole base
    glow += [shapes.beveled_box(2.62, 0.035, 0.02, 0.0, teal, "strip", (0, -0.805, 0.03)),
             shapes.beveled_box(2.62, 0.035, 0.02, 0.0, teal, "strip", (0, 0.805, 0.03)),
             shapes.beveled_box(0.02, 0.035, 1.62, 0.0, teal, "strip", (-1.305, 0, 0.03)),
             shapes.beveled_box(0.02, 0.035, 1.62, 0.0, teal, "strip", (1.305, 0, 0.03))]
    # the dish on the roof and its tripod
    body.append(_cyl(0.6, 0.06, steel, (0, -0.05, 0.6), verts=28, name="dish"))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.6, minor_radius=0.02, major_segments=32, minor_segments=4, location=(0, -0.05, 0.66))
    rim = bpy.context.active_object
    rim.data.materials.append(teal)
    glow.append(rim)
    body.append(_cyl(0.14, 0.25, steel, (0, -0.05, 0.66), verts=16, name="pedestal"))
    centre = Vector((0, -0.05, 2.3))
    for k in range(3):  # three levitation rings over the pedestal, a clear gap up to the cage
        bpy.ops.mesh.primitive_torus_add(major_radius=0.42 - 0.08 * k, minor_radius=0.022, major_segments=32, minor_segments=6,
                                         location=(0, -0.05, 1.0 + 0.15 * k))
        ring = bpy.context.active_object
        ring.data.materials.append(_m("acc_core" if k % 2 else "holo", emission=3.0))
        glow.append(ring)
    glow.append(_ball(0.32, _m("bar_mid", emission=3.5), centre, "heart"))  # a warm amber heart in the cool cage
    for k, tilt in enumerate((0.5, -0.9)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.95 + 0.15 * k, minor_radius=0.02, major_segments=48,
                                         minor_segments=4, location=centre, rotation=(tilt, 0.3 * k, 0))
        ring = bpy.context.active_object
        ring.data.materials.append(teal)
        glow.append(ring)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.7)
    edges = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm.edges]
    bm.free()
    struts = bmesh.new()
    for a, b in edges:
        d = b - a
        n = d.orthogonal().normalized() * 0.02
        m = d.cross(n).normalized() * 0.02
        ra = [struts.verts.new(a + n * math.cos(t) + m * math.sin(t)) for t in (0, 2.1, 4.2)]
        rb = [struts.verts.new(b + n * math.cos(t) + m * math.sin(t)) for t in (0, 2.1, 4.2)]
        for i in range(3):
            struts.faces.new((ra[i], ra[(i + 1) % 3], rb[(i + 1) % 3], rb[i]))
    me = bpy.data.meshes.new("holo")
    struts.to_mesh(me)
    struts.free()
    me.materials.append(teal)
    cage = bpy.data.objects.new("holo", me)
    bpy.context.collection.objects.link(cage)
    cage.location = centre
    glow.append(cage)
    for o in body + glow:
        o.location = Vector(o.location) + at
    return body, glow, at + centre


def ai_chat():
    """The AI agent platform for the corporate AI chat: the AI core over its
    hall, the agents (little drones) and their tools (a document, a slide
    deck, translation, search) on one orbit round it, three chat terminals
    with people asking and a queue waiting, their requests running to the
    core as pulses."""
    body, glow = plinth(2.6, "acc_core")
    b, g, centre = _ai_hub((0, 0.55, 0.15))
    body += b
    glow += g
    screens, paths = [], {}
    tilt = math.radians(20)
    for k, a in enumerate((-55, 0, 55)):
        r = math.radians(a - 90)
        p = Vector((math.cos(r) * 1.75, math.sin(r) * 1.75, 0.15))
        turn = math.radians(a)
        rot = Matrix.Rotation(turn, 3, "Z")
        # a chat terminal: a deep rounded body, its screen tilted back, a big chat bubble on top
        parts = [(shapes.beveled_box(0.62, 1.0, 0.3, 0.1, _m("dark_steel"), "kiosk", (0, 0.06, 0)), body),
                 (shapes.beveled_box(0.5, 0.06, 0.42, 0.03, _m("slab"), "kiosk_base", (0, 0.04, 0)), body),
                 (shapes.beveled_box(0.56, 0.62, 0.05, 0.03, _m("dark_steel"), "kiosk_screen", (0, -0.12, 0.42)), body),
                 (shapes.beveled_box(0.62, 0.7, 0.04, 0.03, _m("holo", emission=2.5), "kiosk_bezel", (0, -0.1, 0.38)), glow),
                 (shapes.beveled_box(0.7, 0.18, 0.4, 0.09, _m("dark_steel"), "kiosk_head", (0, 0.06, 0.92)), body),
                 (shapes.beveled_box(0.3, 0.05, 0.02, 0.02, _m("acc_core", emission=3.0), "kiosk_ask", (0, -0.165, 0.27)), glow),
                 (shapes.beveled_box(0.55, 0.34, 0.08, 0.12, _m("acc_core", emission=2.4), "kiosk_sign", (0, 0, 1.12)), glow),
                 (shapes.beveled_box(0.1, 0.1, 0.08, 0.0, _m("acc_core", emission=2.4), "kiosk_sign", (-0.16, 0, 1.08)), glow)]
        parts[2][0].rotation_euler = (-tilt, 0, 0)
        parts[3][0].rotation_euler = (-tilt, 0, 0)
        parts[7][0].rotation_euler = (0, math.radians(45), 0)
        for dx in (-0.12, 0, 0.12):
            parts.append((_ball(0.04, _m("dark_steel"), (dx, -0.045, 1.29), "dot"), body))
        for o, into in parts:
            o.rotation_euler = Vector(o.rotation_euler) + Vector((0, 0, turn))
            o.location = p + rot @ Vector(o.location)
            into.append(o)
        screens.append((f"screen_ai_chat{k}", p + rot @ Vector((0, -0.2, 0.73)), turn, (0.5, 0.56), math.pi / 2 - tilt))
        # the user and a colleague looking over their shoulder, apart, so the screen shows between them
        body.append(person(p + rot @ Vector((-0.24, -0.58, 0)), ("shirt_a", "shirt_b", "shirt_c")[k], turn + math.pi + 0.22))
        body.append(person(p + rot @ Vector((0.4, -0.7, 0)), ("shirt_d", "shirt_c", "shirt_a")[k], turn + math.pi - 0.45, 0.95))
        paths[f"kiosk{k}"] = [p + Vector((0, 0, 1.2)), (p + centre) / 2 + Vector((0, 0, 0.9)), centre]
    # the queue behind the front terminal, one of them reading a phone; a seated one on the bench
    for n in range(3):
        q = Vector((-0.75 - 0.32 * n, -2.25 + 0.12 * n, 0.15))
        body.append(person(q, ("shirt_b", "shirt_d", "shirt_c")[n], math.radians(-60), 0.9, "phone" if n == 1 else "stand"))
    body.append(person((1.15, -2.2, 0.15), "shirt_a", math.radians(-200), 0.9, "wave"))
    # one curved bench behind each side terminal, with someone sitting
    for side in (-1, 1):
        for k in range(3):
            a = math.radians((200 + 13 * k) if side < 0 else (-20 - 13 * k))
            q = Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, 0))
            seat = shapes.beveled_box(0.5, 0.06, 0.28, 0.03, _m("wood"), "bench_seat", (0, 0, 0.44))
            leg = shapes.beveled_box(0.3, 0.29, 0.22, 0.02, _m("steel"), "bench_leg", (0, 0, 0.15))
            for o in (seat, leg):
                o.rotation_euler = (0, 0, a + math.pi / 2)
                o.location = q + Vector((0, 0, o.location.z))
            body += [seat, leg]
        a = math.radians(213 if side < 0 else -33)
        body.append(person((math.cos(a) * 2.2, math.sin(a) * 2.2, 0.11), ("shirt_c", "shirt_d")[side > 0], a + math.pi / 2, 0.9, "sit"))
    for x, y in ((-1.15, -2.0), (1.25, -1.95), (-2.35, 0.9), (2.3, 0.95)):  # planters, shrubs of a few soft balls
        body.append(_cyl(0.14, 0.2, _m("slab"), (x, y, 0.15), verts=12, name="planter"))
        for dx, dy, dz, r in ((0, 0, 0.48, 0.15), (0.08, 0.05, 0.42, 0.11), (-0.08, -0.03, 0.43, 0.1)):
            shrub = _ball(r, _m("plant"), (x + dx, y + dy, dz), "shrub")
            shrub.scale = (1, 1, 0.7)
            body.append(shrub)
    # the agents and their tools on one orbit round the core, alternating
    items = []
    for k in range(8):
        a = k * math.pi / 4
        q = centre + Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, -0.2 if k % 2 else 0.1))
        items.append(_drone(q, a) if k % 2 else _tool(("doc", "slide", "globe", "search")[k // 2], q, a))
    orbit = shapes._join(items, (0, 0, 0), "agent_tools")
    return {"acts": [(Vector((-1.15, -0.65, 1.6)), centre), (Vector((0.6, -2.05, 0.15)), Vector((0, -1.83, 0.83))),
                     (Vector((1.35, -0.8, 1.9)), centre)], "body": body, "glow": glow, "screens": screens,
            "sparks": centre, "paths": paths, "spins": [("spin_z_0.08", orbit, centre)]}


def team_planning():
    """Team planning instead of Jira: an open office with no roof, so you see
    in: four desks with people at their monitors, a wall of sticky notes, the
    big live task board in front, and the ERP cabinet the board syncs with
    both ways (pulses run between them)."""
    body, glow = plinth(2.3, "acc_plan")
    body.append(shapes.beveled_box(3.4, 0.08, 2.6, 0.02, _m("slab"), "floor", (0, 0.35, 0.15)))
    for x, w in ((-1.7, 0.06), (1.7, 0.06)):  # low glass side walls
        body.append(shapes.beveled_box(w, 0.7, 2.6, 0.0, _m("glass_dark"), "wall", (x, 0.35, 0.23)))
        glow.append(shapes.beveled_box(w + 0.02, 0.025, 2.6, 0.0, _m("acc_plan", emission=2.5), "wall_top", (x, 0.35, 0.93)))
    # the sticky-note wall across the back
    body.append(shapes.beveled_box(3.2, 1.3, 0.08, 0.02, _m("concrete"), "note_wall", (0, 1.6, 0.23)))
    colours = ("bar_mid", "shirt_c", "shirt_d", "acc_plan", "bar_hot")
    for r in range(4):
        for c in range(10):
            if (r * 3 + c * 7) % 4 == 0:
                continue
            body.append(shapes.beveled_box(0.18, 0.18, 0.015, 0.0, _m(colours[(r + c * 2) % 5]), "note",
                                           (-1.35 + c * 0.3, 1.555, 0.42 + r * 0.27)))
    for k, (x, y) in enumerate(((-0.8, 0.2), (0.8, 0.2), (-0.8, 0.95), (0.8, 0.95))):
        body.append(shapes.beveled_box(0.9, 0.05, 0.5, 0.01, _m("wood"), "desk", (x, y, 0.85)))
        for lx in (-0.4, 0.4):
            body.append(shapes.beveled_box(0.04, 0.62, 0.4, 0.0, _m("steel"), "desk_leg", (x + lx, y, 0.23)))
        body.append(shapes.beveled_box(0.42, 0.28, 0.03, 0.01, _m("dark_steel"), "monitor", (x, y + 0.15, 0.95)))
        glow.append(shapes.beveled_box(0.38, 0.22, 0.01, 0.0, _m(("holo", "bar_ok", "bar_mid", "holo")[k], emission=2.2), "display",
                                       (x, y + 0.13, 0.98)))
        body.append(chair((x, y - 0.42, 0.23), math.pi))
        body.append(person((x + 0.05, y - 0.42, 0.4), ("shirt_a", "shirt_b", "shirt_c", "shirt_d")[k], math.pi, 0.85))
    # the big live board at the front-left corner, turned to the visitor, so the office shows beside it
    turn = math.radians(28)
    rot = Matrix.Rotation(turn, 3, "Z")
    bc = Vector((-1.25, -1.05, 0))
    board = [shapes.beveled_box(0.08, 1.9, 0.08, 0.0, _m("steel"), "post", (-0.95, 0, 0.15)),
             shapes.beveled_box(0.08, 1.9, 0.08, 0.0, _m("steel"), "post", (0.95, 0, 0.15)),
             shapes.beveled_box(2.1, 1.05, 0.08, 0.02, _m("dark_steel"), "frame", (0, 0, 0.95))]
    edge = shapes.beveled_box(2.2, 0.03, 0.03, 0.0, _m("acc_plan", emission=3.0), "edge", (0, -0.05, 2.05))
    for o in board + [edge]:
        o.rotation_euler = (0, 0, turn)
        o.location = bc + rot @ Vector(o.location)
    body += board
    glow.append(edge)
    sc = bc + rot @ Vector((0, -0.05, 1.475))
    # the corporate ERP cabinet in the back corner, and the two-way sync between it and the board
    body.append(shapes.beveled_box(0.55, 1.5, 0.5, 0.04, _m("dark_steel"), "erp", (1.95, 1.3, 0.15)))
    for r in range(6):
        glow.append(shapes.beveled_box(0.4, 0.04, 0.01, 0.0, _m("acc_erp" if r % 2 else "bar_ok", emission=3.0), "erp_led",
                                       (1.95, 1.04, 0.4 + r * 0.2)))
    a, b2 = bc + rot @ Vector((0.9, 0, 1.9)), Vector((1.95, 1.3, 1.7))
    sync = [a, (a + b2) / 2 + Vector((0, 0, 0.7)), b2, (a + b2) / 2 + Vector((0, 0, 0.1)), a]
    return {"acts": [(bc + rot @ Vector((1.2, -0.5, 0.15)), sc), (Vector((0, -0.2, 0.23)), Vector((-0.8, 0.25, 1.0))), (Vector((1.45, 0.75, 0.23)), Vector((1.95, 1.3, 1.0)))], "body": body, "glow": glow,
            "screens": [("screen_ai_tasks", sc, turn, (2.0, 0.95))], "paths": {"sync": sync}}


def power_lines():
    """A short line of pylons whose wire sags between them, and the drafting
    table where the route profile draws itself."""
    body, glow = plinth(2.4, "acc_power")
    b, g, sc, tilt, size = kit.drafting_table(at=(0, -0.8, 0.14))
    body.append(b)
    glow.append(g)
    tips = []
    for k, x in enumerate((-1.7, 0.0, 1.7)):
        base = Vector((x, 1.0, 0.14))
        py = shapes.pylon(5.6, _m("pylon"), location=base, name="ipylon")
        py.scale = (0.3, 0.3, 0.42)
        body.append(py)
        tips.append(base + Vector((0, 0, 2.0)))
    span = []
    for a, c in zip(tips, tips[1:]):
        pts = shapes.catenary(a, c, 0.45, 12)
        span += pts if not span else pts[1:]
    glow.append(shapes.rope(span, 0.018, _m("bar_mid", emission=2.0), name="wire"))
    # anchor-span markers: glowing tags hanging under each span's lowest point
    for a, c in zip(tips, tips[1:]):
        mid = (a + c) / 2 + Vector((0, 0, -0.45))
        glow.append(shapes.beveled_box(0.3, 0.12, 0.02, 0.02, _m("holo", emission=3.0), "tag", mid + Vector((0, -0.05, -0.2))))
    # a little hill under the line: the terrain the route profile is drawn over
    import bmesh as _bm
    bm = _bm.new()
    xs = [x / 10 for x in range(-22, 23)]
    for y0, y1 in ((0.55, 1.45),):
        for x0, x1 in zip(xs, xs[1:]):
            hz = lambda x: 0.16 + 0.22 * math.exp(-(x / 0.9) ** 2) + 0.08 * math.sin(x * 2.1)
            v = [bm.verts.new((x0, y0, 0.15)), bm.verts.new((x1, y0, 0.15)), bm.verts.new((x1, y1, hz(x1))), bm.verts.new((x0, y1, hz(x0)))]
            bm.faces.new(v)
            bm.faces.new([bm.verts.new((x0, y1, hz(x0))), bm.verts.new((x1, y1, hz(x1))), bm.verts.new((x1, 1.55, 0.15)), bm.verts.new((x0, 1.55, 0.15))])
    me = bpy.data.meshes.new("hill")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(_m("hill"))
    hill = bpy.data.objects.new("hill", me)
    bpy.context.collection.objects.link(hill)
    body.append(hill)
    # insulator strings hanging from each pylon's arms
    for x in (-1.7, 0.0, 1.7):
        for sx in (-0.42, 0.42):
            glow.append(_cyl(0.025, 0.18, _m("holo", emission=2.0), (x + sx, 1.0, 1.95), verts=6, name="insulator"))
    # the engineer at the drafting table, in a hard hat, and a surveyor's tripod by the line
    eng = person((0.95, -1.35, 0.15), "shirt_b", math.radians(140))
    body += [eng, _ball(0.16, _m("hardhat"), (0.95, -1.35, 1.03), "hat")]
    for k in range(3):
        a = k * 2.1
        leg = _cyl(0.015, 0.9, _m("steel"), (-1.6 + math.cos(a) * 0.15, -0.3 + math.sin(a) * 0.15, 0.15), verts=5, name="tripod")
        leg.rotation_euler = (math.sin(a) * 0.2, -math.cos(a) * 0.2, 0)
        body.append(leg)
    body.append(shapes.beveled_box(0.18, 0.14, 0.12, 0.02, _m("hardhat"), "theodolite", (-1.6, -0.3, 1.03)))
    return {"acts": [(Vector((-1.25, -0.55, 0.15)), Vector((-1.6, -0.3, 1.0))), (Vector((0.85, 0.75, 0.95)), Vector((0.85, 1.0, 1.7))), (Vector((-0.7, -1.2, 0.15)), Vector((0, -0.78, 1.1)))], "body": body, "glow": glow,
            "screens": [("screen_ai_profile", Vector((0, -0.78, 1.2)), 0.0, size, tilt)],
            "paths": {"span": span}}


def calc_generator():
    body, glow = plinth(2.2, "acc_gen")
    b, g, papers = kit.generator_machine(at=(0, 0, 0.14))
    body.append(b)
    glow.append(g)
    # before and after: a tottering pile of old binders (four hours by hand) and a
    # clock reading two minutes; an engineer collects the finished volume
    for k in range(7):
        b = shapes.beveled_box(0.34, 0.09, 0.46, 0.01, _m("binder" if k % 2 else "strata_b"), "binder", (-1.5, 0.75, 0.15 + k * 0.095))
        b.rotation_euler = (0, 0, 0.12 * math.sin(k * 1.7))
        body.append(b)
    body += [_cyl(0.32, 0.06, _m("concrete"), (1.25, 0.95, 1.3), verts=24, name="clock")]
    body[-1].rotation_euler = (math.pi / 2, 0, 0)
    body.append(shapes.beveled_box(0.05, 0.9, 0.05, 0.0, _m("steel"), "clock_post", (1.25, 1.0, 0.15)))
    glow.append(shapes.beveled_box(0.03, 0.02, 0.22, 0.0, _m("acc_gen", emission=4.0), "hand_min", (1.25, 0.91, 1.42)))
    hand = shapes.beveled_box(0.18, 0.02, 0.03, 0.0, _m("bar_ok", emission=4.0), "hand_sec", (1.33, 0.91, 1.3))
    glow.append(hand)
    body.append(person((1.6, -0.35, 0.15), "shirt_c", math.radians(-120)))
    # a belt carrying the raw sheets up into the hopper
    belt = shapes.beveled_box(0.3, 0.05, 1.2, 0.02, _m("dark_steel"), "belt", (-1.0, -0.15, 0.6))
    belt.rotation_euler = (0, math.radians(-25), math.pi / 2)
    body.append(belt)
    return {"acts": [(Vector((-1.3, -0.7, 0.15)), Vector((-0.95, 0.0, 1.2))), (Vector((-1.05, 0.3, 0.15)), Vector((-1.5, 0.75, 0.5))), (Vector((0.85, 0.4, 0.15)), Vector((1.25, 0.95, 1.35)))], "body": body, "glow": glow, "paths": {"papers": papers}}


def research_assistant():
    """A chemistry lab: a bench on legs with a cabinet, a microscope, a rack of
    coloured test tubes, a laptop, and a molecule hologram spinning above."""
    body, glow = plinth(1.8, "acc_lab")
    body += [shapes.beveled_box(1.7, 0.06, 0.65, 0.02, _m("concrete"), "benchtop", (0, 0.25, 0.85)),
             shapes.beveled_box(0.6, 0.62, 0.6, 0.02, _m("slab"), "cabinet", (0.5, 0.25, 0.15))]
    for x in (-0.8, 0.8):
        for y in (0.0, 0.5):
            body.append(shapes.beveled_box(0.05, 0.7, 0.05, 0.0, _m("steel"), "leg", (x, y, 0.15)))
    body += [shapes.beveled_box(0.16, 0.06, 0.2, 0.02, _m("dark_steel"), "scope_base", (-0.55, 0.3, 0.91)),
             shapes.beveled_box(0.05, 0.3, 0.05, 0.0, _m("dark_steel"), "scope_arm", (-0.55, 0.38, 0.97))]
    tube = _cyl(0.035, 0.22, _m("steel"), (-0.55, 0.25, 1.1), verts=10, name="scope_tube")
    tube.rotation_euler = (0.5, 0, 0)
    body.append(tube)
    body.append(shapes.beveled_box(0.42, 0.05, 0.1, 0.0, _m("wood"), "rack", (0.05, 0.12, 0.91)))
    for n, c in enumerate(("bar_ok", "holo", "bar_mid", "bar_hot", "acc_erp")):
        x = -0.12 + n * 0.085
        body.append(_cyl(0.025, 0.22, _m("glass_dark"), (x, 0.12, 0.93), verts=8, name="tube"))
        glow.append(_cyl(0.02, 0.1 + 0.03 * n, _m(c, emission=3.0), (x, 0.12, 0.94), verts=8, name="liquid"))
    lb, lg = laptop((0.55, 0.2, 0.88), 0.2, "bar_ok")
    body += lb
    glow += lg
    atoms = []
    pts = [Vector(p) * 0.45 for p in ((0, 0, 0), (1, 0, 0.4), (-0.8, 0.5, 0.2), (0.2, -0.9, -0.3), (-0.4, -0.3, 0.9), (0.9, 0.7, -0.5))]
    for n, p in enumerate(pts):
        atoms.append(_ball(0.11 if n else 0.15, _m("bar_hot" if n % 3 == 0 else "acc_lab", emission=3.0), p, "atom"))
        if n:
            atoms.append(shapes.rope([pts[0], p], 0.022, _m("holo", emission=2.0), name="bond"))
    molecule = shapes._join(atoms, (0, 0.25, 1.9), "molecule")
    body.append(person((0.35, -0.45, 0.15), "paper", math.radians(170)))  # a scientist in a white coat
    body += [_cyl(0.13, 0.03, _m("wood"), (0.35, -0.2, 0.55), verts=12, name="stool_seat"),
             _cyl(0.025, 0.4, _m("steel"), (0.35, -0.2, 0.15), verts=6, name="stool_leg")]
    # a bookcase of sources behind the bench, the books lit by what was found in them
    body.append(shapes.beveled_box(1.5, 1.45, 0.05, 0.01, _m("wood"), "bookcase", (0, 1.05, 0.15)))
    for x in (-0.74, 0.74):
        body.append(shapes.beveled_box(0.04, 1.45, 0.3, 0.0, _m("wood"), "bookcase_side", (x, 0.92, 0.15)))
    for row in range(3):
        z = 0.32 + row * 0.45
        body.append(shapes.beveled_box(1.45, 0.03, 0.28, 0.0, _m("wood"), "shelf", (0, 0.92, z - 0.03)))
        x = -0.66
        for n in range(11):
            w = 0.07 + 0.03 * ((n * 7 + row * 3) % 3)
            h = 0.26 + 0.05 * ((n * 5 + row) % 3)
            if x + w > 0.68:
                break
            lit = (n + row) % 4 == 1
            book = shapes.beveled_box(w * 0.9, h, 0.2, 0.0, _m(("acc_lab", "bar_ok", "holo")[n % 3], emission=2.5) if lit else
                                      _m(("binder", "shirt_a", "strata_b", "shirt_c")[(n + row) % 4]), "book", (x + w / 2, 0.9, z))
            (glow if lit else body).append(book)
            x += w
    for x, c in ((-0.85, "bar_ok"), (-0.25, "acc_erp")):  # round flasks bubbling on the bench
        body.append(_ball(0.08, _m("glass_dark"), (x, 0.4, 0.97), "flask"))
        body.append(_cyl(0.025, 0.1, _m("glass_dark"), (x, 0.4, 1.02), verts=8, name="flask_neck"))
        glow.append(_ball(0.06, _m(c, emission=3.0), (x, 0.4, 0.95), "brew"))
    # notes under a magnifying glass: the assistant reads so the engineer does not have to
    for k in range(4):
        body.append(shapes.beveled_box(0.22, 0.008, 0.3, 0.0, _m("paper"), "note", (0.15 + 0.01 * k, 0.45, 0.88 + 0.009 * k)))
    glow.append(_cyl(0.08, 0.01, _m("holo", emission=1.5), (0.17, 0.42, 0.93), name="lens"))
    body.append(shapes.beveled_box(0.03, 0.02, 0.12, 0.0, _m("dark_steel"), "lens_handle", (0.17, 0.3, 0.92)))
    return {"acts": [(Vector((-0.55, -0.35, 0.15)), Vector((-0.55, 0.3, 1.0))), (Vector((-0.25, 0.62, 0.95)), Vector((-0.25, 0.92, 1.2))), (Vector((0.75, -0.45, 0.9)), Vector((0, 0.25, 1.9)))], "body": body, "glow": glow, "spins": [("spin_z_0.2", molecule, Vector((0, 0.25, 1.9)))]}


def meeting_notes():
    """A round meeting table with chairs, a microphone in the middle and a
    screen where the transcript scrolls."""
    body, glow = plinth(1.9, "acc_meet")
    body.append(_cyl(0.7, 0.04, _m("wood"), (0, 0.15, 0.82), verts=32, name="top"))
    body.append(_cyl(0.08, 0.68, _m("steel"), (0, 0.15, 0.14), name="leg"))
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        p = Vector((math.cos(a) * 1.05, 0.15 + math.sin(a) * 1.05, 0.14))
        body.append(chair(p, a - math.pi / 2))
        if k % 2 == 0:
            lb, lg = laptop(Vector((math.cos(a) * 0.5, 0.15 + math.sin(a) * 0.5, 0.86)), a + math.pi / 2, "bar_mid")
            body += lb
            glow += lg
    body.append(_cyl(0.015, 0.22, _m("steel"), (0, 0.15, 0.86), name="mic"))
    glow.append(_ball(0.045, _m("bar_hot", emission=4.0), (0, 0.15, 1.1), "mic_head"))
    body.append(shapes.beveled_box(1.3, 0.8, 0.06, 0.02, _m("dark_steel"), "screen", (0, 1.25, 0.6)))
    for k in (0, 3, 5):  # colleagues at the table (the fox takes the chair at k=2)
        a = 2 * math.pi * k / 6 + 0.3
        body.append(person((math.cos(a) * 1.0, 0.15 + math.sin(a) * 1.0, 0.25), ("shirt_a", "shirt_c", "shirt_d")[k % 3], a + math.pi / 2 - math.pi / 2 + math.pi, 0.9))
    # the note-taker joins every meeting: a little robot by the microphone, writing in its pad
    rb, rg = robot((0.28, 0.0, 0.86), 0.35, "bar_hot")
    body += rb
    glow += rg
    body.append(shapes.beveled_box(0.1, 0.008, 0.13, 0.0, _m("paper"), "pad", (0.42, 0.02, 0.86)))
    for k in range(6):  # a cup at every place
        a = 2 * math.pi * k / 6 + 0.3 + 0.35
        body.append(_cyl(0.035, 0.07, _m("paper"), (math.cos(a) * 0.55, 0.15 + math.sin(a) * 0.55, 0.86), verts=10, name="cup"))
    body.append(_cyl(0.06, 0.2, _m("glass_dark"), (-0.2, 0.3, 0.86), verts=12, name="jug"))
    glow.append(shapes.beveled_box(0.26, 0.09, 0.02, 0.02, _m("bar_hot", emission=3.0), "rec", (0.5, 1.21, 1.45)))
    body.append(shapes.beveled_box(0.06, 0.5, 0.06, 0.0, _m("steel"), "screen_post", (0, 1.25, 0.15)))
    return {"acts": [(Vector((-0.76, 0.86, 0.4)), Vector((0, 0.15, 0.9))), (Vector((0.85, 1.0, 0.15)), Vector((0, 1.215, 1.0))), (Vector((0.62, -0.42, 0.15)), Vector((0.28, 0, 1.1)))], "body": body, "glow": glow, "screens": [("screen_ai_transcript", Vector((0, 1.215, 1.0)), 0.0, (1.2, 0.7))]}


def company_bot():
    """A robot at a phone stand: messages fly to it and answers fly back."""
    body, glow = plinth(1.8, "acc_bot")
    b, g = robot((-0.45, 0.1, 0.15), 1.25)
    for k, (x, z, w) in enumerate(((0.35, 1.55, 0.5), (-0.05, 1.95, 0.42), (0.4, 2.25, 0.36))):
        glow.append(shapes.beveled_box(w, 0.2, 0.06, 0.09, _m("acc_bot" if k % 2 else "bar_ok", emission=2.2), "bubble",
                                       (x, -0.1, z)))
    body += b
    glow += g
    body.append(shapes.beveled_box(0.08, 0.7, 0.08, 0.0, _m("steel"), "stand", (0.6, -0.1, 0.14)))
    body.append(shapes.beveled_box(0.42, 0.75, 0.05, 0.05, _m("dark_steel"), "phone", (0.6, -0.12, 0.8)))
    bubbles = [Vector((0.6, -0.2, 1.3)), Vector((0.3, -0.3, 1.75)), Vector((-0.1, -0.3, 1.7)), Vector((-0.4, -0.15, 1.3))]
    body.append(person((1.1, -0.9, 0.15), "shirt_d", math.radians(150)))  # someone asking the bot
    body.append(person((-1.15, -0.75, 0.15), "shirt_b", math.radians(-150)))  # and someone reading its answer
    for k, (x, z) in enumerate(((-1.2, 1.25), (1.2, 1.45), (-0.95, 1.85))):  # questions waiting in the air
        glow.append(shapes.beveled_box(0.22, 0.14, 0.03, 0.06, _m("paper", emission=1.2), "msg", (x, -0.5, z)))
        glow.append(_ball(0.04, _m("bar_ok" if k % 2 else "acc_bot", emission=3.0), (x + 0.1, -0.53, z + 0.12), "badge"))
    body.append(shapes.beveled_box(0.9, 0.06, 0.3, 0.02, _m("wood"), "bench_seat", (0, -1.35, 0.45)))
    for x in (-0.38, 0.38):
        body.append(shapes.beveled_box(0.06, 0.3, 0.26, 0.0, _m("steel"), "bench_leg", (x, -1.35, 0.15)))
    return {"acts": [(Vector((0.15, -0.6, 0.15)), Vector((-0.45, 0.1, 1.0))), (Vector((1.0, -0.45, 0.15)), Vector((0.6, -0.15, 1.17))), (Vector((-0.6, -1.0, 0.15)), Vector((-0.45, 0.1, 1.0)))], "body": body, "glow": glow, "paths": {"chat": bubbles},
            "screens": [("screen_ai_bot", Vector((0.6, -0.15, 1.175)), 0.0, (0.38, 0.68))]}


def price_search():
    """Warehouse shelves full of boxes, a scanner arch with a red beam, and the
    spreadsheet that comes out of it."""
    body, glow = plinth(1.9, "acc_shop")
    for x in (-0.75, 0.0):
        for dx in (-0.3, 0.3):
            for dy in (0.32, 0.68):
                body.append(shapes.beveled_box(0.04, 1.4, 0.04, 0.0, _m("acc_shop"), "upright", (x + dx, dy, 0.15)))
        for z in (0.3, 0.7, 1.1):
            body.append(shapes.beveled_box(0.64, 0.03, 0.4, 0.0, _m("steel"), "board", (x, 0.5, z + 0.12)))
        for z in (0.35, 0.75, 1.15):
            for dx, sw in ((-0.15, "strata_b"), (0.15, "strata_a")):
                body.append(shapes.beveled_box(0.24, 0.24, 0.28, 0.02, _m(sw), "box", (x + dx, 0.45, z + 0.15)))
    for sx in (-1, 1):
        body.append(shapes.beveled_box(0.08, 1.4, 0.08, 0.0, _m("dark_steel"), "arch", (-0.37 + sx * 0.75, -0.25, 0.14)))
    body.append(shapes.beveled_box(1.58, 0.08, 0.1, 0.0, _m("dark_steel"), "arch_top", (-0.37, -0.25, 1.54)))
    glow.append(shapes.beveled_box(1.4, 0.015, 0.015, 0.0, _m("bar_hot", emission=4.0), "laser", (-0.37, -0.25, 0.9)))
    body.append(shapes.beveled_box(0.9, 0.62, 0.06, 0.02, _m("dark_steel"), "sheet_frame", (0.95, 0.1, 0.5)))
    # a belt through the scanner arch, boxes riding it, price tags glowing over the shelves
    body.append(shapes.beveled_box(2.0, 0.08, 0.3, 0.02, _m("dark_steel"), "belt", (-0.37, -0.25, 0.32)))
    for x in (-1.2, -0.65, 0.15):
        body.append(shapes.beveled_box(0.22, 0.2, 0.22, 0.02, _m("strata_b"), "parcel", (x, -0.25, 0.4)))
    for x in (-0.75, 0.0):
        for z in (0.55, 0.95, 1.35):
            glow.append(shapes.beveled_box(0.16, 0.07, 0.01, 0.01, _m("bar_ok" if (x + z) % 0.8 > 0.4 else "acc_shop", emission=2.5), "tag", (x, 0.29, z)))
    body.append(shapes.beveled_box(0.7, 0.1, 0.7, 0.0, _m("wood"), "pallet", (-1.15, -1.0, 0.15)))
    for k, (dx, dy, dz) in enumerate(((-0.17, -0.17, 0), (0.17, -0.17, 0), (-0.17, 0.17, 0), (0.17, 0.17, 0), (0, 0, 0.3))):
        body.append(shapes.beveled_box(0.3, 0.3, 0.3, 0.02, _m("strata_a" if k % 2 else "strata_b"), "box", (-1.15 + dx, -1.0 + dy, 0.25 + dz)))
    body.append(person((0.95, -0.6, 0.15), "shirt_b", math.radians(160)))  # the buyer, reading the report
    return {"acts": [(Vector((-0.37, -0.25, 0.15)), Vector((-0.37, 0.5, 0.9))), (Vector((-0.75, 0.05, 0.7)), Vector((-0.75, 0.5, 1.0))), (Vector((0.55, -0.45, 0.15)), Vector((0.95, 0.07, 0.8)))], "body": body, "glow": glow, "screens": [("screen_ai_sheet", Vector((0.95, 0.065, 0.81)), 0.0, (0.82, 0.54))],
            "paths": {"scan": [Vector((-0.37, -0.25, 0.3)), Vector((-0.37, -0.25, 1.45))]}}


def erp_agents():
    """Three little agent robots at a shared ERP console, passing documents."""
    body, glow = plinth(1.9, "acc_erp")
    body.append(shapes.beveled_box(1.6, 0.5, 0.45, 0.04, _m("dark_steel"), "console", (0, 0.55, 0.14)))
    body.append(shapes.beveled_box(1.5, 0.6, 0.05, 0.02, _m("dark_steel"), "erp_screen", (0, 0.75, 0.64)))
    docs = []
    for k, x in enumerate((-0.6, 0.0, 0.6)):
        b, g = robot((x, -0.1, 0.15), 0.7, face="bar_ok" if k == 1 else "holo", accent="acc_erp")
        body += b
        glow += g
        docs.append(Vector((x, -0.1, 1.0)))
    # what the agents pass round: documents glowing in the air between them, filed stacks, a rack
    for x, z in ((-0.3, 1.25), (0.3, 1.35)):
        glow.append(shapes.beveled_box(0.2, 0.26, 0.01, 0.0, _m("paper", emission=1.5), "doc", (x, -0.1, z)))
    for x in (-0.95, 0.95):
        for k in range(5):
            body.append(shapes.beveled_box(0.26, 0.03, 0.34, 0.0, _m("paper" if k % 2 else "binder"), "stack", (x, -0.75, 0.15 + 0.035 * k)))
    body.append(shapes.beveled_box(0.45, 1.2, 0.45, 0.02, _m("dark_steel"), "rack", (1.25, 0.45, 0.15)))
    for z in range(6):
        glow.append(shapes.beveled_box(0.35, 0.025, 0.01, 0.0, _m("acc_erp" if z % 2 else "bar_ok", emission=3.0), "rack_led", (1.25, 0.22, 0.3 + z * 0.17)))
    body.append(person((-1.3, 0.2, 0.15), "shirt_a", math.radians(-110)))  # an analyst watching the agents
    return {"acts": [(Vector((0, -0.75, 0.15)), Vector((0, -0.1, 0.7))), (Vector((-1.0, 0.0, 0.15)), Vector((-0.7, 0.55, 0.7))), (Vector((0.85, -0.1, 0.15)), Vector((1.25, 0.3, 0.9)))], "body": body, "glow": glow, "paths": {"docs": docs + [Vector((0, 0.55, 1.2))]},
            "screens": [("screen_ai_erp", Vector((0, 0.72, 0.94)), 0.0, (1.4, 0.52))]}


def youth_hackathon():
    """A little stage with a banner, two team tables with laptops, a trophy."""
    body, glow = plinth(1.9, "acc_hack")
    body.append(shapes.beveled_box(2.0, 0.2, 0.7, 0.03, _m("dark_steel"), "stage", (0, 0.7, 0.14)))
    for sx in (-1, 1):
        body.append(shapes.beveled_box(0.06, 1.4, 0.06, 0.0, _m("steel"), "pole", (sx * 0.9, 0.95, 0.34)))
        table = (sx * 0.65, -0.35, 0.14)
        body.append(shapes.beveled_box(0.8, 0.04, 0.45, 0.01, _m("wood"), "table", (table[0], table[1], 0.72)))
        for lx in (-0.35, 0.35):
            body.append(shapes.beveled_box(0.04, 0.58, 0.04, 0.0, _m("steel"), "leg", (table[0] + lx, table[1], 0.15)))
        for dx in (-0.2, 0.2):
            body.append(chair((table[0] + dx, table[1] - 0.45, 0.15), math.pi))
        for dx in (-0.2, 0.2):
            lb, lg = laptop((table[0] + dx, table[1], 0.76), 0.0, "acc_hack")
            body += lb
            glow += lg
    glow.append(_cyl(0.08, 0.3, _m("bar_mid", emission=2.5), (0, 0.7, 0.34), name="trophy"))
    # string lights over the stage, speakers, balloons and pizza for the teams
    lights = [Vector((-0.9 + 1.8 * k / 8, 0.95, 1.72 - 0.18 * math.sin(math.pi * k / 8))) for k in range(9)]
    body.append(shapes.rope(lights, 0.008, _m("dark_steel"), name="wire"))
    for k, q in enumerate(lights[1:-1]):
        glow.append(_ball(0.04, _m(("bar_mid", "acc_hack", "bar_ok")[k % 3], emission=4.0), q - Vector((0, 0, 0.05)), "bulb"))
    for sx in (-1, 1):
        body.append(shapes.beveled_box(0.26, 0.42, 0.24, 0.02, _m("dark_steel"), "speaker", (sx * 0.75, 0.6, 0.34)))
        for k in range(3):
            q = Vector((sx * (1.35 + 0.12 * k), 0.3 - 0.15 * k, 1.1 + 0.2 * (k % 2)))
            body.append(shapes.rope([q - Vector((0, 0, 0.9)), q], 0.004, _m("paper"), name="string"))
            glow.append(_ball(0.12, _m(("acc_hack", "bar_mid", "acc_erp")[k], emission=1.2), q + Vector((0, 0, 0.1)), "balloon"))
    body.append(shapes.beveled_box(0.35, 0.05, 0.35, 0.01, _m("strata_b"), "pizza", (0, -0.35, 0.74)))
    for sx in (-1, 1):  # two young teams at their tables
        for dx in (-0.2, 0.2):
            body.append(person((sx * 0.65 + dx, -0.8, 0.3), ("shirt_c", "shirt_d", "shirt_a", "shirt_b")[(sx + 1) + (dx > 0)], math.pi, 0.75))
    return {"acts": [(Vector((0, 0.6, 0.34)), Vector((0, -2.0, 0.8))), (Vector((-0.65, 0.05, 0.15)), Vector((-0.65, -0.35, 0.8))), (Vector((0.35, 0.55, 0.34)), Vector((0, 0.7, 0.6)))], "body": body, "glow": glow, "screens": [("screen_ai_hack", Vector((0, 0.93, 1.42)), 0.0, (1.7, 0.42))]}


BUILDERS = {
    "ai-chat-platform": ai_chat, "team-planning": team_planning, "power-line-tools": power_lines,
    "calc-generator": calc_generator, "research-assistant": research_assistant, "meeting-notes": meeting_notes,
    "company-bot": company_bot, "price-search": price_search, "erp-agents": erp_agents, "youth-hackathon": youth_hackathon,
}
