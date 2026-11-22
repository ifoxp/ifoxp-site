"""The Games & creativity island: a world of blocks at dusk, crumbling into
the sky. Every part of it is cubes, the underside too: grass over dirt over
banded stone with ore, breaking off at the edge into loose blocks that drift
under the island. On it, a landmark per project: the portal (the spell
mod), the learning-car track (the racing model), the jam trophies (7th and
3rd), and the workshop with its chest stack (the Minecraft mods). A glowing
river springs from the side hill, steps down the terraces and falls off the
edge into the clouds.

Builds its own base (OWN_BASE), so the overview skips the shared rock."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from lib import roles, shapes, terrain, voxel
from scenes.islands import games_kit as kit

OWN_BASE = True
C = 0.5  # the island's cube; props use kit.B, half of it
PORTAL = Vector((0.0, 1.0, 0.0))
WORKSHOP = Vector((3.5, -0.75, 0.0))
# the sky track's control points (x, y, z m; z 0 is the lawn): a loop in front
# of the island, into the left cliff, through a tunnel under the mountain, out
# of the right cliff
SKY_TRACK = [(-6.0, 2.0, -1.0), (0.0, 2.2, -1.0), (6.0, 2.2, -1.0), (8.3, 1.2, 0.4), (9.5, -1.8, 3.2),
             (7.6, -6.2, 2.6), (3.0, -8.9, 1.5), (-2.0, -9.2, 2.0), (-6.4, -7.6, 3.6), (-9.2, -3.6, 2.2),
             (-9.0, 0.2, 0.0), (-7.8, 1.6, -0.9)]
RIVER = [(-2.6, 1.7), (-2.3, 0.6), (-2.8, -0.4), (-4.2, -0.9), (-5.6, -1.0), (-7.8, -1.1)]
# areas the crumbling edge must leave whole: (x0, y0, x1, y1)
KEEP = [(2.9, -1.1, 6.6, 0.9), (-3.9, -4.9, -0.6, -3.0)]
GRASS, GRASS_B, DIRT, STONE, STONE_B, DEEP, SNOW, GOLD, CRYSTAL, SAND = range(10)
# footpaths from the two bridge landings to the portal
PATHS = [[(4.6, -5.3), (5.3, -2.0), (4.0, -1.5), (1.6, -1.2), (0.0, -0.8)],
         [(-3.9, -5.5), (-2.3, -5.0), (-0.6, -4.6), (-0.4, -2.2), (0.0, -0.8)]]


def _gauss(dx, dy, sx, sy):
    return math.exp(-((dx / sx) ** 2 + (dy / sy) ** 2))


def _rim(theta):
    """The island's outline: a lumpy circle, never closer than 6.7 m."""
    n = terrain.fbm(math.cos(theta) * 1.4, math.sin(theta) * 1.4, 5, 3)
    return 6.7 + 0.75 * (0.5 + 0.5 * max(-1.0, min(1.0, n)))


def _surface(x, y):
    """Ground height in cubes above the valley floor."""
    if y < -0.6 or math.hypot(x - PORTAL.x, y - PORTAL.y + 0.2) < 3.1:
        return 0
    if 2.8 < x < 6.8 and -1.2 < y < 1.0:
        return 0
    peak = 13.5 * _gauss(x - 0.4, y - 3.4, 2.1, 1.7)
    side = 8.5 * _gauss(x + 3.3, y - 2.2, 1.6, 1.4)
    knoll = 4.5 * _gauss(x - 4.6, y - 2.4, 1.3, 1.0)
    h = max(peak, side, knoll) + 1.3 * terrain.fbm(x * 0.45, y * 0.45, 4)
    return max(0, int(round(h)))


def _depth(x, y, rim):
    t = max(0.0, 1 - math.hypot(x, y) / rim)
    return max(1, int(round(2 + 17 * t ** 1.2 + 2.0 * terrain.fbm(x * 0.5, y * 0.5, 8))))


