# The site's station cameras (out/site/site.json, written by stations.py) as light.py shots, so each station still gets
# the film's light and grade like frame 900:
#   blw -b out/s5/stage5_fill.blend -P ranges.py -P siteshots.py -P light.py -- film stones,tower,falls,portal,hut
# The names match light.py's station tuning (sun, exposure); the house is 'hut' (light.py's 'house' is the far vista).
import bpy, os, json
sc = bpy.context.scene
OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out')
site = json.load(open(os.path.join(OUT, 'site', 'site.json'), encoding='utf-8'))
NAME = {'house': 'hut'}
shots = sc['shots'].to_dict() if 'shots' in sc else {}
lens = {}
for s in site['stations']:
    if s['id'] == 'summit': continue
    n = NAME.get(s['id'], s['id']); shots[n] = (s['pos'], s['quat']); lens[n] = s['lens']
sc['shots'] = shots; sc['shot_lens'] = lens
print('SITESHOTS', {k: [round(v, 1) for v in shots[k][0]] for k in lens}, flush=True)
