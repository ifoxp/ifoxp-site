# The waterfall (stage 5, the falls station): the river drops 45 m off the high ground in two steps (a terrace and its
# basin between them) into a plunge pool and runs on down the valley. Our own design from research (STATUS.md, stage 5 waterfall): layered curved sheets, glassy at the
# lip and aerated white below with dark gaps, a churn of white water at the foot, a foam ring on the pool, two mists
# (a low burst and a tall plume), the rock round it dark and wet, glazed and hung with ice where the spray freezes.
# Local frame: the lip's middle at x = 0, y = 0; the river flows to -y; z up from the pool's water (0), the river
# above at H. In the zone (place.py) the frame is turned to the river's line at FALL_Y.
#
#   blender -b -P waterfall.py -- sheet [seed]        # 6 views on one sheet (out/arch/waterfall_sheet_<seed>.png)
#   blender -b -P waterfall.py -- one <view> [seed]   # one view, 1920 x 864 (also: summit, map)
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODE = ARGS[0] if ARGS else 'sheet'
_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import archkit as ak
import boulder
import vignettes as vg, kit, trees
from lib import fbm, vnoise, node, snow_cover, snow_bsdf, textured_bsdf, coords
sys.argv = _argv

H, H1 = 45.0, 30.0                 # the river above over the pool's water; the terrace between the two drops (1:2, the critic: equal halves read as a spillway)
V0, G = 2.8, 9.81                  # the water leaves a lip at V0 m/s and falls
# The two drops (the owner: seen from afar it must read, maybe as a fall in two steps): the upper off the plateau into a
# basin on a terrace, the lower off the terrace's edge into the plunge pool. amph = the notch each has cut back into its
# cliff band (its mouth's y, its reach back to the lip, its half width); lip = the lip's half width; water = the level
# it falls into; pool = where it lands.
UP = dict(name='up', top=H, water=H1 - .6, amph=(-9.0, 10.0, 10.0), lip=3.6, cx=0.0, fan=.3, seed=0)   # a narrow chute
LO = dict(name='lo', top=H1, water=0.0, amph=(-32.0, 15.0, 20.0), lip=9.0, cx=8.0, fan=.7, seed=50)   # off to the side of the upper one, fanning out as it falls
for T_ in (UP, LO):
    T_['lip_y'] = T_['amph'][0] + T_['amph'][1]
    T_['t'] = math.sqrt(2 * (T_['top'] - .6 - (T_['water'] - .5)) / G)
    T_['pool'] = (T_['cx'], T_['lip_y'] + .3 - V0 * T_['t'] - .6)
def sm(e0, e1, x): return kit.smoothstep(e0, e1, x)
SIDES = (40.0, 95.0)               # the valley's floor rises to the plateau between these distances from the river (None: a cliff across the whole valley)
def bench(x): return 1 - sm(40, 75, np.abs(np.asarray(x, float) - 4.0))   # the terrace only round the fall; beyond it pinches out and the two bands are one cliff

def front(x, T):
    """A cliff band's foot line y = front(x): the notch the river has cut back into it (a squared bowl round the pool,
    the lip across its top), and the band either side, wavering in and out; both bands share their big waves (the
    terrace between them keeps its width) and each has its own small ones."""
    x = np.asarray(x, float); c, r, w = T['amph']; ax = np.abs(x - T['cx'])
    bowl = c + r * np.clip(1 - (ax / w) ** 4, 0, 1) ** .25
    esc = c - 10 * sm(w, w + 35, ax) + (24 * (fbm(x / 70 + 3.3, 7.7, 3, 13) - .5) + 8 * (fbm(x / 25 + 1.3, 2.1, 3, 14 + T['seed']) - .5)) * sm(w, w + 30, ax)
    if T is UP:                                                            # the upper band stands behind the lower; away from the fall just behind it
        lo = front(x, LO); m = bench(x); esc = np.maximum(esc, lo + 4) * m + (lo + 2) * (1 - m)
    return np.where(ax < w, bowl, esc)

def rim(x, T):
    """A band's top edge: level with the river at the lip, rising and falling a few metres along it, lower far out."""
    x = np.asarray(x, float); ax = np.abs(x - T['cx'])
    r_ = T['top'] - 8 * sm(60, 170, np.abs(x)) + 16 * (fbm(x / 32 + 5.5, 2.9, 4, 41 + T['seed']) - .5) * sm(T['lip'] + 4, T['lip'] + 24, ax)
    return r_ + (H - H1) * (1 - bench(x)) if T is LO else r_                # where the bench pinches out the lower band is the whole cliff

