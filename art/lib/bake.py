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

from lib import stage

ANIMATED = ("spin_", "pick_", "emit_", "flow_", "car_")


def bake_island(collection, out_png, size=2048, samples=64):
    view_layer = bpy.context.view_layer
    meshes = [o for o in collection.all_objects if o.type == "MESH"]
    for o in meshes:
        if o.name.startswith("pick_"):
            o.hide_render = True
    static = [o for o in meshes if not o.name.startswith(ANIMATED)]
    moving = [o for o in meshes if o.name.startswith(("spin_", "emit_", "flow_", "car_"))]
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
    # merge coplanar faces (flat terraces, box sides): same shape, far fewer
    # vertices, which keeps the scene inside its download budget
    dec = joined.modifiers.new("planar", "DECIMATE")
    dec.decimate_type = "DISSOLVE"
    dec.angle_limit = math.radians(2)
    dec.delimit = {"NORMAL", "MATERIAL"}  # merged faces keep their own colour for the bake
    bpy.ops.object.modifier_apply(modifier="planar")
    _bake([joined], [out_png], size, samples)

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


def _bake(objs, out_pngs, size, samples):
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
        while me.uv_layers:
            me.uv_layers.remove(me.uv_layers[0])
        me.uv_layers.new(name="lightmap")
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")

        img = bpy.data.images.new(f"bake_{obj.name}", size, size, alpha=False)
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
    bpy.ops.object.bake(type="COMBINED")
    print(f"bake {len(objs)} object(s) from {objs[0].name}: {time.time() - started:.1f} s "
          f"on {scene.cycles.device}, {size}px, {samples} samples")

    for (obj, img), out_png in zip(jobs, out_pngs):
        _require_light(img, obj.name)
        os.makedirs(os.path.dirname(out_png) or ".", exist_ok=True)
        img.filepath_raw = out_png
        img.file_format = "PNG"
        img.save()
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
