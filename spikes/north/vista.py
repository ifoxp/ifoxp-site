# Stage 5: variants of frame 900 (the summit vista, the site's main-menu background) for the owner to pick from.
# Moves the saved scene's 'summit' shot (light.py treats that name as the vista): VISTA="az,el,dz,back"
#   az / el: where the camera looks (degrees; az from +y towards +x, el above the horizon), dz: metres up,
#   back: metres back along the look; run with SUMMIT_PITCH=0 (el is the whole tilt) and SUMMIT_LENS for the lens.
#   VISTA=-13,-9,30,20 SUMMIT_PITCH=0 SUMMIT_LENS=18 RES=1920x1080 blw -b out/s5/stage5_zones.blend -P vista.py -P light.py -- film summit
import bpy, os, math
from mathutils import Vector, Quaternion
sc = bpy.context.scene; s = sc['shots'].to_dict(); p, q = s['summit']
az, el, dz, back = map(float, os.environ['VISTA'].split(','))
look = Vector((math.sin(math.radians(az)), math.cos(math.radians(az)), 0.0))
p = Vector(p) - look * back + Vector((0, 0, dz))
q = Quaternion((0, 0, 1), -math.radians(az)) @ Quaternion((1, 0, 0), math.radians(90 + el))
s['summit'] = (tuple(p), tuple(q)); sc['shots'] = s
print('VISTA', tuple(round(v, 1) for v in p), 'az', az, 'el', el, flush=True)
