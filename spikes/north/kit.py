# The dressing kit: tools every asset script shares.
#   variant(src, seed, size)    a unique copy of a source mesh: size, squash, turn, tilt, sunk into the ground
#   rock_look(mat)              per-object hue/value jitter and a colder, greyer rock (Object Info Random)
#   snowcap(obj, seed, ...)     real snow on top: a pillow layer over the upward faces, none under overhangs
#   drift(obj, seed, ...)       a snow skirt around the base: the object sits in the snow, not on it
#   stage(sc)                   a snowy test ground, a sky for fill, a low warm sun, AgX
#   sheet(sc, items, frame, out) one render per variant, put together into one contact sheet PNG
import bpy, bmesh, os, math
import numpy as np
from mathutils import Vector, Matrix, noise, kdtree
from mathutils.bvhtree import BVHTree
from lib import node, coords, snow_bsdf, unlink_all, use_gpu

HDRI_DIR = os.path.expanduser('~/ff/hdri')

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)

def mesh_arrays(me):
    co = np.empty(len(me.vertices) * 3, np.float64); me.vertices.foreach_get('co', co)
    nr = np.empty(len(me.vertices) * 3, np.float64); me.vertex_normals.foreach_get('vector', nr)
    ed = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get('vertices', ed)
    return co.reshape(-1, 3), nr.reshape(-1, 3), ed.reshape(-1, 2)

def laplace(f, ed, n, k=0.5):
    """One smoothing pass of a per-vertex field (scalars or vectors) over the mesh edges."""
    s = np.zeros_like(f); np.add.at(s, ed[:, 0], f[ed[:, 1]]); np.add.at(s, ed[:, 1], f[ed[:, 0]])
    deg = np.bincount(ed.ravel(), minlength=n).astype(np.float64)
    deg = deg.reshape(-1, *([1] * (f.ndim - 1)))
    return np.where(deg > 0, (1 - k) * f + k * s / np.maximum(deg, 1), f)

def fractal(p, seed, scale, octaves=3):
    """3-D noise in 0..1 at each point."""
    off = Vector((seed * 17.31, seed * 5.77, seed * 11.13))
    return np.array([noise.fractal(Vector(q) * scale + off, 1.0, 2.0, octaves) for q in p]) * .5 + .5

# ---------------------------------------------------------------- variation
def variant(src, seed, size, squash=.22, tilt=12.0, sink=(.08, .25)):
    """A unique copy of src: biggest side = size (m), squashed per axis, turned, tilted and
    sunk part-way into z=0. Scale and turn are baked into the mesh, so 'up' stays world up."""
    rng = np.random.default_rng(seed)
    o = src.copy(); o.data = src.data.copy(); o.name = f'{src.name}.v{seed}'
    k = size / max(src.dimensions)
    S = Matrix.Diagonal((*(k * np.exp(rng.normal(0, squash, 3))), 1))
    R = Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, 'Z') @ \
        Matrix.Rotation(math.radians(rng.normal(0, tilt)), 4, 'X') @ Matrix.Rotation(math.radians(rng.normal(0, tilt)), 4, 'Y')
    o.matrix_world = Matrix.Identity(4)
    o.data.transform(R @ S); o.data.update()
    co, _, _ = mesh_arrays(o.data)
    c = (co.min(0) + co.max(0)) / 2; h = co[:, 2].max() - co[:, 2].min()
    flat = smoothstep(.45, .25, h / (co.max(0) - co.min(0))[:2].max())        # a thin slab sits deeper, or it looks laid on top
    o.data.transform(Matrix.Translation((-c[0], -c[1], -co[:, 2].min() - (rng.uniform(*sink) + .15 * flat) * h))); o.data.update()
    o['seed'] = seed
    return o

