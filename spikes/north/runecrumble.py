# The rune stones crumble when pointed at (the owner, 2026-12-05), as light.py shots C.stones.<stone>.<iii> from the stones'
# own lens: the stone (with its crust) splits along a few random planes into chunks that slump, slide and tumble down onto
# the snow (1 s), the last frames still. Rendered as a border region round the stone only; the page lays the clip over
# the still where it differs from the stone standing (frame 000), and plays it backwards to rebuild the stone.
#   blw -b out/s5/stage5_dressed.blend -P ranges.py -P siteshots.py -P runecrumble.py -P light.py -- film C.stones.*
# env RUNES=runelep,runevolumes (default: the five the cards point at), CRUMBLE_N=30 frames, CRUMBLE_CUTS=5 planes,
#     CRUMBLE_CHECK=1 (print the pieces and stop).
import bpy, bmesh, os, json, math, random
from mathutils import Vector, Matrix, Quaternion
from bpy_extras.object_utils import world_to_camera_view
sc = bpy.context.scene
OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out')
st = next(s for s in json.load(open(os.path.join(OUT, 'site', 'site.json'), encoding='utf-8'))['stations'] if s['id'] == 'stones')
NAMES = os.environ.get('RUNES', 'runeagents,runeplanning,runevolumes,runelep,runesmall2,runesmall4').split(',')
N = int(os.environ.get('CRUMBLE_N', 30)); CUTS = int(os.environ.get('CRUMBLE_CUTS', 5))
F0 = sc.frame_current

def meshes_of(o):
    return [m for m in [o, *o.children_recursive] if m.type == 'MESH' and m.data and len(m.data.vertices)]

def split(objs, rng):
    """Every mesh of one stone cut by the same planes: chunk = the side of each plane, so the crust's piece goes with its
    stone's. Returns {signature: [new objects]} with the cut faces capped (the inside is the stone's own material)."""
    ws = [v for o in objs for v in (o.matrix_world @ p.co for p in o.data.vertices)]
    lo = Vector((min(v.x for v in ws), min(v.y for v in ws), min(v.z for v in ws))); hi = Vector((max(v.x for v in ws), max(v.y for v in ws), max(v.z for v in ws)))
    planes = []
    for k in range(CUTS):                                                 # through the middle half of the stone; tilted, more across than along
        p = lo.lerp(hi, .5) + Vector((rng.uniform(-.25, .25) * (hi.x - lo.x), rng.uniform(-.25, .25) * (hi.y - lo.y), rng.uniform(-.3, .3) * (hi.z - lo.z)))
        n = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1.4, 1.4))).normalized(); planes.append((p, n))
    out = {}
    for o in objs:
        bm0 = bmesh.new(); bm0.from_mesh(o.data); bm0.transform(o.matrix_world)
        pieces = [(bm0, '')]
        for p, n in planes:
            nxt = []
            for bm, sig in pieces:
                for side in (0, 1):
                    b = bm.copy(); geom = b.verts[:] + b.edges[:] + b.faces[:]
                    r = bmesh.ops.bisect_plane(b, geom=geom, plane_co=p, plane_no=n, clear_inner=bool(side), clear_outer=not side)
                    cut = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
                    if cut:
                        try: bmesh.ops.triangle_fill(b, use_beauty=True, use_dissolve=False, edges=cut)
                        except Exception: pass
                    if len(b.faces): nxt.append((b, sig + str(side)))
                    else: b.free()
                bm.free()
            pieces = nxt
        for bm, sig in pieces:
            me = bpy.data.meshes.new(f'{o.name}_chunk{sig}'); bm.to_mesh(me); bm.free()
            for m in o.data.materials: me.materials.append(m)
            c = bpy.data.objects.new(me.name, me); (o.users_collection[0] if o.users_collection else sc.collection).objects.link(c)
            c.hide_render = True; c.pass_index = o.pass_index
            out.setdefault(sig, []).append(c)
    return out

def ground_z(x, y, skip):
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, *_ = sc.ray_cast(dg, Vector((x, y, 200.0)), Vector((0, 0, -1)))
    z = 200.0
    while hit:                                                            # the first surface under the stone that is not the stone itself
        ob = _[2]
        if ob.original.name not in skip: return loc.z
        hit, loc, *_ = sc.ray_cast(dg, loc - Vector((0, 0, .01)), Vector((0, 0, -1)))
    return 0.0

