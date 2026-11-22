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


def _ball(r, mat, at, name="ball", segments=10, rings=6):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=r, location=at)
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
    """A laptop that reads at a distance: a light aluminium shell, a dark
    keyboard deck, the lid leaning back so its lit screen faces the camera."""
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(turn, 4, "Z")
    base = shapes.beveled_box(0.34, 0.022, 0.23, 0.008, _m("slab"), "base", (0, 0, 0))
    deck = shapes.beveled_box(0.28, 0.004, 0.12, 0.0, _m("dark_steel"), "keys", (0, 0.025, 0.022))
    lid = shapes.beveled_box(0.34, 0.23, 0.014, 0.008, _m("slab"), "lid", (0, 0.11, 0.02))
    glow = shapes.beveled_box(0.3, 0.19, 0.005, 0.0, _m(screen, emission=2.8), "screen", (0, 0.101, 0.04))
    for o in (lid, glow):
        o.rotation_euler = (math.radians(-20), 0, 0)
    for o in (base, deck, lid, glow):
        o.matrix_world = m @ o.matrix_world
    return [base, deck, lid], [glow]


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


def _pball(r, mat, at, name="ball"):
    """A low-poly ball for the little people: there are dozens of them, so every vertex counts."""
    small = r < 0.045
    return _ball(r, mat, at, name, segments=6 if small else 8, rings=4 if small else 5)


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
            thigh = _pball(0.056 * s, dark, (sx * 0.062 * s, -0.12 * s, 0.36 * s), "leg")
            thigh.scale = (1.0, 1.0, 2.1)
            thigh.rotation_euler = (math.pi / 2, 0, 0)
            shin = _pball(0.052 * s, dark, (sx * 0.062 * s, -0.25 * s, 0.2 * s), "leg")
            shin.scale = (1.0, 1.0, 2.9)
            parts += [thigh, shin]
            foot_at = (sx * 0.062 * s, -0.29 * s, 0.04 * s)
        else:
            leg = _pball(0.056 * s, dark, (sx * 0.062 * s, 0, 0.2 * s), "leg")
            leg.scale = (1.0, 1.0, 3.1)
            parts.append(leg)
            foot_at = (sx * 0.062 * s, -0.025 * s, 0.03 * s)
        shoe = _pball(0.055 * s, _m("hair"), foot_at, "shoe")
        shoe.scale = (0.95, 1.45, 0.6)
        parts.append(shoe)
        if pose == "wave" and sx > 0:  # the right arm up, waving
            arm = _pball(0.048 * s, _m(shirt), (0.2 * s, -0.01 * s, 0.77 * s), "arm")
            arm.rotation_euler = (0, -0.35, 0)
            hand = (0.25 * s, -0.02 * s, 0.9 * s)
        elif pose == "phone" and sx > 0:  # the right forearm up, a lit phone in the hand
            arm = _pball(0.048 * s, _m(shirt), (0.12 * s, -0.1 * s, 0.52 * s), "arm")
            arm.rotation_euler = (0.9, 0, 0.3)
            hand = (0.07 * s, -0.18 * s, 0.57 * s)
            phone = shapes.beveled_box(0.06 * s, 0.1 * s, 0.012 * s, 0.005, _m("holo", emission=3.0), "phone", (0.06 * s, -0.2 * s, 0.56 * s))
            phone.rotation_euler = (-0.6, 0, 0)
            parts.append(phone)
        else:  # a soft sleeve close to the body
            arm = _pball(0.048 * s, _m(shirt), (sx * 0.152 * s, -0.01 * s, 0.5 * s), "arm")
            arm.rotation_euler = (0.12, sx * -0.14, 0)
            hand = (sx * 0.172 * s, -0.03 * s, 0.37 * s)
        arm.scale = (0.8, 0.8, 2.7)
        parts.append(arm)
        parts.append(_pball(0.04 * s, skin, hand, "hand"))
        parts.append(_pball(0.015 * s, _m("hair"), (sx * 0.045 * s, -0.117 * s, 0.85 * s), "eye"))
    torso = _pball(0.15 * s, _m(shirt), (0, 0, 0.55 * s), "torso")
    torso.scale = (1.0, 0.72, 1.18)
    parts += [torso, _pball(0.125 * s, skin, (0, 0, 0.84 * s), "head")]
    cap = _pball(0.132 * s, hair, (0, 0.028 * s, 0.885 * s), "hair")  # over the top and back: the face shows
    cap.scale = (1.03, 1.0, 0.72)
    parts.append(cap)
    style = int(abs(at.x * 7.3 + at.y * 13.1) * 10) % 3
    if style == 1:
        parts.append(_pball(0.055 * s, hair, (0, 0.09 * s, 0.97 * s), "bun"))
    elif style == 2:
        long = _pball(0.12 * s, hair, (0, 0.075 * s, 0.78 * s), "long_hair")
        long.scale = (1.05, 0.55, 1.25)
        parts.append(long)
    m0 = parts[0].matrix_world.copy()
    p = shapes._join(parts, (0, 0, 0), "person")
    # the join keeps the first part's transform as the figure's origin (a leg, raised, maybe rotated):
    # bake it into the mesh so the origin is the feet, then stand the figure at `at`
    p.data.transform(m0)
    p.matrix_world = Matrix.Identity(4)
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


def _team_planning_desk(centre, turn, display, shirt):
    """A desk unit: a wooden top on two legs, a monitor on a neck and a foot,
    a keyboard, and a person on a chair facing the screen. Built with the
    person looking +y, then turned by `turn` about `centre` (on the floor)."""
    at = Vector((centre[0], centre[1], 0))
    rot = Matrix.Rotation(turn, 3, "Z")
    body = [shapes.beveled_box(0.9, 0.05, 0.5, 0.01, _m("wood"), "desk", (0, 0, 0.85)),
            shapes.beveled_box(0.04, 0.62, 0.4, 0.0, _m("steel"), "desk_leg", (-0.4, 0, 0.23)),
            shapes.beveled_box(0.04, 0.62, 0.4, 0.0, _m("steel"), "desk_leg", (0.4, 0, 0.23)),
            shapes.beveled_box(0.14, 0.01, 0.1, 0.0, _m("steel"), "monitor_foot", (0, 0.15, 0.9)),
            _cyl(0.02, 0.08, _m("steel"), (0, 0.15, 0.91), verts=8, name="monitor_neck"),
            shapes.beveled_box(0.34, 0.22, 0.03, 0.01, _m("dark_steel"), "monitor", (0, 0.15, 0.98)),
            shapes.beveled_box(0.24, 0.015, 0.08, 0.0, _m("paper"), "keyboard", (0, -0.08, 0.9))]
    glow = [shapes.beveled_box(0.3, 0.18, 0.01, 0.0, _m(display, emission=2.2), "display", (0, 0.13, 1.0))]
    for o in body + glow:
        o.rotation_euler = (0, 0, turn)
        o.location = at + rot @ Vector(o.location)
    seat = at + rot @ Vector((0, -0.42, 0))
    # the chair's seat top is 0.48 above its origin: sink its star base into the floor so the sitter's feet reach it
    body.append(chair((seat.x, seat.y, 0.13), math.pi + turn))
    body.append(person((seat.x, seat.y, 0.25), shirt, math.pi + turn, 1.0, "sit"))
    return body, glow


