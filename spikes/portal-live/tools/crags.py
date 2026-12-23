# The great walls round the lake, sculpted: a 3D field (tiers of the old wall map, broken by buttresses, joints and beds)
# -> surface nets -> what no eye of ours can see is cut away -> thinned by how big it looks -> occlusion baked -> geo/crag.bin
# python crags.py <cell m> <triangles> [out]      (numpy, numba, scipy, opencv, fast_simplification)
import sys, os, time, struct, math, numpy as np, cv2
from numba import njit, prange
from scipy import ndimage as nd
import crags_land as K
from crags_land import ss, fm
J = dict(fastmath=True, cache=True)
X0, Z0, Y0, X1, Z1, Y1 = -1150., -1100., -8., 700., 520., 340.
C2 = 2.; NX, NZ = int((X1 - X0) / C2), int((Z1 - Z0) / C2); EYE = (62., 58., 185.)
FX, FZ, FW, LIP = 40., -226., 7., 116.                    # the high fall: its axis, back wall, half width, lip
STRIP = ((41., -208., 40., -125.), (40., -125., 26.6, -74.))

@njit(**J)
def ih(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 1440662683 + s * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; n = ((n ^ (n >> 15)) * 2246822519) & 0xffffffff; return n ^ (n >> 16)
@njit(**J)
def nz(x, y, z, s):
    i = math.floor(x); j = math.floor(y); k = math.floor(z); u = x - i; v = y - j; w = z - k; u = u*u*(3-2*u); v = v*v*(3-2*v); w = w*w*(3-2*w); r = 0.
    for a in range(2):
        for b in range(2):
            for c in range(2): r += ih(i+a, j+b, k+c, s) / 4294967296. * (u if a else 1-u) * (v if b else 1-v) * (w if c else 1-w)
    return r * 2 - 1
@njit(**J)
def cell(x, y, z, sx, sy, sz, s):
    # which joint block a point is in: its number, and where in it the point lies
    x /= sx; y /= sy; z /= sz; i = math.floor(x); j = math.floor(y); k = math.floor(z); m = 9.; bh = 0; bx = by = bz = 0.
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                h = ih(i+a, j+b, k+c, s); dx = x - i - a - .12 - (h & 1023) / 1023. * .76; dy = y - j - b - .12 - ((h >> 10) & 1023) / 1023. * .76; dz = z - k - c - .12 - ((h >> 20) & 1023) / 1023. * .76; d = dx*dx + dy*dy + dz*dz
                if d < m: m = d; bh = h; bx = dx; by = dy; bz = dz
    h = ((bh ^ (bh >> 11)) * 2654435761) & 0xffffffff; h ^= h >> 15; return h, bx, by, bz
@njit(**J)
def facet(h, dx, dy, dz, a, t):                             # a block stands out or is gone, and its face leans its own way
    return ((h & 255) / 127.5 - 1) * a + ((((h >> 8) & 255) / 127.5 - 1) * dx + (((h >> 16) & 255) / 127.5 - 1.25) * dy * .9 + (((h >> 24) & 255) / 127.5 - 1) * dz) * t
@njit(**J)
def bil(M, x, z):
    u = min(max((x - X0) / C2 - .5, 0.), NX - 1.01); v = min(max((z - Z0) / C2 - .5, 0.), NZ - 1.01); i = int(u); j = int(v); f = u - i; g = v - j; return (M[j, i] * (1-f) + M[j, i+1] * f) * (1-g) + (M[j+1, i] * (1-f) + M[j+1, i+1] * f) * g
@njit(**J)
def brook(zz): s = zz / 14.5; k = min(s, 8.); return FX - .05 * zz + 3.6 * math.sin(zz / 17.) * ss(4., 30., zz), LIP + 7.4 * (math.floor(k) + ss(.45, .95, k - math.floor(k))) + max(s - 8., 0.) * 2.4    # x and height of the stream's bed, so far back from the lip
@njit(**J)
def field(x, y, z, L, D1, D2, D3, T1, T2, T3, W, HC):
    l = bil(L, x, z); d1 = bil(D1, x, z)
    if d1 > 60: return max(y - l + 6, .5)
    wm = bil(W, x, z)                                       # 1 near the high fall: calmer rock
    dip = x * .05 - z * .035; h1, ax, ay, az = cell(x + y * .10, y + dip, z - y * .06, 47., 120., 47., 11); h2, bx, by, bz = cell(x - y * .07, y + dip * 1.4, z + y * .05, 18., 42., 18., 12); h3, cx, cy, cz = cell(x + y * .04, y + dip, z, 8., 15., 8., 13); h4, ex, ey, ez = cell(x, y + dip, z, 3.8, 5., 3.8, 14)
    n = nz(x / 74. + y * .0014, y / 400., z / 74., 3); rib = 30 * abs(n) ** .7 - 8; n2 = nz(x / 25. - y * .002, y / 190., z / 25., 4); rib += 9.5 * abs(n2) ** .7 - 3.4
    br = ss(-.12, .30, nz(x / 58., y / 44., z / 58., 31)); bb = ss(-.1, .35, nz(x / 90., y / 30., z / 90., 32))       # where the face is shattered, where it is whole; where the beds show
    # beds: hard ones stand out over soft ones; every great block has slipped a little against the next
    yb = y + dip + ((h1 >> 5) & 255) / 255. * 16 + nz(x * .02, y * .02, z * .02, 5) * 4; b = yb / 13.; bi = math.floor(b); bf = b - bi; hb = ih(int(bi), 1, 2, 9); cut = .35 + (hb & 255) / 255. * .5; bed = (((hb >> 8) & 255) / 255. - .3) * 4.2 if bf < cut else -(((hb >> 16) & 255) / 255.) * 2.6
    o = rib + facet(h1, ax, ay, az, 9., 13.) + facet(h2, bx, by, bz, 3.4, 6.) * (.55 + .45 * br) + facet(h3, cx, cy, cz, 1.5, 2.6) * (.3 + .7 * br) + facet(h4, ex, ey, ez, .6, 1.) * (.15 + .85 * br) + bed * (.12 + .88 * bb)
    o = (o + 4.) * (1 - .5 * wm); q = ((h1 >> 12) & 255) / 127.5 - 1; q2 = ((h2 >> 12) & 255) / 127.5 - 1; hj = (q * 9 + q2 * 4.5 + ((h3 >> 12) & 255) / 127.5 * 1.2) * (1 - .8 * wm)
    f = 1e9
    for k in range(3):
        if k == 0: d = d1; t = bil(T1, x, z); y0 = l
        elif k == 1: d = bil(D2, x, z); t = bil(T2, x, z); y0 = l + 55
        else: d = bil(D3, x, z); t = bil(T3, x, z); y0 = l + 115
        a = max(y - y0, 0.); st = 41.; s = a / st + q * .7; sb = (math.floor(s) + ss(.0, .10, s - math.floor(s)) - q * .7) * st     # the lean goes up in steps: that is what holds the snow
        w = d + (a * .035 + max(sb, 0.) * .20) * (1 - .8 * wm) - o; jag = hj * ss(-55., -4., -abs(d)) if k == 0 else hj * 1.5
        c = (y - t - jag * ss(-1., 9., -w)) * .75; f = min(f, max(w * .92, c))
    if wm > .01:                                            # the chimney of the high fall
        u = x - FX - nz(y / 30., 1.5, 2.5, 6) * 1.6; r = (facet(h3, cx, cy, cz, .5, 1.0) + facet(h4, ex, ey, ez, .35, .7)); zb = FZ - ss(60., 112., y) * 1.6 + (2.4 if y < 88 + r * 3 else 0.) - ss(66., 50., y) * 3.4; wd = FW + (z - zb) * .16 + r * 1.2 + ss(100., 122., y) * 2.5 + ss(68., 50., y) * 4.5   # hollowed out where it lands
        f = max(f, -max(abs(u) - wd, zb + r - z)) if y > l - 9 else f
    zz = FZ + 3 - z
    if 0. < zz < 190. and abs(x - FX) < 60:                 # the hanging valley it comes out of: a stepped bed climbing back from the lip, open enough to look into
        bx_, yb = brook(zz); up = max(abs(x - bx_) - 3.4 - .02 * zz - max(y - yb, 0.) * (.62 + .22 * nz(x / 30., y / 20., z / 30., 8)) + facet(h3, cx, cy, cz, .7, 1.2) + facet(h2, bx, by, bz, 1.0, 1.6), yb + facet(h4, ex, ey, ez, .5, .8) - y); f = max(f, -max(up, zz - 186))
    f = min(f, max((y - bil(HC, x, z) - 1.6) * .6, -9.))   # never thinner than the core in js/world/land.js
    if d1 > -6:                                             # broken rock at the foot, in fans under the gullies
        fan = nz(x / 34., .5, z / 34., 7); t = (14 + 16 * fan) - max(d1 + 4, 0.) * .62 - max(rib - 4, 0.) * .4; sm = 1e9
        for p in STRIP: sm = min(sm, K.sg(x, z, *p))
        t = t * ss(11., 26., sm) - (1 - ss(11., 26., sm)) * 6; q = math.hypot(x - FX, z + 211.); ring = math.exp(-((q - 14.5) / 4.) ** 2) * (1 - ss(-209., -204., z) * ss(11., 7., abs(x - FX))) * (1.5 + ((h3 >> 3) & 255) / 255. * 5.); t = max(t, ring - .6) if ring > .7 else t; bl = (((h4 & 255) / 255.) ** 2 * 2.6 + ((h3 & 255) / 255.) ** 3 * 3.6 - (ex * ex + ez * ez) * 1.2) * ss(0., 3., t); f = min(f, (y - l - min(t, 26.) - bl) * .8)
    return f
@njit(parallel=True, **J)
def block(xs, ys, zs, L, D1, D2, D3, T1, T2, T3, W, HC):
    o = np.empty((len(xs), len(ys), len(zs)), np.float32)
    for i in prange(len(xs)):
        for k in range(len(zs)):
            for j in range(len(ys)): o[i, j, k] = field(xs[i], ys[j], zs[k], L, D1, D2, D3, T1, T2, T3, W, HC)
    return o
@njit(**J)
def nets(d, i0, j0, k0, v, NY, NZz):
    n = d.shape[0] - 1; V = []; K_ = []; Q = []; key = lambda a, b, c: ((i0 + a) * NY + (j0 + b)) * NZz + (k0 + c)
    for i in range(n):
        for j in range(d.shape[1] - 1):
            for k in range(d.shape[2] - 1):
                m = 0; sx = sy = sz = 0.; c = 0
                for a in range(2):
                    for b in range(2):
                        p = d[i, j+a, k+b]; q = d[i+1, j+a, k+b]
                        if (p < 0) != (q < 0): sx += p / (p - q); sy += a; sz += b; c += 1
                        p = d[i+a, j, k+b]; q = d[i+a, j+1, k+b]
                        if (p < 0) != (q < 0): sy += p / (p - q); sx += a; sz += b; c += 1
                        p = d[i+a, j+b, k]; q = d[i+a, j+b, k+1]
                        if (p < 0) != (q < 0): sz += p / (p - q); sx += a; sy += b; c += 1
                if c == 0: continue
                V.append((X0 + (i0 + i + sx / c) * v, Y0 + (j0 + j + sy / c) * v, Z0 + (k0 + k + sz / c) * v)); K_.append(key(i, j, k)); s = d[i, j, k] < 0
                if (d[i+1, j, k] < 0) != s: q = (key(i, j, k), key(i, j, k-1), key(i, j-1, k-1), key(i, j-1, k)); Q.append(q if not s else (q[3], q[2], q[1], q[0]))
                if (d[i, j+1, k] < 0) != s: q = (key(i, j, k), key(i-1, j, k), key(i-1, j, k-1), key(i, j, k-1)); Q.append(q if not s else (q[3], q[2], q[1], q[0]))
                if (d[i, j, k+1] < 0) != s: q = (key(i, j, k), key(i, j-1, k), key(i-1, j-1, k), key(i-1, j, k)); Q.append(q if not s else (q[3], q[2], q[1], q[0]))
    return V, K_, Q
def smooth_sd(m, sig): m = m.astype(np.uint8); d = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) - cv2.distanceTransform(m, cv2.DIST_L2, 5); return cv2.GaussianBlur(d * C2, (0, 0), sig).astype(np.float32)
@njit(parallel=True, **J)
def tops(L, D1, D2, D3, W):
    o = np.zeros((3, NZ, NX), np.float32)
    for j in prange(NZ):
        for i in range(NX):
            x = X0 + (i + .5) * C2; z = Z0 + (j + .5) * C2; l = L[j, i]; dx = x - EYE[0]; dz = z - EYE[2]; r = math.hypot(dx, dz); az = math.degrees(math.atan2(dx, -dz)); nn = fm(x * .013, z * .013, 4)
            rg = 1 - abs(nz(x / 105., 7.5, z / 105., 21)); rg2 = 1 - abs(nz(x / 44., 3.5, z / 44., 22)); horn = rg ** 4 * 46 + rg2 ** 3 * 17 - 22
            # how high the skyline may stand, seen from the summit, by bearing
            e = np.interp(az, np.array([-180., -75, -60, -54, -49, -36, -31, -26, -20, -15, -11, -7, -3, 1, 6, 12, 25, 60, 180]), np.array([17., 17, 18, 14, 4, 3, 6.5, 9.0, 11.8, 9.4, 8.6, 7.4, 7.9, 8.8, 9.6, 12.4, 15, 16, 16])); cap = EYE[1] + r * math.tan(math.radians(e))
            for k in range(3):
                d = (D1, D2, D3)[k][j, i]; t = l + (60., 124., 178.)[k] + nn * (16, 22, 30)[k] + min(max(-d, 0.), 150.) * (.10, .14, .22)[k] + horn * (.35, .8, 1.35)[k] * ss(3., 26., -d); t = cap + (t - cap) * .42 if t > cap else t
                w = math.exp(-((x - 50) / 95.) ** 4 - ((z + 305) / 125.) ** 4)
                if k == 0: t += (142 + nn * 22 + max(-226 - z, 0.) * .36 + (x - 40) * (.10 if x > 40 else .06) + (rg2 ** 3 - .4) * 9 - t) * w
                o[k, j, i] = t
    return o
