"""Bakes light into textures, which is where the look comes from.

Every static mesh of an island is joined into one object (one draw call),
given a fresh lightmap UV, and baked with Cycles on CPU into a single image.
Moving and glowing parts stay separate so the world bundle can animate them;
each gets its own small bake. The baked image then replaces the palette
materials, so at runtime a mesh needs only its texture."""
import math
import os
import time

import bpy
from mathutils import Matrix

from lib import stage

ANIMATED = ("spin_", "pick_", "emit_", "flow_", "car_", "solo_", "fox_")


def bake_island(collection, out_png, size=2048, samples=64, blocks=False):
    """blocks=True: the island is cubes. Its faces get their colour as vertex
    colours and the image holds light only; the runtime draws the cubes
    (colour, shade, seams) per pixel, so they stay sharp at any distance."""
    view_layer = bpy.context.view_layer
    meshes = [o for o in collection.all_objects if o.type == "MESH"]
    for o in meshes:
        if o.name.startswith("pick_"):
            o.hide_render = True
    static = [o for o in meshes if not o.name.startswith(ANIMATED)]
    # the fox is not baked: it keeps its own colours and is lit at runtime, wherever it flies
    moving = [o for o in meshes if o.name.startswith(("spin_", "emit_", "flow_", "car_"))
              and not o.name.startswith("emit_fox")]
    solos = [o for o in meshes if o.name.startswith("solo_")]  # gathered before the join frees the rest
    hidden = [o for o in meshes if o.name.startswith(("car_", "spin_", "fox_", "emit_fox")) and not o.hide_render]
    if not static:
        raise ValueError(f"collection {collection.name} has no static meshes")

    bpy.ops.object.select_all(action="DESELECT")
    for o in static:
        o.select_set(True)
    view_layer.objects.active = static[0]
    if len(static) > 1:
        bpy.ops.object.join()
    joined = view_layer.objects.active
    joined.name = f"baked_{collection.name}"
    # keep the mesh in the island root's coordinates: the runtime finds the
    # cubes from them
    joined.data.transform(joined.matrix_basis)
    joined.matrix_basis = Matrix.Identity(4)
    # merge coplanar faces (flat terraces, box sides): same shape, far fewer
    # vertices, which keeps the scene inside its download budget
    dec = joined.modifiers.new("planar", "DECIMATE")
    dec.decimate_type = "DISSOLVE"
    dec.angle_limit = math.radians(2)
    dec.delimit = {"NORMAL", "MATERIAL"}  # merged faces keep their own colour for the bake
    bpy.ops.object.modifier_apply(modifier="planar")
    if blocks:
        face_colours(joined)
    # parts that move would leave their shadows behind in the static bake
    for o in hidden:
        o.hide_render = True
    _bake([joined], [out_png], size, samples, light_only=blocks)
    # solo parts: long thin static meshes (the sky track) that would get a few
    # noisy texels in the shared atlas; each brings its own strip UVs and gets
    # its own image, as wide as it is long
    stem, ext = os.path.splitext(out_png)
    for o in solos:
        size_ = tuple(o["solo_size"]) if "solo_size" in o else (2048, 64)
        _bake([o], [f"{stem}_{o.name}{ext}"], size_, max(256, samples), keep_uv=True)
    for o in hidden:
        o.hide_render = False

    stem, ext = os.path.splitext(out_png)
    if moving:
        # small props cover a few dozen pixels on screen; half the samples is plenty
        _bake(moving, [f"{stem}_{o.name}{ext}" for o in moving], 512, max(64, samples // 2))
    return joined


def bake_each(objects, out_stem, size=512, samples=64):
    """Bakes objects that must keep their names (bridges, props the world
    bundle finds by name), all in one Cycles call."""
    if objects:
        _bake(list(objects), [f"{out_stem}_{o.name}.png" for o in objects], size, samples)


CELL_CODES = {0.125: 1, 0.25: 2, 0.5: 3}


def face_colours(obj):
    """Writes each face's albedo and block code into a corner colour
    attribute: rgb is the albedo, alpha is k / 255 with
    k = pattern * 16 + glow * 8 + cube * 2 + 1, where cube is 0 for a plain
    face and 1/2/3 for cubes of 1/8, 1/4, 1/2 m, glow is 1 when the face
    emits, and pattern is voxel.PATTERNS. The low bit is always set, a marker
    the art test checks. world/src/material.ts reads it back."""
    me = obj.data
    info = []
    for slot in obj.material_slots:
        m = slot.material
        pattern = 0
        if m is not None and "albedo" in m:
            rgb, cell, emit = list(m["albedo"]), float(m["cell"]), float(m["emit"])
            pattern = int(m.get("pattern", 0))
        else:
            bsdf = m.node_tree.nodes.get("Principled BSDF") if m is not None else None
            rgb = list(bsdf.inputs["Base Color"].default_value)[:3] if bsdf else [0.8, 0.8, 0.8]
            cell = 0.0
            emit = bsdf.inputs["Emission Strength"].default_value if bsdf else 0.0
            pattern = int(m.get("pattern", 0)) if m is not None else 0
        k = pattern * 16 + (8 if emit > 0 else 0) + CELL_CODES.get(cell, 0) * 2 + 1
        info.append((rgb, k / 255))
    attr = me.color_attributes.new("block", "BYTE_COLOR", "CORNER")
    for poly in me.polygons:
        rgb, a = info[poly.material_index] if info else ([0.8, 0.8, 0.8], 1 / 255)
        for li in poly.loop_indices:
            attr.data[li].color = (*rgb, a)
    me.color_attributes.active_color = attr


def _require_light(img, name):
    """A GPU backend that is only half installed (OptiX in WSL on mismatched
    driver libraries) finishes a bake without errors and writes pure black.
    Stop the build instead of exporting a dark world."""
    import numpy as np

    px = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(px)
    rgb = px.reshape(-1, 4)[::97, :3]
    if float(rgb.max()) < 0.02:
        raise RuntimeError(f"bake of {name} came out black: the render device produced no light")


def _halve(img):
    import numpy as np

    px = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    px[:, :3] *= 0.5
    img.pixels.foreach_set(px.ravel())


def _bake(objs, out_pngs, size, samples, light_only=False, keep_uv=False):
    """One Cycles bake for several objects, each into its own image.

    Every bake call makes Cycles prepare the whole scene again, which costs
    seconds; baking twenty small props one by one spent more time preparing
    than baking. Each object gets its own copies of its materials so that
    shared palette materials don't point two objects at one image."""
    scene = bpy.context.scene
    view_layer = bpy.context.view_layer
    jobs = []
    for obj in objs:
        me = obj.data
        if me.users > 1:
            obj.data = me = me.copy()
        if not keep_uv:
            while me.uv_layers:
                me.uv_layers.remove(me.uv_layers[0])
            me.uv_layers.new(name="lightmap")
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            view_layer.objects.active = obj
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            try:
                bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
            except RuntimeError:
                raise RuntimeError(f"smart_project failed on {obj.name} ({len(me.polygons)} faces, mode {obj.mode})")
            bpy.ops.object.mode_set(mode="OBJECT")

        w, h = size if isinstance(size, tuple) else (size, size)
        img = bpy.data.images.new(f"bake_{obj.name}", w, h, alpha=False, float_buffer=light_only)
        for slot in obj.material_slots:
            if slot.material is None:
                continue
            if len(objs) > 1:
                slot.material = slot.material.copy()
            node = slot.material.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = img
            slot.material.node_tree.nodes.active = node
        jobs.append((obj, img))

    scene.render.engine = "CYCLES"
    stage.use_device(os.environ.get("ART_BAKE_DEVICE") or os.environ.get("ART_DEVICE", ""))
    scene.cycles.samples = samples
    scene.render.bake.margin = 6
    scene.render.bake.use_clear = True
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    view_layer.objects.active = objs[0]
    started = time.time()
    if light_only:
        # irradiance without the surface colour; the colour lives in the vertices
        bake = scene.render.bake
        bake.use_pass_direct, bake.use_pass_indirect, bake.use_pass_color = True, True, False
        bpy.ops.object.bake(type="DIFFUSE")
    else:
        bpy.ops.object.bake(type="COMBINED")
    print(f"bake {len(objs)} object(s) from {objs[0].name}: {time.time() - started:.1f} s "
          f"on {scene.cycles.device}, {size}px, {samples} samples")

    for (obj, img), out_png in zip(jobs, out_pngs):
        _require_light(img, obj.name)
        os.makedirs(os.path.dirname(out_png) or ".", exist_ok=True)
        if light_only:
            _halve(img)  # stores up to twice white in 8 bits; the runtime doubles it back
        img.filepath_raw = out_png
        img.file_format = "PNG"
        img.save()
        if light_only:  # export the 8-bit file, not the float buffer
            img = bpy.data.images.load(os.path.abspath(out_png))
        baked = bpy.data.materials.new(f"baked_{obj.name}")
        baked.use_nodes = True
        nt = baked.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 1.0
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        obj.data.materials.clear()
        obj.data.materials.append(baked)
