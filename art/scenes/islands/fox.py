"""The fox guide, chibi style: a big round head with large ears and big
glossy eyes, a small soft body, stubby paws and a huge fluffy tail with a
cream tip. It flies by magic: a glowing ring under it and a little star
charm on its chest (the runtime adds the sparkles and the float).

Parts are separate objects under the empty `fox`, each hung on an empty
pivot so the browser can move it: fox_head (with fox_ear_l / fox_ear_r),
fox_tail, fox_leg_fl / fr / bl / br (the paws), fox_charm (glows) and
fox_ring (the magic ring, glows). Nose to -y; about 0.75 m tall."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from lib import palette, roles

ORANGE, DEEP, CREAM, DARK, EYE_HI = "#f28a3a", "#d9652a", "#fff1dc", "#2b1d22", "#ffffff"
MAGIC = "#8ff7ff"


def _mat(name, hex_colour, emission=0.0, rough=0.6):
    key = f"fox_{name}"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = palette.srgb_to_linear(hex_colour)
    b.inputs["Roughness"].default_value = rough
    if emission:
        b.inputs["Emission Color"].default_value = palette.srgb_to_linear(hex_colour)
        b.inputs["Emission Strength"].default_value = emission
    return m


def _obj(name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def _blob(name, radius, scale, mat, at=(0, 0, 0), subdiv=3):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal(Vector((*scale, 1.0))), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(at), verts=bm.verts)
    return _obj(name, bm, mat)


def _pivot(name, parent, at):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    roles.name(e, name)
    e.parent = parent
    e.location = at
    return e


def _join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    return o


def _cone(name, r, h, mat, segs=8, at=(0, 0, 0), squash=(1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=0.0, depth=h,
                          matrix=Matrix.Translation((0, 0, h / 2)))
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal(Vector((squash[0], squash[1], 1, 1))), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(at), verts=bm.verts)
    return _obj(name, bm, mat)


def _ear(side, orange, cream, dark):
    """A pointed triangular ear: orange outside, cream inside, a dark tip."""
    outer = _cone("ear_o", 0.11, 0.24, orange, squash=(1.0, 0.45))
    inner = _cone("ear_i", 0.07, 0.17, cream, squash=(1.0, 0.3), at=(0, -0.022, 0.01))
    tip = _cone("ear_t", 0.04, 0.07, dark, squash=(1.0, 0.45), at=(0, 0, 0.17))
    ear = _join([outer, inner, tip], "fox_ear_mesh_" + ("l" if side < 0 else "r"))  # fox_: kept out of the island bake
    ear.rotation_euler = (math.radians(-6), math.radians(14 * side), 0)
    return ear


def _tail(orange, cream):
    """One big fluffy brush swept back and up: a loft of rings along an arc,
    thick in the middle and tapering to a cream point."""
    bm = bmesh.new()
    rings, n, segs = [], 14, 12
    for k in range(n + 1):
        t = k / n
        a = math.radians(-10 + 110 * t)
        c = Vector((0, 0.34 * math.sin(math.radians(80) * t) + 0.05, 0.36 * (1 - math.cos(a)) * 0.9 + 0.02 * t))
        c = Vector((0, 0.05 + 0.3 * t, 0.02 + 0.42 * t * t))
        r = 0.035 + 0.15 * math.sin(math.pi * t) ** 0.8 * (1 - 0.25 * t)
        if k == n:
            r = 0.001
        d = Vector((0, 0.3, 0.84 * t + 0.001)).normalized()
        side = d.cross(Vector((1, 0, 0))).normalized()
        rings.append([bm.verts.new(c + (Vector((1, 0, 0)) * math.cos(u) + side * math.sin(u)) * r)
                      for u in (2 * math.pi * i / segs for i in range(segs))])
    for k, (r0, r1) in enumerate(zip(rings, rings[1:])):
        for i in range(segs):
            f = bm.faces.new((r0[i], r0[(i + 1) % segs], r1[(i + 1) % segs], r1[i]))
            f.material_index = 1 if k >= n - 4 else 0
    bm.faces.new(rings[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("fox_tail_mesh")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(orange)
    me.materials.append(cream)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("fox_tail_mesh", me)
    bpy.context.collection.objects.link(o)
    return o


def fox(at=(0, 0, 0), parent=None):
    """A chibi fox standing upright like a little person: a big head, a small
    body, two arms with paws that can hold and point, two short legs, a huge
    tail. Pivots (empties, so the runtime can pose it): fox_body (hips: lean,
    sit), fox_head, fox_ear_l/r, fox_arm_l/r (shoulders), fox_leg_l/r (hips),
    fox_tail, fox_charm, fox_ring. About 0.9 m tall; nose to -y."""
    orange, deep, cream = _mat("orange", ORANGE), _mat("deep", DEEP), _mat("cream", CREAM)
    dark, hi = _mat("dark", DARK, rough=0.25), _mat("eyehi", EYE_HI, emission=2.0)
    magic = _mat("magic", MAGIC, emission=5.0)

    root = bpy.data.objects.new("fox", None)
    bpy.context.collection.objects.link(root)
    roles.name(root, "fox")
    root.location = at
    if parent is not None:
        root.parent = parent

    hips = _pivot("fox_body", root, (0, 0, 0.22))
    torso = _join([_blob("torso", 0.15, (0.95, 0.85, 1.25), orange, at=(0, 0, 0.14)),
                   _blob("belly", 0.11, (0.8, 0.45, 1.05), cream, at=(0, -0.075, 0.12))], "fox_torso")
    torso.parent = hips

    head = _pivot("fox_head", hips, (0, 0, 0.32))
    skull = _blob("skull", 0.23, (1.12, 0.98, 0.95), orange, at=(0, 0, 0.17))
    cheeks = _blob("cheeks", 0.17, (1.25, 0.7, 0.62), cream, at=(0, -0.11, 0.1))
    snout = _blob("snout", 0.08, (0.85, 1.6, 0.7), cream, at=(0, -0.23, 0.1))
    nose = _blob("nose", 0.032, (1.3, 0.9, 0.9), dark, at=(0, -0.35, 0.12), subdiv=2)
    parts = [skull, cheeks, snout, nose]
    for sgn in (-1, 1):
        parts.append(_blob("eye", 0.052, (0.85, 0.5, 1.15), dark, at=(sgn * 0.095, -0.2, 0.2), subdiv=2))
        parts.append(_blob("glint", 0.016, (1, 0.5, 1), hi, at=(sgn * 0.095 - 0.012, -0.228, 0.225), subdiv=1))
        parts.append(_blob("blush", 0.03, (1.2, 0.4, 0.7), deep, at=(sgn * 0.16, -0.17, 0.11), subdiv=1))
    _join(parts, "fox_face").parent = head
    for sgn, side in ((-1, "l"), (1, "r")):
        ear_pivot = _pivot(f"fox_ear_{side}", head, (sgn * 0.12, 0.02, 0.33))
        _ear(sgn, orange, cream, dark).parent = ear_pivot

    for sgn, side in ((-1, "l"), (1, "r")):
        shoulder = _pivot(f"fox_arm_{side}", hips, (sgn * 0.15, -0.01, 0.26))
        arm = _blob(f"arm_{side}", 0.045, (0.9, 0.9, 2.3), orange, at=(0, 0, -0.09), subdiv=2)
        paw = _blob(f"hand_{side}", 0.048, (1.0, 1.0, 0.95), cream, at=(0, -0.01, -0.2), subdiv=2)
        _join([arm, paw], f"fox_armmesh_{side}").parent = shoulder
        hip = _pivot(f"fox_leg_{side}", hips, (sgn * 0.07, 0.0, 0.02))
        leg = _blob(f"leg_{side}", 0.055, (1.0, 1.0, 1.6), orange, at=(0, 0, -0.08), subdiv=2)
        foot = _blob(f"foot_{side}", 0.06, (1.0, 1.5, 0.6), dark, at=(0, -0.03, -0.17), subdiv=2)
        _join([leg, foot], f"fox_legmesh_{side}").parent = hip

    tail = _pivot("fox_tail", hips, (0, 0.12, 0.02))
    _tail(orange, cream).parent = tail

    charm = _pivot("fox_charm", hips, (0, -0.14, 0.2))
    bm = bmesh.new()
    star = []
    for k in range(10):
        r = 0.04 if k % 2 == 0 else 0.018
        a = math.pi / 2 + k * math.pi / 5
        star.append(bm.verts.new((r * math.cos(a), 0, r * math.sin(a))))
    bm.faces.new(star)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.015)
    _obj("emit_fox_charm", bm, magic, smooth=False).parent = charm

    ring = _pivot("fox_ring", root, (0, 0, -0.02))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.26, minor_radius=0.012, major_segments=40, minor_segments=4)
    torus = bpy.context.active_object
    torus.name = "emit_fox_ring"
    torus.data.materials.append(magic)
    torus.parent = ring
    return root
