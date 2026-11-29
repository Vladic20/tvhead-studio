"""Nature / traditional location presets for vertical (9:16) toon shots. All geometry, textures and skies are
authored here in bpy (no external assets).

    from ak3.sets import nature as N
    S = N.build('shrine', seed=0)          # or N.shrine(seed=0, gates=3, fog=True)
    N.use_camera(S, 'wide')                # suggested cameras: S['cameras'][name] = dict(loc, target, lens, roll)
    S['anchors']['hero']                   # dict(loc=(x, y, z), yaw=deg); yaw 0 faces -Y (towards the default camera)
    S['lights']                            # light rig: key / fill / rim objects + 'practicals' list

Presets: shrine, forest, cliff, beach, snow, interior (see PRESETS). Preview / contact sheet:
    blender -b -P ak3/sets/nature.py -- <preset|all> <out_dir> [samples]
Run without --factory-startup like the other ak3 scripts. On a CPU-only box (llvmpipe) the first forest frame
spends ~10 min in setup at 540x960; later frames take ~20 s. Each other set renders in ~25 s at 4 samples.
"""
import bpy, bmesh, math, random, os, sys
import numpy as np
from mathutils import Vector, Matrix, Euler, noise

if __package__ in (None, ''):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from ak3 import core as C
else:
    from .. import core as C

# ------------------------------------------------------------------ mesh builder
class MB:
    """Accumulates primitives into one bmesh (one object, several materials) -> cheap to instance."""
    def __init__(s):
        s.bm = bmesh.new(); s.mats = []; s.uv = s.bm.loops.layers.uv.verify(); s.flat = set()

    def _tag(s, n0, mat, smooth):
        s.bm.faces.ensure_lookup_table()
        if mat not in s.mats: s.mats.append(mat)
        mi = s.mats.index(mat)
        for i in range(n0, len(s.bm.faces)):
            f = s.bm.faces[i]; f.material_index = mi; f.smooth = smooth

    def add(s, kind, loc=(0, 0, 0), size=(1, 1, 1), rot=(0, 0, 0), mat=None, seg=8, top=0., sub=1, smooth=None):
        if isinstance(size, (int, float)): size = (size, size, size)
        M = Matrix.LocRotScale(Vector(loc), Euler(rot).to_quaternion(), Vector(size))
        n0 = len(s.bm.faces); bm = s.bm
        if kind == 'cube': bmesh.ops.create_cube(bm, size=2, matrix=M)
        elif kind == 'cyl': bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=1, radius2=1, depth=2, matrix=M)
        elif kind == 'cone': bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=1, radius2=top, depth=2, matrix=M)
        elif kind == 'sphere': bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(4, seg // 2), radius=1, matrix=M)
        elif kind == 'ico': bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1, matrix=M)
        s._tag(n0, mat, kind in ('sphere', 'cyl', 'cone') if smooth is None else smooth)
        return s

    def seg(s, p0, p1, r0, r1=None, mat=None, n=6, smooth=True):
        """tapered cylinder between two points"""
        p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
        if L < 1e-5: return s
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        M = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
        n0 = len(s.bm.faces)
        bmesh.ops.create_cone(s.bm, cap_ends=True, segments=n, radius1=r0, radius2=r0 if r1 is None else r1, depth=L, matrix=M)
        s._tag(n0, mat, smooth); return s

    def grid(s, fn, nu, nv, mat=None, smooth=True, closed_u=False):
        """parametric sheet: fn(u, v) -> xyz with u, v in [0, 1]"""
        bm = s.bm; n0 = len(bm.faces)
        V = [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + (0 if closed_u else 1))]
        cols = nu if closed_u else nu
        for i in range(cols):
            a, b = V[i], V[(i + 1) % len(V)]
            for j in range(nv):
                bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
        s._tag(n0, mat, smooth); return s

    def loft(s, rings, mat=None, smooth=True, cap=True):
        """rings: list of equal-length vertex loops (closed); joined in order"""
        bm = s.bm; n0 = len(bm.faces)
        R = [[bm.verts.new(p) for p in r] for r in rings]
        n = len(R[0])
        for a, b in zip(R, R[1:]):
            for k in range(n):
                bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
        if cap:
            bm.faces.new(list(reversed(R[0]))); bm.faces.new(R[-1])
        s._tag(n0, mat, smooth); return s

    def obj(s, name, ink=0., uvk=1., coll=None, shadow=True):
        me = bpy.data.meshes.new(name); s.bm.normal_update(); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(m)
        _uvbox(me, uvk)
        o = bpy.data.objects.new(name, me); (coll or _COLL[0] or bpy.context.scene.collection).objects.link(o)
        if ink: C.outline(o, ink)
        o.visible_shadow = shadow
        return o

def _uvbox(me, k=1.):
    """world-scale box projection UVs (k tiles per metre)"""
    if not len(me.polygons): return
    uv = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name='UV')
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    lv = np.empty(len(me.loops), dtype=np.int64); me.loops.foreach_get('vertex_index', lv)
    nr = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', nr); nr = nr.reshape(-1, 3)
    tot = np.empty(len(me.polygons), dtype=np.int64); me.polygons.foreach_get('loop_total', tot)
    ax = np.repeat(np.argmax(np.abs(nr), 1), tot); c = co[lv]
    u = np.where(ax == 0, c[:, 1], c[:, 0]); v = np.where(ax == 2, c[:, 1], c[:, 2])
    uv.data.foreach_set('uv', (np.stack([u, v], 1) * k).ravel())

_COLL = [None]

def _collection(name):
    _TEX.clear(); C._MATS.clear(); C.INK = None   # caches would point at data freed by C.reset()
    co = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(co); _COLL[0] = co
    lc = bpy.context.view_layer.layer_collection.children.get(co.name)
    if lc: bpy.context.view_layer.active_layer_collection = lc
    return co

def inst(src, loc, rz=0., s=1., rot=None):
    """linked duplicate (shares mesh + materials, own modifiers)"""
    o = src.copy(); (_COLL[0] or bpy.context.scene.collection).objects.link(o)
    o.location = loc; o.rotation_euler = rot if rot else (0, 0, rz)
    o.scale = (s, s, s) if isinstance(s, (int, float)) else s
    return o

def _hide(o):
    o.hide_render = True; o.hide_viewport = True; return o

# ------------------------------------------------------------------ procedural line textures (ink over base colour)
_TEX = {}
def tex(kind, seed=0, n=256):
    key = (kind, seed)
    if key in _TEX: return _TEX[key]
    y, x = np.mgrid[0:n, 0:n].astype(np.float64) / n
    rg = np.random.default_rng(seed)
    fr = lambda t: t - np.floor(t)
    tau = 2 * np.pi; col = (.04, .03, .06)
    if kind == 'planks':
        row = np.floor(y * 4); off = fr(np.sin(row * 12.9898) * 43758.5)
        a = np.maximum((fr(y * 4) < .035) * .85, (fr(x * 2 + off) < .012) * .8)
        a = np.maximum(a, .28 * (np.sin(tau * (y * 20 + .35 * np.sin(tau * (x * 3 + off)))) > .93))
    elif kind == 'tiles':
        a = np.maximum((fr(x * 8) < .16) * .55, (fr(y * 6) < .07) * .75)
    elif kind == 'stone':
        row = np.floor(y * 3)
        a = np.maximum((fr(y * 3) < .035) * .8, (fr(x * 2 + .5 * row) < .025) * .8)
        a = np.maximum(a, (rg.random((n, n)) < .025) * .35)
    elif kind == 'gravel':
        a = (rg.random((n, n)) < .08) * .3 + (rg.random((n, n)) < .01) * .4
    elif kind == 'tatami':
        a = (fr(y * 64) < .3) * .22 + (fr(x * 4) < .01) * .3
    elif kind == 'bark':
        a = (np.sin(tau * (x * 10 + .2 * np.sin(tau * y * 3))) > .7) * .45 + (rg.random((n, n)) < .03) * .3
    elif kind == 'sand':
        a = (rg.random((n, n)) < .05) * .18 + (np.sin(tau * (y * 6 + .15 * np.sin(tau * x * 2))) > .97) * .25
    elif kind == 'wave':     # fusuma painting: ink ridges + mist bands
        a = np.zeros((n, n))
        for k in range(4):
            h = .2 + k * .18 + .07 * np.sin(tau * (x * (k + 1) + k * .3)) + .03 * np.sin(tau * x * (5 + k))
            a = np.maximum(a, (np.abs(y - h) < .006 + .004 * k) * .7)
            a = np.maximum(a, (y < h) * (y > h - .05) * .12)
    elif kind == 'scroll':   # ink brush ring + two strokes, non-tiling
        r = np.hypot(x - .5, y - .58); ang = np.arctan2(y - .58, x - .5)
        w = .03 * (.5 + .5 * np.sin(ang * .5 + 1.2))
        a = (np.abs(r - .24) < w) * (ang < 2.6) * .95
        a = np.maximum(a, (np.abs(x - .5) < .01) * (y > .08) * (y < .22) * .9)
        a = np.maximum(a, ((x < .03) | (x > .97) | (y < .02) | (y > .98)) * .9)
    else:
        a = np.zeros((n, n))
    rgba = np.zeros((n, n, 4)); rgba[..., :3] = col; rgba[..., 3] = np.clip(a, 0, 1)
    im = bpy.data.images.new(f'ak_{kind}{seed}', n, n, alpha=True)
    im.pixels.foreach_set(rgba.astype(np.float32).ravel()); im.pack()
    _TEX[key] = im
    return im

def toon(name, base, shade='#2a2850', amt=.55, texk=None, rim=None, rim_amt=0., spec=0., split=.5):
    return C.toon(name, base, shade, amt, rim or '#ffffff', rim_amt, spec, tex=tex(texk) if texk else None, split=split)

# ------------------------------------------------------------------ shader helpers
def _nodes(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    return m, nt, nt.nodes, nt.links, next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')

def _ramp(N, L, src, stops, interp='LINEAR'):
    r = N.new('ShaderNodeValToRGB'); cr = r.color_ramp; cr.interpolation = interp
    for i, (p, c) in enumerate(stops):
        e = cr.elements[i] if i < 2 else cr.elements.new(p)
        e.position = p; e.color = C.hexc(c) if isinstance(c, str) else c
    L.new(src, r.inputs[0]); return r

def _math(N, L, op, a, b=None):
    n = N.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L.new(v, n.inputs[i])
    return n.outputs[0]

def _blend(m):
    try: m.surface_render_method = 'BLENDED'
    except Exception: m.blend_method = 'BLEND'
    m.use_backface_culling = False
    return m

def glow_mat(name, col, strength=3., power=2.5):
    """soft additive glow ball: emission weighted by facing -> halo from any view direction"""
    m, nt, N, L, out = _nodes(name)
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5
    w = _math(N, L, 'POWER', _math(N, L, 'SUBTRACT', 1., lw.outputs['Facing']), power)
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = C.hexc(col)
    L.new(_math(N, L, 'MULTIPLY', w, strength), e.inputs[1])
    tr = N.new('ShaderNodeBsdfTransparent'); ad = N.new('ShaderNodeAddShader')
    L.new(e.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0])
    m.use_backface_culling = True
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m

def card_mat(name, col, alpha=.5, strength=1., mode='mist', seed=0, add=False):
    """transparent emissive card: 'mist' (soft noisy band, vertical falloff), 'shaft' (light beam), 'disc' (radial)"""
    m, nt, N, L, out = _nodes(name)
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['UV'], sep.inputs[0])
    if mode == 'disc':
        cx = _math(N, L, 'SUBTRACT', sep.outputs[0], .5); cy = _math(N, L, 'SUBTRACT', sep.outputs[1], .5)
        r = _math(N, L, 'MULTIPLY', _math(N, L, 'SQRT', _math(N, L, 'ADD', _math(N, L, 'MULTIPLY', cx, cx), _math(N, L, 'MULTIPLY', cy, cy))), 2.)
        a = _math(N, L, 'POWER', _math(N, L, 'MAXIMUM', _math(N, L, 'SUBTRACT', 1., r), 0.), 2.2)
    else:
        v = _ramp(N, L, sep.outputs[1], [(0., (0, 0, 0, 1)), (.35 if mode == 'mist' else .15, (1, 1, 1, 1)), (1., (0, 0, 0, 1))]).outputs[0]
        u = _ramp(N, L, sep.outputs[0], [(0., (0, 0, 0, 1)), (.25 if mode == 'mist' else .5, (1, 1, 1, 1)), (1., (0, 0, 0, 1))]).outputs[0]
        a = _math(N, L, 'MULTIPLY', v, u)
        if mode == 'mist':
            nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.; nz.inputs['Detail'].default_value = 3
            mp = N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (seed * 1.37, seed * .71, 0); mp.inputs['Scale'].default_value = (3, 1, 1)
            L.new(tc.outputs['UV'], mp.inputs[0]); L.new(mp.outputs[0], nz.inputs['Vector'])
            nn = _ramp(N, L, nz.outputs['Fac'], [(.35, (0, 0, 0, 1)), (.65, (1, 1, 1, 1))]).outputs[0]
            a = _math(N, L, 'MULTIPLY', a, nn)
    a = _math(N, L, 'MULTIPLY', a, alpha)
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = C.hexc(col); e.inputs[1].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent')
    if add:
        L.new(_math(N, L, 'MULTIPLY', a, strength), e.inputs[1])
        sh = N.new('ShaderNodeAddShader'); L.new(e.outputs[0], sh.inputs[0]); L.new(tr.outputs[0], sh.inputs[1])
    else:
        sh = N.new('ShaderNodeMixShader'); L.new(a, sh.inputs[0]); L.new(tr.outputs[0], sh.inputs[1]); L.new(e.outputs[0], sh.inputs[2])
    L.new(sh.outputs[0], out.inputs[0])
    return _blend(m)

