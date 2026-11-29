# Frame 900's top-left sky: the tilted sky photo shows a pale wedge and a dark wisp in that corner (crisp once
# CLEAN_SKY lays the photo over the haze). The corner is replaced by the sky just right of it, mirrored, feathered
# in - the same on the still and on every frame of the living loop (the sky does not move).
#   blw -b -P retouch.py -- <in.png> <out.png> [x1 y1 feather]   (pixels of the 2560x1440 frame, from the top-left)
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; x1, y1, fe = (int(v) for v in (a[2:5] if len(a) >= 5 else (150, 330, 50)))
im = bpy.data.images.load(a[0]); W, H = im.size; px = np.array(im.pixels[:], np.float32).reshape(H, W, 4)
k = W / 2560.0; x1, y1, fe = int(x1 * k), int(y1 * k), max(1, int(fe * k))
top = px[::-1]                                                              # rows from the top
src = top[:y1, x1:2 * x1][:, ::-1]                                          # the strip right of the corner, mirrored onto it
yy, xx = np.mgrid[0:y1, 0:x1]
w = np.clip(np.minimum((x1 - xx) / fe, (y1 - yy) / fe), 0, 1)[..., None]   # full inside, feathered at the corner's right and bottom edges
top[:y1, :x1] = top[:y1, :x1] * (1 - w) + src * w
out = bpy.data.images.new('rt', W, H, float_buffer=False); out.pixels[:] = top[::-1].ravel()
sc = bpy.context.scene; sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'
out.save_render(a[1], scene=sc); print('RETOUCH', a[1], (x1, y1, fe), flush=True)
