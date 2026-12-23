# The colossal ruins, sculpted as distance fields and meshed (surface nets): the temple, the drowned king, the causeway.
# python -I giants.py <out dir> [temple|king|way|way2|way3]   -> <name>.bin (u32 nv, ni, f32 min[3], scale; u16 pos*3; i8 nrm*3, u8 gold, ao, pad.. ; u32 idx)
import numpy as np, sys, struct, time
f4 = np.float32
def lerp(a, b, t): return a + (b - a) * t
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
RG = np.random.default_rng(7); LAT = RG.random((32, 32, 32)).astype(f4)
def noise(x, y, z):
    i, j, k = np.floor(x), np.floor(y), np.floor(z); u, v, w = x - i, y - j, z - k; u = u*u*(3-2*u); v = v*v*(3-2*v); w = w*w*(3-2*w)
    i, j, k = i.astype(np.int32) & 31, j.astype(np.int32) & 31, k.astype(np.int32) & 31; I, J, K = (i+1) & 31, (j+1) & 31, (k+1) & 31
    a = lerp(lerp(LAT[i,j,k], LAT[I,j,k], u), lerp(LAT[i,J,k], LAT[I,J,k], u), v); b = lerp(lerp(LAT[i,j,K], LAT[I,j,K], u), lerp(LAT[i,J,K], LAT[I,J,K], u), v)
    return (lerp(a, b, w) * 2 - 1).astype(f4)
def fbm(x, y, z, o=3):
    a = 0; s = .5
    for i in range(o): a = a + noise(x + i * 7.7, y - i * 3.1, z + i * 5.3) * s; x, y, z, s = x * 2.03, y * 2.03, z * 2.03, s * .5
    return a
def h(i, j=0, k=0): n = np.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; return (n - np.floor(n)).astype(f4)
def box(x, y, z, hx, hy, hz): return np.maximum(np.maximum(np.abs(x) - hx, np.abs(y) - hy), np.abs(z) - hz)
def taper(x, y, z, a, b, c, d, y0, y1): t = np.clip((y - y0) / (y1 - y0), 0, 1); return np.maximum(np.maximum(np.abs(x) - lerp(a, b, t), np.abs(z) - lerp(c, d, t)), np.abs(y - (y0 + y1) / 2) - (y1 - y0) / 2)
def ell(x, y, z, a, b, c): q = np.sqrt((x/a)**2 + (y/b)**2 + (z/c)**2); return (q - 1) * min(a, b, c)
def cap(x, y, z, p, q, r0, r1): d = [b - a for a, b in zip(p, q)]; L = sum(e*e for e in d); t = np.clip(((x-p[0])*d[0] + (y-p[1])*d[1] + (z-p[2])*d[2]) / L, 0, 1); return np.sqrt((x-p[0]-d[0]*t)**2 + (y-p[1]-d[1]*t)**2 + (z-p[2]-d[2]*t)**2) - lerp(r0, r1, t)
def smin(a, b, k): t = np.clip(.5 + .5 * (b - a) / k, 0, 1); return lerp(b, a, t) - k * t * (1 - t)
def rot(a, b, deg): c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); return a * c - b * s, a * s + b * c
def corbel(x, y, w, top, step=2.2, n=4):              # an opening closed by stones that step in: how wide it is at a height
    k = np.clip(np.floor((y - (top - n * step)) / step) + 1, 0, n); return np.maximum(np.abs(x) - w * (1 - (k / (n + .6)) ** 1.6), y - top)
WIN = None; BOX = None
def grid(lo, hi, v):
    global BOX
    a = [np.arange(l, u, v, dtype=f4) for l, u in zip(lo, hi)]
    if WIN == 'ask': BOX = [len(q) for q in a], [q[0] for q in a]; raise StopIteration
    if WIN: a = [q[s:e:st] for q, (s, e, st) in zip(a, WIN)]
    return np.meshgrid(*a, indexing='ij')
def blocks(x, y, z, H, W, seed):                        # courses of great blocks: which one a point belongs to, its middle and how far it stands out
    c = np.floor(y / H); o = h(c, seed) * W; w = W * (.75 + .5 * h(c, seed + 3)); side = np.abs(x) ; bx = np.floor((x + o) / w); bz = np.floor((z + o) / w)
    return c, (bx + .5) * w - o, (c + .5) * H, (bz + .5) * w - o, h(bx, c, bz + seed)

