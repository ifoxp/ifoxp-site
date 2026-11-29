# Slims the filled stage-5 scene for the GPU (scenecost.py found it): every image loaded once (the scans' maps were
# loaded 5-6 times over, 64 MB a copy), the snow skirts of placed pieces (each one bent to its ground, so never
# instanced: 280k triangles under a snag) decimated to a few thousand, and the odd dressing mesh of a million
# triangles cut down. The stations' buildings, the ground, the water and the falls are left as they are.
#   blw -b out/s5/stage5_fill.blend -P slim.py      (SAVE5=1: saves out/s5/stage5_slim.blend)
import bpy, os, collections
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
by = collections.defaultdict(list)
for im in bpy.data.images:
    if im.source == 'FILE' and im.filepath: by[(bpy.path.abspath(im.filepath).lower(), im.colorspace_settings.name)].append(im)
dup = 0
for ims in by.values():
    keep = ims[0]
    for im in ims[1:]: im.user_remap(keep); bpy.data.images.remove(im); dup += 1
print(f'SLIM images: {dup} duplicate loads merged into {len(by)}', flush=True)
KEEP = ('site.tower', 'site.bridge', 'site.falls', 'site.tunnel', 'site.rapids', 'site.stones', 'site.portal', 'site.house')
def top(o):
    while o.parent is not None: o = o.parent
    return o.name
def tris(me): return sum(len(p.vertices) - 2 for p in me.polygons)
SKIRT = ('mound', 'drift', 'collar', 'skirt', 'pad', 'bank', 'sheet')
done = collections.Counter(); before = after = 0; users = collections.defaultdict(list)
for o in sc.objects:
    if o.type != 'MESH' or o.hide_render or top(o) in KEEP or o.get('kind') == 'ground' or o.name.startswith(('Grid', 'snowpatch', 'rapids', 'river', 'pool.')): continue
    users[o.data].append(o)
for me, objs in users.items():                                                   # a shared mesh is slimmed once and handed back to all its users (instancing kept)
    n = tris(me); skirt = any(k in objs[0].name for k in SKIRT); target = 6000 if skirt else 80000
    if n <= (20000 if skirt else 300000): continue
    o = objs[0]; o.data = me.copy()
    m = o.modifiers.new('slim', 'DECIMATE'); m.ratio = max(.005, target / n)
    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier='slim')
    for o2 in objs[1:]: o2.data = o.data
    before += n; after += tris(o.data); done['skirt' if skirt else 'heavy'] += 1
print(f'SLIM decimated {dict(done)}: {before / 1e6:.1f} M -> {after / 1e6:.2f} M triangles', flush=True)
if os.environ.get('SAVE5'):
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', 'stage5_slim.blend')
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('SLIM saved', f_, flush=True)
