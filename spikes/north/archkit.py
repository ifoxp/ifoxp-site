# Architecture kit (stage 6): what the house, the tower-forge, the bridge, the portal and the rune stones are built from.
# Pieces are real geometry with real chamfers (dressed blocks, hewn beams, round logs with end grain), each with its own
# UV frame (the grain runs along the piece, a random offset so no two pieces show the same patch of photo texture) and
# its own random value 'rnd' (tone). 'hag' = height above the ground at build time: wet dark bases. Photo textures are
# Poly Haven CC0 (tex/<id>_<map>.jpg, fetched by tex/texget.py). Our own designs only (BRIEF.md, Architecture).
import bpy, bmesh, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector, Matrix, noise
_argv = sys.argv; sys.argv = [_argv[0], '--', 'lib']
import vignettes as vg
import viking, kit, trees
from lib import node, img, FF, append_objects
sys.argv = _argv
OUT = os.path.join(FF, 'out/arch'); os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- mesh builder
class Build:
    """Geometry collected per material key; build() makes one object per key. inside(V) -> 0..1 per vertex marks the
    indoor side ('ins': soot instead of frost)."""
    def __init__(self, inside=None): self.p = {}; self.inside = inside
    def _k(self, key): return self.p.setdefault(key, dict(v=[], f=[], uv=[], rnd=[], mi=[], sm=[]))
    def add(self, key, verts, faces, uvs, rnd, mi=None, smooth=False):
        """verts: world points; faces: index tuples; uvs: one (u, v) list per face (per loop); rnd: one value per piece."""
        P = self._k(key); k = len(P['v'])
        P['v'] += [tuple(v) for v in verts]; P['f'] += [tuple(i + k for i in f) for f in faces]; P['uv'] += uvs
        P['rnd'] += [rnd] * len(verts); P['mi'] += mi or [0] * len(faces); P['sm'] += [smooth] * len(faces)
    def build(self, name, mats):
        objs = []
        for key, P in self.p.items():
            if not P['f']: continue
            me = bpy.data.meshes.new(f'{name}.{key}'); me.from_pydata(P['v'], [], P['f']); me.update()
            ul = me.uv_layers.new(name='UVMap'); uvs = [uv for fu in P['uv'] for uv in fu]
            ul.data.foreach_set('uv', np.array(uvs, np.float32).ravel())
            V = np.array(P['v'], np.float32)
            ins = self.inside(V).astype(np.float32) if self.inside else np.zeros(len(V), np.float32)
            for an, val in (('rnd', np.array(P['rnd'], np.float32)), ('hag', V[:, 2]), ('ins', ins)):
                at = me.attributes.new(an, 'FLOAT', 'POINT'); at.data.foreach_set('value', val)
            me.polygons.foreach_set('material_index', np.array(P['mi'], np.int32)); me.polygons.foreach_set('use_smooth', np.array(P['sm'], bool))
            for m in (mats[key] if isinstance(mats[key], (list, tuple)) else [mats[key]]): me.materials.append(m)
            me.update(); objs.append(bpy.data.objects.new(f'{name}.{key}', me))
        return objs

_HULL = None
def _hull():
    """Faces of a chamfered box as indices into its 24 points (3 per corner: each corner pushed out along one axis)."""
    global _HULL
    if _HULL is None:
        bm = bmesh.new(); h = (1.0, 1.3, 1.7)
        for p in _corner_pts(h, .2): bm.verts.new(p)
        bm.verts.ensure_lookup_table(); bmesh.ops.convex_hull(bm, input=list(bm.verts))
        bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=list(bm.verts), edges=list(bm.edges))
        _HULL = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    return _HULL

def _corner_pts(h, c):
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                s = (sx, sy, sz)
                for ax in range(3): pts.append(tuple(s[i] * (h[i] if i == ax else h[i] - c) for i in range(3)))
    return pts

def cbox(B, key, M, size, c, rnd, rng, grain=0, tex=1.0, jitter=0.0, chips=0, taper=0.0, chip=None, ragged=0.0):
    """A chamfered box (chamfer c) of `size` placed by matrix M; grain = the local axis the texture's V runs along;
    jitter moves the corners (hand-hewn); chips knocks 0-n corners in; taper widens local x towards +y (a wedge for
    curved walls: taper = depth / (2 * radius))."""
    h = [s / 2 for s in size]; c = min(c, min(h) * .45)
    pts = [Vector(p) for p in _corner_pts(h, c)]
    if taper:
        for q in pts: q.x *= 1 + taper * q.y / h[1]
    if jitter:
        for k in range(8):
            d = Vector(rng.normal(0, jitter, 3))
            for j in range(3): pts[k * 3 + j] += d
    if ragged:                                                             # a broken end: each corner of one end knocked back its own way
        se = rng.choice([-1, 1])
        for k in range(8):
            if (pts[k * 3].x > 0) == (se > 0):
                a = rng.uniform(0, ragged * abs(size[0])); dz = rng.normal(0, ragged * .1)
                for j in range(3): pts[k * 3 + j].x -= se * a; pts[k * 3 + j].z += dz * (1 if pts[k * 3 + j].z > 0 else 0)
    for _ in range(chips):
        k = int(rng.integers(8)); s = Vector(pts[k * 3]).normalized()
        cut = rng.uniform(*chip) if chip else rng.uniform(1.2, 2.6) * c
        for j in range(3):
            ax = j; q = pts[k * 3 + j]; sg = 1 if q[ax] > 0 else -1
            q[ax] -= sg * cut * rng.uniform(.6, 1.0)
    faces = _hull(); off = rng.uniform(0, 10, 2); uvs = []
    for f in faces:
        n = (pts[f[1]] - pts[f[0]]).cross(pts[f[2]] - pts[f[0]]); d = max(range(3), key=lambda i: abs(n[i]))
        o = [i for i in range(3) if i != d]
        if grain in o: v_ = grain; u_ = o[0] if o[1] == grain else o[1]
        else: u_, v_ = o
        uvs.append([(pts[i][u_] / tex + off[0], pts[i][v_] / tex + off[1]) for i in f])
    B.add(key, [M @ p for p in pts], faces, uvs, rnd)

def _damage(layer, s, z, R, L, hc, top, cut, rng, wp):
    """How battered a block is (0 sound .. 1 shattered), or None when it has fallen out. Blocks on a ruined edge (the
    crown, a breach) are broken; elsewhere weathering varies in patches and a few blocks are missing from the face."""
    base = (.12 + .3 * max(0.0, noise.noise(wp * .25)) + .1 * rng.random()) * WEAR
    edge = 0.0
    if top and top(s) - z < hc * 1.6: edge = 1.0
    if cut:
        step = (L / 2 + .35) / max(R, 1e-3) if R < 1e5 else (L / 2 + .35)
        if any(cut(layer, s + ds, z + dz, R) for ds, dz in ((step, 0), (-step, 0), (0, hc), (0, -hc))): edge = max(edge, .9)
    d = max(base, edge * rng.uniform(.7, 1.0))
    if layer < 2 and edge and rng.random() < .1: return None             # the edge crumbles further
    if layer < 2 and cut and cut(layer, s, z - hc, R) and rng.random() < .85: return None   # nothing under it: it would hang like a drawer
    if layer < 2 and not edge and base > .34 and rng.random() < .035: return None   # a block fallen out of the face
    return d

WEAR = 1.0    # how weathered sound walls are, away from ruined edges (a well-kept bridge: less)
INST = None   # a masonry.Placer: when set, wall blocks render as prototype stone instances and the boxes become a hidden proxy

