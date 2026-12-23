# js/world/land.js land() again, in numba: what the crags must stand on (kept in step with the shader by hand).
import numpy as np, math
from numba import njit, prange
J = dict(fastmath=True, cache=True)
S = (62., 185.); PO = (48., 92., 7.4); LAKE = (-190., -140., 178., 165.)
FP = (11., -31.); FN = (.34, -.94)
ROCKS = np.zeros((0, 3))
C = np.array([[330,-520,70],[200,-420,60],[90,-320,46],[0,-240,36],[-30,-190,28],[-34,-150,25],[-27,-118,24],[-19,-88,24],[-13,-67,24],[-6.5,-50,24],[.2,-40.4,21],[5.36,-33.04,18.7],[11,-31,18.7],[16.64,-28.96,18.9],[22.2,-24.2,25],[26,-16,28],[28.4,-6,29],[30,6,26],[33,19,20],[43,33.9,26],[50.9,44,31],[59.6,51.8,33],[69,58.3,33],[80.9,63,33],[104,66,34],[135,56,36],[180,60,40],[260,90,44]], float)
def esc():                                                  # three's centripetal Catmull-Rom, 64 points
    P = C[:, [0, 2, 1]]; n = len(P); out = []
    for i in range(64):
        p = (n - 1) * i / 63; k = min(int(p), n - 1); w = p - k
        if w == 0 and k == n - 1: k = n - 2; w = 1.
        p1, p2 = P[k], P[k + 1]; p0 = P[k - 1] if k > 0 else 2 * P[0] - P[1]; p3 = P[k + 2] if k + 2 < n else 2 * P[-1] - P[-2]
        d0, d1, d2 = [max(((a - b) ** 2).sum() ** .25, 1e-4) for a, b in ((p0, p1), (p1, p2), (p2, p3))]
        t1 = ((p1 - p0) / d0 - (p2 - p0) / (d0 + d1) + (p2 - p1) / d1) * d1; t2 = ((p2 - p1) / d1 - (p3 - p1) / (d1 + d2) + (p3 - p2) / d2) * d1
        out.append(p1 + t1 * w + (-3 * p1 + 3 * p2 - 2 * t1 - t2) * w * w + (2 * p1 - 2 * p2 + t1 + t2) * w ** 3)
    o = np.array(out); return o[:, [0, 2, 1]]
UP = esc()
def _sg():
    near = 1e9; sg = 1.
    for i in range(63):
        a, b = UP[i], UP[i + 1]; ex, ez = b[0] - a[0], b[1] - a[1]; k = max(0, min(1, (-a[0] * ex - a[1] * ez) / (ex * ex + ez * ez))); d = math.hypot(a[0] + ex * k, a[1] + ez * k)
        if d < near: near = d; sg = np.sign(ex * -a[1] - ez * -a[0])
    return float(sg)
SG = _sg()
@njit(**J)
def hh(x, y, z):
    n = (np.uint32(np.int32(x)) * np.uint64(374761393) + np.uint32(np.int32(y)) * np.uint64(668265263) + np.uint32(np.int32(z)) * np.uint64(606213738)) & np.uint64(0xffffffff)
    n = ((n ^ (n >> np.uint64(13))) * np.uint64(1274126177)) & np.uint64(0xffffffff)
    return float(n ^ (n >> np.uint64(16))) / 4294967296.
@njit(**J)
def ns(x, y, z):
    i = math.floor(x); j = math.floor(y); k = math.floor(z); u = x - i; v = y - j; w = z - k; u = u*u*(3-2*u); v = v*v*(3-2*v); w = w*w*(3-2*w)
    def m(a, b, t): return a + (b - a) * t
    return m(m(m(hh(i,j,k), hh(i+1,j,k), u), m(hh(i,j+1,k), hh(i+1,j+1,k), u), v), m(m(hh(i,j,k+1), hh(i+1,j,k+1), u), m(hh(i,j+1,k+1), hh(i+1,j+1,k+1), u), v), w) * 2 - 1
@njit(**J)
def fm(x, y, o):
    a = 0.; s = .5
    for i in range(o): a += ns(x, y, i * 7.3) * s; x = x * 2.03 + 11; y = y * 2.03 - 7; s *= .5
    return a
@njit(**J)
def ss(a, b, x): t = min(1., max(0., (x - a) / (b - a))); return t * t * (3 - 2 * t)
@njit(**J)
def sg(x, z, ax, az, bx, bz): ex = bx - ax; ez = bz - az; k = min(1., max(0., ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez))); return math.hypot(x - ax - ex * k, z - az - ez * k)
@njit(**J)
def shoreF(x, z):
    e = (math.hypot((x - 2) / 25, (z + 21) / 15.5) - 1) * 15.5; ax, az, bx, bz = -14., -30., -26., -120.; k = min(1., max(0., ((x - ax) * bx + (z - az) * bz) / (bx * bx + bz * bz)))
    c = math.hypot(x - ax - bx * k + math.sin(k * 9) * 5, z - az - bz * k) - 8.5; h = max(0., 1 - abs(e - c) / 9); return min(e, c) - h * h * 2.2 + ns(x * .22, z * .22, 4.) * 1.5 + ns(x * .7, z * .7, 6.) * .45
@njit(**J)
def shore(x, z):
    e = (math.hypot((x + 190) / 178, (z + 140) / 165) - 1) * 165 + fm(x * .011 + 3, z * .011 + 3, 4) * 46 + ns(x * .13, z * .13, 2.) * 2; g = sg(x, z, -230., -180., -900., -760.) - 120 + fm(x * .008, z * .008, 3) * 70
    e = min(e, g); f = shoreF(x, z); a = max(0., 1 - abs(e - f) / 24); return min(e, f) - a * a * 6
