# Shared pieces for the Blender scenes: value noise in numpy, node helpers,
# the snow-and-rock terrain material and a heightfield grid.
import bpy, sys, os
import numpy as np

FF = os.environ.get('FF_ROOT') or os.path.expanduser('~/ff')   # the work folder: ~/ff in WSL, G:/Claude/ff on Windows
TEX = os.path.join(FF, 'tex')
MODELS = os.path.join(FF, 'models')

def use_gpu(sc):
    """Render on the PC's RTX card: OptiX (the RT cores, ~2x CUDA) when Blender runs natively on Windows, CUDA under
    WSL (OptiX fails to compile its kernel there). No card: stop (the owner: renders run on the GPU only, never the CPU)."""
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        kind = os.environ.get('GPU_API') or ('OPTIX' if sys.platform == 'win32' else 'CUDA')
        prefs.compute_device_type = kind; prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        for d in prefs.devices: d.use = d in gpus
        if gpus:
            sc.cycles.device = 'GPU'
            sc.render.use_persistent_data = True        # keep the built scene between frames and layers
            try: sc.cycles.denoising_use_gpu = os.environ.get('GPU_DENOISE', '1') == '1'   # denoise on the card too, not on the CPU between frames
            except AttributeError: pass
            print('RENDER ON', gpus[0].name); return True
    except Exception as e:
        print('no GPU:', e)
    raise SystemExit('NO GPU: the RTX 5070 was not found; refusing to render on the CPU (owner: GPU only; tell the owner)')

# ---------------------------------------------------------------- noise
def vnoise(x, y, seed):
    xi = np.floor(x).astype(np.int64); yi = np.floor(y).astype(np.int64)
    xf = x - xi; yf = y - yi
    def h(ix, iy):
        n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xffffffff
        n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
        return ((n ^ (n >> 16)) & 0xffff) / 65535.0
    u = xf * xf * (3 - 2 * xf); v = yf * yf * (3 - 2 * yf)
    a, b, c, d = h(xi, yi), h(xi + 1, yi), h(xi, yi + 1), h(xi + 1, yi + 1)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v

def fbm(x, y, octaves=5, seed=0):
    s, amp, f = 0.0, 0.5, 1.0
    for o in range(octaves):
        s = s + vnoise(x * f, y * f, seed + o) * amp
        f *= 2.03; amp *= 0.5
    return s

def ridged(x, y, octaves=8, seed=0):
    s, amp, f, w = 0.0, 0.55, 1.0, 1.0
    for o in range(octaves):
        r = 1 - np.abs(vnoise(x * f, y * f, seed + o) * 2 - 1)
        r = r * r * w
        w = np.clip(r * 2.2, 0, 1)
        s = s + r * amp
        f *= 2.07; amp *= 0.5
    return s

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)

def at(fn, x, y):
    """A height function evaluated at one point."""
    return float(fn(np.array([float(x)]), np.array([float(y)]))[0])

# ---------------------------------------------------------------- nodes
def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n

def img(nt, name, coord, non_color=False, box=True):
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.join(TEX, name + '.jpg'), check_existing=True)
    if non_color: t.image.colorspace_settings.name = 'Non-Color'
    if box: t.projection = 'BOX'; t.projection_blend = 0.25
    nt.links.new(coord, t.inputs['Vector'])
    return t

def fog_mix(nt, surf_out, fog_color, density, height_scale=900.0):
    """Aerial perspective: blend the surface into the air colour with distance,
    thicker low in the valleys. Returns the mixed shader output."""
    L = nt.links.new
    geo = node(nt, 'ShaderNodeNewGeometry'); cd = node(nt, 'ShaderNodeCameraData')
    pos = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], pos.inputs['Vector'])
    hz = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); hz.inputs[1].default_value = -1 / height_scale; L(pos.outputs['Z'], hz.inputs[0])
    hexp = node(nt, 'ShaderNodeMath', operation='EXPONENT'); L(hz.outputs[0], hexp.inputs[0])
    dd = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); dd.inputs[1].default_value = -density; L(cd.outputs['View Distance'], dd.inputs[0])
    dh = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(dd.outputs[0], dh.inputs[0]); L(hexp.outputs[0], dh.inputs[1])
    ex = node(nt, 'ShaderNodeMath', operation='EXPONENT'); L(dh.outputs[0], ex.inputs[0])
    inv = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); inv.inputs[0].default_value = 1.0; L(ex.outputs[0], inv.inputs[1])
    fog = node(nt, 'ShaderNodeEmission'); fog.inputs['Color'].default_value = (*fog_color, 1); fog.inputs['Strength'].default_value = 1.0
    mix = node(nt, 'ShaderNodeMixShader'); L(inv.outputs[0], mix.inputs[0]); L(surf_out, mix.inputs[1]); L(fog.outputs[0], mix.inputs[2])
    return mix.outputs[0]

