# A light copy of the stage-5 scene for the site's structure tests (the owner: a scene without the wood so a test
# render opens and runs fast): only the ground, the ranges, the water and the stations' buildings stay; the woods,
# the fill, the dressing and the fog volumes are deleted (not hidden: hidden objects still load and sync). Saves
# out/s5/stage5_lite.blend.   blw -b out/s5/stage5_fill.blend -P lite.py
import bpy, os
sc = bpy.context.scene
KEEP = ('site.tower', 'site.bridge', 'site.stones', 'site.portal', 'site.falls', 'site.house', 'site.tunnel', 'site.rapids')
def top(o):
    while o.parent is not None: o = o.parent
    return o.name
gone = []
for o in list(sc.objects):
    if o.type in ('CAMERA', 'LIGHT'): continue
    ground = o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch'))
    vol = o.type == 'MESH' and o.data.materials and any(m and m.node_tree and any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].links for n in m.node_tree.nodes) for m in o.data.materials)
    if vol or not (ground or top(o) in KEEP): gone.append(o)
bpy.data.batch_remove(gone)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
print(f'LITE removed {len(gone)} objects, {len(sc.objects)} left', flush=True)
f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', 'stage5_lite.blend')
bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True, compress=False); print('LITE saved', f_, flush=True)