def _layer(k, s, d, rnd):
    depth = s - 1 - k  # 0 is the top cube
    top = s * C
    if depth == 0:
        if top > 5.0:
            return SNOW
        if top > 3.0:
            return STONE if rnd.random() < 0.65 else GRASS_B
        return GRASS
    if top > 3.0 or depth > 2:
        if k == -d:
            return DEEP
        r = rnd.random()
        if r < 0.025:
            return GOLD
        if r < 0.05:
            return CRYSTAL
        return STONE_B if (k // 3) % 2 else STONE
    return DIRT


def _kept(x, y):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in KEEP)


def _near_link(theta, links):
    return any(abs((theta - a + math.pi) % (2 * math.pi) - math.pi) < 0.22 for a in links)


def build(root, ctx):
    rnd = random.Random(37)
    links = getattr(ctx, "links", [])
    mat = lambda swatch, e=0.0: voxel.block_material("games", swatch, C, e)
    mats = [mat("grass"), mat("grass_b"), mat("dirt"), mat("stone"), mat("stone_b"), mat("deep"),
            mat("snow"), mat("gold", 0.6), mat("crystal", 2.2), mat("sand")]

    g = voxel.Grid(C)
    surf, depth, rims = {}, {}, {}
    for i in range(-16, 16):
        for j in range(-16, 16):
            x, y = (i + 0.5) * C, (j + 0.5) * C
            rho, theta = math.hypot(x, y), math.atan2(y, x)
            link = _near_link(theta, links)
            rim = max(_rim(theta), 7.1) if link else _rim(theta)
            if rho > rim:
                continue
            edge = rho > rim - 1.0 and not link and not _kept(x, y)
            s = 0 if (link and rho > 4.0) else _surface(x, y)
            d = max(1, _depth(x, y, rim) - (rnd.randint(0, 2) if edge else 0))
            surf[(i, j)], depth[(i, j)], rims[(i, j)] = s, d, (rim, edge)
            for k in range(-d, s):
                g.put(i, j, k, _layer(k, s, d, rnd))
    # notches in the rim: only columns on the outline step down, so the
    # edge looks broken without pitting the lawn
    for (i, j), (rim, edge) in rims.items():
        outline = any((i + di, j + dj) not in surf for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge and outline and rnd.random() < 0.35:
            s = surf[(i, j)]
            for k in range(s - rnd.randint(1, 2), s):
                g.drop(i, j, k)

    water = _river(g, surf, depth)
    _paths(g, surf)
    _bare(g, surf)
    global TRACK_PTS
    TRACK_PTS = _sky_track_points()
    _tunnel(g, TRACK_PTS)
    _debris(g, rnd)
    land = g.mesh("games_land", mats)
    land.parent = root
    w = water.mesh("flow_games_1", [mat("water", 2.0)])
    roles.name(w, "flow_games_1")
    w.parent = root

    hz = lambda x, y: surf.get((math.floor(x / C), math.floor(y / C)), 0) * C

    # the portal at the mountain's foot, facing the camera (-y)
    frame, runes, rim, disc = kit.portal(at=PORTAL, parent=root)
    roles.name(runes, "emit_games_1")
    roles.name(rim, "emit_games_2")
    # the disc glows (an emit role) and turns: it rides a spinning empty
    spin = bpy.data.objects.new("spin", None)
    bpy.context.collection.objects.link(spin)
    roles.name(spin, "spin_y_0.12")
    spin.parent = root
    spin.location = disc.location
    disc.parent = spin
    disc.location = (0, 0, 0)
    roles.name(disc, "emit_games_8")
    sparks = bpy.data.objects.new("sparks_games", None)
    bpy.context.collection.objects.link(sparks)
    roles.name(sparks, "sparks_games")
    sparks.parent = root
    sparks.location = PORTAL + Vector((0, 0, kit.PORTAL_CZ * kit.B))
    # the live rune ring over the disc (world/src/screens.ts)
    runes_mark = bpy.data.objects.new("runes", None)
    bpy.context.collection.objects.link(runes_mark)
    roles.name(runes_mark, "screen_games_runes")
    runes_mark.parent = root
    runes_mark.location = PORTAL + Vector((0, -0.31, kit.PORTAL_CZ * kit.B))  # just in front of the arch stones
    runes_mark.scale = (5.0, 1.0, 5.0)  # the glyph ring lands on the stone arch, outside the disc

    kit.workshop(at=WORKSHOP, parent=root)
    _dressing(root, surf, rnd)
    for n, (place, h, size, x) in enumerate((("7", 4, 0.9, -3.0), ("3", 5, 1.0, -1.5))):
        _, digit, _ = kit.trophy(place, h, size, at=(x, -3.75, 0), parent=root, name=f"games_t{place}")
        roles.name(digit, f"emit_games_{5 + n}")
    _track(root, ctx)
    _campfire(root, surf)

    for n, (x, y, kind) in enumerate(((-5.0, 1.5, "pine"), (-4.25, 3.5, "pine"), (-1.75, 4.75, "pine"),
                                      (2.75, 4.25, "pine"), (5.0, 3.25, "autumn"), (3.75, 2.75, "magic"),
                                      (-5.75, -0.25, "oak"), (-5.0, -3.0, "autumn"), (-3.75, -2.0, "magic"),
                                      (5.5, -2.5, "teal"), (6.0, 1.25, "teal"), (-1.0, 3.0, "oak"))):
        kit.tree(kind, 60 + n, at=(x, y, hz(x, y)), parent=root, name=f"games_tree{n}")

    cr = _crystals([(i, j, d) for (i, j), d in depth.items() if d > 9], rnd, mat("crystal", 2.2))
    roles.name(cr, "emit_games_4")
    cr.parent = root

    for name, colour, power, loc in (("games_violet", (0.62, 0.42, 1.0), 1500, (0.6, -6.0, 6.0)),
                                     ("games_orange", (1.0, 0.55, 0.25), 1100, (-5.0, -5.0, 4.0)),
                                     ("games_under", (0.75, 0.5, 1.0), 2600, (0.0, -4.0, -13.0))):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.color = colour
        data.size = 5
        light = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(light)
        light.parent = root
        light.location = loc
        light.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def _river(g, surf, depth):
    """Carves the river into the land and returns its water as a grid: it
    never runs uphill, stacks into falls where the ground steps down, and
    pours off the edge past the bottom of the island."""
    water = voxel.Grid(C)
    pts = [Vector(p) for p in RIVER]
    cols = []
    for a, b in zip(pts, pts[1:]):
        steps = int((b - a).length / (C * 0.25)) + 1
        for s in range(steps):
            p = a.lerp(b, s / steps)
            for off in (Vector((0, 0)), (b - a).normalized().orthogonal() * C * 0.9):
                q = p + off
                key = (math.floor(q.x / C), math.floor(q.y / C))
                if key not in cols:
                    cols.append(key)
    level = None
    last = None
    for key in cols:
        i, j = key
        if key not in surf:
            continue
        s = surf[key]
        level = s if level is None else min(level, s)
        for k in range(level - 1, s):
            g.drop(i, j, k)
        water.put(i, j, level - 1, 0)
        if last is not None and last[1] > level:  # a fall: stack water up the step
            for k in range(level, last[1]):
                water.put(i, j, k, 0)
        surf[key] = level - 1 if level > 0 else 0
        last = (key, level)
    # over the edge: a column of water down the outside of the rock
    (i, j), lvl = last
    out = (i - 1, j)
    rnd = random.Random(5)
    bottom = -depth.get(last[0], 4) - 10
    for k in range(bottom, lvl):
        if k < bottom + 6 and rnd.random() < 0.45:
            continue  # breaking into drops at the bottom
        water.put(out[0], out[1], k, 0)
    return water


# ground the props stand on: no grass under them (the runtime grows tufts on grass)
UNDER_PROPS = [(-3.1, 0.2, 3.1, 2.1), (-4.0, -4.6, -0.6, -2.9), (3.1, -1.1, 6.6, 0.8), (1.6, -4.2, 2.8, -3.0)]


CAMPFIRE = Vector((2.2, -3.6, 0))


def _campfire(root, surf):
    """A campfire in the front lawn: a ring of stones, crossed logs and a
    flame of stacked glowing blocks; it lights the lawn at night."""
    b = kit.B / 2
    z = surf.get((math.floor(CAMPFIRE.x / C), math.floor(CAMPFIRE.y / C)), 0) * C
    stones = voxel.Grid(b)
    for k in range(12):
        a = 2 * math.pi * k / 12
        stones.put(math.floor((CAMPFIRE.x + math.cos(a) * 0.38) / b), math.floor((CAMPFIRE.y + math.sin(a) * 0.38) / b),
                   int(z / b), 0)
    st = stones.mesh("games_campfire_stones", [voxel.block_material("games", "stone", b)])
    st.parent = root
    logs = []
    for ang in (0.4, -0.4, 1.9):
        log = shapes.beveled_box(0.08, 0.08, 0.55, 0.02, kit._m("trunk"), "log", CAMPFIRE + Vector((0, 0, z)))
        log.rotation_euler = (0, 0, ang)
        logs.append(log)
    shapes._join(logs, (0, 0, 0), "games_campfire_logs").parent = root
    flame = voxel.Grid(b)
    i0, j0, k0 = math.floor(CAMPFIRE.x / b), math.floor(CAMPFIRE.y / b), int(z / b) + 1
    for k, r in enumerate((1, 1, 0, 0)):
        for i in range(-r, r + 1):
            for j in range(-r, r + 1):
                flame.put(i0 + i, j0 + j, k0 + k, 0 if k < 2 else 1)
    f = flame.mesh("emit_games_10", [voxel.block_material("games", "swirl_a", b, 2.5),
                                     voxel.block_material("games", "lantern", b, 2.0)])
    roles.name(f, "emit_games_10")
    f.parent = root


def _bare(g, surf):
    """Turns the top grass cube to dirt wherever a prop covers it."""
    for (i, j), s in surf.items():
        x, y = (i + 0.5) * C, (j + 0.5) * C
        under = any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in UNDER_PROPS)
        if under and g.cells.get((i, j, s - 1)) == GRASS:
            g.put(i, j, s - 1, DIRT)