def team_planning():
    """Team planning instead of Jira: an open office with no roof, so you see
    in: three desks in an L with people at their monitors, a people-by-days
    plan wall across the back, the big live board in the back-left corner
    with the planner presenting at it, and the ERP cabinet the board syncs
    with both ways (pulses run between them, a conduit joins them on the floor)."""
    body, glow = plinth(2.3, "acc_plan")
    for o in body[2:4]:  # the back-left plant pot would hide behind the board
        bpy.data.objects.remove(o, do_unlink=True)
    del body[2:4]
    body.append(shapes.beveled_box(3.4, 0.08, 2.6, 0.02, _m("slab"), "floor", (0, 0.35, 0.15)))
    for x in (-1.7, 1.7):  # low rails along the sides: posts and a lit top rail
        for k in range(5):
            body.append(shapes.beveled_box(0.04, 0.5, 0.04, 0.0, _m("steel"), "rail_post", (x, -0.95 + k * 0.65, 0.23)))
        glow.append(shapes.beveled_box(0.06, 0.025, 2.6, 0.0, _m("acc_plan", emission=2.5), "rail", (x, 0.35, 0.73)))
    # the plan wall across the back-right: a row per person (a head at the left edge), a tab per day,
    # and each person's task bars (green / amber / red by load, grey = leave, the lit one is in progress)
    body.append(shapes.beveled_box(1.8, 1.3, 0.08, 0.02, _m("concrete"), "note_wall", (0.7, 1.6, 0.23)))
    plan = ((("bar_ok", 0.45), ("bar_mid", 0.25), ("bar_ok", 0.45)),
            (("bar_hot", 0.7), ("steel", 0.25), ("bar_ok", 0.25)),
            (("bar_mid", 0.25), ("acc_plan", 0.45), ("bar_ok", 0.45)),
            (("steel", 0.45), ("bar_mid", 0.7)),
            (("bar_ok", 0.25), ("bar_hot", 0.25), ("bar_ok", 0.7)))
    for r, bars in enumerate(plan):
        z = 1.3 - r * 0.2
        cap = _ball(0.053, _m("hair"), (-0.08, 1.542, z + 0.02), "row_hair", segments=8, rings=5)
        cap.scale = (1.03, 1.0, 0.7)
        body += [_ball(0.05, _m("skin"), (-0.08, 1.53, z), "row_head", segments=8, rings=5), cap]
        x = 0.06
        for swatch, length in bars:
            lit = swatch == "acc_plan"
            bar = shapes.beveled_box(length, 0.12, 0.015, 0.0, _m(swatch, emission=2.0 if lit else 0.0), "bar",
                                     (x + length / 2, 1.555, z - 0.06))
            (glow if lit else body).append(bar)
            x += length + 0.04
    for c in range(7):
        body.append(shapes.beveled_box(0.14, 0.06, 0.015, 0.0, _m("paper"), "day", (0.166 + c * 0.2114, 1.555, 1.42)))
    # three desks in an L: two along the left rail (people in profile), one turned to face the board
    for centre, turn, display, shirt in (((-1.05, -0.5), -math.pi / 2, "holo", "shirt_a"),
                                         ((-1.05, 0.2), -math.pi / 2, "bar_ok", "shirt_b"),
                                         ((0.9, 0.2), math.radians(55), "bar_mid", "shirt_c")):
        b, g = _team_planning_desk(centre, turn, display, shirt)
        body += b
        glow += g
    # the big live board in the back-left corner, angled to the visitor, with the planner presenting at it
    turn = math.radians(35)
    rot = Matrix.Rotation(turn, 3, "Z")
    bc = Vector((-0.92, 1.0, 0))
    board = [shapes.beveled_box(0.08, 1.45, 0.08, 0.0, _m("steel"), "post", (-0.8, 0, 0.23)),
             shapes.beveled_box(0.08, 1.45, 0.08, 0.0, _m("steel"), "post", (0.8, 0, 0.23)),
             shapes.beveled_box(1.7, 0.9, 0.08, 0.02, _m("dark_steel"), "frame", (0, 0, 0.68))]
    edge = shapes.beveled_box(1.8, 0.03, 0.03, 0.0, _m("acc_plan", emission=3.0), "edge", (0, -0.05, 1.59))
    for o in board + [edge]:
        o.rotation_euler = (0, 0, turn)
        o.location = bc + rot @ Vector(o.location)
    body += board
    glow.append(edge)
    sc = bc + rot @ Vector((0, -0.05, 1.13))
    body.append(person(bc + rot @ Vector((0.72, -0.4, 0.23)), "shirt_d", math.radians(-55), 1.0, "wave"))
    # the corporate ERP cabinet by the right rail, the two-way sync between it and the board, and the floor conduit
    body.append(shapes.beveled_box(0.5, 1.3, 0.45, 0.04, _m("dark_steel"), "erp", (1.42, 1.2, 0.23)))
    glow.append(shapes.beveled_box(0.54, 0.04, 0.49, 0.0, _m("acc_erp", emission=1.5), "erp_cap", (1.42, 1.2, 1.53)))
    for r in range(5):
        glow.append(shapes.beveled_box(0.36, 0.04, 0.01, 0.0, _m("acc_erp" if r % 2 else "bar_ok", emission=3.0), "erp_led",
                                       (1.42, 0.97, 0.45 + r * 0.2)))
    conduit = [Vector((1.42, 0.98, 0.24)), Vector((1.42, 0.8, 0.24)), Vector((-0.6, 0.8, 0.24)), bc + rot @ Vector((0, -0.08, 0.24))]
    glow.append(shapes.rope(conduit, 0.02, _m("acc_erp", emission=1.5), "conduit"))
    a, b2 = bc + rot @ Vector((0.6, 0, 1.7)), Vector((1.42, 1.2, 1.62))
    sync = [a, (a + b2) / 2 + Vector((0, 0, 0.6)), b2, (a + b2) / 2 + Vector((0, 0, 0.1)), a]
    acts = [(Vector((-0.5, 0.5, 0.23)), sc),  # swiping cards in front of the board
            (Vector((0.62, -0.64, 0.23)), Vector((0.78, 0.29, 1.05))),  # at the end of the turned desk
            (Vector((0.85, 1.15, 0.23)), Vector((1.42, 1.2, 1.0)))]  # at the ERP cabinet
    return {"acts": acts, "body": body, "glow": glow,
            "screens": [("screen_ai_tasks", sc, turn, (1.6, 0.82))], "paths": {"sync": sync}}


def _power_lines_strut(a, b, r, mat, name="strut", verts=6):
    """A thin cylinder from point a to point b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    o = _cyl(r, d.length, mat, (0, 0, -d.length / 2), verts=verts, name=name)  # centred on the origin
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    o.location = (a + b) / 2
    return o


def _power_lines_place(objs, m):
    """Bakes a local layout into world through matrix m (matrix_world is stale after edits, so rebuild it)."""
    for o in objs:
        o.matrix_world = m @ Matrix.LocRotScale(o.location, o.rotation_euler, o.scale)
    return objs


def _power_lines_ground(p, centre, d, n, scale, floor=0.15):
    """Height of the mound (an ellipsoid with axes d, n) at point p, or the plinth top beside it."""
    rel = Vector(p) - centre
    t, q = rel.dot(d) / scale[0], rel.dot(n) / scale[1]
    r2 = 1 - t * t - q * q
    return max(floor, centre.z + scale[2] * math.sqrt(r2)) if r2 > 0 else floor


def power_lines():
    """A diagonal line of three pylons over a mound, their feet at different
    heights so the spans sag differently; the drafting board where the route
    profile draws itself, a surveyor on the hill and a designer at a laptop."""
    body, glow = plinth(2.4, "acc_power")
    steel, dark = _m("steel"), _m("dark_steel")
    # the line runs back-left to front-right: d along the line, n across it (towards the back)
    ang = math.radians(-25)
    d = Vector((math.cos(ang), math.sin(ang), 0))
    n = Vector((-math.sin(ang), math.cos(ang), 0))
    mid = Vector((0.35, 0.85, 0))
    hill_c = mid + d * 0.3 + Vector((0, 0, 0.06))
    hill_s = (1.85, 0.8, 0.46)
    hill = _ball(1.0, _m("shrub"), hill_c, "hill", segments=20, rings=10)
    hill.scale = hill_s
    hill.rotation_euler = (0, 0, ang)
    body.append(hill)
    for z in (0.28, 0.42):  # contour rings: the ellipsoid's cross-section at that height, so it reads as an elevation map
        f = math.sqrt(1 - ((z - hill_c.z) / hill_s[2]) ** 2)
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.012, major_segments=40, minor_segments=4,
                                         location=(hill_c.x, hill_c.y, z), rotation=(0, 0, ang))
        ring = bpy.context.active_object
        ring.name = "contour"
        ring.scale = (hill_s[0] * f, hill_s[1] * f, 1.0)
        ring.data.materials.append(_m("contour"))
        body.append(ring)
    ground = lambda p: _power_lines_ground(p, hill_c, d, n, hill_s)
    # pylons: the left one on the plinth, the middle on the crest, the right one on the far slope
    H, S = 5.6, (0.3, 0.3, 0.42)
    tips, peaks = [], []
    for along in (-1.4, 0.0, 1.55):
        c = mid + d * along
        legs = [c + d * sa + n * sb for sa in (-0.33, 0.33) for sb in (-0.33, 0.33)]
        foot = max(0.15, sum(ground(l) for l in legs) / 4)
        base = Vector((c.x, c.y, foot))
        py = shapes.pylon(H, _m("pylon"), location=base, name="ipylon")
        py.scale = S
        py.rotation_euler = (0, 0, ang + math.pi / 2)  # arms across the line
        body.append(py)
        for l in legs:  # a concrete foundation under each leg, down to the slope
            lo = min(ground(l), foot) - 0.03
            body.append(_cyl(0.07, foot + 0.04 - lo, _m("concrete"), (l.x, l.y, lo), verts=8, name="foundation"))
        tips.append([base + n * (s * 2.4 * S[0]) + Vector((0, 0, H * 0.85 * S[2])) for s in (-1, 1)])
        peaks.append(base + Vector((0, 0, (H + 0.8) * S[2])))
    # insulators at the arm tips, a conductor on each side hung from them, an earth wire from peak to peak
    hang = Vector((0, 0, 0.16))
    sags = (0.3, 0.42)
    span, shock = [], None
    for side in (0, 1):  # 0 = the camera side
        pts = []
        for k, (a, c) in enumerate(zip(tips, tips[1:])):
            glow.append(_cyl(0.02, 0.16, _m("holo", emission=2.0), a[side] - hang, verts=6, name="insulator"))
            seg = shapes.catenary(a[side] - hang, c[side] - hang, sags[k], 10)
            pts += seg if not pts else seg[1:]
            if side == 0 and k == 1:
                shock = min(seg, key=lambda p: p.z)  # the low point the fox reaches up to
        glow.append(_cyl(0.02, 0.16, _m("holo", emission=2.0), tips[-1][side] - hang, verts=6, name="insulator"))
        glow.append(shapes.rope(pts, 0.012, _m("bar_mid", emission=1.2), name="conductor"))
        if side == 0:
            span = pts
    earth = []
    for k, (a, c) in enumerate(zip(peaks, peaks[1:])):
        seg = shapes.catenary(a, c, sags[k] * 0.6, 8)
        earth += seg if not earth else seg[1:]
    body.append(shapes.rope(earth, 0.01, _m("wire"), name="earth_wire"))
    # the drafting board on an A-frame, turned 20 degrees to the camera; the route profile is its screen
    bc = Vector((-0.4, -0.9, 0.15))
    brz, tilt = math.radians(20), math.radians(30)
    m_frame = Matrix.Translation(bc) @ Matrix.Rotation(brz, 4, "Z")
    m_board = Matrix.Translation(bc + Vector((0, 0, 0.95))) @ Matrix.Rotation(brz, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
    frame = [_power_lines_strut((sx * 0.66, 0, 0.9), (sx * 0.62, sy * 0.42, 0), 0.03, steel, "leg") for sx in (-1, 1) for sy in (-1, 1)]
    frame.append(_power_lines_strut((-0.62, 0.21, 0.45), (0.62, 0.21, 0.45), 0.03, steel, "brace"))
    body += _power_lines_place(frame, m_frame)
    top = [shapes.beveled_box(1.48, 0.05, 0.98, 0.01, dark, "frame", (0, 0, -0.06)),  # its top below the paper, not level with it
           shapes.beveled_box(1.4, 0.02, 0.9, 0.0, _m("paper"), "paper", (0, 0, -0.02)),
           shapes.beveled_box(1.3, 0.03, 0.05, 0.0, steel, "rule", (0, -0.2, 0)),
           shapes.beveled_box(1.44, 0.05, 0.06, 0.0, dark, "tray", (0, -0.49, -0.04)),
           _cyl(0.03, 0.03, dark, (0.6, 0.4, 0), verts=8, name="lamp_base"),
           _power_lines_strut((0.6, 0.4, 0), (0.24, 0.1, 0.47), 0.02, steel, "lamp_arm")]
    for x in (-0.45, -0.2, 0.25):  # pencils lying in the lip tray
        pencil = _cyl(0.012, 0.18, _m("wood"), (x, -0.48, 0.012 - 0.09), verts=6, name="pencil")
        pencil.rotation_euler = (0, math.pi / 2, 0)
        top.append(pencil)
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.06, radius2=0.02, depth=0.09, location=(0.22, 0.08, 0.44), rotation=(0.1, 0.4, 0))
    shade = bpy.context.active_object
    shade.name = "lamp_shade"
    shade.data.materials.append(_m("hardhat"))
    top.append(shade)
    body += _power_lines_place(top, m_board)
    glow += _power_lines_place([_ball(0.025, _m("window_lit", emission=3.0), (0.203, 0.085, 0.40), "bulb", segments=8, rings=5)], m_board)
    screen_c = m_board @ Vector((0, 0, 0.012))
    # the engineer in a hard hat at the board's right end, facing it
    ep = Vector((0.6, -0.86, 0.15))
    dome = _ball(0.145, _m("hardhat"), ep + Vector((0, 0, 0.905)), "hat")
    dome.scale = (1, 1, 0.7)
    body += [person(ep, "shirt_b", math.radians(253)), dome, _cyl(0.17, 0.02, _m("hardhat"), ep + Vector((0, 0, 0.875)), verts=14, name="brim")]
    # the surveyor on the hill's front slope, sighting along the line through a tripod instrument
    tc = mid - d * 0.9 - n * 0.72  # left of the middle pylon and forward, clear of the board in the front view
    feet = [Vector((tc.x + math.cos(a) * 0.4, tc.y + math.sin(a) * 0.4, 0)) for a in (0.9, 3.0, 5.1)]
    for f in feet:
        f.z = ground(f)
    apex = Vector((tc.x, tc.y, sum(f.z for f in feet) / 3 + 0.95))
    body += [_power_lines_strut(apex, f, 0.012, steel, "tripod", verts=5) for f in feet]
    body.append(shapes.beveled_box(0.13, 0.13, 0.13, 0.01, dark, "theodolite", apex - Vector((0, 0, 0.02))))
    scope = apex + Vector((0, 0, 0.13))
    body.append(_power_lines_strut(scope - d * 0.11, scope + d * 0.11, 0.03, steel, "scope", verts=8))
    glow.append(_power_lines_strut(scope + d * 0.11, scope + d * 0.125, 0.026, _m("holo", emission=2.5), "lens", verts=8))
    sp = tc - d * 0.28 - n * 0.1
    body.append(person((sp.x, sp.y, ground(sp)), "shirt_a", math.radians(65)))
    # a designer at a laptop on a small wooden desk, front right
    dp = Vector((1.25, -0.55, 0.15))
    body += [shapes.beveled_box(0.5, 0.04, 0.4, 0.01, _m("wood"), "desk_top", dp + Vector((0, 0, 0.46))),
             shapes.beveled_box(0.04, 0.46, 0.36, 0.0, _m("wood"), "desk_side", dp + Vector((-0.21, 0, 0))),
             shapes.beveled_box(0.04, 0.46, 0.36, 0.0, _m("wood"), "desk_side", dp + Vector((0.21, 0, 0)))]
    lb, lg = laptop(dp + Vector((0, 0, 0.5)), math.radians(90))
    body += lb
    glow += lg
    body.append(person((1.62, -0.55, 0.15), "shirt_c", math.radians(-90), 0.85))
    act0 = Vector((-0.4, 0.05, 0))
    act0.z = ground(act0)
    return {"acts": [(act0, scope), (shock + Vector((0.1, -0.25, -0.78)), shock), (Vector((-0.725, -1.76, 0.15)), bc + Vector((0, 0, 0.95)))],
            "body": body, "glow": glow,
            "screens": [("screen_ai_profile", screen_c, brz, (1.3, 0.8), tilt)],
            "paths": {"span": span}}


def _calc_generator_disc(r, depth, mat, at, verts, name):
    """A flat disc standing upright and facing -y, centred at `at`."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=at, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    return o


