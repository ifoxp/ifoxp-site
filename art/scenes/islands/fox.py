"""The fox guide: an original low-poly fox, about 0.6 m long, in faceted
orange with a white chest and tail tip and dark paws. Its parts are separate
objects named for the runtime (fox_leg_fl, fox_leg_fr, fox_leg_bl,
fox_leg_br, fox_tail, fox_head) under an empty `fox`, each with its origin at
its joint so the browser can swing it. Nose to -y."""
import math

import bmesh
import bpy
from mathutils import Vector

from lib import palette, roles, shapes

ORANGE, WHITE, DARK = "#e8742a", "#f3ece2", "#2a1d1a"


def _mat(name, hex_colour):
    key = f"fox_{name}"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = palette.srgb_to_linear(hex_colour)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    return m


def _wedge(w0, h0, w1, h1, length, mat, name):
    """A tapered box along -y: (w0, h0) at y=0, (w1, h1) at y=-length."""
    bm = bmesh.new()
    rings = []
    for y, w, h in ((0.0, w0, h0), (-length, w1, h1)):
        rings.append([bm.verts.new((sx * w / 2, y, sz * h / 2)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    a, b = rings
    for i in range(4):
        bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def fox(at=(0, 0, 0), parent=None):
    orange, white, dark = _mat("orange", ORANGE), _mat("white", WHITE), _mat("dark", DARK)
    root = bpy.data.objects.new("fox", None)
    bpy.context.collection.objects.link(root)
    roles.name(root, "fox")
    root.location = at
    if parent is not None:
        root.parent = parent

    body = _wedge(0.2, 0.2, 0.17, 0.18, 0.42, orange, "fox_body_mesh")
    body.location = (0, 0.21, 0.32)
    chest = shapes.beveled_box(0.12, 0.12, 0.06, 0.02, white, "fox_chest", (0, -0.2, 0.24))
    torso = shapes._join([body, chest], (0, 0, 0), "fox_body")
    torso.parent = root

    head = bpy.data.objects.new("fox_head", None)
    bpy.context.collection.objects.link(head)
    roles.name(head, "fox_head")
    head.parent = root
    head.location = (0, -0.22, 0.42)
    skull = _wedge(0.17, 0.15, 0.13, 0.12, 0.14, orange, "skull")
    snout = _wedge(0.1, 0.08, 0.03, 0.04, 0.12, white, "snout")
    snout.location = (0, -0.14, -0.02)
    nose = shapes.beveled_box(0.035, 0.03, 0.03, 0.01, dark, "nose", (0, -0.26, -0.02))
    parts = [skull, snout, nose]
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.045, depth=0.11, location=(sx * 0.05, -0.04, 0.11))
        ear = bpy.context.active_object
        ear.data.materials.append(orange)
        parts.append(ear)
        parts.append(shapes.beveled_box(0.02, 0.02, 0.01, 0.0, dark, "eye", (sx * 0.045, -0.135, 0.025)))
    face = shapes._join(parts, (0, 0, 0), "fox_face")
    face.parent = head

    for name, x, y in (("fl", -0.065, -0.14), ("fr", 0.065, -0.14), ("bl", -0.065, 0.14), ("br", 0.065, 0.14)):
        pivot = bpy.data.objects.new(f"fox_leg_{name}", None)
        bpy.context.collection.objects.link(pivot)
        roles.name(pivot, f"fox_leg_{name}")
        pivot.parent = root
        pivot.location = (x, y, 0.26)
        leg = shapes.beveled_box(0.05, 0.22, 0.05, 0.01, orange, f"leg_{name}", (0, 0, -0.26))
        paw = shapes.beveled_box(0.055, 0.05, 0.065, 0.01, dark, f"paw_{name}", (0, -0.005, -0.26))
        shapes._join([leg, paw], (0, 0, 0), f"fox_legmesh_{name}").parent = pivot

    tail = bpy.data.objects.new("fox_tail", None)
    bpy.context.collection.objects.link(tail)
    roles.name(tail, "fox_tail")
    tail.parent = root
    tail.location = (0, 0.22, 0.36)
    brush = _wedge(0.07, 0.07, 0.14, 0.13, 0.26, orange, "brush")
    brush.rotation_euler = (math.radians(200), 0, 0)
    tip = _wedge(0.14, 0.13, 0.04, 0.04, 0.1, white, "tip")
    tip.rotation_euler = (math.radians(200), 0, 0)
    tip.location = Vector((0, 0.244, 0.089))  # the brush's far end
    shapes._join([brush, tip], (0, 0, 0), "fox_brush").parent = tail
    return root
