"""Procedural building blocks shared by every island.

Each function returns objects linked to the active collection. Shapes are
chunky and bevelled so they read at the overview's distance, and flat-shaded
so the baked light shows their facets."""
import math
import random

import bmesh
import bpy
from mathutils import Vector


def _link(obj):
    bpy.context.collection.objects.link(obj)
    return obj


def _from_bmesh(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = False
    return _link(bpy.data.objects.new(name, me))


def _apply_all(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def rock_base(radius, seed, top_mat, rock_mat, name="rock", band_mat=None):
    """The floating-rock silhouette every island shares: a flat top and a
    faceted underside about 1.7 x radius deep, with strata bands. The seed
    varies the facets and the noise only, never the overall shape."""
    from mathutils import noise as _noise
    rnd = random.Random(seed)
    bm = bmesh.new()
    n = 18
    rings = [  # (z as a fraction of radius, radius factor, jitter)
        (0.0, 1.0, 0.0), (-0.05, 1.03, 0.02), (-0.18, 0.95, 0.06), (-0.4, 0.8, 0.1),
        (-0.68, 0.6, 0.14), (-1.0, 0.4, 0.16), (-1.32, 0.2, 0.18),
    ]
    verts = []
    for k, (zf, f, jit) in enumerate(rings):
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n + (rnd.uniform(-0.1, 0.1) if jit else 0)
            nz = _noise.noise(Vector((math.cos(a) * 2 + seed, math.sin(a) * 2, k * 0.7))) if jit else 0
            r = radius * f * (1 + jit * nz + rnd.uniform(-jit, jit) * 0.5)
            z = zf * radius + (rnd.uniform(-0.25, 0.25) if jit else 0)
            if k == 1:
                z = -0.35
            row.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        verts.append(row)
    tip = bm.verts.new((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), -1.7 * radius))
    top = bm.faces.new(verts[0])
    top.material_index = 0
    for k in range(len(verts) - 1):
        for i in range(n):
            f = bm.faces.new((verts[k][i], verts[k][(i + 1) % n], verts[k + 1][(i + 1) % n], verts[k + 1][i]))
            f.material_index = 0 if k == 0 else (2 if band_mat is not None and k % 2 == 0 else 1)
    for i in range(n):
        f = bm.faces.new((verts[-1][i], verts[-1][(i + 1) % n], tip))
        f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mats = [top_mat, rock_mat] + ([band_mat] if band_mat is not None else [])
    return _from_bmesh(name, bm, mats)


def beveled_box(w, h, d, bevel=0.06, mat=None, name="box", location=(0, 0, 0)):
    """A box standing on its base (origin at the bottom centre)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * w, v.co.y * d, v.co.z * h + h / 2))
    obj = _from_bmesh(name, bm, [mat] if mat else [])
    if bevel > 0:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
        _apply_all(obj)
    obj.location = location
    return obj


def voxel_tree(height, seed, mats, location=(0, 0, 0), name="tree"):
    """Trunk and stacked leaf cubes; mats = (trunk, leaves)."""
    rnd = random.Random(seed)
    parts = [beveled_box(0.35, height * 0.45, 0.35, 0.03, mats[0], f"{name}_trunk")]
    s = height * 0.42
    z = height * 0.38
    for k in range(rnd.choice((2, 3))):
        leaf = beveled_box(s, s, s, 0.05, mats[1], f"{name}_leaf{k}")
        leaf.location = (rnd.uniform(-0.15, 0.15) * s, rnd.uniform(-0.15, 0.15) * s, z)
        z += s * 0.62
        s *= 0.72
        parts.append(leaf)
    return _join(parts, location, name)


def _join(objs, location, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.location = Vector(obj.location) + Vector(location)
    return obj


def monolith(h, mat_body, mat_emit, location=(0, 0, 0), name="monolith"):
    """A server monolith and its glowing strip; returns (body, strip)."""
    body = beveled_box(1.2, h, 1.2, 0.06, mat_body, name, location)
    strip = beveled_box(0.14, h * 0.8, 0.06, 0.0, mat_emit, f"{name}_strip",
                        (location[0], location[1] - 0.63, location[2] + h * 0.1))
    return body, strip


def turbine(height, mat, location=(0, 0, 0), facing_deg=0.0, name="turbine"):
    """A wind turbine; returns (tower, rotor). The rotor's origin is the hub and
    its local z is the rotor axis, so spinning it about z turns the blades."""
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.32, radius2=0.16, depth=height,
                                    location=(location[0], location[1], location[2] + height / 2))
    tower = bpy.context.active_object
    tower.name = f"{name}_tower"
    tower.data.materials.append(mat)
    nacelle = beveled_box(0.5, 0.45, 1.1, 0.05, mat, f"{name}_nacelle",
                          (location[0], location[1], location[2] + height - 0.1))
    tower = _join([tower, nacelle], (0, 0, 0), f"{name}_tower")

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.28)
    for k in range(3):
        a = 2 * math.pi * k / 3
        blade = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        for v in blade:
            # blade: long in its own radial direction, thin and slightly twisted
            x, y, z = v.co.x * 0.32, (v.co.y + 0.5) * height * 0.45, v.co.z * 0.08
            v.co = Vector((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z))
    rotor = _from_bmesh(name + "_rotor", bm, [mat])
    hub = Vector(location) + Vector((0, 0, height + 0.12))
    facing = math.radians(facing_deg)
    hub += Vector((math.sin(facing), -math.cos(facing), 0)) * 0.62
    rotor.location = hub
    rotor.rotation_euler = (math.radians(90), 0, facing)
    return tower, rotor


def solar_panel(w, d, tilt_deg, mat_frame, mat_cells, location=(0, 0, 0), name="panel"):
    post = beveled_box(0.12, 0.7, 0.12, 0.0, mat_frame, f"{name}_post")
    frame = beveled_box(w, 0.08, d, 0.02, mat_frame, f"{name}_frame", (0, 0, 0.7))
    cells = beveled_box(w * 0.94, 0.03, d * 0.92, 0.0, mat_cells, f"{name}_cells", (0, 0, 0.78))
    for o in (frame, cells):
        o.rotation_euler = (math.radians(tilt_deg), 0, 0)
    return _join([post, frame, cells], location, name)


def pylon(height, mat, location=(0, 0, 0), name="pylon"):
    """A lattice power pylon built from edges and thickened with Skin."""
    bm = bmesh.new()
    def leg(sx, sy, z):
        w = 1.1 - 0.75 * (z / height)
        return (sx * w, sy * w, z)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    levels = [height * t for t in (0, 0.22, 0.44, 0.66, 0.85, 1.0)]
    grid = [[bm.verts.new(leg(sx, sy, z)) for sx, sy in corners] for z in levels]
    for k, row in enumerate(grid):
        for i in range(4):
            bm.edges.new((row[i], row[(i + 1) % 4]))
            if k:
                bm.edges.new((grid[k - 1][i], row[i]))
                bm.edges.new((grid[k - 1][i], row[(i + 1) % 4]))
    arm_z = height * 0.85
    for side in (-1, 1):
        tip = bm.verts.new((side * 2.4, 0, arm_z))
        bm.edges.new((tip, grid[4][1 if side > 0 else 0]))
        bm.edges.new((tip, grid[4][2 if side > 0 else 3]))
    peak = bm.verts.new((0, 0, height + 0.8))
    for v in grid[-1]:
        bm.edges.new((v, peak))
    obj = _from_bmesh(name, bm, [mat])
    skin = obj.modifiers.new("skin", "SKIN")
    for v in obj.data.skin_vertices[0].data:
        v.radius = (0.05, 0.05)
    dec = obj.modifiers.new("thin", "DECIMATE")
    dec.ratio = 0.3  # a lattice of thin struts reads the same with a third of the faces
    _apply_all(obj)
    for p in obj.data.polygons:
        p.use_smooth = False
    obj.location = location
    return obj


def pylon_arm_tips(pylon_obj, height):
    """World positions of the two wire attachment points of a pylon."""
    base = Vector(pylon_obj.location)
    return [base + Vector((s * 2.4, 0, height * 0.85 - 0.1)) for s in (-1, 1)]


def catenary(a, b, sag, n):
    """Points on a true catenary between a and b, sagging by `sag` at the middle."""
    a, b = Vector(a), Vector(b)
    k = 2.2
    ch = math.cosh(k / 2) - 1
    pts = []
    for i in range(n + 1):
        t = i / n
        p = a.lerp(b, t)
        p.z -= sag * (1 - (math.cosh(k * (t - 0.5)) - 1) / ch)
        pts.append(p)
    return pts


def rope(points, radius, mat, name="rope"):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 1
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for sp, p in zip(spline.points, points):
        sp.co = (p.x, p.y, p.z, 1)
    obj = _link(bpy.data.objects.new(name, curve))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.view_layer.objects.active
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = False
    return obj


def portal(radius, mat_ring, mat_core, location=(0, 0, 0), name="portal"):
    """An upright ring and its dark core; returns (ring, core)."""
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=radius * 0.11,
                                     major_segments=32, minor_segments=8, location=location,
                                     rotation=(math.radians(90), 0, 0))
    ring = bpy.context.active_object
    ring.name = name + "_ring"
    ring.data.materials.append(mat_ring)
    bpy.ops.mesh.primitive_circle_add(vertices=32, radius=radius * 0.9, fill_type="NGON",
                                      location=location, rotation=(math.radians(90), 0, 0))
    core = bpy.context.active_object
    core.name = name + "_core"
    core.data.materials.append(mat_core)
    return ring, core


def rune_ring(radius, mat_emit, location=(0, 0, 0), name="runes"):
    """A flat glowing circle on the ground with rune blocks around it."""
    parts = []
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=0.07, major_segments=40,
                                     minor_segments=4, location=(0, 0, 0.04))
    t = bpy.context.active_object
    t.scale = (1, 1, 0.3)
    t.data.materials.append(mat_emit)
    parts.append(t)
    for k in range(8):
        a = 2 * math.pi * k / 8
        b = beveled_box(0.22, 0.05, 0.5, 0.0, mat_emit, f"{name}_r{k}",
                        (math.cos(a) * radius * 0.78, math.sin(a) * radius * 0.78, 0.0))
        b.rotation_euler = (0, 0, a)
        parts.append(b)
    return _join(parts, location, name)


def track(points, width, mat, name="track"):
    """A flat closed ribbon along points (a race track)."""
    bm = bmesh.new()
    n = len(points)
    left, right = [], []
    for i in range(n):
        p0, p1 = Vector(points[i - 1]), Vector(points[(i + 1) % n])
        t = (p1 - p0).normalized()
        side = Vector((-t.y, t.x, 0)) * (width / 2)
        p = Vector(points[i])
        left.append(bm.verts.new(p + side))
        right.append(bm.verts.new(p - side))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((left[i], left[j], right[j], right[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _from_bmesh(name, bm, [mat])
