# The site's hops (stations.py's paths: eased line + lift arc, view slerped, lens blended) as light.py shots, so a
# hop gets the stations' own light and grade - blended along the hop from one station's look to the next's (light.py
# reads sc['hop_mix'] = {shot: [from, to, t]}). Shots are named H.<from>-<to>.<frame>.
#   blw -b out/s5/stage5_dressed.blend -P ranges.py -P hopshots.py -P light.py -- film H.stones-tower.*
#   env HOPS=stones>tower,tower>stones (default: all of site.json's hops), HOP_STEP=1 (every Nth frame: drafts)
import bpy, os, json, math
from mathutils import Vector, Quaternion
sc = bpy.context.scene
OUT = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out')
site = json.load(open(os.path.join(OUT, 'site', 'site.json'), encoding='utf-8'))
NAME = {'house': 'hut'}                                                 # light.py's station tuning names
ST = {s['id']: (Vector(s['pos']), Quaternion(s['quat']), s['lens']) for s in site['stations']}
def ease(t): return t * t * (3 - 2 * t)
def ease5(t): return t * t * t * (t * (6 * t - 15) + 10)               # slower off and onto a station than ease(): with ease() lifting, a crane - up first, then away
def turn(q1, q2): a_ = math.degrees(q1.rotation_difference(q2).angle); return min(a_, 360.0 - a_)   # q and -q: one view (351 deg read as a whip)
def sstep(a, b, t): x = min(1.0, max(0.0, (t - a) / (b - a))); return x * x * (3 - 2 * x)
PLACE = {'stones': 'site.stones', 'tower': 'site.tower', 'falls': 'site.falls', 'portal': 'site.portal', 'house': 'site.house'}   # stationfill.py's
def target(k):
    """The point a station looks at: on its axis, as deep as its place (the summit: the far view)."""
    p, q, _ = ST[k]; f = q @ Vector((0, 0, -1)); o = sc.objects.get(PLACE.get(k, ''))
    if o is None: return p + f * 300.0
    c = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector()) / 8
    return p + f * max(8.0, (c - p).dot(f))
def aim(p, tg, k):
    """Looking from p at tg, with the station k's own roll and offset (at k's lens: exactly its view)."""
    pk, qk, _ = ST[k]; tk = target(k)
    return (tg - p).to_track_quat('-Z', 'Y') @ ((tk - pk).to_track_quat('-Z', 'Y').inverted() @ qk)
import numpy as np
SOFT = ('fog', 'haze', 'mist', 'cloud', 'spray', 'shaft', 'bank', 'sfill.', 'sky', 'range', 'ridge', 'peak', 'Grid', 'snowpatch')
BOX, NAMES, OBJS = [], [], []                                           # what a hop must not fly through: every solid piece's world box
DG = bpy.context.evaluated_depsgraph_get()
SOLID = lambda o: o.type in ('MESH', 'CURVE') and not o.hide_render and not o.name.startswith(SOFT) and not any(t in o.name for t in SOFT[:7])
BARE = {o.name for o in sc.objects if SOLID(o) and o.type == 'MESH' and any(m.type == 'NODES' for m in o.modifiers) and not len(o.evaluated_get(DG).data.polygons)}
for o in sc.objects:
    if not SOLID(o) or o.name in BARE: continue
    c = np.array([tuple(o.matrix_world @ Vector(v)) for v in o.bound_box]); lo, hi = c.min(0), c.max(0)
    if (hi - lo).max() < 60.0 and hi[2] - lo[2] > 1.2: BOX.append((lo, hi)); NAMES.append(o.name); OBJS.append(o)   # the land, ranges, instance clouds are bigger; grass lower
for d_ in DG.object_instances:                                          # a node-built piece has no faces of its own: its instances, each by its box (the
    if d_.is_instance and d_.parent and d_.parent.original.name in BARE:   # tower's 7302 stones as one 60 x 41 x 46 m box sent portal>house 101 m up)
        c = np.array([tuple(d_.matrix_world @ Vector(v)) for v in d_.object.bound_box]); BOX.append((c.min(0), c.max(0))); NAMES.append(d_.parent.original.name); OBJS.append(None)
