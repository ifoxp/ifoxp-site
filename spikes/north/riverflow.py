# Stage 5, the rough river (the owner's refs: a churning turquoise torrent white over its whole width between dark
# banks; at moments a shallow run broken white over a bed of wet boulders). Rapids' standing waves stay put (USGS,
# the Grand Canyon rapids): the SHAPE is fixed geometry - wave trains where the river narrows and below the bridge's
# piers, pillows before rocks and holes behind them, boulder gardens - and only the surface flows: a flow-UV shader
# (Valve's two-phase blend, Portal 2) whose period divides LOOP, so the main frame can be a seamless video loop.
# Replaces the blockout's flat ribbon from the falls' pool down past the tunnel. Runs after tunnel.py:
#   blw -b out/s5/stage5_zones.blend -P riverflow.py [-P vista.py -P light.py -- film summit]
#   env SAVE5=1: saves out/s5/stage5_flow.blend; LOOP (frames, 180), RIVER_FPS (30)
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import kit, trees, boulder
import vignettes as vg
import waterfall as wf
from lib import node
sys.argv = _argv

sc = bpy.context.scene; SEED = int(os.environ.get('PLACE_SEED', 1)); rng = np.random.default_rng(SEED + 700)
LOOP, FPS = int(os.environ.get('LOOP', 180)), float(os.environ.get('RIVER_FPS', 30))
PERIOD = LOOP / 3                                    # frames: the flow's two-phase cycle, three to a loop
WATER = -.6
K = .45
RIVER = K * np.array([(420, 760), (330, 700), (300, 650), (150, 525), (-60, 425), (-120, 330), (-40, 230), (60, 150), (72, 80), (62, 25), (50, -60), (40, -160)], float)   # blockout.py

GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]
dg = bpy.context.evaluated_depsgraph_get(); BV = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in GROUND]
def gz(x, y):
    best = None
    for t, mw, mi in BV:
        h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if h[0] is not None: z = (mw @ h[0]).z; best = z if best is None else max(best, z)
    return -50.0 if best is None else best
