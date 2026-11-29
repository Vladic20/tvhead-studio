"""Character preset library for the clip-hunter anime: 11 original VRoid-based cast members + 3 procedural
creatures. Every preset has recolours, procedural outfit pieces, a weapon, a default expression and the six
named fight poses of POSES.

    from ak3 import cast
    a = cast.spawn('kaito')                  # vrm.Actor (or cast.Creature) dressed and armed
    a.fight('slash')                         # stance | dash | slash | block | jump-strike | hit-reaction
    a.fight('dash', frame=12)                # keyframed
    m = cast.spawn('husk', loc=(0, 3, 0), yaw=180)
    cast.ROSTER                              # names in contact-sheet order; cast.CAST[name]['role']

All humans are CC0 VRoid sample models (fetch_models.sh) re-coloured and re-dressed by code; creatures are
skin-modifier meshes. Outfit pieces are built in rest pose, conformed to the model by ray casts and rigidly
parented to bones, so they follow Actor.pose."""
import bpy, math
from mathutils import Vector, Matrix
from . import core as C, vrm as V, char as Ch

POSES = ('stance', 'dash', 'slash', 'block', 'jump-strike', 'hit-reaction')

# ----------------------------------------------------------------------------------------------- presets
# recolor: material keyword -> colour (hue replaced, texture shading kept); outfit: [(piece, kwargs)];
# weapon: (kind, kwargs); style: arm set used by the fight poses ('two' two-handed, 'one', 'dual').
CAST = {
    'kaito': dict(role='hero hunter', vrm='hairmale', eye='#ff9a3a', expr='focus', style='two',
                  recolor={'HAIR': '#3b2f44', 'Tops': '#262a40', 'Bottoms': '#2c2e42', 'Shoes': '#1e1c26'},
                  haori=dict(col='#e8762a', col2='#3a1608', pattern='flame', length=1., rep=6),
                  outfit=[('scarf', dict(col='#e9e2d0', tails=2)), ('bracers', dict(col='#3a3448', trim='#e8762a')),
                          ('belt', dict(col='#1a1620', trim='#d8b04a'))],
                  weapon=('katana', dict(length=.98, glow='#ff7a2a', guard='#d8b04a'))),
    'ren': dict(role='rival', vrm='basemale', eye='#a07aff', expr='cold', style='two',
                recolor={'HAIR': '#d6dcef', 'Tops': '#15151f', 'Bottoms': '#16161e', 'Tie': '#6a3ad0', 'Shoes': '#101016'},
                haori=dict(col='#1d1b2a', col2='#6a3ad0', pattern='chevron', length=1.3, flare=1.2, rep=5),
                outfit=[('pauldron', dict(col='#2a2840', trim='#a07aff', side='L')),
                        ('marks', dict(strokes='scar', col='#7a2a40'))],
                weapon=('katana', dict(length=1.2, col='#2a2440', glow='#a07aff', guard='#4a3a80'))),
    'oboro': dict(role='blindfolded mentor', vrm='fumiriya', expr='calm', style='one',
                  recolor={'HAIR': '#eceef4', 'Tops': '#2e3446', 'Bottoms': '#2e3446', 'Accessory': '#5ad0c0'},
                  haori=dict(col='#4a5266', col2='#2a8a80', pattern='waves', length=1.2, rep=5),
                  outfit=[('blindfold', dict(col='#ece4d0')), ('scarf', dict(col='#2a8a80', tails=0))],
                  weapon=('katana', dict(length=.86, col='#e8eef8', guard='#c8d0e0', glow='#7af0e0', curve=0.))),
    'hana': dict(role='hammer girl', vrm='default-character', eye='#3ad0a0', expr='grin', style='two',
                 recolor={'HAIR': '#ff8a5a', 'Tops': '#eae6f2', 'Bottoms': '#2a3a5a', 'Accessory': '#e83a4a'},
                 haori=dict(col='#e83a4a', col2='#ffd0a0', pattern='dots', length=.5, rep=7),
                 outfit=[('scarf', dict(col='#ffd060', tails=2)), ('bracers', dict(col='#2a3a5a', trim='#ffd060')),
                         ('belt', dict(col='#2a2030', trim='#ffd060'))],
                 weapon=('hammer', dict(col='#3a3a4a', head='#c8ccd8', glow='#ffb03a'))),
    'yui': dict(role='healer', vrm='sendagaya-shino', eye='#6ad8ff', expr='smile', style='two',
                recolor={'HAIR': '#a8ecd8', 'Tops': '#f2eefc', 'Bottoms': '#c8d8f0', 'Accessory': '#6ad8ff'},
                haori=dict(col='#f4f2fa', col2='#8ac8ff', pattern='stars', length=1.25, flare=1.15, rep=6),
                outfit=[('halo', dict(col='#bff4ff')), ('band', dict(col='#6ad8ff', glow='#bff4ff'))],
                weapon=('staff', dict(col='#e8dcc0', orb='#8af0ff'))),
    'gorou': dict(role='big brute', vrm='basemale', eye='#ffcf3a', expr='fierce', style='dual', scale=1.16,
                  recolor={'HAIR': '#1a1418', 'Tops': '#3a2a22', 'Bottoms': '#2a221e', 'Tie': '#a02a1a', 'Shoes': '#1a1410'},
                  tint={'SKIN': '#e0b090'},
                  outfit=[('pauldron', dict(col='#5a4a40', trim='#d8a040', spikes=3)), ('chest', dict(col='#4a3a32', trim='#d8a040')),
                          ('belt', dict(col='#2a1a14', trim='#d8a040')), ('marks', dict(strokes='brute', col='#2a1418'))],
                  weapon=('gauntlets', dict(col='#3a3238', spike='#d8d0c0', glow='#ffb030'))),
    'vesper': dict(role='villain', vrm='vita', eye='#ff2a5a', expr='smirk', style='one',
                   recolor={'HAIR': '#efe6f6', 'Onepice': '#1a1022', 'Shoes': '#140c18'},
                   haori=dict(col='#120c18', col2='#c01a48', pattern='waves', length=1.25, flare=1.25, rep=4),
                   outfit=[('marks', dict(strokes='villain', col='#ff2a5a', glow=True)),
                           ('horns', dict(col='#2a1a2a', tip='#ff2a5a', size=.6))],
                   weapon=('sickle', dict(col='#1a1420', glow='#ff2a5a'))),
    'lumi': dict(role='streamer', vrm='victoria-rubin', eye='#7af0ff', expr='cheer', style='one',
                 recolor={'HAIR': '#ff7ad0', 'Onepice': '#28203e', 'Shoes': '#f0f0ff'},
                 haori=dict(col='#1e2448', col2='#5af0ff', pattern='circuit', length=.55, rep=5),
                 outfit=[('headphones', dict(col='#f2f0ff', glow='#5af0ff'))],
                 weapon=('chakram', dict(col='#f2f0ff', glow='#ff5ac8'))),
    'mod7': dict(role='moderator bot', vrm='darkness-shibu', expr='calm', style='one',
                 recolor={'HAIR': '#22262e', 'Tops': '#dfe3ee', 'Shoes': '#22262e'},
                 outfit=[('botmask', dict(col='#e8ecf4', glow='#3aff9a')), ('antenna', dict(col='#c8ccd8', glow='#3aff9a')),
                         ('pauldron', dict(col='#e8ecf4', trim='#3aff9a')), ('chest', dict(col='#e8ecf4', trim='#3aff9a')),
                         ('bracers', dict(col='#c8ccd8', trim='#3aff9a'))],
                 weapon=('baton', dict(col='#30343e', glow='#3aff9a', shield='#e8ecf4'))),
    'pip': dict(role='scout kid', vrm='vivi', eye='#ffb03a', expr='grin', style='dual',
                recolor={'HAIR': '#f2d060', 'Onepice': '#2a5a44', 'Shoes': '#3a2a1a'},
                outfit=[('goggles', dict(col='#3a2a1a', glow='#7affd0')), ('scarf', dict(col='#ff7a2a', tails=1, long=1.6))],
                weapon=('daggers', dict(col='#d8e0ec', glow='#7affd0'))),
    'saya': dict(role='spear duelist', vrm='hairfemale', eye='#9ad0ff', expr='focus', style='two',
                 recolor={'HAIR': '#263866', 'Tops': '#eceef6', 'Shoes': '#1a2030'},
                 haori=dict(col='#bcd8f0', col2='#3a6aa8', pattern='diamond', length=.9, rep=6),
                 outfit=[('pauldron', dict(col='#3a6aa8', trim='#e8f4ff', side='R')), ('band', dict(col='#3a6aa8'))],
                 weapon=('spear', dict(col='#2a2a3a', glow='#9ad8ff'))),
    # procedural creatures (Creature): build key picks the body plan
    'husk': dict(role='screen-husk demon', build='husk', body='#3a3050', shade='#140a28', glow='#ff3a6a', expr='fierce'),
    'glitch': dict(role='glitch-spider demon', build='spider', body='#20303a', shade='#08141c', glow='#3affd0', expr='fierce'),
    'wraith': dict(role='lag-wraith demon', build='wraith', body='#d8d4e8', shade='#3a2a60', glow='#a05aff', expr='fierce'),
}
ROSTER = list(CAST)
HUMANS = [k for k in ROSTER if 'vrm' in CAST[k]]
CREATURES = [k for k in ROSTER if 'build' in CAST[k]]

