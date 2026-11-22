"""The AI-in-business island (Kness Group), built like a topographic model:
smooth contour terraces with pale risers and faint teal contour lines, and
an underside of stepped sandstone layers with glowing battery modules. On it,
clean engineering at night: wind turbines on the ridge with red beacons, a
power line down to the substation, a solar field on the front terrace, the
glass headquarters and the data centre joined by the ERP bridge (wagons
carry requests), the AI core hologram with its agents in orbit, and the
team-capacity board.

Builds its own base (OWN_BASE), so the overview skips the shared rock."""
import math
import random

import bmesh
import bpy
from mathutils import Vector, noise

from lib import roles, shapes, terrain
from scenes.islands import ai_kit as kit

OWN_BASE = True
STEP = 0.4      # contour interval, m
CELL = 0.15     # terrain grid, m: fine enough for smooth contour curves
PLATEAU = 1.2   # height of the campus plateau
HQ = Vector((-2.3, 1.0, PLATEAU))
DC = Vector((2.4, 1.2, PLATEAU))
TURBINES = [(-3.0, 4.4), (0.2, 4.8), (3.3, 4.3)]
PYLONS = [(-4.4, 3.6), (-5.4, 1.2), (-5.0, -1.2)]
SUBSTATION = Vector((-3.9, -2.6, 0))
BOARD = Vector((4.0, -2.4, 0))


def _empty(name, location, parent):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    roles.name(e, name)
    e.parent = parent
    e.location = location
    return e


def _raw(x, y):
    """Smooth ground height before the contour steps: a ridge at the back, the
    flat campus plateau in the middle, the solar terrace at the front."""
    ridge = 3.4 * math.exp(-((y - 4.3) / 1.8) ** 2) * (0.8 + 0.2 * math.cos(x / 2.4))
    e = (x / 4.4) ** 2 + ((y - 1.0) / 1.8) ** 2
    plateau = PLATEAU * max(0.0, min(1.0, (1.3 - e) / 0.3))
    h = max(ridge, plateau) + 0.25 * terrain.fbm(x * 0.35, y * 0.35, 6)
    if y < -1.9:
        h = min(h, 0.0)
    return max(0.0, h)


LINKS = []


def _height(x, y):
    """The ground under a point: the top of the contour slab it stands on."""
    return math.floor(_ground(x, y) / STEP) * STEP


def _ground(x, y):
    """The smooth ground, flattened where the bridges land."""
    h = _raw(x, y)
    rho, theta = math.hypot(x, y), math.atan2(y, x)
    for a in LINKS:  # bridges land on the bottom terrace
        if abs((theta - a + math.pi) % (2 * math.pi) - math.pi) < 0.28 and rho > 4.6:
            h = min(h, max(0.0, (6.0 - rho) / 1.4) * h)
    return h


