# The data a living site needs from every final frame (docs/INTERACTIVE.md, the owner 2026-12-03: "masks so the site is
# alive"): depth (snow and mist sorted behind trees and rock), emission (fires, runes, windows pulse), and an object
# index - water 1, falls water 2, vegetation 3 (sways), each runestone 10+i, tower 20, portal 30, house 40, bridge 50.
# light.py (PASSES=1) calls setup() once and save() after each shot: the render result, every pass, as a half-float
# multilayer EXR next to the PNG -> out/passes/<preset>_<shot>.exr, plus out/passes/ids.json (index -> what).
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
        ids[10 + i] = f'stone {i}: {g[0].name.split(".")[0]} at {tuple(round(v, 1) for v in g[0].matrix_world.translation)}'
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
                if any(_under(o, c.name) for c in g): idx = 10 + i; break
            if not idx: idx = SITES.get(_root(o).name, 0)
        if idx: o.pass_index = idx; n[idx] = n.get(idx, 0) + 1
    out = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'passes'); os.makedirs(out, exist_ok=True)
    json.dump({str(k): v for k, v in sorted(ids.items())}, open(os.path.join(out, 'ids.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('PASSES set: z, emit, object index', {ids.get(k, k): v for k, v in sorted(n.items())}, flush=True)
    return out

def save(sc, path):
    """The last render, every pass, as one half-float multilayer EXR (the scene's PNG settings put back after)."""
    im = bpy.data.images.get('Render Result'); s = sc.render.image_settings
    keep = {k: getattr(s, k) for k in ('file_format', 'color_depth', 'exr_codec') if hasattr(s, k)}
    mt = getattr(s, 'media_type', None)
    try:
        if mt is not None: s.media_type = 'MULTI_LAYER_IMAGE'                 # Blender 5: the multilayer EXR is a media type
        else: s.file_format = 'OPEN_EXR_MULTILAYER'
        s.color_depth = '16'; s.exr_codec = 'DWAA'
        im.save_render(path, scene=sc); print('PASSES saved', path, flush=True)
    finally:
        if mt is not None: s.media_type = mt
        for k, v in keep.items():
            try: setattr(s, k, v)
            except (TypeError, AttributeError): pass
