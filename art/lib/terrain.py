"""Island volume: heightfields and voxel columns on the flat rock top, plus the
features that hang under an island. Height and material come from functions,
so each island shapes its own land (a flat city, rocky terraces, voxel peaks)
with the same code."""
import math
import random

import bmesh
import bpy
from mathutils import Vector, noise


def _obj(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def fbm(x, y, seed=0, octaves=4):
    """Smooth noise in roughly -1..1."""
    v, amp, freq = 0.0, 1.0, 1.0
    for _ in range(octaves):
        v += amp * noise.noise(Vector((x * freq + seed * 13.1, y * freq - seed * 7.7, seed * 3.3)))
        amp *= 0.5
        freq *= 2.0
    return v


def heightfield(radius, cell, h_fn, mat_fn, mats, name="terrain"):
    """A faceted surface over the disc. h_fn(x, y) gives height; mat_fn(z,
    slope) picks a material index per triangle. The rim is pinned to 0 so the
    land meets the rock top."""
    bm = bmesh.new()
    n = int(2 * radius / cell) + 1
    grid = {}
    for i in range(n):
        for j in range(n):
            x, y = -radius + i * cell, -radius + j * cell
            d = math.hypot(x, y)
            if d > radius + cell:
                continue
            rim = max(0.0, min(1.0, (radius - d) / (cell * 1.5)))
            grid[(i, j)] = bm.verts.new((x, y, h_fn(x, y) * rim))
    for i in range(n - 1):
        for j in range(n - 1):
            q = [grid.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if None in q:
                continue
            if max(math.hypot(v.co.x, v.co.y) for v in q) > radius:
                continue
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                f = bm.faces.new(tri)
                f.normal_update()
                if f.normal.z < 0:  # land always faces the sky
                    f.normal_flip()
                zc = sum(v.co.z for v in tri) / 3
                slope = 1 - abs(f.normal.z)
                f.material_index = mat_fn(zc, slope)
    # no recalc_face_normals here: on an open surface it can flip the lot down
    return _obj(name, bm, mats)


def voxel_columns(radius, cell, step, h_fn, top_fn, side_mat, mats, name="voxels"):
    """Stacked cube columns, Minecraft-like: heights snap to `step`; only faces
    that can be seen are built. top_fn(z) picks the top material index;
    side_mat is the index for every side face."""
    bm = bmesh.new()
    n = int(2 * radius / cell)
    hmap = {}
    for i in range(n):
        for j in range(n):
            x, y = -radius + (i + 0.5) * cell, -radius + (j + 0.5) * cell
            if math.hypot(x, y) > radius - cell * 0.3:
                continue
            hmap[(i, j)] = max(0.0, round(h_fn(x, y) / step) * step)
    for (i, j), h in hmap.items():
        if h <= 0:
            continue
        x0, y0 = -radius + i * cell, -radius + j * cell
        x1, y1 = x0 + cell, y0 + cell
        top = bm.faces.new([bm.verts.new(p) for p in ((x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h))])
        top.material_index = top_fn(h)
        for (di, dj), (a, b) in (((1, 0), ((x1, y0), (x1, y1))), ((-1, 0), ((x0, y1), (x0, y0))),
                                  ((0, 1), ((x1, y1), (x0, y1))), ((0, -1), ((x0, y0), (x1, y0)))):
            nh = hmap.get((i + di, j + dj), 0.0)
            if nh >= h:
                continue
            f = bm.faces.new([bm.verts.new(p) for p in ((a[0], a[1], nh), (b[0], b[1], nh), (b[0], b[1], h), (a[0], a[1], h))])
            f.material_index = side_mat
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _obj(name, bm, mats)
    obj["hmap"] = 1
    return obj, hmap


def column_height(hmap, radius, cell, x, y):
    i, j = int((x + radius) / cell), int((y + radius) / cell)
    return hmap.get((i, j), 0.0)


def depth_under(radius, rho):
    """How far below the top the rock surface is at distance rho (rock_base shape)."""
    return 1.7 * radius * max(0.0, 1 - rho / radius) ** 1.1 + 0.35


def hanging_columns(radius, n, seed, mat, name="hang"):
    """Hex basalt columns hanging point-down from the underside."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    for k in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        rho = radius * rnd.uniform(0.25, 0.8)
        cx, cy = rho * math.cos(a), rho * math.sin(a)
        r = rnd.uniform(0.35, 0.6)
        top = -0.5
        bottom = -depth_under(radius, rho) - rnd.uniform(0.6, 2.4)
        ring_t = [bm.verts.new((cx + r * math.cos(t), cy + r * math.sin(t), top)) for t in [i * math.pi / 3 for i in range(6)]]
        ring_b = [bm.verts.new((cx + r * 0.75 * math.cos(t), cy + r * 0.75 * math.sin(t), bottom)) for t in [i * math.pi / 3 for i in range(6)]]
        tip = bm.verts.new((cx, cy, bottom - r * 0.9))
        for i in range(6):
            bm.faces.new((ring_t[i], ring_t[(i + 1) % 6], ring_b[(i + 1) % 6], ring_b[i]))
            bm.faces.new((ring_b[i], ring_b[(i + 1) % 6], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, [mat])


def crystals(radius, n, seed, mat, name="crystals", min_rho=0.2, max_rho=0.75):
    """Clusters of long crystals pointing down from the underside."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    for k in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        rho = radius * rnd.uniform(min_rho, max_rho)
        base = Vector((rho * math.cos(a), rho * math.sin(a), -depth_under(radius, rho) + 0.4))
        for c in range(rnd.choice((2, 3, 4))):
            length = rnd.uniform(1.0, 3.2)
            w = length * rnd.uniform(0.12, 0.2)
            tilt = Vector((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), -1)).normalized()
            off = Vector((rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0))
            p0 = base + off
            p1 = p0 + tilt * length
            side = tilt.orthogonal().normalized()
            side2 = tilt.cross(side)
            mid = p0 + tilt * length * 0.25
            ring = [bm.verts.new(mid + (side * math.cos(t) + side2 * math.sin(t)) * w) for t in [i * math.pi / 3 for i in range(6)]]
            top = bm.verts.new(p0 - tilt * 0.2)
            tip = bm.verts.new(p1)
            for i in range(6):
                bm.faces.new((ring[i], ring[(i + 1) % 6], tip))
                bm.faces.new((ring[(i + 1) % 6], ring[i], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, [mat])


def strip(points, width, mat, name="strip", up=False):
    """An open ribbon along points: lying flat, or standing (up=True, a curtain
    such as a waterfall)."""
    bm = bmesh.new()
    left, right = [], []
    n = len(points)
    for i, p in enumerate(points):
        p = Vector(p)
        if up:
            off = Vector((0, 0, 0))
            t = (Vector(points[min(i + 1, n - 1)]) - Vector(points[max(i - 1, 0)])).normalized()
            side = t.cross(Vector((0, 0, 1)))
            if side.length < 1e-3:
                side = Vector((1, 0, 0))
            side = side.normalized() * (width / 2)
        else:
            t = (Vector(points[min(i + 1, n - 1)]) - Vector(points[max(i - 1, 0)])).normalized()
            side = Vector((-t.y, t.x, 0)).normalized() * (width / 2)
            off = Vector((0, 0, 0))
        left.append(bm.verts.new(p + side + off))
        right.append(bm.verts.new(p - side + off))
    for i in range(n - 1):
        bm.faces.new((left[i], left[i + 1], right[i + 1], right[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, [mat])