def core(L, F, X, Z):                                       # as land() has it
    f = F - .11; b0 = np.clip((f - .222) / .058, 0, 1); s3 = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((f - a) / (b - a), 0, 1)); b = 62 * b0 * (2 - b0) + 66 * s3(.40, .47) + 60 * s3(.60, .68) + 40 * f; return cv2.dilate(np.where(b > 0, L + np.maximum(b * .78 - 9, 0), -99).astype(np.float32), np.ones((7, 7)))
def plan():
    L, F, B, H, SH = K.maps(X0, Z0, C2, NX, NZ); xs = X0 + (np.arange(NX) + .5) * C2; zs = Z0 + (np.arange(NZ) + .5) * C2; X, Z = np.meshgrid(xs, zs); F0 = F.copy(); F[(np.hypot(X - 62, Z - 185) < 130)] = 0
    D = [smooth_sd(F > t, s) for t, s in ((.245, 2.2), (.435, 2.5), (.64, 3))]; q = np.maximum(np.abs(X - 66) - 74, np.abs(Z + 304 - (X - 40) * .10) - 90); q = q + cv2.GaussianBlur(np.random.default_rng(5).standard_normal(q.shape).astype(np.float32), (0, 0), 9) * 260; W = np.clip(1.35 - np.hypot(np.maximum(np.abs(X - 40) - 9, 0), np.maximum(np.abs(Z + 232) - 22, 0)) / 17, 0, 1); W = (W * W * (3 - 2 * W)).astype(np.float32)
    D[0] = np.minimum(D[0], cv2.GaussianBlur(q.astype(np.float32), (0, 0), 3)); 
    for i, m in ((1, 30), (2, 70)): D[i] = np.maximum(D[i], cv2.GaussianBlur((m - np.hypot(np.maximum(np.abs(X - 40) - 14, 0), Z + 226) * 1.).astype(np.float32), (0, 0), 3))
    D = [d.astype(np.float32) for d in D]; T = tops(L, *D, W); return L.astype(np.float32), *D, T[0], T[1], T[2], W, core(L, F0, X, Z)
