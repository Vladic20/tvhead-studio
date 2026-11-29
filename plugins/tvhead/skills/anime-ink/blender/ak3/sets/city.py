"""City night location presets for vertical 9:16 anime shots (Blender 5.2, bpy, all geometry authored here).

    from ak3 import core as C
    from ak3.sets import city
    C.reset(1080, 1920, 16); city.look()
    S = city.neon_street(seed=3)            # or city.build('neon_street', seed=3)
    city.shoot(S, 'low')                     # camera from S['cams']
    hero_xyz = S['anchors']['hero']

Presets (PRESETS): neon_street, alley, rooftop, burning, corridor. Every builder returns
dict(name, anchors={name: (x, y, z)}, cams={name: dict(loc, target, lens, roll)},
     lights=dict(key, rim, fill=[...], practical=[...]), fx=dict(...)).
Convention: z up, sets run along +y, the default cameras look toward +y; anchors are floor points.
Heavy repeated geometry is merged per material with Kit, so a set is ~30-60 objects.
"""
import bpy, bmesh, math, random
from contextlib import contextmanager
from mathutils import Vector, Matrix, Euler
from .. import core as C

# ---------------------------------------------------------------- geometry kit
_BV = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
_BF = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


class Kit:
    """Batches primitives per (material, ink) into one mesh each. kit.at(loc, rz) nests local transforms.
    Faces carry a float 'seed' attribute (read by facade_mat for per-building variation)."""

    def __init__(s, name='kit'):
        s.name = name; s.parts = {}; s.T = Matrix.Identity(4)

    @contextmanager
    def at(s, loc=(0, 0, 0), rz=0., rot=None):
        old = s.T
        s.T = old @ Matrix.LocRotScale(Vector(loc), Euler(rot or (0, 0, rz)), Vector((1, 1, 1)))
        try: yield s
        finally: s.T = old

    def mesh(s, mat, verts, faces, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), ink=0., smooth=False, seed=0.):
        k = (mat.name, round(ink, 4))
        P = s.parts.setdefault(k, dict(mat=mat, ink=ink, v=[], f=[], sm=[], sd=[]))
        M = s.T @ Matrix.LocRotScale(Vector(loc), Euler(rot), Vector(scale)); o = len(P['v'])
        P['v'] += [M @ Vector(v) for v in verts]
        P['f'] += [tuple(i + o for i in f) for f in faces]
        P['sm'] += [smooth] * len(faces); P['sd'] += [seed] * len(faces)

    def box(s, mat, loc, half, rot=(0, 0, 0), **kw):
        s.mesh(mat, _BV, _BF, loc, rot, half, **kw)

    def slab(s, mat, x0, x1, y0, y1, z0, z1, **kw):
        s.box(mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0) / 2, abs(y1 - y0) / 2, abs(z1 - z0) / 2), **kw)

    def cyl(s, mat, loc, r, h, n=12, r2=None, rot=(0, 0, 0), cap=True, **kw):
        """cylinder/cone from loc along local +z, height h."""
        r2 = r if r2 is None else r2
        v = [(math.cos(2 * math.pi * i / n) * r, math.sin(2 * math.pi * i / n) * r, 0) for i in range(n)]
        v += [(math.cos(2 * math.pi * i / n) * r2, math.sin(2 * math.pi * i / n) * r2, h) for i in range(n)]
        f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if cap: f += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        kw.setdefault('smooth', True)
        s.mesh(mat, v, f, loc, rot, **kw)

    def rod(s, mat, a, b, r, n=6, **kw):
        a, b = Vector(a), Vector(b); d = b - a
        if d.length < 1e-6: return
        q = d.normalized().to_track_quat('Z', 'Y').to_euler()
        s.cyl(mat, a, r, d.length, n, rot=tuple(q), **kw)

    def ball(s, mat, loc, r, seg=10, rings=6, **kw):
        rr = r if isinstance(r, (tuple, list)) else (r, r, r)
        v = [(0, 0, -1)] + [(math.sin(math.pi * j / rings) * math.cos(2 * math.pi * i / seg),
                             math.sin(math.pi * j / rings) * math.sin(2 * math.pi * i / seg),
                             -math.cos(math.pi * j / rings)) for j in range(1, rings) for i in range(seg)] + [(0, 0, 1)]
        f = [(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)]
        for j in range(rings - 2):
            a = 1 + j * seg; b = a + seg
            f += [(a + i, a + (i + 1) % seg, b + (i + 1) % seg, b + i) for i in range(seg)]
        t = len(v) - 1; a = 1 + (rings - 2) * seg
        f += [(a + i, a + (i + 1) % seg, t) for i in range(seg)]
        kw.setdefault('smooth', True)
        s.mesh(mat, v, f, loc, kw.pop('rot', (0, 0, 0)), rr, **kw)

    def quad(s, mat, corners, **kw):
        s.mesh(mat, corners, [(0, 1, 2, 3)], **kw)

    def flush(s, name=None):
        objs = []
        for (mn, ink), P in s.parts.items():
            if not P['f']: continue
            me = bpy.data.meshes.new(f'{name or s.name}_{mn}')
            me.from_pydata([tuple(v) for v in P['v']], [], P['f']); me.update()
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
            me.polygons.foreach_set('use_smooth', P['sm'])
            a = me.attributes.new('seed', 'FLOAT', 'FACE'); a.data.foreach_set('value', P['sd'])
            o = bpy.data.objects.new(me.name, me); C.link(o); me.materials.append(P['mat'])
            if ink: C.outline(o, ink)
            objs.append(o)
        s.parts = {}
        return objs


def catenary(a, b, sag=.5, n=14):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))) for t in (i / (n - 1) for i in range(n))]