def _calc_generator_volume(w, h, d, at, turn=0.0):
    """A bound calculation volume lying flat: a thick paper-covered book with an accent label
    on top and a glowing spine band along its front edge. Returns (body, glow)."""
    c, s = math.cos(turn), math.sin(turn)
    def put(o, dx, dy, dz):
        o.location = (at[0] + dx * c - dy * s, at[1] + dx * s + dy * c, at[2] + dz)
        o.rotation_euler = (0, 0, turn)
        return o
    book = put(shapes.beveled_box(w, h, d, 0.01, _m("paper"), "volume"), 0, 0, 0)
    label = put(shapes.beveled_box(w * 0.5, 0.006, d * 0.25, 0.0, _m("acc_gen", emission=1.0), "label"), 0, 0.03, h)
    spine = put(shapes.beveled_box(w * 1.02, h * 1.1, 0.025, 0.0, _m("acc_gen", emission=2.0), "spine"), 0, -d / 2, -h * 0.05)
    return [book], [label, spine]


def calc_generator():
    """The calculation generator: raw sheets poke out of a funnel on top of a
    slab-grey machine, a bound volume drops out of a glowing slot in its right
    face under a hot-knobbed lever. Front-left, the old way: a tottering pile of
    binders (four hours by hand); front-right, the project's sign: a big clock
    on a post reading two o'clock. An engineer carries a finished volume
    away from the slot; a colleague waves beside the pile."""
    body, glow = plinth(2.2, "acc_gen")
    slab, steel, dark, paper = _m("slab"), _m("steel"), _m("dark_steel"), _m("paper")
    # the machine: a base, a slab body, a dark front panel holding the screen and gauges, an accent band on top
    body += [shapes.beveled_box(2.2, 0.15, 1.2, 0.04, dark, "base", (0, 0, 0.15)),
             shapes.beveled_box(1.2, 0.9, 0.9, 0.08, slab, "body", (0, 0, 0.3)),
             shapes.beveled_box(1.0, 0.7, 0.02, 0.0, dark, "panel", (0, -0.455, 0.4))]
    glow += [shapes.beveled_box(0.7, 0.34, 0.01, 0.0, _m("holo", emission=3.0), "window", (0, -0.47, 0.47)),
             shapes.beveled_box(1.2, 0.12, 0.03, 0.0, _m("acc_gen", emission=1.5), "band", (0, -0.455, 1.08))]
    for k in range(3):
        glow.append(_calc_generator_disc(0.07, 0.02, _m("bar_ok" if k != 1 else "bar_mid", emission=3.0), (-0.35 + k * 0.35, -0.475, 0.96), 10, "gauge"))
    # the funnel on top, stuffed with raw sheets poking out of its mouth
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.14, radius2=0.38, depth=0.45, location=(-0.35, 0, 1.2 + 0.225))
    funnel = bpy.context.active_object
    funnel.name = "funnel"
    funnel.data.materials.append(steel)
    body.append(funnel)
    for k in range(10):
        sheet = shapes.beveled_box(0.3, 0.4, 0.01, 0.0, paper, "sheet", (-0.35 + 0.03 * math.sin(k * 3.1), -0.135 + k * 0.03, 1.36 + 0.04 * abs(math.sin(k * 2.9))))
        sheet.rotation_euler = (0.12 * math.cos(k * 1.7), 0, 0.2 * math.sin(k * 2.3) * (-1 if k % 2 else 1))
        body.append(sheet)
    # the output: a glowing slot in the right face, the bound volume dropped out below it, a lever with a hot knob
    glow.append(shapes.beveled_box(0.02, 0.08, 0.5, 0.0, _m("holo", emission=3.0), "slot", (0.605, 0, 0.62)))
    vb, vg = _calc_generator_volume(0.5, 0.12, 0.4, (0.82, 0, 0.3), math.radians(20))  # spine turned to the camera
    body += vb
    glow += vg
    page = shapes.beveled_box(0.4, 0.01, 0.3, 0.0, paper, "page", (0.72, 0, 0.64))  # a page half out of the slot
    page.rotation_euler = (0, math.radians(20), 0)  # tilted down towards the volume
    body.append(page)
    tilt = math.radians(30)  # the lever at the front-right corner, leaning outward, a hot knob on top
    px, py, pz = 0.62, -0.3, 0.95
    body.append(_cyl(0.05, 0.06, dark, (0.58, py, pz), verts=8, name="pivot"))
    body[-1].rotation_euler = (0, math.pi / 2, 0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.035, depth=0.5, rotation=(0, tilt, 0),
                                        location=(px + 0.25 * math.sin(tilt), py, pz + 0.25 * math.cos(tilt)))
    lever = bpy.context.active_object
    lever.name = "lever"
    lever.data.materials.append(steel)
    body.append(lever)
    glow.append(_ball(0.08, _m("bar_hot", emission=2.0), (px + 0.5 * math.sin(tilt), py, pz + 0.5 * math.cos(tilt)), "knob", segments=8, rings=5))
    # the old way, front-left: a tottering pile of binders, twisting more towards the top
    for k in range(11):
        b = shapes.beveled_box(0.36, 0.1, 0.46, 0.01, _m("binder" if k % 2 else "strata_b"), "binder", (-1.3, -0.6, 0.15 + k * 0.1))
        b.rotation_euler = (0.02 * k / 10, 0, 0.3 * k / 10 * (1 if k % 2 else -1))
        body.append(b)
    # the sign, right of the machine (far enough back that it does not hide the slot and lever from the
    # front-right): a big clock on a post reading two o'clock
    cx, cy, cz = 1.6, 0.2, 1.65
    body += [_cyl(0.03, 1.1, steel, (cx, cy, 0.15), verts=8, name="clock_post"),
             _calc_generator_disc(0.45, 0.03, _m("concrete"), (cx, cy, cz), 32, "clock_face")]
    bpy.ops.mesh.primitive_torus_add(major_radius=0.45, minor_radius=0.03, major_segments=32, minor_segments=6,
                                     location=(cx, cy, cz), rotation=(math.pi / 2, 0, 0))
    rim = bpy.context.active_object
    rim.name = "clock_rim"
    rim.data.materials.append(_m("acc_gen", emission=3.0))
    glow.append(rim)
    for k in range(12):
        a = k * math.pi / 6
        body.append(_calc_generator_disc(0.015, 0.02, dark, (cx + 0.38 * math.sin(a), cy - 0.02, cz + 0.38 * math.cos(a)), 6, "tick"))
    for name, length, angle in (("hand_hour", 0.2, math.radians(60)), ("hand_min", 0.32, 0.0)):
        hand = shapes.beveled_box(0.06, length, 0.02, 0.0, _m("acc_gen", emission=4.0), name, (cx, cy - 0.035, cz))
        hand.rotation_euler = (0, angle, 0)  # positive = clockwise as seen from the front
        glow.append(hand)
    # the people: an engineer facing the slot with a fresh volume in the hands, a colleague waving beside the pile
    turn = math.radians(-120)
    body.append(person((1.3, -0.4, 0.15), "shirt_c", turn))
    hb, hg = _calc_generator_volume(0.28, 0.05, 0.2, (1.3 + 0.19 * math.sin(turn), -0.4 - 0.19 * math.cos(turn), 0.42), turn)
    body += hb
    glow += hg
    body.append(person((-1.6, -0.95, 0.15), "shirt_b", 0.3, pose="wave"))  # in front of the pile, clear of the pot
    papers = [Vector(p) for p in ((-0.35, 0, 1.9), (-0.35, 0, 1.45), (0.1, 0, 0.9), (0.62, 0, 0.62), (0.95, 0, 0.45))]
    return {"acts": [(Vector((-0.5, -1.1, 0.15)), Vector((-0.35, 0.0, 1.5))),
                     (Vector((-0.85, -1.2, 0.15)), Vector((-1.3, -0.6, 0.8))),
                     (Vector((1.15, -0.95, 0.15)), Vector((1.6, 0.2, 1.65)))],
            "body": body, "glow": glow, "paths": {"papers": papers}}