def sculpt(v, M, inside=None, B=40):
    n = [int((b - a) / v) for a, b in ((X0, X1), (Y0, Y1), (Z0, Z1))]; NY, NZz = n[1] + 4, n[2] + 4; V, KK, Q = [], [], []; t = time.time(); L, D1 = M[0], M[1]; na = 0
    for i in range(1, n[0], B):
        for k in range(1, n[2], B):
            if inside is not None and not inside(X0 + (i + B / 2) * v, Z0 + (k + B / 2) * v, B * v): continue
            a, b = int((i * v) / C2), int((k * v) / C2); e = int(B * v / C2) + 2
            if D1[b:b+e, a:a+e].min() > 48: continue
            y0 = L[b:b+e, a:a+e].min() - 8; y1 = max(M[m][b:b+e, a:a+e].max() for m in (4, 5, 6)) + 40
            for j in range(1, n[1], B):
                yy = Y0 + j * v
                if yy + B * v < y0 or yy > y1: continue
                f = lambda s: [np.arange(q, q + B + 2, s, dtype=np.float64) * v + o for q, o in ((i, X0), (j, Y0), (k, Z0))]
                c = block(*f(5), *M)
                if np.abs(c).min() > 7 * v + 5 and (c.min() > 0 or c.max() < 0): continue
                xs_, ys_, zs_ = f(1); m1, m2 = int(round(8 / v)), int(round(17 / v)); pad = lambda q, a, b: np.concatenate([q[0] - np.arange(a, 0, -1) * v, q, q[-1] + np.arange(1, b + 1) * v]); h = max(1, int(round(3.4 / v))); d = block(pad(xs_, 2 * h, 2 * h), pad(ys_, m2, 0), pad(zs_, 2 * h, 2 * h), *M); w = (2 * h + 1, 1, 2 * h + 1); d = np.maximum(d, nd.minimum_filter(nd.maximum_filter(d, w), w) - 2.8)[2*h:-2*h, :, 2*h:-2*h]; d = np.maximum(np.maximum(d[:, m2:], d[:, m2-m1:-m1] - 1.2), d[:, :-m2] - 2.8); na += 1      # nothing leans out further than rock can
                if d.min() > 0 or d.max() < 0: continue
                a_, b_, c_ = nets(d, i, j, k, v, NY, NZz)
                if a_: V.append(np.array(a_, np.float32)); KK.append(np.array(b_, np.int64))
                if c_: Q.append(np.array(c_, np.int64))
    V = np.concatenate(V); KK = np.concatenate(KK); Q = np.concatenate(Q); o = np.argsort(KK, kind='stable'); KK = KK[o]; V = V[o]; u = np.r_[True, KK[1:] != KK[:-1]]; KK = KK[u]; V = V[u]; ix = np.searchsorted(KK, Q).clip(0, len(KK) - 1); ok = (KK[ix] == Q).all(1); ix = ix[ok]; F = np.concatenate([ix[:, [0, 1, 2]], ix[:, [0, 2, 3]]]); print('sculpt', v, na, 'blocks', len(V), len(F), round(time.time() - t, 1), 's', flush=True); return V, F
