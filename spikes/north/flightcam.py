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