_RA_RZ = math.radians(-30)  # the lab set is turned so the bench runs diagonally, its right end forward


def _research_assistant_w(x, y, z=0.0):
    """A point of the lab set (built with the bench along x) turned into place."""
    c, s = math.cos(_RA_RZ), math.sin(_RA_RZ)
    return Vector((x * c - y * s, x * s + y * c, z))


def _research_assistant_box(w, h, d, bevel, mat, name, at):
    """A beveled box of the lab set, placed and turned with it."""
    o = shapes.beveled_box(w, h, d, bevel, mat, name, _research_assistant_w(*at))
    o.rotation_euler = (0, 0, _RA_RZ)
    return o


def _research_assistant_cone(r1, r2, h, mat, at, verts=12, name="cone"):
    """A truncated cone standing on its base (r1 at the bottom, r2 at the top)."""
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=(at[0], at[1], at[2] + h / 2))
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    return o


def research_assistant():
    """A chemistry lab on the diagonal: a bench on legs with a low shelf, big
    glassware brewing at its back-left end, a hexagon molecule hologram over a
    projector at its front-right end, a scientist on a stool turned to the
    viewer, and a low bookcase of sources in the back-left corner."""
    W, B = _research_assistant_w, _research_assistant_box
    body, glow = plinth(1.8, "acc_lab")
    body.append(B(1.7, 0.06, 0.65, 0.02, _m("slab"), "benchtop", (0, 0.15, 0.85)))
    for x in (-0.8, 0.8):
        for y in (-0.1, 0.4):
            body.append(B(0.05, 0.7, 0.05, 0.0, _m("steel"), "leg", (x, y, 0.15)))
    body += [B(1.6, 0.04, 0.5, 0.0, _m("slab"), "shelf", (0, 0.15, 0.35)),
             B(0.3, 0.22, 0.3, 0.02, _m("binder"), "box", (-0.45, 0.15, 0.39)),
             B(0.26, 0.18, 0.26, 0.02, _m("shirt_a"), "box", (0.2, 0.2, 0.39))]
    # the glassware at the left end of the bench: an Erlenmeyer, a round flask, a rack of three tubes
    glow.append(_research_assistant_cone(0.16, 0.12, 0.13, _m("acc_lab", emission=3.0), W(-0.6, 0.05, 0.91), name="liquid"))  # the lit bottom
    body.append(_research_assistant_cone(0.12, 0.06, 0.19, _m("glass_dark"), W(-0.6, 0.05, 1.04), name="erlenmeyer"))
    body += [_cyl(0.08, 0.03, _m("dark_steel"), W(-0.3, 0.0, 0.91), verts=12, name="flask_ring"),
             _ball(0.12, _m("glass_dark"), W(-0.3, 0.0, 1.05), "flask"),
             _cyl(0.04, 0.12, _m("glass_dark"), W(-0.3, 0.0, 1.17), verts=10, name="flask_neck")]
    brew = _ball(0.14, _m("bar_mid", emission=3.0), W(-0.3, 0.0, 1.03), "brew")  # a lit band showing round the glass
    brew.scale = (1.0, 1.0, 0.55)
    glow.append(brew)
    body += [B(0.34, 0.06, 0.12, 0.0, _m("steel"), "rack", (-0.5, 0.32, 0.91)),
             B(0.34, 0.025, 0.02, 0.0, _m("steel"), "rack_rail", (-0.5, 0.38, 1.1))]
    for x, c in ((-0.6, "holo"), (-0.5, "bar_ok"), (-0.4, "bar_hot")):
        glow.append(_cyl(0.045, 0.3, _m(c, emission=2.5), W(x, 0.32, 0.93), verts=10, name="tube"))
    lb, lg = laptop(W(0.4, 0.32, 0.91), _RA_RZ, "bar_ok")
    body += lb
    glow += lg
    # the hologram: a hexagon ring with two side atoms, tilted so it reads as a ring, over its projector
    hub = Vector((0.55, -0.25, 2.0))
    body.append(_cyl(0.25, 0.02, _m("dark_steel"), (hub.x, hub.y, 0.91), verts=24, name="projector"))  # a wider base rim
    glow.append(_cyl(0.2, 0.02, _m("holo", emission=2.0), (hub.x, hub.y, 0.93), verts=24, name="projector_disc"))
    s, tilt = 1.0, math.radians(50)
    ring = [Vector((math.cos(a) * 0.45 * s, math.sin(a) * 0.45 * s * math.cos(tilt), math.sin(a) * 0.45 * s * math.sin(tilt)))
            for a in (math.radians(90 + 60 * k) for k in range(6))]
    parts = [shapes.rope(ring + ring[:1], 0.035 * s, _m("holo", emission=2.0), name="bond")]
    parts += [_ball(0.14 * s, _m("acc_lab", emission=3.0), p, "atom") for p in ring]
    for k in (0, 3):  # the side atoms hang off the ring's top and bottom
        q = ring[k] * (0.67 / 0.45)
        parts += [shapes.rope([ring[k], q], 0.035 * s, _m("holo", emission=2.0), name="bond"),
                  _ball(0.18 * s, _m("bar_hot", emission=3.0), q, "atom")]
    molecule = shapes._join(parts, hub, "molecule")
    stool = W(0.55, -0.42)
    body += [_cyl(0.13, 0.03, _m("dark_steel"), (stool.x, stool.y, 0.45), verts=12, name="stool_seat"),
             _cyl(0.035, 0.3, _m("steel"), (stool.x, stool.y, 0.15), verts=8, name="stool_leg")]
    body.append(person((stool.x, stool.y, 0.12), "paper", math.radians(-30), pose="sit"))  # the scientist, turned to us
    # a low bookcase of sources in the back-left corner, a couple of books lit by what was found in them
    bx, by = -0.85, 0.72
    body.append(B(0.9, 1.1, 0.05, 0.01, _m("strata_b"), "bookcase", (bx, by + 0.115, 0.15)))
    for dx in (-0.43, 0.43):
        body.append(B(0.04, 1.1, 0.28, 0.03, _m("strata_b"), "bookcase_side", (bx + dx, by, 0.15)))
    body.append(B(0.9, 0.03, 0.28, 0.0, _m("strata_b"), "bookcase_top", (bx, by, 1.22)))
    glow.append(B(0.08, 0.24, 0.2, 0.0, _m("acc_lab", emission=2.5), "book", (bx + 0.37, by, 1.25)))  # a lit one on top, its side to the side camera
    for row in range(3):
        z = 0.25 + row * 0.33
        body.append(B(0.86, 0.03, 0.26, 0.0, _m("strata_b"), "shelf", (bx, by, z - 0.03)))
        x, lit_left = bx - 0.41, 2
        for n in range(10):
            w = 0.07 + 0.03 * ((n * 7 + row * 3) % 3)
            h = 0.2 + 0.04 * ((n * 5 + row) % 3)
            if x + w > bx + 0.41:
                break
            lit = (n + row) % 4 == 1 and lit_left > 0
            lit_left -= lit
            book = B(w * 0.9, h, 0.2, 0.0, _m("acc_lab", emission=2.5) if lit else _m(("binder", "shirt_a", "shirt_c", "shirt_d")[(n + row) % 4]),
                     "book", (x + w / 2, by - 0.02, z))
            (glow if lit else body).append(book)
            x += w
    return {"acts": [(W(-0.6, -0.68, 0.15), W(-0.6, 0.05, 1.05)), (W(-0.03, 0.3, 0.91), W(bx, by, 1.0)), (Vector((1.25, -0.85, 1.4)), hub)],
            "body": body, "glow": glow, "spins": [("spin_z_0.2", molecule, hub)]}


def _meeting_notes_tilted(parts, pivot, tilt, yaw=0.0):
    """Lean a few boxes (built upright around `pivot`) back by `tilt` about x, then turn them by `yaw`."""
    m = Matrix.Translation(pivot) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Translation(-Vector(pivot))
    for o in parts:
        o.matrix_world = m @ Matrix.Translation(o.location)
    return parts


def _meeting_notes_sheet(at, tilt, w=0.22, h=0.3, yaw=0.0):
    """A summary sheet with two lines on it, leaning back; returns (body, glow)."""
    paper, ok = _m("paper"), _m("bar_ok", emission=3.0)
    sheet = shapes.beveled_box(w, h, 0.01, 0.0, paper, "sheet", (at[0], at[1], at[2]))
    lines = [shapes.beveled_box(0.64 * w, 0.05 * h, 0.008, 0.0, ok, "line", (at[0] - 0.09 * w, at[1] - 0.006, at[2] + 0.67 * h)),
             shapes.beveled_box(0.45 * w, 0.05 * h, 0.008, 0.0, ok, "line", (at[0] - 0.18 * w, at[1] - 0.006, at[2] + 0.47 * h))]
    _meeting_notes_tilted([sheet] + lines, at, tilt, yaw)
    return [sheet], lines


