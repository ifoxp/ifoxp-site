"""glTF export. Images go out as WebP to keep the scene inside its download
budget; three.js reads them through EXT_texture_webp."""
import os

import bpy
from mathutils import Matrix


def _pivot_empties():
    """Animated parts (spin_, car_) become an empty that carries the role and
    the transform, holding the mesh as <name>_mesh. Quantization folds each
    mesh's bounding-box centre into its node; on an empty-held mesh that lands
    on the child, so the runtime still turns and moves the part about its pivot."""
    for obj in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("spin_", "car_"))]:
        role, mat = obj.name, obj.matrix_basis.copy()
        parent = obj.parent
        obj.name = f"{role}_mesh"
        holder = bpy.data.objects.new(role, None)
        for col in obj.users_collection:
            col.objects.link(holder)
        holder.parent = parent
        holder.matrix_basis = mat
        obj.parent = holder
        obj.matrix_basis = Matrix.Identity(4)


def glb(path):
    _pivot_empties()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        export_apply=True,
        export_extras=False,
        export_image_format="WEBP",
        export_cameras=False,
        export_lights=False,
        export_vertex_color="ACTIVE",
        export_normals=False,  # flat faces: the runtime shader derives them (world/src/loader.ts)  # the Games blocks carry per-face colour (bake.face_colours)
    )
