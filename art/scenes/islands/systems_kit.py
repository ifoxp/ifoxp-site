"""Hero props of the Systems island (complex things taken to release): hard
surface, slate and graphite with cyan and amber light. Each is judged in the
studio before it goes on the island; glowing parts come back as separate
objects so the island can give them emit roles."""
import math
import random

import bpy
from mathutils import Vector

from lib import palette, shapes


def _m(swatch, emission=0.0):
    return palette.material("systems", swatch, emission)


def _placed(objs, at):
    for o in objs:
        o.location = Vector(o.location) + Vector(at)
    return objs


def server_cluster(at=(0, 0, 0), seed=4):
    """Server monoliths of different heights in a half ring (the home server
    and its admin panel): graphite cases with vertical light strips and rows
    of status lights. Returns (cases, glow)."""
    rnd = random.Random(seed)
    cases, glow = [], []
    for k in range(6):
        a = math.pi * (0.15 + 0.7 * k / 5)
        x, y = math.cos(a) * 1.4, math.sin(a) * 0.9
        h = rnd.uniform(1.4, 2.6)
        cases.append(shapes.beveled_box(0.5, h, 0.5, 0.03, _m("monolith"), "case", (x, y, 0)))
        cases.append(shapes.beveled_box(0.56, 0.06, 0.56, 0.02, _m("steel"), "cap", (x, y, h)))
        swatch = "neon_cyan" if k % 2 else "amber"
        # a light strip down the face turned to the centre of the ring
        nx, ny = -math.cos(a), -math.sin(a)
        glow.append(shapes.beveled_box(0.05, h * 0.8, 0.02, 0.0, _m(swatch, emission=3.5), "strip",
                                       (x + nx * 0.26, y + ny * 0.26, h * 0.1)))
        for row in range(int(h / 0.25)):
            if rnd.random() < 0.6:
                glow.append(shapes.beveled_box(0.04, 0.03, 0.02, 0.0, _m("led_green" if rnd.random() < 0.7 else "red", emission=4.0),
                                               "led", (x + nx * 0.26 + 0.12 * ny, y + ny * 0.26 - 0.12 * nx, 0.2 + row * 0.25)))
        glow[-1].rotation_euler = (0, 0, a)
    return (shapes._join(_placed(cases, at), (0, 0, 0), "systems_servers"),
            shapes._join(_placed(glow, at), (0, 0, 0), "systems_servers_glow"))


def phone(at=(0, 0, 0), facing=0.0):
    """A phone the size of a door, standing on a little stand: Kermo's remote
    control. Returns (body, screen); the beam leaves from its screen."""
    body = [shapes.beveled_box(0.6, 1.15, 0.09, 0.05, _m("phone"), "phone", (0, 0, 0.12)),
            shapes.beveled_box(0.5, 0.12, 0.3, 0.03, _m("steel"), "stand", (0, 0.05, 0))]
    screen = [shapes.beveled_box(0.52, 1.0, 0.01, 0.0, _m("screen_cyan", emission=1.4), "screen", (0, -0.05, 0.2))]
    # app tiles on the screen: a row of buttons (the remote control)
    for i in range(3):
        for j in range(2):
            screen.append(shapes.beveled_box(0.12, 0.12, 0.012, 0.0, _m("amber", emission=3.0), "tile",
                                             (-0.15 + i * 0.15, -0.06, 0.35 + j * 0.18)))
    objs = body + screen
    for o in objs:
        o.location = Vector(o.location)
    b = shapes._join(body, (0, 0, 0), "systems_phone")
    s = shapes._join(screen, (0, 0, 0), "systems_phone_screen")
    for o in (b, s):
        o.rotation_euler = (0, 0, facing)
        o.location = Vector(o.location) + Vector(at)
    return b, s