def card(loc, w, h, mat, face=None, rot=None, name='card'):
    """vertical card (w x h, bottom at loc z) facing point `face` (default: towards -Y)"""
    mb = MB(); mb.bm.loops.layers.uv.verify()
    bm = mb.bm; uv = mb.uv
    vs = [bm.verts.new(p) for p in ((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h))]
    f = bm.faces.new(vs)
    for lp, t in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uv].uv = t
    mb.mats = [mat]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); (_COLL[0] or bpy.context.scene.collection).objects.link(o)
    o.location = loc; o.visible_shadow = False
    if rot is not None: o.rotation_euler = rot
    else:
        d = (Vector(face) - Vector(loc)) if face else Vector((0, -1, 0)); d.z = 0
        o.rotation_euler = (0, 0, math.atan2(d.x, -d.y) if d.length > 1e-6 else 0)
    return o

def glow(loc, r, col, strength=3.):
    mb = MB().add('ico', loc, r, mat=glow_mat('glow', col, strength), sub=2, smooth=True)
    return mb.obj('glow', shadow=False)

def flicker(light, amt=.35, speed=4., seed=0):
    """keyframe + noise modifier on light energy (works with layered actions in 5.x)"""
    d = light.data; d.keyframe_insert('energy', frame=1)
    ad = d.animation_data; fc = None
    try: fc = ad.action.fcurves[0]
    except Exception:
        try:
            from bpy_extras import anim_utils
            fc = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves[0]
        except Exception: return light
    md = fc.modifiers.new('NOISE'); md.scale = speed; md.strength = d.energy * amt; md.phase = seed * 7.3
    return light

def lamp(loc, col='#ffb060', energy=60., radius=.08, shadow=False, flick=.3, seed=0):
    l = C.point(loc, col, energy, radius)
    l.data.use_shadow = shadow
    if flick: flicker(l, flick, 3. + seed % 3, seed)
    return l

# ------------------------------------------------------------------ sky, moon, distant layers, fog
def sky(stops, stars=0., R=190., clouds=None, seed=0):
    """emissive dome. stops: [(pos, '#hex')...] over elevation (0 = horizon, 1 = zenith, <0 below)"""
    m, nt, N, L, out = _nodes('sky')
    tc = N.new('ShaderNodeTexCoord'); nv = N.new('ShaderNodeVectorMath'); nv.operation = 'NORMALIZE'
    L.new(tc.outputs['Object'], nv.inputs[0]); sep = N.new('ShaderNodeSeparateXYZ'); L.new(nv.outputs[0], sep.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -.3; mr.inputs[2].default_value = 1.
    mr.inputs[3].default_value = -.3; mr.inputs[4].default_value = 1.; L.new(sep.outputs[2], mr.inputs[0])
    z01 = _math(N, L, 'MULTIPLY', _math(N, L, 'ADD', mr.outputs[0], .3), 1 / 1.3)
    col = _ramp(N, L, z01, [((p + .3) / 1.3, c) for p, c in stops]).outputs[0]
    if clouds:
        ccol, amount, z0, z1 = clouds
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.5; nz.inputs['Detail'].default_value = 6
        nz.inputs['Roughness'].default_value = .6
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1., 1., 5.); mp.inputs['Location'].default_value = (seed, seed * .5, 0)
        L.new(nv.outputs[0], mp.inputs[0]); L.new(mp.outputs[0], nz.inputs['Vector'])
        band = _ramp(N, L, sep.outputs[2], [(max(0, z0 - .05), (0, 0, 0, 1)), (z0 + .02, (1, 1, 1, 1)), (z1, (1, 1, 1, 1)), (min(1, z1 + .1), (0, 0, 0, 1))]).outputs[0]
        cm = _ramp(N, L, nz.outputs['Fac'], [(.48, (0, 0, 0, 1)), (.62, (1, 1, 1, 1))], 'CONSTANT').outputs[0]
        f = _math(N, L, 'MULTIPLY', _math(N, L, 'MULTIPLY', band, cm), amount)
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(f, mx.inputs[0]); L.new(col, mx.inputs[6])
        mx.inputs[7].default_value = C.hexc(ccol); col = mx.outputs[2]
    if stars:
        vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 90.; L.new(nv.outputs[0], vo.inputs['Vector'])
        st = _math(N, L, 'LESS_THAN', vo.outputs['Distance'], .07)
        wn = N.new('ShaderNodeTexWhiteNoise'); L.new(vo.outputs['Position'], wn.inputs['Vector'])
        br = _math(N, L, 'MULTIPLY', _math(N, L, 'GREATER_THAN', wn.outputs['Value'], .55), wn.outputs['Value'])
        hz = _ramp(N, L, sep.outputs[2], [(.05, (0, 0, 0, 1)), (.3, (1, 1, 1, 1))]).outputs[0]
        s = _math(N, L, 'MULTIPLY', _math(N, L, 'MULTIPLY', _math(N, L, 'MULTIPLY', st, br), hz), stars)
        ad = N.new('ShaderNodeMix'); ad.data_type = 'RGBA'; ad.blend_type = 'ADD'; L.new(s, ad.inputs[0])
        L.new(col, ad.inputs[6]); ad.inputs[7].default_value = (1, 1, .95, 1); col = ad.outputs[2]
    e = N.new('ShaderNodeEmission'); L.new(col, e.inputs[0]); L.new(e.outputs[0], out.inputs[0])
    mb = MB().add('sphere', (0, 0, 0), R, mat=m, seg=48)
    o = mb.obj('sky', shadow=False)
    o.visible_diffuse = False; o.visible_glossy = True
    return o

def _dirv(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))

def moon(az=15., el=35., size=9., col='#fff6e0', halo='#9ab8ff', dist=170., strength=3., halo_s=1.4, crescent=0.):
    """disc + halo far away. az 0 = +Y (straight ahead of default cameras)."""
    p = _dirv(az, el) * dist
    o = card(p - Vector((0, 0, size / 2)), size, size, card_mat('moon', col, 1., strength, 'disc'), face=(0, 0, p.z))
    _face_origin(o, p)
    for k, (sc, a) in enumerate(((3.2, .55), (7., .22))):
        h = card(p, size * sc, size * sc, card_mat('halo', halo, a, halo_s, 'disc', add=True), face=(0, 0, 0))
        _face_origin(h, p + _dirv(az, el) * (k + 1) * 2)
    return p

def _face_origin(o, p):
    """centre card on p and turn it towards the world origin"""
    o.location = p
    d = -Vector(p).normalized()
    o.rotation_euler = d.to_track_quat('-Y', 'Z').to_euler()
    me = o.data
    if not me.get('_centred'):
        h = max(v.co.z for v in me.vertices)
        for v in me.vertices: v.co.z -= h / 2
        me['_centred'] = 1

def ridge(R, height, col, seed=0, az=(-90, 90), base=-20., rough=1., n=140, center=(0, 0), ink=False, z0=0.):
    """distant mountain silhouette arc (flat unlit colour = atmospheric layer)"""
    mb = MB(); bm = mb.bm; top, bot = [], []
    for i in range(n + 1):
        a = math.radians(az[0] + (az[1] - az[0]) * i / n)
        x, y = center[0] + math.sin(a) * R, center[1] + math.cos(a) * R
        t = i / n * 9 * rough
        h = noise.noise(Vector((t, seed * 3.1, 0))) * .55 + noise.noise(Vector((t * 3.3, seed, 1))) * .2 + .5
        h += .9 * max(0, noise.noise(Vector((t * .45, seed * 1.7, 2)))) ** 1.5
        top.append(bm.verts.new((x, y, z0 + max(.05, h) * height))); bot.append(bm.verts.new((x, y, base)))
    n0 = len(bm.faces)
    for i in range(n): bm.faces.new((bot[i], bot[i + 1], top[i + 1], top[i]))
    mb._tag(n0, C.emissive('ridge', col, 1.), False)
    return mb.obj('ridge', shadow=False)

def fog_volume(center, size, density=.02, col='#8090b0', ground=None):
    """principled-volume box; ground=(z0, z1) fades density from z0 (full) to z1 (zero) for low-lying mist"""
    m, nt, N, L, out = _nodes('fog')
    pv = N.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = C.hexc(col)
    if ground:
        tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
        z0, z1 = ground; zc, hz = center[2], size[2] / 2
        r = _ramp(N, L, sep.outputs[2], [(((z0 - zc) / hz + 1) / 2, (1, 1, 1, 1)), (((z1 - zc) / hz + 1) / 2, (.15, .15, .15, 1))])
        mp = N.new('ShaderNodeMapRange'); mp.inputs[1].default_value = -1; mp.inputs[2].default_value = 1
        L.new(sep.outputs[2], mp.inputs[0]); L.new(mp.outputs[0], r.inputs[0])
        L.new(_math(N, L, 'MULTIPLY', r.outputs[0], density), pv.inputs['Density'])
    else:
        pv.inputs['Density'].default_value = density
    L.new(pv.outputs[0], out.inputs['Volume'])
    o = C.prim('cube', center, (size[0] / 2, size[1] / 2, size[2] / 2), mat=m, name='fog')
    o.visible_shadow = False
    sc = bpy.context.scene
    for k, v in (('volumetric_tile_size', '8'), ('volumetric_samples', 32), ('volumetric_end', 160.), ('use_volumetric_shadows', False)):
        try: setattr(sc.eevee, k, v)
        except Exception: pass
    return o

def mist(loc, w, h, col='#7a8ab8', alpha=.35, face=None, seed=0, strength=1.):
    return card(loc, w, h, card_mat('mist', col, alpha, strength, 'mist', seed), face=face)

def shaft(top, bottom, w, col='#a8c4ff', alpha=.25, strength=1.5):
    """additive light beam card from `top` to `bottom`"""
    t, b = Vector(top), Vector(bottom); d = t - b
    o = card((0, 0, 0), w, d.length, card_mat('shaft', col, alpha, strength, 'shaft', add=True))
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    o.rotation_euler = q.to_euler(); o.location = b
    return o

def motes(center, spread, n, col='#d8ff8a', r=.025, strength=6., seed=0, lights=0, energy=4.):
    """fireflies / embers / dust: tiny glowing points (+ a few real point lights)"""
    R = random.Random(seed); mb = MB(); m = C.emissive('mote', col, strength)
    pts = [Vector(center) + Vector((R.uniform(-1, 1) * spread[0], R.uniform(-1, 1) * spread[1], R.uniform(-1, 1) * spread[2])) for _ in range(n)]
    for p in pts: mb.add('ico', p, r * R.uniform(.6, 1.3), mat=m, sub=1)
    o = mb.obj('motes', shadow=False)
    ls = [lamp(tuple(p), col, energy, .02, False, .6, k) for k, p in enumerate(pts[:lights])]
    return o, ls

def snowfall(center, size, count=3000, speed=.9, flake=.018, col='#f4f8ff', seed=0):
    """particle snow falling at constant speed with drift; pre-rolled so frame 1 is already full"""
    m = C.emissive('flake', col, 1.6)
    fl = MB().add('ico', (0, 0, 0), flake, mat=m, sub=1).obj('flake', shadow=False)
    fl.location = (0, 0, -500)
    em = MB().add('cube', (center[0], center[1], center[2] + size[2] / 2), (size[0] / 2, size[1] / 2, .01), mat=m).obj('snow_emitter', shadow=False)
    ps = em.modifiers.new('snow', 'PARTICLE_SYSTEM').particle_system; st = ps.settings
    fps = bpy.context.scene.render.fps
    life = int(size[2] / speed * fps)
    st.count = count; st.frame_start = -life; st.frame_end = 400; st.lifetime = life + 40
    st.emit_from = 'FACE'; st.normal_factor = -speed; st.factor_random = speed * .15
    st.effector_weights.gravity = 0.; st.brownian_factor = .15; st.render_type = 'OBJECT'; st.instance_object = fl
    st.particle_size = 1.; st.size_random = .6; st.use_rotations = True; st.rotation_factor_random = 1.
    ps.seed = seed; em.show_instancer_for_render = False; em.show_instancer_for_viewport = False
    return em

def settle(frame=1):
    """step particle simulations up to `frame` (call after build, before render)"""
    sc = bpy.context.scene; f0 = frame
    for o in sc.objects:
        for md in o.modifiers:
            if md.type == 'PARTICLE_SYSTEM': f0 = min(f0, int(md.particle_system.settings.frame_start))
    for f in range(f0, frame + 1): sc.frame_set(f)

def bloom(threshold=.9, size=6, strength=.6):
    """compositor bloom (EEVEE 5.x has no built-in bloom)"""
    sc = bpy.context.scene
    try:
        ng = bpy.data.node_groups.new('ak_bloom', 'CompositorNodeTree')
        ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = ng.nodes.new('CompositorNodeRLayers'); g = ng.nodes.new('CompositorNodeGlare'); go = ng.nodes.new('NodeGroupOutput')
        g.inputs['Type'].default_value = 'Bloom'; g.inputs['Threshold'].default_value = threshold
        g.inputs['Size'].default_value = size / 10 if g.inputs['Size'].bl_idname.endswith('Float') or 'Factor' in g.inputs['Size'].bl_idname else size
        g.inputs['Strength'].default_value = strength
        ng.links.new(rl.outputs['Image'], g.inputs['Image']); ng.links.new(g.outputs[0], go.inputs[0])
        sc.compositing_node_group = ng
    except Exception as e:
        print('bloom unavailable:', e)