def snow_cover(nt, coord, snow_line, spread=0.06):
    """0..1: how much snow the surface holds, from the geometric normal, broken by noise."""
    L = nt.links.new
    geo = node(nt, 'ShaderNodeNewGeometry')
    sep = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sep.inputs['Vector'])
    nz = node(nt, 'ShaderNodeTexNoise', Scale=0.9, Detail=3.0, Roughness=0.5); L(coord, nz.inputs['Vector'])
    jit = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); jit.inputs[1].default_value = 0.3; jit.inputs[2].default_value = -0.15
    L(nz.outputs['Fac'], jit.inputs[0])
    zs = node(nt, 'ShaderNodeMath', operation='ADD'); L(sep.outputs['Z'], zs.inputs[0]); L(jit.outputs[0], zs.inputs[1])
    cov = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
    cov.inputs['From Min'].default_value = snow_line - spread; cov.inputs['From Max'].default_value = snow_line + spread
    L(zs.outputs[0], cov.inputs['Value'])
    return cov.outputs['Result']

def snow_bsdf(nt, coord):
    L = nt.links.new
    snow = node(nt, 'ShaderNodeBsdfPrincipled')
    snow.inputs['Base Color'].default_value = (0.86, 0.9, 0.96, 1)
    snow.inputs['Subsurface Weight'].default_value = 0.25
    snow.inputs['Subsurface Radius'].default_value = (0.4, 0.55, 0.9)
    snow.inputs['Subsurface Scale'].default_value = 0.05
    big = node(nt, 'ShaderNodeVectorMath', operation='SCALE'); big.inputs['Scale'].default_value = .45; nt.links.new(coord, big.inputs[0])
    sn = img(nt, 'snow_02_nor_gl', big.outputs[0], True); sr = img(nt, 'snow_02_Rough', big.outputs[0], True)
    snm = node(nt, 'ShaderNodeNormalMap', Strength=0.45); L(sn.outputs['Color'], snm.inputs['Color']); L(snm.outputs['Normal'], snow.inputs['Normal'])
    L(sr.outputs['Color'], snow.inputs['Roughness'])
    return snow

def textured_bsdf(nt, coord, tex, tint=(1, 1, 1), saturation=1.0, value=1.0, normal=1.2):
    L = nt.links.new
    b = node(nt, 'ShaderNodeBsdfPrincipled')
    d = img(nt, f'{tex}_Diffuse', coord); n = img(nt, f'{tex}_nor_gl', coord, True); r = img(nt, f'{tex}_Rough', coord, True)
    hs = node(nt, 'ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = saturation; hs.inputs['Value'].default_value = value
    L(d.outputs['Color'], hs.inputs['Color'])
    mul = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mul.inputs['Factor'].default_value = 1.0
    cin = [s for s in mul.inputs if s.type == 'RGBA']
    L(hs.outputs['Color'], cin[0]); cin[1].default_value = (*tint, 1)
    L([s for s in mul.outputs if s.type == 'RGBA'][0], b.inputs['Base Color']); L(r.outputs['Color'], b.inputs['Roughness'])
    nm = node(nt, 'ShaderNodeNormalMap', Strength=normal); L(n.outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], b.inputs['Normal'])
    return b

def coords(nt, scale):
    tc = node(nt, 'ShaderNodeTexCoord')
    mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / scale,) * 3
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    return mp.outputs['Vector']

