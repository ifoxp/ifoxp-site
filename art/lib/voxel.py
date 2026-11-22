"""Blocks: a sparse grid of cubes turned into one mesh of only the faces that
can be seen, and a material that makes each cube read as a cube.

Big merged walls of one flat colour lose their blocks (the old Games island
looked like a pile of smears). The block material gives every cube its own
small shade shift and a darker seam along its edges. Both come from the
cube's position, so they survive the planar dissolve before the bake and end
up painted into the baked texture. Grids must line up with world multiples
of their cell for the seams to land on the cube edges."""
import bmesh
import bpy

from lib import palette

# outward corners per face direction, counter-clockwise seen from outside
_FACES = {
    (1, 0, 0): ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
    (-1, 0, 0): ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)),
    (0, 1, 0): ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
    (0, -1, 0): ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
    (0, 0, 1): ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
    (0, 0, -1): ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)),
}
_cache = {}
# surface pattern per swatch, drawn by the runtime (world/src/material.ts):
# 1 grass, 2 dirt, 3 stone, 4 planks, 5 leaves, 6 roof tiles, 7 soft speckle;
# 8 circuit traces (set on palette materials too, e.g. the Systems column tops)
PATTERNS = {"grass": 1, "grass_b": 1, "dirt": 2, "stone": 3, "stone_b": 3, "deep": 3, "plank": 4, "trunk": 4,
            "leaf_green": 5, "leaf_teal": 5, "leaf_a": 5, "leaf_b": 5, "pine": 5, "roof": 6, "snow": 7, "sand": 7}


class Grid:
    """Cubes of edge `cell`; cube (i, j, k) spans [i*cell, (i+1)*cell] on x
    and so on. A cube's material is an index, or (top, side, bottom)."""

    def __init__(self, cell):
        self.cell = cell
        self.cells = {}

    def put(self, i, j, k, mat):
        self.cells[(i, j, k)] = mat

    def drop(self, i, j, k):
        self.cells.pop((i, j, k), None)

    def has(self, i, j, k):
        return (i, j, k) in self.cells

    def box(self, i0, j0, k0, i1, j1, k1, mat):
        """Fills the cubes from (i0, j0, k0) up to, not including, (i1, j1, k1)."""
        for i in range(i0, i1):
            for j in range(j0, j1):
                for k in range(k0, k1):
                    self.cells[(i, j, k)] = mat

    def mesh(self, name, mats):
        bm = bmesh.new()
        verts = {}
        c = self.cell

        def v(a, b, z):
            key = (a, b, z)
            if key not in verts:
                verts[key] = bm.verts.new((a * c, b * c, z * c))
            return verts[key]

        for (i, j, k), m in self.cells.items():
            for d, corners in _FACES.items():
                if (i + d[0], j + d[1], k + d[2]) in self.cells:
                    continue
                f = bm.faces.new([v(i + a, j + b, k + z) for a, b, z in corners])
                if isinstance(m, tuple):
                    f.material_index = m[0] if d[2] > 0 else (m[2] if d[2] < 0 else m[1])
                else:
                    f.material_index = m
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for mat in mats:
            me.materials.append(mat)
        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)
        return obj


def block_material(island, swatch, cell, emission=0.0, jitter=0.09, seam=0.24):
    """A palette colour whose cubes each get a shade within +-jitter and a
    seam darkened by `seam` along their edges."""
    key = (island, swatch, cell, emission, jitter, seam)
    try:
        if key in _cache and _cache[key].name in bpy.data.materials:
            return _cache[key]
    except ReferenceError:  # a new scene freed it
        pass
    mat = bpy.data.materials.new(f"{island}_{swatch}_b{cell:g}" + (f"_e{emission:g}" if emission else ""))
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85

    def vec(op, a, b=None, scale=None):
        node = nodes.new("ShaderNodeVectorMath")
        node.operation = op
        for idx, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, tuple):
                node.inputs[idx].default_value = x
            else:
                links.new(x, node.inputs[idx])
        if scale is not None:
            if isinstance(scale, (int, float)):
                node.inputs["Scale"].default_value = scale
            else:
                links.new(scale, node.inputs["Scale"])
        return node.outputs["Vector"]

    def num(op, a, b):
        node = nodes.new("ShaderNodeMath")
        node.operation = op
        for idx, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                node.inputs[idx].default_value = x
            else:
                links.new(x, node.inputs[idx])
        return node.outputs[0]

    geo = nodes.new("ShaderNodeNewGeometry")
    pos, nrm = geo.outputs["Position"], geo.outputs["Normal"]
    # which cube: step half a cube inward from the face, then floor
    inner = vec("ADD", pos, vec("SCALE", nrm, scale=-0.5 * cell))
    cube = vec("FLOOR", vec("SCALE", inner, scale=1.0 / cell))
    noise = nodes.new("ShaderNodeTexWhiteNoise")
    noise.noise_dimensions = "3D"
    links.new(cube, noise.inputs["Vector"])
    shade = num("ADD", num("MULTIPLY", noise.outputs["Value"], 2 * jitter), 1.0 - jitter)

    # distance to the nearest cube edge across the face (the axis along the
    # normal is pushed out of the minimum by adding |normal|)
    f = vec("FRACTION", vec("SCALE", pos, scale=1.0 / cell))
    edge = vec("ADD", vec("MINIMUM", f, vec("SUBTRACT", (1.0, 1.0, 1.0), f)), vec("ABSOLUTE", nrm))
    xyz = nodes.new("ShaderNodeSeparateXYZ")
    links.new(edge, xyz.inputs["Vector"])
    nearest = num("MINIMUM", num("MINIMUM", xyz.outputs["X"], xyz.outputs["Y"]), xyz.outputs["Z"])
    ramp = nodes.new("ShaderNodeMapRange")
    ramp.interpolation_type = "SMOOTHSTEP"
    links.new(nearest, ramp.inputs["Value"])
    ramp.inputs["From Min"].default_value = 0.0
    ramp.inputs["From Max"].default_value = 0.09
    ramp.inputs["To Min"].default_value = 1.0 - seam
    ramp.inputs["To Max"].default_value = 1.0

    rgb = nodes.new("ShaderNodeRGB")
    rgb.outputs["Color"].default_value = palette.srgb_to_linear(palette.load()[island][swatch])
    colour = vec("SCALE", rgb.outputs["Color"], scale=num("MULTIPLY", shade, ramp.outputs["Result"]))
    links.new(colour, bsdf.inputs["Base Color"])
    if emission:
        links.new(colour, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission
    # read by bake.face_colours: the runtime redraws the cube from these
    mat["albedo"] = list(rgb.outputs["Color"].default_value)[:3]
    mat["cell"] = cell
    mat["emit"] = emission
    mat["pattern"] = PATTERNS.get(swatch, 0)
    _cache[key] = mat
    return mat