def outline(T, step=.4, reach=170.0):
    """A band's foot line, left to right: the band, round the bowl (parametric, its sides run straight up), the band
    again; by arc length, its normal into the low ground."""
    c, r, w = T['amph']; cx = T['cx']; xl = np.linspace(-reach, cx - w, 3000); xr = np.linspace(cx + w, reach, 3000)
    t = np.linspace(math.pi, 0, 1500); ct, st = np.cos(t), np.sin(t)
    bowl = np.stack([cx + w * np.sign(ct) * np.abs(ct) ** .5, c + r * np.abs(st) ** .5], 1)
    pts = np.concatenate([np.stack([xl, front(xl, T)], 1), bowl[1:], np.stack([xr, front(xr, T)], 1)[1:]])
    d = np.hypot(*np.diff(pts, axis=0).T); keep = np.concatenate([[True], d > 1e-6]); pts = pts[keep]
    d = np.hypot(*np.diff(pts, axis=0).T); s = np.concatenate([[0], np.cumsum(d)])
    t = np.arange(0, s[-1], step); P = np.stack([np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1])], 1)
    k = np.ones(9) / 9; Ps = np.stack([np.convolve(np.pad(P[:, i], 4, mode='edge'), k, 'valid') for i in range(2)], 1)
    tg = np.gradient(Ps, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
    n = np.stack([tg[:, 1], -tg[:, 0]], 1)                                  # into the low ground (left to right: -y; up the bowl's left side: +x)
    return Ps, n, t

_OL = {}
def sdist(x, y, T):
    """Signed distance to a band's foot line: negative below it (downstream), positive on top of it."""
    if T['name'] not in _OL:
        P, n, _ = outline(T, .25, 400.0); kd = KDTree(len(P))
        for i, p in enumerate(P): kd.insert((p[0], p[1], 0), i)
        kd.balance(); _OL[T['name']] = kd
    x, y = np.asarray(x, float), np.asarray(y, float); fx, fy = x.ravel(), y.ravel(); d = np.empty(fx.size); kd = _OL[T['name']]
    for i in range(fx.size): d[i] = kd.find((fx[i], fy[i], 0))[2]
    return np.where(fy < front(fx, T), -d, d).reshape(x.shape)

def river_w(y): y = np.asarray(y, float); return UP['lip'] * 1.3 + (7.5 - UP['lip'] * 1.3) * sm(UP['lip_y'], UP['lip_y'] + 35, y) + .03 * np.maximum(y, 0)   # the river gathers into the chute at the lip
def river_cx(y): return 3.0 * np.sin(np.asarray(y, float) / 40) * sm(0, 40, y)   # the river above meanders a little away from the lip
def river_lo(y): y = np.asarray(y, float); return LO['cx'] + (7 * np.sin((y + 36) / 33) + 6 * (fbm(y / 70 + 1.1, 4.2, 2, 17) - .5)) * sm(LO['pool'][1] - 6, LO['pool'][1] - 36, y)   # and below, out of the pool

def terrace_cx(y): return np.interp(y, [LO['lip_y'], UP['pool'][1]], [LO['cx'], UP['cx']])   # the run across the terrace, from the upper basin to the lower lip

def scree(x, sd, seed):
    fan = 2.5 + 11 * np.clip(fbm(x / 26 + 9.9, 2.2, 3, 31 + seed) - .3, 0, 1)           # scree fans at a cliff's foot, some climbing a third of it
    return fan * sm(-6 - fan, 0, sd) ** 2

def ground(x, y):
    """Heights: the plunge pool and the valley (a channel under the water, banks rising gently, scree against the lower
    band); the terrace (the upper pool's basin, a channel to the lower lip, scree against the upper band); the plateau
    with the river cut to the upper lip. Each step lies 1-4 m behind its band's foot line, under the wall mesh."""
    x, y = np.asarray(x, float), np.asarray(y, float); sd1 = sdist(x, y, LO); sd2 = sdist(x, y, UP)
    p1 = LO['pool']; rp = np.hypot((x - p1[0]) / 1.25, y - p1[1])
    pool = -4.0 + 4.6 * sm(3, 16, rp)
    xr = x - river_lo(y); ch = np.abs(xr) / (11 + 3 * (fbm(y / 20, 3.3, 3, 5) - .5))
    chan = np.where(y < p1[1] + 4, -2.6 + 3.0 * sm(.55, 1.05, ch), 99.0)
    floor = np.minimum(np.minimum(pool, chan), .6 + .1 * np.maximum(np.abs(xr) - 12, 0) + scree(x, sd1, 0) + .6 * (fbm(x / 6, y / 6, 3, 9) - .5) + 3 * (fbm(x / 40, y / 40, 3, 8) - .5) * sm(14, 30, np.abs(x)))
    side = sm(SIDES[0], SIDES[1], np.abs(xr)) * sm(LO['lip_y'] + 30, LO['lip_y'] - 10, y) if SIDES else 0.0   # the valley's sides rise to the plateau: the cliff stands only at its head
    floor = floor + (rim(x, LO) - 1.0 - floor) * side
    p2 = UP['pool']; rp2 = np.hypot((x - p2[0]) / 1.2, y - p2[1])
    basin = H1 - 3.6 + 4.2 * sm(2.5, 10, rp2)
    xt = np.abs(x - terrace_cx(y))
    tc = np.where((y < p2[1]) & (y > LO['lip_y'] - 4), H1 - 2.4 + 3.0 * sm(.6, 1.1, xt / 6.5) + 1.4 * sm(LO['lip_y'] + 5, LO['lip_y'], y) * (1 - sm(.5, .9, xt / 6.5)), 99.0)   # the run from the basin to the lower lip, a sill at the lip
    terrace = np.minimum(np.minimum(basin, tc), rim(x, LO) + 1.0 * (fbm(x / 22, y / 22, 4, 27) - .5) + scree(x, sd2, 7))
    high = rim(x, UP) + 1.4 * (fbm(x / 22, y / 22, 4, 21) - .5) + 4 * sm(4, 70, sd2) * (fbm(x / 60, y / 60, 2, 23) + .3)
    q = np.abs(x - river_cx(y)) / river_w(y)
    bed = H - 2.6 + 3.4 * sm(.7, 1.25, q) + 1.5 * sm(UP['lip_y'] + 5, UP['lip_y'], y) * (1 - sm(.6, 1.0, q))   # a sill under the lip
    high = np.where((y > UP['lip_y'] - 7) & (q < 1.25), np.minimum(high, bed), high)
    t2 = sm(1.0, 4.0, sd2); mid = terrace * (1 - t2) + high * t2
    t1 = sm(1.0, 4.0, sd1)
    return floor * (1 - t1) + mid * t1

# ---------------------------------------------------------------- meshes
def grid_mesh(name, P, mat=None, attrs=None, uv=None, smooth=True):
    """A quad grid from an (R, C, 3) array of points, with per-point float attributes and an optional (R, C, 2) UV."""
    R, C = P.shape[:2]; idx = np.arange(R * C).reshape(R, C)
    f = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)
    me = bpy.data.meshes.new(name); me.from_pydata(P.reshape(-1, 3).tolist(), [], f.tolist()); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    for k, v in (attrs or {}).items():
        at = me.attributes.new(k, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.asarray(v, np.float32).ravel())
    if uv is not None:
        lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.reshape(-1, 2)[lv].astype(np.float32).ravel())
    me.update()
    if mat: me.materials.append(mat)
    return bpy.data.objects.new(name, me)

def terrain(name, x0=-90, x1=90, y0=-200, y1=110, res=.5):
    xs, ys = np.meshgrid(np.arange(x0, x1 + res / 2, res), np.arange(y0, y1 + res / 2, res))
    P = np.stack([xs, ys, ground(xs, ys)], -1)
    return grid_mesh(name, P, vg.ground_material())

def strata_face(P2, n, s, z0, zt, seed, k=1.0, lean=None, dz=.4, round_top=False):
    """A rock face standing on a foot line P2 (normals n into the low ground, arc length s) from z0 up to zt: pushed
    out into the low ground by strata (each band out or back by its own amount: ledges where snow lies, overhangs in
    shadow), offset from pillar to pillar, buttresses and bays, optionally leaning back (lean: metres per column);
    tucked back into the ground above at the top. k scales it (1: the 45 m falls; ~.45: a river's 5-8 m banks).
    Returns X, Y, Z (rows, N), d, the strata index and S."""
    rows = int(math.ceil((zt.max() - z0.min()) / dz)) + 1; v = np.linspace(0, 1, rows)
    Z = z0[None, :] + (zt - z0)[None, :] * v[:, None]                       # (rows, N)
    S = np.broadcast_to(s[None, :], Z.shape)
    kc = np.floor(S / (6.5 * k) + 1.6 * fbm(Z / (22 * k), S / 40 + 2.2, 2, seed + 7))
    zz = Z / (4.2 * k) + 1.4 * fbm(S / 35, 0 * S + 3.1, 3, seed) + .55 * vnoise(kc * 2.3, 0 * S + 1.7, seed + 10)   # strata warped, and offset from pillar to pillar (faulted): no ruled lines of snow
    kb = np.floor(zz); f = zz - kb
    b0 = vnoise(kb * 3.1, S / 22, seed + 1); b1 = vnoise((kb + 1) * 3.1, S / 22, seed + 1)
    band = b0 + (b1 - b0) * sm(.86, 1.0, f)                                 # each stratum out or back as a block; a short step to the next
    joint = 1 - np.abs(2 * vnoise(S / (3.8 * k), Z / 30, seed + 2) - 1)
    d = .2 + 3.4 * k * band + 1.3 * k * (fbm(S / (9 * k), Z / (9 * k), 4, seed + 3) - .5) + .45 * (fbm(S / 2.2, Z / 2.2, 3, seed + 4) - .5) - 1.1 * sm(.86, .97, joint)
    d = d + 4.0 * k * (fbm(S / 28 + 1.9, Z / 70, 3, seed + 6) - .42)           # buttresses and bays, tens of metres apart
    d = d + 2.6 * k * vnoise(kc * 5.7, Z / 26, seed + 8)                      # pillars split by the joints: blocks out and back with sharp sides
    if lean is not None: d = d + lean[None, :] * (1 - (Z - z0[None, :]) / (zt - z0)[None, :])   # here and there the face leans back: a steep broken slope, not a wall
    tp = sm(zt - 2.6 * min(k * 2, 1), zt, Z)
    if round_top: tp = np.clip(1 - (zt - Z) / (2.6 * min(k * 2, 1)), 0, 1) ** 2   # flattest at the very top: smoothstep ends level, its last row a 60 deg strip facing off the low sun - a dark line along the river banks (k570)
    d = np.maximum(d, -.9) * (1 - tp) - 4.3 * min(k * 2, 1) * tp
    return Z, S, d, kb

