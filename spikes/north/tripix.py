# The black "triangle" right of the falls in the summit still (~1541-1553 x 349-359 of 1920x1080): what the rays there meet.
#   blw -b stage5_dressed.blend -P tripix.py
import bpy, json, os
from mathutils import Vector, Quaternion
sc = bpy.context.scene
s0 = next(s for s in json.load(open(os.path.join(os.environ.get('FF_ROOT', '.'), 'out/site/site.json'), encoding='utf-8'))['stations'] if s['id'] == 'summit')
P, Q, L = Vector(s0['pos']), Quaternion(s0['quat']), s0['lens']; fx = 18.0 / L; fy = fx * 9 / 16
DG = bpy.context.evaluated_depsgraph_get(); hits = {}
for px in range(1530, 1566, 1):
    for py in range(338, 370, 1):
        r = (Q @ Vector(((px / 1920 * 2 - 1) * fx, (1 - py / 1080 * 2) * fy, -1.0))).normalized()
        ok, loc, nr, idx, ob, mw = sc.ray_cast(DG, P, r, distance=3000)
        if not ok: continue
        nm = ob.original.name if hasattr(ob, 'original') else ob.name; d = (loc - P).length
        if d > 160: continue
        k = (nm, tuple(round(x) for x in mw.translation))
        h = hits.setdefault(k, [0, d, d, loc.copy(), ob.original.type if hasattr(ob, 'original') else ob.type])
        h[0] += 1; h[1] = min(h[1], d); h[2] = max(h[2], d)
for (nm, t), (n, a, b, loc, ty) in sorted(hits.items(), key=lambda kv: -kv[1][0])[:20]:
    print(f'TRIPIX {nm} {ty} inst_at {t} rays {n} dist {a:.0f}-{b:.0f} hit {tuple(round(x, 1) for x in loc)}', flush=True)
print('TRIPIX done', flush=True)