def _block(B, key, M, layer, L, d, hc, dmg, chamfer, rng, taper=0.0):
    """One block of a wall with its damage: tilt, out of line, chipped corners, a broken end, cracked through."""
    gap = .012 if layer < 2 else .0
    if INST is not None and layer < 2:
        Mi = M @ Matrix.Translation((0, rng.normal(0, .004 + .03 * dmg ** 2), rng.normal(0, .01 * dmg))) @ Matrix.Rotation(rng.normal(0, .01 + .05 * dmg ** 2), 4, 'X') @ Matrix.Rotation(rng.normal(0, .01 + .04 * dmg ** 2), 4, 'Y') @ Matrix.Rotation(rng.normal(0, .004 + .02 * dmg ** 2), 4, 'Z')
        if dmg > .65 and L > .7 and rng.random() < .55:                    # shattered: two pieces left of three
            f = rng.uniform(.3, .6); keep = rng.random() < .5
            for (xc, Lk) in (((-L / 2 + L * f / 2), L * f - .03), ((L * f / 2), L * (1 - f) - .03)):
                if keep: keep = False; continue
                INST.add(Mi @ Matrix.Translation((xc, 0, -rng.uniform(0, .04))) @ Matrix.Rotation(rng.normal(0, .06), 4, 'Y'), (Lk, d * rng.uniform(.8, 1.0), (hc - gap) * rng.uniform(.8, 1.0)), broken=True)
        else:
            INST.add(Mi, (L - gap - .01, d - .01, hc - gap - .01), broken=dmg > .65 and rng.random() < .7)
        cbox(B, 'proxy', M, (L - gap, d, hc - gap), chamfer, 0.5, rng, taper=taper)
        return
    if layer == 2:
        dressed = key == 'stone'                                           # a dressed heart (a bridge's) shows in the reveals; a rubble core is rough
        cbox(B, key, M, (L, d, hc), .05 if dressed else .02, float(rng.uniform(0, 1)), rng, tex=1.6, jitter=.006 if dressed else .03, taper=taper); return
    M = M @ Matrix.Translation((0, rng.normal(0, .004 + .03 * dmg ** 2), rng.normal(0, .01 * dmg))) @ Matrix.Rotation(rng.normal(0, .008 + .05 * dmg ** 2), 4, 'X') @ Matrix.Rotation(rng.normal(0, .008 + .04 * dmg ** 2), 4, 'Y') @ Matrix.Rotation(rng.normal(0, .02 * dmg ** 2), 4, 'Z')
    chips = int(rng.integers(0, 2) + dmg * rng.uniform(1.5, 4.5)) + (int(rng.integers(2, 5)) if dmg > .65 else 0)
    ragged = rng.uniform(.2, .55) if dmg > .65 and rng.random() < .75 else 0.0
    big = dmg > .65                                                        # broken edges: deep spalls, not nicks
    if dmg > .65 and L > .7 and rng.random() < .55:                        # shattered on a ruined edge: 2-3 fragments, one gone, fresh grey breaks
        n = int(rng.integers(2, 4)); cuts = np.sort(rng.uniform(.25, .75, n - 1)) if n > 2 else np.array([rng.uniform(.35, .65)])
        edges = np.concatenate([[0], cuts, [1]]); gone = int(rng.integers(n))
        for k in range(n):
            if k == gone: continue
            a, b = edges[k], edges[k + 1]; Lk = (b - a) * L - .03; xc = -L / 2 + (a + b) / 2 * L
            if Lk < .15: continue
            Mk = M @ Matrix.Translation((xc, rng.normal(0, .02), -rng.uniform(0, .04))) @ Matrix.Rotation(rng.normal(0, .06), 4, 'Y') @ Matrix.Rotation(rng.normal(0, .05), 4, 'Z')
            cbox(B, key + 'b', Mk, (Lk, d * rng.uniform(.7, 1.0), (hc - gap) * rng.uniform(.75, 1.0)), chamfer, float(rng.uniform(0, 1)), rng, tex=1.6, jitter=.025,
                 chips=int(rng.integers(2, 5)), chip=(.08, .3), taper=taper, ragged=rng.uniform(.2, .5))
        return
    if dmg > .5 and rng.random() < .25 and L > .9:                         # cracked in two: two pieces, a dark gap, one sagging
        f = rng.uniform(.35, .65); L1, L2 = L * f - .02, L * (1 - f) - .02
        for sg, Lk in ((-1, L1), (1, L2)):
            Mk = M @ Matrix.Translation((sg * (L / 2 - Lk / 2 - .01), 0, -.015 * (sg > 0) * dmg)) @ Matrix.Rotation(sg * rng.normal(0, .03), 4, 'Y')
            cbox(B, key, Mk, (Lk - gap, d, hc - gap), chamfer, float(rng.uniform(0, 1)), rng, tex=1.6, jitter=.006 + .02 * dmg, chips=chips // 2 + 1, chip=(.04, .06 + .2 * dmg), taper=taper)
        return
    cbox(B, key, M, (L - gap, d, hc - gap), chamfer * (1 + dmg), float(rng.uniform(0, 1)), rng, tex=1.6, jitter=.006 + .02 * dmg,
         chips=chips, chip=(.15, .5) if big else (.04, .06 + .25 * dmg), taper=taper, ragged=ragged)

def flags(B, rng, x0, x1, y0, y1, z, skip=None):
    """A floor of flagstones of every size: rows of their own depth, stones of their own length, sunk and tilted a
    little, the odd one lifted out or cracked; none where skip(x, y)."""
    y = y0
    while y < y1 - .1:
        dy = min(rng.uniform(.45, 1.1), y1 - y); x = x0 - rng.uniform(0, .5)
        while x < x1 - .05:
            dx = rng.uniform(.45, 1.4); xa, xb = max(x, x0), min(x + dx, x1)
            if xb - xa > .12 and rng.random() > .03 and not (skip and skip((xa + xb) / 2, y + dy / 2)):
                M = Matrix.Translation(((xa + xb) / 2 + rng.normal(0, .015), y + dy / 2 + rng.normal(0, .015), z - .1 - abs(rng.normal(0, .025)))) @ Matrix.Rotation(rng.normal(0, .03), 4, 'Z') @ Matrix.Rotation(rng.normal(0, .02), 4, 'X') @ Matrix.Rotation(rng.normal(0, .02), 4, 'Y')
                cbox(B, 'flags', M, (xb - xa - .025, dy - .025, .2), .02, rng.uniform(), rng, tex=1.6, jitter=.012, chips=int(rng.integers(0, 3)), chip=(.03, .1))
            x += dx
        y += dy

def rubble(B, key, rng, c, R, H, n, size=(.2, .8)):
    """A heap of broken blocks: fragments piled on a cone, the big ones low, each chipped and broken."""
    c = Vector(c)
    for k in range(n):
        r = R * math.sqrt(rng.random()); a = rng.uniform(0, 2 * math.pi); sz = rng.uniform(*size) * (1.2 - .6 * k / n)
        z = c.z + H * max(0.0, 1 - r / R) ** 1.3 * rng.uniform(.6, 1.0) - sz * .42   # half sunk
        M = Matrix.Translation(c + Vector((math.cos(a) * r, math.sin(a) * r, z))) @ Matrix.Rotation(rng.uniform(0, 6.3), 4, 'Z') @ Matrix.Rotation(rng.normal(0, .5), 4, 'X') @ Matrix.Rotation(rng.normal(0, .5), 4, 'Y')
        dims = (sz * rng.uniform(.8, 1.8), sz * rng.uniform(.6, 1.0), sz * rng.uniform(.4, .8))
        if INST is not None:
            INST.add(M, dims, broken=rng.random() < .6); cbox(B, 'proxy', M, dims, .04, .5, rng); continue
        cbox(B, key, M, dims, .04, float(rng.uniform(0, 1)), rng, tex=1.6,
             jitter=.02, chips=int(rng.integers(2, 5)), chip=(.04, .2 * sz + .05), ragged=rng.uniform(.1, .4))

def stone_wall(B, rng, p0, p1, T, z0, z1, cut=None, top=None, skin=(.7, .6), course=(.55, .9), length=(1.0, 2.0),
               keys=('stone', 'stone', 'core'), chamfer=.06, holes=(), ext=0.0, batter=None, courses=None, rubble_in=False):
    """A straight wall of dressed blocks from p0 to p1 (xy), T thick, outer face on the right of p0 -> p1: two skins
    and a rubble core, like stone_ring. holes = [(s_centre, half_width, z_bottom, z_spring[, arch_ring])] in metres
    along the wall; top(s) the ruined or gabled top; cut(layer, s, z, None) ragged breaches; ext runs the courses past
    both ends (to lap into the corners)."""
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0)); Lw = (p1 - p0).length; u = (p1 - p0) / Lw; nrm = Vector((u.y, -u.x, 0))
    ang = math.atan2(u.y, u.x); z = z0; out = []
    plan = [(zc, hcc) for zc, hcc in courses if z0 - .01 <= zc < z1 - .2] if courses else None   # shared course heights: corners line up
    while (plan if plan is not None else z < z1 - .2):
        if plan is not None: z, hc = plan.pop(0); hc = min(hc, z1 - z)
        else: hc = min(rng.uniform(*course), z1 - z)
        bt = batter(z + hc / 2) if batter else 0.0
        for layer, (oa, ob) in enumerate(((T / 2 - skin[0], T / 2 + bt), (-T / 2, -T / 2 + skin[1]), (-T / 2 + skin[1], T / 2 - skin[0]))):
            oc, d = (oa + ob) / 2, ob - oa - (.02 if layer == 2 else 0)
            if d <= .05: continue
            ivals = [(-ext, Lw + ext)]
            for hole in holes:
                sc, half, zb_, zs = hole[:4]; ring = hole[4] if len(hole) > 4 else 0.0; zm_ = z + hc / 2
                if zm_ < zb_: continue
                if zm_ > zs:
                    if not ring or zm_ - zs > half + ring: continue
                    half = math.sqrt((half + ring) ** 2 - (zm_ - zs) ** 2)
                nxt = []
                for c0, c1 in ivals:
                    if sc + half <= c0 or sc - half >= c1: nxt.append((c0, c1)); continue
                    if sc - half > c0: nxt.append((c0, sc - half))
                    if sc + half < c1: nxt.append((sc + half, c1))
                ivals = nxt
            off = rng.uniform(0, .5)
            for c0, c1 in ivals:
                span = c1 - c0; n = max(1, round(span / (rng.uniform(*length) * (1.4 if layer == 2 else 1))))
                cuts = np.sort(rng.uniform(0, 1, n - 1)) if n > 1 else np.array([])
                cuts = np.concatenate([[0], cuts * .6 + np.linspace(0, 1, n + 1)[1:-1] * .4 if n > 1 else [], [1]])
                for a, b in zip(cuts[:-1], cuts[1:]):
                    sa, sb = c0 + span * a, c0 + span * b; sm = (sa + sb) / 2; L = sb - sa
                    if L < .2: continue
                    zm = z + hc / 2
                    if top and zm > top(sm) + (0 if layer < 2 else -.25): continue
                    if cut and cut(layer, sm, zm, None): continue
                    wp = p0 + u * sm + nrm * oc + Vector((0, 0, zm))
                    dmg = _damage(layer, sm, zm, 1e9, L, hc, top, cut, rng, wp)
                    if dmg is None: continue
                    M = Matrix.Translation(wp) @ Matrix.Rotation(ang, 4, 'Z')
                    if layer == 1 and rubble_in:                            # the inner face in rough rubble: two or three rows of uneven stones
                        rows = int(rng.integers(2, 4)); zz = -hc / 2
                        for r_ in range(rows):
                            hr = hc / rows; xx = -L / 2
                            while xx < L / 2 - .1:
                                lr = min(rng.uniform(.3, .75), L / 2 - xx)
                                Mr = M @ Matrix.Translation((xx + lr / 2, rng.normal(0, .025), zz + hr / 2)) @ Matrix.Rotation(rng.normal(0, .06), 4, 'Y')
                                cbox(B, 'rubwall', Mr, (lr - .03, d * rng.uniform(.8, 1.0), hr * rng.uniform(.8, .98)), .03, float(rng.uniform(0, 1)), rng, tex=1.0, jitter=.03, chips=int(rng.integers(1, 4)), chip=(.03, .08))
                                xx += lr
                            zz += hr
                        continue
                    _block(B, keys[layer], M, layer, L, d, hc, dmg, chamfer, rng)
                    out.append((layer, wp, ang, L - .012, d, hc - .012, 0.0))
        if plan is None: z += hc
    return out

def arch_line(B, rng, key, p0, p1, T, sc, half, z_spring, ring=.6, chamfer=.05):
    """Voussoirs through a straight wall over an opening at sc (metres from p0), half wide, springing at z_spring."""
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0)); u = (p1 - p0).normalized(); ang = math.atan2(u.y, u.x)
    n = max(7, int(math.pi * (half + ring / 2) / .5) | 1)
    for k in range(n):
        f0, f1 = math.pi * k / n, math.pi * (k + 1) / n; fm = (f0 + f1) / 2; ra = half + ring / 2
        s_ = sc - math.cos(fm) * ra; zz = z_spring + math.sin(fm) * ra
        M = Matrix.Translation(p0 + u * s_ + Vector((0, 0, zz))) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Rotation(-(math.pi / 2 - fm), 4, 'Y')
        cbox(B, key, M, ((f1 - f0) * ra - .015, T + .04, ring), chamfer, float(rng.uniform(0, 1)), rng, tex=1.6, jitter=.006, chips=int(rng.integers(0, 3)), chip=(.03, .1))

def lintel_opening(B, rng, p0, p1, T, sc, half, z0, z1, frame=True, lintel_h=1.0):
    """A square opening's dressing in a straight wall: one monolithic lintel stone bearing well onto both jambs, and
    (frame) an ochre-painted timber frame set in the reveal, its head beam strapped with iron."""
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0)); u = (p1 - p0).normalized(); nrm = Vector((u.y, -u.x, 0)); ang = math.atan2(u.y, u.x)
    c = p0 + u * sc
    M = Matrix.Translation(c + Vector((0, 0, z1 + lintel_h / 2))) @ Matrix.Rotation(ang, 4, 'Z')
    cbox(B, 'stone', M, (2 * half + 1.6, T + .08, lintel_h), .07, float(rng.uniform(0, 1)), rng, tex=1.6, jitter=.01, chips=int(rng.integers(1, 3)), chip=(.05, .15))
    rec = (0, c + Vector((0, 0, z1 + lintel_h / 2)), ang, 2 * half + 1.6, T + .08, lintel_h, 0.0)
    if not frame: return rec
    fo = nrm * (T / 2 - .25)                                               # set back from the outer face
    for sg in (-1, 1):
        q = c + u * sg * (half - .12) + fo
        beam(B, 'paint', q + Vector((0, 0, z0)), q + Vector((0, 0, z1 - .02)), .22, .3, float(rng.uniform(0, 1)), rng, c=.02, up=nrm, jitter=.004, chips=1)
    hq = c + fo + Vector((0, 0, z1 - .15))
    beam(B, 'paint', hq - u * (half + .1), hq + u * (half + .1), .3, .28, float(rng.uniform(0, 1)), rng, c=.02, jitter=.004, chips=1)
    for k in (-.6, .6):                                                    # iron straps over the head beam
        q = hq + u * k * half + nrm * .16
        cbox(B, 'iron', Matrix.Translation(q) @ Matrix.Rotation(ang, 4, 'Z'), (.07, .012, .34), .003, .5, rng)
    return rec

def beam_stubs(B, rng, segs, levels, every=2.6, skip=None):
    """Charred stubs of fallen floor joists left in their sockets along inner wall faces: segs = [(a, b, inward)],
    a short timber end every ~every metres at each level, some burnt to char."""
    for (a, b, inward) in segs:
        a, b, inward = Vector(a), Vector(b), Vector(inward)
        n = max(1, int((b - a).length / every))
        for lv in levels:
            for k in range(n):
                q = a.lerp(b, (k + .5) / n) + Vector((0, 0, lv + rng.normal(0, .05)))
                if skip and skip(q): continue
                if rng.random() < .25: continue
                ln = rng.uniform(.25, 1.1); key = 'char' if rng.random() < .45 else 'timber'
                beam(B, key, q - inward * .3, q + inward * ln, .28, .32, float(rng.uniform(0, 1)), rng, c=.02, jitter=.015, chips=2, up=Vector((0, 0, 1)))

def snow_banks(gr, rects, rng, H=.9, reach=2.6, half=(40, 30), res=.2, wind=(.4, -.2), centre=(0, 0)):
    """Snow banked against buildings as a heightfield patch in place of the stage ground: rects = [(cx, cy, hx, hy)]
    footprints; drifts up to H against the walls, stretched to the lee, a patch of fine relief all over."""
    import bmesh
    cx0, cy0 = centre
    bm = bmesh.new(); bm.from_mesh(gr.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().x - cx0) < half[0] - .01 and abs(f.calc_center_median().y - cy0) < half[1] - .01], context='FACES')
    bm.to_mesh(gr.data); bm.free(); gr.data.update()
    nx, ny = int(2 * half[0] / res), int(2 * half[1] / res)
    xs, ys = np.meshgrid(np.linspace(cx0 - half[0], cx0 + half[0], nx + 1), np.linspace(cy0 - half[1], cy0 + half[1], ny + 1))
    d = np.full(xs.shape, 1e9)
    for (cx, cy, hx, hy) in rects:
        qx, qy = np.abs(xs - cx) - hx, np.abs(ys - cy) - hy
        d = np.minimum(d, np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0))
    w = np.array(wind) / np.linalg.norm(wind); gx, gy = np.gradient(d)
    lee = np.clip(-(gx * w[0] + gy * w[1]) / np.hypot(gx, gy).clip(1e-6), -1, 1)   # downwind faces of the footprints
    R = reach * (1 + .9 * np.clip(lee, 0, 1) - .4 * np.clip(-lee, 0, 1))
    ph = rng.uniform(0, 50)
    nz = np.array([[noise.noise(Vector((x * .18, y * .18, ph))) for x in xs[0]] for y in ys[:, 0]])
    fine = np.array([[noise.noise(Vector((x * 1.6, y * 1.6, ph + 7))) for x in xs[0]] for y in ys[:, 0]])
    h = H * (1 + .6 * nz) * (1 - kit.smoothstep(0, 1, d / R)) ** 2.0
    h += .35 * (1 - kit.smoothstep(0, .9, d)) ** 2                        # a fillet curling up the wall: no hard seam where it meets the stone
    edge = kit.smoothstep(0, 2.0, np.minimum(half[0] - np.abs(xs - cx0), half[1] - np.abs(ys - cy0)))
    z = (h + .03 * fine) * edge
    z = np.where(d < -.05, -.05, z)
    print('SNOWBANKS max', float(z.max()), 'cells over .5 m', int((z > .5).sum()), 'min d', float(d.min()), 'R', float(R.min()), float(R.max()), flush=True)
    vs = np.stack([xs, ys, z], -1).reshape(-1, 3); fs = []
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new('snowbanks'); me.from_pydata(vs.tolist(), [], fs); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(fs), bool)); me.update(); me.materials.append(vg.ground_material())
    return bpy.data.objects.new('snowbanks', me)

