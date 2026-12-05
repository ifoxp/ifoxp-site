# The portal's two clips from its station lens (the owner, 2026-12-05), as light.py shots C.portal.<clip>.<iii>:
#   rise  - it gathers itself out of the ruin as the visitor arrives: scene frames 0 .. F0 (114) one by one, the lens still;
#           its last frame is the station still's own moment, so the page cuts to the still without a seam
#   enter - a click: the planks turn on their own axes from the middle out like opened blinds, the light held behind the
#           door pours through the gaps, the lens pushes in to the door; the page then flashes and loads the portal page
#   blw -b out/s5/stage5_dressed.blend -P ranges.py -P siteshots.py -P portalclip.py -P light.py -- film C.portal.rise.*,C.portal.enter.*
# env RISE_STEP (2: every other frame, for a draft), ENTER_N (45 frames = 1.5 s), CLIP_CHECK=1 (print the pieces and stop).
import bpy, bmesh, os, json, math
from mathutils import Vector, Matrix, Quaternion
sc = bpy.context.scene
OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out')
st = next(s for s in json.load(open(os.path.join(OUT, 'site', 'site.json'), encoding='utf-8'))['stations'] if s['id'] == 'portal')
F0 = sc.frame_current; NE = int(os.environ.get('ENTER_N', 45)); STEP = int(os.environ.get('RISE_STEP', 1))
root = sc.objects['site.portal']
planks = sorted((o for o in root.children_recursive if o.type == 'MESH' and o.data.name.startswith('plank')), key=lambda o: o.data.name)
up = (root.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()          # the door's own up and its back (it faces -y: the camera's side)
back = (root.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
M0 = {o.name: o.matrix_world.copy() for o in planks}                     # at F0 the door stands closed
def centre(o): return sum((o.matrix_world @ v.co for v in o.data.vertices), Vector()) / max(1, len(o.data.vertices))
C0 = {o.name: centre(o) for o in planks}
door = sum(C0.values(), Vector()) / max(1, len(C0))
print('PORTALCLIP', len(planks), 'planks', [o.name for o in planks], 'door at', tuple(round(x, 2) for x in door), 'F0', F0, flush=True)

# shots: the rise from the lens, the enter pushing from the lens to 1.3 m before the door
P0, Q0 = Vector(st['pos']), st['quat']
shots = sc['shots'].to_dict() if 'shots' in sc else {}; frames = sc['clip_frames'].to_dict() if 'clip_frames' in sc else {}
for i in range(0, F0 + 1, STEP):
    n = f'C.portal.rise.{i:03d}'; shots[n] = (tuple(P0), tuple(Q0)); frames[n] = i
if (F0 % STEP): n = f'C.portal.rise.{F0:03d}'; shots[n] = (tuple(P0), tuple(Q0)); frames[n] = F0   # the last one always: it is the still
to_cam = (P0 - door); stop = door + to_cam.normalized() * 1.3
ease_in = lambda t: t * t * (3 - 2 * t) * t                                  # slow out of the still, faster into the door
for j in range(NE):
    t = j / (NE - 1); p = P0.lerp(stop, ease_in(t))
    look = (door - p).normalized(); q = look.to_track_quat('-Z', 'Z')
    qq = Quaternion(Q0).slerp(q, min(1, t * 1.6))                           # from the lens's own framing to straight at the door
    n = f'C.portal.enter.{j:03d}'; shots[n] = (tuple(p), tuple(qq)); frames[n] = F0 + j
sc['shots'] = shots; sc['clip_frames'] = frames

# the light held behind the door: a glowing sheet just behind the planks, and an area light throwing it through the gaps
glowm = bpy.data.materials.new('portal_beyond'); glowm.use_nodes = True; nt = glowm.node_tree; nt.nodes.clear()
em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (.55, .8, 1.0, 1); em.inputs['Strength'].default_value = 0
nt.links.new(em.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
side = back.cross(up).normalized()
ext_s = max(abs((C0[o.name] - door).dot(side)) for o in planks) + .6 if planks else 2.5
ext_u = max(abs((v_ - door).dot(up)) for o in planks for v_ in (o.matrix_world @ v.co for v in o.data.vertices)) if planks else 4
me = bpy.data.meshes.new('portal_beyond'); bm = bmesh.new(); c_ = door + back * .7
vs = [bm.verts.new(c_ + side * a * ext_s + up * b * ext_u) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; bm.faces.new(vs); bm.to_mesh(me); bm.free()
sheet = bpy.data.objects.new('portal_beyond', me); sc.collection.objects.link(sheet)
sheet.data.materials.append(glowm); sheet.visible_shadow = False; sheet.hide_render = True
ld = bpy.data.lights.new('portal_beyond_light', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = ext_s * 2; ld.size_y = ext_u * 2; ld.color = (.55, .8, 1.0); ld.energy = 0
lo = bpy.data.objects.new('portal_beyond_light', ld); sc.collection.objects.link(lo)
lo.matrix_world = Matrix.Translation(door + back * .9) @ (-back).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); lo.hide_render = True

held = []
def hook(sc_, shot):
    """The enter frames: the planks open like blinds from the middle out, the light behind swells; anything else as is."""
    if not shot.startswith('C.portal.enter.'): return
    if not held:                                                           # the planks' own motion set aside (it would put them back on render)
        for o in planks:
            if o.animation_data and o.animation_data.action: held.append((o, o.animation_data.action)); o.animation_data.action = None
    t = int(shot.rsplit('.', 1)[1]) / (NE - 1); mid = (len(planks) - 1) / 2
    for k, o in enumerate(planks):
        u = min(1, max(0, (t * 1.25 - abs(k - mid) * .07) / .6)); u = u * u * (3 - 2 * u)
        a = math.radians(84) * u * (1 if k <= mid else -1)
        c = C0[o.name]; o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(a, 4, up) @ Matrix.Translation(-c) @ M0[o.name]
    s = min(1, t * 1.6); s = s * s
    em.inputs['Strength'].default_value = 60 * s; ld.energy = 9000 * s
    sheet.hide_render = lo.hide_render = s <= 0
bpy.app.driver_namespace['shot_hook'] = hook
if os.environ.get('CLIP_CHECK'): print('PORTALCLIP check', ext_s, ext_u, len(shots), flush=True); raise SystemExit
