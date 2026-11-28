# Stage 5: a clearing on a line of sight - hides the trees standing between the 'summit' shot's camera and a target,
# to see what a cut through the wood would show (frame 900 and the house). Run after vista.py:
#   CLEAR_TO="x,y,z" [CLEAR_R=6] blw -b <blend> -P vista.py -P clearline.py -P light.py -- film summit
import bpy, os
from mathutils import Vector
sc = bpy.context.scene; C = Vector(sc['shots']['summit'][0]); T = Vector(tuple(map(float, os.environ['CLEAR_TO'].split(','))))
R = float(os.environ.get('CLEAR_R', 6.0)); d = T - C; gone = 0
for o in sc.objects:
    if o.type != 'MESH' or not o.name.startswith('tree') or o.hide_render: continue
    p = o.matrix_world.translation; t = max(0.0, min(1.0, (p - C).xy.dot(d.xy) / d.xy.length_squared))
    if not .05 < t < .97: continue
    off = ((C + d * t) - p).xy.length; top = p.z + o.dimensions.z
    if off < R + o.dimensions.x / 2 and top > (C + d * t).z - 2.0: o.hide_render = True; gone += 1
print(f'CLEARLINE hid {gone} trees on the line to {tuple(T)}', flush=True)
