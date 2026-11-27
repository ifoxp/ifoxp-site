# Stage 5: re-aim station shots in a saved scene (out/s5/stage5_*.blend) without placing the buildings again:
#   blw -b out/s5/stage5_bridge.blend -P reshot.py -P light.py -- film gorge
import bpy
from mathutils import Vector
RX_, TY = -42.1, 167.4
def shot(p, t): return (tuple(p), tuple((Vector(t) - Vector(p)).to_track_quat('-Z', 'Y')))
sc = bpy.context.scene; s = sc['shots'].to_dict()
s['gorge'] = shot((RX_ + 2, TY - 62, 46), (RX_ + 10, TY, 6))        # high over the river downstream: down into the gorge, the bridge and the tower
s['wide'] = shot((RX_ - 20, TY - 150, 70), (RX_ + 25, TY, 6))        # the whole crossing: gorge, bridge, tower and hall, from far downstream and high
s['west'] = shot((RX_ + 45, TY - 40, 42), (RX_ - 55, TY, 14))        # the bridge's west end and the road up the bank, from over the tower's side
s['side'] = shot((RX_ - 130, TY - 40, 65), (RX_ + 25, TY + 5, 6))        # across the gorge from the high west bank
sc['shots'] = s; print('RESHOT', list(s), flush=True)