def _meeting_notes_arms(at, turn, shirt, s):
    """Forearms from the hips up to two hands resting on the table edge, for a
    seated figure (the shared sit pose keeps the sleeves down by the seat)."""
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(turn, 4, "Z")
    parts = []
    for sx in (-1, 1):
        elbow = Vector((sx * 0.165, -0.04, 0.4)) * s
        hand = Vector((sx * 0.13, -0.2, 0.62)) * s
        d = hand - elbow
        arm = _ball(0.042 * s, _m(shirt), (0, 0, 0), "forearm", segments=8, rings=5)
        arm.matrix_world = m @ Matrix.Translation((elbow + hand) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() \
            @ Matrix.Diagonal((1, 1, d.length / (2 * 0.042 * s), 1))
        palm = _ball(0.04 * s, _m("skin"), (0, 0, 0), "hand", segments=8, rings=5)
        palm.matrix_world = m @ Matrix.Translation(hand)
        parts += [arm, palm]
    return parts


def meeting_notes():
    """A round meeting table: four colleagues and the note-taker robot in the
    chairs (one chair free for the fox), a speakerphone puck in the middle
    sending summary sheets up to the screen where the transcript scrolls."""
    body, glow = plinth(1.9, "acc_meet")
    C = Vector((0, 0.15, 0))  # the table's centre
    steel, dark, paper = _m("steel"), _m("dark_steel"), _m("paper")
    # the table: a slab on a rim, one leg on a foot disc; the top is at z 0.86
    body += [_cyl(0.35, 0.03, dark, C + Vector((0, 0, 0.15)), verts=24, name="foot"),
             _cyl(0.1, 0.62, dark, C + Vector((0, 0, 0.15)), verts=12, name="leg"),
             _cyl(0.75, 0.03, dark, C + Vector((0, 0, 0.77)), verts=32, name="rim"),
             _cyl(0.75, 0.06, _m("slab"), C + Vector((0, 0, 0.8)), verts=32, name="top")]
    top = 0.86
    seat = 0.15 + 0.48  # a chair's seat height on the plinth
    angles = [2 * math.pi * k / 6 for k in range(6)]  # 0 right, 1-2 back (robot, fox), 3 left, 4-5 front
    for a in angles:  # chair()'s origin is the seat's bottom, 0.42 above its feet
        body.append(chair(C + Vector((math.cos(a) * 0.95, math.sin(a) * 0.95, 0.15 + 0.42)), a - math.pi / 2))
    for k, shirt in zip((0, 3, 4, 5), ("shirt_a", "shirt_b", "shirt_c", "shirt_d")):
        a = angles[k]
        at = C + Vector((math.cos(a) * 0.88, math.sin(a) * 0.88, seat - 0.36 * 0.9))
        body.append(person(at, shirt, a - math.pi / 2, 0.9, pose="sit"))
        body += _meeting_notes_arms(at, a - math.pi / 2, shirt, 0.9)
        lap_at = C + Vector((math.cos(a) * 0.52, math.sin(a) * 0.52, top))
        lb, lg = laptop(lap_at, a + math.pi / 2, "bar_mid")
        # the lid leans back another 18 degrees about its hinge so the screen catches the camera; then x1.2
        hinge = Matrix.Translation(lap_at) @ Matrix.Rotation(a + math.pi / 2, 4, "Z") @ Matrix.Translation((0, 0.1, 0.02))
        lean = hinge @ Matrix.Rotation(math.radians(-18), 4, "X") @ hinge.inverted()
        grow = Matrix.Translation(lap_at) @ Matrix.Diagonal((1.2, 1.2, 1.2, 1)) @ Matrix.Translation(-lap_at)
        for o in lb + lg:
            o.matrix_world = grow @ (lean @ o.matrix_world if o is not lb[0] else o.matrix_world)
        body += lb
        glow += lg
        body.append(_cyl(0.035, 0.07, paper, C + Vector((math.cos(a + 0.4) * 0.58, math.sin(a + 0.4) * 0.58, top)), verts=10, name="cup"))
    # the note-taker joins every meeting: the robot sits in a chair of its own, its pad on the table
    a = angles[1]
    rp = C + Vector((math.cos(a) * 0.95, math.sin(a) * 0.95, seat))
    rb, rg = robot(rp, 0.65, "bar_ok")
    bpy.context.view_layer.update()
    spin = Matrix.Translation(rp) @ Matrix.Rotation(a - math.pi / 2, 4, "Z") @ Matrix.Translation(-rp)
    for o in rb + rg:
        o.matrix_world = spin @ o.matrix_world
    body += rb
    glow += rg
    pad_at = C + Vector((math.cos(a) * 0.52, math.sin(a) * 0.52, top))
    pad = [shapes.beveled_box(0.3, 0.008, 0.22, 0.0, paper, "pad", pad_at)]
    strips = [shapes.beveled_box(0.2, 0.004, 0.015, 0.0, _m("bar_ok", emission=3.0), "strip", pad_at + Vector((0, dy, 0.008)))
              for dy in (-0.06, 0.0, 0.06)]
    for o in pad + strips:
        o.rotation_euler = (0, 0, a + math.pi / 2)
    body += pad
    glow += strips
    # the speakerphone puck in the middle: a lit ring on top, a holo ring on the table around it
    body.append(_cyl(0.14, 0.05, dark, C + Vector((0, 0, top)), verts=20, name="puck"))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.11, minor_radius=0.012, major_segments=20, minor_segments=5, location=C + Vector((0, 0, top + 0.05)))
    ring = bpy.context.active_object
    ring.data.materials.append(_m("bar_ok", emission=3.0))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.008, major_segments=24, minor_segments=4, location=C + Vector((0, 0, top + 0.008)))
    halo = bpy.context.active_object
    halo.data.materials.append(_m("holo", emission=2.0))
    glow += [ring, halo]
    # the output: summary sheets rising from the puck towards the screen
    for at, w, h in (((-0.05, 0.3, 0.98), 0.12, 0.16), ((-0.15, 0.55, 1.15), 0.18, 0.24), ((-0.2, 0.85, 1.33), 0.22, 0.3)):
        sb, sg = _meeting_notes_sheet(at, math.radians(-20), w, h, math.radians(15))
        body += sb
        glow += sg
    # the screen on a post, leaning back 6 degrees; the transcript scrolls on its face
    sy, tilt = 1.4, math.radians(-6)
    pivot = Vector((0, sy, 0.52))  # the bezel's bottom; the face sits 0.13 inside it
    body += [shapes.beveled_box(0.6, 0.03, 0.25, 0.0, dark, "screen_foot", (0, sy, 0.15)),
             shapes.beveled_box(0.08, 0.37, 0.08, 0.0, dark, "screen_post", (0, sy, 0.15))]
    bezel = shapes.beveled_box(1.46, 0.96, 0.03, 0.01, _m("slab"), "bezel", pivot)
    face = shapes.beveled_box(1.2, 0.7, 0.012, 0.0, _m("screen"), "face", (0, sy - 0.02, 0.65))
    rec = shapes.beveled_box(0.14, 0.06, 0.012, 0.005, _m("bar_hot", emission=3.0), "rec", (0.46, sy - 0.032, 1.24))
    _meeting_notes_tilted([bezel, face, rec], pivot, tilt)
    body += [bezel, face]
    glow.append(rec)
    screen_at = pivot + Matrix.Rotation(tilt, 3, "X") @ Vector((0, -0.028, 0.48))
    fox_chair = C + Vector((math.cos(angles[2]) * 0.9, math.sin(angles[2]) * 0.9, seat - 0.22))
    return {"acts": [(fox_chair, C + Vector((0, 0, 0.9))), (Vector((-1.1, 1.12, 0.15)), screen_at), (Vector((1.08, 0.88, 0.15)), rp + Vector((0, 0, 0.55)))],
            "body": body, "glow": glow, "screens": [("screen_ai_transcript", screen_at, 0.0, (1.2, 0.7), math.pi / 2 + tilt)]}


def _company_bot_bubble(w, h, at, swatch, tail_side):
    """A chat bubble with a diamond tail at its lower corner on `tail_side` (-1 left, +1 right)."""
    mat = _m(swatch, emission=2.2)
    bubble = shapes.beveled_box(w, h, 0.06, 0.09, mat, "bubble", at)
    tail = shapes.beveled_box(0.08, 0.08, 0.05, 0.0, mat, "bubble_tail", (at[0] + tail_side * (w / 2 - 0.05), at[1], at[2] - 0.06))
    tail.rotation_euler = (0, math.radians(45), 0)
    return [bubble, tail]


def _company_bot_hardhat(at, turn=0.0, s=1.0):
    """A yellow hard hat on a person standing at `at` turned by `turn`: a dome set
    a little back over the hair (it covers a bun too) and a brim."""
    at, rot = Vector(at), Matrix.Rotation(turn, 3, "Z")
    dome = _ball(0.165 * s, _m("hardhat"), at + rot @ Vector((0, 0.035 * s, 0.93 * s)), "hardhat")
    dome.scale = (1.0, 1.0, 0.8)
    brim = _cyl(0.175 * s, 0.02 * s, _m("hardhat"), at + rot @ Vector((0, 0.01 * s, 0.875 * s)), verts=16, name="hardhat_brim")
    return [dome, brim]


