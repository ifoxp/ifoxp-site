# Stage 7, hero clouds on their own stage: a bare scene (the rig's sun, sky, haze and grade over a flat snow plain) and
# a few cumulus round the low sun, so one cloud round costs seconds of build and a minute of render.
#
#   blender -b -P cloudlab.py -- [tag]          # -> out/cloudlab/<tag>.png
#   env: SKY, SKY_TURN, CLOUD_D (density per metre), VOL_BOUNCES, SAMPLES (64), HALF=1, CLOUD_N (how many)
#
# The clouds themselves are built in cumulus.py.
import bpy, sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector
import atmos, lib
from cumulus import cumulus
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = ARGS[0] if ARGS else 'lab'
OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'cloudlab'); os.makedirs(OUT, exist_ok=True)

def lab():
    sc = bpy.context.scene
    for o in list(sc.objects): bpy.data.objects.remove(o)
    sc.render.engine = 'CYCLES'
    if not lib.use_gpu(sc): raise SystemExit('NO GPU: the RTX 5070 was not found; refusing to render on the CPU')
    az, el = float(os.environ.get('SUN_AZ', -28)), float(os.environ.get('SUN_EL', 11))
    cd = bpy.data.cameras.new('cam'); cd.lens = 28; cd.clip_end = 100000.0; cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (0, 0, 1300); a, e = math.radians(az + 6), math.radians(el - 4)
    cam.rotation_euler = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=60000); pl = bpy.context.active_object; pm = bpy.data.materials.new('plain'); pm.use_nodes = True
    pm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.7, .72, .75, 1); pm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1.0; pl.data.materials.append(pm)
    atmos.sun(sc, az, el)
    if os.environ.get('SKY'): atmos.sky(sc, os.environ['SKY'], az, float(os.environ.get('SKY_STRENGTH', .385)))
    else: sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.use_nodes = True
    atmos.sky_tint(sc); atmos.sun_disc(sc, az, el); atmos.cycles(sc); atmos.haze(sc); atmos.grade(sc); atmos.beams(sc, cam, az, -90)   # rays judged later, in the film
    dens = float(os.environ.get('CLOUD_D', .02))
    spots = [(-1.5, -1.2, 6500, 1500), (-16, 1, 8000, 2400), (14, -1, 7000, 2000), (-30, 3, 9000, 2600), (26, 4, 9500, 2800), (5, 8, 9000, 1800)][:int(os.environ.get('CLOUD_N', 3))]   # the first clips the disc
    for k, (da, de, dist, size) in enumerate(spots):
        a, e = math.radians(az + da), math.radians(el + de)
        c = Vector(cam.location) + Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * dist - Vector((0, 0, size * .25))
        cumulus(sc, c, size, 11 + k, dens)
    sc.cycles.volume_bounces = int(os.environ.get('VOL_BOUNCES', 2))
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: sc.view_settings.look = 'Medium High Contrast'
    sc.view_settings.exposure = float(os.environ.get('EXPOSURE', .4))
    sc.render.resolution_x, sc.render.resolution_y = 1920, 864; sc.render.resolution_percentage = 50 if os.environ.get('HALF') else 100
    sc.cycles.samples = int(os.environ.get('SAMPLES', 64)); sc.cycles.use_denoising = True
    dg = bpy.context.evaluated_depsgraph_get()
    for o in sc.objects:
        if o.name.startswith('cumulus'):
            ev = o.evaluated_get(dg); print('CLOUDLAB eval', o.name, ev.type, [(i.object.type, getattr(i.object.data, 'grids', None) and len(i.object.data.grids)) for i in dg.object_instances if i.object.original == o or (i.parent and i.parent.original == o)])
    if TAG.startswith('cst'):                                      # debug: the same volumes with a plain constant / attribute density
        m = bpy.data.materials['cumulus']; nt = m.node_tree; sc_ = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeVolumeScatter')
        for l in list(sc_.inputs['Density'].links): nt.links.remove(l)
        sc_.inputs['Density'].default_value = .004
        if TAG == 'cst2':
            at = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeAttribute'); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = .01
            nt.links.new(at.outputs['Fac'], mu.inputs[0]); nt.links.new(mu.outputs[0], sc_.inputs['Density'])
        sc.render.resolution_percentage = 25; sc.cycles.samples = 16
    if TAG == 'dbg':
        for o in [o for o in sc.objects if o.name.startswith('cumulus')]:
            md = o.modifiers['cumulus']; print('CLOUDLAB inputs', {k: (tuple(md[k]) if hasattr(md[k], '__len__') else md[k]) for k in md.keys() if k.startswith('Socket')})
            for th in (.01, .5):
                g = bpy.data.node_groups.new('v2m', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
                gi, go = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput'); v = g.nodes.new('GeometryNodeVolumeToMesh'); v.inputs['Threshold'].default_value = th
                g.links.new(gi.outputs[0], v.inputs[0]); g.links.new(v.outputs[0], go.inputs[0]); mm = o.modifiers.new('v2m', 'NODES'); mm.node_group = g
                ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); print('CLOUDLAB v2m', o.name, th, len(ev.data.vertices), [round(x) for x in ev.dimensions]); o.modifiers.remove(mm)
        return
    sc.render.filepath = os.path.join(OUT, f'{TAG}.png'); t0 = time.time()
    bpy.ops.render.render(write_still=True); print('CLOUDLAB', TAG, round(time.time() - t0, 1), 's', flush=True)

lab()
