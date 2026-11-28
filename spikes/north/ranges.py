# The far ranges (blockout's DEM + ridged peaks, Grid.002 round (0, 250)) pulled in and lowered - the owner (frame 900):
# bring the mountains closer and lower, so the sky shows over them and they close the empty plain behind the woods.
# Every vertex past R0 moves in radially (r' = R0 + (r - R0) * PULL) and drops (z * LOW). Run on a saved stage-5 scene:
#   RANGE_PULL=.55 RANGE_LOW=.7 blw -b out/s5/stage5_fill.blend -P ranges.py [-P vista.py ...]
import bpy, os
import numpy as np
o = bpy.context.scene.objects.get('Grid.002')
if o and not o.get('pulled'):
    PULL, LOW, R0 = float(os.environ.get('RANGE_PULL', .55)), float(os.environ.get('RANGE_LOW', .7)), float(os.environ.get('RANGE_R0', 1400))
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    x, y = co[:, 0], co[:, 1] - 250; r = np.hypot(x, y); k = np.where(r > R0, (R0 + (r - R0) * PULL) / np.maximum(r, 1e-6), 1.0)
    co[:, 0] = x * k; co[:, 1] = y * k + 250; co[:, 2] = np.where(r > R0, co[:, 2] * LOW, co[:, 2])
    me.vertices.foreach_set('co', co.ravel()); me.update(); o['pulled'] = 1
    print(f'RANGES pulled in x{PULL} past {R0:.0f} m, lowered x{LOW}', flush=True)