def temple(v):
    x, y, z = grid((-66, -9, -48), (66, 158, 66), v); n1 = fbm(x * .06, y * .06, z * .06, 3); c, bx, by, bz, r = blocks(x, y, z, 6.4, 11, 1); r2 = blocks(x, y, z, 12.8, 19, 5)[4]
    relief = (r - .5) * .35 + (r2 - .5) * .55; T = lambda *a: taper(x, y, z, *a)
    d = T(44, 35, 31, 24, -8, 56)
    for s in (-1, 1):
        for zz in (1, -1): q = np.clip((y + 8) / 64, 0, 1); d = np.minimum(d, taper(x - s * lerp(41, 33, q), y, z - zz * lerp(28.5, 22, q), 7.6, 5.6, 7.6, 5.6, -8, 64))
    for s in (-1, 1): d = np.minimum(d, taper(x - s * 14.5, y, z - lerp(30, 24, np.clip(y / 56, 0, 1)), 3.6, 2.8, 4.2, 3.0, -8, 56))   # the gate's own pillars
    # the gate: frames within frames, then the dark
    q = z - lerp(31, 24, np.clip((y + 8) / 64, 0, 1))
    for w, t, dp in ((11, 47, 4.5), (8.2, 42.5, 10), (5.6, 37, 60)): d = np.maximum(d, -np.maximum(np.maximum(corbel(x, y, w, t), 13 - y), -dp - q))
    for s in (-1, 1): d = np.maximum(d, -np.maximum(np.maximum(corbel(x - s * 24, y, 4.6, 43, 1.8), 12 - y), -5.5 - q))
    # guardians standing in the side niches
    for s in (-1, 1):
        gx, gz = x - s * 24, z - 24.5; g = np.minimum(taper(gx, y, gz, 3.4, 2.5, 2.4, 1.9, 10, 31), ell(gx, y - 33.5, gz, 1.7, 2.4, 1.9)); g = np.minimum(g, taper(gx, y, gz - .4, 2.2, .3, 1.9, .5, 32, 38)); g = np.minimum(g, box(gx, y - 21, gz - 2.7, .45, 11, .45)); d = np.minimum(d, g + noise(gx * .9, y * .25, gz * .9) * .25)
    cor = np.minimum(box(x, y - 57.5, z, 39.5, 1.5, 28.5), box(x, y - 61, z, 42, 2.1, 31)); teeth = box((x + 100) % 5.2 - 2.6, y - 54.3, z, 1.2, 2, 28); d = np.minimum(d, np.minimum(cor, np.maximum(teeth, np.abs(x) - 38)))
    d = np.minimum(d, T(26, 20.5, 19, 15, 60, 96))
    for s in (-1, 0, 1): q2 = np.clip((y - 60) / 36, 0, 1); d = np.minimum(d, taper(x - s * lerp(24.5, 19.5, q2), y, z - lerp(17.5, 13.8, q2), 3.0, 2.4, 3.2, 2.6, 60, 96 if s else 76))
    for s in (-1, 1): d = np.maximum(d, -np.maximum(np.maximum(corbel(x - s * 11, y, 3.3, 89, 1.6), 66 - y), 11 - z))
    d = np.minimum(d, np.minimum(box(x, y - 97.2, z, 24, 1.4, 18.5), box(x, y - 100.2, z, 26, 1.8, 20.5)))
    # two prows that rise from the roof and bend apart, like the stems of a ship
    hq = np.clip((y - 100) / 52, 0, 1)
    for s in (-1, 1): sx = x - s * (13.5 + hq ** 2.2 * 13); w = lerp(8.2, 1.5, hq ** .8); dq = lerp(10.5, 3.4, hq ** .9); prow = np.maximum(np.maximum(np.abs(sx) - w, np.abs(z) - dq + np.abs(sx) * .35), np.abs(y - 126) - 26); d = np.minimum(d, prow * .9); d = np.minimum(d, np.maximum(np.maximum(np.abs(sx) - w - .8, np.abs(z) - dq - .6), np.abs(y - 113) - 1.0)); d = np.minimum(d, np.maximum(np.maximum(np.abs(sx) - w - .7, np.abs(z) - dq - .5), np.abs(y - 131) - .8))
    # struts that lean from the corners to the gate's crown, and the great shield over it
    zf = lerp(31, 24, np.clip((y + 8) / 64, 0, 1)); zt = lerp(19, 15, np.clip((y - 60) / 36, 0, 1))
    vl = np.abs(np.abs(x) * .78 - (y - 63.5) * .62) ; d = np.minimum(d, np.maximum(np.maximum(vl - 1.15, np.abs(z - zt) - 1.6), np.maximum(62 - y, y - 95)))
    rs = np.hypot(x, y - 82); d = np.minimum(d, np.maximum(rs - 8.6, np.abs(z - zt - 1.0) - 1.9)); d = np.minimum(d, np.maximum(np.abs(rs - 7.6) - 1.0, np.abs(z - zt - 1.4) - 2.3)); d = np.minimum(d, ell(x, y - 82, z - zt - 2, 3.2, 3.2, 2.6))
    # time: whole blocks are gone where the blows fell
    g = 1.0 * noise(bx * .13, by * .13, bz * .13); hole = np.minimum.reduce([ell(bx - 27, by - 138, bz, 21, 27, 26), ell(bx - 31, by - 98, bz - 14, 14, 21, 20), ell(bx - 45, by - 63, bz - 22, 17, 17, 26) , ell(bx + 45, by - 61, bz + 6, 9, 9, 22), ell(bx + 3, by - 103, bz - 20, 8, 6, 9), ell(bx - 6, by - 64, bz - 32, 10, 5, 7)]) + g * 6 + (r - .5) * 5
    d = d - relief * ss(4, .5, np.abs(d)); d = np.where(hole < 0, np.maximum(d, .5 + .02 * np.abs(hole)), d)
    d = np.maximum(d, -(np.abs(x - 9 - noise(y * .09, z * .02, 3.3 + 0 * x) * 5 - (y - 60) * .12) - ss(28, 100, y) * 1.3 - .05)*1.0) if v < 9 else d
    d = d + n1 * .8 + noise(x * .45, y * .45, z * .45) * .16
    # rock it stands on, and what fell from it
    ry = 9 * np.exp(-((x / 55) ** 4 + ((z - 4) / 44) ** 4)) - 6 + 9 * fbm(x * .035 + 9, 0 * y, z * .035, 4) + noise(x * .2, y * .2, z * .2) * 1.8; rock = (y - ry) * .7
    fx, fy = rot(x - 47, y - 4, 24); fx, fz = rot(fx, z - 34, 28); f = taper(fy * 1.0, fx + 0, fz, 7, 4.6, 8, 6, -18, 18) - relief * .7
    rub = 9 + 0 * x
    R = np.random.default_rng(3)
    for i in range(46): a = R.uniform(-.7, 2.2); L = R.uniform(1, 1.5); px, pz = np.cos(a) * 44 * L, np.sin(a) * 32 * L + 4; s = R.uniform(1.2, 3.8); m = (np.abs(x - px) < 8) & (np.abs(z - pz) < 8) & (y < 14); 
    # (rubble placed by the page as instances)
    plat = np.minimum(taper(x, y, z - 44, 17.5, 15.5, 20, 17, -9, 13.4), box(x, y - 14.2, z - 44, 16.2, .9, 17.6)); plat = np.maximum(plat, -box(x, y - 15.6, z - 44, 14.4, 1.4, 60)) - relief * .4 * ss(3, .4, np.abs(plat))
    for i in range(9): plat = np.minimum(plat, box(x, y - 13.2 - i * .0, z - 27, 11, .3 + i * 0., 6))
    solid = np.minimum(np.minimum(d, plat), np.minimum(rock, f)); return solid, gold_temple(x, y, z, v), (x, y, z)
