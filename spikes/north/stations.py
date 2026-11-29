# The site's structure in the world (the owner, 2026-11-29): one camera per station, set close to its neighbours so a
# hop takes 0.5-1 s, each looking at its own place; the summit (frame 900, В3) is the hub with a minimap - every place's
# marker at its true screen position. Writes out/blockout/site.json:
#   stations: [{id, title, pos, quat, lens, target}], hops: {"a>b": frames}, minimap: {id: [x, y] in 0..1 of the frame}
# and renders the hops (neighbours both ways, every station's rise to / dive from the summit) as still frames for a
# quick test (PREVIEW=1: Eevee, main structures only, no wood, fill or fog) into out/site/<hop>/####.png.
#   blw -b out/s5/stage5_slim.blend -P ranges.py -P stations.py            (PREVIEW=1 RES=960x540 to render)
import bpy, os, json, math
import numpy as np
from mathutils import Vector, Quaternion
from bpy_extras.object_utils import world_to_camera_view

sc = bpy.context.scene; OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out')
FPS = 30; HOP = int(os.environ.get('HOP_FRAMES', 24)); HUB = int(os.environ.get('HUB_FRAMES', 18))
def look(p, t): return (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y')
def centre(name):
    o = sc.objects.get(name)
    ms = [c for c in o.children_recursive if c.type == 'MESH' and not c.hide_render] or [o]
    pts = [c.matrix_world @ Vector(b) for c in ms for b in c.bound_box]; lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return (lo + hi) / 2, hi.z
# --- the places (their centres from the scene) and the stations' cameras, in scroll order
SUMMIT = Vector((-150.1, 34.0, 70.0)); SQ = Quaternion((0, 0, 1), -math.radians(24)) @ Quaternion((1, 0, 0), math.radians(81))
P = {k: centre(f'site.{k}') for k in ('stones', 'tower', 'portal', 'falls', 'house', 'bridge')}
SUBJECT_X = float(os.environ.get('SUBJECT_X', .66))                         # the owner: the place on the right, the text on the left
def cam_for(target, az, dist, up, lens, aim_up=0.0):
    """A camera `dist` metres from the target, at azimuth `az` (degrees from +y to +x, where the camera stands seen from
    the target), `up` metres over the target's centre, looking so the target sits at SUBJECT_X of the frame's width
    (aimed `aim_up` over its centre)."""
    t = Vector(target); a = math.radians(az); p = t + Vector((math.sin(a) * dist, math.cos(a) * dist, up))
    q = look(p, t + Vector((0, 0, aim_up)))
    yaw = math.atan((SUBJECT_X * 2 - 1) * 18.0 / lens)                            # turn left by the angle the target must stand right of centre
    return p, Quaternion((0, 0, 1), yaw) @ q, lens
LAYOUT = json.loads(os.environ['SITE_LAYOUT']) if os.environ.get('SITE_LAYOUT') else {
    'stones': (210, 26, 9, 32, 1.5), 'tower': (215, 60, 14, 30, 6.0), 'portal': (230, 34, 10, 35, 2.0),
    'falls': (210, 120, 18, 30, 6.0), 'house': (150, 70, 22, 40, 2.0)}
TITLES = {'summit': 'Вершина', 'stones': 'Проєкти Kness', 'tower': 'Системи', 'falls': 'Ігри й творчість', 'portal': 'Портал', 'house': 'Резюме й контакти'}
ORDER = ['summit', 'stones', 'tower', 'falls', 'portal', 'house']
ST = {'summit': (SUMMIT, SQ, 20.0, SUMMIT + SQ @ Vector((0, 0, -300)))}
for k, (az, dist, up, lens, aim) in LAYOUT.items():
    c_, top = P[k]; p, q, l = cam_for(c_, az, dist, up, lens, aim); ST[k] = (p, q, l, c_)
# --- the hops: a smooth line between two cameras (an S-curve in time: ease in, ease out), the view turned on the way;
# the hub's rise/dive arcs up over the land
def ease(t): return t * t * (3 - 2 * t)
def hop(a, b, n, lift=0.0):
    pa, qa, la, _ = ST[a]; pb, qb, lb, _ = ST[b]; fr = []
    for i in range(n + 1):
        t = ease(i / n); p = pa.lerp(pb, t) + Vector((0, 0, lift * math.sin(math.pi * t))); q = qa.slerp(qb, t); fr.append((p, q, la + (lb - la) * t))
    return fr
HOPS = {}
for a, b in zip(ORDER[:-1], ORDER[1:]):
    d = (ST[a][0] - ST[b][0]).length; n = int(np.clip(d / 6.0, 15, 30))          # ~180 m/s top, 0.5-1 s
    HOPS[f'{a}>{b}'] = hop(a, b, n, lift=min(25.0, d * .12)); HOPS[f'{b}>{a}'] = hop(b, a, n, lift=min(25.0, d * .12))
for k in ORDER[1:]:
    d = (ST[k][0] - SUMMIT).length; n = int(np.clip(d / 9.0, 15, 30))
    HOPS[f'{k}>summit'] = hop(k, 'summit', n, lift=d * .15); HOPS[f'summit>{k}'] = hop('summit', k, n, lift=d * .15)
# --- the minimap: where each place stands in frame 900
cam = sc.camera or bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
if not cam.users_collection: sc.collection.objects.link(cam)
sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cam.location = SUMMIT; cam.rotation_quaternion = SQ; cam.data.lens = 20.0; cam.data.sensor_width = 36.0; cam.data.sensor_fit = 'HORIZONTAL'
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; bpy.context.view_layer.update()
MM = {}
for k in ORDER[1:]:
    v = world_to_camera_view(sc, cam, P[k][0]); MM[k] = [round(v.x, 4), round(1 - v.y, 4)]
site = {'fps': FPS, 'order': ORDER, 'titles': TITLES,
        'stations': [{'id': k, 'title': TITLES[k], 'pos': list(map(float, ST[k][0])), 'quat': list(map(float, ST[k][1])), 'lens': ST[k][2]} for k in ORDER],
        'hops': {h: len(f) for h, f in HOPS.items()}, 'minimap': MM}
os.makedirs(os.path.join(OUT, 'site'), exist_ok=True)
json.dump(site, open(os.path.join(OUT, 'site', 'site.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for a, b in zip(ORDER[:-1], ORDER[1:]): print(f'SITE hop {a}>{b}: {(ST[a][0] - ST[b][0]).length:.0f} m in {len(HOPS[a + ">" + b]) - 1} frames', flush=True)
print('SITE minimap', MM, flush=True)
# --- the quick test render
if os.environ.get('PREVIEW'):
    keep = ('site.tower', 'site.bridge', 'site.stones', 'site.portal', 'site.falls', 'site.house', 'site.tunnel', 'site.rapids')
    def top(o):
        while o.parent is not None: o = o.parent
        return o.name
    for o in sc.objects:
        if o.type in ('LIGHT', 'CAMERA'): continue
        ground = o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch'))
        vol = o.type == 'MESH' and o.data.materials and any(m and m.node_tree and any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].links for n in m.node_tree.nodes) for m in o.data.materials)
        if vol or not (ground or top(o) in keep): o.hide_render = True
    sc.render.engine = os.environ.get('PREVIEW_ENGINE', 'BLENDER_EEVEE')
    if os.environ.get('RES'): sc.render.resolution_x, sc.render.resolution_y = map(int, os.environ['RES'].split('x'))
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 85
    try: sc.eevee.taa_render_samples = int(os.environ.get('PREVIEW_SAMPLES', 8))
    except Exception: pass
    sc.frame_set(0)                                                              # the portal and the stones asleep
    for k in ORDER:                                                              # each station's still
        p, q, l, _ = ST[k]; cam.location, cam.rotation_quaternion, cam.data.lens = p, q, l
        sc.render.filepath = os.path.join(OUT, 'site', 'stations', f'{k}.jpg'); bpy.ops.render.render(write_still=True)
    for name, frs in HOPS.items():
        for i, (p, q, l) in enumerate(frs):
            cam.location, cam.rotation_quaternion, cam.data.lens = p, q, l
            sc.render.filepath = os.path.join(OUT, 'site', name.replace('>', '-'), f'{i:04d}.jpg'); bpy.ops.render.render(write_still=True)
        print('SITE rendered', name, len(frs), flush=True)
