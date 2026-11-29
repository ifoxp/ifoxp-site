# The flight's final camera, per frame: the blockout route (out/blockout/route.npy, route_q.npy) up to the climb after
# the tunnel, then - hidden in a flash of the low sun as the camera tops the crest (the owner, 2026-11-29: the summit
# view moved to В3 and the route stays as it is) - a cut to a pose just short of В3 and a slow settle into it.
# Writes out/blockout/flight_cam.npz: pos (900, 3), quat (900, 4: w x y z), expo (900: stops added to the shot's).
#   python3 needs numpy -> run inside Blender:  blw -b -P flightcam.py
#   env: VISTA (В3, as vista.py), FLASH_UP / FLASH_CUT / FLASH_DOWN frames (842 / 858 / 874), FLASH_STOPS (3.5),
#   SETTLE_BACK metres (7), SETTLE_DOWN metres (2.5), SETTLE_YAW degrees (-4)
import os, math
import numpy as np
from mathutils import Quaternion, Vector
base = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'blockout')
pos = np.load(os.path.join(base, 'route.npy')).astype(float); quat = np.load(os.path.join(base, 'route_q.npy')).astype(float); n = len(pos)
x_, y_, z_, az, el = map(float, os.environ.get('VISTA', '-150.1,34.0,70,24,-9').split(','))
UP, CUT, DOWN = (int(os.environ.get(k, d)) for k, d in (('FLASH_UP', 842), ('FLASH_CUT', 858), ('FLASH_DOWN', 874)))
STOPS = float(os.environ.get('FLASH_STOPS', 3.5))
def look(az_, el_): return Quaternion((0, 0, 1), -math.radians(az_)) @ Quaternion((1, 0, 0), math.radians(90 + el_))
END = Vector((x_, y_, z_)); fwd = Vector((math.sin(math.radians(az)), math.cos(math.radians(az)), 0))
START = END - fwd * float(os.environ.get('SETTLE_BACK', 7)) - Vector((0, 0, float(os.environ.get('SETTLE_DOWN', 2.5))))   # a little behind and below: the settle rises and pushes in, as the climb did
yaw0 = float(os.environ.get('SETTLE_YAW', -4))
for f in range(CUT, n):
    t = (f - CUT) / max(1, n - 1 - CUT); e = 1 - (1 - t) ** 3                 # ease out: fast after the cut, still at the end
    p = START.lerp(END, e); q = look(az + yaw0 * (1 - e), el - 2 * (1 - e))
    pos[f] = tuple(p); quat[f] = tuple(q)