# ----------------------------------------------------------------------------------------------- materials
def mat(col, shade='#3a3070', amt=.5, rim=.3, spec=0.):
    return C.toon('cast_' + col, col, shade, amt, '#bcd4ff', rim, spec=spec)

_GLOW = {}
def glow(col, s=6.):
    if (col, s) not in _GLOW or not C.alive(_GLOW[col, s]): _GLOW[col, s] = C.emissive('glow_' + col, col, s)
    return _GLOW[col, s]

def metal(col):
    return C.toon('metal_' + col, col, '#2a2a40', .55, '#ffffff', .45, spec=.7, split=.55)

# ----------------------------------------------------------------------------------------------- geometry
def _obj(name, Vs, Fs, m, th=0., ink=.003, sub=0, fix=False):
    o = C.new_mesh_obj(name, Vs, Fs, m)
    if th:
        s = o.modifiers.new('th', 'SOLIDIFY'); s.thickness = th; s.offset = 1.
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='th')
    if fix: Ch.fix_normals(o)
    if sub: C.smooth(o, sub)
    if ink: C.outline(o, ink)
    return o

def _grid_faces(nu, nv, wrap=False):
    F = []
    for i in range(nv - 1):
        for j in range(nu if wrap else nu - 1):
            a, b = i * nu + j, i * nu + (j + 1) % nu
            F.append((a, b, b + nu, a + nu))
    return F

def wrap(bvh, p0, p1, ang=(-90, 90), nu=24, nv=4, off=.01, front=(0, -1, 0), R=.4, full=False, smooth=2):
    """surface conformed around the axis p0->p1: rays shot toward the axis from radius R, hits pushed out by
    off. Angles in degrees, 0 = `front`. Returns (verts, faces)."""
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized()
    r0 = Vector(front); r0 = (r0 - d * r0.dot(d)).normalized(); r1 = d.cross(r0)
    n_u = nu if full else nu + 1
    angs = [math.radians(-180 + 360 * j / nu) if full else math.radians(ang[0] + (ang[1] - ang[0]) * j / nu) for j in range(n_u)]
    rad = [[None] * n_u for _ in range(nv)]; dirs = [r0 * math.cos(a) + r1 * math.sin(a) for a in angs]
    for i in range(nv):
        q = p0.lerp(p1, i / max(1, nv - 1))
        for j, dr in enumerate(dirs):
            hit = bvh.ray_cast(q + dr * R, -dr, R)
            rad[i][j] = (R - hit[3]) if hit[0] is not None else None
    known = [r for row in rad for r in row if r is not None]; dflt = max(known) if known else R * .3
    rad = [[r if r is not None else dflt for r in row] for row in rad]
    def nb(g, i, j):
        return [g[ii][jj % n_u if full else jj] for ii in (i - 1, i, i + 1) for jj in (j - 1, j, j + 1)
                if 0 <= ii < nv and (full or 0 <= jj < n_u)]
    for _ in range(smooth):   # dilate (stay outside hair strands) then blur
        dil = [[max(nb(rad, i, j)) for j in range(n_u)] for i in range(nv)]
        rad = [[sum(nb(dil, i, j)) / len(nb(dil, i, j)) for j in range(n_u)] for i in range(nv)]
    Vs = []
    for i in range(nv):
        q = p0.lerp(p1, i / max(1, nv - 1))
        for j, dr in enumerate(dirs): Vs.append(tuple(q + dr * (rad[i][j] + off)))
    return Vs, _grid_faces(n_u, nv, full)

def ribbon(pts, width, normal_fn=None, lift=0., taper=True):
    """flat strip along pts (Vectors); normal_fn(p) -> surface normal (default +Y facing camera side)"""
    Vs, Fs = [], []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        n = normal_fn(p) if normal_fn else Vector((0, -1, 0))
        sd = n.cross(t).normalized()
        w = width * (math.sin(math.pi * (i + .5) / len(pts)) ** .6 if taper else 1.)
        Vs += [tuple(p + sd * w + n * lift), tuple(p - sd * w + n * lift)]
    for i in range(len(pts) - 1):
        a = 2 * i; Fs.append((a, a + 1, a + 3, a + 2))
    return Vs, Fs

def tube(path, r, n=10):
    """closed tube along path with radius r(t) (float or callable)"""
    Vs, Fs = [], []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        a = t.orthogonal().normalized(); b = t.cross(a)
        rr = r(i / (len(path) - 1)) if callable(r) else r
        for j in range(n):
            th = 2 * math.pi * j / n; Vs.append(tuple(p + (a * math.cos(th) + b * math.sin(th)) * rr))
    for i in range(len(path) - 1):
        for j in range(n):
            a0 = i * n + j; a1 = i * n + (j + 1) % n; Fs.append((a0, a1, a1 + n, a0 + n))
    Vs += [tuple(path[0]), tuple(path[-1])]; c0, c1 = len(Vs) - 2, len(Vs) - 1; m = (len(path) - 1) * n
    Fs += [(c0, (j + 1) % n, j) for j in range(n)] + [(c1, m + j, m + (j + 1) % n) for j in range(n)]
    return Vs, Fs

def _parent(parts, root):
    bpy.context.view_layer.update()
    for p in parts:
        mw = p.matrix_world.copy(); p.parent = root; p.matrix_parent_inverse = root.matrix_world.inverted(); p.matrix_world = mw
    return root

# ----------------------------------------------------------------------------------------------- head frame
class _Head:
    def __init__(self, a):
        self.a = a; eL, eR = a.eyes(); self.eL, self.eR = eL, eR
        self.eye = (eL + eR) / 2; self.k = (eL.x - eR.x) / .087           # 1 = adult male VRoid head
        hb = a.rest('J_Bip_C_Head')
        self.c = Vector((0, hb.y, self.eye.z + .01 * self.k))          # skull centre
        self.face = a.surface(('face',)); self.all = a.surface(('face', 'hair'))

    def project(self, x, z, bvh=None):
        """point on the face seen from the front at (x, z) relative to the eye midpoint"""
        o = Vector((self.eye.x + x, self.eye.y - .4, self.eye.z + z))
        h = (bvh or self.face).ray_cast(o, Vector((0, 1, 0)), 1.)
        if h[0] is None: return None, None
        n = h[1] if h[1].y < 0 else -h[1]; return h[0], n

    def radial(self, dirv, bvh=None):
        dirv = Vector(dirv).normalized()
        h = (bvh or self.all).ray_cast(self.c + dirv * .4, -dirv, .4)
        return (h[0] if h[0] is not None else self.c + dirv * .1 * self.k)

# ----------------------------------------------------------------------------------------------- outfit pieces
def _band(a, H, z0, z1, m, off, ang=None, bvh=None, th=.004, ink=.002, name='band'):
    full = ang is None
    Vs, Fs = wrap(bvh or H.all, H.c + Vector((0, 0, z0)), H.c + Vector((0, 0, z1)), ang or (-90, 90), nu=40 if full else 30,
                  nv=4, off=off, R=.3, full=full)
    return a.attach(_obj(f'{a.name}_{name}', Vs, Fs, m, th=th, ink=ink, sub=1, fix=True), 'J_Bip_C_Head')

