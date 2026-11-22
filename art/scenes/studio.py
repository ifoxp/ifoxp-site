"""The studio: one hero prop on a block plinth under its island's light,
rendered from three angles into one sheet, so a prop is judged up close
before it goes on the island. Run: art/run.sh scenes/studio.py -- portal

Writes out/studio_<prop>.png (three views side by side)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import stage, voxel  # noqa: E402
from scenes import overview  # noqa: E402
from scenes.islands import ai_kit, fox, kness_dioramas, systems_kit  # noqa: E402
from scenes.islands import games_kit as kit  # noqa: E402


def _trees():
    for n, kind in enumerate(("oak", "pine", "autumn", "magic", "teal")):
        kit.tree(kind, 40 + n, at=((n - 2) * 2.0, 0, 0), name=f"tree_{kind}")


def _trophies():
    kit.trophy("7", 3, 0.9, at=(-0.75, 0, 0), name="t7")
    kit.trophy("3", 4, 1.0, at=(0.75, 0, 0), name="t3")


def _cars():
    for n, colour in enumerate(("car_a", "car_b", "car_c")):
        c = kit.car(colour, name=f"car{n}")
        c.location = ((n - 1) * 0.7, 0.3 * n, 0)


def _lamps():
    for n in range(3):
        kit.lamp(at=((n - 1) * 0.8, 0, 0))


def _kness():
    ai_kit.hq_tower(at=(-2.2, 0.6, 0))
    ai_kit.data_center(at=(1.4, 0.6, 0))
    ai_kit.capacity_board(at=(-1.2, -2.2, 0))
    ai_kit.substation(at=(2.0, -2.2, 0))


def _systems():
    systems_kit.server_cluster(at=(-1.6, 0.8, 0))
    systems_kit.phone(at=(1.8, 0.4, 0))
    systems_kit.pc_station(at=(0.2, 0.2, 0))
    systems_kit.sensor_board(at=(1.2, -1.8, 0))
    car = systems_kit.neon_car("car")
    car.location = (-1.0, -1.6, 0)


def _solar():
    for c in range(4):
        for r in range(2):
            ai_kit.solar_panel(at=((c - 1.5) * 0.66, r * 0.62, 0))


def _turbine():
    ai_kit.turbine(4.2, at=(0, 0, 0), facing_deg=-10)


def _components():
    import random
    from mathutils import Vector
    from scenes.islands import systems
    class C:  # the island's palette shortcut, for the component builder
        island = "systems"
        def mat(self, swatch, emission=0.0):
            from lib import palette
            return palette.material("systems", swatch, emission)
    tops = [((i % 4 - 1.5) * 1.0, (i // 4 - 1) * 1.0, 0.0) for i in range(12)]
    systems._components(bpy.data.objects.new("root", None), C(), random.Random(3), [], tops)


def _diorama(slug):
    def build():
        d = kness_dioramas.BUILDERS[slug]()
        for _, obj, pivot in d.get("spins", []):
            pass  # the molecule already sits where it spins
    return build


# prop: (builder, look-at point, camera distance)
PROPS = {
    "portal": (lambda: kit.portal(), (0, 0, 1.9), 9.5),
    "trees": (_trees, (0, 0, 1.6), 11.0),
    "trophies": (_trophies, (0, 0, 0.9), 4.2),
    "cars": (_cars, (0, 0, 0.1), 2.6),
    "systems": (_systems, (0, -0.2, 0.9), 7.5),
    "solar": (_solar, (0, 0.3, 0.6), 3.6),
    "hq": (lambda: ai_kit.hq_tower(), (0, 0, 2.6), 11.0),
    "board": (lambda: ai_kit.capacity_board(), (0, 0, 1.4), 4.2),
    "datacenter": (lambda: ai_kit.data_center(), (0, -0.2, 2.0), 8.5),
    "substation": (lambda: ai_kit.substation(), (0, 0, 0.4), 3.6),
    "turbine": (_turbine, (0, 0, 2.6), 9.0),
    "servers": (lambda: systems_kit.server_cluster(), (0, 0.5, 1.2), 5.5),
    "pc": (lambda: systems_kit.pc_station(), (0.3, 0, 0.8), 3.2),
    "phone": (lambda: systems_kit.phone(), (0, 0, 0.7), 2.4),
    "sensorboard": (lambda: systems_kit.sensor_board(), (0, 0, 0.3), 3.0),
    "components": (_components, (0, 0, 0.4), 5.0),
    "ops": (lambda: ai_kit.ops_centre(), (0, -0.5, 1.0), 6.5),
    "drafting": (lambda: ai_kit.drafting_table(), (0, 0, 0.8), 3.6),
    "generator": (lambda: ai_kit.generator_machine(), (0, 0, 0.8), 4.4),
    "secondary": (lambda: [ai_kit.small_landmark(k, at=((i % 3 - 1) * 1.8, (i // 3) * 1.8 - 0.9, 0)) for i, k in enumerate(
        ("research-assistant", "meeting-notes", "company-bot", "price-search", "erp-agents", "youth-hackathon"))],
        (0, 0, 0.5), 7.0),
    "fox": (lambda: fox.fox(at=(0, 0, 0.35)), (0, 0, 0.9), 2.6),
    "people": (lambda: [kness_dioramas.person((x, 0, 0), sh, 0.4 * x) for x, sh in
                        ((-0.6, "shirt_a"), (-0.2, "shirt_b"), (0.21, "shirt_c"), (0.62, "shirt_d"))], (0, 0, 0.5), 2.4),
    **{f"d_{slug}": (_diorama(slug), (0, 0, 1.3), 9.5) for slug in kness_dioramas.BUILDERS},
    "d_ai-chat-platform": (_diorama("ai-chat-platform"), (0, 0, 2.2), 13.0),  # the core floats high: frame it whole
    "kness": (_kness, (0, -0.4, 1.4), 9.0),
    "lamps": (_lamps, (0, 0, 0.75), 3.2),
    "workshop": (lambda: kit.workshop(at=(-1.0, 0.0, 0)), (0.3, 0, 1.4), 8.0),
}
VIEWS = ((-90, 14), (-40, 28), (-140, 48))  # (azimuth from +x, elevation), degrees


def _plinth():
    g = voxel.Grid(0.5)
    mats = [voxel.block_material("games", "grass", 0.5), voxel.block_material("games", "dirt", 0.5)]
    for i in range(-14, 14):
        for j in range(-10, 10):
            g.put(i, j, -1, 0)
            g.put(i, j, -2, 1)
    g.mesh("plinth", mats)


def main(prop):
    build, target, dist = PROPS[prop]
    stage.empty_scene()
    stage.add_sun()
    stage.set_world()
    overview._light_for()
    _plinth()
    build()
    fill = bpy.data.lights.new("fill", "AREA")
    fill.energy, fill.color, fill.size = 400 * (dist / 6) ** 2, (0.62, 0.42, 1.0), 4
    lamp = bpy.data.objects.new("fill", fill)
    bpy.context.scene.collection.objects.link(lamp)
    lamp.location = Vector(target) + Vector((dist * 0.5, -dist * 0.6, dist * 0.7))
    lamp.rotation_euler = (Vector(target) - lamp.location).to_track_quat("-Z", "Y").to_euler()

    os.makedirs("out", exist_ok=True)
    shots = []
    for n, (az, el) in enumerate(VIEWS):
        a, e = math.radians(az), math.radians(el)
        loc = Vector(target) + dist * Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
        path = f"out/studio_{prop}_{n}.png"
        _render(path, loc, target)
        shots.append(path)
    _sheet(shots, f"out/studio_{prop}.png")


def _render(path, location, target, size=(640, 480), samples=48):
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("cam")
    cam_data.angle = math.radians(40)
    cam_data.sensor_fit = "VERTICAL"
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = location
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    stage.use_device(os.environ.get("ART_DEVICE", ""))
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def _sheet(paths, out):
    import numpy as np

    rows = []
    for p in paths:
        img = bpy.data.images.load(os.path.abspath(p))
        w, h = img.size
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        rows.append(px.reshape(h, w, 4))
    sheet = np.concatenate(rows, axis=1)
    h, w = sheet.shape[:2]
    img = bpy.data.images.new("sheet", w, h, alpha=False)
    img.pixels.foreach_set(sheet.ravel())
    img.filepath_raw = os.path.abspath(out)
    img.file_format = "PNG"
    img.save()
    for p in paths:
        os.remove(p)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["portal"]
    for prop in argv:
        main(prop)
