# The bridge aged (the owner, stones v12: "the rune stones are old, the bridge looks just built and just broken"):
# its materials get centuries on them - dark rain streaks running down the faces, grime packed in the joints and on
# the lower courses, moss and lichen on the tops and ledges, worn pale edges, a duller, warmer cast; the timbers turn
# silver-grey and split, the ochre paint fades and flakes. Shader-only, applied to the saved scene's bridge in place.
#   blw -b out/s5/stage5_fill.blend -P ranges.py [-P stationfill.py] -P agebridge.py -P siteshots.py -P light.py -- film stones
#   env AGE (0..1.5, default 1): how old
import bpy, bmesh, os, math
import numpy as np
from mathutils import Matrix, Vector

AGE = float(os.environ.get('AGE', 1.0))
sc = bpy.context.scene

def under(o, root):
    while o is not None:
        if o.name == root: return True
        o = o.parent
    return False

def age_material(m, kind):
    """Insert the weathering between whatever drives Base Color and the BSDF."""
    if m.get('aged') or not m.node_tree: return False
    nt = m.node_tree; L = nt.links.new
    p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if p is None: return False
    def nd(t, **kw):
        n = nt.nodes.new(t)
        for k, v in kw.items():
            if k in n.inputs: n.inputs[k].default_value = v
            else: setattr(n, k, v)
        return n
    bc = p.inputs['Base Color']
    if bc.links: src = bc.links[0].from_socket
    else: rgb = nd('ShaderNodeRGB'); rgb.outputs[0].default_value = bc.default_value; src = rgb.outputs[0]
    def mix(a, b, fac, blend='MIX'):
        x = nd('ShaderNodeMix', data_type='RGBA', blend_type=blend); s = [k for k in x.inputs if k.type == 'RGBA']
        if isinstance(fac, float): x.inputs['Factor'].default_value = fac
        else: L(fac, x.inputs['Factor'])
        L(a, s[0]) if not isinstance(a, tuple) else setattr(s[0], 'default_value', a)
        L(b, s[1]) if not isinstance(b, tuple) else setattr(s[1], 'default_value', b)
        return [k for k in x.outputs if k.type == 'RGBA'][0]
    def ramp(fac, lo, hi, to=1.0):
        r = nd('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs['From Min'].default_value = lo; r.inputs['From Max'].default_value = hi
        r.inputs['To Max'].default_value = to * AGE; L(fac, r.inputs['Value']); return r.outputs['Result']
    def mul(a, b):
        x = nd('ShaderNodeMath', operation='MULTIPLY'); L(a, x.inputs[0]); L(b, x.inputs[1]) if not isinstance(b, float) else setattr(x.inputs[1], 'default_value', b); return x.outputs[0]
    g = nd('ShaderNodeNewGeometry'); sep = nd('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'], sep.inputs['Vector'])
    pos = nd('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], pos.inputs['Vector'])
    c = src
    # 1. rain streaks: noise stretched 10x along z, only on the vertical faces
    st = nd('ShaderNodeMapping'); st.inputs['Scale'].default_value = (3.0, 3.0, .3); L(g.outputs['Position'], st.inputs['Vector'])
    sn = nd('ShaderNodeTexNoise', Scale=2.2, Detail=6.0, Roughness=.6); L(st.outputs['Vector'], sn.inputs['Vector'])
    vert = nd('ShaderNodeMath', operation='ABSOLUTE'); L(sep.outputs['Z'], vert.inputs[0])
    side = nd('ShaderNodeMapRange'); side.inputs['From Min'].default_value = .6; side.inputs['From Max'].default_value = .2; L(vert.outputs[0], side.inputs['Value'])
    streak = mul(ramp(sn.outputs['Fac'], .48, .66, .55), side.outputs['Result'])
    c = mix(c, (.035, .033, .03, 1), streak)
    # 2. grime in the joints and hollows (Cycles pointiness: concave < .5), and on the lower courses
    cav = ramp(g.outputs['Pointiness'], .52, .44, .6) if kind != 'timber' else None
    if cav: c = mix(c, (.05, .045, .038, 1), cav)
    low = nd('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); low.inputs['From Min'].default_value = 9.0; low.inputs['From Max'].default_value = 2.0
    low.inputs['To Max'].default_value = .35 * AGE; L(pos.outputs['Z'], low.inputs['Value'])
    wn = nd('ShaderNodeTexNoise', Scale=1.3, Detail=4.0); L(g.outputs['Position'], wn.inputs['Vector'])
    c = mix(c, (.06, .055, .045, 1), mul(low.outputs['Result'], wn.outputs['Fac']))
    # 3. moss and lichen on tops and ledges, in patches
    if kind in ('stone', 'paint'):
        up = ramp(sep.outputs['Z'], .35, .8, 1.0)
        mn = nd('ShaderNodeTexNoise', Scale=3.5, Detail=8.0, Roughness=.7); L(g.outputs['Position'], mn.inputs['Vector'])
        patch = ramp(mn.outputs['Fac'], .5, .62, .85)
        moss = mul(up, patch)
        mc = nd('ShaderNodeTexNoise', Scale=11.0, Detail=3.0); L(g.outputs['Position'], mc.inputs['Vector'])
        mcol = mix((.075, .085, .03, 1), (.16, .15, .06, 1), mc.outputs['Fac'])   # olive to rust-gold, never neon
        c = mix(c, mcol, moss)
        lic = ramp(nd('ShaderNodeTexVoronoi', Scale=6.0).outputs['Distance'], .25, .1, .35)
        c = mix(c, (.42, .44, .36, 1), mul(lic, side.outputs['Result']))           # pale lichen rosettes on the faces
    # 4. worn edges: convex rims a touch paler (stone) / silver (timber)
    edge = ramp(g.outputs['Pointiness'], .53, .6, .5)
    c = mix(c, (.36, .35, .33, 1) if kind != 'timber' else (.42, .41, .39, 1), edge)
    # 5. the whole thing duller and older: timbers silver-grey, paint faded, stone a shade darker and warmer
    hs = nd('ShaderNodeHueSaturation'); L(c, hs.inputs['Color'])
    hs.inputs['Saturation'].default_value = {'timber': .25, 'paint': .45}.get(kind, .75)
    hs.inputs['Value'].default_value = {'timber': .9, 'paint': .8}.get(kind, .88)
    c = mix(hs.outputs['Color'], (.98, .95, .88, 1), .5, 'MULTIPLY') if kind == 'stone' else hs.outputs['Color']
    L(c, bc)
    # 6. a little relief from the streaks and the moss
    bu = nd('ShaderNodeBump', Strength=.25 * AGE, Distance=.02); L(sn.outputs['Fac'], bu.inputs['Height'])
    if p.inputs['Normal'].links: L(p.inputs['Normal'].links[0].from_socket, bu.inputs['Normal'])
    L(bu.outputs['Normal'], p.inputs['Normal'])
    r = p.inputs['Roughness']
    if not r.links: r.default_value = min(1.0, r.default_value + .1)
    m['aged'] = 1
    return True

OWN = ('bridge', 'granite', 'ochre', 'blockstone', 'endgrain')                 # the bridge's own materials only (not the plants and rocks dressed round it)
KIND = lambda n: None if not n.startswith(OWN) or any(t_ in n for t_ in ('snow', 'drift', 'ice', 'water', 'river', 'mist')) else 'timber' if ('timber' in n or 'wood' in n or 'endgrain' in n) else 'paint' if 'ochre' in n else None if ('iron' in n or 'fire' in n or 'ember' in n or 'glow' in n) else 'stone'
done, seen = [], set()
for o in sc.objects:
    if not under(o, 'site.bridge') or o.type != 'MESH': continue
    for s in o.material_slots:
        m = s.material
        if not m or m.name in seen: continue
        seen.add(m.name); k = KIND(m.name.lower())
        if k and age_material(m, k): done.append(f'{m.name}:{k}')
print('AGEBRIDGE', len(done), 'materials aged:', ', '.join(done), flush=True)

def settle_blocks(o, seed, tilt=1.2, top_tilt=2.8, drop=.03, missing=.06):
    """Centuries of frost heave: every block of the masonry turned a little about its centre and sunk a little, the top
    course more, and a few of its blocks gone (the v12 bridge read as built yesterday: dead-straight joints)."""
    rng = np.random.default_rng(seed); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    seen, isl = set(), []
    for v in bm.verts:
        if v.index in seen: continue
        st_, grp = [v], []
        seen.add(v.index)
        while st_:
            u = st_.pop(); grp.append(u)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in seen: seen.add(w.index); st_.append(w)
        isl.append(grp)
    ztop = max(v.co.z for v in bm.verts); gone = []; n = 0
    for grp in isl:
        if len(grp) > 400: continue                                    # a merged chunk, not a block
        c = sum((v.co for v in grp), Vector()) / len(grp); top = c.z > ztop - .9
        if top and rng.uniform() < missing * AGE: gone += grp; continue
        a_ = math.radians((top_tilt if top else tilt) * AGE)
        R = (Matrix.Rotation(rng.uniform(-a_, a_), 3, 'X') @ Matrix.Rotation(rng.uniform(-a_, a_), 3, 'Y') @ Matrix.Rotation(rng.uniform(-a_ * .6, a_ * .6), 3, 'Z'))
        dz = -rng.uniform(0, drop * AGE * (2.0 if top else 1.0))
        for v in grp: v.co = R @ (v.co - c) + c + Vector((0, 0, dz))
        n += 1
    if gone: bmesh.ops.delete(bm, geom=list({v for v in gone}), context='VERTS')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return n, len(isl)
for nm, sd in (('bridge1.stone', 1), ('bridge1.lintel', 2), ('bridge1.proxy', 1)):
    o = bpy.data.objects.get(nm)
    if o is not None and o.type == 'MESH': print('AGEBRIDGE settled', nm, *settle_blocks(o, sd, **({'missing': 0} if nm != 'bridge1.stone' else {})), flush=True)

if os.environ.get('SFILL_SAVE') and os.environ.get('SAVE_ST'):            # stationfill saved before the bridge aged: save again with it
    f_ = os.path.join(os.environ.get('FF_ROOT', os.path.expanduser('~/ff')), 'out', 's5', os.environ['SFILL_SAVE'] + '.blend')
    bpy.ops.wm.save_as_mainfile(filepath=f_, copy=True); print('AGEBRIDGE saved', f_, flush=True)   # SAVE_AGED