def build(root, ctx):
    rnd = random.Random(5)
    LINKS[:] = getattr(ctx, "links", [])
    r = ctx.radius
    land, lines = _contours(r, ctx)
    land.parent = root
    lines.parent = root
    _underside(r, rnd, ctx, root)

    # the campus: headquarters and data centre on the plateau, the ERP bridge between
    body, lit, mast = kit.hq_tower(at=HQ)
    body.parent = root
    roles.name(lit, "emit_ai_1")
    lit.parent = root
    _empty("beacon_ai_0", mast, root)
    hall, core, centre = kit.data_center(at=DC)
    hall.parent = root
    roles.name(core, "emit_ai_4")
    core.parent = root
    _empty("sparks_ai", centre, root)
    _erp_bridge(root, ctx)

    frame, screen = kit.capacity_board(at=BOARD)
    frame.parent = root
    roles.name(screen, "emit_ai_5")
    screen.parent = root
    # the live board (world/src/screens.ts) in front of the baked one
    mark = _empty("screen_ai_board", BOARD + Vector((0, -0.035, 0.9 + 0.65)), root)
    mark.scale = (2.4, 1.0, 1.3)
    pad, coils = kit.substation(at=SUBSTATION)
    pad.parent = root
    roles.name(coils, "emit_ai_6")
    coils.parent = root

    _solar_field(root, ctx)
    _turbines(root, ctx)
    _power_line(root, ctx)

    _flows(root, ctx, centre)
    # a cool rim from the moon side, a teal glow from the energy below, a warm one under the rock
    for name, colour, power, loc in (("ai_moonfill", (0.55, 0.7, 1.0), 300, (0.0, -6.0, 6.0)),
                                     ("ai_rim", (0.3, 0.95, 0.9), 350, (7.5, -5.5, 2.0)),
                                     ("ai_under", (1.0, 0.6, 0.3), 1600, (0.0, -3.0, -12.0))):
        data = bpy.data.lights.new(name, "AREA")
        data.energy, data.color, data.size = power, colour, 6
        light = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(light)
        light.parent = root
        light.location = loc
        light.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def _loops(grid, n, r, level):
    """Closed contour loops of the ground at one level (marching squares,
    segments chained through the grid edges they cross)."""
    def at(e):
        kind, i, j = e
        a = grid[i][j]
        b = grid[i + 1][j] if kind == "h" else grid[i][j + 1]
        t = (level - a) / (b - a)
        x, y = -r + i * CELL, -r + j * CELL
        return Vector((x + CELL * t, y)) if kind == "h" else Vector((x, y + CELL * t))

    links = {}
    for i in range(n - 1):
        for j in range(n - 1):
            edges = [("h", i, j), ("v", i + 1, j), ("h", i, j + 1), ("v", i, j)]
            ends = [(grid[i][j], grid[i + 1][j]), (grid[i + 1][j], grid[i + 1][j + 1]),
                    (grid[i][j + 1], grid[i + 1][j + 1]), (grid[i][j], grid[i][j + 1])]
            crossed = [e for e, (a, b) in zip(edges, ends) if (a < level) != (b < level)]
            for p, q in zip(crossed[0::2], crossed[1::2]):
                links.setdefault(p, []).append(q)
                links.setdefault(q, []).append(p)
    loops, seen = [], set()
    for start in links:
        if start in seen:
            continue
        loop, prev, cur = [], None, start
        while cur not in seen:
            seen.add(cur)
            loop.append(at(cur))
            nxt = [e for e in links[cur] if e != prev and e not in seen]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
        if len(loop) >= 8:
            loops.append(loop)
    return loops


def _smooth(loop, rounds=2):
    for _ in range(rounds):  # Chaikin: rounder curves, same shape
        out = []
        for a, b in zip(loop, loop[1:] + loop[:1]):
            out += [a * 0.75 + b * 0.25, a * 0.25 + b * 0.75]
        loop = out
    return loop


def _contours(r, ctx):
    """The land as a stack of contour slabs, like a topographic model: each
    level a flat plate following the ground's contour, with straight pale
    sides; a faint teal line runs along each plate's top edge."""
    n = int(2 * r / CELL) + 1
    grid = [[_ground(-r + i * CELL, -r + j * CELL) if math.hypot(-r + i * CELL, -r + j * CELL) < r - 0.45 else -1.0
             for j in range(n)] for i in range(n)]
    top = max(max(row) for row in grid)
    land, lines = bmesh.new(), bmesh.new()
    # the board: a disc at the bottom terrace, edge to edge
    rim = [land.verts.new((r * math.cos(a), r * math.sin(a), 0.0)) for a in (2 * math.pi * k / 96 for k in range(96))]
    land.faces.new(rim).material_index = 0
    for k in range(1, int(top / STEP) + 1):
        level = k * STEP
        for loop in _loops(grid, n, r, level - 1e-3):
            loop = _smooth(loop[::4], rounds=1)  # every fourth point, rounded once: still smooth, a quarter of the vertices
            area = sum(a.x * b.y - b.x * a.y for a, b in zip(loop, loop[1:] + loop[:1])) / 2
            if abs(area) < 0.3:
                continue
            if area < 0:
                loop.reverse()
            tops = [land.verts.new((p.x, p.y, level)) for p in loop]
            bots = [land.verts.new((p.x, p.y, level - STEP)) for p in loop]
            land.faces.new(tops).material_index = 2 if level > 2.0 else 0
            m = len(loop)
            for i in range(m):
                land.faces.new((bots[i], bots[(i + 1) % m], tops[(i + 1) % m], tops[i])).material_index = 1
            # the contour line along the top edge, a hair above it: one strip per loop
            inner, outer = [], []
            for i in range(m):
                d = loop[(i + 1) % m] - loop[i - 1]
                side = Vector((-d.y, d.x)).normalized() * 0.03 if d.length > 1e-6 else Vector((0, 0))
                inner.append(lines.verts.new((loop[i].x - side.x, loop[i].y - side.y, level + 0.008)))
                outer.append(lines.verts.new((loop[i].x + side.x, loop[i].y + side.y, level + 0.008)))
            for i in range(m):
                lines.faces.new((inner[i], inner[(i + 1) % m], outer[(i + 1) % m], outer[i]))
    for bm in (land, lines):
        for f in bm.faces:
            f.normal_update()
    for f in lines.faces:
        if f.normal.z < 0:
            f.normal_flip()
    out = []
    for bm, name, mats in ((land, "ai_land", [ctx.mat("grass"), ctx.mat("contour"), ctx.mat("grass_b")]),
                           (lines, "emit_ai_3", [ctx.mat("teal", emission=1.8)])):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for m_ in mats:
            me.materials.append(m_)
        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)
        out.append(obj)
    roles.name(out[1], "emit_ai_3")
    return out


