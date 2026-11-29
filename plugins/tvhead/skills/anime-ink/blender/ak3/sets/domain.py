"""Supernatural / abstract battle spaces (vertical 9:16), all geometry and shaders authored in bpy.

    from ak3.sets import domain as D
    info = D.build('red_domain', seed=3)          # or D.red_domain(seed=3, gates=7)
    D.shoot(info, 'low')                          # camera from the preset's suggestions
    hero = info['anchors']['hero']                # dict(pos=(x, y, z), yaw=deg); yaw 0 faces -y (VRM default)

Every preset `fn(seed=0, **opts)` returns dict(name, anchors, cams, lights, objs, preview).
`cams[k]` = dict(loc, target, lens, roll); `lights` = named light objects of the rig;
`preview` = the two camera keys used for the contact sheet.
Presets: red_domain, black_hole, white_room, sky_islands, abyss, streamer_room, screen_lair.
`preview(name, out_dir)` renders the preview cameras with a placeholder figure on every anchor.
Ground is z=0, the action faces +y, default cameras sit at -y."""
import bpy, math, random, os
from mathutils import Vector, Euler
from .. import core as C
from .. import env as E

TAU = math.tau
R90 = math.pi / 2

# ---------------------------------------------------------------- node helpers
class G:
    """tiny node-graph builder: G(node_tree).m('ADD', a, b), .mix(fac, a, b), .ramp(fac, stops) ..."""
    def __init__(s, nt): s.N, s.L = nt.nodes, nt.links

    def put(s, sock, x):
        if x is None: return
        if isinstance(x, str): sock.default_value = C.hexc(x)
        elif isinstance(x, (int, float, tuple, list)): sock.default_value = x
        else: s.L.new(x, sock)

    def node(s, kind, **inp):
        n = s.N.new(kind)
        for k, v in inp.items(): s.put(n.inputs[k], v)
        return n

    def m(s, op, a, b=None, clamp=False):
        n = s.N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        s.put(n.inputs[0], a); s.put(n.inputs[1], b)
        return n.outputs[0]

    def mix(s, fac, a, b, blend='MIX'):
        n = s.N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = blend; n.clamp_result = False
        s.put(n.inputs[0], fac); s.put(n.inputs[6], a); s.put(n.inputs[7], b)
        return n.outputs[2]

    def ramp(s, fac, stops, interp='LINEAR'):
        r = s.N.new('ShaderNodeValToRGB'); cr = r.color_ramp; cr.interpolation = interp
        st = sorted(stops, key=lambda t: t[0])
        col = lambda t: C.hexc(t[1], t[2] if len(t) > 2 else 1.)
        cr.elements[0].position, cr.elements[0].color = st[0][0], col(st[0])
        cr.elements[1].position, cr.elements[1].color = st[-1][0], col(st[-1])
        for t in st[1:-1]: cr.elements.new(t[0]).color = col(t)
        s.put(r.inputs[0], fac)
        return r

    def coords(s, kind='Object'): return s.N.new('ShaderNodeTexCoord').outputs[kind]

    def xyz(s, vec):
        n = s.N.new('ShaderNodeSeparateXYZ'); s.put(n.inputs[0], vec); return n.outputs[0], n.outputs[1], n.outputs[2]

    def vec(s, x, y, z):
        n = s.N.new('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)): s.put(n.inputs[i], v)
        return n.outputs[0]

    def length(s, v):
        n = s.N.new('ShaderNodeVectorMath'); n.operation = 'LENGTH'; s.put(n.inputs[0], v); return n.outputs['Value']

    def tex(s, kind, vec=None, **inp):
        n = s.N.new('ShaderNodeTex' + kind)
        if vec is not None: s.put(n.inputs['Vector'], vec)
        for k, v in inp.items():
            if k in n.inputs: s.put(n.inputs[k], v)
            else: setattr(n, k, v)
        return n

    def rect(s, u, v, x0, x1, y0, y1):
        a = s.m('MULTIPLY', s.m('GREATER_THAN', u, x0), s.m('LESS_THAN', u, x1))
        b = s.m('MULTIPLY', s.m('GREATER_THAN', v, y0), s.m('LESS_THAN', v, y1))
        return s.m('MULTIPLY', a, b)

    def rand(s): return s.N.new('ShaderNodeObjectInfo').outputs['Random']

    def facing(s, blend=.5):
        n = s.N.new('ShaderNodeLayerWeight'); n.inputs[0].default_value = blend; return n.outputs['Facing']


def _fresh(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    return m, G(nt), next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')

_PROC = {}

def toon_proc(name, builder, shade='#3a3070', shade_amt=.55, **kw):
    """C.toon cel material whose flat base colour is replaced by builder(G) -> colour socket."""
    if name in _PROC: return _PROC[name]
    m = C.toon('p_' + name, '#ffffff', shade, shade_amt, **kw)
    nt = m.node_tree; g = G(nt)
    rgb = next(n for n in nt.nodes if n.type == 'RGB')
    sock = builder(g)
    for lk in list(rgb.outputs[0].links):
        to = lk.to_socket; nt.links.remove(lk); nt.links.new(sock, to)
    nt.nodes.remove(rgb)
    _PROC[name] = m
    return m

def glow(name, builder, strength=1., additive=True):
    """emissive material from builder(G) -> colour socket; additive=True adds onto what is behind (shafts, halos)."""
    m, g, out = _fresh(name)
    em = g.node('ShaderNodeEmission', Color=builder(g), Strength=strength)
    if additive:
        ad = g.N.new('ShaderNodeAddShader')
        g.L.new(g.N.new('ShaderNodeBsdfTransparent').outputs[0], ad.inputs[0]); g.L.new(em.outputs[0], ad.inputs[1])
        g.L.new(ad.outputs[0], out.inputs[0])
        try: m.surface_render_method = 'BLENDED'
        except Exception: m.blend_method = 'BLEND'
        try: m.use_transparency_overlap = True
        except Exception: pass
    else:
        g.L.new(em.outputs[0], out.inputs[0])
    return m

def sky(stops, strength=1., ambient=.35, stars=0., star_scale=380., star_size=.07, nebula=None, neb_amt=.6, neb_scale=2.):
    """world: vertical gradient (pos 0 = straight down, .5 = horizon, 1 = zenith) + stars + noise nebula.
    Camera rays see full strength, lighting rays get `ambient` x strength (keeps cel shadows readable)."""
    nt = bpy.context.scene.world.node_tree; g = G(nt)
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_WORLD': nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
    d = g.coords('Generated'); x, y, z = g.xyz(d)
    col = g.ramp(g.m('ADD', g.m('MULTIPLY', z, .5), .5), stops).outputs[0]
    if nebula:
        nz = g.tex('Noise', d, Scale=neb_scale, Detail=6., Roughness=.62)
        nc = g.ramp(nz.outputs[0], nebula).outputs[0]
        col = g.mix(neb_amt, col, nc, 'ADD')
    if stars:
        vo = g.tex('Voronoi', d, Scale=star_scale, Randomness=1.)
        sz = g.m('MULTIPLY', g.xyz(vo.outputs['Color'])[0], star_size)
        st = g.m('LESS_THAN', vo.outputs['Distance'], sz)
        tw = g.m('MULTIPLY', st, g.m('MULTIPLY', g.xyz(vo.outputs['Color'])[1], stars))
        col = g.mix(tw, col, '#ffffff', 'ADD')
    bg = g.node('ShaderNodeBackground', Color=col, Strength=strength)
    am = g.node('ShaderNodeBackground', Color=col, Strength=strength * ambient)
    lp = g.N.new('ShaderNodeLightPath'); ms = g.N.new('ShaderNodeMixShader')
    g.L.new(lp.outputs['Is Camera Ray'], ms.inputs[0]); g.L.new(am.outputs[0], ms.inputs[1]); g.L.new(bg.outputs[0], ms.inputs[2])
    g.L.new(ms.outputs[0], out.inputs['Surface'])
    return nt

def fog(center, half, col='#4a6aa0', density=.015, aniso=.2, emit=None, emit_s=0.):
    m, g, out = _fresh('fog')
    v = g.node('ShaderNodeVolumePrincipled', Color=col, Density=density, Anisotropy=aniso)
    if emit: g.put(v.inputs['Emission Color'], emit); v.inputs['Emission Strength'].default_value = emit_s
    g.L.new(v.outputs[0], out.inputs['Volume'])
    o = C.prim('cube', center, half, mat=m, name='fog'); o.visible_shadow = False
    return o

def post(bloom=.8, threshold=1., size=.6):
    """compositor bloom (EEVEE has no built-in bloom any more)."""
    sc = bpy.context.scene
    ng = bpy.data.node_groups.new('post', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); o = ng.nodes.new('NodeGroupOutput')
    gl.inputs['Type'].default_value = 'Bloom'
    gl.inputs['Threshold'].default_value = threshold; gl.inputs['Strength'].default_value = bloom
    try: gl.inputs['Size'].default_value = size
    except Exception: pass
    ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs[0], o.inputs[0])
    sc.compositing_node_group = ng
    try: sc.render.use_compositing = True
    except Exception: pass
    return ng

# ---------------------------------------------------------------- geometry helpers
def ink(o, thick=.012, col='#0a0710'):
    """inverted-hull outline with world-space thickness (compensates object scale; works on shared meshes)."""
    if o.type != 'MESH': return o
    im = C.ink_mat(col); mats = o.data.materials
    if im.name not in [m.name for m in mats if m]: mats.append(im)
    idx = [i for i, m in enumerate(mats) if m and m.name == im.name][0]
    sc = max(abs(v) for v in o.scale) or 1.
    s = o.modifiers.new('ink', 'SOLIDIFY'); s.thickness = -thick / sc; s.use_flip_normals = True
    s.offset = 1.; s.use_rim = False; s.material_offset = idx
    return o

def box(loc, size, mat, k=0., rot=(0, 0, 0), name='box'):
    o = C.prim('cube', loc, tuple(v / 2 for v in size), rot, mat=mat, name=name)
    return ink(o, k) if k else o

def cyl(loc, r, h, mat, k=0., rot=(0, 0, 0), v=16, name='cyl'):
    o = C.prim('cyl', loc, (r, r, h / 2), rot, mat=mat, name=name, vertices=v)
    return ink(o, k) if k else o

def proto(kind, mat=None, **kw):
    """mesh datablock to share between many objects (see inst)."""
    o = C.prim(kind, **kw); me = o.data; bpy.data.objects.remove(o)
    if mat: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = kind in ('sphere', 'ico', 'torus')
    return me

def inst(me, loc, scale=(1, 1, 1), rot=(0, 0, 0), k=0., name='i', shadow=True):
    o = bpy.data.objects.new(name, me); C.link(o)
    o.location = loc; o.scale = scale if hasattr(scale, '__len__') else (scale,) * 3; o.rotation_euler = rot
    o.visible_shadow = shadow
    return ink(o, k) if k else o

def lathe(loc, prof, mat, n=12, R=None, jit=0., zjit=0., k=0., rot=(0, 0, 0), name='lathe', smooth=False):
    """surface of revolution from [(radius, z), ...] bottom->top, optional per-vertex jitter (rocks, islands)."""
    R = R or random.Random(0); vs, fs = [], []
    for (r, z) in prof:
        for i in range(n):
            a = TAU * i / n; rr = r * (1 + R.uniform(-jit, jit)) if r > 0 else 0.
            vs.append((rr * math.cos(a), rr * math.sin(a), z + R.uniform(-zjit, zjit) * (r > 0)))
    for j in range(len(prof) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            fs.append((a, b, b + n, a + n))
    if prof[0][0] > 0: fs.append(tuple(reversed(range(n))))
    if prof[-1][0] > 0: fs.append(tuple(range((len(prof) - 1) * n, len(prof) * n)))
    o = C.new_mesh_obj(name, vs, fs, mat, smooth=smooth); o.location = loc; o.rotation_euler = rot
    return ink(o, k) if k else o

def frustum(loc, bw, bd, tw, td, h, mat, lift=0., k=0., rz=0., name='roof'):
    """curved temple-roof: wide upswept eaves at the bottom, concave sides, narrow top."""
    ring = [(1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1), (1, 0)]
    vs, fs, T = [], [], (0., .18, .45, 1.)
    for t in T:
        w = tw + (bw - tw) * (1 - t) ** 2; d = td + (bd - td) * (1 - t) ** 2
        for (x, y) in ring:
            corner = abs(x) + abs(y) == 2
            vs.append((x * w / 2, y * d / 2, t * h + (lift * (1 - t) ** 3 if corner else 0.)))
    for j in range(len(T) - 1):
        for i in range(8):
            a, b = j * 8 + i, j * 8 + (i + 1) % 8
            fs.append((a, b, b + 8, a + 8))
    fs.append(tuple(reversed(range(8)))); fs.append(tuple(range(24, 32)))
    o = C.new_mesh_obj(name, vs, fs, mat, smooth=False); o.location = loc; o.rotation_euler = (0, 0, rz)
    return ink(o, k) if k else o

def annulus(loc, r0, r1, mat, seg=128, rot=(0, 0, 0), name='ring'):
    vs, fs = [], []
    for i in range(seg):
        a = TAU * i / seg; vs += [(r0 * math.cos(a), r0 * math.sin(a), 0), (r1 * math.cos(a), r1 * math.sin(a), 0)]
    for i in range(seg):
        j = (i + 1) % seg; fs.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    o = C.new_mesh_obj(name, vs, fs, mat, smooth=False); o.location = loc; o.rotation_euler = rot
    return o

def ribbon(pts, widths, mat, face=(0, -1, 0), k=0., name='ribbon'):
    """flat strip through pts, widened across the view direction `face` (kelp, waterfalls, banners)."""
    vs, fs, F = [], [], Vector(face)
    for i, p in enumerate(pts):
        p = Vector(p); t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        sd = t.cross(F); sd = sd.normalized() if sd.length > 1e-6 else Vector((1, 0, 0))
        w = widths[i] if hasattr(widths, '__len__') else widths
        vs += [tuple(p - sd * w / 2), tuple(p + sd * w / 2)]
    for i in range(len(pts) - 1): fs.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    o = C.new_mesh_obj(name, vs, fs, mat, smooth=True)
    return ink(o, k) if k else o

def tube(pts, r, mat, name='cable'):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu); C.link(o); return o

def label(txt, loc, size, mat, rot=(R90, 0, 0), extrude=.02, name='txt'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = txt; cu.size = size; cu.extrude = extrude
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu); C.link(o); o.location = loc; o.rotation_euler = rot; return o

def rocks(R, n=4, jit=.28):
    out = []
    for i in range(n):
        me = proto('ico', subdivisions=1, radius=1.)
        for v in me.vertices: v.co *= 1 + R.uniform(-jit, jit)
        out.append(me)
    return out

def stand_in(pos=(0, 0, 0), yaw=0., h=1.7, col='#d6d2e4', name='stand_in', sit=False):
    """grey mannequin for scale (1.7 m), faces -y at yaw 0 (visor box marks the front)."""
    m = C.toon('standin', col, '#4a4266', .55, '#ffffff', .35)
    v = C.emissive('standin_v', '#ff3a6a', 4.)
    s = h / 1.7; parts = []; o = -.9 * s if sit else 0.
    if sit:
        for sd in (-1, 1):
            parts.append(C.prim('cyl', (sd * .1 * s, -.22 * s, .05 * s), (.07 * s, .07 * s, .22 * s), (R90, 0, 0), mat=m, vertices=10))
            parts.append(C.prim('cyl', (sd * .1 * s, -.44 * s, -.2 * s), (.065 * s, .065 * s, .22 * s), mat=m, vertices=10))
    parts.append(C.prim('sphere', (0, 0, 1.05 * s + o), (.2 * s, .13 * s, .34 * s), mat=m, segments=16, ring_count=10))
    parts.append(C.prim('sphere', (0, 0, 1.55 * s + o), (.11 * s, .12 * s, .13 * s), mat=m, segments=16, ring_count=10))
    parts.append(C.prim('cube', (0, -.105 * s, 1.57 * s + o), (.075 * s, .02 * s, .02 * s), mat=v))
    for sd in (-1, 1):
        if not sit: parts.append(C.prim('cyl', (sd * .1 * s, 0, .4 * s), (.07 * s, .07 * s, .42 * s), mat=m, vertices=10))
        parts.append(C.prim('cyl', (sd * .27 * s, 0, 1.02 * s + o), (.05 * s, .05 * s, .3 * s), (0, sd * .18, 0), mat=m, vertices=10))
    root = bpy.data.objects.new(name, None); C.link(root)
    for p in parts:
        for pg in p.data.polygons: pg.use_smooth = True
        ink(p, .012 * s); p.parent = root
    root.location = pos; root.rotation_euler = (0, 0, math.radians(yaw))
    return root

def _cam(loc, target, lens=28., roll=0.): return dict(loc=loc, target=target, lens=lens, roll=roll)
def _a(pos, yaw=0.): return dict(pos=pos, yaw=yaw)

def shoot(info, key, dof=None, fstop=2.8):
    """place (or move) the scene camera to one of the preset's suggested cameras."""
    c = info['cams'][key]; cam = bpy.context.scene.camera
    if cam is None: cam = C.camera(c['loc'], c['target'], c['lens'], c['roll'], dof, fstop)
    else: C.set_cam(cam, c['loc'], c['target'], c['lens'], c['roll'], dof)
    return cam

def _embers(R, n, box_min, box_max, col, strength=6., r=(.02, .06), name='ember'):
    me = proto('ico', C.emissive(name, col, strength), subdivisions=1, radius=1.)
    return [inst(me, tuple(R.uniform(a, b) for a, b in zip(box_min, box_max)), R.uniform(*r), name=name, shadow=False) for _ in range(n)]

# ---------------------------------------------------------------- screens (procedural UV content)
def screen_mat(kind='game', seed=0, strength=2.5, accent='#ff2a9a'):
    """'game' | 'chat' | 'dash' | 'eye' emissive screen content on a plane's UVs."""
    R = random.Random(seed)
    def b(g):
        u, v, _ = g.xyz(g.coords('UV'))
        scan = g.m('ADD', .82, g.m('MULTIPLY', g.m('GREATER_THAN', g.m('FRACT', g.m('MULTIPLY', v, 180.)), .5), .18))
        if kind == 'game':
            col = g.ramp(v, [(0, '#1a0a3a'), (.5, '#6a2a9a'), (.75, '#ff7a5a'), (1., '#ffd08a')]).outputs[0]
            nz = g.tex('Noise', g.vec(g.m('MULTIPLY', u, 3.), seed * .37, 0), Scale=1.5, Detail=4.).outputs[0]
            mtn = g.m('LESS_THAN', v, g.m('ADD', .18, g.m('MULTIPLY', nz, .35)))
            col = g.mix(mtn, col, '#140a28')
            gnd = g.m('LESS_THAN', v, .16); col = g.mix(gnd, col, '#2a1a4a')
            sun = g.m('LESS_THAN', g.length(g.vec(g.m('SUBTRACT', u, .7), g.m('MULTIPLY', g.m('SUBTRACT', v, .62), .56), 0)), .07)
            col = g.mix(sun, col, '#fff0c0')
            col = g.mix(g.rect(u, v, .04, .34, .9, .94), col, '#ff3a4a')
            col = g.mix(g.rect(u, v, .04, .22, .84, .87), col, '#3ad0ff')
            col = g.mix(g.rect(u, v, .82, .97, .7, .95), col, '#0a1020')
            col = g.mix(g.m('MULTIPLY', g.rect(u, v, .83, .96, .71, .94), g.m('GREATER_THAN', g.tex('Voronoi', g.vec(u, v, 0), Scale=30.).outputs['Distance'], .3)), col, '#2a6a5a')
            fig = g.rect(u, v, .46, .52, .16, .36); col = g.mix(fig, col, '#0a0614')
        elif kind == 'chat':
            row = g.m('FLOOR', g.m('MULTIPLY', v, 26.))
            wn = g.tex('WhiteNoise', g.vec(row, seed, 0), noise_dimensions='3D')
            ln = g.m('MULTIPLY', g.m('LESS_THAN', u, g.m('ADD', .25, g.m('MULTIPLY', wn.outputs[0], .7))),
                     g.m('GREATER_THAN', g.m('FRACT', g.m('MULTIPLY', v, 26.)), .35))
            ln = g.m('MULTIPLY', ln, g.m('GREATER_THAN', u, .05))
            name_c = g.ramp(wn.outputs[1] if len(wn.outputs) > 1 else wn.outputs[0],
                            [(0, '#ff5aa0'), (.33, '#5ae0ff'), (.66, '#ffd05a'), (1, '#8aff9a')], 'CONSTANT').outputs[0]
            txt = g.mix(g.m('LESS_THAN', u, .2), '#c8c8d8', name_c)
            col = g.mix(ln, '#0e0e18', txt)
            col = g.mix(g.rect(u, v, 0, 1, .92, 1), col, accent)
        elif kind == 'dash':
            bar = g.m('FLOOR', g.m('MULTIPLY', u, 14.))
            wn = g.tex('WhiteNoise', g.vec(bar, seed, 1), noise_dimensions='3D').outputs[0]
            hb = g.m('MULTIPLY', g.m('LESS_THAN', v, g.m('ADD', .08, g.m('MULTIPLY', wn, .5))), g.m('LESS_THAN', g.m('FRACT', g.m('MULTIPLY', u, 14.)), .7))
            col = g.mix(hb, '#0a0c18', g.ramp(u, [(0, '#3ad0ff'), (1, accent)]).outputs[0])
            wave = g.m('LESS_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', v, g.m('ADD', .78, g.m('MULTIPLY', g.m('SINE', g.m('MULTIPLY', u, 19.)), .08)))), .012)
            col = g.mix(wave, col, '#8aff9a')
            col = g.mix(g.rect(u, v, .62, .96, .6, .66), col, '#ff3a4a')
        else:  # 'eye'
            x = g.m('MULTIPLY', g.m('SUBTRACT', u, .5), 1.78); y = g.m('SUBTRACT', v, .5)
            d = g.length(g.vec(x, y, 0))
            lid = g.m('LESS_THAN', g.m('ABSOLUTE', y), g.m('MULTIPLY', .42, g.m('SUBTRACT', 1., g.m('POWER', g.m('ABSOLUTE', g.m('DIVIDE', x, .86)), 2.))))
            iris = g.ramp(g.m('DIVIDE', d, .36), [(0, '#fff2a0'), (.35, '#ffb02a'), (.8, '#ff2a12'), (.97, '#5a0008'), (1, '#3a0006')]).outputs[0]
            rays = g.m('GREATER_THAN', g.m('SINE', g.m('MULTIPLY', g.m('ARCTAN2', y, x), 40.)), .2)
            iris = g.mix(g.m('MULTIPLY', rays, .3), iris, '#ff6a2a')
            col = g.mix(g.m('LESS_THAN', d, .36), g.ramp(d, [(0, '#c01020'), (.6, '#3a0008')]).outputs[0], iris)
            pupil = g.m('LESS_THAN', g.m('ABSOLUTE', x), g.m('MULTIPLY', .06, g.m('SUBTRACT', 1., g.m('POWER', g.m('DIVIDE', y, .34), 2.))))
            col = g.mix(pupil, col, '#000000')
            col = g.mix(lid, '#07000a', col)
        return g.mix(1., col, g.vec(scan, scan, scan), 'MULTIPLY')
    return glow(f'scr_{kind}_{seed}', b, strength, additive=False)

