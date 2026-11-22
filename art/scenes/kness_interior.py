"""The Kness island interior: the island at street level, for the guided
tour. The AI core stands in the middle (stop 01); the other headline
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
from scenes.islands import ai, ai_kit as kit, fox  # noqa: E402

R = 14.0
RING, OUTER, PATH_R = 7.0, 10.5, 8.8
STOPS = [  # (slug, angle deg or None for the centre, ring)
    ("ai-chat-platform", None, 0.0),
    ("team-planning", 0, RING),
    ("power-line-tools", 180, RING),
    ("calc-generator", 270, RING),
    ("research-assistant", 330, OUTER),
    ("meeting-notes", 30, OUTER),
    ("company-bot", 60, OUTER),
    ("price-search", 120, OUTER),
    ("erp-agents", 150, OUTER),
    ("youth-hackathon", 210, OUTER),
]


def _raw(x, y):
    """Ground for the interior: a flat plaza, a terraced rise behind the core
    for the turbines, gentle swells under the outer ring."""
    back = 2.2 * math.exp(-((y - 10.5) / 3.0) ** 2) * (0.85 + 0.15 * math.cos(x / 3.0))
    swell = 0.45 * max(0.0, math.hypot(x, y) - 9.0) / 5.0
    return max(0.0, max(back, swell) + 0.15 * ai.terrain.fbm(x * 0.25, y * 0.25, 7))


def _at(angle, ring):
    if angle is None:
        return Vector((0, 0, 0))
    a = math.radians(angle)
    return Vector((math.cos(a) * ring, math.sin(a) * ring, 0))


def _ground(p):
    return Vector((p.x, p.y, ai._height(p.x, p.y)))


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


def _emit(obj, n, root):
    roles.name(obj, f"emit_ai_{n}")
    obj.parent = root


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
    lines.parent = root
    ai._underside(R, random.Random(5), ctx, root)
    n = iter(range(20, 80))

    # stop 01: the AI core in the middle
    hall, core, centre = kit.data_center(at=_ground(Vector((0, 0, 0))))
    hall.parent = root
    _emit(core, next(n), root)
    _empty("sparks_ai", centre, root)

    # stop 02: team planning
    p = _ground(_at(0, RING))
    body, glow, sc, size = kit.ops_centre(at=p)
    for o in (body, glow):
        o.rotation_euler = (0, 0, math.radians(90))  # face the centre
    body.parent = root
    _emit(glow, next(n), root)
    rel = sc - p
    sc = p + Vector((-rel.y, rel.x, rel.z))
    _empty("screen_ai_tasks", sc, root, rotation=(0, 0, math.radians(90)), scale=(size[0], 1, size[1]))

    # stop 03: power-line tools, with a short line of pylons behind the table
    p = _ground(_at(180, RING))
    body, glow, sc, tilt, size = kit.drafting_table(at=p)
    for o in (body, glow):
        o.rotation_euler = (0, 0, math.radians(-90))
    body.parent = root
    _emit(glow, next(n), root)
    # the live profile lies on the tilted top: a -y-facing screen turned back by 90 deg - tilt
    _empty("screen_ai_profile", Vector((p.x, p.y, sc.z + 0.06)), root, rotation=(tilt - math.pi / 2, 0, math.radians(-90)),
           scale=(size[0], 1, size[1]))
    tips = []
    for k, yy in enumerate((-3.0, 0.0, 3.0)):
        b = _ground(Vector((p.x + 2.6, p.y + yy, 0)))  # inward: behind the table as the camera sees it
        py = shapes.pylon(5.6, ctx.mat("pylon"), location=b, name=f"ai_ipylon{k}")
        py.scale = (0.45, 0.45, 0.45)
        py.parent = root
        tips.append([b + Vector((s * 1.08, 0, 2.05)) for s in (-1, 1)])
    for side in (0, 1):
        pts = []
        for k in range(len(tips) - 1):
            span = shapes.catenary(tips[k][side], tips[k + 1][side], 0.35, 10)
            pts += span if k == 0 else span[1:]
        shapes.rope(pts, 0.02, ctx.mat("wire"), name="iwire").parent = root

    # stop 04: the generator, nearest the arriving camera
    p = _ground(_at(270, RING))
    body, glow, papers = kit.generator_machine(at=p)
    body.parent = root
    _emit(glow, next(n), root)
    for i, q in enumerate(papers):
        _empty(f"path_papers_{i:02d}", q, root)

    # secondary projects on the outer ring, each facing the centre
    for slug, angle, ring in STOPS[4:]:
        p = _ground(_at(angle, ring))
        body, glow = kit.small_landmark(slug, at=p)
        for o in (body, glow):
            o.rotation_euler = (0, 0, math.radians(angle + 90))
        body.parent = root
        _emit(glow, next(n), root)

    # behind the core: turbines on the rise, the substation and the tower
    for k, x in enumerate((-4.0, 0.0, 4.0)):
        b = _ground(Vector((x, 11.0, 0)))
        tower, rotor = kit.turbine(4.6, at=b, facing_deg=-8 + k * 8, name=f"ai_iturbine{k}")
        tower.parent = root
        roles.name(rotor, f"spin_z_{(0.18, 0.22, 0.26)[k]}")
        rotor.parent = root
        _empty(f"beacon_ai_{k + 1}", b + Vector((0, 0, 5.05)), root)
    pad, coils = kit.substation(at=_ground(Vector((5.5, 6.5, 0))))
    pad.parent = root
    _emit(coils, next(n), root)
    body, lit, mast = kit.hq_tower(at=_ground(Vector((-5.5, 6.5, 0))))
    body.parent = root
    _emit(lit, next(n), root)
    _empty("beacon_ai_0", mast, root)

    # the glowing path loop and the stops
    loop = [_ground(Vector((math.cos(2 * math.pi * i / 48) * PATH_R, math.sin(2 * math.pi * i / 48) * PATH_R, 0)))
            for i in range(48)]
    path = shapes.track([q + Vector((0, 0, 0.03)) for q in loop], 0.5, ctx.mat("slab"), name="ai_path")
    path.parent = root
    edges = []
    for sgn in (1, -1):
        rim = [q + Vector((q.x, q.y, 0)).normalized() * 0.27 * sgn + Vector((0, 0, 0.04)) for q in loop]
        edges.append(shapes.track(rim, 0.04, ctx.mat("teal", emission=2.5), name="edge"))
    _emit(shapes._join(edges, (0, 0, 0), "path_edges"), next(n), root)
    for i, q in enumerate(loop):
        _empty(f"path_tour_{i:02d}", q + Vector((0, 0, 0.04)), root)
    for i, (slug, angle, ring) in enumerate(STOPS):
        focus = _ground(_at(angle, ring)) + Vector((0, 0, 0.8 if i else 2.4))
        _empty(f"stop_{i + 1:02d}_{slug}", focus, root)

    guide = fox.fox(at=loop[36] + Vector((0, 0, 0.04)), parent=root)
    guide.scale = (1.8, 1.8, 1.8)  # big enough to read at tour distance

    for light in (o for o in bpy.data.objects if o.type == "LIGHT" and o.name.startswith("ai_")):
        light.data.energy *= overview.NIGHT["fill"]
    overview._night_lights()
    overview._light_for()
    bake.bake_island(col, "out/island_ai.png", size=2048, samples=samples, blocks=True)
    export.glb("out/island_ai.glb")
    stage.preview("out/island_ai_preview.png", location=(0, -24, 14), target=(0, 0, 0), size=(1280, 760))


if __name__ == "__main__":
    import time
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    started = time.time()
    build(int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 96)
    print(f"interior built in {time.time() - started:.1f} s")