def pc_station(at=(0, 0, 0), facing=0.0):
    """A desk with a monitor and a tower: the computer the phone controls.
    Returns (body, glow)."""
    body = [shapes.beveled_box(1.4, 0.06, 0.6, 0.02, _m("steel"), "desk", (0, 0, 0.72)),
            shapes.beveled_box(0.06, 0.72, 0.5, 0.0, _m("pc"), "leg", (-0.62, 0, 0)),
            shapes.beveled_box(0.06, 0.72, 0.5, 0.0, _m("pc"), "leg", (0.62, 0, 0)),
            shapes.beveled_box(0.95, 0.6, 0.05, 0.02, _m("pc"), "monitor", (0, 0.05, 0.92)),
            shapes.beveled_box(0.08, 0.15, 0.08, 0.0, _m("pc"), "neck", (0, 0.1, 0.78)),
            shapes.beveled_box(0.3, 0.6, 0.55, 0.03, _m("pc"), "tower", (0.95, 0, 0))]
    glow = [shapes.beveled_box(0.86, 0.5, 0.01, 0.0, _m("screen_cyan", emission=1.4), "display", (0, 0.02, 0.97)),
            shapes.beveled_box(0.02, 0.45, 0.01, 0.0, _m("neon_cyan", emission=4.0), "tower_light", (0.95, -0.28, 0.08))]
    # lines of code on the display
    rnd = random.Random(2)
    for i in range(7):
        w = rnd.uniform(0.2, 0.6)
        glow.append(shapes.beveled_box(w, 0.025, 0.012, 0.0, _m("amber" if i % 3 == 0 else "led_green", emission=3.0), "code",
                                       (-0.36 + w / 2 + (0.06 if i % 2 else 0), 0.01, 1.4 - i * 0.06)))
    b = shapes._join(body, (0, 0, 0), "systems_pc")
    g = shapes._join(glow, (0, 0, 0), "systems_pc_glow")
    for o in (b, g):
        o.rotation_euler = (0, 0, facing)
        o.location = Vector(o.location) + Vector(at)
    return b, g


def sensor_board(at=(0, 0, 0), seed=6):
    """A circuit board the size of a table (the sensor project): green board,
    a big chip, small chips with pins, capacitors, and status LEDs.
    Returns (board, glow)."""
    rnd = random.Random(seed)
    parts = [shapes.beveled_box(2.0, 0.08, 1.3, 0.01, _m("pcb"), "pcb", (0, 0, 0.25)),
             shapes.beveled_box(1.9, 0.25, 1.2, 0.0, _m("basalt_side"), "standoff", (0, 0, 0)),
             shapes.beveled_box(0.5, 0.08, 0.5, 0.02, _m("chip"), "cpu", (0.0, 0.05, 0.33))]
    for k in range(5):
        x, y = rnd.uniform(-0.8, 0.8), rnd.uniform(-0.5, 0.5)
        if abs(x) < 0.4 and abs(y) < 0.4:
            continue
        parts.append(shapes.beveled_box(0.22, 0.05, 0.14, 0.01, _m("chip"), "chip", (x, y, 0.33)))
        for p in range(4):
            parts.append(shapes.beveled_box(0.02, 0.03, 0.03, 0.0, _m("pin"), "pin", (x - 0.08 + p * 0.053, y - 0.085, 0.31)))
    for k in range(4):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.05, depth=0.14, location=(-0.85 + k * 0.12, 0.5, 0.4))
        cap = bpy.context.active_object
        cap.data.materials.append(_m("steel"))
        parts.append(cap)
    glow = [shapes.beveled_box(0.05, 0.03, 0.05, 0.0, _m(("led_green", "red", "amber", "neon_cyan")[k % 4], emission=5.0),
                               "led", (0.75 - k * 0.1, -0.55, 0.33)) for k in range(6)]
    # traces on the board from the chip to its edges
    for k, (dx, dy) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1))):
        length = 0.75 if dy == 0 else 0.42
        glow.append(shapes.beveled_box(0.025 if dx == 0 else length, 0.005, length if dx == 0 else 0.025, 0.0,
                                       _m("amber", emission=2.5), "trace",
                                       (dx * (0.25 + length / 2) if dx and not dy else 0, dy * (0.25 + length / 2) if dy and not dx else 0, 0.33)))
    return (shapes._join(_placed(parts, at), (0, 0, 0), "systems_board"),
            shapes._join(_placed(glow, at), (0, 0, 0), "systems_board_glow"))


def neon_car(name):
    """A low street racer with a glowing underbody, nose to -y."""
    body = [shapes.beveled_box(0.26, 0.07, 0.48, 0.03, _m("chip"), f"{name}_body", (0, 0, 0.04)),
            shapes.beveled_box(0.2, 0.06, 0.2, 0.02, _m("phone"), f"{name}_roof", (0, 0.04, 0.11)),
            shapes.beveled_box(0.27, 0.015, 0.49, 0.0, _m("neon_pink", emission=5.0), f"{name}_glow", (0, 0, 0.02)),
            shapes.beveled_box(0.2, 0.02, 0.02, 0.0, _m("red", emission=5.0), f"{name}_tail", (0, 0.245, 0.08))]
    return shapes._join(body, (0, 0, 0), name)