def snowy_material(name, tex, scale, snow_line, fog_color, fog_density, tint=(1, 1, 1), saturation=0.22, value=0.85, spread=0.06):
    """A textured surface (rock, bark, wood) that holds snow wherever it is flat enough."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial')
    co = coords(nt, scale)
    base = textured_bsdf(nt, co, tex, tint, saturation, value)
    snow = snow_bsdf(nt, co)
    surf = node(nt, 'ShaderNodeMixShader'); L(snow_cover(nt, co, snow_line, spread), surf.inputs[0])
    L(base.outputs[0], surf.inputs[1]); L(snow.outputs[0], surf.inputs[2])
    L(fog_mix(nt, surf.outputs[0], fog_color, fog_density) if fog_density else surf.outputs[0], out.inputs['Surface'])
    return m

def mountain_material(name, scale=60.0, snow_line=.88, spread=.07, strata=32.0):
    """Far mountains like the first hero: grey rock wherever the slope is steep, cut by strata (wavy horizontal bands,
    darker, with relief) and broken at two scales; snow only where it can lie, with a crisp, noisy edge."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); co = coords(nt, scale)
    rock = textured_bsdf(nt, co, 'cliff_side', (.88, .94, 1.06), .05, .45, 1.6)   # blue-grey rock (~0.10)
    geo = node(nt, 'ShaderNodeNewGeometry')
    sq = node(nt, 'ShaderNodeMapping'); sq.inputs['Scale'].default_value = (1 / (strata * 8), 1 / (strata * 8), 1 / strata); L(geo.outputs['Position'], sq.inputs['Vector'])
    wv = node(nt, 'ShaderNodeTexNoise', Detail=5.0, Roughness=.6); L(sq.outputs['Vector'], wv.inputs['Vector'])   # strata: noise squashed flat, long uneven ledges (a regular wave aliased into stripes)
    big = node(nt, 'ShaderNodeTexNoise', Scale=.0025, Detail=4.0); L(geo.outputs['Position'], big.inputs['Vector'])   # whole faces lighter or darker, ~400 m
    band = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); band.inputs['From Min'].default_value = .55; band.inputs['From Max'].default_value = .8; L(wv.outputs['Fac'], band.inputs['Value'])
    shade = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(big.outputs['Fac'], shade.inputs[0]); shade.inputs[1].default_value = .7; shade.inputs[2].default_value = .65
    dk = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(band.outputs['Result'], dk.inputs[0]); dk.inputs[1].default_value = -.38; L(shade.outputs[0], dk.inputs[2])
    base = rock.inputs['Base Color'].links[0].from_socket
    mul = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mul.inputs['Factor'].default_value = 1.0; cin = [s for s in mul.inputs if s.type == 'RGBA']
    L(base, cin[0]); cmb = node(nt, 'ShaderNodeCombineColor'); [L(dk.outputs[0], cmb.inputs[i]) for i in range(3)]; L(cmb.outputs[0], cin[1])
    L([s for s in mul.outputs if s.type == 'RGBA'][0], rock.inputs['Base Color'])
    bp = node(nt, 'ShaderNodeBump', Strength=.5, Distance=2.0); L(wv.outputs['Fac'], bp.inputs['Height'])   # the strata stand out as ledges
    if rock.inputs['Normal'].links: L(rock.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
    L(bp.outputs['Normal'], rock.inputs['Normal'])
    snow = snow_bsdf(nt, co)
    nrm = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], nrm.inputs['Vector'])   # snow on the ledges: thin broken lines along the strata on the steep faces (the hero's look)
    edge = node(nt, 'ShaderNodeMath', operation='ABSOLUTE'); off = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); L(wv.outputs['Fac'], off.inputs[0]); off.inputs[1].default_value = .55; L(off.outputs[0], edge.inputs[0])
    win = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); win.inputs['From Min'].default_value = .012; win.inputs['From Max'].default_value = .03
    win.inputs['To Min'].default_value = 1.0; win.inputs['To Max'].default_value = 0.0; L(edge.outputs[0], win.inputs['Value'])
    lean = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); lean.inputs['From Min'].default_value = .3; lean.inputs['From Max'].default_value = .6; L(nrm.outputs['Z'], lean.inputs['Value'])
    brk = node(nt, 'ShaderNodeTexNoise', Scale=.02, Detail=3.0); L(geo.outputs['Position'], brk.inputs['Vector'])   # ~50 m gaps
    br = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); br.inputs['From Min'].default_value = .42; br.inputs['From Max'].default_value = .55; L(brk.outputs['Fac'], br.inputs['Value'])
    led = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(win.outputs['Result'], led.inputs[0]); L(lean.outputs['Result'], led.inputs[1])
    led2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(led.outputs[0], led2.inputs[0]); L(br.outputs['Result'], led2.inputs[1])
    cov = node(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(snow_cover(nt, co, snow_line, spread), cov.inputs[0]); L(led2.outputs[0], cov.inputs[1])
    surf = node(nt, 'ShaderNodeMixShader'); L(cov.outputs[0], surf.inputs[0]); L(rock.outputs[0], surf.inputs[1]); L(snow.outputs[0], surf.inputs[2])
    L(surf.outputs[0], out.inputs['Surface']); return m

def simple_material(name, color, rough=0.5, emit=None, strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rough
    if emit:
        p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = strength
    return m

# ---------------------------------------------------------------- geometry
def unlink_all(o):
    for c in list(o.users_collection): c.objects.unlink(o)
    return o

def grid(name, x0, x1, y0, y1, n, heights, mat):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=1)
    o = unlink_all(bpy.context.active_object); o.name = name
    me = o.data
    co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    co[:, 0] = x0 + (co[:, 0] + 0.5) * (x1 - x0)
    co[:, 1] = y0 + (co[:, 1] + 0.5) * (y1 - y0)
    co[:, 2] = heights(co[:, 0].astype(np.float64), co[:, 1].astype(np.float64))
    me.vertices.foreach_set('co', co.ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool))
    me.update(); me.materials.append(mat)
    return o