# ------------------------------------------------------------------ terrain
def terrain(name, x0, x1, y0, y1, res, mat, amp=.3, freq=.15, seed=0, flat=None, fn=None, ink=0., uvk=.5):
    """height-field grid; flat=(cx, cy, r) keeps a level stage for actors; fn(x, y) -> extra height.
    returns (obj, h(x, y))"""
    def h(x, y):
        z = amp * (noise.noise(Vector((x * freq, y * freq, seed))) + .35 * noise.noise(Vector((x * freq * 3.1, y * freq * 3.1, seed + 9))))
        if flat:
            d = math.hypot(x - flat[0], y - flat[1]) / flat[2]
            z *= min(1., max(0., d - 1.)) ** 2 if d < 2 else 1.
        if fn: z += fn(x, y)
        return z
    nx = max(2, int((x1 - x0) * res)); ny = max(2, int((y1 - y0) * res))
    mb = MB()
    mb.grid(lambda u, v: (x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, h(x0 + (x1 - x0) * u, y0 + (y1 - y0) * v)), nx, ny, mat)
    return mb.obj(name, ink, uvk), h

# ------------------------------------------------------------------ props shared by several sets
def conifer(h=8., r=2., tiers=5, mats=None, snow=None, seed=0, trunk_r=None):
    """cedar / snowy fir: trunk + stacked cones (+ snow caps)"""
    R = random.Random(seed); mb = MB(); bark, leaf = mats
    tr = trunk_r or h * .025
    mb.seg((0, 0, -.3), (0, 0, h * .9), tr * 1.3, tr * .4, bark, 7)
    for i in range(tiers):
        t = i / max(1, tiers - 1); z = h * (.22 + .7 * t); rr = r * (1. - .72 * t) * R.uniform(.9, 1.1)
        ht = h * .3 * (1 - .4 * t)
        mb.add('cone', (R.uniform(-.1, .1), R.uniform(-.1, .1), z), (rr, rr, ht / 2), (R.uniform(-.06, .06), R.uniform(-.06, .06), R.uniform(0, 6)), leaf, seg=9, smooth=False)
        if snow:
            mb.add('cone', (0, 0, z + ht * .14), (rr * .82, rr * .82, ht * .38), (0, 0, R.uniform(0, 6)), snow, seg=9, smooth=False)
    return mb

def stone_lantern(mats, snow=None, glow_col='#ffb060'):
    """generic hexagonal stone lantern ~1.9 m (origin at base)"""
    st, lit = mats; mb = MB()
    mb.add('cyl', (0, 0, .08), (.34, .34, .08), mat=st, seg=6, smooth=False)
    mb.add('cyl', (0, 0, .2), (.24, .24, .05), mat=st, seg=6, smooth=False)
    mb.add('cyl', (0, 0, .62), (.1, .1, .38), mat=st, seg=8)
    mb.add('cyl', (0, 0, 1.05), (.3, .3, .06), mat=st, seg=6, smooth=False)
    mb.add('cyl', (0, 0, 1.3), (.2, .2, .19), mat=st, seg=6, smooth=False)
    for k in range(3):
        a = k * math.pi * 2 / 3 + math.pi / 6
        mb.add('cube', (math.cos(a) * .17, math.sin(a) * .17, 1.3), (.06, .07, .12), (0, 0, a), lit)
    mb.add('cone', (0, 0, 1.6), (.48, .48, .12), mat=st, seg=6, smooth=False)
    mb.add('cone', (0, 0, 1.72), (.12, .12, .06), mat=st, seg=6, smooth=False)
    mb.add('sphere', (0, 0, 1.83), (.07, .07, .09), mat=st, seg=8)
    if snow:
        mb.add('cone', (0, 0, 1.69), (.44, .44, .07), mat=snow, seg=6, smooth=True)
        mb.add('cyl', (0, 0, 1.12), (.29, .29, .02), mat=snow, seg=6)
    return mb

def rock(r=1., seed=0, mat=None, squash=.7, sub=2, jag=.25):
    R = random.Random(seed); mb = MB().add('ico', (0, 0, 0), r, mat=mat, sub=sub, smooth=False)
    for v in mb.bm.verts:
        n = noise.noise(v.co * (1.6 / r) + Vector((seed, 0, 0)))
        v.co *= 1 + jag * n + R.uniform(-.04, .04); v.co.z *= squash
    return mb

def grass(mb, x, y, z, n, h, mat, R, spread=.25, lean=.3):
    for _ in range(n):
        a = R.uniform(0, 6.28); hh = h * R.uniform(.5, 1.2); dx, dy = math.cos(a) * spread * R.random(), math.sin(a) * spread * R.random()
        tip = (x + dx + math.cos(a) * hh * lean, y + dy + math.sin(a) * hh * lean, z + hh)
        mb.seg((x + dx, y + dy, z - .02), tip, .018, .002, mat, 3, False)

def pine_tree(h=6., seed=0, mats=None, lean=(1.2, 0.3), pads=7, pad_r=1.3):
    """gnarled pine: bent trunk of segments + flat foliage pads"""
    R = random.Random(seed); bark, leaf = mats; mb = MB()
    pts = []
    for i in range(9):
        t = i / 8
        pts.append(Vector((lean[0] * math.sin(t * 2.2) + R.uniform(-.1, .1), lean[1] * t + R.uniform(-.1, .1), h * t)))
    for i in range(8):
        mb.seg(pts[i], pts[i + 1], .32 * (1 - .75 * i / 8), .32 * (1 - .75 * (i + 1) / 8), bark, 8)
    for k in range(pads):
        base = pts[R.randint(3, 8)]
        a = R.uniform(0, 6.28); L = R.uniform(.8, 2.4)
        tip = base + Vector((math.cos(a) * L, math.sin(a) * L * .6, R.uniform(-.2, .8)))
        mb.seg(base, tip, .1, .05, bark, 6)
        rr = pad_r * R.uniform(.7, 1.2)
        mb.add('ico', tip + Vector((0, 0, .15)), (rr, rr * .8, rr * .32), (0, 0, a), leaf, sub=2, smooth=False)
    mb.add('ico', pts[-1] + Vector((0, 0, .1)), (pad_r * 1.1, pad_r * .9, pad_r * .38), mat=leaf, sub=2, smooth=False)
    return mb

def figure(loc=(0, 0, 0), yaw=0., h=1.7, col='#d8d2e4', name='fig'):
    """neutral placeholder mannequin for scale (faces -Y at yaw 0)"""
    m = toon('fig', col, '#3a3a66', .6, rim='#aac8ff', rim_amt=.35); k = h / 1.7; mb = MB()
    for sd in (-1, 1):
        mb.seg((sd * .1 * k, 0, .05), (sd * .11 * k, 0, .9 * k), .07 * k, .06 * k, m, 8)
        mb.seg((sd * .22 * k, 0, 1.42 * k), (sd * .3 * k, -.05 * k, .82 * k), .05 * k, .04 * k, m, 8)
        mb.add('cube', (sd * .11 * k, -.06 * k, .04 * k), (.06 * k, .12 * k, .04 * k), mat=m)
    mb.add('cone', (0, 0, 1.17 * k), (.17 * k, .12 * k, .3 * k), mat=m, seg=12, top=1.35)
    mb.add('sphere', (0, 0, 1.58 * k), (.1 * k, .11 * k, .13 * k), mat=m, seg=14)
    mb.add('cone', (0, -.1 * k, 1.6 * k), (.025 * k, .025 * k, .04 * k), (math.pi / 2, 0, 0), m, seg=6)
    o = mb.obj(name, .012)
    o.location = loc; o.rotation_euler = (0, 0, math.radians(yaw))
    return o

def use_camera(S, key):
    c = S['cameras'][key]; cam = bpy.context.scene.camera
    if cam is None: cam = C.camera(c['loc'], c['target'], c['lens'], c.get('roll', 0.))
    else: C.set_cam(cam, c['loc'], c['target'], c['lens'], c.get('roll', 0.))
    return cam

def _A(x, y, z=0., yaw=0.): return dict(loc=(x, y, z), yaw=yaw)
def _K(loc, target, lens, roll=0., note=''): return dict(loc=loc, target=target, lens=lens, roll=roll, note=note)

def _rig(key, fill=None, rim=None, practicals=()):
    return dict(key=key, fill=fill, rim=rim, practicals=list(practicals))

# ------------------------------------------------------------------ architecture
def roof(w, d, h, mat, over=1.1, lift=.55, nu=30, nv=18, thick=.16, ridge_mat=None, ink=.035, name='roof'):
    """hip roof with concave slopes and upswept corners; origin at eave-plane centre"""
    W, D = w / 2 + over, d / 2 + over; rl = max(W - D, 0.)
    def f(u, v):
        x, y = -W + 2 * W * u, -D + 2 * D * v
        dx = max(abs(x) - rl, 0.); t = min(1., max(dx, abs(y)) / D)
        z = h * (1 - t) ** 1.6 + lift * (min(dx, abs(y)) / D) ** 3 + lift * .25 * t ** 4
        return (x, y, z)
    mb = MB().grid(f, nu, nv, mat, smooth=True)
    if ridge_mat:
        mb.add('cube', (0, 0, h + .08), (rl + .25, .16, .14), mat=ridge_mat)
        for sd in (-1, 1):
            mb.add('cone', (sd * (rl + .35), 0, h + .35), (.12, .22, .3), (0, sd * .5, 0), ridge_mat, seg=6, smooth=False)
    o = mb.obj(name, 0., 1.4)
    s = o.modifiers.new('thick', 'SOLIDIFY'); s.thickness = thick; s.offset = -1
    if ink: C.outline(o, ink)
    return o

def gate(mats, w=4.6, h=5.4, r=.26, lantern=True, rope=True):
    """original torii-like gate: leaning round posts in dark stone sleeves, through-beam with plaque post,
    swept two-layer lintel with brass caps, braided rope with paper strips and a hanging lantern."""
    lac, dark, brass, paper, glowm = mats; mb = MB(); lean = .035
    for sd in (-1, 1):
        x0, x1 = sd * w / 2, sd * (w / 2 - h * lean)
        mb.seg((x0, 0, 0), (x1, 0, h), r, r * .86, lac, 14)
        mb.add('cyl', (x0, 0, .35), (r * 1.35, r * 1.35, .35), mat=dark, seg=14)
        mb.add('cyl', (x0, 0, .74), (r * 1.42, r * 1.42, .05), mat=brass, seg=14)
        mb.add('cyl', (x1, 0, h * .78 + .25), (r * 1.06, r * 1.06, .08), mat=brass, seg=14)
    mb.add('cube', (0, 0, h * .78), (w / 2 + .55, .17, .17), mat=lac)
    mb.add('cube', (0, 0, h * .78 + .45), (.18, .14, .45), mat=lac)
    mb.add('cube', (0, -.05, h * .78 + .45), (.42, .06, .34), mat=dark)
    L = w / 2 + 1.05
    def lintel(z, th, dep, k):
        xs = [-L + 2 * L * i / 24 for i in range(25)]
        sweep = lambda x: .38 * (abs(x) / L) ** 2.6
        rings = [[(x, -dep, z + sweep(x)), (x, dep, z + sweep(x)), (x, dep, z + th + sweep(x) * 1.15), (x, -dep, z + th + sweep(x) * 1.15)] for x in xs]
        mb.loft(rings, k, smooth=False)
    lintel(h - .05, .3, .2, lac); lintel(h + .25, .2, .27, dark)
    for sd in (-1, 1): mb.add('cube', (sd * (L - .02), 0, h + .55), (.05, .28, .12), mat=brass)
    if rope:
        zr = h * .78 - .32
        pts = [(-w / 2 + .3 + (w - .6) * i / 16, -.2, zr - .22 * math.sin(math.pi * i / 16)) for i in range(17)]
        for a, b in zip(pts, pts[1:]): mb.seg(a, b, .07, .07, paper, 8)
        for i in (3, 6, 10, 13):
            x, y, z = pts[i]
            for j in range(3): mb.add('cube', (x, y - .02, z - .15 - j * .14), (.07, .012, .07), (0, 0, 0), paper)
    if lantern:
        zl = h * .78 - .9
        mb.seg((0, -.05, h * .78 - .15), (0, -.05, zl + .32), .012, .012, dark, 4)
        mb.add('cyl', (0, -.05, zl + .3), (.2, .2, .04), mat=dark, seg=12)
        mb.add('sphere', (0, -.05, zl), (.24, .24, .3), mat=glowm, seg=14)
        mb.add('cyl', (0, -.05, zl - .3), (.18, .18, .03), mat=dark, seg=12)
    return mb

def paper_lantern(mb, loc, s, glowm, dark):
    x, y, z = loc
    mb.add('cyl', (x, y, z + s * 1.15), (s * .7, s * .7, s * .1), mat=dark, seg=10)
    mb.add('sphere', (x, y, z), (s, s, s * 1.15), mat=glowm, seg=12)
    mb.add('cyl', (x, y, z - s * 1.15), (s * .6, s * .6, s * .08), mat=dark, seg=10)

