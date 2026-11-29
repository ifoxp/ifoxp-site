# Stage 5: stills straight off the flight (out/blockout/route.npy, route_q.npy from blockout.py keys mode) added to a
# saved scene's shots as k<frame>, for light.py:  blw -b out/s5/stage5_falls.blend -P routeshots.py -P light.py -- film k340,k500
#   env ROUTE_FRAMES="340,500,..." (default: one per zone past the wood)
import bpy, os
import numpy as np
from mathutils import Quaternion
sc = bpy.context.scene; base = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'blockout')
route = np.load(os.path.join(base, 'route.npy')); rq = np.load(os.path.join(base, 'route_q.npy'))
if os.environ.get('FLIGHT_CAM'):                                    # the final flight (flightcam.py): the settle into В3 after the flash, and the flash itself
    fc_ = np.load(os.path.join(base, 'flight_cam.npz')); route, rq = fc_['pos'], fc_['quat']; EX = fc_['expo']; WH = fc_['white'] if 'white' in fc_ else None
else: EX = None
frames = [int(f) for f in os.environ.get('ROUTE_FRAMES', '280,329,380,452,477,507,573,613,675,723,757,780,816,845,870').split(',')]
s = sc['shots'].to_dict()
for f in frames: s[f'k{f}'] = (tuple(map(float, route[f])), tuple(map(float, rq[f])))
sc['shots'] = s
if EX is not None: sc.frame_set(0)                                  # the flight sees the portal fallen and the stones asleep, as frame 900 does
if EX is not None: sc['shot_expo'] = {f'k{f}': float(EX[f]) for f in frames}
if EX is not None and WH is not None: sc['shot_white'] = {f'k{f}': float(WH[f]) for f in frames}
print('ROUTESHOTS', len(route), 'frames;', [f'k{f}' for f in frames], flush=True)
