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
        for o in (shapes.beveled_box(0.5, h, 0.5, 0.03, _m("monolith"), "case", (x, y, 0)),
                  shapes.beveled_box(0.56, 0.06, 0.56, 0.02, _m("steel"), "cap", (x, y, h))):
            o.rotation_euler = (0, 0, a + math.pi / 2)  # each rack faces the ring's centre
            cases.append(o)
        nx0, ny0 = -math.cos(a), -math.sin(a)
        # drive bays: dark slots stacked up the face, a vent band near the top
        for row in range(int(h / 0.18)):
            slot = shapes.beveled_box(0.26, 0.06, 0.012, 0.0, _m("chip"), "bay",
                                      (x + nx0 * 0.255 + 0.06 * ny0, y + ny0 * 0.255 - 0.06 * nx0, 0.1 + row * 0.18))
            slot.rotation_euler = (0, 0, a + math.pi / 2)
            cases.append(slot)
        if k < 5:  # a cable bundle sagging to the next rack
            a2 = math.pi * (0.15 + 0.7 * (k + 1) / 5)
            p0 = Vector((x, y, h + 0.04))
            p1 = Vector((math.cos(a2) * 1.4, math.sin(a2) * 0.9, h + 0.04))
            cases.append(shapes.rope(shapes.catenary(p0, p1, 0.25, 8), 0.03, _m("chip"), name="cable"))
        swatch = "neon_cyan" if k % 2 else "amber"
        # a light strip down the face turned to the centre of the ring
        nx, ny = -math.cos(a), -math.sin(a)
        strip = shapes.beveled_box(0.05, h * 0.8, 0.02, 0.0, _m(swatch, emission=3.5), "strip",
                                   (x + nx * 0.26 - 0.15 * ny, y + ny * 0.26 + 0.15 * nx, h * 0.1))
        strip.rotation_euler = (0, 0, a + math.pi / 2)
        glow.append(strip)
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
    body += [shapes.beveled_box(0.18, 0.18, 0.03, 0.04, _m("chip"), "camera", (-0.14, 0.055, 1.02)),
             shapes.beveled_box(0.02, 0.16, 0.03, 0.0, _m("steel"), "button", (0.31, 0, 0.9)),
             shapes.beveled_box(0.02, 0.08, 0.03, 0.0, _m("steel"), "button", (0.31, 0, 0.7))]
    body.append(shapes.rope(shapes.catenary(Vector((0, 0.03, 0.12)), Vector((0.35, 0.5, 0.0)), 0.06, 8), 0.012, _m("chip"),
                            name="cable"))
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
    body += [shapes.beveled_box(0.5, 0.02, 0.16, 0.005, _m("chip"), "keyboard", (0, -0.15, 0.78)),
             shapes.beveled_box(0.05, 0.02, 0.08, 0.01, _m("chip"), "mouse", (0.36, -0.15, 0.78)),
             shapes.beveled_box(0.3, 0.02, 0.18, 0.01, _m("pc"), "monitor_base", (0, 0.1, 0.78)),
             shapes.beveled_box(0.03, 0.4, 0.03, 0.0, _m("steel"), "lamp_arm", (-0.58, 0.15, 0.78)),
             shapes.beveled_box(0.14, 0.05, 0.08, 0.01, _m("steel"), "lamp_head", (-0.52, 0.12, 1.16)),
             # a chair pulled up to the desk
             shapes.beveled_box(0.46, 0.08, 0.44, 0.04, _m("chip"), "seat", (0.05, -0.62, 0.42)),
             shapes.beveled_box(0.46, 0.55, 0.07, 0.04, _m("chip"), "back", (0.05, -0.82, 0.48)),
             shapes.beveled_box(0.05, 0.42, 0.05, 0.0, _m("steel"), "column", (0.05, -0.62, 0.0)),
             shapes.beveled_box(0.5, 0.03, 0.5, 0.01, _m("steel"), "star", (0.05, -0.62, 0.0))]
    glow = [shapes.beveled_box(0.86, 0.5, 0.01, 0.0, _m("screen_cyan", emission=1.4), "display", (0, 0.02, 0.97)),
            shapes.beveled_box(0.1, 0.01, 0.06, 0.0, _m("amber", emission=4.0), "lamp_light", (-0.52, 0.12, 1.155)),
            shapes.beveled_box(0.02, 0.45, 0.01, 0.0, _m("neon_cyan", emission=4.0), "tower_light", (0.95, -0.28, 0.08))]
    for k in range(2):  # fan rings glowing through the tower's side glass
        bpy.ops.mesh.primitive_torus_add(major_radius=0.09, minor_radius=0.012, major_segments=20, minor_segments=4,
                                         location=(1.105, 0.0 + (k - 0.5) * 0.24, 0.32), rotation=(0, math.pi / 2, 0))
        ring = bpy.context.active_object
        ring.data.materials.append(_m("neon_pink" if k else "neon_cyan", emission=4.0))
        glow.append(ring)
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
    for side in (-1, 1):  # pin headers along both long edges
        parts.append(shapes.beveled_box(1.6, 0.06, 0.06, 0.0, _m("chip"), "header", (0, side * 0.58, 0.33)))
        for k in range(20):
            parts.append(shapes.beveled_box(0.015, 0.08, 0.015, 0.0, _m("pin"), "pin", (-0.76 + k * 0.08, side * 0.58, 0.33)))
    for k, (sx, sy) in enumerate(((0.55, 0.25), (0.75, 0.05))):  # round sensor modules
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.08, depth=0.05, location=(sx, sy, 0.355))
        sens = bpy.context.active_object
        sens.data.materials.append(_m("steel"))
        parts.append(sens)
    parts += [shapes.beveled_box(0.02, 0.4, 0.02, 0.0, _m("steel"), "antenna", (-0.92, -0.45, 0.33)),
              shapes.beveled_box(0.14, 0.08, 0.12, 0.01, _m("steel"), "usb", (-1.0, 0.1, 0.33))]
    for hx, hy in ((-0.92, -0.58), (0.92, -0.58), (-0.92, 0.58), (0.92, 0.58)):
        parts.append(shapes.beveled_box(0.06, 0.012, 0.06, 0.02, _m("pin"), "hole", (hx, hy, 0.33)))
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