def company_bot():
    """A helpdesk robot with a headset beside a big standing phone showing the
    chat; a voice message is being transcribed, employees use the bot on their
    phones and one waits on the bench."""
    body, glow = plinth(1.8, "acc_bot")
    body[1].data.materials[0] = _m("cells")  # a dark blue stage under the blue rim glow
    bot_at = Vector((-0.45, 0.1, 0.15))
    b, g = robot(bot_at, 1.25)
    body += b
    glow += g
    # the operator's headset: a band over the head to two ear cups, a mic boom towards the mouth
    head = bot_at + Vector((0, 0, 0.86 * 1.25))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.45, minor_radius=0.03, major_segments=28, minor_segments=6,
                                     location=head, rotation=(math.radians(70), 0, 0))
    band = bpy.context.active_object
    band.name = "headset"
    band.scale = (1.0, 0.84, 1.0)
    band.data.materials.append(_m("steel"))
    body.append(band)
    for sx in (-1, 1):
        body.append(_ball(0.07, _m("dark_steel"), head + Vector((sx * 0.45, 0, 0)), "ear_cup"))
    boom_from = head + Vector((0.47, -0.05, -0.03))  # from the right ear cup, round the cheek, to beside the mouth
    boom_to = bot_at + Vector((0.25, -0.52, 0.93))
    boom_dir = (boom_to - boom_from).normalized()
    boom_len = (boom_to - boom_from).length
    boom = _cyl(0.012, boom_len, _m("steel"), (0, 0, -boom_len / 2), verts=6, name="mic_boom")
    boom.rotation_euler = boom_dir.to_track_quat("Z", "Y").to_euler()
    boom.location = boom_from + boom_dir * (boom_len / 2)
    body.append(boom)
    glow.append(_ball(0.03, _m("bar_hot", emission=3.0), boom_to, "mic"))
    # the standing phone: a tall slab leaning back 8 degrees on a foot, an inset screen with a static chat on it
    tilt = math.radians(8)
    phone_at = Vector((0.55, -0.05, 0.21))
    body.append(shapes.beveled_box(0.5, 0.06, 0.3, 0.015, _m("dark_steel"), "phone_foot", (0.55, -0.05, 0.15)))
    phone_parts = [(shapes.beveled_box(0.7, 1.3, 0.08, 0.08, _m("dark_steel"), "phone", (0, 0, 0)), body),
                   (shapes.beveled_box(0.62, 1.18, 0.01, 0.0, _m("screen", emission=1.2), "phone_screen", (0, -0.04, 0.06)), glow)]
    for k, z in enumerate((1.0, 0.8, 0.6, 0.4)):
        side = 1 if k % 2 else -1
        mat = _m("acc_bot" if k % 2 else "bar_ok", emission=2.0)
        phone_parts.append((shapes.beveled_box(0.3, 0.12, 0.04, 0.05, mat, "chat_pill", (side * 0.12, -0.05, z)), glow))
        tail = shapes.beveled_box(0.06, 0.06, 0.03, 0.0, mat, "chat_tail", (side * 0.25, -0.05, z - 0.03))
        tail.rotation_euler = (0, math.radians(45), 0)
        phone_parts.append((tail, glow))
    rot = Matrix.Rotation(-tilt, 3, "X")
    for o, into in phone_parts:
        o.rotation_euler = Vector(o.rotation_euler) + Vector((-tilt, 0, 0))
        o.location = phone_at + rot @ Vector(o.location)
        into.append(o)
    screen_centre = phone_at + rot @ Vector((0, -0.05, 0.65))
    # the robot's answer and the phone's message, each with a tail towards its owner
    glow += _company_bot_bubble(0.5, 0.3, (-0.1, -0.25, 1.7), "bar_ok", -1)
    glow += _company_bot_bubble(0.45, 0.28, (0.9, -0.2, 1.5), "acc_bot", -1)
    # the voice note the orange employee sends the bot: a paper pill with a waveform of holo bars, its tail towards her phone
    wave_at = Vector((-1.1, -0.4, 1.5))
    glow.append(shapes.beveled_box(0.5, 0.22, 0.04, 0.08, _m("paper", emission=1.2), "voice", wave_at))
    wave_tail = shapes.beveled_box(0.06, 0.06, 0.03, 0.0, _m("paper", emission=1.2), "voice_tail", wave_at + Vector((0.21, 0, -0.045)))
    wave_tail.rotation_euler = (0, math.radians(45), 0)
    glow.append(wave_tail)
    for k, h in enumerate((0.06, 0.12, 0.2, 0.22, 0.16, 0.1, 0.06)):
        glow.append(shapes.beveled_box(0.03, h, 0.02, 0.0, _m("holo", emission=3.0), "wave_bar",
                                       wave_at + Vector((-0.18 + 0.06 * k, -0.03, 0.11 - h / 2))))
    chat = [Vector((0.55, -0.15, 1.2)), Vector((0.2, -0.35, 1.6)), Vector((-0.15, -0.45, 1.45)), Vector((-0.45, -0.35, 1.1))]
    # employees on the bot: a field worker in a hard hat, an office colleague, one waiting on the bench
    body.append(person((1.1, -0.9, 0.15), "shirt_d", math.radians(150), pose="phone"))
    body += _company_bot_hardhat((1.1, -0.9, 0.15), math.radians(150))
    body.append(person((-0.95, -0.45, 0.15), "shirt_b", math.radians(-150), pose="phone"))
    body.append(shapes.beveled_box(0.9, 0.06, 0.3, 0.02, _m("wood"), "bench_seat", (0.35, -1.35, 0.51)))  # right of the robot: its torso stays in view
    for x in (-0.03, 0.73):
        body.append(shapes.beveled_box(0.06, 0.36, 0.26, 0.0, _m("steel"), "bench_leg", (x, -1.35, 0.15)))
    body.append(person((0.5, -1.3, 0.15), "shirt_c", math.radians(214), pose="sit"))  # seat 0.51: facing the robot
    return {"acts": [(Vector((0.1, -0.6, 0.15)), Vector((-0.45, 0.1, 1.2))), (Vector((1.2, -0.35, 0.15)), Vector((0.55, -0.1, 0.9))),
                     (Vector((-0.4, -1.25, 0.15)), Vector((0.5, -1.3, 0.9)))], "body": body, "glow": glow, "paths": {"chat": chat},
            "screens": [("screen_ai_bot", screen_centre, 0.0, (0.62, 1.18), math.pi / 2 - tilt)]}


def _price_search_turned(parts, at, turn):
    """Turns a group of parts built around a local origin by `turn` about z
    and moves them to `at` (x, y); each keeps its own location in the group."""
    rot = Matrix.Rotation(turn, 3, "Z")
    for o in parts:
        o.rotation_euler = (o.rotation_euler.x, o.rotation_euler.y, turn)
        o.location = Vector((at[0], at[1], 0)) + rot @ Vector(o.location)
    return rot


