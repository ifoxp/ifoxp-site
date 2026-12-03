# Snow fills the trench behind the river banks' rims. riverbanks.py stands each rock face in front of the old earthen
# slope, its rim up to 1.5 m over the land just behind it; that V between the rim and the rising slope lay in the
# rim's shadow and read from the river as a thin dark line along the gorge (flight k570, k600). Here the land
# (Grid.001) behind every rim is lifted to the rim's height, sloping gently back and blending out by FAR m - snow
# drifted into the gap. Only the land side: the river side would bury the faces. Gaps over 2 m deep are a gully or
# the river's side, not a trench behind a rim: left as they are (the first run lifted one 6.3 m).
#   blw -b <blend> -P banksnow.py -P stationfill.py ...   (flightdraft.sh dress)
import bpy, math
import numpy as np
from mathutils.kdtree import KDTree

NEAR, FAR = 2.5, 5.0                                                   # full lift within NEAR m of a rim, none past FAR
sc = bpy.context.scene; G = sc.objects.get('Grid.001')
banks = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('riverbank.') and not o.get('snowfilled')]
water = [o for o in sc.objects if o.type == 'MESH' and (o.name in ('rapids', 'river') or o.name.startswith('pool.'))]

def world(o):
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    mw = np.array(o.matrix_world); return co @ mw[:3, :3].T + mw[:3, 3]

def round_tops(o, k=.45):
    """riverbanks.py's faces built before strata_face(round_top=True): the tuck into the land over the top 2.34 m
    re-shaped from smoothstep to u^2 (each point moved along its column between the tuck's foot and the rim) - the
    rim's last row stood ~60 deg steep, a dark line under the low sun all along the gorge (k570, k600)."""
    H = 2.6 * min(k * 2, 1); me = o.data; C = me.polygons[0].vertices[3]
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); P = co.reshape(-1, C, 3)
    zt = P[-1, :, 2]; u = np.clip(1 - (zt[None, :] - P[..., 2]) / H, 0, 1)
    a = np.argmin(np.abs(P[..., 2] - (zt - H)[None, :]), 0); A = P[a, np.arange(C)]; B = P[-1]
    P[..., :2] += (B - A)[None, :, :2] * (u * u - u * u * (3 - 2 * u))[..., None]
    me.vertices.foreach_set('co', P.ravel()); me.update(); o['rounded'] = 1

for o in [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('riverbank.') and not o.get('rounded')]: round_tops(o)
if G and banks and water:
    wv = np.concatenate([world(o)[::4] for o in water]); WK = KDTree(len(wv))
    for i, p in enumerate(wv): WK.insert((p[0], p[1], 0.0), i)
    WK.balance()
    def dwater(x, y): return WK.find((x, y, 0.0))[2]
    tops = []
    for o in banks:                                                    # wf.grid_mesh: face 0 = (0, 1, C + 1, C); a column's highest point is its rim
        C = o.data.polygons[0].vertices[3]; P = world(o).reshape(-1, C, 3); top = P[P[..., 2].argmax(0), np.arange(C)]
        tops += [(p, dwater(p[0], p[1])) for p in top]; o['snowfilled'] = 1
    TK = KDTree(len(tops))
    for i, (p, _) in enumerate(tops): TK.insert((p[0], p[1], 0.0), i)
    TK.balance()
    gw = world(G); mi = np.array(G.matrix_world.inverted()); n_ = 0; lift = 0.0
    lo, hi = np.array([p for p, _ in tops]).min(0) - FAR, np.array([p for p, _ in tops]).max(0) + FAR
    for i in np.nonzero((gw[:, 0] > lo[0]) & (gw[:, 0] < hi[0]) & (gw[:, 1] > lo[1]) & (gw[:, 1] < hi[1]))[0]:
        x, y, z = gw[i]; _c, j, r = TK.find((x, y, 0.0))
        if r > FAR: continue
        t, dw = tops[j]
        if z >= t[2] or dwater(x, y) < dw + .3: continue               # already over the rim, or on the river side of it
        target = t[2] - .08 - .1 * r; w = 1.0 if r < NEAR else 1.0 - (r - NEAR) / (FAR - NEAR); w = w * w * (3 - 2 * w)
        if 0 < target - z < 2.0: gw[i, 2] = z + (target - z) * w; lift = max(lift, gw[i, 2] - z); n_ += 1
    loc = gw @ mi[:3, :3].T + mi[:3, 3]; G.data.vertices.foreach_set('co', loc.ravel()); G.data.update()
    print(f'BANKSNOW {len(banks)} banks, {len(tops)} rim points, {n_} land vertices lifted, up to {lift:.2f} m', flush=True)
else: print('BANKSNOW nothing to do', bool(G), len(banks), len(water), flush=True)