BOX = (np.array([b_[0] for b_ in BOX]), np.array([b_[1] for b_ in BOX])) if BOX else None
BIG = {o.name for o in sc.objects if o.type == 'MESH' and max(o.dimensions) > 150.0}   # the land, the ranges: the screen test's floor, not a pass (at 60 the ruin's 7302 stones were one 'big' piece)
def crowd(p, q, lens):
    """A 5 x 4 ray grid through the frame (36 mm sensor, 16:9): the share of rays meeting a solid piece within 20 m, the nearest hit."""
    tx = 18.0 / lens; ty = tx * 9 / 16; near_, close_ = 0, 1e9
    for x in (-.9, -.45, 0.0, .45, .9):
        for y in (-.8, -.27, .27, .8):
            ok, loc, _, _, ob, _ = sc.ray_cast(DG, p, (q @ Vector((x * tx, y * ty, -1.0))).normalized(), distance=20.0)
            if ok and ob and ob.name not in BIG and not ob.name.startswith(SOFT) and not any(t in ob.name for t in SOFT[:7]):
                near_ += 1; close_ = min(close_, (loc - p).length)
    return near_ / 20, close_
M, SMOOTH, CAP = float(os.environ.get('HOP_CLEAR', 7.0)), int(os.environ.get('HOP_SMOOTH', 12)), float(os.environ.get('HOP_CAP', 3.0))
FROZEN = {frozenset(h.split('>')) for h in os.environ.get('HOP_FROZEN', 'summit>stones,stones>tower,tower>falls,tower>summit').split(',') if h}   # the critic's 7s (v9): their v9 path, both ways
GLIDE0, GLIDE, DOWN = float(os.environ.get('HOP_GLIDE0', .12)), float(os.environ.get('HOP_GLIDE', .45)), math.radians(float(os.environ.get('HOP_DOWN', 25)))   # (v8: branches and walls filled the frame at 2.5 m)   # clearance round the lens (1.5: a fir filled a third of portal>summit, branches crossed house>summit)
def need(p, m=M):
    """How far the camera at p must rise to clear the boxes it is in (0 when clear); m: the clearance there."""
    if BOX is None: return 0.0
    lo, hi = BOX; x = np.array(tuple(p)); ks = [k for k in np.flatnonzero(np.all((lo - m <= x) & (x <= hi + m), 1)) if near(k, Vector(p), m)]
    if not ks: return 0.0
    k = max(ks, key=lambda k: hi[k, 2]); WHY[NAMES[k]] = WHY.get(NAMES[k], 0) + 1; WHY_LAST.clear(); WHY_LAST[NAMES[k]] = 1
    return float(hi[k, 2] + m - x[2])
WHY, WHY_LAST = {}, {}
def near(k, p, m):
    """Is the piece's own surface within m of p, or p inside it? Its box alone is no test: the hut's lens sat in a fir's
    box (a crown is a cone, the box's corners air) and portal>house rose 330-499 m to clear it."""
    o = OBJS[k]
    if o is None or o.type != 'MESH': return True                       # an instance or a curve: its box
    oe = o.evaluated_get(DG); mw = oe.matrix_world
    try: ok, co, nr, _ = oe.closest_point_on_mesh(mw.inverted() @ p)
    except RuntimeError: return True                                    # no faces of its own (instances): the box
    if not ok: return True
    c = mw @ co; return (c - p).length < m or (p - c).dot((mw.to_3x3() @ nr).normalized()) < 0
