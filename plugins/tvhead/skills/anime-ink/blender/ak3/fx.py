"""Anime battle VFX for Blender 5.2 (bpy): every effect is procedural geometry + emission/toon shaders and is
animated over a shot with `start`/`end` frames (24 fps). Elemental sword trails ("breathing styles"):
water_trail, fire_trail, thunder_trail, wind_trail, flower_trail, ice_trail, void_trail (or trail(style, ...)).
Standalone: lightning, wind_spiral, petal_storm, ice_shards, tendrils, slash, impact, shockwave, cracks, debris,
sparks, embers, smoke, dust, rain, speed_lines, aura, afterimage, flash_light, glow (compositor bloom).
Paths are lists of points (smoothed by Catmull-Rom); sword_rails(obj, f0, f1) samples a moving blade instead."""
import bpy, math, random
from mathutils import Vector, Matrix
from . import core as C

TWOS = 2  # noise/flicker updates every N frames (2 = anime "on twos")

STYLES = {
    'water':   dict(pal=('#123a9a', '#2a78e8', '#7fd0ff', '#f2fbff'), light='#6ab8ff'),
    'fire':    dict(pal=('#fff4c0', '#ffc43a', '#ff6a14', '#d8280a', '#4a0806'), light='#ff7a2a'),
    'thunder': dict(pal=('#ffffff', '#ffe23a', '#ffb000'), light='#ffd84a'),
    'wind':    dict(pal=('#f4fff8', '#9af0c8', '#3ab890'), light='#a0ffd8'),
    'flower':  dict(pal=('#ffe0ee', '#ff9ac8', '#e0508e'), light='#ff9ad0'),
    'ice':     dict(pal=('#ffffff', '#bff0ff', '#5ab0f0', '#1a4aa0'), light='#9adfff'),
    'void':    dict(pal=('#030106', '#2a0a4a', '#9a3aff', '#e0b0ff'), light='#8a3aff'),
}

# ---------------------------------------------------------------- animation helpers
def key(owner, path, pts, interp='BEZIER'):
    """keyframe owner.path at [(frame, value), ...] with the given interpolation (BEZIER/LINEAR/CONSTANT)."""
    pr = bpy.context.preferences.edit; old = pr.keyframe_new_interpolation_type
    pr.keyframe_new_interpolation_type = interp
    try:
        for f, v in pts:
            setattr(owner, path, v); owner.keyframe_insert(path, frame=f)
    finally:
        pr.keyframe_new_interpolation_type = old

def show(o, start, end):
    """object visible only in [start, end]."""
    pts = [(start - 1, True), (start, False), (end + 1, True)] if start > 0 else [(start, False), (end + 1, True)]
    for p in ('hide_render', 'hide_viewport'):
        key(o, p, pts, 'CONSTANT')

def fade(o, pts):
    """object-colour alpha keys (used by fx shaders through Object Info > Alpha)."""
    o.color = (1, 1, 1, 1)
    pr = bpy.context.preferences.edit; old = pr.keyframe_new_interpolation_type
    pr.keyframe_new_interpolation_type = 'LINEAR'
    for f, a in pts:
        o.color[3] = a; o.keyframe_insert('color', index=3, frame=f)
    pr.keyframe_new_interpolation_type = old

def face_camera(o, cam=None):
    cam = cam or bpy.context.scene.camera
    if cam is None: return
    c = o.constraints.new('TRACK_TO'); c.target = cam; c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'

def _fx_obj(o):
    o.visible_shadow = False
    try:
        o.visible_volume_scatter = False
    except Exception: pass
    return o

# ---------------------------------------------------------------- shader builder
class Sh:
    """small node-graph builder for fx materials. mode 'add' = additive glow, 'mix' = alpha-blended flat colour."""
    def __init__(s, name, blend=True):
        m = bpy.data.materials.new(name)
        try: m.use_nodes = True
        except Exception: pass
        s.m = m; s.nt = m.node_tree; s.N = s.nt.nodes; s.L = s.nt.links
        for n in list(s.N):
            if n.type != 'OUTPUT_MATERIAL': s.N.remove(n)
        s.out = next(n for n in s.N if n.type == 'OUTPUT_MATERIAL')
        if blend:
            try: m.surface_render_method = 'BLENDED'
            except Exception: m.blend_method = 'BLEND'
        m.use_backface_culling = False
        try: m.use_transparent_shadow = True
        except Exception: pass

    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L.new(v, sock)
        elif isinstance(v, str): sock.default_value = C.hexc(v)
        elif v is not None: sock.default_value = v

    def node(s, t, *ins, **props):
        n = s.N.new(t)
        for k, v in props.items(): setattr(n, k, v)
        for i, v in enumerate(ins):
            if v is not None: s.set(n.inputs[i], v)
        return n

    def math(s, op, a, b=0., clamp=False):
        return s.node('ShaderNodeMath', a, b, operation=op, use_clamp=clamp).outputs[0]
    def add(s, a, b): return s.math('ADD', a, b)
    def sub(s, a, b): return s.math('SUBTRACT', a, b)
    def mul(s, a, b): return s.math('MULTIPLY', a, b)
    def lt(s, a, b): return s.math('LESS_THAN', a, b)
    def gt(s, a, b): return s.math('GREATER_THAN', a, b)
    def frac(s, a): return s.math('FRACT', a)
    def sin(s, a): return s.math('SINE', a)

    def val(s, v=0.):
        n = s.node('ShaderNodeValue'); n.outputs[0].default_value = v; return n.outputs[0]

    def smooth(s, x, a, b):
        return s.node('ShaderNodeMapRange', x, a, b, 0., 1., interpolation_type='SMOOTHSTEP', clamp=True).outputs[0]

    def uv(s):
        tc = s.node('ShaderNodeTexCoord'); sp = s.node('ShaderNodeSeparateXYZ', tc.outputs['UV'])
        return sp.outputs[0], sp.outputs[1]

    def vec(s, x, y, z=0.): return s.node('ShaderNodeCombineXYZ', x, y, z).outputs[0]

    def noise(s, v, w, scale=4., detail=2., rough=.5):
        n = s.node('ShaderNodeTexNoise', noise_dimensions='4D')
        s.set(n.inputs['Vector'], v); s.set(n.inputs['W'], w)
        n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        return n.outputs['Fac']

    def ramp(s, x, stops, interp='CONSTANT'):
        n = s.node('ShaderNodeValToRGB'); cr = n.color_ramp; cr.interpolation = interp; el = cr.elements
        def col(c): return C.hexc(c) if isinstance(c, str) else c
        el[0].position, el[0].color = stops[0][0], col(stops[0][1])
        el[1].position, el[1].color = stops[-1][0], col(stops[-1][1])
        for p, c in stops[1:-1]: el.new(p).color = col(c)
        s.set(n.inputs[0], x); return n.outputs[0]

    def mixc(s, f, a, b):
        return s.node('ShaderNodeMix', f, None, None, None, None, None, a, b, data_type='RGBA').outputs[2]

    def objalpha(s): return s.node('ShaderNodeObjectInfo').outputs['Alpha']
    def objrand(s): return s.node('ShaderNodeObjectInfo').outputs['Random']

    def time(s, start, end, speed=1., step=TWOS):
        """stepped clock (Value node) running from 0 at start, +speed per second."""
        v = s.val(0.); fps = bpy.context.scene.render.fps
        pts = [(f, (f - start) / fps * speed) for f in range(int(start), int(end) + step + 1, max(1, step))]
        key(v.node.outputs[0], 'default_value', pts, 'CONSTANT' if step > 1 else 'LINEAR')
        return v

    def keyed(s, pts, interp='BEZIER'):
        v = s.val(pts[0][1]); key(v.node.outputs[0], 'default_value', pts, interp); return v

    def reveal(s, u, start, end, grow=.35, lag=.45, soft=.06, sync=False, jitter=None):
        """head/tail mask along u (0 tail .. 1 head) animated over [start, end]."""
        d = max(1, end - start)
        hf = start + max(1, grow * d)
        head = s.keyed([(start, -soft), (hf, 1. + soft)], 'LINEAR' if sync else 'BEZIER')
        tail = s.keyed([(start + lag * d, -soft), (end, 1. + soft)], 'BEZIER')
        if jitter is not None: u = s.add(u, jitter)
        a = s.smooth(u, tail, s.add(tail, soft))
        b = s.math('SUBTRACT', 1., s.smooth(u, s.sub(head, soft), head))
        return s.mul(a, b)

    def finish(s, col, mask, strength=1., mode='add'):
        em = s.node('ShaderNodeEmission', col)
        tr = s.node('ShaderNodeBsdfTransparent')
        if mode == 'add':
            s.set(em.inputs[1], s.mul(mask, strength))
            sh = s.node('ShaderNodeAddShader', tr.outputs[0], em.outputs[0])
        else:
            s.set(em.inputs[1], strength)
            sh = s.node('ShaderNodeMixShader', mask, tr.outputs[0], em.outputs[0])
        s.L.new(sh.outputs[0], s.out.inputs[0])
        return s.m

