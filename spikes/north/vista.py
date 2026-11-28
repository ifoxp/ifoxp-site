# Stage 5: variants of frame 900 (the summit vista, the site's main-menu background) for the owner to pick from.
# Moves the saved scene's 'summit' shot (light.py treats that name as the vista): VISTA="az,el,dz,back"
#   az / el: where the camera looks (degrees; az from +y towards +x, el above the horizon), dz: metres up,
#   back: metres back along the look (or VISTA="x,y,z,az,el" outright); run with SUMMIT_PITCH=0 (el is the whole tilt) and SUMMIT_LENS for the lens.
#   VISTA=-13,-9,30,20 SUMMIT_PITCH=0 SUMMIT_LENS=18 RES=1920x1080 blw -b out/s5/stage5_zones.blend -P vista.py -P light.py -- film summit
import bpy, os, math
from mathutils import Vector, Quaternion
sc = bpy.context.scene; s = sc['shots'].to_dict(); p, q = s['summit']
v = list(map(float, os.environ['VISTA'].split(',')))
if len(v) == 5: x, y, z, az, el = v; p = Vector((x, y, z))                  # VISTA="x,y,z,az,el": the camera placed outright
else:
    az, el, dz, back = v; look = Vector((math.sin(math.radians(az)), math.cos(math.radians(az)), 0.0)); p = Vector(p) - look * back + Vector((0, 0, dz))
q = Quaternion((0, 0, 1), -math.radians(az)) @ Quaternion((1, 0, 0), math.radians(90 + el))
s['summit'] = (tuple(p), tuple(q)); sc['shots'] = s
sc.frame_set(int(os.environ.get('VISTA_FRAME', 0)))   # frame 900 sees the portal fallen and the stones asleep: they wake when the visitor scrolls to them
print('VISTA', tuple(round(v, 1) for v in p), 'az', az, 'el', el, flush=True)
