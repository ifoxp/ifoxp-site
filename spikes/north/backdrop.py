# Stage 7, the ranges behind the ranges: rings of far ridges round the bowl, each farther one lighter and bluer (aerial
# perspective set by hand, the way a matte painting layers its distance), so the gaps between the near peaks open onto
# receding ridges and never onto bare sky. The real ranges end at 6 km; the rings stand at 7-10 km, below the sun (~12
# degrees), and the vistas' clip moves out to 11.5 km for them.
#
#   env: RIDGES=0 (off), RIDGE_AIR (the air colour's strength, .3), RIDGE_AP (the farthest ring's mix with the air, .75)
import bpy, os, math
import numpy as np
from mathutils import Vector, Quaternion
from atmos import no_light

NEAR = 6000.0                          # the real ranges end at this depth, the old clip (the rest of the DEM sinks)
CLIP = float(os.environ.get('RIDGE_CLIP', 11500.0))                        # the vistas' clip with the rings on
AIR = (.56, .64, .8)                   # the far air, linear: a cool blue-grey (the near ranges' haze, a touch lighter)
RINGS = [                              # (distance m, crest angle at the saddles, extra at the peaks, degrees; mix with the air)
    (6950, 2.0, 5.5, .4),              # all past the real ranges (the first one's foot at 6 km), so they show only in their gaps
    (8400, 3.0, 6.0, .58),
    (10000, 4.0, 6.5, 1.0),             # the last is scaled by RIDGE_AP; by the sun they bow under it (sun=)
]

def ridged(n, seed, octaves=7):
    """A 1D ridged noise round a ring: sharp crests, wide saddles, 0..1, closed (the first and last sample meet)."""
    rng = np.random.default_rng(seed); t = np.arange(n) / n; out = np.zeros(n); amp, tot = 1.0, 0.0
    for o in range(octaves):
        k = 12 * 2 ** o; v = rng.uniform(-1, 1, k)                               # k lattice values round the circle
        x = t * k; i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f)
        val = v[i % k] * (1 - f) + v[(i + 1) % k] * f
        out += amp * (1 - np.abs(val)); tot += amp; amp *= .5
    out /= tot; out = (out - out.min()) / (out.max() - out.min()); return out ** 1.6   # peaks stand out of the saddles

def air_mix(m, k, strength):
    """Into the material's surface: the air's own light, k of it (the farther, the more of the air and less of the rock)."""
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); src = out.inputs['Surface'].links[0].from_socket
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*AIR, 1); em.inputs['Strength'].default_value = strength
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = k
    nt.links.new(src, mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])