def flat(name, col, strength=1., alpha=True, mode='mix'):
    """flat emissive material, faded per object by object-colour alpha."""
    s = Sh(name, blend=alpha)
    return s.finish(col, s.objalpha() if alpha else 1., strength, mode)

# ---------------------------------------------------------------- geometry helpers
def V(p): return Vector(p) if not isinstance(p, Vector) else p.copy()

def curve(pts, n=64):
    """Catmull-Rom through pts, resampled to n points evenly by arc length."""
    P = [V(p) for p in pts]
    if len(P) == 2: P = [P[0], P[0].lerp(P[1], .5), P[1]]
    E = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    dense = []
    for i in range(1, len(E) - 2):
        p0, p1, p2, p3 = E[i - 1], E[i], E[i + 1], E[i + 2]
        for k in range(24):
            t = k / 24; t2, t3 = t * t, t * t * t
            dense.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    dense.append(P[-1])
    L = [0.]
    for a, b in zip(dense, dense[1:]): L.append(L[-1] + (b - a).length)
    tot = L[-1] or 1.; out = []; j = 0
    for i in range(n):
        tgt = tot * i / (n - 1)
        while j < len(L) - 2 and L[j + 1] < tgt: j += 1
        seg = (L[j + 1] - L[j]) or 1.
        out.append(dense[j].lerp(dense[j + 1], min(1., (tgt - L[j]) / seg)))
    return out

def arc(center=(0, 0, 1), r=1., a0=200., a1=-20., n=24, ax=(1, 0, 0), ay=(0, 0, 1), rise=0., dr=0.):
    """points on a circular arc (degrees) in the plane spanned by ax, ay; rise shifts along the normal."""
    c, X, Y = V(center), V(ax).normalized(), V(ay).normalized(); Z = X.cross(Y)
    out = []
    for i in range(n):
        t = i / (n - 1); a = math.radians(a0 + (a1 - a0) * t); rr = r + dr * t
        out.append(c + X * rr * math.cos(a) + Y * rr * math.sin(a) + Z * rise * t)
    return out

def sword_rails(obj, f0, f1, base=.12, tip=1.0, axis=(0, 0, 1)):
    """sample a blade empty/object between frames: returns (A, B) rails (hilt side, tip side) for any *_trail."""
    sc = bpy.context.scene; cur = sc.frame_current; A, B = [], []
    ax = V(axis)
    for f in range(int(f0), int(f1) + 1):
        sc.frame_set(f); M = obj.matrix_world
        A.append(M @ (ax * base)); B.append(M @ (ax * tip))
    sc.frame_set(cur)
    return A, B

def _frames(P, up=(0, -1, 0)):
    up = V(up).normalized(); T, S, Nn = [], [], []
    for i in range(len(P)):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        sd = t.cross(up)
        if sd.length < 1e-4: sd = t.cross(Vector((0, 0, 1))) if abs(t.z) < .9 else t.cross(Vector((1, 0, 0)))
        sd.normalize(); T.append(t); S.append(sd); Nn.append(sd.cross(t).normalized())
    return T, S, Nn

def taper(u, head=.12, tail=.55):
    return min(1., u / tail) ** .7 * min(1., (1 - u) / head + .25) ** .5 if u < 1 else 0.

def track(path=None, rails=None, width=.4, up=(0, -1, 0), n=64, shape=taper):
    """centre line P, unit side S, normal N, tangent T, half-width HW along a path or between two rails."""
    if rails:
        A, B = curve(rails[0], n), curve(rails[1], n)
        P = [a.lerp(b, .5) for a, b in zip(A, B)]
        S = [(b - a).normalized() for a, b in zip(A, B)]
        HW = [(b - a).length / 2 for a, b in zip(A, B)]
        T = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
        Nn = [t.cross(s).normalized() for t, s in zip(T, S)]
    else:
        P = curve(path, n); T, S, Nn = _frames(P, up)
        HW = [width / 2 * shape(i / (n - 1)) for i in range(n)]
    return dict(P=P, S=S, N=Nn, T=T, HW=HW, n=n)

def ribbon(name, tr, mat, rows=1, disp=None, off=0.):
    """quad strip along a track; UV u = along (0 tail -> 1 head), v = across (0 inner -> 1 outer)."""
    P, S, HW, n = tr['P'], tr['S'], tr['HW'], tr['n']
    verts, faces, uvs = [], [], []
    for i in range(n):
        u = i / (n - 1)
        for j in range(rows + 1):
            v = j / rows
            p = P[i] + S[i] * HW[i] * (2 * v - 1) + tr['N'][i] * off
            if disp: p = p + disp(u, v, i)
            verts.append(p)
    W = rows + 1
    for i in range(n - 1):
        for j in range(rows):
            faces.append((i * W + j, (i + 1) * W + j, (i + 1) * W + j + 1, i * W + j + 1))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    lay = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index; i, j = divmod(vi, W)
            lay.data[li].uv = (i / (n - 1), j / rows)
    o = bpy.data.objects.new(name, me); C.link(o); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return _fx_obj(o)

