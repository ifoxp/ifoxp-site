# which object is at these pixels of a station frame: PIX='x,y;x,y' STATION=stones (or k570, or H.falls-summit.008 after hopshots.py)
import bpy, os, json
from mathutils import Vector, Quaternion
sc = bpy.context.scene; OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out')
K = os.environ['STATION']
if K.startswith('k'):
    import numpy as np; fc = np.load(os.path.join(OUT, 'blockout', 'flight_cam.npz')); f = int(K[1:])
    st = {'pos': list(fc['pos'][f]), 'quat': list(fc['quat'][f]), 'lens': float(os.environ.get('FL_LENS', sc.camera.data.lens * 36.0 / sc.camera.data.sensor_width))}; print('PROBE lens', st['lens'], flush=True)
elif K.startswith('H.'): st = {'pos': list(sc['shots'][K][0]), 'quat': list(sc['shots'][K][1]), 'lens': sc['shot_lens'][K]}   # a hop frame (after hopshots.py)
else: st = next(s for s in json.load(open(os.path.join(OUT, 'site', 'site.json')))['stations'] if s['id'] == os.environ['STATION'])
CAM = Vector(st['pos']); Q = Quaternion(st['quat']); TX = 18.0 / st['lens']; TY = TX * 1080 / 1920
F, R, U = Q @ Vector((0, 0, -1)), Q @ Vector((1, 0, 0)), Q @ Vector((0, 1, 0)); dg = bpy.context.evaluated_depsgraph_get()
for s in os.environ['PIX'].split(';'):
    px, py = map(float, s.split(','))
    d = (F + R * ((px / 1920 * 2 - 1) * TX) + U * ((1 - py / 1080 * 2) * TY)).normalized()
    o_ = CAM.copy()
    for _ in range(20):
        hit, loc, nrm, _, ob, _ = sc.ray_cast(dg, o_, d, distance=2000)
        if hit and os.environ.get('PIX_ALL') and not ob.hide_render: print('PROBE  passes', ob.name, 'at', round((loc - CAM).length, 1), flush=True)   # PIX_ALL=1: the volumes on the way too
        if not hit or not (ob.hide_render or any(t_ in ob.name for t_ in ('fog', 'haze', 'shafts', 'cloud', 'mist', 'spray'))): break
        o_ = loc + d * .01
    top = ob
    while top is not None and top.parent is not None: top = top.parent
    print('PROBE', s, ob.name if hit else None, 'top', top.name if top else None, 'dist', round((loc - CAM).length, 1) if hit else None, 'at', tuple(round(v, 1) for v in loc) if hit else None, 'nz', round(nrm.z, 2) if hit else None, 'data', ob.data.name if hit and ob.data else None, 'hidden', ob.hide_render if hit else None, flush=True)