def scarf(a, H, col='#e9e2d0', tails=2, long=1., glow_col=None):
    nk = a.rest('J_Bip_C_Neck'); m = mat(col, '#5a4a6a', .5)
    body = a.surface(('body',)); k = H.k
    Vs, Fs = wrap(body, nk + Vector((0, 0, -.01 * k)), nk + Vector((0, 0, .05 * k)), nu=36, nv=4, off=.016 * k, R=.12, full=True)
    out = [a.attach(_obj(f'{a.name}_scarf', Vs, Fs, m, th=.012, ink=.003, sub=1, fix=True), 'J_Bip_C_UpperChest')]
    for t in range(tails):
        sd = (t - (tails - 1) / 2) * 2
        p0 = nk + Vector((.03 * sd * k, .07 * k, -.02 * k))
        pts = [p0 + Vector((.04 * sd * u + .02 * math.sin(u * 7 + t), .06 * u + .1 * u * u, -.42 * long * k * u)) for u in [i / 9 for i in range(10)]]
        Vt, Ft = ribbon(pts, .035 * k, lambda p: Vector((0, 1, .3)).normalized(), taper=False)
        out.append(a.attach(_obj(f'{a.name}_scarft{t}', Vt, Ft, m, th=.006, ink=.003, sub=1), 'J_Bip_C_UpperChest'))
    return out

