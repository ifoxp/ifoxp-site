# A look at passes.py's EXR: its channels, and PNG previews - depth (near white, far dark), emission, the object
# index (one colour per id), and per-id masks for the site. Blender's own OpenImageIO reads the multilayer EXR.
#   blw -b -P passview.py -- out/passes/film_k570.exr      -> next to it: <name>.depth.png, .emit.png, .index.png, .id<N>.png
import sys, os
import numpy as np
import OpenImageIO as oiio

path = sys.argv[sys.argv.index('--') + 1]; base = path[:-4]
inp = oiio.ImageInput.open(path); names, layers, sub = [], [], 0          # Blender 5 writes each pass as its own part (multipart EXR)
while inp.seek_subimage(sub, 0):
    spec = inp.spec(); names += list(spec.channelnames)
    layers.append(inp.read_image(sub, 0, 0, spec.nchannels, 'float').reshape(spec.height, spec.width, spec.nchannels)); sub += 1
inp.close(); px = np.concatenate(layers, -1)
print('PASSVIEW', spec.width, 'x', spec.height, 'parts', sub, 'channels:', names, flush=True)
def ch(*keys):
    for k in keys:
        for i, n in enumerate(names):
            if n.endswith(k): return px[..., i]
    return None
def write(name, rgb):
    rgb = np.clip(rgb, 0, 1); rgb = (rgb * 255 + .5).astype(np.uint8)
    out = oiio.ImageOutput.create(name); out.open(name, oiio.ImageSpec(rgb.shape[1], rgb.shape[0], 3, 'uint8')); out.write_image(rgb); out.close()
    print('PASSVIEW wrote', name, flush=True)
z = ch('Depth.V', 'Depth.Z', '.Z')
if z is not None:
    zf = np.where(z > 1e4, np.nan, z); lo, hi = np.nanpercentile(zf, 1), np.nanpercentile(zf, 99)
    d = 1 - np.clip((np.log(np.nan_to_num(zf, nan=hi * 10) + 1) - np.log(lo + 1)) / (np.log(hi + 1) - np.log(lo + 1)), 0, 1)
    write(base + '.depth.png', np.repeat(d[..., None], 3, -1)); print(f'PASSVIEW depth {lo:.1f}..{hi:.1f} m, sky {np.mean(z > 1e4) * 100:.1f}%', flush=True)
e = [ch(f'Emission.{c}', f'Emit.{c}') for c in 'RGB']
if e[0] is not None: write(base + '.emit.png', np.stack(e, -1) / max(1e-3, np.percentile(np.stack(e, -1), 99.9)))
ix = ch('Object Index.V', 'IndexOB.X', 'IndexOB.V', 'IndexOB')
if ix is not None:
    ix = np.rint(ix).astype(int); ids = sorted(set(np.unique(ix)) - {0})
    rng = np.random.default_rng(3); col = {i: rng.uniform(.25, 1, 3) for i in ids}
    rgb = np.zeros(ix.shape + (3,))
    for i in ids: rgb[ix == i] = col[i]; write(f'{base}.id{i}.png', np.repeat((ix == i)[..., None].astype(float), 3, -1))
    write(base + '.index.png', rgb); print('PASSVIEW ids', {i: round(float(np.mean(ix == i)) * 100, 2) for i in ids}, '% of the frame', flush=True)