def wires(paths, r=.012, col='#07070c', name='wires'):
    """one curve object holding every cable path (lists of points)."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 1
    for p in paths:
        sp = cu.splines.new('POLY'); sp.points.add(len(p) - 1)
        for i, q in enumerate(p): sp.points[i].co = (q[0], q[1], q[2], 1)
    o = bpy.data.objects.new(name, cu); C.link(o); cu.materials.append(C.emissive(name, col, 1.))
    return o


# ---------------------------------------------------------------- materials
def _nt(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    return m, nt, nt.nodes, nt.links, next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')


class _G:
    """tiny node-graph helper for math-heavy materials."""
    def __init__(s, nt): s.N, s.L = nt.nodes, nt.links

    def _in(s, sock, v):
        if hasattr(v, 'links') or hasattr(v, 'is_output'): s.L.new(v, sock)
        else: sock.default_value = v

    def op(s, kind, a, b=0.):
        n = s.N.new('ShaderNodeMath'); n.operation = kind; s._in(n.inputs[0], a); s._in(n.inputs[1], b); return n.outputs[0]

    def mix(s, f, a, b, blend='MIX'):
        n = s.N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = blend
        s._in(n.inputs[0], f); s._in(n.inputs[6], C.hexc(a) if isinstance(a, str) else a); s._in(n.inputs[7], C.hexc(b) if isinstance(b, str) else b)
        return n.outputs[2]

    def ramp(s, x, stops, interp='LINEAR'):
        n = s.N.new('ShaderNodeValToRGB'); cr = n.color_ramp; cr.interpolation = interp
        while len(cr.elements) < len(stops): cr.elements.new(.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p; e.color = C.hexc(c) if isinstance(c, str) else ((c, c, c, 1) if isinstance(c, (int, float)) else c)
        s._in(n.inputs[0], x); return n.outputs[0]

    def cel(s, base, shade, amt=.6, split=.5, soft=.05):
        """toon lighting term like core.toon: returns lit colour socket."""
        dif = s.N.new('ShaderNodeBsdfDiffuse'); s2r = s.N.new('ShaderNodeShaderToRGB'); s.L.new(dif.outputs[0], s2r.inputs[0])
        bw = s.N.new('ShaderNodeRGBToBW'); s.L.new(s2r.outputs[0], bw.inputs[0])
        r = s.ramp(bw.outputs[0], [(max(0, split * .5 - soft), 0.), (split * .5 + soft, 1.)], 'EASE')
        dark = s.mix(amt, base, shade, 'MULTIPLY')
        lit = s.mix(r, dark, base)
        return s.mix(.12, lit, s2r.outputs[0], 'MULTIPLY')


def facade_mat(name, walls=('#2a2440', '#30263a'), lit=('#ffcf8a', '#8adfff', '#ff9ad0'), density=.4, strength=4.,
               cell=(2.2, 3.1), win=(.6, .55), dark='#0b0f1e', shade='#120c2a', min_z=-1e4, burnt=0.):
    """cel-shaded building wall with a window grid in world space (cells along x+y and z). Per-building
    variation from the face attribute 'seed'. burnt>0 blackens random wall patches (burning city)."""
    m, nt, N, L, out = _nt(name); g = _G(nt)
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
    nsep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], nsep.inputs[0])
    at = N.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'seed'; sd = at.outputs['Fac']
    hx = g.op('DIVIDE', g.op('ADD', sep.outputs[0], sep.outputs[1]), cell[0]); vz = g.op('DIVIDE', sep.outputs[2], cell[1])
    side = g.op('LESS_THAN', g.op('ABSOLUTE', nsep.outputs[2]), .5)
    mask = g.op('MULTIPLY', g.op('LESS_THAN', g.op('FRACT', hx), win[0]), g.op('LESS_THAN', g.op('FRACT', vz), win[1]))
    mask = g.op('MULTIPLY', g.op('MULTIPLY', mask, side), g.op('GREATER_THAN', sep.outputs[2], min_z))
    cmb = N.new('ShaderNodeCombineXYZ'); L.new(g.op('FLOOR', hx), cmb.inputs[0]); L.new(g.op('FLOOR', vz), cmb.inputs[1])
    L.new(g.op('FLOOR', g.op('ADD', g.op('MULTIPLY', sd, 997.), .5)), cmb.inputs[2])  # quantised: interpolated face attrs jitter
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L.new(cmb.outputs[0], wn.inputs[0])
    cs = N.new('ShaderNodeSeparateColor'); L.new(wn.outputs['Color'], cs.inputs[0])
    dens = g.op('ADD', density, g.op('MULTIPLY', g.op('SUBTRACT', g.op('FRACT', g.op('MULTIPLY', sd, 7.31)), .5), .4))
    on = g.op('MULTIPLY', g.op('LESS_THAN', wn.outputs['Value'], dens), mask)
    lc = g.ramp(cs.outputs[0], [(i / max(1, len(lit) - 1) * .999, c) for i, c in enumerate(lit)], 'CONSTANT')
    lc = g.mix(1., lc, g.op('ADD', strength * .45, g.op('MULTIPLY', cs.outputs[1], strength * .9)), 'MULTIPLY')
    wall = g.mix(g.op('FRACT', g.op('MULTIPLY', sd, 3.7)), walls[0], walls[-1])
    col = g.cel(wall, shade, .62)
    if burnt:
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .35; nz.inputs['Detail'].default_value = 4
        L.new(geo.outputs['Position'], nz.inputs['Vector'])
        col = g.mix(g.ramp(nz.outputs['Fac'], [(.6 - burnt * .2, 0.), (.66 - burnt * .2, 1.)]), col, '#050304')
    col = g.mix(mask, col, dark)
    col = g.mix(on, col, lc)
    em = N.new('ShaderNodeEmission'); L.new(col, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    return m


def wet_mat(name='wet', col='#0d0e16', puddle=.48, scale=.22, rough=(.03, .38), tint='#1a1c2a'):
    """reflective asphalt: noise-driven puddles (mirror) inside rougher wet tarmac. Needs look(rt=True)."""
    m, nt, N, L, out = _nt(name); g = _G(nt)
    geo = N.new('ShaderNodeNewGeometry')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
    L.new(geo.outputs['Position'], nz.inputs['Vector'])
    p = g.ramp(nz.outputs['Fac'], [(puddle, 0.), (puddle + .03, 1.)])
    bs = N.new('ShaderNodeBsdfPrincipled')
    L.new(g.mix(p, tint, col), bs.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); L.new(p, rr.inputs[0]); rr.inputs[3].default_value = rough[1]; rr.inputs[4].default_value = rough[0]
    L.new(rr.outputs[0], bs.inputs['Roughness'])
    try: bs.inputs['Specular IOR Level'].default_value = .7
    except Exception: pass
    L.new(bs.outputs[0], out.inputs[0])
    return m


def volume_mat(name, col='#8090b0', density=.02, aniso=.3, noise=0., glow=None, glow_s=0., falloff=False):
    """volume for fog boxes / smoke plumes. noise>0 -> clumpy smoke (Object coords), falloff -> soft sphere edge."""
    m, nt, N, L, out = _nt(name); g = _G(nt)
    pv = N.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = C.hexc(col)
    pv.inputs['Anisotropy'].default_value = aniso
    d = density
    tc = N.new('ShaderNodeTexCoord')
    if noise:
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = noise; nz.inputs['Detail'].default_value = 5
        L.new(tc.outputs['Object'], nz.inputs['Vector'])
        d = g.op('MULTIPLY', g.op('MAXIMUM', g.op('SUBTRACT', nz.outputs['Fac'], .42), 0.), density * 4)
    if falloff:
        ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(tc.outputs['Object'], ln.inputs[0])
        d = g.op('MULTIPLY', d, g.op('MAXIMUM', g.op('SUBTRACT', 1., ln.outputs['Value']), 0.))
    g._in(pv.inputs['Density'], d)
    if glow:
        pv.inputs['Emission Color'].default_value = C.hexc(glow)
        sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
        g._in(pv.inputs['Emission Strength'], g.op('MULTIPLY', g.op('MAXIMUM', g.op('MULTIPLY', sep.outputs[2], -.5), 0.), glow_s * 2))
    L.new(pv.outputs[0], out.inputs['Volume'])
    return m


def sky(top='#060a1e', mid='#18183a', horizon='#3a2a5a', ground='#05060c', stars=.0, strength=1., fog=0., fog_col='#5a6080'):
    """gradient night sky on the world (+ optional pin-point stars and world haze volume)."""
    w = bpy.context.scene.world; nt = w.node_tree; N, L = nt.nodes, nt.links; g = _G(nt)
    for n in list(N):
        if n.type != 'OUTPUT_WORLD': N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_WORLD')
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    col = g.ramp(g.op('ADD', g.op('MULTIPLY', sep.outputs[2], .5), .5), [(.44, ground), (.5, horizon), (.56, mid), (.85, top)])
    if stars:
        wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'
        vm = N.new('ShaderNodeVectorMath'); vm.operation = 'SNAP'; L.new(tc.outputs['Generated'], vm.inputs[0]); vm.inputs[1].default_value = (.004, .004, .004)
        L.new(vm.outputs[0], wn.inputs[0])
        st = g.op('MULTIPLY', g.op('GREATER_THAN', wn.outputs['Value'], 1 - stars * .004), g.op('GREATER_THAN', sep.outputs[2], .08))
        col = g.mix(st, col, '#dfe6ff')
    bg = N.new('ShaderNodeBackground'); L.new(col, bg.inputs[0]); bg.inputs[1].default_value = strength
    L.new(bg.outputs[0], out.inputs['Surface'])
    if fog:
        vs = N.new('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = C.hexc(fog_col); vs.inputs['Density'].default_value = fog
        L.new(vs.outputs[0], out.inputs['Volume'])


def look(rt=True, bloom=.55, threshold=.9, vol_end=120., samples=None, exposure=0.):
    """render look for the sets: EEVEE raytraced reflections, volumes, compositor bloom (glow)."""
    sc = bpy.context.scene; e = sc.eevee
    for k, v in (('use_raytracing', rt), ('use_shadows', True), ('volumetric_end', vol_end), ('volumetric_tile_size', '8'),
                 ('volumetric_samples', 48), ('use_volumetric_shadows', True), ('use_fast_gi', False)):
        try: setattr(e, k, v)
        except Exception: pass
    try:
        e.ray_tracing_method = 'SCREEN'; e.ray_tracing_options.resolution_scale = '2'; e.ray_tracing_options.trace_max_roughness = .45
    except Exception: pass
    if samples:
        e.taa_render_samples = samples
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = exposure
    if bloom:
        ng = bpy.data.node_groups.new('ak3_post', 'CompositorNodeTree')
        try: ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        except Exception: pass
        rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); o = ng.nodes.new('NodeGroupOutput')
        for k, v in (('Type', 'Bloom'), ('Quality', 'Medium'), ('Threshold', threshold), ('Strength', bloom), ('Size', .55), ('Saturation', 1.1)):
            try: gl.inputs[k].default_value = v
            except Exception: pass
        ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs[0], o.inputs[0])
        sc.compositing_node_group = ng


# ---------------------------------------------------------------- shared props
NEON = ['#ff2e88', '#2ee6ff', '#ffb02e', '#9a4dff', '#36ff9a', '#ff4a3a', '#ffe14a']


def M(name, base, shade='#1a1240', amt=.6, rim='#9ab0ff', rim_amt=0., spec=0.):
    return C.toon(name, base, shade, amt, rim, rim_amt, spec)


def E(name, col, s=4.):
    return C.emissive(name, col, s)


def glyph_strokes(R, n=None):
    """pseudo-glyph (not a real script): list of bars (u0, v0, u1, v1) in a unit cell."""
    opts = [(.1, .82, .9, .92), (.1, .45, .9, .55), (.1, .08, .9, .18), (.12, .1, .22, .9), (.45, .05, .55, .95),
            (.78, .1, .88, .9), (.1, .62, .55, .7), (.45, .3, .9, .38), (.3, .2, .4, .6), (.6, .55, .7, .9)]
    k = n or R.randint(3, 5)
    return R.sample(opts, k)


def sign(kit, R, loc, w, h, col, rz=0., depth=.12, both=True, glyphs=True, frame='#14121c', strength=6., vertical=None, ink=.012):
    """neon sign board centred at loc, face normal = local -y (rz rotates it). Pseudo glyphs in neon on both faces."""
    vertical = h > w if vertical is None else vertical
    with kit.at(loc, math.radians(rz)):
        kit.box(M('signbox', frame, '#05040a', .5), (0, 0, 0), (w / 2, depth / 2, h / 2), ink=ink)
        ne = E('neon_' + col, col, strength)
        bd = .035
        for sd in ((-1, 1) if both else (-1,)):
            yy = sd * (depth / 2 + .012)
            for (a, b) in (((-w / 2, h / 2 - bd), (w / 2, h / 2)), ((-w / 2, -h / 2), (w / 2, -h / 2 + bd)),
                           ((-w / 2, -h / 2), (-w / 2 + bd, h / 2)), ((w / 2 - bd, -h / 2), (w / 2, h / 2))):
                kit.slab(ne, a[0], b[0], yy - .01, yy + .01, a[1], b[1])
            if not glyphs: continue
            n = max(1, int((h if vertical else w) / ((w if vertical else h) * .8)))
            cs = min(w, h) * .62
            for i in range(n):
                cu = 0 if vertical else (-w / 2 + (i + .5) * w / n)
                cv = (h / 2 - (i + .5) * h / n) if vertical else 0
                for (u0, v0, u1, v1) in glyph_strokes(R):
                    kit.slab(ne, cu + (u0 - .5) * cs, cu + (u1 - .5) * cs, yy - .008, yy + .008, cv + (v0 - .5) * cs, cv + (v1 - .5) * cs)


def stand_in(loc, yaw=0., h=1.75, col='#c8ccd8', name='standin'):
    """placeholder figure for scale (1.75 m mannequin, ink outlined). yaw 0 faces -y (toward default cams)."""
    k = Kit(name); m = M('mann_' + col, col, '#3a3a5a', .6, '#ffffff', .4); s = h / 1.75
    with k.at(loc, math.radians(yaw)):
        for sd in (-1, 1):
            k.rod(m, (sd * .1 * s, 0, .05 * s), (sd * .11 * s, 0, .88 * s), .07 * s, 8, ink=.012)
            k.rod(m, (sd * .21 * s, 0, 1.42 * s), (sd * .27 * s, -.04 * s, .82 * s), .05 * s, 8, ink=.012)
        k.ball(m, (0, 0, 1.15 * s), (.2 * s, .13 * s, .34 * s), 12, 8, ink=.012)
        k.ball(m, (0, 0, 1.6 * s), (.1 * s, .11 * s, .13 * s), 12, 8, ink=.012)
    return k.flush()


def _light(loc, col, energy, radius=.2, kind='POINT', size=1., target=None, spot=None, size_y=None, shadow=False):
    o = C.point(loc, col, energy, radius, kind, size, spot); o.data.use_shadow = shadow
    if kind == 'AREA' and size_y:
        o.data.shape = 'RECTANGLE'; o.data.size_y = size_y
    if target is not None: C.aim(o, target)
    return o


def _fog_box(center, half, col='#7080a0', density=.015, aniso=.35):
    o = C.prim('cube', center, half, name='fog'); o.data.materials.append(volume_mat('fog', col, density, aniso))
    o.visible_shadow = False
    return o


def rain(kit, R, x, y, z, n=2500, length=.35, col='#9ab8e8', strength=1.4, wind=(.06, .02), splashes=600, ground=0.):
    m = E('rain', col, strength)
    for _ in range(n):
        p = (R.uniform(*x), R.uniform(*y), R.uniform(*z)); l = length * R.uniform(.6, 1.3)
        kit.box(m, p, (.004, .004, l / 2), (wind[1] * 6, -wind[0] * 6, 0))
    ms = E('splash', col, strength * .45)
    for _ in range(splashes):
        p = (R.uniform(*x), R.uniform(y[0], y[1] * .6), ground + .01); r = R.uniform(.012, .035)
        kit.cyl(ms, p, r, .012, 8, r * 1.4, cap=False)


def flicker(target, base, frames=(1, 120), seed=0, rate=.08, dead=.15, path='energy'):
    """keyframe a light (energy) or an emission node socket (default_value) with random flicker."""
    R = random.Random(seed); f = frames[0]
    while f <= frames[1]:
        r = R.random()
        v = base * (R.uniform(0, dead) if r < rate else R.uniform(.55, .7) if r < rate * 2 else R.uniform(.9, 1.))
        setattr(target, path, v); target.keyframe_insert(path, frame=f)
        f += R.choice((1, 1, 2, 3, 6, 10))


def _set(name, anchors, cams, lights, fx=None):
    return dict(name=name, anchors={k: tuple(round(c, 3) for c in v) for k, v in anchors.items()},
                cams=cams, lights=lights, fx=fx or {})


def cam(loc, target, lens=24., roll=0.):
    return dict(loc=tuple(loc), target=tuple(target), lens=lens, roll=roll)


def shoot(S, name, dof=None, fstop=2.8):
    """create / reuse the scene camera at S['cams'][name]."""
    c = S['cams'][name]; sc = bpy.context.scene
    if sc.camera is None:
        return C.camera(c['loc'], c['target'], c['lens'], c.get('roll', 0.), dof, fstop)
    C.set_cam(sc.camera, c['loc'], c['target'], c['lens'], c.get('roll', 0.), dof); return sc.camera


def pole(kit, R, base, h=9., rz=0., trans=True):
    """wooden/concrete utility pole with two cross-arms, insulators, transformer. Returns wire attach points."""
    mp = M('pole', '#3a3640', '#120e1c', .6); mi = M('insul', '#c8c0b0', '#4a4058', .5); pts = []
    x, y, z = base
    kit.cyl(mp, (x, y, z), .15, h, 10, .11, ink=.015)
    with kit.at((x, y, z), math.radians(rz)):
        for hz, w in ((h - .9, 1.0), (h - .3, .8)):
            kit.box(mp, (0, 0, hz), (w, .07, .07), ink=.012)
            for u in (-w + .1, -w / 3, w / 3, w - .1):
                kit.cyl(mi, (u, 0, hz + .07), .04, .12, 6, .03)
                pts.append(kit.T @ Vector((u, 0, hz + .2)))
        if trans:
            kit.cyl(M('trans', '#5a5e6a', '#1a1a2a', .55), (0, -.32, h - 2.4), .22, .7, 10, ink=.012)
            kit.box(mp, (0, -.16, h - 2.1), (.04, .14, .04))
        for k in range(R.randint(2, 4)):  # step bolts / boxes
            kit.box(mp, (0, -.12, 2.4 + k * .45), (.12, .03, .015))
    return pts


def lamp(kit, base, rz=0., h=5.2, arm=1.4, col='#ffe6c0', energy=500., lights=None):
    mp = M('lamppole', '#2a2c38', '#0e0e1a', .6)
    with kit.at(base, math.radians(rz)):
        kit.cyl(mp, (0, 0, 0), .07, h, 8, .05, ink=.01)
        kit.rod(mp, (0, 0, h - .1), (arm * .6, 0, h + .25), .04)
        kit.rod(mp, (arm * .6, 0, h + .25), (arm, 0, h + .2), .04)
        kit.box(mp, (arm, 0, h + .14), (.32, .14, .07), ink=.01)
        kit.box(E('lamphead', col, 12.), (arm, 0, h + .065), (.26, .1, .012))
        p = kit.T @ Vector((arm, 0, h - .25))
    L = _light(tuple(p), col, energy, .25)
    if lights is not None: lights.append(L)
    return L


def vending(kit, R, loc, rz=0., col=None):
    col = col or R.choice(['#e8eef8', '#d03040', '#3060d0', '#f0f0f0'])
    with kit.at(loc, math.radians(rz)):
        kit.box(M('vend_' + col, col, '#2a2a4a', .5, '#ffffff', .2), (0, 0, .92), (.48, .38, .92), ink=.012)
        kit.box(E('vendglow', '#e8f6ff', 3.5), (0, -.385, 1.32), (.4, .01, .42))
        for i in range(4):
            for j in range(3):
                kit.box(E('can' + str((i + j) % 3), NEON[(i * 3 + j + R.randint(0, 6)) % 7], 2.), (-.3 + i * .2, -.4, 1.05 + j * .25), (.05, .012, .07))
        kit.box(M('vslot', '#101018', '#000000', .2), (0, -.385, .45), (.32, .012, .12))
        kit.box(E('vbtn', '#7affb0', 3.), (.36, -.39, .78), (.04, .01, .1))
    p = kit.T @ Matrix.LocRotScale(Vector(loc), Euler((0, 0, math.radians(rz))), Vector((1, 1, 1))) @ Vector((0, -.9, 1.2))
    return _light(tuple(p), '#cfe8ff', 40, .3)


def ac_unit(kit, loc, rz=0., s=1.):
    with kit.at(loc, math.radians(rz)):
        kit.box(M('ac', '#b8b8c0', '#3a3a58', .55), (0, 0, 0), (.42 * s, .2 * s, .3 * s), ink=.008)
        kit.cyl(M('acfan', '#30303a', '#0a0a10', .5), (-.1 * s, -.2 * s, 0), .2 * s, .015, 12, rot=(math.pi / 2, 0, 0), smooth=False)


def car(kit, R, loc, rz=0., col='#2a3a60', roll=0., burnt=False, lights_on=False):
    body = M('car_' + col, '#1a1210' if burnt else col, '#0c0a14', .65, '#ffffff', 0 if burnt else .25, 0 if burnt else .5)
    glass = M('carglass', '#0a0c14' if burnt else '#1a2a44', '#05060a', .5, '#8ab0ff', .3)
    tyre = M('tyre', '#0c0c10', '#000000', .3)
    with kit.at(loc, rot=(0, math.radians(roll), math.radians(rz))):
        kit.box(body, (0, 0, .62), (.88, 2.15, .36), ink=.015)
        kit.box(glass, (0, -.15, 1.18), (.78, 1.05, .22), ink=.015)
        kit.box(body, (0, -.15, 1.42), (.72, .9, .04), ink=.01)
        for sx in (-.86, .86):
            for sy in (-1.35, 1.35):
                kit.cyl(tyre, (sx * 1.03, sy, .34), .33, .24 * (1 if sx > 0 else -1), 12, rot=(0, math.pi / 2, 0), ink=.01)
        hc = '#2a1a10' if burnt else ('#fff4d8' if lights_on else '#c8c0b0')
        for sx in (-.6, .6):
            kit.box(E('headl', hc, 8. if lights_on else .6), (sx, -2.16, .72), (.18, .02, .07))
            kit.box(E('taill', '#ff2a3a', 5. if lights_on else .8), (sx, 2.16, .78), (.16, .02, .06))


def cone(kit, loc):
    kit.cyl(M('cone', '#ff6a1a', '#5a1020', .55), loc, .16, .7, 10, .03, ink=.008)
    kit.box(M('conebase', '#1a1a20', '#000000', .3), (loc[0], loc[1], loc[2] + .02), (.2, .2, .02))
    kit.cyl(M('conestripe', '#f4f4f4', '#6a6a8a', .5), (loc[0], loc[1], loc[2] + .35), .1, .1, 10, .085)


def bike(kit, loc, rz=0.):
    mf = M('bikef', '#c03040', '#300818', .55); mt = M('tyre', '#0c0c10', '#000000', .3)
    with kit.at(loc, math.radians(rz)):
        for y in (-.52, .52):
            kit.mesh(mt, *_torus(.3, .025, 16, 4), loc=(0, y, .32), rot=(0, math.pi / 2, 0))
        for a, b in (((0, -.52, .32), (0, 0, .35)), ((0, 0, .35), (0, .52, .32)), ((0, 0, .35), (0, -.05, .85)),
                     ((0, -.05, .85), (0, .45, .82)), ((0, .45, .82), (0, .52, .32)), ((0, .45, .82), (0, .48, 1.0))):
            kit.rod(mf, a, b, .02)
        kit.box(mf, (0, -.07, .88), (.06, .12, .025)); kit.box(mf, (0, .48, 1.0), (.25, .02, .02))


def _torus(R0, r, n=16, m=6):
    v = [((R0 + r * math.cos(2 * math.pi * j / m)) * math.cos(2 * math.pi * i / n),
          (R0 + r * math.cos(2 * math.pi * j / m)) * math.sin(2 * math.pi * i / n), r * math.sin(2 * math.pi * j / m))
         for i in range(n) for j in range(m)]
    f = [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)]
    return v, f


def water_tank(kit, loc, r=1.1, h=2.2, legs=2., col='#8a8c98'):
    mt = M('tank_' + col, col, '#22223a', .6, '#9ab0ff', .25); ms = M('steel', '#3a3c48', '#0e0e18', .6)
    x, y, z = loc
    for a in range(4):
        ang = math.pi / 4 + a * math.pi / 2; px, py = x + math.cos(ang) * r * .8, y + math.sin(ang) * r * .8
        kit.cyl(ms, (px, py, z), .06, legs, 6, ink=.008)
        ang2 = ang + math.pi / 2; qx, qy = x + math.cos(ang2) * r * .8, y + math.sin(ang2) * r * .8
        kit.rod(ms, (px, py, z + .1), (qx, qy, z + legs - .1), .025)
    kit.cyl(ms, (x, y, z + legs - .08), r * 1.05, .08, 16, ink=.008)
    kit.cyl(mt, (x, y, z + legs), r, h, 20, ink=.015)
    kit.cyl(mt, (x, y, z + legs + h), r, r * .45, 20, .08, ink=.015)
    for k in range(3):
        kit.cyl(ms, (x, y, z + legs + .3 + k * .75), r * 1.015, .05, 20, cap=False)
    # ladder
    lx, ly = x + r * 1.02, y
    for sy in (-.18, .18): kit.rod(ms, (lx + .06, ly + sy, z), (lx + .06, ly + sy, z + legs + h), .018)
    for k in range(int((legs + h) / .3)): kit.rod(ms, (lx + .06, ly - .18, z + .3 + k * .3), (lx + .06, ly + .18, z + .3 + k * .3), .012)
    return (x, y, z + legs + h + r * .45)


def antenna(kit, R, base, h=8., red=None):
    ms = M('steel', '#3a3c48', '#0e0e18', .6)
    x, y, z = base
    kit.cyl(ms, (x, y, z), .07, h, 8, .035, ink=.008)
    for k in range(R.randint(3, 6)):
        hz = z + h * R.uniform(.35, .95); w = R.uniform(.4, 1.4); a = R.uniform(0, math.pi)
        kit.rod(ms, (x - math.cos(a) * w, y - math.sin(a) * w, hz), (x + math.cos(a) * w, y + math.sin(a) * w, hz), .018)
        for e in range(5):  # yagi elements
            t = -w + (e + .5) * 2 * w / 5
            kit.rod(ms, (x + math.cos(a) * t - math.sin(a) * .25, y + math.sin(a) * t + math.cos(a) * .25, hz),
                    (x + math.cos(a) * t + math.sin(a) * .25, y + math.sin(a) * t - math.cos(a) * .25, hz), .01)
    kit.ball(E('aviation', '#ff2020', 20.), (x, y, z + h + .05), .07)
    if red is not None: red.append(_light((x, y, z + h + .2), '#ff2a20', 30, .1))
    return (x, y, z + h)


def dish(kit, loc, rz=0., r=.6):
    md = M('dish', '#d8d8e0', '#4a4a6a', .55, '#ffffff', .3); ms = M('steel', '#3a3c48', '#0e0e18', .6)
    with kit.at(loc, math.radians(rz)):
        kit.cyl(ms, (0, 0, 0), .04, .9, 6)
        kit.cyl(md, (0, -.05, 1.0), r, .25, 16, r * .15, rot=(math.radians(70), 0, 0), ink=.01)


def debris(kit, R, center, spread, n, mats, size=(.1, .6), z0=0., heap=0.):
    for _ in range(n):
        dx, dy = R.gauss(0, spread[0]), R.gauss(0, spread[1])
        d = math.hypot(dx / max(spread[0], 1e-3), dy / max(spread[1], 1e-3))
        s = R.uniform(*size)
        z = z0 + max(0, heap * (1 - d * .5)) * R.uniform(.3, 1.)
        kit.box(R.choice(mats), (center[0] + dx, center[1] + dy, z + s * .3),
                (s * R.uniform(.6, 1.4), s * R.uniform(.6, 1.4), s * R.uniform(.3, .8)),
                (R.uniform(-.6, .6), R.uniform(-.6, .6), R.uniform(0, math.pi)), ink=.008 if s > .25 else 0.)


def flame(kit, R, loc, h=1.2, r=.35, tongues=3, cols=('#ff3a14', '#ff8a1e', '#ffe27a'), strengths=(4., 6.5, 10.)):
    """stylised anime flame: nested lathed tongues, red outer -> yellow core."""
    for i, (c, st, sc) in enumerate(zip(cols, strengths, (1., .7, .42))):
        m = E('flame' + c, c, st)
        for t in range(tongues if i == 0 else max(1, tongues - 1)):
            ox = R.uniform(-r, r) * .6 if t else 0; oy = R.uniform(-r, r) * .6 if t else 0
            hh = h * sc * (R.uniform(.55, .85) if t else 1.); rr = r * sc * (R.uniform(.5, .8) if t else 1.)
            v, f = _flame_mesh(R, hh, rr, sway=R.uniform(-.25, .25) * hh)
            kit.mesh(m, v, f, (loc[0] + ox, loc[1] + oy - i * .01, loc[2]), smooth=True)


def _flame_mesh(R, h, r, sway=0., n=10, rings=8):
    v = []; ph = R.uniform(0, 6.28)
    for j in range(rings):
        t = j / rings; rad = r * math.sin(math.pi * min(1., t * 1.7 + .12)) ** .7 * (1 - t) ** .9
        for i in range(n):
            a = 2 * math.pi * i / n; wob = 1 + .25 * math.sin(a * 3 + ph + t * 5)
            v.append((math.cos(a) * rad * wob + sway * t * t, math.sin(a) * rad * wob, t * h))
    v.append((sway, 0, h)); top = len(v) - 1
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rings - 1) for i in range(n)]
    f += [((rings - 1) * n + i, (rings - 1) * n + (i + 1) % n, top) for i in range(n)]
    f += [tuple(range(n - 1, -1, -1))]
    return v, f


def skyline(kit, R, mats, area, count, h=(10, 60), base=0., size=(8, 22), avoid=None, ink=.06, lights=None, spires=.08):
    """field of window-lit buildings. area=(x0, x1, y0, y1). avoid=(x0, x1, y0, y1) kept empty."""
    for _ in range(count):
        x, y = R.uniform(area[0], area[1]), R.uniform(area[2], area[3])
        w, d = R.uniform(*size), R.uniform(*size)
        if avoid and avoid[0] < x + w / 2 and x - w / 2 < avoid[1] and avoid[2] < y + d / 2 and y - d / 2 < avoid[3]: continue
        hh = R.uniform(*h) * (1.6 if R.random() < .1 else 1.)
        m = R.choice(mats); sd = R.random()
        kit.slab(m, x - w / 2, x + w / 2, y - d / 2, y + d / 2, base, base + hh, seed=sd, ink=ink)
        if R.random() < .35:  # setback top
            kit.slab(m, x - w * .3, x + w * .3, y - d * .3, y + d * .3, base + hh, base + hh + R.uniform(3, 8), seed=sd, ink=ink)
        if R.random() < spires:
            kit.cyl(M('spire', '#2a2a3a', '#0a0a14', .6), (x, y, base + hh), .4, R.uniform(6, 14), 6, .05)
            kit.ball(E('aviation', '#ff2020', 20.), (x, y, base + hh + .3), .5)


def block_row(kit, R, sd, X, y0, y1, fac, h=(8, 26), depth=(7, 11), signs=1., shops=True, ac=.5, balcony=.3,
              neon_lights=None, sign_cols=NEON, burnt=False, ink=.025):
    """row of buildings along the street on side sd (+1 right / -1 left), facade plane at |x| = X facing the road.
    Local frame inside: u along street, v into the building, z up (facade at v=0, front = -v)."""
    y = y0; out = []
    shop_cols = ['#ffd8a0', '#bfe6ff', '#ffb0d8', '#fff2d0', '#a0ffd8']
    with kit.at((sd * X, 0, 0), -sd * math.pi / 2):
        while y < y1:
            w = R.uniform(4, 8); H = R.uniform(*h); D = R.uniform(*depth); gap = .7 if R.random() < .2 else .05
            u0, u1 = sorted((-sd * y, -sd * (y + w - gap)))
            um = (u0 + u1) / 2; sdv = R.random()
            if burnt and R.random() < .3:  # collapsed lot: broken stump + slabs
                H = R.uniform(2.5, 6)
            kit.slab(fac, u0, u1, 0, D, 0, H, seed=sdv, ink=ink)
            if burnt:  # jagged broken crown
                for k in range(R.randint(2, 5)):
                    a = R.uniform(u0, u1 - 1); b = min(u1, a + R.uniform(.8, 2.5))
                    kit.slab(fac, a, b, R.uniform(0, 2), D - R.uniform(0, 2), H, H + R.uniform(.5, 4), seed=sdv, ink=ink)
                for k in range(R.randint(0, 3)):  # sagging floor slabs with rebar
                    zz = R.uniform(3, H); a = R.uniform(u0, u1 - 1.5)
                    kit.box(M('concrete', '#4a4240', '#140c10', .65), (a + .9, -.6, zz), (1.0, .7, .1), (R.uniform(-.4, .4), 0, 0), ink=.012)
                    for q in range(4):
                        kit.rod(M('rebar', '#2a1a14', '#000000', .5), (a + .3 * q + .3, -1.2, zz), (a + .3 * q + .5, -1.9, zz - R.uniform(.2, .9)), .015, 4)
            else:
                kit.slab(M('cornice', '#1a1626', '#08060e', .5), u0 - .05, u1 + .05, -.25, .2, H - .25, H + .1, ink=.012)
            if shops and not burnt:
                sc = R.choice(shop_cols)
                if R.random() < .75:
                    kit.slab(E('shop_' + sc, sc, R.uniform(1.6, 3.)), u0 + .35, u1 - .35, -.05, .02, .25, 2.5)
                    for k in range(int((u1 - u0) / 1.3) + 1):
                        uu = u0 + .35 + k * (u1 - u0 - .7) / max(1, int((u1 - u0) / 1.3))
                        kit.slab(M('mull', '#14121a', '#000000', .4), uu - .04, uu + .04, -.08, .03, .25, 2.5)
                    kit.slab(M('mull', '#14121a', '#000000', .4), u0 + .3, u1 - .3, -.08, .03, 1.9, 1.96)
                else:  # rolling shutter
                    kit.slab(M('shutter', '#6a6a78', '#1e1e30', .6), u0 + .3, u1 - .3, -.06, .02, .05, 2.6, ink=.008)
                    for k in range(18): kit.slab(M('shutl', '#3a3a48', '#101018', .5), u0 + .3, u1 - .3, -.075, -.06, .15 + k * .14, .17 + k * .14)
                if R.random() < .55:  # awning
                    ac_ = R.choice(['#b02838', '#285a9a', '#2a7a50', '#c8a030', '#3a3040'])
                    kit.box(M('awn_' + ac_, ac_, '#200818', .6), (um, -.6, 2.85), ((u1 - u0) / 2 - .3, .65, .05), (math.radians(-18), 0, 0), ink=.012)
                if R.random() < .8 * signs:
                    col = R.choice(sign_cols)
                    sign(kit, R, (um, -.12, 3.25), min(u1 - u0 - .8, R.uniform(2.5, 5)), .7, col, 0, .14, both=False)
            # projecting vertical neon signs
            for k in range(int(R.uniform(0, 2.4) * signs) if not burnt else 0):
                col = R.choice(sign_cols); sh = R.uniform(2.2, min(6, H - 4)); sw = R.uniform(.55, .85)
                if sh < 1.5: continue
                uu = R.uniform(u0 + .5, u1 - .5); zz = R.uniform(3.8 + sh / 2, min(H - .5, 12) - sh / 2 + 3.8)
                sign(kit, R, (uu, -sw / 2 - .25, zz), sw, sh, col, 90, .16)
                kit.slab(M('mull', '#14121a', '#000000', .4), uu - .03, uu + .03, -.3, 0, zz + sh / 2 - .1, zz + sh / 2)
                if neon_lights is not None:
                    neon_lights.append(_light(tuple(kit.T @ Vector((uu, -1.6, zz))), col, R.uniform(60, 140), .6))
            # facade clutter
            for k in range(int((H - 4) / 3.1)):
                zz = 4.4 + k * 3.1
                if R.random() < ac:
                    ac_unit(kit, (R.uniform(u0 + .6, u1 - .6), -.22, zz - 1.0))
                if R.random() < balcony and not burnt:
                    kit.slab(M('balc', '#3a3448', '#100c1a', .6), u0 + .5, u1 - .5, -1.0, 0, zz - 1.55, zz - 1.42, ink=.012)
                    mr = M('rail', '#1a1a24', '#000000', .5)
                    kit.slab(mr, u0 + .5, u1 - .5, -1.02, -.96, zz - .45, zz - .4)
                    for q in range(int((u1 - u0 - 1) / .25)):
                        kit.slab(mr, u0 + .55 + q * .25, u0 + .57 + q * .25, -1.0, -.98, zz - 1.42, zz - .45)
            if R.random() < .6:
                pu = R.uniform(u0 + .2, u1 - .2); kit.cyl(M('pipe', '#4a4a58', '#141420', .55), (pu, -.12, 0), .06, H, 8)
            out.append(dict(u=(u0, u1), H=H, D=D))
            y += w
    return out


def street_floor(kit, length, width, puddle=.48, crosswalk=(0.,), burnt=False, side=2.6):
    """road (wet asphalt), sidewalks with curbs, lane markings, crosswalk stripes, manholes."""
    hw = width / 2
    wet = wet_mat('road', '#0b0b12' if not burnt else '#120806', puddle, tint='#181a28' if not burnt else '#20120c')
    kit.quad(wet, [(-hw, -12, 0), (hw, -12, 0), (hw, length, 0), (-hw, length, 0)])
    for sd in (-1, 1):
        kit.slab(wet_mat('walk', '#1c1c26', puddle + .08, .5, (.06, .3), '#262634'), sd * hw, sd * (hw + side), -12, length, 0, .16)
        kit.slab(M('curb', '#5a5a66', '#1a1a2a', .6), sd * hw, sd * (hw + .18), -12, length, 0, .17)
        for y in range(-12, int(length), 2):
            kit.slab(M('tile', '#14141c', '#000000', .5), sd * (hw + .2), sd * (hw + side), y, y + .02, .16, .162)
    paint = M('paint', '#5c5c66' if not burnt else '#3a322c', '#1a1a2c', .5)
    for y in range(-12, int(length), 5):
        if any(abs(y - c) < 4 for c in crosswalk): continue
        kit.slab(paint, -.08, .08, y, y + 2.4, 0, .006)
    for sd in (-1, 1): kit.slab(paint, sd * (hw - .35), sd * (hw - .25), -12, length, 0, .006)
    for c in crosswalk:
        for k in range(int(width / 1.0)):
            x = -hw + .5 + k * 1.0; kit.slab(paint, x, x + .5, c - 1.6, c + 1.6, 0, .006)
    mh = M('manhole', '#2a2a30', '#08080c', .5, spec=.4)
    for y in (6, 21, 37):
        if y < length: kit.cyl(mh, (1.4, y, 0), .38, .012, 16)


def neon_street(seed=0, length=70, width=8., rain_n=2500, fog=.012, bridge=True, puddle=.48, signs=1., wires_on=True,
                hmin=8, hmax=26, sun_energy=.35):
    """1) rainy neon night street: wet mirror asphalt, storefronts, vertical signs, vending machines, poles + wires,
    lamps, elevated rail bridge, distant towers, rain, fog."""
    R = random.Random(seed); kit = Kit('street'); hw = width / 2; X = hw + 2.6
    sky('#04061a', '#121638', '#40285a', '#05060c', stars=.3)
    fac = facade_mat('fac_street', ('#2a2440', '#262c40', '#33283a'), ('#ffcf8a', '#8adfff', '#ff9ad0', '#fff4e0'), .32, 2.8, min_z=3.)
    street_floor(kit, length, width, puddle, (-1.,))
    lights = dict(practical=[], fill=[])
    for sd in (-1, 1):
        block_row(kit, R, sd, X, -10, length, fac, (hmin, hmax), signs=signs, neon_lights=lights['fill'])
    # far end: tall towers + big screen
    farf = facade_mat('fac_far', ('#1a1a30', '#22203a'), ('#9adfff', '#ffd08a', '#ff8ac0'), .5, 3.5)
    skyline(kit, R, [farf], (-60, 60, length + 8, length + 140), 60, (25, 90), 0, (8, 20), ink=.08, spires=.25)
    sc_col = R.choice(['#3ad0ff', '#ff3a9a', '#ffb43a'])
    kit.slab(E('bigscreen', sc_col, 5.), -6, 6, length + 6, length + 6.4, 12, 22)
    kit.slab(M('frame', '#14121c', '#000000', .4), -6.4, 6.4, length + 6.4, length + 7, 11.6, 22.4, ink=.03)
    for k in range(6):
        kit.slab(E('screenbar', '#ffffff', 3.), -5.2, -5.2 + R.uniform(3, 10), length + 5.95, length + 6., 13 + k * 1.4, 13.5 + k * 1.4)
    rim = _light((0, length + 4, 14), sc_col, 25000, kind='AREA', size=12, size_y=8, target=(0, 0, 1.5), shadow=True)
    # elevated railway bridge across the street
    yb = min(34., length * .5)
    if bridge:
        mc = M('bridge', '#3a3646', '#100c1a', .62, '#8aa0ff', .2)
        kit.slab(mc, -40, 40, yb - 2.6, yb + 2.6, 7.0, 8.0, ink=.03)
        kit.slab(mc, -40, 40, yb - 2.7, yb - 2.5, 8.0, 9.1, ink=.015); kit.slab(mc, -40, 40, yb + 2.5, yb + 2.7, 8.0, 9.1, ink=.015)
        for x in range(-40, 41, 2): kit.slab(M('rail', '#1a1a24', '#000000', .5), x - .03, x + .03, yb - 2.75, yb - 2.65, 8, 9.1)
        for sd in (-1, 1):
            kit.slab(mc, sd * (hw + .4), sd * (hw + 1.6), yb - .8, yb + .8, 0, 7, ink=.025)
        for x in (-3, 0, 3):
            kit.slab(E('underlight', '#f0f4ff', 6.), x - .6, x + .6, yb - .1, yb + .1, 6.96, 6.98)
            lights['practical'].append(_light((x, yb, 6.6), '#e0e8ff', 250, .3))
        for k in range(5):  # catenary posts
            x = -16 + k * 8; kit.rod(M('steel', '#3a3c48', '#0e0e18', .6), (x, yb + 2.4, 8), (x, yb + 2.4, 11), .05)
            kit.rod(M('steel', '#3a3c48', '#0e0e18', .6), (x, yb + 2.4, 10.8), (x, yb - 1, 10.8), .03)
    # poles, wires, lamps, props
    paths = []; prev = {}
    for i, y in enumerate(range(-2, int(length) - 4, 14)):
        for sd in (-1, 1):
            pts = pole(kit, R, (sd * (hw + .45), y + (3 if sd > 0 else 0), .16), R.uniform(8.5, 10), 90)
            if sd in prev:
                for a, b in zip(prev[sd], pts): paths.append(catenary(a, b, R.uniform(.35, .7)))
            prev[sd] = pts
            for a in pts[:2]:  # drops to facades
                paths.append(catenary(a, (sd * X, a.y + R.uniform(-3, 3), a.z - R.uniform(1, 3)), .3, 8))
            lamp(kit, (sd * (hw + .3), y + 7, .16), 0 if sd < 0 else 180, lights=lights['practical'])
        if i % 2 == 0:
            paths.append(catenary(prev[-1][1], prev[1][2], R.uniform(.8, 1.4), 18))
            paths.append(catenary(prev[-1][4], prev[1][5], R.uniform(.9, 1.6), 18))
    if wires_on: wires(paths, .013)
    for y in (4.5, 18.5):
        lights['practical'].append(vending(kit, R, (-(X - .45), y, .16), -90))
        lights['practical'].append(vending(kit, R, (-(X - .45), y + 1.05, .16), -90))
    vending(kit, R, (X - .45, 12.5, .16), 90)
    for k in range(8): cone(kit, (hw - .6 - (k % 2) * .5, 26 + k * .7, 0))
    for y in range(-8, int(length), 3):  # guard rails / bollards along curb
        kit.cyl(M('bollard', '#c8c8d0', '#3a3a58', .55), (hw + .45, y, .16), .06, .9, 8, ink=.006)
    for k in range(4): bike(kit, (X - .6, 1 + k * .65, .16), 90 + R.uniform(-8, 8))
    for k in range(10):
        kit.ball(M('trashbag', '#14141c', '#000000', .5, '#6a7aa0', .4, .4), (-(X - .4) + R.uniform(-.3, .3), 9 + R.uniform(-1, 1), .4), (.32, .28, .26), 8, 5)
    car(kit, R, (hw - 1.4, 15, 0), 0, '#1e2a48', lights_on=True)
    car(kit, R, (-hw + 1.4, 30, 0), 180, '#5a1a24')
    kit.flush('street')
    if rain_n: rk = Kit('rain'); rain(rk, R, (-hw - 2, hw + 2), (-4, 30), (0, 14), rain_n); rk.flush()
    if fog: _fog_box((0, length / 2 - 4, 8), (X + 2, length / 2 + 6, 8.2), '#8090c0', fog)
    moon = C.sun((.35, .4, -.75), '#6a80c8', sun_energy)
    key = _light((-2.5, -1.5, 6), '#fff0e0', 900, kind='SPOT', spot=40, target=(0, 4, 1), shadow=True); key.data.shadow_soft_size = .3
    lights.update(key=key, rim=rim, moon=moon)
    anchors = dict(hero=(-.6, 3.5, 0), foe=(1.0, 10, 0), crowd=(2.5, 16, 0), sidewalk_l=(-(hw + 1.2), 6, .16),
                   sidewalk_r=(hw + 1.2, 8, .16), vending=(-(X - 1.4), 4.5, .16), bridge_top=(0, yb, 8), crosswalk=(0, -1, 0))
    cams = dict(low=cam((-1.6, -3.2, .45), (.4, 10, 3.4), 18),
                high=cam((3.6, -2.5, 8.8), (-.4, 9, .6), 22),
                ots=cam((-1.25, 1.7, 1.62), (1.0, 10, 1.55), 35),
                puddle=cam((.2, -1.2, .12), (0, 9, 2.6), 16))
    return _set('neon_street', anchors, cams, lights, dict(rain=rain_n, fog=fog, length=length, bridge_y=yb))


def eyes(kit, R, loc, col='#ff2a3a', size=.035, gap=.1, rz=0., body=.35, strength=40., lights=None):
    """pair of glowing almond eyes facing -y (rz turns them) with a black silhouette mass behind."""
    me = E('eye_' + col, col, strength); mb = E('voidbody', '#020205', 1.)
    with kit.at(loc, math.radians(rz)):
        for sd in (-1, 1):
            kit.ball(me, (sd * gap / 2, 0, 0), (size, size * .35, size * .42), 10, 6, rot=(0, sd * .35, 0))
        if body:
            kit.ball(mb, (0, body * .9, -body * .35), (body * 1.1, body * .8, body * 1.3), 10, 6)
    if lights is not None:
        lights.append(_light(tuple(Vector(loc) + Vector((0, -.1, 0))), col, 3, .05))
    return loc


def alley(seed=0, length=24., width=2.8, fog=.035, eyes_n=7, eye_cols=('#ff2a3a', '#ffcc2a', '#ff2a3a', '#c02aff'),
          rain_n=0, flicker_frames=(1, 120)):
    """2) narrow back alley: wet concrete, pipes, AC stacks, back doors with bulbs, fire escape, cables overhead,
    dumpster and junk, chain-link fence backlit by a sodium street; glowing eyes watching from the dark."""
    R = random.Random(seed); kit = Kit('alley'); hw = width / 2
    sky('#020308', '#06081a', '#140e24', '#020204', stars=.15, strength=.6)
    fac = facade_mat('fac_alley', ('#2a2228', '#24242e', '#2e2620'), ('#ffc070', '#a0d0ff', '#ff7aa0'), .12, 2.4,
                     cell=(1.8, 3.0), win=(.45, .5), dark='#08080e', shade='#0a0610', min_z=3.5)
    wet = wet_mat('alleyfloor', '#0e0e12', .5, .6, (.03, .35), '#1a1a22')
    kit.quad(wet, [(-hw, -6, 0), (hw, -6, 0), (hw, length + 8, 0), (-hw, length + 8, 0)])
    kit.slab(M('gutter', '#060608', '#000000', .3), -.15, .15, -6, length, -.01, .003)
    for y in range(-6, int(length), 1): kit.slab(M('grate', '#2a2a30', '#000000', .4), -.16, .16, y, y + .05, 0, .01)
    lights = dict(practical=[], fill=[], eyes=[]); paths = []
    mp = M('pipe', '#4a4a58', '#141420', .55); mr = M('rust', '#5a3a2a', '#1a0a10', .6)
    for sd in (-1, 1):
        y = -6.
        while y < length:
            w = R.uniform(3, 6.5); H = R.uniform(11, 22); off = R.uniform(0, .35); X = hw + off
            kit.slab(fac, sd * X, sd * (X + 8), y, y + w, 0, H, seed=R.random(), ink=.02)
            kit.slab(M('wallbase', '#1a1618', '#060406', .5), sd * (X - .02), sd * (X + .2), y, y + w, 0, .5)
            if R.random() < .5 and y > -2:  # back door + bulb
                dy = y + R.uniform(.6, w - 1.6)
                kit.slab(M('door', R.choice(['#3a4a3a', '#4a3030', '#3a3a4a']), '#0a0610', .6), sd * (X - .03), sd * (X + .05), dy, dy + 1.0, 0, 2.1, ink=.01)
                kit.slab(M('doorframe', '#1a1a22', '#000000', .4), sd * (X - .07), sd * X, dy - .08, dy + 1.08, 2.1, 2.2)
                kit.slab(M('step', '#3a3a40', '#101014', .5), sd * (X - .45), sd * X, dy - .15, dy + 1.15, 0, .16, ink=.008)
                if R.random() < .6:
                    bp = (sd * (X - .25), dy + .5, 2.45)
                    kit.ball(E('bulb', '#ffe0a0', 25.), bp, .06); kit.rod(mp, (sd * X, dy + .5, 2.5), bp, .015)
                    L = _light((sd * (X - .4), dy + .5, 2.3), '#ffc880', R.uniform(40, 80), .08, shadow=len(lights['practical']) < 2)
                    lights['practical'].append(L)
                    if R.random() < .5: flicker(L.data, L.data.energy, flicker_frames, R.randint(0, 999), .12)
            for k in range(R.randint(1, 3)):  # vertical pipes / drain
                py = R.uniform(y + .2, y + w - .2); kit.cyl(R.choice([mp, mr]), (sd * (X - .1), py, 0), R.uniform(.04, .09), H, 8)
            hz = R.uniform(2.8, 5)
            kit.rod(mp, (sd * (X - .15), y, hz), (sd * (X - .15), y + w, hz), .05, 8)
            for k in range(R.randint(0, 3)):  # AC stack
                ac_unit(kit, (sd * (X - .24), R.uniform(y + .6, y + w - .6), R.uniform(2.6, 9)), 90 if sd < 0 else -90, .9)
            for k in range(R.randint(0, 2)):  # meter boxes / vents
                kit.box(M('meter', '#7a7a80', '#202030', .55), (sd * (X - .08), R.uniform(y + .3, y + w - .3), R.uniform(1.2, 1.9)), (.08, .18, .22), ink=.006)
            if R.random() < .35:
                col = R.choice(NEON)
                sign(kit, R, (sd * (X - .45), y + w / 2, R.uniform(4, 7)), .45, R.uniform(1.4, 2.4), col, 90, .12, strength=3.5)
                lights['fill'].append(_light((sd * (X - .9), y + w / 2, 5), col, 40, .4))
            for k in range(R.randint(1, 3)):  # cables across
                a = (sd * X, y + R.uniform(0, w), R.uniform(4, 13)); b = (-sd * hw, a[1] + R.uniform(-2, 2), a[2] + R.uniform(-1.5, 1.5))
                paths.append(catenary(a, b, R.uniform(.2, .6), 10))
            y += w
    # fire escape (right wall)
    fe0, fe1 = 6., 11.5; ms = M('steel', '#3a3c48', '#0e0e18', .6); X = hw
    for z in (3.4, 6.4, 9.4):
        kit.slab(M('grating', '#24242c', '#000000', .4), X - .95, X, fe0, fe1, z - .05, z, ink=.008)
        for q in range(int((fe1 - fe0) / .25) + 1):
            kit.slab(ms, X - .96, X - .93, fe0 + q * .25, fe0 + q * .25 + .02, z, z + .95)
        kit.slab(ms, X - .97, X - .92, fe0, fe1, z + .92, z + .97)
    for z0, z1, a, b in ((0.9, 3.4, fe0 + 3.2, fe1 - .3), (3.4, 6.4, fe0 + .3, fe0 + 3.2), (6.4, 9.4, fe0 + 3.2, fe1 - .3)):
        for xx in (X - .9, X - .4):
            kit.rod(ms, (xx, b if z0 > 1 else a, z0), (xx, a if z0 > 1 else b, z1), .025)
        for q in range(9):
            t = q / 8; yy = (b if z0 > 1 else a) + ((a if z0 > 1 else b) - (b if z0 > 1 else a)) * t
            kit.slab(ms, X - .9, X - .4, yy - .1, yy + .1, z0 + (z1 - z0) * t - .02, z0 + (z1 - z0) * t)
    # junk
    dy = 8.5
    kit.slab(M('dumpster', '#2a4a3a', '#081410', .6, '#9affc0', .15), -hw + .05, -hw + .95, dy, dy + 1.8, .15, 1.25, ink=.012)
    kit.box(M('dumpster', '#2a4a3a', '#081410', .6, '#9affc0', .15), (-hw + .55, dy + .9, 1.35), (.5, .95, .04), (0, .25, 0), ink=.01)
    for k in range(3): kit.cyl(M('wheel', '#101014', '#000000', .3), (-hw + .5, dy + .2 + k * .7, 0), .08, .14, 8)
    for k in range(9):
        kit.ball(M('trashbag', '#14141c', '#000000', .5, '#6a7aa0', .4, .4), (R.uniform(-hw + .2, -hw + 1.1), R.uniform(dy - 1.4, dy + 2.5), .25), (.3, .26, .24), 8, 5)
    for p in ((hw - .35, 2.5), (hw - .3, 3.1), (-hw + .3, 15.2), (hw - .4, 17.5)):
        kit.cyl(M('can', '#5a5a64', '#1a1a2a', .55, spec=.4), (p[0], p[1], 0), .26, .8, 12, ink=.008)
        kit.cyl(M('canlid', '#3a3a44', '#101018', .5), (p[0], p[1], .8), .28, .05, 12)
    for k in range(10):  # crates & cardboard
        x = R.choice((-hw + .4, hw - .45)); yy = R.uniform(12, length - 3); s = R.uniform(.25, .45)
        kit.box(M(R.choice(['crate', 'card']), R.choice(['#6a4a2a', '#8a6a40']), '#1a0a08', .6), (x, yy, s), (s, s * 1.1, s), (0, 0, R.uniform(-.3, .3)), ink=.008)
    bike(kit, (-hw + .35, 4.5, 0), 95)
    for k in range(4):  # red paper lanterns on a line
        p = catenary((-hw, 13, 4.2), (hw, 14, 4.4), .5, 6)[k + 1]
        kit.ball(E('lantern', '#ff3a2a', 3.), (p.x, p.y, p.z - .3), (.16, .16, .22), 10, 6)
        lights['fill'].append(_light((p.x, p.y, p.z - .35), '#ff4a2a', 12, .2))
    paths.append(catenary((-hw, 13, 4.2), (hw, 14, 4.4), .5, 12))
    # far fence + sodium street beyond
    fy = length - 1.5; mf = M('fence', '#4a4a50', '#101014', .5)
    for x in (-hw, 0, hw): kit.cyl(mf, (x, fy, 0), .04, 3.2, 8)
    for q in range(int(width / .14) + 1): kit.rod(mf, (-hw + q * .14, fy, .05), (-hw + q * .14, fy, 3.1), .006, 4)
    for q in range(22): kit.rod(mf, (-hw, fy, .05 + q * .14), (hw, fy, .05 + q * .14), .006, 4)
    kit.slab(E('sodium', '#ff9a3a', 1.6), -20, 20, length + 9, length + 9.5, 0, 14)
    farf = facade_mat('fac_alleyfar', ('#3a2418', '#2a1a14'), ('#ffd08a', '#ff9a4a'), .4, 3.)
    kit.slab(farf, -12, 12, length + 7, length + 9, 0, 12, seed=.3)
    kit.slab(M('farwalk', '#5a3a20', '#1a0a04', .5), -12, 12, length + 1, length + 7, 0, .15)
    paths += [catenary((-hw - .5, length - 3 + q, 9 + q), (hw + .5, length - 2 + q, 10 - q), .8, 10) for q in range(3)]
    wires(paths, .011)
    # eyes in the dark
    spots = [(-hw + .55, dy + 2.4, .75), (hw - .35, 14.5, 1.65), (hw - .55, 9.2, 7.25), (-hw + .3, 17.5, 3.3),
             (.25, length - 3, .45), (-hw + .35, 5.2, 11.2), (hw - .7, 7.4, 4.2), (-.6, 20.5, 1.2)]
    R.shuffle(spots); eye_list = []
    for i, p in enumerate(spots[:eyes_n]):
        s = R.uniform(.025, .045)
        eye_list.append(eyes(kit, R, p, eye_cols[i % len(eye_cols)], s, s * 2.6, R.uniform(-20, 20), s * 9, lights=lights['eyes']))
    kit.flush('alley')
    if rain_n: rk = Kit('rain'); rain(rk, R, (-hw, hw), (-3, length), (0, 14), rain_n, splashes=200); rk.flush()
    if fog: _fog_box((0, length / 2, 7), (hw + 1, length / 2 + 6, 7.2), '#8a8090', fog)
    rim = _light((0, length + 2, 3.5), '#ff9a40', 4000, kind='AREA', size=4, size_y=3, target=(0, 0, 1.2), shadow=True)
    spill = _light((0, -7, 3), '#4ad0ff', 1500, kind='AREA', size=3, size_y=3, target=(0, 6, 1))
    moon = C.sun((.25, .1, -.95), '#5a70c0', .25)
    key = _light((.9, -1.2, 4.2), '#bcd0ff', 220, kind='SPOT', spot=35, target=(0, 2, 1), shadow=True)
    lights.update(key=key, rim=rim, moon=moon); lights['fill'].append(spill)
    anchors = dict(hero=(0, 1.8, 0), foe=(.2, 12.5, 0), lurker=(-hw + .55, dy + 2.6, 0), escape_top=(hw - .5, 9, 9.4),
                   escape_mid=(hw - .5, 7, 6.4), fence=(0, fy - .6, 0), door=(-hw + .4, 3, 0))
    cams = dict(eyes=cam((.45, -3.4, .65), (-.1, 12, 3.4), 18),
                reverse=cam((-.55, 17, 1.3), (.2, 0, 2.3), 20),
                above=cam((hw - .55, 9.2, 10.4), (-.3, 2.5, 0), 18),
                ground=cam((.3, -1.5, .15), (0, 10, 1.6), 16))
    return _set('alley', anchors, cams, lights, dict(eyes=eye_list, fog=fog))


def lattice_tower(kit, base, h=240., w=22., col='#ff4a2a'):
    """generic tapered lattice broadcast tower with decks and red/white bands (original design)."""
    ms = M('tower', '#2a2a38', '#0a0a14', .6); bx, by, bz = base
    pts = lambda t: [(bx + sx * w * (1 - t) ** 1.6 / 2, by + sy * w * (1 - t) ** 1.6 / 2, bz + t * h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    n = 18
    for i in range(n):
        a, b = pts(i / n), pts((i + 1) / n)
        for k in range(4):
            kit.rod(ms, a[k], b[k], max(.25, w * .02 * (1 - i / n)), 4)
            kit.rod(ms, a[k], b[(k + 1) % 4], max(.12, w * .008), 4); kit.rod(ms, a[(k + 1) % 4], b[k], max(.12, w * .008), 4)
    for t, r in ((.32, w * .5), (.55, w * .32)):
        kit.cyl(ms, (bx, by, bz + t * h), r, 3, 16, ink=.12)
        kit.cyl(E('deck', '#ffe6b0', 4.), (bx, by, bz + t * h + .8), r * 1.01, 1.2, 16, cap=False)
    kit.cyl(ms, (bx, by, bz + h), .8, h * .15, 8, .2)
    for k in range(6): kit.ball(E('aviation', '#ff2020', 20.), (bx, by, bz + h * (.6 + k * .09)), 1.2)


def rooftop(seed=0, city_n=900, moon=True, puddle=.55, rain_n=0, billboard=True):
    """3) night rooftop above a lit skyline: parapets and railings, stairwell hut with lamp, water tanks on stilts,
    antenna masts with red lights, dishes, HVAC, ducts, neighbouring roofs + billboard, distant lattice tower, moon."""
    R = random.Random(seed); kit = Kit('roof')
    sky('#03061a', '#14183e', '#4a3466', '#0a0812', stars=.8)
    x0, x1, y0, y1 = -9., 9., -6., 10.
    fac = facade_mat('fac_roofbld', ('#2a2638', '#30283a'), ('#ffcf8a', '#8adfff', '#fff0d0'), .35, 3.)
    kit.slab(fac, x0, x1, y0, y1, -70, -.15, seed=.5, ink=.03)
    kit.quad(wet_mat('roof', '#1a1a22', puddle, .45, (.04, .45), '#262634'), [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])
    mc = M('parapet', '#4a4656', '#14101e', .62, '#9ab0ff', .2); mr = M('rail', '#1a1a24', '#000000', .5)
    for (a, b, c, d) in ((x0, x1, y1 - .3, y1), (x0, x1, y0, y0 + .3), (x0, x0 + .3, y0, y1), (x1 - .3, x1, y0, y1)):
        kit.slab(mc, a, b, c, d, -.15, .9, ink=.015); kit.slab(mc, a - .04, b + .04, c - .04, d + .04, .9, .98, ink=.01)
    for x in [x0 + .15 + i * 1.2 for i in range(int((x1 - x0) / 1.2) + 1)]:
        kit.rod(mr, (x, y1 - .15, .98), (x, y1 - .15, 2.0), .025)
        kit.rod(mr, (x, y0 + .15, .98), (x, y0 + .15, 2.0), .025)
    for y in [y0 + .15 + i * 1.2 for i in range(int((y1 - y0) / 1.2) + 1)]:
        for xx in (x0 + .15, x1 - .15): kit.rod(mr, (xx, y, .98), (xx, y, 2.0), .025)
    for z in (1.45, 2.0):
        for (a, b) in (((x0 + .15, y1 - .15), (x1 - .15, y1 - .15)), ((x0 + .15, y0 + .15), (x1 - .15, y0 + .15)),
                       ((x0 + .15, y0 + .15), (x0 + .15, y1 - .15)), ((x1 - .15, y0 + .15), (x1 - .15, y1 - .15))):
            kit.rod(mr, (a[0], a[1], z), (b[0], b[1], z), .03)
    lights = dict(practical=[], fill=[], aviation=[])
    # stairwell hut
    hx, hy = -5.6, -3.2
    kit.slab(M('hut', '#5a5664', '#1a1626', .62, '#9ab0ff', .25), hx - 1.6, hx + 1.6, hy - 1.7, hy + 1.7, 0, 2.9, ink=.02)
    kit.slab(mc, hx - 1.75, hx + 1.75, hy - 1.85, hy + 1.85, 2.9, 3.05, ink=.012)
    kit.slab(M('hutdoor', '#3a4a5a', '#0a1020', .6), hx + 1.6, hx + 1.66, hy - .5, hy + .5, 0, 2.1, ink=.01)
    kit.box(M('cage', '#2a2a30', '#000000', .4), (hx + 1.72, hy, 2.4), (.1, .12, .1))
    kit.ball(E('bulb', '#ffe8b0', 20.), (hx + 1.72, hy, 2.38), .06)
    lights['practical'].append(_light((hx + 2.0, hy, 2.3), '#ffd8a0', 120, .1, shadow=True))
    water_tank(kit, (hx - .4, hy + .2, 3.05), .8, 1.4, .9, '#7a7e8a')
    tank_top = water_tank(kit, (5.4, 5.2, 0), 1.35, 2.4, 2.1)
    water_tank(kit, (-4.6, 6.6, 0), 1.0, 2.0, 1.6, '#9a8a7a')
    mast = antenna(kit, R, (6.6, -3.4, 0), 9.5, lights['aviation'])
    antenna(kit, R, (-7.8, 8.6, 0), 5.5, lights['aviation'])
    dish(kit, (-2.2, 8.4, 0), 200, .65); dish(kit, (2.8, -4.6, 0), 160, .5)
    mh = M('hvac', '#8a8a96', '#24243a', .6, '#ffffff', .2)
    for (x, y) in ((1.2, 2.4), (3.3, 2.4), (1.2, 4.1)):
        kit.slab(mh, x - .8, x + .8, y - .7, y + .7, 0, 1.1, ink=.012)
        kit.cyl(M('acfan', '#30303a', '#0a0a10', .5), (x, y, 1.1), .5, .03, 16, smooth=False)
        kit.mesh(M('steel', '#3a3c48', '#0e0e18', .6), *_torus(.52, .03, 16, 4), loc=(x, y, 1.14))
    md = M('duct', '#9a9aa8', '#2a2a40', .6, '#ffffff', .25)
    kit.slab(md, -1.5, .3, 3.1, 3.7, .2, .8, ink=.012); kit.slab(md, -1.5, -.9, 3.1, 7.2, .2, .8, ink=.012)
    for y in (-2, 0, 2, 6): kit.cyl(md, (-3.0, y, 0), .18, .9, 10, ink=.008); kit.cyl(md, (-3.0, y, .9), .32, .2, 10, .02, ink=.008)
    for k in range(3): kit.rod(M('pipe', '#4a4a58', '#141420', .55), (x0 + .5, -5 + k * .2, .25), (x1 - .5, -5 + k * .2, .25), .06, 8)
    for x in range(-8, 9, 2): kit.slab(M('steel', '#3a3c48', '#0e0e18', .6), x - .05, x + .05, -5.2, -4.4, 0, .2)
    # neighbours: lower roof right with billboard, taller wall left
    nf = facade_mat('fac_nb', ('#2a2840', '#342a3a'), ('#ffcf8a', '#9adfff', '#ff9ad0'), .4, 3.)
    kit.slab(nf, 13, 30, -6, 16, -70, -6, seed=.7, ink=.03)
    kit.slab(M('nbroof', '#1a1a24', '#06060c', .5), 13, 30, -6, 16, -6, -5.9)
    water_tank(kit, (22, 10, -5.9), 1.4, 2.6, 2.4)
    if billboard:
        bc = R.choice(['#ff2e88', '#2ee6ff', '#ffb02e'])
        for y in (-2, 2, 6): kit.cyl(M('steel', '#3a3c48', '#0e0e18', .6), (14.5, y, -5.9), .12, 6, 8, ink=.01)
        sign(kit, R, (14.3, 2, 2.6), 9, 4.2, bc, 90, .3, strength=7., vertical=False, ink=.03)
        lights['fill'].append(_light((12, 2, 2.6), bc, 2500, kind='AREA', size=8, size_y=4, target=(0, 2, 0)))
    kit.slab(nf, -26, -11, -14, 20, -70, 14, seed=.2, ink=.03)
    for k in range(5): ac_unit(kit, (-11.25, R.uniform(-8, 15), R.uniform(1, 12)), -90)
    # city
    mats = [facade_mat('fac_city%d' % i, (c, c), lit, R.uniform(.35, .55), R.uniform(2.6, 4.), cell=(R.uniform(2, 3.5), 3.2))
            for i, (c, lit) in enumerate((('#1a1830', ('#ffcf8a', '#fff0d0')), ('#20203a', ('#8adfff', '#ffffff')),
                                         ('#241a30', ('#ff9ad0', '#ffcf8a', '#8adfff')), ('#181c2a', ('#ffe0a0', '#ffb070'))))]
    ck = Kit('city')
    skyline(ck, R, mats, (-200, 200, 30, 300), city_n // 2, (20, 78), -70, (10, 24), avoid=(-34, 36, -24, 34), ink=.08)
    skyline(ck, R, mats, (-600, 600, 260, 900), city_n // 3, (40, 160), -70, (20, 50), ink=.25, spires=.15)
    skyline(ck, R, mats, (-220, 220, -260, -16), city_n // 6, (30, 100), -70, (10, 24), avoid=(-34, 36, -24, 34), ink=.08)
    for x in range(-600, 601, 46):  # car-light streams on the streets far below
        ck.slab(E('stream_w', '#fff0d0', 4.), x - .6, x + .6, 15, 900, -69.9, -69.8)
    for y in range(40, 900, 52):
        ck.slab(E('stream_r', '#ff5a3a', 4.), -600, 600, y - .6, y + .6, -69.9, -69.8)
    ck.quad(M('ground', '#08080e', '#000000', .3), [(-700, -300, -70), (700, -300, -70), (700, 1000, -70), (-700, 1000, -70)])
    lattice_tower(ck, (150, 520, -70), 300, 30)
    if moon:
        md_ = Vector((-.32, 1, .44)).normalized() * 900
        ck.ball(E('moon', '#fff4dc', 6.), tuple(md_), 26, 24, 12)
        for k in range(7):
            cpos = md_ + Vector((R.uniform(-260, 260), R.uniform(-40, 40), R.uniform(-140, 30)))
            ck.ball(M('cloud', '#2a2a50', '#0c0a20', .6, '#c8d0ff', .5), tuple(cpos), (R.uniform(60, 140), 18, R.uniform(10, 22)), 12, 6)
    ck.flush('city'); kit.flush('roof')
    if rain_n: rk = Kit('rain'); rain(rk, R, (-8, 8), (-5, 10), (0, 10), rain_n, splashes=300); rk.flush()
    moonl = C.sun((.3, -1, -.55), '#9ab4ff', 1.1)
    up = _light((0, 40, -50), '#ff9a5a', 60000, kind='AREA', size=60, target=(0, 0, 10))
    key = _light((-3, -4, 5.5), '#e8eeff', 700, kind='SPOT', spot=45, target=(0, 6, 1), shadow=True)
    lights.update(key=key, rim=moonl, moon=moonl); lights['fill'].append(up)
    anchors = dict(hero=(.4, 8.4, 0), foe=(5.4, 5.2, tank_top[2] - 1.35 * .45), parapet=(0, 9.85, .98), door=(hx + 2.2, hy, 0),
                   mast=(6.6, -2.8, 0), hut_roof=(hx + .8, hy - .8, 3.05), billboard=(14.5, 2, 0.5))
    cams = dict(edge=cam((-.2, 5.4, .45), (.7, 30, 9.5), 20),
                wide=cam((3.4, -5.2, 5.6), (-.6, 6, 1.2), 20),
                parapet_low=cam((.9, 10.6, -.6), (-.4, 2, 2.6), 18),
                top=cam((1.5, 2, 16), (0, 4.5, 0), 22))
    return _set('rooftop', anchors, cams, lights, dict(moon=moon))


def smoke(center, half, col='#2a2224', density=.35, glow='#ff6a20', glow_s=.25, noise=1.3):
    o = C.prim('cube', center, half, name='smoke')
    o.data.materials.append(volume_mat('smoke', col, density, .2, noise, glow, glow_s, True))
    return o


def burning(seed=0, length=60, width=9., fires=26, embers=1600, smoke_n=4, haze=.002, cracks=True, exposure=-.7):
    """4) burning destroyed street: broken-crowned and collapsed buildings with fire in windows, rubble heaps,
    leaning facade slab, fallen pole + drooping wires, burnt / overturned cars, glowing ground cracks, flames,
    smoke plumes lit from below, embers and ash, red-orange smoky sky."""
    R = random.Random(seed); kit = Kit('burn'); hw = width / 2; X = hw + 2.6
    sky('#160604', '#4a140a', '#c8501a', '#0e0504', strength=1.)
    fac = facade_mat('fac_burn', ('#2a1c1a', '#34241e', '#1e1614'), ('#ff7a1a', '#ffb43a', '#ff4a10'), .28, 6.,
                     dark='#070304', shade='#12060a', min_z=.6, burnt=.7)
    street_floor(kit, length, width, .52, (), burnt=True)
    lights = dict(practical=[], fill=[], fire=[])
    rows = {sd: block_row(kit, R, sd, X, -10, length, fac, (6, 22), signs=0, shops=False, ac=.3, balcony=0, burnt=True) for sd in (-1, 1)}
    farf = facade_mat('fac_burnfar', ('#1a0e0c', '#24120c'), ('#ff6a1a', '#ffa03a'), .3, 4., burnt=.5)
    skyline(kit, R, [farf], (-80, 80, length + 8, length + 160), 70, (15, 70), 0, (8, 20), ink=.08, spires=.05)
    rub = [M('rubble', c, '#140806', .65) for c in ('#4a3a34', '#3a2c28', '#5a4a40', '#2a201c')]
    for sd in (-1, 1):  # rubble along building bases
        for y in range(-8, int(length), 4):
            debris(kit, R, (sd * (hw + 1.2), y + 2), (.9, 1.6), 14, rub, (.12, .7), .16, R.uniform(.2, 1.4))
    debris(kit, R, (2.6, 14), (1.6, 2.4), 90, rub, (.15, .9), 0, 2.2)
    debris(kit, R, (-2.9, 26), (1.4, 2.0), 70, rub, (.15, .8), 0, 1.8)
    debris(kit, R, (0, 6), (3, 4), 40, rub, (.05, .25), 0, 0)
    # leaning facade slab and broken floor plates
    kit.box(fac, (hw - .6, 21, 3.4), (2.6, .25, 3.8), (0, math.radians(-38), math.radians(8)), seed=.4, ink=.025)
    kit.box(M('concrete', '#4a4240', '#140c10', .65), (-hw + 1.4, 33, 1.0), (2.4, 1.6, .15), (math.radians(14), math.radians(9), .3), ink=.015)
    # fallen utility pole + wires
    mp = M('pole', '#3a3640', '#120e1c', .6)
    kit.rod(mp, (-hw - .4, 9.5, .2), (hw - .2, 12.6, 2.3), .15, 10, ink=.015)
    kit.box(mp, (hw - .9, 12.4, 2.1), (.07, 1.0, .07), (0, 0, math.radians(20)))
    wires([catenary((hw - .9, 11.5 + k * .3, 2.2), (X, 4 + k * 2, 7.5), 1.6, 14) for k in range(3)] +
          [catenary((-hw - .4, 9.5, .3), (-X, 18, 8), 1.0, 12)] +
          [catenary((-hw - .4, 30, 8.5), (hw + .4, 34, 8.5), 2.4, 16), catenary((-hw - .4, 44, 9), (hw + .4, 44, 9), 1.8, 16)], .014, '#050304')
    for y in (30, 44):
        for sd in (-1, 1): pole(kit, R, (sd * (hw + .45), y if sd < 0 else y + (4 if y == 30 else 0), .16), 9.5, 90, False)
    car(kit, R, (-2.3, 8, 1.05), 20, '#3a3a40', roll=180, burnt=True)
    car(kit, R, (2.0, 23.5, 0), 35, '#3a2020', burnt=True)
    car(kit, R, (-1.6, 40, 0), -15, '#202a3a', burnt=True)
    # crater + glowing cracks
    cz = (0.4, 17.5)
    kit.cyl(M('crater', '#060304', '#000000', .3), (cz[0], cz[1], .005), 2.0, .006, 20, smooth=False)
    debris(kit, R, cz, (1.8, 1.8), 50, rub, (.1, .45), 0, .5)
    if cracks:
        mcr = E('crack', '#ff6a1a', 9.)
        for k in range(9):
            a = R.uniform(0, 2 * math.pi); p = Vector((cz[0], cz[1], .008)); r = 1.6
            for q in range(R.randint(4, 8)):
                a += R.uniform(-.6, .6); l = R.uniform(.5, 1.4)
                n = p + Vector((math.cos(a) * l, math.sin(a) * l, 0))
                if abs(n.x) > hw - .2: break
                kit.box(mcr, tuple((p + n) / 2), (.04 * (1 - q / 9), l / 2, .006), (0, 0, a - math.pi / 2))
                p = n
    # fires
    spots = [((-2.3, 8, 1.6), 1.6, .7), ((2.0, 23.5, 1.3), 1.9, .8), ((2.6, 14, 2.2), 1.4, .6), ((-2.9, 26, 1.8), 1.3, .5),
             ((-1.6, 40, 1.3), 2.0, .9), ((hw - .6, 21, 6.4), 1.2, .5)]
    for sd in (-1, 1):
        for lot in rows[sd]:
            for k in range(R.randint(0, 2)):
                if len(spots) >= fires: break
                u = R.uniform(*lot['u']); z = R.uniform(1., max(1.5, lot['H'] - 1))
                spots.append(((sd * (X - .05), -sd * u, z), R.uniform(.8, 2.0), R.uniform(.3, .6)))
    while len(spots) < fires:
        spots.append(((R.uniform(-X, X), R.uniform(0, length - 10), .1), R.uniform(.5, 1.4), R.uniform(.25, .5)))
    for i, (p, h, r) in enumerate(spots):
        flame(kit, R, p, h, r, 3 if h > 1 else 2)
        if i < 14: lights['fire'].append(_light((p[0] * .9, p[1] - .4, p[2] + h * .5), R.choice(['#ff7a2a', '#ff9a3a', '#ff5a1a']), 60 * h, .4, shadow=i < 3))
    kit.flush('burn')
    ek = Kit('embers'); me = [E('ember%d' % i, c, s) for i, (c, s) in enumerate((('#ffb040', 12.), ('#ff6a1a', 9.), ('#ffe08a', 15.)))]
    for _ in range(embers):
        s = R.uniform(.008, .03)
        ek.box(R.choice(me), (R.uniform(-X, X), R.uniform(-3, 40), R.uniform(0, 16) ** 1. * R.uniform(.4, 1.)), (s, s, s * R.uniform(1, 3)),
               (R.uniform(0, 3), R.uniform(0, 3), R.uniform(0, 3)))
    ma = M('ash', '#3a3436', '#000000', .4)
    for _ in range(embers // 3):
        s = R.uniform(.01, .03); ek.box(ma, (R.uniform(-X, X), R.uniform(-3, 30), R.uniform(0, 12)), (s, s * .3, s), (R.uniform(0, 3), 0, R.uniform(0, 3)))
    ek.flush()
    plumes = [((-8, 30, 18), (7, 7, 16)), ((9, 18, 16), (6, 6, 15)), ((0, 58, 26), (14, 10, 24)), ((-5, 13, 12), (5, 5, 10)),
              ((6, 42, 20), (8, 8, 18)), ((-12, 50, 22), (9, 9, 20))]
    for c, h in plumes[:smoke_n]: smoke(c, h)
    if haze: _fog_box((0, length / 2, 8), (X + 3, length / 2 + 6, 8.2), '#ffa070', haze, .2)
    bpy.context.scene.view_settings.exposure = exposure
    sunl = C.sun((0, -1, -.35), '#ff7a3a', 1.4)
    cool = C.sun((-.3, .8, -.5), '#3a50a0', .35)
    key = _light((-2.5, -1.5, 5), '#ffd0a0', 700, kind='SPOT', spot=40, target=(0, 3.5, 1), shadow=True)
    lights.update(key=key, rim=sunl, cool=cool)
    anchors = dict(hero=(-.4, 3.2, 0), foe=(.9, 11, 0), rubble_top=(2.6, 14, 2.1), crater=(cz[0], cz[1], 0),
                   car_top=(-2.3, 8, 1.95), slab=(hw - 1.6, 20.5, 2.4))
    cams = dict(low=cam((-1.8, -3.2, .5), (.5, 12, 3.6), 18),
                high=cam((4.2, -2.4, 7.8), (-.5, 11, .4), 22),
                rubble=cam((2.2, 11.2, 2.6), (-.5, 2, 1.6), 20),
                crater=cam((.6, 12, .35), (.3, 22, 3.5), 18))
    return _set('burning', anchors, cams, lights, dict(fires=len(spots), embers=embers))


def corridor(seed=0, kind='school', length=38., width=3.2, height=3.1, fog=.03, dead=.15, flick=.15, frames=(1, 120), exposure=-.35):
    """5) school (kind='school') or office (kind='office') corridor at night: moonlight shafts through a window
    wall, polished reflective floor, ceiling tubes (some dead, some flickering = keyframed), doors with class plates /
    glass partitions, lockers, notice boards, fire-hose box, exit sign at the end, papers and a fallen chair."""
    R = random.Random(seed); kit = Kit('corr'); hw = width / 2; H = height
    office = kind == 'office'
    sky('#040820', '#10184a', '#2a2a5a', '#04050c', stars=.5)
    floor = wet_mat('corrfloor', '#4a524e' if not office else '#2a2c38', .62, .6, (.05, .2) if not office else (.3, .6), '#56605c' if not office else '#30323e')
    kit.quad(floor, [(-hw, -5, 0), (hw, -5, 0), (hw, length + 1, 0), (-hw, length + 1, 0)])
    for y in range(-5, int(length) + 1, 1 if not office else 2): kit.slab(M('joint', '#2a302e', '#000000', .4), -hw, hw, y, y + .015, 0, .002)
    wallc = M('wall', '#8a8494' if not office else '#7a7e8c', '#22223e', .62, '#ffffff', .1)
    wains = M('wains', '#3a4a48' if not office else '#343844', '#10122a', .6)
    ceil = M('ceil', '#5a5e6c', '#181a30', .6)
    kit.slab(ceil, -hw - .3, hw + .3, -5, length + 1, H, H + .3)
    for y in range(-4, int(length), 5): kit.slab(ceil, -hw, hw, y, y + .4, H - .35, H, ink=.01)
    lights = dict(practical=[], fill=[], tubes=[])
    # window wall (left)
    bay = 2.5; mw = M('winframe', '#d8d8dc', '#4a4a6a', .55, '#ffffff', .2)
    kit.slab(wallc, -hw - .25, -hw, -5, length + 1, H - .55, H, ink=.01)
    y = -5.
    while y < length:
        kit.slab(wains, -hw - .25, -hw, y, y + bay, 0, .95, ink=.01)
        kit.slab(wallc, -hw - .25, -hw, y, y + .4, .95, H - .55, ink=.01)
        kit.slab(mw, -hw - .12, -hw - .06, y + .4, y + bay, 1.75, 1.8)
        kit.slab(mw, -hw - .12, -hw - .06, y + .4 + (bay - .4) / 2 - .03, y + .4 + (bay - .4) / 2 + .03, .95, H - .55)
        kit.slab(mw, -hw - .1, -hw + .08, y + .4, y + bay, .93, .97)  # sill
        if not office:
            kit.slab(M('radiator', '#d0ccc0', '#4a4a5a', .55), -hw + .02, -hw + .14, y + .7, y + bay - .3, .2, .75, ink=.006)
            for q in range(int((bay - 1) / .1)): kit.slab(M('rfin', '#8a8a90', '#2a2a3a', .5), -hw + .13, -hw + .15, y + .72 + q * .1, y + .74 + q * .1, .22, .73)
        y += bay
    # outside: ground below, trees, other wing, moon
    kit.quad(M('yard', '#0c1014', '#000000', .4), [(-80, -40, -7), (-hw - .3, -40, -7), (-hw - .3, 120, -7), (-80, 120, -7)])
    for k in range(14):
        tx, ty = R.uniform(-14, -5), R.uniform(-6, length + 6)
        kit.cyl(M('trunk', '#1a1410', '#000000', .4), (tx, ty, -7), .25, 5, 6)
        kit.ball(M('tree', '#10202a', '#04080c', .6, '#7a9aff', .45), (tx, ty, -.5 + R.uniform(-1, 1.5)), (R.uniform(2, 3.2), R.uniform(2, 3.2), R.uniform(2.4, 3.5)), 10, 6, ink=.03)
    wing = facade_mat('fac_wing', ('#3a3a50', '#34364a'), ('#ffe6b0', '#bfe0ff'), .08, 2.5)
    kit.slab(wing, -60, -34, -30, 90, -7, 12, seed=.4, ink=.05)
    md_ = Vector((-1, .55, .3)).normalized() * 300
    kit.ball(E('moon', '#fff4dc', 6.), tuple(md_), 9, 20, 10)
    # right wall
    kit.slab(wallc, hw, hw + .25, -5, length + 1, 1.0, H, ink=.01); kit.slab(wains, hw, hw + .25, -5, length + 1, 0, 1.0)
    kit.slab(M('chairrail', '#3a4440', '#0a0a10', .5), hw - .03, hw, -5, length + 1, .98, 1.04)
    kit.slab(M('skirt', '#2a2e30', '#000000', .4), -hw, -hw + .02, -5, length + 1, 0, .1); kit.slab(M('skirt', '#2a2e30', '#000000', .4), hw - .02, hw, -5, length + 1, 0, .1)
    doors = []
    y = -2.
    while y < length - 4:
        if not office:  # sliding classroom doors + projecting class plate
            for q in range(2):
                kit.slab(M('door', '#8a6a4a', '#2a1410', .6), hw - .06, hw, y + q * .9, y + q * .9 + .88, 0, 2.05, ink=.01)
                kit.slab(E('doorwin', '#26304a', 1.), hw - .065, hw - .06, y + q * .9 + .2, y + q * .9 + .68, 1.2, 1.8)
            kit.slab(mw, hw - .08, hw, y - .06, y + 1.86, 2.05, 2.12)
            sign(kit, R, (hw - .3, y + .9, 2.62), .5, .2, '#202028', 0, .05, frame='#ecece4', strength=.4, vertical=False, ink=.006)
            doors.append((hw - .6, y + .9, 0))
            yy = y + 2.4
            for q in range(6):  # lockers
                kit.slab(M('locker', '#6a7a8a', '#1a2234', .6, '#ffffff', .15), hw - .45, hw, yy + q * .5, yy + q * .5 + .48, 0, 1.85, ink=.008)
                for v in range(4): kit.slab(M('vent', '#2a3040', '#000000', .4), hw - .455, hw - .45, yy + q * .5 + .12, yy + q * .5 + .36, 1.55 + v * .05, 1.57 + v * .05)
                kit.slab(M('handle', '#c8c8d0', '#4a4a5a', .5), hw - .47, hw - .45, yy + q * .5 + .38, yy + q * .5 + .41, .9, 1.05)
            nb = yy + 3.3
            if nb + 1.8 < y + 7:
                kit.slab(M('cork', '#8a6a40', '#2a1a10', .6), hw - .03, hw, nb, nb + 1.6, 1.25, 2.2, ink=.008)
                for q in range(R.randint(3, 6)):
                    pc = R.choice(['#f4f0e8', '#ffe8a0', '#bfe0ff', '#ffc8d8'])
                    py, pz = R.uniform(nb + .2, nb + 1.4), R.uniform(1.45, 2.0)
                    kit.box(M('paper' + pc, pc, '#6a6a8a', .5), (hw - .035, py, pz), (.004, .14, .19), (R.uniform(-.1, .1), 0, 0))
        else:  # glass partition with desks + monitors behind
            kit.slab(M('glassframe', '#2a2c34', '#000000', .4), hw - .05, hw, y, y + 7, 0, .12)
            for q in range(8): kit.slab(M('glassframe', '#2a2c34', '#000000', .4), hw - .05, hw, y + q, y + q + .05, 0, H)
            kit.slab(M('glass', '#2a3448', '#0a0e18', .5, '#9ac0ff', .5), hw - .02, hw - .01, y, y + 7, .12, H)
            for q in range(3):
                kit.slab(E('monitor', '#6ab8ff', 2.5), hw + .7, hw + .72, y + 1 + q * 2.2, y + 1.6 + q * 2.2, .95, 1.3)
                lights['fill'].append(_light((hw + .5, y + 1.3 + q * 2.2, 1.1), '#6ab8ff', 15, .2))
            kit.cyl(M('pot', '#d8d0c0', '#4a4a5a', .5), (hw - .4, y + 6.6, 0), .22, .45, 10, .18, ink=.008)
            kit.ball(M('plant', '#2a5a3a', '#081810', .6), (hw - .4, y + 6.6, .9), (.35, .35, .5), 8, 5, ink=.01)
            doors.append((hw - .6, y + 3.5, 0))
        y += 7.2
    # fire-hose box with red lamp, extinguisher, bin
    for yy in (8.6, 26.6):
        kit.slab(M('hosebox', '#c02030', '#3a0812', .55, '#ff8a8a', .2), hw - .12, hw, yy, yy + .7, .9, 1.7, ink=.008)
        kit.ball(E('redlamp', '#ff2a2a', 20.), (hw - .1, yy + .35, 1.85), .05)
        lights['practical'].append(_light((hw - .4, yy + .35, 1.85), '#ff2a2a', 10, .05))
        kit.cyl(M('extg', '#d02a2a', '#3a0812', .5, '#ffffff', .2, .5), (hw - .2, yy + 1.0, 0), .09, .55, 10, ink=.006)
    # ceiling tubes
    tubes = []
    for i, y in enumerate([-2.5 + k * 2.4 for k in range(int((length + 1) / 2.4))]):
        kit.slab(M('fixture', '#d8d8dc', '#4a4a5a', .5), -.18, .18, y - .7, y + .7, H - .08, H, ink=.006)
        r = R.random(); state = 'dead' if r < dead else 'flicker' if r < dead + flick else 'on'
        if state == 'dead':
            kit.slab(M('tubeoff', '#9aa0a8', '#3a3a4a', .5), -.12, .12, y - .62, y + .62, H - .1, H - .08)
        else:
            mt = E('tube%d' % i, '#eef4ff', 6.) if state == 'flicker' else E('tube', '#eef4ff', 6.)
            kit.slab(mt, -.12, .12, y - .62, y + .62, H - .1, H - .08)
            L = _light((0, y, H - .15), '#e6eeff', 70, kind='AREA', size=.25, size_y=1.3, target=(0, y, 0))
            lights['tubes'].append(L)
            if state == 'flicker':
                s0 = R.randint(0, 9999); flicker(L.data, 70, frames, s0, .2, .1)
                flicker(mt.node_tree.nodes['Emission'].inputs[1], 6., frames, s0, .2, .1, 'default_value')
        tubes.append((0, y, H - .1, state))
    # end wall: double doors + exit sign
    ey = length
    kit.slab(wallc, -hw, hw, ey, ey + .25, 0, H, ink=.01)
    for q in (-1, 1): kit.slab(M('steeldoor', '#7a8088', '#1a1e2a', .6), q * .02, q * .78, ey - .04, ey, 0, 2.1, ink=.008)
    kit.slab(E('exit', '#2aff7a', 6.), -.4, .4, ey - .1, ey - .04, 2.35, 2.62)
    kit.box(E('exitglyph', '#f0fff4', 6.), (-.12, ey - .105, 2.48), (.06, .01, .08)); kit.box(E('exitglyph', '#f0fff4', 6.), (.12, ey - .105, 2.48), (.12, .01, .025))
    lights['practical'].append(_light((0, ey - .5, 2.4), '#2aff7a', 60, .2))
    # floor clutter (foreground)
    for k in range(14):
        pc = R.choice(['#f4f0e8', '#e8e8f0', '#fff4d0'])
        kit.box(M('paper' + pc, pc, '#6a6a8a', .5), (R.uniform(-hw + .2, hw - .2), R.uniform(-2, 9), .004), (.105, .148, .002), (0, 0, R.uniform(0, 3.14)))
    ch = M('chair', '#4a6a8a' if not office else '#2a2a30', '#10182a', .6); cl = M('chairleg', '#9a9aa4', '#2a2a3a', .5)
    with kit.at((.7, 6.2, 0), rot=(0, math.radians(-90), math.radians(25))):
        kit.box(ch, (0, 0, .45), (.21, .21, .02), ink=.006); kit.box(ch, (0, .2, .75), (.21, .02, .16), ink=.006)
        for sx in (-.18, .18):
            for sy in (-.18, .18): kit.rod(cl, (sx, sy, 0), (sx, sy, .44), .012)
    kit.flush('corridor')
    if fog: _fog_box((0, length / 2, H / 2), (hw + .02, length / 2 + 4, H / 2 - .01), '#a8b4d8', fog, .45)
    bpy.context.scene.view_settings.exposure = exposure
    moon = C.sun((1, -.5, -.42), '#8aa6ff', 3.2)
    key = _light((1.0, -1.5, 2.8), '#f0f4ff', 120, kind='SPOT', spot=50, target=(0, 3, 1), shadow=True)
    lights.update(key=key, rim=moon, moon=moon)
    anchors = dict(hero=(0, 3, 0), foe=(.2, 15, 0), window=(-hw + .5, 8, 0), exit=(0, length - 1.2, 0),
                   **{f'door_{i}': d for i, d in enumerate(doors)})
    cams = dict(axis=cam((.35, -2.8, 1.15), (0, 20, 1.75), 18),
                window=cam((1.25, .6, 2.55), (-.9, 10, .7), 18),
                low=cam((-.5, -1.4, .22), (0, 14, 2.0), 16),
                reverse=cam((-.4, 20, 1.6), (.2, 0, 1.3), 22))
    return _set('corridor', anchors, cams, lights, dict(kind=kind, tubes=tubes, fog=fog))


PRESETS = dict(neon_street=neon_street, alley=alley, rooftop=rooftop, burning=burning, corridor=corridor)
PREVIEW = dict(neon_street=('low', 'high'), alley=('eyes', 'reverse'), rooftop=('edge', 'wide'), burning=('low', 'high'),
               corridor=('axis', 'window'))


def build(name='neon_street', seed=0, **opts):
    """build a preset by name: build('alley', seed=2, eyes_n=5)."""
    return PRESETS[name](seed=seed, **opts)


def preview(names=None, out='out/city', W=540, H=960, samples=8, seed=0, cams=None, figures=True):
    """render the preview cameras of each preset (with stand-in figures at hero/foe) to <out>/<name>_<cam>.png."""
    import os
    paths = []
    for n in names or PRESETS:
        C.reset(W, H, samples); look()
        S = build(n, seed)
        if figures:
            for k, yaw, col in (('hero', 0, '#d8dce8'), ('foe', 180, '#b05a6a')):
                if k in S['anchors']: stand_in(S['anchors'][k], yaw, col=col)
        for c in cams or PREVIEW[n]:
            shoot(S, c); p = os.path.join(out, f'{n}_{c}.png'); C.render(p); paths.append(p)
    return paths


def contact_sheet(paths, out='out/city/contact.jpg', cols=4, pad=8, bg=(.03, .03, .05)):
    """tile renders into one JPG using bpy images (no PIL needed)."""
    import numpy as np
    ims = []
    for p in paths:
        im = bpy.data.images.load(p); w, h = im.size
        a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4); ims.append(a); bpy.data.images.remove(im)
    h, w = ims[0].shape[:2]; rows = (len(ims) + cols - 1) // cols
    S = np.ones(((h + pad) * rows + pad, (w + pad) * cols + pad, 4), np.float32); S[..., :3] = bg
    for i, a in enumerate(ims):
        r, c = divmod(i, cols); y0 = pad + (rows - 1 - r) * (h + pad); x0 = pad + c * (w + pad)
        S[y0:y0 + h, x0:x0 + w] = a
    img = bpy.data.images.new('sheet', S.shape[1], S.shape[0]); img.pixels = S.ravel()
    img.filepath_raw = out; img.file_format = 'JPEG'; img.save()
    return out