def gold_temple(x, y, z, v): return None
def temple_gold(p):                                         # on the finished surface: where the bands of old gold lie
    x, y, z = p.T; g = np.zeros(len(p), f4); q = z - lerp(31, 24, np.clip((y + 8) / 64, 0, 1)); front = z > 8
    def band(e, w): return ss(w, w * .55, np.abs(e))
    g = np.maximum(g, band(corbel(x, y, 11.8, 48), .75) * (y > 13) * (q > -2) * front); g = np.maximum(g, band(corbel(np.abs(x) - 24, y, 5.4, 44, 1.8), .6) * (y > 12) * (q > -2) * front)
    for yy, w in ((61, .9), (100.2, .8), (113, 1.0), (57.4, .5), (131, .8), (14.2, .55)): g = np.maximum(g, band(y - yy, w))
    r = np.hypot(x, y - 82); g = np.maximum(g, np.maximum(band(r - 7.6, 1.25), np.maximum(band(r - 4.8, .4), ss(3.3, 3.0, r))) * front * (y > 62)); g = np.maximum(g, band(np.abs(x) * .78 - (y - 63.5) * .62, 1.5) * (y > 62) * (y < 95) * (z > lerp(19, 15, np.clip((y - 60) / 36, 0, 1)) + .7)); qq = np.clip((y + 8) / 64, 0, 1); g = np.maximum(g, band(np.abs(x) - lerp(41, 33, qq) - lerp(7.6, 5.6, qq) + .9, .95) * front * (y > 4) * (y < 56)); g = np.maximum(g, band(np.abs(x) - lerp(41, 33, qq) + lerp(7.6, 5.6, qq) - .9, .95) * front * (y > 4) * (y < 56)); 
    g = np.maximum(g, band(np.abs(x) - lerp(25.5, 20.5, np.clip((y - 60) / 36, 0, 1)), .55) * (y > 63) * (y < 96) * front); return np.clip(g, 0, 1)

