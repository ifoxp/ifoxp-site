# Regression check for an approved sheet: blender -b -P imgdiff.py -- <reference.png> <new.png>
# Prints the mean and the 99th-percentile per-pixel difference (0..1) and exits 1 if they are above noise.
import bpy, sys
import numpy as np
a, b = sys.argv[sys.argv.index('--') + 1:][:2]
px = [np.array(bpy.data.images.load(p).pixels[:], np.float32).reshape(-1, 4)[:, :3] for p in (a, b)]
if px[0].shape != px[1].shape: print('IMGDIFF size differs'); sys.exit(1)
d = np.abs(px[0] - px[1]).max(1)
mean, p99 = float(d.mean()), float(np.percentile(d, 99))
ok = mean < .004 and p99 < .05
print(f'IMGDIFF mean {mean:.4f} p99 {p99:.4f}', 'SAME' if ok else 'CHANGED')
sys.exit(0 if ok else 1)
