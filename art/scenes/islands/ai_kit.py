"""Hero props of the Kness island (AI in business): clean engineering forms in
white concrete, dark glass and steel, with teal energy light. Each is judged
on its own in the studio (scenes/studio.py) before it goes on the island.
Glowing parts come back as separate objects so the island can give them
emit roles (they light the night)."""
import math
import random

import bmesh
import bpy
from mathutils import Vector

from lib import palette, shapes


def _m(swatch, emission=0.0):
    return palette.material("ai", swatch, emission)


def _placed(objs, at):
    for o in objs:
        o.location = Vector(o.location) + Vector(at)
    return objs


def _ico(radius, subdiv, mat, location, name):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=radius, location=location)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    return o


# --- headquarters --------------------------------------------------------------

def hq_tower(at=(0, 0, 0), seed=3):
    """A glass office tower that steps back as it rises: white slab edges
    between dark glass bands, mullions, a roof garden and a mast. Returns
    (body, lit): lit is the warm glow of the windows where people still work."""
    rnd = random.Random(seed)
    concrete, glass, steel = _m("concrete"), _m("glass_dark"), _m("steel")
    lit_mats = [_m("window_lit", emission=1.6), _m("window_cool", emission=1.2)]  # amber desks, cool screens
    parts, lit = [], []
    floors = [(2.2, 1.7, 4), (1.8, 1.4, 4), (1.3, 1.0, 3)]  # (width, depth, storeys) per tier
    z, fh = 0.0, 0.4
    parts.append(shapes.beveled_box(2.6, 0.18, 2.1, 0.03, concrete, "podium", (0, 0, 0)))
    z = 0.18
    for w, d, n in floors:
        for k in range(n):
            parts.append(shapes.beveled_box(w * 0.96, fh - 0.06, d * 0.96, 0.0, glass, "glass", (0, 0, z + 0.03)))
            parts.append(shapes.beveled_box(w, 0.06, d, 0.015, concrete, "slab", (0, 0, z)))
            # mullions on the two faces the camera sees most
            for i in range(1, 7):
                x = -w / 2 + w * i / 7
                parts.append(shapes.beveled_box(0.025, fh - 0.06, 0.03, 0.0, steel, "mullion", (x, -d * 0.48 - 0.01, z + 0.03)))
            for i in range(1, 6):
                y = -d / 2 + d * i / 6
                parts.append(shapes.beveled_box(0.03, fh - 0.06, 0.025, 0.0, steel, "mullion", (-w * 0.48 - 0.01, y, z + 0.03)))
            # lit offices: a few warm panes per floor, front and side
            for i in range(7):
                if rnd.random() < 0.45:
                    x = -w / 2 + w * (i + 0.5) / 7
                    lit.append(shapes.beveled_box(w / 7 * 0.8, fh - 0.14, 0.01, 0.0, rnd.choice(lit_mats), "pane",
                                                  (x, -d * 0.49 - 0.02, z + 0.07)))
            for i in range(6):
                if rnd.random() < 0.35:
                    y = -d / 2 + d * (i + 0.5) / 6
                    lit.append(shapes.beveled_box(0.01, fh - 0.14, d / 6 * 0.8, 0.0, rnd.choice(lit_mats), "pane",
                                                  (-w * 0.49 - 0.02, y, z + 0.07)))
            z += fh
        parts.append(shapes.beveled_box(w + 0.06, 0.08, d + 0.06, 0.02, concrete, "cornice", (0, 0, z)))
        z += 0.08
    # roof: a planted garden, plant boxes and the mast
    parts.append(shapes.beveled_box(1.0, 0.06, 0.7, 0.01, _m("grass"), "garden", (0.05, 0.05, z)))
    for x, y in ((-0.4, -0.3), (0.45, -0.3), (-0.4, 0.35)):
        parts.append(shapes.beveled_box(0.18, 0.12, 0.18, 0.02, concrete, "planter", (x, y, z)))
    parts.append(shapes.beveled_box(0.05, 1.1, 0.05, 0.0, steel, "mast", (0.45, 0.35, z)))
    body = shapes._join(_placed(parts, at), (0, 0, 0), "ai_hq")
    lit_obj = shapes._join(_placed(lit, at), (0, 0, 0), "ai_hq_lit")
    mast_top = Vector(at) + Vector((0.45, 0.35, z + 1.12))
    return body, lit_obj, mast_top