def wall_screen_mat(palette=('#ff2a4a', '#2ae0ff', '#ff3ac0', '#e8f0ff', '#5a3aff', '#ff9a2a'), strength=3.):
    """one material for hundreds of monitors: per-object random colour, static, bars, scanlines, some dead."""
    def b(g):
        u, v, _ = g.xyz(g.coords('UV')); r = g.rand(); r2 = g.m('FRACT', g.m('MULTIPLY', r, 7.31)); r3 = g.m('FRACT', g.m('MULTIPLY', r, 13.7))
        base = g.ramp(r, [(i / len(palette), c) for i, c in enumerate(palette)], 'CONSTANT').outputs[0]
        stat = g.tex('WhiteNoise', g.vec(g.m('FLOOR', g.m('MULTIPLY', u, 90.)), g.m('FLOOR', g.m('MULTIPLY', v, 60.)), g.m('MULTIPLY', r, 99.)), noise_dimensions='3D').outputs[0]
        col = g.mix(g.m('MULTIPLY', g.m('LESS_THAN', r2, .35), .85), base, g.vec(stat, stat, stat), 'MULTIPLY')
        bars = g.ramp(g.m('FRACT', g.m('MULTIPLY', g.m('FLOOR', g.m('MULTIPLY', u, 7.)), .1428)), [(0, '#ffffff'), (.15, '#ffe02a'), (.3, '#2affff'), (.45, '#2aff4a'), (.6, '#ff2aff'), (.75, '#ff2a2a'), (.9, '#2a2aff')], 'CONSTANT').outputs[0]
        col = g.mix(g.m('MULTIPLY', g.m('GREATER_THAN', r2, .35), g.m('LESS_THAN', r2, .45)), col, bars)
        vign = g.m('SUBTRACT', 1., g.m('MULTIPLY', g.length(g.vec(g.m('SUBTRACT', u, .5), g.m('SUBTRACT', v, .5), 0)), 1.1))
        scan = g.m('ADD', .65, g.m('MULTIPLY', g.m('GREATER_THAN', g.m('FRACT', g.m('MULTIPLY', v, 40.)), .45), .35))
        k = g.m('MULTIPLY', g.m('MULTIPLY', vign, scan), g.m('ADD', .35, g.m('MULTIPLY', r3, 1.4)))
        k = g.m('MULTIPLY', k, g.m('LESS_THAN', r2, .9))
        return g.mix(1., col, g.vec(k, k, k), 'MULTIPLY')
    return glow('wall_screens', b, strength, additive=False)