def rock_look(mat, saturation=(.1, .35), value=(.95, 1.3), hue=.015, cool=(.82, .9, 1.0), frost=.28):
    """Every rock that uses mat gets its own tone, and the warm photoscans turn colder and greyer."""
    if mat.get('look'): return
    nt = mat.node_tree; L = nt.links.new
    p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not p or not p.inputs['Base Color'].links: return
    src = p.inputs['Base Color'].links[0].from_socket
    oi = node(nt, 'ShaderNodeObjectInfo'); hs = node(nt, 'ShaderNodeHueSaturation')
    for inp, (a, b) in (('Hue', (.5 - hue, .5 + hue)), ('Saturation', saturation), ('Value', value)):
        r = node(nt, 'ShaderNodeMapRange'); r.inputs['To Min'].default_value = a; r.inputs['To Max'].default_value = b
        sh = node(nt, 'ShaderNodeMath', operation='FRACT'); m = node(nt, 'ShaderNodeMath', operation='MULTIPLY')
        m.inputs[1].default_value = {'Hue': 1.0, 'Saturation': 7.13, 'Value': 13.7}[inp]          # three different numbers from one random
        L(oi.outputs['Random'], m.inputs[0]); L(m.outputs[0], sh.inputs[0]); L(sh.outputs[0], r.inputs['Value'])
        L(r.outputs['Result'], hs.inputs[inp])
    L(src, hs.inputs['Color'])
    mul = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mul.inputs['Factor'].default_value = 1.0
    cin = [k for k in mul.inputs if k.type == 'RGBA']; L(hs.outputs['Color'], cin[0]); cin[1].default_value = (*cool, 1)   # Nordic granite: blue-grey, not desert tan
    col = [k for k in mul.outputs if k.type == 'RGBA'][0]
    tc = node(nt, 'ShaderNodeTexCoord')
    lich = node(nt, 'ShaderNodeTexNoise', Scale=14.0, Detail=6.0, Roughness=.6); L(tc.outputs['Object'], lich.inputs['Vector'])
    lm = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); lm.inputs['From Min'].default_value = .54; lm.inputs['From Max'].default_value = .64
    lm.inputs['To Max'].default_value = .6; L(lich.outputs['Fac'], lm.inputs['Value'])
    gn = node(nt, 'ShaderNodeNewGeometry'); gz = node(nt, 'ShaderNodeSeparateXYZ'); L(gn.outputs['Normal'], gz.inputs['Vector'])
    gu = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); gu.inputs['From Min'].default_value = -.1; gu.inputs['From Max'].default_value = .6
    L(gz.outputs['Z'], gu.inputs['Value'])
    lf = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(lm.outputs['Result'], lf.inputs[0]); L(gu.outputs['Result'], lf.inputs[1])
    lmix = node(nt, 'ShaderNodeMix', data_type='RGBA'); li = [k for k in lmix.inputs if k.type == 'RGBA']
    L(lf.outputs[0], lmix.inputs['Factor']); L(col, li[0]); li[1].default_value = (.44, .46, .39, 1)      # small green-ochre crust lichen on the exposed faces
    ao = node(nt, 'ShaderNodeAmbientOcclusion', samples=8); ao.inputs['Distance'].default_value = .12
    am = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); am.inputs['From Min'].default_value = .75; am.inputs['From Max'].default_value = .35
    am.inputs['To Max'].default_value = .8; L(ao.outputs['AO'], am.inputs['Value'])
    mmix = node(nt, 'ShaderNodeMix', data_type='RGBA'); mi = [k for k in mmix.inputs if k.type == 'RGBA']
    L(am.outputs['Result'], mmix.inputs['Factor']); L([k for k in lmix.outputs if k.type == 'RGBA'][0], mi[0]); mi[1].default_value = (.05, .08, .03, 1)   # dark moss in the cracks
    fr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); fr.inputs['From Min'].default_value = .35; fr.inputs['From Max'].default_value = .95
    fr.inputs['To Max'].default_value = frost; L(gz.outputs['Z'], fr.inputs['Value'])
    fmix = node(nt, 'ShaderNodeMix', data_type='RGBA'); fi = [k for k in fmix.inputs if k.type == 'RGBA']
    L(fr.outputs['Result'], fmix.inputs['Factor']); L([k for k in mmix.outputs if k.type == 'RGBA'][0], fi[0]); fi[1].default_value = (.72, .76, .82, 1)   # frost: a soft lift on what faces up
    L([k for k in fmix.outputs if k.type == 'RGBA'][0], p.inputs['Base Color'])
    mat['look'] = True