def pack(V, F, keep):
    F = F[keep]; u = np.zeros(len(V), bool); u[F.ravel()] = True; r = np.cumsum(u) - 1; return V[u], r[F], u
def eyes():
    E = [(0, 130, 70), (45, 165, -60), (62, 58, 185), (55, 57, 178), (69, 59, 190)]; R = np.random.default_rng(4)
    for x, z in ((-60, 40), (-20, -10), (-110, 60), (-185, -60), (-250, -120), (-120, -150), (-60, -190), (-330, -260), (10, 60), (100, 20), (60, -90), (-420, -360), (-30, 130), (0, -120)):
        for y in (6, 40, 110) if x > -300 else (12, 70): E.append((x, y + 25 * (x > 20), z))
    return np.array(E, np.float32)
def seen(V, F, res=760):                                   # points thrown into a depth map round each eye
    s = np.zeros(len(V), bool)
    for e in eyes():
        p = V - e; r = np.linalg.norm(p, axis=1); az = np.arctan2(p[:, 0], -p[:, 2]); el = np.arcsin(p[:, 1] / r); w = int(res * 6.2832 / 2); hN = res; u = ((az / 6.28319 + .5) * (w - 1)).astype(np.int32); v = ((el / 3.14159 + .5) * (hN * 1.0 - 1)).astype(np.int32); g = np.full(w * hN, 1e9, np.float32); np.minimum.at(g, v * w + u, r); g = g.reshape(hN, w); g = cv2.dilate(cv2.erode(g, np.ones((5, 5))), np.ones((3, 3))); s |= r < g[v, u] * 1.02 + 3
    k = s[F].any(1)
    for _ in range(2): s[F[k].ravel()] = True; k = s[F].any(1)
    return k