# ---------------------------------------------------------------- shared materials
def _halo_mat(name, col, strength=2., r0=.0, power=2.):
    def b(g):
        d = g.length(g.coords('Object'))
        f = g.m('POWER', g.m('SUBTRACT', 1., g.m('MINIMUM', d, 1.)), power)
        return g.mix(f, '#000000', col)
    return glow(name, b, strength)

def _shaft_mat(name, col, strength=.35):
    def b(g):
        _, _, z = g.xyz(g.coords('Object'))
        f = g.ramp(g.m('ADD', g.m('MULTIPLY', z, .5), .5), [(0, '#000000'), (.35, '#ffffff'), (1, '#606060')]).outputs[0]
        e = g.m('POWER', g.m('SUBTRACT', 1., g.facing(.5)), 2.)
        return g.mix(1., g.mix(1., f, g.vec(e, e, e), 'MULTIPLY'), col, 'MULTIPLY')
    return glow(name, b, strength)

def grid_mat(name='grid', base='#f2f2f5', line='#22222c', cell=1., major=5, width=.02, fade=80., shade='#9a9ec0'):
    def b(g):
        x, y, _ = g.xyz(g.coords('Object'))
        def lines(c, w):
            def d(a):
                f = g.m('FRACT', g.m('DIVIDE', a, c)); return g.m('MINIMUM', f, g.m('SUBTRACT', 1., f))
            return g.m('LESS_THAN', g.m('MINIMUM', d(x), d(y)), w / c)
        ln = g.m('MAXIMUM', lines(cell, width * .5), lines(cell * major, width * 1.3))
        f = g.m('SUBTRACT', 1., g.m('DIVIDE', g.length(g.vec(x, y, 0)), fade), clamp=True)
        return g.mix(g.m('MULTIPLY', ln, f), base, line)
    return toon_proc(name, b, shade, .5, rim='#ffffff', rim_amt=.0)