# ---------------------------------------------------------------- snow
_snow_mat = None
def snow_material():
    global _snow_mat
    if _snow_mat: return _snow_mat
    m = bpy.data.materials.new('snow'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial')
    geo = node(nt, 'ShaderNodeNewGeometry')                       # world space: ground, drifts and caps share one pattern, no seams
    co = node(nt, 'ShaderNodeVectorMath', operation='SCALE'); co.inputs['Scale'].default_value = 1 / 1.6; L(geo.outputs['Position'], co.inputs[0]); co = co.outputs[0]
    s = snow_bsdf(nt, co)
    s.inputs['Subsurface Weight'].default_value = .5; s.inputs['Subsurface Scale'].default_value = .03
    s.inputs['Base Color'].default_value = (.78, .82, .88, 1)
    for nm_ in [x for x in nt.nodes if x.type == 'NORMAL_MAP']: nm_.inputs['Strength'].default_value = .3             # real snow, not paper white: keeps the highlights from clipping
    glint = node(nt, 'ShaderNodeTexVoronoi', Scale=900.0, Randomness=1.0); L(geo.outputs['Position'], glint.inputs['Vector'])
    gr = node(nt, 'ShaderNodeMapRange', interpolation_type='LINEAR'); gr.inputs['From Min'].default_value = .985; gr.inputs['From Max'].default_value = 1.0
    gr.inputs['To Min'].default_value = 0.0; gr.inputs['To Max'].default_value = .6
    L(glint.outputs['Color'], gr.inputs['Value'])          # a few sparkles: ice crystals catching the sun
    L(gr.outputs['Result'], s.inputs['Specular IOR Level'])
    rip = node(nt, 'ShaderNodeTexNoise', Scale=14.0, Detail=4.0); L(geo.outputs['Position'], rip.inputs['Vector'])
    bump = node(nt, 'ShaderNodeBump', Strength=.12, Distance=.01); L(rip.outputs['Fac'], bump.inputs['Height'])
    nm = s.inputs['Normal'].links[0].from_socket; L(nm, bump.inputs['Normal']); L(bump.outputs['Normal'], s.inputs['Normal'])
    L(s.outputs[0], out.inputs['Surface'])
    _snow_mat = m
    return m

def snowcap(obj, seed, depth=.08, cover=.45, voxel=None, wind=(0.4, 0.0), island=.05, shed=(.77, .94), peaks=.8, name=None):
    """A snow layer resting on obj: on faces that look up (cover = how steep it still holds, 0..1),
    not where something above shades it from the falling snow, thicker in hollows and to leeward,
    with soft round edges. Built from a voxel copy of obj pulled back onto its surface, so the
    layer has even topology and never cuts into the rock. Returns the snow object, parented to obj."""
    co0, _, _ = mesh_arrays(obj.data)
    size = (co0.max(0) - co0.min(0)).max()
    voxel = voxel or max(.012, size / 70)
    tmp = bpy.data.objects.new('tmp', obj.data); bpy.context.scene.collection.objects.link(tmp)
    rm = tmp.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = voxel
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    # drop what faces down (the sides stay, so the layer can tuck under the rim), then sit every vertex back on the rock
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -.35], context='FACES')
    rock = BVHTree.FromPolygons([v.co for v in obj.data.vertices], [p.vertices for p in obj.data.polygons])
    for v in bm.verts:
        hit = rock.find_nearest(v.co)
        if hit[0] is not None: v.co = hit[0]
    bm.to_mesh(me); bm.free(); me.update()
    co, nr, ed = mesh_arrays(me); n = len(co)
    # where snow can lie: faces that look up, not shaded from the sky by the rock itself
    up = nr[:, 2] + (fractal(co, seed, 2.5 / size) - .5) * .2
    hold = smoothstep(1 - cover - .08, 1 - cover + .08, up)
    wv = Vector((wind[0], wind[1], 1)).normalized()
    for i in np.nonzero(hold > 0)[0]:
        if rock.ray_cast(Vector(co[i] + nr[i] * voxel * 1.5), wv)[0] is not None: hold[i] = 0
    def closing(mask, r):
        c = mask.copy(); k = int(r / voxel) + 1
        for _ in range(k): np.maximum.at(c, ed[:, 0], c[ed[:, 1]].copy()); np.maximum.at(c, ed[:, 1], c[ed[:, 0]].copy())
        for _ in range(k): np.minimum.at(c, ed[:, 0], c[ed[:, 1]].copy()); np.minimum.at(c, ed[:, 1], c[ed[:, 0]].copy())
        return c
    # a full cap is not cheese: close holes up to ~25 cm on flat tops, ~15 cm up to 40 degrees, never on the sides
    hold = np.maximum(hold, np.maximum(closing(hold, 2.6 * island) * smoothstep(.88, .94, nr[:, 2]), closing(hold, 1.6 * island) * smoothstep(.6, .8, nr[:, 2])))
    for _ in range(3): hold = laplace(hold, ed, n, .5)          # no one-vertex holes: snow edges are curves
    # how far each vertex is from the edge of its patch, along the surface
    el = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1)
    R = depth * 3.5                                            # the layer reaches full depth this far in from its edge
    dist = np.where(hold > .5, 1e9, 0.0)
    for _ in range(int(R / voxel) + 3):
        nd = dist.copy(); np.minimum.at(nd, ed[:, 0], dist[ed[:, 1]] + el); np.minimum.at(nd, ed[:, 1], dist[ed[:, 0]] + el)
        dist = nd
    dist = np.minimum(dist, R)
    # islands under ~4x `island` across (a knob, a small ledge) keep only the frost in the rock shader
    md = dist.copy(); inside = (hold[ed[:, 0]] > .5) & (hold[ed[:, 1]] > .5)
    for _ in range(int(2 * island / voxel) + 3):
        np.maximum.at(md, ed[inside, 0], md[ed[inside, 1]]); np.maximum.at(md, ed[inside, 1], md[ed[inside, 0]])
    lee = 1 + .5 * np.clip(-(nr[:, 0] * wind[0] + nr[:, 1] * wind[1]) / max(1e-6, math.hypot(*wind)), -1, 1)
    # wind signature: the windward edge is cut short and crisp, the leeward one carries a small cornice (below)
    wn = np.array(wind[:2]) / max(1e-6, math.hypot(*wind))
    cen = co[hold > .5, :2].mean(0) if (hold > .5).any() else co[:, :2].mean(0)
    side = (co[:, :2] - cen) @ wn; side /= max(1e-6, np.abs(side).max())          # +1 windward .. -1 leeward
    leeside = np.clip(-side, 0, 1)
    Rl = R * (.45 + .55 * smoothstep(-.2, .4, -side))
    d = depth * smoothstep(0, Rl, dist) * smoothstep(island, 2 * island, md) * lee * (.8 + .4 * fractal(co, seed + 7, 3 / size))
    nzs = nr[:, 2].copy()
    for _ in range(4): nzs = laplace(nzs, ed, n, .5)
    d *= .25 + .75 * smoothstep(*shed, nzs)                    # rock: full depth up to ~20 degrees, a thin skin by ~40, shoulders bare (a log keeps its loaf)
    sm = co.copy()
    for _ in range(int(R / voxel) + 4): sm = laplace(sm, ed, n, .5)
    peak = np.einsum('ij,ij->i', co - sm, nr) / max(R, 1e-6)                 # > 0 where the rock comes to a point or ridge
    d *= 1 - peaks * smoothstep(.02, .08, peak)                # peaks and ridges get a dusting, not a scoop
    for _ in range(3): d = laplace(d, ed, n, .5)
    # lift almost straight up; where the layer thins out it dives under the rock, so the visible
    # rim is the smooth line where the two surfaces cross, at a shallow angle - no wall, no overhang
    dirv = nr * .15 + np.array([0, 0, 1.0]) * .85; dirv /= np.linalg.norm(dirv, axis=1, keepdims=True)
    rim = smoothstep(0, depth * .12, d)
    p = co + dirv * d[:, None] + nr * (voxel * (1.4 * rim - .7))[:, None]          # +0.7 voxel at full depth: covers knobs finer than the voxel copy
    q = p.copy(); w = rim[:, None]
    for _ in range(int(R / voxel) + 6): q = w * laplace(q, ed, n, .5) + (1 - w) * p   # snow bridges the rock's dips and bumps
    q[:, 2] = np.maximum(q[:, 2], p[:, 2] - d * .5)                                     # ...but never thins below half its depth
    mv = q - p; ln = np.linalg.norm(mv, axis=1); lim = d * .6 + voxel * .3
    q = p + mv * np.minimum(1, lim / np.maximum(ln, 1e-9))[:, None]                    # ...and never strays further than its own depth: no webs across gaps
    lip = depth * .7 * leeside ** 1.5 * rim * (1 - smoothstep(0, R, dist))               # the cornice: the leeward rim curls out past the rock
    q[:, :2] -= wn * lip[:, None]; q[:, 2] += lip * .25
    p = q
    me.vertices.foreach_set('co', p.astype(np.float32).ravel())
    under = rim < .02
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(under[v.index] for v in f.verts)], context='FACES')
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    me.materials.clear(); me.materials.append(snow_material())
    s = bpy.data.objects.new(name or obj.name + '.snow', me); s.parent = obj
    return s

