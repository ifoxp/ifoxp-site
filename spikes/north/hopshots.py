# The site's hops (stations.py's paths: eased line + lift arc, view slerped, lens blended) as light.py shots, so a
# hop gets the stations' own light and grade - blended along the hop from one station's look to the next's (light.py
# reads sc['hop_mix'] = {shot: [from, to, t]}). Shots are named H.<from>-<to>.<frame>.
#   blw -b out/s5/stage5_dressed.blend -P ranges.py -P hopshots.py -P light.py -- film H.stones-tower.*
#   env HOPS=stones>tower,tower>stones (default: all of site.json's hops), HOP_STEP=1 (every Nth frame: drafts)
import bpy, os, json, math
from mathutils import Vector, Quaternion
sc = bpy.context.scene
OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out')
site = json.load(open(os.path.join(OUT, 'site', 'site.json'), encoding='utf-8'))
NAME = {'house': 'hut'}                                                 # light.py's station tuning names
ST = {s['id']: (Vector(s['pos']), Quaternion(s['quat']), s['lens']) for s in site['stations']}
def ease(t): return t * t * (3 - 2 * t)
import numpy as np
SOFT = ('fog', 'haze', 'mist', 'cloud', 'spray', 'shaft', 'bank', 'sfill.', 'sky', 'range', 'ridge', 'peak', 'Grid', 'snowpatch')
BOX, NAMES = [], []                                                     # what a hop must not fly through: every solid piece's world box
for o in sc.objects:
    if o.type not in ('MESH', 'CURVE') or o.hide_render or o.name.startswith(SOFT) or any(t in o.name for t in SOFT[:7]): continue
    c = np.array([tuple(o.matrix_world @ Vector(v)) for v in o.bound_box]); lo, hi = c.min(0), c.max(0)
    if (hi - lo).max() < 60.0 and hi[2] - lo[2] > 1.2: BOX.append((lo, hi)); NAMES.append(o.name)   # the land, ranges, instance clouds are bigger; grass lower
BOX = (np.array([b_[0] for b_ in BOX]), np.array([b_[1] for b_ in BOX])) if BOX else None
M = 1.5                                                                 # clearance round the lens
def need(p):
    """How far the camera at p must rise to clear the boxes it is in (0 when clear)."""
    if BOX is None: return 0.0
    lo, hi = BOX; x = np.array(tuple(p)); inn = np.all((lo - M <= x) & (x <= hi + M), 1)
    if not inn.any(): return 0.0
    k = np.flatnonzero(inn)[np.argmax(hi[inn, 2])]; WHY[NAMES[k]] = WHY.get(NAMES[k], 0) + 1
    return float(hi[k, 2] + M - x[2])
WHY = {}
def path(a, b, n):                                                      # stations.py's hop() (eased line + lift arc), the arc raised over what the
    (pa, qa, la), (pb, qb, lb) = ST[a], ST[b]; d = (pa - pb).length     # camera would fly through (falls>portal went through a fir, portal>house
    base = d * .15 if 'summit' in (a, b) else min(25.0, d * .12)        # skimmed the ruin and a roof); by a station the arc rises steeper, a crane
    side = Vector((pa.y - pb.y, pb.x - pa.x, 0)).normalized() * (1 if a < b else -1)   # up (house>summit: the pine by the hut's lens); or it bends
    best = None                                                         # round, sideways (portal>house went 110 m over the tower: sky, then the hut
    for w in (0.0, 30.0, -30.0, 60.0, -60.0, 90.0, -90.0):              # popped in at the end); the cheapest clear one wins: height + .7 x the bend
        for e in (1.0, .7, .5, .35):                                    # (the same side both ways: a < b sets the sign)
            arc = lambda t, e=e: math.sin(math.pi * ease(t)) ** e
            pt = lambda t, L, arc=arc, w=w: pa.lerp(pb, ease(t)) + side * (w * math.sin(math.pi * ease(t))) + Vector((0, 0, L * arc(t)))
            lift, hit = base, None
            for _ in range(8):
                worst, hit = 0.0, None
                for j in range(1, n * 4):                               # every quarter frame
                    t = j / (n * 4); s_ = arc(t); h = need(pt(t, lift))
                    if h <= 0: continue
                    if s_ < .05: hit = hit or t; continue               # at a station's own lens: no arc helps
                    worst = max(worst, h / s_)
                if worst <= 0: break
                lift += worst
            cost = lift + .7 * abs(w)
            if best is None or (worst <= 0, -cost) > (best[0] <= 0, -best[1]): best = (worst, cost, lift, e, w, hit)
        if best[0] <= 0 and best[1] <= base * 1.2: break                # clear and near the plain arc: no need to look further
    worst, _, lift, e, w, hit = best
    arc = lambda t: math.sin(math.pi * ease(t)) ** e
    pt = lambda t, L: pa.lerp(pb, ease(t)) + side * (w * math.sin(math.pi * ease(t))) + Vector((0, 0, L * arc(t)))
    if hit: print(f'HOPSHOTS {a}>{b}: at a station the lens passes through something (t={hit:.2f})', flush=True)
    print(f'HOPSHOTS {a}>{b}: lift {lift:.1f} m, arc power {e}, bend {w:+.0f} m', 'CLEAR' if worst <= 0 else 'NOT CLEAR', sorted(WHY.items(), key=lambda kv: -kv[1])[:6], flush=True); WHY.clear()
    tilt = lambda t: -math.atan((lift - base) * arc(t) / 120.0)          # the arc's extra height looks down at the land (portal>house over the tower,
    return [(pt(i / n, lift), qa.slerp(qb, ease(i / n)) @ Quaternion((1, 0, 0), tilt(i / n)), la + (lb - la) * ease(i / n), i / n, lift * arc(i / n)) for i in range(n + 1)]   # 110 m up: six frames of sky)
want = [h for h in os.environ.get('HOPS', '').split(',') if h] or list(site['hops'])
step = int(os.environ.get('HOP_STEP', 1))
shots = sc['shots'].to_dict() if 'shots' in sc else {}; lens = sc['shot_lens'].to_dict() if 'shot_lens' in sc else {}
mix = json.loads(sc['hop_mix']) if 'hop_mix' in sc else {}
for h in want:
    a, b = h.split('>'); n = site['hops'][h] - 1; fr = path(a, b, n)
    for i, (p, q, l, t, up) in enumerate(fr):
        if i % step and i != n: continue
        k = f'H.{a}-{b}.{i:03d}'; shots[k] = (list(p), list(q)); lens[k] = l; mix[k] = [NAME.get(a, a), NAME.get(b, b), ease(t), up]
sc['shots'] = shots; sc['shot_lens'] = lens; sc['hop_mix'] = json.dumps(mix)   # JSON: an ID property list takes no strings
print('HOPSHOTS', {h: site['hops'][h] for h in want}, 'frames, every', step, flush=True)