def grounded(V, F, M):                                      # nothing hangs in the air
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    xi = ((V[:, 0] - X0) / C2).astype(int).clip(0, NX - 1); zi = ((V[:, 2] - Z0) / C2).astype(int).clip(0, NZ - 1); nc, lb = cc(coo_matrix((np.ones(len(F) * 2, np.int8), (F[:, [0, 1]].ravel(), F[:, [1, 2]].ravel())), shape=(len(V),) * 2), False); m = np.full(nc, 1e9); np.minimum.at(m, lb, V[:, 1] - M[0][zi, xi]); return (m[lb] < 6) & (np.bincount(lb)[lb] > 60)
LC = np.array([-20., 40., 110.]); LR = 170.
def sane(V, F, m):                                          # the thinning leaves a few wild ones
    a, b, c = (V[F[:, i]] for i in range(3)); e = np.maximum.reduce([np.linalg.norm(a - b, axis=1), np.linalg.norm(b - c, axis=1), np.linalg.norm(c - a, axis=1)]); k = np.isfinite(e) & (e < m) & (np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-4); return pack(V, F, k)[:2]
def warp(p): d = p - LC; r = np.linalg.norm(d, axis=1, keepdims=True); return d / r * np.log1p(r / LR)
def unwarp(q): r = np.linalg.norm(q, axis=1, keepdims=True); return q / r * (np.expm1(r) * LR) + LC
def thin(V, F, n):
    import fast_simplification as fs
    q = warp(V.astype(np.float64)); p, f = fs.simplify((q * 1000).astype(np.float32), F.astype(np.int32), target_count=n, agg=7); return unwarp(p.astype(np.float64) / 1000).astype(np.float32), f
@njit(parallel=True, **J)
def occupied(L, D1, D2, D3, T1, T2, T3, W, HC, v, n0, n1, n2):
    o = np.zeros((n0, n1, n2), np.uint8)
    for i in prange(n0):
        for k in range(n2):
            x = X0 + (i + .5) * v; z = Z0 + (k + .5) * v; l = bil(L, x, z); d = bil(D1, x, z)
            for j in range(n1):
                y = Y0 + (j + .5) * v; o[i, j, k] = 1 if y < l else (0 if d > 45 else (1 if field(x, y, z, L, D1, D2, D3, T1, T2, T3, W, HC) < 0 else 0))
    return o
@njit(parallel=True, **J)
def occlude(P, N, O, v, dirs, X0, Y0, Z0, reach):
    o = np.zeros((len(P), 2), np.float32); n0, n1, n2 = O.shape
    for i in prange(len(P)):
        a = w = u = uw = 0.
        for q in range(len(dirs)):
            dx, dy, dz = dirs[q]; c = dx * N[i, 0] + dy * N[i, 1] + dz * N[i, 2]
            if c < .06 and dy < .6: continue
            t = v * 1.3; vis = 1.
            for _ in range(13):
                a0 = int((P[i, 0] + N[i, 0] * v * .9 + dx * t - X0) / v); a1 = int((P[i, 1] + N[i, 1] * v * .9 + dy * t - Y0) / v); a2 = int((P[i, 2] + N[i, 2] * v * .9 + dz * t - Z0) / v)
                if a0 < 0 or a1 < 0 or a2 < 0 or a0 >= n0 or a1 >= n1 or a2 >= n2: break
                if O[a0, a1, a2]: vis = min(1., t / reach); break
                t = t * 1.27 + v * .25
            if c >= .06: a += c * vis; w += c
            if dy > .6: u += vis; uw += 1
        o[i, 0] = a / max(w, 1e-6); o[i, 1] = u / uw
    return o
