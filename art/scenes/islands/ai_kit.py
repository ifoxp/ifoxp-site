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


# --- solar panel ----------------------------------------------------------------

def _cells_material():
    """Solar glass: dark blue cells in a grid with pale gaps. The runtime draws
    the same grid sharp (pattern 9); this copy is for the studio renders."""
    name = "ai_cells_grid"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = _m("cells").copy()
    mat.name = name
    mat["pattern"] = 9
    nt = mat.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 16.0
    brick.inputs["Mortar Size"].default_value = 0.04
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = palette.srgb_to_linear(palette.load()["ai"]["cells"])
    brick.inputs["Color2"].default_value = palette.srgb_to_linear("#16407a")
    brick.inputs["Mortar"].default_value = (0.7, 0.75, 0.82, 1)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    bsdf = nt.nodes["Principled BSDF"]
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.25
    return mat


def solar_panel(at=(0, 0, 0), w=0.62, d=0.4, tilt=28):
    """A ground-mounted panel: two posts, a cross rail, an aluminium frame and
    the glass with its cells (drawn sharp at runtime: pattern 9). Returns
    the panel as one mesh, facing -y."""
    frame, rail = _m("panel_frame"), _m("steel")
    cells = _cells_material()
    parts = [shapes.beveled_box(0.04, 0.42, 0.04, 0.0, rail, "post", (-w * 0.3, 0.06, 0)),
             shapes.beveled_box(0.04, 0.42, 0.04, 0.0, rail, "post", (w * 0.3, 0.06, 0)),
             shapes.beveled_box(w * 0.8, 0.03, 0.04, 0.0, rail, "rail", (0, 0.06, 0.4))]
    top = []
    top.append(shapes.beveled_box(w, 0.035, d, 0.008, frame, "frame", (0, 0, 0)))
    top.append(shapes.beveled_box(w - 0.03, 0.01, d - 0.03, 0.0, cells, "glass", (0, 0, 0.032)))
    panel = shapes._join(top, (0, 0, 0), "panel_top")
    panel.rotation_euler = (math.radians(tilt), 0, 0)
    panel.location = (0, 0.02, 0.43)
    parts.append(panel)
    return shapes._join(_placed(parts, at), (0, 0, 0), "panel")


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
    # a double-height lobby: warm glass behind white columns, under a cantilevered canopy
    parts.append(shapes.beveled_box(2.6, 0.12, 2.1, 0.03, concrete, "plinth", (0, 0, 0)))
    parts.append(shapes.beveled_box(2.1, 0.5, 1.6, 0.0, glass, "lobby", (0, 0, 0.12)))
    lit.append(shapes.beveled_box(1.9, 0.42, 0.01, 0.0, _m("window_lit", emission=1.2), "lobby_light", (0, -0.81, 0.16)))
    for i in range(6):
        parts.append(shapes.beveled_box(0.06, 0.5, 0.06, 0.0, concrete, "column", (-1.0 + i * 0.4, -0.84, 0.12)))
    parts.append(shapes.beveled_box(2.9, 0.06, 2.3, 0.02, concrete, "canopy", (0, -0.1, 0.62)))
    z = 0.68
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
        # a teal light line round each setback, and a planted terrace on it
        for sx, sy, lw, ld in ((0, -(d / 2 + 0.035), w + 0.08, 0.012), (0, d / 2 + 0.035, w + 0.08, 0.012),
                               (-(w / 2 + 0.035), 0, 0.012, d + 0.08), (w / 2 + 0.035, 0, 0.012, d + 0.08)):
            lit.append(shapes.beveled_box(lw, 0.02, ld, 0.0, _m("teal", emission=3.0), "crown", (sx, sy, z + 0.04)))
        if (w, d, n) != floors[-1]:
            for k in range(3):
                parts.append(shapes.beveled_box(0.14, 0.14, 0.14, 0.05, _m("shrub"), "shrub",
                                                (-w / 2 + 0.15 + k * 0.25, -d / 2 + 0.12, z + 0.08)))
        z += 0.08
    # a vertical light fin up the front-left corner, the building's signature
    lit.append(shapes.beveled_box(0.05, floors[0][2] * fh - 0.06, 0.012, 0.0, _m("teal", emission=2.5), "fin",
                                  (-floors[0][0] / 2 + 0.18, -floors[0][1] / 2 - 0.012, 0.72)))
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

