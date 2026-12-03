# Contact sheets of hop drafts for review: one row per hop, its frames left to right (Blender's OIIO + numpy, no PIL).
#   blw -b --factory-startup -P sheet.py -- <dir> <out_prefix> [hops_per_sheet=3] [tile_w=480]
#   -> <out_prefix>_1.png, _2.png ... (rows labelled by file order: <from>-<to>.<frame>.png)
import sys, os, glob
import numpy as np
import OpenImageIO as oiio

a = sys.argv[sys.argv.index('--') + 1:]; src, pre = a[0], a[1]; per = int(a[2]) if len(a) > 2 else 3; tw = int(a[3]) if len(a) > 3 else 480
rows = {}
for f in sorted(glob.glob(os.path.join(src, '*.png'))):
    rows.setdefault(os.path.basename(f).rsplit('.', 2)[0], []).append(f)
def tile(f):
    buf = oiio.ImageBuf(f); s = buf.spec(); th = tw * s.height // s.width
    r = oiio.ImageBufAlgo.resize(buf, roi=oiio.ROI(0, tw, 0, th, 0, 1, 0, 3))
    return r.get_pixels(oiio.FLOAT).reshape(th, tw, -1)[..., :3]
names = list(rows)
for n in range(0, len(names), per):
    grp = names[n:n + per]; cols = max(len(rows[g]) for g in grp); tiles = {g: [tile(f) for f in rows[g]] for g in grp}
    th = next(iter(tiles.values()))[0].shape[0]; out = np.full((len(grp) * (th + 6), cols * (tw + 4), 3), .08, np.float32)
    for i, g in enumerate(grp):
        for j, t in enumerate(tiles[g]): out[i * (th + 6):i * (th + 6) + th, j * (tw + 4):j * (tw + 4) + tw] = t
    name = f'{pre}_{n // per + 1}.png'; o = oiio.ImageOutput.create(name)
    o.open(name, oiio.ImageSpec(out.shape[1], out.shape[0], 3, 'uint8')); o.write_image((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)); o.close()
    print('SHEET', name, grp, flush=True)
