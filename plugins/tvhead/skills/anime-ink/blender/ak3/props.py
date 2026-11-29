"""Props & weapons library: code-built, cel-shaded, ink-outlined props (Blender 5.2, bpy). All geometry is authored here.

Every builder returns the root EMPTY of the prop (parts are parented to it), so a prop can be moved, scaled, parented to a
bone or hidden as one object. Conventions: metres, Z up, front faces -Y, props stand on z=0; hand weapons have their pivot
at the grip/guard with the blade along +Z (same as vrm.Actor.sword).
Common keyword arguments: loc, yaw (degrees), scale, col (main colour, hex), seed (random variation), ink (outline
multiplier, 0 = no outline), glow (emission colour or None; strength via glow_s).

    from ak3 import props as P
    P.katana(2, loc=(0, 0, 1)); P.vending_machine(seed=3, loc=(2, 1, 0), yaw=-20)
    P.PROPS['traffic_light'](state='green')            # registry name -> builder, P.CATEGORY name -> category
    P.contact_sheet('out/props')                       # renders every prop into out/props/props_sheet.jpg
"""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, Euler
from . import core as C

# ---------------------------------------------------------------- materials
_KINDS = {
    'cel':     dict(shade='#3a3070', shade_amt=.55, rim='#ffffff', rim_amt=.15),
    'metal':   dict(shade='#232a48', shade_amt=.62, rim='#dfe8ff', rim_amt=.45, spec=.8),
    'plastic': dict(shade='#2c2448', shade_amt=.5, rim='#ffffff', rim_amt=.22, spec=.45),
    'wood':    dict(shade='#40202a', shade_amt=.55, rim='#ffd6a0', rim_amt=.12),
    'cloth':   dict(shade='#2a2050', shade_amt=.45, rim='#ffe0c8', rim_amt=.18),
    'paper':   dict(shade='#7a5060', shade_amt=.35, rim='#fff2d0', rim_amt=.2, emit_light=.25),
    'stone':   dict(shade='#2a2a40', shade_amt=.5, rim='#c0d0ff', rim_amt=.12),
    'glass':   dict(shade='#101830', shade_amt=.5, rim='#9fd8ff', rim_amt=.6, spec=1.),
}
_EM = {}

def _ok(d):
    try: d.name; return True
    except ReferenceError: return False

def M(col, kind='cel', s=5., **kw):
    """material by kind: cel metal plastic wood cloth paper stone glass, or 'glow' (emission, strength s)."""
    if kind == 'glow':
        m = _EM.get((col, s))
        if m is None or not _ok(m): m = _EM[(col, s)] = C.emissive(f'glow{col}', col, s)
        return m
    p = dict(_KINDS[kind]); p.update(kw)
    m = C.toon(f'{kind}{col}', col, **p)
    if not _ok(m):  # cache survived a C.reset()
        C._MATS.clear(); C.INK = None; m = C.toon(f'{kind}{col}', col, **p)
    return m

def _glow_or(col, glow, glow_s, kind='metal'):
    return M(glow, 'glow', glow_s) if glow else M(col, kind)

def R(rot): return tuple(math.radians(a) for a in rot)

def _shade(o, ang):
    """smooth shading with edges sharper than `ang` degrees kept hard (0 = flat)."""
    if not ang or o.type != 'MESH': return
    bm = bmesh.new(); bm.from_mesh(o.data); lim = math.radians(ang)
    for f in bm.faces: f.smooth = True
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > lim)
    bm.to_mesh(o.data); bm.free()

def _circle(r, n=32, ry=None, f=None, a0=0.):
    ry = r if ry is None else ry
    return [(math.cos(a) * r * (f(a) if f else 1), math.sin(a) * ry * (f(a) if f else 1))
            for a in (a0 + 2 * math.pi * i / n for i in range(n))]