def wall(T, seed, dz=.4):
    """A cliff band round its pool and along the valley (strata_face), recessed behind the falling water, wet round it."""
    P2, n, s = outline(T, .4); seed = seed + T['seed']; lip, top_, cx = T['lip'], T['top'], T['cx']
    if T is UP: keep = bench(P2[:, 0]) > .08; P2, n, s = P2[keep], n[keep], s[keep]   # where the bench pinches out the upper band has no height
    z0 = np.min([ground(P2[:, 0] + n[:, 0] * k_, P2[:, 1] + n[:, 1] * k_) for k_ in (2, 5, 9, 14)], 0) - 1.5   # down to the ground under a buttress, too
    zt = rim(P2[:, 0], T) + .3
    lipm = sm(lip + 3, lip + .5, np.abs(P2[:, 0] - cx)) * sm(T['lip_y'] - 7, T['lip_y'] - 2, P2[:, 1])
    zt = zt * (1 - lipm) + (top_ - 1.1) * lipm                              # under the river at the lip
    s_ = np.asarray(s); lean = 30 * np.clip(fbm(s_ / 45 + 7.3, 1.1 + 0 * s_, 3, seed + 9) - .45, 0, 1) * sm(lip + 6, lip + 30, np.abs(P2[:, 0] - cx))
    Z, S, d, k = strata_face(P2, n, s, z0, zt, seed, 1.0, lean, dz)
    rec = lipm[None, :] * sm(top_ - 1.0, top_ - 2.5, Z)                      # the water falls clear: the face behind it is cut back from just under the lip (a ledge 3 m under it stood in front of the water)
    d = d * (1 - rec) - 1.6 * rec
    X = P2[None, :, 0] + n[None, :, 0] * d; Y = P2[None, :, 1] + n[None, :, 1] * d
    Pw = np.stack([X, Y, Z], -1)
    dist = np.hypot(X - T['pool'][0], (Y - T['pool'][1]) * .8)
    wet = np.clip(np.exp(-np.maximum(dist - 6, 0) / 7) * (1 - sm(top_ - 6, top_ + 2, Z) * (1 - lipm[None, :])), 0, 1) * (dist < 22)   # spray: soaked round the pool and up the face beside the water, dry beyond ~15 m
    halo = np.exp(-np.maximum(np.abs(X - cx) - lip * 1.3, 0) / 6) * (Y > T['amph'][0] - 4) * (Z < top_ - .5)
    wet = np.maximum(wet, halo)                                            # a dark wet frame round the white water (the critic: from afar it must be the brightest stroke)
    tone = .78 + .45 * vnoise(k * 7.3, S / 30, seed + 5)
    uv = np.stack([S, Z], -1) / 6.0
    return grid_mesh(f'fallwall.{T["name"]}', Pw, rock_material(), {'wet': wet, 'tone': tone}, uv), (P2, n, d, Z, Pw, zt)