STONES = {}; rng = random.Random(7)
for name in NAMES:
    o = sc.objects.get(name)
    if not o: print('RUNECRUMBLE no', name, flush=True); continue
    objs = meshes_of(o); skip = {m.name for m in objs}
    chunks = split(objs, rng)
    base = min((m.matrix_world @ v.co).z for m in objs for v in m.data.vertices); top = max((m.matrix_world @ v.co).z for m in objs for v in m.data.vertices)
    cen = sum(((m.matrix_world @ v.co) for m in objs for v in m.data.vertices), Vector()) / sum(len(m.data.vertices) for m in objs)
    gz = ground_z(cen.x, cen.y, skip)
    moves = []
    for sig, parts in chunks.items():                                    # each chunk: its centre, a push out from the stone's axis, a spin, when it lets go
        pc = sum((v.co for p in parts for v in p.data.vertices), Vector()) / max(1, sum(len(p.data.vertices) for p in parts))
        h = (pc.z - base) / max(.01, top - base)
        out_ = Vector((pc.x - cen.x, pc.y - cen.y, 0)); out_ = out_.normalized() if out_.length > 1e-4 else Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized()
        low = min(v.co.z for p in parts for v in p.data.vertices)
        moves.append(dict(parts=parts, c=pc, out=out_ * rng.uniform(.6, 1.6) * (.4 + h), axis=Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.3, .3))).normalized(),
                          spin=rng.uniform(40, 140) * (.3 + h), delay=(1 - h) * .25 + rng.uniform(0, .08), drop=max(0, low - gz) * .92))
    STONES[name] = dict(src=objs, moves=moves, centre=cen)
    print('RUNECRUMBLE', name, len(chunks), 'chunks', 'h', round(top - base, 2), 'ground', round(gz, 2), flush=True)

# shots: the stones' lens, each stone its own clip; the render border round the stone (+ room for the fall)
P0, Q0 = st['pos'], st['quat']; shots = sc['shots'].to_dict() if 'shots' in sc else {}; frames = sc['clip_frames'].to_dict() if 'clip_frames' in sc else {}
cam = sc.camera; BORDER = {}
for name, S in STONES.items():
    for i in range(N):
        n = f'C.stones.{name}.{i:03d}'; shots[n] = (tuple(P0), tuple(Q0)); frames[n] = F0
    cam.location = Vector(P0); cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = Quaternion(Q0); cam.data.lens = st['lens']; bpy.context.view_layer.update()
    pts = [world_to_camera_view(sc, cam, m.matrix_world @ v.co) for m in S['src'] for v in m.data.vertices]
    x0, x1 = min(p.x for p in pts), max(p.x for p in pts); y0, y1 = min(p.y for p in pts), max(p.y for p in pts); w, h = x1 - x0, y1 - y0
    BORDER[name] = (max(0, x0 - .9 * w), min(1, x1 + .9 * w), max(0, y0 - .45 * h), min(1, y1 + .25 * h))
sc['shots'] = shots; sc['clip_frames'] = frames
json.dump(BORDER, open(os.path.join(OUT, 'site', 'runecrumble_border.json'), 'w'))   # the page lays each clip at this box of the frame

def pose(S, t):
    for mv in S['moves']:
        u = min(1, max(0, (t - mv['delay']) / (1 - mv['delay'])))
        fall = u * u                                                      # it lets go, then gravity
        off = mv['out'] * (1 - (1 - u) ** 2) + Vector((0, 0, -mv['drop'] * min(1, fall * 1.15)))
        R = Matrix.Rotation(math.radians(mv['spin'] * (1 - (1 - u) ** 2)), 4, mv['axis'])
        M = Matrix.Translation(mv['c'] + off) @ R @ Matrix.Translation(-mv['c'])
        for p in mv['parts']: p.matrix_world = M
def hook(sc_, shot):
    parts = shot.split('.')
    for name, S in STONES.items():                                       # only the clip's own stone is in pieces
        mine = parts[:2] == ['C', 'stones'] and parts[2] == name
        for m in S['src']: m.hide_render = mine
        for mv in S['moves']:
            for p in mv['parts']: p.hide_render = not mine
        if mine:
            pose(S, int(parts[3]) / (N - 1) * 1.15)                       # the last ~4 frames: everything lies still
            b = BORDER[name]; sc_.render.use_border = True; sc_.render.use_crop_to_border = False
            sc_.render.border_min_x, sc_.render.border_max_x, sc_.render.border_min_y, sc_.render.border_max_y = b
    if not (parts[:2] == ['C', 'stones']): sc_.render.use_border = False
bpy.app.driver_namespace['shot_hook'] = hook
if os.environ.get('CRUMBLE_CHECK'): print('RUNECRUMBLE check', {k: len(v['moves']) for k, v in STONES.items()}, BORDER, flush=True); raise SystemExit
