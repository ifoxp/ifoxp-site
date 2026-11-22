"""The Kness island interior: a night plaza of project dioramas for the
guided tour (see islands/kness_dioramas.py); the AI chat platform in the
middle, nine districts on a ring, lamps, benches and trees between them,
turbines and the tower on the back rim. Older notes below may be stale.
 The AI core stands in the middle (stop 01); the other headline
districts sit on a ring of radius 7 (team planning at 0 deg, power lines at
180, the generator at 270, the side the camera arrives from), the turbines,
substation and tower behind the core at 90; six secondary projects on a ring
of radius 10.5. A glowing path loops through it all (path_tour), the fox
waits by the generator.

Run: art/run.sh scenes/kness_interior.py [-- --samples N]
Writes out/island_ai.glb."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import bake, export, palette, roles, shapes, stage  # noqa: E402
from scenes import overview  # noqa: E402
from scenes.islands import ai, ai_kit as kit, fox, kness_dioramas as dioramas  # noqa: E402

R = 15.0
RING, PATH_R = 8.6, 5.4
ORDER = ["ai-chat-platform", "team-planning", "power-line-tools", "calc-generator", "research-assistant",
         "meeting-notes", "company-bot", "price-search", "erp-agents", "youth-hackathon"]


def _raw(x, y):
    """A flat plaza with a low rise at the back rim for the skyline props."""
    rho = math.hypot(x, y)
    back = 0.0 * rho  # flat: the skyline stands on the plaza's rim
    return max(0.0, back)


def _empty(name, location, parent, rotation=None, scale=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    roles.name(e, name)
    e.parent = parent
    e.location = location
    if rotation is not None:
        e.rotation_euler = rotation
    if scale is not None:
        e.scale = scale
    return e


def _place(objs, at, rz):
    """Bakes the diorama-local layout into world: rotate about z, then move."""
    from mathutils import Matrix
    m = Matrix.Translation(at) @ Matrix.Rotation(rz, 4, "Z")
    for o in objs:
        o.matrix_world = m @ o.matrix_world
    return m


def _diorama(slug, at, rz, root, n):
    d = dioramas.BUILDERS[slug]()
    m = _place(d["body"] + d["glow"], at, rz)
    shapes._join(d["body"], (0, 0, 0), f"ai_{slug}").parent = root
    if d["glow"]:
        g = shapes._join(d["glow"], (0, 0, 0), f"emit_ai_{n}")
        roles.name(g, f"emit_ai_{n}")
        g.parent = root
    for sc in d.get("screens", []):
        name, centre, srz, size = sc[:4]
        tilt = sc[4] if len(sc) > 4 else None
        rot = (tilt - math.pi / 2, 0, rz + srz) if tilt is not None else (0, 0, rz + srz)
        _empty(name, m @ centre, root, rotation=rot, scale=(size[0], 1, size[1]))
    for name, pts in d.get("paths", {}).items():
        for i, p in enumerate(pts):
            _empty(f"path_{name}_{i:02d}", m @ Vector(p), root)
    for role, obj, pivot in d.get("spins", []):
        holder = _empty(role, m @ pivot, root, rotation=(0, 0, rz))
        mw = m @ obj.matrix_world
        obj.parent = holder
        obj.matrix_basis = holder.matrix_basis.inverted() @ mw  # (matrix_world is stale until a depsgraph update)
        roles.name(obj, f"emit_ai_{n + 50}")
    for k, (pos, look) in enumerate(d.get("acts", [])):  # the places the fox acts at here, and what it looks at
        _empty(f"act_{slug}_{k}", m @ pos, root)
        _empty(f"actlook_{slug}_{k}", m @ look, root)
    if "sparks" in d:
        _empty("sparks_ai", m @ d["sparks"], root)


def _filler(root, ctx):
    """What makes it a place: lamps along the walk, benches, round trees in the
    gaps between districts, and the turbines and the tower on the back rim."""
    import random
    rnd = random.Random(8)
    body, glow, trees = [], [], []
    for k in range(20):
        a = 2 * math.pi * (k + 0.5) / 20
        p = Vector((math.cos(a) * (PATH_R + 0.9), math.sin(a) * (PATH_R + 0.9), 0))
        body.append(shapes.beveled_box(0.06, 1.5, 0.06, 0.0, ctx.mat("dark_steel"), "lamp", p))
        body.append(shapes.beveled_box(0.34, 0.04, 0.12, 0.02, ctx.mat("dark_steel"), "arm", p + Vector((0, 0, 1.5))))
        glow.append(shapes.beveled_box(0.28, 0.02, 0.08, 0.0, ctx.mat("window_lit", emission=4.0), "light", p + Vector((0, 0, 1.48))))
        if k % 2 == 0:
            b = shapes.beveled_box(0.7, 0.08, 0.25, 0.02, ctx.mat("concrete"), "bench", p + Vector((math.cos(a), math.sin(a), 0)) * 0.6 + Vector((0, 0, 0.35)))
            b.rotation_euler = (0, 0, a + math.pi / 2)
            body.append(b)
            for sx in (-0.28, 0.28):
                leg = shapes.beveled_box(0.06, 0.35, 0.22, 0.0, ctx.mat("dark_steel"), "leg", b.location + Vector((-math.sin(a) * sx, math.cos(a) * sx, -0.35)))
                body.append(leg)
    for k in range(len(ORDER) - 1):
        a = 2 * math.pi * (k + 0.5) / (len(ORDER) - 1) + math.radians(-90)
        for j in range(2):
            rr = RING + rnd.uniform(-0.6, 2.6)
            aa = a + rnd.uniform(-0.12, 0.12)
            p = Vector((math.cos(aa) * rr, math.sin(aa) * rr, 0))
            h = rnd.uniform(1.1, 1.9)
            trees.append(shapes.beveled_box(0.12, h * 0.5, 0.12, 0.0, ctx.mat("trunk") if "trunk" in palette.load()["ai"] else ctx.mat("dark_steel"), "trunk", p))
            crown = dioramas._ball(h * 0.32, ctx.mat("shrub"), p + Vector((0, 0, h * 0.62)), "crown")
            crown.scale = (1, 1, 1.15)
            trees.append(crown)
    shapes._join(body + trees, (0, 0, 0), "ai_filler").parent = root
    g = shapes._join(glow, (0, 0, 0), "emit_ai_90")
    roles.name(g, "emit_ai_90")
    g.parent = root
    # skyline on the back rim, in the gaps between districts so no tour camera stands behind one
    for k, deg in enumerate((50, 90, 130)):
        a = math.radians(deg)
        b = Vector((math.cos(a) * 13.6, math.sin(a) * 13.6, 0))
        b.z = ai._height(b.x, b.y)
        tower, rotor = kit.turbine(5.0, at=b, facing_deg=deg - 90, name=f"ai_iturbine{k}")
        tower.parent = root
        roles.name(rotor, f"spin_z_{(0.18, 0.22, 0.26)[k]}")
        rotor.parent = root
        _empty(f"beacon_ai_{k + 1}", b + Vector((0, 0, 5.45)), root)
    hq = Vector((math.cos(math.radians(170)) * 13.4, math.sin(math.radians(170)) * 13.4, 0))
    body, lit, mast = kit.hq_tower(at=hq)
    body.parent = root
    roles.name(lit, "emit_ai_91")
    lit.parent = root
    _empty("beacon_ai_0", mast, root)


def build(samples):
    stage.empty_scene()
    stage.add_sun(azimuth=overview.NIGHT["azimuth"], elevation=overview.NIGHT["elevation"])
    stage.set_world()
    scene = bpy.context.scene
    col = bpy.data.collections.new("ai")
    scene.collection.children.link(col)
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children["ai"]
    root = bpy.data.objects.new("interior_ai", None)
    col.objects.link(root)

    ctx = overview.Ctx("ai", R)
    ai._raw = _raw  # the shared terrain code reads the interior's ground
    ai.LINKS[:] = []
    land, lines = ai._contours(R, ctx)
    land.parent = root
    if lines.data.polygons:
        lines.parent = root
    else:  # a flat plaza has no contour lines
        bpy.data.objects.remove(lines)
    ai._underside(R, random.Random(5), ctx, root)

    stops = []
    for i, slug in enumerate(ORDER):
        if i == 0:
            at, rz = Vector((0, 0, 0)), 0.0
        else:
            a = math.radians(-90 + 360 * (i - 1) / (len(ORDER) - 1))  # stop 02 nearest the arriving camera
            at, rz = Vector((math.cos(a) * RING, math.sin(a) * RING, 0)), a + math.pi / 2
        _diorama(slug, at, rz, root, 20 + i)
        stops.append((slug, at))
    _filler(root, ctx)

    # the walk: a glowing ring between the core and the districts
    loop = [Vector((math.cos(2 * math.pi * i / 64) * PATH_R, math.sin(2 * math.pi * i / 64) * PATH_R, 0.03)) for i in range(64)]
    shapes.track(loop, 0.7, ctx.mat("slab"), name="ai_path").parent = root
    edges = []
    for sgn in (1, -1):
        rim = [q + Vector((q.x, q.y, 0)).normalized() * 0.37 * sgn + Vector((0, 0, 0.01)) for q in loop]
        edges.append(shapes.track(rim, 0.04, ctx.mat("teal", emission=2.5), name="edge"))
    g = shapes._join(edges, (0, 0, 0), "emit_ai_92")
    roles.name(g, "emit_ai_92")
    g.parent = root
    for i, q in enumerate(loop[::2]):
        _empty(f"path_tour_{i:02d}", q + Vector((0, 0, 0.05)), root)
    for i, (slug, at) in enumerate(stops):
        _empty(f"stop_{i + 1:02d}_{slug}", at + Vector((0, 0, 2.4 if i == 0 else 1.0)), root)

    guide = fox.fox(at=Vector((0, -PATH_R, 1.2)), parent=root)
    guide.scale = (1.15, 1.15, 1.15)

    for light in (o for o in bpy.data.objects if o.type == "LIGHT" and o.name.startswith("ai_")):
        light.data.energy *= overview.NIGHT["fill"]
    overview._night_lights()
    overview._light_for()
    bake.bake_island(col, "out/island_ai.png", size=2048, samples=samples, blocks=True)
    export.glb("out/island_ai.glb")
    stage.preview("out/island_ai_preview.png", location=(0, -26, 15), target=(0, 0, 0), size=(1280, 760))


if __name__ == "__main__":
    import time
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    started = time.time()
    build(int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 96)
    print(f"interior built in {time.time() - started:.1f} s")
