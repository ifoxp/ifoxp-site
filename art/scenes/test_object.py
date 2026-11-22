"""Pipeline proof: a bevelled box on a plane, baked and exported."""
import os
import sys

# the art folder, wherever it was copied: /w/art in Docker, ~/ifoxp/art on the PC
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402

from lib import bake, export, palette, stage  # noqa: E402

stage.empty_scene()
stage.add_sun()
stage.set_world()

col = bpy.data.collections.new("test")
bpy.context.scene.collection.children.link(col)

bpy.ops.mesh.primitive_plane_add(size=6)
plane = bpy.context.active_object
plane.data.materials.append(palette.material("test", "ground"))

bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
box = bpy.context.active_object
bevel = box.modifiers.new("bevel", "BEVEL")
bevel.width = 0.08
bevel.segments = 3
bpy.ops.object.modifier_apply(modifier="bevel")
box.data.materials.append(palette.material("test", "accent"))

for o in (plane, box):
    for c in o.users_collection:
        c.objects.unlink(o)
    col.objects.link(o)

bake.bake_island(col, "out/test_object.png", size=1024, samples=64)
export.glb("out/test_object.glb")
stage.preview("out/test_object_preview.png", location=(7, -7, 5.5), target=(0, 0, 0.6))