# --- the AI core ---------------------------------------------------------------

def data_center(at=(0, 0, 0)):
    """A low rounded pavilion with roof vents, and over it the AI core: a
    hologram sphere of glowing edges round a bright heart, held in a beam
    of light. Returns (building, glow, core_centre); glow joins the
    hologram, heart, beam and the building's light strips."""
    at = Vector(at)
    concrete, steel, dark = _m("concrete"), _m("steel"), _m("dark_steel")
    teal = _m("holo", emission=2.5)
    parts = [shapes.beveled_box(3.0, 0.75, 1.9, 0.18, concrete, "hall", (0, 0, 0)),
             shapes.beveled_box(2.6, 0.08, 1.5, 0.03, _m("slab"), "roof", (0, 0, 0.75))]
    for i in range(4):
        x = -0.9 + i * 0.6
        parts.append(shapes.beveled_box(0.34, 0.16, 0.34, 0.03, steel, "vent", (x, 0.35, 0.83)))
        parts.append(shapes.beveled_box(0.26, 0.02, 0.26, 0.0, dark, "fan", (x, 0.35, 0.99)))
    # the emitter that projects the hologram
    parts.append(shapes.beveled_box(0.7, 0.1, 0.7, 0.04, dark, "plinth", (0, -0.25, 0.83)))
    glow = [shapes.beveled_box(2.7, 0.04, 0.02, 0.0, teal, "strip", (0, -0.96, 0.5)),
            shapes.beveled_box(0.02, 0.04, 1.6, 0.0, teal, "strip", (-1.51, 0, 0.5))]
    centre = Vector((0, -0.25, 3.3))
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.08, depth=2.4, location=(0, -0.25, 2.1))
    beam = bpy.context.active_object
    beam.data.materials.append(teal)
    glow.append(beam)
    glow.append(_ico(0.36, 2, _m("holo", emission=4.0), centre, "heart"))
    # a thin column of light from the core up into the night
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.035, depth=7.0, location=centre + Vector((0, 0, 3.9)))
    column = bpy.context.active_object
    column.data.materials.append(_m("holo", emission=3.0))
    glow.append(column)
    # two orbit rings, tilted, the paths the agents fly
    for k, tilt in enumerate((0.5, -0.9)):
        bpy.ops.mesh.primitive_torus_add(major_radius=2.0 + 0.25 * k, minor_radius=0.025, major_segments=48,
                                         minor_segments=4, location=centre, rotation=(tilt, 0.3 * k, 0))
        ring = bpy.context.active_object
        ring.data.materials.append(teal)
        glow.append(ring)
    # hologram: the edges of an icosphere as thin glowing struts
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.5)
    edges = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm.edges]
    bm.free()
    struts = bmesh.new()
    for a, b in edges:
        d = b - a
        n = d.orthogonal().normalized() * 0.026
        m = d.cross(n).normalized() * 0.026
        ring_a = [struts.verts.new(a + n * math.cos(t) + m * math.sin(t)) for t in (0, 2.1, 4.2)]
        ring_b = [struts.verts.new(b + n * math.cos(t) + m * math.sin(t)) for t in (0, 2.1, 4.2)]
        for i in range(3):
            struts.faces.new((ring_a[i], ring_a[(i + 1) % 3], ring_b[(i + 1) % 3], ring_b[i]))
    me = bpy.data.meshes.new("holo")
    struts.to_mesh(me)
    struts.free()
    me.materials.append(teal)
    holo = bpy.data.objects.new("holo", me)
    bpy.context.collection.objects.link(holo)
    holo.location = centre
    glow.append(holo)
    building = shapes._join(_placed(parts, at), (0, 0, 0), "ai_datacenter")
    glow_obj = shapes._join(_placed(glow, at), (0, 0, 0), "ai_core")
    return building, glow_obj, at + centre


# --- the team-capacity board ---------------------------------------------------

