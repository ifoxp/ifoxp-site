# GPU reference: a plain scene (spheres, a sun, a sky colour, no volumes, small shaders) rendered long on OptiX, to see
# what power the RTX 5070 draws when nothing holds it back.   blw -b -P gpuref.py
import bpy, sys, os, time
sys.path.insert(0, os.getcwd()); import lib
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; lib.use_gpu(sc)
for i in range(400):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.4, location=((i % 20) - 10, (i // 20) - 10, (i * 7 % 5) * .3), segments=48, ring_count=24)
m = bpy.data.materials.new('m'); m.use_nodes = True
for o in sc.objects: o.data.materials.append(m)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .6, .8, 1)
bpy.ops.object.light_add(type='SUN'); bpy.ops.object.camera_add(location=(0, -22, 12), rotation=(1.0, 0, 0)); sc.camera = bpy.context.active_object
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.cycles.samples = int(os.environ.get('SAMPLES', 2048)); sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False
sc.render.filepath = os.path.join(os.getcwd(), 'out', 'bench', 'gpuref.png'); t = time.time(); bpy.ops.render.render(write_still=True); print('GPUREF', round(time.time() - t, 1), 's', flush=True)
