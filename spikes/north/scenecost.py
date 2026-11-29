# What the stage-5 scene costs the GPU: triangles per object after modifiers (each mesh counted once - Cycles
# instances linked duplicates - and separately per instance), the heaviest unique meshes, totals by site / kind,
# geometry-node instancers, volumes, images and their memory. Read-only.
#   blw -b out/s5/stage5_fill.blend -P scenecost.py
import bpy, collections
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
def group(o):
    p = o
    while p.parent is not None: p = p.parent
    return p.name if p.name.startswith('site.') else (o.name.split('.')[0])
seen = {}; per_obj = []; by_group = collections.Counter(); inst_group = collections.Counter(); gn = []; vols = []
for o in sc.objects:
    if o.hide_render or o.type not in ('MESH', 'CURVE', 'CURVES', 'VOLUME', 'POINTCLOUD'): continue
    oe = o.evaluated_get(dg)
    if o.type == 'VOLUME' or (o.type == 'MESH' and any(m and m.node_tree and any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].links for n in m.node_tree.nodes) for m in o.data.materials)):
        vols.append((o.name, tuple(round(v) for v in o.dimensions)))
    if any(m.type == 'NODES' for m in getattr(o, 'modifiers', [])): gn.append(o.name)
    try: me = oe.to_mesh()
    except Exception: continue
    if me is None: continue
    me.calc_loop_triangles(); tri = len(me.loop_triangles); oe.to_mesh_clear()
    key = o.data.name if (o.type == 'MESH' and not o.modifiers) else f'{o.name}#own'     # modifiers make each object its own geometry
    if key not in seen: seen[key] = (tri, o.name); by_group[group(o)] += tri
    inst_group[group(o)] += tri; per_obj.append((tri, o.name, key))
uniq = sum(t for t, _ in seen.values()); inst = sum(t for t, _, _ in per_obj)
print(f'COST objects {len(per_obj)}, unique geometries {len(seen)}: {uniq / 1e6:.1f} M triangles stored; {inst / 1e6:.1f} M as instanced', flush=True)
for t, (tri, name) in sorted(((v[0], (v[0], v[1])) for v in seen.values()), reverse=True)[:25]: print(f'COST heavy {tri / 1e6:7.2f} M  {name}', flush=True)
for g, t in by_group.most_common(25): print(f'COST group {t / 1e6:7.2f} M stored ({inst_group[g] / 1e6:7.1f} M instanced)  {g}', flush=True)
print('COST geometry-node modifiers on', len(gn), 'objects:', gn[:15], flush=True)
print('COST volumes', len(vols), vols[:20], flush=True)
imgs = []
for im in bpy.data.images:
    if im.users == 0 or not im.size[0]: continue
    ch = im.channels or 4; fl = im.is_float; mb = im.size[0] * im.size[1] * ch * (4 if fl else 1) / 2 ** 20
    imgs.append((mb, im.name, tuple(im.size), 'float' if fl else '8bit'))
imgs.sort(reverse=True)
print(f'COST images {len(imgs)}: {sum(m for m, *_ in imgs) / 1024:.2f} GB uncompressed', flush=True)
for mb, n, s, f in imgs[:20]: print(f'COST image {mb:8.0f} MB  {s} {f}  {n}', flush=True)