def stone_ring(B, rng, R_out, R_in, z0, z1, cut=None, top=None, skin=(.7, .55), course=(.45, .7), length=(.8, 1.6),
               batter=None, keys=('stone', 'stone', 'core'), chamfer=.05, holes=(), center=(0.0, 0.0)):
    """A round wall of dressed blocks: an outer and an inner skin of wedge-shaped blocks in courses, a rubble core
    between them. holes = [(theta, half_width, z_bottom, z_spring[, arch_ring])] are clean openings (each course's blocks
    fitted to the jambs, and above the springing to the back of the arch); cut(layer, theta, z, R) -> True removes a block (ragged breaches); top(theta) is the ruined
    crown; batter(z) widens the outer face near the ground. layer 0 = outer skin, 1 = inner, 2 = core."""
    z = z0; out = []
    while z < z1 - .2:
        hc = min(rng.uniform(*course), z1 - z)
        for layer, (Ra, Rb) in enumerate(((R_out - skin[0], R_out), (R_in, R_in + skin[1]), (R_in + skin[1], R_out - skin[0]))):
            Rb_ = Rb + (batter(z + hc / 2) if batter and layer == 0 else 0); Rc = (Ra + Rb_) / 2; d = Rb_ - Ra
            if layer == 2: Rc = (Ra + Rb) / 2; d = Rb - Ra - .02
            if d <= .05: continue                                              # no room for a core (a thin parapet)
            ivals = [(0.0, 2 * math.pi)]; th0 = rng.uniform(0, 2 * math.pi)
            for hole in holes:                                                     # cut the course at the openings
                tc, half, zb_, zs = hole[:4]; ring = hole[4] if len(hole) > 4 else 0.0
                zm_ = z + hc / 2
                if zm_ < zb_: continue
                if zm_ > zs:                                                       # above the springing: fit to the arch's back
                    if not ring or zm_ - zs > half + ring: continue
                    half = math.sqrt((half + ring) ** 2 - (zm_ - zs) ** 2)
                a0 = (tc - half / Rc - th0) % (2 * math.pi); a1 = a0 + 2 * half / Rc
                for b0, b1 in ((a0, a1), (a0 - 2 * math.pi, a1 - 2 * math.pi)):
                    nxt = []
                    for c0, c1 in ivals:
                        if b1 <= c0 or b0 >= c1: nxt.append((c0, c1)); continue
                        if b0 > c0: nxt.append((c0, b0))
                        if b1 < c1: nxt.append((b1, c1))
                    ivals = nxt
            for c0, c1 in ivals:
                span = (c1 - c0) * Rc; n = max(1, round(span / (rng.uniform(*length) * (1.4 if layer == 2 else 1))))
                cuts = np.sort(rng.uniform(0, 1, n - 1)) if n > 1 else np.array([])
                cuts = np.concatenate([[0], cuts * .6 + np.linspace(0, 1, n + 1)[1:-1] * .4 if n > 1 else [], [1]])
                for a, b in zip(cuts[:-1], cuts[1:]):
                    ta, tb = c0 + (c1 - c0) * a, c0 + (c1 - c0) * b; th = th0 + (ta + tb) / 2; L = (tb - ta) * Rc
                    if L < .2: continue
                    zm = z + hc / 2
                    if top and zm > top(th % (2 * math.pi)) + (0 if layer < 2 else -.25): continue
                    if cut and cut(layer, th % (2 * math.pi), zm, Rc): continue
                    wp = Vector((center[0] + math.cos(th) * Rc, center[1] + math.sin(th) * Rc, zm))
                    dmg = _damage(layer, th % (2 * math.pi), zm, Rc, L, hc, top, cut, rng, wp)
                    if dmg is None: continue
                    M = Matrix.Translation(wp) @ Matrix.Rotation(th - math.pi / 2, 4, 'Z')
                    _block(B, keys[layer], M, layer, L, d, hc, dmg, chamfer, rng, taper=d / (2 * Rc))
                    out.append((layer, wp, th - math.pi / 2, L - .012, d, hc - .012, d / (2 * Rc)))
        z += hc
    return out

def weather(o, level=2, amp=.02, size=.25, simple=False):
    """Round off a mesh of hard chamfered pieces (Catmull-Clark; simple=True keeps the shape and only adds faces)
    and push its faces in and out a little, so stones and split wood stop reading as low-poly blocks."""
    sm = o.modifiers.new('round', 'SUBSURF'); sm.levels = sm.render_levels = level
    if simple: sm.subdivision_type = 'SIMPLE'
    tx = bpy.data.textures.new(f'{o.name}.lumps', 'CLOUDS'); tx.noise_scale = size; tx.noise_depth = 2
    dm = o.modifiers.new('lumps', 'DISPLACE'); dm.texture = tx; dm.strength = amp; dm.mid_level = .5; dm.texture_coords = 'GLOBAL'
    o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool)); o.data.update()

