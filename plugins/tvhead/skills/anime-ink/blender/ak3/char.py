"""Rigged toon characters built by code: armature + skin-modifier garments (auto weights), head with front-projected
anime face texture, blade-spike hair, mitten/finger hands, shoes, coat skirt. Posed with IK targets in char space."""
import bpy, math, os
from mathutils import Vector, Matrix, Euler
from . import core as C

TEX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tex')

PAL = {
 'hunter':  dict(skin='#f6d2bc', hair='#1a1018', tip='#ff7a28', coat='#e8762a', coat2='#1c1a24', suit='#1a1c2c',
                 pants='#181a26', shoe='#e8e4dc', trim='#d8b04a', style='hunter', spikes='wild'),
 'mentor':  dict(skin='#f4dccc', hair='#eef2fa', tip='#c8d4ee', coat=None, suit='#16182a', pants='#16182a',
                 shoe='#101018', trim='#3a3c50', style='mentor', spikes='up', visor=True),
 'girl':    dict(skin='#f8dcc8', hair='#c0602a', tip='#e08a4a', coat=None, suit='#1a1c2c', pants='#1a1c2c',
                 shoe='#3a2a20', trim='#d8b04a', style='girl', spikes='bob'),
 'brute':   dict(skin='#d89a6a', hair='#1a1210', tip='#1a1210', coat=None, suit='#2a2a32', pants='#30303a',
                 shoe='#141414', trim='#c09040', style='brute', spikes='top', bulk=1.35),
 'villain': dict(skin='#f2d2c4', hair='#e07a90', tip='#ffb0c0', coat='#eeeae2', coat2='#2a1a20', suit='#1a1418',
                 pants='#1a1418', shoe='#e8e4dc', trim='#a01828', style='villain', spikes='wild'),
}

def _bone(eb, name, h, t, parent=None, connect=False):
    b = eb.new(name); b.head = h; b.tail = t
    if parent: b.parent = eb[parent]; b.use_connect = connect
    return b

def _J(bulk=1.):
    s = bulk
    J = dict(
        hips=(0, 0, .98), spine=(0, 0, 1.12), chest=(0, 0, 1.30), neck=(0, 0, 1.46), head=(0, .0, 1.53), top=(0, 0, 1.82),
    )
    for k, sd in (('L', 1), ('R', -1)):
        J['clav' + k] = (sd * .03, 0, 1.42); J['sh' + k] = (sd * .19 * s, 0, 1.42)
        J['el' + k] = (sd * .36 * s, .02, 1.20); J['wr' + k] = (sd * .50 * s, -.02, 1.01); J['hd' + k] = (sd * .55 * s, -.03, .93)
        J['hp' + k] = (sd * .10 * s, 0, .95); J['kn' + k] = (sd * .11 * s, -.02, .52); J['an' + k] = (sd * .12 * s, .02, .09)
        J['to' + k] = (sd * .12 * s, -.14, .03)
    return J