@njit(**J)
def scarp(x, z, P, SGN):
    d = 1e9; s = 1.; H = 0.; W = 0.
    for i in range(63):
        ax, az = P[i, 0], P[i, 1]; ex = P[i+1, 0] - ax; ez = P[i+1, 1] - az; qx = x - ax; qz = z - az; k = min(1., max(0., (qx * ex + qz * ez) / (ex * ex + ez * ez))); l = math.hypot(qx - ex * k, qz - ez * k); w = 1. / (l + 1.5) ** 4; W += w; H += w * (P[i, 2] + (P[i+1, 2] - P[i, 2]) * k)
        if l < d: d = l; c = ex * qz - ez * qx; s = 1. if c > 0 else (-1. if c < 0 else 0.)
    return d * s * SGN, H / W
@njit(**J)
def river(x, z):
    bx = FP[0] + FN[0] * 46; bz = FP[1] + FN[1] * 46
    return min(sg(x, z, FP[0], FP[1], bx, bz), min(sg(x, z, bx, bz, 66., -118.), sg(x, z, 66., -118., 190., -210.))) + ns(x * .07, z * .07, 1.) * 2
@njit(**J)
def walls(x, z, s):                                        # the old field of the great walls
    az = math.atan2(x - S[0], S[1] - z); gap = math.exp(-((az + .87) / .17) ** 2); rad = ss(205., 430., math.hypot(x + 30, z - 30)); f = rad * (.50 + .95 * fm(x * .004 + 1.7, z * .004 + 1.7, 4)) * (1 - .92 * gap) * ss(0., 34., s)
    pwx = x + fm(x * .02 + 5, z * .02 + 5, 3) * 34; pwz = z + fm(x * .02 - 9, z * .02 - 9, 3) * 34; f2 = fm(x * .021, z * .021, 2)
    return f + (f2 + (fm(x * .021, z * .021, 5) - f2) * ss(.25, .33, f)) * .13 * ss(.12, .3, f) + (1 - math.sqrt(ns(pwx * .035, pwz * .035, 3.) ** 2 + .012)) * .05 * ss(.24, .36, f)
@njit(**J)
def low(x, z, P, SGN):                                      # the land with no walls, no hill: height, shore, d
    s = shore(x, z); r = math.hypot(x, z)
    if s < 0: h = -2.9 * ss(0., 6.5, -s) - .06 + ns(x * .5, z * .5, 2.) * .18 * ss(0., 2., -s)
    else:
        h = 1.05 * (1 - math.exp(-s / 3.6)) + ss(5., 40., s) * 6.5 + (ns(x * .11, z * .11, 3.) * .7 + ns(x * .31 + 4, z * .27, 1.) * .28) * ss(0., 6., s); h += ss(-20., -46., x) * 7 * ss(0., 16., s) * ss(-75., -30., z) * ss(90., 40., z)
        h += ss(26., 90., s) * (6 + 11 * fm(x * .016 + 5, z * .016 + 5, 4)) * ss(60., 130., r)
    d, H = scarp(x, z, P, SGN); d += ns(x * .09, z * .09, 7.) * 1.5; k = ss(-4., -10., d); top = H + 1 + (1 - math.exp(min(d + 14, 0.) * .012)) * 26 + fm(x * .02, z * .02, 4) * 7 * ss(-18., -60., d); rv = river(x, z)
    q = ss(4.2, 13., rv); t2 = min(top, 18.1 + .012 * max(0., -d)); top = t2 + (top - t2) * q; h = h + (top - h) * k - 2.2 * k * ss(-19., -14., d) * ss(5., 9., rv); return h, s, d
@njit(**J)
def oldb(x, z, f): b0 = min(1., max(0., (f - .222) / .058)); return max(0., 62 * b0 * (2 - b0) + 66 * ss(.40, .47, f) + 60 * ss(.60, .68, f) + 40 * f + fm(x * .03, z * .03, 4) * 16 * ss(.25, .4, f))
@njit(**J)
def hill(x, z):
    q = math.hypot(x - S[0], z - S[1]); m = min(q, sg(x, z, S[0], S[1] + 3, 190., 270.)); h = 52 * math.exp(-(max(m + fm(x * .035 + 2, z * .035 + 2, 4) * 15 * ss(3., 20., m) - 4.1, 0.) / 21) ** .86); u = h / 6 + ns(x * .06, z * .06, 3.) * .6
    t = 6 * (math.floor(u) + ss(.5, 1., u - math.floor(u))); h += (t - h) * .6 * ss(3., 10., h) * ss(5., 14., m); return h + fm(x * .12, z * .12, 4) * 2.2 * ss(2., 14., h) * ss(4., 12., m)
@njit(parallel=True, **J)
def field(x0, z0, c, nx, nz, P, SGN):
    L = np.zeros((nz, nx), np.float32); F = np.zeros((nz, nx), np.float32); B = np.zeros((nz, nx), np.float32); H = np.zeros((nz, nx), np.float32); SH = np.zeros((nz, nx), np.float32)
    for j in prange(nz):
        for i in range(nx):
            x = x0 + (i + .5) * c; z = z0 + (j + .5) * c; h, s, d = low(x, z, P, SGN); f = walls(x, z, s); L[j, i] = h; F[j, i] = f; B[j, i] = oldb(x, z, f); H[j, i] = hill(x, z); SH[j, i] = s
    return L, F, B, H, SH
def maps(x0, z0, c, nx, nz): return field(x0, z0, c, nx, nz, UP, SG)