def _paths(g, surf):
    """Sand footpaths: the top cube of each column along the way turns to sand."""
    for line in PATHS:
        pts = [Vector(p) for p in line]
        for a, b in zip(pts, pts[1:]):
            steps = int((b - a).length / (C * 0.25)) + 1
            for n in range(steps):
                p = a.lerp(b, n / steps)
                key = (math.floor(p.x / C), math.floor(p.y / C))
                s = surf.get(key)
                if s is not None and g.has(key[0], key[1], s - 1) and g.cells[(key[0], key[1], s - 1)] == GRASS:
                    g.put(key[0], key[1], s - 1, SAND)


def _dressing(root, surf, rnd):
    """Lamp posts along the paths: wrought-iron poles with caged lanterns.
    The iron is static; the lantern cores glow and light the paths at night."""
    frames, cores = [], []
    for line in PATHS:
        for x, y in line[1:-1]:
            x += 0.6
            z = surf.get((math.floor(x / C), math.floor(y / C)), 0) * C
            frame, core = kit.lamp(at=(x, y, z))
            frames.append(frame)
            cores.append(core)
    shapes._join(frames, (0, 0, 0), "games_lamps").parent = root
    glow = shapes._join(cores, (0, 0, 0), "emit_games_7")
    roles.name(glow, "emit_games_7")
    glow.parent = root