def drift(obj, seed, height=.14, reach=.6, wind=(0.4, 0.0), res=.03, fillet=.04):
    """A snow skirt around obj's base: highest against the rock, gone at `reach` metres out,
    piled up to leeward. Its rim tucks a few millimetres under the ground snow."""
    co, _, _ = mesh_arrays(obj.data)
    band = co[np.abs(co[:, 2]) < max(.03, (co[:, 2].max() - co[:, 2].min()) * .04)]
    if len(band) < 8: band = co[np.argsort(np.abs(co[:, 2]))[:200]]
    kd = kdtree.KDTree(len(band))
    for i, q in enumerate(band): kd.insert((q[0], q[1], 0), i)
    kd.balance()
    lo = band[:, :2].min(0) - reach * 5.5; hi = band[:, :2].max(0) + reach * 5.5
    nx, ny = (np.ceil((hi - lo) / res).astype(int) + 1)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=nx, y_subdivisions=ny, size=1)
    g = unlink_all(bpy.context.active_object); g.name = obj.name + '.drift'
    me = g.data; gp, _, _ = mesh_arrays(me)
    gp[:, 0] = lo[0] + (gp[:, 0] + .5) * (hi[0] - lo[0]); gp[:, 1] = lo[1] + (gp[:, 1] + .5) * (hi[1] - lo[1])
    dist = np.array([kd.find((x, y, 0))[2] for x, y in gp[:, :2]])
    toward = gp[:, :2] - band[:, :2].mean(0); toward /= np.maximum(np.linalg.norm(toward, axis=1, keepdims=True), 1e-6)
    wn = np.array(wind) / max(1e-6, math.hypot(*wind))
    lee = toward @ -wn
    amp = height * (1.15 + .8 * lee) * (.85 + .3 * fractal(gp, seed + 3, 1.2 / reach))
    amp = np.minimum(amp, height * 1.4)
    rch = reach * (.55 + .45 * smoothstep(-1, 0, lee) + 3.3 * np.clip(lee, 0, 1) ** 2) * (.85 + .3 * fractal(gp * [1, 1, 0], seed + 5, .8 / reach))   # short steep windward side, a long tail to leeward
    t = dist / rch
    gp[:, 2] = amp * np.exp(-3 * t * t) + fillet * np.exp(-(dist / .08) ** 2) - .006 * smoothstep(1.2, 1.6, t)   # a fillet at the rock; the rim tucks under the ground
    me.vertices.foreach_set('co', gp.astype(np.float32).ravel())
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(t[v.index] > 1.6 for v in f.verts)], context='FACES')
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    me.materials.append(snow_material()); g.parent = obj
    return g

