# every out/site/<hop>/####.jpg sequence -> out/site/hops/<hop>.mp4 (H.264, 30 fps), through the sequencer
import bpy, os, glob
root = os.path.join(os.getcwd(), 'out', 'site'); os.makedirs(os.path.join(root, 'hops'), exist_ok=True)
for d in sorted(glob.glob(os.path.join(root, '*-*'))):
    fr = sorted(glob.glob(os.path.join(d, '*.jpg')))
    if not fr: continue
    sc = bpy.data.scenes.new(os.path.basename(d)); bpy.context.window.scene = sc if bpy.context.window else sc
    ed = sc.sequence_editor_create(); st = ed.strips.new_image('s', fr[0], 1, 1)
    for f in fr[1:]: st.elements.append(os.path.basename(f))
    sc.frame_start, sc.frame_end = 1, len(fr); sc.render.fps = 30
    el = st.elements[0]; sc.render.resolution_x, sc.render.resolution_y = el.orig_width or 960, el.orig_height or 540
    r = sc.render; r.image_settings.media_type = 'VIDEO'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.audio_codec = 'NONE'
    r.ffmpeg.constant_rate_factor = 'HIGH'; r.ffmpeg.gopsize = 6; r.use_file_extension = False
    r.filepath = os.path.join(root, 'hops', os.path.basename(d) + '.mp4'); sc.view_settings.view_transform = 'Standard'
    bpy.ops.render.render({'scene': sc} if False else None, animation=True, scene=sc.name) if False else None
    with bpy.context.temp_override(scene=sc): bpy.ops.render.render(animation=True)
    print('CLIP', os.path.basename(d), len(fr), flush=True)