def pauldron(a, H, col, trim=None, side='LR', spikes=0):
    body = a.surface(('body',)); out = []; k = H.k
    for s in side:
        sd = 1 if s == 'L' else -1; sh = a.rest(f'J_Bip_{s}_UpperArm')
        Vs, Fs = wrap(body, sh + Vector((-.03 * sd, 0, 0)), sh + Vector((.13 * sd * k, 0, 0)), (-100, 100), nu=16, nv=5,
                      off=.022 * k, front=(0, 0, 1), R=.12)
        o = a.attach(_obj(f'{a.name}_pauldron{s}', Vs, Fs, metal(col), th=.014, ink=.003, sub=1, fix=True), f'J_Bip_{s}_UpperArm')
        out.append(o)
        if trim:
            Vt, Ft = wrap(body, sh + Vector((.11 * sd * k, 0, 0)), sh + Vector((.13 * sd * k, 0, 0)), (-112, 112), nu=16, nv=2,
                          off=.04 * k, front=(0, 0, 1), R=.12, smooth=1)
            out.append(a.attach(_obj(f'{a.name}_ptrim{s}', Vt, Ft, glow(trim, 3.), th=.006, ink=0), f'J_Bip_{s}_UpperArm'))
        for i in range(spikes):
            top = Vector(Vs[(len(Vs) // 2) + (i - spikes // 2) * 3]) + Vector((0, 0, .01))
            Vh, Fh = Ch.blade(top, (sd * .3, (i - 1) * .2, 1), .1 * k, .022 * k, n=4, th=1.)
            out.append(a.attach(_obj(f'{a.name}_spike{s}{i}', Vh, Fh, mat('#e8e0d0', '#5a5070'), ink=.002), f'J_Bip_{s}_UpperArm'))
    return out

def chest(a, H, col, trim=None):
    body = a.surface(('body',)); k = H.k
    uc = a.rest('J_Bip_C_UpperChest'); nk = a.rest('J_Bip_C_Neck')
    Vs, Fs = wrap(body, Vector((0, uc.y, uc.z - .06 * k)), Vector((0, uc.y, nk.z - .05 * k)), (-55, 55), nu=20, nv=6, off=.018 * k, R=.2)
    out = [a.attach(_obj(f'{a.name}_chest', Vs, Fs, metal(col), th=.014, ink=.003, sub=1, fix=True), 'J_Bip_C_UpperChest')]
    if trim:
        Vt, Ft = wrap(body, Vector((0, uc.y, uc.z + .02 * k)), Vector((0, uc.y, uc.z + .035 * k)), (-40, 40), nu=12, nv=2, off=.034 * k, R=.2, smooth=1)
        out.append(a.attach(_obj(f'{a.name}_ctrim', Vt, Ft, glow(trim, 3.), th=.004, ink=0), 'J_Bip_C_UpperChest'))
    return out

def bracers(a, H, col, trim=None):
    body = a.surface(('body',)); out = []
    for s in 'LR':
        e, w = a.rest(f'J_Bip_{s}_LowerArm'), a.rest(f'J_Bip_{s}_Hand')
        Vs, Fs = wrap(body, e.lerp(w, .4), e.lerp(w, .93), nu=18, nv=4, off=.012, R=.2, full=True)
        out.append(a.attach(_obj(f'{a.name}_bracer{s}', Vs, Fs, metal(col), th=.008, ink=.0025, sub=1, fix=True), f'J_Bip_{s}_LowerArm'))
        if trim:
            Vt, Ft = wrap(body, e.lerp(w, .88), e.lerp(w, .92), nu=18, nv=2, off=.024, R=.2, full=True, smooth=1)
            out.append(a.attach(_obj(f'{a.name}_btrim{s}', Vt, Ft, glow(trim, 3.), th=.003, ink=0), f'J_Bip_{s}_LowerArm'))
    return out

def belt(a, H, col, trim=None):
    body = a.surface(('body',)); hp = a.rest('J_Bip_C_Hips'); k = H.k
    Vs, Fs = wrap(body, hp + Vector((0, 0, .02 * k)), hp + Vector((0, 0, .075 * k)), nu=36, nv=3, off=.014 * k, R=.35, full=True)
    out = [a.attach(_obj(f'{a.name}_belt', Vs, Fs, mat(col), th=.008, ink=.0025, sub=1, fix=True), 'J_Bip_C_Hips')]
    if trim:
        fr = min(Vs, key=lambda v: v[1]); bk = C.prim('cube', (0, fr[1] - .006, hp.z + .047 * k), (.028 * k, .006, .022 * k), mat=metal(trim), ink=.002)
        out.append(a.attach(bk, 'J_Bip_C_Hips'))
    return out

def blindfold(a, H, col):
    k = H.k; m = mat(col, '#6a5a70', .45)
    out = [_band(a, H, -.03 * k, .02 * k, m, .008 * k, name='blindfold', th=.005)]
    back = H.radial((0, 1, 0)) + Vector((0, .01, -.005))
    for t in (-1, 1):
        pts = [back + Vector((.03 * t * u, .02 + .06 * u, -.25 * k * u + .03 * math.sin(u * 5))) for u in [i / 7 for i in range(8)]]
        Vt, Ft = ribbon(pts, .018 * k, lambda p: Vector((0, 1, 0)), taper=False)
        out.append(a.attach(_obj(f'{a.name}_bftail{t}', Vt, Ft, m, th=.004, ink=.002), 'J_Bip_C_Head'))
    return out

def band(a, H, col, glow=None):
    m = globals()['glow'](glow, 3.) if glow else mat(col)
    return [_band(a, H, .065 * H.k, .085 * H.k, m, .006, name='headband')]

def goggles(a, H, col, glow=None):
    k = H.k; out = [_band(a, H, .06 * k, .085 * k, mat(col), .008, name='gstrap')]
    for x in (-.04 * k, .04 * k):
        p = H.radial((x * 2, -1, .9)) ; d = (p - H.c).normalized()
        o = C.prim('cyl', p + d * .015, (.026 * k, .026 * k, .012), mat=metal('#c8a060'), vertices=16, ink=.002)
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); out.append(a.attach(o, 'J_Bip_C_Head'))
        l = C.prim('cyl', p + d * .028, (.019 * k, .019 * k, .003), mat=globals()['glow'](glow or '#7affd0', 2.5), vertices=16)
        l.rotation_euler = o.rotation_euler; out.append(a.attach(l, 'J_Bip_C_Head'))
    return out

def halo(a, H, col):
    top = H.radial((0, .2, 1)); o = C.prim('torus', top + Vector((0, .03, .07 * H.k)), (1, 1, 1), (math.radians(15), 0, 0),
                                            mat=glow(col, 5.), major_radius=.11 * H.k, minor_radius=.006, major_segments=40, minor_segments=6)
    return [a.attach(o, 'J_Bip_C_Head')]

def horns(a, H, col, tip=None, size=1.):
    out = []; k = H.k * size
    for s in (1, -1):
        root = H.radial((.45 * s, -.15, 1.)) - Vector((0, 0, .01))
        Vh, Fh = Ch.blade(root, (.35 * s, .1, 1), .13 * k, .022 * k, curl=Vector((.25 * s, .25, -.1)), n=8, th=1.)
        out.append(a.attach(_obj(f'{a.name}_horn{s}', Vh, Fh, mat(col, '#140a18', .6, .4, .5), ink=.002, sub=1), 'J_Bip_C_Head'))
        if tip:
            Vt, Ft = Ch.blade(root, (.35 * s, .1, 1), .135 * k, .01 * k, curl=Vector((.25 * s, .25, -.1)), n=8, th=1.)
            out.append(a.attach(_obj(f'{a.name}_horntip{s}', Vt, Ft, glow(tip, 2.), ink=0), 'J_Bip_C_Head'))
    return out

def headphones(a, H, col, glow=None):
    k = H.k; out = []
    sideL = H.radial((1, 0, -.05)); w = sideL.x + .012
    Vs, Fs = wrap(H.all, H.c + Vector((-.018, 0, 0)), H.c + Vector((.018, 0, 0)), (-82, 82), nu=24, nv=2, off=.014, front=(0, 0, 1), R=.3, smooth=1)
    out.append(a.attach(_obj(f'{a.name}_hpband', Vs, Fs, metal(col), th=.01, ink=.002), 'J_Bip_C_Head'))
    for s in (1, -1):
        p = Vector((s * w, H.c.y + .005, H.c.z - .02 * k))
        cup = C.prim('cyl', p + Vector((s * .012, 0, 0)), (.042 * k, .042 * k, .02), (0, math.pi / 2, 0), mat=metal(col), vertices=20, ink=.003)
        led = C.prim('torus', p + Vector((s * .034, 0, 0)), (1, 1, 1), (0, math.pi / 2, 0), mat=globals()['glow'](glow or '#5af0ff', 4.),
                     major_radius=.03 * k, minor_radius=.004, major_segments=24, minor_segments=5)
        out += [a.attach(cup, 'J_Bip_C_Head'), a.attach(led, 'J_Bip_C_Head')]
    mic = tube([Vector((-w - .02, H.c.y + .0, H.c.z - .03 * k)), Vector((-w + .005, H.c.y - .09 * k, H.c.z - .09 * k)),
                Vector((-.035 * k, H.eye.y - .03, H.eye.z - .1 * k))], .004, 6)
    out.append(a.attach(_obj(f'{a.name}_mic', *mic, metal(col), ink=.0015), 'J_Bip_C_Head'))
    return out

def botmask(a, H, col, glow=None):
    k = H.k; out = [_band(a, H, -.125 * k, .07 * k, metal(col), .012 * k, ang=(-100, 100), name='botmask', th=.01, ink=.003)]
    out.append(_band(a, H, -.012 * k, .01 * k, globals()['glow'](glow or '#3aff9a', 5.), .024 * k, ang=(-62, 62), name='botslit', th=.003, ink=0))
    for x in (-.03, 0, .03):   # grille
        out.append(_band(a, H, -.1 * k, -.06 * k, mat('#30343e'), .0235 * k, ang=(x * 900 - 6, x * 900 + 6), name='grille', th=.002, ink=0))
    return out

def antenna(a, H, col, glow=None):
    out = []
    for s in (1, -1):
        p = H.radial((s, .1, .25)); d = Vector((s * .5, .15, 1)).normalized()
        o = _obj(f'{a.name}_ant{s}', *tube([p, p + d * .16 * H.k], .005, 6), metal(col), ink=.0015)
        t = C.prim('sphere', p + d * .165 * H.k, (.012,) * 3, mat=globals()['glow'](glow or '#3aff9a', 6.), segments=10, ring_count=6)
        out += [a.attach(o, 'J_Bip_C_Head'), a.attach(t, 'J_Bip_C_Head')]
    return out

MARKS = {   # strokes on the face: lists of (x, z) relative to the eye midpoint, adult-male units
    'villain': [[(.03, -.022), (.042, -.045), (.05, -.072)], [(-.03, -.022), (-.042, -.045), (-.05, -.072)],
                [(.055, -.02), (.068, -.04)], [(-.055, -.02), (-.068, -.04)],
                [(0., .05), (.008, .065), (0., .08), (-.008, .065), (0., .05)]],
    'scar': [[(-.06, .03), (-.045, -.01), (-.03, -.05)]],
    'brute': [[(.03, .045), (.05, .0), (.055, -.05)], [(-.05, -.04), (-.03, -.06)]],
}

def marks(a, H, strokes='villain', col='#ff2a5a', glow=False):
    m = globals()['glow'](col, 2.5) if glow else mat(col, '#2a0a10', .3, 0.)
    out = []
    for i, st in enumerate(MARKS[strokes] if isinstance(strokes, str) else strokes):
        pts, ns = [], []
        for j in range(len(st) - 1):
            for u in range(4):
                x0, z0 = st[j]; x1, z1 = st[j + 1]; t = u / 4
                p, n = H.project((x0 + (x1 - x0) * t) * H.k, (z0 + (z1 - z0) * t) * H.k)
                if p is not None: pts.append(p); ns.append(n)
        p, n = H.project(st[-1][0] * H.k, st[-1][1] * H.k)
        if p is not None: pts.append(p); ns.append(n)
        if len(pts) < 2: continue
        nn = {tuple(p): n for p, n in zip(pts, ns)}
        Vs, Fs = ribbon(pts, .0035 * H.k, lambda p: nn[tuple(p)], lift=.0012)
        out.append(a.attach(_obj(f'{a.name}_mark{i}', Vs, Fs, m, ink=0), 'J_Bip_C_Head'))
    return out

PIECES = dict(scarf=scarf, pauldron=pauldron, chest=chest, bracers=bracers, belt=belt, blindfold=blindfold, band=band,
              goggles=goggles, halo=halo, horns=horns, headphones=headphones, botmask=botmask, antenna=antenna, marks=marks)

# ----------------------------------------------------------------------------------------------- weapons
# built in a grip frame (fist centre at origin, business end along +Z), then held by Actor hand bones
def _root(name, parts):
    r = bpy.data.objects.new(name, None); C.link(r); return _parent(parts, r)

def katana(name, length=.98, col='#d8e2f0', guard='#d8b04a', glow=None, curve=.04):
    n = 12; Vs, Fs = [], []
    for i in range(n + 1):
        t = i / n; z = .06 + length * t; x = curve * t * t
        w = .018 * (1 if t < .88 else max(.05, (1 - t) / .12)); d = .005 * (1 if t < .88 else max(.2, (1 - t) / .12))
        Vs += [(x - w, 0, z), (x, -d, z), (x + w * .9, 0, z), (x, d, z)]
    Fs = [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(n) for k in range(4)]
    Fs += [(0, 3, 2, 1), (n * 4, n * 4 + 1, n * 4 + 2, n * 4 + 3)]
    parts = [_obj(name + '_blade', Vs, Fs, metal(col), ink=.0025),
             C.prim('cyl', (0, 0, -.07), (.016, .016, .115), mat=mat('#1a1420', '#000000', .4), vertices=10, ink=.002),
             C.prim('cyl', (0, 0, .045), (.045, .052, .007), mat=metal(guard), vertices=8, ink=.002)]
    if glow:
        Ve = [(curve * (i / n) ** 2 - .019, 0, .1 + length * .85 * i / n) for i in range(n + 1)]
        Vg, Fg = ribbon([Vector(v) for v in Ve], .004, lambda p: Vector((0, -1, 0)))
        parts.append(_obj(name + '_edge', Vg, Fg, globals()['glow'](glow, 5.), ink=0))
    return _root(name, parts)

def hammer(name, col='#3a3a4a', head='#c8ccd8', glow=None):
    parts = [C.prim('cyl', (0, 0, .2), (.02, .02, .5), mat=mat('#4a3020'), vertices=10, ink=.002),
             C.prim('cube', (0, 0, .7), (.075, .14, .085), mat=metal(head), ink=.003),
             C.prim('cyl', (0, -.15, .7), (.085, .085, .015), (math.pi / 2, 0, 0), mat=metal(col), vertices=8, ink=.002),
             C.prim('cyl', (0, .15, .7), (.085, .085, .015), (math.pi / 2, 0, 0), mat=metal(col), vertices=8, ink=.002)]
    for o in parts[1:2]: C.smooth(o, 0, .01)
    if glow:
        parts.append(C.prim('cube', (0, 0, .7), (.078, .02, .088), mat=globals()['glow'](glow, 4.)))
    return _root(name, parts)

def staff(name, col='#e8dcc0', orb='#8af0ff'):
    parts = [C.prim('cyl', (0, 0, .2), (.016, .016, .8), mat=mat(col, '#6a5a50'), vertices=10, ink=.002),
             C.prim('sphere', (0, 0, 1.07), (.05,) * 3, mat=glow(orb, 6.), segments=16, ring_count=10),
             C.prim('torus', (0, 0, 1.07), (1, 1, 1), (math.pi / 2, 0, 0), mat=metal('#d8c080'), major_radius=.085, minor_radius=.008,
                    major_segments=32, minor_segments=6, ink=.002)]
    for s in (1, -1):
        Vh, Fh = Ch.blade(Vector((0, 0, .98)), (s * .5, 0, 1), .16, .015, curl=Vector((s * .3, 0, .2)), n=6, th=.6)
        parts.append(_obj(f'{name}_wing{s}', Vh, Fh, metal('#d8c080'), ink=.002))
    return _root(name, parts)

def sickle(name, col='#1a1420', glow='#ff2a5a'):
    arc = [Vector((.2 * math.sin(t * 2.2) - .02, 0, .42 + .2 * (1 - math.cos(t * 2.2)) * .55 - .02 * t)) for t in [i / 12 for i in range(13)]]
    Vb, Fb = ribbon(arc, .028, lambda p: Vector((0, -1, 0)))
    parts = [C.prim('cyl', (0, 0, .16), (.016, .016, .3), mat=mat('#2a1a2a'), vertices=10, ink=.002),
             _obj(name + '_blade', Vb, Fb, metal('#d8d4e0'), th=.006, ink=.0025)]
    Ve = [p + Vector((0, 0, .02)) for p in arc[2:]]
    Vg, Fg = ribbon(Ve, .006, lambda p: Vector((0, -1, 0)))
    parts.append(_obj(name + '_edge', Vg, Fg, globals()['glow'](glow, 5.), th=.007, ink=0))
    return _root(name, parts)

def chakram(name, col='#f2f0ff', glow='#ff5ac8'):
    c = (0, 0, .17)
    parts = [C.prim('torus', c, (1, 1, 1), (0, math.pi / 2, 0), mat=metal(col), major_radius=.17, minor_radius=.014,
                    major_segments=40, minor_segments=8, ink=.002),
             C.prim('torus', c, (1, 1, 1), (0, math.pi / 2, 0), mat=globals()['glow'](glow, 5.), major_radius=.13, minor_radius=.006,
                    major_segments=40, minor_segments=6)]
    for i in range(6):
        a = 2 * math.pi * i / 6 + .3
        p = Vector(c) + Vector((0, math.cos(a), math.sin(a))) * .175
        Vh, Fh = Ch.blade(p, (0, math.cos(a + .6), math.sin(a + .6)), .1, .025, n=4, th=.3)
        parts.append(_obj(f'{name}_tooth{i}', Vh, Fh, metal(col), ink=.0015))
    return _root(name, parts)

def baton(name, col='#30343e', glow='#3aff9a', **kw):
    parts = [C.prim('cyl', (0, 0, .2), (.018, .018, .32), mat=metal(col), vertices=10, ink=.002),
             C.prim('cyl', (0, 0, .48), (.022, .022, .14), mat=globals()['glow'](glow, 5.), vertices=10),
             C.prim('cyl', (0, 0, .04), (.03, .03, .01), mat=metal('#c8ccd8'), vertices=10, ink=.002)]
    return _root(name, parts)

def shield(name, col='#e8ecf4', glow='#3aff9a'):
    hexv = [(math.cos(math.pi / 3 * i + math.pi / 6) * .24, 0, math.sin(math.pi / 3 * i + math.pi / 6) * .28) for i in range(6)]
    parts = [_obj(name + '_plate', hexv + [(0, -.03, 0)], [(i, (i + 1) % 6, 6) for i in range(6)], metal(col), th=.02, ink=.003, fix=True)]
    Vg, Fg = ribbon([Vector(hexv[i % 6]) * .82 + Vector((0, -.04, 0)) for i in range(7)], .008, lambda p: Vector((0, -1, 0)), taper=False)
    parts.append(_obj(name + '_rim', Vg, Fg, globals()['glow'](glow, 4.), ink=0))
    return _root(name, parts)

def fist(name, col='#3a3238', spike='#d8d0c0', glow=None, side=1):
    parts = [C.prim('cube', (side * .01, 0, -.01), (.06, .065, .055), mat=metal(col), ink=.003)]
    C.smooth(parts[0], 1, .015)
    for i in range(3):
        Vh, Fh = Ch.blade(Vector((side * .03, -.035 + i * .035, .045)), (0, 0, 1), .06, .014, n=4, th=1.)
        parts.append(_obj(f'{name}_k{i}', Vh, Fh, mat(spike, '#5a5070', .5, .2, .6), ink=.0015))
    if glow: parts.append(C.prim('cube', (side * .01, 0, -.01), (.062, .067, .01), mat=globals()['glow'](glow, 4.)))
    return _root(name, parts)

def spear(name, col='#2a2a3a', glow='#9ad8ff'):
    Vh, Fh = Ch.blade(Vector((0, 0, 1.0)), (0, 0, 1), .3, .05, n=8, th=.25)
    parts = [C.prim('cyl', (0, 0, .2), (.016, .016, .8), mat=mat(col), vertices=10, ink=.002),
             _obj(name + '_tip', Vh, Fh, metal('#e0ecf8'), ink=.002),
             C.prim('cyl', (0, 0, .99), (.03, .03, .025), mat=globals()['glow'](glow, 5.), vertices=10)]
    Vt, Ft = ribbon([Vector((0, 0, .97 - .06 * t)) + Vector((.03 * math.sin(t * 6), 0, 0)) for t in range(6)], .03,
                    lambda p: Vector((0, -1, 0)))
    parts.append(_obj(name + '_tassel', Vt, Ft, globals()['glow'](glow, 2.), ink=0))
    return _root(name, parts)

def dagger(name, col='#d8e0ec', glow=None):
    return katana(name, .3, col, '#3a2a1a', glow, curve=.0)

def _hold(a, root, k='R', roll=0., flip=False):
    """grip frame -> fist of side k: blade leaves the fist on the thumb side (forward in T-pose)"""
    h, m = a.rest(f'J_Bip_{k}_Hand'), a.rest(f'J_Bip_{k}_Middle1')
    grip = m + (m - h).normalized() * .01 + Vector((0, -.012, -.022))
    R = Matrix.Rotation(math.radians(-90 if flip else 90), 4, 'X') @ Matrix.Rotation(math.radians(roll), 4, 'Z')
    root.matrix_world = Matrix.Translation(grip) @ R
    return a.attach(root, f'J_Bip_{k}_Hand')

def arm(a, kind, **kw):
    n = a.name; held = {}
    if kind in ('katana', 'hammer', 'staff', 'sickle', 'chakram', 'baton', 'spear'):
        fn = globals()[kind]; held['R'] = _hold(a, fn(n + '_' + kind, **{k: v for k, v in kw.items() if k != 'shield'}), 'R')
        if kind == 'baton' and kw.get('shield'):
            sh = shield(n + '_shield', kw['shield'], kw.get('glow', '#3aff9a'))
            e, w = a.rest('J_Bip_L_LowerArm'), a.rest('J_Bip_L_Hand')
            sh.matrix_world = Matrix.Translation(e.lerp(w, .55) + Vector((0, -.05, 0))) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
            held['shield'] = a.attach(sh, 'J_Bip_L_LowerArm')
    elif kind == 'gauntlets':
        for k, sd in (('L', 1), ('R', -1)):
            f = fist(f'{n}_fist{k}', side=sd, **kw); h, m = a.rest(f'J_Bip_{k}_Hand'), a.rest(f'J_Bip_{k}_Middle1')
            f.matrix_world = Matrix.Translation(h.lerp(m, .8)) @ Matrix.Rotation(math.radians(-90 * sd), 4, 'Y')
            held[k] = a.attach(f, f'J_Bip_{k}_Hand')
    elif kind == 'daggers':
        for k in 'LR': held[k] = _hold(a, dagger(f'{n}_dagger{k}', **kw), k, flip=(k == 'L'))
    a.weapon = held
    if 'R' in held and kind not in ('gauntlets', 'chakram'):
        a.sword_root, a.sword_hand = held['R'], 'R'   # ak3.anim aims/grips this blade (+Z = blade axis)
    return held

# ----------------------------------------------------------------------------------------------- fight poses
# armature-space targets for an adult-male VRoid (head 1.545 m), scaled by head height for other models.
# front is -Y, character's right is -X. Legs/torso are shared, arms depend on the preset's style.
BODY = {
    'stance': dict(hip_drop=.08, spine=(6, 0, 0), chest=(0, -14, 0), head=(-4, 12, 0),
                   foot_L=(.18, -.28, .12), foot_R=(-.17, .3, .12), knee_L=(.3, -1, .5), knee_R=(-.3, -1, .5)),
    'dash': dict(hip_drop=.2, spine=(30, 0, 0), chest=(8, -8, 0), head=(-30, 0, 0),
                 foot_L=(.12, -.5, .2), foot_R=(-.13, .62, .34), knee_L=(.15, -1, .6), knee_R=(-.15, -1, .2)),
    'slash': dict(hip_drop=.17, spine=(16, 0, 0), chest=(6, 28, 0), head=(-12, -18, 0),
                  foot_L=(.3, -.45, .12), foot_R=(-.3, .38, .12), knee_L=(.45, -1, .5), knee_R=(-.45, -1, .45)),
    'block': dict(hip_drop=.13, spine=(-4, 0, 0), chest=(0, -22, 0), head=(6, 16, 0),
                  foot_L=(.24, -.24, .12), foot_R=(-.22, .32, .12), knee_L=(.35, -1, .5), knee_R=(-.35, -1, .5)),
    'jump-strike': dict(loc=(0, 0, .5), spine=(20, 0, 0), chest=(-14, 0, 0), head=(-8, 0, 0),
                        foot_L=(.12, -.32, .56), foot_R=(-.12, .26, .4), knee_L=(.15, -1, 1.), knee_R=(-.15, -1, .7)),
    'hit-reaction': dict(loc=(0, .14, 0), hip_drop=.1, spine=(-20, 0, 8), chest=(-12, 12, 0), head=(-18, 0, 14),
                         foot_L=(.22, -.32, .22), foot_R=(-.16, .24, .12), knee_L=(.3, -1, .6), knee_R=(-.25, -1, .5)),
}
ARMS = {   # (hand_R, hand_L, wrist_R, wrist_L, grip(L, R))
    'two': {'stance': ((-.05, -.38, 1.1), (.05, -.31, 1.01), (0, 0, 0), (0, 0, 0), (1, 1)),
            'dash': ((-.36, .26, .9), (-.26, .16, .88), (0, 0, 0), (0, 0, 0), (1, 1)),
            'slash': ((.22, -.48, 1.0), (.3, -.38, .96), (0, 0, 0), (0, 0, 0), (1, 1)),
            'block': ((-.16, -.36, 1.45), (.12, -.36, 1.32), (0, 0, 0), (0, 0, 0), (1, 1)),
            'jump-strike': ((-.02, -.14, 1.86), (.06, -.1, 1.78), (0, 0, 0), (0, 0, 0), (1, 1)),
            'hit-reaction': ((-.5, .08, 1.22), (.46, .14, 1.36), (0, 0, 0), (0, 0, 0), (.3, 1))},
    'one': {'stance': ((-.26, -.36, 1.04), (.2, -.26, 1.24), (0, 0, 0), (0, 0, 0), (.6, 1)),
            'dash': ((-.42, .34, 1.0), (.3, -.22, 1.12), (0, 0, 0), (0, 0, 0), (1, 1)),
            'slash': ((.3, -.46, 1.14), (.36, .24, 1.0), (0, 0, 0), (0, 0, 0), (.2, 1)),
            'block': ((-.1, -.36, 1.46), (.16, -.32, 1.2), (0, 0, 0), (0, 0, 0), (1, 1)),
            'jump-strike': ((-.16, -.06, 1.86), (.36, -.16, 1.4), (0, 0, 0), (0, 0, 0), (.1, 1)),
            'hit-reaction': ((-.5, .1, 1.2), (.46, .12, 1.32), (0, 0, 0), (0, 0, 0), (.3, 1))},
    'dual': {'stance': ((-.15, -.36, 1.16), (.15, -.38, 1.22), (0, 0, 0), (0, 0, 0), (1, 1)),
             'dash': ((-.3, .32, .95), (.3, .32, .95), (0, 0, 0), (0, 0, 0), (1, 1)),
             'slash': ((.04, -.56, 1.22), (.3, .02, 1.06), (0, 0, 0), (0, 0, 0), (1, 1)),
             'block': ((-.07, -.3, 1.5), (.07, -.32, 1.45), (0, 0, 0), (0, 0, 0), (1, 1)),
             'jump-strike': ((-.12, -.16, 1.86), (.12, -.16, 1.86), (0, 0, 0), (0, 0, 0), (1, 1)),
             'hit-reaction': ((-.5, .1, 1.2), (.46, .12, 1.32), (0, 0, 0), (0, 0, 0), (.4, .4))},
}
EXPR = {'stance': None, 'dash': 'fierce', 'slash': 'shout', 'block': 'angry', 'jump-strike': 'shout', 'hit-reaction': 'pain'}

def pose_args(name, style='two', k=1.):
    """Actor.pose kwargs of a named fight pose; k = model height / 1.545"""
    B = dict(BODY[name]); hR, hL, wR, wL, gr = ARMS[style][name]
    s = lambda v: tuple(x * k for x in v)
    out = {kk: (s(v) if kk.startswith(('foot', 'knee', 'loc')) else v) for kk, v in B.items()}
    if 'hip_drop' in out: out['hip_drop'] *= k
    out.update(hand_R=s(hR), hand_L=s(hL), wrist_R=wR, wrist_L=wL, grip=gr,
               elbow_R=s((-.6, .4, 1.0)), elbow_L=s((.6, .4, 1.0)))
    return out

def fight(a, name, frame=None, loc=(0, 0, 0), yaw=0., expr=True):
    """apply named fight pose to a spawned actor / creature (loc, yaw = placement in the shot)"""
    if isinstance(a, Creature): return a.fight(name, frame, loc, yaw)
    P = a.P; kw = pose_args(name, P.get('style', 'two'), a.H / 1.545)
    l0 = kw.pop('loc', (0, 0, 0)); sc = a.scale
    Rz = Matrix.Rotation(math.radians(yaw), 3, 'Z')
    kw['loc'] = tuple(Vector(loc) + Rz @ (Vector(l0) * sc)); kw['yaw'] = yaw
    a.pose(frame=frame, **kw)
    if expr and a.face:
        a.expr(EXPR[name] or P.get('expr', 'calm'))
        if frame is not None:
            for kb in a.face.data.shape_keys.key_blocks[1:]: kb.keyframe_insert('value', frame=frame)
    return a

# ----------------------------------------------------------------------------------------------- creatures
class Creature:
    """procedural monster: skin-modifier limb segments parented to a hierarchy of joint empties.
    builds: 'husk' (hulking screen-faced brute), 'spider' (six-legged glitch crawler), 'wraith' (floating
    cloaked torso with blade fingers)."""

    def __init__(self, name, kind='husk', loc=(0, 0, 0), yaw=0., s=1.):
        P = CAST[kind]; self.name, self.kind, self.P = name, kind, P
        self.J = {}; self.parts = []
        self.mb = C.toon(f'cr_{kind}', P['body'], P['shade'], .62, '#ffffff', .45, split=.52)
        self.mg = glow(P['glow'], 7.); self.mc = mat('#e8e0d0', '#5a5070', .5, .2, .6)
        self.root = self.joint('root', None, (0, 0, 0))
        getattr(self, '_' + P['build'])()
        self.root.location = loc; self.root.rotation_euler = (0, 0, math.radians(yaw)); self.root.scale = (s,) * 3
        self.rest = {k: tuple(j.rotation_euler) for k, j in self.J.items()}

    def joint(self, n, parent, loc):
        e = bpy.data.objects.new(f'{self.name}_{n}', None); C.link(e); e.empty_display_size = .05
        if parent: e.parent = self.J[parent]
        e.location = loc; e.rotation_mode = 'XYZ'; self.J[n] = e; return e

    def seg(self, j, a, b, ra, rb, n=3, mat=None, ink=.008):
        """capsule from a to b in joint j's space (ends pushed out so neighbouring segments overlap)"""
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); a, b = a - d * ra * .6, b + d * rb * .6
        pts, ed, rr = [], [], []
        Ch.chain(None, a, b, n, (ra, ra), (rb, rb), pts, ed, rr)
        o = Ch.skin_obj(f'{self.name}_{j}_seg', pts, ed, rr, mat or self.mb, 2); C.outline(o, ink)
        o.parent = self.J[j]; self.parts.append(o); return o

    def piece(self, j, o, ink=0.):
        if ink: C.outline(o, ink)
        o.parent = self.J[j]; self.parts.append(o); return o

    def claws(self, j, at, d, n=3, L=.16, w=.025, spread=.05):
        d = Vector(d).normalized(); sd = d.cross(Vector((0, 0, 1))).normalized() if abs(d.z) < .9 else Vector((1, 0, 0))
        for i in range(n):
            Vh, Fh = Ch.blade(Vector(at) + sd * spread * (i - (n - 1) / 2), d, L, w, curl=Vector((0, 0, -.25)), n=5, th=.8)
            self.piece(j, _obj(f'{self.name}_claw', Vh, Fh, self.mc, ink=.003))

    def eyes(self, j, pts, r=.03):
        for p in pts: self.piece(j, C.prim('sphere', p, (r, r * .6, r * .8), mat=self.mg, segments=10, ring_count=6))

    # -- body plans (local frames: front -Y, up +Z, metres at s=1)
    def _husk(self):
        J = self.joint
        J('hips', 'root', (0, 0, .95)); J('chest', 'hips', (0, .02, .45)); J('head', 'chest', (0, -.18, .5))
        self.seg('hips', (0, 0, -.1), (0, .01, .42), .3, .38); self.seg('chest', (0, 0, -.05), (0, -.05, .42), .4, .44, 3, ink=.012)
        self.seg('head', (0, 0, 0), (0, -.2, .1), .26, .22)
        scr = C.prim('cube', (0, -.37, .1), (.2, .02, .14), (math.radians(-10), 0, 0), mat=glow('#0a1a2a', 1.))
        self.piece('head', scr, .006)
        img = C.prim('cube', (0, -.392, .1), (.17, .006, .11), (math.radians(-10), 0, 0), mat=self.mg); self.piece('head', img)
        for x in (-.1, 0, .1): self.piece('head', C.prim('cube', (x, -.4, .06 + abs(x) * .3), (.012, .004, .06), (0, math.radians(x * 200), 0),
                                                         mat=glow('#0a0610', 1.)))
        mt = mat('#f4f0e8', '#8a7a90', .5)
        for k in range(9):   # jaw teeth under the screen
            x = -.16 + k * .04
            self.piece('head', C.prim('cone', (x, -.33 + abs(x) * .3, -.07), (.018, .018, .05), (math.pi, 0, 0), mat=mt, vertices=5), .002)
        for sd, s in ((1, 'L'), (-1, 'R')):
            J('sh' + s, 'chest', (sd * .42, 0, .3)); J('el' + s, 'sh' + s, (sd * .3, -.05, -.4)); J('wr' + s, 'el' + s, (sd * .05, -.15, -.4))
            self.seg('sh' + s, (0, 0, 0), (sd * .3, -.05, -.4), .2, .15); self.seg('el' + s, (0, 0, 0), (sd * .05, -.15, -.4), .15, .13)
            self.seg('wr' + s, (0, 0, 0), (0, -.05, -.12), .14, .1)
            self.claws('wr' + s, (0, -.08, -.15), (0, -.4, -1), 4, .2, .03, .045)
            J('hip' + s, 'hips', (sd * .2, 0, -.05)); J('kn' + s, 'hip' + s, (sd * .05, -.08, -.45))
            self.seg('hip' + s, (0, 0, 0), (sd * .05, -.08, -.45), .2, .15); self.seg('kn' + s, (0, 0, 0), (0, .05, -.42), .15, .13)
        for k in range(6):
            sp = C.prim('cone', ((k % 2 * 2 - 1) * .18, .3, .1 + k * .07), (.05, .05, .25), (math.radians(-40), 0, 0), mat=self.mc, vertices=6)
            self.piece('chest', sp, .004)
        self.POSE = {
            'stance': {'hips': (0, 0, 0), 'chest': (12, 0, 0), 'head': (-10, 0, 0), 'shL': (0, -20, 15), 'shR': (0, 20, -15), 'elL': (40, 0, 0), 'elR': (40, 0, 0)},
            'dash': {'root': (0, 0, 0), 'hips': (25, 0, 0), 'chest': (20, 0, 0), 'head': (-35, 0, 0), 'shL': (-60, 0, 10), 'shR': (-60, 0, -10),
                     'hipL': (40, 0, 0), 'hipR': (-35, 0, 0), 'knL': (-50, 0, 0), 'knR': (-30, 0, 0)},
            'slash': {'chest': (15, 0, 30), 'head': (-10, 0, -20), 'shR': (70, 0, 40), 'elR': (20, 0, 0), 'shL': (-30, 0, 10), 'hipL': (20, 0, 0), 'knL': (-25, 0, 0)},
            'block': {'chest': (-5, 0, 0), 'shL': (80, 0, -30), 'shR': (80, 0, 30), 'elL': (70, 0, 0), 'elR': (70, 0, 0), 'head': (10, 0, 0)},
            'jump-strike': {'root_z': .6, 'chest': (25, 0, 0), 'shL': (150, 0, 0), 'shR': (150, 0, 0), 'elL': (20, 0, 0), 'elR': (20, 0, 0),
                            'hipL': (60, 0, 0), 'hipR': (40, 0, 0), 'knL': (-90, 0, 0), 'knR': (-80, 0, 0)},
            'hit-reaction': {'root_y': .25, 'hips': (-10, 0, 0), 'chest': (-30, 0, 10), 'head': (-30, 0, 15), 'shL': (40, 0, 60), 'shR': (40, 0, -60),
                             'hipL': (25, 0, 0), 'knL': (-30, 0, 0)}}

    def _spider(self):
        J = self.joint
        J('body', 'root', (0, 0, .55)); J('head', 'body', (0, -.42, .05)); J('tail', 'body', (0, .35, .05))
        self.seg('body', (0, -.25, 0), (0, .2, .05), .26, .22, ink=.01); self.seg('tail', (0, 0, 0), (0, .45, .2), .3, .12, 3)
        self.seg('head', (0, .05, 0), (0, -.15, 0), .18, .14)
        self.eyes('head', [Vector((x, -.26 + abs(x) * .4, z)) for x, z in ((-.06, .06), (.06, .06), (-.11, .02), (.11, .02), (0, .1), (-.03, -.02), (.03, -.02))], .026)
        for s in (1, -1):
            Vh, Fh = Ch.blade(Vector((s * .05, -.24, -.06)), (s * .3, -1, -.4), .2, .03, curl=Vector((-s * .3, 0, .2)), n=6, th=.8)
            self.piece('head', _obj(f'{self.name}_fang', Vh, Fh, self.mc, ink=.003))
        for k in range(5):   # glitch shards on the back
            o = C.prim('cube', ((k % 2 - .5) * .2, -.1 + k * .1, .25 + (k % 3) * .04), (.05, .02, .09), (math.radians(20 * k), math.radians(30), 0), mat=self.mg)
            self.piece('body', o)
        for i, yy in enumerate((-.18, 0, .18)):
            for s, sd in (('L', 1), ('R', -1)):
                n = f'leg{i}{s}'
                J(n, 'body', (sd * .2, yy, 0)); J(n + 'k', n, (sd * .45, (i - 1) * .12, .35)); J(n + 'f', n + 'k', (sd * .25, (i - 1) * .12, -.9))
                self.seg(n, (0, 0, 0), (sd * .45, (i - 1) * .12, .35), .07, .05); self.seg(n + 'k', (0, 0, 0), (sd * .25, (i - 1) * .12, -.9), .05, .015, 3)
        lift = lambda d: {f'leg{i}{s}': (0, (-d if s == 'L' else d) * (1 if i != 1 else -.5), 0) for i in range(3) for s in 'LR'}
        self.POSE = {
            'stance': {'body': (-8, 0, 0), 'head': (10, 0, 0)},
            'dash': dict({'body': (10, 0, 0), 'root_y': -.2, 'head': (-15, 0, 0)}, **{'leg0L': (25, -10, 0), 'leg0R': (25, 10, 0), 'leg2L': (-25, 0, 0), 'leg2R': (-25, 0, 0)}),
            'slash': {'body': (-30, 0, 15), 'leg0L': (0, -50, 30), 'leg0R': (0, 30, -10), 'leg0Lk': (40, 0, 0), 'head': (25, 0, 0)},
            'block': dict({'body': (-25, 0, 0), 'root_y': .15}, **{'leg0L': (0, -55, -20), 'leg0R': (0, 55, 20)}),
            'jump-strike': dict({'root_z': .7, 'body': (25, 0, 0), 'head': (-10, 0, 0)}, **lift(40)),
            'hit-reaction': {'root_y': .3, 'body': (-35, 0, -15), 'head': (-25, 0, 20), 'leg0L': (0, -40, 0), 'leg2R': (0, 30, 0), 'tail': (30, 0, 0)}}

    def _wraith(self):
        J = self.joint
        J('hips', 'root', (0, 0, .8)); J('chest', 'hips', (0, 0, .4)); J('head', 'chest', (0, -.06, .42))
        rg = [(.17, .38), (.26, .1), (.4, -.4), (.55, -.85), (.62, -1.)]
        Vs, Fs, seg = [], [], 18
        for i, (r, z) in enumerate(rg):   # cloak cone with ragged hem
            for k in range(seg):
                a = 2 * math.pi * k / seg; zz = z - (.12 * ((k * 7) % 3) / 2 if i == len(rg) - 1 else 0)
                Vs.append((math.cos(a) * r, math.sin(a) * r * .8, zz))
        Fs = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(len(rg) - 1) for k in range(seg)]
        cm = C.toon('cr_cloak', '#1a1428', '#05030c', .6, self.P['glow'], .5)
        self.piece('hips', _obj(f'{self.name}_cloak', Vs, Fs, cm, th=.01, ink=.008, sub=1))
        self.seg('chest', (0, 0, -.1), (0, 0, .3), .2, .24, ink=.01)
        self.seg('head', (0, 0, 0), (0, -.04, .16), .13, .12, 2, mat=self.mb, ink=.006)
        self.eyes('head', [Vector((-.05, -.115, .1)), Vector((.05, -.115, .1))], .022)
        self.piece('head', C.prim('cube', (0, -.12, .02), (.06, .01, .012), mat=self.mg))
        for s in (1, -1):
            Vh, Fh = Ch.blade(Vector((s * .08, -.02, .2)), (s * .6, .3, 1), .32, .035, curl=Vector((s * .2, .6, -.2)), n=8, th=1.)
            self.piece('head', _obj(f'{self.name}_horn', Vh, Fh, mat('#1a1420', '#000000', .5, .3, .5), ink=.003, sub=1))
        hood = C.prim('sphere', (0, .035, .1), (.17, .16, .2), mat=cm, segments=16, ring_count=10); self.piece('head', hood, .006)
        for sd, s in ((1, 'L'), (-1, 'R')):
            J('sh' + s, 'chest', (sd * .26, 0, .22)); J('el' + s, 'sh' + s, (sd * .4, -.05, -.25)); J('wr' + s, 'el' + s, (sd * .1, -.35, -.15))
            self.seg('sh' + s, (0, 0, 0), (sd * .4, -.05, -.25), .08, .06); self.seg('el' + s, (0, 0, 0), (sd * .1, -.35, -.15), .06, .05)
            self.claws('wr' + s, (0, -.03, 0), (sd * .1, -1, -.3), 4, .42, .02, .03)
            for k in range(3):
                self.piece('wr' + s, C.prim('sphere', (0, -.02, 0), (.05, .05, .05), mat=self.mb, segments=10, ring_count=6), .003)
                break
        for i in range(8):   # floating glitch motes
            a = i * 2.4
            self.piece('hips', C.prim('cube', (math.cos(a) * .6, math.sin(a) * .5, -.4 + (i % 4) * .3), (.03, .03, .03), (a, a, 0), mat=self.mg))
        self.POSE = {
            'stance': {'root_z': .15, 'chest': (10, 0, 0), 'shL': (0, -20, -10), 'shR': (0, 20, 10), 'elL': (30, 0, 0), 'elR': (30, 0, 0)},
            'dash': {'root_z': .1, 'hips': (35, 0, 0), 'chest': (15, 0, 0), 'head': (-30, 0, 0), 'shL': (-50, 0, 30), 'shR': (-50, 0, -30)},
            'slash': {'root_z': .15, 'chest': (10, 0, 35), 'shR': (60, 0, 50), 'elR': (10, 0, 0), 'shL': (-20, 0, -20), 'head': (0, 0, -20)},
            'block': {'root_z': .1, 'chest': (-10, 0, 0), 'shL': (75, 0, -40), 'shR': (75, 0, 40), 'elL': (80, 0, 0), 'elR': (80, 0, 0)},
            'jump-strike': {'root_z': .7, 'hips': (20, 0, 0), 'chest': (20, 0, 0), 'shL': (160, 0, 20), 'shR': (160, 0, -20), 'elL': (10, 0, 0), 'elR': (10, 0, 0)},
            'hit-reaction': {'root_z': .1, 'root_y': .3, 'hips': (-20, 0, 0), 'chest': (-25, 0, -15), 'head': (-30, 0, 20), 'shL': (30, 0, 70), 'shR': (30, 0, -70)}}

    def fight(self, name, frame=None, loc=None, yaw=None):
        P = self.POSE[name]
        for k, j in self.J.items():
            j.rotation_euler = [math.radians(d) for d in P.get(k, (0, 0, 0))] if k != 'root' else j.rotation_euler
        if loc is not None: self.root.location = loc
        if yaw is not None: self.root.rotation_euler = (0, 0, math.radians(yaw))
        s = self.root.scale.x; Rz = Matrix.Rotation(self.root.rotation_euler.z, 3, 'Z')
        base = Vector(loc) if loc is not None else getattr(self, '_base', self.root.location.copy())
        self._base = base
        self.root.location = base + Rz @ Vector((0, P.get('root_y', 0) * s, P.get('root_z', 0) * s))
        if frame is not None:
            for j in self.J.values(): j.keyframe_insert('rotation_euler', frame=frame)
            self.root.keyframe_insert('location', frame=frame)
        bpy.context.view_layer.update(); return self

    def expr(self, e): pass

# ----------------------------------------------------------------------------------------------- spawn
def spawn(name, key=None, loc=(0, 0, 0), yaw=0., pose='stance', expr=None, outfit=True, weapon=True):
    """build preset `key` (default: name) -> dressed vrm.Actor or Creature, posed in `pose` (None: rest)"""
    key = key or name; P = CAST[key]
    if 'build' in P:
        cr = Creature(name, key, loc, yaw)
        if pose: cr.fight(pose, loc=loc, yaw=yaw)
        return cr
    a = V.Actor(name, key, preset=dict(P, defer_scale=True))
    a.fight = lambda n, frame=None, loc=loc, yaw=yaw, expr=True: fight(a, n, frame, loc, yaw, expr)
    H = _Head(a) if a.face else None; a.head = H
    if outfit:
        for piece, kw in P.get('outfit', []):
            PIECES[piece](a, H, **kw)
    if weapon and P.get('weapon'): arm(a, P['weapon'][0], **P['weapon'][1])
    a.arm.scale = (a.scale,) * 3
    a.expr(expr or P.get('expr', 'calm'))
    if pose: fight(a, pose, loc=loc, yaw=yaw, expr=expr is None)
    if expr: a.expr(expr)
    return a