def hall(mats, w=12., d=9., wall_h=3.6, deck=1.3, bays=5):
    """raised wooden hall: stilts, deck + railing, steps, posts, glowing lattice doors, hip roof, eave lanterns"""
    wood, dark, plank, glowm, brass, tile, lanternm = mats; mb = MB()
    mb.add('cube', (0, 0, deck - .12), (w / 2 + 1.2, d / 2 + 1.2, .12), mat=plank)
    for i in range(bays + 3):
        for j in range(4):
            x = -w / 2 - 1. + (w + 2) * i / (bays + 2); y = -d / 2 - 1. + (d + 2) * j / 3
            mb.add('cube', (x, y, (deck - .24) / 2), (.14, .14, (deck - .24) / 2), mat=dark)
    for i in range(bays + 1):
        x = -w / 2 + w * i / bays
        mb.seg((x, -d / 2, deck), (x, -d / 2, deck + wall_h), .2, .18, wood, 10)
        mb.seg((x, d / 2, deck), (x, d / 2, deck + wall_h), .2, .18, wood, 10)
    for j in range(1, 3):
        for sd in (-1, 1): mb.seg((sd * w / 2, -d / 2 + d * j / 3, deck), (sd * w / 2, -d / 2 + d * j / 3, deck + wall_h), .2, .18, wood, 10)
    mb.add('cube', (0, 0, deck + wall_h / 2), (w / 2 - .05, d / 2 - .05, wall_h / 2), mat=dark)
    for i in range(bays):
        x0 = -w / 2 + w * i / bays; bw = w / bays
        cx = x0 + bw / 2
        mb.add('cube', (cx, -d / 2 - .02, deck + wall_h * .45), (bw / 2 - .25, .02, wall_h * .4), mat=glowm)
        for k in range(1, 6): mb.add('cube', (x0 + .25 + (bw - .5) * k / 6, -d / 2 - .06, deck + wall_h * .45), (.025, .03, wall_h * .4), mat=dark)
        for k in range(1, 8): mb.add('cube', (cx, -d / 2 - .06, deck + .05 + wall_h * .85 * k / 8), (bw / 2 - .25, .03, .022), mat=dark)
    mb.add('cube', (0, -d / 2 - .05, deck + wall_h * .93), (w / 2, .1, .12), mat=wood)
    mb.add('cube', (0, -d / 2 - .05, deck + .06), (w / 2, .1, .08), mat=wood)
    # railing
    for sd in (-1, 1):
        for i in range(7):
            x = sd * (w / 2 + 1.1 - i * .5)
            if abs(x) < 2.1: continue
            mb.add('cube', (x, -d / 2 - 1.1, deck + .4), (.05, .05, .4), mat=wood)
        mb.add('cube', (sd * (w / 4 + 1.6), -d / 2 - 1.1, deck + .78), (w / 4 - .5, .06, .05), mat=brass)
    # steps
    n = 6
    for k in range(n):
        mb.add('cube', (0, -d / 2 - 1.2 - (k + .5) * .38, (deck / n) * (n - k) - deck / n / 2), (2., .19, deck / n / 2), mat=plank)
    for sd in (-1, 1):
        mb.seg((sd * 2.1, -d / 2 - 1.2, deck + .8), (sd * 2.1, -d / 2 - 1.2 - n * .38, .8), .06, .06, wood, 8)
        mb.add('cube', (sd * 2.1, -d / 2 - 1.2 - n * .38, .45), (.08, .08, .45), mat=wood)
    # bracket beams under eaves
    for i in range(bays + 1):
        x = -w / 2 + w * i / bays
        mb.add('cube', (x, -d / 2 - .45, deck + wall_h + .1), (.12, .6, .1), mat=wood)
        mb.add('cube', (x, -d / 2 - .8, deck + wall_h + .28), (.18, .14, .1), mat=brass)
    for i in range(bays):
        paper_lantern(mb, (-w / 2 + w * (i + .5) / bays, -d / 2 - 1.05, deck + wall_h - .5), .26, lanternm, dark)
    o = mb.obj('hall', .03, 1.2)
    r = roof(w + 1.2, d + 1.2, 3.4, tile, over=1.6, lift=.75, ridge_mat=dark, name='hall_roof')
    r.location = (0, 0, deck + wall_h + .35)
    r2 = roof(w * .55, d * .35, .9, tile, over=.5, lift=.3, ink=.03, name='hall_roof2'); r2.location = (0, -d / 2 - 1.3, deck + wall_h - .1)
    return o, r, r2

def _scatter_pts(R, n, x0, x1, y0, y1, keep=lambda x, y: True, tries=20):
    pts = []
    for _ in range(n * tries):
        if len(pts) >= n: break
        x, y = R.uniform(x0, x1), R.uniform(y0, y1)
        if keep(x, y): pts.append((x, y))
    return pts

# ================================================================== 1. shrine courtyard at night
def shrine(seed=0, gates=3, lanterns=True, fog=True, moonlit=True, festival=True, **opts):
    """Wooden hall on stilts at the end of a paved approach through swept-lintel gates; stone lanterns,
    festival lantern strings, sacred tree, cedars, distant ridges, moon, ground mist."""
    R = random.Random(seed); co = _collection('shrine')
    C.world('#0b1030', 1.)
    M = dict(
        lac=toon('lacquer', '#b8322a', '#3a0c28', .62, rim='#ff9a6a', rim_amt=.25),
        dark=toon('darkwood', '#2a1e22', '#0a0614', .6, 'planks'),
        wood=toon('wood', '#6a4030', '#1a0e20', .6, 'planks', rim='#ffb070', rim_amt=.15),
        plank=toon('plank', '#4a3a3a', '#120c20', .6, 'planks'),
        brass=toon('brass', '#d8a84a', '#4a2a20', .5, spec=.6),
        paper=toon('paper', '#f0ead8', '#5a5a8a', .5),
        tile=toon('tile', '#3a3e52', '#0c0e22', .62, 'tiles', rim='#9ab8ff', rim_amt=.3),
        stone=toon('stone', '#5e5e70', '#161630', .62, 'stone'),
        gravel=toon('gravel', '#4a4c5e', '#14162e', .6, 'gravel'),
        cedar=toon('cedar', '#1e3a3a', '#060c1a', .65, rim='#6a9ac8', rim_amt=.2),
        bark=toon('bark', '#4a3028', '#100810', .6, 'bark'),
        moss=toon('moss', '#3a5a3a', '#0a1420', .6))
    glowm = C.emissive('lanternglow', '#ffb05a', 4.); redglow = C.emissive('redlantern', '#ff5a2a', 3.5)
    doorglow = C.emissive('doorglow', '#ffc27a', 1.8)
    # ground + approach
    g, hz = terrain('ground', -40, 40, -30, 60, .6, M['gravel'], .25, .12, seed, flat=(0, 6, 14), uvk=.8)
    mb = MB(); y = -26.
    while y < 18.5:
        L = R.uniform(.55, .9)
        for cx in (-.65, .65):
            mb.add('cube', (cx + R.uniform(-.03, .03), y + L / 2, .04), (.6, L / 2 - .03, .06), (0, 0, R.uniform(-.02, .02)), M['stone'], smooth=False)
        y += L
    for yy in range(-26, 19, 1):
        for sd in (-1, 1): mb.add('cube', (sd * 1.42, yy + .5, .02), (.08, .48, .05), mat=M['dark'])
    mb.obj('approach', .012, 1.)
    # gates
    gy = [-12., -5.5, 15.][:max(0, gates)] + [-19. - 6.5 * k for k in range(max(0, gates - 3))]
    gm = gate((M['lac'], M['dark'], M['brass'], M['paper'], redglow)).obj('gate', .03)
    [inst(gm, (0, y, 0)) for y in gy[1:]]
    gm.location = (0, gy[0], 0) if gy else (0, -200, 0)
    if not gy: _hide(gm)
    rig_p = []
    for y in gy: rig_p.append(lamp((0, y - .45, 3.3), '#ff6a30', 40, .1, False, .3, int(y)))
    # hall
    for o in hall((M['wood'], M['dark'], M['plank'], doorglow, M['brass'], M['tile'], glowm)): o.location.y += 26
    rig_p.append(C.point((0, 20.5, 2.8), '#ffb870', 900, .8)); rig_p[-1].data.use_shadow = False
    # stone lanterns along the approach
    sl = stone_lantern((M['stone'], glowm)).obj('stone_lantern', .02)
    ys = [-9., -3., 3., 9., 13.] if lanterns else []
    sl.location = (2.4, ys[0] if ys else -200, 0)
    for k, y in enumerate(ys):
        for sd in (-1, 1):
            o = sl if (k == 0 and sd == 1) else inst(sl, (sd * 2.4, y, 0), R.uniform(0, 1))
            rig_p.append(lamp((sd * 2.4, y, 1.3), '#ffb060', 45, .08, k == 2, .25, k * 2 + (sd > 0)))
    # festival strings of red paper lanterns across the courtyard
    if festival:
        mb = MB()
        for y in (1.5, 8.):
            for sd in (-1, 1): mb.seg((sd * 5.2, y, 0), (sd * 5.2, y, 4.4), .08, .07, M['dark'], 8)
            pts = [(-5.2 + 10.4 * i / 12, y, 4.2 - .7 * math.sin(math.pi * i / 12)) for i in range(13)]
            for a, b in zip(pts, pts[1:]): mb.seg(a, b, .012, .012, M['dark'], 4)
            for p in pts[1:-1]: paper_lantern(mb, (p[0], p[1], p[2] - .35), .17, redglow, M['dark'])
            for p in pts[2:-1:3]: rig_p.append(lamp((p[0], p[1], p[2] - .5), '#ff6a3a', 25, .1, False, .2, int(p[0] * 10)))
        mb.obj('festival', .015)
    # sacred tree with rope belt, side cedars and back forest
    mb = MB(); tx, ty = -8.5, 9.
    mb.seg((tx, ty, -.5), (tx + .3, ty, 7), 1.0, .55, M['bark'], 14)
    for k in range(6):
        a = k * 1.05 + .3; b0 = Vector((tx + .3, ty, 5 + k * .5))
        tip = b0 + Vector((math.cos(a) * 3.5, math.sin(a) * 2.5, 1.5 + R.uniform(0, 1.5)))
        mb.seg(b0, tip, .35, .12, M['bark'], 8)
        mb.add('ico', tip, (2.4, 2.1, 1.5), (0, 0, a), M['cedar'], sub=2, smooth=False)
    mb.add('ico', (tx + .3, ty, 10), (3.2, 3., 2.6), mat=M['cedar'], sub=2, smooth=False)
    for i in range(24):
        a = 6.283 * i / 24
        mb.seg((tx + math.cos(a) * .98, ty + math.sin(a) * .98, 2.2), (tx + math.cos(a + .27) * .98, ty + math.sin(a + .27) * .98, 2.2), .09, .09, M['paper'], 6)
    for k in range(4):
        a = -1.2 + k * .5
        for j in range(3): mb.add('cube', (tx + math.cos(a) * 1.02, ty + math.sin(a) * 1.02, 1.95 - j * .14), (.07, .012, .07), (0, 0, a + 1.57), M['paper'])
    mb.add('cube', (tx, ty, .15), (1.6, 1.6, .15), mat=M['stone'])
    mb.obj('sacred_tree', .03)
    cvars = [conifer(R.uniform(13, 19), R.uniform(2.4, 3.4), 6, (M['bark'], M['cedar']), seed=seed + k).obj(f'cedar{k}', .04) for k in range(3)]
    for c in cvars: c.location = (0, 0, -300)
    keep = lambda x, y: abs(x) > 12 or y > 33
    for k, (x, y) in enumerate(_scatter_pts(R, 70, -40, 40, -26, 58, keep)):
        inst(cvars[k % 3], (x, y, hz(x, y) - .2), R.uniform(0, 6), R.uniform(.8, 1.25))
    # wooden fence + shrubs + basin pavilion
    mb = MB()
    for sd in (-1, 1):
        for y in range(-24, 32, 2):
            mb.add('cube', (sd * 11, y, .7), (.07, .07, .7), mat=M['dark'])
        for z in (.4, 1.15): mb.add('cube', (sd * 11, 4, z), (.04, 28, .05), mat=M['dark'])
    for (x, y) in _scatter_pts(R, 26, -11, 11, -24, 30, lambda x, y: 6 < abs(x) < 10.6 and not (abs(x - tx) < 2.5 and abs(y - ty) < 2.5)):
        mb.add('ico', (x, y, .35), (R.uniform(.6, 1.1), R.uniform(.6, 1.), R.uniform(.45, .8)), (0, 0, R.uniform(0, 6)), M['moss'], sub=2, smooth=False)
    px, py = 6.2, 3.
    for sx in (-1, 1):
        for sy in (-1, 1): mb.seg((px + sx * 1., py + sy * .8, 0), (px + sx * 1., py + sy * .8, 2.4), .08, .08, M['wood'], 8)
    mb.add('cube', (px, py, .45), (.75, .45, .3), mat=M['stone']); mb.add('cube', (px, py, .73), (.62, .33, .03), mat=C.pbr('water', '#0a1430', .05))
    mb.obj('fence', .02)
    pr = roof(2., 1.6, .7, M['tile'], over=.45, lift=.25, ink=.025, name='pavilion_roof'); pr.location = (px, py, 2.4)
    # foreground: overhanging cedar branch top-left of the wide camera
    mb = MB()
    for k in range(4):
        b0 = Vector((-4.5, -15 + k * .6, 6.5 - k * .2)); tip = b0 + Vector((2.6 + k * .5, R.uniform(-.5, .5), -1.2 - k * .3))
        mb.seg(b0, tip, .1, .03, M['bark'], 6)
        mb.add('ico', tip, (1.1, .7, .35), (0, 0, R.uniform(0, 6)), M['cedar'], sub=2, smooth=False)
    mb.obj('fg_branch', .02)
    # sky + distance
    sky([(-.3, '#0a0c20'), (0., '#23306a'), (.12, '#15204e'), (.5, '#0a1030'), (1., '#04050f')], stars=1.2,
        clouds=('#2a3a7a', .55, .12, .4), seed=seed)
    moon(18, 30, 10, halo='#7a9aff', crescent=0.) if moonlit else None
    ridge(95, 22, '#1a2450', seed + 1, (-80, 80)); ridge(140, 38, '#232e62', seed + 2, (-80, 80)); ridge(70, 12, '#0e142e', seed + 3, (-85, 85))
    if fog:
        for k in range(10):
            mist((R.uniform(-14, 14), R.uniform(-6, 40), -.2), R.uniform(10, 20), R.uniform(1.6, 3.), '#6a7ab8', .3, seed=k)
        fog_volume((0, 15, 6), (90, 100, 14), .012, '#5a6aa8', ground=(-1, 6))
    motes((0, 6, 3), (8, 12, 3), 50, '#ffb46a', .02, 6, seed)
    key = C.sun((-.35, -.55, -.7), '#8aa8ff', 1.4, 3.)
    fill = C.point((0, -10, 4), '#4a5aa8', 600, 3.); fill.data.use_shadow = False
    rim = C.point((0, 19, 3.5), '#ffb27a', 350, 2.); rim.data.use_shadow = False
    _COLL[0] = None
    return dict(name='shrine', collection=co, height=hz,
        anchors=dict(hero=_A(-.6, 2., 0, 180), rival=_A(.6, 10.5, 0, 0), center=_A(0, 6), steps=_A(0, 18.3, 0, 0),
                     gate=_A(0, gy[1] if len(gy) > 1 else -5.5), tree=_A(tx + 2, ty - 1.5, 0, 90)),
        cameras=dict(wide=_K((0., -21., 1.4), (0, 6, 5.), 26, 0, 'through the gates to the hall'),
                     low_hero=_K((1.6, -1.6, .35), (-.3, 4, 2.4), 18, -4, 'worm-eye past hero, lanterns overhead'),
                     high=_K((7.5, -6, 9), (0, 6, .8), 26, 0, 'top-down three-quarter of courtyard'),
                     ots=_K((-1.4, .1, 1.6), (.5, 10, 1.5), 40, 0, 'over hero shoulder to rival'),
                     steps=_K((2.2, 12.5, .8), (0, 19, 2.8), 22, 0, 'low up the hall steps')),
        lights=_rig(key, fill, rim, rig_p))

