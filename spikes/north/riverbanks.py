# Stage 5, step 3 (the river run): the flight dives off the bridge and runs 3 m over the water to the tunnel; the banks
# there were bare earthen snow slopes up to 7 m (the valley rebuild), which filled the low frames with snow. Now: low
# rock banks of the falls' stratified granite (waterfall.strata_face, scaled down) wherever a bank stands over 2.5 m,
# dark and wet at the waterline, snow on their ledges; shelves of shore ice; boulders in the shallows and on the tops.
# Runs on a saved stage-5 scene after fallsite.py:
#   blw -b out/s5/stage5_falls.blend -P riverbanks.py [-P routeshots.py -P light.py -- film k560,k620,...]
#   env SAVE5=1: saves out/s5/stage5_river.blend
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import archkit as ak, kit, trees, boulder
import vignettes as vg
import waterfall as wf
import dress, plants, props, trees as trees_
sys.argv = _argv

sc = bpy.context.scene; SEED = int(os.environ.get('PLACE_SEED', 1)); rng = np.random.default_rng(SEED + 400)
K = .45
RIVER = K * np.array([(420, 760), (330, 700), (300, 650), (150, 525), (-60, 425), (-120, 330), (-40, 230), (60, 150), (72, 80), (62, 25), (50, -60), (40, -160)], float)   # blockout.py
def dense(pl, step=1.0):
    out = [pl[0]]
    for p, q in zip(pl[:-1], pl[1:]):
        n = max(1, int(np.linalg.norm(q - p) / step)); out += [p + (q - p) * k / n for k in range(1, n + 1)]
    return np.array(out)
RIV = dense(RIVER)
k_ = np.ones(15) / 15; RIV = np.stack([np.convolve(np.pad(RIV[:, i], 7, mode='edge'), k_, 'valid') for i in range(2)], 1)   # the blockout's polyline, its corners eased
TY = 167.4; TUNNEL = RIVER[9]
i0 = int(np.argmin(np.abs(RIV[:, 1] - (TY + float(os.environ.get('RB_FROM', -22)))) + 1e3 * (RIV[:, 0] > 0)))   # downstream of the piers by default; the owner wanted rock under the bridge too, so the round passes RB_FROM 30
i1 = int(np.argmin(np.hypot(*(RIV - TUNNEL).T))) - 22                        # to just short of the tunnel's mouth
C = RIV[i0:i1]; tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; NR = np.stack([-tg[:, 1], tg[:, 0]], 1)   # left of the flow
print(f'RIVER run {len(C)} m from {tuple(np.round(C[0], 1))} to {tuple(np.round(C[-1], 1))}', flush=True)

GROUND = [o for o in sc.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]
dg = bpy.context.evaluated_depsgraph_get(); BV = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in GROUND]
def gz(x, y):
    best = None
    for t, mw, mi in BV:
        h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if h[0] is not None: z = (mw @ h[0]).z; best = z if best is None else max(best, z)
    return -50.0 if best is None else best

root = bpy.data.objects.new('site.river', None); sc.collection.objects.link(root); objs = []
WATER = -.6

def bank(side, seed):
    """One bank's foot line (where the ground leaves the water), its height (the ground 5 m behind the foot), a rock
    face along every stretch where it stands over 2.5 m."""
    foot, top = [], []
    for c, nr in zip(C, NR):
        d_ = next((d for d in np.arange(6.0, 34.0, .5) if gz(*(c + side * nr * d)) > WATER + .9), 34.0)
        foot.append(d_); top.append(gz(*(c + side * nr * (d_ + 5.0))))
    foot = np.convolve(np.pad(np.array(foot), 6, mode='edge'), np.ones(13) / 13, 'valid'); top = np.convolve(np.pad(np.array(top), 6, mode='edge'), np.ones(13) / 13, 'valid')
    P = C + side * NR * foot[:, None]; hgt = top - WATER
    out = []; run = []
    for i in range(len(P) + 1):
        if i < len(P) and hgt[i] > 2.5: run.append(i); continue
        if len(run) > 12:
            idx = np.array(run); P2 = P[idx]; n_in = -side * NR[idx]
            sl = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P2, axis=0).T))]); t = np.arange(0, sl[-1], .4)
            P2 = np.stack([np.interp(t, sl, P2[:, 0]), np.interp(t, sl, P2[:, 1])], 1); n2 = np.stack([np.interp(t, sl, n_in[:, 0]), np.interp(t, sl, n_in[:, 1])], 1)
            n2 /= np.linalg.norm(n2, axis=1)[:, None]; zt = np.interp(t, sl, top[idx]) + .3
            ramp = np.minimum(t, t[-1] - t) / 6.0                                    # the face dies into the slope at each end of a stretch
            zt = WATER + (zt - WATER) * np.clip(ramp, .15, 1); z0 = np.full_like(zt, WATER - 1.8)
            Z, S, d, kb = wf.strata_face(P2, n2, t, z0, zt, seed + len(out) * 13, .45, round_top=True)
            X = P2[None, :, 0] + n2[None, :, 0] * d; Y = P2[None, :, 1] + n2[None, :, 1] * d
            wet = np.clip(1 - (Z - WATER) / 2.2, 0, 1)                             # soaked at the waterline, dark; dry and snowy above
            tone = .78 + .45 * wf.vnoise(kb * 7.3, S / 30, seed + 5)
            o = wf.grid_mesh(f'riverbank.{"L" if side > 0 else "R"}{len(out)}', np.stack([X, Y, Z], -1), wf.rock_material(), {'wet': wet, 'tone': tone}, np.stack([S, Z], -1) / 6.0)
            o['rounded'] = 1; out.append(o); print(f'RIVER bank {"left" if side > 0 else "right"} {len(out)}: {t[-1]:.0f} m, {float(zt.max() - WATER):.1f} m high', flush=True)
        run = []
    return out, P, foot

