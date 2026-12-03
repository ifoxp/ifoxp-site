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
    near = [c for c in ms if (c.matrix_world.translation.xy - o.matrix_world.translation.xy).length < 40] or ms   # the root stands at the place; a stray child far off (the house's) skewed the box
    pts = [c.matrix_world @ Vector(b) for c in near for b in c.bound_box]; lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return Vector((o.matrix_world.translation.x, o.matrix_world.translation.y, (lo.z + hi.z) / 2)), hi.z
# --- the places (their centres from the scene) and the stations' cameras, in scroll order
SUMMIT = Vector((-150.1, 34.0, 70.0)); SQ = Quaternion((0, 0, 1), -math.radians(24)) @ Quaternion((1, 0, 0), math.radians(81))
P = {k: centre(f'site.{k}') for k in ('stones', 'tower', 'portal', 'falls', 'house', 'bridge')}
SUBJECT_X = float(os.environ.get('SUBJECT_X', .66))                         # the owner: the place on the right, the text on the left
def ground_z(x, y):                                                           # the land's (or water's) height under a point: cast down, skip
    dg = bpy.context.evaluated_depsgraph_get(); o_ = Vector((x, y, 2000.0))    # what isn't ground (the full world's fog and cloud boxes put the cameras in the sky)
    for _ in range(40):
        hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, o_, Vector((0, 0, -1)))
        if not hit: return None
        if ob.get('kind') == 'ground' or ob.name.startswith(('Grid', 'snowpatch')) or 'water' in ob.name.lower() or 'rapids' in ob.name.lower() or 'pool' in ob.name.lower(): return loc.z
        o_ = loc - Vector((0, 0, 0.01))
    return None
def cam_for(target, az, dist, up, lens, aim_up=0.0, sx=None, gh=None, z=None):
    """A camera `dist` metres from the target, at azimuth `az` (degrees from +y to +x, where the camera stands seen from
    the target), `up` metres over the target's centre, looking so the target sits at SUBJECT_X of the frame's width
    (aimed `aim_up` over its centre); `gh` puts it that high over the ground instead of `up` over the target."""
    t = Vector(target); a = math.radians(az); p = t + Vector((math.sin(a) * dist, math.cos(a) * dist, up))
    if z is not None: p.z = z
    elif gh is not None and (g := ground_z(p.x, p.y)) is not None: p.z = g + gh              # gh: the camera `gh` metres over the land under it (the owner: a LOW camera, looking up)
    q = look(p, t + Vector((0, 0, aim_up)))
    yaw = math.atan(((SUBJECT_X if sx is None else sx) * 2 - 1) * 18.0 / lens)                            # turn left by the angle the target must stand right of centre
    return p, Quaternion((0, 0, 1), yaw) @ q, lens
LAYOUT = json.loads(os.environ['SITE_LAYOUT']) if os.environ.get('SITE_LAYOUT') else {   # az, dist, up, lens, aim_up, subject x (preview 1: stones sat central, the tower cut at the edge, the portal and the house too far)
    'stones': (210, 30, 8, 32, 1.5, .64), 'tower': (215, 78, 18, 30, 8.0, .6), 'portal': (230, 19, 0, 28, 1.6, .64),
    'falls': (210, 80, 0, 30, -1.0, .66), 'house': (150, 14, 0, 24, -1.0, .66)}
# Absolute camera heights (the owner, 2026-11-30: falls 80 m off, 4 m over its pool; portal 19 m off, 0.6 m over the snow;
# house 14 m off, eyes 3 m over the snow on its knoll - low, as if a person stood there) and the aims' base heights as
# approved: a place's centre comes from its bounding box, which differs between the lite and the full scene
ZFIX = {'falls': 3.8, 'portal': 6.1, 'house': 35.0}
CENTRE_Z = {'falls': 22.53, 'house': 39.35}
TITLES = {'summit': 'Вершина', 'stones': 'Проєкти Kness', 'tower': 'Системи', 'falls': 'Ігри й творчість', 'portal': 'Портал', 'house': 'Резюме й контакти'}
ORDER = ['summit', 'stones', 'tower', 'falls', 'portal', 'house']
ST = {'summit': (SUMMIT, SQ, 20.0, SUMMIT + SQ @ Vector((0, 0, -300)))}
for k, v_ in LAYOUT.items():
    az, dist, up, lens, aim = v_[:5]; c_, top = P[k]; c_ = Vector((c_.x, c_.y, CENTRE_Z.get(k, c_.z))); p, q, l = cam_for(c_, az, dist, up, lens, aim, v_[5] if len(v_) > 5 else None, v_[6] if len(v_) > 6 else None, ZFIX.get(k)); ST[k] = (p, q, l, c_)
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
    d = (ST[a][0] - ST[b][0]).length; n = int(np.clip(d / 5.0, 24, 48))          # 0.8-1.6 s at 30 fps (at 0.5-1 s, 230 m/s: frame to frame a cut)
    HOPS[f'{a}>{b}'] = hop(a, b, n, lift=min(25.0, d * .12)); HOPS[f'{b}>{a}'] = hop(b, a, n, lift=min(25.0, d * .12))
for k in ORDER[1:]:
    d = (ST[k][0] - SUMMIT).length; n = int(np.clip(d / 5.0, 24, 48))
    HOPS[f'{k}>summit'] = hop(k, 'summit', n, lift=d * .15); HOPS[f'summit>{k}'] = hop('summit', k, n, lift=d * .15)