def capacity_board(at=(0, 0, 0), seed=9):
    """A big outdoor screen on two legs showing a team's capacity as rows of
    bars (green, amber, red). Returns (frame, screen): the screen glows."""
    rnd = random.Random(seed)
    steel, dark = _m("dark_steel"), _m("screen")
    w, h, z0 = 2.4, 1.3, 0.9
    frame = [shapes.beveled_box(0.09, z0 + h, 0.09, 0.0, steel, "leg", (sx * w * 0.42, 0.05, 0)) for sx in (-1, 1)]
    frame.append(shapes.beveled_box(w + 0.12, h + 0.12, 0.08, 0.02, steel, "bezel", (0, 0.04, z0 - 0.06)))
    frame.append(shapes.beveled_box(w, h, 0.02, 0.0, dark, "panel", (0, -0.005, z0)))
    glow = [shapes.beveled_box(w * 0.92, 0.07, 0.01, 0.0, _m("holo", emission=3.0), "title", (0, -0.02, z0 + h - 0.14))]
    rows = 6
    for r in range(rows):
        fill = rnd.uniform(0.35, 1.0)
        swatch = "bar_ok" if fill < 0.7 else ("bar_mid" if fill < 0.9 else "bar_hot")
        bw = (w * 0.62) * fill
        y = z0 + 0.12 + r * (h - 0.36) / rows
        glow.append(shapes.beveled_box(0.22, 0.07, 0.01, 0.0, _m("slab", emission=1.5), "name", (-w * 0.38, -0.02, y)))
        glow.append(shapes.beveled_box(bw, 0.08, 0.01, 0.0, _m(swatch, emission=3.0), "bar",
                                       (-w * 0.24 + bw / 2, -0.02, y)))
    return (shapes._join(_placed(frame, at), (0, 0, 0), "ai_board"),
            shapes._join(_placed(glow, at), (0, 0, 0), "ai_board_screen"))


# --- the substation ------------------------------------------------------------

def substation(at=(0, 0, 0)):
    """A fenced pad with three finned transformers and their insulators;
    returns (body, glow): glow is the coils' teal light."""
    concrete, steel, dark = _m("slab"), _m("steel"), _m("dark_steel")
    parts = [shapes.beveled_box(2.4, 0.08, 1.4, 0.02, concrete, "pad", (0, 0, 0))]
    glow = []
    for i, x in enumerate((-0.75, 0, 0.75)):
        parts.append(shapes.beveled_box(0.42, 0.5, 0.5, 0.03, dark, "tank", (x, 0.1, 0.08)))
        for f in range(5):
            parts.append(shapes.beveled_box(0.02, 0.42, 0.56, 0.0, steel, "fin", (x - 0.16 + f * 0.08, 0.1, 0.12)))
        for k in (-0.12, 0, 0.12):
            parts.append(shapes.beveled_box(0.05, 0.24, 0.05, 0.0, _m("concrete"), "insulator", (x + k, 0.1, 0.58)))
        glow.append(shapes.beveled_box(0.3, 0.04, 0.02, 0.0, _m("teal", emission=4.0), "coil", (x, -0.16, 0.45)))
    for sx in (-1, 1):
        parts.append(shapes.beveled_box(0.03, 0.45, 1.4, 0.0, steel, "fence", (sx * 1.2, 0, 0.08)))
    parts.append(shapes.beveled_box(2.4, 0.45, 0.03, 0.0, steel, "fence", (0, 0.7, 0.08)))
    return (shapes._join(_placed(parts, at), (0, 0, 0), "ai_substation"),
            shapes._join(_placed(glow, at), (0, 0, 0), "ai_substation_glow"))


# --- the ERP bridge wagon ------------------------------------------------------

def wagon(name):
    """A small capsule that carries requests along the ERP bridge, nose to -y."""
    body = shapes.beveled_box(0.2, 0.14, 0.42, 0.06, _m("concrete"), f"{name}_body", (0, 0, 0))
    window = shapes.beveled_box(0.21, 0.04, 0.3, 0.0, _m("holo", emission=4.0), f"{name}_window", (0, 0, 0.07))
    return shapes._join([body, window], (0, 0, 0), name)