def build_armature(name, J):
    ad = bpy.data.armatures.new(name + '_arm'); ao = bpy.data.objects.new(name, ad); C.link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    eb = ad.edit_bones
    _bone(eb, 'root', (0, 0, 0), (0, .3, 0))
    _bone(eb, 'hips', J['hips'], J['spine'], 'root')
    _bone(eb, 'spine', J['spine'], J['chest'], 'hips', True)
    _bone(eb, 'chest', J['chest'], J['neck'], 'spine', True)
    _bone(eb, 'neck', J['neck'], J['head'], 'chest', True)
    _bone(eb, 'head', J['head'], J['top'], 'neck', True)
    for k in 'LR':
        _bone(eb, 'clav.' + k, J['clav' + k], J['sh' + k], 'chest')
        _bone(eb, 'uarm.' + k, J['sh' + k], J['el' + k], 'clav.' + k, True)
        _bone(eb, 'farm.' + k, J['el' + k], J['wr' + k], 'uarm.' + k, True)
        _bone(eb, 'hand.' + k, J['wr' + k], J['hd' + k], 'farm.' + k, True)
        _bone(eb, 'thigh.' + k, J['hp' + k], J['kn' + k], 'hips')
        _bone(eb, 'shin.' + k, J['kn' + k], J['an' + k], 'thigh.' + k, True)
        b = _bone(eb, 'foot.' + k, J['an' + k], J['to' + k], 'shin.' + k, True)
        b.use_inherit_rotation = False
        for nm in ('hand.' + k,):
            pass
        # IK targets / poles (unparented to body chain, parented to root)
        _bone(eb, 'ik_hand.' + k, J['wr' + k], (J['wr' + k][0], J['wr' + k][1] - .1, J['wr' + k][2]), 'root')
        _bone(eb, 'pole_arm.' + k, (J['el' + k][0] + (.1 if k == 'L' else -.1), .5, J['el' + k][2]),
              (J['el' + k][0], .6, J['el' + k][2]), 'root')
        _bone(eb, 'ik_foot.' + k, J['an' + k], (J['an' + k][0], J['an' + k][1] - .1, J['an' + k][2]), 'root')
        _bone(eb, 'pole_leg.' + k, (J['kn' + k][0], -.6, J['kn' + k][2]), (J['kn' + k][0], -.7, J['kn' + k][2]), 'root')
    for b in eb:
        if b.name.startswith(('ik_', 'pole_', 'root')): b.use_deform = False
    bpy.ops.object.mode_set(mode='POSE')
    pb = ao.pose.bones
    for k in 'LR':
        c = pb['farm.' + k].constraints.new('IK'); c.target = ao; c.subtarget = 'ik_hand.' + k
        c.pole_target = ao; c.pole_subtarget = 'pole_arm.' + k; c.chain_count = 2; c.pole_angle = math.radians(-90 if k == 'L' else -90)
        c = pb['shin.' + k].constraints.new('IK'); c.target = ao; c.subtarget = 'ik_foot.' + k
        c.pole_target = ao; c.pole_subtarget = 'pole_leg.' + k; c.chain_count = 2; c.pole_angle = math.radians(-90)
        c = pb['hand.' + k].constraints.new('COPY_ROTATION'); c.target = ao; c.subtarget = 'ik_hand.' + k; c.influence = 0.
    for b in pb: b.rotation_mode = 'XYZ'
    bpy.ops.object.mode_set(mode='OBJECT')
    return ao

def skin_obj(name, pts, edges, radii, mat, levels=2):
    me = bpy.data.meshes.new(name); me.from_pydata(pts, edges, []); me.update()
    o = bpy.data.objects.new(name, me); C.link(o)
    sk = o.modifiers.new('skin', 'SKIN'); sk.use_smooth_shade = True; sk.branch_smoothing = .6
    for i, r in enumerate(radii):
        o.data.skin_vertices[0].data[i].radius = r
    o.data.skin_vertices[0].data[0].use_root = True
    ss = o.modifiers.new('ss', 'SUBSURF'); ss.levels = levels; ss.render_levels = levels
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    return o

def chain(P, a, b, n, ra, rb, pts, edges, radii, start=None):
    """add n segments from point a to b with radius lerp; returns last index"""
    A, B = Vector(a), Vector(b)
    prev = start
    for i in range(n + 1):
        if i == 0 and start is not None: continue
        t = i / n; pts.append(tuple(A.lerp(B, t)))
        radii.append(tuple(ra[j] + (rb[j] - ra[j]) * t for j in range(2)))
        idx = len(pts) - 1
        if prev is not None: edges.append((prev, idx))
        prev = idx
    return prev

def bind(o, ao):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active = ao
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')

def bone_parent(o, ao, bone):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = ao; o.parent_type = 'BONE'; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw

def blade(root, d, L, w, curl=Vector((0, 0, 0)), n=6, th=.35):
    """tapered curved hair blade: loft of flattened diamonds along quadratic bezier"""
    root = Vector(root); d = Vector(d).normalized()
    side = d.cross(Vector((0, 0, 1)))
    if side.length < .1: side = d.cross(Vector((1, 0, 0)))
    side.normalize(); nrm = side.cross(d).normalized()
    P1 = root + d * L * .5; P2 = root + d * L + curl * L
    V, F = [], []
    for i in range(n + 1):
        t = i / n
        p = root * (1 - t) ** 2 + P1 * 2 * t * (1 - t) + P2 * t * t
        ww = w * (1 - t) ** .9
        V += [tuple(p + side * ww), tuple(p + nrm * ww * th), tuple(p - side * ww), tuple(p - nrm * ww * th)]
    for i in range(n):
        a = i * 4; b = a + 4
        for k in range(4):
            F.append((a + k, a + (k + 1) % 4, b + (k + 1) % 4, b + k))
    tip = len(V); V.append(tuple(P2 + (P2 - (root * 0 + P1)).normalized() * .002))
    a = n * 4
    for k in range(4): F.append((a + k, a + (k + 1) % 4, tip))
    return V, F

def fix_normals(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')

def weights(o, ao, fn):
    """manual skinning: fn(co)->{bone: w}"""
    groups = {}
    for v in o.data.vertices:
        for b, w in fn(v.co).items():
            if w <= 0: continue
            if b not in groups: groups[b] = o.vertex_groups.new(name=b)
            groups[b].add([v.index], w, 'REPLACE')
    m = o.modifiers.new('arm', 'ARMATURE'); m.object = ao
    o.parent = ao
    # put armature first
    while o.modifiers[0].name != 'arm': bpy.ops.object.modifier_move_up({'object': o}, modifier='arm') if False else o.modifiers.move(len(o.modifiers) - 1, 0)

def merge(parts):
    V, F = [], []
    for v, f in parts:
        o = len(V); V += v; F += [tuple(i + o for i in ff) for ff in f]
    return V, F

def head_mesh(name, mat, w=.105, d=.112, h=.122):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1)
    o = bpy.context.active_object; o.name = name
    me = o.data
    for v in me.vertices:
        x, y, z = v.co
        if z < 0:
            t = min(1, -z)
            x *= 1 - .38 * t ** 2.4
            y = y * (1 - .22 * t ** 2) - .10 * t ** 3 * (1 if y < 0 else 0)
            z *= 1.12
        if y > 0: y *= 1.08
        v.co = (x * w, y * d, z * h)
    # front-projected UVs; back faces map to transparent corner
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    uv = me.uv_layers.new(name='UV'); me.uv_layers.active = uv
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if co.y < .02:
                uv.data[li].uv = (co.x / (2 * .11) + .5, co.z / (2 * .14) + .5)
            else:
                uv.data[li].uv = (.002, .002)
    for p in me.polygons: p.use_smooth = True
    o.data.materials.append(mat)
    return o