def path(a, b, n):                                                      # stations.py's hop() (eased line + lift arc), the arc raised over what the
    (pa, qa, la), (pb, qb, lb) = ST[a], ST[b]; d = (pa - pb).length     # camera would fly through (falls>portal went through a fir, portal>house
    base = d * .15 if 'summit' in (a, b) else min(25.0, d * .12)        # skimmed the ruin and a roof); by a station the arc rises steeper, a crane
    side = Vector((pa.y - pb.y, pb.x - pa.x, 0)).normalized() * (1 if a < b else -1)   # up (house>summit: the pine by the hut's lens); or it bends
    fz = frozenset((a, b)) in FROZEN; m_ = 5.0 if fz else M; g0_, gl_ = (0.0, .6) if fz else (GLIDE0, GLIDE)   # the frozen ones: v9's numbers
    best = None                                                         # round, sideways (portal>house went 110 m over the tower: sky, then the hut
    def flat(v): v = Vector((v.x, v.y, 0)); return v.normalized() if v.length > 1e-6 else v
    fa, fb = flat(ST[a][1] @ Vector((0, 0, -1))), flat(ST[b][1] @ Vector((0, 0, -1)))
    da, db = min(40.0, (target(a) - pa).length), min(40.0, (target(b) - pb).length)
    def course(w, hz, k):                                               # k: off along a's view, onto b backing out along b's - through the frames' own
        if k is None: return lambda t: pa.lerp(pb, hz(t)) + side * (w * math.sin(math.pi * hz(t)))   # open air (the hut sits low among firs: from the
        p1, p2 = pa + fa * (k * da), pb + fb * (k * db)                 # side every arc had to clear them, 130-530 m up)
        return lambda t: (lambda u: pa * (1 - u) ** 3 + p1 * (3 * (1 - u) ** 2 * u) + p2 * (3 * (1 - u) * u * u) + pb * u ** 3)(hz(t))
    opts = [(w, e, hz, None, 0.0) for w in (0.0, 30.0, -30.0, 60.0, -60.0, 90.0, -90.0) for e, hz in ((1.0, ease5), (.7, ease5), (1.0, ease), (.7, ease))]
    opts[4:4] = [(0.0, e, hz, k, g) for k in ((.5, 1.0) if fz else (-1.0, -.5)) for e, hz, g in ((1.0, ease5, 0.0), (.7, ease5, 0.0), (1.0, ease, 0.0), (1.0, ease, .12), (.7, ease, .12))]
    # k < 0: back out of a's frame and push in to b's from behind its lens, level at the ends (v9: portal>house came down over the roof
    # and popped to the hut's front); k > 0 flew into a's subject and past the point the view holds: a 105 deg flip (falls>portal v10 dry)
    for o_, (w, e, hz, k, g) in enumerate(opts):                        # the cheapest clear one wins: height + .7 x the bend
        if True:                                                        # (the same side both ways: a < b sets the sign; e .35 rose 9 m in a frame: a cut);
            arc = lambda t, e=e, g=g: math.sin(math.pi * ease(min(1.0, max(0.0, (t - g) / (1 - 2 * g))))) ** e   # g: the first and last 12 % level - a dolly along the
                                                                        # lens's own axis (the hut's lens sits under a fir's crown: no crane reaches it)
                                                                        # ease5 a crane, ease out sideways first (straight up by the hut went 499 m)
            cr = course(w, hz, k); pt = lambda t, L, arc=arc, cr=cr: cr(t) + Vector((0, 0, L * arc(t)))
            lift, hit = base, None
            for _ in range(8):
                worst, hit = 0.0, None
                for j in range(1, n * 4):                               # every quarter frame
                    t = j / (n * 4); s_ = arc(t); p_ = pt(t, lift); h = need(p_, min(m_, .5 + min((p_ - pa).length, (p_ - pb).length) / 6))   # by a lens the clearance it has there
                    if h <= 0: continue
                    if s_ < .05: hit = hit or t; continue               # at a station's own lens: no arc helps
                    if h / s_ > worst: wt_ = (round(t, 3), round(h, 1), round(s_, 3), next(iter(WHY_LAST)))
                    worst = max(worst, h / s_)
                if worst <= 0: break
                if os.environ.get('HOP_DEBUG') == '2': print('HOPDBG2', a, b, w, k, g, e, hz.__name__, round(lift, 1), wt_, flush=True)
                lift += worst
            cost = lift + .7 * abs(w) - (.25 * base if k is not None and k < 0 else 0.0)   # a push-in arrival: worth a little height
            if os.environ.get('HOP_DEBUG'): print(f'HOPDBG {a}>{b} w {w:+.0f} k {k} e {e} {hz.__name__}: lift {lift:.1f} {"clear" if worst <= 0 else "NOT"}', sorted(WHY.items(), key=lambda kv: -kv[1])[:3], flush=True); WHY.clear()
            if best is None or (worst <= 0, -cost) > (best[0] <= 0, -best[1]): best = (worst, cost, lift, e, w, hit, hz, k, g)
        if best[0] <= 0 and best[1] <= base * 1.2 and o_ >= 3 + 10: break     # clear and near the plain arc (the out-and-back ones tried too): enough
    worst, _, lift, e, w, hit, hz, k, g = best
    arc = lambda t: math.sin(math.pi * ease(min(1.0, max(0.0, (t - g) / (1 - 2 * g))))) ** e
    cr = course(w, hz, k); pt = lambda t, L: cr(t) + Vector((0, 0, L * arc(t)))
    if hit: print(f'HOPSHOTS {a}>{b}: at a station the lens passes through something (t={hit:.2f})', flush=True)
    print(f'HOPSHOTS {a}>{b}: lift {lift:.1f} m, arc power {e}, {"crane" if hz is ease5 else "sideways"}, ' + (f'out-and-back {k}' + (f', level {g}' if g else '') if k else f'bend {w:+.0f} m'), 'CLEAR' if worst <= 0 else 'NOT CLEAR', sorted(WHY.items(), key=lambda kv: -kv[1])[:6], flush=True); WHY.clear()
    def make(lift):                                                     # the path at this lift: positions and views
        ta, tb = target(a), target(b)
        far = lambda k, t_: ST[k][0] + (t_ - ST[k][0]).normalized() * max(40.0, (t_ - ST[k][0]).length)
        if not fz: ta, tb = far(a, ta), far(b, tb)                          # on the lens's own axis, 40 m out at least (the falls' subject 10 m off: a
                                                                            # 1.5 m rise in frame 1 tipped the view 13 deg, falls>portal v9/v10)
        def view(t):                                                        # the eye on one point gliding from a's subject to b's (v7: a slerp of the two
            p = pt(t, lift); s_ = sstep(g0_, gl_, t); g = ta.lerp(tb, s_)   # views with look-at blends whipped 30-60 deg in a frame and stared at
            if not fz:                                                      # the bearing turns, not the point slides: the line falls>portal passes
                da_, db_ = ta - p, tb - p                                   # by the camera, and the point slid past it - a 104 deg flip in a frame
                ya_, yb_ = math.atan2(da_.y, da_.x), math.atan2(db_.y, db_.x); yw_ = ya_ + (math.remainder(yb_ - ya_, 2 * math.pi)) * s_
                pa_, pb_ = math.atan2(da_.z, math.hypot(da_.x, da_.y)), math.atan2(db_.z, math.hypot(db_.x, db_.y)); pi_ = pa_ + (pb_ - pa_) * s_
                g = p + Vector((math.cos(pi_) * math.cos(yw_), math.cos(pi_) * math.sin(yw_), math.sin(pi_))) * max(25.0, da_.length + (db_.length - da_.length) * s_)
            if (g - p).length < 25.0: g = p + (g - p).normalized() * 25.0 if (g - p).length > 1e-3 else tb   # blank slopes); onto b's subject by
            d_ = g - p; hz_ = math.hypot(d_.x, d_.y); pit = math.atan2(d_.z, max(hz_, 1e-3)); w_ = sstep(0.0, .15, t) * (1 - sstep(.85, 1.0, t)) if fz else sstep(0.0, .05, t) * (1 - sstep(.95, 1.0, t))   # GLIDE (v8: at .95 the
            if pit < -DOWN and hz_ > 1e-3: g = p + Vector((d_.x, d_.y, math.tan(pit + (-DOWN - pit) * w_) * hz_))   # portal came in at 12/14); mid-hop never more than DOWN under the horizon (v8: blank snow)
            return aim(p, g, a).slerp(aim(p, g, b), ease(t))                # each end's own roll: exactly its view at its lens
        P_ = [pt(i / n, lift) for i in range(n + 1)]; Q_ = [view(i / n) for i in range(n + 1)]
        if not fz:                                                          # both lenses face one way with b behind a (falls>portal): turning to b's subject
            H_ = [qa.slerp(qb if qa.dot(qb) >= 0 else -qb, ease(i / n)) for i in range(n + 1)]   # and back to b's own view is a full circle (13.8 deg
            tq = lambda L: sum(turn(L[i], L[i + 1]) for i in range(n))      # a frame) - there the heading blends instead: the camera flies backwards
            if tq(Q_) > 180.0 and tq(H_) < .6 * tq(Q_): print(f'HOPSHOTS {a}>{b}: heading blend ({tq(H_):.0f} deg against {tq(Q_):.0f} looking at the subjects)', flush=True); Q_ = H_
        if not fz:                                                          # one sign along the hop: q and -q are one view, but a slerp between the two
            for i in range(1, n + 1):                                       # goes the long way round (falls>portal: a 1.1 deg raw step smoothed into 13.6)
                if Q_[i].dot(Q_[i - 1]) < 0: Q_[i] = -Q_[i]
        sl = (lambda q1, q2, f: q1.slerp(q2 if q1.dot(q2) >= 0 else -q2, f)) if not fz else (lambda q1, q2, f: q1.slerp(q2, f))   # the frozen: v9's own
        R_ = list(Q_)
        if os.environ.get('HOP_DEBUG') == '3': print('HOPDBG3', a, b, 'raw', [round(turn(Q_[i], Q_[i + 1]), 1) for i in range(min(n, 8))], flush=True)
        for _ in range(SMOOTH):                                             # no more turn in a frame than the frames round it (the ends pinned: the stills)
            Q_ = [Q_[0]] + [sl(Q_[i], sl(Q_[i - 1], Q_[i + 1], .5), .5) for i in range(1, n)] + [Q_[n]]
        if os.environ.get('HOP_DEBUG') == '3': print('HOPDBG3', a, b, 'smooth', [round(turn(Q_[i], Q_[i + 1]), 1) for i in range(min(n, 8))], flush=True)
        if not fz: Q_ = [sl(R_[i], Q_[i], sstep(0.0, .25, i / n) * (1 - sstep(.75, 1.0, i / n))) for i in range(n + 1)]   # back to the raw view at the ends: smoothing
                                                                            # against pinned stills piled the turn on frame 0 (falls>portal 13 deg, v9)
        if os.environ.get('HOP_DEBUG') == '3': print('HOPDBG3', a, b, 'blend', [round(turn(Q_[i], Q_[i + 1]), 1) for i in range(min(n, 8))], flush=True)
        for _ in range(400):                                                # then where it still turns over CAP deg a frame (by a lens the gliding point
            rot = [turn(Q_[i], Q_[i + 1]) for i in range(n)]   # passes under the camera: 6-10 deg, v7 dry run), there only
            hot = sorted({j for i, r_ in enumerate(rot) if r_ > CAP for j in (i - 1, i, i + 1, i + 2) if 0 < j < n})
            if not hot: break
            for i in hot: Q_[i] = sl(Q_[i], sl(Q_[i - 1], Q_[i + 1], .5), .5)
        if os.environ.get('HOP_DEBUG') == '3': print('HOPDBG3', a, b, 'cap', [round(turn(Q_[i], Q_[i + 1]), 1) for i in range(min(n, 8))], flush=True)
        return P_, Q_, R_
    best_ = None                                                        # the clearance on screen, not round the lens alone (v10: the ruin filled
    for try_ in range(4):                                               # the left of portal>house and portal>summit, firs brushed house>summit):
        P_, Q_, R_ = make(lift)                                         # a ray grid through the mid-hop frames; up 8 m at a time, 24 at most, and
        if fz: break                                                    # only while it helps (v11 dry: by a lens no height helps - portal>house 179 m)
        bad = [(i, c_, f_) for i in range(n + 1) if .2 < i / n < .8 for f_, c_ in [crowd(P_[i], Q_[i], la + (lb - la) * ease(i / n))] if c_ < 6.0 or f_ > .2]
        if best_ is None or len(bad) < best_[0]: best_ = (len(bad), lift, P_, Q_, R_)
        if not bad: break
        i, c_, f_ = min(bad, key=lambda x: x[1]); print(f'HOPSHOTS {a}>{b}: lift {lift:.1f} m - {len(bad)} crowded frames (frame {i}: {f_:.0%} of the grid under 20 m, nearest {c_:.1f} m)', flush=True)
        lift += 8.0
    if not fz: _, lift, P_, Q_, R_ = best_
    rot = [turn(Q_[i], Q_[i + 1]) for i in range(n)]; dz = [abs(P_[i + 1].z - P_[i].z) for i in range(n)]
    print(f'HOPSHOTS {a}>{b}: {n + 1} frames, turn max {max(rot):.1f} deg/frame (frame {rot.index(max(rot))}), climb max {max(dz):.1f} m/frame (frame {dz.index(max(dz))}), raw first/last {turn(R_[0], R_[1]):.1f}/{turn(R_[n - 1], R_[n]):.1f}', flush=True)
    return [(P_[i], Q_[i], la + (lb - la) * ease(i / n), i / n, lift * arc(i / n)) for i in range(n + 1)]