def poly_curve(name, splines, bevel=.02, mat=None, res=2):
    """curve object from [(points, radii), ...] (bevelled tubes, radius per point)."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel; cu.bevel_resolution = res; cu.use_fill_caps = True
    try: cu.bevel_factor_mapping_end = 'SPLINE'; cu.bevel_factor_mapping_start = 'SPLINE'
    except Exception: pass
    for pts, rad in splines:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for p, q, r in zip(sp.points, pts, rad): p.co = (q[0], q[1], q[2], 1.); p.radius = r
    o = bpy.data.objects.new(name, cu); C.link(o)
    if mat: cu.materials.append(mat)
    return _fx_obj(o)

def mesh(name, verts, faces, mat=None, uvs=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    if uvs:
        lay = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li in poly.loop_indices: lay.data[li].uv = uvs[me.loops[li].vertex_index]
    if mat: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = smooth
    return me

def obj(name, me, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); C.link(o); o.location = loc; return _fx_obj(o)

def ballistic(o, p0, v0, f0, life, g=9.8, drag=.0, ground=None, spin=None, s0=1., s1=0., bounce=.3, step=1):
    """per-frame location keys for a thrown particle (+ tumble, shrink, visibility)."""
    fps = bpy.context.scene.render.fps; dt = 1. / fps
    p, v = V(p0), V(v0); locs = []
    for k in range(int(life) + 1):
        locs.append((f0 + k, p.copy()))
        v.z -= g * dt; v *= (1 - drag)
        p = p + v * dt
        if ground is not None and p.z < ground:
            p.z = ground; v.z = -v.z * bounce; v.x *= .6; v.y *= .6
    key(o, 'location', [(f, l) for f, l in locs[::step]] + [locs[-1]], 'LINEAR')
    if spin:
        key(o, 'rotation_euler', [(f0, V(spin[0])), (f0 + life, V(spin[0]) + V(spin[1]))], 'LINEAR')
    key(o, 'scale', [(f0, Vector((s0,) * 3)), (f0 + life, Vector((max(s1, 1e-3),) * 3))], 'LINEAR')
    show(o, f0, f0 + life)

def _rng(seed): return random.Random(seed)
def _rand_unit(R):
    while True:
        v = Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1)))
        if .05 < v.length <= 1: return v.normalized()

# ---------------------------------------------------------------- elemental trails
def water_trail(path=None, start=1, end=30, width=.5, rails=None, up=(0, -1, 0), pal=None, seed=0, waves=5, drops=28,
                grow=.35, lag=.45, layers=2, strength=1.25):
    """flowing water ribbon: bands of blue with white stream lines, wave crests on the outer edge, foam and droplets."""
    pal = pal or STYLES['water']['pal']; R = _rng(seed); objs = []
    for L in range(layers):
        tr = track(path, rails, width * (1 - .35 * L), up)
        if L:
            tr['P'] = [p + nn * .03 * L + s * h * .25 for p, nn, s, h in zip(tr['P'], tr['N'], tr['S'], tr['HW'])]
        ph = R.uniform(0, 6.28)
        def disp(u, v, i, tr=tr, ph=ph):
            crest = (.5 + .5 * math.sin(u * waves * 6.283 + ph)) ** 3
            return tr['S'][i] * tr['HW'][i] * crest * .55 * v * v + tr['N'][i] * tr['HW'][i] * .35 * math.sin(math.pi * v)
        s = Sh(f'water{L}')
        u, v = s.uv(); t = s.time(start, end, 1.5)
        nz = s.noise(s.vec(s.mul(u, 7.), s.mul(v, 2.)), t, 3., 2.)
        wv = s.mul(s.sin(s.add(s.mul(u, waves * 6.283), ph)), .07)
        vv = s.add(s.add(v, s.mul(s.sub(nz, .5), .3)), wv)
        band = s.ramp(vv, [(0., pal[0]), (.34, pal[1]), (.62, pal[2]), (.86, pal[3])])
        q = s.frac(s.add(s.mul(vv, 4.), s.mul(u, .5)))
        line = s.mul(s.lt(q, .08), s.lt(vv, .84))
        col = s.mixc(line, band, pal[3])
        nz2 = s.noise(s.vec(s.mul(u, 18.), s.mul(v, 4.)), t, 4., 1.)
        edge = s.lt(s.add(vv, s.mul(nz2, .12)), 1.02)
        rv = s.reveal(u, start + L, end, grow, lag, jitter=s.mul(s.sub(nz2, .5), .12))
        m = s.finish(col, s.mul(rv, edge), strength, 'mix')
        objs.append(ribbon(f'water{L}', tr, m, rows=8, disp=disp))
    tr = track(path, rails, width, up)
    dm = flat('drop', pal[3], 1.3)
    dme = bpy.data.meshes.new('drop'); _ico(dme, 1); dme.materials.append(dm)
    d = end - start
    for k in range(drops):
        u = R.uniform(.05, .98); i = int(u * (tr['n'] - 1))
        f0 = int(start + grow * d * u ** .7) + R.randint(0, 2)
        o = obj('drop', dme)
        p0 = tr['P'][i] + tr['S'][i] * tr['HW'][i] * R.uniform(.6, 1.1)
        v0 = tr['S'][i] * R.uniform(.6, 2.2) + tr['T'][i] * R.uniform(.2, 1.4) + tr['N'][i] * R.uniform(-.6, .6)
        r = R.uniform(.012, .035)
        ballistic(o, p0, v0, f0, R.randint(8, 16), s0=r, s1=0.)
        objs.append(o)
    return objs

def fire_trail(path=None, start=1, end=30, width=.55, rails=None, up=(0, -1, 0), pal=None, seed=0, tongues=9, n_embers=30,
               grow=.35, lag=.45, layers=2, strength=2.2):
    """burning ribbon: licking flame tongues swept back along the trail, hot core to dark-red ink edge, embers."""
    pal = pal or STYLES['fire']['pal']; R = _rng(seed); objs = []
    for L in range(layers):
        tr = track(path, rails, width * (1 - .3 * L), up)
        if L: tr['P'] = [p + nn * .04 + s * h * .2 for p, nn, s, h in zip(tr['P'], tr['N'], tr['S'], tr['HW'])]
        rnd = [R.uniform(.5, 1.) for _ in range(tongues + 2)]; ph = R.uniform(0, 1)
        def disp(u, v, i, tr=tr, rnd=rnd, ph=ph):
            x = u * tongues + ph; k = int(x); f = x - k
            sp = (f ** 1.6) * rnd[k % len(rnd)]
            return tr['S'][i] * tr['HW'][i] * sp * 1.3 * v ** 2 - tr['T'][i] * tr['HW'][i] * sp * .9 * v ** 2
        s = Sh(f'fire{L}')
        u, v = s.uv(); t = s.time(start, end, 2.5)
        nz = s.noise(s.vec(s.mul(u, 9.), s.mul(v, 2.5)), t, 2.5, 3., .6)
        f = s.add(v, s.mul(s.sub(nz, .45), .55))
        col = s.ramp(f, [(0., pal[0]), (.2, pal[1]), (.42, pal[2]), (.66, pal[3]), (.84, pal[4])])
        alpha = s.lt(f, .93)
        rv = s.reveal(u, start + L, end, grow, lag, jitter=s.mul(s.sub(nz, .5), .25))
        m = s.finish(col, s.mul(rv, alpha), strength, 'mix')
        objs.append(ribbon(f'fire{L}', tr, m, rows=8, disp=disp))
    tr = track(path, rails, width, up)
    objs += embers(start=start, end=end, n=n_embers, seed=seed + 7, along=tr, grow=grow, col=pal[1])
    return objs

def thunder_trail(path=None, start=1, end=24, width=.35, rails=None, up=(0, -1, 0), pal=None, seed=0, grow=.3, lag=.45,
                  bolts=3, flash=True):
    """thunderclap trail: a fast glowing streak plus jagged bolts crackling along it."""
    pal = pal or STYLES['thunder']['pal']; objs = []
    tr = track(path, rails, width * .5, up)
    s = Sh('thunder_glow'); u, v = s.uv()
    core = s.smooth(s.sub(1., s.math('ABSOLUTE', s.sub(s.mul(v, 2.), 1.))), 0., .9)
    col = s.ramp(core, [(0., pal[2]), (.55, pal[1]), (.9, pal[0])], 'LINEAR')
    m = s.finish(col, s.mul(s.reveal(u, start, end, grow, lag), s.mul(core, core)), 1.3, 'add')
    objs.append(ribbon('thunder_glow', tr, m, rows=2))
    for b in range(bolts):
        P = [p + s_ * h * (b - 1) * .6 for p, s_, h in zip(tr['P'], tr['S'], tr['HW'])]
        objs += lightning(P, start + b, end, pal=pal, seed=seed + b * 13, jag=.06 + .03 * b, branches=3,
                          thick=.012, grow=grow, flash=flash and b == 0, up=up)
    return objs

def wind_trail(path=None, start=1, end=30, width=.6, rails=None, up=(0, -1, 0), pal=None, seed=0, spirals=3, grow=.35,
               lag=.45, strength=1.6):
    """cutting wind: translucent streaked ribbon with helix bands winding around it."""
    pal = pal or STYLES['wind']['pal']; objs = []
    tr = track(path, rails, width, up)
    objs.append(ribbon('wind', tr, _wind_mat('wind', start, end, grow, lag, pal, strength), rows=4))
    for k in range(spirals):
        objs.append(_helix(f'wind_sp{k}', tr, r0=.4, r1=1.1, turns=2.2 + k * .4, phase=k * 6.283 / spirals, band=.05,
                           mat=_wind_mat(f'wsp{k}', start + k, end, grow, lag, pal, strength * 1.2)))
    return objs

def _wind_mat(name, start, end, grow, lag, pal, strength):
    s = Sh(name); u, v = s.uv(); t = s.time(start, end, 2.)
    nz = s.noise(s.vec(s.mul(u, 3.), s.mul(v, 6.)), t, 2., 1.)
    q = s.frac(s.add(s.mul(v, 3.), s.mul(nz, .8)))
    streak = s.lt(q, .3)
    edge = s.math('SINE', s.mul(v, math.pi))
    col = s.mixc(streak, pal[2], pal[0])
    m = s.mul(s.mul(s.add(.25, s.mul(streak, .75)), edge), s.reveal(u, start, end, grow, lag, jitter=s.mul(s.sub(nz, .5), .2)))
    return s.finish(col, m, strength, 'add')

def _helix(name, tr, r0=.4, r1=1., turns=2., phase=0., band=.06, mat=None):
    P, S, Nn, HW, n = tr['P'], tr['S'], tr['N'], tr['HW'], tr['n']
    Cc, rad = [], []
    for i in range(n):
        u = i / (n - 1); th = phase + turns * 6.283 * u; r = max(HW[i], .05) * (r0 + (r1 - r0) * u) * 1.6
        rd = S[i] * math.cos(th) + Nn[i] * math.sin(th)
        Cc.append(P[i] + rd * r); rad.append(rd)
    side = []
    for i in range(n):
        h = (Cc[min(i + 1, n - 1)] - Cc[max(i - 1, 0)]).normalized()
        sd = h.cross(rad[i]); side.append(sd.normalized() if sd.length > 1e-5 else S[i])
    t2 = dict(P=Cc, S=side, N=rad, T=tr['T'], HW=[band * (.3 + .7 * math.sin(math.pi * i / (n - 1))) for i in range(n)], n=n)
    return ribbon(name, t2, mat, rows=1)

def flower_trail(path=None, start=1, end=36, width=.5, rails=None, up=(0, -1, 0), pal=None, seed=0, petals=90, grow=.35,
                 lag=.45):
    """blossom stream: soft pink glow ribbon and a flurry of tumbling petals peeling off it."""
    pal = pal or STYLES['flower']['pal']; R = _rng(seed); objs = []
    tr = track(path, rails, width, up)
    s = Sh('flower'); u, v = s.uv(); t = s.time(start, end, 1.)
    nz = s.noise(s.vec(s.mul(u, 5.), s.mul(v, 2.)), t, 3., 2.)
    edge = s.math('SINE', s.mul(v, math.pi))
    col = s.ramp(s.add(edge, s.mul(s.sub(nz, .5), .4)), [(0., pal[2]), (.5, pal[1]), (.85, pal[0])], 'LINEAR')
    m = s.finish(col, s.mul(s.mul(edge, .55), s.reveal(u, start, end, grow, lag)), 1.5, 'add')
    objs.append(ribbon('flower', tr, m, rows=4))
    pm = _petal_mesh(pal)
    d = end - start; fps = bpy.context.scene.render.fps
    for k in range(petals):
        u0 = R.uniform(0, 1); i = int(u0 * (tr['n'] - 1))
        f0 = int(start + grow * d * u0 ** .7); life = int(R.uniform(.5, 1.) * (end - f0)) + 4
        o = obj('petal', pm); sc = R.uniform(.035, .07); o.scale = (sc,) * 3
        p0 = tr['P'][i] + tr['S'][i] * tr['HW'][i] * R.uniform(-1.2, 1.2)
        vel = tr['T'][i] * R.uniform(.3, 1.2) + tr['S'][i] * R.uniform(-.8, .8) + tr['N'][i] * R.uniform(-.6, .6)
        w = R.uniform(2, 5); ph = R.uniform(0, 6.3); pts = []
        for fk in range(0, life + 1, 2):
            tt = fk / fps
            pts.append((f0 + fk, p0 + vel * tt + Vector((.08 * math.sin(w * tt + ph), .08 * math.cos(w * tt + ph), -.25 * tt * tt))))
        key(o, 'location', pts, 'LINEAR')
        r0 = Vector((R.uniform(0, 6), R.uniform(0, 6), R.uniform(0, 6)))
        key(o, 'rotation_euler', [(f0, r0), (f0 + life, r0 + Vector((R.uniform(-9, 9), R.uniform(-9, 9), R.uniform(-4, 4))))], 'LINEAR')
        fade(o, [(f0, 1.), (f0 + life - 4, 1.), (f0 + life, 0.)])
        show(o, f0, f0 + life); objs.append(o)
    return objs

def _petal_mesh(pal=None):
    pal = pal or STYLES['flower']['pal']
    pts = [(0, 0), (.42, .28), (.5, .68), (.26, 1.), (0, .84), (-.26, 1.), (-.5, .68), (-.42, .28)]
    verts = [(0, .45, .05)] + [(x, y, .25 * x * x) for x, y in pts]
    faces = [(0, i + 1, (i + 1) % 8 + 1) for i in range(8)]
    s = Sh('petal')
    g = s.node('ShaderNodeNewGeometry').outputs['Backfacing']
    col = s.mixc(s.objrand(), pal[1], pal[0])
    col = s.mixc(s.mul(g, .5), col, pal[2])
    m = s.finish(col, s.objalpha(), 1.1, 'mix')
    return mesh('petal', [(x - 0, y - .45, z) for x, y, z in verts], faces, m)

def ice_trail(path=None, start=1, end=30, width=.45, rails=None, up=(0, -1, 0), pal=None, seed=0, shards=16, grow=.35,
              lag=.5):
    """freezing slash: frosty faceted ribbon (voronoi cracks) with crystal shards growing out of its edge."""
    pal = pal or STYLES['ice']['pal']; R = _rng(seed); objs = []
    tr = track(path, rails, width, up)
    s = Sh('ice'); u, v = s.uv()
    vo = s.node('ShaderNodeTexVoronoi', s.vec(s.mul(u, 14.), s.mul(v, 3.)), feature='DISTANCE_TO_EDGE')
    vo.inputs['Scale'].default_value = 1.
    crack = s.lt(vo.outputs['Distance'], .05)
    edge = s.math('SINE', s.mul(v, math.pi))
    col = s.mixc(crack, s.ramp(v, [(0., pal[3]), (.3, pal[2]), (.7, pal[1])], 'LINEAR'), pal[0])
    m = s.finish(col, s.mul(s.add(s.mul(edge, .55), s.mul(crack, .45)), s.reveal(u, start, end, grow, lag)), 1.8, 'add')
    objs.append(ribbon('ice', tr, m, rows=4))
    d = end - start
    for k in range(shards):
        u0 = (k + R.uniform(.2, .8)) / shards; i = int(u0 * (tr['n'] - 1))
        f0 = int(start + grow * d * u0 ** .7)
        sd = 1 if R.random() < .7 else -1
        dirn = (tr['S'][i] * sd * 1.2 + tr['T'][i] * R.uniform(-.6, .2) + tr['N'][i] * R.uniform(-.4, .4)).normalized()
        o = crystal(tr['P'][i] + tr['S'][i] * tr['HW'][i] * sd * .6, dirn, R.uniform(.12, .3) * width / .45 * 1.6, f0,
                    end, R, pal)
        objs.append(o)
    return objs

def void_trail(path=None, start=1, end=36, width=.55, rails=None, up=(0, -1, 0), pal=None, seed=0, n_tendrils=7,
               grow=.35, lag=.5):
    """abyss slash: inky black ribbon with violet glowing rim and smoky edges, tendrils sprouting from it."""
    pal = pal or STYLES['void']['pal']; R = _rng(seed); objs = []
    tr = track(path, rails, width, up)
    s = Sh('void'); u, v = s.uv(); t = s.time(start, end, 1.2)
    nz = s.noise(s.vec(s.mul(u, 6.), s.mul(v, 2.)), t, 3., 4., .65)
    e = s.math('ABSOLUTE', s.sub(s.mul(v, 2.), 1.))
    ee = s.add(e, s.mul(s.sub(nz, .5), .7))
    col = s.ramp(ee, [(0., pal[0]), (.5, pal[1]), (.68, pal[2]), (.8, pal[3])])
    alpha = s.lt(ee, .9)
    m = s.finish(col, s.mul(alpha, s.reveal(u, start, end, grow, lag, jitter=s.mul(s.sub(nz, .5), .3))), 1.6, 'mix')
    objs.append(ribbon('void', tr, m, rows=8))
    d = end - start
    for k in range(n_tendrils):
        u0 = R.uniform(.1, .9); i = int(u0 * (tr['n'] - 1)); f0 = int(start + grow * d * u0 ** .7)
        dirn = (tr['S'][i] * R.choice((-1, 1)) + tr['N'][i] * R.uniform(-.5, .5) - tr['T'][i] * .4).normalized()
        objs += tendrils(tr['P'][i], f0, end, n=1, length=R.uniform(.5, 1.1), direction=dirn, spread=.3,
                         seed=seed * 31 + k, pal=pal, thick=.03)
    return objs

TRAILS = dict(water=water_trail, fire=fire_trail, thunder=thunder_trail, wind=wind_trail, flower=flower_trail,
              ice=ice_trail, void=void_trail)

def trail(style, path=None, start=1, end=30, **kw):
    """trail('water'|'fire'|'thunder'|'wind'|'flower'|'ice'|'void', path or rails=..., start, end, width, ...)."""
    return TRAILS[style](path, start, end, **kw)

# ---------------------------------------------------------------- standalone elemental effects
def lightning(path, start=1, end=12, pal=None, seed=0, jag=.1, branches=4, variants=3, thick=.015, grow=.25,
              flash=True, up=(0, -1, 0), glow=4.):
    """jagged bolt along path (2+ points) with branches; flickers between variants on twos, grows then fades."""
    pal = pal or STYLES['thunder']['pal']; R = _rng(seed); objs = []
    P = curve(path, 40); T, S, Nn = _frames(P, up); n = len(P)
    Ltot = sum((b - a).length for a, b in zip(P, P[1:]))
    sc = Sh('bolt_core'); fadev = sc.keyed([(start, 1.), (start + (end - start) * .6, 1.), (end, 0.)])
    mc = sc.finish(pal[0], fadev, 8., 'add')
    sg = Sh('bolt_glow'); fg = sg.keyed([(start, 1.), (start + (end - start) * .6, 1.), (end, 0.)])
    mg = sg.finish(pal[1], sg.mul(fg, .35), glow * .3, 'add')
    for k in range(variants):
        spl = []
        pts = []
        for i in range(n):
            env = math.sin(math.pi * i / (n - 1)) ** .5
            pts.append(P[i] + (S[i] * R.uniform(-1, 1) + Nn[i] * R.uniform(-.5, .5)) * jag * Ltot * .12 * env)
        spl.append((pts, [1.] * n))
        for b in range(branches):
            i0 = R.randint(n // 6, n - 4); q = pts[i0].copy()
            d = (T[i0] + S[i0] * R.uniform(-1.4, 1.4) + Nn[i0] * R.uniform(-.5, .5)).normalized()
            seg = Ltot * R.uniform(.03, .06); bp = [q]
            for j in range(R.randint(4, 7)):
                d = (d + _rand_unit(R) * .6).normalized(); q = q + d * seg; bp.append(q)
            spl.append((bp, [max(.15, .7 - .1 * j) for j in range(len(bp))]))
        for nm, m, th in (('bolt', mc, thick), ('bolt_g', mg, thick * 5)):
            o = poly_curve(f'{nm}{k}', spl, th, m, res=1 if nm == 'bolt' else 2)
            key(o.data, 'bevel_factor_end', [(start, 0.), (start + max(1, grow * (end - start)), 1.)], 'LINEAR')
            frames = [f for f in range(int(start), int(end) + 1) if ((f - start) // TWOS) % variants == k]
            vis = []
            for f in range(int(start) - 1, int(end) + 2):
                vis.append((f, f not in frames))
            for p in ('hide_render', 'hide_viewport'): key(o, p, vis, 'CONSTANT')
            objs.append(o)
    if flash:
        objs.append(flash_light(P[n // 2], start, min(end, start + 8), pal[1], 600., flicker=True, seed=seed))
    return objs

def wind_spiral(p0=(0, 0, 0), p1=(0, 0, 3), start=1, end=36, r0=.3, r1=1.4, bands=5, turns=2.5, pal=None, spin=2.,
                width=.08, grow=.4, lag=.55):
    """tornado / wind vortex between p0 and p1: helical streak bands that spin around the axis."""
    pal = pal or STYLES['wind']['pal']; objs = []
    p0, p1 = V(p0), V(p1); ax = p1 - p0; Lz = ax.length
    root = bpy.data.objects.new('wind_spiral', None); C.link(root)
    root.matrix_world = Matrix.Translation(p0) @ ax.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    n = 64
    for b in range(bands):
        P = [Vector((0, 0, Lz * i / (n - 1))) for i in range(n)]
        tr = dict(P=P, S=[Vector((1, 0, 0))] * n, N=[Vector((0, 1, 0))] * n, T=[Vector((0, 0, 1))] * n,
                  HW=[(r0 + (r1 - r0) * i / (n - 1)) / 1.6 for i in range(n)], n=n)
        o = _helix(f'vortex{b}', tr, 1., 1., turns + .3 * b, b * 6.283 / bands, width * (1 + .4 * (b % 2)),
                   _wind_mat(f'vortex{b}', start + b, end, grow, lag, pal, 1.8))
        o.parent = root; objs.append(o)
    key(root, 'rotation_euler', [(start, root.rotation_euler.copy())], 'LINEAR')
    e = root.rotation_euler.copy()
    q = root.matrix_world.to_quaternion()
    root.rotation_mode = 'QUATERNION'
    pts = []
    for f in range(int(start), int(end) + 1, 2):
        rq = q @ Matrix.Rotation(spin * 6.283 * (f - start) / bpy.context.scene.render.fps, 4, 'Z').to_quaternion()
        pts.append((f, rq))
    key(root, 'rotation_quaternion', pts, 'LINEAR')
    return objs + [root]

def petal_storm(center=(0, 0, 0), start=1, end=48, n=160, radius=1.6, height=3., pal=None, seed=0, swirl=1.2):
    """vortex of tumbling petals rising around center."""
    pal = pal or STYLES['flower']['pal']; R = _rng(seed); pm = _petal_mesh(pal); objs = []
    c = V(center); fps = bpy.context.scene.render.fps
    for k in range(n):
        o = obj('petal', pm); sc = R.uniform(.035, .075); o.scale = (sc,) * 3
        a0 = R.uniform(0, 6.283); r = radius * R.uniform(.3, 1.); z0 = R.uniform(0, height * .4)
        w = swirl * R.uniform(.7, 1.3) * (1.5 / max(r, .3)); vz = R.uniform(.2, .8) * height / ((end - start) / fps)
        f0 = start + R.randint(0, max(1, (end - start) // 3)); pts = []
        for f in range(int(f0), int(end) + 1, 2):
            t = (f - start) / fps; rr = r * (1 + .25 * t)
            pts.append((f, c + Vector((rr * math.cos(a0 + w * t), rr * math.sin(a0 + w * t), z0 + vz * t + .1 * math.sin(3 * t + a0)))))
        key(o, 'location', pts, 'LINEAR')
        r0 = Vector((R.uniform(0, 6), R.uniform(0, 6), R.uniform(0, 6)))
        key(o, 'rotation_euler', [(f0, r0), (end, r0 + Vector((R.uniform(-12, 12), R.uniform(-12, 12), R.uniform(-5, 5))))], 'LINEAR')
        fade(o, [(f0, 0.), (f0 + 3, 1.), (end - 5, 1.), (end, 0.)])
        show(o, f0, end); objs.append(o)
    return objs

def _crystal_mesh(R, sides=5):
    verts, faces = [], []
    rs = [R.uniform(.7, 1.) for _ in range(sides)]
    for z, k in ((0., 1.), (.62, 1.05)):
        for i in range(sides):
            a = 6.283 * i / sides; verts.append((rs[i] * k * math.cos(a) * .18, rs[i] * k * math.sin(a) * .18, z))
    verts.append((R.uniform(-.03, .03), R.uniform(-.03, .03), 1.))
    tip = len(verts) - 1
    for i in range(sides):
        j = (i + 1) % sides
        faces.append((i, j, sides + j, sides + i)); faces.append((sides + i, sides + j, tip))
    faces.append(tuple(reversed(range(sides))))
    return verts, faces

_ICE = {}
def crystal(base, direction, size, f0, end, R, pal=None, grow=4):
    """one ice crystal: grows out of base along direction at f0 (overshoot), shatters (shrinks) at end."""
    pal = pal or STYLES['ice']['pal']
    if 'm' not in _ICE:
        _ICE['m'] = C.toon('icefx', pal[1], pal[3], .55, pal[0], .9, spec=.8, soft=.02)
    v, f = _crystal_mesh(R)
    me = mesh('crystal', v, f, _ICE['m']); o = bpy.data.objects.new('crystal', me); C.link(o)
    C.outline(o, .006, '#0a1a3a')
    o.location = V(base)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = V(direction).to_track_quat('Z', 'Y')
    S = lambda k: Vector((size * .8, size * .8, size * k))
    key(o, 'scale', [(f0 - 1, S(0.001)), (f0 + grow * .6, S(1.15)), (f0 + grow, S(1.))], 'BEZIER')
    key(o, 'scale', [(max(f0 + grow + 1, end - 4), S(1.)), (end, S(0.001))], 'BEZIER')
    show(o, f0, end)
    return o

def ice_shards(path, start=1, end=36, n=18, size=.6, pal=None, seed=0, up=(0, 0, 1), spread=.5, grow=.4):
    """row of ice crystals erupting from the ground along path (sequentially from first to last point)."""
    pal = pal or STYLES['ice']['pal']; R = _rng(seed); P = curve(path, 64); T, S, Nn = _frames(P, up); out = []
    d = end - start
    for k in range(n):
        u = (k + R.uniform(0, 1)) / n; i = int(u * 63)
        sd = R.uniform(-1, 1)
        dirn = (V(up) * 1.4 + S[i] * sd * spread * 2 + T[i] * R.uniform(-.3, .3)).normalized()
        sz = size * R.uniform(.5, 1.) * (1.2 - .5 * abs(sd))
        out.append(crystal(P[i] + S[i] * sd * spread * .5, dirn, sz, int(start + grow * d * u), end, R, pal))
    return out

def tendrils(origin=(0, 0, 0), start=1, end=36, n=6, length=1.6, direction=(0, 0, 1), spread=.8, pal=None, seed=0,
             thick=.05, curl=2.5, grow=.4, retract=True):
    """writhing void tendrils: tapered black tubes with violet rim light growing out of origin."""
    pal = pal or STYLES['void']['pal']; R = _rng(seed); out = []
    s = Sh('tendril', blend=False)
    fw = s.node('ShaderNodeLayerWeight', .3).outputs['Facing']
    rim = s.ramp(fw, [(0., '#000000'), (.6, '#ffffff')])
    col = s.mixc(s.node('ShaderNodeRGBToBW', rim).outputs[0], pal[0], pal[2])
    em = s.node('ShaderNodeEmission', col, 2.); s.L.new(em.outputs[0], s.out.inputs[0])
    d = end - start
    for k in range(n):
        dirn = (V(direction).normalized() + _rand_unit(R) * spread).normalized()
        ax = _rand_unit(R); q = V(origin); pts = [q.copy()]; m = 22; ph = R.uniform(0, 6.3)
        for j in range(m):
            a = math.sin(j / m * curl * 3.14 + ph) * .35
            dirn = (Matrix.Rotation(a, 3, ax) @ dirn).normalized()
            q = q + dirn * length / m; pts.append(q.copy())
        rad = [max(.05, 1 - j / m) ** 1.3 for j in range(m + 1)]
        o = poly_curve('tendril', [(pts, rad)], thick * R.uniform(.7, 1.3), s.m, 3)
        o.visible_shadow = True
        f0 = start + R.randint(0, 3)
        key(o.data, 'bevel_factor_end', [(f0, 0.), (f0 + max(2, grow * d), 1.)], 'BEZIER')
        if retract:
            key(o.data, 'bevel_factor_start', [(end - max(3, .25 * d), 0.), (end, 1.)], 'BEZIER')
        r0 = Vector((0, 0, 0)); pv = V(origin)
        o.location = pv; o.data.transform(Matrix.Translation(-pv))
        wob = [(f, Vector((R.uniform(-.12, .12), R.uniform(-.12, .12), R.uniform(-.2, .2)))) for f in range(int(f0), int(end) + 1, 6)]
        key(o, 'rotation_euler', wob, 'BEZIER')
        show(o, f0, end); out.append(o)
    return out

# ---------------------------------------------------------------- combat effects
def slash(center=(0, 0, 1.2), radius=1., a0=200., a1=-30., start=1, end=8, width=.22, col='#7ad8ff', core='#ffffff',
          ax=(1, 0, 0), ay=(0, 0, 1), ink=False, strength=3.5, rise=0.):
    """crescent slash arc (thick in the middle, pointed ends), white-hot outer edge; ink=True adds a black manga rim."""
    c = V(center); pts = arc(c, radius, a0, a1, 48, ax, ay, rise)
    Z = V(ax).cross(V(ay)).normalized()
    A, B = [], []
    for i, p in enumerate(pts):
        u = i / (len(pts) - 1); rd = (p - c - Z * Z.dot(p - c)).normalized(); w = width * math.sin(math.pi * u) ** .7
        A.append(p - rd * w * .7); B.append(p + rd * w * .3)
    tr = track(rails=(A, B), n=64)
    s = Sh('slash'); u, v = s.uv()
    if ink:
        col_ = s.ramp(v, [(0., '#05040a'), (.16, col), (.42, core), (.66, col), (.84, '#05040a')])
        m = s.finish(col_, s.reveal(u, start, end, .35, .3, soft=.04), strength, 'mix')
    else:
        col_ = s.ramp(v, [(0., col), (.65, col), (.92, core)], 'LINEAR')
        m = s.finish(col_, s.mul(s.smooth(v, 0., .75), s.reveal(u, start, end, .35, .3, soft=.04)), strength, 'add')
    return [ribbon('slash', tr, m, rows=3)]

def _star_mesh(R, spikes=14, inner=.28, jitter=.45, name='star'):
    verts, uvs = [(0, 0, 0)], [(0., 0.)]
    for i in range(spikes * 2):
        a = math.pi * i / spikes + R.uniform(-.06, .06)
        r = (1 - R.uniform(0, jitter)) if i % 2 == 0 else inner * R.uniform(.7, 1.1)
        verts.append((r * math.cos(a), r * math.sin(a), 0)); uvs.append((i / (spikes * 2), r))
    faces = [(0, i + 1, (i + 1) % (spikes * 2) + 1) for i in range(spikes * 2)]
    return verts, faces, uvs

def impact(loc=(0, 0, 1), start=1, end=10, size=1.2, col='#ffd04a', core='#ffffff', seed=0, spikes=14, cam=None,
           light=True, ring=True, energy=1500.):
    """impact flash: camera-facing starburst (two layers), light flash, optional shockwave ring."""
    R = _rng(seed); out = []
    for k, (sz, cc, st, dl) in enumerate(((size, col, 3., 0), (size * .6, core, 6., 0), (size * 1.4, col, 1.5, 1))):
        s = Sh(f'star{k}'); u, v = s.uv()
        c = s.ramp(v, [(0., core), (.35, cc), (1., cc)], 'LINEAR')
        m = s.finish(c, s.mul(s.objalpha(), s.sub(1.1, v)), st, 'add')
        vv, ff, uu = _star_mesh(R, spikes + 4 * k, .25 + .05 * k)
        o = obj('impact', mesh('impact', vv, ff, m, uu), loc); face_camera(o, cam)
        f0 = start + dl
        key(o, 'scale', [(f0, Vector((sz * .2,) * 3)), (f0 + 2, Vector((sz,) * 3)), (end, Vector((sz * 1.3,) * 3))], 'BEZIER')
        key(o, 'rotation_euler', [(f0, Vector((0, 0, R.uniform(0, 3)))), (end, Vector((0, 0, R.uniform(0, 3) + .4)))], 'LINEAR')
        fade(o, [(f0, 1.), (f0 + 2, 1.), (end, 0.)]); show(o, f0, end); out.append(o)
    if light: out.append(flash_light(V(loc), start, end, col, energy))
    if ring: out += shockwave(loc, start, min(end + 6, start + 14), size * 1.6, col, normal=None, cam=cam)
    return out

def shockwave(loc=(0, 0, .05), start=1, end=14, radius=2.5, col='#bfe8ff', normal=(0, 0, 1), cam=None, thick=.18,
              rings=2, strength=2.5):
    """expanding shockwave ring(s); normal=None -> faces the camera, else oriented by normal (ground ring)."""
    out = []
    for k in range(rings):
        s = Sh(f'shock{k}'); u, v = s.uv()
        a = s.mul(s.mul(s.smooth(v, 0., 1.), s.math('POWER', v, 2.)), s.objalpha())
        m = s.finish(s.ramp(v, [(0., col), (.7, col), (1., '#ffffff')], 'LINEAR'), a, strength, 'add')
        n = 72; verts, faces, uvs = [], [], []
        for i in range(n):
            ang = 6.283 * i / n
            for j, r in enumerate((1 - thick * (1 - .4 * k), 1.)):
                verts.append((r * math.cos(ang), r * math.sin(ang), 0)); uvs.append((i / n, j))
        for i in range(n):
            j = (i + 1) % n; faces.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
        o = obj('shock', mesh('shock', verts, faces, m, uvs), loc)
        if normal is None: face_camera(o, cam)
        else:
            o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = V(normal).to_track_quat('Z', 'Y')
        f0 = start + 2 * k; R_ = radius * (1 - .3 * k); d = end - f0
        key(o, 'scale', [(f0, Vector((R_ * .05,) * 3)), (f0 + d * .3, Vector((R_ * .75,) * 3)), (end, Vector((R_,) * 3))], 'LINEAR')
        fade(o, [(f0, 1.), (f0 + d * .4, .9), (end, 0.)]); show(o, f0, end); out.append(o)
    return out

def cracks(loc=(0, 0, 0), start=1, end=30, radius=1.8, n=8, col='#ff6a1a', seed=0, width=.06, glow=4., z=.012):
    """branching ground cracks spreading from loc: black fissures with a glowing core that cools down."""
    R = _rng(seed); c = V(loc); strips = []
    def walk(p, d, L, w, depth):
        pts = [p]; seg = L / 10
        for j in range(10):
            d = (d + Vector((R.uniform(-.5, .5), R.uniform(-.5, .5), 0))).normalized(); p = p + d * seg; pts.append(p)
            if depth < 2 and R.random() < .18:
                walk(p, (d + Vector((R.uniform(-1, 1), R.uniform(-1, 1), 0))).normalized(), L * .45, w * .5, depth + 1)
        strips.append((pts, w))
    for k in range(n):
        a = 6.283 * k / n + R.uniform(-.3, .3)
        walk(c.copy(), Vector((math.cos(a), math.sin(a), 0)), radius * R.uniform(.6, 1.), width, 0)
    verts, faces, uvs = [], [], []
    for pts, w in strips:
        b = len(verts); m = len(pts)
        for j, p in enumerate(pts):
            t = (pts[min(j + 1, m - 1)] - pts[max(j - 1, 0)]).normalized(); sd = Vector((-t.y, t.x, 0))
            ww = w * (1 - j / m) ** .8; ud = (p - c).length / radius
            for s_ in (-1, 1):
                q = p + sd * ww * s_; verts.append((q.x, q.y, c.z + z)); uvs.append((ud, (s_ + 1) / 2))
        for j in range(m - 1):
            faces.append((b + 2 * j, b + 2 * j + 2, b + 2 * j + 3, b + 2 * j + 1))
    s = Sh('crack'); u, v = s.uv()
    e = s.math('ABSOLUTE', s.sub(s.mul(v, 2.), 1.))
    head = s.keyed([(start, 0.), (start + max(3, (end - start) * .2), 1.1)], 'BEZIER')
    mask = s.math('SUBTRACT', 1., s.smooth(u, s.sub(head, .05), head))
    hot = s.keyed([(start, glow), (start + (end - start) * .35, glow), (end, 0.)], 'BEZIER')
    em = s.node('ShaderNodeEmission', s.ramp(e, [(0., col), (.4, '#05030a')]), 1.)
    glowm = s.lt(e, .4)
    s.set(em.inputs[1], s.add(s.mul(glowm, hot), s.sub(1., glowm)))
    tr = s.node('ShaderNodeBsdfTransparent'); sh = s.node('ShaderNodeMixShader', mask, tr.outputs[0], em.outputs[0])
    s.L.new(sh.outputs[0], s.out.inputs[0])
    o = obj('cracks', mesh('cracks', verts, faces, s.m, uvs))
    return [o]

def _ico(me, sub=1, r=1., jitter=0., R=None):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    if jitter and R:
        for v in bm.verts: v.co *= 1 + R.uniform(-jitter, jitter)
    bm.to_mesh(me); bm.free(); return me

def debris(loc=(0, 0, .1), start=1, end=30, n=24, speed=4., col='#6a5c58', shade='#1e1428', seed=0, size=(.03, .12),
           direction=(0, 0, 1), spread=.7, ground=0.):
    """rock chunks blasted out of loc: toon-shaded, ink-outlined, tumbling, bouncing on the ground."""
    R = _rng(seed); out = []
    m = C.toon('rock', col, shade, .6, '#c8b8a8', .25, soft=.02)
    meshes = []
    for k in range(4):
        me = _ico(bpy.data.meshes.new('rock'), 1, 1., .35, R); me.materials.append(m); meshes.append(me)
    for k in range(n):
        o = bpy.data.objects.new('rock', R.choice(meshes)); C.link(o)
        C.outline(o, .06)
        dirn = (V(direction).normalized() + _rand_unit(R) * spread).normalized()
        sz = R.uniform(*size); f0 = start + R.randint(0, 2)
        ballistic(o, V(loc), dirn * speed * R.uniform(.5, 1.2), f0, end - f0, ground=ground + sz * .6,
                  spin=((R.uniform(0, 6), R.uniform(0, 6), R.uniform(0, 6)), (R.uniform(-15, 15), R.uniform(-15, 15), R.uniform(-15, 15))),
                  s0=sz, s1=sz * .8)
        out.append(o)
    return out

def sparks(loc=(0, 0, 1), start=1, end=14, n=40, speed=6., col='#ffb03a', core='#fff4d0', seed=0, direction=(0, 0, 1),
           spread=1., length=.18, g=6.):
    """metal sparks: thin streaks flying along their velocity, falling, shrinking (clash of blades)."""
    R = _rng(seed); out = []
    s = Sh('spark'); u, v = s.uv()
    m = s.finish(s.ramp(v, [(0., col), (1., core)], 'LINEAR'), s.mul(s.objalpha(), v), 5., 'add')
    me = mesh('spark', [(-.5, -1, 0), (.5, -1, 0), (.5, 0, 0), (-.5, 0, 0), (0, -1, -.5), (0, -1, .5), (0, 0, .5), (0, 0, -.5)],
              [(0, 1, 2, 3), (4, 5, 6, 7)], m, [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0), (1, 0), (1, 1), (0, 1)])
    fps = bpy.context.scene.render.fps
    for k in range(n):
        o = obj('spark', me); o.rotation_mode = 'QUATERNION'
        vel = (V(direction).normalized() + _rand_unit(R) * spread).normalized() * speed * R.uniform(.4, 1.2)
        f0 = start + R.randint(0, 2); life = R.randint(5, max(6, end - f0)); p = V(loc); w = R.uniform(.008, .016)
        L = length * R.uniform(.6, 1.4); locs, rots, scs = [], [], []
        for f in range(life + 1):
            locs.append((f0 + f, p.copy())); rots.append((f0 + f, vel.normalized().to_track_quat('Y', 'Z')))
            k_ = 1 - f / life; scs.append((f0 + f, Vector((w * k_ + 1e-3, L * vel.length / speed + 1e-3, w * k_ + 1e-3))))
            vel.z -= g / fps; p = p + vel / fps
        key(o, 'location', locs, 'LINEAR'); key(o, 'rotation_quaternion', rots, 'LINEAR'); key(o, 'scale', scs, 'LINEAR')
        fade(o, [(f0, 1.), (f0 + life, .2)]); show(o, f0, f0 + life); out.append(o)
    return out

def embers(center=(0, 0, .5), size=(2, 1, 1), start=1, end=48, n=40, col='#ffb03a', seed=0, rise=.8, along=None,
           grow=.35, r=(.008, .02)):
    """glowing embers drifting upward (in a box at center, or peeling off a trail track `along`)."""
    R = _rng(seed); out = []
    m = flat('ember', col, 6., True, 'add')
    me = _ico(bpy.data.meshes.new('ember'), 1); me.materials.append(m)
    fps = bpy.context.scene.render.fps; d = end - start
    for k in range(n):
        o = obj('ember', me); sz = R.uniform(*r)
        if along:
            u = R.uniform(0, 1); i = int(u * (along['n'] - 1)); f0 = int(start + grow * d * u ** .7) + R.randint(0, 3)
            p0 = along['P'][i] + along['S'][i] * along['HW'][i] * R.uniform(-1, 1.3)
        else:
            f0 = start + R.randint(0, max(1, d // 2))
            p0 = V(center) + Vector((R.uniform(-.5, .5) * size[0], R.uniform(-.5, .5) * size[1], R.uniform(-.5, .5) * size[2]))
        f1 = min(end, f0 + R.randint(10, 30)); ph = R.uniform(0, 6.3); w = R.uniform(2, 5); pts, al = [], []
        vr = rise * R.uniform(.6, 1.4)
        for f in range(int(f0), int(f1) + 1, 2):
            t = (f - f0) / fps
            pts.append((f, p0 + Vector((.12 * math.sin(w * t + ph), .08 * math.cos(w * t * .7 + ph), vr * t))))
        key(o, 'location', pts, 'LINEAR'); o.scale = (sz,) * 3
        for f in range(int(f0), int(f1) + 1, TWOS):
            al.append((f, R.uniform(.5, 1.) * (1 - (f - f0) / max(1, f1 - f0)) ** .5))
        fade(o, al); show(o, f0, f1); out.append(o)
    return out

def smoke(loc=(0, 0, .3), start=1, end=36, n=10, radius=.6, col='#8a8a98', shade='#3a3048', rise=.6, seed=0,
          size=(.18, .38), flat_z=1., drift=(0, 0, 0), ink=.008):
    """cel-shaded smoke puffs (toon spheres with ink outline) that bloom out, rise and shrink away."""
    R = _rng(seed); out = []
    m = C.toon('smoke', col, shade, .55, '#ffffff', .25, soft=.02)
    fps = bpy.context.scene.render.fps; d = end - start
    for k in range(n):
        o = C.prim('sphere', (0, 0, 0), (1, 1, 1), mat=m, segments=20, ring_count=10); o.name = 'smoke'
        C.smooth(o)
        if ink: C.outline(o, ink * 4)
        o.visible_shadow = False
        a = R.uniform(0, 6.283); rr = radius * R.uniform(0, 1)
        p0 = V(loc) + Vector((rr * math.cos(a), rr * math.sin(a), R.uniform(0, radius * .5) * flat_z))
        out_v = Vector((math.cos(a), math.sin(a), 0)) * rr * .8 + Vector((0, 0, rise)) + V(drift)
        sz = R.uniform(*size); f0 = start + R.randint(0, max(1, d // 6)); f1 = end - R.randint(0, max(1, d // 5))
        S = lambda k_: Vector((sz * k_, sz * k_, sz * k_ * flat_z)) + Vector((1e-3,) * 3)
        key(o, 'scale', [(f0, S(.1)), (f0 + max(3, (f1 - f0) * .25), S(1.)), (f0 + (f1 - f0) * .6, S(1.05)), (f1, S(0.))], 'BEZIER')
        key(o, 'location', [(f0, p0), (f1, p0 + out_v * (f1 - f0) / fps)], 'BEZIER')
        show(o, f0, f1); out.append(o)
    return out

def dust(loc=(0, 0, 0), start=1, end=30, n=16, radius=1.4, col='#b8a48c', shade='#5a4058', seed=0, size=(.15, .3)):
    """ground dust kicked up by a landing or dash: flattened toon puffs rolling outward along the floor."""
    R = _rng(seed); out = []
    for k in range(n):
        a = 6.283 * k / n + R.uniform(-.2, .2)
        out += smoke(V(loc) + Vector((.2 * math.cos(a), .2 * math.sin(a), .05)), start + R.randint(0, 2), end, 1, .05, col,
                     shade, .15, seed * 97 + k, size, .55, (math.cos(a) * radius, math.sin(a) * radius, 0), .006)
    return out

def rain(center=(0, 4, 0), size=(12, 12, 8), start=1, end=72, density=260, speed=14., col='#a8c8ff', wind=(1.5, 0),
         seed=0, length=.45, splashes=60, ground=0.):
    """falling rain streaks in a box (one mesh moving down linearly) + small splash rings on the ground."""
    R = _rng(seed); fps = bpy.context.scene.render.fps; T = (end - start + 1) / fps
    H = size[2] + speed * T; n = int(density * size[0] * size[1] * H / 100)
    d = Vector((wind[0], wind[1], -speed)).normalized()
    s = Sh('rain'); u, v = s.uv()
    m = s.finish(col, s.mul(v, .6), 1.4, 'add')
    verts, faces, uvs = [], [], []
    side = d.cross(Vector((0, -1, 0))).normalized() * .006
    for k in range(n):
        p = Vector((R.uniform(-.5, .5) * size[0], R.uniform(-.5, .5) * size[1], R.uniform(0, H)))
        L = length * R.uniform(.6, 1.3); q = p + d * L; b = len(verts)
        verts += [q - side, q + side, p + side, p - side]; uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
        faces.append((b, b + 1, b + 2, b + 3))
    c = V(center)
    o = obj('rain', mesh('rain', verts, faces, m, uvs), c)
    drift = Vector((wind[0], wind[1], -speed)) * T * (speed / Vector((wind[0], wind[1], -speed)).length)
    key(o, 'location', [(start, c), (end + 1, c + drift)], 'LINEAR')
    out = [o]
    if splashes:
        sm = Sh('splash'); u, v = sm.uv()
        mm = sm.finish(col, sm.mul(v, sm.objalpha()), 1.6, 'add')
        verts, faces, uvs = [], [], []
        for i in range(16):
            a = 6.283 * i / 16
            for j, r in enumerate((.8, 1.)):
                verts.append((r * math.cos(a), r * math.sin(a), 0)); uvs.append((i / 16, j))
        for i in range(16):
            j = (i + 1) % 16; faces.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
        sme = mesh('splash', verts, faces, mm, uvs)
        for k in range(splashes):
            f0 = start + R.randint(0, max(1, end - start - 6)); p = c + Vector((R.uniform(-.5, .5) * size[0], R.uniform(-.5, .5) * size[1], 0))
            p.z = ground + .01; so = obj('splash', sme, p); rr = R.uniform(.05, .12)
            key(so, 'scale', [(f0, Vector((rr * .1,) * 3)), (f0 + 6, Vector((rr, rr, rr)))], 'LINEAR')
            fade(so, [(f0, 1.), (f0 + 6, 0.)]); show(so, f0, f0 + 6); out.append(so)
    return out

def speed_lines(cam=None, start=1, end=24, mode='radial', col='#ffffff', bg=None, bg2=None, density=60., thresh=.62,
                inner=.18, angle=0., dist=None, strength=1.):
    """camera-locked speed lines: mode 'radial' (focus lines) or 'parallel' (dash lines, rotated by angle deg).
    bg=None -> transparent overlay in front of the scene; bg='#hex' -> opaque backdrop behind (bg2 = centre colour)."""
    cam = cam or bpy.context.scene.camera
    sc = bpy.context.scene; W, H = sc.render.resolution_x, sc.render.resolution_y; asp = W / H
    dist = dist or (cam.data.clip_end * .9 if bg else cam.data.clip_start * 4 + .05)
    sw = 36. if cam.data.sensor_fit != 'VERTICAL' else cam.data.sensor_height
    ext = dist * sw / cam.data.lens * 1.06
    hx, hy = (ext / 2, ext / 2 / asp) if W >= H else (ext / 2 * asp, ext / 2)
    me = mesh('speed', [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)], [(0, 1, 2, 3)], None,
              [(0, 0), (1, 0), (1, 1), (0, 1)])
    s = Sh('speed'); u, v = s.uv(); t = s.time(start, end, 7.)
    x = s.mul(s.sub(u, .5), hx / hy); y = s.sub(v, .5)
    if mode == 'radial':
        r = s.node('ShaderNodeVectorMath', s.vec(x, y), operation='LENGTH').outputs['Value']
        nv = s.node('ShaderNodeVectorMath', s.vec(x, y), operation='NORMALIZE').outputs[0]
        nv = s.node('ShaderNodeVectorMath', nv, operation='SCALE').outputs[0]
        nv.node.inputs['Scale'].default_value = density / 6
        nz = s.noise(s.node('ShaderNodeVectorMath', nv, s.vec(0., 0., s.mul(r, .6)), operation='ADD').outputs[0], t, 3., 0.)
        lines = s.mul(s.smooth(nz, thresh, thresh + .03), s.smooth(r, inner, inner + .3))
    else:
        a = math.radians(angle); ca, sa = math.cos(a), math.sin(a)
        xx = s.add(s.mul(x, ca), s.mul(y, sa)); yy = s.sub(s.mul(y, ca), s.mul(x, sa))
        nz = s.noise(s.vec(s.mul(yy, density), s.mul(xx, 1.2)), t, 1., 0.)
        lines = s.smooth(nz, thresh, thresh + .03)
    if bg:
        g = s.node('ShaderNodeVectorMath', s.vec(x, y), operation='LENGTH').outputs['Value']
        base = s.mixc(s.smooth(g, 0., .7), bg2 or bg, bg)
        m = s.finish(s.mixc(lines, base, col), 1., strength, 'mix')
    else:
        m = s.finish(col, lines, strength, 'mix')
    me.materials.append(m)
    o = obj('speed_lines', me); o.parent = cam; o.matrix_parent_inverse = Matrix.Identity(4)
    o.location = (0, 0, -dist); show(o, start, end)
    return [o]

def aura(objs, start=1, end=48, col='#ff6a2a', col2='#fff0a0', thick=.06, flame=.6, strength=3., cam=None, wobble=.5):
    """glowing flame aura around (armature-deformed) meshes: a linked duplicate of each mesh (shares mesh data, keeps
    the armature modifier / bone parent, so it follows the rig for free), inflated by `thick` and shown only from
    its back faces (inverted hull), with upward-licking noise flames. Works on Actor.meshes (vrm) and Char.parts (char). Returns the shells."""
    meshes = []
    for o in objs:
        meshes += [o] if o.type == 'MESH' else [c for c in o.children_recursive if c.type == 'MESH']
    s = Sh('aura')
    t = s.time(start, end, 1.6)
    tc = s.node('ShaderNodeTexCoord').outputs['Object']
    scroll = s.node('ShaderNodeVectorMath', tc, s.vec(0., 0., s.mul(t, -1.)), operation='ADD').outputs[0]
    stretch = s.node('ShaderNodeVectorMath', scroll, s.vec(1., 1., .35), operation='MULTIPLY').outputs[0]
    nz = s.noise(stretch, t, 9., 3., .6)
    fl = s.smooth(nz, .5 - flame * .2, .62)
    fadev = s.keyed([(start, 0.), (start + 4, 1.), (end - 4, 1.), (end, 0.)])
    col_ = s.ramp(nz, [(.3, col), (.62, col2)], 'LINEAR')
    back = s.node('ShaderNodeNewGeometry').outputs['Backfacing']   # inverted hull: only the far side shows
    m = s.finish(col_, s.mul(s.mul(fl, fadev), back), strength, 'add')
    shells = []
    for o in meshes:
        sh = o.copy(); sh.name = o.name + '_aura'
        if sh.animation_data and sh.animation_data.action:
            sh.animation_data.action = sh.animation_data.action.copy()   # own keys for hide_render
        for c in o.users_collection: c.objects.link(sh)
        for md in [x for x in sh.modifiers if x.type == 'SOLIDIFY']: sh.modifiers.remove(md)
        md = sh.modifiers.new('aura', 'DISPLACE'); md.strength = thick; md.mid_level = 0.   # inflate along normals
        if wobble:   # lumpy, boiling silhouette instead of a clean offset
            tx = bpy.data.textures.new(sh.name, 'CLOUDS'); tx.noise_scale = .12
            dp = sh.modifiers.new('aura_wobble', 'DISPLACE'); dp.texture = tx; dp.texture_coords = 'GLOBAL'
            dp.strength = thick * wobble * 2; dp.mid_level = .3
        for ms in sh.material_slots:
            ms.link = 'OBJECT'; ms.material = m
        sh.visible_shadow = False
        try: sh.visible_diffuse = sh.visible_glossy = False
        except Exception: pass
        key(sh, 'hide_render', ([(start - 1, True)] if start > 1 else []) + [(start, False), (end + 1, True)], 'CONSTANT')
        shells.append(sh)
    return shells

def afterimage(objs, start=1, end=24, step=2, life=6, col='#6ad0ff', alpha=.55, rim='#ffffff'):
    """after-image ghost trail: snapshots of the (animated) meshes every `step` frames, each lingering `life`
    frames as a tinted see-through silhouette that fades out."""
    meshes = []
    for o in objs:
        meshes += [o] if o.type == 'MESH' else [c for c in o.children_recursive if c.type == 'MESH']
    s = Sh('ghost')
    fr = s.node('ShaderNodeLayerWeight', .4).outputs['Fresnel']
    c = s.mixc(s.smooth(fr, .2, .8), col, rim)
    m = s.finish(c, s.mul(s.objalpha(), s.add(.35, s.mul(fr, .65))), 1.6, 'mix')
    sc = bpy.context.scene; cur = sc.frame_current; out = []
    off = []
    for o in meshes:
        for md in o.modifiers:
            if md.type in ('SOLIDIFY', 'NODES') and md.show_viewport: md.show_viewport = False; off.append(md)
    try:
        for f in range(int(start), int(end) + 1, step):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            for o in meshes:
                if o.hide_get() or o.hide_viewport: continue
                me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.materials.clear(); me.materials.append(m)
                g = bpy.data.objects.new('ghost', me); C.link(g); g.matrix_world = o.matrix_world.copy(); _fx_obj(g)
                fade(g, [(f + 1, alpha), (f + life, 0.)]); show(g, f + 1, f + life); out.append(g)
    finally:
        for md in off: md.show_viewport = True
        sc.frame_set(cur)
    return out

# ---------------------------------------------------------------- light + post
def flash_light(loc, start=1, end=8, col='#ffffff', energy=1500., radius=.3, flicker=False, seed=0, shadow=False):
    """point light that flashes on at start and decays (optionally flickering on twos); shadowless by default."""
    R = _rng(seed); o = C.point(V(loc), col, 0., radius); o.data.use_shadow = shadow
    if flicker:
        pts = [(start - 1, 0.)] + [(f, energy * R.uniform(.3, 1.) * (1 - (f - start) / max(1, end - start)))
                                  for f in range(int(start), int(end) + 1, TWOS)] + [(end + 1, 0.)]
        key(o.data, 'energy', pts, 'CONSTANT')
    else:
        key(o.data, 'energy', [(start - 1, 0.), (start, energy), (start + (end - start) * .3, energy * .5), (end, 0.)], 'BEZIER')
    return o

def glow(threshold=.9, strength=.7, size=6, saturation=1.1):
    """compositor bloom (Glare 'Bloom') on the final render: makes every emissive effect glow."""
    sc = bpy.context.scene
    ng = bpy.data.node_groups.new('fx_post', 'CompositorNodeTree')
    try: ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    except Exception: pass
    N = ng.nodes; rl = N.new('CompositorNodeRLayers'); gl = N.new('CompositorNodeGlare'); out = N.new('NodeGroupOutput')
    gl.inputs['Type'].default_value = 'Bloom'; gl.inputs['Quality'].default_value = 'Medium'
    for k, v in (('Threshold', threshold), ('Strength', strength), ('Size', size), ('Saturation', saturation)):
        try: gl.inputs[k].default_value = v
        except Exception: pass
    ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs[0], out.inputs[0])
    sc.compositing_node_group = ng; sc.render.use_compositing = True
    return ng