def _debris(g, rnd):
    """Loose blocks drifting under the rim."""
    for _ in range(18):
        a = rnd.uniform(0, 2 * math.pi)
        rho = rnd.uniform(7.4, 9.0)
        i, j = math.floor(rho * math.cos(a) / C), math.floor(rho * math.sin(a) / C)
        k = -rnd.randint(2, 16)
        top = GRASS if rnd.random() < 0.4 else STONE
        for di, dj, dk in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, -1))[:rnd.randint(1, 4)]:
            g.put(i + di, j + dj, k + dk, top if dk == 0 else DIRT)


def _crystals(bases, rnd, mat):
    """Clusters of long crystals hanging from the deepest cubes."""
    import bmesh

    bm = bmesh.new()
    rnd.shuffle(bases)
    for i, j, d in bases[:14]:
        base = Vector(((i + 0.5) * C, (j + 0.5) * C, -d * C + 0.1))
        for _ in range(rnd.choice((2, 3, 4))):
            length = rnd.uniform(1.2, 3.4)
            w = length * rnd.uniform(0.12, 0.2)
            tilt = Vector((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), -1)).normalized()
            p0 = base + Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), 0))
            side = tilt.orthogonal().normalized()
            side2 = tilt.cross(side)
            mid = p0 + tilt * length * 0.25
            ring = [bm.verts.new(mid + (side * math.cos(t) + side2 * math.sin(t)) * w)
                    for t in [n * math.pi / 3 for n in range(6)]]
            top = bm.verts.new(p0 - tilt * 0.2)
            tip = bm.verts.new(p0 + tilt * length)
            for n in range(6):
                bm.faces.new((ring[n], ring[(n + 1) % 6], tip))
                bm.faces.new((ring[(n + 1) % 6], ring[n], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("crystals")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new("crystals", me)
    bpy.context.collection.objects.link(obj)
    return obj


def _sky_track_points(n=110):
    """The racing line: a closed spline through SKY_TRACK, resampled to n
    evenly spaced points (the runtime moves cars point to point, so even
    spacing means even speed)."""
    c = [Vector(p) for p in SKY_TRACK]
    m = len(c)
    dense = []
    for i in range(m):
        p0, p1, p2, p3 = c[i - 1], c[i], c[(i + 1) % m], c[(i + 2) % m]
        for k in range(40):
            t = k / 40
            dense.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    seg = [(dense[(i + 1) % len(dense)] - dense[i]).length for i in range(len(dense))]
    total = sum(seg)
    out, acc, j = [], 0.0, 0
    for k in range(n):
        target = total * k / n
        while acc + seg[j] < target:
            acc += seg[j]
            j += 1
        out.append(dense[j].lerp(dense[(j + 1) % len(dense)], (target - acc) / seg[j]))
    print(f"sky track: {total:.1f} m")
    return out


def _tunnel(g, pts):
    """Bores the tunnel: every cube within half a metre of the racing line,
    where the line runs below the ground, is taken out."""
    r = 0.5
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if a.z > -0.3 and b.z > -0.3:
            continue
        for s in range(6):
            p = a.lerp(b, s / 6)
            for i in range(math.floor((p.x - r) / C), math.floor((p.x + r) / C) + 1):
                for j in range(math.floor((p.y - r) / C), math.floor((p.y + r) / C) + 1):
                    for k in range(math.floor((p.z - r) / C), math.floor((p.z + r) / C) + 1):
                        if (Vector(((i + 0.5) * C, (j + 0.5) * C, (k + 0.5) * C)) - p).length <= r:
                            g.drop(i, j, k)


def _frames(pts):
    """Per point: tangent, side and up, banked into the turns."""
    n = len(pts)
    out = []
    for i in range(n):
        t = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        flat = Vector((t.x, t.y, 0)).normalized()
        nxt = (pts[(i + 2) % n] - pts[i]).to_2d().normalized()
        prv = (pts[i] - pts[i - 2]).to_2d().normalized()
        turn = prv.x * nxt.y - prv.y * nxt.x
        side = t.cross(Vector((0, 0, 1))).normalized()
        bank = max(-0.45, min(0.45, turn * 4.0))
        side = side * math.cos(bank) + Vector((0, 0, 1)) * math.sin(bank) * (1 if flat.length else 0)
        up = side.cross(t).normalized()
        out.append((t, side.normalized(), up))
    return out


def _sky_track_mesh(pts, frames, ctx):
    """A toy-track channel swept along the line: a deck with low side walls,
    in two oranges."""
    import bmesh

    w = 0.3  # half width
    profile = [(-w - 0.04, 0.09, 1), (-w - 0.04, -0.05, 1), (w + 0.04, -0.05, 1), (w + 0.04, 0.09, 1),
               (w, 0.09, 1), (w, 0.0, 0), (-w, 0.0, 1), (-w, 0.09, 1)]  # (side, up, material of the next face)
    bm = bmesh.new()
    rings = []
    for p, (t, side, up) in zip(pts, frames):
        rings.append([bm.verts.new(p + side * a + up * b) for a, b, _ in profile])
    n, m = len(rings), len(profile)
    for i in range(n):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for k in range(m):
            f = bm.faces.new((r0[k], r0[(k + 1) % m], r1[(k + 1) % m], r1[k]))
            f.material_index = profile[k][2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # strip UVs for its own bake: u runs along the track, v round the profile
    where = {v: (i, k) for i, ring in enumerate(rings) for k, v in enumerate(ring)}
    lengths = [0.0]
    for k in range(m):
        a_, b_ = profile[k], profile[(k + 1) % m]
        lengths.append(lengths[-1] + math.hypot(b_[0] - a_[0], b_[1] - a_[1]))
    uv = bm.loops.layers.uv.new("lightmap")
    for f in bm.faces:
        idx = [where[l.vert] for l in f.loops]
        ring_ids = {i for i, _ in idx}
        wraps = ring_ids == {0, n - 1}
        prof = {k for _, k in idx}
        wrapk = prof == {0, m - 1}
        for l, (i, k) in zip(f.loops, idx):
            u = (n if (wraps and i == 0) else i) / n
            v = lengths[m if (wrapk and k == 0) else k] / lengths[-1]
            l[uv].uv = (u, 0.04 + 0.92 * v)
    me = bpy.data.meshes.new("solo_games_track")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(ctx.mat("hw_deck"))
    me.materials.append(ctx.mat("hw_wall"))
    obj = bpy.data.objects.new("solo_games_track", me)
    bpy.context.collection.objects.link(obj)
    return obj


def _track(root, ctx):
    """The racing line for the learning cars: a toy track looping through the
    sky in front of the island, diving into the left cliff, running in a
    tunnel under the mountain and shooting out of the right cliff. Lanterns
    hang under it; three cars race round it."""
    pts, frames = TRACK_PTS, _frames(TRACK_PTS)
    deck = _sky_track_mesh(pts, frames, ctx)
    deck.parent = root
    # lanterns hanging under the deck, square to it however it banks: a short
    # dark rod (static) and a glowing orb (it lights the night, emit_games_9)
    rods, orbs = [], []
    for i in range(3, len(pts), 8):
        t, side, up = frames[i]
        if pts[i].z < -0.3:
            continue  # inside the rock
        up = side.cross(t).normalized()
        side = t.cross(up).normalized()
        frame = Matrix((side, t, up)).transposed().to_4x4()
        frame.translation = pts[i]
        rod = shapes.beveled_box(0.025, 0.24, 0.025, 0.0, ctx.mat("anvil"), "rod", (0, 0, -0.29))
        cap = shapes.beveled_box(0.12, 0.03, 0.12, 0.01, ctx.mat("anvil"), "cap", (0, 0, -0.33))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.075, location=(0, 0, -0.4))
        orb = bpy.context.active_object
        orb.data.materials.append(ctx.mat("lantern", emission=6.0))
        for o in (rod, cap, orb):
            o.matrix_world = frame @ o.matrix_world
        rods += [rod, cap]
        orbs.append(orb)
    hangers = shapes._join(rods, (0, 0, 0), "games_track_hangers")
    hangers.parent = root
    held = shapes._join(orbs, (0, 0, 0), "emit_games_9")
    roles.name(held, "emit_games_9")
    held.parent = root
    for n, (p, (t, side, up)) in enumerate(zip(pts, frames)):
        e = bpy.data.objects.new("p", None)
        bpy.context.collection.objects.link(e)
        roles.name(e, f"path_track_{n:03d}")
        e.parent = root
        # the point's local z is the deck's up: the runtime leans the cars with it
        up = side.cross(t).normalized()
        side = t.cross(up).normalized()
        e.rotation_euler = Matrix((side, t, up)).transposed().to_euler()
        e.location = p + up * 0.04  # the car's origin sits at its chassis, above the wheels
    for k, colour in enumerate(("car_a", "car_b", "car_c")):
        car = kit.car(colour, name=f"car_track_{k}")
        roles.name(car, f"car_track_{k}")
        car.parent = root
        car.location = pts[k * len(pts) // 3]