# ================================================================== 2. moonlit bamboo / pine forest with fog
def bamboo(H, r, lean, mats, R):
    stalk, node, leaf = mats; mb = MB(); n = max(6, int(H / .5))
    P = [Vector((lean[0] * (t / n) ** 2 * H * .08, lean[1] * (t / n) ** 2 * H * .08, H * t / n)) for t in range(n + 1)]
    for i in range(n):
        rr = r * (1 - .35 * i / n)
        mb.seg(P[i], P[i + 1], rr, rr * .985, stalk, 7)
        if i: mb.add('cyl', P[i], (rr * 1.12, rr * 1.12, .02), mat=node, seg=7)
        if i > n * .5 and i % 2 == 0:
            for k in range(2):
                a = R.uniform(0, 6.28); tw = P[i] + Vector((math.cos(a) * .7, math.sin(a) * .7, .25))
                mb.seg(P[i], tw, .012, .006, node, 3)
                for j in range(5):
                    b = a + R.uniform(-1., 1.)
                    mb.add('cone', tw + Vector((math.cos(b) * .12, math.sin(b) * .12, -.05)), (.045, .01, .2),
                           (R.uniform(1.6, 2.4), 0, b + 1.57), leaf, seg=4, smooth=False)
    return mb

def forest(seed=0, kind='bamboo', fog=True, fireflies=True, stream=True, density=1., **opts):
    """Moonlit grove (kind='bamboo' | 'pine') along a meandering dirt path; plank bridge over a stream, mossy
    rocks, ferns, moon shafts through the canopy, layered mist and fireflies."""
    R = random.Random(seed); co = _collection('forest')
    C.world('#0a1628', 1.)
    M = dict(stalk=toon('stalk', '#4a7a52', '#0a1c2a', .66, rim='#bfe0ff', rim_amt=.35),
             node=toon('node', '#2e5038', '#081420', .6), leaf=toon('bleaf', '#2a5a44', '#06121e', .65, rim='#9ad0ff', rim_amt=.2),
             ground=toon('litter', '#2a3436', '#0a0e1c', .62, 'gravel'), path=toon('dirt', '#4a4440', '#141020', .6, 'sand'),
             rock=toon('mrock', '#5a6268', '#121a2a', .62, 'stone'), moss=toon('moss2', '#3e6a44', '#0a1a22', .6),
             fern=toon('fern', '#356a48', '#081a22', .6), bark=toon('pbark', '#5a3a30', '#120a14', .6, 'bark'),
             pine=toon('pineleaf', '#24443e', '#060e1a', .65, rim='#9ac0ff', rim_amt=.25),
             wood=toon('bridge', '#6a5040', '#160e1a', .6, 'planks'), water=C.pbr('stream', '#0a1834', .04))
    xp = lambda y: 1.3 * math.sin(y * .11) + .6 * math.sin(y * .31)
    g, hz = terrain('ground', -40, 40, -16, 80, .7, M['ground'], .6, .09, seed, flat=(0, 2, 6),
                    fn=lambda x, y: .06 * (x - xp(y)) ** 2 * (abs(x - xp(y)) < 6) * .12 + (.3 if abs(x - xp(y)) >= 6 else 0))
    mb = MB()
    mb.grid(lambda u, v: (xp(-16 + 96 * v) + (u - .5) * 2.2, -16 + 96 * v, hz(xp(-16 + 96 * v), -16 + 96 * v) + .02), 2, 240, M['path'])
    mb.obj('path', 0., 1.)
    # trees
    if kind == 'bamboo':
        vars_ = [bamboo(R.uniform(11, 16), R.uniform(.06, .09), (R.uniform(-1, 1), R.uniform(-1, 1)), (M['stalk'], M['node'], M['leaf']), R).obj(f'bamboo{k}', .006) for k in range(5)]
        n = int(320 * density); gap = 1.4
    else:
        vars_ = []
        for k in range(4):
            mb = pine_tree(R.uniform(14, 18), seed + k, (M['bark'], M['pine']), (R.uniform(-.6, .6), R.uniform(-.4, .4)), 6, 2.)
            vars_.append(mb.obj(f'pine{k}', .02))
        n = int(110 * density); gap = 2.2
    for v in vars_: v.location = (0, 0, -300)
    keep = lambda x, y: abs(x - xp(y)) > gap + (0 if y > 6 else 1.)
    for k, (x, y) in enumerate(_scatter_pts(R, n, -26, 26, -10, 70, keep)):
        inst(vars_[k % len(vars_)], (x, y, hz(x, y) - .1), R.uniform(0, 6), R.uniform(.85, 1.2))
    for k, (x, y) in enumerate(((-2.4, -5.5), (2.9, -4.2), (-3.3, -2.), (3.6, -7.))):
        inst(vars_[k % len(vars_)], (x, y, hz(x, y) - .1), R.uniform(0, 6), 1.5 if kind == 'bamboo' else 1.)
    # rocks, ferns, roots
    rk = [rock(R.uniform(.5, 1.), seed + k, M['rock'], .6).obj(f'rock{k}', .015) for k in range(3)]
    for r_ in rk: r_.location = (0, 0, -300)
    for k, (x, y) in enumerate(_scatter_pts(R, 40, -14, 14, -8, 50, lambda x, y: abs(x - xp(y)) > 1.6)):
        inst(rk[k % 3], (x, y, hz(x, y)), R.uniform(0, 6), R.uniform(.5, 1.6))
    mb = MB()
    for (x, y) in _scatter_pts(R, 90, -12, 12, -9, 40, lambda x, y: abs(x - xp(y)) > 1.2):
        z = hz(x, y)
        for j in range(R.randint(4, 7)):
            a = R.uniform(0, 6.28); L = R.uniform(.4, .9)
            mb.seg((x, y, z), (x + math.cos(a) * L, y + math.sin(a) * L, z + L * .6), .05, .005, M['fern'], 3, False)
    for (x, y) in _scatter_pts(R, 20, -6, 6, -6, 30, lambda x, y: 1.3 < abs(x - xp(y)) < 3.):
        mb.add('ico', (x, y, hz(x, y) + .1), (R.uniform(.4, .8), R.uniform(.3, .6), .25), (0, 0, R.uniform(0, 6)), M['moss'], sub=2, smooth=False)
    mb.obj('undergrowth', .008)
    # stream + bridge
    if stream:
        ys = 17.
        mb = MB()
        mb.grid(lambda u, v: (-40 + 80 * u, ys + (v - .5) * 2.2 + .8 * math.sin(u * 9), -.15), 60, 2, M['water'])
        mb.obj('stream', 0.)
        mb = MB(); xb = xp(ys)
        for k in range(14):
            mb.add('cube', (xb + R.uniform(-.03, .03), ys - 2.2 + k * .34, .32), (.85, .14, .05), (0, 0, R.uniform(-.04, .04)), M['wood'], smooth=False)
        for sd in (-1, 1):
            for k in range(4):
                mb.seg((xb + sd * .85, ys - 2.1 + k * 1.4, -.5), (xb + sd * .85, ys - 2.1 + k * 1.4, 1.2), .06, .05, M['wood'], 6)
            mb.add('cube', (xb + sd * .85, ys, 1.1), (.04, 2.3, .04), mat=M['wood'])
        mb.obj('bridge', .012)
        for k in range(30):
            x = R.uniform(-12, 12)
            C.prim('plane', (x, ys + R.uniform(-.8, .8) + .8 * math.sin((x + 40) / 80 * 9), -.13), (R.uniform(.15, .6), .015, 1), mat=C.emissive('glint', '#a8c8ff', 2.))
    # wayside stone with rope
    mb = MB()
    mb.add('cube', (2.2, 9., .9), (.32, .22, .9), (0, 0, .2), M['rock'], smooth=False)
    mb.add('cyl', (2.2, 9., 1.25), (.36, .26, .05), (0, 0, .2), toon('rope', '#e8dcc0', '#4a4a70', .5), seg=10)
    mb.add('cube', (2.2, 9., .05), (.6, .5, .08), mat=M['rock'])
    mb.obj('marker', .012)
    # sky, moon, shafts, mist, fireflies
    sky([(-.3, '#081020'), (0., '#1a3050'), (.3, '#10203e'), (1., '#050a18')], stars=.9, seed=seed)
    mp = moon(-8, 58, 12, halo='#8ab8ff')
    ridge(90, 14, '#12203a', seed + 4)
    md = (-Vector(mp)).normalized()
    for k in range(7):
        b = Vector((R.uniform(-5, 5), R.uniform(2, 30), 0)); b.z = hz(b.x, b.y)
        shaft(b - md * 26, b, R.uniform(.8, 2.2), '#a8c8ff', R.uniform(.08, .16), 1.2)
    if fog:
        for k in range(12):
            y = R.uniform(-2, 50); mist((xp(y) + R.uniform(-8, 8), y, -.3), R.uniform(8, 18), R.uniform(1.5, 3.5), '#5a7aa8', .32, seed=k)
        fog_volume((0, 25, 7), (80, 90, 16), .03, '#6a88b8', ground=(-1, 5))
    ff = []
    if fireflies:
        ff = motes((0, 10, 1.4), (6, 14, 1.), 70, '#d8ff7a', .02, 8, seed, 0 if fog else 6, 3.)[1]   # lights inside the fog volume stall EEVEE
    key = C.sun(tuple(md), '#9ab8ff', 1.6, 2.)
    fill = C.point((0, -8, 3), '#3a5a8a', 400, 3.); fill.data.use_shadow = False
    rim = C.point((xp(14), 14, 4), '#a0c8ff', 500, 1.); rim.data.use_shadow = False
    _COLL[0] = None
    return dict(name='forest', collection=co, height=hz,
        anchors=dict(hero=_A(xp(1.), 1., hz(xp(1.), 1.), 180), rival=_A(xp(8.), 8., hz(xp(8.), 8.), 0),
                     bridge=_A(xp(17.), 17., .37, 0), marker=_A(2.2, 8.2, hz(2.2, 8.2), 0)),
        cameras=dict(path=_K((.2, -9., 1.4), (0, 8, 4.), 22, 0, 'down the path, stalks framing'),
                     low=_K((-1.3, -1.6, .3), (.5, 6, 5.), 17, 6, 'low, looking up into the canopy and moon'),
                     tele=_K((5., -14., 2.2), (xp(6), 6, 1.5), 60, 0, 'compressed layers of stalks and fog'),
                     bridge=_K((xp(17) + 3.5, 13., .8), (xp(17), 18, 1.4), 24, 0, 'bridge from the bank')),
        lights=_rig(key, fill, rim, ff))