def snow_tops(objs, recs, rng, name='stonesnow', depth=.14, chance=.92, skip=None, frag=None):
    """Pillows of snow on every block top left open to the sky: a ray straight up from the top finds nothing within
    1.5 m. recs = stone_ring / stone_wall records (layer, centre, heading, length, depth, height, taper)."""
    from mathutils.bvhtree import BVHTree
    import bmesh
    bm = bmesh.new()
    for o in objs:
        if o.type == 'MESH': t = o.data.copy(); t.transform(o.matrix_world); bm.from_mesh(t); bpy.data.meshes.remove(t)
    bv = BVHTree.FromBMesh(bm); bm.free(); Bs = Build()
    for (layer, pos, ang, L, d, h, tp) in recs:
        if d <= .05 or L <= .1: continue                                   # a degenerate core course (a skin-only parapet)
        top = pos + Vector((0, 0, h / 2 + .01))
        if skip and skip(top): continue
        if bv.ray_cast(top + Vector((0, 0, .02)), Vector((0, 0, 1)), 1.5)[0] is not None or rng.random() > chance: continue
        hit = bv.ray_cast(top + Vector((0, 0, .6)), Vector((0, 0, -1)), 1.2)[0]       # sit on the block as it really is (tilted, spalled)
        if hit is None or hit.z < top.z - .35: continue
        top = Vector((top.x, top.y, hit.z - .02))
        t_ = depth * rng.uniform(.6, 1.2)
        if frag is not None and rng.random() < .3:                         # a broken piece fallen onto the ledge, snow over both
            fs_ = rng.uniform(.15, .4); fp = top + Vector((rng.normal(0, abs(L) * .25), rng.normal(0, abs(d) * .15), fs_ * .3))
            cbox(frag, 'stone', Matrix.Translation(fp) @ Matrix.Rotation(rng.uniform(0, 6.3), 4, 'Z') @ Matrix.Rotation(rng.normal(0, .3), 4, 'X'), (fs_ * 1.4, fs_, fs_ * .7), .03, rng.random(), rng, tex=1.6, jitter=.02, chips=3, chip=(.03, fs_ * .4), ragged=.3)
            top = top + Vector((0, 0, fs_ * .4))
        M = Matrix.Translation(top) @ Matrix.Rotation(ang, 4, 'Z')
        if rng.random() < .1: continue                                     # broken now and then
        Lc, dc = L * rng.uniform(.92, 1.04), d * rng.uniform(.75, .95); nu, nv = 10, 6; ph_ = rng.uniform(0, 50); vs, fs = [], []
        for j in range(nv + 1):                                            # a pillow: thick in the middle, feathering to nothing at its rim
            for i in range(nu + 1):
                u, v = i / nu - .5, j / nv - .5
                k = max(0.0, 1 - (2 * abs(u)) ** 3) * max(0.0, 1 - (2 * abs(v)) ** 2.5)
                h = t_ * k ** .6 * (1 + .25 * noise.noise(Vector((u * 3, v * 3, ph_)))) - .004
                x = u * Lc * (1 + tp * v * dc / max(Lc, .01)); vs.append(M @ Vector((x, v * dc, h)))
        for j in range(nv):
            for i in range(nu): a_ = j * (nu + 1) + i; fs.append((a_, a_ + 1, a_ + nu + 2, a_ + nu + 1))
        Bs.add('snow', vs, fs, [[(0, 0)] * 4] * len(fs), .5, smooth=True)
    out = Bs.build(name, dict(snow=snow()))
    print('SNOWTOPS', len(recs), 'blocks', sum(len(P['f']) for P in Bs.p.values()) // 26, 'capped', flush=True)
    return out

def snow_ridges(objs, lines, rng, name='ridgesnow', depth=(.2, .4), step=.15, across=9, lip=.07, gap_rate=.35, zcast=None):
    """Continuous snow along wall tops, bands and sills: for each line (p0, p1, width[, z_from]) rays straight down
    find the masonry's real top across the width; the snow follows it as one pillow 20-40 cm deep, its lips drooping
    a few cm over both faces, broken where the top steps by more than 25 cm and now and then (0.5-2 m) by the wind."""
    from mathutils.bvhtree import BVHTree
    import bmesh
    bm = bmesh.new()
    for o in objs:
        if o.type == 'MESH': t = o.data.copy(); t.transform(o.matrix_world); bm.from_mesh(t); bpy.data.meshes.remove(t)
    bv = BVHTree.FromBMesh(bm); bm.free(); Bs = Build(); ph = rng.uniform(0, 50)
    for li, ln in enumerate(lines):
        p0, p1, w = Vector(ln[0]).to_3d(), Vector(ln[1]).to_3d(), ln[2]; zf = ln[3] if len(ln) > 3 else (zcast or 80.0)
        u = (p1 - p0); Lw = u.length; u.normalize(); nrm = Vector((u.y, -u.x, 0)); n = max(2, int(Lw / step))
        rows, seg = [], []
        def flush():
            if len(seg) >= 3: rows.append(list(seg))
            seg.clear()
        gap_left = 0.0; last = None
        for i in range(n + 1):
            sd = Lw * i / n; col = []
            if gap_left > 0: gap_left -= Lw / n; flush(); continue
            if rng.random() < gap_rate * (Lw / n) / 1.0 * .5: gap_left = rng.uniform(.3, .9); flush(); continue
            for j in range(across):
                v = (j / (across - 1) - .5) * w; q = p0 + u * sd + nrm * v
                hit = bv.ray_cast(Vector((q.x, q.y, zf)), Vector((0, 0, -1)), zf + 5)
                col.append(None if hit[0] is None else hit[0].z)
            ok = [c for c in col if c is not None]
            if len(ok) < across * .6: flush(); last = None; continue
            zt = float(np.median(ok))
            if last is not None and abs(zt - last) > .25: flush()
            last = zt; seg.append((sd, [c if c is not None and abs(c - zt) < .3 else zt for c in col]))
        flush()
        for r in rows:                                                     # one pillow per unbroken run
            T_ = rng.uniform(*depth); m = len(r); vs, fs = [], []
            for a, (sd, col) in enumerate(r):
                e = min(a, m - 1 - a) / max(1, min(6, m // 2)); fe = min(1.0, e) ** .5     # rounded ends
                for j, zc in enumerate(col):
                    t = j / (across - 1) - .5; prof = max(0.0, 1 - (2 * abs(t)) ** 4) ** .35
                    h = T_ * prof * fe * (1 + .25 * noise.noise(Vector((sd * .8, t * 3, ph + li))))
                    vv = t * (w + 2 * lip); dz = -lip * 1.2 * max(0.0, 2 * abs(t) - .85) / .15 if abs(t) > .42 else 0.0
                    vs.append(p0 + u * sd + nrm * vv + Vector((0, 0, zc + h + dz - .01)))
            for a in range(m - 1):
                for j in range(across - 1):
                    k0 = a * across + j; fs.append((k0, k0 + across, k0 + across + 1, k0 + 1))
            Bs.add('snow', vs, fs, [[(0, 0)] * 4] * len(fs), .5, smooth=True)
    return Bs.build(name, dict(snow=snow()))

def snowmass_material():
    """Snow in bulk (research: Real Snow shading): near-white, light passing deep into it (random walk, blue deepest), a
    crust of fine lumps and broad wind ripples in the bump, and sparse glints on a clear coat."""
    def make():
        m = bpy.data.materials.new('snowmass'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L = nt.links.new
        p.inputs['Base Color'].default_value = (.86, .88, .9, 1); p.inputs['Roughness'].default_value = .55
        p.inputs['Subsurface Weight'].default_value = .35; p.inputs['Subsurface Radius'].default_value = (.3, .4, .5); p.inputs['Subsurface Scale'].default_value = .04   # more glowed pink in a warm sun
        try: p.subsurface_method = 'RANDOM_WALK'
        except Exception: pass
        g = node(nt, 'ShaderNodeNewGeometry')
        n1 = node(nt, 'ShaderNodeTexNoise', Scale=14.0, Detail=6.0); L(g.outputs['Position'], n1.inputs['Vector'])
        n2 = node(nt, 'ShaderNodeTexNoise', Scale=2.5, Detail=3.0); L(g.outputs['Position'], n2.inputs['Vector'])
        hm = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(n1.outputs['Fac'], hm.inputs[0]); hm.inputs[1].default_value = .35; L(n2.outputs['Fac'], hm.inputs[2])
        b = node(nt, 'ShaderNodeBump', Strength=.35, Distance=.015); L(hm.outputs[0], b.inputs['Height'])
        wm = node(nt, 'ShaderNodeMapping'); wm.inputs['Scale'].default_value = (.35, 1.6, .9); L(g.outputs['Position'], wm.inputs['Vector'])   # wind-scoured ripples and sastrugi, ~0.5-2 m (stage 7 critic: a smooth marshmallow slab)
        wr = node(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=4.0, Roughness=.6, Distortion=.6); L(wm.outputs['Vector'], wr.inputs['Vector'])
        b2 = node(nt, 'ShaderNodeBump', Strength=.8, Distance=.05); L(wr.outputs['Fac'], b2.inputs['Height']); L(b.outputs['Normal'], b2.inputs['Normal']); L(b2.outputs['Normal'], p.inputs['Normal'])
        mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (12, 12, 12); L(g.outputs['Position'], mp.inputs['Vector'])
        gv = node(nt, 'ShaderNodeTexVoronoi', Scale=30.0, feature='N_SPHERE_RADIUS'); L(mp.outputs['Vector'], gv.inputs['Vector'])
        gr = node(nt, 'ShaderNodeMapRange'); gr.inputs['From Min'].default_value = .525; gr.inputs['From Max'].default_value = .58; L(gv.outputs['Radius'], gr.inputs['Value'])
        L(gr.outputs['Result'], p.inputs['Coat Weight']); p.inputs['Coat Roughness'].default_value = .1; p.inputs['Coat IOR'].default_value = 1.2
        return m
    return trees.mat('snowmass', make)

def snow_sdf(name, pts, radii, voxel=.05, close=.12, open_=.07, smooth=4, mat=None):
    """One snow mass from many overlapping balls (research: Real Snow fuses metaballs; Blender 5 SDF grids): the
    points' signed distance field is closed (welds neighbours into one blanket), opened (rounds peaks into domes),
    smoothed, and meshed once."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], [], []); me.update()
    a = me.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.array(radii, np.float32))
    o = bpy.data.objects.new(name, me)
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; L = ng.links.new
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    ra = N.new('GeometryNodeInputNamedAttribute'); ra.data_type = 'FLOAT'; ra.inputs['Name'].default_value = 'radius'
    ps = N.new('GeometryNodePointsToSDFGrid'); ps.inputs['Voxel Size'].default_value = voxel
    L(gi.outputs[0], ps.inputs['Points']); L(ra.outputs['Attribute'], ps.inputs['Radius']); g = ps.outputs[0]
    for dist in (close, -close, -open_, open_):
        of = N.new('GeometryNodeSDFGridOffset'); of.inputs['Distance'].default_value = dist; L(g, of.inputs['Grid']); g = of.outputs[0]
    lp = N.new('GeometryNodeSDFGridLaplacian'); lp.inputs['Iterations'].default_value = smooth; L(g, lp.inputs['Grid']); g = lp.outputs[0]
    gm = N.new('GeometryNodeGridToMesh'); gm.inputs['Threshold'].default_value = 0.0; gm.inputs['Adaptivity'].default_value = .15; L(g, gm.inputs['Grid'])
    sm = N.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = mat or snowmass_material(); L(gm.outputs[0], sm.inputs['Geometry'])
    sh = N.new('GeometryNodeSetShadeSmooth'); L(sm.outputs[0], sh.inputs['Geometry']); L(sh.outputs[0], go.inputs[0])
    o.modifiers.new('snow', 'NODES').node_group = ng
    print('SNOWSDF', name, len(pts), 'balls', flush=True)
    return o

def snow_points(objs, area, rng, step=.12, T=(.22, .4), up=.55, skip=None, lip=True, zmax=80.0, breaks=True, lift=.35):
    """Balls for snow_sdf: rays straight down on a grid over area (x0, y0, x1, y1) find every up-facing surface open to
    the sky; each hit gets a ball sitting on it. Where the neighbouring hit drops away (an edge) the ball is pushed out
    and down and swollen: a lip that droops over the edge, broken by noise along it; patches thin out with the wind."""
    from mathutils.bvhtree import BVHTree
    import bmesh
    bm = bmesh.new()
    for o in objs:
        if o.type == 'MESH': t = o.data.copy(); t.transform(o.matrix_world); bm.from_mesh(t); bpy.data.meshes.remove(t)
    bv = BVHTree.FromBMesh(bm); bm.free(); ph = rng.uniform(0, 50)
    x0, y0, x1, y1 = area; nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    Z = np.full((ny, nx), np.nan); NZ = np.zeros((ny, nx))
    for j in range(ny):
        for i in range(nx):
            x, y = x0 + i * step, y0 + j * step
            hit = bv.ray_cast(Vector((x, y, zmax)), Vector((0, 0, -1)), zmax + 5)
            if hit[0] is None or hit[1].z < up: continue
            if skip and skip(hit[0]): continue
            Z[j, i] = hit[0].z; NZ[j, i] = hit[1].z
    Zf = Z.copy()                                                          # snow bridges gaps up to ~30 cm (between boards, joints)
    for j in range(ny):
        for i in range(nx):
            for (dj, di) in ((0, 1), (1, 0)):
                for k in (1, 2):
                    a_ = (j - dj * k, i - di * k); b_ = (j + dj * k, i + di * k)
                    if min(a_) < 0 or a_[0] >= ny or a_[1] >= nx or b_[0] >= ny or b_[1] >= nx: continue
                    za, zb_ = Z[a_], Z[b_]
                    if np.isnan(za) or np.isnan(zb_) or abs(za - zb_) > .12: continue
                    zm = (za + zb_) / 2
                    if np.isnan(Z[j, i]) or Z[j, i] < zm - .12: Zf[j, i] = zm if np.isnan(Zf[j, i]) else max(Zf[j, i], zm)
    Z = Zf
    keep = ~np.isnan(Z); seen = np.zeros_like(keep)                         # drop little islands of snow (< ~0.4 m2): they read as floating blobs
    for j0 in range(ny):
        for i0 in range(nx):
            if not keep[j0, i0] or seen[j0, i0]: continue
            stack, comp = [(j0, i0)], []; seen[j0, i0] = True
            while stack:
                j, i = stack.pop(); comp.append((j, i))
                for dj in (-1, 0, 1):
                    for di in (-1, 0, 1):
                        jj, ii = j + dj, i + di
                        if 0 <= jj < ny and 0 <= ii < nx and keep[jj, ii] and not seen[jj, ii] and abs(Z[jj, ii] - Z[j, i]) < .2: seen[jj, ii] = True; stack.append((jj, ii))
            if len(comp) * step * step < .9:
                for (j, i) in comp: Z[j, i] = np.nan
    pts, rad = [], []
    for j in range(ny):
        for i in range(nx):
            z = Z[j, i]
            if np.isnan(z): continue
            near = sum(1 for dj in (-1, 0, 1) for di in (-1, 0, 1) if 0 <= j + dj < ny and 0 <= i + di < nx and not np.isnan(Z[j + dj, i + di]) and abs(Z[j + dj, i + di] - z) < .15)
            if near < 8: continue                                          # a ledge under ~35 cm deep: snow does not stay on it
            x, y = x0 + i * step, y0 + j * step
            thin = float(kit.smoothstep(-.55, -.15, noise.noise(Vector((x * .7, y * .7, ph))))) if breaks else 1.0   # wind breaks every half metre to two
            if thin < .05: continue
            t = rng.uniform(*T) * (.6 + .4 * thin)
            p = Vector((x, y, z + t * lift)); r = t * .75                  # lift < .35 sinks the balls: a thinner coat that still fuses
            if lip:
                out = Vector((0, 0, 0))
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    jj, ii = j + dj, i + di
                    if not (0 <= jj < ny and 0 <= ii < nx) or np.isnan(Z[jj, ii]) or Z[jj, ii] < z - .3: out += Vector((di, dj, 0))
                if out.length > 0 and noise.noise(Vector((x * 1.4, y * 1.4, ph + 3))) > -.25:
                    out.normalize(); p += out * t * .45 - Vector((0, 0, t * .3)); r *= 1.3
            pts.append(p); rad.append(r)
    return pts, rad

def arch(B, rng, key, theta, R_out, R_in, half, z_spring, ring=.6, n=None, chamfer=.05):
    """Voussoirs through the full thickness of a round wall over an opening `half` wide (arc length at the outer face)
    centred at theta, springing at z_spring: a semicircle of wedge blocks."""
    n = n or max(7, int(math.pi * (half + ring / 2) / .5) | 1); Rm = (R_out + R_in) / 2; d = R_out - R_in
    for k in range(n):
        f0, f1 = math.pi * k / n, math.pi * (k + 1) / n; fm = (f0 + f1) / 2; ra = half + ring / 2
        s, zz = -math.cos(fm) * ra, z_spring + math.sin(fm) * ra
        th = theta + s / R_out
        e = Vector((-math.cos(fm), 0, math.sin(fm)))                         # outwards along the arch radius (t, r, z)
        M = Matrix.Translation((math.cos(th) * Rm, math.sin(th) * Rm, zz)) @ Matrix.Rotation(th - math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.pi / 2 - fm, 4, 'Y')
        w = (f1 - f0) * ra - .015
        cbox(B, key, M, (w, d + .04, ring), chamfer, float(rng.uniform(0, 1)), rng, tex=1.6, jitter=.005, chips=int(rng.integers(0, 2)), taper=.0)

def frame(p0, p1, up=Vector((0, 0, 1))):
    """A matrix whose local x runs from p0 to p1 (origin at the middle), z as close to `up` as possible."""
    x = (Vector(p1) - Vector(p0)).normalized(); y = Vector(up).cross(x)
    if y.length < 1e-6: y = Vector((0, 1, 0)).cross(x)
    y.normalize(); z = x.cross(y)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = (Vector(p0) + Vector(p1)) / 2
    return M

def beam(B, key, p0, p1, w, h, rnd, rng, c=.02, up=Vector((0, 0, 1)), tex=1.5, jitter=.004, chips=0):
    """A hewn beam from p0 to p1, w wide, h tall."""
    L = (Vector(p1) - Vector(p0)).length
    cbox(B, key, frame(p0, p1, up), (L, w, h), c, rnd, rng, grain=0, tex=tex, jitter=jitter, chips=chips)

def log(B, key, p0, p1, r, rnd, rng, n=12, taper=.0, rings=6, tex=1.5, flat=0.0, wob=.06, sweep=.015):
    """A round log p0 -> p1, radius r (tapering by `taper` towards p1), a little out of round and bumpy along its length;
    end caps use material slot 1 (end grain). flat > 0 hews the top and bottom flat (laft logs sit on each other)."""
    p0, p1 = Vector(p0), Vector(p1); M = frame(p0, p1); L = (p1 - p0).length
    ph = rng.uniform(0, 100); vs, fs, uvs, mi = [], [], [], []
    for j in range(rings + 1):
        t = j / rings; x = -L / 2 + L * t; rr = r * (1 - taper * t)
        for i in range(n):
            a = 2 * math.pi * i / n
            k = 1 + wob * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, x * .7 + ph)))
            y, z = math.cos(a) * rr * k, math.sin(a) * rr * k
            if flat: z = max(min(z, rr * (1 - flat)), -rr * (1 - flat))
            y += sweep * math.sin(math.pi * t) * (1 if ph % 2 > 1 else -1)                # a gentle sweep along the log
            vs.append(M @ Vector((x, y, z)))
    for j in range(rings):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n; f = (a, b, b + n, a + n); fs.append(f); mi.append(0)
            u0 = i / n * 2 * math.pi * r / tex; u1 = (i + 1) / n * 2 * math.pi * r / tex; v0 = j / rings * L / tex; v1 = (j + 1) / rings * L / tex
            o = rnd * 37 % 10
            uvs.append([(u0 + o, v0 + o), (u1 + o, v0 + o), (u1 + o, v1 + o), (u0 + o, v1 + o)])
    for j, sg in ((0, -1), (rings, 1)):                                     # end grain: uv = the section, centred
        ids = [j * n + i for i in range(n)]; ids = ids[::-1] if sg < 0 else ids
        fs.append(tuple(ids)); mi.append(1); rr = r * (1 - taper * j / rings)
        uvs.append([(math.cos(2 * math.pi * (i % n) / n) * rr, math.sin(2 * math.pi * (i % n) / n) * rr) for i in ids])
    B._k(key); P = B.p[key]; k0 = len(P['f'])
    B.add(key, vs, fs, uvs, rnd, mi, smooth=True)
    for i in range(len(fs)): P['sm'][k0 + i] = mi[i] == 0

def billet(kind, r, rng, a0=None, nn=26):
    """The section of a split billet with the pith at (0, 0): a half, quarter or third of a round (or a whole round),
    the bark arc a little out of round. Returns the outline and its centre of area."""
    span = dict(half=math.pi, quarter=math.pi / 2, third=2 * math.pi / 3, round=2 * math.pi)[kind]
    a0 = rng.uniform(0, 2 * math.pi) if a0 is None else a0; ph = rng.uniform(0, 50)
    sec = [(0.0, 0.0)] if kind != 'round' else []
    for i in range(nn):
        a = a0 + span * i / (nn - 1) if kind != 'round' else a0 + 2 * math.pi * i / nn
        k = 1 + .04 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, ph)))
        sec.append((math.cos(a) * r * k, math.sin(a) * r * k))
    c = (float(np.mean([q[0] for q in sec])), float(np.mean([q[1] for q in sec])))
    return sec, c

def split_log(B, key, p0, p1, r, rnd, rng, kind=None, tex=1.5, sec=None):
    """A split billet of firewood from p0 to p1 (its centre of area on that line): bark on the arc (slot 2, smooth),
    flat split faces (slot 0), ends (slot 1) with a small bevel; the end UVs keep the pith at (0, 0) so the rings
    centre on it."""
    kind = kind or rng.choice(['half', 'quarter', 'third', 'round'], p=[.35, .35, .2, .1])
    raw, c = sec if sec else billet(kind, r, rng)
    sec = [(a - c[0], b - c[1]) for a, b in raw]
    p0, p1 = Vector(p0), Vector(p1); M = frame(p0, p1); L = (p1 - p0).length; m = len(sec); o = rnd * 37 % 10; bev = .006
    inner = [(a * (1 - bev / max(r, .01) * 1.6), b * (1 - bev / max(r, .01) * 1.6)) for a, b in sec]
    rin = [(a + c[0], b + c[1]) for a, b in inner]
    vs = [M @ Vector((x, a, b)) for x in (-L / 2 + bev, L / 2 - bev) for a, b in sec] + [M @ Vector((x, a, b)) for x in (-L / 2, L / 2) for a, b in inner]
    fs, uvs, mi = [], [], []
    for i in range(m):
        j = (i + 1) % m; fs.append((i, j, m + j, m + i)); mi.append(0 if kind != 'round' and i in (0, m - 1) else 2)
        uvs.append([(i * .04 + o, o), ((i + 1) * .04 + o, o), ((i + 1) * .04 + o, L / tex + o), (i * .04 + o, L / tex + o)])
        fs.append((2 * m + j, 2 * m + i, i, j)); mi.append(1); uvs.append([rin[j], rin[i], raw[i], raw[j]])
        fs.append((m + i, m + j, 3 * m + j, 3 * m + i)); mi.append(1); uvs.append([raw[i], raw[j], rin[j], rin[i]])
    fs.append(tuple(range(3 * m - 1, 2 * m - 1, -1))); fs.append(tuple(range(3 * m, 4 * m))); mi += [1, 1]
    uvs.append([rin[i] for i in range(m - 1, -1, -1)]); uvs.append([rin[i] for i in range(m)])
    B._k(key); P = B.p[key]; k0 = len(P['f']); B.add(key, vs, fs, uvs, rnd, mi)
    for i in range(len(fs)): P['sm'][k0 + i] = mi[i] == 2

def lathe_into(B, key, prof, M, rnd, n=24, tex=.5, deform=None):
    """A body of revolution [(radius, z), ...] round local z, placed by M; deform(local point, angle) -> new local point."""
    vs, fs, uvs = [], [], []
    for j, (r, z) in enumerate(prof):
        for i in range(n):
            a = 2 * math.pi * i / n; q = Vector((r * math.cos(a), r * math.sin(a), z))
            vs.append(M @ (deform(q, a) if deform else q))
    for j in range(len(prof) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n; fs.append((a, b, b + n, a + n))
            uvs.append([(i / n * 4, prof[j][1] / tex), ((i + 1) / n * 4, prof[j][1] / tex), ((i + 1) / n * 4, prof[j + 1][1] / tex), (i / n * 4, prof[j + 1][1] / tex)])
    B.add(key, vs, fs, uvs, rnd, smooth=True)

# ---------------------------------------------------------------- materials
def _attr(nt, name): return node(nt, 'ShaderNodeAttribute', attribute_name=name)

def photo_material(name, tex, tint=(1, 1, 1), sat=1.0, val=1.0, normal=1.0, spread=(.75, 1.15), wet=.5, frost=.35,
                   lichen=0.0, soot=0.0, rough_add=0.0, checks=0.0, streaks=0.0, box=0.0, hue=0.0, granite=None):
    """A photo-textured surface mapped by the piece's UVs: per-piece tone from 'rnd', darker and wetter in the lowest
    0.5 m ('hag'), frost on faces turned up, optional lichen blobs on up- and north faces, optional soot high up."""
    def make():
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L = nt.links.new
        uv = node(nt, 'ShaderNodeUVMap', uv_map='UVMap'); rnd = _attr(nt, 'rnd')
        if box:                                                                # box-projected in world space (no stretch on slanted breaks), shifted per piece
            g0 = node(nt, 'ShaderNodeNewGeometry'); of = node(nt, 'ShaderNodeVectorMath', operation='SCALE'); of.inputs[0].default_value = (17.3, 31.7, 7.1)
            L(rnd.outputs['Fac'], of.inputs['Scale']); ad = node(nt, 'ShaderNodeVectorMath', operation='ADD'); L(g0.outputs['Position'], ad.inputs[0]); L(of.outputs[0], ad.inputs[1])
            sc_ = node(nt, 'ShaderNodeVectorMath', operation='SCALE'); sc_.inputs['Scale'].default_value = 1 / box; L(ad.outputs[0], sc_.inputs[0]); co_ = sc_.outputs[0]
            d = img(nt, f'{tex}_Diffuse', co_); n_ = img(nt, f'{tex}_nor_gl', co_, True); r = img(nt, f'{tex}_Rough', co_, True)
        else:
            d = img(nt, f'{tex}_Diffuse', uv.outputs['UV'], box=False); n_ = img(nt, f'{tex}_nor_gl', uv.outputs['UV'], True, box=False); r = img(nt, f'{tex}_Rough', uv.outputs['UV'], True, box=False)
        hs = node(nt, 'ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; L(d.outputs['Color'], hs.inputs['Color'])
        if granite:                                                            # granite by procedure: a blue-grey ground, broad mottling, fine black-and-white crystals
            g1 = node(nt, 'ShaderNodeNewGeometry'); mo = node(nt, 'ShaderNodeTexNoise', Scale=.9, Detail=5.0, Roughness=.6); L(g1.outputs['Position'], mo.inputs['Vector'])
            mr = node(nt, 'ShaderNodeValToRGB'); mr.color_ramp.elements[0].position = .3; mr.color_ramp.elements[0].color = (*granite[0], 1); mr.color_ramp.elements[1].position = .75; mr.color_ramp.elements[1].color = (*granite[1], 1)
            L(mo.outputs['Fac'], mr.inputs['Fac'])
            vx = node(nt, 'ShaderNodeTexVoronoi', Scale=140.0, Randomness=1.0); L(g1.outputs['Position'], vx.inputs['Vector'])
            xr = node(nt, 'ShaderNodeValToRGB'); xr.color_ramp.elements[0].position = .25; xr.color_ramp.elements[0].color = (.02, .02, .025, 1); xr.color_ramp.elements[1].position = .85; xr.color_ramp.elements[1].color = (.55, .56, .58, 1)
            L(vx.outputs['Color'], xr.inputs['Fac'])
            gm = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='OVERLAY'); gm.inputs['Factor'].default_value = .45; gi = [k for k in gm.inputs if k.type == 'RGBA']
            L(mr.outputs['Color'], gi[0]); L(xr.outputs['Color'], gi[1])
            ph_ = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); ph_.inputs['Factor'].default_value = .12; pi_ = [k for k in ph_.inputs if k.type == 'RGBA']   # a breath of the photo's grain
            L([k for k in gm.outputs if k.type == 'RGBA'][0], pi_[0]); L(d.outputs['Color'], pi_[1])
            L([k for k in ph_.outputs if k.type == 'RGBA'][0], hs.inputs['Color'])
        if hue:                                                                # each piece its own cast: a touch warmer or bluer
            hh = node(nt, 'ShaderNodeMapRange'); hh.inputs['To Min'].default_value = .5 - hue; hh.inputs['To Max'].default_value = .5 + hue
            rr_ = node(nt, 'ShaderNodeMath', operation='FRACT'); m7 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); m7.inputs[1].default_value = 7.31
            L(rnd.outputs['Fac'], m7.inputs[0]); L(m7.outputs[0], rr_.inputs[0]); L(rr_.outputs[0], hh.inputs['Value']); L(hh.outputs['Result'], hs.inputs['Hue'])
        tone = node(nt, 'ShaderNodeMapRange'); tone.inputs['To Min'].default_value = spread[0] * val; tone.inputs['To Max'].default_value = spread[1] * val
        L(rnd.outputs['Fac'], tone.inputs['Value']); L(tone.outputs['Result'], hs.inputs['Value'])
        col = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); col.inputs['Factor'].default_value = 1.0; ci = [k for k in col.inputs if k.type == 'RGBA']
        L(hs.outputs['Color'], ci[0]); ci[1].default_value = (*tint, 1); c = [k for k in col.outputs if k.type == 'RGBA'][0]
        hag = _attr(nt, 'hag'); geo = node(nt, 'ShaderNodeNewGeometry')
        if checks:                                                             # drying checks: thin dark cracks running with the grain
            cm_ = node(nt, 'ShaderNodeMapping'); cm_.inputs['Scale'].default_value = (14.0, .6, 1.0); L(uv.outputs['UV'], cm_.inputs['Vector'])
            cn = node(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=2.0); L(cm_.outputs['Vector'], cn.inputs['Vector'])
            cd = node(nt, 'ShaderNodeMath', operation='ABSOLUTE'); cs = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); cs.inputs[1].default_value = .5
            L(cn.outputs['Fac'], cs.inputs[0]); L(cs.outputs[0], cd.inputs[0])
            cr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); cr.inputs['From Min'].default_value = .012; cr.inputs['From Max'].default_value = .0
            cr.inputs['To Max'].default_value = checks; L(cd.outputs[0], cr.inputs['Value'])
            cg = node(nt, 'ShaderNodeTexNoise', Scale=1.5); L(uv.outputs['UV'], cg.inputs['Vector'])
            cgr = node(nt, 'ShaderNodeMapRange'); cgr.inputs['From Min'].default_value = .45; cgr.inputs['From Max'].default_value = .6; L(cg.outputs['Fac'], cgr.inputs['Value'])
            ck = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(cr.outputs['Result'], ck.inputs[0]); L(cgr.outputs['Result'], ck.inputs[1])
            ckm = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); ki = [k for k in ckm.inputs if k.type == 'RGBA']
            L(ck.outputs[0], ckm.inputs['Factor']); L(c, ki[0]); ki[1].default_value = (.08, .07, .06, 1); c = [k for k in ckm.outputs if k.type == 'RGBA'][0]
        wz = node(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=4.0); L(geo.outputs['Position'], wz.inputs['Vector'])
        wl = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(wz.outputs['Fac'], wl.inputs[0]); wl.inputs[1].default_value = .5; L(hag.outputs['Fac'], wl.inputs[2])
        wm = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); wm.inputs['From Min'].default_value = .75; wm.inputs['From Max'].default_value = .15
        wm.inputs['To Max'].default_value = wet; L(wl.outputs[0], wm.inputs['Value'])
        dk = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); di = [k for k in dk.inputs if k.type == 'RGBA']
        L(wm.outputs['Result'], dk.inputs['Factor']); L(c, di[0]); di[1].default_value = (.35, .33, .32, 1); c = [k for k in dk.outputs if k.type == 'RGBA'][0]
        if streaks:                                                            # rain streaks: long vertical stains in bands
            sp = node(nt, 'ShaderNodeMapping'); sp.inputs['Scale'].default_value = (2.2, 2.2, .12); L(geo.outputs['Position'], sp.inputs['Vector'])
            sn_ = node(nt, 'ShaderNodeTexNoise', Scale=3.0, Detail=5.0, Roughness=.6); L(sp.outputs['Vector'], sn_.inputs['Vector'])
            sr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); sr.inputs['From Min'].default_value = .5; sr.inputs['From Max'].default_value = .68
            sr.inputs['To Max'].default_value = streaks; L(sn_.outputs['Fac'], sr.inputs['Value'])
            sm2 = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); s2 = [k for k in sm2.inputs if k.type == 'RGBA']
            L(sr.outputs['Result'], sm2.inputs['Factor']); L(c, s2[0]); s2[1].default_value = (.4, .38, .36, 1); c = [k for k in sm2.outputs if k.type == 'RGBA'][0]
        if soot:                                                               # smoke-blackened high up indoors
            sz = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); sz.inputs['From Min'].default_value = 1.6; sz.inputs['From Max'].default_value = 3.2
            sz.inputs['To Max'].default_value = soot; L(hag.outputs['Fac'], sz.inputs['Value'])
            si_ = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(sz.outputs['Result'], si_.inputs[0]); L(_attr(nt, 'ins').outputs['Fac'], si_.inputs[1]); sz = si_
            sm = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); si = [k for k in sm.inputs if k.type == 'RGBA']
            L(sz.outputs[0], sm.inputs['Factor']); L(c, si[0]); si[1].default_value = (.06, .05, .045, 1); c = [k for k in sm.outputs if k.type == 'RGBA'][0]
        if lichen:                                                             # pale grey-green crust in round patches on tops and north faces
            sep = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sep.inputs['Vector'])
            nf = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(sep.outputs['Y'], nf.inputs[0]); nf.inputs[1].default_value = .5; L(sep.outputs['Z'], nf.inputs[2])
            lv = node(nt, 'ShaderNodeTexVoronoi', Scale=4.0); L(geo.outputs['Position'], lv.inputs['Vector'])
            ln = node(nt, 'ShaderNodeTexNoise', Scale=9.0, Detail=6.0); L(geo.outputs['Position'], ln.inputs['Vector'])
            lm = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(ln.outputs['Fac'], lm.inputs[0]); lm.inputs[1].default_value = .6; L(nf.outputs[0], lm.inputs[2])
            lr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); lr.inputs['From Min'].default_value = .65; lr.inputs['From Max'].default_value = .8
            lr.inputs['To Max'].default_value = lichen; L(lm.outputs[0], lr.inputs['Value'])
            lc = node(nt, 'ShaderNodeMix', data_type='RGBA'); li = [k for k in lc.inputs if k.type == 'RGBA']
            L(lr.outputs['Result'], lc.inputs['Factor']); L(c, li[0]); li[1].default_value = (.36, .38, .33, 1); c = [k for k in lc.outputs if k.type == 'RGBA'][0]
        if frost:                                                              # rime on faces turned up, broken up
            sep2 = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sep2.inputs['Vector'])
            fn = node(nt, 'ShaderNodeTexNoise', Scale=14.0, Detail=6.0); L(geo.outputs['Position'], fn.inputs['Vector'])
            fz = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(fn.outputs['Fac'], fz.inputs[0]); fz.inputs[1].default_value = .5; L(sep2.outputs['Z'], fz.inputs[2])
            fr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); fr.inputs['From Min'].default_value = .85; fr.inputs['From Max'].default_value = 1.15
            fr.inputs['To Max'].default_value = frost; L(fz.outputs[0], fr.inputs['Value'])
            fo = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); fo.inputs[0].default_value = 1.0; L(_attr(nt, 'ins').outputs['Fac'], fo.inputs[1])
            fx = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(fr.outputs['Result'], fx.inputs[0]); L(fo.outputs[0], fx.inputs[1]); fr = fx
            fc = node(nt, 'ShaderNodeMix', data_type='RGBA'); fi = [k for k in fc.inputs if k.type == 'RGBA']
            L(fr.outputs[0], fc.inputs['Factor']); L(c, fi[0]); fi[1].default_value = (.7, .74, .8, 1); c = [k for k in fc.outputs if k.type == 'RGBA'][0]
        sepn = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sepn.inputs['Vector'])   # weathered paler on top, darker underneath
        tb = node(nt, 'ShaderNodeMapRange'); tb.inputs['From Min'].default_value = -1; tb.inputs['To Min'].default_value = .78; tb.inputs['To Max'].default_value = 1.12; L(sepn.outputs['Z'], tb.inputs['Value'])
        tbm = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); tbm.inputs['Factor'].default_value = 1.0; ti_ = [k for k in tbm.inputs if k.type == 'RGBA']
        L(c, ti_[0]); L(tb.outputs['Result'], ti_[1]); c = [k for k in tbm.outputs if k.type == 'RGBA'][0]
        L(c, p.inputs['Base Color'])
        ra = node(nt, 'ShaderNodeMath', operation='ADD'); ra.inputs[1].default_value = rough_add; L(r.outputs['Color'], ra.inputs[0]); L(ra.outputs[0], p.inputs['Roughness'])
        nm = node(nt, 'ShaderNodeNormalMap', Strength=normal); L(n_.outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], p.inputs['Normal'])
        return m
    return trees.mat(name, make)

def endgrain_material(name='endgrain', base=(.24, .21, .17), soot=0.0, heart=.75):
    """Sawn or split log ends: growth rings round the pith (UV origin), wandering and of uneven width, a darker heart,
    radial drying checks running out from the pith, a weathered rim."""
    def make():
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; L = nt.links.new
        M_ = lambda op, a=None, b=None, c=None: node(nt, 'ShaderNodeMath', operation=op)
        uv = node(nt, 'ShaderNodeUVMap', uv_map='UVMap'); rnd = _attr(nt, 'rnd'); sep = node(nt, 'ShaderNodeSeparateXYZ'); L(uv.outputs['UV'], sep.inputs['Vector'])
        dist = node(nt, 'ShaderNodeVectorMath', operation='LENGTH'); L(uv.outputs['UV'], dist.inputs[0])
        wn = node(nt, 'ShaderNodeTexNoise', Scale=18.0, Detail=4.0); L(uv.outputs['UV'], wn.inputs['Vector'])
        wd = M_('MULTIPLY_ADD'); L(wn.outputs['Fac'], wd.inputs[0]); wd.inputs[1].default_value = .006; L(dist.outputs['Value'], wd.inputs[2])
        ring = M_('MULTIPLY'); ring.inputs[1].default_value = 1 / .0035; L(wd.outputs[0], ring.inputs[0])
        fr = M_('FRACT'); L(ring.outputs[0], fr.inputs[0])
        late = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); late.inputs['From Min'].default_value = .65; late.inputs['From Max'].default_value = .95
        late.inputs['To Min'].default_value = 1.0; late.inputs['To Max'].default_value = .72; L(fr.outputs[0], late.inputs['Value'])   # dark latewood bands
        hr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); hr.inputs['From Min'].default_value = .02; hr.inputs['From Max'].default_value = .045
        hr.inputs['To Min'].default_value = heart; L(dist.outputs['Value'], hr.inputs['Value'])                                     # a darker heart
        ang = M_('ARCTAN2'); L(sep.outputs['Y'], ang.inputs[0]); L(sep.outputs['X'], ang.inputs[1])
        an = node(nt, 'ShaderNodeTexNoise', Scale=40.0, Detail=2.0); L(uv.outputs['UV'], an.inputs['Vector'])
        aw = M_('MULTIPLY_ADD'); L(an.outputs['Fac'], aw.inputs[0]); aw.inputs[1].default_value = .5; L(ang.outputs[0], aw.inputs[2])
        rays = M_('MULTIPLY'); rays.inputs[1].default_value = 3.0; L(aw.outputs[0], rays.inputs[0]); sn = M_('SINE'); L(rays.outputs[0], sn.inputs[0])
        ab = M_('ABSOLUTE'); L(sn.outputs[0], ab.inputs[0])
        ck = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); ck.inputs['From Min'].default_value = .0; ck.inputs['From Max'].default_value = .05
        ck.inputs['To Min'].default_value = .25; L(ab.outputs[0], ck.inputs['Value'])                                               # radial checks
        cl = node(nt, 'ShaderNodeMapRange'); cl.inputs['From Min'].default_value = .006; cl.inputs['From Max'].default_value = .02; cl.inputs['To Min'].default_value = 1.0; cl.inputs['To Max'].default_value = 0.0
        L(dist.outputs['Value'], cl.inputs['Value'])
        cm_ = M_('MAXIMUM'); L(ck.outputs['Result'], cm_.inputs[0]); L(cl.outputs['Result'], cm_.inputs[1])                    # none right at the pith
        cg = node(nt, 'ShaderNodeTexNoise', Scale=60.0); L(uv.outputs['UV'], cg.inputs['Vector'])
        cgm = node(nt, 'ShaderNodeMapRange'); cgm.inputs['From Min'].default_value = .45; cgm.inputs['From Max'].default_value = .55; L(cg.outputs['Fac'], cgm.inputs['Value'])
        ckm = M_('MAXIMUM'); L(cm_.outputs[0], ckm.inputs[0]); L(cgm.outputs['Result'], ckm.inputs[1])                          # only some rays open
        k = M_('MULTIPLY'); L(late.outputs['Result'], k.inputs[0]); L(hr.outputs['Result'], k.inputs[1])
        k3 = M_('MULTIPLY'); L(k.outputs[0], k3.inputs[0]); L(ckm.outputs[0], k3.inputs[1])
        tone = node(nt, 'ShaderNodeMapRange'); tone.inputs['To Min'].default_value = .75; tone.inputs['To Max'].default_value = 1.15; L(rnd.outputs['Fac'], tone.inputs['Value'])
        k2 = M_('MULTIPLY'); L(k3.outputs[0], k2.inputs[0]); L(tone.outputs['Result'], k2.inputs[1])
        cm = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); cm.inputs['Factor'].default_value = 1.0; ci = [x for x in cm.inputs if x.type == 'RGBA']
        ci[0].default_value = (*[b * (1 - soot) for b in base], 1); L(k2.outputs[0], ci[1]); L([x for x in cm.outputs if x.type == 'RGBA'][0], p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = .9
        b = node(nt, 'ShaderNodeBump', Strength=.5, Distance=.003); L(k3.outputs[0], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
        return m
    return trees.mat(name, make)

def paint_material(name='ochre', color=(.62, .42, .13), wear=(1.45, 1.6)):
    """Gold-ochre paint on timber, worn back to grey wood on the edges and up-faces (pointiness + noise)."""
    def make():
        m = photo_material(name + '.base', 'rough_wood', tint=(.55, .55, .55), sat=.3, val=.9).copy(); m.name = name; nt = m.node_tree; L = nt.links.new
        p = nt.nodes['Principled BSDF']; wood = p.inputs['Base Color'].links[0].from_socket
        geo = node(nt, 'ShaderNodeNewGeometry'); nz = node(nt, 'ShaderNodeTexNoise', Scale=18.0, Detail=8.0, Roughness=.7); L(geo.outputs['Position'], nz.inputs['Vector'])
        pt = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(geo.outputs['Pointiness'], pt.inputs[0]); pt.inputs[1].default_value = 2.0; L(nz.outputs['Fac'], pt.inputs[2])
        wr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); wr.inputs['From Min'].default_value = wear[0]; wr.inputs['From Max'].default_value = wear[1]; L(pt.outputs[0], wr.inputs['Value'])
        mx = node(nt, 'ShaderNodeMix', data_type='RGBA'); mi = [k for k in mx.inputs if k.type == 'RGBA']
        L(wr.outputs['Result'], mx.inputs['Factor']); mi[0].default_value = (*color, 1); L(wood, mi[1])
        L([k for k in mx.outputs if k.type == 'RGBA'][0], p.inputs['Base Color'])
        return m
    return trees.mat(name, make)

def shield_material(name='shield', c0=(.38, .09, .05), c1=(.55, .38, .12)):
    """A planked round shield painted in two fields (faded red, ochre) split on a slant, worn to wood at the edges."""
    def make():
        m = photo_material(name + '.base', 'weathered_planks', tint=(.6, .58, .55), sat=.4, val=.9, frost=0, wet=0).copy(); m.name = name; nt = m.node_tree; L = nt.links.new
        p = nt.nodes['Principled BSDF']; wood = p.inputs['Base Color'].links[0].from_socket
        uv = node(nt, 'ShaderNodeUVMap', uv_map='UVMap'); sep = node(nt, 'ShaderNodeSeparateXYZ'); L(uv.outputs['UV'], sep.inputs['Vector'])
        sl = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(sep.outputs['X'], sl.inputs[0]); sl.inputs[1].default_value = .6; L(sep.outputs['Y'], sl.inputs[2])
        st = node(nt, "ShaderNodeMath", operation="GREATER_THAN"); st.inputs[1].default_value = 8.0; L(sl.outputs[0], st.inputs[0])
        pc = node(nt, 'ShaderNodeMix', data_type='RGBA'); pi_ = [k for k in pc.inputs if k.type == 'RGBA']; L(st.outputs[0], pc.inputs['Factor']); pi_[0].default_value = (*c0, 1); pi_[1].default_value = (*c1, 1)
        geo = node(nt, 'ShaderNodeNewGeometry'); nz = node(nt, 'ShaderNodeTexNoise', Scale=22.0, Detail=8.0, Roughness=.7); L(geo.outputs['Position'], nz.inputs['Vector'])
        wr = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); wr.inputs['From Min'].default_value = .52; wr.inputs['From Max'].default_value = .6; L(nz.outputs['Fac'], wr.inputs['Value'])
        mx = node(nt, 'ShaderNodeMix', data_type='RGBA'); mi = [k for k in mx.inputs if k.type == 'RGBA']
        L(wr.outputs['Result'], mx.inputs['Factor']); L([k for k in pc.outputs if k.type == 'RGBA'][0], mi[0]); L(wood, mi[1])
        mm = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mm.inputs['Factor'].default_value = 1.0; mmi = [k for k in mm.inputs if k.type == 'RGBA']
        L([k for k in mx.outputs if k.type == 'RGBA'][0], mmi[0]); L(wood, mmi[1])
        ov = node(nt, 'ShaderNodeMix', data_type='RGBA'); ov.inputs['Factor'].default_value = .55; oi = [k for k in ov.inputs if k.type == 'RGBA']
        L([k for k in mx.outputs if k.type == 'RGBA'][0], oi[0]); L([k for k in mm.outputs if k.type == 'RGBA'][0], oi[1])
        L([k for k in ov.outputs if k.type == 'RGBA'][0], p.inputs['Base Color'])
        return m
    return trees.mat(name, make)

def disc(B, key, M, r, t, rnd, n=40, tex=.25):
    """A flat round board (shield, lid) in the local xy plane, UVs planar so planks run straight across."""
    vs = [M @ Vector((0, 0, t / 2)), M @ Vector((0, 0, -t / 2))]
    for i in range(n): a = 2 * math.pi * i / n; vs += [M @ Vector((math.cos(a) * r, math.sin(a) * r, t / 2)), M @ Vector((math.cos(a) * r, math.sin(a) * r, -t / 2))]
    fs, uvs = [], []; P = lambda i: (math.cos(2 * math.pi * i / n) * r / tex + 5, math.sin(2 * math.pi * i / n) * r / tex + 5)
    for i in range(n):
        j = (i + 1) % n; fs.append((0, 2 + 2 * i, 2 + 2 * j)); uvs.append([(5, 5), P(i), P(j)])
        fs.append((1, 3 + 2 * j, 3 + 2 * i)); uvs.append([(5, 5), P(j), P(i)])
        fs.append((2 + 2 * i, 3 + 2 * i, 3 + 2 * j, 2 + 2 * j)); uvs.append([P(i), P(i), P(j), P(j)])
    B.add(key, vs, fs, uvs, rnd)

def snow(): return snowmass_material()                                 # stage 7: the roofs and tops in the same bulk snow as the SDF masses (ripples, glints, deep light)

def fire_volume(name, base, w, d, h, seed=0, strength=140.0):
    """Fire as an emitting volume over a hearth: tongues of noise rising and thinning with height, hotter (whiter) at
    the root, blackbody 900-1900 K; a smoky density fading in above. Far softer up close than flame cards."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(base[0], base[1], base[2] + h / 2)); o = bpy.context.active_object; o.name = name
    o.scale = (w, d, h); bpy.context.scene.collection.objects.unlink(o)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = node(nt, 'ShaderNodeOutputMaterial'); pv = node(nt, 'ShaderNodeVolumePrincipled'); tc = node(nt, 'ShaderNodeTexCoord')
    sep = node(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sep.inputs['Vector'])           # 0..1 over the box
    mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (w * 7, d * 7, h * 1.6); mp.inputs['Location'].default_value = (seed * 3.1, seed * 1.7, -seed * .9)
    L(tc.outputs['Generated'], mp.inputs['Vector'])
    nz = node(nt, 'ShaderNodeTexNoise', Scale=1.6, Detail=8.0, Roughness=.62, Distortion=2.2); L(mp.outputs['Vector'], nz.inputs['Vector'])
    cx = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); cx.inputs[1].default_value = .5; L(sep.outputs['X'], cx.inputs[0])
    cy = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); cy.inputs[1].default_value = .5; L(sep.outputs['Y'], cy.inputs[0])
    cl = node(nt, 'ShaderNodeCombineXYZ'); L(cx.outputs[0], cl.inputs['X']); L(cy.outputs[0], cl.inputs['Y'])
    rl = node(nt, 'ShaderNodeVectorMath', operation='LENGTH'); L(cl.outputs[0], rl.inputs[0])
    wid = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(sep.outputs['Z'], wid.inputs[0]); wid.inputs[1].default_value = -.38; wid.inputs[2].default_value = .48   # narrower with height
    rad = node(nt, 'ShaderNodeMath', operation='DIVIDE'); L(rl.outputs['Value'], rad.inputs[0]); L(wid.outputs[0], rad.inputs[1])
    fall = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); fall.inputs['From Min'].default_value = 1.0; fall.inputs['From Max'].default_value = .2; L(rad.outputs[0], fall.inputs['Value'])
    up = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); up.inputs['From Min'].default_value = 1.0; up.inputs['From Max'].default_value = .0; L(sep.outputs['Z'], up.inputs['Value'])
    t1 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(fall.outputs['Result'], t1.inputs[0]); L(up.outputs['Result'], t1.inputs[1])
    t1b = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); t1b.inputs[1].default_value = .9; L(t1.outputs[0], t1b.inputs[0])
    t2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(nz.outputs['Fac'], t2.inputs[0]); t2.inputs[1].default_value = 2.2; L(t1b.outputs[0], t2.inputs[2])
    flame = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); flame.inputs['From Min'].default_value = 1.5; flame.inputs['From Max'].default_value = 1.85; L(t2.outputs[0], flame.inputs['Value'])
    temp = node(nt, 'ShaderNodeMapRange'); temp.inputs['To Min'].default_value = 900; temp.inputs['To Max'].default_value = 1900; L(flame.outputs['Result'], temp.inputs['Value'])
    L(temp.outputs['Result'], pv.inputs['Temperature'])
    es = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); es.inputs[1].default_value = strength; L(flame.outputs['Result'], es.inputs[0]); L(es.outputs[0], pv.inputs['Blackbody Intensity'])
    pv.inputs['Density'].default_value = 0.0                                # flame only: the smoke would glow in the fire light like a bulb
    pv.inputs['Color'].default_value = (.3, .28, .26, 1)
    L(pv.outputs[0], out.inputs['Volume']); o.data.materials.append(m)
    try: m.cycles.emission_sampling = 'NONE'
    except Exception: pass
    return o