def king(v):
    x, y, z = grid((-29, -7, -15), (30, 88, 24), v); ax = np.abs(x)
    body = taper(x, y, z, 13.5, 8.6, 9.5, 5.6, -8, 29) ; body = smin(body, ell(x, y - 21, z, 12.8, 11, 7.6), 2.5); body = smin(body, cap(x, y, z, (-9.5, 25.5, -.5), (9.5, 25.5, -.5), 5.0, 5.0), 3)
    # the cloak: heavy folds that hang from the shoulders
    fold = np.sin(np.arctan2(x, z + 14) * 34 + noise(x * .1, y * .06, z * .1) * 3) * .55 * ss(27, 10, y); cloak = taper(x, y, z + 3.2, 16.5, 10.5, 9.8, 5.4, -8, 28) + fold; body = smin(body, cloak, 1.2)
    fur = ell(x, (y - 27.5) * 1.5, z + .5, 13.2, 6.2, 8.2) + noise(x * .8, y * .35, z * .8) * .7; body = smin(body, fur, 1)
    hy = y - 37.5; hz = z - 2.6
    head = ell(x, hy, hz, 4.6, 6.2, 5.2); head = smin(head, taper(x, y, z - 1, 3.6, 3.2, 3.6, 3.2, 26, 34), 1.5)
    head = np.maximum(head, -ell(ax - 1.9, hy - .5, hz - 5.0, 1.25, .75, 1.7)); head = smin(head, box(x, hy - 1.75, hz - 4.6, 3.6, .55, .8) - .25, .5); head = smin(head, cap(x, hy, hz, (0, 1.2, 4.9), (0, -1.6, 6.2), .55, .95), .5); head = smin(head, ell(ax - 2.7, hy + 1.2, hz - 3.7, 1.3, 1.1, 1.1), .6)
    # beard: strands that run together into two plaits
    st = np.sin(x * 4.2 + noise(x * .5, y * .3, z * .5) * 3) * .22; beard = smin(ell(x, y - 32.2, z - 6.2, 4.3, 5.0, 3.0), taper(x, y - 0, z - 7.0, 1.2, 3.8, 1.3, 2.3, 17, 32), 1.5) + st; mou = smin(cap(ax, hy, hz, (.3, -2.3, 5.9), (3.6, -5.2, 4.6), .9, .5), cap(ax, hy, hz, (3.6, -5.2, 4.6), (3.9, -9, 4.9), .5, .3), .4) + st * .5
    for i in range(6): beard = smin(beard, ell(ax - 1.5, y - 24.5 + i * 1.9, z - 7.4 + i * .12, 1.15, 1.25, 1.15), .3)
    # helm: a ridge from brow to nape, and a crown of blunt teeth, some of them gone
    helm = np.maximum(ell(x, hy - 1.6, hz + .2, 5.35, 6.5, 6.0), 1.5 - hy); helm = np.minimum(helm, np.maximum(ell(x, hy - 1.6, hz + .2, .75, 7.6, 7.1), 2 - hy)); rr = np.hypot(x, hz + .2); an = np.arctan2(x, hz + .2); sec = np.round(an / .628); da = np.abs(an - sec * .628) * rr
    crown = np.maximum(np.abs(rr - 5.5) - .55, np.abs(hy - 2.4) - .8); crown = np.minimum(crown, np.maximum(ell(x, hy + .2, hz - 5.4, .55, 4.4, .9), -hy - 2.2)); chk = np.maximum(ell(ax - 4.5, hy + 2.6, hz - 1.6, .8, 4.0, 2.2), hy - 2)
    d = np.minimum.reduce([smin(body, head, .8), smin(beard, mou, .3), helm, crown, chk])
    # the sword he raised, broken off high up; the shield that sank with him
    hx_, by_ = rot(x - 17.5, y - 52, -9); hz_ = z - 5.5
    blade = np.maximum(np.maximum(np.abs(hx_) * .32 + np.abs(hz_) - .78, np.abs(hx_) - 2.35 + (by_ - 4) * .022), np.maximum(4 - by_, by_ - 33 - noise(x * .9, y * .5, z * .9) * 1.2 - hx_ * 1.4)); blade = np.maximum(blade, -np.maximum(np.maximum(np.abs(hx_) - .5, .42 - np.abs(hz_)), by_ - 26))
    sw = np.minimum.reduce([blade, box(hx_, by_ - 3.4 - np.abs(hx_) * .1, hz_, 5.6, .8, 1.0), cap(hx_, by_, hz_, (0, -4.2, 0), (0, 3, 0), .8, .8), ell(hx_, by_ + 5.2, hz_, 1.6, 1.4, 1.3)])
    R = np.minimum(smin(cap(x, y, z, (11.3, 26, -.5), (18.6, 36.5, 2.5), 4.1, 3.0), cap(x, y, z, (18.6, 36.5, 2.5), (17.6, 49.5, 5.4), 3.0, 1.9), 1.2), taper(*rot(x - 18.2, y - 42.5, 5), z - 4, 3.2, 2.9, 3.2, 2.9, -4, 4) - .2)
    hands = 9 + 0 * x
    for i in range(4): hands = np.minimum(hands, cap(hx_, by_, hz_, (-1.3, -2.2 + i * 1.15, 1.2), (1.5, -2.0 + i * 1.15, 1.1 - .3 * (i % 2)), .66, .62))
    hands = smin(hands, ell(hx_, by_, hz_ + .3, 1.9, 2.7, 1.6), .4)
    qx, qz = rot(x + 13.5, z - 9.5, 24); qy, qz = rot(y - 9, qz, 14); rd = np.hypot(qx, qy); sh = np.maximum(rd - 12, np.abs(qz + rd * rd * .012 - .6) - .8); sh = np.minimum(sh, np.maximum(np.abs(rd - 11.4) - .75, np.abs(qz + 1.1) - 1.2)); sh = np.minimum(sh, ell(qx, qy, qz - .8, 3.3, 3.3, 2.2)); sh = np.maximum(sh, -(np.hypot(qx - 9, qy - 9.5) - 5.2 - noise(qx * .7, qy * .7, qz * .7) * 1.6)); Ls = smin(cap(x, y, z, (-11.3, 25.5, -.5), (-15.2, 14, 4), 3.8, 3.0), cap(x, y, z, (-15.2, 14, 4), (-13, 9, 8), 2.8, 2), 1)
    d = np.minimum.reduce([d, sw, R, Ls, hands, sh])
    # age: courses, chips, a shoulder and part of the helm gone, a crack through the chest
    c, bx, by, bz, r = blocks(x, y, z, 3.4, 5.2, 9); d = d - (r - .5) * .10; hole = np.minimum.reduce([ell(x + 5.8, y - 46, z + 2, 4, 5, 5), ell(x - 16, y - 4, z - 9, 5, 7, 6)]) + noise(x * .35, y * .35, z * .35) * 2.6; d = np.maximum(d, -hole * .8)
    cr = np.abs(x + 4 - (y - 14) * .35 - fbm(y * .22, z * .1, 0 * x, 3) * 5) - .16 * ss(2, 9, y) * ss(29, 20, y); d = np.maximum(d, -np.maximum(cr, -2.5 - d)); d = d + fbm(x * .22, y * .22, z * .22, 3) * .42 + noise(x * 1.1, y * 1.1, z * 1.1) * .07
    d = np.minimum(d, (y - (-3.5 + 3.2 * np.exp(-((x / 17) ** 2 + (z / 14) ** 2)) + 3 * fbm(x * .12, 0 * y, z * .12, 3))) * .7); return d, None, (x, y, z)
