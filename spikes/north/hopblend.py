# The dissolve at a hop's mid-point where the far rings and the clip switch (light.py: a vista's state vs a pass's -
# switched in one frame the ranges popped, house>summit v6): frames m-6..m+6 render twice (hopshots.py: '<shot>~' from
# the other end's side) and blend here, the farther end's share rising smoothly (smoothstep) across the window. The twin goes after.
#   blw -b --factory-startup -P hopblend.py -- <light dir> <site.json>
import sys, os, glob, json, math
import numpy as np
import OpenImageIO as oiio

a = sys.argv[sys.argv.index('--') + 1:]; d, hops = a[0], json.load(open(a[1], encoding='utf-8'))['hops']; TWIN = 6                       # hopshots.py's TWIN, a quarter of a long hop (v10: over 13 of 42 frames the haze stepped, portal>summit) (3: a 0.23 s dissolve read as a grade step, tower>summit v7)
def rd(f): return oiio.ImageBuf(f).get_pixels(oiio.FLOAT)
for tw in sorted(glob.glob(os.path.join(d, 'film_H.*~.png'))):
    pr = tw[:-5] + '.png'; hop, i = os.path.basename(pr)[7:-4].rsplit('.', 1); i = int(i)
    n = hops[hop.replace('-', '>')] - 1; m = math.ceil(n / 2); tw_ = max(TWIN, (n + 1) // 4); wb = (i - (m - tw_) + .5) / (2 * tw_ + 1); wb = wb * wb * (3 - 2 * wb)
    if not os.path.exists(pr): print('HOPBLEND no pair for', tw, flush=True); continue
    P, A = rd(pr), rd(tw); w = wb if i < m else 1.0 - wb                 # the twin is the far end's side before m, the near end's after
    o = P * (1 - w) + A * w; sp = oiio.ImageSpec(o.shape[1], o.shape[0], o.shape[2], 'uint8')
    out = oiio.ImageOutput.create(pr); out.open(pr, sp); out.write_image((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)); out.close()
    open(os.path.join(os.path.dirname(os.path.abspath(a[1])), 'hopblend_done.txt'), 'a', encoding='utf-8').write(os.path.basename(tw)[:-4] + '\n')   # a resumed final renders it not again
    os.remove(tw); ex = os.path.join(os.path.dirname(os.path.abspath(d)), 'passes', os.path.basename(tw)[:-4] + '.exr')
    if os.path.exists(ex): os.remove(ex)                                 # the passes: the nearer end's alone
    print(f'HOPBLEND {hop}.{i:03d}: {w:.2f} of the twin', flush=True)