# ================================================================= 1. red domain
def red_domain(seed=0, gates=5, tiers=3, moon=True, embers=160, **opts):
    """blood-red sky, black mirror lake, gate corridor to a colossal tiered shrine with a red sun-sigil."""
    R = random.Random(seed); objs = []
    sky([(0, '#030000'), (.47, '#1a0002'), (.5, '#7a0608'), (.515, '#ff3a1a'), (.56, '#c00a12'), (.7, '#4a0008'), (1, '#080000')],
        1., .3, stars=.0, nebula=[(0, '#000000'), (.55, '#000000'), (.7, '#5a0004'), (1, '#ff2a10')], neb_amt=.5, neb_scale=1.6)
    lake = C.prim('plane', (0, 60, 0), (1, 1, 1), mat=C.pbr('blood', '#1a0204', .06, .0), size=500); objs.append(lake)
    ring_m = C.emissive('rd_ring', '#ff3a20', 3.)
    for (x, y, rr) in ((-1, 0, 1.4), (1.3, 3.5, 1.8), (0, 1.6, 4.5), (0, 1.6, 7.5)):
        objs.append(annulus((x, y, .004), rr, rr + .03, ring_m, 96))
    stone = C.toon('rd_stone', '#2a1416', '#0a0204', .6, '#ff4a2a', .45)
    black = C.toon('rd_black', '#120608', '#050002', .5, '#ff3a2a', .55)
    red = C.toon('rd_red', '#8a0e12', '#2a0206', .6, '#ff7a4a', .4)
    lamp = C.emissive('rd_lamp', '#ff6a2a', 8.)
    # gate corridor (torii-like frames, some broken)
    for i in range(gates):
        y = 8 + i * 7.5; w = 9 + i * .6; hgt = 8 + i * .7
        tilt = R.uniform(-.06, .06) if R.random() < .5 else 0.
        root = bpy.data.objects.new('gate', None); C.link(root)
        for sd in (-1, 1):
            p = cyl((sd * w / 2, 0, hgt / 2), .45, hgt, red, .03, v=14); p.parent = root
            b = cyl((sd * w / 2, 0, .4), .65, .8, black, .03, v=14); b.parent = root
        for (z, ww, th, lf) in ((hgt - .6, w + 1.2, .55, 0.), (hgt + .5, w + 3.2, .7, .9)):
            bm = frustum((0, 0, z), ww, 1.1, ww - .2, .9, th, black if lf else red, lift=lf, k=.03); bm.parent = root
        tab = box((0, 0, hgt + .05), (1.2, .3, 1.), black, .03); tab.parent = root
        root.location = (0, y, 0); root.rotation_euler = (0, tilt, R.uniform(-.04, .04)); objs.append(root)
    # stone lanterns along the corridor
    for i in range(gates * 2):
        for sd in (-1, 1):
            y = 5 + i * 3.8; x = sd * (6.5 + R.uniform(-.4, .4))
            if y > 8 + gates * 7.5: continue
            objs.append(lathe((x, y, 0), [(.6, 0), (.6, .3), (.25, .35), (.2, 1.3), (.45, 1.35), (.45, 1.45)], stone, 8, R, k=.02))
            objs.append(box((x, y, 1.75), (.6, .6, .6), lamp))
            objs.append(frustum((x, y, 2.05), 1.3, 1.3, .2, .2, .6, black, lift=.15, k=.02))
            C.point((x, y - .5, 1.8), '#ff5a2a', 60, .2)
    # colossal shrine
    sy = 30 + gates * 7.5; S = opts.get('shrine_scale', 1.)
    z = 0.
    for (w, d, h) in ((60, 34, 2.), (48, 28, 2.), (38, 22, 2.)):
        objs.append(box((0, sy, z + h / 2), (w * S, d * S, h * S), stone, .06)); z += h * S
    for k in range(10):
        objs.append(box((0, sy - 17 * S - 4 + k * .4, k * .6 * S / 1.0), (10 * S, 1.6, .6 * S), stone, .03))
    w, d = 30 * S, 18 * S
    for t in range(tiers):
        hh = (9 - t * 1.5) * S
        for i in range(7):
            for sd in (-1, 1):
                x = (i - 3) / 3 * (w / 2 - 1)
                objs.append(cyl((x, sy + sd * d / 2, z + hh / 2), .7 * S, hh, red, .04, v=12))
        for j in range(1, 4):
            for sd in (-1, 1):
                objs.append(cyl((sd * (w / 2 - 1), sy - d / 2 + j * d / 4, z + hh / 2), .7 * S, hh, red, .04, v=12))
        objs.append(box((0, sy, z + hh / 2), (w - 3 * S, d - 3 * S, hh), black, .05))
        objs.append(box((0, sy - d / 2 + 1.4 * S, z + hh * .45), (w * .5, .3, hh * .7), C.emissive('rd_door', '#ff2a10', 2.5)))
        z += hh
        objs.append(frustum((0, sy, z), w + 9 * S, d + 9 * S, w * .55, d * .5, 5 * S, black, lift=3.2 * S, k=.08))
        for cx in (-1, 1):
            for cy in (-1, 1):
                h_ = cyl((cx * (w + 9 * S) / 2 * .98, sy + cy * (d + 9 * S) / 2 * .98, z + 3.2 * S - .6), .25 * S, 1.6 * S, lamp, v=8)
                C.point(h_.location, '#ff4a1a', 900 * S, .5); objs.append(h_)
                sp = C.prim('cone', (cx * (w + 10 * S) / 2, sy + cy * (d + 10 * S) / 2, z + 3.6 * S), (.5 * S, .5 * S, 2.4 * S),
                            (cy * -.7, cx * .7, 0), mat=stone, vertices=6); ink(sp, .03); objs.append(sp)
        z += 4 * S; w *= .72; d *= .72
    objs.append(cyl((0, sy, z + 6 * S), .5 * S, 12 * S, black, .04, v=10))
    for i in range(5):
        tr = C.prim('torus', (0, sy, z + 3 * S + i * 2 * S), (1, 1, 1), mat=red, major_radius=(2.2 - i * .3) * S, minor_radius=.25 * S)
        ink(tr, .03); objs.append(tr)
    # sky sigil: red sun disc with rings
    if moon:
        sc_ = 1.; cz = 70; cyy = sy + 120
        objs.append(cyl((0, cyy, cz), 34, .5, C.emissive('rd_sun', '#ff1a0c', 3.), rot=(R90, 0, 0), v=96))
        for (rr, th, st) in ((40, .7, 6.), (46, .35, 4.), (52, .25, 3.)):
            objs.append(annulus((0, cyy - 1, cz), rr, rr + th, C.emissive('rd_sig', '#ff4a2a', st), 192, rot=(R90, 0, 0)))
        halo = C.prim('plane', (0, cyy + 2, cz), (120, 120, 1), (R90, 0, 0), mat=_halo_mat('rd_halo', '#ff2a10', 1.2, power=2.5))
        halo.visible_shadow = False; objs.append(halo)
        for i in range(14):
            a = TAU * i / 14
            objs.append(box((math.cos(a) * 58, cyy - 1, cz + math.sin(a) * 58), (1.2, .3, 9), C.emissive('rd_tick', '#ff3a20', 3.), rot=(0, -a + R90, 0)))
    # floating rubble + embers
    rk = rocks(R)
    for i in range(70):
        me = R.choice(rk); s = R.uniform(.15, 1.6)
        objs.append(inst(me, (R.uniform(-30, 30), R.uniform(6, sy), R.uniform(2, 26)), (s, s * R.uniform(.6, 1.), s * R.uniform(.5, 1.)),
                         (R.random() * 3, R.random() * 3, R.random() * 3), .04))
    for o in rk: o.materials.append(black)
    objs += _embers(R, embers, (-12, -4, 0), (12, 40, 9), '#ff6a2a', 10.)
    lights = dict(key=C.sun((0, -.6, -.35), '#ff3a2a', 3.5), fill=C.sun((.3, .8, -.5), '#7a2a50', .8),
                  rim=C.point((0, 6, 3), '#ff4a2a', 500, .5))
    anchors = dict(hero=_a((-1, 0, 0), -15), rival=_a((1.3, 3.5, 0), 165), boss=_a((0, sy - 20, 6), 180))
    cams = dict(wide=_cam((0, -9, 1.5), (0, 22, 9), 24), low=_cam((2.6, -3.6, .3), (-.4, 26, 11), 18),
                hero=_cam((-2.2, -2.5, 1.6), (-.9, 0, 1.4), 40), top=_cam((6, -6, 9), (0, 6, 0), 24))
    return dict(name='red_domain', anchors=anchors, cams=cams, lights=lights, objs=objs, preview=('wide', 'low'))

# ================================================================= 2. black hole void
def black_hole(seed=0, radius=11., tilt=14., dist=75., height=24., debris=120, **opts):
    """starry void, black hole with accretion disc, photon ring and lensed arc; shattered floating slabs."""
    R = random.Random(seed); objs = []
    sky([(0, '#000000'), (1, '#020108')], 1., .4, stars=6., star_scale=300., star_size=.06,
        nebula=[(0, '#000000'), (.6, '#000000'), (.8, '#140a30'), (1, '#3a1a5a')], neb_amt=.6, neb_scale=1.4)
    H = Vector((0, dist, height)); rr = radius
    hole = C.prim('sphere', H, (rr, rr, rr), mat=C.emissive('bh_core', '#000000', 0.), segments=64, ring_count=32); objs.append(hole)
    def disc(g, r0, r1, dop=True):
        x, y, _ = g.xyz(g.coords('Object')); d = g.length(g.vec(x, y, 0))
        t = g.m('DIVIDE', g.m('SUBTRACT', d, r0), r1 - r0, clamp=True)
        col = g.ramp(t, [(0, '#ffffff'), (.06, '#fff0c0'), (.18, '#ffb050'), (.45, '#ff5a1a'), (.75, '#6a1030'), (1, '#000000')]).outputs[0]
        sw = g.tex('Wave', g.coords('Object'), wave_type='RINGS', Scale=.35, Distortion=6., Detail=4.).outputs[1]
        col = g.mix(.55, col, g.ramp(sw, [(0, '#404040'), (1, '#ffffff')]).outputs[0], 'MULTIPLY')
        if dop:
            k = g.m('ADD', 1.1, g.m('MULTIPLY', x, -.7 / r1)); col = g.mix(1., col, g.vec(k, k, k), 'MULTIPLY')
        return col
    dm = glow('bh_disc', lambda g: disc(g, rr * 1.15, rr * 4.4), 2.6)
    objs.append(annulus(H, rr * 1.15, rr * 4.4, dm, 256, rot=(math.radians(90 - tilt), 0, math.radians(8))))
    lm = glow('bh_lens', lambda g: disc(g, rr * 1.04, rr * 2.1, False), 2.)
    objs.append(annulus(H + Vector((0, 1.5, 0)), rr * 1.04, rr * 2.1, lm, 256, rot=(R90, 0, 0)))
    pr = C.prim('torus', H + Vector((0, -.2, 0)), (1, 1, 1), (R90, 0, 0), mat=C.emissive('bh_photon', '#fff4e0', 14.),
                major_radius=rr * 1.02, minor_radius=rr * .018, major_segments=160, minor_segments=8); objs.append(pr)
    halo = C.prim('plane', H + Vector((0, 3, 0)), (rr * 6, rr * 6, 1), (R90, 0, 0), mat=_halo_mat('bh_halo', '#ff7a3a', .35, power=3.))
    halo.visible_shadow = False; objs.append(halo)
    rock = C.toon('bh_rock', '#3a3448', '#0c0a16', .6, '#ffa060', .45)
    top = C.toon('bh_top', '#4a4258', '#141020', .6, '#ffb070', 0.)
    # main shattered platform
    for i, (cx, cy, cz, s) in enumerate([(0, 1.2, 0, 4.2), (-6, 5, -1.5, 2.2), (5.5, 7, .8, 2.), (-3.5, 12, 2.5, 1.6), (7, -1, -2.5, 1.3), (-8, -2, 1.5, 1.1), (2.5, 16, 4.5, 1.4)]):
        prof = [(s * .08, -s * 1.6), (s * .45, -s * 1.0), (s * .8, -s * .45), (s, -.15), (s * .98, 0)]
        b = lathe((cx, cy, cz), prof, rock, 9, R, jit=.18, zjit=.08, k=.035, rot=(R.uniform(-.06, .06) * (i > 0), R.uniform(-.06, .06) * (i > 0), R.random() * TAU))
        objs.append(b)
        objs.append(lathe((cx, cy, cz), [(s * .98, -.01), (s * .93, .06)], top, 9, R, jit=.05, k=.02, rot=b.rotation_euler))
    cr = C.emissive('bh_crack', '#ff8a3a', 5.)
    for i in range(9):
        a = R.random() * TAU; L_ = R.uniform(1.2, 3.6)
        objs.append(box((math.cos(a) * L_ / 2, 1.2 + math.sin(a) * L_ / 2, .065), (L_, .04, .01), cr, rot=(0, 0, a)))
    rk = rocks(R)
    for o in rk: o.materials.append(rock)
    M = Euler((math.radians(90 - tilt) - R90, 0, math.radians(8))).to_matrix()
    for i in range(debris):
        t = R.random(); a = t * TAU * 2.2 + R.uniform(-.3, .3)
        rad = rr * (5.5 - 4.2 * t) + R.uniform(-1, 1)
        p = H + M @ Vector((math.cos(a) * rad, math.sin(a) * rad, R.uniform(-.6, .6)))
        p = p.lerp(Vector((R.uniform(-10, 10), R.uniform(-4, 30), R.uniform(-6, 10))), (1 - t) ** 3 * .7)
        s = R.uniform(.08, .5) * (1.6 - t)
        objs.append(inst(R.choice(rk), p, (s, s * R.uniform(.5, 1), s * R.uniform(.4, 1)), (R.random() * 3, R.random() * 3, 0), .02))
    objs += _embers(R, 90, (-14, -6, -6), (14, 50, 20), '#ffc08a', 6., (.01, .04))
    lights = dict(key=C.sun((0, -1, -.25), '#ffa060', 2.6), fill=C.sun((.4, .7, -.4), '#4050a0', .8),
                  hole=C.point(tuple(H + Vector((0, -rr * 2, 0))), '#ff9a50', 12000, 3.))
    anchors = dict(hero=_a((-1, 0.4, 0), -10), rival=_a((1.4, 2.6, 0), 170), perch=_a((-3.5, 12, 2.5), 160))
    cams = dict(wide=_cam((0, -9, 2.4), (0, 40, 12), 24), low=_cam((-2.6, -3, .2), (1, 30, 14), 17),
                hero=_cam((1.8, -2.4, 1.5), (-.6, .6, 1.4), 40), back=_cam((0, 9, 2.5), (0, 0, 1), 26))
    return dict(name='black_hole', anchors=anchors, cams=cams, lights=lights, objs=objs, preview=('wide', 'low'))