# ---------------------------------------------------------------- scanned props (Poly Haven CC0)
_SCANS = {}
def scan(asset, names=None, at=(0, 0, 0), rz=0.0, scale=1.0, tilt=(0.0, 0.0), name=None, fit=None):
    """Linked copies of a scan's objects (all its meshes, or `names`), the whole group's bottom centre put at `at`,
    turned rz about z, tilted (x, y) and scaled (a number or (sx, sy, sz))."""
    if asset not in _SCANS:
        import bpy as _b
        path = os.path.join(FF, 'models', asset, asset + '.blend')
        with _b.data.libraries.load(path, link=False) as (src, dst): dst.objects = list(src.objects)
        objs = [o for o in dst.objects if o and o.type == 'MESH']
        for m in {m for o in objs for m in o.data.materials if m and m.use_nodes}:   # aged: less saturated, a little darker than the clean scan
            nt = m.node_tree; p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if p is None or not p.inputs['Base Color'].links: continue
            src_ = p.inputs['Base Color'].links[0].from_socket; hs = nt.nodes.new('ShaderNodeHueSaturation')
            hs.inputs['Saturation'].default_value = .62; hs.inputs['Value'].default_value = .8
            nt.links.new(src_, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], p.inputs['Base Color'])
        _SCANS[asset] = objs
    objs = [o for o in _SCANS[asset] if names is None or o.name.split('.')[0] in names]
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    off = Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))
    if fit is not None:                                                    # fit=(sx, sy, sz) metres: scale each axis of the bounding box to that size
        dims = hi - lo; scale = tuple(f / max(d, 1e-4) for f, d in zip(fit, dims))
    S = Matrix.Diagonal((*(scale if isinstance(scale, (tuple, list)) else (scale,) * 3), 1))
    M = Matrix.Translation(at) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(tilt[0], 4, 'X') @ Matrix.Rotation(tilt[1], 4, 'Y') @ S @ off
    out = []
    for o in objs:
        c = bpy.data.objects.new(f'{name or asset}.{o.name}', o.data); c.matrix_world = M @ o.matrix_world; out.append(c)
    return out