def _underside(r, rnd, ctx, root):
    """The island's underside as a topographic model turned over: layers of
    sandstone stepping inwards as they go down, a pale board edge at the top,
    and battery modules glowing on the layer walls."""
    bm = bmesh.new()
    segs, layers = 72, 9
    rings = []
    for k in range(layers + 1):
        z = -0.02 if k == 0 else -0.35 - (k - 1) * 1.05
        base = r * (1.0 if k == 0 else (1 - ((k - 1) / layers) ** 1.35) * 0.98)
        ring = []
        for s in range(segs):
            a = 2 * math.pi * s / segs
            wob = 1 + 0.05 * noise.noise(Vector((math.cos(a) * 2.1, math.sin(a) * 2.1, k * 0.9))) if k else 1
            ring.append((base * wob * math.cos(a), base * wob * math.sin(a), z))
        rings.append(ring)
    mats = [ctx.mat("contour"), _sandstone(ctx, "strata_a"), _sandstone(ctx, "strata_b"), _sandstone(ctx, "strata_c")]
    prev = None
    for k, ring in enumerate(rings):
        top = [bm.verts.new(p) for p in ring]
        bottom_z = ring[0][2] - (0.33 if k == 0 else 1.05)
        bot = [bm.verts.new((p[0], p[1], bottom_z)) for p in ring]
        for s in range(segs):
            f = bm.faces.new((top[s], bot[s], bot[(s + 1) % segs], top[(s + 1) % segs]))
            f.material_index = 0 if k == 0 else 1 + k % 3
        if prev is not None:  # the ledge between the layer above and this one
            for s in range(segs):
                f = bm.faces.new((prev[s], prev[(s + 1) % segs], top[(s + 1) % segs], top[s]))
                f.material_index = 1 + k % 3
        prev = bot
    centre = bm.verts.new((0, 0, prev[0].co.z - 0.6))
    for s in range(segs):
        f = bm.faces.new((prev[(s + 1) % segs], prev[s], centre))
        f.material_index = 3
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # its own light-map strip (it bakes alone, at a resolution worthy of its size):
    # u goes round, v runs down the profile (in from the rim plus down)
    z_top = rings[0][0][2]
    uv = bm.loops.layers.uv.new("lightmap")
    span = r + abs(prev[0].co.z - z_top) + 0.6
    for f in bm.faces:
        angs = [math.atan2(l.vert.co.y, l.vert.co.x) for l in f.loops]
        ref = angs[0]
        for l, a in zip(f.loops, angs):
            a = a + 2 * math.pi if a - ref < -math.pi else (a - 2 * math.pi if a - ref > math.pi else a)
            rho = math.hypot(l.vert.co.x, l.vert.co.y)
            v = ((r - rho) + (z_top - l.vert.co.z)) / span
            l[uv].uv = (min(0.999, max(0.001, (a + math.pi) / (2 * math.pi) * 0.98 + 0.01)), 0.02 + 0.96 * v)
    me = bpy.data.meshes.new("solo_ai_underside")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    under = bpy.data.objects.new("solo_ai_underside", me)
    bpy.context.collection.objects.link(under)
    under["solo_size"] = (2048, 512)
    under.parent = root

    cells = []
    for k in (2, 3, 4, 5):
        for n in range(6):  # rows of modules on the side the camera sees
            a = -math.pi * (0.12 + 0.76 * n / 5) + (k % 2) * 0.06
            ring = rings[k]
            s = int((a % (2 * math.pi)) / (2 * math.pi) * segs)
            p = Vector(ring[s])
            out = Vector((p.x, p.y, 0)).normalized()
            cell = shapes.beveled_box(0.5, 0.7, 0.12, 0.03, ctx.mat("teal", emission=2.5), "cell",
                                      p + out * 0.04 + Vector((0, 0, -0.9)))
            cell.rotation_euler = (0, 0, math.atan2(out.y, out.x) + math.pi / 2)
            cells.append(cell)
    bc = shapes._join(cells, (0, 0, 0), "emit_ai_2")
    roles.name(bc, "emit_ai_2")
    bc.parent = root
    # cables hanging between the layers
    for k in range(5):
        a = -math.pi * (0.15 + 0.17 * k)
        p0 = Vector(rings[2][int((a % (2 * math.pi)) / (2 * math.pi) * segs)]) + Vector((0, 0, -0.5))
        p1 = Vector(rings[4][int(((a - 0.3) % (2 * math.pi)) / (2 * math.pi) * segs)]) + Vector((0, 0, -0.5))
        shapes.rope(shapes.catenary(p0, p1, 0.9, 10), 0.03, ctx.mat("dark_steel"), name="cable").parent = root


