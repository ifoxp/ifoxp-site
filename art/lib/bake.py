"""Bakes light into textures, which is where the look comes from.

Every static mesh of an island is joined into one object (one draw call),
given a fresh lightmap UV, and baked with Cycles on CPU into a single image.
Moving and glowing parts stay separate so the world bundle can animate them;
each gets its own small bake. The baked image then replaces the palette
materials, so at runtime a mesh needs only its texture."""
import math
import os

import bpy

ANIMATED = ("spin_", "pick_", "emit_", "car_")


def bake_island(collection, out_png, size=2048, samples=64):
    view_layer = bpy.context.view_layer
    meshes = [o for o in collection.all_objects if o.type == "MESH"]
    for o in meshes:
        if o.name.startswith("pick_"):
            o.hide_render = True
    static = [o for o in meshes if not o.name.startswith(ANIMATED)]
    moving = [o for o in meshes if o.name.startswith(("spin_", "emit_", "car_"))]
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
    _bake_object(joined, out_png, size, samples)

    stem, ext = os.path.splitext(out_png)
    for o in moving:
        _bake_object(o, f"{stem}_{o.name}{ext}", 512, samples)
    return joined


def bake_each(objects, out_stem, size=512, samples=64):
    """Bakes objects one by one, keeping their names (bridges, props that the
    world bundle must find by name)."""
    for o in objects:
        _bake_object(o, f"{out_stem}_{o.name}.png", size, samples)


def _bake_object(obj, out_png, size, samples):
    scene = bpy.context.scene
    view_layer = bpy.context.view_layer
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
    added = []
    for slot in obj.material_slots:
        mat = slot.material
        if mat is None:
            continue
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = img
        mat.node_tree.nodes.active = node
        added.append((mat, node))

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.render.bake.margin = 6
    scene.render.bake.use_clear = True
    bpy.ops.object.bake(type="COMBINED")

    os.makedirs(os.path.dirname(out_png) or ".", exist_ok=True)
    img.filepath_raw = out_png
    img.file_format = "PNG"
    img.save()

    for mat, node in added:
        mat.node_tree.nodes.remove(node)
    baked = bpy.data.materials.new(f"baked_{obj.name}")
    baked.use_nodes = True
    nt = baked.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 1.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    me.materials.clear()
    me.materials.append(baked)