def hair_mesh(kind, spikes, hc, w=.105, h=.122):
    parts = []
    import random; R = random.Random(hash(kind) & 0xffff)
    def S(theta, phi, L, wd, curl=(0, 0, 0), up=0.):
        # point on scalp (spherical, theta azimuth from front -Y, phi elevation)
        x = math.sin(theta) * math.cos(phi) * w * 1.02
        y = -math.cos(theta) * math.cos(phi) * w * 1.1
        z = math.sin(phi) * h * 1.02 + .01
        root = Vector((x, y, z)); d = (root.normalized() + Vector((0, 0, up))).normalized()
        parts.append(blade(root, d, L, wd, Vector(curl)))
    # cap
    if spikes in ('wild', 'up', 'top'):
        n = 34 if spikes != 'top' else 14
        for i in range(n):
            th = math.pi * 2 * i / n + R.uniform(-.12, .12)
            back = .5 + .5 * -math.cos(th)          # 0 front .. 1 back
            for ph in ((.35, .7, 1.05) if spikes != 'top' else (.9,)):
                L = R.uniform(.10, .17) * (1.25 if spikes == 'up' else 1.) * (.7 + .5 * back)
                sweep = (0, .5 + .4 * back, .35 if spikes == 'up' else -.15 - .4 * back)
                S(th, ph + R.uniform(-.08, .08), L, R.uniform(.026, .036), sweep, up=.9 if spikes == 'up' else .1)
        for i in range(9):  # back hanging
            th = math.pi + R.uniform(-1.3, 1.3)
            S(th, R.uniform(-.1, .3), R.uniform(.08, .13), .04, (0, 0, -.9), up=-.6)
    if spikes == 'bob':
        for i in range(30):
            th = math.pi * 2 * i / 30
            S(th, .75, .2, .06, (0, 0, -1.4), up=-.2)
        for i in range(16):
            th = math.pi * 2 * i / 16 + .1
            if abs(math.sin(th / 2)) < .25: continue
            S(th, .1, .14, .05, (0, 0, -1.2), up=-.7)
    # bangs over forehead
    nb = 7 if spikes != 'top' else 0
    for i in range(nb):
        th = -.75 + 1.5 * i / (nb - 1) + R.uniform(-.06, .06)
        root = Vector((math.sin(th) * w * .8, -math.cos(th) * w * .75, h * .95))
        tipz = R.uniform(.25, .45) if spikes != 'up' else .75
        d = Vector((math.sin(th) * .25, -.55, -1.)).normalized()
        L = h * (1.05 - tipz) * (1.15 if spikes == 'bob' else 1.)
        parts.append(blade(root, d, L, .034 if spikes != 'bob' else .05, Vector((math.sin(th) * .3, -.25, 0)), th=.3))
    # skull cap
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1)
    cap = bpy.context.active_object
    V = [(v.co.x * w * 1.06, v.co.y * w * 1.13 + .004, v.co.z * h * 1.05 + .008) for v in cap.data.vertices]
    F = [tuple(p.vertices) for p in cap.data.polygons
         if min(cap.data.vertices[i].co.z - (.28 - .9 * ((cap.data.vertices[i].co.y + 1) / 2) ** 1.4) for i in p.vertices) > 0]
    bpy.data.objects.remove(cap)
    parts.append((V, F))
    V, F = merge(parts)
    return V, F

def hand_geo(pose='relax', side=1, sc=1.):
    """mitten-level hand with 4 fingers + thumb; finger curls by pose. Local: wrist at origin, fingers along -Z."""
    curls = {'relax': (.5, .6, .7, .8, .3), 'fist': (1.6, 1.6, 1.6, 1.6, .9), 'open': (.1, .05, .1, .15, .1),
             'grip': (1.35, 1.4, 1.45, 1.5, .8), 'point': (0, 1.6, 1.6, 1.6, .9), 'sign': (0, 0, 1.6, 1.6, .9),
             'claw': (.9, .9, .9, .9, .6)}[pose]
    parts = []
    bpy.ops.mesh.primitive_cube_add(size=1); cb = bpy.context.active_object
    pv = [(v.co.x * .075, v.co.y * .028, v.co.z * .08 - .045) for v in cb.data.vertices]
    pf = [tuple(p.vertices) for p in cb.data.polygons]; bpy.data.objects.remove(cb)
    parts.append((pv, pf))
    def finger(x0, L, r, curl, base_rot=0.):
        V, F = [], []
        p = Vector((x0, 0, -.085)); d = Vector((math.sin(base_rot), 0, -math.cos(base_rot)))
        segs = (L * .45, L * .32, L * .28)
        ring = 6
        pts = [p.copy()]
        for i, s in enumerate(segs):
            ang = curl * (1.0 if i else .8) * .7
            d = Matrix.Rotation(-ang, 3, 'X') @ d
            p = p + d * s; pts.append(p.copy())
        for i, q in enumerate(pts):
            rr = r * (1 - .25 * i / len(pts))
            for k in range(ring):
                a = 2 * math.pi * k / ring
                V.append(tuple(q + Vector((math.cos(a) * rr, math.sin(a) * rr * .9, 0))))
        for i in range(len(pts) - 1):
            for k in range(ring):
                a, b = i * ring + k, i * ring + (k + 1) % ring
                F.append((a, b, b + ring, a + ring))
        tip = len(V); V.append(tuple(pts[-1] + d * r * .8))
        for k in range(ring): F.append(((len(pts) - 1) * ring + k, (len(pts) - 1) * ring + (k + 1) % ring, tip))
        F.append(tuple(range(ring - 1, -1, -1)))
        return V, F
    xs = (.028, .009, -.010, -.028); Ls = (.075, .085, .08, .065)
    for i in range(4):
        parts.append(finger(xs[i] * side, Ls[i], .0105, curls[i], -.06 * (i - 1.5) * side))
    # thumb
    V, F = finger(0, .06, .012, curls[4])
    M = Matrix.Translation((.04 * side, -.012, -.02)) @ Matrix.Rotation(math.radians(-50 * side), 4, 'Y') @ Matrix.Rotation(math.radians(30), 4, 'X') @ Matrix.Translation((0, 0, .085))
    V = [tuple(M @ Vector(v)) for v in V]
    parts.append((V, F))
    V, F = merge(parts)
    return [(x * sc, y * sc, z * sc) for x, y, z in V], F