def king_gold(p):
    x, y, z = p.T; hy, hz = y - 37.5, z - 2.4; rr = np.hypot(x, hz); g = ss(.95, .75, np.abs(hy - 2.4)) * (rr > 5.45) * (np.abs(x) < 6.5); hx_, by_ = rot(x - 17.5, y - 52, -9); g = np.maximum(g, (np.abs(by_ - 3.6) < 1.1) * (np.abs(hx_) < 6)); g = np.maximum(g, (np.abs(hx_) < 2) * (by_ > -7) * (by_ < -3.4)); qx, qz = rot(x + 13.5, z - 9.5, 24); qy, qz = rot(y - 9, qz, 14); rd = np.hypot(qx, qy); g = np.maximum(g, (qz > -2.5) * (z > 4) * np.maximum(rd < 3.2, np.maximum(np.abs(rd - 11.4) < .8, np.abs(rd - 7.2) < .35))); return np.clip(g, 0, 1).astype(f4)

def way(v, kind):                                            # one pier with half a span on each side, 24 m
    x, y, z = grid((-12.6, -9, -9.5), (12.6, 21, 9.5), v); ax, az = np.abs(x), np.abs(z); c, bx, by, bz, r = blocks(x, y, z, 1.7, 3.1, 2 + kind); rel = (r - .5) * .3
    pier = np.minimum(taper(x, y, z, 4.6, 3.1, 8.4, 6.6, -9, 8.6), taper(x, y, z, 5.6, 4.6, 9.2, 8.4, -9, 1.6)); pier = np.minimum(pier, box(x, y - 9.4, z, 4.3, .8, 7.3))
    deck = box(x, y - 12, z, 12, 1.55, 6.9); 
    for i in range(3): deck = np.minimum(deck, box(x, y - 10.3 + i * .95 - .4, z, 7.6 - i * 1.4, .5, 6.3))
    deck = np.minimum(deck, box(x, y - 11.1, z, 12, .45, 7.4)); par = np.maximum(np.abs(az - 6.6) - .75, np.maximum(np.abs(y - 14.4) - 1.0, ax - 11.7)); par = np.maximum(par, -(np.abs(ax - 7.2) - .25)); par = np.minimum(par, np.maximum(np.abs(az - 6.6) - .95, np.maximum(np.abs(y - 15.55) - .22, ax - 11.4)))
    post = taper(x, y, az - 6.7, 1.75, 1.35, 1.6, 1.25, 12, 18); post = np.minimum(post, box(x, y - 18.2, az - 6.7, 1.65, .4, 1.5)); d = np.minimum.reduce([pier, deck, par, post]); d = d - rel * ss(1.5, .2, np.abs(d))
    if kind: 
        cut = np.where(by > 8, bx - (-1.5 if kind == 1 else -9.5) + noise(bx * .4, by * .3, bz * .3) * 4 + (r - .5) * 3 - (14 - by) * .7, -9) if kind == 1 else by - 6.5 + noise(bx * .4, by * .3, bz * .3) * 3 + (r - .5) * 3; d = np.where(cut > 0, np.maximum(d, .3), d)
    d = d + fbm(x * .4, y * .4, z * .4, 3) * .22; rock = y + 4.5 - 4 * np.exp(-(x*x/60 + z*z/110)) - fbm(x * .2, 0 * y, z * .2, 3) * 3; return np.minimum(d, rock * .7), None, (x, y, z)