def data_center(at=(0, 0, 0), beam=True):
    """A low rounded pavilion with roof vents, and over it the AI core: a
    hologram sphere of glowing edges round a bright heart, held in a beam
    of light (beam=False leaves the beam out, for a caller that holds the
    core its own way). Returns (building, glow, core_centre); glow joins the
    hologram, heart, beam and the building's light strips."""
    at = Vector(at)
    concrete, steel, dark = _m("concrete"), _m("steel"), _m("dark_steel")
    teal = _m("holo", emission=1.7)
    parts = [shapes.beveled_box(3.0, 0.75, 1.9, 0.18, concrete, "hall", (0, 0, 0)),
             shapes.beveled_box(2.6, 0.08, 1.5, 0.03, _m("slab"), "roof", (0, 0, 0.75))]
    for i in range(4):
        x = -0.9 + i * 0.6
        parts.append(shapes.beveled_box(0.34, 0.16, 0.34, 0.03, steel, "vent", (x, 0.35, 0.83)))
        parts.append(shapes.beveled_box(0.26, 0.02, 0.26, 0.0, dark, "fan", (x, 0.35, 0.99)))
    for i in range(3):  # chillers along the back
        parts.append(shapes.beveled_box(0.5, 0.35, 0.4, 0.04, steel, "chiller", (-0.9 + i * 0.9, 1.15, 0)))
        parts.append(shapes.beveled_box(0.34, 0.02, 0.3, 0.0, dark, "grille", (-0.9 + i * 0.9, 1.15, 0.35)))
    parts.append(shapes.beveled_box(2.4, 0.05, 0.12, 0.0, steel, "tray", (0, 1.0, 0.5)))  # cable tray to the hall
    parts.append(shapes.beveled_box(0.42, 0.55, 0.04, 0.02, dark, "door", (1.0, -0.96, 0.0)))
    # a long window onto the racks, their lights in rows
    rack_glow = []
    parts.append(shapes.beveled_box(1.4, 0.3, 0.02, 0.0, _m("glass_dark"), "window", (-0.45, -0.955, 0.22)))
    for r in range(3):
        for c in range(14):
            if (r * 7 + c * 3) % 5:
                rack_glow.append(shapes.beveled_box(0.03, 0.02, 0.01, 0.0, _m("led" if (r + c) % 4 else "holo", emission=4.0),
                                               "rackled", (-1.1 + c * 0.1, -0.97, 0.28 + r * 0.08)))
    # the emitter that projects the hologram
    parts.append(shapes.beveled_box(0.7, 0.1, 0.7, 0.04, dark, "plinth", (0, -0.25, 0.83)))
    glow = [shapes.beveled_box(2.7, 0.04, 0.02, 0.0, teal, "strip", (0, -0.96, 0.5)),
            shapes.beveled_box(0.02, 0.04, 1.6, 0.0, teal, "strip", (-1.51, 0, 0.5))]
    glow += rack_glow
    centre = Vector((0, -0.25, 3.3))
    if beam:
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.08, depth=2.4, location=(0, -0.25, 2.1))
        b = bpy.context.active_object
        b.data.materials.append(teal)
        glow.append(b)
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
    for sx in (-1, 1):
        frame.append(shapes.beveled_box(0.3, 0.12, 0.3, 0.02, _m("slab"), "footing", (sx * w * 0.42, 0.05, 0)))
        for k in range(4):  # a truss behind each leg
            frame.append(shapes.beveled_box(0.03, 0.03, 0.32, 0.0, steel, "brace", (sx * w * 0.42, 0.22, 0.3 + k * 0.45)))
    frame.append(shapes.beveled_box(w + 0.2, 0.06, 0.18, 0.02, steel, "hood", (0, -0.02, z0 + h + 0.06)))
    glow = [shapes.beveled_box(w + 0.1, 0.015, 0.02, 0.0, _m("holo", emission=4.0), "lightbar", (0, -0.1, z0 + h + 0.05))]
    rows = 6
    for r in range(rows):
        fill = rnd.uniform(0.35, 1.0)
        swatch = "bar_ok" if fill < 0.7 else ("bar_mid" if fill < 0.9 else "bar_hot")
        bw = (w * 0.62) * fill
        y = z0 + 0.12 + r * (h - 0.36) / rows
        glow.append(shapes.beveled_box(0.22, 0.07, 0.01, 0.0, _m("slab", emission=0.4), "name", (-w * 0.38, -0.02, y)))
        glow.append(shapes.beveled_box(bw, 0.08, 0.01, 0.0, _m(swatch, emission=0.6), "bar",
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
    for x in (-1.05, 1.05):  # an H-frame gantry carrying the busbars over the transformers
        parts.append(shapes.beveled_box(0.06, 1.1, 0.06, 0.0, steel, "gantry", (x, 0.1, 0.08)))
    parts.append(shapes.beveled_box(2.2, 0.06, 0.06, 0.0, steel, "beam", (0, 0.1, 1.15)))
    for k in (-0.12, 0, 0.12):
        parts.append(shapes.beveled_box(2.0, 0.02, 0.02, 0.0, _m("copper"), "busbar", (0, 0.1 + k, 1.08)))
    for sx in (-1, 1):
        parts.append(shapes.beveled_box(0.03, 0.45, 1.4, 0.0, steel, "fence", (sx * 1.2, 0, 0.08)))
        parts.append(shapes.beveled_box(0.12, 0.1, 0.01, 0.0, _m("bar_mid"), "warning", (sx * 1.2, -0.3, 0.3)))
    parts.append(shapes.beveled_box(2.4, 0.45, 0.03, 0.0, steel, "fence", (0, 0.7, 0.08)))
    return (shapes._join(_placed(parts, at), (0, 0, 0), "ai_substation"),
            shapes._join(_placed(glow, at), (0, 0, 0), "ai_substation_glow"))


# --- wind turbine -------------------------------------------------------------------

def turbine(height, at=(0, 0, 0), facing_deg=0.0, name="turbine"):
    """A wind turbine with a tapered tower on a plinth with a door, a long
    nacelle, a pointed spinner and three tapered, twisted blades. Returns
    (tower, rotor): the rotor's origin is the hub, its local z the axis."""
    at = Vector(at)
    body, dark = _m("turbine"), _m("dark_steel")
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.26, radius2=0.12, depth=height,
                                    location=at + Vector((0, 0, height / 2)))
    tower = bpy.context.active_object
    tower.data.materials.append(body)
    parts = [tower,
             shapes.beveled_box(0.7, 0.12, 0.7, 0.03, _m("slab"), "plinth", at),
             shapes.beveled_box(0.12, 0.26, 0.03, 0.0, dark, "door", at + Vector((0, -0.25, 0.12)))]
    f = math.radians(facing_deg)
    fwd = Vector((math.sin(f), -math.cos(f), 0))
    nac = shapes.beveled_box(0.34, 0.32, 0.95, 0.08, body, "nacelle", at + Vector((0, 0, height - 0.12)))
    nac.rotation_euler = (0, 0, f)
    nac.location = Vector(nac.location) + fwd * 0.12
    parts.append(nac)
    tower = shapes._join(parts, (0, 0, 0), f"{name}_tower")

    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.17, radius2=0.0, depth=0.42,
                          matrix=__import__("mathutils").Matrix.Translation((0, 0, 0.12)))
    length = height * 0.46
    for k in range(3):
        a = 2 * math.pi * k / 3
        sec = []
        for t, chord, twist in ((0.0, 0.16, 0.5), (0.25, 0.22, 0.35), (0.6, 0.14, 0.15), (1.0, 0.05, 0.0)):
            r = 0.12 + t * length
            ring = []
            for cx, cz in ((-1, -0.12), (1, -0.12), (1, 0.12), (-1, 0.12)):
                x, z = cx * chord / 2, cz * chord * 0.6
                x, z = x * math.cos(twist) - z * math.sin(twist), x * math.sin(twist) + z * math.cos(twist)
                ring.append(bm.verts.new((x * math.cos(a) - r * math.sin(a), x * math.sin(a) + r * math.cos(a), z)))
            sec.append(ring)
        for r0, r1 in zip(sec, sec[1:]):
            for i in range(4):
                bm.faces.new((r0[i], r0[(i + 1) % 4], r1[(i + 1) % 4], r1[i]))
        bm.faces.new(sec[0][::-1])
        bm.faces.new(sec[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{name}_rotor")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(body)
    rotor = bpy.data.objects.new(f"{name}_rotor", me)
    bpy.context.collection.objects.link(rotor)
    rotor.location = at + Vector((0, 0, height + 0.04)) + fwd * 0.62
    rotor.rotation_euler = (math.radians(90), 0, f)
    return tower, rotor


# --- the ERP bridge wagon ------------------------------------------------------

def wagon(name):
    """A small capsule that carries requests along the ERP bridge, nose to -y."""
    body = shapes.beveled_box(0.2, 0.14, 0.42, 0.06, _m("concrete"), f"{name}_body", (0, 0, 0))
    window = shapes.beveled_box(0.21, 0.04, 0.3, 0.0, _m("holo", emission=4.0), f"{name}_window", (0, 0, 0.07))
    return shapes._join([body, window], (0, 0, 0), name)


# --- interior districts ----------------------------------------------------------

def ops_centre(at=(0, 0, 0)):
    """Team planning: a low glass operations centre with a big wall screen out
    front (the live task board goes on it, screen_ai_tasks) and desks with lit
    monitors inside. Returns (body, glow, screen_centre, screen_size)."""
    at = Vector(at)
    concrete, glass, steel = _m("concrete"), _m("glass_dark"), _m("steel")
    body = [shapes.beveled_box(3.4, 0.12, 2.4, 0.03, _m("slab"), "pad", (0, 0, 0)),
            shapes.beveled_box(3.0, 1.0, 2.0, 0.0, glass, "hall", (0, 0.1, 0.12)),
            shapes.beveled_box(3.2, 0.1, 2.2, 0.03, concrete, "roof", (0, 0.1, 1.12))]
    for i in range(7):
        body.append(shapes.beveled_box(0.05, 1.0, 0.05, 0.0, concrete, "fin", (-1.5 + i * 0.5, -0.92, 0.12)))
    glow = []
    for r in range(2):  # desks with monitors behind the glass
        for c in range(4):
            x, y = -1.05 + c * 0.7, -0.35 + r * 0.7
            body.append(shapes.beveled_box(0.5, 0.04, 0.3, 0.0, steel, "desk", (x, y, 0.45)))
            glow.append(shapes.beveled_box(0.3, 0.18, 0.01, 0.0, _m("holo", emission=2.5), "monitor", (x, y + 0.08, 0.5)))
    # the wall screen on two posts in front
    for sx in (-1, 1):
        body.append(shapes.beveled_box(0.08, 1.9, 0.08, 0.0, steel, "post", (sx * 1.25, -1.5, 0.12)))
    body.append(shapes.beveled_box(2.7, 1.25, 0.08, 0.02, _m("dark_steel"), "frame", (0, -1.5, 0.8)))
    glow.append(shapes.beveled_box(2.8, 0.03, 0.03, 0.0, _m("teal", emission=3.0), "edge", (0, -1.55, 2.1)))
    return (shapes._join(_placed(body, at), (0, 0, 0), "ai_ops"), shapes._join(_placed(glow, at), (0, 0, 0), "ai_ops_glow"),
            at + Vector((0, -1.55, 1.425)), (2.55, 1.1))


def drafting_table(at=(0, 0, 0)):
    """Power-line tools: a tilted holographic drafting table on a pedestal
    (the self-drawing route profile goes on it, screen_ai_profile).
    Returns (body, glow, screen_centre, screen_tilt, screen_size)."""
    at = Vector(at)
    steel, dark = _m("steel"), _m("dark_steel")
    body = [shapes.beveled_box(1.0, 0.1, 0.7, 0.03, dark, "foot", (0, 0, 0)),
            shapes.beveled_box(0.16, 0.8, 0.16, 0.02, steel, "pedestal", (0, 0, 0.1))]
    top = shapes.beveled_box(1.9, 0.06, 1.2, 0.02, dark, "top", (0, 0, 0))
    tilt = math.radians(35)
    top.rotation_euler = (tilt, 0, 0)
    top.location = (0, 0, 0.95)
    body.append(top)
    glow = [shapes.beveled_box(1.95, 0.02, 0.02, 0.0, _m("teal", emission=3.0), "lip", (0, -0.5, 0.65))]
    return (shapes._join(_placed(body, at), (0, 0, 0), "ai_drafting"), shapes._join(_placed(glow, at), (0, 0, 0), "ai_drafting_glow"),
            at + Vector((0, 0.02, 1.0)), tilt, (1.8, 1.1))


def generator_machine(at=(0, 0, 0)):
    """The calculation generator: a machine with an input hopper (a stack of
    papers), a glowing core with gauges, and an output tray where finished
    documents land; papers ride along path_papers. Returns (body, glow, papers_path)."""
    at = Vector(at)
    steel, dark, paper = _m("steel"), _m("dark_steel"), _m("concrete")
    body = [shapes.beveled_box(2.2, 0.15, 1.2, 0.04, _m("slab"), "base", (0, 0, 0)),
            shapes.beveled_box(1.2, 1.1, 0.9, 0.08, dark, "body", (0, 0, 0.15)),
            shapes.beveled_box(0.5, 0.35, 0.6, 0.03, steel, "hopper", (-0.95, 0, 0.85)),
            shapes.beveled_box(0.6, 0.06, 0.5, 0.01, steel, "tray", (1.05, 0, 0.5))]
    for k in range(9):  # the stack of raw papers in the hopper
        body.append(shapes.beveled_box(0.36, 0.02, 0.48, 0.0, paper, "sheet", (-0.95, 0, 1.2 + k * 0.025)))
    for k in range(3):  # finished documents, bound with a teal band
        body.append(shapes.beveled_box(0.42, 0.03, 0.36, 0.005, paper, "doc", (1.05, 0, 0.56 + k * 0.035)))
    glow = [shapes.beveled_box(0.7, 0.4, 0.01, 0.0, _m("holo", emission=3.0), "window", (0, -0.46, 0.55)),
            shapes.beveled_box(0.43, 0.012, 0.37, 0.0, _m("teal", emission=3.0), "band", (1.05, 0, 0.66))]
    for k in range(3):  # gauges
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.07, depth=0.02, location=(-0.35 + k * 0.35, -0.46, 1.05),
                                            rotation=(math.pi / 2, 0, 0))
        g = bpy.context.active_object
        g.data.materials.append(_m("bar_ok" if k != 1 else "bar_mid", emission=3.0))
        glow.append(g)
    papers = [at + Vector(p) for p in ((-0.95, 0, 1.45), (-0.5, 0, 1.4), (0, -0.2, 1.0), (0.5, 0, 0.9), (1.05, 0, 0.7))]
    return (shapes._join(_placed(body, at), (0, 0, 0), "ai_generator"),
            shapes._join(_placed(glow, at), (0, 0, 0), "ai_generator_glow"), papers)


def small_landmark(kind, at=(0, 0, 0)):
    """Secondary projects: a small, readable object each. Returns (body, glow)."""
    at = Vector(at)
    steel, dark, concrete = _m("steel"), _m("dark_steel"), _m("concrete")
    body, glow = [shapes.beveled_box(1.3, 0.08, 1.3, 0.03, _m("slab"), "pad", (0, 0, 0))], []
    if kind == "research-assistant":  # a lab dome with a beaker glowing inside
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.55, location=(0, 0, 0.08))
        dome = bpy.context.active_object
        dome.scale = (1, 1, 0.8)
        dome.data.materials.append(_m("glass_dark"))
        body.append(dome)
        glow.append(shapes.beveled_box(0.14, 0.3, 0.14, 0.03, _m("bar_ok", emission=3.0), "beaker", (0, 0, 0.1)))
    elif kind == "meeting-notes":  # a studio microphone and a waveform screen
        body += [shapes.beveled_box(0.04, 0.9, 0.04, 0.0, steel, "stand", (-0.25, 0, 0.08)),
                 shapes.beveled_box(0.14, 0.24, 0.14, 0.06, dark, "mic", (-0.25, 0, 0.95)),
                 shapes.beveled_box(0.7, 0.45, 0.05, 0.02, dark, "screen", (0.25, 0.1, 0.4))]
        for i in range(9):
            h = 0.06 + 0.25 * abs(math.sin(i * 1.3))
            glow.append(shapes.beveled_box(0.04, h, 0.01, 0.0, _m("holo", emission=3.0), "wave", (0.02 + i * 0.06, 0.07, 0.62 - h / 2)))
    elif kind == "company-bot":  # a kiosk with a chat bubble
        body.append(shapes.beveled_box(0.5, 1.1, 0.35, 0.06, concrete, "kiosk", (0, 0, 0.08)))
        glow += [shapes.beveled_box(0.38, 0.32, 0.01, 0.0, _m("holo", emission=2.5), "face", (0, -0.18, 0.7)),
                 shapes.beveled_box(0.5, 0.3, 0.04, 0.08, _m("bar_ok", emission=2.0), "bubble", (0.35, -0.1, 1.35))]
    elif kind == "price-search":  # warehouse shelves with boxes and a scanner beam
        for x in (-0.35, 0.35):
            body.append(shapes.beveled_box(0.5, 1.0, 0.35, 0.0, steel, "shelf", (x, 0.2, 0.08)))
            for z in (0.3, 0.6, 0.9):
                body.append(shapes.beveled_box(0.18, 0.16, 0.2, 0.02, _m("strata_b"), "box", (x - 0.12, 0.05, z)))
                body.append(shapes.beveled_box(0.18, 0.16, 0.2, 0.02, _m("strata_a"), "box", (x + 0.12, 0.05, z)))
        glow.append(shapes.beveled_box(1.1, 0.01, 0.02, 0.0, _m("bar_hot", emission=3.0), "scan", (0, -0.05, 0.75)))
    elif kind == "erp-agents":  # three little agent robots at a shared console
        body.append(shapes.beveled_box(1.0, 0.4, 0.3, 0.03, dark, "console", (0, 0.25, 0.08)))
        for k in range(3):
            x = -0.35 + k * 0.35
            body.append(shapes.beveled_box(0.2, 0.28, 0.2, 0.06, concrete, "agent", (x, -0.15, 0.08)))
            glow.append(shapes.beveled_box(0.12, 0.03, 0.01, 0.0, _m("holo", emission=4.0), "eyes", (x, -0.26, 0.28)))
    else:  # youth-hackathon: a small stage with a banner and a lit trophy
        body += [shapes.beveled_box(1.2, 0.2, 0.8, 0.03, _m("dark_steel"), "stage", (0, 0, 0.08)),
                 shapes.beveled_box(0.05, 1.0, 0.05, 0.0, steel, "pole", (-0.55, 0.35, 0.28)),
                 shapes.beveled_box(0.05, 1.0, 0.05, 0.0, steel, "pole", (0.55, 0.35, 0.28)),
                 shapes.beveled_box(1.1, 0.35, 0.02, 0.0, _m("bar_mid"), "banner", (0, 0.35, 0.9))]
        glow.append(shapes.beveled_box(0.14, 0.25, 0.14, 0.05, _m("bar_mid", emission=3.0), "trophy", (0, 0, 0.28)))
    return (shapes._join(_placed(body, at), (0, 0, 0), f"ai_{kind}"), shapes._join(_placed(glow, at), (0, 0, 0), f"ai_{kind}_glow"))
