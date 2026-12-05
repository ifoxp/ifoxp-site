# What the interactive pieces are made of (for portalclip.py, runecrumble.py, altlit.py): the tree under each site.*
# piece (types, names, vertex counts, materials and whether they glow or pass light), the lights near it, the rune stones.
#   blw -b out/s5/stage5_dressed.blend -P sceneprobe.py
import bpy
sc = bpy.context.scene
def mats(o):
    out = []
    for s in getattr(o, 'material_slots', []):
        m = s.material
        if not m: continue
        kind = set()
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == 'EMISSION': kind.add('emit')
                if n.type == 'BSDF_PRINCIPLED':
                    if n.inputs['Emission Strength'].default_value > 0 or n.inputs['Emission Strength'].is_linked: kind.add('emit')
                    if n.inputs['Transmission Weight'].default_value > 0: kind.add('glass')
                if n.type in ('BSDF_GLASS', 'BSDF_TRANSPARENT'): kind.add('glass')
        out.append(m.name + ('[' + ','.join(sorted(kind)) + ']' if kind else ''))
    return out
for root in ('site.tower', 'site.house', 'site.portal', 'site.stones', 'site.falls'):
    r = sc.objects.get(root)
    if not r: print('PROBE no', root); continue
    kids = [r, *r.children_recursive]
    print(f'PROBE {root} at {tuple(round(x, 1) for x in r.matrix_world.translation)}: {len(kids)} objects', flush=True)
    for o in kids[:80]:
        anim = 'anim' if o.animation_data and o.animation_data.action else ''
        nv = len(o.data.vertices) if o.type == 'MESH' else ''
        print(f'PROBE   {o.name} {o.type} {nv} {anim} {mats(o)[:4]} {"" if o.type != "LIGHT" else (o.data.type, round(o.data.energy, 1))}', flush=True)
    lo = r.matrix_world.translation
    near = [o for o in sc.objects if o.type == 'LIGHT' and (o.matrix_world.translation - lo).length < 40 and o not in kids]
    for o in near: print(f'PROBE   near light {o.name} {o.data.type} {round(o.data.energy, 1)} at {tuple(round(x, 1) for x in o.matrix_world.translation)}', flush=True)
for o in sc.objects:
    if o.name.startswith('rune') and o.parent is None or o.name.startswith(('runeagents', 'runeplanning', 'runelep', 'runevolumes')) and o.type == 'MESH':
        print(f'PROBE rune {o.name} {o.type} parent={o.parent.name if o.parent else None} kids={[c.name for c in o.children][:5]} pass={o.pass_index}', flush=True)
for k in ('lantern', 'lamp', 'window', 'glass', 'chimney', 'door', 'smoke', 'fire', 'forge', 'brazier', 'plank'):
    hits = [o.name for o in sc.objects if k in o.name.lower()][:12]
    if hits: print(f'PROBE name~{k}: {hits}', flush=True)
print('PROBE done', flush=True)