VISTA, TWIN = ('summit', 'house'), 6                                    # light.py's vistas (the far rings, the long clip); frames m-6..m+6 dissolve (hopblend.py's TWIN)
want = [h for h in os.environ.get('HOPS', '').split(',') if h] or list(site['hops'])
step = int(os.environ.get('HOP_STEP', 1))
shots = sc['shots'].to_dict() if 'shots' in sc else {}; lens = sc['shot_lens'].to_dict() if 'shot_lens' in sc else {}
mix = json.loads(sc['hop_mix']) if 'hop_mix' in sc else {}
CAMS = {'lane': [], 'cams': []}
for h in want:
    a, b = h.split('>'); n = site['hops'][h] - 1; fr = path(a, b, n)
    for k in [k for k in shots if k.startswith(f'H.{a}-{b}.')]: shots.pop(k); lens.pop(k, None); mix.pop(k, None)   # the dressed blend keeps the dress run's every frame: HOP_STEP's are these
    for i, (p, q, l, t, up) in enumerate(fr):
        if i % step and i != n: continue
        k = f'H.{a}-{b}.{i:03d}'; shots[k] = (list(p), list(q)); lens[k] = l; mix[k] = [NAME.get(a, a), NAME.get(b, b), ease(t), up]
        if (NAME.get(a, a) in VISTA) != (NAME.get(b, b) in VISTA) and abs(i - math.ceil(n / 2)) <= max(TWIN, (n + 1) // 4):   # the far rings switch here: a twin from the
            shots[k + '~'] = shots[k]; lens[k + '~'] = l; mix[k + '~'] = mix[k]                         # other end's side, dissolved in by hopblend.py
    if os.environ.get('HOP_CAMS_OUT'):                                   # for stationfill: the hops' lanes and three cameras each to dress for
        CAMS['lane'] += [list(p) for p, *_ in fr]                      # (from a hop's height the land by the falls was a bare white wedge)
        CAMS['cams'] += [{'id': f'H.{a}-{b}.{i:03d}', 'pos': list(fr[i][0]), 'quat': list(fr[i][1]), 'lens': fr[i][2]} for i in sorted({round(n * .3), n // 2, round(n * .7)})]
if os.environ.get('HOP_CAMS_OUT'): json.dump(CAMS, open(os.environ['HOP_CAMS_OUT'], 'w')); print('HOPSHOTS cams', len(CAMS['cams']), 'lane', len(CAMS['lane']), flush=True)
sc['shots'] = shots; sc['shot_lens'] = lens; sc['hop_mix'] = json.dumps(mix)   # JSON: an ID property list takes no strings
print('HOPSHOTS', {h: site['hops'][h] for h in want}, 'frames, every', step, flush=True)