# ---------------------------------------------------------------- test stage
def stage(sc, sun_az=125.0, sun_el=16.0, hdri='kloppenheim_06_puresky', samples=96, exposure=-.6):
    """Snow ground to the horizon, a misty sky as cool fill, a low warm sun, AgX."""
    sc.render.engine = 'CYCLES'; use_gpu(sc)
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try: sc.view_settings.look = look; break
        except TypeError: pass
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(HDRI_DIR, hdri + '.hdr'))
    nt.links.new(env.outputs['Color'], bg.inputs['Color']); nt.links.new(bg.outputs[0], out.inputs[0]); bg.inputs['Strength'].default_value = .4
    sc.view_settings.exposure = exposure
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 6.0; sun.color = (1, .76, .52); sun.angle = math.radians(1.5)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(90 - sun_el), 0, math.radians(sun_az))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=300, y_subdivisions=300, size=600)   # past the horizon
    gr = bpy.context.active_object; gr.name = 'ground'
    gp, _, _ = mesh_arrays(gr.data)
    gp[:, 2] = (fractal(gp, 1, .25, 4) - .5) * .25 * smoothstep(4, 8, np.hypot(gp[:, 0], gp[:, 1]))   # flat where the asset stands
    gr.data.vertices.foreach_set('co', gp.astype(np.float32).ravel())
    gr.data.polygons.foreach_set('use_smooth', np.ones(len(gr.data.polygons), bool)); gr.data.update()
    gr.data.materials.append(snow_material())
    return gr

