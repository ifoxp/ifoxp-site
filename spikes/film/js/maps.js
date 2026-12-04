// The station maps (stations/maps/README.md): depth, object ids and glow of each still at 960x540, decoded once into
// typed arrays and shared by life.js (snow and mist behind near things) and living.js (the moving still).
export const MW = 960, MH = 540;
export const metres = (v) => (v ? 3000 ** (1 - v / 255) : 1e9);           // 8-bit log depth -> m; 0 is the sky (infinitely far)
export const depthV = (m) => 255 * (1 - Math.log(m) / Math.log(3000));   // m -> the map's value (nearer = larger)
const cache = {};
const img = (src) => new Promise((ok, no) => { const i = new Image(); i.decoding = 'async'; i.onload = () => ok(i); i.onerror = no; i.src = src; });

// -> Promise<{depth, ids, glow} | null>; a station without maps (or a failed fetch) gives null, and is retried next time
export function loadMaps(id) {
  return (cache[id] ??= Promise.all(['depth', 'ids', 'glow'].map((k) => img(`stations/maps/${id}_${k}.png`))).then((ims) => {
    const c = document.createElement('canvas'); c.width = MW; c.height = MH; const x = c.getContext('2d', { willReadFrequently: true });
    const [depth, ids, glow] = ims.map((im) => { x.clearRect(0, 0, MW, MH); x.drawImage(im, 0, 0, MW, MH);   // grey PNGs: the red channel is the value
      const s = x.getImageData(0, 0, MW, MH).data, o = new Uint8Array(MW * MH); for (let i = 0; i < o.length; i++) o[i] = s[i * 4]; return o; });
    return { depth, ids, glow };
  }).catch(() => { delete cache[id]; return null; }));
}

// the frame's cover box (object-fit: cover + object-position --opx/--opy, as css/film.css draws the stills) in a box W x H
export function cover(W, H, iw = 1920, ih = 1080) {
  const cs = getComputedStyle(document.documentElement), px = parseFloat(cs.getPropertyValue('--opx')), py = parseFloat(cs.getPropertyValue('--opy'));
  const k = Math.max(W / iw, H / ih), dw = iw * k, dh = ih * k;
  return { x: (W - dw) * (isNaN(px) ? .5 : px), y: (H - dh) * (isNaN(py) ? .5 : py), w: dw, h: dh };
}