def normals(V, F):
    a, b, c = (V[F[:, i]] for i in range(3)); f = np.cross(b - a, c - a); N = np.zeros_like(V)
    for i in range(3):
        for k in range(3): N[:, k] += np.bincount(F[:, i], f[:, k], len(V)).astype(np.float32)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9), f
def bake(V, F, M):
    N, _ = normals(V, F); v = 2.5; O = occupied(*M, v, int((X1 - X0) / v), int((Y1 - Y0) / v), int((Z1 - Z0) / v)); n = 40; i = np.arange(n) + .5; ph = i * 2.399963; y = 1 - 1.5 * i / n; r = np.sqrt(np.maximum(0, 1 - y * y)); o = occlude(V, N, O, v, np.stack([np.cos(ph) * r, y, np.sin(ph) * r], 1), X0, Y0, Z0, 120.); return N, o[:, 0], o[:, 1], cavity(V, F, N)
def cavity(V, F, N):
    S = np.zeros_like(V); c = np.zeros(len(V)); l = np.zeros(len(V))
    for a, b in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):
        e = V[F[:, b]] - V[F[:, a]]; c += np.bincount(F[:, a], minlength=len(V)); l += np.bincount(F[:, a], np.linalg.norm(e, axis=1), len(V))
        for k in range(3): S[:, k] += np.bincount(F[:, a], e[:, k], len(V)).astype(np.float32)
    return np.clip(.5 + .9 * (S * N).sum(1) / np.maximum(l, 1e-6), 0, 1)
def wetness(V):                                            # the chute, and the stream's bed above it
    zz = FZ + 3 - V[:, 2]; b = np.array([brook(max(q, 0.)) for q in zz]) if len(zz) else 0; a = np.exp(-((V[:, 0] - FX) / 10) ** 2) * (zz < 12) * (V[:, 2] < -207) * (V[:, 1] < LIP + 9); g = np.exp(-((V[:, 0] - b[:, 0]) / 6.5) ** 2) * np.exp(-np.clip(V[:, 1] - b[:, 1] - 1, 0, 99) / 4) * (zz > 0) * (zz < 72); return np.maximum(a, g)
def order(V, F, size=240.):                                 # chunks to cull by, and neighbours next to each other in each
    c = V[F].mean(1); k = [np.floor((c[:, i] + 4000) / size).astype(np.int64) for i in (0, 2)]; key = k[0] * 1000 + k[1]; m = [np.floor(((c[:, i] + 4000) % size) / size * 32).astype(np.int64).clip(0, 31) for i in (0, 2)] + [np.floor((c[:, 1] + 20) / size * 32).astype(np.int64).clip(0, 255)]
    z = sum(((m[a] >> b) & 1) << (3 * b + a) for a in range(3) for b in range(8)); o = np.lexsort((z, key)); F = F[o]; key = key[o]; st = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); _, first = np.unique(F.ravel(), return_index=True); vo = F.ravel()[np.sort(first)]; r = np.empty(len(V), np.int64); r[vo] = np.arange(len(vo)); return vo, r[F], np.r_[st, len(F)]
def varint(a):                                              # numbers as 7-bit groups, small ones in one byte
    a = a.astype(np.uint64); b = [((a >> np.uint64(7 * i)) & np.uint64(127)).astype(np.uint8) for i in range(4)]; n = 1 + (a > 127) + (a > 16383) + (a > 2097151); m = np.stack([b[i] | np.where(i + 1 < n, 128, 0).astype(np.uint8) for i in range(4)], 1); return m[np.arange(4)[None] < n[:, None]].tobytes()
