"""The ten project dioramas of the Kness interior, one recognisable little
scene per project, each on its own round plinth. A builder returns a dict:
body (static mesh), glow (emissive mesh or None), and optional marks the
scene turns into empties: screens [(name, centre, rotation_z, (w, h))],
paths {name: [points]}, spins [(role, object)]. Everything is built facing
-y (towards the plaza's camera side); the scene rotates the whole diorama."""
import math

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


def ai_chat():
    """The AI core over a ring of chat kiosks; the agents orbit (runtime sparks)."""
    body, glow = plinth(2.4, "acc_core")
    hall, core, centre = kit.data_center(at=(0, 0.3, 0.14))
    body.append(hall)
    glow.append(core)
    screens = []
    for k, a in enumerate((-60, 0, 60)):
        r = math.radians(a - 90)
        p = Vector((math.cos(r) * 1.7, math.sin(r) * 1.7, 0.14))
        body.append(shapes.beveled_box(0.5, 1.1, 0.12, 0.04, _m("dark_steel"), "kiosk", p))
        screens.append((f"screen_ai_chat{k}", p + Vector((0, -0.065, 0.78)) if a == 0 else None, math.radians(a), (0.42, 0.55)))
    screens = [s for s in screens if s[1] is not None]
    return {"act": (Vector((0, -1.3, 2.4)), Vector((0, 0.05, 3.44))), "body": body, "glow": glow, "screens": screens, "sparks": centre}


def team_planning():
    body, glow = plinth(2.2, "acc_plan")
    b, g, sc, size = kit.ops_centre(at=(0, 0.35, 0.14))
    body.append(b)
    glow.append(g)
    return {"act": (Vector((1.5, -1.6, 0.15)), Vector((0.8, -1.2, 1.4))), "body": body, "glow": glow, "screens": [("screen_ai_tasks", sc, 0.0, size)]}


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
    return {"act": (Vector((0.85, 0.75, 0.95)), Vector((0.85, 1.0, 1.7))), "body": body, "glow": glow,
            "screens": [("screen_ai_profile", Vector((0, -0.78, 1.2)), 0.0, size, tilt)],
            "paths": {"span": span}}


def calc_generator():
    body, glow = plinth(2.2, "acc_gen")
    b, g, papers = kit.generator_machine(at=(0, 0, 0.14))
    body.append(b)
    glow.append(g)
    return {"act": (Vector((-1.3, -0.7, 0.15)), Vector((-0.95, 0.0, 1.2))), "body": body, "glow": glow, "paths": {"papers": papers}}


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
    return {"act": (Vector((-0.55, -0.35, 0.15)), Vector((-0.55, 0.3, 1.0))), "body": body, "glow": glow, "spins": [("spin_z_0.2", molecule, Vector((0, 0.25, 1.9)))]}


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
    return {"act": (Vector((-0.76, 0.86, 0.4)), Vector((0, 0.15, 0.9))), "body": body, "glow": glow, "screens": [("screen_ai_transcript", Vector((0, 1.215, 1.0)), 0.0, (1.2, 0.7))]}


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
    return {"act": (Vector((0.15, -0.6, 0.15)), Vector((-0.45, 0.1, 1.0))), "body": body, "glow": glow, "paths": {"chat": bubbles},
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
    return {"act": (Vector((-0.37, -0.25, 0.15)), Vector((-0.37, 0.5, 0.9))), "body": body, "glow": glow, "screens": [("screen_ai_sheet", Vector((0.95, 0.065, 0.81)), 0.0, (0.82, 0.54))],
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
    return {"act": (Vector((0, -0.75, 0.15)), Vector((0, -0.1, 0.7))), "body": body, "glow": glow, "paths": {"docs": docs + [Vector((0, 0.55, 1.2))]},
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
    return {"act": (Vector((0, 0.6, 0.34)), Vector((0, -2.0, 0.8))), "body": body, "glow": glow, "screens": [("screen_ai_hack", Vector((0, 0.93, 1.42)), 0.0, (1.7, 0.42))]}


BUILDERS = {
    "ai-chat-platform": ai_chat, "team-planning": team_planning, "power-line-tools": power_lines,
    "calc-generator": calc_generator, "research-assistant": research_assistant, "meeting-notes": meeting_notes,
    "company-bot": company_bot, "price-search": price_search, "erp-agents": erp_agents, "youth-hackathon": youth_hackathon,
}