def cloth_sack(name, at, r, h, seed, mat, frames=24):
    """A sack by cloth simulation: a tied bag of coarse cloth dropped onto the floor, slumping under its own weight
    against a little air pressure, so it creases into real folds."""
    sc = bpy.context.scene; rng = np.random.default_rng(seed)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1, location=(0, 0, 0)); o = bpy.context.active_object; o.name = name
    for v in o.data.vertices:
        x, y, z = v.co; f = (z + 1) / 2; k = 1.0
        if f > .8: k = .26
        if f > .9: k = .5
        k *= 1 + .08 * noise.noise(Vector((x * 2, y * 2, z * 2 + seed)))
        v.co = Vector((x * r * k * rng.uniform(1.0, 1.15), y * r * k, f * h))
    o.location = Vector(at) + Vector((0, 0, .03)); o.rotation_euler.z = rng.uniform(0, 6.3)
    cl = o.modifiers.new('cloth', 'CLOTH'); cs = cl.settings
    cs.quality = 6; cs.mass = .5; cs.tension_stiffness = 6; cs.compression_stiffness = 6; cs.bending_stiffness = .15; cs.shear_stiffness = 4
    cs.use_pressure = True; cs.uniform_pressure_force = rng.uniform(3.0, 4.5)
    bpy.ops.mesh.primitive_plane_add(size=3, location=(at[0], at[1], at[2])); pl = bpy.context.active_object; pl.modifiers.new('col', 'COLLISION')
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); Mw = o.matrix_world.copy()
    bpy.data.objects.remove(o); bpy.data.objects.remove(pl); sc.frame_set(1)
    me.name = name; me.materials.clear(); me.materials.append(mat); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    out = bpy.data.objects.new(name, me); out.matrix_world = Mw
    return out