# ================================================================== 3. mountain path / cliff edge at sunset
def cliff(seed=0, clouds=True, birds=True, **opts):
    """Grass-topped cliff edge with a stepping-stone path, rope posts and a lone wind-bent pine; sea of clouds
    below, layered ridges, low sun with halo, lit cloud streaks."""
    R = random.Random(seed); co = _collection('cliff')
    C.world('#3a2440', 1.)
    M = dict(grass=toon('cgrass', '#6a7a4a', '#2a1a3a', .6, 'gravel', rim='#ffc080', rim_amt=.35),
             rock=toon('crock', '#7a6a70', '#2a1a3a', .62, 'stone', rim='#ffb070', rim_amt=.3),
             slab=toon('slab', '#8a7a78', '#2e1e3c', .6, 'stone'), bark=toon('cbark', '#4a3028', '#1a0a18', .6, 'bark', rim='#ffa060', rim_amt=.4),
             pine=toon('cpine', '#2e4a3a', '#140e2a', .65, rim='#ffb070', rim_amt=.5), wood=toon('post', '#5a4030', '#1a0e1e', .6, 'planks'),
             rope=toon('crope', '#e8d0a8', '#5a3a5a', .5), tuft=toon('tuft', '#a89a5a', '#3a2440', .55, rim='#ffd090', rim_amt=.5),
             cloud=toon('cloud', '#c87890', '#4a2a6a', .6, rim='#ffd0a0', rim_amt=.7, split=.4))
    edge = lambda x: 6.5 + 1.2 * math.sin(x * .25) + .6 * math.sin(x * .7 + 1)
    g, hz = terrain('ground', -30, 30, -30, 9, .8, M['grass'], .35, .12, seed, flat=(0, 1, 5),
                    fn=lambda x, y: (max(0, -y - 8) * .25) - max(0, y - edge(x)) * 6)
    # cliff face: rocks stacked below the edge
    rk = [rock(R.uniform(1.5, 3.), seed + k, M['rock'], .8, 2, .3).obj(f'crag{k}', .03) for k in range(4)]
    for r_ in rk: r_.location = (0, 0, -300)
    for k in range(70):
        x = R.uniform(-28, 28); dz = R.uniform(0, 45) ** 1.1
        inst(rk[k % 4], (x, edge(x) + 1. + dz * .18 + R.uniform(-.5, .8), -dz - .5), R.uniform(0, 6), R.uniform(.8, 2.2))
    for k in range(18):
        x = R.uniform(-12, 12); inst(rk[k % 4], (x, edge(x) + .3, -.6), R.uniform(0, 6), R.uniform(.3, .6))
    # path of stepping stones from back-left to the edge
    mb = MB(); P = [(-6 + 6 * t + 1.5 * math.sin(t * 4), -24 + 28 * t) for t in [i / 30 for i in range(31)]]
    for k, (x, y) in enumerate(P):
        if k % 1 == 0:
            z = hz(x, y)
            mb.add('cyl', (x + R.uniform(-.2, .2), y, z + .04), (R.uniform(.35, .55), R.uniform(.3, .45), .08), (0, 0, R.uniform(0, 3)), M['slab'], seg=7, smooth=False)
    # rope posts along the path's left side
    posts = [(x - 1.4, y) for (x, y) in P[2::3]]
    for (x, y) in posts: mb.add('cube', (x, y, hz(x, y) + .55), (.07, .07, .6), (R.uniform(-.08, .08), R.uniform(-.08, .08), 0), M['wood'])
    for (a, b) in zip(posts, posts[1:]):
        pa = Vector((a[0], a[1], hz(*a) + 1.)); pb = Vector((b[0], b[1], hz(*b) + 1.))
        mid = (pa + pb) / 2 - Vector((0, 0, .25))
        mb.seg(pa, mid, .02, .02, M['rope'], 4); mb.seg(mid, pb, .02, .02, M['rope'], 4)
    mb.add('cube', (-2.6, 1.8, hz(-2.6, 1.8) + .7), (.18, .14, .75), (0, 0, .3), M['slab'], smooth=False)
    mb.add('cone', (-2.6, 1.8, hz(-2.6, 1.8) + 1.55), (.24, .2, .12), (0, 0, .3), M['slab'], seg=4, smooth=False)
    for (x, y) in _scatter_pts(R, 160, -16, 16, -20, 8, lambda x, y: y < edge(x) - .2):
        grass(mb, x, y, hz(x, y), R.randint(5, 9), R.uniform(.25, .7), M['tuft'], R, .2, .45)
    mb.obj('path_props', .01)
    pt = pine_tree(6.5, seed + 3, (M['bark'], M['pine']), (2.6, 1.2), 8, 1.5).obj('lone_pine', .025)
    pt.location = (3.2, edge(3.2) - 1.2, hz(3.2, edge(3.2) - 1.2) - .2); pt.rotation_euler = (0, 0, -.4)
    # sky + sun + distance
    sky([(-.3, '#f0a0a0'), (0., '#ffc078'), (.05, '#ff9a60'), (.16, '#d0607a'), (.35, '#6a3078'), (1., '#1a1238')],
        stars=.3, clouds=('#ffc0a0', .5, .03, .22), seed=seed)
    moon(4, 3.5, 16, '#fff2c8', '#ffa060', strength=4., halo_s=1.6)
    ridge(70, 26, '#4a2a5a', seed + 5, (-85, 85), z0=-22, base=-40); ridge(120, 42, '#7a3c6a', seed + 6, (-80, 80), z0=-22, base=-40)
    ridge(175, 34, '#b05a74', seed + 7, (-75, 75), z0=-22, base=-40)
    if clouds:
        C.prim('plane', (0, 120, -24), (240, 140, 1), mat=C.emissive('cloudsea', '#b06a88', 1.))
        cl = [MB().add('ico', (0, 0, 0), (6, 4, 1.6), mat=M['cloud'], sub=2, smooth=True).obj(f'cl{k}', .0) for k in range(1)]
        cl[0].location = (0, 0, -300)
        for k in range(140):
            a = math.radians(R.uniform(-75, 75)); d = R.uniform(30, 170)
            inst(cl[0], (math.sin(a) * d, math.cos(a) * d, -24 + R.uniform(-1, 3)), R.uniform(-.3, .3), (R.uniform(.8, 2.5),) * 2 + (R.uniform(.6, 1.4),))
        for k in range(14):
            a = math.radians(R.uniform(-60, 60)); d = R.uniform(110, 160)
            inst(cl[0], (math.sin(a) * d, math.cos(a) * d, R.uniform(14, 60)), a, (R.uniform(3, 6), .8, R.uniform(.3, .6)))
    if birds:
        mb = MB(); bm_ = toon('bird', '#1a1020', '#0a0610', .5)
        for k in range(9):
            p = Vector((R.uniform(-14, 14), R.uniform(40, 70), R.uniform(6, 22))); s = R.uniform(.25, .5)
            for sd in (-1, 1): mb.seg(p, p + Vector((sd * s, 0, s * .35)), .03, .01, bm_, 3)
        mb.obj('birds', 0.)
    motes((0, 4, 2), (10, 8, 2.5), 40, '#ffd8a0', .018, 4, seed)
    key = C.sun((-.12, -1., -.13), '#ffa860', 3.2, 2.)
    fill = C.point((0, -10, 5), '#7a4aa8', 900, 4.); fill.data.use_shadow = False
    rim = C.point((0, 10, 2), '#ff9a50', 600, 2.); rim.data.use_shadow = False
    _COLL[0] = None
    return dict(name='cliff', collection=co, height=hz, edge=edge,
        anchors=dict(hero=_A(.4, 4.2, hz(.4, 4.2), 180), rival=_A(-1.6, -2.5, hz(-1.6, -2.5), 170),
                     pine=_A(2.2, 4.2, hz(2.2, 4.2), 200), path=_A(P[20][0], P[20][1], hz(*P[20]), 180)),
        cameras=dict(edge=_K((-2.6, -8.5, 1.5), (1., 6, 3.4), 22, 0, 'behind rival, hero and pine against the sun'),
                     low=_K((1.4, -.4, .28), (.2, 8, 3.6), 17, -5, 'worm-eye silhouette at the edge'),
                     side=_K((10., 3., 2.2), (0, 5, -.5), 26, 0, 'profile showing the drop and cloud sea'),
                     path=_K((-5., -20., 3.), (-1, -6, 1.), 30, 0, 'down the stepping-stone path')),
        lights=_rig(key, fill, rim, []))

# ================================================================== 4. beach at night with moon reflection
def hull(L=4.2, B=1.2, D=.6, mats=None, n=14):
    wood, inner = mats; rings = []
    for i in range(n + 1):
        t = i / n; x = -L / 2 + L * t; w = B / 2 * (1 - (2 * t - 1) ** 2) ** .6 + .02; sh = .06 + .2 * (2 * t - 1) ** 4
        rings.append([(x, w * math.cos(a), sh + D - D * math.sin(a) * (1 - (2 * t - 1) ** 6 * .5)) for a in [math.pi * k / 8 for k in range(9)]])
    mb = MB()
    for a, b in zip(rings, rings[1:]):
        for k in range(8):
            mb.bm.faces.new([mb.bm.verts.new(p) for p in (a[k], b[k], b[k + 1], a[k + 1])])
    mb._tag(0, wood, True)
    for k in (-.8, 0., .8): mb.add('cube', (k, 0, D * .75), (.08, B * .45, .03), mat=inner)
    return mb

def beach(seed=0, glints=600, pier=True, boat=True, **opts):
    """Night shore: sand with dunes and beach grass, foam lines, a broken pier, rock stacks with foam,
    beached boat, headland with lighthouse; huge moon with a glittering moon road on the sea."""
    R = random.Random(seed); co = _collection('beach')
    C.world('#0a1230', 1.)
    M = dict(sand=toon('sand', '#5c5e80', '#161838', .6, 'sand', rim='#c8d8ff', rim_amt=.12),
             sea=toon('sea', '#1c3266', '#070e2a', .6, rim='#5a7ac8', rim_amt=.35),
             rock=toon('brock', '#4a4e62', '#0e1028', .64, 'stone', rim='#aac4ff', rim_amt=.45),
             wood=toon('bwood', '#5a4a48', '#140e22', .6, 'planks', rim='#aac4ff', rim_amt=.3),
             boat=toon('boat', '#6a3a30', '#1a0c20', .6, 'planks', rim='#aac4ff', rim_amt=.35),
             inner=toon('binner', '#8a7a68', '#2a2040', .6, 'planks'), grass=toon('bgrass', '#6a7a6a', '#141a30', .6, rim='#bcd0ff', rim_amt=.4),
             head=C.emissive('headland', '#060a1c', 1.))
    foam = C.emissive('foam', '#cfe0ff', 1.6); glm = C.emissive('glint', '#fff4d8', 3.)
    g, hz = terrain('sand', -45, 45, -30, 9, .7, M['sand'], .35, .1, seed, flat=(0, -2, 6),
                    fn=lambda x, y: -max(0., y - 1.) * .13 + max(0., -y - 9) * .09)
    C.prim('plane', (0, 120, -.12), (300, 125, 1), mat=M['sea'])
    shore = lambda x: 1. + (.12 / .13) + .5 * math.sin(x * .3) + .25 * math.sin(x * .9)
    mb = MB()
    for k, off in enumerate((0., .9, 2.4, 4.5)):
        pts = [Vector((x, shore(x) + off + .25 * math.sin(x * .7 + k), -.1 if off else hz(x, shore(x)) + .02)) for x in [-40 + i * 1. for i in range(81)]]
        for a, b in zip(pts, pts[1:]): mb.seg(a, b, .05 - k * .008, .05 - k * .008, foam, 4)
    for k in range(40):
        y = R.uniform(8, 120); x = R.uniform(-60, 60); L = R.uniform(2, 8) * (1 + y / 60)
        mb.seg((x, y, -.11), (x + L, y + R.uniform(-.2, .2), -.11), .03 * (1 + y / 40), .03 * (1 + y / 40), foam, 4)
    mb.obj('foam', 0., shadow=False)
    # moon road
    az = 8.; mb = MB()
    for k in range(glints):
        t = R.random() ** 1.6; y = 5 + t * 160; spread = .6 + y * .07
        x = math.tan(math.radians(az)) * y + R.gauss(0, spread * (.5 + .5 * R.random()))
        w = R.uniform(.15, .6) * (1 + y / 25)
        mb.add('cube', (x, y, -.1), (w, .02 + y * .002, .005), mat=glm)
    mb.obj('moon_road', 0., shadow=False)
    mr = card((math.tan(math.radians(az)) * 60, 60, -.11), 14, 120, card_mat('roadglow', '#a8c0ff', .18, 1.5, 'shaft', add=True), rot=(math.radians(-90), 0, math.radians(-az)))
    mr.location = (math.tan(math.radians(az)) * 4, 4, -.1)
    # rocks
    rk = [rock(R.uniform(1.2, 2.2), seed + k, M['rock'], 1.3, 2, .3).obj(f'stack{k}', .025) for k in range(3)]
    for r_ in rk: r_.location = (0, 0, -300)
    for k, (x, y, s) in enumerate(((-9, 14, 1.6), (-11, 16, 1.), (-7.5, 15.5, .7), (13, 26, 2.), (15.5, 24, 1.1), (-30, 50, 3.), (-4, 4.5, .4), (5, -6, .35))):
        inst(rk[k % 3], (x, y, -.4), R.uniform(0, 6), s)
        if y > 6:
            mb = MB()
            for i in range(16):
                a0, a1 = 6.283 * i / 16, 6.283 * (i + 1) / 16; rr = 2. * s
                mb.seg((x + math.cos(a0) * rr, y + math.sin(a0) * rr * .7, -.1), (x + math.cos(a1) * rr, y + math.sin(a1) * rr * .7, -.1), .05, .05, foam, 4)
            mb.obj('foamring', 0., shadow=False)
    # pier
    if pier:
        mb = MB()
        for k in range(22):
            y = -1 + k * 2.2; h = 2.2 if k % 5 != 3 else 1.
            for sd in (-1, 1):
                if R.random() < .85: mb.seg((7 + sd * .9, y, hz(7, y) - .5 if y < 3 else -1.), (7 + sd * .9 + R.uniform(-.1, .1), y, h), .12, .1, M['wood'], 8)
            if k < 9 and k != 6:
                for j in range(5): mb.add('cube', (7, y - .9 + j * .45, 2.1), (1.15, .18, .05), (0, 0, R.uniform(-.05, .05)), M['wood'], smooth=False)
        mb.obj('pier', .018)
    if boat:
        b = hull(mats=(M['boat'], M['inner'])).obj('boat', .015)
        b.location = (-3.6, -5.5, hz(-3.6, -5.5) - .05); b.rotation_euler = (0, .18, .7)
    mb = MB()
    for k in range(7):
        x, y = R.uniform(-12, 12), R.uniform(-9, 0); a = R.uniform(0, 6.28); L = R.uniform(1, 2.5)
        mb.seg((x, y, hz(x, y) + .05), (x + math.cos(a) * L, y + math.sin(a) * L, hz(x + math.cos(a) * L, y + math.sin(a) * L) + .05), .09, .05, M['wood'], 6)
    for (x, y) in _scatter_pts(R, 110, -20, 20, -24, -4, lambda x, y: abs(x) > 2.5 or y < -14):
        grass(mb, x, y, hz(x, y), R.randint(6, 12), R.uniform(.4, .9), M['grass'], R, .25, .5)
    mb.obj('shore_props', .008)
    # headland + lighthouse
    ridge(110, 16, '#0a1028', seed + 8, (25, 75), base=-5, rough=.6); ridge(150, 10, '#141c40', seed + 9, (-70, -20), base=-5, rough=.5)
    lp = Vector((math.sin(math.radians(45)) * 105, math.cos(math.radians(45)) * 105, 0))
    mb = MB(); mb.add('cyl', (lp.x, lp.y, 8), (1.2, 1.2, 4), mat=M['head'], seg=10); mb.add('cyl', (lp.x, lp.y, 12.6), (1., 1., .6), mat=C.emissive('beacon', '#fff0b0', 6.), seg=10)
    mb.obj('lighthouse', 0., shadow=False); glow((lp.x, lp.y, 12.6), 5, '#ffe8a0', 2.)
    sky([(-.3, '#0a1230'), (0., '#2a3a78'), (.1, '#1c2a60'), (.45, '#0c1438'), (1., '#03050f')], stars=1.4, clouds=('#2a3a70', .6, .1, .35), seed=seed)
    moon(az, 22, 16, '#fff6e0', '#9ab8ff', strength=3.5)
    key = C.sun((-.14, -.9, -.4), '#bcd0ff', 1.8, 1.5)
    fill = C.point((0, -9, 4), '#3a4a9a', 500, 3.); fill.data.use_shadow = False
    rim = C.point((1, 6, 2.), '#cfe0ff', 300, 1.); rim.data.use_shadow = False
    _COLL[0] = None
    return dict(name='beach', collection=co, height=hz,
        anchors=dict(hero=_A(-.5, -1.2, hz(-.5, -1.2), 180), rival=_A(.9, 2.2, hz(.9, 2.2), 0),
                     boat=_A(-2.4, -4.4, hz(-2.4, -4.4), 150), pier=_A(7, 4, 2.15, 180)),
        cameras=dict(shore=_K((0., -12., 2.8), (0, 10, 3.), 24, 0, 'from the dunes: moon road, figures, pier'),
                     low=_K((1.5, -5., .45), (0, 8, 2.2), 17, -4, 'low on the sand, silhouettes on the moon road'),
                     pier=_K((7., 13., 2.6), (0, 0, 1.), 26, 0, 'from the pier back to the shore'),
                     tele=_K((-4., -26., 2.), (0, 2, 1.2), 70, 0, 'long lens, moon huge behind figures')),
        lights=_rig(key, fill, rim, []))