def ice_material():
    def make():
        m = bpy.data.materials.new('shoreice'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (.78, .86, .92, 1); p.inputs['Roughness'].default_value = .35; p.inputs['Coat Weight'].default_value = .5; p.inputs['Coat Roughness'].default_value = .05
        return m
    return trees.mat('shoreice', make)

def shore_ice(P, NRs, side):
    """Shelves of ice grown out from the bank's foot over the still water: irregular plates, broken, gaps between."""
    acc = []; s0 = 0.0
    for i in range(0, len(P), 3):
        if rng.random() > .3: continue                                     # fewer, thicker: thin plates read as paper cut-outs
        c = P[i] - side * NRs[i] * rng.uniform(.3, 1.8); r = rng.uniform(.8, 2.2); n_ = 14
        a = np.linspace(0, 2 * math.pi, n_, endpoint=False); rr = r * (1 + .35 * (rng.random(n_) - .5))
        pts = [(c[0] + rr[j] * math.cos(a[j]) * 1.6, c[1] + rr[j] * math.sin(a[j]), WATER + .14 + .08 * rng.random()) for j in range(n_)]
        me = bpy.data.meshes.new('ice'); me.from_pydata(pts + [(p[0], p[1], p[2] - .45) for p in pts], [], [tuple(range(n_)), tuple(range(2 * n_ - 1, n_ - 1, -1))] + [(j, (j + 1) % n_, (j + 1) % n_ + n_, j + n_) for j in range(n_)]); me.update()
        me.materials.append(ice_material()); o = bpy.data.objects.new(f'shoreice.{len(acc)}', me); acc.append(o)
    return acc

def boulders(P, NRs, side, n):
    srcs = vg._srcs or boulder.sources(); vg._srcs = srcs; out = []
    for k in range(n):
        i = int(rng.integers(len(P))); into = rng.uniform(-1.5, 4.0)                 # in the shallows (out from the foot) or up on the bank
        x, y = P[i] - side * NRs[i] * into if into > 0 else P[i] + side * NRs[i] * (-into + 4)
        r, parts, size = boulder.boulder(srcs[int(rng.integers(len(srcs)))], SEED * 300 + k + (0 if side > 0 else 1000))
        for o in parts[1:]: bpy.data.objects.remove(o)
        f = rng.uniform(1.0, 2.8) / size; g = min(gz(x + dx, y + dy) for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
        a = rng.uniform(0, 2 * math.pi)
        for o in (r, parts[0]):
            o.matrix_world = Matrix.Translation((x, y, max(g, WATER - .8) - .3 * r.dimensions.z * f)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Scale(f, 4) @ o.matrix_world; out.append(o)
    return out

def land(xs, ys):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); return np.array([gz(float(a), float(b)) for a, b in zip(xs.ravel(), ys.ravel())]).reshape(xs.shape)

POOL = dress.Pool(rng); SPOTS = dress.Spots([], .5)
def piece(kind, x, y, r, scale=1.0, sink=.05):
    """One kit piece (a linked copy of a few built variants) seated on the ground at (x, y), unless the spot is taken."""
    if not SPOTS.free(x, y, r): return []
    if kind == 'boulder': objs, size = POOL.get(kind, 8, lambda sd: (lambda r_, ps, sz: ([r_, *ps], sz))(*boulder.boulder(vg._srcs[sd % len(vg._srcs)], sd)))
    elif kind == 'snag': objs, size = POOL.get(kind, 4, lambda sd: (lambda tp, H: ([tp[0], *tp[1]], H))(*trees_.SPECIES['snag'](sd % 99 + 1)))
    elif kind == 'stump': objs, size = POOL.get(kind, 3, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.stump(sd)))
    elif kind == 'log': objs, size = POOL.get(kind, 3, lambda sd: (lambda o, ps, sz: ([o, *ps], sz))(*props.log(LOGS[sd % len(LOGS)], sd)))
    else: objs, size = POOL.get(kind, {'tuft': 8, 'matted': 5}.get(kind, 4), lambda sd, k_=kind: (lambda o, ps, sz: ([o, *ps], sz))(*getattr(plants, k_)(sd)))
    for o in [o for o in objs if o.type == 'MESH' and any(k in o.name for k in ('drift', 'mound', 'bank', 'sheet', 'collar'))]: objs.remove(o); bpy.data.objects.remove(o)   # no skirts: on slopes they terrace
    dress.settle(objs, x, y, rng.uniform(0, 2 * math.pi), land, sink + .04 * scale, scale); SPOTS.take(x, y, r)
    return objs

def slopes(P, side, walled):
    """The banks' tops and the valley's slopes beside the run, where the low flight looks: clumps of dead grass and
    dwarf shrubs, boulder groups (one big, two or three small), a few logs, stumps and snags. Nothing on the water,
    nothing on a rock face's crest."""
    out = []
    def spot(lo, hi):
        for _ in range(30):
            i = int(rng.integers(len(P))); d_ = rng.uniform(lo, hi); x, y = P[i] + side * NR[i] * d_
            if gz(x, y) > WATER + 1.0 and not (walled[i] and d_ < 6.5): return x, y
        return None
    for _ in range(46):                                                    # grass clumps
        c = spot(2, 40)
        if c is None: continue
        for _ in range(int(rng.integers(5, 12))):
            x, y = c[0] + rng.normal(0, 1.3), c[1] + rng.normal(0, 1.3)
            if gz(x, y) > WATER + 1.0: out += piece(str(rng.choice(['tuft', 'tuft', 'matted'])), x, y, .35, rng.uniform(.8, 1.3))
    for _ in range(34):
        c = spot(3, 38)
        if c: out += piece(str(rng.choice(['dwarf', 'juniper', 'bush'])), c[0], c[1], .9, rng.uniform(.9, 1.5))
    for _ in range(18):                                                    # boulder groups
        c = spot(4, 40)
        if not c: continue
        out += piece('boulder', c[0], c[1], 2.0, rng.uniform(1.8, 3.0), .3)
        for _ in range(int(rng.integers(2, 4))): out += piece('boulder', c[0] + rng.normal(0, 2.5), c[1] + rng.normal(0, 2.5), .8, rng.uniform(.6, 1.2), .15)
    for kind, n, r, sc_ in (('log', 6, 2.5, 1.0), ('stump', 6, .8, 1.0), ('snag', 5, 1.0, rng.uniform(.8, 1.1))):
        for _ in range(n):
            c = spot(6, 40)
            if c: out += piece(kind, c[0], c[1], r, sc_)
    return out

if vg._srcs is None: vg._srcs = boulder.sources()
LOGS = props.scans(props.LOGS)
for side in (1, -1):
    walls, P, foot = bank(side, SEED + (0 if side > 0 else 77))
    NRs = NR; walled = np.zeros(len(P), bool)
    for w in walls:
        co_ = np.empty(len(w.data.vertices) * 3); w.data.vertices.foreach_get('co', co_); co_ = co_.reshape(-1, 3)[::50, :2]; dd = np.hypot(P[:, None, 0] - co_[None, :, 0], P[:, None, 1] - co_[None, :, 1]).min(1); walled |= dd < 6
    objs += walls + shore_ice(P, NRs, side) + boulders(P, NRs, side, 22) + slopes(P, side, walled)
ak.link(sc, objs)
for o in objs:
    if o.parent is None: o.parent = root
print(f'RIVER placed {len(objs)} objects', flush=True)
if os.environ.get('SAVE5'):
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', 'stage5_river.blend')
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('RIVER saved', f_, flush=True)
