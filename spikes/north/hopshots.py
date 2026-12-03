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
def path(a, b, n):                                                      # stations.py's hop(): the same frames
    (pa, qa, la), (pb, qb, lb) = ST[a], ST[b]; d = (pa - pb).length
    lift = d * .15 if 'summit' in (a, b) else min(25.0, d * .12)
    return [(pa.lerp(pb, ease(i / n)) + Vector((0, 0, lift * math.sin(math.pi * ease(i / n)))), qa.slerp(qb, ease(i / n)), la + (lb - la) * ease(i / n), i / n) for i in range(n + 1)]
want = [h for h in os.environ.get('HOPS', '').split(',') if h] or list(site['hops'])
step = int(os.environ.get('HOP_STEP', 1))
shots = sc['shots'].to_dict() if 'shots' in sc else {}; lens = sc['shot_lens'].to_dict() if 'shot_lens' in sc else {}
mix = json.loads(sc['hop_mix']) if 'hop_mix' in sc else {}
for h in want:
    a, b = h.split('>'); n = site['hops'][h] - 1; fr = path(a, b, n)
    for i, (p, q, l, t) in enumerate(fr):
        if i % step and i != n: continue
        k = f'H.{a}-{b}.{i:03d}'; shots[k] = (list(p), list(q)); lens[k] = l; mix[k] = [NAME.get(a, a), NAME.get(b, b), ease(t)]
sc['shots'] = shots; sc['shot_lens'] = lens; sc['hop_mix'] = json.dumps(mix)   # JSON: an ID property list takes no strings
print('HOPSHOTS', {h: site['hops'][h] for h in want}, 'frames, every', step, flush=True)