def fur(o, length=.05, per_m2=9000, hang=0.0, colour=(.35, .25, .17), melanin=.7, seed=0):
    """Real hair on a pelt mesh (particle hair rendered as Cycles curves): clumped, rough, sagging down when hung."""
    me = o.data; area = sum(p.area for p in me.polygons)
    mod = o.modifiers.new('fur', 'PARTICLE_SYSTEM'); ps = o.particle_systems[-1]; st = ps.settings; ps.seed = seed
    st.type = 'HAIR'; st.count = int(area * per_m2 / 10); st.hair_length = length; st.use_advanced_hair = False
    st.child_type = 'INTERPOLATED'
    for k, v in dict(child_percent=6, child_nbr=6, rendered_child_count=10, clump_factor=.35, roughness_1=.012, roughness_2=.02, roughness_endpoint=.01,
                     child_length=.9, child_length_threshold=.3, display_step=3, render_step=4, root_radius=1.0, tip_radius=.1, radius_scale=.0015).items():
        if hasattr(st, k): setattr(st, k, v)
    m = bpy.data.materials.new(f'furhair.{o.name}'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); h = nt.nodes.new('ShaderNodeBsdfHairPrincipled')
    try: h.parametrization = 'MELANIN'
    except Exception: pass
    if 'Melanin' in h.inputs: h.inputs['Melanin'].default_value = melanin; h.inputs['Melanin Redness'].default_value = .45; h.inputs['Random Color'].default_value = .2
    if 'Roughness' in h.inputs: h.inputs['Roughness'].default_value = .45
    nt.links.new(h.outputs[0], out.inputs['Surface'])
    o.data.materials.append(m); st.material = len(o.data.materials)
    return o

# ---------------------------------------------------------------- snow and ice on buildings
def roof_snow(name, o, u, v, U, V, T, rng, lip=.18, droop=.12, res=.12, edge=.35, holes=(), ridge=True, ragged_end=False):
    """A blanket of snow on one roof plane: o = the ridge corner, u along the ridge (length U), v down the slope to the
    eave (length V); T thick, rounded off over the gable edges, running past the eave as a drooping cornice (lip).
    holes = [(s0, s1, t0, t1)]: melted open round a smoke hole (rounded rim, no faces inside)."""
    u, v = Vector(u).normalized(), Vector(v).normalized(); n = u.cross(v)
    if n.z < 0: n = -n
    ph = rng.uniform(0, 100); nu = max(2, int(U / res)); ov = .25 if ridge else 0.0; nv = max(2, int((V + lip + ov) / res))
    vs, fs, uvs, inside = [], [], [], []
    for j in range(nv + 1):
        t = (V + lip + ov) * j / nv - ov
        for i in range(nu + 1):
            s = U * i / nu
            ge = min(s, U - s); g = float(kit.smoothstep(0, edge, ge)) ** .45                    # round over the gable ends
            if ragged_end: g *= float(kit.smoothstep(0, .8, U - s - 1.6 * (.5 + noise.noise(Vector((t * .6, ph, 3.3))))))   # torn off unevenly where the roof fell
            hin = False
            for s0, s1, t0, t1 in holes:
                dh = max(s0 - s, s - s1, t0 - t, t - t1)                                          # < 0 inside the hole
                hin |= dh < 0; g *= float(kit.smoothstep(0, edge * .8, max(dh, 0))) ** .45
            q = Vector((s * .9, t * .9, ph))
            h = (T * (.55 + .55 * min(t / V, 1)) * (1 + .3 * noise.noise(q * .6) + .1 * noise.noise(q * 3)) + .03 * noise.noise(q * 1.6 + Vector((0, 0, 9))) + .018 * noise.noise(Vector((s * 4, t * 1.2, ph + 2)))) * g
            h *= .55 + .45 * float(kit.smoothstep(.0, .7 + .4 * noise.noise(Vector((s * .5, ph, 7.0))), t))      # the wind scours the ridge
            lp = lip * max(.25, .85 + .9 * noise.noise(Vector((s * .9, ph, 1.0))) + .7 * noise.noise(Vector((s * 3.2, ph, 2.0))))   # the cornice lumps out and breaks off
            tt = t
            if t > V:                                                         # the cornice: reaches out, droops, then a broken face drops below the eave
                k = (t - V) / lip
                if k <= .7: kk = k / .7; tt = V + kk * lp; h = h * (1 - .12 * kk) - droop * kk * kk * (lp / lip)
                else:
                    kk = (k - .7) / .3; tt = V + lp * (1 - .3 * kk); top_ = h * .88 - droop * (lp / lip)
                    h = top_ * (1 - kk) - T * (.3 + .25 * noise.noise(Vector((s * 1.8, ph, 4.0)))) * kk
            h += T * .35 * max(0.0, noise.noise(Vector((s * .35, t * .35, ph + 5)))) * g              # wind-packed swells
            h -= .07 * math.sin(math.pi * s / U) * (1 - t / (V + lip)) * g                               # the ridge sags a little in the middle
            if t < 0: h = h * (1 + t / ov)                                    # past the ridge: tuck under the other slope's snow
            vs.append(o + u * s + v * tt + n * h); inside.append(hin)
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i; f = (a, a + 1, a + nu + 2, a + nu + 1)
            if all(inside[x] for x in f): continue
            fs.append(f); uvs.append([(0, 0)] * 4)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in vs], [], fs); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(fs), bool)); me.update(); me.materials.append(snow())
    return bpy.data.objects.new(name, me)