def way_gold(p): x, y, z = p.T; az = np.abs(z); g = ss(.34, .2, np.abs(y - 11.1)) * (az > 6.9); g = np.maximum(g, ss(.35, .25, np.abs(y - 18.2)) * (np.abs(x) < 2) * (az > 5)); g = np.maximum(g, (ss(1.0, .85, np.abs(np.abs(x) + np.abs(y - 15.6) * .9)) * (az > 7.6))); return np.clip(g, 0, 1).astype(f4)

def nets(d, X, v):                                           # surface nets, vectorised
    s = d < 0; nx, ny, nz = s.shape; cnt = np.zeros((nx-1, ny-1, nz-1), np.uint8); P = np.zeros((3, nx-1, ny-1, nz-1), f4); cr = np.zeros_like(cnt)
    C = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]; at = lambda a, c: a[c[0]:nx-1+c[0], c[1]:ny-1+c[1], c[2]:nz-1+c[2]]; allc = sum(at(s, c).astype(np.uint8) for c in C); act = (allc > 0) & (allc < 8); idx = np.nonzero(act); n = len(idx[0]); pos = np.zeros((n, 3)); w = np.zeros(n); vals = {c: d[idx[0]+c[0], idx[1]+c[1], idx[2]+c[2]] for c in C}
    for a in C:
        for ax in range(3):
            if a[ax]: continue
            b = list(a); b[ax] = 1; b = tuple(b); m = (vals[a] < 0) != (vals[b] < 0); t = np.where(m, vals[a] / np.where(m, vals[a] - vals[b], 1), 0); q = np.array(a, float) + 0; e = np.tile(q, (n, 1)); e[:, ax] = t; pos += e * m[:, None]; w += m
    pos /= w[:, None]; org = np.array([X[0][0,0,0], X[1][0,0,0], X[2][0,0,0]]); p = (np.stack(idx, 1) + pos) * v + org; vid = -np.ones(act.shape, np.int64); vid[idx] = np.arange(n); F = []
    for ax in range(3):
        o = [0, 0, 0]; o[ax] = 1; a = s[:nx-o[0], :ny-o[1], :nz-o[2]]; b = s[o[0]:, o[1]:, o[2]:]; m = a != b; i, j, k = np.nonzero(m); up = a[i, j, k]; u, w_ = [q for q in range(3) if q != ax]; I = np.stack([i, j, k], 1); ok = (I[:, u] > 0) & (I[:, w_] > 0) & (I[:, u] < act.shape[u]) & (I[:, w_] < act.shape[w_]); I = I[ok]; up = up[ok]
        def g(du, dw): J = I.copy(); J[:, u] -= du; J[:, w_] -= dw; return vid[J[:, 0], J[:, 1], J[:, 2]]
        A, B, C_, D = g(1, 1), g(0, 1), g(0, 0), g(1, 0); fl = up if ax != 1 else ~up; q1 = np.where(fl[:, None], np.stack([A, B, C_, A, C_, D], 1), np.stack([A, C_, B, A, D, C_], 1)); F.append(q1)
    return p.astype(f4), np.concatenate(F).reshape(-1, 3)