def append_objects(asset, names):
    """Objects from a Poly Haven .blend, not linked to any scene yet."""
    path = os.path.join(MODELS, asset, asset + '.blend')
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
    return {o.name: o for o in dst.objects}

def snow_on_materials(obj, snow_line=0.35, amount=1.0):
    """Dust the asset's own materials with snow on their upward faces."""
    for slot in obj.material_slots:
        m = slot.material
        if not m or not m.use_nodes or m.get('snowed'): continue
        nt = m.node_tree; L = nt.links.new
        p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not p: continue
        src = p.inputs['Base Color'].links[0].from_socket if p.inputs['Base Color'].links else None
        mix = node(nt, 'ShaderNodeMix', data_type='RGBA'); cin = [s for s in mix.inputs if s.type == 'RGBA']
        if src: L(src, cin[0])
        else: cin[0].default_value = p.inputs['Base Color'].default_value[:]
        cin[1].default_value = (0.82, 0.87, 0.94, 1)
        geo = node(nt, 'ShaderNodeNewGeometry'); sep = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sep.inputs['Vector'])
        nz = node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=4.0); tc = node(nt, 'ShaderNodeTexCoord'); L(tc.outputs['Object'], nz.inputs['Vector'])
        add = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); add.inputs[1].default_value = 0.4
        L(nz.outputs['Fac'], add.inputs[0]); L(sep.outputs['Z'], add.inputs[2])
        cov = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        cov.inputs['From Min'].default_value = snow_line; cov.inputs['From Max'].default_value = snow_line + .25
        cov.inputs['To Max'].default_value = amount
        L(add.outputs[0], cov.inputs['Value'])
        L(cov.outputs['Result'], mix.inputs['Factor'])
        L([s for s in mix.outputs if s.type == 'RGBA'][0], p.inputs['Base Color'])
        m['snowed'] = True