# --- straight stretches (the owner: in the wood the camera weaved with nothing to dodge): STRAIGHT="a-b,..." lays the
# positions of frames a..b on the line between them (speed kept), the turn after b left as it was; eased over 12 frames
for rule in filter(None, os.environ.get('STRAIGHT', '').split(',')):
    a, b = map(int, rule.split('-')); seg = pos[a:b + 1].copy(); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(seg[:, :2], axis=0), axis=1))]
    line = seg[0, :2] + (seg[-1, :2] - seg[0, :2]) * (L_ / max(L_[-1], 1e-6))[:, None]
    w = np.ones(len(seg)); e = min(12, len(seg) // 3); w[:e] = np.linspace(0, 1, e); w[-e:] = np.linspace(1, 0, e)
    pos[a:b + 1, :2] = seg[:, :2] * (1 - w[:, None]) + line * w[:, None]
    for f in range(a, b + 1):                                                  # the camera looks along the new line
        d = Vector((*(pos[min(f + 4, n - 1)][:2] - pos[max(f - 4, 0)][:2]), 0)).normalized(); q0 = Quaternion(quat[f]); fw0 = q0 @ Vector((0, 0, -1))
        tgt = Vector((d.x, d.y, fw0.z)).normalized(); q1 = tgt.to_track_quat('-Z', 'Y'); quat[f] = tuple(q0.slerp(q1, w[f - a]))
    print(f'FLIGHTCAM straight {a}-{b}', flush=True)
# --- height over the ground (needs a stage-5 scene loaded: blw -b <blend> -P flightcam.py): CLEAR="a-b:lo-hi,..." keeps the
# camera between lo and hi metres over the ground on frames a..b, eased in and out (the route ran 1-2 m under the
# reshaped wood, frames 135-225, and too high over the slope after the house)
import bpy
from mathutils.bvhtree import BVHTree
GR = [o for o in bpy.context.scene.objects if o.type == 'MESH' and (o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch')) and len(o.data.vertices) > 100000)]
if GR and os.environ.get('CLEAR'):
    dg = bpy.context.evaluated_depsgraph_get(); T = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in GR]
    def gz(x, y):
        best = None
        for t, mw, mi in T:
            h = t.ray_cast(mi @ Vector((x, y, 3000.0)), (mi.to_3x3() @ Vector((0, 0, -1))).normalized())
            if h[0] is not None: z = (mw @ h[0]).z; best = z if best is None else max(best, z)
        return best
    dz = np.zeros(n)
    for rule in os.environ['CLEAR'].split(','):
        fr, band = rule.split(':'); a, b = map(int, fr.split('-')); lo, hi = map(float, band.split('-'))
        for f in range(a, min(b, CUT) + 1):
            g = gz(pos[f][0], pos[f][1])
            if g is None: continue
            over = pos[f][2] - g
            if over < lo: dz[f] = lo - over
            elif over > hi: dz[f] = hi - over
    k_ = np.exp(-np.linspace(-2.5, 2.5, 25) ** 2); k_ /= k_.sum()                 # eased over ~a second
    lift = np.convolve(np.pad(dz, 12, mode='edge'), k_, 'valid')
    under = dz > 0; lift = np.where(under, np.maximum(lift, dz), lift)        # where it was under the ground the full lift holds
    pos[:CUT, 2] += lift[:CUT]
    print(f'FLIGHTCAM height kept: max lift {lift.max():.1f} m, max drop {lift.min():.1f} m', flush=True)
# --- the climb's roll eased: ROLL_KEEP of the bank stays over frames ROLL_FROM..CUT
RK, RF = float(os.environ.get('ROLL_KEEP', .12)), int(os.environ.get('ROLL_FROM', 795))
for f in range(RF, CUT):
    q = Quaternion(quat[f]); fwd = q @ Vector((0, 0, -1)); flat = fwd.to_track_quat('-Z', 'Y')
    w = min(1.0, (f - RF) / 15.0); quat[f] = tuple(q.slerp(flat, w * (1 - RK)))
expo = np.zeros(n)
for f in range(n):
    if UP <= f < CUT: expo[f] = STOPS * ((f - UP) / (CUT - UP)) ** 2          # the sun floods the lens as the crest drops away
    elif CUT <= f < DOWN: expo[f] = STOPS * (1 - (f - CUT) / (DOWN - CUT)) ** 2   # and clears off the settled view
white = np.zeros(n); W0, W1 = CUT - 8, CUT + 14                              # burnt to white over the cut: up over 8 frames, solid for 3, cleared by 14 after
for f in range(n):
    if W0 <= f < CUT - 1: white[f] = ((f - W0) / (CUT - 1 - W0)) ** 1.5
    elif CUT - 1 <= f <= CUT + 1: white[f] = 1.0
    elif CUT + 1 < f < W1: white[f] = (1 - (f - CUT - 1) / (W1 - CUT - 1)) ** 1.5
np.savez(os.path.join(base, 'flight_cam.npz'), pos=pos, quat=quat, expo=expo, white=white)
print(f'FLIGHTCAM {n} frames: route to {CUT - 1}, cut at {CUT} to {tuple(round(v, 1) for v in START)}, settle to {tuple(round(v, 1) for v in END)}; flash {UP}-{DOWN}, {STOPS} stops', flush=True)