# ================================================================= 3. white room
def white_room(seed=0, boxed=True, size=36., height=14., cell=1., props=True, **opts):
    """white infinite room (boxed=False) or giant box room with an ink grid on every surface."""
    R = random.Random(seed); objs = []
    sky([(0, '#e8e8ee'), (.5, '#f6f6fa'), (1, '#ffffff')], 1., .25)
    gm = grid_mat('wr_grid', cell=cell, fade=size * 1.2 if boxed else 70.)
    cy = size / 2 - 13 if boxed else 0.
    objs.append(C.prim('plane', (0, cy, 0), (1, 1, 1), mat=gm, size=size if boxed else 600))
    if boxed:
        wm = grid_mat('wr_wall', cell=cell, fade=size * 2.)
        for (loc, rot) in (((0, cy + size / 2, height / 2), (R90, 0, 0)), ((-size / 2, cy, height / 2), (R90, 0, R90)),
                           ((size / 2, cy, height / 2), (R90, 0, -R90)), ((0, cy - size / 2, height / 2), (-R90, 0, 0))):
            w = C.prim('plane', loc, (1, 1, 1), rot, mat=wm, size=1.); w.scale = (size, height, 1); objs.append(w)
        objs.append(C.prim('plane', (0, cy, height), (1, 1, 1), (math.pi, 0, 0), mat=wm, size=size))
        pm = C.emissive('wr_panel', '#ffffff', 3.)
        for i in range(-2, 3):
            for j in range(-2, 3):
                objs.append(box((i * 6, cy + j * 6, height - .02), (3.6, 3.6, .04), pm))
        for sd in (-1, 1):
            objs.append(box((sd * size / 2 + -sd * .02, cy + 6, 2.4), (.06, 2.2, 4.8), C.toon('wr_door', '#1a1a22', '#000000', .3)))
    if props:
        wht = C.toon('wr_obj', '#f4f4f8', '#8a8eb0', .5, '#ffffff', .2)
        blk = C.toon('wr_blk', '#16161e', '#000000', .3, '#8a8aff', .3)
        for i in range(10):
            s = R.uniform(.4, 2.2)
            p = (R.choice((-1, 1)) * R.uniform(3, 14), R.uniform(3, 24), R.uniform(1.5, 9))
            objs.append(box(p, (s, s, s), wht, .025, rot=(R.random(), R.random(), R.random())))
        for i in range(4):
            s = R.uniform(.5, 1.4)
            o = C.prim('sphere', (R.uniform(-12, 12), R.uniform(4, 22), R.uniform(3, 10)), (s, s, s), mat=blk, segments=24, ring_count=12)
            for pg in o.data.polygons: pg.use_smooth = True
            objs.append(ink(o, .025))
        mono = box((0, 20, 4.5), (2.2, .6, 9), blk, .04); objs.append(mono)
        objs.append(box((-6, 9, 1.4), (.15, .15, 2.8), blk, .02)); objs.append(box((-4.2, 9, 1.4), (.15, .15, 2.8), blk, .02))
        objs.append(box((-5.1, 9, 2.85), (1.95, .15, .15), blk, .02))
        objs.append(box((-5.1, 9.04, 1.4), (1.65, .02, 2.75), C.emissive('wr_portal', '#2a2a3a', 1.)))
        for i in range(5):
            objs.append(box((5 + i * .9, 6 + i * .4, i * .35 + .175), (.9, 2., .35 + i * .7), wht, .02))
    lights = dict(key=C.sun((-.35, .45, -.8), '#ffffff', 3.2, 4.), fill=C.sun((.5, -.5, -.6), '#c8d0ff', .5))
    anchors = dict(hero=_a((-1, 0, 0), -10), rival=_a((1.5, 4, 0), 170), far=_a((0, 16, 0), 180))
    cams = dict(wide=_cam((0, -9, 1.6), (0, 10, 3.4), 22), top=_cam((7, -7, 9), (0, 3, 0), 26),
                low=_cam((-1.8, -2.6, .25), (.5, 8, 3), 18), hero=_cam((1.6, -2.4, 1.55), (-.9, 0, 1.45), 42))
    return dict(name='white_room', anchors=anchors, cams=cams, lights=lights, objs=objs, preview=('wide', 'top'))

# ================================================================= 4. floating islands
def _island(c, r, depth, R, grass, rock, tree, trunk, trees=3, k=.03):
    out = []
    prof = [(r * .04, -depth), (r * .32, -depth * .72), (r * .62, -depth * .42), (r * .86, -depth * .16), (r, -.25), (r * .99, 0)]
    out.append(lathe(c, prof, rock, 12, R, jit=.14, zjit=.12, k=k, rot=(0, 0, R.random() * TAU)))
    out.append(lathe(c, [(r * 1.04, -.32), (r * 1.06, -.05), (r * .98, .06)], grass, 14, R, jit=.06, k=k * .8))
    for i in range(R.randint(1, 3)):
        a = R.random() * TAU; rr = r * R.uniform(.3, .75)
        out.append(lathe((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr, c[2] - depth * R.uniform(.2, .5)),
                         [(0, -depth * R.uniform(.4, .8)), (r * .18, 0)], rock, 6, R, jit=.2, k=k * .7))
    for i in range(trees):
        a = R.random() * TAU; rr = r * R.uniform(.2, .8); s = R.uniform(.7, 1.5) * min(1., r / 3)
        p = (c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr, c[2])
        out.append(cyl((p[0], p[1], p[2] + .6 * s), .1 * s, 1.2 * s, trunk, k * .6, v=6))
        for j in range(3):
            cn = C.prim('cone', (p[0], p[1], p[2] + (1.3 + j * .7) * s), ((.9 - j * .22) * s, (.9 - j * .22) * s, .7 * s), mat=tree, vertices=8)
            out.append(ink(cn, k * .6))
    return out

def sky_islands(seed=0, n=16, clouds=240, **opts):
    """moonlit floating islands above a cloud sea; plank bridge, waterfall, glowing crystals."""
    R = random.Random(seed); objs = []
    sky([(0, '#2a2a5a'), (.48, '#6a5a9a'), (.505, '#ffb0a0'), (.53, '#9a7ac0'), (.65, '#2a2a6a'), (1, '#060818')], 1., .35,
        stars=3., star_scale=260., star_size=.05)
    grass = C.toon('si_grass', '#3a8a7a', '#14304a', .6, '#c8e0ff', .5)
    rock = C.toon('si_rock', '#5a4a72', '#1a1232', .6, '#ffc0b0', .45)
    tree = C.toon('si_tree', '#1e5a5a', '#08203a', .6, '#a0d0ff', .45)
    trunk = C.toon('si_trunk', '#3a2a30', '#100810', .5)
    objs += _island((0, 1.5, 0), 6., 7., R, grass, rock, tree, trunk, trees=0)
    for (x, y, s_) in ((3.6, 5.2, 1.3), (4.6, 3.4, .9), (-4.4, 3.8, 1.1)):
        objs.append(cyl((x, y, .6 * s_), .1 * s_, 1.2 * s_, trunk, .02, v=6))
        for j in range(3):
            objs.append(ink(C.prim('cone', (x, y, (1.3 + j * .7) * s_), ((.9 - j * .22) * s_,) * 2 + (.7 * s_,), mat=tree, vertices=8), .02))
    spots = [(-9, 14, 3.5, 3.6), (10, 18, -2, 4.5), (-4, 34, 7, 3.), (14, 40, 9, 5.), (-18, 30, -4, 6.), (3, 60, 14, 7.)]
    while len(spots) < n:
        spots.append((R.uniform(-40, 40), R.uniform(20, 140), R.uniform(-6, 22), R.uniform(1.2, 7)))
    for (x, y, z, r) in spots[:n]:
        objs += _island((x, y, z), r, r * R.uniform(1., 1.6), R, grass, rock, tree, trunk, trees=R.randint(0, 4), k=.03 + .002 * abs(y))
    # ruin arch + crystals on the main island
    st = C.toon('si_stone', '#9a90b0', '#3a3060', .55, '#ffffff', .3)
    for sd in (-1, 1):
        objs.append(box((sd * 2.2, 4.5, 1.6), (.6, .6, 3.2), st, .025, rot=(0, 0, .1 * sd)))
    objs.append(box((0, 4.5, 3.4), (5.4, .7, .5), st, .025, rot=(0, .05, 0)))
    cm = C.emissive('si_crystal', '#6ae8ff', 6.)
    for i in range(6):
        a = R.random() * TAU; p = (math.cos(a) * R.uniform(2.5, 4.5), 1.5 + math.sin(a) * R.uniform(2.5, 4.5), 0)
        cn = C.prim('cone', p, (.18, .18, R.uniform(.4, 1.1)), (R.uniform(-.4, .4), R.uniform(-.4, .4), 0), mat=cm, vertices=5)
        objs.append(ink(cn, .015))
        C.point((p[0], p[1], .6), '#6ae8ff', 25, .2)
    # plank bridge to island 1
    a, b = Vector((-3.6, 5.2, -.05)), Vector((-7.2, 12.2, 3.45))
    plank = C.toon('si_plank', '#8a6a50', '#2a1a20', .55)
    for i in range(22):
        t = i / 21; p = a.lerp(b, t); p.z -= math.sin(t * math.pi) * 1.2
        objs.append(box(tuple(p), (1.3, .35, .08), plank, .012, rot=(0, 0, math.atan2(b.x - a.x, b.y - a.y) * -1)))
    for sd in (-.65, .65):
        pts = []
        for i in range(12):
            t = i / 11; p = a.lerp(b, t); p.z += .9 - math.sin(t * math.pi) * 1.2; p.x += sd; pts.append(tuple(p))
        objs.append(tube(pts, .025, trunk))
    # waterfall off island 2
    wf = glow('si_fall', lambda g: g.mix(g.m('GREATER_THAN', g.tex('Wave', g.coords('UV'), wave_type='BANDS', bands_direction='X', Scale=7., Distortion=3., Detail=3.).outputs[1], .45),
                                          '#4a7aba', '#e8f8ff'), 1.6, additive=False)
    pts = [(10 + .0, 18 - 4.6, -2 - t * t * 1.0 * 30 / 30 - t * 18) for t in [i / 10 for i in range(11)]]
    objs.append(ribbon(pts, [1.2 + i * .25 for i in range(11)], wf, k=.0))
    # cloud sea + mid clouds
    cloud = C.toon('si_cloud', '#eae6ff', '#6a5aa8', .55, '#ffd0c0', .5, split=.55)
    cme = proto('ico', cloud, subdivisions=3, radius=1.)
    for i in range(clouds):
        x, y = R.uniform(-90, 90), R.uniform(-15, 200)
        for j in range(R.randint(2, 4)):
            s = R.uniform(3, 7) * (1 + y / 160)
            objs.append(inst(cme, (x + R.uniform(-4, 4), y + R.uniform(-3, 3), -16 - R.uniform(0, 3) + j * .6), (s * 1.4, s, s * .55), k=.04 + y * .0006))
    for i in range(18):
        x, y, z = R.uniform(-30, 30), R.uniform(10, 80), R.uniform(-3, 18)
        for j in range(3):
            s = R.uniform(1., 2.2)
            objs.append(inst(cme, (x + j * s * 1.2, y, z + R.uniform(-.3, .3)), (s * 1.3, s * .8, s * .45), k=.025))
    moon = C.prim('sphere', (-40, 220, 70), (16, 16, 16), mat=C.emissive('si_moon', '#f0f4ff', 4.), segments=48, ring_count=24); objs.append(moon)
    h = C.prim('plane', (-40, 224, 70), (70, 70, 1), (R90, 0, 0), mat=_halo_mat('si_halo', '#a0b8ff', 1., power=3.)); h.visible_shadow = False
    objs += _embers(R, 70, (-10, -3, 0), (10, 25, 8), '#a0f0ff', 5., (.015, .04))
    lights = dict(key=C.sun((.25, -.85, -.45), '#c0ccff', 2.6, 3.), rim=C.sun((0, -1, .05), '#ff9a8a', 1.4), fill=C.sun((-.4, .5, -.6), '#5a4aa0', .5))
    anchors = dict(hero=_a((-1, 0, 0), -10), rival=_a((1.4, 3., 0), 170), ledge=_a((-9, 14, 3.5), 200), bridge=_a((-5.4, 8.7, .9), 210))
    cams = dict(wide=_cam((0, -10, 3.2), (0, 26, 3), 22), edge=_cam((2.6, -4.8, .5), (-2, 16, 6), 18),
                hero=_cam((1.9, -2.6, 1.5), (-.8, 0, 1.45), 40), aerial=_cam((14, -14, 16), (0, 10, 0), 28))
    return dict(name='sky_islands', anchors=anchors, cams=cams, lights=lights, objs=objs, preview=('wide', 'edge'))