# ================================================================== 5. snowy field with falling snow
def bare_tree(mb, base, h, mat, R, depth=4, r=.22):
    def br(p, d, L, rr, k):
        q = p + d * L; mb.seg(p, q, rr, rr * .65, mat, 6)
        if k == 0: return
        for _ in range(2 if k < depth else 3):
            nd = (d + Vector((R.uniform(-.9, .9), R.uniform(-.9, .9), R.uniform(-.1, .5)))).normalized()
            br(q, nd, L * R.uniform(.55, .75), rr * .6, k - 1)
    br(Vector(base), Vector((0, 0, 1)), h * .38, r, depth)

def snow(seed=0, snowfall_on=True, count=5000, hut=True, **opts):
    """Moonlit snowfield: snow-laden fir belts, half-buried fence with sagging rope, bare black tree in the
    foreground, footprints into the distance, a far hut with a warm window, snowy ridges and falling snow."""
    R = random.Random(seed); co = _collection('snow')
    C.world('#18224a', 1.)
    M = dict(snow=toon('snowg', '#dfe8ff', '#5a6ab0', .55, rim='#ffffff', rim_amt=.15, split=.45),
             fir=toon('fir', '#1e3440', '#060c1e', .65), cap=toon('cap', '#e8f0ff', '#6a7ac0', .5, split=.4),
             bark=toon('sbark', '#2a2228', '#08060e', .6, 'bark'), black=toon('btree', '#17121c', '#050308', .5),
             wood=toon('swood', '#5a4440', '#160e20', .6, 'planks'), rope=toon('srope', '#c8b898', '#3a3a6a', .5),
             step=toon('step', '#9aa8dc', '#3a4688', .5), stone=toon('sstone', '#6a6e80', '#1a1e3a', .62, 'stone'),
             thatch=toon('thatch', '#5a4a3a', '#140e1e', .6, 'tiles'))
    g, hz = terrain('field', -60, 60, -30, 90, .5, M['snow'], .9, .06, seed, flat=(0, 1, 7),
                    fn=lambda x, y: .02 * max(0, abs(x) - 10) ** 1.5)
    firs = [conifer(R.uniform(6, 11), R.uniform(1.6, 2.6), 5, (M['bark'], M['fir']), M['cap'], seed + k).obj(f'fir{k}', .025) for k in range(4)]
    for f in firs: f.location = (0, 0, -300)
    keep = lambda x, y: (abs(x) > 9 + .1 * y) or (y > 45 and abs(x - 5) > 4)
    for k, (x, y) in enumerate(_scatter_pts(R, 130, -55, 55, -20, 88, keep)):
        inst(firs[k % 4], (x, y, hz(x, y) - .2), R.uniform(0, 6), R.uniform(.7, 1.4))
    for k, (x, y) in enumerate(((-6.5, -4.), (-8., 3.), (7.5, 10.), (-4.5, 22.))):
        inst(firs[k % 4], (x, y, hz(x, y) - .2), R.uniform(0, 6), R.uniform(.8, 1.1))
    mb = MB()
    bare_tree(mb, (3.4, -5., hz(3.4, -5.) - .2), 7., M['black'], R, 4, .2)
    mb.add('ico', (3.4, -5., hz(3.4, -5.)), (.7, .7, .25), mat=M['snow'], sub=2)
    fence = [(-4. + .14 * y + .5 * math.sin(y * .2), y) for y in range(-10, 40, 2)]
    tops = []
    for (x, y) in fence:
        z = hz(x, y); hgt = R.uniform(.7, 1.2); tilt = (R.uniform(-.15, .15), R.uniform(-.15, .15))
        mb.add('cube', (x, y, z + hgt / 2 - .2), (.07, .07, hgt / 2), (tilt[0], tilt[1], 0), M['wood'])
        mb.add('cube', (x, y, z + hgt - .17), (.085, .085, .04), mat=M['cap'])
        mb.add('ico', (x, y, z - .05), (.3, .3, .15), mat=M['snow'], sub=1)
        tops.append(Vector((x, y, z + hgt - .3)))
    for a, b in zip(tops, tops[1:]):
        mid = (a + b) / 2 - Vector((0, 0, .22)); mb.seg(a, mid, .015, .015, M['rope'], 4); mb.seg(mid, b, .015, .015, M['rope'], 4)
    for i in range(60):
        y = -8 + i * .62; x = .25 * math.sin(y * .2) + (.13 if i % 2 else -.13)
        mb.add('cyl', (x, y, hz(x, y) + .005), (.08, .15, .012), (0, 0, R.uniform(-.1, .1)), M['step'], seg=8)
    mb.obj('field_props', .012)
    sl = stone_lantern((M['stone'], C.emissive('slglow', '#ffb060', 4.)), snow=M['cap']).obj('snow_lantern', .018)
    sl.location = (1.9, 7., hz(1.9, 7.) - .15)
    prac = [lamp((1.9, 7., hz(1.9, 7.) + 1.15), '#ffb060', 50, .08, False, .25, 1)]
    if hut:
        hx, hy = 5., 52.; hz0 = hz(hx, hy); mb = MB()
        mb.add('cube', (hx, hy, hz0 + 1.3), (2.6, 2., 1.5), mat=M['wood'])
        mb.add('cube', (hx - .9, hy - 2.02, hz0 + 1.4), (.55, .02, .4), mat=C.emissive('hutwin', '#ffb45a', 4.))
        mb.add('cube', (hx + 1.4, hy - 2.02, hz0 + 1.1), (.4, .02, .7), mat=C.emissive('hutdoor', '#ff9a40', 2.5))
        mb.add('cube', (hx + 1.6, hy + .8, hz0 + 4.), (.25, .25, .8), mat=M['stone'])
        mb.obj('hut', .02)
        r = roof(5.2, 4., 1.8, M['cap'], over=.6, lift=.2, name='hut_roof'); r.location = (hx, hy, hz0 + 2.8)
        prac.append(C.point((hx - .9, hy - 2.6, hz0 + 1.4), '#ffa850', 300, .4)); prac[-1].data.use_shadow = False
        mist((hx + 1.6, hy + .8, hz0 + 4.6), 2.5, 6., '#8a94b8', .35, seed=3)
        glow((hx - .9, hy - 2.2, hz0 + 1.4), 1.2, '#ffb060', 1.5)
    sky([(-.3, '#141c40'), (0., '#3a4a88'), (.15, '#26346e'), (.5, '#121a44'), (1., '#060a1e')], stars=.6,
        clouds=('#4a5890', .7, .2, .55), seed=seed)
    moon(-22, 38, 11, '#f4f8ff', '#a8c0ff', strength=3.)
    ridge(100, 26, '#7a8ac8', seed + 10, base=-10, z0=-4); ridge(150, 40, '#5a6aa8', seed + 11, base=-10, z0=-4)
    ridge(75, 10, '#2a3466', seed + 12, base=-10, z0=-1)
    for k in range(10):
        y = R.uniform(-4, 60); mist((R.uniform(-14, 14), y, hz(0, y) - .3), R.uniform(10, 20), R.uniform(1, 2.2), '#c8d4ff', .3, seed=k)
    if snowfall_on: snowfall((0, 6, 0), (24, 34, 12), count, .8, .016, seed=seed)
    fog_volume((0, 30, 6), (120, 120, 14), .006, '#9aa8d8')
    key = C.sun(tuple(-_dirv(-22, 38)), '#b8c8ff', 1.6, 2.)
    fill = C.point((0, -9, 4), '#5a6ac8', 500, 3.); fill.data.use_shadow = False
    rim = C.point((-2, 9, 3), '#c8d8ff', 300, 1.); rim.data.use_shadow = False
    _COLL[0] = None
    return dict(name='snow', collection=co, height=hz,
        anchors=dict(hero=_A(-.4, .5, hz(-.4, .5), 180), rival=_A(.5, 8.5, hz(.5, 8.5), 0),
                     lantern=_A(1.2, 6., hz(1.2, 6.), 0), tree=_A(2.6, -4., hz(2.6, -4.), 0)),
        cameras=dict(field=_K((-.6, -11., 1.5), (0, 8, 3.6), 24, 0, 'across the field, fence leading in'),
                     low=_K((1.8, -2.4, .32), (-.4, 6, 3.4), 17, 5, 'low through falling snow'),
                     tele=_K((-6., -18., 2.4), (0, 6, 1.4), 55, 0, 'compressed duel framing'),
                     tree=_K((5.5, -9., 1.2), (2., 2., 2.4), 22, 0, 'past the black tree')),
        lights=_rig(key, fill, rim, prac))

# ================================================================== 6. traditional house interior, candlelight
def shoji(mb, x, y, w, h, z0, wood, rot=0., rows=6, cols=3):
    """frame + lattice (paper added separately so moonlight can shine through)"""
    def P(dx, dz): return (x + dx * math.cos(rot), y + dx * math.sin(rot), z0 + dz)
    for dx in (-w / 2 + .03, w / 2 - .03): mb.add('cube', P(dx, h / 2), (.03, .03, h / 2), (0, 0, rot), wood)
    for dz in (.05, h - .03): mb.add('cube', P(0, dz), (w / 2, .03, .04), (0, 0, rot), wood)
    for i in range(1, cols): mb.add('cube', P(-w / 2 + w * i / cols, h / 2), (.012, .022, h / 2), (0, 0, rot), wood)
    for j in range(1, rows): mb.add('cube', P(0, .1 + (h - .13) * j / rows), (w / 2, .022, .012), (0, 0, rot), wood)

