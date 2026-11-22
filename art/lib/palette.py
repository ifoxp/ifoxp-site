"""Palette swatches from art/palette.json as Blender materials.

art/palette.json is shared with the world bundle, so a colour is changed in one
place. Materials are flat colours: the look comes from the baked light, not
from textures."""
import json
import os

import bpy

_PATH = os.path.join(os.path.dirname(__file__), "..", "palette.json")
_cache = {}


def load():
    with open(_PATH, encoding="utf-8") as f:
        return json.load(f)


def srgb_to_linear(hex_colour):
    h = hex_colour.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def material(island, swatch, emission=0.0):
    """One material per (island, swatch, emission); emission > 0 makes it glow."""
    key = (island, swatch, emission)
    try:
        if key in _cache and _cache[key].name in bpy.data.materials:
            return _cache[key]
    except ReferenceError:  # a new scene freed it
        pass
    colour = srgb_to_linear(load()[island][swatch])
    mat = bpy.data.materials.new(f"{island}_{swatch}" + (f"_e{emission:g}" if emission else ""))
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = 0.85
    if emission:
        bsdf.inputs["Emission Color"].default_value = colour
        bsdf.inputs["Emission Strength"].default_value = emission
    _cache[key] = mat
    return mat