def ice_material():
    """Eave ice: frosted, milky at the root, not a clear glass rod."""
    def make():
        m = bpy.data.materials.new('eaveice'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (.9, .95, 1, 1); p.inputs['Roughness'].default_value = .15
        p.inputs['Transmission Weight'].default_value = .9; p.inputs['IOR'].default_value = 1.31
        p.inputs['Subsurface Weight'].default_value = .1; p.inputs['Subsurface Radius'].default_value = (.05, .06, .08)
        return m
    return trees.mat('eaveice', make)

def icicles(name, p0, p1, rng, every=.12, lmax=.45, gaps=.35):
    """Icicles hanging from an edge p0 -> p1: mostly short, a few long, in clusters with gaps."""
    acc = trees.Acc(); p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length; ph = rng.uniform(0, 100)
    s = 0.0
    while s < L:
        s += every * rng.uniform(.4, 1.6)
        if noise.noise(Vector((s * .8, ph, 0))) < gaps - .5: continue
        ln = lmax * rng.uniform(.08, 1.0) ** 3.2 + .04
        k0 = len(acc.v); vg.icicle(acc, p0.lerp(p1, min(s / L, 1)) + Vector((0, 0, .005)), ln, rng)
        top = p0.lerp(p1, min(s / L, 1)).z
        for i in range(k0, len(acc.v)):                                   # thick at the root
            q = Vector(acc.v[i]); c = p0.lerp(p1, min(s / L, 1)); d = q - Vector((c.x, c.y, q.z)); f = 1 + .45 * max(0, 1 - (top - q.z) / max(ln, .01) * 3)
            acc.v[i] = tuple(Vector((c.x, c.y, q.z)) + d * f)
    return acc.build(name, ice_material()) if acc.v else None

# ---------------------------------------------------------------- the test stage
def stage(sc, flat=30.0, hdri='kloofendal_28d_misty_puresky', sun_az=125.0, sun_el=22.0, sun_energy=2.2, fog=.012):
    """vignettes' context stage (misty sky tinted blue, weak gold sun, valley fog, snow ground with bare patches),
    flat out to `flat` metres so a building's footprint sits level."""
    if os.environ.get('RIG', '1') != '0': fog = max(fog, .006)            # stage 7: air on every stage (the critic: hard horizons, no air)
    gr = kit.stage(sc, hdri=hdri, sun_el=sun_el, sun_az=sun_az)
    sc.cycles.transparent_max_bounces = 48; sc.cycles.sample_clamp_indirect = 3.0
    sun = bpy.data.lights['sun']; sun.energy = sun_energy; sun.color = (1, .9, .8); sun.angle = math.radians(5)
    wn = sc.world.node_tree; bg_ = wn.nodes['Background']; bg_.inputs['Strength'].default_value = .6
    tint = wn.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1.0
    ti = [k for k in tint.inputs if k.type == 'RGBA']; wn.links.new(wn.nodes['Environment Texture'].outputs['Color'], ti[0]); ti[1].default_value = (.62, .76, 1.0, 1)
    wn.links.new([k for k in tint.outputs if k.type == 'RGBA'][0], bg_.inputs['Color'])
    gr.data.materials[0] = vg.ground_material(); vg.fog(density=fog)
    gp, _, _ = kit.mesh_arrays(gr.data); gp[:, 2] *= kit.smoothstep(flat, flat + 16, np.hypot(gp[:, 0], gp[:, 1]))
    gr.data.vertices.foreach_set('co', gp.astype(np.float32).ravel()); gr.data.update()
    sc.cycles.samples = int(os.environ.get('SAMPLES', 32)); sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPTIX' if sys.platform == 'win32' else 'OPENIMAGEDENOISE'
    except TypeError: pass
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    if os.environ.get('RIG', '1') != '0': rig(sc, 180.0 - sun_az, sun_el)   # kit.stage's azimuth runs the other way round from atmos'
    return gr, cam

def rig(sc, az, el):
    """Stage 7's light on a building's stage (atmos): the owner's photo sky with its own sun for the eye, the gold lamp
    at the stage's own angle, the blue sky fill, the grade. None of the zone's air (haze, fog lakes, banks: they sit on
    the zone's map); the stage keeps its local fog. RIG=0 = the old stage light. STAGE_EXPO, the exposure (0)."""
    import atmos
    for k_, v_ in (('SKY', 'kloppenheim_06_puresky'), ('SKY_SUN', '1'), ('SKY_STRENGTH', '.385')): os.environ.setdefault(k_, v_)
    os.environ['SKY_EL'] = str(el)                                        # the photo's sun stands where this stage's lamp is
    atmos.sun(sc, az, el); atmos.sky(sc, os.environ['SKY'], az, float(os.environ['SKY_STRENGTH'])); atmos.move_sun(sc, az, el); atmos.sky_tint(sc)
    bpy.data.objects['sun'].data.color = tuple(float(x) for x in os.environ.get('STAGE_SUN', '1,.93,.8').split(','))   # gold, but lit snow white-gold, not cream (critic)
    atmos.set_fill(tuple(float(x) for x in os.environ.get('STAGE_FILL', '.85,.95,1.1').split(',')))   # research: the blue fill mixed with the gold sun made lit snow pink; ~8000 K, not saturated blue
    atmos.cycles(sc); sc.cycles.diffuse_bounces = 4                        # the interiors live on bounce light
    atmos.HIGHLIGHT_TINT = (1.0, 1.0, .96); atmos.SHADOW_TINT = (.84, .95, 1.1)   # grade() reads them when it builds: the split carries the gold and the blue (sat stays low)
    ng = atmos.grade(sc, lift=(1.005, 1.015, 1.05), sat=1.1)              # a floor under the darks (~15-18 sRGB), cool; the ochre paint not plastic
    wn = sc.world.node_tree                                                # the photo sky as the eye sees it: less saturated (cyan on the stages)
    cm = next((n for n in wn.nodes if n.type == 'MIX' and n.inputs['Factor'].links and n.inputs['Factor'].links[0].from_node.type == 'LIGHT_PATH'), None)
    if cm:
        b_ = [i for i in cm.inputs if i.name == 'B' and i.type == 'RGBA'][0]; src = b_.links[0].from_socket
        hs = wn.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = float(os.environ.get('STAGE_SKYSAT', .7)); hs.inputs['Hue'].default_value = .472; wn.links.new(src, hs.inputs['Color']); wn.links.new(hs.outputs['Color'], b_)   # hue -10 deg: toward teal (+13 went lilac)
    go = next(n for n in ng.nodes if n.type == 'GROUP_OUTPUT'); last = go.inputs[0].links[0].from_socket   # a light unsharp: the 32 spp denoise softened every stone edge
    sh_ = ng.nodes.new('CompositorNodeFilter'); ng.links.new(last, sh_.inputs['Image']); ng.links.new(sh_.outputs[0], go.inputs[0])
    for t_ in ('Box Sharpen', 'Sharpen', 'Sharpen Box', 'Diamond Sharpen'):
        try: atmos.sock(sh_, 'Type').default_value = t_; break
        except Exception: pass
    print('stage sharpen', atmos.sock(sh_, 'Type').default_value, flush=True); atmos.sock(sh_, 'Factor').default_value = float(os.environ.get('STAGE_SHARP', .3))
    fm = bpy.data.materials.get('fog')                                     # the stage's valley fog: thinner and cool (a warm low sun through it milked every frame beige)
    if fm:
        v_ = next(n for n in fm.node_tree.nodes if n.type == 'VOLUME_SCATTER'); v_.inputs['Density'].default_value *= float(os.environ.get('STAGE_FOG', .7))
        v_.inputs['Anisotropy'].default_value = .15; v_.inputs['Color'].default_value = (.72, .82, .96, 1)
    for n in ng.nodes:                                                    # no rays: a sheet has many cameras and beams() aims at one
        if n.label == 'beams': n.mute = True
        if n.label == 'beams_add': [i for i in n.inputs if i.name == 'Factor'][0].default_value = 0.0
    sc.view_settings.view_transform = 'AgX'
    for look in (os.environ.get('LOOK', 'AgX - High Contrast'), 'AgX - Medium High Contrast'):
        try: sc.view_settings.look = look; break
        except TypeError: pass
    sc.view_settings.exposure = float(os.environ.get('STAGE_EXPO', -.5))
    sc['rig'] = 1; print(f'RIG stage: sun {az}/{el}', flush=True)

def trees_around(seed, r0, r1, n, avoid=(), fixed=()):
    """Instanced trees from the approved kit in a ring r0..r1 round the origin, kept out of the `avoid` (x, y, r) circles."""
    rng = np.random.default_rng(seed); pool = vg.tree_pool(); objs = []; placed = []
    for k, (x, y) in enumerate(fixed):
        col, H = pool[k % len(pool)]; e = bpy.data.objects.new(f'bgf.{seed}.{k}', None); e.instance_type = 'COLLECTION'; e.instance_collection = col
        e.location = (x, y, 0); e.rotation_euler.z = rng.uniform(0, 2 * math.pi); objs.append(e); placed.append(Vector((x, y, 0)))
    for k in range(n):
        for _ in range(40):
            a = rng.uniform(0, 2 * math.pi); r = rng.uniform(r0, r1); p = Vector((math.cos(a) * r, math.sin(a) * r, 0))
            if all((p - q).length > 3 for q in placed) and all((p.xy - Vector(c[:2])).length > c[2] for c in avoid): break
        placed.append(p); col, H = pool[int(rng.integers(len(pool)))]
        e = bpy.data.objects.new(f'bg.{seed}.{k}', None); e.instance_type = 'COLLECTION'; e.instance_collection = col
        e.location = p; e.rotation_euler.z = rng.uniform(0, 2 * math.pi); objs.append(e)
    return objs

def shoot(sc, cam, views, out, cols=2, size=(960, 432)):
    """Render views [(name, location, target, lens[, exposure]), ...] into one sheet (or one view large)."""
    ex0 = sc.view_settings.exposure
    def fr(v):
        _, loc, tgt, lens = v[:4]; sc.view_settings.exposure = v[4] if len(v) > 4 else ex0; cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
        cam.data.clip_start = .05
        view_sun(sc, loc, tgt)
    kit.sheet(sc, views, fr, out, cols=cols, size=size)

def view_sun(sc, loc, tgt):
    """Stage 7 (rig on): the sun rakes the view from the side, STAGE_SIDE degrees off its axis (130: three-quarter from behind
    the camera; at 110 the faces towards the camera only grazed and read as shade), STAGE_EL high (12), from the side that lights the face the view is aimed at."""
    if not sc.get('rig'): return
    import atmos; f_ = Vector(tgt) - Vector(loc); h = math.degrees(math.atan2(f_.x, f_.y)); side = float(os.environ.get('STAGE_SIDE', 130)); el = float(os.environ.get('STAGE_EL', 12))
    dg = bpy.context.evaluated_depsgraph_get(); fw = f_.normalized(); rt = fw.cross(Vector((0, 0, 1))).normalized(); up = rt.cross(fw)
    nrm = Vector(); hit = False                                            # the faces across the middle of the frame, weighted by how squarely they face the camera
    for a in (-.3, -.15, 0, .15, .3):
        for b in (-.12, 0, .12):
            h_, _, n_, *_ = sc.ray_cast(dg, Vector(loc), (fw + rt * a + up * b).normalized())
            if h_ and abs(n_.z) < .7: nrm += n_ * max(0.0, -n_.dot(fw)); hit = True   # walls only: the ground's normal says nothing about the side
    if hit: nrm.normalize()
    def to_sun(a): a, e = math.radians(a), math.radians(el); return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    sgn = 1 if not hit or nrm.dot(to_sun(h + side)) >= nrm.dot(to_sun(h - side)) else -1
    os.environ['SKY_EL'] = str(el); atmos.sun(sc, h + sgn * side, el)
    print(f'VIEWSUN heading {h:.0f} sun {h + sgn * side:.0f} hit {hit} normal {tuple(round(x, 2) for x in nrm)}', flush=True)

def link(sc, objs):
    for o in objs:
        if o.name not in sc.collection.objects: sc.collection.objects.link(o)
