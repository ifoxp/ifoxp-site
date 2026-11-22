"""The parts every scene shares: an empty scene, one sun, one sky, and a
preview render. One sun direction for the whole world keeps the islands
lit as one place."""
import math
import os

import bpy
from mathutils import Vector

from lib import palette

SUN_AZIMUTH = math.radians(135)
SUN_ELEVATION = math.radians(22)  # low sun: long shadows, warm drama


def empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = _device()
    return scene


def use_device(kind=None):
    """Switches Cycles to a GPU backend: ART_BAKE_DEVICE for bakes, ART_DEVICE
    for renders. On the PC, OptiX bakes ~5x faster than CUDA but its preview
    render crashes, and its bakes come out black (the WSL OptiX libraries come
    from a slightly different driver), so both use CUDA for now."""
    bpy.context.scene.cycles.device = _device(kind)


def _device(kind=None):
    """GPU when the render node asks for it (ART_DEVICE=CUDA/OPTIX), else CPU."""
    kind = kind if kind is not None else os.environ.get("ART_DEVICE", "")
    if kind not in ("CUDA", "OPTIX"):
        return "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = kind
    prefs.get_devices()
    gpus = [d for d in prefs.devices if d.type == kind]
    for d in prefs.devices:
        d.use = d.type == kind
    return "GPU" if gpus else "CPU"


def add_sun(strength=3.0, colour=(1.0, 0.96, 0.9), azimuth=None, elevation=None):
    """azimuth / elevation in degrees override the world's shared sun (variants)."""
    az = math.radians(azimuth) if azimuth is not None else SUN_AZIMUTH
    el = math.radians(elevation) if elevation is not None else SUN_ELEVATION
    data = bpy.data.lights.new("sun", "SUN")
    data.energy = strength
    data.color = colour
    data.angle = math.radians(4)
    sun = bpy.data.objects.new("sun", data)
    bpy.context.scene.collection.objects.link(sun)
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return sun


def set_world(strength=0.9):
    world = bpy.data.worlds.new("world")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = palette.srgb_to_linear(palette.load()["sky"]["horizon"])
    bg.inputs["Strength"].default_value = strength
    return world


def preview(path, location, target, lens_fov_deg=42, size=(960, 540), samples=24):
    """Renders the scene as the browser will show it: baked materials shown
    unlit, so the preview cannot look better than the real thing."""
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("preview_cam")
    cam_data.angle = math.radians(lens_fov_deg)
    cam_data.sensor_fit = "VERTICAL"
    cam = bpy.data.objects.new("preview_cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = Vector(location)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    use_device(os.environ.get("ART_DEVICE", ""))
    swapped = _unlit_swap()
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.film_transparent = False
    scene.cycles.samples = samples
    try:
        scene.cycles.use_denoising = True
    except AttributeError:
        pass
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    _unlit_restore(swapped)
    bpy.data.objects.remove(cam)


def _unlit_swap():
    """Baked materials get a temporary emission shader for the preview."""
    swapped = []
    for mat in bpy.data.materials:
        if not mat.name.startswith("baked_") or not mat.use_nodes:
            continue
        nt = mat.node_tree
        tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not tex or not out:
            continue
        old = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].links else None
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(tex.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        swapped.append((mat, em, old))
    return swapped


def _unlit_restore(swapped):
    for mat, em, old in swapped:
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        if old:
            nt.links.new(old, out.inputs["Surface"])
        nt.nodes.remove(em)