# ================================================================= 5. abyss (underwater void)
def abyss(seed=0, shafts=12, kelp=40, jellies=7, fogd=.018, **opts):
    """deep blue underwater void: rippled sand with caustics, ruins, kelp, light shafts, glowing jellies."""
    R = random.Random(seed); objs = []
    sky([(0, '#000814'), (.5, '#032a50'), (.75, '#0a5a90'), (1, '#5ad0ff')], 1., .4)
    objs.append(fog((0, 30, 15), (90, 90, 25), '#2a7ab0', fogd, .3))
    def sand(g):
        w = g.tex('Wave', g.coords('Object'), wave_type='BANDS', bands_direction='X', Scale=.4, Distortion=5., Detail=2.).outputs[1]
        return g.ramp(w, [(0, '#2a5a78'), (.5, '#3a7090'), (1, '#4a8aa0')]).outputs[0]
    objs.append(C.prim('plane', (0, 40, 0), (1, 1, 1), mat=toon_proc('ab_sand', sand, '#0a2040', .6), size=400))
    def caus(g):
        vo = g.tex('Voronoi', g.coords('Object'), feature='DISTANCE_TO_EDGE', Scale=.6, Randomness=1.)
        l = g.m('LESS_THAN', vo.outputs['Distance'], .05)
        f = g.m('SUBTRACT', 1., g.m('DIVIDE', g.length(g.coords('Object')), 60.), clamp=True)
        return g.mix(g.m('MULTIPLY', l, f), '#000000', '#7ae8ff')
    c = C.prim('plane', (0, 20, .01), (1, 1, 1), mat=glow('ab_caus', caus, .8), size=160); c.visible_shadow = False; objs.append(c)
    rock = C.toon('ab_rock', '#2a4a6a', '#081a30', .6, '#7ae0ff', .5)
    stone = C.toon('ab_stone', '#6a8aa0', '#1a3050', .55, '#9ae8ff', .4)
    rk = rocks(R)
    for o in rk: o.materials.append(rock)
    for i in range(45):
        s = R.uniform(.4, 3.5); x = R.choice((-1, 1)) * R.uniform(3, 30)
        objs.append(inst(R.choice(rk), (x, R.uniform(-2, 70), s * .2), (s, s * R.uniform(.6, 1.2), s * R.uniform(.4, .9)), (0, 0, R.random() * 3), .03))
    # sunken colonnade
    for i in range(7):
        for sd in (-1, 1):
            y = 10 + i * 5; hgt = R.choice((7, 7, 4.5, 2.5, 6))
            objs.append(cyl((sd * 7, y, hgt / 2), .55, hgt, stone, .03, v=12))
            objs.append(box((sd * 7, y, .25), (1.6, 1.6, .5), stone, .03))
            if hgt == 7: objs.append(box((sd * 7, y, 7.2), (1.6, 1.6, .4), stone, .03))
    objs.append(cyl((-3, 6, .55), .55, 5, stone, .03, rot=(R90, 0, .6), v=12))
    objs.append(frustum((0, 48, 0), 14, 8, 9, 5, 2.5, stone, k=.04)); objs.append(box((0, 48, 6), (9, 5, 7), stone, .04))
    objs.append(box((0, 45.4, 4), (3, .2, 5), C.emissive('ab_door', '#4ae8ff', 3.)))
    # kelp
    km = C.toon('ab_kelp', '#2a8a6a', '#0a2a3a', .6, '#8affe0', .5)
    for i in range(kelp):
        x = R.choice((-1, 1)) * R.uniform(2.5, 22); y = R.uniform(1, 50); hgt = R.uniform(3, 11); ph = R.random() * TAU
        pts = [(x + math.sin(ph + t * 3) * .5 * t, y + math.cos(ph + t * 2) * .3 * t, t * hgt) for t in [j / 14 for j in range(15)]]
        objs.append(ribbon(pts, [.35 * (1 - .6 * j / 14) for j in range(15)], km, k=.012))
    # light shafts
    sm = _shaft_mat('ab_shaft', '#8ae8ff', .22)
    for i in range(shafts):
        x = R.uniform(-14, 14); y = R.uniform(2, 45); r = R.uniform(1.2, 3.5)
        o = C.prim('cone', (x, y, 18), (r, r, 18), (R.uniform(-.12, .12), R.uniform(-.12, .12), 0), mat=sm, vertices=24, radius1=1., radius2=.35)
        o.visible_shadow = False; objs.append(o)
    # jellies
    for i in range(jellies):
        col = R.choice(('#ff6ad0', '#6ae8ff', '#b08aff'))
        p = Vector((R.uniform(-8, 8), R.uniform(3, 30), R.uniform(3, 12))); s = R.uniform(.4, 1.)
        def jb(g, col=col):
            e = g.m('POWER', g.facing(.4), 1.5); return g.mix(g.m('ADD', .15, e), '#000000', col)
        bell = C.prim('sphere', tuple(p), (s, s, s * .65), mat=glow(f'ab_jelly{i}', jb, 4.), segments=24, ring_count=12)
        bell.visible_shadow = False; objs.append(bell)
        tm = C.emissive(f'ab_tent{i}', col, 2.5)
        for j in range(6):
            a = TAU * j / 6; base = p + Vector((math.cos(a) * s * .6, math.sin(a) * s * .6, 0))
            pts = [tuple(base + Vector((math.sin(t * 5 + j) * .15, 0, -t * s * 3))) for t in [q / 8 for q in range(9)]]
            objs.append(ribbon(pts, .04, tm))
        C.point(tuple(p), col, 80 * s, .3)
    # bubbles + fish school
    bm = glow('ab_bub', lambda g: g.mix(g.m('POWER', g.facing(.5), 3.), '#000000', '#e0ffff'), 3.)
    bme = proto('sphere', bm, segments=12, ring_count=6, radius=1.)
    for i in range(10):
        x, y = R.uniform(-6, 6), R.uniform(1, 25)
        for j in range(14):
            objs.append(inst(bme, (x + R.uniform(-.3, .3), y + R.uniform(-.3, .3), j * .7 + R.random()), R.uniform(.03, .12), shadow=False))
    fm = C.toon('ab_fish', '#0a2238', '#000a18', .4, '#6ad0ff', .5)
    fme = proto('cone', fm, vertices=6, radius1=1., depth=2.)
    for i in range(90):
        a = R.random() * TAU; rr = R.uniform(4, 9)
        p = (math.cos(a) * rr - 4, 32 + math.sin(a) * rr * .5, 14 + math.sin(a * 3) * 2 + R.uniform(-1, 1))
        objs.append(inst(fme, p, (.12, .12, .35), (R90, 0, a), shadow=False))
    lights = dict(key=C.sun((.15, .25, -1), '#9ae8ff', 2.4, 6.), rim=C.sun((0, -1, -.2), '#3a8aff', 1.2),
                  glow=C.point((-1, 1, 2.5), '#4ae8ff', 120, .3))
    anchors = dict(hero=_a((-1, 0, 0), -10), rival=_a((1.3, 3.5, 0), 170), gate=_a((0, 44, 0), 180))
    cams = dict(wide=_cam((0, -9, 2.2), (0, 14, 6), 24), up=_cam((1.6, -3.2, .3), (-.3, 8, 11), 17),
                hero=_cam((1.9, -2.5, 1.5), (-.9, 0, 1.4), 40), top=_cam((5, -6, 10), (0, 6, 0), 26))
    return dict(name='abyss', anchors=anchors, cams=cams, lights=lights, objs=objs, preview=('wide', 'up'))

