# The data a living site needs from every final frame (docs/INTERACTIVE.md, the owner 2026-12-03: "masks so the site is
# alive"): depth (snow and mist sorted behind trees and rock), emission (fires, runes, windows pulse), and an object
# index - water 1, falls water 2, vegetation 3 (sways), each runestone group 100+i, tower 20, portal 30, house 40, bridge 50.
# light.py (PASSES=1) calls setup() once and shot() before each render: a File Output node beside the grade writes the
# passes as a half-float multilayer EXR -> out/passes/<preset>_<shot>.exr, plus out/passes/ids.json (index -> what).
# (Saving the Render Result as a multilayer EXR wrote only the composite once the compositor is on.)
import bpy, os, json

WATER = ('rapids', 'river', 'pool', 'water', 'upriver')                      # object names
FALLS_WATER = ('churn', 'fallfront', 'fallback', 'fallice')                  # material names (the falling sheets)
VEG = ('tuft', 'matted', 'plume', 'umbel', 'bracken', 'heathertips', 'heather', 'dwarf', 'lingon', 'rosehip', 'bush',
       'sapling', 'juniper', 'fern', 'tree', 'sprucebranches', 'grass', 'sfill.far.tuft', 'sfill.far.matted',
       'sfill.far.plume', 'sfill.far.umbel', 'sfill.far.bracken', 'sfill.far.bush', 'sfill.far.juniper')
SOFT = ('fog', 'mist', 'haze', 'spray', 'shaft', 'cloud', 'bank')
SITES = {'site.tower': 20, 'site.portal': 30, 'site.house': 40, 'site.bridge': 50}

def _root(o):
    while o.parent is not None: o = o.parent
    return o

def _under(o, name):
    while o is not None:
        if o.name == name: return o
        o = o.parent
    return None

def setup(sc):
    for vl in sc.view_layers:
        vl.use_pass_z = True; vl.use_pass_emit = True; vl.use_pass_object_index = True
    ids = {1: 'water', 2: 'falls water', 3: 'vegetation'}; n = {}
    st = sc.objects.get('site.stones')
    groups = {}                                                         # a stone and its crust (runeagents, runeagents.c0): one id
    for c in (st.children if st else []):
        if any(m.type == 'MESH' for m in [c] + list(c.children_recursive)): groups.setdefault(c.name.split('.')[0], []).append(c)
    stones = sorted(groups.values(), key=lambda g: (g[0].matrix_world.translation.x, g[0].matrix_world.translation.y))
    for i, g in enumerate(stones):
        ids[100 + i] = f'stone {i}: {g[0].name.split(".")[0]} at {tuple(round(v, 1) for v in g[0].matrix_world.translation)}'
    ids.update({v: k for k, v in SITES.items()})
    for o in sc.objects:
        if o.type not in ('MESH', 'CURVE', 'CURVES') or o.hide_render: continue
        low = o.name.lower(); mats = [m.name.lower() for m in getattr(o.data, 'materials', []) if m]
        if any(t in low for t in SOFT): continue
        idx = 0
        if low.startswith(WATER): idx = 1
        elif any(m.startswith(FALLS_WATER) for m in mats): idx = 2
        elif low.startswith(VEG): idx = 3
        else:
            for i, g in enumerate(stones):
                if any(_under(o, c.name) for c in g): idx = 100 + i; break
            if not idx: idx = SITES.get(_root(o).name, 0)
        if idx: o.pass_index = idx; n[idx] = n.get(idx, 0) + 1
    out = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'passes'); os.makedirs(out, exist_ok=True)
    ng = sc.compositing_node_group; vl = next((v for v in sc.view_layers if v.use and v.name != 'clean'), sc.view_layers[0])
    rl = ng.nodes.new('CompositorNodeRLayers'); rl.name = 'passes_rl'; rl.layer = vl.name   # a fresh node: the grade's own was made before these passes were on (it had only Depth)
    fo = ng.nodes.new('CompositorNodeOutputFile'); fo.name = 'passes'; fo.format.media_type = 'MULTI_LAYER_IMAGE'
    fo.format.color_depth = '16'; fo.format.exr_codec = 'DWAA'; fo.directory = out; fo.file_name = 'passes'
    have = [o.name for o in rl.outputs]; print('PASSES render layer outputs', have, flush=True)
    for names, typ in ((('Depth',), 'FLOAT'), (('Emission', 'Emit'), 'RGBA'), (('Object Index', 'IndexOB'), 'FLOAT')):
        o_ = next((n_ for n_ in names if n_ in have), None)
        if o_: it = fo.file_output_items.new(typ, names[0]); ng.links.new(rl.outputs[o_], fo.inputs[it.name])
        else: print('PASSES missing', names, flush=True)
    json.dump({str(k): v for k, v in sorted(ids.items())}, open(os.path.join(out, 'ids.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('PASSES set: z, emit, object index', {ids.get(k, k): v for k, v in sorted(n.items())}, flush=True)
    return out

def shot(sc, name):
    """The EXR this render writes: out/passes/<name>.exr."""
    sc.compositing_node_group.nodes['passes'].file_name = name