# ---------------------------------------------------------------- materials
def rock_material():
    """Blue-grey cliff rock, tone per stratum; snow on what faces up; wet near the water: darker (x .45), glossy,
    glazed by frozen spray (a clear coat), streaked down the face."""
    def make():
        m = bpy.data.materials.new('fallrock'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
        out = node(nt, 'ShaderNodeOutputMaterial'); co = coords(nt, 7.0)
        r = textured_bsdf(nt, co, 'cliff_side', tint=(.8, .88, 1.0), saturation=0.0, value=.64, normal=1.4)   # grey-blue granite: any of the photo's ochre read as sandstone
        base = r.inputs['Base Color'].links[0].from_socket; rough = r.inputs['Roughness'].links[0].from_socket
        tone = node(nt, 'ShaderNodeAttribute', attribute_name='tone'); wet = node(nt, 'ShaderNodeAttribute', attribute_name='wet')
        geo = node(nt, 'ShaderNodeNewGeometry'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.6, 1.6, .12); L(geo.outputs['Position'], mp.inputs['Vector'])
        st = node(nt, 'ShaderNodeTexNoise', Scale=1.0, Detail=4.0, Roughness=.6); L(mp.outputs[0], st.inputs['Vector'])   # streaks running down the face
        sw = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(st.outputs['Fac'], sw.inputs[0]); sw.inputs[1].default_value = .9; sw.inputs[2].default_value = -.25
        wv = node(nt, 'ShaderNodeMath', operation='ADD'); L(wet.outputs['Fac'], wv.inputs[0]); L(sw.outputs[0], wv.inputs[1])
        wm = node(nt, 'ShaderNodeMapRange'); L(wv.outputs[0], wm.inputs['Value']); wm.inputs['From Min'].default_value = .15; wm.inputs['From Max'].default_value = .75
        dk = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(wm.outputs['Result'], dk.inputs[0]); dk.inputs[1].default_value = -.7; dk.inputs[2].default_value = 1.0
        f = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(dk.outputs[0], f.inputs[0]); L(tone.outputs['Fac'], f.inputs[1])
        mul = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mul.inputs['Factor'].default_value = 1.0; ci = [s_ for s_ in mul.inputs if s_.type == 'RGBA']
        cc = node(nt, 'ShaderNodeCombineColor'); [L(f.outputs[0], cc.inputs[i]) for i in range(3)]
        L(base, ci[0]); L(cc.outputs[0], ci[1]); L([s_ for s_ in mul.outputs if s_.type == 'RGBA'][0], r.inputs['Base Color'])
        rr = node(nt, 'ShaderNodeMix', data_type='FLOAT'); L(wm.outputs['Result'], rr.inputs['Factor']); L(rough, rr.inputs['A']); rr.inputs['B'].default_value = .32
        L(rr.outputs['Result'], r.inputs['Roughness'])
        cw = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(wm.outputs['Result'], cw.inputs[0]); cw.inputs[1].default_value = .2; L(cw.outputs[0], r.inputs['Coat Weight'])
        r.inputs['Coat Roughness'].default_value = .35; r.inputs['Coat IOR'].default_value = 1.31; r.inputs['Coat Tint'].default_value = (.85, .93, 1.0, 1)   # a full glassy coat read as cling film
        snow = snow_bsdf(nt, co); cov = snow_cover(nt, co, .62, .07)
        dry = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(wm.outputs['Result'], dry.inputs[0]); dry.inputs[1].default_value = -.7; dry.inputs[2].default_value = 1.0
        sn0 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(cov, sn0.inputs[0]); L(dry.outputs[0], sn0.inputs[1])   # the spray melts and glazes the snow off the wettest rock
        bk = node(nt, 'ShaderNodeTexNoise', Scale=.45, Detail=3.0, Roughness=.5); L(geo.outputs['Position'], bk.inputs['Vector'])
        bkr = node(nt, 'ShaderNodeMapRange'); L(bk.outputs['Fac'], bkr.inputs['Value']); bkr.inputs['From Min'].default_value = .45; bkr.inputs['From Max'].default_value = .5
        nz_ = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], nz_.inputs['Vector'])
        flat = node(nt, 'ShaderNodeMapRange'); L(nz_.outputs['Z'], flat.inputs['Value']); flat.inputs['From Min'].default_value = .9; flat.inputs['From Max'].default_value = .97
        bkf = node(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(bkr.outputs['Result'], bkf.inputs[0]); L(flat.outputs['Result'], bkf.inputs[1])
        sn = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(sn0.outputs[0], sn.inputs[0]); L(bkf.outputs[0], sn.inputs[1])   # the ledges' snow broken every few metres, not ruled lines; the flat tops stay white
        mx = node(nt, 'ShaderNodeMixShader'); L(sn.outputs[0], mx.inputs[0]); L(r.outputs[0], mx.inputs[1]); L(snow.outputs[0], mx.inputs[2])
        L(mx.outputs[0], out.inputs['Surface'])
        return m
    return trees.mat('fallrock', make)

def _glassy(nt, colour=(.02, .05, .05)):
    p = node(nt, 'ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = (*colour, 1); p.inputs['Roughness'].default_value = .07; p.inputs['IOR'].default_value = 1.33
    return p

def _aerated(nt, L, rough=.6):
    a = node(nt, 'ShaderNodeBsdfPrincipled'); a.inputs['Base Color'].default_value = (.86, .9, .93, 1); a.inputs['Roughness'].default_value = rough
    a.inputs['Subsurface Weight'].default_value = .3; a.inputs['Subsurface Radius'].default_value = (.08, .1, .13); a.inputs['Subsurface Scale'].default_value = 1.0
    a.inputs['Emission Color'].default_value = (.86, .92, 1.0, 1); a.inputs['Emission Strength'].default_value = float(os.environ.get('WF_GLOW', .35))   # a little light of its own: in the cliff's shade the white water went grey and was lost from afar
    tr = node(nt, 'ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = (.8, .88, .92, 1)
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = .25; L(a.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])   # backlit, the sheets glow
    return mx

def fall_material(name, front):
    """The falling water on a flow UV (U across, V down the drop, metres): streaks drawn out 10x along the flow, a narrow
    ramp to white with dark gaps; glassy over the first metres below the lip, whiter towards the foot; the edges torn
    (a hard cut-out with white on the breaks); back sheets darker and holed."""
    def make():
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
        out = node(nt, 'ShaderNodeOutputMaterial'); uv = node(nt, 'ShaderNodeUVMap', uv_map='UVMap'); oi = node(nt, 'ShaderNodeObjectInfo')
        sep = node(nt, 'ShaderNodeSeparateXYZ'); L(uv.outputs['UV'], sep.inputs['Vector'])
        def flow(su, sv, scale, detail, w_off=0.0):
            cmb = node(nt, 'ShaderNodeCombineXYZ'); a_ = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); a_.inputs[1].default_value = su; L(sep.outputs['X'], a_.inputs[0])
            b_ = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); b_.inputs[1].default_value = sv; L(sep.outputs['Y'], b_.inputs[0])
            o_ = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(oi.outputs['Random'], o_.inputs[0]); o_.inputs[1].default_value = 97.0; o_.inputs[2].default_value = w_off
            L(a_.outputs[0], cmb.inputs['X']); L(b_.outputs[0], cmb.inputs['Y']); L(o_.outputs[0], cmb.inputs['Z'])
            t = node(nt, 'ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=.6, Distortion=0.0); L(cmb.outputs[0], t.inputs['Vector']); return t
        big = flow(1.0, .08, 2.0, 3.0); fine = flow(1.0, .06, 6.0, 2.0, 5.0)   # broad ropes of water, and thin threads in them
        mixn = node(nt, 'ShaderNodeMix', data_type='FLOAT'); mixn.inputs['Factor'].default_value = .35; L(big.outputs['Fac'], mixn.inputs['A']); L(fine.outputs['Fac'], mixn.inputs['B'])
        ramp = node(nt, 'ShaderNodeMapRange'); L(mixn.outputs['Result'], ramp.inputs['Value']); ramp.inputs['From Min'].default_value = .4; ramp.inputs['From Max'].default_value = .52
        vv = node(nt, 'ShaderNodeAttribute', attribute_name='vv'); uu = node(nt, 'ShaderNodeAttribute', attribute_name='uu')
        aer = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); L(sep.outputs['Y'], aer.inputs['Value']); aer.inputs['From Min'].default_value = 1.0; aer.inputs['From Max'].default_value = 4.0   # a glassy band 2-3 m under the lip before it breaks white
        foot = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); L(vv.outputs['Fac'], foot.inputs['Value']); foot.inputs['From Min'].default_value = .55; foot.inputs['From Max'].default_value = 1.0
        fm = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(ramp.outputs['Result'], fm.inputs[0]); L(aer.outputs['Result'], fm.inputs[1])
        fa = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD', use_clamp=True); L(foot.outputs['Result'], fa.inputs[0]); fa.inputs[1].default_value = .55 if front else .25; L(fm.outputs[0], fa.inputs[2])
        bund = flow(.25, .012, 1.0, 2.0, 23.0)                                 # bundles 3-5 m wide down the whole drop, brighter and duller
        bmr = node(nt, 'ShaderNodeMapRange'); L(bund.outputs['Fac'], bmr.inputs['Value']); bmr.inputs['From Min'].default_value = .35; bmr.inputs['From Max'].default_value = .65; bmr.inputs['To Min'].default_value = .55
        fb = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(fa.outputs[0], fb.inputs[0]); L(bmr.outputs['Result'], fb.inputs[1]); fa = fb
        g = _glassy(nt, (.02, .05, .05) if front else (.012, .03, .032)); ae = _aerated(nt, L)
        body = node(nt, 'ShaderNodeMixShader'); L(fa.outputs[0], body.inputs[0]); L(g.outputs[0], body.inputs[1]); L(ae.outputs[0], body.inputs[2])
        eu = node(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(uu.outputs['Fac'], eu.inputs[0])
        tear = flow(1.0, .14, 1.4, 2.0, 11.0)   # broad tongues, not a sawtooth comb
        e1 = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(vv.outputs['Fac'], e1.inputs[0]); e1.inputs[1].default_value = .25; L(eu.outputs[0], e1.inputs[2])   # lower down the edges tear further in: tongues, not a slab
        e2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(tear.outputs['Fac'], e2.inputs[0]); e2.inputs[1].default_value = .55; L(e1.outputs[0], e2.inputs[2])
        lo, hi = (.9, 1.02) if front else (.8, .9)   # soft torn edges
        cut = node(nt, 'ShaderNodeMapRange'); L(e2.outputs[0], cut.inputs['Value']); cut.inputs['From Min'].default_value = lo; cut.inputs['From Max'].default_value = hi
        cut.inputs['To Min'].default_value = 1.0; cut.inputs['To Max'].default_value = 0.0
        alpha = cut.outputs['Result']
        hole = node(nt, 'ShaderNodeMapRange'); L(big.outputs['Fac'], hole.inputs['Value']); hole.inputs['From Min'].default_value = .36 if not front else .36; hole.inputs['From Max'].default_value = .4 if not front else .42
        if front:                                                         # the front sheet holed in its lower two thirds only: the back sheets and the wet rock show
            lowr = node(nt, 'ShaderNodeMapRange'); L(vv.outputs['Fac'], lowr.inputs['Value']); lowr.inputs['From Min'].default_value = .25; lowr.inputs['From Max'].default_value = .65; lowr.inputs['To Min'].default_value = 1.0; lowr.inputs['To Max'].default_value = 0.0
            hm = node(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(hole.outputs['Result'], hm.inputs[0]); L(lowr.outputs['Result'], hm.inputs[1]); hole = hm
        al = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(alpha, al.inputs[0]); L(hole.outputs[0], al.inputs[1]); alpha = al.outputs[0]
        tp = node(nt, 'ShaderNodeBsdfTransparent'); fin = node(nt, 'ShaderNodeMixShader'); L(alpha, fin.inputs[0]); L(tp.outputs[0], fin.inputs[1]); L(body.outputs[0], fin.inputs[2])
        L(fin.outputs[0], out.inputs['Surface'])
        return m
    return trees.mat(name, make)

def pool_material():
    """Dark, still-glossy water; white foam where 'foam' (1 at the churn, fading downstream) breaks up into clumps
    (Voronoi) and marbled streaks (noise drawn out along the flow)."""
    def make():
        m = bpy.data.materials.new('pool'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
        out = node(nt, 'ShaderNodeOutputMaterial'); geo = node(nt, 'ShaderNodeNewGeometry')
        w = _glassy(nt, (.01, .03, .035))
        mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, .3, 1.0); L(geo.outputs['Position'], mp.inputs['Vector'])
        rip = node(nt, 'ShaderNodeTexNoise', Scale=1.5, Detail=6.0, Roughness=.6); L(mp.outputs[0], rip.inputs['Vector'])
        bp = node(nt, 'ShaderNodeBump', Strength=.3, Distance=.05); L(rip.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], w.inputs['Normal'])
        vo = node(nt, 'ShaderNodeTexVoronoi', Scale=.8); L(geo.outputs['Position'], vo.inputs['Vector'])
        mr = node(nt, 'ShaderNodeTexNoise', Scale=.35, Detail=8.0, Roughness=.65, Distortion=1.2); L(mp.outputs[0], mr.inputs['Vector'])
        fo = node(nt, 'ShaderNodeAttribute', attribute_name='foam')
        a = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(vo.outputs['Distance'], a.inputs[0]); a.inputs[1].default_value = -.6; L(mr.outputs['Fac'], a.inputs[2])
        b = node(nt, 'ShaderNodeMath', operation='ADD'); L(a.outputs[0], b.inputs[0]); L(fo.outputs['Fac'], b.inputs[1])
        r = node(nt, 'ShaderNodeMapRange'); L(b.outputs[0], r.inputs['Value']); r.inputs['From Min'].default_value = .9; r.inputs['From Max'].default_value = 1.05
        f = node(nt, 'ShaderNodeBsdfPrincipled'); f.inputs['Base Color'].default_value = (.74, .78, .82, 1); f.inputs['Roughness'].default_value = .8
        mx = node(nt, 'ShaderNodeMixShader'); L(r.outputs['Result'], mx.inputs[0]); L(w.outputs[0], mx.inputs[1]); L(f.outputs[0], mx.inputs[2])
        L(mx.outputs[0], out.inputs['Surface'])
        return m
    return trees.mat('pool', make)

def churn_material():
    def make():
        m = bpy.data.materials.new('churn'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
        out = node(nt, 'ShaderNodeOutputMaterial'); L(_aerated(nt, L, .8).outputs[0], out.inputs['Surface'])
        return m
    return trees.mat('churn', make)

def mist_material(name, density, aniso=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = node(nt, 'ShaderNodeOutputMaterial'); v = node(nt, 'ShaderNodeVolumePrincipled')
    v.inputs['Color'].default_value = (.93, .96, 1.0, 1); v.inputs['Density'].default_value = density; v.inputs['Anisotropy'].default_value = aniso
    v.inputs['Absorption Color'].default_value = (0, 0, 0, 1); v.inputs['Emission Color'].default_value = (.86, .92, 1.0, 1)
    v.inputs['Emission Strength'].default_value = density * float(os.environ.get('WF_MISTGLOW', .2))   # spray in the cliff's shade read as dark smoke: a little light of its own, like the water's
    if os.environ.get('WF_SOFTMIST', '1') != '0':                         # densest at the middle, nothing at the skin: constant ones showed hard spheres
        tc = node(nt, 'ShaderNodeTexCoord'); gr = node(nt, 'ShaderNodeTexGradient', gradient_type='QUADRATIC_SPHERE'); nt.links.new(tc.outputs['Object'], gr.inputs['Vector'])
        mu = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); mu.inputs[1].default_value = density * 2.5; nt.links.new(gr.outputs['Fac'], mu.inputs[0]); nt.links.new(mu.outputs[0], v.inputs['Density'])
        me_ = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); me_.inputs[1].default_value = v.inputs['Emission Strength'].default_value * 2.5; nt.links.new(gr.outputs['Fac'], me_.inputs[0]); nt.links.new(me_.outputs[0], v.inputs['Emission Strength'])
    m.cycles.volume_step_rate = float(os.environ.get('WF_MISTSTEP', 4.0))   # soft spray needs no fine steps (the falls still went 35 -> 187 s)
    nt.links.new(v.outputs[0], o.inputs['Volume']); return m

def ice_material():
    """Frozen spray: white where it is full of bubbles, blue only where thick (subsurface reaching deep in blue)."""
    def make():
        m = bpy.data.materials.new('fallice'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (.7, .85, .97, 1); p.inputs['Roughness'].default_value = .1; p.inputs['IOR'].default_value = 1.31
        p.inputs['Subsurface Weight'].default_value = .6; p.inputs['Subsurface Radius'].default_value = (.4, 1.0, 2.0); p.inputs['Subsurface Scale'].default_value = .08   # deep blue subsurface read as ghosts
        return m
    return trees.mat('fallice', make)

# ---------------------------------------------------------------- water
def sheet(name, seed, T, wf=1.0, back=0.0, x0=None, w0=None, front=True, rows=200, cols=48, start=0.0):
    """One curved sheet of a drop: a ballistic arc off the lip (V0 out), widening to the foot, its width lobed,
    wavering across, displaced along its normal by noise drawn out along the flow."""
    w0 = T['lip'] if w0 is None else w0; x0 = T['cx'] if x0 is None else x0
    z_top = T['top'] - .6 - start; z_bot = T['water'] - .5; Tt = math.sqrt(2 * (z_top - z_bot) / G)
    v = np.linspace(0, 1, rows); u = np.linspace(-1, 1, cols); Vv, Uu = np.meshgrid(v, u, indexing='ij')
    t = Vv * Tt; yc = T['lip_y'] + .3 - V0 * t + back * (.2 + Vv) - 1.5 * (fbm(Uu * 1.2 + 3.1, 0 * Uu + 2.2, 2, seed + 5) - .5) * 2 * (1 - Vv) ** 2; zc = z_top - .5 * G * t * t - 1.0 * np.clip(fbm(Uu * 1.3 + 7.7, 0 * Uu + 1.3, 2, seed + 6) - .42, 0, 1) * 3 * (1 - Vv) ** 3   # notches where the flow thickens: the lip is not a ruled bar
    ty, tz = -V0 * np.ones_like(t), -G * t; tl = np.hypot(ty, tz); ny, nz = tz / tl, -ty / tl   # the sheet's normal: up at the lip, towards -y below
    wid = w0 * wf * (1 + 2 * T['fan'] * Vv) * (1 + .25 * (fbm(Vv * 3, 1.7, 3, seed) - .5))
    lobe = .2 * np.sin(Uu * math.pi * 2.5 + seed) * Vv
    X = x0 + Uu * wid * (1 + lobe) + 2.0 * (fbm(Vv * 2.5, 4.4, 2, seed + 1) - .5) * Vv
    seg = np.hypot(np.diff(yc[:, 0]), np.diff(zc[:, 0])); L_ = np.concatenate([[0], np.cumsum(seg)])[:, None] * np.ones_like(Uu)
    amp = (.15 + .5 * Vv) * sm(0, .08, Vv)
    dsp = amp * 2 * (fbm(X / 1.4, L_ / 7, 4, seed + 2) - .5)
    Y = yc + ny * dsp; Z = zc + nz * dsp
    return grid_mesh(name, np.stack([X, Y, Z], -1), fall_material('fallfront' if front else 'fallback', front), {'uu': Uu, 'vv': Vv}, np.stack([X, L_], -1))

def falls(seed, T):
    """A drop's sheets: a narrower front one over wider back ones (the edges staggered), a broken veil, two strands off
    the lip's shoulders."""
    s, nm, lp = seed + T['seed'], T['name'], T['lip']
    out = [sheet(f'fall.{nm}.back2', s + 3, T, wf=1.05, back=1.6, front=False), sheet(f'fall.{nm}.back1', s + 2, T, wf=.95, back=.8, front=False),
           sheet(f'fall.{nm}.front', s + 1, T, wf=.78, back=0.0, front=True), sheet(f'fall.{nm}.veil', s + 4, T, wf=1.1, back=-.45, front=False)]
    for k, xs in enumerate((T['cx'] - lp - 2.2, T['cx'] + lp + 1.8)):
        out.append(sheet(f'fall.{nm}.strand{k}', s + 7 + k, T, x0=xs, w0=.8, back=-.2 - .4 * k, front=False, rows=160, cols=12, start=.5 + .4 * k))
    return out

def river_above(name):
    """The river on the plateau: its surface level to the upper lip, where the front sheet takes over."""
    us, ys = np.meshgrid(np.linspace(-1.25, 1.25, 81), np.linspace(UP['lip_y'] + .3, 290, 600))
    xs = river_cx(ys) + us * river_w(ys); P = np.stack([xs, ys, np.full_like(xs, H - .6)], -1)
    return grid_mesh(name, P, river_material(), {'depth': H - .6 - ground(xs, ys)})   # shore ice where the water is shallow

def river_material():
    """The river on the plateau: a dark teal ribbon, not a mirror of the sky (the critic: a blue hole from afar); shore
    ice where it is shallow, its edge torn."""
    def make():
        m = bpy.data.materials.new('upriver'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
        out = node(nt, 'ShaderNodeOutputMaterial'); geo = node(nt, 'ShaderNodeNewGeometry')
        w = _glassy(nt, (.03, .06, .07)); w.inputs['Roughness'].default_value = .2
        mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, .25, 1.0); L(geo.outputs['Position'], mp.inputs['Vector'])
        rip = node(nt, 'ShaderNodeTexNoise', Scale=1.6, Detail=6.0, Roughness=.6); L(mp.outputs[0], rip.inputs['Vector'])
        bp = node(nt, 'ShaderNodeBump', Strength=.3, Distance=.05); L(rip.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], w.inputs['Normal'])
        ice_ = node(nt, 'ShaderNodeBsdfPrincipled'); ice_.inputs['Base Color'].default_value = (.72, .8, .86, 1); ice_.inputs['Roughness'].default_value = .35
        dep = node(nt, 'ShaderNodeAttribute', attribute_name='depth'); jag = node(nt, 'ShaderNodeTexNoise', Scale=.5, Detail=8.0); L(geo.outputs['Position'], jag.inputs['Vector'])
        a = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(jag.outputs['Fac'], a.inputs[0]); a.inputs[1].default_value = 1.2; L(dep.outputs['Fac'], a.inputs[2])
        r = node(nt, 'ShaderNodeMapRange'); L(a.outputs[0], r.inputs['Value']); r.inputs['From Min'].default_value = 1.4; r.inputs['From Max'].default_value = 1.5
        mx = node(nt, 'ShaderNodeMixShader'); L(r.outputs['Result'], mx.inputs[0]); L(ice_.outputs[0], mx.inputs[1]); L(w.outputs[0], mx.inputs[2])
        L(mx.outputs[0], out.inputs['Surface'])
        return m
    return trees.mat('upriver', make)

def pool(name, level, x0, x1, y0, y1, centre, trail):
    """Still water at `level` wherever the bed lies under it (not far under: that is another pool); foam heaped at the
    landing and drawn out downstream (along trail(y), the stream's line)."""
    xs, ys = np.meshgrid(np.arange(x0, x1 + .01, .5), np.arange(y0, y1 + .01, .5))
    P = np.stack([xs, ys, np.full_like(xs, level)], -1)
    d = np.hypot((xs - centre[0]) / 1.3, ys - centre[1] + 2)
    foam = np.clip(1.25 * np.exp(-d / 7) + .6 * np.exp(-np.abs(xs - trail(ys)) / 6 - np.maximum(centre[1] - ys, 0) / 45) * (ys < centre[1]), 0, 1.2)
    o = grid_mesh(name, P, pool_material(), {'foam': foam})
    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data)
    gz = ground(xs, ys).ravel(); dry = (gz > level + .5) | (gz < level - 7)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(dry[v.index] for v in f.verts)], context='FACES'); bm.to_mesh(o.data); bm.free()
    return o