def interior(seed=0, open_door=True, candles=True, garden=True, **opts):
    """Tatami room at night: shoji wall with the centre panels slid open onto a veranda and moonlit garden,
    painted fusuma, tokonoma alcove with scroll, beams, low table, cushions, andon lamps, candle stands,
    charcoal brazier. Moonlight throws lattice shadows across the mats; candles flicker."""
    R = random.Random(seed); co = _collection('interior')
    C.world('#0a0a18', 1.)
    M = dict(tatami=toon('tatami', '#b0a468', '#3a2a40', .6, 'tatami', rim='#ffe0a0', rim_amt=.08),
             border=toon('heri', '#1c2038', '#08081a', .5), wood=toon('iwood', '#6a4a36', '#1c0e1a', .6, 'planks'),
             dark=toon('idark', '#3a2620', '#0c0610', .6, 'planks'), plaster=toon('plaster', '#b8a688', '#3a2a40', .6),
             fusuma=toon('fusuma', '#d8caa8', '#4a3a50', .6, 'wave'), scrollm=toon('scroll', '#ece4cc', '#4a4058', .55, 'scroll'),
             cushion=toon('zabuton', '#6a2030', '#1a0814', .6), cer=toon('ceramic', '#3a3a48', '#0e0e1a', .5, spec=.6),
             veranda=toon('engawa', '#5a4438', '#140c1a', .6, 'planks', rim='#bcd0ff', rim_amt=.2),
             moss=toon('gmoss', '#2e5040', '#0a1424', .6), rock=toon('grock', '#5a6070', '#141a30', .62, 'stone', rim='#bcd0ff', rim_amt=.4),
             maple=toon('maple', '#b02a2a', '#2a0820', .6, rim='#ff9a8a', rim_amt=.3), bark=toon('gbark', '#3a2a26', '#0a0610', .6, 'bark'),
             fencem=toon('bfence', '#6a7a4a', '#1a2030', .6), candle=toon('candle', '#f0e8d8', '#8a6a5a', .4))
    X0, X1, Y0, Y1, H, KZ = -3.6, 3.6, -2.7, 6.3, 2.8, 1.85
    mb = MB()
    for bx in range(4):
        for by in range(5):
            cx, cy = X0 + .9 + 1.8 * bx, Y0 + .9 + 1.8 * by
            horiz = (bx + by) % 2 == 0
            for k in (-1, 1):
                mx, my = (cx, cy + k * .45) if horiz else (cx + k * .45, cy)
                sx, sy = (.89, .44) if horiz else (.44, .89)
                mb.add('cube', (mx, my, .03), (sx, sy, .03), mat=M['tatami'], rot=(0, 0, 0) if horiz else (0, 0, 0))
                for e in (-1, 1):
                    if horiz: mb.add('cube', (mx, my + e * (sy - .02), .062), (sx, .025, .004), mat=M['border'])
                    else: mb.add('cube', (mx + e * (sx - .02), my, .062), (.025, sy, .004), mat=M['border'])
    mb.obj('tatami', .004, 2.)
    # structure
    mb = MB()
    for x in (X0, -1.8, 0., 1.8, X1):
        for y in (Y0, Y1): mb.add('cube', (x, y, H / 2), (.07, .07, H / 2), mat=M['wood'])
    for y in (-.9, .9, 2.7, 4.5):
        for x in (X0, X1): mb.add('cube', (x, y, H / 2), (.07, .07, H / 2), mat=M['wood'])
    for y in (Y0, Y1): mb.add('cube', (0, y, KZ + .05), (X1, .06, .05), mat=M['wood'])
    for x in (X0, X1): mb.add('cube', (x, (Y0 + Y1) / 2, KZ + .05), (.06, (Y1 - Y0) / 2, .05), mat=M['wood'])
    mb.add('cube', (0, (Y0 + Y1) / 2, H + .03), (X1 + .1, (Y1 - Y0) / 2 + .1, .03), mat=M['dark'])
    for i in range(13): mb.add('cube', (X0 + .6 * i, (Y0 + Y1) / 2, H - .03), (.03, (Y1 - Y0) / 2, .03), mat=M['wood'])
    for y in (Y0 + 2.5, Y0 + 5.5): mb.add('cube', (0, y, H - .12), (X1, .1, .1), mat=M['wood'])
    for x in (X0, X1): mb.add('cube', (x * 1.005, (Y0 + Y1) / 2, (KZ + H) / 2 + .05), (.03, (Y1 - Y0) / 2, (H - KZ) / 2 - .05), mat=M['plaster'])
    mb.add('cube', (0, Y0 - .02, (KZ + H) / 2 + .05), (X1, .03, (H - KZ) / 2 - .05), mat=M['plaster'])
    for i in range(4):   # ramma transom over the shoji wall
        cx = X0 + .9 + 1.8 * i
        mb.add('cube', (cx, Y1 + .01, (KZ + H) / 2 + .05), (.88, .015, (H - KZ) / 2 - .06), mat=M['dark'])
    # fusuma: left wall, front wall; right wall + tokonoma
    for i in range(5):
        mb.add('cube', (X0 + .02, Y0 + .9 + 1.8 * i, KZ / 2), (.02, .88, KZ / 2), mat=M['fusuma'])
    for i in range(4):
        mb.add('cube', (X0 + .9 + 1.8 * i, Y0 + .02, KZ / 2), (.88, .02, KZ / 2), mat=M['fusuma'])
    for i in (0, 1, 3, 4):
        mb.add('cube', (X1 - .02, Y0 + .9 + 1.8 * i, KZ / 2), (.02, .88, KZ / 2), mat=M['fusuma'])
    ty0, ty1 = 2.7 - .9, 4.5 - .9
    mb.add('cube', (X1 + .45, (ty0 + ty1) / 2, H / 2), (.03, .9, H / 2), mat=M['plaster'])
    mb.add('cube', (X1 + .2, (ty0 + ty1) / 2, .1), (.27, .9, .1), mat=M['dark'])
    mb.add('cube', (X1 + .43, (ty0 + ty1) / 2, 1.2), (.01, .32, .6), mat=M['scrollm'])
    mb.add('cyl', (X1 + .4, (ty0 + ty1) / 2, .58), (.025, .025, .37), (math.pi / 2, 0, 0), M['dark'])
    mb.add('sphere', (X1 + .2, (ty0 + ty1) / 2 + .45, .38), (.1, .1, .16), mat=M['cer'], seg=12)
    for k in range(4):
        a = R.uniform(-.8, .8); mb.seg((X1 + .2, (ty0 + ty1) / 2 + .45, .5), (X1 + .2 - .4 * abs(a), (ty0 + ty1) / 2 + .45 + .4 * a, 1.0 + k * .1), .012, .006, M['bark'], 4)
        mb.add('ico', (X1 + .2 - .4 * abs(a), (ty0 + ty1) / 2 + .45 + .4 * a, 1.0 + k * .1), .06, mat=M['maple'], sub=1)
    mb.add('cube', (X1 + .03, (ty0 + ty1) / 2, KZ + .02), (.05, .9, .06), mat=M['wood'])
    # shoji wall (y = Y1): outer panels fixed, centre panels slid behind them when open
    papers = MB(); pm = C.emissive('shojipaper', '#a8bce8', .9)
    slots = [(-2.7, 0.), (-.9, 0.), (.9, 0.), (2.7, 0.)]
    if open_door: slots = [(-2.7, .0), (-2.5, .07), (2.5, .07), (2.7, .0)]
    for (x, dy) in slots:
        shoji(mb, x, Y1 + dy, 1.8, KZ, 0., M['wood'])
        papers.add('cube', (x, Y1 + dy + .03, KZ / 2), (.88, .004, KZ / 2 - .04), mat=pm)
    mb.add('cube', (0, Y1, .015), (X1, .06, .015), mat=M['dark'])
    # props
    mb.add('cube', (0, 1.8, .33), (.6, .42, .025), mat=M['dark'])
    for sx in (-1, 1):
        for sy in (-1, 1): mb.add('cube', (sx * .52, 1.8 + sy * .34, .16), (.035, .035, .16), mat=M['dark'])
    for (x, y) in ((-.25, 1.75), (.22, 1.9)): mb.add('cyl', (x, y, .39), (.045, .045, .035), mat=M['cer'], seg=10)
    mb.add('sphere', (0., 1.65, .42), (.09, .09, .075), mat=M['cer'], seg=12)
    for y in (.85, 2.75): mb.add('cube', (0, y, .06), (.34, .34, .05), mat=M['cushion'])
    glowp = C.emissive('andon', '#ffc070', 2.2); prac = []
    for k, (x, y) in enumerate(((-2.7, .1), (2.7, 4.9))):
        for sx in (-1, 1):
            for sy in (-1, 1): mb.add('cube', (x + sx * .18, y + sy * .18, .4), (.02, .02, .4), mat=M['dark'])
        mb.add('cube', (x, y, .55), (.16, .16, .22), mat=glowp)
        mb.add('cube', (x, y, .8), (.2, .2, .02), mat=M['dark'])
        prac.append(lamp((x, y, .55), '#ffb060', 70, .15, k == 0, .12, k))
    flame = C.emissive('flame', '#ffd070', 8.)
    if candles:
        for k, (x, y) in enumerate(((-1.5, 3.9), (1.6, .1), (-2.9, 5.4), (1.4, 3.6))):
            mb.add('cyl', (x, y, .015), (.12, .12, .015), mat=M['dark'], seg=10)
            mb.seg((x, y, 0), (x, y, .85), .018, .014, M['dark'], 6)
            mb.add('cyl', (x, y, .86), (.07, .07, .01), mat=M['dark'], seg=10)
            mb.add('cyl', (x, y, .93), (.022, .022, .07), mat=M['candle'], seg=8)
            mb.add('sphere', (x, y, 1.03), (.014, .014, .035), mat=flame, seg=8)
            glow((x, y, 1.03), .22, '#ffb050', 2.5)
            prac.append(lamp((x, y, 1.08), '#ffa850', 40, .03, k == 1, .4, k + 3))
    mb.add('cyl', (1.7, 2.3, .18), (.24, .24, .18), mat=M['cer'], seg=14)
    mb.add('cyl', (1.7, 2.3, .34), (.2, .2, .02), mat=C.emissive('coals', '#ff5a1a', 3.), seg=14)
    prac.append(lamp((1.7, 2.3, .5), '#ff6a2a', 30, .1, False, .3, 9))
    mb.obj('room', .008, 1.5)
    papers.obj('shoji_paper', 0., shadow=False)
    # veranda + garden
    mb = MB()
    mb.add('cube', (0, Y1 + .7, -.04), (X1 + .6, .6, .04), mat=M['veranda'])
    for x in (X0 - .3, 0., X1 + .3): mb.add('cube', (x, Y1 + 1.25, H / 2), (.07, .07, H / 2 + .1), mat=M['wood'])
    mb.add('cube', (0, Y1 + 1.25, H + .1), (X1 + .8, .08, .1), mat=M['wood'])
    mb.obj('veranda', .008, 1.5)
    er = roof(X1 * 2 + 1.5, 1.6, .25, toon('eave', '#2e3244', '#0a0c1c', .6, 'tiles'), over=.5, lift=.1, name='eave'); er.location = (0, Y1 + .9, H + .2)
    if garden:
        gg, ghz = terrain('garden', -14, 14, Y1 + 1.4, 20, .8, M['moss'], .25, .3, seed, uvk=.8)
        gg.location.z = -.45
        mb = MB()
        for (x, y, s) in ((-1.8, 9.5, .7), (1.2, 10.5, .45), (2.8, 8.6, .35)):
            r_ = rock(s, int(x * 10), M['rock'], .7); r_.obj('grock', .015).location = (x, y, -.45)
        for x in range(-14, 15):
            mb.seg((x * .5, 13.5, -.5), (x * .5, 13.5, 1.6), .035, .035, M['fencem'], 6)
        for z in (.2, .8, 1.4): mb.add('cube', (0, 13.45, z), (7.2, .03, .03), mat=M['dark'])
        mb.obj('garden_fence', .01)
        mp_ = pine_tree(4.5, seed + 5, (M['bark'], M['maple']), (1.4, -.3), 7, 1.1).obj('maple', .015)
        mp_.location = (-3.2, 11., -.45)
        gl = stone_lantern((M['rock'], C.emissive('gl', '#ffb060', 3.))).obj('garden_lantern', .015); gl.location = (2.4, 10.5, -.45)
        prac.append(lamp((2.4, 10.5, .85), '#ffb060', 40, .08, False, .25, 11))
        for k in range(6):
            conifer(R.uniform(6, 9), 1.6, 5, (M['bark'], toon('gcedar', '#1e3a3a', '#060c1a', .65)), seed=k).obj('gcedar', .02).location = (-7 + k * 2.8, 16 + R.uniform(0, 2), -.5)
        sky([(-.3, '#0a1028'), (0., '#22306a'), (.3, '#121c48'), (1., '#04060f')], stars=1., seed=seed)
        moon(10, 24, 10, halo='#9ab8ff')
    key = C.sun((-.18, -.82, -.42), '#9ab8ff', 2.2, 1.)
    fill = C.point((0, 1., 2.4), '#ff9a50', 60, 1.); fill.data.use_shadow = False
    rim = C.point((0, Y1 + 2, 1.5), '#a8c4ff', 250, 1.); rim.data.use_shadow = False
    _COLL[0] = None
    return dict(name='interior', collection=co, height=lambda x, y: 0.,
        anchors=dict(hero=_A(-.7, .5, .06, 200), rival=_A(.6, 4.4, .06, 10), seat_a=_A(0, .85, .1, 180), seat_b=_A(0, 2.75, .1, 0),
                     veranda=_A(0, Y1 + .7, 0, 0), alcove=_A(X1 - .9, 2.7, .06, -90)),
        cameras=dict(room=_K((.4, -2.35, 1.25), (0, 5, 1.2), 18, 0, 'room to the open shoji and garden'),
                     low_table=_K((2.3, .3, .5), (-.6, 4.2, 1.05), 22, 0, 'low across the table, candles foreground'),
                     garden=_K((1.3, 10., 1.4), (0, 2, 1.), 24, 0, 'from the garden into the lit room'),
                     alcove=_K((-2.8, 1., 1.5), (3.4, 2.7, 1.0), 24, 0, 'towards tokonoma and scroll')),
        lights=_rig(key, fill, rim, prac))

PRESETS = dict(shrine=shrine, forest=forest, cliff=cliff, beach=beach, snow=snow, interior=interior)

def build(preset='shrine', seed=0, **opts):
    """build a location preset by name -> dict(name, collection, anchors, cameras, lights, height)"""
    return PRESETS[preset](seed=seed, **opts)

def preview(preset, out_dir, cams=None, W=540, H=960, samples=8, seed=0, figures=True):
    """render suggested cameras of one preset with placeholder figures at the anchors"""
    C.reset(W, H, samples)
    S = build(preset, seed)
    if figures:
        for k in ('hero', 'rival'):
            a = S['anchors'].get(k)
            if a: figure(a['loc'], a['yaw'], col='#e4dcf0' if k == 'hero' else '#c8b8d8', name=k)
    settle(1); bloom()
    os.makedirs(out_dir, exist_ok=True); outs = []
    for c in (cams or list(S['cameras'])[:2]):
        use_camera(S, c); p = os.path.join(out_dir, f'{preset}_{c}.png'); C.render(p); outs.append(p)
    return outs

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    names = list(PRESETS) if not a or a[0] == 'all' else a[0].split(',')
    out = a[1] if len(a) > 1 else 'out/nature'
    spp = int(a[2]) if len(a) > 2 else 8
    cams = a[3].split(',') if len(a) > 3 else None
    for n in names: preview(n, out, cams, samples=spp)
