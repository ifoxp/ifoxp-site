"""glTF export. Images go out as WebP to keep the scene inside its download
budget; three.js reads them through EXT_texture_webp."""
import os

import bpy


def glb(path):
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