def landing(T): return T['lip_y'] + .3 - V0 * T['t']

def boil(seed, T, k=1.0):
    """The white water heaped where a drop lands: a low torn mound, wider across than the fall, sinking under the
    pool's foam at its edges (lumps alone read as snowballs)."""
    yl = landing(T)
    r = np.linspace(0, 1, 60) ** 1.4 * 15 * k; th = np.linspace(0, 2 * math.pi, 181)
    Rr, Th = np.meshgrid(r, th, indexing='ij'); cx, cy = np.cos(Th), np.sin(Th)
    X = T['cx'] + Rr * cx * 1.35; Y = yl - 1.0 + Rr * cy
    a = .75 + .7 * (fbm(cx * 2 + 4, cy * 2 + 4, 3, seed + 60) - .3)
    Z = T['water'] + k * (3.5 * a * np.exp(-(Rr / (6.5 * k)) ** 2.2) + 1.4 * (fbm(X / 1.6, Y / 1.6, 4, seed + 61) - .5) * np.exp(-(Rr / (9 * k)) ** 2)) - .3
    return grid_mesh(f'boil.{T["name"]}', np.stack([X, Y, Z], -1), churn_material())

def churn(seed, T, n=70, k=1.0):
    """Torn heaps of white water on the boil."""
    rng = np.random.default_rng(seed + 5 + T['seed']); acc = []; yl = landing(T)
    for j in range(n):
        r = rng.uniform(.6, 2.2) * k; x = T['cx'] + rng.normal(0, T['lip'] * .85); y = yl + rng.normal(-1.0, 3.0 * k); z = T['water'] + 1.2 * k * math.exp(-(((x - T['cx']) / 1.35) ** 2 + (y - yl + 1) ** 2) / 40) + rng.uniform(-.35, .1) * r
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, z)); o = bpy.context.active_object; o.name = f'churn.{T["name"]}.{j}'
        me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        nn = co / np.linalg.norm(co, axis=1)[:, None]; f = 1 + .45 * (fbm(co[:, 0] * 1.3 + j, co[:, 1] * 1.3 + co[:, 2] * .7, 3, seed + j) - .5) * 2
        co = nn * r * f[:, None]; co[:, 2] *= rng.uniform(.45, .7)
        me.vertices.foreach_set('co', co.ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
        me.materials.append(churn_material())
        for c in list(o.users_collection): c.objects.unlink(o)
        acc.append(o)
    return acc

def mists(T, k=1.0, plume=True, seed=0):
    """Spray as a cloud of overlapping ellipsoids at random offsets, each thin (constant densities: Cycles 5 blacks out
    procedural ones; nested shells showed their edges as seams across the water): a burst in front of the foot, a
    skirt veiling its lower quarter, a plume rising 25-35 m off the landing, leaning downstream into the sunlit air."""
    yl = landing(T); z0 = T['water']; h = T['top'] - T['water']; cx = T['cx']; out = []
    rng = np.random.default_rng(seed + 70 + T['seed']); parts = []
    for j in range(10):                                                    # the burst: low, wide, densest at the foot
        parts.append((f'burst{j}', (rng.normal(0, 6 * k), -6 * k + rng.normal(0, 4 * k), (3 + rng.uniform(0, 5)) * k), tuple(rng.uniform(7, 14, 3) * k * np.array([1.2, 1.0, .8])), rng.uniform(.03, .07)))
    if plume:
        for j in range(14):                                                # the plume: a cone over the foot, widening upwards, ~20 m, thin enough to see the water through (beside the fall it read as a smudge)
            t_ = j / 13; parts.append((f'plume{j}', (rng.normal(0, 2 + 5 * t_), -2 - 6 * t_ + rng.normal(0, 1.5), 4 + 16 * t_), tuple(rng.uniform(4, 6, 3) * (1 + t_) * np.array([1.0, .8, 1.0])), .035 - .015 * t_))
    else: parts += [(f'puff{j}', (rng.normal(0, 2), -1 + rng.normal(0, 1), 3 + 2 * j), (5, 4, 4), .05) for j in range(2)]   # a small puff over the upper basin
    if plume:
        for j in range(4): parts.append((f'skirt{j}', (rng.uniform(-T['lip'], T['lip']), -1 + rng.normal(0, 1.5), rng.uniform(3, 8)), (rng.uniform(6, 10), rng.uniform(3, 5), rng.uniform(5, 8)), .05))
    for name, c, r, d in parts:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(cx + c[0], yl + c[1], z0 + c[2])); o = bpy.context.active_object
        o.name = f'mist.{T["name"]}.{name}'; o.scale = r
        o.data.materials.append(mist_material(o.name, d, .75))   # forward scatter: against the low sun the plume glows
        for col in list(o.users_collection): col.objects.unlink(o)
        o.visible_shadow = False; out.append(o)
    return out