def write(file, V, F, N, A, size=240.):
    # u32 nv, ni, chunks, bytes of index; f32 min[3], step[3]; per chunk u32 first index, count, f32 box[6]; u16 xyz; i16 oct normal; u8 a[4]; indices as differences from the highest seen
    vo, F, st = order(V, F, size); V, N, A = V[vo], N[vo], A[vo]; lo = V.min(0); sc = np.ptp(V, 0) / 65535; f = F.ravel().astype(np.int64); hi = np.maximum.accumulate(np.r_[-1, f[:-1]]); d = hi + 1 - f; ix = varint(d); L1 = np.abs(N).sum(1, keepdims=True) + 1e-9; o = N / L1; e = o[:, [0, 2]].copy(); w = o[:, 1] < 0; g = (1 - np.abs(o[:, [2, 0]])) * np.where(o[:, [0, 2]] >= 0, 1, -1); e[w] = g[w]
    with open(file, 'wb') as h:
        h.write(struct.pack('<4I6f', len(V), len(f), len(st) - 1, len(ix), *lo, *sc))
        for a, b in zip(st[:-1], st[1:]): q = V[F[a:b].ravel()]; h.write(struct.pack('<2I6f', a * 3, (b - a) * 3, *q.min(0), *q.max(0)))
        h.write(np.round((V - lo) / sc).astype('<u2').tobytes()); h.write(np.round(e * 32767).astype('<i2').tobytes()); h.write((np.clip(A, 0, 1) * 255).astype(np.uint8).tobytes()); h.write(ix)
    print(file, len(V), 'v', len(f) // 3, 't', len(st) - 1, 'chunks', os.path.getsize(file) >> 10, 'KB', flush=True)
# ---- the white peaks further off: a land lifted and cut down by its own streams until only ridges are left
PX, PZ, PC, PW, PH = -3700., -3900., 12., 540, 420
@njit(**J)
def carve(U, n, K_, m, dt, smax, seed):
    h, w = U.shape; Z = np.zeros(h * w); u = U.ravel(); np.random.seed(seed)
    for i in range(h * w): Z[i] = np.random.random() * 8 * (u[i] > 0)
    for it in range(n):
        o = np.argsort(Z); A = np.full(h * w, PC * PC); rc = np.empty(h * w, np.int64); dl = np.empty(h * w)
        for i in range(h * w):
            y = i // w; x = i - y * w; b = 0.; rc[i] = i; dl[i] = PC
            if u[i] <= 0 or x < 1 or y < 1 or x > w - 2 or y > h - 2: continue
            for a in range(-1, 2):
                for c in range(-1, 2):
                    if a or c:
                        q = i + a * w + c; D = PC * math.sqrt(a * a + c * c); g = (Z[i] - Z[q]) / D
                        if g > b: b = g; rc[i] = q; dl[i] = D
        for k in range(h * w - 1, -1, -1):
            i = o[k]
            if rc[i] != i: A[rc[i]] += A[i]
        for k in range(h * w):
            i = o[k]; r = rc[i]
            if u[i] <= 0: Z[i] = 0.; continue
            z = Z[i] + u[i] * dt
            if r != i: c = K_ * dt * A[i] ** m / dl[i]; z = (z + c * Z[r]) / (1 + c); z = min(z, Z[r] + smax * dl[i])
            Z[i] = z
    return Z.reshape(h, w)
def peaks(n):
    xs = PX + np.arange(PW) * PC; zs = PZ + np.arange(PH) * PC; X, Z = np.meshgrid(xs, zs); dx, dz = X - EYE[0], Z - EYE[2]; r = np.hypot(dx, dz); az = np.degrees(np.arctan2(dx, -dz)); s3 = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    N = np.array([[fm(a * .0011 + 2, b * .0011 + 9, 4) for a in xs] for b in zs]); far = np.interp(az, [-180, -62, -56, -41, -35, 180], [1250, 1250, 3000, 3000, 1450, 1080]) + N * 800
    G = np.array([[max(1 - 1.7 * abs(nz(a / 640. + .3, 5.5, b / 640. + .1, 51)), .8 - 1.9 * abs(nz(a / 330., 8.5, b / 330., 52))) for a in xs] for b in zs]); U = s3(0, 260, r - far) * s3(.12, .72, G) * (.8 + .9 * N) * np.interp(az, [-14, -6, 14, 24], [1, 1.45, 1.45, 1]) * np.interp(az, [-180, -60, -54, -40, -33, -20, 180], [1, .9, .2, .2, .7, 1, 1]); U = np.maximum(U, 0) * (1 - np.exp(-((az - 7.4) / 1.5) ** 4)); U[:5] = 0; U[-5:] = 0; U[:, :5] = 0; U[:, -5:] = 0; kp = nd.binary_dilation(nd.binary_opening(U > .15, iterations=11), iterations=12); U = U * np.clip(cv2.GaussianBlur(kp.astype(np.float32), (0, 0), 2) * 1.6 - .5, 0, 1); lb, nl = nd.label(U > 0); U[np.bincount(lb.ravel())[lb] < 2600] = 0   # no lone cones
    H = carve(U, 200, .0125, .46, 7., 1.35, 3); H = H * (1.05 + 1.2 * H / 500); cp = np.interp(az, [-62, -55, -43, -33, -22, 0, 30], [11, 3.0, 3.0, 8, 12.6, 13.9, 14.2]); t = np.tan(np.radians(cp)) * r + 30; H = np.where(H > t, t + (H - t) * .4, H); e = np.degrees(np.arctan2(H, r)); print('peaks', H.max(), {a: round(float(e[np.abs(az - a) < 2].max()), 1) for a in range(-70, 40, 10)}, flush=True)
    H = cv2.resize(H, (PW * 2, PH * 2), interpolation=cv2.INTER_CUBIC); c = PC / 2; xs = PX + (np.arange(PW * 2) - .5) * c; zs = PZ + (np.arange(PH * 2) - .5) * c; X, Z = np.meshgrid(xs, zs); gz, gx = np.gradient(H, c); st = np.clip(np.hypot(gx, gz) - .45, 0, 1)
    H = H + rough(X, Z, H, st); I = np.arange(H.size).reshape(H.shape); q = lambda a, b: I[a:H.shape[0] - 1 + a, b:H.shape[1] - 1 + b].ravel(); F = np.concatenate([np.stack([q(0, 0), q(1, 0), q(0, 1)], 1), np.stack([q(0, 1), q(1, 0), q(1, 1)], 1)]); V = np.stack([X.ravel(), H.ravel() - 4, Z.ravel()], 1).astype(np.float32)
    F = F[(V[F][:, :, 1].max(1) > 3)]; V, F, _ = pack(V, F, np.ones(len(F), bool)); V, F, _ = pack(V, F, seen(V, F, 1100)); print('seen', len(F)); V, F = thin(V, F, n); V, F = sane(V, F, 900)
    N, _ = normals(V, F); vv = 12.; n0, n1, n2 = int(PW * PC / vv), 75, int(PH * PC / vv); hh_ = cv2.resize(H.astype(np.float32), (n0, n2), interpolation=cv2.INTER_AREA).T; O = (np.arange(n1)[None, :, None] * vv + 6 < hh_[:, None, :]).astype(np.uint8); i = np.arange(40) + .5; ph = i * 2.399963; y = 1 - 1.3 * i / 40; r = np.sqrt(1 - y * y); o = occlude(V, N, O, vv, np.stack([np.cos(ph) * r, y, np.sin(ph) * r], 1), PX, 0., PZ, 500.)
    sun = sunlit(V, N, H.astype(np.float32), c); return V, F, N, np.stack([o[:, 0], o[:, 1], cavity(V, F, N), sun], 1)
@njit(parallel=True, **J)
def rough(X, Z, H, st):
    o = np.zeros_like(H)
    for j in prange(H.shape[0]):
        for i in range(H.shape[1]):
            x, z, y = X[j, i], Z[j, i], H[j, i]; h1, a, b, c = cell(x, y * .6, z, 62., 90., 62., 41); h2, d, e, f = cell(x, y * .6, z, 24., 30., 24., 42); o[j, i] = (facet(h1, a, b, c, 6., 11.) + facet(h2, d, e, f, 3.5, 6.)) * st[j, i] * 1.3
    return o
@njit(parallel=True, **J)
def sunlit(V, N, H, c):
    o = np.ones(len(V), np.float32); L = (-math.sin(math.radians(47)) * math.cos(math.radians(14)), math.sin(math.radians(14)), -math.cos(math.radians(47)) * math.cos(math.radians(14)))
    for i in prange(len(V)):
        t = 14.; m = 1.
        while t < 2600:
            a = int((V[i, 0] + L[0] * t - PX) / c + .5); b = int((V[i, 2] + L[2] * t - PZ) / c + .5)
            if a < 0 or b < 0 or a >= H.shape[1] or b >= H.shape[0]: break
            m = min(m, .5 + (V[i, 1] + 4 + L[1] * t - H[b, a]) / (t * .03 + 5))
            if m <= 0: break
            t += 7 + t * .02
        o[i] = max(m, 0.)
    return o
if __name__ == '__main__' and sys.argv[1] == 'peaks':
    V, F, N, A = peaks(int(sys.argv[2])); write(sys.argv[3], V, F, N, A, 900.); np.savez('work/crag.npz', V=V, F=F, N=N, ao=A[:, 0] * (.5 + .5 * A[:, 3]), up=A[:, 1]) if os.path.isdir('work') else None; sys.exit()
if __name__ == '__main__':
    v, n = float(sys.argv[1]), int(sys.argv[2]); out = sys.argv[3] if len(sys.argv) > 3 else 'geo/crag.bin'; M = plan(); near = lambda x, z, b: math.hypot(x + 20, z - 60) < 640 + b * 0
    A = sculpt(v, M); V, F = A; l = np.array([0]); xi = ((V[:, 0] - X0) / C2).astype(int).clip(0, NX - 1); zi = ((V[:, 2] - Z0) / C2).astype(int).clip(0, NZ - 1); st = np.minimum.reduce([np.hypot(V[:, 0] - 41, np.minimum(np.abs(V[:, 2] + 208), 1e9)) ]); lift = V[:, 1] - M[0][zi, xi]; ok = lift > np.where(st < 26, -13, -2.2)
    ok &= grounded(V, F, M)
    V, F, _ = pack(V, F, ok[F].any(1)); t = time.time(); V, F, _ = pack(V, F, seen(V, F)); print('seen', len(V), len(F), round(time.time() - t, 1), flush=True)
    V0, F0 = V, F
    for q, f in ((n // 3, out.replace('.bin', '_lo.bin')), (n, out)):
        t = time.time(); V, F = thin(V0, F0, q); V, F = sane(V, F, 110); print('thin', len(V), len(F), round(time.time() - t, 1), flush=True)
        N, ao, up, cav = bake(V, F, M); wet = wetness(V); write(f, V, F, N, np.stack([ao, up, cav, wet], 1))
    np.savez('work/crag.npz', V=V, F=F, N=N, ao=ao, up=up) if os.path.isdir('work') else None