def tri(d, X, v, p):
    org = np.array([X[0][0,0,0], X[1][0,0,0], X[2][0,0,0]]); q = (p - org) / v; q = np.clip(q, 0, np.array(d.shape) - 1.001); i = q.astype(int); f = q - i; r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + d[i[:,0]+a, i[:,1]+b, i[:,2]+c] * (f[:,0] if a else 1-f[:,0]) * (f[:,1] if b else 1-f[:,1]) * (f[:,2] if c else 1-f[:,2])
    return r
def part(a):                                                # one block of the volume: looked at coarsely first, worked out only if the surface may pass there
    global WIN
    name, w, B, v = a; fn = JOBS[name][0]; WIN = [(s, min(s + B + 1, n), 6) for s, n in zip(*w)]; c = fn(v)[0]
    if np.abs(c).min() > 6 * v * 1.9 + 1.2: return w[0], None, float(c.flat[0])
    WIN = [(s, min(s + B + 1, n), 1) for s, n in zip(*w)]; return w[0], fn(v)[0].astype(f4), 0
def volume(name, fn, v):
    global WIN
    from multiprocessing import Pool
    WIN = 'ask'
    try: fn(v)
    except StopIteration: pass
    n, o = BOX; B = 48; J = [(name, ((i, j, k), n), B, v) for i in range(0, n[0] - 1, B) for j in range(0, n[1] - 1, B) for k in range(0, n[2] - 1, B)]; d = np.zeros(n, f4)
    with Pool(8) as P:
        for (i, j, k), a, f in P.imap_unordered(part, J, 4): d[i:i+B+1, j:j+B+1, k:k+B+1] = f if a is None else a
    return d, [np.array(q, f4).reshape(1, 1, 1) for q in o]