def _flows(root, ctx, core):
    """Where the energy and the data go: a glowing feeder from the substation
    across the island to the data centre, and data cables from the AI core to
    the tower and to the capacity board. Pulses run along all three."""
    def ground_line(pts, steps=40):
        out = []
        for a, b in zip(pts, pts[1:]):
            for i in range(steps):
                p = a.lerp(b, i / steps)
                out.append(Vector((p.x, p.y, _height(p.x, p.y) + 0.035)))
        out.append(Vector((pts[-1].x, pts[-1].y, _height(pts[-1].x, pts[-1].y) + 0.035)))
        return out

    feed = ground_line([SUBSTATION + Vector((0.9, 0.5, 0)), Vector((-1.6, -1.2, 0)), Vector((0.9, -0.6, 0)),
                        DC + Vector((-1.2, -0.9, 0))])
    cables = [shapes.rope(feed, 0.035, ctx.mat("bar_ok", emission=2.0), name="feed")]
    for i, p in enumerate(feed[::3]):
        _empty(f"path_feed_{i:02d}", p, root)
    targets = {"data": HQ + Vector((0.4, -0.5, 3.6)), "board": BOARD + Vector((0, 0, 2.3))}
    for k, (name, end) in enumerate(targets.items()):
        span = shapes.catenary(core, end, 0.6, 24)
        cables.append(shapes.rope(span, 0.02, ctx.mat("holo", emission=2.5), name=name))
        for i, p in enumerate(span):
            _empty(f"path_{name}_{i:02d}", p, root)
    glow = shapes._join(cables, (0, 0, 0), "emit_ai_9")
    roles.name(glow, "emit_ai_9")
    glow.parent = root


def _sandstone(ctx, swatch):
    """A strata colour with fine sediment bands along the height and a little
    grain, baked into the underside's own strip."""
    from lib import palette
    mat = ctx.mat(swatch).copy()
    mat.name = f"ai_{swatch}_sandstone"
    nt = mat.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 1.6
    wave.inputs["Distortion"].default_value = 3.0
    wave.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    base = palette.srgb_to_linear(palette.load()["ai"][swatch])
    ramp.color_ramp.elements[0].color = tuple(c * 0.72 for c in base[:3]) + (1,)
    ramp.color_ramp.elements[1].color = tuple(min(1.0, c * 1.12) for c in base[:3]) + (1,)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return mat


def _erp_bridge(root, ctx):
    """An elevated beam from the tower to the data centre; small wagons loop
    along it carrying requests (a car path, 'erp')."""
    z = PLATEAU + 1.5
    x0, x1 = HQ.x + 1.15, DC.x - 1.55
    y = (HQ.y + DC.y) / 2
    beam = shapes.beveled_box(x1 - x0, 0.1, 0.32, 0.02, ctx.mat("concrete"), "erp_beam", ((x0 + x1) / 2, y, z))
    pillar = shapes.beveled_box(0.14, 1.5, 0.14, 0.02, ctx.mat("slab"), "erp_pillar", ((x0 + x1) / 2, y, PLATEAU))
    rail = shapes.beveled_box(x1 - x0, 0.02, 0.04, 0.0, ctx.mat("teal", emission=2.0), "erp_rail", ((x0 + x1) / 2, y - 0.17, z + 0.06))
    shapes._join([beam, pillar], (0, 0, 0), "ai_erp").parent = root
    roles.name(rail, "emit_ai_7")
    rail.parent = root
    loop = []
    n = 12
    for i in range(n):
        loop.append(Vector((x0 + 0.12 + (x1 - x0 - 0.24) * i / (n - 1), y - 0.08, z + 0.1)))
    for i in range(n):
        loop.append(Vector((x1 - 0.12 - (x1 - x0 - 0.24) * i / (n - 1), y + 0.08, z + 0.1)))
    for i, p in enumerate(loop):
        _empty(f"path_erp_{i:02d}", p, root)
    for k in range(2):
        w = kit.wagon(f"car_erp_{k}")
        roles.name(w, f"car_erp_{k}")
        w.parent = root
        w.location = loop[k * n]
        w.scale = (0.6, 0.6, 0.6)