def _bez(p0, p1, p2, n=12):
    return [tuple((1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c for a, b, c in zip(p0, p1, p2))
            for t in (i / (n - 1) for i in range(n))]

def _blade_sec(w, th, band=.35):
    """8-point lens section (x across width, y thickness); edges {0,3,4,7} are the cutting bands."""
    return [(w, 0), (w * (1 - band), th * .3), (0, th), (-w * (1 - band), th * .3),
            (-w, 0), (-w * (1 - band), -th * .3), (0, -th), (w * (1 - band), -th * .3)]
_BAND = {0, 3, 4, 7}

# ---------------------------------------------------------------- builder
class B:
    """collects parts of one prop; every shape helper returns the object (already outlined)."""
    def __init__(s, name, ink=.005, mult=1.):
        s.name, s.ink, s.parts = name, ink * mult, []

    def add(s, o, ink=None, sm=None):
        if sm: _shade(o, sm)
        k = s.ink if ink is None else ink
        if k and o.type == 'MESH' and s.ink > 0:
            if C.INK is not None and not _ok(C.INK): C.INK = None
            C.outline(o, k)
        o.name = f'{s.name}_{o.name}'
        s.parts.append(o); return o

    def _ink(s, ink):  # per-part ink relative to the prop's base ink
        return None if ink is None else ink * (1 if s.ink else 0)

    def box(s, loc, size, mat, rot=(0, 0, 0), bev=0., ink=None):
        o = C.prim('cube', loc, rot=R(rot), mat=mat)
        o.data.transform(Matrix.Diagonal((size[0] / 2, size[1] / 2, size[2] / 2, 1)))
        if bev:
            b = o.modifiers.new('bv', 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'ANGLE'
        return s.add(o, s._ink(ink))

    def cyl(s, loc, r, h, mat, rot=(0, 0, 0), n=16, r2=None, ink=None, sm=35):
        rx, ry = (r, r) if not isinstance(r, (tuple, list)) else r
        if r2 is None: o = C.prim('cyl', loc, rot=R(rot), mat=mat, vertices=n, radius=1, depth=h)
        else: o = C.prim('cone', loc, rot=R(rot), mat=mat, vertices=n, radius1=1, radius2=r2 / rx, depth=h)
        o.data.transform(Matrix.Diagonal((rx, ry, 1, 1)))
        return s.add(o, s._ink(ink), sm)

    def sph(s, loc, r, mat, rot=(0, 0, 0), seg=16, ring=10, ink=None):
        r = (r, r, r) if not isinstance(r, (tuple, list)) else r
        o = C.prim('sphere', loc, rot=R(rot), mat=mat, segments=seg, ring_count=ring, radius=1)
        o.data.transform(Matrix.Diagonal((*r, 1)))
        return s.add(o, s._ink(ink), 80)

    def tor(s, loc, Rm, r, mat, rot=(0, 0, 0), n=24, m=8, stretch=None, ink=None):
        o = C.prim('torus', loc, rot=R(rot), mat=mat, major_radius=Rm, minor_radius=r, major_segments=n, minor_segments=m)
        if stretch: o.data.transform(Matrix.Diagonal((*stretch, 1)))
        return s.add(o, s._ink(ink), 80)

    def rod(s, a, b, r, mat, n=8, r2=None, ink=None):
        a, b = Vector(a), Vector(b); d = b - a
        o = s.cyl((a + b) / 2, r, d.length, mat, n=n, r2=r2, ink=ink)
        o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
        return o

    def mesh(s, V, F, mats, fm=None, ink=None, sm=40, name='mesh', loc=(0, 0, 0), rot=(0, 0, 0)):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.update()
        for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
        if fm:
            for p, k in zip(me.polygons, fm): p.material_index = k
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); C.link(o); o.location = loc; o.rotation_euler = R(rot)
        return s.add(o, s._ink(ink), sm)

    def poly(s, pts, depth, mat, loc=(0, 0, 0), rot=(0, 0, 0), axis='Y', bev=0., ink=None):
        """2-D outline extruded `depth`: axis 'Y' -> outline in XZ, 'Z' -> XY, 'X' -> YZ."""
        n = len(pts); V = []
        for w in (-depth / 2, depth / 2):
            for u, v in pts:
                V.append({'Y': (u, w, v), 'Z': (u, v, w), 'X': (w, u, v)}[axis])
        F = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        o = s.mesh(V, F, mat, ink=ink, sm=0, name='poly', loc=loc, rot=rot)
        if bev:
            b = o.modifiers.new('bv', 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'ANGLE'
            o.modifiers.move(len(o.modifiers) - 1, 0)
        return o

    def lathe(s, prof, mat, loc=(0, 0, 0), rot=(0, 0, 0), n=24, caps=True, fmat=None, mats=None, ink=None, sm=40):
        """surface of revolution around Z of [(radius, z), ...]; fmat(ring, segment) -> material index."""
        V, F, FM, idx = [], [], [], []
        for r, z in prof:
            if r < 1e-5: idx.append([len(V)]); V.append((0, 0, z))
            else:
                idx.append(list(range(len(V), len(V) + n)))
                V += [(r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), z) for j in range(n)]
        for i in range(len(prof) - 1):
            A, Bn = idx[i], idx[i + 1]
            if len(A) == 1 and len(Bn) == 1: continue
            for j in range(n):
                j2 = (j + 1) % n
                f = (A[0], Bn[j], Bn[j2]) if len(A) == 1 else (A[j], A[j2], Bn[0]) if len(Bn) == 1 else (A[j], A[j2], Bn[j2], Bn[j])
                F.append(f); FM.append(fmat(i, j) if fmat else 0)
        if caps:
            for k in (0, -1):
                if len(idx[k]) > 1: F.append(tuple(idx[k])); FM.append(0)
        return s.mesh(V, F, mats or [mat], FM, ink, sm, 'lathe', loc, rot)

    def sweep(s, path, secs, mat, nref=(1, 0, 0), caps=True, fmat=None, mats=None, ink=None, sm=50):
        """sweep a 2-D section (a along nref, b along T x nref) along a polyline; secs = one section, a list per
        station, or f(t) -> section; fmat(station, edge) -> material index."""
        path = [Vector(p) for p in path]; n = len(path)
        if callable(secs): secs = [secs(i / (n - 1)) for i in range(n)]
        elif isinstance(secs[0][0], (int, float)): secs = [secs] * n
        m = len(secs[0]); V, F, FM = [], [], []
        for i, P in enumerate(path):
            T = (path[min(n - 1, i + 1)] - path[max(0, i - 1)]).normalized()
            N = Vector(nref) - Vector(nref).dot(T) * T
            N = N.normalized() if N.length > 1e-6 else T.orthogonal().normalized()
            Bv = T.cross(N)
            V += [P + a * N + b * Bv for a, b in secs[i]]
        for i in range(n - 1):
            for k in range(m):
                k2 = (k + 1) % m
                F.append((i * m + k, i * m + k2, (i + 1) * m + k2, (i + 1) * m + k)); FM.append(fmat(i, k) if fmat else 0)
        if caps:
            F += [tuple(range(m)), tuple((n - 1) * m + k for k in range(m))]; FM += [0, 0]
        return s.mesh(V, F, mats or [mat], FM, ink, sm, 'sweep')

    def light(s, loc, col, energy, radius=.1, kind='POINT'):
        o = C.point(loc, col, energy, radius, kind); o.name = f'{s.name}_light'; s.parts.append(o); return o

    def mark(s): return len(s.parts)

    def xform(s, i0, mtx):
        """apply a matrix to every part created since mark() == i0 (build once, place many)."""
        for p in s.parts[i0:]: p.matrix_world = mtx @ p.matrix_world

    def done(s, loc=(0, 0, 0), yaw=0., scale=1., **tags):
        bpy.context.view_layer.update()
        root = bpy.data.objects.new(s.name, None); C.link(root)
        for p in s.parts:
            mw = p.matrix_world.copy(); p.parent = root; p.matrix_world = mw
        root.location = loc; root.rotation_euler = (0, 0, math.radians(yaw)); root.scale = (scale,) * 3
        for k, v in tags.items(): root['ak3_' + k] = v
        return root

def _mtx(loc=(0, 0, 0), rot=(0, 0, 0), sc=1.):
    return Matrix.Translation(loc) @ Euler(R(rot)).to_matrix().to_4x4() @ Matrix.Diagonal((sc, sc, sc, 1))

# ================================================================ WEAPONS
KATANAS = [
    ('crimson_moon', dict(L=.72, w=.032, sori=.024, blade='#c9d1e3', edge='#ff2a4a', guard='lobed', gcol='#2a1a1e', wrap='#8a1022')),
    ('azure_tide', dict(L=.70, w=.030, sori=.020, blade='#4f7fd6', edge='#6ff0ff', guard='wave', gcol='#c9a24a', wrap='#13284a')),
    ('ember_fang', dict(L=.70, w=.034, sori=.026, blade='#2a2230', edge='#ff8a1a', guard='square', gcol='#7a3e1e', wrap='#e3c48a')),
    ('jade_wind', dict(L=.68, w=.030, sori=.018, blade='#6fd3a2', edge='#d6ffe4', guard='flower', gcol='#dadbe6', wrap='#1f4a30')),
    ('violet_storm', dict(L=.98, w=.034, sori=.030, blade='#8b6ce0', edge='#e2b8ff', guard='star', gcol='#2a2040', wrap='#2c1240', hl=.34)),
    ('white_frost', dict(L=.72, w=.029, sori=.012, blade='#eef6ff', edge='#9fe6ff', guard='ring', gcol='#8fa8c8', wrap='#e6ecf4')),
    ('sun_cleaver', dict(L=.62, w=.064, sori=.008, blade='#e7c46a', edge='#fff3a8', guard='cross', gcol='#5a3a1a', wrap='#3a1a10', tip=.22)),
    ('shadow_tanto', dict(L=.30, w=.027, sori=.004, blade='#3c3c4c', edge='#ff2a9a', guard='oval', gcol='#141018', wrap='#4a1a3a', hl=.13)),
]

def _guard_pts(style, r):
    if style == 'lobed': return _circle(r, 48, r * .88, lambda a: .9 + .1 * math.cos(4 * a))
    if style == 'wave': return _circle(r, 72, r * .88, lambda a: .93 + .07 * math.sin(9 * a))
    if style == 'flower': return _circle(r * 1.1, 60, r * 1.1, lambda a: .72 + .28 * abs(math.cos(2.5 * a)))
    if style == 'square': return _circle(r * .9, 48, r * .8, lambda a: 1 / (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** .25)
    if style == 'star': return [(math.cos(a) * rr, math.sin(a) * rr * .9) for i in range(16)
                                for a, rr in [(math.pi * i / 8, r * (1.22 if i % 2 == 0 else .72))]]
    if style == 'cross': return [(1.9 * r * math.copysign(abs(math.cos(a)) ** .3, math.cos(a)),
                                 .42 * r * math.copysign(abs(math.sin(a)) ** .3, math.sin(a))) for a in (2 * math.pi * i / 40 for i in range(40))]
    if style == 'oval': return _circle(r * .72, 32, r * .6)
    return _circle(r, 40, r * .88)

def katana(variant=0, loc=(0, 0, 0), yaw=0., scale=1., col=None, edge=None, guard=None, glow=True, glow_s=5., seed=0, ink=1.):
    """8 original blade designs (KATANAS): curved lens-section blade with glowing hamon band, shaped guard, diamond-wrapped
    grip. Pivot at the guard, blade +Z, cutting edge +X. glow=False gives a plain steel edge."""
    name, k = KATANAS[variant % len(KATANAS)]
    L, w, sori = k['L'], k['w'], k['sori']; hl = k.get('hl', .27); tip = k.get('tip', .1)
    bc, ec, gs = col or k['blade'], edge or k['edge'], guard or k['guard']
    b = B('katana_' + name, .0028, ink)
    th = w * .2; n = 40; z0 = .01
    def sec(t):
        u = max(0., (t - (1 - tip)) / tip); f = max(.03, math.sqrt(max(0., 1 - u * u)))
        W = w * (1 - .25 * t); xs = -sori * t ** 1.7 - W / 2; Wf = W * f; tt = th * (.45 + .55 * f)
        return [(xs + Wf, 0), (xs + Wf * .78, tt * .25), (xs + Wf * .3, tt * .5), (xs, tt * .32),
                (xs, -tt * .32), (xs + Wf * .3, -tt * .5), (xs + Wf * .78, -tt * .25)]
    path = [(0, 0, z0 + L * i / (n - 1)) for i in range(n)]
    em = M(ec, 'glow', glow_s) if glow else M('#f4f8ff', 'metal')
    b.sweep(path, sec, None, (1, 0, 0), mats=[M(bc, 'metal', spec=.9), em], fmat=lambda i, e: 1 if e in (0, 6) else 0, sm=30)
    b.box((0, 0, .022), (w * 1.05 + .006, th + .008, .036), M('#d6b25a', 'metal'))  # habaki
    gm = M(k['gcol'], 'metal')
    if gs == 'ring':
        b.tor((0, 0, 0), .04, .006, gm, (0, 0, 0), 32, 8)
        b.poly(_circle(.02, 24, .016), .007, gm, axis='Z')
        for a in (45, 135, 225, 315):
            b.rod((math.cos(math.radians(a)) * .018, math.sin(math.radians(a)) * .015, 0),
                  (math.cos(math.radians(a)) * .038, math.sin(math.radians(a)) * .035, 0), .004, gm, 6)
    else:
        b.poly(_guard_pts(gs, .042), .008, gm, axis='Z', bev=.0015)
    b.cyl((0, 0, -.012), (.019, .0145), .016, gm, n=16)  # fuchi
    b.cyl((0, 0, -.02 - hl / 2), (.017, .0125), hl, M(k['wrap'], 'cloth'), n=8, sm=50)
    dm = M('#efe6d2', 'cel')
    z = -.035
    while z > -hl + .01:
        for yy in (-.0128, .0128):
            b.box((0, yy, z), (.008, .002, .008), dm, (0, 45, 0), ink=0)
        z -= .026
    b.cyl((0, 0, -.022 - hl), (.0185, .014), .014, gm, n=16)
    b.sph((0, 0, -.03 - hl), (.0175, .0135, .01), gm)
    return b.done(loc, yaw, scale, kind='weapon', tilt=40.)

def war_hammer(loc=(0, 0, 0), yaw=0., scale=1., col='#8a93a8', trim='#c9a24a', glow='#46e0ff', glow_s=6., seed=0, ink=1.):
    """two-handed hammer: wooden haft, leather grip, bevelled steel head with gold bands and a glowing rune zigzag."""
    b = B('war_hammer', .006, ink); hm = M(col, 'metal'); tm = M(trim, 'metal')
    b.cyl((0, 0, .55), .026, 1.0, M('#6a4228', 'wood'), n=10)
    b.cyl((0, 0, .2), .031, .32, M('#2a1a14', 'cloth'), n=10)
    for z in (.05, .36, .82): b.tor((0, 0, z), .031, .008, tm, n=16, m=6)
    b.sph((0, 0, .04), .045, tm)
    b.box((0, 0, 1.12), (.38, .19, .21), hm, bev=.02)
    for x in (-.21, .21): b.cyl((x, 0, 1.12), .105, .05, hm, (0, 90, 0), n=8)
    for x in (-.1, .1): b.box((x, 0, 1.12), (.05, .2, .22), tm, bev=.006)
    b.cyl((0, 0, 1.29), .045, .14, hm, n=8, r2=.0)
    rm = _glow_or('#20232e', glow, glow_s, 'cel')
    for i, (x0, z0, x1, z1) in enumerate(((-.07, 1.06, -.02, 1.18), (-.02, 1.18, .02, 1.06), (.02, 1.06, .07, 1.18))):
        d = math.degrees(math.atan2(z1 - z0, x1 - x0))
        b.box(((x0 + x1) / 2, -.097, (z0 + z1) / 2), (math.hypot(x1 - x0, z1 - z0) + .01, .006, .014), rm, (0, -d, 0), ink=0)
    return b.done(loc, yaw, scale, kind='weapon', tilt=20.)

def spear(loc=(0, 0, 0), yaw=0., scale=1., col='#7a1c1c', blade='#d2dae8', glow='#ff4a3a', glow_s=5., tassel='#e0302a', seed=0, ink=1.):
    """long spear: lacquered shaft, gold collar, flared tassel, leaf blade with glowing cutting bands."""
    b = B('spear', .004, ink); tm = M('#d6b25a', 'metal')
    b.cyl((0, 0, .95), .018, 1.9, M(col, 'wood', spec=.4), n=10)
    b.cyl((0, 0, .03), .02, .06, tm, n=10, r2=.012)
    for z in (1.6, 1.86): b.tor((0, 0, z), .019, .006, tm, n=16, m=6)
    b.lathe([(.018, 1.84), (.03, 1.8), (.07, 1.7), (.075, 1.69), (.02, 1.69)], M(tassel, 'cloth'), n=20)
    b.cyl((0, 0, 1.91), .022, .06, tm, n=12, r2=.016)
    n = 30
    def sec(t):
        w = .012 + .034 * (t / .25 if t < .25 else ((1 - t) / .75) ** .9); w = max(w, .002)
        return _blade_sec(w, .006 * (1 - .6 * t) + .001)
    em = M(glow, 'glow', glow_s) if glow else M('#ffffff', 'metal')
    b.sweep([(0, 0, 1.93 + .38 * i / (n - 1)) for i in range(n)], sec, None, mats=[M(blade, 'metal'), em],
            fmat=lambda i, e: 1 if e in _BAND else 0, sm=30)
    return b.done(loc, yaw, scale, kind='weapon', tilt=30.)

def scythe(loc=(0, 0, 0), yaw=0., scale=1., col='#2a2a36', pole='#3a2a2a', glow='#b03aff', glow_s=6., seed=0, ink=1.):
    """reaper scythe: bowed pole with two grips, long crescent blade in the pole plane with a glowing edge band."""
    b = B('scythe', .005, ink); tm = M('#b8bccc', 'metal')
    path = [(.05 * math.sin(math.pi * i / 15), 0, 1.75 * i / 15) for i in range(16)]
    b.sweep(path, _circle(.022, 10), M(pole, 'wood'), sm=40)
    for z, ln in ((.62, .16), (1.15, .14)):
        x = .05 * math.sin(math.pi * z / 1.75)
        b.rod((x, 0, z), (x + ln, 0, z + .06), .016, M('#1a1418', 'cloth'))
    sp = _bez((.03, 1.84), (-.45, 2.02), (-1.0, 1.32), 24); ed = _bez((.03, 1.62), (-.55, 1.66), (-1.0, 1.32), 24)
    b.poly(sp + ed[::-1][1:-1], .012, M(col, 'metal'))
    band = [(e[0] + (s_[0] - e[0]) * .2 * (1 - i / 23), e[1] + (s_[1] - e[1]) * .2 * (1 - i / 23)) for i, (s_, e) in enumerate(zip(sp, ed))]
    b.poly(ed + band[::-1][1:-1], .016, _glow_or('#e8ecf4', glow, glow_s), ink=0)
    b.box((.02, 0, 1.73), (.08, .05, .26), tm, bev=.008)
    b.cyl((0, 0, 1.92), .02, .14, tm, n=8, r2=0)
    b.cyl((0, 0, -.04), .02, .1, tm, (180, 0, 0), n=8, r2=0)
    return b.done(loc, yaw, scale, kind='weapon')

def chain(n=30, loc=(0, 0, 0), yaw=0., scale=1., col='#9aa3b4', weight=True, glow=None, glow_s=5., sway=.12, seed=0, ink=1.):
    """hanging chain-weapon: alternating oval links on a swaying curve, ring on top, spiked weight at the bottom."""
    rr = random.Random(seed); b = B('chain', .0025, ink); lm = M(col, 'metal'); step = .041
    ph = rr.uniform(0, 6.28); top = .3 + n * step
    pt = lambda s_: Vector((sway * math.sin(s_ * 2.2 + ph) * s_ / (n * step), sway * .4 * math.sin(s_ * 3.1 + ph), top - s_))
    for i in range(n):
        s_ = i * step; p = pt(s_); T = (pt(s_ + .01) - pt(s_ - .01)).normalized()
        N = T.orthogonal().normalized(); Bv = T.cross(N)
        o = b.tor((0, 0, 0), .017, .0055, lm, n=12, m=6, stretch=(1.45, 1, 1))
        cols = (T, N, Bv) if i % 2 == 0 else (T, Bv, -N)
        o.matrix_world = Matrix.Translation(p) @ Matrix((cols[0], cols[1], cols[2])).transposed().to_4x4()
    b.tor(pt(-.03) + Vector((0, 0, .03)), .045, .009, lm, (90, 0, 0), 24, 8)
    if weight:
        e = pt(n * step) - Vector((0, 0, .07))
        wm = _glow_or('#3a3e4c', glow, glow_s, 'metal') if glow else M('#3a3e4c', 'metal')
        b.cyl(e, .04, .11, M('#3a3e4c', 'metal'), n=8)
        for k in range(8):
            a = math.pi * 2 * k / 8
            b.cyl(e + Vector((math.cos(a) * .05, math.sin(a) * .05, 0)), .012, .04, wm, (0, 90, math.degrees(a)), n=6, r2=0)
        b.tor(e + Vector((0, 0, .065)), .012, .004, lm, (90, 0, 0), 12, 6)
    return b.done(loc, yaw, scale, kind='weapon')

def _knife(b, L, w, col, wrap, glow, glow_s, ring=True, hl=.1):
    def sec(t):
        ww = w * (.4 + .6 * t / .3 if t < .3 else ((1 - t) / .7) ** 1.05); return _blade_sec(max(ww, .0015), .0035)
    em = M(glow, 'glow', glow_s) if glow else M('#e8eef8', 'metal')
    b.sweep([(0, 0, L * i / 19) for i in range(20)], sec, None, mats=[M(col, 'metal'), em], fmat=lambda i, e: 1 if e in _BAND else 0, sm=30)
    b.box((0, 0, -.004), (w * 1.1, .012, .01), M(col, 'metal'))
    b.cyl((0, 0, -hl / 2 - .008), .0085, hl, M(wrap, 'cloth'), n=8)
    for z in range(5): b.tor((0, 0, -.018 - z * hl / 5.5), .0092, .0024, M(wrap, 'cloth', shade_amt=.7), n=10, m=4, ink=0)
    if ring: b.tor((0, 0, -hl - .025), .018, .0035, M(col, 'metal'), (90, 0, 0), 16, 6)

def kunai(loc=(0, 0, 0), yaw=0., scale=1., col='#3a3e4a', wrap='#c8b48a', glow=None, glow_s=5., seed=0, ink=1.):
    """throwing dagger: leaf blade, cord-wrapped grip, ring pommel. Pivot at grip top."""
    b = B('kunai', .002, ink); _knife(b, .17, .024, col, wrap, glow, glow_s)
    return b.done(loc, yaw, scale, kind='weapon', tilt=35.)

def throwing_knives(n=5, loc=(0, 0, 0), yaw=0., scale=1., col='#c8d0dc', wrap='#7a1a2a', glow='#ffcf4a', glow_s=5., seed=0, ink=1.):
    """fan of slim throwing knives as held between the fingers (pivot at the fan centre)."""
    b = B('throwing_knives', .0018, ink)
    for i in range(n):
        i0 = b.mark(); _knife(b, .16, .012, col, wrap, glow, glow_s, ring=False, hl=.08)
        a = (i - (n - 1) / 2) * 14
        b.xform(i0, _mtx((0, i * .004, 0), (0, a, 0)) @ _mtx((0, 0, .09)))
    return b.done(loc, yaw, scale, kind='weapon')

def shuriken(points=4, loc=(0, 0, 0), yaw=0., scale=1., col='#5a6070', glow='#3affd0', glow_s=5., seed=0, ink=1.):
    """throwing star (outline in XZ): steel star sandwich with a glowing core layer showing at the edges."""
    b = B('shuriken', .002, ink); R1, R2 = .065, .018
    star = [(math.cos(a) * r, math.sin(a) * r) for i in range(points * 2)
            for a, r in [(math.pi * i / points + math.pi / 2, R1 if i % 2 == 0 else R2)]]
    for y in (-.003, .003): b.poly([(x * .93, z * .93) for x, z in star], .004, M(col, 'metal'), (0, y, 0), bev=.001)
    b.poly(star, .002, _glow_or('#e8ecf4', glow, glow_s), ink=0)
    b.cyl((0, 0, 0), .011, .012, M('#141418', 'cel'), (90, 0, 0), n=16)
    b.tor((0, 0, 0), .013, .003, M(col, 'metal'), (90, 0, 0), 16, 6)
    return b.done(loc, yaw, scale, kind='weapon')

def shield(style='round', loc=(0, 0, 0), yaw=0., scale=1., col='#7a1e22', trim='#d6b25a', emblem='#f0e6d0', glow=None, glow_s=4., seed=0, ink=1.):
    """'round' (domed, painted sunburst, boss) or 'kite' (tall, chevron emblem). Stands on its rim, face -Y."""
    b = B('shield_' + style, .006, ink); tm = M(trim, 'metal'); em = _glow_or(emblem, glow, glow_s, 'cel') if glow else M(emblem, 'cel')
    if style == 'round':
        rr = .42
        prof = [(0, .06), (.12, .055), (.24, .045), (.33, .03), (rr, .01), (rr, -.02), (0, -.02)]
        b.lathe(prof, None, (0, 0, rr + .03), (90, 0, 0), 48, mats=[M(col, 'cel'), em],
                fmat=lambda i, j: 1 if i in (1, 2) and (j // 3) % 2 == 0 else 0)
        b.tor((0, 0, rr + .03), rr, .022, tm, (90, 0, 0), 48, 8)
        b.sph((0, -.06, rr + .03), (.075, .05, .075), tm)
        for k in range(8):
            a = 2 * math.pi * (k + .5) / 8
            b.sph((math.cos(a) * .36, -.03, rr + .03 + math.sin(a) * .36), .016, tm, ink=0)
        return b.done(loc, yaw, scale, kind='weapon')
    top = _bez((-.32, .9), (0, 1.02), (.32, .9), 12)
    pts = top + _bez((.32, .9), (.34, .35), (0, .02), 14)[1:] + _bez((0, .02), (-.34, .35), (-.32, .9), 14)[1:-1]
    b.poly(pts, .05, M(col, 'cel'), (0, 0, 0), bev=.012)
    b.poly([(x * 1.06, .5 + (z - .5) * 1.04) for x, z in pts], .03, tm, (0, .015, 0))
    b.poly([(-.035, .95), (.035, .95), (.035, .1), (-.035, .1)], .01, em, (0, -.028, 0), ink=0)
    for z in (.62, .44):
        b.poly([(-.25, z + .1), (0, z - .02), (.25, z + .1), (.25, z + .03), (0, z - .09), (-.25, z + .03)], .01, em, (0, -.03, 0), ink=0)
    return b.done(loc, yaw, scale, kind='weapon')

# ================================================================ STREET
def vending_machine(loc=(0, 0, 0), yaw=0., scale=1., col=None, seed=0, glow_s=1.6, light=True, ink=1.):
    """drink vending machine: lit display window with rows of cans, glowing select buttons, header panel, slot."""
    rr = random.Random(seed); col = col or rr.choice(['#d8263a', '#2a5ad8', '#eef0f4', '#1aa060', '#f0a020'])
    b = B('vending_machine', .012, ink); bm = M(col, 'plastic')
    b.box((0, 0, .925), (.95, .75, 1.85), bm, bev=.02)
    b.box((0, -.37, 1.3), (.8, .02, .78), M('#eaf6ff', 'glow', glow_s), ink=0)
    pal = ['#e8303a', '#f0c020', '#30a0e0', '#40c060', '#f07020', '#a040d0', '#f4f4f4', '#202020', '#e070a0']
    for row, z in enumerate((1.56, 1.32, 1.08)):
        for k in range(6):
            x = -.32 + k * .128; c = rr.choice(pal)
            b.cyl((x, -.395, z), .034, .13, M(c, 'plastic'), n=12, ink=.003)
            b.cyl((x, -.395, z + .072), .026, .014, M('#c8ccd4', 'metal'), n=12, ink=0)
            b.box((x, -.385, z - .1), (.05, .012, .022), M(rr.choice(['#40ff9a', '#ffd040', '#40c8ff']), 'glow', 3.), ink=0)
    b.box((0, -.375, 1.76), (.84, .02, .14), M(rr.choice(['#ffffff', '#ffe8a0', '#a8e8ff']), 'glow', 2.5), ink=0)
    for x in (-.3, 0, .3): b.box((x, -.388, 1.76), (.18, .006, .03), M(col, 'plastic'), ink=0)
    b.box((.28, -.38, .7), (.16, .03, .3), M('#2a2c34', 'plastic'), ink=.003)
    b.box((.28, -.4, .78), (.05, .006, .012), M('#ffb040', 'glow', 4.), ink=0)
    b.box((-.1, -.38, .3), (.56, .04, .17), M('#141418', 'plastic'), ink=.003)
    b.box((0, 0, .03), (.97, .77, .06), M('#202028', 'plastic'), ink=.004)
    if light: b.light((0, -.9, 1.3), '#d8ecff', 90, .4)
    return b.done(loc, yaw, scale, kind='street')

def paper_lantern(loc=(0, 0, 0), yaw=0., scale=1., col='#d8301e', glow_s=2.2, band='#1a1214', light=True, seed=0, ink=1.):
    """hanging paper lantern: glowing ribbed paper body, lacquered caps, two dark bands, a painted ring crest, cord."""
    b = B('paper_lantern', .006, ink); H, Rm = .56, .2; z0 = .32
    rf = lambda z: .085 + (Rm - .085) * math.sin(math.pi * z / H) ** .7
    b.lathe([(rf(H * i / 16), z0 + H * i / 16) for i in range(17)], M(col, 'glow', glow_s), n=32, sm=60)
    rib = M(band, 'cel')
    for i in range(1, 16): b.tor((0, 0, z0 + H * i / 16), rf(H * i / 16) + .002, .0025, M(col, 'glow', glow_s * .55), n=32, m=4, ink=0)
    for z in (H * .16, H * .84): b.tor((0, 0, z0 + z), rf(z) + .004, .013, rib, n=32, m=6, stretch=(1, 1, 1.6), ink=0)
    b.tor((0, -rf(H / 2) - .002, z0 + H / 2), .07, .012, rib, (90, 0, 0), 32, 4, stretch=(1, .3, 1), ink=0)
    for z in (z0 - .015, z0 + H + .015): b.cyl((0, 0, z), .092, .04, M('#141016', 'plastic'), n=24)
    b.rod((0, 0, z0 + H + .03), (0, 0, z0 + H + .32), .004, rib, 6)
    b.tor((0, 0, z0 + H + .33), .018, .004, M('#8a8a90', 'metal'), (90, 0, 0), 12, 4)
    b.rod((0, 0, 0), (0, 0, z0 - .035), .006, M('#141016', 'plastic'), 6)
    if light: b.light((0, 0, z0 + H / 2), '#ff9a4a', 40, .15)
    return b.done(loc, yaw, scale, kind='street')

def street_sign(loc=(0, 0, 0), yaw=0., scale=1., col='#2a5ad8', seed=0, ink=1.):
    """pole with a blue direction plate (arrow), a red no-entry disc and a yellow warning diamond."""
    b = B('street_sign', .008, ink); pm = M('#9aa0ac', 'metal'); wm = M('#f4f4f4', 'cel')
    b.cyl((0, 0, 1.3), .03, 2.6, pm, n=12)
    for z in (1.15, 1.95): b.tor((0, 0, z), .032, .008, pm, n=16, m=4, ink=0)
    b.box((0, -.04, 2.32), (.7, .02, .42), M(col, 'cel'), bev=.01)
    b.box((0, -.051, 2.32), (.66, .002, .38), wm, ink=0)
    b.box((0, -.053, 2.32), (.63, .002, .35), M(col, 'cel'), ink=0)
    b.poly([(-.22, .03), (.08, .03), (.08, .1), (.22, 0), (.08, -.1), (.08, -.03), (-.22, -.03)], .004, wm, (0, -.056, 2.32), ink=0)
    b.cyl((0, -.04, 1.82), .25, .02, M('#d8202a', 'cel'), (90, 0, 0), n=40)
    b.box((0, -.052, 1.82), (.32, .004, .075), wm, ink=0)
    b.poly([(0, .2), (.2, 0), (0, -.2), (-.2, 0)], .02, M('#f2c814', 'cel'), (0, -.04, 1.32), bev=.01)
    b.box((0, -.052, 1.345), (.026, .004, .12), M('#141418', 'cel'), ink=0)
    b.cyl((0, -.052, 1.255), .015, .004, M('#141418', 'cel'), (90, 0, 0), n=12, ink=0)
    b.cyl((0, 0, .03), .07, .06, pm, n=16)
    return b.done(loc, yaw, scale, kind='street')

def traffic_light(state='red', loc=(0, 0, 0), yaw=0., scale=1., col='#7a8090', glow_s=8., light=True, seed=0, ink=1.):
    """pole + arm + horizontal 3-lamp head (green, yellow, red from left) with visors; `state` lamp glows;
    pedestrian head on the pole (red man for red/yellow, green otherwise)."""
    b = B('traffic_light', .01, ink); pm = M(col, 'metal'); hm = M('#2a2e38', 'plastic')
    b.cyl((0, 0, 1.75), .065, 3.5, pm, n=14)
    b.rod((0, 0, 3.3), (1.5, 0, 3.4), .045, pm, 10)
    b.box((1.2, -.05, 3.4), (1.0, .2, .34), hm, bev=.02)
    for i, (nm, on, off) in enumerate((('green', '#3affb0', '#0e3a2a'), ('yellow', '#ffcf2a', '#3a300e'), ('red', '#ff2a3a', '#3a0e12'))):
        x = .88 + i * .32; lit = nm == state
        b.cyl((x, -.155, 3.4), .12, .02, M(on, 'glow', glow_s) if lit else M(off, 'glass'), (90, 0, 0), n=24, ink=.004)
        b.cyl((x, -.2, 3.46), .14, .1, hm, (90, 0, 0), n=24, ink=.004).scale = (1, .45, 1)
        if lit and light: b.light((x, -.45, 3.4), on, 120, .15)
    b.box((.18, -.02, 2.3), (.24, .16, .5), hm, bev=.015)
    ped_red = state != 'green'
    for z, on, c in ((2.42, ped_red, '#ff3a2a'), (2.18, not ped_red, '#3affb0')):
        b.box((.18, -.105, z), (.18, .01, .2), M(c, 'glow', glow_s * .7) if on else M('#101216', 'glass'), ink=0)
    return b.done(loc, yaw, scale, kind='street')

def bicycle(loc=(0, 0, 0), yaw=0., scale=1., col='#2fa0c8', basket=True, seed=0, ink=1.):
    """step-through city bike (length along X): spoked wheels, curved down-tube frame, basket, rack, lamp."""
    b = B('bicycle', .004, ink); fm = M(col, 'metal'); km = M('#18181e', 'plastic'); sm = M('#c8ccd8', 'metal')
    for x in (-.52, .52):
        b.tor((x, 0, .34), .315, .028, km, (90, 0, 0), 40, 8)
        b.tor((x, 0, .34), .285, .01, sm, (90, 0, 0), 40, 6, ink=0)
        b.cyl((x, 0, .34), .025, .1, sm, (90, 0, 0), n=12)
        for k in range(14):
            a = 2 * math.pi * k / 14
            b.rod((x, (k % 2 - .5) * .06, .34), (x + math.cos(a) * .282, 0, .34 + math.sin(a) * .282), .0025, sm, 4, ink=0)
        b.tor((x, 0, .34), .34, .012, fm, (90, 0, 0), 40, 6, ink=0).data.transform(Matrix.Diagonal((1, 1, 1, 1)))
    Rh, BB, ST, HT, HB, Fh = (-.52, 0, .34), (-.06, 0, .3), (-.2, 0, .8), (.36, 0, .86), (.41, 0, .7), (.52, 0, .34)
    b.sweep(_bez(HB, (.12, 0, .3), BB, 12), _circle(.024, 10), fm, (0, 1, 0))
    for a_, c_ in ((Rh, BB), (Rh, ST), (BB, ST), (HB, HT)): b.rod(a_, c_, .016, fm, 10)
    for y in (-.05, .05): b.rod((.41, y * .6, .7), (.52, y, .34), .012, fm, 8)
    b.rod(HT, (.33, 0, 1.0), .015, sm, 8)
    b.sweep(_bez((.24, -.3, 1.02), (.4, 0, 1.0), (.24, .3, 1.02), 12), _circle(.012, 8), sm, (0, 0, 1))
    for y in (-.3, .3): b.rod((.24, y, 1.02), (.14, y * 1.05, 1.03), .016, km, 8)
    b.rod(ST, (-.23, 0, .9), .013, sm, 8)
    b.sph((-.24, 0, .92), (.12, .07, .04), km)
    b.cyl(BB, .09, .012, sm, (90, 0, 0), n=24)
    for d in (1, -1):
        e = (BB[0] + .1 * d, .07 * d, BB[2] - .12 * d)
        b.rod((BB[0], .04 * d, BB[2]), e, .009, sm, 6); b.box((e[0], e[1] + .03 * d, e[2]), (.1, .05, .02), km)
    b.box((-.48, 0, .76), (.34, .16, .015), sm)
    for x in (-.62, -.34): b.rod((x, 0, .76), (-.52, 0, .38), .007, sm, 6)
    if basket:
        b.box((.6, 0, .9), (.32, .38, .22), M('#3a3a44', 'metal'), bev=.01)
        b.box((.6, 0, .93), (.3, .36, .2), M('#121218', 'cel'), ink=0)
    b.cyl((.5, 0, .78), .03, .05, sm, (0, 90, 0), n=12)
    b.cyl((.53, 0, .78), .024, .005, M('#fff4c8', 'glow', 6.), (0, 90, 0), n=12, ink=0)
    return b.done(loc, yaw, scale, kind='street')

def car(loc=(0, 0, 0), yaw=0., scale=1., col=None, seed=0, lights=True, glow_s=6., ink=1.):
    """compact hatchback (front -Y, length 3.4 m): extruded profile body, glass cabin, wheels, glowing lights."""
    rr = random.Random(seed); col = col or rr.choice(['#e8e8ee', '#c8202a', '#2a4ab0', '#f0c030', '#2a2a32', '#6ab0a0'])
    b = B('car', .012, ink); bm = M(col, 'plastic', spec=.6); gm = M('#1a2a4a', 'glass'); dm = M('#1a1a20', 'plastic')
    sd = lambda pts: [(-u, v) for u, v in pts]
    b.poly(sd([(-1.7, .3), (1.7, .3), (1.73, .55), (1.62, .8), (.9, .9), (-1.62, .92), (-1.72, .62)]), 1.48, bm, axis='X', bev=.06)
    cab = [(.9, .88), (.35, 1.46), (-1.28, 1.5), (-1.6, .9)]
    b.poly(sd(cab), 1.36, bm, axis='X', bev=.05)
    cx = sum(p[0] for p in cab) / 4; cz = sum(p[1] for p in cab) / 4
    win = [(cx + (u - cx) * .84, cz + (v - cz) * .8 + .02) for u, v in cab]
    for x in (-.683, .683): b.poly(sd(win), .01, gm, (x, 0, 0), axis='X', ink=0)
    for x in (-.69, .69): b.box((x, .32, 1.17), (.02, .07, .52), bm, (-12, 0, 0), ink=0)
    for (a_, c_) in (((.86, .93), (.38, 1.42)), ((-1.3, 1.46), (-1.57, .96))):
        mid = ((a_[0] + c_[0]) / 2, (a_[1] + c_[1]) / 2); ln = math.hypot(c_[0] - a_[0], c_[1] - a_[1])
        ang = math.degrees(math.atan2(c_[1] - a_[1], c_[0] - a_[0])); nx, nz = math.cos(math.radians(ang - 90)), math.sin(math.radians(ang - 90))
        if a_[0] < 0: nx, nz = -nx, -nz
        b.box((0, -(mid[0] + nx * .012 * (1 if a_[0] > 0 else -1)), mid[1] + abs(nz) * .012), (1.2, ln * .86, .01), gm, (ang if a_[0] > 0 else -ang, 0, 0), ink=0)
    for x in (-.69, .69):
        for y in (-1.1, 1.1):
            b.cyl((x, y, .3), .3, .22, M('#141418', 'plastic'), (0, 90, 0), n=24)
            b.cyl((x * 1.165, y, .3), .17, .02, M('#c0c4cc', 'metal'), (0, 90, 0), n=20, ink=.006)
    b.box((0, -1.74, .38), (1.5, .1, .16), dm, bev=.03); b.box((0, 1.74, .38), (1.5, .1, .16), dm, bev=.03)
    b.box((0, -1.8, .4), (.4, .01, .11), M('#f4f4f4', 'cel'), ink=.004)
    for x in (-.52, .52):
        b.box((x, -1.69, .66), (.32, .06, .12), M('#fff6d8', 'glow', glow_s) if lights else M('#c8d0dc', 'glass'), bev=.02, ink=.006)
        b.box((x * 1.08, 1.72, .7), (.22, .04, .16), M('#ff2a3a', 'glow', glow_s * .6) if lights else M('#6a1018', 'glass'), ink=.006)
        b.box((x * 1.45, -.62, 1.0), (.14, .08, .09), bm, ink=.006)
    if lights:
        for x in (-.52, .52):
            l = b.light((x, -1.9, .66), '#fff0d0', 400, .1, 'SPOT'); l.data.spot_size = math.radians(60); l.rotation_euler = R((90, 0, 0))
    return b.done(loc, yaw, scale, kind='street')

def trash_bags(n=4, loc=(0, 0, 0), yaw=0., scale=1., col=None, seed=0, ink=1.):
    """lumpy tied garbage bags in a pile (glossy plastic), colours random per seed unless `col`."""
    rr = random.Random(seed); b = B('trash_bags', .006, ink)
    for i in range(n):
        c = col or rr.choice(['#22242c', '#22242c', '#3a6ad0', '#d8dce6', '#2a5a3a'])
        r = rr.uniform(.22, .32); a = rr.uniform(0, 6.28); d = 0 if i == 0 else rr.uniform(.25, .45)
        p = Vector((math.cos(a) * d, math.sin(a) * d, r * .8))
        o = C.prim('ico', p, mat=M(c, 'plastic', spec=.7, rim_amt=.35), subdivisions=3, radius=1)
        sx, sy, sz = rr.uniform(.9, 1.15) * r, rr.uniform(.85, 1.05) * r, rr.uniform(.75, 1.05) * r
        for v in o.data.vertices:
            q = v.co; k = 1 + .08 * math.sin(q.x * 7 + i) * math.cos(q.y * 6 + seed) + .05 * math.sin(q.z * 11)
            v.co = Vector((q.x * sx * k, q.y * sy * k, max(q.z, -.75) * sz * k))
        b.add(o, None, 80); p.z = r * .8 - .75 * sz
        top = Vector((p.x, p.y, r * .8 + sz * .92))
        b.cyl(top + Vector((0, 0, .04)), .03, .08, M(c, 'plastic', spec=.7), n=8, r2=.012)
        for s_ in (-1, 1): b.sph(top + Vector((s_ * .05, 0, .09)), (.05, .02, .03), M(c, 'plastic', spec=.7), (0, s_ * 30, 0))
    return b.done(loc, yaw, scale, kind='street')

def bench(loc=(0, 0, 0), yaw=0., scale=1., col='#9a6a3a', frame='#2a2c36', length=1.6, seed=0, ink=1.):
    """park bench: wooden seat + back slats on dark cast frames with armrests."""
    b = B('bench', .007, ink); wm = M(col, 'wood'); fm = M(frame, 'metal')
    for i, y in enumerate((-.2, -.1, 0, .1)): b.box((0, y, .45), (length, .085, .035), wm, bev=.006)
    for z in (.62, .74, .86): b.box((0, .2 + (z - .6) * .18, z), (length, .03, .085), wm, (-10, 0, 0), bev=.006)
    for x in (-length / 2 + .12, length / 2 - .12):
        b.rod((x, -.22, 0), (x, -.2, .43), .025, fm, 8)
        b.rod((x, .2, 0), (x, .17, .43), .025, fm, 8)
        b.rod((x, .17, .43), (x, .24, .93), .022, fm, 8)
        b.box((x, -.02, .43), (.05, .48, .04), fm)
        b.box((x, -.05, .64), (.06, .42, .04), fm, bev=.01)
        b.rod((x, -.24, .43), (x, -.24, .64), .018, fm, 8)
    return b.done(loc, yaw, scale, kind='street')

def stone_lantern(loc=(0, 0, 0), yaw=0., scale=1., col='#8a8a96', glow='#ffb05a', glow_s=4., light=True, seed=0, ink=1.):
    """garden stone lantern: stepped base, round post, hexagonal firebox with glowing windows, flared roof, jewel."""
    b = B('stone_lantern', .01, ink); sm = M(col, 'stone')
    b.lathe([(0, 0), (.32, 0), (.32, .1), (.24, .14), (.24, .18), (.12, .2), (0, .2)], sm, n=6, sm=0)
    b.cyl((0, 0, .55), .1, .7, sm, n=16)
    b.lathe([(0, .9), (.3, .9), (.3, 1.0), (0, 1.0)], sm, n=6, sm=0)
    b.cyl((0, 0, 1.17), .22, .34, sm, n=6, sm=0)
    for k in range(3):
        a = math.radians(90 + k * 60)
        b.box((math.cos(a) * -.19, math.sin(a) * -.19, 1.18), (.16, .02, .2), M(glow, 'glow', glow_s), (0, 0, k * 60), ink=0)
    b.lathe([(0, 1.34), (.46, 1.36), (.48, 1.4), (.2, 1.56), (0, 1.58)], sm, n=6, sm=0)
    b.sph((0, 0, 1.64), .07, sm); b.cyl((0, 0, 1.74), .05, .1, sm, n=8, r2=0)
    if light: b.light((0, -.35, 1.18), glow, 60, .15)
    return b.done(loc, yaw, scale, kind='street')

# ================================================================ INTERIOR
def gaming_pc(loc=(0, 0, 0), yaw=0., scale=1., col='#14141c', rgb=('#ff2a8a', '#2ad8ff', '#8a3aff'), glow_s=5., light=True, seed=0, ink=1.):
    """open-side tower: RGB front fans, lit GPU, RAM and CPU cooler ring visible through the left side."""
    b = B('gaming_pc', .005, ink); cm = M(col, 'plastic'); W, D, H = .22, .46, .5
    b.box((W / 2 - .005, 0, H / 2), (.01, D, H), cm)
    b.box((0, 0, H - .005), (W, D, .01), cm); b.box((0, 0, .015), (W, D, .03), cm)
    b.box((0, D / 2 - .005, H / 2), (W, .01, H), cm)
    b.box((0, -D / 2 + .006, H / 2), (W, .012, H), M('#1c1c26', 'plastic'))
    b.box((W / 2 - .02, 0, H / 2), (.004, D * .9, H * .88), M('#24242e', 'cel'), ink=0)
    for i, z in enumerate((.12, .25, .38)):
        c = rgb[i % len(rgb)]
        b.tor((0, -D / 2 - .002, z), .052, .007, M(c, 'glow', glow_s), (90, 0, 0), 24, 6, ink=0)
        b.cyl((0, -D / 2 - .002, z), .015, .006, M('#0c0c10', 'cel'), (90, 0, 0), n=12, ink=0)
        for k in range(5): b.box((0, -D / 2 - .003, z), (.085, .002, .016), M('#202028', 'cel'), (0, k * 36 + 10, 0), ink=0)
    b.box((-W / 2 + .004, -D / 2 + .004, H / 2), (.006, .006, H * .9), M(rgb[1], 'glow', glow_s), ink=0)
    b.box((.02, .02, .2), (.05, .3, .1), M('#2a2a34', 'plastic'))
    b.box((-.006, .02, .2), (.002, .28, .006), M(rgb[0], 'glow', glow_s), ink=0)
    for y in (-.06, .1): b.cyl((-.007, y, .2), .04, .004, M('#18181e', 'cel'), (0, 90, 0), n=16, ink=0)
    b.tor((0, .05, .37), .04, .006, M(rgb[2], 'glow', glow_s), (0, 90, 0), 24, 6, ink=0)
    for k in range(4): b.box((.03, -.07 + k * .012, .38), (.06, .006, .1), M(rgb[k % len(rgb)], 'glow', glow_s * .6), ink=0)
    b.cyl((.0, -D / 2 - .002, H - .03), .008, .004, M('#ffffff', 'glow', 6.), (90, 0, 0), n=10, ink=0)
    if light: b.light((-.05, 0, .3), rgb[2], 6, .05)
    return b.done(loc, yaw, scale, kind='interior')

def monitor(loc=(0, 0, 0), yaw=0., scale=1., col='#16161e', screen='#2a8cff', img=None, glow_s=2.5, width=.68, seed=0, ink=1.):
    """desk monitor on a stand; screen is a glowing UI layout, or the image file `img` (emissive)."""
    rr = random.Random(seed); b = B('monitor', .004, ink); cm = M(col, 'plastic'); w, h = width, width * .5625 + .02
    b.box((0, .05, .008), (.28, .2, .016), cm, bev=.004)
    b.box((0, .1, .2), (.05, .03, .38), cm, (-6, 0, 0))
    b.box((0, 0, .42), (w, .03, h), cm, bev=.006)
    sm = C.emissive_tex('screen', img, glow_s) if img else M(screen, 'glow', glow_s * .5)
    sc = b.box((0, -.0155, .42), (w - .02, .002, h - .02), sm, ink=0)
    if img:
        sc.data.uv_layers.new(); uv = sc.data.uv_layers[0].data
        for poly in sc.data.polygons:
            for li in poly.loop_indices:
                co = sc.data.vertices[sc.data.loops[li].vertex_index].co
                uv[li].uv = (.5 - co.x / (w - .02), co.z / (h - .02) + .5)
    else:
        bw, bh = w - .02, h - .02
        b.box((-bw * .14, -.0168, .42 + bh * .06), (bw * .66, .001, bh * .76), M(rr.choice(['#ff4a8a', '#ffb03a', '#3affc0']), 'glow', glow_s * .45), ink=0)
        for k in range(6):
            b.box((bw * .36, -.0168, .42 + bh * .38 - k * bh * .13), (bw * .22 * rr.uniform(.5, 1), .001, bh * .06), M('#f0f4ff', 'glow', glow_s * .6), ink=0)
        b.box((-bw * .14, -.0168, .42 - bh * .4), (bw * .66, .001, bh * .07), M('#101828', 'cel'), ink=0)
    b.light((0, -.4, .42), screen, 15, .2)
    return b.done(loc, yaw, scale, kind='interior')

def microphone(loc=(0, 0, 0), yaw=0., scale=1., col='#1c1c24', accent='#c9a24a', glow='#ff3a3a', glow_s=6., seed=0, ink=1.):
    """streaming condenser mic on a weighted base with boom arm, shock mount, pop filter and on-air LED."""
    b = B('microphone', .0035, ink); cm = M(col, 'metal'); am = M(accent, 'metal')
    b.cyl((0, 0, .012), .09, .024, cm, n=24)
    b.rod((0, 0, .02), (0, 0, .24), .008, cm, 8)
    b.rod((0, 0, .24), (0, -.14, .45), .007, cm, 8); b.rod((0, -.14, .45), (0, -.3, .44), .007, cm, 8)
    b.sph((0, 0, .24), .013, am); b.sph((0, -.14, .45), .013, am)
    mx, my, mz = 0, -.33, .36
    b.rod((0, -.3, .44), (mx, my, mz + .1), .006, cm, 8)
    b.tor((mx, my, mz + .02), .045, .004, am, (0, 0, 0), 24, 6)
    b.tor((mx, my, mz - .04), .045, .004, am, (0, 0, 0), 24, 6)
    b.lathe([(0, -.08), (.024, -.08), (.028, -.06), (.028, .02), (.03, .03)], cm, (mx, my, mz), n=20)
    b.lathe([(.03, .03), (.031, .07), (.024, .1), (0, .108)], M('#9aa0ae', 'metal', spec=.5), (mx, my, mz), n=20)
    for z in (.045, .07, .09): b.tor((mx, my, mz + z), .03 - (z - .045) * .12, .0018, cm, n=20, m=4, ink=0)
    b.sph((mx, my - .029, mz), .005, M(glow, 'glow', glow_s), ink=0)
    b.cyl((mx, my - .1, mz + .06), .065, .003, M('#24242e', 'cel', rim_amt=.3), (90, 0, 0), n=32)
    b.tor((mx, my - .1, mz + .06), .065, .004, cm, (90, 0, 0), 32, 6)
    b.sweep(_bez((mx, my - .1, mz - .005), (0, -.3, .3), (0, -.22, .44), 10), _circle(.003, 6), cm, (1, 0, 0), ink=0)
    return b.done(loc, yaw, scale, kind='interior')

def ring_light(loc=(0, 0, 0), yaw=0., scale=1., col='#202028', light='#fff2e0', glow_s=5., seed=0, ink=1.):
    """LED ring light on a tripod with a phone holder in the middle."""
    b = B('ring_light', .006, ink); cm = M(col, 'metal'); z = 1.62
    for k in range(3):
        a = 2 * math.pi * k / 3 + .4
        b.rod((0, 0, .65), (math.cos(a) * .38, math.sin(a) * .38, 0), .012, cm, 8)
        b.rod((0, 0, .45), (math.cos(a) * .17, math.sin(a) * .17, .34), .006, cm, 6)
    b.rod((0, 0, .62), (0, 0, z - .24), .016, cm, 10); b.rod((0, 0, .3), (0, 0, .7), .022, cm, 10)
    b.tor((0, 0, z), .24, .03, cm, (90, 0, 0), 48, 8)
    b.tor((0, -.018, z), .24, .02, M(light, 'glow', glow_s), (90, 0, 0), 48, 8, ink=0)
    b.rod((-.21, 0, z), (.21, 0, z), .006, cm, 6)
    b.box((0, -.02, z), (.075, .01, .15), M('#101014', 'plastic'), bev=.006)
    b.box((0, -.026, z), (.065, .001, .135), M('#8ac8ff', 'glow', 1.5), ink=0)
    b.light((0, -.5, z), light, 120, .25)
    return b.done(loc, yaw, scale, kind='interior')

def desk(loc=(0, 0, 0), yaw=0., scale=1., col='#1e1e26', led='#ff2a8a', width=1.4, dressed=True, glow_s=5., seed=0, ink=1.):
    """gaming desk with LED strip under the front edge; dressed=True adds pad, backlit keyboard and mouse."""
    rr = random.Random(seed); b = B('desk', .006, ink); cm = M(col, 'plastic'); mm = M('#2a2a34', 'metal')
    b.box((0, 0, .75), (width, .7, .03), cm, bev=.005)
    for x in (-width / 2 + .1, width / 2 - .1):
        b.box((x, 0, .37), (.06, .06, .72), mm); b.box((x, 0, .015), (.07, .62, .03), mm)
        b.box((x, 0, .72), (.06, .58, .03), mm)
    b.box((0, 0, .5), (width - .2, .04, .06), mm)
    b.box((0, -.352, .733), (width - .04, .008, .01), M(led, 'glow', glow_s), ink=0)
    b.light((0, -.5, .65), led, 25, .3)
    if dressed:
        b.box((0, -.15, .768), (.8, .34, .004), M('#121218', 'cloth'), ink=.002)
        b.box((-.1, -.15, .78), (.44, .14, .022), M('#1a1a20', 'plastic'), bev=.003, ink=.002)
        b.box((-.1, -.15, .789), (.43, .13, .004), M(led, 'glow', 2.), ink=0)
        for r_ in range(4):
            for k in range(15):
                b.box((-.1 - .2 + k * .0285, -.205 + r_ * .03, .794), (.023, .024, .008), M('#16161c', 'plastic'), ink=0)
        b.sph((.24, -.14, .785), (.03, .05, .018), M('#1a1a20', 'plastic'), ink=.002)
        b.box((.24, -.17, .801), (.004, .02, .002), M(led, 'glow', glow_s), ink=0)
    return b.done(loc, yaw, scale, kind='interior')

def gaming_chair(loc=(0, 0, 0), yaw=0., scale=1., col='#1a1a22', accent='#e0283a', seed=0, ink=1.):
    """racing-style gaming chair: winged backrest with accent stripes, head + lumbar pillows, armrests, 5-star base."""
    b = B('gaming_chair', .006, ink); cm = M(col, 'cloth'); am = M(accent, 'cloth'); km = M('#16161c', 'plastic')
    b.box((0, 0, .5), (.52, .52, .1), cm, bev=.03)
    for x in (-.24, .24): b.box((x, 0, .55), (.07, .5, .06), am, bev=.02)
    back = [(-.25, 0), (.25, 0), (.29, .3), (.22, .42), (.2, .78), (.14, .86), (-.14, .86), (-.2, .78), (-.22, .42), (-.29, .3)]
    i0 = b.mark()
    b.poly(back, .1, cm, bev=.03)
    for x in (-.13, .13): b.poly([(x - .03, .05), (x + .03, .05), (x + .03, .8), (x - .03, .8)], .02, am, (0, -.055, 0), ink=.003)
    b.box((0, -.07, .76), (.26, .08, .12), am, bev=.04)
    b.box((0, -.07, .2), (.3, .08, .13), cm, bev=.04)
    b.xform(i0, _mtx((0, .26, .55), (-10, 0, 0)))
    for x in (-.3, .3):
        b.box((x, .02, .6), (.04, .06, .2), km); b.box((x, -.02, .71), (.08, .26, .03), km, bev=.01)
    b.cyl((0, 0, .3), .03, .34, M('#8a8e9a', 'metal'), n=12)
    b.cyl((0, 0, .2), .045, .14, km, n=12)
    for k in range(5):
        a = 2 * math.pi * k / 5
        e = (math.cos(a) * .32, math.sin(a) * .32, .07)
        b.rod((0, 0, .12), e, .022, km, 8); b.sph((e[0], e[1], .035), .035, km)
    return b.done(loc, yaw, scale, kind='interior')

def bookshelf(loc=(0, 0, 0), yaw=0., scale=1., col='#6a4630', width=.9, height=1.8, shelves=5, seed=0, ink=1.):
    """open bookshelf filled with random books (some leaning), small boxes and a potted plant."""
    rr = random.Random(seed); b = B('bookshelf', .006, ink); wm = M(col, 'wood'); D = .3
    for x in (-width / 2, width / 2): b.box((x, 0, height / 2), (.03, D, height), wm)
    b.box((0, D / 2 - .005, height / 2), (width, .01, height), M(col, 'wood', shade_amt=.75), ink=0)
    gap = (height - .06) / shelves
    pal = ['#c8303a', '#2a5ab0', '#e8c040', '#30a070', '#f0ece0', '#6a3a8a', '#1a1a22', '#e07a30', '#4ab0d0', '#b04a6a']
    for s_ in range(shelves + 1):
        z = .03 + s_ * gap; b.box((0, 0, z), (width, D, .025), wm)
        if s_ == shelves: break
        x = -width / 2 + .03
        while x < width / 2 - .06:
            if rr.random() < .08:
                if rr.random() < .5:
                    b.cyl((x + .06, -.02, z + .05), .045, .08, M('#c86a3a', 'stone'), n=12)
                    b.sph((x + .06, -.02, z + .14), (.07, .06, .06), M('#3aa04a', 'cloth'))
                else: b.box((x + .05, -.03, z + .05), (.1, .12, .08), M(rr.choice(pal), 'cel'), bev=.004, ink=.003)
                x += .14; continue
            bw = rr.uniform(.022, .05); bh = rr.uniform(.6, .9) * (gap - .03); bd = rr.uniform(.18, .25)
            lean = 12 if rr.random() < .07 else 0
            c = rr.choice(pal)
            b.box((x + bw / 2, -D / 2 + bd / 2 + .01, z + .012 + bh / 2), (bw, bd, bh), M(c, 'cel'), (0, lean, 0), bev=.002, ink=.003)
            if rr.random() < .4: b.box((x + bw / 2, -D / 2 + .008, z + .012 + bh * .8), (bw + .001, .002, .01), M('#e8c870', 'metal'), (0, lean, 0), ink=0)
            x += bw + (.012 if lean else .001)
    return b.done(loc, yaw, scale, kind='interior')

def futon(loc=(0, 0, 0), yaw=0., scale=1., col='#ecebf4', duvet='#4a6ad0', pillow='#f0d8b0', tatami=True, seed=0, ink=1.):
    """floor bed: tatami mats with dark borders, mattress, half-folded patterned duvet and a pillow (head at +Y)."""
    rr = random.Random(seed); b = B('futon', .008, ink); dm = M(duvet, 'cloth')
    if tatami:
        for x in (-.46, .46):
            b.box((x, 0, .025), (.9, 1.8, .05), M('#b8b070', 'cloth'), ink=.004)
            for y in (-.44, .44): b.box((x + y, 0, .051), (.035, 1.8, .003), M('#1f3a2a', 'cloth'), ink=0)
    z0 = .05 if tatami else 0
    b.box((0, .05, z0 + .045), (1.0, 2.0, .09), M(col, 'cloth'), bev=.035)
    b.box((0, -.25, z0 + .13), (1.06, 1.3, .09), dm, bev=.04)
    b.box((0, .32, z0 + .21), (1.04, .28, .08), dm, (0, 0, 0), bev=.035)
    lt = M(rr.choice(['#f4f0e0', '#ffd860', '#ff9ab0']), 'cloth')
    for i in range(6):
        for j in range(4):
            if (i + j) % 2: continue
            b.poly([(0, .06), (.05, 0), (0, -.06), (-.05, 0)], .004, lt, (-.38 + j * .25, -.8 + i * .22, z0 + .176), axis='Z', ink=0)
    b.box((0, .78, z0 + .14), (.52, .3, .1), M(pillow, 'cloth'), bev=.045)
    return b.done(loc, yaw, scale, kind='interior')

# ================================================================ FANTASY
def talisman(n=3, loc=(0, 0, 0), yaw=0., scale=1., col='#efe4c4', ink_col='#c0141e', glow=None, glow_s=4., seed=0, ink=1.):
    """paper charms with abstract, randomly generated brush glyphs (no real text) hanging from a cord;
    glow='#..' makes the glyphs shine."""
    rr = random.Random(seed); b = B('talisman', .0025, ink); pm = M(col, 'paper'); gm = _glow_or(ink_col, glow, glow_s, 'cel') if glow else M(ink_col, 'cel')
    W, H = .085, .27; sp = .13; top = 1.0
    b.sweep(_bez((-sp * (n - 1) / 2 - .08, 0, top + .03), (0, 0, top - .03), (sp * (n - 1) / 2 + .08, 0, top + .03), 16), _circle(.004, 6), M('#f4f0e8', 'cloth'), (0, 1, 0))
    for i in range(n):
        i0 = b.mark(); bend = rr.uniform(-.015, .015)
        b.sweep([(0, bend * math.sin(math.pi * t / 11), -H * t / 11) for t in range(12)], [(-W / 2, -.0008), (W / 2, -.0008), (W / 2, .0008), (-W / 2, .0008)], pm, (1, 0, 0), sm=0)
        y = -.0025
        for x in (-W / 2 + .008, W / 2 - .008): b.box((x, y, -H / 2), (.003, .001, H - .02), gm, ink=0)
        b.box((0, y, -.012), (W - .012, .001, .004), gm, ink=0)
        b.tor((0, y, -.05), .022, .0025, gm, (90, 0, 0), 24, 4, ink=0)
        b.box((0, y, -.05), (.003, .001, .03), gm, (0, rr.choice((0, 45)), 0), ink=0)
        z = -.09
        while z > -H + .03:
            ln = rr.uniform(.02, .055); ang = rr.choice((0, 0, 90, 30, -30, 60))
            b.box((rr.uniform(-.015, .015), y, z), (ln, .001, rr.uniform(.003, .006)), gm, (0, ang, 0), ink=0)
            z -= rr.uniform(.015, .03)
        b.box((0, y, -H + .03), (.03, .001, .03), M('#d03a20', 'cel'), ink=0)
        b.xform(i0, _mtx(((i - (n - 1) / 2) * sp, 0, top - .015 + .03 * abs(i - (n - 1) / 2) / max(1, n) - .01), (0, rr.uniform(-6, 6), rr.uniform(-10, 10))))
    for x in (-sp * (n - 1) / 2 - .08, sp * (n - 1) / 2 + .08): b.rod((x, 0, 0), (x, 0, top + .05), .008, M('#5a3a2a', 'wood'), 8)
    return b.done(loc, yaw, scale, kind='fantasy')

def mask(style='oni', loc=(0, 0, 0), yaw=0., scale=1., col=None, glow=None, glow_s=5., seed=0, ink=1.):
    """face masks (original designs): 'oni' horned red demon, 'crow' black beaked mask, 'white' painted smile mask."""
    rr = random.Random(seed)
    base = col or {'oni': '#c8242a', 'crow': '#1e1e28', 'white': '#f4f0ea'}[style]
    b = B('mask_' + style, .004, ink); a, bb, c = .085, .06, .112; z0 = .2
    o = C.prim('sphere', (0, 0, z0), mat=M(base, 'cel', spec=.4 if style != 'white' else 0.), segments=32, ring_count=16, radius=1)
    o.data.transform(Matrix.Diagonal((a, bb, c, 1)))
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > .012], context='VERTS'); bm.to_mesh(o.data); bm.free()
    so = o.modifiers.new('th', 'SOLIDIFY'); so.thickness = .006
    b.add(o, None, 80)
    def surf(x, z, d=.002):
        k = max(0., 1 - (x / a) ** 2 - ((z - z0) / c) ** 2); return (x, -bb * math.sqrt(k) - d, z)
    def patch(pts, x, z, m, rz=0, depth=.003):
        p = surf(x, z, .001); tilt = math.degrees(math.asin(max(-1, min(1, x / a)))) * .8
        lift = -math.degrees(math.asin(max(-1, min(1, (z - z0) / c)))) * .8
        return b.poly(pts, depth, m, p, (lift, -rz, tilt), ink=0)
    dk = M('#0c0a10', 'cel'); eye = M(glow, 'glow', glow_s) if glow else dk
    if style == 'oni':
        gm = M('#e8c050', 'metal')
        for s_ in (-1, 1):
            patch(_circle(.018, 20, .011), s_ * .033, z0 + .022, gm, s_ * 10)
            patch(_circle(.012, 20, .007), s_ * .033, z0 + .022, eye, s_ * 10, .006)
            patch([(-.03, .006), (.03, .012), (.03, -.004), (-.03, -.006)], s_ * .033, z0 + .05, dk, s_ * -18)
            path = [(s_ * (.04 + .03 * t * t), -.02 + .01 * t, z0 + .085 + .09 * t) for t in (i / 9 for i in range(10))]
            b.sweep(path, lambda t: _circle(.014 * (1 - t) + .002, 10), M('#f0e6cc', 'cel'), (1, 0, 0))
            b.cyl(surf(s_ * .03, z0 - .06, .004), .006, .028, M('#f8f4ea', 'cel'), (0, 0, 0), n=6, r2=0).rotation_euler = R((180, 0, 0))
        patch([(-.04, 0), (0, -.016), (.04, 0), (0, -.008)], 0, z0 - .052, dk)
        patch([(-.01, .012), (.01, .012), (.008, -.01), (-.008, -.01)], 0, z0 - .005, M('#a01a20', 'cel', shade_amt=.7))
    elif style == 'crow':
        for s_ in (-1, 1):
            patch(_circle(.022, 20, .012), s_ * .032, z0 + .02, M('#d0202a', 'cel'), s_ * -15)
            patch(_circle(.013, 20, .008), s_ * .032, z0 + .02, eye if glow else M('#f2e8a0', 'glow', 2.), s_ * -15, .006)
        bk = b.lathe([(0, 0), (.026, .0), (.018, .07), (0, .13)], M('#e0a020', 'cel', spec=.4), surf(0, z0 - .02, -.004), (90, 0, 0), 16)
        bk.rotation_euler = R((70, 0, 0))
        for k in range(5):
            b.cyl((-.04 + k * .02, .0, z0 + c + .01), .012, .07, M('#2a2a3a', 'cel'), (rr.uniform(-25, -10), (k - 2) * 15, 0), n=6, r2=0)
    else:
        rm, im = M('#d0202a', 'cel'), M('#2a2a6a', 'cel')
        for s_ in (-1, 1):
            patch([(-.016, -.002), (0, .006), (.016, -.002), (0, .001)], s_ * .032, z0 + .018, dk, s_ * 8)
            pts = [(s_ * (.025 + .04 * t), -.03 + .01 * t, z0 + .055 + .02 * math.sin(t * 3)) for t in (i / 9 for i in range(10))]
            b.sweep([surf(p[0], p[2], .003) for p in pts], _circle(.0025, 6), rm, (0, 1, 0), ink=0)
            patch(_circle(.012, 16), s_ * .05, z0 - .03, M('#f08a9a', 'cel'))
        mouth = [(.04 * math.cos(t), -.018 * math.sin(t) - .005) for t in (math.pi * i / 12 for i in range(13))]
        patch(mouth + [(-.03, -.002), (.03, -.002)][::-1][:0], 0, z0 - .045, im)
        patch(_circle(.009, 12), 0, z0 + .07, rm)
    for s_ in (-1, 1): b.tor((s_ * .082, -.005, z0 + .01), .008, .0025, M('#c8202a', 'cloth'), (0, 90, 0), 12, 4, ink=0)
    return b.done(loc, yaw, scale, kind='fantasy')

def suzu_bells(n=3, loc=(0, 0, 0), yaw=0., scale=1., col='#d8b04a', cord='#c8202a', glow=None, glow_s=3., seed=0, ink=1.):
    """cluster of round shrine bells with slits on a red cord with a top bow and tassels."""
    rr = random.Random(seed); b = B('suzu_bells', .003, ink); gm = M(col, 'metal', spec=1.); cm = M(cord, 'cloth')
    top = .62
    b.sweep([(0, 0, top + .25 * i / 7) for i in range(8)], _circle(.006, 8), cm, (1, 0, 0))
    for s_ in (-1, 1): b.tor((s_ * .03, 0, top + .27), .03, .007, cm, (90, 0, 0), 16, 6, stretch=(1, 1, .6))
    for i in range(n):
        a = 2 * math.pi * i / n + .3; x, y = math.cos(a) * .05, math.sin(a) * .05; z = top - .1 - rr.uniform(0, .06)
        b.rod((0, 0, top), (x, y, z + .05), .004, cm, 6)
        b.sph((x, y, z), .045, gm, seg=24, ring=12)
        b.tor((x, y, z), .045, .003, M('#7a5a1a', 'metal'), n=24, m=4, ink=0)
        b.box((x, y - .03, z - .028), (.035, .02, .006), M('#1a1208', 'cel'), (35, 0, 0), ink=0)
        b.tor((x, y, z + .05), .01, .003, gm, (90, 0, 0), 10, 4, ink=0)
        if glow: b.sph((x, y, z), .03, M(glow, 'glow', glow_s), ink=0)
    b.rod((0, 0, top), (0, 0, top - .34), .006, cm, 6)
    b.lathe([(.006, top - .32), (.02, top - .36), (.035, top - .5), (0, top - .5)], cm, n=16)
    return b.done(loc, yaw, scale, kind='fantasy')

def temple_bell(loc=(0, 0, 0), yaw=0., scale=1., col='#4a6a5a', frame='#5a3a2a', glow=None, glow_s=3., seed=0, ink=1.):
    """large bronze temple bell with boss grid and bands, hung in a wooden frame with a striking log."""
    b = B('temple_bell', .01, ink); bm = M(col, 'metal', spec=.4, shade='#1a2a30'); wm = M(frame, 'wood')
    z0, H = .55, .95
    b.lathe([(.34, z0), (.36, z0 + .03), (.33, z0 + .1), (.3, z0 + .5), (.29, z0 + .85), (.22, z0 + H), (0, z0 + H + .02)], bm, n=40)
    for z in (z0 + .1, z0 + .45, z0 + .5): b.tor((0, 0, z), .325 - (z - z0) * .06, .012, bm, n=40, m=6, ink=0)
    for q in range(4):
        a0 = q * math.pi / 2
        for r_ in range(3):
            for c_ in range(3):
                a = a0 + (c_ - 1) * .18; z = z0 + .58 + r_ * .08
                rr_ = .3 - (z - z0 - .5) * .2
                b.sph((math.cos(a) * rr_, math.sin(a) * rr_, z), .018, bm, seg=8, ring=6, ink=0)
        b.box((math.cos(a0 + math.pi / 4) * .3, math.sin(a0 + math.pi / 4) * .3, z0 + .68), (.02, .02, .34), bm, (0, 0, math.degrees(a0 + math.pi / 4)), ink=0)
    b.cyl((0, -.335, z0 + .2), .045, .02, bm, (90, 0, 0), n=16, ink=.004)
    if glow: b.tor((0, 0, z0 + .45), .33, .006, M(glow, 'glow', glow_s), n=40, m=4, ink=0)
    b.tor((0, 0, z0 + H + .08), .07, .02, bm, (90, 0, 0), 20, 6)
    for x in (-.65, .65): b.box((x, 0, 1.0), (.12, .12, 2.0), wm, bev=.01)
    b.box((0, 0, 2.02), (1.6, .14, .14), wm, bev=.01)
    b.box((0, 0, 2.14), (1.75, .3, .08), wm, bev=.01)
    b.rod((0, 0, 1.95), (0, 0, z0 + H + .08), .012, M('#c8a050', 'cloth'), 6)
    for x in (-.15, .45): b.rod((x, -.5, 1.95), (x, -.5, .78), .006, M('#c8a050', 'cloth'), 6)
    b.cyl((.15, -.5, .75), .06, .75, M('#a07a50', 'wood'), (0, 90, 0), n=12)
    return b.done(loc, yaw, scale, kind='fantasy')

def candles(n=5, loc=(0, 0, 0), yaw=0., scale=1., col='#f2ead8', flame='#ffb040', glow_s=6., light=True, seed=0, ink=1.):
    """cluster of melted candles with drips, wicks and two-layer glowing flames on a dark tray."""
    rr = random.Random(seed); b = B('candles', .003, ink); wm = M(col, 'cel', shade='#8a6a70', shade_amt=.4)
    b.lathe([(0, 0), (.16, 0), (.17, .015), (.155, .02), (0, .02)], M('#2a2230', 'metal'), n=32)
    for i in range(n):
        a = 2 * math.pi * i / n + rr.uniform(-.3, .3); d = 0 if i == 0 else rr.uniform(.06, .11)
        x, y = math.cos(a) * d, math.sin(a) * d; r = rr.uniform(.018, .03); h = rr.uniform(.07, .24) if i else .26
        b.lathe([(r * 1.4, .02), (r, .03), (r, .02 + h), (r * .7, .02 + h - .004), (0, .02 + h - .006)], wm, (x, y, 0), n=16)
        for k in range(rr.randint(1, 3)):
            aa = rr.uniform(0, 6.28); dl = rr.uniform(.015, .045)
            b.sph((x + math.cos(aa) * r, y + math.sin(aa) * r, .02 + h - dl / 2), (.007, .007, dl / 2), wm, ink=0)
        top = .02 + h
        b.rod((x, y, top - .006), (x, y, top + .012), .0015, M('#1a1414', 'cel'), 4, ink=0)
        b.lathe([(0, 0), (.011, .012), (.008, .028), (0, .045)], M(flame, 'glow', glow_s), (x, y, top + .004), n=12, ink=0)
        b.lathe([(0, 0), (.005, .008), (.004, .016), (0, .024)], M('#fff8e0', 'glow', glow_s * 1.5), (x, y, top + .004), n=10, ink=0)
    if light: b.light((0, 0, .32), flame, 20, .08)
    return b.done(loc, yaw, scale, kind='fantasy')

def gate(loc=(0, 0, 0), yaw=0., scale=1., col='#d23a20', top='#1a1416', width=3.2, height=3.6, rope=True, glow=None, glow_s=3., seed=0, ink=1.):
    """shrine-style gate (generic architecture, original proportions): leaning pillars on black bases, tie beam,
    up-curved black top beam over a red one, centre plaque, optional rope with zig-zag paper streamers."""
    b = B('gate', .03, ink); rm = M(col, 'wood', spec=.25); bm = M(top, 'wood')
    hw = width / 2
    for s_ in (-1, 1):
        b.rod((s_ * hw, 0, 0), (s_ * (hw - .08), 0, height), .16, rm, 20, r2=.14)
        b.cyl((s_ * hw, 0, .18), .2, .36, bm, n=20)
    L = width + 1.4
    def beam(zc, lift, hgt, dep, m, pw=2.4):
        path = [(L * (i / 20 - .5), 0, zc + lift * abs(2 * i / 20 - 1) ** pw) for i in range(21)]
        return b.sweep(path, lambda t: [(-hgt / 2, -dep / 2), (-hgt / 2, dep / 2), (hgt / 2, dep / 2 * .9), (hgt / 2, -dep / 2 * .9)], m, (0, 0, 1), sm=0)
    beam(height + .12, .16, .18, .34, rm)
    beam(height + .3, .22, .16, .42, bm)
    b.box((0, 0, height - .55), (width + .9, .14, .22), rm)
    b.box((0, 0, height - .2), (.18, .12, .5), rm)
    b.box((0, -.07, height - .2), (.5, .05, .62), M('#d6b25a', 'metal'))
    b.box((0, -.09, height - .2), (.42, .03, .54), bm, ink=0)
    if rope:
        pts = _bez((-hw + .1, -.12, height - .8), (0, -.12, height - 1.35), (hw - .1, -.12, height - .8), 24)
        b.sweep(pts, lambda t: _circle(.06 + .03 * math.sin(math.pi * t), 10), M('#d8c48a', 'cloth'), (0, 0, 1))
        pm = _glow_or('#f8f6f0', glow, glow_s, 'paper') if glow else M('#f8f6f0', 'paper')
        for t in (.2, .4, .6, .8):
            p = pts[int(t * 23)]; zz = p[2] - .05
            zig = [(-.05, 0), (.05, 0), (.05, -.12), (.1, -.12), (.1, -.26), (.15, -.26), (.15, -.4), (.05, -.4), (.05, -.26), (0, -.26), (0, -.12), (-.05, -.12)]
            b.poly(zig, .006, pm, (p[0] - .05, -.2, zz), ink=.006)
    return b.done(loc, yaw, scale, kind='fantasy')

def wagasa(loc=(0, 0, 0), yaw=0., scale=1., col='#c8243a', ring='#f4f0e6', seed=0, ink=1.):
    """open oil-paper umbrella with a ring-band pattern, ribs and wrapped handle; pivot at the handle end."""
    b = B('wagasa', .005, ink); h = .85; R0 = .55
    prof = [(R0 * i / 10, h + .22 * (1 - (i / 10) ** 1.6)) for i in range(11)]
    b.lathe(prof, None, n=40, caps=False, mats=[M(col, 'paper'), M(ring, 'paper')], fmat=lambda i, j: 1 if i in (3, 4) else 0)
    b.lathe([(R0, h), (R0 * .95, h - .004)] + [(R0 * (1 - i / 10), h + .22 * (1 - (1 - i / 10) ** 1.6) - .004) for i in range(1, 11)],
            M('#e8d8b0', 'paper', shade_amt=.6), n=40, caps=False, ink=0)
    for k in range(20):
        a = 2 * math.pi * k / 20
        b.rod((0, 0, h - .25), (math.cos(a) * R0 * .5, math.sin(a) * R0 * .5, h + .07), .003, M('#8a5a3a', 'wood'), 4, ink=0)
    b.rod((0, 0, .0), (0, 0, h + .26), .012, M('#8a5a3a', 'wood'), 8)
    b.cyl((0, 0, h - .25), .02, .04, M('#3a2a20', 'wood'), n=10)
    b.cyl((0, 0, .1), .016, .2, M('#1a1418', 'cloth'), n=10)
    b.cyl((0, 0, h + .26), .035, .04, M(col, 'paper'), n=16)
    return b.done(loc, yaw, scale, kind='fantasy', tilt=-12.)

# ================================================================ registry
PROPS, CATEGORY = {}, {}
def _reg(cat, name, fn):
    PROPS[name] = fn; CATEGORY[name] = cat
for _i, (_n, _k) in enumerate(KATANAS):
    _reg('weapon', 'katana_' + _n, (lambda i: lambda **kw: katana(i, **kw))(_i))
for _n, _f in (('war_hammer', war_hammer), ('spear', spear), ('scythe', scythe), ('chain', chain), ('kunai', kunai),
               ('throwing_knives', throwing_knives), ('shuriken', shuriken),
               ('shield_round', lambda **kw: shield('round', **kw)), ('shield_kite', lambda **kw: shield('kite', **kw))):
    _reg('weapon', _n, _f)
for _n, _f in (('vending_machine', vending_machine), ('paper_lantern', paper_lantern), ('street_sign', street_sign),
               ('traffic_light', traffic_light), ('bicycle', bicycle), ('car', car), ('trash_bags', trash_bags),
               ('bench', bench), ('stone_lantern', stone_lantern)):
    _reg('street', _n, _f)
for _n, _f in (('gaming_pc', gaming_pc), ('monitor', monitor), ('microphone', microphone), ('ring_light', ring_light),
               ('desk', desk), ('gaming_chair', gaming_chair), ('bookshelf', bookshelf), ('futon', futon)):
    _reg('interior', _n, _f)
for _n, _f in (('talisman', talisman), ('mask_oni', lambda **kw: mask('oni', **kw)), ('mask_crow', lambda **kw: mask('crow', **kw)),
               ('mask_white', lambda **kw: mask('white', **kw)), ('suzu_bells', suzu_bells), ('temple_bell', temple_bell),
               ('candles', candles), ('gate', gate), ('wagasa', wagasa)):
    _reg('fantasy', _n, _f)

def build(name, **kw):
    return PROPS[name](**kw)

# ================================================================ preview / contact sheet
def bloom(strength=.6, threshold=1., size=6):
    """compositor bloom (Blender 5.x node-group compositor) so emissive parts glow."""
    sc = bpy.context.scene
    ng = bpy.data.node_groups.new('ak3_comp', 'CompositorNodeTree'); sc.compositing_node_group = ng
    N = ng.nodes; rl = N.new('CompositorNodeRLayers'); g = N.new('CompositorNodeGlare')
    out = N.new('NodeGroupOutput'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    g.inputs['Type'].default_value = 'Bloom'; g.inputs['Threshold'].default_value = threshold
    g.inputs['Strength'].default_value = strength; g.inputs['Size'].default_value = size / 10 if size > 1 else size
    ng.links.new(rl.outputs['Image'], g.inputs['Image']); ng.links.new(g.outputs[0], out.inputs[0])
    return ng

def _bbox(root):
    pts = []
    for o in root.children_recursive:
        if o.type == 'MESH': pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    return pts

def stage(root, view=(-.55, -1., .38), tile=(400, 400), label=None, ground='#161a2c'):
    """night studio around a built prop: ground, cool key, warm rim, blue fill, ortho camera framing the prop."""
    bpy.context.view_layer.update()
    tilt = root.get('ak3_tilt', 0.)
    if tilt: root.rotation_euler.y = math.radians(tilt); bpy.context.view_layer.update()
    pts = _bbox(root); mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    root.location.z -= mn.z; bpy.context.view_layer.update()
    pts = _bbox(root); ctr = sum(pts, Vector()) / len(pts); size = (mx - mn).length
    C.prim('cyl', (ctr.x, ctr.y, -.001), (size * 3, size * 3, .001), mat=M(ground, 'stone', rim_amt=0.), vertices=48)
    C.sun((.5, .9, -.75), '#dfe6ff', 3.2)
    C.point(ctr + Vector((size * .9, size * 1.1, size * .9)), '#ff9a5a', 90 * size * size, .2 * size)
    C.point(ctr + Vector((-size * 1.2, -size * .2, size * .3)), '#5a7aff', 40 * size * size, .3 * size)
    d = Vector(view).normalized(); cam = C.camera(ctr + d * size * 4, ctr, 50)
    cam.data.type = 'ORTHO'; cam.data.clip_end = size * 20; bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted(); q = [inv @ p for p in pts]
    w = max(p.x for p in q) - min(p.x for p in q); h = max(p.y for p in q) - min(p.y for p in q)
    os_ = max(w, h / .78) * 1.12; cam.data.ortho_scale = os_
    cx = (max(p.x for p in q) + min(p.x for p in q)) / 2; cy = (max(p.y for p in q) + min(p.y for p in q)) / 2
    cam.data.shift_x = cx / os_; cam.data.shift_y = cy / os_ - .06
    if label:
        bpy.ops.object.text_add(); t = bpy.context.active_object; t.data.body = label
        t.data.align_x = 'CENTER'; t.data.size = os_ * .06
        t.data.materials.append(M('#ffffff', 'glow', 1.2)); t.parent = cam
        t.location = (cx, cy - os_ * .45, -size * .5); t.rotation_euler = (0, 0, 0)
    return cam

def contact_sheet(out_dir='out/props', names=None, tile=360, cols=7, samples=8, keep_tiles=True):
    """render every prop (or `names`) on its own tile and assemble <out_dir>/props_sheet.jpg (numpy, no PIL)."""
    import numpy as np
    names = names or list(PROPS); out_dir = os.path.abspath(out_dir); os.makedirs(os.path.join(out_dir, 'tiles'), exist_ok=True)
    paths = []
    for nm in names:
        C.reset(tile, tile, samples); C._MATS.clear(); C.INK = None; _EM.clear()
        C.world('#0b0f24', 1.)
        root = PROPS[nm](seed=3); stage(root, label=nm)
        bloom(.5, 1.)
        p = os.path.join(out_dir, 'tiles', nm + '.png'); C.render(p); paths.append(p); print('PROP', nm, flush=True)
    rows = (len(paths) + cols - 1) // cols; W, H = cols * tile, rows * tile
    sheet = np.zeros((H, W, 4), np.float32); sheet[..., 3] = 1; sheet[..., :3] = .03
    for i, p in enumerate(paths):
        im = bpy.data.images.load(p); a = np.empty(tile * tile * 4, np.float32); im.pixels.foreach_get(a)
        a = a.reshape(tile, tile, 4); r, c = rows - 1 - i // cols, i % cols
        sheet[r * tile:(r + 1) * tile, c * tile:(c + 1) * tile] = a
        bpy.data.images.remove(im)
    img = bpy.data.images.new('props_sheet', W, H, alpha=False); img.pixels.foreach_set(sheet.ravel())
    sp = os.path.join(out_dir, 'props_sheet.jpg'); img.filepath_raw = sp; img.file_format = 'JPEG'; img.save()
    print('SHEET', sp)
    return sp