POOLS = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in sc.objects if o.name.startswith('pool.')]
def in_pool(x, y):
    return any(t.ray_cast(mi @ Vector((x, y, 100.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())[0] is not None for t, mw, mi in POOLS)

# --- the centre line: the blockout's polyline every half metre, corners eased, recentred between the real banks
def dense(pl, step):
    out = [pl[0]]
    for p, q in zip(pl[:-1], pl[1:]):
        n = max(1, int(np.linalg.norm(q - p) / step)); out += [p + (q - p) * k / n for k in range(1, n + 1)]
    return np.array(out)
def ease(a, n):
    k_ = np.ones(n) / n; return np.stack([np.convolve(np.pad(a[:, i], n // 2, mode='edge'), k_, 'valid') for i in range(a.shape[1])], 1)
def normals(c):
    tg = np.gradient(c, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; return np.stack([-tg[:, 1], tg[:, 0]], 1)
STEP = .5
C = ease(dense(RIVER, STEP), 31)
wet = np.array([gz(*p) < WATER + .2 and not in_pool(*p) for p in C])
i0 = int(np.argmax(wet & (C[:, 1] < 215))); i1 = len(C) - 1 - int(np.argmax(wet[::-1]))   # from the falls' pool to the ribbon's end
C = C[i0:i1 + 1]; NR = normals(C)
def reach(c, nr, side):
    return next((d for d in np.arange(1.0, 30.0, .5) if gz(*(c + side * nr * d)) > WATER + .3), 30.0)
for _ in range(2):                                   # twice: the middle between the banks, then the banks again from it
    wl = np.array([reach(c, n, 1) for c, n in zip(C, NR)]); wr = np.array([reach(c, n, -1) for c, n in zip(C, NR)])
    C = ease(C + NR * ((wl - wr) / 2)[:, None], 41); NR = normals(C)
wl = np.array([reach(c, n, 1) for c, n in zip(C, NR)]); wr = np.array([reach(c, n, -1) for c, n in zip(C, NR)])
wl = np.convolve(np.pad(wl, 10, mode='edge'), np.ones(21) / 21, 'valid'); wr = np.convolve(np.pad(wr, 10, mode='edge'), np.ones(21) / 21, 'valid')
S = np.arange(len(C)) * STEP; W = (wl + wr) / 2
print(f'RIVERFLOW {S[-1]:.0f} m from {tuple(np.round(C[0], 1))} to {tuple(np.round(C[-1], 1))}, half width {W.min():.1f}..{W.max():.1f} (median {np.median(W):.1f})', flush=True)
def local(x, y):
    """(s, t): metres down the river and across it (+ to the left of the flow) for a point."""
    d = np.hypot(C[:, 0] - x, C[:, 1] - y); i = int(np.argmin(d)); return S[i], float(np.dot(np.array([x, y]) - C[i], NR[i])), i

# --- rocks in the water: the banks' boulders and the bridge's piers already there, a boulder garden added
OBST = []                                            # (s, t, r)
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render or o in GROUND or o.name.startswith(('river', 'pool.', 'tunnel.spur')): continue
    bb = [o.matrix_world @ Vector(b) for b in o.bound_box]; z0, z1 = min(b.z for b in bb), max(b.z for b in bb)
    dx, dy = max(b.x for b in bb) - min(b.x for b in bb), max(b.y for b in bb) - min(b.y for b in bb)
    if not (z0 < WATER < z1) or max(dx, dy) > 12 or max(dx, dy) < .6: continue
    s_, t_, i = local(sum(b.x for b in bb) / 8, sum(b.y for b in bb) / 8)
    if -wr[i] - .5 < t_ < wl[i] + .5: OBST.append((s_, t_, min(dx, dy) / 2))
R0 = kit.smoothstep(.45, .65, wf.fbm(S / 45.0, 0 * S + 3.3, 3, SEED + 11))   # rapids and glides between them (v2: rapids over 65 % read as a snowfield)
NARROW = kit.smoothstep(.85, .6, W / np.median(W))
PIERS = np.zeros_like(S)
for (so, to, r) in OBST:
    if r > 1.5: PIERS = np.maximum(PIERS, kit.smoothstep(-6.0, 0.0, S - so) * kit.smoothstep(40.0, 10.0, S - so))   # big obstacles (piers): white water below them
RAP = np.clip(np.maximum.reduce([R0 * .95, NARROW, PIERS * .9]), .18, 1.0)
GARDEN = kit.smoothstep(.55, .8, wf.fbm(S / 30.0, 0 * S + 7.1, 2, SEED + 13)) * (RAP > .45)   # the second ref: shallow runs over boulders
def boulders(n):
    srcs = vg._srcs or boulder.sources(); vg._srcs = srcs; out = []; kinds = []
    for k in range(10): kinds.append(boulder.boulder(srcs[k % len(srcs)], SEED * 700 + k))
    for (r_, parts, size) in kinds:
        for o in parts[1:]: bpy.data.objects.remove(o)
    p = GARDEN / GARDEN.sum() if GARDEN.sum() else None
    if p is None: return out
    for k in range(n):
        i = int(rng.choice(len(S), p=p)); side = 1 if rng.uniform() < .5 else -1; t_ = side * rng.uniform(0.0, .85) * (wl[i] if side > 0 else wr[i])
        x, y = C[i] + NR[i] * t_; r_, parts, size = kinds[int(rng.integers(len(kinds)))]
        f = rng.uniform(.7, 2.2) / size; a = rng.uniform(0, 2 * math.pi); g = gz(x, y)
        for o0 in (r_, parts[0]):
            o = o0.copy(); sc.collection.objects.link(o)
            o.matrix_world = Matrix.Translation((x, y, max(g, WATER - 1.2) - .25 * r_.dimensions.z * f)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Scale(f, 4) @ o0.matrix_world; out.append(o)
        OBST.append((S[i], t_, .5 * f * max(r_.dimensions.x, r_.dimensions.y)))
    for (r_, parts, size) in kinds:
        for o in (r_, parts[0]): bpy.data.objects.remove(o)
    return out
rocks = boulders(int(os.environ.get('RIVER_ROCKS', 90)))
print(f'RIVERFLOW {len(OBST)} rocks in the water ({len(rocks) // 2} added); rapids over {100 * (RAP > .5).mean():.0f} % of the run', flush=True)

# --- the surface: a grid down the river (half-metre rows, 64 across), standing waves, pillows, holes; foam and speed
NA = 64
V_ = np.linspace(-1.0, 1.0, NA)
T = np.where(V_[None, :] > 0, V_[None, :] * (wl[:, None] + 2.5), V_[None, :] * (wr[:, None] + 2.5))   # metres across, 2.5 m under each bank
SS = np.repeat(S[:, None], NA, 1); Wd = np.where(T > 0, wl[:, None], wr[:, None])
EDGE = kit.smoothstep(0.0, 3.0, Wd - np.abs(T))                                    # calm against the banks (their ice, their rock)
R = RAP[:, None] * EDGE
lam = 2.6 + 1.4 * wf.fbm(SS / 25.0, T / 25.0 + 1.7, 2, SEED + 15)
warp = 2.5 * (wf.fbm(SS / 5.0, T / 4.0 + 3.1, 3, SEED + 16) - .5) * lam               # crests wobble and break into short rollers
train = np.sin(2 * math.pi * (SS - .25 * np.abs(T) + warp) / lam)
mod = np.clip(1.6 * wf.fbm(SS / 4.0, T / 2.5, 3, SEED + 17) - .4, 0, 1)               # rollers in patches, not rows across the river (v1: a staircase)
H = R ** 1.3 * (.34 * R * train * mod + .14 * (wf.fbm(SS / 2.2, T / 2.2, 4, SEED + 18) - .5)) + .05 * R * (wf.fbm(SS / .8, T / .8, 3, SEED + 19) - .5)
FOAM = .42 * R + .38 * R ** 3 + .4 * kit.smoothstep(.3, .9, train * mod) * R + .35 * kit.smoothstep(-1.2, 0.0, np.abs(T) - Wd)   # a rapid white over most of its width, turquoise in the troughs (ref 1)
for (so, to, r) in OBST:
    ds, dt = SS - so, T - to; r = max(r, .4)
    near = (np.abs(ds) < 14 * r + 10) & (np.abs(dt) < 3 * r + 3)
    if not near.any(): continue
    a = RAP[int(min(len(S) - 1, so / STEP))] * .5 + .5
    H += near * a * (.35 * np.exp(-((ds + 1.2 * r) ** 2 / (.6 * r * r) + dt ** 2 / (1.2 * r * r))) - .28 * np.exp(-((ds - 1.8 * r) ** 2 / (r * r) + dt ** 2 / (.7 * r * r))))   # the pillow before it, the hole behind
    d = np.hypot(ds, dt)
    FOAM += near * a * (.9 * np.exp(-(d - r) ** 2 / .5) + .9 * (ds > 0) * np.exp(-dt ** 2 / (.8 * r + .4) ** 2) * np.exp(-ds / (7.0 * r + 3)))   # a white collar and a trail downstream
SPEED = 1.2 + 3.5 * RAP[:, None] + 0 * T
X = C[:, None, 0] + NR[:, None, 0] * T; Y = C[:, None, 1] + NR[:, None, 1] * T; Z = WATER + H
idx = np.arange(len(S) * NA).reshape(len(S), NA)
faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
me = bpy.data.meshes.new('rapids'); me.from_pydata(np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), [], faces.tolist()); me.update()
me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
for k_, v_ in (('ss', SS), ('tt', T), ('foam', np.clip(FOAM, 0, 1.6)), ('speed', SPEED)):
    at = me.attributes.new(k_, 'FLOAT', 'POINT'); at.data.foreach_set('value', v_.ravel().astype(np.float32))

def rapids_material():
    """Turquoise, glassy where it runs smooth; white where 'foam' and a flowing noise say so. The noises are read at
    (ss - offset, tt): the offset grows with the phase (speed x time) and two phases half a cycle apart cross-fade, each
    reset hidden at its own zero weight; a period of PERIOD frames, so LOOP frames close the loop."""
    m = bpy.data.materials.new('rapids'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    def M(op, a, b=None, clamp=False):
        n = node(nt, 'ShaderNodeMath', operation=op, use_clamp=clamp)
        for k, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[k].default_value = v
            else: L(v, n.inputs[k])
        return n.outputs[0]
    out = node(nt, 'ShaderNodeOutputMaterial'); A = lambda nm: node(nt, 'ShaderNodeAttribute', attribute_name=nm).outputs['Fac']
    ss, tt, fo, sp = A('ss'), A('tt'), A('foam'), A('speed')
    tm = node(nt, 'ShaderNodeValue'); tm.name = tm.label = 'time'
    fc = tm.outputs[0].driver_add('default_value'); fc.driver.expression = 'frame'
    jit = node(nt, 'ShaderNodeTexNoise', Scale=1.0, Detail=1.0); cj = node(nt, 'ShaderNodeCombineXYZ'); L(M('DIVIDE', ss, 9.0), cj.inputs['X']); L(M('DIVIDE', tt, 4.0), cj.inputs['Y']); L(cj.outputs[0], jit.inputs['Vector'])   # each patch its own phase: no surface-wide pulse
    base = M('ADD', M('DIVIDE', tm.outputs[0], PERIOD), jit.outputs['Fac'])
    def phase(shift):
        ph = M('FRACT', M('ADD', base, shift)); off = M('MULTIPLY', M('MULTIPLY', ph, PERIOD / FPS), sp)   # metres the surface has run this cycle
        return ph, M('SUBTRACT', ss, M('SUBTRACT', off, shift * 37.0))
    def tex(u, sx, sy, scale, detail, seed):
        c = node(nt, 'ShaderNodeCombineXYZ'); L(M('DIVIDE', u, sx), c.inputs['X']); L(M('DIVIDE', tt, sy), c.inputs['Y']); c.inputs['Z'].default_value = seed
        n = node(nt, 'ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=.62); L(c.outputs[0], n.inputs['Vector']); return n.outputs['Fac']
    p0, u0 = phase(0.0); p1, u1 = phase(.5)
    w0 = M('SUBTRACT', 1.0, M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', p0, 2.0), 1.0)))   # 0 at each phase's reset
    def blend(a, b):
        return M('ADD', M('MULTIPLY', a, w0), M('MULTIPLY', b, M('SUBTRACT', 1.0, w0)))
    streak = blend(tex(u0, 6.0, .7, 1.0, 6.0, 1.3), tex(u1, 6.0, .7, 1.0, 6.0, 1.3))           # foam drawn out along the flow
    fleck = blend(tex(u0, .9, .5, 1.0, 4.0, 5.1), tex(u1, .9, .5, 1.0, 4.0, 5.1))
    rip = blend(tex(u0, 1.4, .7, 1.0, 5.0, 9.7), tex(u1, 1.4, .7, 1.0, 5.0, 9.7))
    n_ = M('ADD', M('MULTIPLY', M('SUBTRACT', streak, .5), 1.5), M('MULTIPLY', M('SUBTRACT', fleck, .5), .7))
    fm = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); L(M('ADD', fo, n_), fm.inputs['Value']); fm.inputs['From Min'].default_value = .5; fm.inputs['From Max'].default_value = .6
    thick = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); L(M('ADD', fo, n_), thick.inputs['Value']); thick.inputs['From Min'].default_value = .62; thick.inputs['From Max'].default_value = .95   # thin foam shows the water through it, thick foam is white
    fcol = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(thick.outputs['Result'], fcol.inputs['Factor']); fcol.inputs['A'].default_value = (.3, .52, .5, 1); fcol.inputs['B'].default_value = (.86, .9, .93, 1)
    water = node(nt, 'ShaderNodeBsdfPrincipled'); water.inputs['Base Color'].default_value = (.025, .13, .12, 1); water.inputs['Roughness'].default_value = .1; water.inputs['IOR'].default_value = 1.33
    water.inputs['Subsurface Weight'].default_value = .15; water.inputs['Subsurface Radius'].default_value = (.1, .5, .45)   # turquoise light inside the water, not a black mirror
    foam = node(nt, 'ShaderNodeBsdfPrincipled'); L(fcol.outputs['Result'], foam.inputs['Base Color']); foam.inputs['Roughness'].default_value = .65
    foam.inputs['Emission Color'].default_value = (.86, .92, 1.0, 1); foam.inputs['Emission Strength'].default_value = float(os.environ.get('RIVER_GLOW', .12))   # a little light of its own in the valley's shade
    bp = node(nt, 'ShaderNodeBump', Strength=.6, Distance=.12); L(M('ADD', rip, M('MULTIPLY', M('ADD', thick.outputs['Result'], M('MULTIPLY', fleck, .6)), .6)), bp.inputs['Height'])   # the foam stands up off the water, lumpy (v3: flat paint)
    L(bp.outputs['Normal'], water.inputs['Normal']); L(bp.outputs['Normal'], foam.inputs['Normal'])
    mx = node(nt, 'ShaderNodeMixShader'); L(fm.outputs['Result'], mx.inputs[0]); L(water.outputs[0], mx.inputs[1]); L(foam.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs['Surface'])
    return m
me.materials.append(rapids_material())
surf = bpy.data.objects.new('rapids', me); sc.collection.objects.link(surf)
old = sc.objects.get('river')
if old: old.hide_render = True; old.hide_viewport = True                    # the blockout's flat ribbon
root = bpy.data.objects.new('site.rapids', None); sc.collection.objects.link(root)
for o in [surf] + rocks: o.parent = root
print(f'RIVERFLOW surface {len(me.vertices)} verts; foam > .6 on {100 * (FOAM > .6).mean():.0f} %; loop {LOOP} frames, flow period {PERIOD:.0f}', flush=True)
if os.environ.get('SAVE5'):
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', 'stage5_flow.blend')
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('RIVERFLOW saved', f_, flush=True)