# --- the minimap: where each place stands in frame 900
cam = sc.camera or bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
if not cam.users_collection: sc.collection.objects.link(cam)
sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cam.location = SUMMIT; cam.rotation_quaternion = SQ; cam.data.lens = 20.0; cam.data.sensor_width = 36.0; cam.data.sensor_fit = 'HORIZONTAL'
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; bpy.context.view_layer.update()
MM = {}
for k in ORDER[1:]:
    v = world_to_camera_view(sc, cam, P[k][0]); MM[k] = [round(v.x, 4), round(1 - v.y, 4)]
SPOTS = {}                                                                     # where each place stands in its own station's frame
for k in ORDER[1:]:
    p, q, l, c_ = ST[k]; cam.location, cam.rotation_quaternion, cam.data.lens = p, q, l; bpy.context.view_layer.update()
    v = world_to_camera_view(sc, cam, P[k][0] + Vector((0, 0, 1.0))); SPOTS[k] = [round(v.x, 4), round(1 - v.y, 4)]
cam.location, cam.rotation_quaternion, cam.data.lens = SUMMIT, SQ, 20.0; bpy.context.view_layer.update()
site = {'fps': FPS, 'order': ORDER, 'titles': TITLES, 'spots': SPOTS,
        'stations': [{'id': k, 'title': TITLES[k], 'pos': list(map(float, ST[k][0])), 'quat': list(map(float, ST[k][1])), 'lens': ST[k][2]} for k in ORDER],
        'hops': {h: len(f) for h, f in HOPS.items()}, 'minimap': MM}
os.makedirs(os.path.join(OUT, 'site'), exist_ok=True)
json.dump(site, open(os.path.join(OUT, 'site', 'site.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for a, b in zip(ORDER[:-1], ORDER[1:]): print(f'SITE hop {a}>{b}: {(ST[a][0] - ST[b][0]).length:.0f} m in {len(HOPS[a + ">" + b]) - 1} frames', flush=True)
print('SITE centres', {k: [round(v, 2) for v in P[k][0]] for k in P}, flush=True); print('SITE minimap', MM, flush=True); print('SITE spots', SPOTS, flush=True)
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
        if (vol or not (ground or top(o) in keep)) and not os.environ.get('PREVIEW_FULL'): o.hide_render = True   # PREVIEW_FULL=1: the whole dressed world (the stations' baseline before dressing)
    sc.render.engine = os.environ.get('PREVIEW_ENGINE', 'CYCLES')                 # Eevee re-synced the 8000-object scene for every frame: ~55 s a frame
    if sc.render.engine == 'CYCLES':
        import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lib; lib.use_gpu(sc)
        sc.render.use_persistent_data = True; sc.cycles.samples = int(os.environ.get('PREVIEW_SAMPLES', 8)); sc.cycles.use_denoising = True
        sc.cycles.use_adaptive_sampling = True; sc.cycles.max_bounces = 4; sc.render.use_motion_blur = False
        if os.environ.get('PREVIEW_FULL'):                                          # the full world sits at the 12 GB edge: runs died 'out of GPU memory'
            sc.render.use_simplify = True; sc.cycles.texture_limit_render = '2048'  # = light.py PERF tex2k + cull: textures at most 2k, small scatter
            sc.cycles.use_camera_cull = True; sc.cycles.camera_cull_margin = .15; sc.cycles.use_distance_cull = True; sc.cycles.distance_cull_margin = 40.0   # out of view not built
            for o_ in sc.objects:
                if o_.type in ('MESH', 'CURVE') and not o_.hide_render and max(o_.dimensions) < 6.0 and not top(o_).startswith('site.'): o_.cycles.use_camera_cull = o_.cycles.use_distance_cull = True
    if os.environ.get('RES'): sc.render.resolution_x, sc.render.resolution_y = map(int, os.environ['RES'].split('x'))
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 85
    try: sc.eevee.taa_render_samples = int(os.environ.get('PREVIEW_SAMPLES', 8))
    except Exception: pass
    sc.frame_set(0)                                                              # the portal and the stones asleep
    if os.environ.get('CAM_TRY'):                                                # camera options for the owner: {name: [station, az, dist, up, lens, aim_up, sx]} -> out/site/try/<name>.jpg, nothing else
        for name, (k, *lay) in json.loads(os.environ['CAM_TRY']).items():
            p, q, l = cam_for(P[k][0], *lay); cam.location, cam.rotation_quaternion, cam.data.lens = p, q, l
            sc.frame_set(int(os.environ.get('PORTAL_AWAKE', 150)) if k == 'portal' else 0)
            sc.render.filepath = os.path.join(OUT, 'site', 'try', f'{name}.jpg'); bpy.ops.render.render(write_still=True)
            print('SITE try', name, k, lay, [round(v, 1) for v in p], flush=True)
        raise SystemExit
    for k in ORDER:                                                              # each station's still
        p, q, l, _ = ST[k]; cam.location, cam.rotation_quaternion, cam.data.lens = p, q, l
        sc.frame_set(int(os.environ.get('PORTAL_AWAKE', 150)) if k == 'portal' else 0)   # at its station the portal stands built (it assembles as the visitor arrives)
        sc.render.filepath = os.path.join(OUT, 'site', 'stations', f'{k}.jpg'); bpy.ops.render.render(write_still=True)
    sc.frame_set(0)
    if os.environ.get('STILLS_ONLY'): HOPS_R = {}
    else: HOPS_R = HOPS
    for name, frs in HOPS_R.items():
        for i, (p, q, l) in enumerate(frs):
            cam.location, cam.rotation_quaternion, cam.data.lens = p, q, l
            sc.render.filepath = os.path.join(OUT, 'site', name.replace('>', '-'), f'{i:04d}.jpg'); bpy.ops.render.render(write_still=True)
        print('SITE rendered', name, len(frs), flush=True)