def price_search():
    """Three online shops as kiosks across the back, a rack of the goods people
    buy (cable, breakers, boxes), the prices they return stacked in a sorted
    column over the buyer's desk, and the report on a monitor beside it."""
    body, glow = plinth(1.9, "acc_shop")
    body[2].location += Vector((-0.22, -0.16, 0))  # the back plant pot moves out of the middle kiosk
    body[3].location += Vector((-0.22, -0.16, 0))
    body[4].location += Vector((2.02, -0.34, 0))  # the front plant pot moves out from under the pallet
    body[5].location += Vector((2.02, -0.34, 0))
    # the shops: three kiosks in an arc along the back rim, each with its own awning and a lit shop window
    for (kx, ky), turn, awning in (((-1.35, 0.45), -35, "bar_mid"), ((-0.7, 1.05), 0, "acc_bot"), ((0.3, 1.15), 30, "shirt_c")):
        shade = shapes.beveled_box(0.52, 0.04, 0.22, 0.01, _m(awning), "awning", (0, -0.25, 0.72))
        shade.rotation_euler = (0.25, 0, 0)
        kiosk = [shapes.beveled_box(0.55, 0.75, 0.38, 0.02, _m("slab"), "kiosk", (0, 0, 0.15)), shade,
                 shapes.beveled_box(0.5, 0.04, 0.42, 0.01, _m("dark_steel"), "roof", (0, 0, 0.9))]
        pane = shapes.beveled_box(0.34, 0.3, 0.01, 0.0, _m("window_lit", emission=2.0), "shop_window", (0, -0.195, 0.42))
        _price_search_turned(kiosk + [pane], (kx, ky), math.radians(turn))
        body += kiosk
        glow.append(pane)
    # the rack of what gets bought: cable spools, breakers, boxes of two sizes
    rack = []
    for dx in (-0.3, 0.3):
        for dy in (-0.18, 0.18):
            rack.append(shapes.beveled_box(0.04, 1.4, 0.04, 0.0, _m("dark_steel"), "upright", (dx, dy, 0.15)))
    for z in (0.42, 0.82, 1.22):
        rack.append(shapes.beveled_box(0.64, 0.05, 0.4, 0.0, _m("steel"), "board", (0, 0, z)))
    for sx in (-0.15, 0.15):  # spools on the bottom shelf: a copper core between two flanges
        rack.append(_cyl(0.16, 0.02, _m("dark_steel"), (sx, 0, 0.47), verts=18, name="flange"))
        rack.append(_cyl(0.14, 0.12, _m("copper"), (sx, 0, 0.49), verts=18, name="spool"))
        rack.append(_cyl(0.16, 0.02, _m("dark_steel"), (sx, 0, 0.61), verts=18, name="flange"))
    rack.append(shapes.beveled_box(0.3, 0.3, 0.3, 0.02, _m("strata_b"), "box", (-0.14, 0.02, 0.87)))
    rack.append(shapes.beveled_box(0.2, 0.2, 0.2, 0.02, _m("strata_a"), "box", (0.16, 0.0, 0.87)))
    for bx in (-0.16, -0.02):  # breakers on the top shelf, a red toggle on each
        rack.append(shapes.beveled_box(0.1, 0.16, 0.08, 0.01, _m("concrete"), "breaker", (bx, 0, 1.27)))
        rack.append(shapes.beveled_box(0.03, 0.03, 0.03, 0.0, _m("bar_hot"), "toggle", (bx, -0.055, 1.34)))
    _price_search_turned(rack, (-0.6, -0.05), math.radians(35))
    body += rack
    # the buyer's desk: the found prices hang on a post as a column sorted cheapest first; the report lies beside it
    body.append(shapes.beveled_box(0.6, 0.04, 0.45, 0.01, _m("wood"), "desk", (0.45, -0.05, 0.49)))
    for lx in (-0.26, 0.26):
        body.append(shapes.beveled_box(0.04, 0.34, 0.4, 0.0, _m("dark_steel"), "desk_leg", (0.45 + lx, -0.05, 0.15)))
    body.append(shapes.beveled_box(0.26, 0.04, 0.2, 0.005, _m("paper"), "report", (0.6, -0.1, 0.53)))
    sheet = shapes.beveled_box(0.26, 0.005, 0.2, 0.0, _m("paper"), "sheet", (0.6, -0.109, 0.612))  # the top page lifted
    sheet.rotation_euler = (math.radians(25), 0, 0)
    body.append(sheet)
    body.append(shapes.beveled_box(0.03, 0.75, 0.03, 0.0, _m("steel"), "post", (0.4, 0.05, 0.5)))
    for z, w, sw in ((1.15, 0.16, "bar_ok"), (0.95, 0.22, "bar_mid"), (0.75, 0.28, "bar_mid"), (0.55, 0.34, "bar_hot")):
        glow.append(shapes.beveled_box(w, 0.07, 0.04, 0.01, _m(sw, emission=2.5), "tag", (0.4, 0.01, z)))
    # the monitor with the report, on a foot and a neck, turned towards the visitor
    turn = math.radians(-35)
    monitor = [_cyl(0.18, 0.03, _m("dark_steel"), (0, 0, 0.15), verts=24, name="foot"),
               shapes.beveled_box(0.06, 0.3, 0.06, 0.0, _m("dark_steel"), "neck", (0, 0, 0.18)),
               shapes.beveled_box(0.9, 0.62, 0.06, 0.02, _m("dark_steel"), "sheet_frame", (0, 0, 0.48)),
               shapes.beveled_box(0.94, 0.66, 0.02, 0.0, _m("concrete"), "bezel", (0, -0.04, 0.46))]
    panel = shapes.beveled_box(0.84, 0.56, 0.01, 0.0, _m("screen", emission=0.5), "sheet_panel", (0, -0.055, 0.51))
    rot = _price_search_turned(monitor + [panel], (1.15, 0.2), turn)
    body += monitor
    glow.append(panel)
    screen_at = Vector((1.15, 0.2, 0)) + rot @ Vector((0, -0.065, 0.79))
    # the pallet of delivered goods, the top box opened
    body.append(shapes.beveled_box(0.7, 0.1, 0.7, 0.0, _m("wood"), "pallet", (-1.0, -1.05, 0.15)))
    for k, (dx, dy, dz) in enumerate(((-0.17, -0.17, 0), (0.17, -0.17, 0), (-0.17, 0.17, 0), (0.17, 0.17, 0), (0, 0, 0.3))):
        body.append(shapes.beveled_box(0.3, 0.3, 0.3, 0.02, _m("strata_a" if k % 2 else "strata_b"), "box", (-1.0 + dx, -1.05 + dy, 0.25 + dz)))
    for side in (-1, 1):
        flap = shapes.beveled_box(0.3, 0.02, 0.15, 0.0, _m("strata_a"), "lid", (-1.0, -1.05 + side * (0.15 - 0.0375), 0.85 + 0.065))
        flap.rotation_euler = (side * math.radians(-60), 0, 0)
        body.append(flap)
    # the buyer with the list in the left hand
    bt = math.radians(135)
    body.append(person((0.75, -0.55, 0.15), "shirt_a", bt))
    note = shapes.beveled_box(0.1, 0.14, 0.005, 0.0, _m("paper"), "list", (-0.19, -0.08, 0.32))
    note.rotation_euler = (-0.45, 0, 0)
    _price_search_turned([note], (0.75, -0.55), bt)
    note.location.z += 0.15
    body.append(note)
    scan = [Vector((-0.7, 0.85, 0.57)), Vector((-0.2, 0.5, 1.6)), Vector((0.4, 0.0, 1.27))]
    return {"acts": [(Vector((-1.25, -0.3, 0.15)), Vector((-1.46, 0.29, 0.57))), (Vector((0.25, -0.55, 0.15)), Vector((0.4, 0.0, 0.85))), (Vector((1.25, -0.5, 0.15)), screen_at)],
            "body": body, "glow": glow, "screens": [("screen_ai_sheet", screen_at, turn, (0.82, 0.54))], "paths": {"scan": scan}}


def _erp_agents_robot(at, scale, turn, face):
    """A robot built at the origin, turned by `turn` about z and moved to `at`;
    returns (body, glow, right-hand world position) so a tool can go in its hand."""
    body, glow = robot((0, 0, 0), scale, face=face, accent="acc_erp")
    rot = Matrix.Rotation(turn, 3, "Z")
    at = Vector(at)
    for o in body + glow:
        o.rotation_euler = (o.rotation_euler.x, o.rotation_euler.y, o.rotation_euler.z + turn)
        o.location = at + rot @ Vector(o.location)
    return body, glow, at + rot @ Vector((0.33 * scale, -0.12 * scale, 0.37 * scale))


def _erp_agents_tray(at):
    """An open in-tray with a few sheets in it."""
    x, y, z = at
    b = _m("binder")
    parts = [shapes.beveled_box(0.3, 0.01, 0.24, 0.0, b, "tray", (x, y, z)),
             shapes.beveled_box(0.3, 0.05, 0.01, 0.0, b, "tray", (x, y - 0.115, z)),
             shapes.beveled_box(0.3, 0.05, 0.01, 0.0, b, "tray", (x, y + 0.115, z)),
             shapes.beveled_box(0.01, 0.05, 0.24, 0.0, b, "tray", (x - 0.145, y, z)),
             shapes.beveled_box(0.01, 0.05, 0.24, 0.0, b, "tray", (x + 0.145, y, z))]
    for k in range(3):
        parts.append(shapes.beveled_box(0.26, 0.008, 0.2, 0.0, _m("paper"), "tray_paper", (x, y, z + 0.01 + 0.009 * k)))
    return parts


def erp_agents():
    """Three agent robots at a document conveyor: one scans a sheet with a
    magnifier, one stamps it, one prints the result; a desk with the ERP
    monitor behind them, a filing cabinet, in-trays and a server rack."""
    body, glow = plinth(1.9, "acc_erp")
    steel, dark = _m("steel"), _m("dark_steel")
    # the conveyor: a steel frame with a dark belt on top and rollers along it
    body.append(shapes.beveled_box(1.85, 0.12, 0.4, 0.0, steel, "belt", (0, -0.2, 0.15)))
    body.append(shapes.beveled_box(1.85, 0.01, 0.3, 0.0, dark, "belt_top", (0, -0.2, 0.27)))
    for x, r, mat in [(-0.625 + 0.25 * k, 0.05, dark) for k in range(6)] + [(-0.98, 0.07, steel), (0.98, 0.07, steel)]:
        roller = _cyl(r, 0.42, mat, (x, -0.2, 0.0), verts=8 if r < 0.06 else 12, name="roller")
        roller.rotation_euler = (math.pi / 2, 0, 0)
        roller.location.z = 0.21
        body.append(roller)
    # three sheets on the belt: scanned, checked, flagged
    for x, strip in ((-0.75, None), (0.0, "bar_ok"), (0.75, "bar_hot")):
        body.append(shapes.beveled_box(0.2, 0.01, 0.26, 0.0, _m("paper"), "sheet", (x, -0.2, 0.28)))
        if strip == "bar_ok":  # a round stamp mark
            glow.append(_cyl(0.045, 0.004, _m(strip, emission=2.0), (x, -0.2, 0.29), verts=12, name="stamp_mark"))
        elif strip:
            glow.append(shapes.beveled_box(0.14, 0.006, 0.03, 0.0, _m(strip, emission=2.0), "sheet_strip", (x, -0.2, 0.29)))
    docs = [Vector((x, -0.2, 0.33)) for x in (-1.1, -0.75, 0.0, 0.75, 1.1)]
    # the robots behind the belt, the outer two turned towards the middle one
    hands = []
    for x, s, turn, face in ((-0.75, 0.6, math.radians(20), "holo"), (0.0, 0.7, 0.0, "bar_ok"), (0.75, 0.6, math.radians(-20), "holo")):
        b, g, hand = _erp_agents_robot((x, 0.25, 0.15), s, turn, face)
        body += b
        glow += g
        hands.append(hand)
    # left: a magnifier held over its sheet
    ring_at = Vector((-0.62, -0.08, 0.42))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.08, minor_radius=0.012, major_segments=12, minor_segments=4, location=ring_at)
    ring = bpy.context.active_object
    ring.name = "magnifier"
    ring.data.materials.append(steel)
    body.append(ring)
    glow.append(_ball(0.06, _m("holo", emission=3.0), ring_at, "lens", segments=8, rings=5))
    to_hand = (hands[0] - ring_at).normalized()
    body.append(shapes.rope([ring_at + to_hand * 0.08, hands[0]], 0.012, steel, "magnifier_handle"))
    # middle: a stamp in its hand
    h = hands[1]
    lean = Matrix.Rotation(math.radians(25), 3, "X")  # leaning over the sheet
    stamp = _cyl(0.05, 0.14, _m("concrete"), (h.x, h.y - 0.03, h.z - 0.1), verts=10, name="stamp")
    stamp.rotation_euler = (math.radians(25), 0, 0)
    body.append(stamp)
    body.append(_ball(0.03, _m("bar_hot"), Vector(stamp.location) + lean @ Vector((0, 0, 0.09)), "stamp_knob", segments=8, rings=5))
    # right: a printer at its side with the result coming out
    body.append(shapes.beveled_box(0.35, 0.3, 0.2, 0.02, _m("concrete"), "printer", (1.15, 0.25, 0.15)))
    body.append(shapes.beveled_box(0.35, 0.02, 0.2, 0.0, dark, "printer_lid", (1.15, 0.25, 0.45)))
    body.append(shapes.beveled_box(0.24, 0.01, 0.03, 0.0, dark, "printer_slot", (1.15, 0.25, 0.47)))
    glow.append(_ball(0.015, _m("led", emission=3.0), (1.05, 0.145, 0.38), "printer_led", segments=8, rings=5))
    glow.append(shapes.beveled_box(0.2, 0.26, 0.01, 0.0, _m("paper", emission=1.0), "printout", (1.15, 0.25, 0.42)))
    # the desk with the ERP monitor behind the robots
    body.append(shapes.beveled_box(1.6, 0.06, 0.5, 0.01, _m("wood"), "desk", (0, 0.85, 0.55)))
    for x in (-0.77, 0.77):
        body.append(shapes.beveled_box(0.06, 0.42, 0.45, 0.0, dark, "desk_side", (x, 0.85, 0.15)))
    body.append(shapes.beveled_box(0.4, 0.02, 0.2, 0.0, dark, "monitor_foot", (0, 0.85, 0.61)))
    body.append(_cyl(0.04, 0.2, dark, (0, 0.85, 0.63), verts=10, name="monitor_stand"))
    body.append(shapes.beveled_box(0.9, 0.5, 0.04, 0.01, dark, "monitor", (0, 0.86, 0.82)))
    glow.append(shapes.beveled_box(0.8, 0.4, 0.01, 0.0, _m("screen", emission=0.5), "monitor_face", (0, 0.835, 0.87)))
    # a filing cabinet, one drawer pulled out
    body.append(shapes.beveled_box(0.5, 0.9, 0.45, 0.01, steel, "cabinet", (-1.25, 0.5, 0.15)))
    for k, z in enumerate((0.2, 0.48, 0.76)):
        out = 0.15 if k == 1 else 0.0
        body.append(shapes.beveled_box(0.42, 0.22, 0.02, 0.0, dark, "drawer", (-1.25, 0.265 - out, z)))
        body.append(shapes.beveled_box(0.16, 0.02, 0.02, 0.0, _m("concrete"), "handle", (-1.25, 0.245 - out, z + 0.1)))
        if out:
            body.append(shapes.beveled_box(0.38, 0.06, 0.15, 0.0, dark, "drawer_box", (-1.25, 0.2, z + 0.01)))
            body.append(shapes.beveled_box(0.34, 0.16, 0.12, 0.0, _m("paper"), "files", (-1.25, 0.2, z + 0.07)))
    # in-trays at both ends of the belt
    for x in (-1.25, 1.25):
        body += _erp_agents_tray((x, -0.2, 0.15))
    # the server rack behind the printer
    body.append(shapes.beveled_box(0.4, 1.0, 0.4, 0.02, dark, "rack", (1.3, 0.8, 0.15)))
    for z in range(6):
        glow.append(shapes.beveled_box(0.3, 0.025, 0.01, 0.0, _m("acc_erp" if z % 2 else "bar_ok", emission=3.0), "rack_led", (1.3, 0.595, 0.3 + z * 0.14)))
    body.append(person((-0.85, -0.92, 0.15), "shirt_c", math.pi / 2, pose="phone"))  # a clerk checking the output on a phone
    return {"acts": [(Vector((0.15, -0.8, 0.15)), Vector((0, 0.25, 0.7))), (Vector((0.95, 1.25, 0.15)), Vector((0.2, 0.85, 1.0))),
                     (Vector((1.55, 0.2, 0.15)), Vector((1.2, 0.5, 0.7)))], "body": body, "glow": glow, "paths": {"docs": docs},
            "screens": [("screen_ai_erp", Vector((0, 0.825, 1.07)), 0.0, (0.8, 0.4))]}