class Char:
    def __init__(self, name, kind='hunter', s=1., hand_pose=('relax', 'relax'), expr='calm', detail=2):
        self.name, self.kind = name, kind
        P = self.P = PAL[kind]; bulk = P.get('bulk', 1.)
        J = self.J = _J(bulk)
        ink = .006
        self.ao = ao = build_armature(name, J)
        mskin = C.toon(kind + '_skin', P['skin'], '#c06070', .45, '#ffffff', 0.)
        msuit = C.toon(kind + '_suit', P['suit'], '#2a2050', .55, '#8ab0ff', .35, spec=.0)
        mpants = C.toon(kind + '_pants', P['pants'], '#2a2050', .55, '#8ab0ff', .25)
        mhair = C.toon(kind + '_hair', P['hair'], '#3a2a70', .5, '#9ab8ff', .45, spec=.0)
        mshoe = C.toon(kind + '_shoe', P['shoe'], '#5a5080', .5)
        mtrim = C.toon(kind + '_trim', P['trim'], '#5a3a20', .5, spec=.8)
        self.parts = []
        # torso jacket + sleeves
        pts, ed, rr = [], [], []
        b = bulk
        i0 = chain(None, (0, 0, .90), J['hips'], 1, (.15 * b, .11 * b), (.155 * b, .115 * b), pts, ed, rr)
        i1 = chain(None, J['hips'], J['chest'], 3, (.15 * b, .11 * b), (.17 * b, .12 * b), pts, ed, rr, i0)
        i2 = chain(None, J['chest'], (0, 0, 1.45), 2, (.17 * b, .12 * b), (.06, .06), pts, ed, rr, i1)
        for k in 'LR':
            sh = chain(None, (0, 0, 1.40), J['sh' + k], 2, (.14 * b, .11 * b), (.088 * b, .088 * b), pts, ed, rr, i1 + 0)
            el = chain(None, J['sh' + k], J['el' + k], 3, (.088 * b, .088 * b), (.066 * b, .066 * b), pts, ed, rr, sh)
            chain(None, J['el' + k], J['wr' + k], 3, (.066 * b, .066 * b), (.052 * b, .052 * b), pts, ed, rr, el)
        jacket = skin_obj(name + '_jacket', pts, ed, rr, msuit, detail)
        # legs
        pts, ed, rr = [], [], []
        i0 = chain(None, (0, 0, 1.0), (0, 0, .9), 1, (.15 * b, .11 * b), (.15 * b, .11 * b), pts, ed, rr)
        for k in 'LR':
            h = chain(None, (0, 0, .9), J['hp' + k], 1, (.155 * b, .115 * b), (.12 * b, .12 * b), pts, ed, rr, i0)
            kn = chain(None, J['hp' + k], J['kn' + k], 3, (.12 * b, .12 * b), (.082 * b, .082 * b), pts, ed, rr, h)
            chain(None, J['kn' + k], (J['an' + k][0], J['an' + k][1], .10), 3, (.082 * b, .082 * b), (.07 * b, .07 * b), pts, ed, rr, kn)
        pants = skin_obj(name + '_pants', pts, ed, rr, mpants, detail)
        # neck
        pts, ed, rr = [], [], []
        chain(None, (0, 0, 1.40), (0, .005, 1.56), 2, (.05, .05), (.045, .045), pts, ed, rr)
        neck = skin_obj(name + '_neck', pts, ed, rr, mskin, 1)
        for o in (jacket, pants, neck):
            C.outline(o, ink); bind(o, ao); self.parts.append(o)
        # collar
        col = C.prim('cyl', (0, .0, 1.47), (.075, .07, .045), mat=msuit, vertices=24)
        C.smooth(col, 1); C.outline(col, ink); bone_parent(col, ao, 'chest'); self.parts.append(col)
        for z in (1.36, 1.26, 1.16, 1.06):
            btn = C.prim('sphere', (0, -.122 * b, z), (.012, .008, .012), mat=mtrim, segments=10, ring_count=6)
            bone_parent(btn, ao, 'chest' if z > 1.25 else 'spine'); self.parts.append(btn)
        # coat (open long coat / haori)
        if P.get('coat'):
            mcoat = C.toon(kind + '_coat', P['coat'], '#5a3060', .5, '#ffe0b0', .3)
            pts, ed, rr = [], [], []
            for k in 'LR':
                sd = 1 if k == 'L' else -1
                a = chain(None, (sd * .08, 0, 1.40), J['sh' + k], 2, (.1 * b, .095), (.1 * b, .1 * b), pts, ed, rr)
                e = chain(None, J['sh' + k], J['el' + k], 3, (.1 * b, .1 * b), (.09 * b, .09 * b), pts, ed, rr, a)
                chain(None, J['el' + k], Vector(J['wr' + k]) * 0.92 + Vector(J['el' + k]) * .08, 2, (.09 * b, .09 * b), (.105 * b, .105 * b), pts, ed, rr, e)
            sl = skin_obj(name + '_sleeves', pts, ed, rr, mcoat, detail)
            C.outline(sl, ink); bind(sl, ao); self.parts.append(sl)
            # coat body: open tube from shoulders to knees, front gap
            V, F = [], []
            rings = 9; seg = 28
            for i in range(rings):
                t = i / (rings - 1); z = 1.42 - t * .92
                rx = (.185 + .07 * t) * b; ry = (.135 + .07 * t) * b
                for k in range(seg + 1):
                    a = -math.pi / 2 + .32 + (2 * math.pi - .64) * k / seg
                    V.append((math.cos(a) * rx, math.sin(a) * ry, z))
            for i in range(rings - 1):
                for k in range(seg):
                    a = i * (seg + 1) + k
                    F.append((a, a + 1, a + seg + 2, a + seg + 1))
            coat = C.new_mesh_obj(name + '_coat', V, F, mcoat)
            sol = coat.modifiers.new('th', 'SOLIDIFY'); sol.thickness = .012
            bpy.context.view_layer.objects.active = coat; bpy.ops.object.modifier_apply(modifier='th')
            C.smooth(coat, 1); C.outline(coat, ink)
            def cw(co, J=J):
                z = co.z
                if z > 1.2: return {'chest': 1.}
                if z > 1.0: t = (z - 1.0) / .2; return {'chest': t, 'spine': 1 - t}
                if z > .92: return {'spine': .5, 'hips': .5}
                side = 'L' if co.x > 0 else 'R'
                t = min(1, (.92 - z) / .3) * min(1, abs(co.x) / .07)
                return {'hips': 1 - t * .9, 'thigh.' + side: t * .9}
            weights(coat, ao, cw); self.parts.append(coat)
            # hem band
        # head
        st = P['style']
        self.face_imgs = {}
        tex = os.path.join(TEX, f'face_{st}_{expr}.png')
        self.mface = C.toon(kind + '_face_' + expr, P['skin'], '#c06070', .42, tex=tex, split=.42)
        hd = self.head = head_mesh(name + '_head', self.mface)
        hd.location = (0, 0, 1.665); hd.scale = (1.14, 1.14, 1.14)
        C.outline(hd, .004)
        bone_parent(hd, ao, 'head'); self.parts.append(hd)
        for sd in (1, -1):
            ear = C.prim('sphere', (sd * .116, .01, 1.652), (.016, .01, .026), mat=mskin, segments=12, ring_count=8)
            C.outline(ear, .003); bone_parent(ear, ao, 'head'); self.parts.append(ear)
        V, F = hair_mesh(kind, P['spikes'], P['hair'])
        hair = C.new_mesh_obj(name + '_hair', [(x * 1.14, y * 1.14, z * 1.14 + 1.665) for x, y, z in V], F, mhair)
        fix_normals(hair)
        # tips colour via second material on far vertices
        if P['tip'] != P['hair']:
            mtip = C.toon(kind + '_tip', P['tip'], '#7a2a40', .45, '#ffffff', .2, spec=.4)
            hair.data.materials.append(mtip)
            ii = len(hair.data.materials) - 1
            ctr = Vector((0, 0, 1.655))
            for p in hair.data.polygons:
                if (Vector(p.center) - ctr).length > .205: p.material_index = ii
        C.outline(hair, .004)
        bone_parent(hair, ao, 'head'); self.parts.append(hair)
        if P.get('visor'):
            vm = C.toon('visor', '#0c0c14', '#000000', .3, '#5a6aa0', .5, spec=.6)
            bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1, depth=1, location=(0, 0, 1.665))
            v = bpy.context.active_object; v.scale = (.112, .122, .034)
            v.data.materials.append(vm); C.outline(v, .003)
            bone_parent(v, ao, 'head'); self.parts.append(v)
        # hands
        self.hands = {}
        for k, hp in zip('LR', hand_pose):
            self.set_hand(k, hp, mskin)
        # shoes
        for k in 'LR':
            sd = 1 if k == 'L' else -1
            sh = C.prim('sphere', (J['an' + k][0], -.045, .065), (.065 * b, .135 * b, .07), mat=mshoe, segments=16, ring_count=10)
            C.outline(sh, ink); bone_parent(sh, ao, 'foot.' + k); self.parts.append(sh)
        self.mskin = mskin
        self.weapon = None

    def set_hand(self, k, pose, mskin=None):
        mskin = mskin or self.mskin
        if k in self.hands: bpy.data.objects.remove(self.hands[k])
        sd = 1 if k == 'L' else -1
        V, F = hand_geo(pose, sd)
        o = C.new_mesh_obj(f'{self.name}_hand{k}', V, F, mskin)
        C.smooth(o, 1); C.outline(o, .003)
        # orient along hand bone direction in rest
        J = self.J; a, bb = Vector(J['wr' + k]), Vector(J['hd' + k])
        q = (bb - a).normalized().to_track_quat('-Z', 'Y')
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q; o.location = a; o.scale = (1.3, 1.3, 1.3)
        bone_parent(o, self.ao, 'hand.' + k)
        self.hands[k] = o

    def sword(self, k='R', length=.95, col='#cfd8e8', guard='#d8b04a'):
        mb = C.toon('blade', col, '#40507a', .5, '#ffffff', .4, spec=.9)
        mh = C.toon('hilt', '#1a1418', '#000000', .4)
        mg = C.toon('guard', guard, '#5a3a20', .5, spec=.8)
        J = self.J; a = Vector(J['wr' + k]); bb = Vector(J['hd' + k])
        d = (bb - a).normalized()
        # blade along local -Z of hand => point forward from fist: we build along +Y then parent to hand bone
        objs = []
        h = C.prim('cyl', (0, 0, 0), (.014, .014, .11), mat=mh, vertices=10); objs.append(h)
        g = C.prim('cyl', (0, 0, .12), (.045, .045, .008), mat=mg, vertices=8); objs.append(g)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .12 + length / 2)); bl = bpy.context.active_object
        bl.scale = (.012, .032, length); bl.data.materials.append(mb)
        bpy.context.view_layer.objects.active = bl; bpy.ops.object.transform_apply(scale=True)
        for v in bl.data.vertices:
            if v.co.z > .12 + length * .96: v.co.y *= .1; v.co.y -= .02
        objs.append(bl)
        for o in objs:
            bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = bl; bpy.ops.object.join()
        sw = bpy.context.active_object; C.outline(sw, .004)
        # grip at hand: sword axis = hand forward rotated so blade points along fingers' perpendicular
        hq = (bb - a).normalized().to_track_quat('-Z', 'Y')
        sw.rotation_mode = 'QUATERNION'
        sw.rotation_quaternion = hq @ Euler((math.radians(-90), 0, 0)).to_quaternion()
        sw.location = a + d * .05
        bone_parent(sw, self.ao, 'hand.' + k)
        self.weapon = sw
        return sw

    # ---- posing (char space: x right of char(L=+x), -y forward, z up)
    def pose(self, loc=(0, 0, 0), yaw=0., hips=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0),
             hand_L=None, hand_R=None, foot_L=None, foot_R=None, elbow_L=None, elbow_R=None, knee_L=None, knee_R=None,
             hip_drop=0., wrist_L=(0, 0, 0), wrist_R=(0, 0, 0), frame=None):
        ao = self.ao; pb = ao.pose.bones
        ao.location = loc; ao.rotation_euler = (0, 0, math.radians(yaw))
        R = lambda v: tuple(math.radians(x) for x in v)
        pb['hips'].location = (0, 0, 0)
        pb['root'].location = (0, 0, 0)
        pb['hips'].rotation_euler = R(hips); pb['spine'].rotation_euler = R(spine); pb['chest'].rotation_euler = R(chest)
        pb['neck'].rotation_euler = R(neck); pb['head'].rotation_euler = R(head)
        # hip drop: move hips bone along its local Y (=world up in rest)
        pb['hips'].location = (0, -hip_drop, 0) if False else (0, 0, 0)
        if hip_drop:
            pb['hips'].location = (0, -hip_drop, 0)
        J = self.J
        def tgt(name, rest, want):
            if want is None: pb[name].location = (0, 0, 0); return
            d = Vector(want) - Vector(rest)
            # ik bones point -Y in armature; bone local axes: Y along bone (-Y world), so map world d -> local
            bone = ao.data.bones[name]
            M = bone.matrix_local.to_3x3().inverted()
            pb[name].location = M @ d
        tgt('ik_hand.L', J['wrL'], hand_L); tgt('ik_hand.R', J['wrR'], hand_R)
        tgt('ik_foot.L', J['anL'], foot_L); tgt('ik_foot.R', J['anR'], foot_R)
        for nm, rest, want in (('pole_arm.L', (J['elL'][0] + .1, .5, J['elL'][2]), elbow_L), ('pole_arm.R', (J['elR'][0] - .1, .5, J['elR'][2]), elbow_R),
                               ('pole_leg.L', (J['knL'][0], -.6, J['knL'][2]), knee_L), ('pole_leg.R', (J['knR'][0], -.6, J['knR'][2]), knee_R)):
            tgt(nm, rest, want)
        for k, w in (('L', wrist_L), ('R', wrist_R)):
            pb['hand.' + k].rotation_euler = R(w)
        if frame is not None:
            for b in pb:
                b.keyframe_insert('location', frame=frame); b.keyframe_insert('rotation_euler', frame=frame)
            ao.keyframe_insert('location', frame=frame); ao.keyframe_insert('rotation_euler', frame=frame)
        bpy.context.view_layer.update()

    def face(self, expr):
        P = self.P; st = P['style']
        tex = os.path.join(TEX, f'face_{st}_{expr}.png')
        m = C.toon(self.kind + '_face_' + expr, P['skin'], '#c06070', .42, tex=tex, split=.42)
        self.head.data.materials[0] = m
