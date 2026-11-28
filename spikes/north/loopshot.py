# A loop test: the summit vista's camera (after vista.py + light.py with MEASURE_ONLY=1, so light.py sets the shot up
# and renders nothing) renders LOOP_N frames of a region straight to a looping MP4. Everything keyed is frozen where
# vista.py left it (frame 0: the portal fallen, the stones asleep); only the drivers on time (the river) run.
#   MEASURE_ONLY=1 LOOP_N=60 LOOP_BORDER=880,640,1640,1080 blw -b out/s5/stage5_flow.blend -P vista.py -P light.py -P loopshot.py -- film summit
import bpy, os
sc = bpy.context.scene; n = int(os.environ.get('LOOP_N', 60))
frozen = 0
for coll in (bpy.data.objects, bpy.data.materials, bpy.data.lights, bpy.data.node_groups):
    for d in coll:
        for ad in (getattr(d, 'animation_data', None), getattr(getattr(d, 'node_tree', None), 'animation_data', None), getattr(getattr(d, 'data', None), 'shape_keys', None) and d.data.shape_keys.animation_data):
            if ad and ad.action: ad.action = None; frozen += 1
if os.environ.get('LOOP_BORDER'):                                         # pixels x0,y0,x1,y1 from the top-left of the full frame
    x0, y0, x1, y1 = map(float, os.environ['LOOP_BORDER'].split(',')); W_, H_ = sc.render.resolution_x, sc.render.resolution_y
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x = x0 / W_, x1 / W_; sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / H_, 1 - y0 / H_
sc.frame_start, sc.frame_end = 0, n - 1
sc.render.image_settings.media_type = 'VIDEO'                             # Blender 5: video is a media type before it is a format
sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.audio_codec = 'NONE'
sc.render.ffmpeg.constant_rate_factor = 'HIGH'; sc.render.ffmpeg.gopsize = 10; sc.render.fps = 30
out = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 'loop', os.environ.get('LOOP_NAME', 'loop') + '_')
os.makedirs(os.path.dirname(out), exist_ok=True); sc.render.filepath = out
print(f'LOOPSHOT froze {frozen} actions; {n} frames to {out}', flush=True)
bpy.ops.render.render(animation=True); print('LOOPSHOT done', flush=True)