# ================================================================= 6. streamer room
def streamer_room(seed=0, accent=('#ff2a9a', '#2ae0ff'), sign='LIVE', city=True, **opts):
    """night streaming studio: desk, 3+1 monitors with live content, gaming chair, RGB strips, foam wall,
    shelves, PC with glowing fans, window onto a night city."""
    R = random.Random(seed); objs = []; A, B = accent
    sky([(0, '#02030a'), (.5, '#0a1030'), (1, '#05081a')], 1., .3, stars=1.5, star_scale=200.)
    W, D, Hh = 6., 5., 2.8; y0 = -2.5
    def plank(g):
        x, y, _ = g.xyz(g.coords('Object'))
        row = g.m('FLOOR', g.m('MULTIPLY', x, 5.)); off = g.tex('WhiteNoise', g.vec(row, 0, 0), noise_dimensions='3D').outputs[0]
        seam = g.m('MAXIMUM', g.m('LESS_THAN', g.m('FRACT', g.m('MULTIPLY', x, 5.)), .03),
                   g.m('LESS_THAN', g.m('FRACT', g.m('ADD', g.m('MULTIPLY', y, .8), off)), .02))
        return g.mix(seam, g.ramp(off, [(0, '#2a1e22'), (1, '#3a2a2c')]).outputs[0], '#100a0e')
    objs.append(C.prim('plane', (0, 0, 0), (1, 1, 1), mat=toon_proc('sr_floor', plank, '#0a0618', .6), size=W))
    wallm = C.toon('sr_wall', '#2a2240', '#0a0818', .6, B, .15)
    objs.append(box((0, D / 2 + .05, Hh / 2), (W, .1, Hh), wallm))
    objs.append(box((W / 2 + .05, 0, Hh / 2), (.1, D, Hh), wallm))
    objs.append(box((0, 0, Hh + .05), (W, D, .1), C.toon('sr_ceil', '#141024', '#05040c', .5)))
    # left wall with window opening (x=-3), window y in [-.6, 1.6], z in [.9, 2.3]
    for (yc, ys, zc, zs) in ((-1.55, 1.9, Hh / 2, Hh), (2.05, .9, Hh / 2, Hh), (.5, 2.2, .45, .9), (.5, 2.2, 2.55, .5)):
        objs.append(box((-W / 2 - .05, yc, zc), (.1, ys, zs), wallm))
    fr = C.toon('sr_frame', '#0e0c16', '#000000', .4)
    for (yc, ys, zc, zs) in ((.5, 2.3, .9, .06), (.5, 2.3, 2.3, .06), (-.62, .06, 1.6, 1.45), (1.62, .06, 1.6, 1.45), (.5, .05, 1.6, 1.4)):
        objs.append(box((-W / 2, yc, zc), (.14, ys, zs), fr))
    if city:
        for i in range(14):
            bx = -W / 2 - R.uniform(8, 40); by = R.uniform(-25, 30); bh = R.uniform(8, 45)
            m = E.window_mat(f'sr_bld{i}', R.choice(['#14122a', '#1a1630', '#101626']), ('#ffcf8a', '#8adfff', B), R.uniform(.2, .5), R.randint(0, 99), 3.)
            objs.append(C.prim('cube', (bx, by, bh / 2 - 10), (R.uniform(2.5, 5), R.uniform(2.5, 5), bh / 2), mat=m))
        C.point((-W / 2 - 1, .5, 2.2), '#6a8aff', 60, 1.)
    # acoustic foam wall behind desk
    f1 = C.toon('sr_foam1', '#1a1430', '#05040c', .6, A, .3); f2 = C.toon('sr_foam2', '#2a1040', '#0a0414', .6, A, .3)
    fm = [proto('cube', f1, size=1.), proto('cube', f2, size=1.)]
    for i in range(10):
        for j in range(4):
            if 3 <= i <= 6 and j == 3: continue
            objs.append(inst(fm[(i + j) % 2], (-2.25 + i * .5, D / 2 - .03, .95 + j * .5), (.46, .06, .46), k=.008))
    objs.append(label(sign, (0, D / 2 - .06, 2.4), .34, C.emissive('sr_sign', '#ff2a3a', 9.), extrude=.015))
    objs.append(box((0, D / 2 - .03, 2.4), (1.2, .02, .5), C.toon('sr_signbg', '#08060c', '#000000', .3), .006))
    # LED strips
    for (loc, sz, col) in (((0, D / 2 - .05, Hh - .05), (W, .03, .03), A), ((-W / 2 + .05, 0, Hh - .05), (.03, D, .03), B),
                           ((W / 2 - .05, 0, Hh - .05), (.03, D, .03), A), ((0, D / 2 - .05, .05), (W, .03, .03), B)):
        objs.append(box(loc, sz, C.emissive('sr_led', col, 10.)))
    # desk
    dk = C.toon('sr_desk', '#16141e', '#05040a', .5, B, .25)
    objs.append(box((0, 1.85, .74), (2.6, .85, .05), dk, .012))
    for sx in (-1.22, 1.22):
        objs.append(box((sx, 1.85, .36), (.06, .75, .72), dk, .01))
    objs.append(box((0, 1.45, .7), (2.5, .02, .02), C.emissive('sr_deskled', A, 8.)))
    # monitors
    bez = C.toon('sr_bezel', '#0a0a10', '#000000', .4, '#ffffff', .2)
    def monitor(c, w, h, rz, kind, sd, vert=False):
        if vert: w, h = h, w
        root = bpy.data.objects.new('mon', None); C.link(root); root.location = c; root.rotation_euler = (0, 0, rz)
        ps = [box((0, 0, 0), (w + .04, .03, h + .04), bez, .008), box((0, .07, -h / 2 - .1), (.05, .04, .25), bez, .006),
              box((0, .07, -h / 2 - .22), (.3, .2, .02), bez, .006)]
        s = C.prim('plane', (0, -.017, 0), (w / 2, h / 2, 1), (R90, 0, 0), mat=screen_mat(kind, sd, 2.4, A)); ps.append(s)
        for p in ps: p.parent = root
        return root
    objs.append(monitor((0, 2.05, 1.12), 1.05, .6, 0, 'game', seed))
    objs.append(monitor((-1.0, 1.9, 1.06), .72, .42, -.45, 'chat', seed + 1))
    objs.append(monitor((1.0, 1.9, 1.06), .72, .42, .45, 'dash', seed + 2))
    objs.append(monitor((0, 2.12, 1.67), .62, .35, 0, 'chat', seed + 3))
    scr = C.point((0, 1.6, 1.1), '#a8c8ff', 60, kind='AREA', size=1.2); C.aim(scr, (0, .5, 1.))
    # keyboard + mouse + mic + headphones
    kb = box((0, 1.62, .78), (.48, .16, .025), dk, .006); objs.append(kb)
    objs.append(box((0, 1.62, .768), (.5, .18, .005), glow('sr_rgb', lambda g: g.ramp(g.xyz(g.coords('Object'))[0], [(0, '#ff2a2a'), (.25, '#ffd02a'), (.5, '#2aff6a'), (.75, '#2ad0ff'), (1, '#c02aff')]).outputs[0], 6., False)))
    objs.append(box((.5, 1.62, .77), (.42, .32, .005), C.toon('sr_pad', '#1a1a2a', '#000000', .4)))
    objs.append(C.prim('sphere', (.52, 1.6, .79), (.035, .06, .02), mat=dk, segments=12, ring_count=6))
    objs.append(cyl((-.75, 1.85, .95), .015, .4, dk, rot=(0, .4, 0), v=6)); objs.append(cyl((-.6, 1.6, 1.2), .015, .5, dk, rot=(.9, 0, 0), v=6))
    objs.append(ink(C.prim('cyl', (-.55, 1.38, 1.25), (.05, .05, .1), (.4, 0, 0), mat=C.toon('sr_mic', '#2a2a34', '#000000', .4, '#ffffff', .4), vertices=12), .006))
    objs.append(ink(C.prim('torus', (-.95, 1.65, .92), (1, 1, 1), (R90, 0, 0), mat=dk, major_radius=.1, minor_radius=.02), .005))
    # PC tower with fans
    pc = box((1.75, 1.9, .3), (.24, .5, .6), dk, .01); objs.append(pc)
    for k in range(3):
        objs.append(ink(C.prim('torus', (1.62, 1.75 + (k % 2) * .25, .15 + .2 * (k // 2) + .1), (1, 1, 1), (0, R90, 0),
                                mat=C.emissive('sr_fan', B if k % 2 else A, 8.), major_radius=.08, minor_radius=.012), .0))
    # gaming chair (faces +y; back toward the default camera)
    ch = C.toon('sr_chair', '#141018', '#040208', .5, A, .35); chA = C.toon('sr_chairA', '#c01a6a', '#3a0420', .5, '#ffffff', .2)
    cx, cy = 0, .85
    objs.append(box((cx, cy, .5), (.56, .52, .1), ch, .01))
    back = box((cx, cy - .28, 1.0), (.56, .1, .9), ch, .01, rot=(-.12, 0, 0)); objs.append(back)
    for sd in (-1, 1):
        objs.append(box((cx + sd * .2, cy - .3, 1.0), (.07, .11, .86), chA, .006, rot=(-.12, 0, 0)))
        objs.append(box((cx + sd * .31, cy, .66), (.06, .4, .05), ch, .006)); objs.append(box((cx + sd * .31, cy + .05, .58), (.04, .04, .16), ch))
    objs.append(box((cx, cy - .35, 1.5), (.36, .1, .18), chA, .008, rot=(-.12, 0, 0)))
    objs.append(cyl((cx, cy, .3), .04, .38, ch, v=10))
    for k in range(5):
        a = TAU * k / 5
        objs.append(box((cx + math.cos(a) * .17, cy + math.sin(a) * .17, .08), (.34, .05, .04), ch, .004, rot=(0, 0, a)))
        objs.append(C.prim('sphere', (cx + math.cos(a) * .33, cy + math.sin(a) * .33, .035), (.035, .035, .035), mat=ch, segments=8, ring_count=4))
    # shelves on the right wall
    sh = C.toon('sr_shelf', '#2a1e2a', '#0a0610', .5)
    for k, z in enumerate((1.1, 1.55, 2.0)):
        objs.append(box((W / 2 - .18, -.5, z), (.3, 1.6, .04), sh, .006))
        objs.append(box((W / 2 - .32, -.5, z - .03), (.02, 1.6, .015), C.emissive('sr_shled', B if k % 2 else A, 6.)))
        for j in range(5):
            y = -1.15 + j * .32 + R.uniform(-.04, .04); hh = R.uniform(.12, .3)
            col = R.choice(('#ff6a9a', '#6ae8ff', '#ffd06a', '#9a7aff', '#e8e8f0'))
            m = C.toon(f'sr_toy{col}', col, '#2a1a40', .55, '#ffffff', .3)
            if R.random() < .5: objs.append(box((W / 2 - .2, y, z + .02 + hh / 2), (.12, .09 if R.random() < .5 else .2, hh), m, .005))
            else: objs.append(ink(C.prim('sphere', (W / 2 - .2, y, z + .02 + hh * .4), (hh * .4,) * 3, mat=m, segments=12, ring_count=8), .005))
    # rug, plant, cup, cables
    objs.append(cyl((0, .7, .005), 1.3, .01, C.toon('sr_rug', '#2a1440', '#0a0418', .5, A, .2), v=48))
    objs.append(lathe((-1.35, 2.15, .77), [(.07, 0), (.09, .16)], C.toon('sr_pot', '#e8e0e0', '#5a4a6a', .5), 10, k=.004))
    lm = C.toon('sr_leaf', '#2a8a5a', '#082030', .55, B, .3)
    for k in range(7):
        a = TAU * k / 7
        objs.append(ribbon([(-1.35, 2.15, .9), (-1.35 + math.cos(a) * .12, 2.15 + math.sin(a) * .12, 1.05), (-1.35 + math.cos(a) * .2, 2.15 + math.sin(a) * .2, 1.0)], [.03, .07, .02], lm, k=.003))
    objs.append(cyl((.85, 1.55, .82), .04, .1, C.toon('sr_cup', '#ffffff', '#6a6aa0', .5), .004, v=12))
    cab = C.toon('sr_cable', '#08080c', '#000000', .3)
    for k in range(4):
        objs.append(tube([(R.uniform(-.8, .8), 2.2, .75), (R.uniform(-.5, .5), 2.25, .3), (R.uniform(-.8, .8), 2.1, .02), (R.uniform(.6, 1.6), 1.9, .02)], .008, cab))
    lights = dict(screen=scr, rgbA=C.point((-2.3, 2.1, 2.4), A, 160, .3), rgbB=C.point((2.4, -1., 2.3), B, 130, .3), top=C.point((0, -.5, 2.6), '#8a7aff', 60, .5),
                  under=C.point((0, 1.4, .5), A, 20, .2), moon=C.sun((.8, .2, -.4), '#5a70ff', .6))
    anchors = dict(seat=dict(pos=(cx, cy, .55), yaw=180, sit=True), stand=_a((-1.4, .2, 0), 30), door=_a((2., -1.6, 0), 140), guest=_a((1.3, .6, 0), 200))
    cams = dict(wide=_cam((2.55, -2.3, 1.55), (-.5, 1.7, 1.3), 16), side=_cam((1.95, 1.55, 1.2), (-.5, .5, 1.05), 18),
                shoulder=_cam((-.45, -.35, 1.45), (.1, 2.1, 1.1), 24), screen=_cam((0, 1.5, 1.15), (0, 2.05, 1.12), 32))
    return dict(name='streamer_room', anchors=anchors, cams=cams, lights=lights, objs=objs, preview=('wide', 'side'))

# ================================================================= 7. screen-wall monster lair
def screen_lair(seed=0, n=460, radius=17., span=115., eye=True, piles=70, hanging=16, **opts):
    """cavern of hundreds of glowing monitors in a towering bowl, giant eye screen, cable floor, piles."""
    R = random.Random(seed); objs = []
    sky([(0, '#000000'), (.5, '#06040c'), (1, '#000000')], 1., .3)
    objs.append(C.prim('plane', (0, 10, 0), (1, 1, 1), mat=C.pbr('sl_floor', '#07070b', .12, .0), size=200))
    objs.append(fog((0, 12, 12), (40, 40, 14), '#3a2a5a', .006, .4))
    sm = wall_screen_mat(); bz = C.toon('sl_bezel', '#121218', '#020204', .45, '#ff3a6a', .3)
    bme = proto('cube', bz, size=1.); pme = proto('plane', sm, size=1.)
    cy = 9.
    def mon(p, w, h, rot, k=.012):
        e = Euler(rot); nrm = e.to_matrix() @ Vector((0, -1, 0))
        objs.append(inst(bme, tuple(p), (w + .1, .25, h + .1), rot, k))
        objs.append(inst(pme, tuple(Vector(p) + nrm * .13), (w, h, 1), (rot[0] + R90, rot[1], rot[2]), shadow=False))
    count, z = 0, .5
    while count < n:
        rh = R.uniform(.9, 1.8); a = -math.radians(span)
        Rz = radius + z * .35
        while a < math.radians(span) and count < n:
            w = R.uniform(1., 2.6) * (1 + z * .03); h = min(rh, w * R.uniform(.55, .8))
            p = Vector((Rz * math.sin(a), cy + Rz * math.cos(a), z + h / 2)) + Vector((0, 0, R.uniform(-.08, .08)))
            if not (eye and abs(p.x) < 8.5 and 4 < p.z < 16):
                mon(p, w, h, (R.uniform(-.08, .08) - z * .012, R.uniform(-.05, .05), -a + R.uniform(-.08, .08)))
                count += 1
            a += (w + R.uniform(.05, .35)) / Rz
        z += rh + R.uniform(.05, .2)
    if eye:
        ec = Vector((0, cy + radius + 3.2, 10))
        objs.append(box(tuple(ec + Vector((0, .4, 0))), (17.4, .8, 10), bz, .04))
        s = C.prim('plane', tuple(ec + Vector((0, -.02, 0))), (8.3, 4.65, 1), (R90, 0, 0), mat=screen_mat('eye', seed, 5.)); objs.append(s)
        objs.append(box(tuple(ec + Vector((0, 0, -6.5))), (3, 1.5, 3), bz, .03))
        C.aim(C.point(tuple(ec + Vector((0, -3, 0))), '#ff2a1a', 6000, kind='AREA', size=10), (0, 0, 1))
    for i in range(piles):
        a = math.radians(R.uniform(-span, span)); rr = radius - R.uniform(.5, 4.5)
        w = R.uniform(.8, 2.); h = w * .6
        p = (rr * math.sin(a), cy + rr * math.cos(a), R.uniform(0, 1.4) + h * .35)
        mon(p, w, h, (R.uniform(-.9, .6), R.uniform(-.5, .5), -a + R.uniform(-.6, .6)))
    cab = C.toon('sl_cable', '#0a0a10', '#000000', .3, '#ff3a6a', .3)
    for i in range(hanging):
        sd = R.choice((-1, 1)); p = Vector((sd * R.uniform(3.5, 10), R.uniform(3, 14), R.uniform(3.5, 9)))
        w = R.uniform(.9, 1.8); mon(p, w, w * .6, (R.uniform(-.2, .2), R.uniform(-.3, .3), R.uniform(-.5, .5) - sd * .3))
        objs.append(tube([tuple(p + Vector((0, 0, w * .3))), tuple(p + Vector((R.uniform(-1, 1), 0, 6))), tuple(p + Vector((R.uniform(-2, 2), R.uniform(-1, 1), 25)))], .03, cab))
    for i in range(34):
        a = math.radians(R.uniform(-span, span)); s = Vector((radius * math.sin(a), cy + radius * math.cos(a), .05))
        e = Vector((R.uniform(-3, 3), R.uniform(-3, 6), .05)); pts = []
        for t in [j / 5 for j in range(6)]:
            q = s.lerp(e, t) + Vector((R.uniform(-1.5, 1.5), R.uniform(-1.5, 1.5), 0)) * math.sin(t * math.pi); q.z = .05; pts.append(tuple(q))
        objs.append(tube(pts, R.uniform(.03, .09), cab))
    objs += _embers(R, 120, (-12, -3, 0), (12, 25, 14), '#ff5a8a', 6., (.01, .035))
    lights = dict(key=C.point((-6, 6, 6), '#2ae0ff', 1500, 1.), key2=C.point((6, 7, 5), '#ff3ac0', 1500, 1.),
                  fill=C.sun((0, .7, -.7), '#3a2a6a', .6), rim=C.point((0, -4, 4), '#6a5aff', 300, .5))
    anchors = dict(hero=_a((-.6, 0, 0), 160), rival=_a((1.2, 3.2, 0), 190), boss=_a((0, 13, 0), 0))
    cams = dict(wide=_cam((0, -8.5, 1.6), (0, 14, 8), 20), low=_cam((-3, -2.4, .3), (1.6, 16, 10), 16),
                hero=_cam((1.6, -2.3, 1.5), (-.6, 0, 1.4), 40), top=_cam((0, -6, 14), (0, 10, 3), 22))
    return dict(name='screen_lair', anchors=anchors, cams=cams, lights=lights, objs=objs, preview=('wide', 'low'))

# ---------------------------------------------------------------- registry + preview
SETS = dict(red_domain=red_domain, black_hole=black_hole, white_room=white_room, sky_islands=sky_islands,
            abyss=abyss, streamer_room=streamer_room, screen_lair=screen_lair)

def build(name='red_domain', seed=0, **opts):
    return SETS[name](seed=seed, **opts)

def stage(W=1080, H=1920, samples=16, raytrace=True):
    """fresh scene (clears the material caches that would otherwise point at deleted datablocks)."""
    C._MATS.clear(); C.INK = None; _PROC.clear()
    sc = C.reset(W, H, samples)
    if raytrace:
        try: sc.eevee.use_raytracing = True
        except Exception: pass
    try: sc.eevee.volumetric_tile_size = '8'
    except Exception: pass
    return sc

def preview(name, out_dir='out/domain', W=540, H=960, samples=8, seed=0, figures=True, cams=None, bloom=.7, **opts):
    """render the preset's preview cameras with stand-in figures on the anchors; returns the PNG paths."""
    stage(W, H, samples)
    info = build(name, seed, **opts)
    if figures:
        for k, a in info['anchors'].items():
            if k in ('boss', 'perch', 'far', 'gate', 'ledge', 'bridge', 'door', 'guest'): continue
            stand_in(a['pos'], a['yaw'], name='fig_' + k, sit=a.get('sit', False))
    post(bloom)
    paths = []
    for key in (cams or info['preview']):
        shoot(info, key)
        p = os.path.join(out_dir, f'{name}_{key}.png'); C.render(p); paths.append(p)
    return paths