def main_piece(p, F):
    l = np.arange(len(p)); 
    for _ in range(400):
        m = np.minimum.reduce([l[F[:, 0]], l[F[:, 1]], l[F[:, 2]]]); n = l.copy(); 
        for i in range(3): np.minimum.at(n, F[:, i], m)
        n = n[n]; n = n[n]
        if (n == l).all(): break
        l = n
    u, c = np.unique(l, return_counts=True); k = l == u[c.argmax()]; r = np.cumsum(k) - 1; F = F[k[F[:, 0]]]; return p[k], r[F]
def out(name, fn, gold, v, dirn):
    t = time.time(); d, X = volume(name, fn, v); p, F = nets(d, X, v); p, F = main_piece(p, F); a, b, c = (p[F[:, i]] for i in range(3)); fnn = np.cross(b - a, c - a); N = np.zeros_like(p)
    for i in range(3): 
        for k in range(3): N[:, k] += np.bincount(F[:, i], fnn[:, k], len(p)).astype(f4)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    g = sum(np.sign(tri(d, X, v, p + N * v * 1.5)) for _ in (0,)); 
    if g.mean() < 0: N = -N; F = F[:, ::-1]
    ao = np.ones(len(p)); 
    for k, w in ((1.5, .5), (3.5, .3), (8, .22)): L = k * v * (.45 / v) ; ao -= w * np.clip(1 - tri(d, X, v, p + N * L) / L, 0, 1)
    G = gold(p) if gold else np.zeros(len(p)); lo = p.min(0); sc = (p.max(0) - lo).max() / 65535; nv = len(p); 
    with open(f'{dirn}/{name}.bin', 'wb') as f:
        f.write(struct.pack('<II4f', nv, F.size, *lo, sc)); f.write(np.round((p - lo) / sc).astype('<u2').tobytes()); f.write(b'\0' * (-(nv * 6) % 4)); rec = np.zeros((nv, 8), np.int16); q = np.zeros((nv, 4), np.int8); q[:, :3] = np.round(N * 127); f.write(q.tobytes()); e = np.zeros((nv, 4), np.uint8); e[:, 0] = np.clip(G, 0, 1) * 255; e[:, 1] = np.clip(ao, 0, 1) * 255; f.write(e.tobytes()); f.write(F.astype('<u4').tobytes())
    print(name, nv, len(F), 'size', p.min(0).round(1), p.max(0).round(1), f'{time.time()-t:.1f}s'); return p, N, F, G, ao
JOBS = { 'temple': (temple, temple_gold, .5), 'king': (king, king_gold, .24), 'way': (lambda v: way(v, 0), way_gold, .2), 'way2': (lambda v: way(v, 1), way_gold, .2), 'way3': (lambda v: way(v, 2), way_gold, .22) }
def peek(p, N, G, ao, file, yaw=20):                         # a quick look without a GPU: points, lit
    from PIL import Image
    a = np.radians(yaw); x = p[:, 0] * np.cos(a) - p[:, 2] * np.sin(a); z = p[:, 0] * np.sin(a) + p[:, 2] * np.cos(a); y = p[:, 1]; S = 900 / max(np.ptp(x), np.ptp(y)); u = ((x - x.min()) * S).astype(int); w = ((y.max() - y) * S).astype(int); L = np.clip(N @ np.array([-.6, .5, .5]), 0, 1) * .8 + .2 * ao; o = np.argsort(z); im = np.zeros((w.max() + 3, u.max() + 3, 3)); col = L[:, None] * np.where(G[:, None] > .5, [[1, .75, .3]], [[.8, .85, .9]]) * (.35 + .65 * ao[:, None])
    for dx in (0, 1):
        for dy in (0, 1): im[w[o] + dy, u[o] + dx] = col[o]
    Image.fromarray((np.clip(im, 0, 1) ** .7 * 255).astype(np.uint8)).save(file)
if __name__ == '__main__':
    for n in sys.argv[2:] or JOBS: r = out(n, *JOBS[n], sys.argv[1]); peek(r[0], r[1], r[3], r[4], f'/tmp/claude-1000/s/548281535221/scratchpad/out/{n}.png')