# ---------------------------------------------------------------- ground and water (shared by the scenes)
def land_material(name, fog_density, FOG=(.66, .72, .8)):
    """Forest floor on the flats, rock on the steep, snow lying in patches over both."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); co = coords(nt, 5)
    ground = textured_bsdf(nt, co, 'forest_ground_04', saturation=.8, value=.8)
    rockc = coords(nt, 30); rock = textured_bsdf(nt, rockc, 'cliff_side', tint=(.72, .74, .76), saturation=.25, value=.8)
    steep = snow_cover(nt, co, .78, .08)                       # 1 on the flats, 0 on cliffs
    base = node(nt, 'ShaderNodeMixShader'); L(steep, base.inputs[0]); L(rock.outputs[0], base.inputs[1]); L(ground.outputs[0], base.inputs[2])
    snow = snow_bsdf(nt, co)
    flat = snow_cover(nt, co, .6, .2)                       # a soft edge where snow gives way to rock
    patches = node(nt, 'ShaderNodeTexNoise', Scale=.07, Detail=2.5, Roughness=.5); tc = node(nt, 'ShaderNodeTexCoord'); L(tc.outputs['Object'], patches.inputs['Vector'])
    pr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); pr.inputs['From Min'].default_value = .26; pr.inputs['From Max'].default_value = .33
    g_ = node(nt, 'ShaderNodeNewGeometry'); warm = node(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT')
    L(g_.outputs['Normal'], warm.inputs[0]); warm.inputs[1].default_value = (0.010, 0.994, 0.105)      # how squarely the slope faces the sun
    melt = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(warm.outputs['Value'], melt.inputs[0]); melt.inputs[1].default_value = -.05
    L(patches.outputs['Fac'], melt.inputs[2])
    L(melt.outputs[0], pr.inputs['Value'])                                                         # thaws open on the sunny slopes
    cover = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(flat, cover.inputs[0]); L(pr.outputs['Result'], cover.inputs[1])
    top = node(nt, 'ShaderNodeMixShader'); L(cover.outputs[0], top.inputs[0]); L(base.outputs[0], top.inputs[1]); L(snow.outputs[0], top.inputs[2])
    L(fog_mix(nt, top.outputs[0], FOG, fog_density), out.inputs['Surface'])
    return m

def water_material(FOG=(.66, .72, .8)):
    m = bpy.data.materials.new('water'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); co = coords(nt, 30)
    w = node(nt, 'ShaderNodeBsdfPrincipled'); w.inputs['Roughness'].default_value = .05
    shallow = node(nt, 'ShaderNodeAttribute', attribute_name='edge')
    tint_ = node(nt, 'ShaderNodeMix', data_type='RGBA'); tc_ = [k for k in tint_.inputs if k.type == 'RGBA']
    tc_[0].default_value = (.02, .16, .22, 1); tc_[1].default_value = (.12, .45, .48, 1)   # deep glacial blue -> turquoise shallows
    L(shallow.outputs['Fac'], tint_.inputs['Factor']); L([k for k in tint_.outputs if k.type == 'RGBA'][0], w.inputs['Base Color'])
    rip = node(nt, 'ShaderNodeTexNoise', Scale=70.0, Detail=8.0, Roughness=.6); L(co, rip.inputs['Vector'])
    b = node(nt, 'ShaderNodeBump', Strength=.6, Distance=.05); L(rip.outputs['Fac'], b.inputs['Height']); L(b.outputs['Normal'], w.inputs['Normal'])
    ice = node(nt, 'ShaderNodeBsdfPrincipled'); ice.inputs['Base Color'].default_value = (.7, .8, .86, 1); ice.inputs['Roughness'].default_value = .25
    cr = node(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', Scale=2.0); L(co, cr.inputs['Vector'])
    ib = node(nt, 'ShaderNodeBump', Strength=.3); L(cr.outputs['Distance'], ib.inputs['Height']); L(ib.outputs['Normal'], ice.inputs['Normal'])
    edge = node(nt, 'ShaderNodeAttribute', attribute_name='edge')
    jag = node(nt, 'ShaderNodeTexNoise', Scale=1.5, Detail=8.0); L(co, jag.inputs['Vector'])
    s = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(jag.outputs['Fac'], s.inputs[0]); s.inputs[1].default_value = .5; L(edge.outputs['Fac'], s.inputs[2])
    mr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); mr.inputs['From Min'].default_value = .95; mr.inputs['From Max'].default_value = 1.02
    L(s.outputs[0], mr.inputs['Value'])
    mx = node(nt, 'ShaderNodeMixShader'); L(mr.outputs['Result'], mx.inputs[0]); L(w.outputs[0], mx.inputs[1]); L(ice.outputs[0], mx.inputs[2])
    L(fog_mix(nt, mx.outputs[0], FOG, .00006), out.inputs['Surface'])
    return m