def ice(seed, T, wl):
    """Frozen spray beside a drop: curtains of icicles off the wet face at several heights and off the lip's shoulders,
    and rime heaps where the spray freezes on the scree at the cliff's foot."""
    P2, n, d, Z, Pw, zt = wl; rng = np.random.default_rng(seed + 9 + T['seed']); out = []; lp, top_ = T['lip'], T['top']
    for side in (-1, 1):
        cols_ = [i for i in range(len(P2)) if lp + .5 < side * (P2[i, 0] - T['cx']) < lp + 11 and P2[i, 1] > T['amph'][0] + 2]
        wide_ = sorted([i for i in range(len(P2)) if lp + .5 < side * (P2[i, 0] - T['cx']) < lp + 26], key=lambda i: side * (P2[i, 0] - T['cx']))   # the rim's edge out along the bench
        cols_.sort(key=lambda i: side * (P2[i, 0] - T['cx']))
        for lv, hz in enumerate((None, top_ - 7, top_ - 14, top_ - 21)):
            if hz is not None and hz < T['water'] + 4: continue
            edge = []
            for i in (wide_ if hz is None else cols_)[::3]:
                r_ = int(np.argmin(np.abs(Z[:, i] - ((zt[i] - 2.7) if hz is None else hz)))); edge.append(Vector(Pw[r_, i]) + Vector((n[i, 0], n[i, 1], 0)) * .15)
            for j, (a, b) in enumerate(zip(edge[:-1], edge[1:])):
                ic = ak.icicles(f'icicles.{T["name"]}.{side}.{lv}.{j}', a, b, rng, every=.3, lmax=4.0 if hz is None else 4.5, gaps=.45 if hz is None else .55)
                if ic: out.append(ic)
        for j in range(2 if T is LO else 0):                              # frozen spray: pale ice columns against the face beside the water
            x = T['cx'] + side * (lp * 1.7 + rng.uniform(1, 4)); i = wide_[int(np.argmin([abs(P2[c_, 0] - x) for c_ in wide_]))]   # on the dry rock beside the fanned sheet, not on its edge
            h = rng.uniform(.4, .8) * (top_ - T['water']); z0 = T['water'] - .5
            r_ = int(np.argmin(np.abs(Z[:, i] - (z0 + h / 2)))); base = Vector(Pw[r_, i]) - Vector((n[i, 0], n[i, 1], 0)) * .6
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1, depth=1, location=(base.x, base.y, z0 + h / 2)); o = bpy.context.active_object; o.name = f'icecol.{T["name"]}.{side}.{j}'
            o.scale = (rng.uniform(1.0, 2.0), rng.uniform(1.0, 1.6), h); o.rotation_euler.z = math.atan2(n[i, 1], n[i, 0]); bpy.ops.object.transform_apply(scale=True, rotation=True)
            me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            tz = (co[:, 2] + h / 2) / h; co[:, :2] *= (1 - .55 * tz ** 1.5)[:, None] * (1 + .25 * np.sin(co[:, 2] * 1.3 + j)[:, None]) * (1 + .35 * (fbm(np.arctan2(co[:, 1], co[:, 0]) * 2 + j, co[:, 2] / 3, 3, seed + 80 + j)[:, None] - .5) * 2)   # thick at the foot, thinning upwards, fluted
            me.vertices.foreach_set('co', co.ravel()); me.update()
            sub = o.modifiers.new('s', 'SUBSURF'); sub.levels = 2; sub.render_levels = 2
            me.materials.append(ice_material()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
            for c in list(o.users_collection): c.objects.unlink(o)
            out.append(o)
        for j in range(3):                                                # rime on the scree beside the pool
            x = T['cx'] + side * rng.uniform(lp + 2, lp + 10); i = cols_[int(np.argmin([abs(P2[c_, 0] - x) for c_ in cols_]))]
            p = Vector((P2[i, 0] + n[i, 0] * 3.5, P2[i, 1] + n[i, 1] * 3.5, 0)); p.z = float(ground(np.array([p.x]), np.array([p.y]))[0])
            r = rng.uniform(1.4, 3.0)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=r, location=p); o = bpy.context.active_object; o.name = f'rime.{T["name"]}.{side}.{j}'
            me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            f = 1 + .5 * (fbm(co[:, 0] * .9 + j * 7, co[:, 1] * .9 + co[:, 2] * .6, 4, seed + 40 + j) - .5) * 2; co *= f[:, None]; co[:, 2] *= .6
            me.vertices.foreach_set('co', co.ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
            me.materials.append(ice_material())
            for c in list(o.users_collection): c.objects.unlink(o)
            out.append(o)
    return out

def rocks(seed, n=80):
    """Snow-capped boulders on the scree under both bands, round the pools, a few breaking the valley's water."""
    rng = np.random.default_rng(seed + 31); srcs = vg._srcs or boulder.sources(); out = []
    for k in range(n):
        for _ in range(80):
            x, y = (rng.uniform(-45, 45), rng.uniform(-170, -10)) if k % 3 == 0 else (rng.normal(0, 18), rng.uniform(-55, 0))
            sd1 = float(sdist(np.array([x]), np.array([y]), LO)[0]); sd2 = float(sdist(np.array([x]), np.array([y]), UP)[0]); g = float(ground(np.array([x]), np.array([y]))[0])
            if (-9 < sd1 < -1.5 and g > .4) or (sd1 > 4 and -8 < sd2 < -1.5 and g > H1 - .2) or (k < 8 and -1.5 < g < -.6 and y < -50): break
        r, parts, size = boulder.boulder(srcs[int(rng.integers(len(srcs)))], seed * 100 + k)
        for o in parts[1:]: bpy.data.objects.remove(o)
        f = rng.uniform(1.6, 4.2) / size
        gz = min(float(ground(np.array([x + dx]), np.array([y + dy]))[0]) for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
        a = rng.uniform(0, 2 * math.pi)
        for o in (r, parts[0]):
            o.matrix_world = Matrix.Translation((x, y, gz - .35 * r.dimensions.z * f)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Scale(f, 4) @ o.matrix_world
            out.append(o)
    return out

def build(seed):
    """Everything but the stage: terrain patch, the two bands, the water, ice."""
    objs = [terrain('fallground'), river_above('river.above'),
            pool('pool.lo', 0.0, -45, 45, -200, LO['lip_y'] + 2, LO['pool'], river_lo),
            pool('pool.up', H1 - .6, -25, 30, LO['lip_y'] + .3, UP['lip_y'] + 1, UP['pool'], terrace_cx)]
    for T, k, n in ((UP, .5, 12), (LO, 1.0, 40)):
        wo, wl = wall(T, seed)
        objs += [wo, boil(seed, T, k)] + falls(seed, T) + churn(seed, T, n, k) + mists(T, k, T is LO, seed) + ice(seed, T, wl)
    return objs

# summit: the film's opening vista, ~325 m off (the zone's summit shot in this frame: the fall near its right edge, ~150 px tall)
VIEWS = [('station', (12, -100, 30), (4, -14, 21), 24), ('pool', (-16, -62, 4), (0, -22, 14), 22),
         ('valley', (34, -95, 7), (0, -18, 22), 24), ('side', (-62, -80, 30), (0, -14, 22), 26),
         ('far', (22, -190, 62), (0, -18, 24), 30), ('close', (9, -22, 30), (0, -4, 36), 24)]
SUMMIT = ('summit', (38.4, -322.9, 61.0), (-25.0, -245.7, 60.5), 20)

if MODE in ('sheet', 'one'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    seed = int(ARGS[2] if MODE == 'one' and len(ARGS) > 2 else ARGS[1] if MODE == 'sheet' and len(ARGS) > 1 else 1)
    os.environ.setdefault('STAGE_EL', '24')
    gr, cam = ak.stage(sc, flat=0, sun_el=22.0, sun_energy=6.0, fog=.004)
    sc.cycles.transparent_max_bounces = 32; sc.cycles.volume_bounces = 1
    gp, _, _ = kit.mesh_arrays(gr.data); gp[:, :2] *= 1.8                   # the stage ground out to ~540 m (the summit view stands 325 m off)
    gr.data.vertices.foreach_set('co', gp.astype(np.float32).ravel()); gr.data.update()
    import bmesh                                                          # it carries the land on to the horizon, with a hole for the fine patch
    bm = bmesh.new(); bm.from_mesh(gr.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(-88 < v.co.x < 88 and -198 < v.co.y < 108 for v in f.verts)], context='FACES')
    bm.to_mesh(gr.data); bm.free()
    gp, _, _ = kit.mesh_arrays(gr.data); gp[:, 2] = ground(gp[:, 0], gp[:, 1]) - .05
    gr.data.vertices.foreach_set('co', gp.astype(np.float32).ravel()); gr.data.update()
    cam.data.clip_end = 3000
    objs = build(seed) + rocks(seed)
    for e in ak.trees_around(seed, 30, 160, 160, avoid=[(10, -100, 8)]):
        x, y = e.location.x, e.location.y
        gz = ground(np.array([x - 1, x + 1, x, x]), np.array([y, y, y - 1, y + 1])); steep = math.hypot(gz[1] - gz[0], gz[3] - gz[2]) / 2
        sd1 = float(sdist(np.array([x]), np.array([y]), LO)[0]); sd2 = float(sdist(np.array([x]), np.array([y]), UP)[0]); g0 = float(ground(np.array([x]), np.array([y]))[0])
        if steep > .3 or -4 < sd1 < 6 or -4 < sd2 < 6 or g0 < .8 or (y > -2 and abs(x - float(river_cx(np.array([y]))[0])) < 14) or (sd1 > 0 > sd2 and abs(x - 4) < 18): continue
        e.location.z = g0 - .2; objs.append(e)
    ak.link(sc, objs)
    print('waterfall', seed, len(objs), 'objects', sum(len(o.data.polygons) for o in objs if o.type == 'MESH'), 'faces', 'pools', UP['pool'], LO['pool'], flush=True)
    if os.environ.get('PICK'):                                             # what is at these pixels of the station view (debug)
        loc, tgt = Vector(VIEWS[0][1]), Vector(VIEWS[0][2]); f_ = (tgt - loc).normalized(); rt = f_.cross(Vector((0, 0, 1))).normalized(); up_ = rt.cross(f_)
        for o_ in sc.objects: o_.hide_viewport = o_.name.startswith('mist')
        dg = bpy.context.evaluated_depsgraph_get()
        for pp in os.environ['PICK'].split(';'):
            px, py = map(float, pp.split(',')); d_ = (f_ + rt * (px / 1920 - .5) * 36 / VIEWS[0][3] + up_ * (.5 - py / 864) * 16.2 / VIEWS[0][3]).normalized()
            hit, hl, _, _, ob, _ = sc.ray_cast(dg, loc, d_); print('PICK', pp, ob.name if hit else None, tuple(round(c, 1) for c in hl) if hit else '', flush=True)
        sys.exit(0)
    if MODE == 'one':
        v = [x for x in VIEWS + [SUMMIT, ('map', (0, -50, 900), (0, -49.9, 0), 100)] if x[0] == ARGS[1]]   # map: straight down over the site
        ak.shoot(sc, cam, v, os.path.join(ak.OUT, f'waterfall_{ARGS[1]}_{seed}.png'), cols=1, size=(1920, 864))
    else: ak.shoot(sc, cam, VIEWS, os.path.join(ak.OUT, f'waterfall_sheet_{seed}.png'), cols=2, size=(960, 432))