def _youth_hackathon_laptop(at):
    """A laptop with a cool screen, its lid leaned further back so the lit
    screen faces the raised camera."""
    lb, lg = laptop(at, 0.0, "holo")
    hinge = Matrix.Translation(Vector(at) + Vector((0, 0.1, 0.02)))
    lean = hinge @ Matrix.Rotation(-0.3, 4, "X") @ hinge.inverted()
    for o in lb[1:] + lg:
        o.matrix_world = lean @ Matrix.LocRotScale(o.location, o.rotation_euler, o.scale)
    return lb, lg


def _youth_hackathon_balloon(foot, lean, height, mat):
    """A balloon on a steel string tied to a small weight at `foot`."""
    foot = Vector(foot)
    top = foot + Vector((lean[0], lean[1], height))
    body = [_ball(0.035, _m("dark_steel"), foot + Vector((0, 0, 0.03)), "weight"),
            shapes.rope([foot + Vector((0, 0, 0.03)), top], 0.008, _m("steel"), name="string")]
    return body, [_ball(0.13, mat, top + Vector((0, 0, 0.12)), "balloon")]


def youth_hackathon():
    """A little stage with a banner where the hackathon's creature (a chibi
    robot with a balloon on its antenna) stands on a pedestal; two team
    tables with laptops and seated kids, a pizza on a bar table between."""
    body, glow = plinth(1.9, "acc_hack")
    body[1].data.materials[0] = _m("glass_dark")  # a dim floor so the lit things read
    body.append(shapes.beveled_box(2.0, 0.2, 0.7, 0.03, _m("dark_steel"), "stage", (0, 0.7, 0.14)))
    body.append(shapes.beveled_box(1.2, 0.12, 0.3, 0.02, _m("dark_steel"), "step", (0, 0.35, 0.15)))
    glow += [shapes.beveled_box(2.0, 0.025, 0.02, 0.0, _m("acc_hack", emission=2.0), "lip", (0, 0.36, 0.325)),  # the stage's front top edge
             shapes.beveled_box(1.2, 0.025, 0.02, 0.0, _m("acc_hack", emission=2.0), "lip", (0, 0.21, 0.26))]  # the step's
    for sx in (-1, 1):
        body.append(shapes.beveled_box(0.06, 1.4, 0.06, 0.0, _m("steel"), "pole", (sx * 0.9, 0.95, 0.34)))
        glow.append(_ball(0.04, _m("bar_mid", emission=3.0), (sx * 0.9, 0.95, 1.77), "pole_light"))
        table = (sx * 0.65, -0.35, 0.14)
        body.append(shapes.beveled_box(0.8, 0.04, 0.45, 0.01, _m("wood"), "table", (table[0], table[1], 0.72)))
        for lx in (-0.35, 0.35):
            body.append(shapes.beveled_box(0.04, 0.58, 0.04, 0.0, _m("steel"), "leg", (table[0] + lx, table[1], 0.15)))
        for dx in (-0.2, 0.2):
            lb, lg = _youth_hackathon_laptop((table[0] + dx, table[1], 0.76))
            body += lb
            glow += lg
    # the creature on its pedestal, a balloon tied to its antenna
    body.append(_cyl(0.16, 0.08, _m("steel"), (0, 0.55, 0.34), verts=24, name="pedestal"))
    rb, rg = robot((0, 0.55, 0.42), scale=0.5, face="holo", accent="acc_hack")
    body += rb
    glow += rg
    tip, top = Vector((0, 0.55, 1.095)), Vector((0.45, 0.35, 1.19))  # off to the side, clear of the head
    body.append(shapes.rope([tip, top], 0.008, _m("steel"), name="string"))
    glow.append(_ball(0.12, _m("bar_mid", emission=1.2), top + Vector((0, 0, 0.11)), "balloon"))
    # string lights over the stage
    lights = [Vector((-0.9 + 1.8 * k / 8, 0.95, 1.72 - 0.18 * math.sin(math.pi * k / 8))) for k in range(9)]
    body.append(shapes.rope(lights, 0.008, _m("dark_steel"), name="wire"))
    for k, q in enumerate(lights[1:-1]):
        glow.append(_ball(0.07, _m(("bar_mid", "acc_hack", "bar_ok")[k % 3], emission=4.0), q - Vector((0, 0, 0.07)), "bulb"))
    # balloons weighted to the tables' outer corners
    for sx in (-1, 1):
        for k, (foot, height) in enumerate((((sx * 1.03, -0.55, 0.76), 0.85), ((sx * 1.03, -0.15, 0.76), 1.0))):
            bb, bg = _youth_hackathon_balloon(foot, (sx * 0.12, -0.08), height, _m(("acc_hack", "acc_erp")[k], emission=1.2))
            body += bb
            glow += bg
    # a bar table with a round pizza between the teams
    body += [_cyl(0.12, 0.02, _m("steel"), (0, -0.55, 0.15), verts=16, name="bar_foot"),
             _cyl(0.025, 0.65, _m("steel"), (0, -0.55, 0.15), verts=8, name="bar_column"),
             _cyl(0.28, 0.03, _m("wood"), (0, -0.55, 0.80), verts=24, name="bar_top"),
             _cyl(0.2, 0.025, _m("strata_a"), (0, -0.55, 0.83), verts=24, name="pizza")]
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        body.append(_ball(0.03, _m("bar_hot"), (math.cos(a) * 0.12, -0.55 + math.sin(a) * 0.12, 0.865), "topping"))
    # two young teams: kids seated at the tables, one turned per team, one up waving "it works!"
    for sx in (-1, 1):
        for dx in (-0.2, 0.2):
            x, shirt = sx * 0.65 + dx, ("shirt_c", "shirt_d", "shirt_a", "shirt_b")[(sx + 1) + (dx > 0)]
            if sx > 0 and dx < 0:  # up from her chair, which she pushed away
                body.append(person((x, -0.72, 0.15), shirt, 0.4, 0.78, pose="wave"))
                body.append(chair((x, -1.0, 0.15), math.pi + 0.5))
                continue
            outer = dx * sx > 0
            scale, turn = (0.78, math.pi - sx * 0.7) if outer else (0.7, math.pi)
            body.append(chair((x, -0.68, 0.15), turn))
            body.append(person((x, -0.68, 0.63 - 0.36 * scale), shirt, turn, scale, pose="sit"))
    return {"acts": [(Vector((-0.45, 0.62, 0.34)), Vector((0, 0.55, 0.85))), (Vector((-1.3, -0.8, 0.15)), Vector((-0.85, -0.35, 0.85))),
                     (Vector((0.35, -1.1, 0.15)), Vector((0, -0.55, 0.85)))],
            "body": body, "glow": glow, "screens": [("screen_ai_hack", Vector((0, 0.93, 1.42)), 0.0, (1.7, 0.42))]}

BUILDERS = {
    "ai-chat-platform": ai_chat, "team-planning": team_planning, "power-line-tools": power_lines,
    "calc-generator": calc_generator, "research-assistant": research_assistant, "meeting-notes": meeting_notes,
    "company-bot": company_bot, "price-search": price_search, "erp-agents": erp_agents, "youth-hackathon": youth_hackathon,
}