def ridge_material(name, k, strength, rock=(.22, .25, .31)):
    """A far range as the air shows it: one dull blue-grey mass (no strata: at 7-10 km they read as stripes), k of it
    the air's own light, and more of the air towards its foot (the haze band it stands in)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfDiffuse'); bs.inputs['Color'].default_value = (*rock, 1)
    em = N('ShaderNodeEmission'); em.inputs['Color'].default_value = (*AIR, 1); em.inputs['Strength'].default_value = strength
    geo = N('ShaderNodeNewGeometry'); sp = N('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], sp.inputs[0])
    ft = N('ShaderNodeMapRange'); ft.interpolation_type = 'SMOOTHSTEP'; ft.inputs['From Min'].default_value = 0; ft.inputs['From Max'].default_value = 600
    ft.inputs['To Min'].default_value = min(1.0, k + .35); ft.inputs['To Max'].default_value = k; L(sp.outputs['Z'], ft.inputs['Value'])
    mx = N('ShaderNodeMixShader'); L(ft.outputs['Result'], mx.inputs[0]); L(bs.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface'])
    return m

def ridges(sc, sun=None, n=1200, half=75.0):
    """The rings, as arcs round the summit's view (the house looks the same way). Distances are depths along the summit
    camera's axis, as Blender's clip measures them: the DEM is kept to 6 km of depth (all the vistas ever showed), the
    rings stand past it, and the clip moves out only for the vistas (light.py)."""
    if os.environ.get('RIDGES') == '0': return []
    strength = float(os.environ.get('RIDGE_AIR', .3)); ap = float(os.environ.get('RIDGE_AP', .75)); obs = []
    p_, q_ = sc['shots']['summit']; eye = Vector(p_); f = Quaternion(q_) @ Vector((0, 0, -1)); tc = math.atan2(f.x, f.y)
    fx, fy = math.sin(tc), math.cos(tc)                                                     # the view's bearing, flat
    big = [o for o in sc.objects if o.type == 'MESH' and max(o.dimensions) > 4000 and not (o.active_material and o.active_material.node_tree
           and not any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Surface'].links for n in o.active_material.node_tree.nodes))]   # the ranges and the far land, not the haze
    for o in [o for o in big if any(s_.material and s_.material.name.startswith('clouds') for s_ in o.material_slots)]:
        o.hide_render = True; big.remove(o)                                                  # the first build's cloud sheet (420 m up): the clip hid it, the photo sky replaces it
    for rg in big if not os.environ.get('RIDGE_NOCUT') else []:                              # past 6 km of depth the camera sees a copy cut down under the rings;
        cut = rg.copy(); cut.data = rg.data.copy(); cut.name = rg.name + '_cut'; sc.collection.objects.link(cut)   # the whole one still casts its shadows (the far peaks shade the near ranges' feet)
        co = np.empty(len(cut.data.vertices) * 3); cut.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); w = cut.matrix_world
        wc = np.c_[co, np.ones(len(co))] @ np.array(w).T
        far = (wc[:, 0] - eye.x) * fx + (wc[:, 1] - eye.y) * fy > NEAR; co[far, 2] = (w.inverted() @ Vector((0, 0, -300))).z
        cut.data.vertices.foreach_set('co', co.ravel()); cut.data.update()
        rg.visible_camera = False; cut.visible_shadow = False
    print('RIDGES cut', [(o.name, round(max(o.dimensions))) for o in big], flush=True)   # the haze cube stays whole: the sun's long path through it browns the far feet
    dt = np.radians(np.linspace(-half, half, n)); th = tc + dt; sec = 1 / np.cos(dt)
    for j, (r, e0, e1, k) in enumerate(RINGS):
        if j == len(RINGS) - 1: k = ap
        el = (e0 + e1 * ridged(n, 31 + j)) * float(os.environ.get('RIDGE_K', 1.0))   # RIDGE_K: the rings bow with the near ranges when ranges.py lowers them
        if sun:                                                                             # under the sun's disc: the crests bow 5 degrees below it
            near_sun = np.exp(-((np.degrees(th) - sun[0] + 180) % 360 - 180) ** 2 / (2 * 7.0 ** 2)); el = np.minimum(el, el * (1 - near_sun) + (sun[1] - 5) * near_sun)
        el = np.radians(el)
        crest = np.tan(el)                                                                   # the crest's height per metre of distance
        rows = r + np.r_[np.linspace(-900, 0, 8), np.linspace(0, 1100, 9)[1:]]              # depths: the front face, then the back slope
        vs = []
        for i_, d_ in enumerate(rows):
            u = (d_ - r) / (900 if d_ < r else 1100); shape = np.clip(1 - abs(u), 0, 1) ** 1.25  # 1 on the crest, 0 at the feet
            spur = .6 + .4 * ridged(n, 101 + 17 * j + i_, 5)                                   # spurs and gullies down the faces
            rr = d_ * sec; z = -300 + (eye.z + 300 + rr * crest) * shape * (1.0 if i_ == 7 else spur)
            vs.append(np.stack([eye.x + rr * np.sin(th), eye.y + rr * np.cos(th), z], 1))
        co = np.concatenate(vs).astype(np.float32)
        faces = [(a * n + i, a * n + i + 1, (a + 1) * n + i + 1, (a + 1) * n + i) for a in range(len(rows) - 1) for i in range(n - 1)]
        me = bpy.data.meshes.new(f'ridge{j}'); me.from_pydata(co.tolist(), [], faces); me.update()
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool))
        m = ridge_material(f'ridge{j}', k, strength); no_light(m); me.materials.append(m)
        o = bpy.data.objects.new(f'ridge{j}', me); sc.collection.objects.link(o); obs.append(o)
    print('RIDGES', [o.name for o in obs], flush=True); return obs