def aim(cam, target, dist, height, az=0.0, lens=50):
    """Put cam `dist` metres from target (horizontally) at `height`, looking at it from azimuth az (deg)."""
    a = math.radians(az)
    cam.location = Vector(target) + Vector((math.sin(a) * dist, -math.cos(a) * dist, 0)); cam.location.z = height
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens

def sheet(sc, items, frame, out, cols=4, size=(320, 240)):
    """Render each item (frame(item) sets up the shot) and tile the renders into one PNG."""
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    rows = math.ceil(len(items) / cols); W, H = size
    canvas = np.zeros((rows * H, cols * W, 4), np.float32); canvas[..., 3] = 1
    tmp = out + '.cell.png'
    for i, it in enumerate(items):
        frame(it); sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp); px = np.array(im.pixels[:], np.float32).reshape(H, W, 4); bpy.data.images.remove(im)
        r, c = divmod(i, cols)
        canvas[(rows - 1 - r) * H:(rows - r) * H, c * W:(c + 1) * W] = px      # image rows run bottom-up
        print(f'sheet {i + 1}/{len(items)}', flush=True)
    os.remove(tmp)
    im = bpy.data.images.new('sheet', cols * W, rows * H, alpha=False)
    im.pixels.foreach_set(canvas.ravel()); im.filepath_raw = out; im.file_format = 'PNG'; im.save()
    print('SHEET', out)