def _solar_field(root, ctx):
    panels = []
    for row in range(5):
        for col in range(9):
            x = -2.5 + col * 0.66
            y = -3.5 - row * 0.62
            if math.hypot(x, y) > ctx.radius - 0.8:
                continue
            panels.append(kit.solar_panel(at=(x, y, 0.0)))
    shapes._join(panels, (0, 0, 0), "ai_solar").parent = root
    # a teal edge along each row, and a pulse that runs down the rows ('solar' path)
    edges, run = [], []
    for row in range(5):
        y = -3.5 - row * 0.62 - 0.22
        x0, x1 = -2.8, 2.8
        while math.hypot(x0, y) > ctx.radius - 0.8:
            x0 += 0.1
        while math.hypot(x1, y) > ctx.radius - 0.8:
            x1 -= 0.1
        edges.append(shapes.beveled_box(x1 - x0, 0.02, 0.03, 0.0, ctx.mat("teal", emission=1.8), "edge",
                                        ((x0 + x1) / 2, y, 0.02)))
        ends = (x0, x1) if row % 2 == 0 else (x1, x0)
        run += [Vector((ends[0] + (ends[1] - ends[0]) * i / 8, y, 0.06)) for i in range(9)]
    edge = shapes._join(edges, (0, 0, 0), "emit_ai_11")
    roles.name(edge, "emit_ai_11")
    edge.parent = root
    for i, p in enumerate(run):
        _empty(f"path_solar_{i:02d}", p, root)
    leds = [shapes.beveled_box(0.06, 0.06, 0.06, 0.0, ctx.mat("led", emission=4.0), "led", (2.9, -3.6 - k * 0.9, 0.3))
            for k in range(4)]
    boxes = [shapes.beveled_box(0.3, 0.35, 0.22, 0.03, ctx.mat("slab"), "inverter", (2.9, -3.6 - k * 0.9 + 0.15, 0))
             for k in range(4)]
    shapes._join(boxes, (0, 0, 0), "ai_inverters").parent = root
    led = shapes._join(leds, (0, 0, 0), "emit_ai_8")
    roles.name(led, "emit_ai_8")
    led.parent = root


def _turbines(root, ctx):
    strips = []
    for k, (x, y) in enumerate(TURBINES):
        z = _height(x, y)
        tower, rotor = kit.turbine(4.2, at=(x, y, z), facing_deg=-10 + k * 8, name=f"ai_turbine{k}")
        tower.parent = root
        roles.name(rotor, f"spin_z_{(0.18, 0.22, 0.26)[k]}")
        rotor.parent = root
        _empty(f"beacon_ai_{k + 1}", (x, y, z + 4.2 + 0.45), root)
        # a teal service light up the tower's face
        strips.append(shapes.beveled_box(0.035, 3.0, 0.035, 0.0, ctx.mat("teal", emission=2.0), "strip",
                                         (x, y - 0.27, z + 0.6)))
    lights = shapes._join(strips, (0, 0, 0), "emit_ai_10")
    roles.name(lights, "emit_ai_10")
    lights.parent = root


def _power_line(root, ctx):
    """Pylons from the ridge down to the substation; wires sag on true
    catenaries and carry energy pulses (the 'powerline' path)."""
    scale, h = 0.55, 5.6
    tips = []
    for k, (x, y) in enumerate(PYLONS):
        b = Vector((x, y, _height(x, y)))
        py = shapes.pylon(h, ctx.mat("pylon"), location=b, name=f"ai_pylon{k}")
        py.scale = (scale, scale, scale)
        rot = math.radians(15)
        py.rotation_euler = (0, 0, rot)
        py.parent = root
        tips.append([b + Vector((s * 2.4 * scale * math.cos(rot), s * 2.4 * scale * math.sin(rot), (h * 0.85 - 0.1) * scale))
                     for s in (-1, 1)])
    end = SUBSTATION + Vector((0, 0, 0.6))
    tips.append([end + Vector((-0.4, 0, 0)), end + Vector((0.4, 0, 0))])
    wire_path = []
    for side in (0, 1):
        pts = []
        for k in range(len(tips) - 1):
            span = shapes.catenary(tips[k][side], tips[k + 1][side], 0.45, 10)
            pts += span if k == 0 else span[1:]
        shapes.rope(pts, 0.022, ctx.mat("wire"), name=f"ai_wire{side}").parent = root
        if side == 0:
            wire_path = pts
    for i, p in enumerate(wire_path):
        _empty(f"path_powerline_{i:02d}", p, root)
