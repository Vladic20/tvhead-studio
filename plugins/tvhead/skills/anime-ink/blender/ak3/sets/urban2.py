"""Urban / interior location presets (set 2) for the toon pipeline. Run inside Blender 5.2 (bpy).

Every preset is `build(seed=0, **opts) -> rig` and is fully procedural (no external assets):
    rig = dict(name, anchors={key: dict(loc, yaw)}, cams={key: dict(loc, target, lens, roll)},
               lights={key: [light objects]}, world=hex, objects=[...])
Helpers: `use_cam(rig, key)` sets the scene camera, `figure(loc, yaw)` drops a 1.7 m placeholder mannequin.

    PRESETS: subway, train, market, bridge, fortress, warehouse, rooftop, arena
    from ak3.sets import urban2 as U
    C.reset(1080, 1920, 16); rig = U.build('market', seed=2); U.use_cam(rig, 'street_low'); C.render('out/m.png')

Preview / contact-sheet frames: blender -b -P ak3/sets/urban2.py -- <preset|all> <out_dir> [W H samples]
"""
import bpy, bmesh, math, random, os, sys
from mathutils import Vector, Matrix, Euler

try:
    from .. import core as C, env as E
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from ak3 import core as C, env as E

R = math.radians

# ---------------------------------------------------------------- shared helpers

class Batch:
    """Merge many primitives into one mesh object (fast for steps, crowds, sleepers, railings)."""
    def __init__(s, name):
        s.name, s.bm, s.mats = name, bmesh.new(), []

    def _mi(s, mat):
        if mat not in s.mats: s.mats.append(mat)
        return s.mats.index(mat)

    def _tag(s, verts, mat):
        i = s._mi(mat)
        for f in {f for v in verts for f in v.link_faces}: f.material_index = i

    def cube(s, loc, half, mat, rot=(0, 0, 0)):
        M = Matrix.LocRotScale(Vector(loc), Euler(rot), Vector(half))
        s._tag(bmesh.ops.create_cube(s.bm, size=2., matrix=M)['verts'], mat)

    def cyl(s, loc, r, h, mat, rot=(0, 0, 0), seg=8, r2=None):
        M = Matrix.LocRotScale(Vector(loc), Euler(rot), Vector((1, 1, 1)))
        s._tag(bmesh.ops.create_cone(s.bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2,
                                     depth=h, matrix=M)['verts'], mat)

    def ball(s, loc, r, mat, scale=(1, 1, 1), seg=10):
        M = Matrix.LocRotScale(Vector(loc), Euler((0, 0, 0)), Vector(scale))
        s._tag(bmesh.ops.create_uvsphere(s.bm, u_segments=seg, v_segments=max(4, seg // 2), radius=r, matrix=M)['verts'], mat)

    def rod(s, a, b, r, mat, seg=6):
        a, b = Vector(a), Vector(b); d = b - a
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        M = Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4()
        s._tag(bmesh.ops.create_cone(s.bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d.length, matrix=M)['verts'], mat)

    def build(s, ink=0., smooth=False):
        me = bpy.data.meshes.new(s.name); s.bm.to_mesh(me); s.bm.free()
        o = bpy.data.objects.new(s.name, me); C.link(o)
        for m in s.mats: me.materials.append(m)
        if smooth:
            for p in me.polygons: p.use_smooth = True
        if ink: C.outline(o, ink)
        return o

def T(name, base, shade='#2a2050', amt=.55, rim='#ffffff', rim_amt=0., spec=0.):
    return C.toon(name, base, shade, amt, rim, rim_amt, spec)

def glow(loc, col, energy=150., radius=.2, shadow=False, kind='POINT', size=1., spot=None, target=None):
    o = C.point(loc, col, energy, radius, kind, size, spot)
    o.data.use_shadow = shadow
    if target is not None: C.aim(o, target)
    return o

def proc_mat(name, cols, kind='wave', scale=3., strength=3., mix=None):
    """Emissive procedural 'screen/poster' pattern (wave | magic | voronoi | bars | noise)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    tc = N.new('ShaderNodeTexCoord')
    if kind == 'wave':
        tx = N.new('ShaderNodeTexWave'); tx.inputs['Scale'].default_value = scale; tx.inputs['Distortion'].default_value = 4.
        fac = tx.outputs['Fac']
    elif kind == 'magic':
        tx = N.new('ShaderNodeTexMagic'); tx.inputs['Scale'].default_value = scale; fac = tx.outputs['Fac']
    elif kind == 'voronoi':
        tx = N.new('ShaderNodeTexVoronoi'); tx.inputs['Scale'].default_value = scale; fac = tx.outputs['Distance']
    elif kind == 'bars':
        tx = N.new('ShaderNodeTexWave'); tx.wave_type = 'BANDS'; tx.bands_direction = 'Z'
        tx.wave_profile = 'SAW'; tx.inputs['Scale'].default_value = scale; fac = tx.outputs['Fac']
    else:
        tx = N.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = scale; fac = tx.outputs['Fac']
    L.new(tc.outputs['Object'], tx.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
    el = cr.color_ramp.elements; el[0].color = C.hexc(cols[0]); el[1].color = C.hexc(cols[-1]); el[1].position = .7
    for k, c in enumerate(cols[1:-1]):
        e = el.new(.25 + .45 * (k + 1) / len(cols)); e.color = C.hexc(c)
    L.new(fac, cr.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = strength; L.new(cr.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    return m

def mesh_mat(name, col='#2a2c34', spacing=.12, wire=.12, strength=.6):
    """See-through chain-link / grating material (object space diamond grid)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    tc = N.new('ShaderNodeNewGeometry'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Position'], sp.inputs[0])
    def op(o, a, b=None, k=None):
        n = N.new('ShaderNodeMath'); n.operation = o; L.new(a, n.inputs[0])
        if b is not None: L.new(b, n.inputs[1])
        if k is not None: n.inputs[1].default_value = k
        return n.outputs[0]
    h = op('ADD', sp.outputs[0], sp.outputs[1])
    u = op('FRACT', op('MULTIPLY', op('ADD', h, sp.outputs[2]), k=1. / spacing))
    v = op('FRACT', op('MULTIPLY', op('SUBTRACT', h, sp.outputs[2]), k=1. / spacing))
    w = op('MAXIMUM', op('LESS_THAN', u, k=wire), op('LESS_THAN', v, k=wire))
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = C.hexc(col); em.inputs[1].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    L.new(w, mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])
    try: m.surface_render_method = 'DITHERED'
    except Exception: pass
    return m

def haze(loc, half, density=.02, col='#9ab0ff', aniso=.3):
    """Volumetric fog box: makes light shafts / spot beams visible in EEVEE."""
    o = C.prim('cube', loc, half, name='haze')
    m = bpy.data.materials.new('haze'); m.use_nodes = True
    N = m.node_tree.nodes
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    pv = N.new('ShaderNodeVolumePrincipled'); pv.inputs['Density'].default_value = density
    pv.inputs['Color'].default_value = C.hexc(col); pv.inputs['Anisotropy'].default_value = aniso
    m.node_tree.links.new(pv.outputs[0], out.inputs['Volume']); o.data.materials.append(m)
    o.visible_shadow = False
    return o

def sky(stops, strength=1.):
    """Gradient world: stops = [(height -1..1, hex), ...] by view-direction z."""
    w = bpy.context.scene.world; nt = w.node_tree; N = nt.nodes; L = nt.links
    bg = N['Background']; bg.inputs[1].default_value = strength
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sp.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1.; mr.inputs[2].default_value = 1.
    L.new(sp.outputs[2], mr.inputs[0])
    cr = N.new('ShaderNodeValToRGB'); el = cr.color_ramp.elements
    el[0].position = (stops[0][0] + 1) / 2; el[0].color = C.hexc(stops[0][1])
    el[1].position = (stops[-1][0] + 1) / 2; el[1].color = C.hexc(stops[-1][1])
    for z, c in stops[1:-1]:
        e = el.new((z + 1) / 2); e.color = C.hexc(c)
    L.new(mr.outputs[0], cr.inputs[0]); L.new(cr.outputs[0], bg.inputs[0])

def label(text, loc, rot=(R(90), 0, 0), size=.4, col='#ffffff', strength=3., extrude=.01, align='CENTER'):
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = text; cu.size = size; cu.extrude = extrude
    cu.align_x = align; cu.align_y = 'CENTER'
    o = bpy.data.objects.new('txt', cu); C.link(o); o.location = loc; o.rotation_euler = rot
    o.data.materials.append(C.emissive('txt', col, strength))
    return o

def figure(loc=(0, 0, 0), yaw=0., h=1.7, col='#d8d4e0', name='fig'):
    """Placeholder mannequin for scale (no character design)."""
    k = h / 1.7; b = Batch(name); m = T('fig', col, '#4a4070', .5, '#ffffff', .35)
    b.cyl((0, 0, 1.12 * k), .17 * k, .55 * k, m, seg=10, r2=.2 * k)
    b.ball((0, 0, 1.58 * k), .12 * k, m, (1, 1, 1.15), 12)
    for sd in (-1, 1):
        b.rod((sd * .09 * k, 0, .85 * k), (sd * .1 * k, 0, .05 * k), .065 * k, m)
        b.rod((sd * .22 * k, 0, 1.36 * k), (sd * .27 * k, -.02 * k, .82 * k), .045 * k, m)
    o = b.build(.008, True); o.location = loc; o.rotation_euler = (0, 0, R(yaw))
    return o

def _rig(name, world, anchors, cams, lights, objects=(), **extra):
    d = dict(name=name, world=world, anchors=anchors, cams=cams, lights=lights, objects=list(objects))
    d.update(extra); return d

def A(x, y, z, yaw=0.):
    return dict(loc=(x, y, z), yaw=yaw)

def Cm(loc, target, lens=24., roll=0.):
    return dict(loc=loc, target=target, lens=lens, roll=roll)

def use_cam(rig, key=None, dof=None):
    c = rig['cams'][key or next(iter(rig['cams']))]
    cam = bpy.context.scene.camera
    if cam is None: cam = C.camera(c['loc'], c['target'], c['lens'], c['roll'], dof)
    else: C.set_cam(cam, c['loc'], c['target'], c['lens'], c['roll'], dof)
    return cam

def _eevee(rt=True, vol_end=120., tile='8'):
    sc = bpy.context.scene
    for k, v in (('use_raytracing', rt), ('volumetric_end', vol_end), ('volumetric_tile_size', tile),
                 ('use_bloom', True), ('volumetric_samples', 48)):
        try: setattr(sc.eevee, k, v)
        except Exception: pass

def city_block(b, R_, x0, x1, y0, y1, hmin, hmax, wall_mats, step=(5, 9), roof=None, base=0.):
    """Grid of window-lit boxes between x0..x1, y0..y1 (into Batch b); returns list of roof-light points."""
    tops = []; x = x0
    while x < x1:
        w = R_.uniform(*step); y = y0
        while y < y1:
            d = R_.uniform(*step); hgt = R_.uniform(hmin, hmax)
            b.cube((x + w / 2, y + d / 2, base + hgt / 2), (w / 2 - .3, d / 2 - .3, hgt / 2), R_.choice(wall_mats))
            if roof and R_.random() < .5: b.cube((x + w / 2, y + d / 2, base + hgt + .6), (w / 5, d / 5, .6), roof)
            tops.append((x + w / 2, y + d / 2, base + hgt + 1.3)); y += d
        x += w
    return tops

def _windows(R_, n=5, warm=('#ffd28a', '#9adfff', '#ff9ad0'), walls=('#1a1a2c', '#22203a', '#18202e', '#2a2234'), density=(.25, .6), strength=3.):
    return [E.window_mat(f'win{R_.random():.4f}', R_.choice(walls), warm, R_.uniform(*density), strength,
                         nx=R_.uniform(.8, 1.4), nz=R_.uniform(.5, .8), seed=R_.randint(0, 999)) for _ in range(n)]

# ---------------------------------------------------------------- 1) subway platform at night

def subway(seed=0, length=48, train=True, name='KAGEHARA', **o):
    """Underground platform: tactile edge, tiled walls with posters, pillars, benches, vending machine,
    LED departure board, track bed with rails/sleepers, tunnel mouth with signal lights, optional parked train."""
    R_ = random.Random(seed); C.world('#05060a', .4); _eevee(vol_end=80)
    y0, y1 = -8, length
    conc = T('conc', '#8a8c96', '#2a2a48', .5); tile = T('tile', '#c8d2d8', '#4a5a78', .5, '#ffffff', .1)
    dark = T('dark', '#2a2c34', '#0c0c18', .6); yel = T('tact', '#f0c020', '#6a4810', .5)
    steel = T('steel', '#9aa0b0', '#303448', .5, '#ffffff', .3, .6); wood = T('sleeper', '#4a3a30', '#1a1018', .6)
    gravel = T('ballast', '#3a3838', '#121018', .6); red = T('pill', '#b8323a', '#40102a', .5)
    b = Batch('subway_static')
    b.cube((2.5, (y0 + y1) / 2, -.5), (2.7, (y1 - y0) / 2, .5), conc)          # platform x -0.2..5.2
    b.cube((.15, (y0 + y1) / 2, .005), (.3, (y1 - y0) / 2, .01), yel)           # tactile strip
    b.cube((-2.3, (y0 + y1) / 2, -1.2), (2.1, (y1 - y0) / 2 + 6, .1), gravel)   # track bed
    b.cube((-4.6, (y0 + y1) / 2, 1.2), (.2, (y1 - y0) / 2, 2.6), tile)          # far wall
    b.cube((5.4, (y0 + y1) / 2, 2.0), (.2, (y1 - y0) / 2, 2.2), tile)           # back wall
    b.cube((.4, (y0 + y1) / 2, 4.3), (5.2, (y1 - y0) / 2 + 6, .12), dark)       # ceiling
    for x in (-2.95, -1.5):
        b.cube((x, (y0 + y1) / 2 + 3, -.98), (.04, (y1 - y0) / 2 + 9, .08), steel)
    y = y0
    while y < y1 + 6:
        b.cube((-2.2, y, -1.07), (1.2, .12, .05), wood); y += .65
    # wall tile seams + posters on the far wall, pillars on the platform
    for yy in range(y0, y1, 2): b.cube((-4.38, yy, 1.2), (.01, .02, 2.6), dark)
    for yy in range(y0, y1): b.cube((2.9, yy, .003), (2.3, .012, .003), dark)
    for xx in (1.4, 2.6, 3.8): b.cube((xx, (y0 + y1) / 2, .003), (.012, (y1 - y0) / 2, .003), dark)
    for zz in (0, .9, 1.8, 2.7): b.cube((-4.38, (y0 + y1) / 2, zz), (.01, (y1 - y0) / 2, .015), dark)
    pals = [('#ff4a7a', '#ffd04a', '#2a1a5a'), ('#3ae0ff', '#1a2a6a', '#ffffff'), ('#ff9a3a', '#6a1a3a', '#ffe0a0'),
            ('#9a6aff', '#20103a', '#ff8ad0'), ('#3aff9a', '#0a3a3a', '#e0fff0')]
    for k, yy in enumerate(range(y0 + 3, y1 - 2, 7)):
        pm = proc_mat(f'ad{k}', R_.choice(pals), R_.choice(['wave', 'magic', 'voronoi']), R_.uniform(1.5, 4), .9)
        b.cube((-4.36, yy, 1.5), (.02, 1.3, .9), pm); b.cube((-4.37, yy, 1.5), (.02, 1.4, 1.0), dark)
    lamps = []
    for k, yy in enumerate(range(y0 + 2, y1, 6)):
        b.cube((2.6, yy, 2.1), (.32, .32, 2.1), red)
        b.cube((2.6, yy, 3.9), (.34, .34, .04), steel); b.cube((2.6, yy, .1), (.34, .34, .1), dark)
    for k, yy in enumerate(range(y0 + 1, y1, 4)):
        b.cube((-1.5, yy, 3.95), (.08, 1.4, .05), steel); b.cube((2.2, yy, 4.1), (.1, 1.5, .04), steel)
    fl = C.emissive('fluor', '#e8f4ff', 6.)
    for yy in range(y0 + 1, y1, 4):
        b.cube((-1.5, yy, 3.88), (.05, 1.3, .02), fl); b.cube((2.2, yy, 4.04), (.06, 1.4, .02), fl)
    for yy in range(y0 + 1, y1, 8):
        lamps.append(glow((.5, yy, 3.6), '#dbeeff', 140, .5, shadow=yy % 16 == 1, kind='AREA', size=2.5, target=(.5, yy, 0)))
    # benches, bins, vending machine, departure board, pillar signs
    for yy in range(y0 + 5, y1 - 2, 12):
        b.cube((4.7, yy, .45), (.25, 1.0, .04), wood); b.cube((4.95, yy, .75), (.03, 1.0, .25), wood)
        for s in (-.8, .8): b.cube((4.7, yy + s, .22), (.2, .04, .22), steel)
        b.cyl((4.8, yy + 2.0, .4), .2, .8, steel, seg=12)
    vm = C.emissive('vend', '#f4f8ff', 3.5)
    vy = y0 + 11
    b.cube((4.85, vy, 1.0), (.4, .55, 1.0), T('vbody', '#d03040', '#401028', .5)); b.cube((4.43, vy, 1.2), (.02, .45, .6), vm)
    for i in range(4):
        for j in range(3): b.cube((4.41, vy - .3 + j * .3, .95 + i * .18), (.02, .06, .07), T(f'can{i}{j}', R_.choice(['#3a7aff', '#ff7a3a', '#f0f0f0', '#3ad07a']), '#202040', .4))
    vlight = glow((4.0, vy, 1.2), '#e8f0ff', 120, .3)
    brd = C.emissive('led', '#ff9a2a', 4.)
    b.cube((1.0, y0 + 14, 3.5), (.06, 1.6, .35), dark)
    for i, row in enumerate(('21:47  LOCAL     2', '21:58  EXPRESS   3')):
        label(row, (.93, y0 + 14, 3.62 - i * .24), (R(90), 0, R(-90)), .16, '#ffa63a', 4., 0.)
    for yy in range(y0 + 2, y1, 12):
        b.cube((2.6, yy - .34, 2.6), (.3, .02, .18), C.emissive('sign', '#f4f4f0', 2.))
        label(name, (2.6, yy - .37, 2.6), (R(90), 0, 0), .16, '#1a2a6a', 1., 0.)
    b.cube((-4.33, (y0 + y1) / 2, 3.4), (.02, 1.8, .22), C.emissive('sign2', '#f4f4f0', 2.))
    label(name, (-4.30, (y0 + y1) / 2, 3.4), (R(90), 0, R(90)), .3, '#1a2a6a', 1., 0.)
    # tunnel mouth
    b.cube((-2.3, y1 + 6.2, 1.2), (2.4, .2, 3.1), dark)
    b.cube((-2.3, y1 + 6.0, .6), (1.8, .1, 1.7), C.emissive('void', '#000000', 0.))
    sig = []
    for k, (col, z) in enumerate((('#ff2a2a', 1.6), ('#2aff6a', 1.3))):
        b.ball((-4.1, y1 + 5.8, z), .07, C.emissive(f'sig{k}', col, 12.))
        sig.append(glow((-3.9, y1 + 5.4, z), col, 60, .1))
    for k in range(3):
        sig.append(glow((-2.3, y1 + 3 + k * 1.5, 2.6), '#ffb060', 40, .1))
    objs = [b.build(.02)]
    if train:
        tb = Batch('train'); bod = T('car', '#c8ccd4', '#3a4060', .5, '#9ad0ff', .3, .4)
        stripe = T('stripe', '#2a9a5a', '#0a3a2a', .5); win = C.emissive('trainwin', '#ffeccf', 1.2)
        ty0 = y0 + 18 if o.get('arriving') else y0 - 6
        tb.cube((-2.2, ty0 + 20, .6), (1.45, 20, 1.55), bod)
        tb.cube((-.74, ty0 + 20, .0), (.01, 20, .08), stripe); tb.cube((-.74, ty0 + 20, 1.95), (.01, 20, .04), stripe)
        for k in range(14):
            tb.cube((-.74, ty0 + 1.5 + k * 2.8, .95), (.012, 1.0, .45), win)
        lamps.append(glow((-1.2, ty0 + 18, 1.0), '#ffe6c0', 300, .4, kind='AREA', size=6, target=(1.5, ty0 + 18, 1.0)))
        objs.append(tb.build(.02))
    anchors = dict(edge=A(.9, 6, 0, 180), bench=A(4.3, y0 + 17, 0, 90), mid=A(1.8, 11, 0, 200), far=A(1.6, 20, 0, 180),
                   track=A(-2.2, 14, -1.1, 180))
    cams = dict(platform_low=Cm((1.5, -4, .55), (.4, 12, 1.7), 20), bench_diag=Cm((4.3, 1.2, .9), (-2.4, 14, 1.9), 19, 3),
                board=Cm((3.6, 1, 1.6), (.6, 8, 2.2), 28))
    return _rig('subway', '#05060a', anchors, cams, dict(fluor=lamps, vending=[vlight], tunnel=sig), objs)

# ---------------------------------------------------------------- 2) moving train car interior

def train(seed=0, length=18, speed=1., passing=True, **o):
    """Commuter car: longitudinal benches, poles, handrails with swaying straps, sliding doors, ad panels,
    route LCDs and a night city streaking past the windows (speed scales the streak length)."""
    R_ = random.Random(seed); C.world('#06081a', .6); _eevee(vol_end=60)
    hw, hh = 1.45, 2.35
    wall = T('carwall', '#d8dce0', '#4a5070', .5, '#ffffff', .15); floor = T('carfloor', '#5a5a64', '#1a1a2a', .6)
    seat = T('seat', '#2a5aa8', '#0e1a48', .6, '#8ac0ff', .2); steel = T('pole', '#c8ccd8', '#404860', .45, '#ffffff', .4, .8)
    dark = T('trim', '#30323c', '#0c0c18', .6); strap = T('strap', '#e8e8e8', '#5a5a70', .5)
    glass = C.pbr('glass', '#0a0c18', .02)
    b = Batch('car')
    L2 = length / 2
    b.cube((0, L2, -.05), (hw, L2, .05), floor); b.cube((0, L2, hh + .05), (hw, L2, .05), wall)
    b.cube((0, L2, .02), (.25, L2, .005), T('aisle', '#7a6a5a', '#2a1a2a', .5))
    doors = [length * k / 4 for k in (1, 2, 3)]
    for sd in (-1, 1):
        x = sd * hw
        b.cube((x, L2, .45), (.04, L2, .45), wall); b.cube((x, L2, 2.15), (.04, L2, .2), wall)    # below / above windows
        for yy in [0, *doors, length]:
            b.cube((x, yy, 1.4), (.05, .35, .55), wall)                                            # piers
        for i in range(4):
            ya, yb = [0, *doors, length][i] + .9, [0, *doors, length][i + 1] - .9
            ym, half = (ya + yb) / 2, (yb - ya) / 2
            b.cube((x * .99, ym, 1.4), (.01, half, .52), glass)
            b.cube((sd * (hw - .3), ym, .42), (.28, half, .07), seat); b.cube((sd * (hw - .08), ym, .72), (.06, half, .25), seat)
            b.cube((sd * (hw - .3), ym, .18), (.26, half, .17), dark)
            b.cube((sd * (hw - .2), ym, 1.98), (.16, half, .015), steel)                         # luggage rack
            # ad panels above windows
            pm = proc_mat(f'cad{sd}{i}', R_.choice([('#ffd04a', '#ff4a7a', '#ffffff'), ('#3ae0ff', '#ffffff', '#2a3a8a'),
                                                    ('#ff8a3a', '#ffe0b0', '#5a1a3a')]), R_.choice(['wave', 'magic']), 2.5, 1.4)
            for k in range(int(half // 1.1)):
                b.cube((sd * (hw - .09), ya + .6 + k * 1.1 + .5, 2.2), (.01, .45, .12), pm)
        for yy in doors:                                                                           # sliding doors
            for s in (-1, 1):
                b.cube((x * .995, yy + s * .33, 1.0), (.03, .32, 1.0), T('door', '#b8bcc8', '#3a4060', .5, '#ffffff', .2))
                b.cube((x * .985, yy + s * .33, 1.35), (.01, .22, .45), glass)
            b.cube((sd * (hw - .06), yy, 2.12), (.02, .3, .06), C.emissive('lcd', '#ff9a2a', 3.))
    # end walls with gangway window to next car
    for yy in (0, length):
        b.cube((0, yy, hh / 2), (hw, .05, hh / 2), wall)
        b.cube((0, yy + (.06 if yy else -.06), 1.35), (.35, .01, .45), C.emissive('nextcar', '#ffeccc', 1.8))
    # poles, handrails, straps
    sw = R(4) * speed
    for sd in (-1, 1):
        b.rod((sd * .75, 0, 1.92), (sd * .75, length, 1.92), .018, steel)
        for yy in [*doors]:
            for s in (-.75, .75): b.rod((sd * (hw - .62), yy + s, 0), (sd * (hw - .62), yy + s, hh), .02, steel)
        y = .7
        while y < length - .6:
            if all(abs(y - d) > .5 for d in doors):
                a = sw * math.sin(y * 1.7 + seed)
                tip = Vector((sd * .75, y + .28 * math.sin(a), 1.92 - .28 * math.cos(a)))
                b.rod((sd * .75, y, 1.92), tip, .012, strap)
                b.cube(tip - Vector((0, 0, .06)), (.012, .06, .06), strap, (a, 0, 0))
            y += .45
    # ceiling light troughs
    em = C.emissive('ceil', '#f2f8ff', 5.)
    for sd in (-1, 1): b.cube((sd * .45, L2, hh - .01), (.08, L2 - .4, .02), em)
    b.cube((0, L2, hh - .02), (.2, L2, .02), dark)
    car = b.build(.015)
    lights = [glow((0, y, hh - .2), '#eaf4ff', 140, .4, shadow=(i == 1), kind='AREA', size=1.6, target=(0, y, 0))
              for i, y in enumerate(range(2, length, 4))]
    # outside: night city streaking past (stretched emissive strips + passing light)
    ob = Batch('outside'); cols = ['#ffcf8a', '#8adfff', '#ff8ac0', '#ffffff', '#ffb060']
    for sd in (-1, 1):
        for _ in range(90):
            ln = R_.uniform(.8, 6) * speed
            ob.cube((sd * R_.uniform(4, 40), R_.uniform(-20, length + 20), R_.uniform(-2, 9)), (.02, ln, R_.uniform(.02, .12)),
                    C.emissive('streak', R_.choice(cols), R_.uniform(1.5, 6)))
        ob.cube((sd * 3.3, L2, -.2), (.4, L2 + 40, .05), T('rail_ext', '#2a2a30', '#0a0a14', .6))
        for _ in range(14):
            yy = R_.uniform(-20, length + 20); hgt = R_.uniform(4, 22); xx = sd * R_.uniform(14, 40)
            ob.cube((xx, yy, hgt / 2 - 3), (R_.uniform(2, 5), R_.uniform(3, 7), hgt / 2), T('silh', '#0e1022', '#05050e', .5))
    outside = ob.build()
    pl = []
    if passing:
        pl.append(glow((-4, length * .45, 1.6), '#ffb46a', 1200, .3, shadow=True))
        pl.append(glow((4, length * .7, 2.0), '#6ac0ff', 600, .3))
    anchors = dict(aisle=A(0, 4.5, 0, 180), seat_L=A(-1.15, 6.2, 0, -90), door=A(1.15, doors[1] - .2, 0, 120),
                   far=A(0, 11, 0, 180), strap=A(.6, 8, 0, 170))
    cams = dict(aisle_long=Cm((0, .5, 1.45), (0, 10, 1.25), 17), seat_low=Cm((-1.05, 2.4, .6), (.5, 8, 1.4), 20, 3),
                window=Cm((1.0, 5, 1.5), (-1.4, 8, 1.3), 24))
    return _rig('train', '#06081a', anchors, cams, dict(ceiling=lights, passing=pl), [car, outside], doors=doors)

# ---------------------------------------------------------------- 3) night market

def market(seed=0, length=36, width=5., rain=False, **o):
    """Narrow night market: two rows of food stalls (canopies, counters, grills, pots, bowls, crates, noren),
    paper lanterns on criss-crossing wires, 2–3 storey shophouses with balconies and signs, wet stone."""
    R_ = random.Random(seed); C.world('#0a0818', .5); _eevee(vol_end=60)
    hw = width / 2
    ground = C.pbr('wetstone', '#1a1418', .12 if rain else .3)
    b = Batch('market'); pole = T('mpole', '#3a2a22', '#120a10', .6); steel = T('mpot', '#a8acb8', '#303448', .5, '#ffffff', .3, .7)
    wood = T('mwood', '#7a4a2a', '#2a1018', .55); crate = T('crate', '#a8784a', '#3a2020', .55)
    cloths = ['#c83a3a', '#e8a03a', '#2a6ab0', '#e8e0d0', '#3a8a5a', '#8a3ab0']
    C.prim('plane', (0, length / 2, 0), (hw + 8, length / 2 + 12, 1), mat=ground)
    for yy in range(-8, length + 8, 1):
        b.cube((0, yy, .004), (hw, .01, .004), T('joint', '#0e0a10', '#050308', .5))
    lamp_pts, stall_lights = [], []
    walls = _windows(R_, 6, ('#ffcf8a', '#ffe8b0', '#ff9a5a'), ('#3a2a2a', '#2e2630', '#3a3028', '#2a2a36'), (.3, .7), 2.5)
    for sd in (-1, 1):
        y = -4
        while y < length:
            w = R_.uniform(2.4, 3.4); cy = y + w / 2; x = sd * (hw + .6)
            cl = T(f'cloth{R_.random():.3f}', R_.choice(cloths), '#3a1030', .5)
            b.cube((x, cy, .5), (.55, w / 2 - .15, .5), wood); b.cube((x, cy, 1.02), (.62, w / 2 - .1, .03), T('top', '#d8c8a8', '#5a4040', .5))
            for s in (-1, 1):
                b.rod((x - sd * .6, cy + s * (w / 2 - .15), 0), (x - sd * .6, cy + s * (w / 2 - .15), 2.3), .04, pole)
                b.rod((x + sd * .6, cy + s * (w / 2 - .15), 0), (x + sd * .6, cy + s * (w / 2 - .15), 2.6), .04, pole)
            b.cube((x, cy, 2.48), (.85, w / 2, .02), cl, (sd * R(-14), 0, 0) if False else (0, sd * R(14), 0))
            # canopy valance + noren strips
            for k in range(int(w / .5)):
                b.cube((x - sd * .78, cy - w / 2 + .25 + k * .5, 2.1), (.01, .22, .2), cl)
            # goods: pots, grills, bowls, skewers
            kind = R_.choice(['pot', 'grill', 'bowls', 'fruit'])
            for k in range(int(w / .8)):
                gy = cy - w / 2 + .5 + k * .8
                if kind == 'pot':
                    b.cyl((x, gy, 1.2), .22, .32, steel, seg=14); b.cyl((x, gy, 1.37), .23, .03, steel, seg=14)
                elif kind == 'grill':
                    b.cube((x, gy, 1.1), (.25, .35, .06), C.emissive('coal', '#ff5a1a', 5.))
                    for j in range(5): b.rod((x - .2, gy - .25 + j * .12, 1.2), (x + .2, gy - .25 + j * .12, 1.2), .008, T('skewer', '#c88a4a', '#4a2a18', .5))
                elif kind == 'bowls':
                    for j in range(3): b.cyl((x + R_.uniform(-.2, .2), gy + R_.uniform(-.2, .2), 1.08 + j * .06), .12, .06, T('bowl', '#f0ece0', '#6a6080', .5), seg=10, r2=.08)
                else:
                    for j in range(6): b.ball((x + R_.uniform(-.25, .25), gy + R_.uniform(-.25, .25), 1.12), .08,
                                              T(f'fr{j}', R_.choice(['#ff5a2a', '#f0c020', '#6ac040', '#c02a5a']), '#3a1030', .5), seg=8)
            for k in range(R_.randint(1, 3)):
                b.cube((x + sd * .2, cy + R_.uniform(-.6, .6), .18 + k * .32), (.3, .22, .15), crate)
            # stall bulb
            b.ball((x - sd * .2, cy, 2.2), .05, C.emissive('bulb', '#fff0c0', 20.))
            stall_lights.append(glow((x - sd * .3, cy, 2.1), '#ffc880', 90, .15, shadow=R_.random() < .25))
            # sign board on top
            if R_.random() < .6:
                sc_ = R_.choice(['#ff3a5a', '#ffd040', '#40e0ff', '#ffffff'])
                b.cube((x - sd * .9, cy, 2.85), (.04, min(.8, w / 2 - .3), .2), C.emissive('ssign', sc_, 2.5))
            y += w
        # shophouses behind the stalls
        y = -8
        while y < length + 6:
            w = R_.uniform(3.5, 6); hgt = R_.uniform(6, 10.5)
            b.cube((sd * (hw + 4), y + w / 2, hgt / 2), (2.6, w / 2 - .05, hgt / 2), R_.choice(walls))
            for z in range(4, int(hgt) - 1, 3):
                b.cube((sd * (hw + 1.3), y + w / 2, z), (.08, w / 2 - .3, .05), pole)
                b.cube((sd * (hw + 1.35), y + w / 2, z + .45), (.02, w / 2 - .3, .02), pole)
            if R_.random() < .7:
                vs = R_.uniform(1.5, 3.5)
                b.cube((sd * (hw + 1.2), y + w / 2, R_.uniform(4, hgt - 1)), (.06, .3, vs / 2),
                       C.emissive('vsign', R_.choice(['#ff3a6a', '#ffcf3a', '#3affc0', '#ff8a2a']), 3.5))
            y += w
    # lantern strings criss-crossing the lane
    lmats = [C.emissive('lan_r', '#ff4a2a', 4.), C.emissive('lan_o', '#ffa040', 4.), C.emissive('lan_w', '#ffe8b0', 3.5)]
    cap = T('lcap', '#1a1010', '#000000', .5)
    for k, yy in enumerate(range(0, length, 3)):
        a = Vector((-(hw + 1.3), yy, 4.2)); c = Vector((hw + 1.3, yy + 1.5, 4.2))
        n = 6
        for i in range(n + 1):
            t = i / n; p = a.lerp(c, t); p.z -= .5 * math.sin(math.pi * t)
            if i: b.rod(prev, p, .006, cap)
            prev = p.copy()
            if 0 < i < n:
                q = p - Vector((0, 0, .35))
                b.rod(p, q + Vector((0, 0, .2)), .004, cap)
                b.ball(q, .17, R_.choice(lmats), (1, 1, 1.25), 12)
                b.cyl(q + Vector((0, 0, .22)), .08, .04, cap, seg=10); b.cyl(q - Vector((0, 0, .22)), .08, .04, cap, seg=10)
        mid = a.lerp(c, .5); mid.z -= .9
        lamp_pts.append(glow(mid, '#ff8a3a', 160, .3, shadow=k % 3 == 0))
    # far end: arch gate and distant tower glow
    b.cube((0, length + 6, 4.8), (hw + 1.5, .25, .3), T('gate', '#b02a2a', '#3a0a1a', .5))
    for s in (-1, 1): b.cube((s * (hw + 1.2), length + 6, 2.4), (.2, .2, 2.4), T('gate', '#b02a2a', '#3a0a1a', .5))
    b.cube((0, length + 6.1, 4.4), (1.3, .05, .3), C.emissive('gsign', '#ffd070', 3.))
    b.cube((0, length + 60, 18), (4, 4, 18), _windows(R_, 1, ('#9adfff', '#ffffff'), ('#20203a',), (.5, .6), 2.)[0])
    objs = [b.build(.02)]
    if rain:
        rb = Batch('rain'); rm = C.emissive('rain', '#a8c0ff', .8)
        for _ in range(900): rb.cube((R_.uniform(-hw - 2, hw + 2), R_.uniform(-2, length), R_.uniform(0, 6)), (.003, .003, .14), rm, (R(8), 0, 0))
        objs.append(rb.build())
    sky([(-1, '#05040a'), (0, '#1a1030'), (.3, '#0a0a20'), (1, '#04040c')], 1.)
    anchors = dict(lane=A(0, 7, 0, 180), stall_L=A(-hw + .2, 10, 0, -90), stall_R=A(hw - .2, 13, 0, 90),
                   far=A(.4, 18, 0, 180), gate=A(0, length + 4, 0, 180))
    cams = dict(street_low=Cm((.4, -1, .5), (0, 12, 2.4), 18), over_stall=Cm((2.1, 2.5, 2.2), (-.6, 10, 1.4), 24, -3),
                high=Cm((0, -2, 5.5), (0, 14, 1.2), 22))
    return _rig('market', '#0a0818', anchors, cams, dict(lanterns=lamp_pts, stalls=stall_lights), objs)

# ---------------------------------------------------------------- 4) bridge over a river with city lights

def bridge(seed=0, span=70, deck_z=8., moon=True, **o):
    """Cable-stayed road bridge across a river (river runs along x), lamp-lit footpath, city on both banks,
    skyline with aviation lights, a second distant bridge, water with reflection streaks, moon."""
    R_ = random.Random(seed); _eevee(vol_end=400)
    sky([(-1, '#02030a'), (0, '#1a2050'), (.15, '#0e1438'), (1, '#03040e')], 1.)
    water = C.pbr('river', '#060a18', .04)
    C.prim('plane', (0, span / 2, -.2), (600, span / 2 + 2, 1), mat=water)
    b = Batch('bridge'); conc = T('bconc', '#7a7e8c', '#22243c', .5, '#9ab0ff', .15)
    steel = T('bsteel', '#c8ccd8', '#3a4060', .45, '#cfe0ff', .35, .5); asph = T('asph', '#2a2a32', '#0a0a14', .6)
    rail = T('brail', '#a0a8b8', '#303448', .5, '#ffffff', .3)
    y0, y1 = -30, span + 30; hw = 7.
    b.cube((0, (y0 + y1) / 2, deck_z - .4), (hw, (y1 - y0) / 2, .4), conc)
    b.cube((0, (y0 + y1) / 2, deck_z + .01), (hw - 2, (y1 - y0) / 2, .02), asph)
    for s in (-1, 1):
        b.cube((s * (hw - 1), (y0 + y1) / 2, deck_z + .08), (1., (y1 - y0) / 2, .08), conc)   # footpaths
        b.rod((s * hw, y0, deck_z + 1.1), (s * hw, y1, deck_z + 1.1), .04, rail)
        b.rod((s * hw, y0, deck_z + .6), (s * hw, y1, deck_z + .6), .02, rail)
        y = y0
        while y < y1: b.cube((s * hw, y, deck_z + .58), (.02, .02, .52), rail); y += .5
        for yy in range(int(y0), int(y1), 10):
            b.cube((s * (hw - .3), yy, deck_z + 3), (.06, .06, 3), steel)
            b.cube((s * (hw - .9), yy, deck_z + 6), (.6, .08, .05), steel)
            b.cube((s * (hw - 1.4), yy, deck_z + 5.92), (.25, .12, .04), C.emissive('blamp', '#fff0d0', 12.))
        for yy in range(0, span + 1, 2): b.cube((0, yy, deck_z + .02), (.06, .6, .01), C.emissive('mark', '#9a9aa0', .5))
    for yy in (span * .3, span * .7):                                          # piers + pylons + stay cables
        b.cube((0, yy, deck_z / 2 - .5), (hw * .5, 1.2, deck_z / 2), conc)
        top = Vector((0, yy, deck_z + 26))
        for s in (-1, 1):
            b.rod((s * (hw + .6), yy, deck_z - 3), top, .45, steel, 8)
            for k in range(1, 10):
                for dy in (-1, 1):
                    b.rod(top + Vector((s * .4, 0, -1 - k * .55)), (s * (hw - .2), yy + dy * k * 2.8, deck_z + .3), .05, steel)
        b.cube((0, yy, deck_z + 9), (4.4, .4, .35), steel)
        b.ball(top + Vector((0, 0, .5)), .35, C.emissive('avi', '#ff2a2a', 25.))
    # banks: embankment walls + city blocks
    cb = Batch('city'); walls = _windows(R_, 8)
    roof = T('roof', '#1a1a28', '#05050c', .5)
    for (ya, yb) in ((y0 - 10, -2), (span + 2, span + 140)):
        cb.cube((0, (ya + yb) / 2, 1.5), (600, (yb - ya) / 2, 1.8), T('bank', '#2a2a36', '#0a0a18', .5))
    tops = city_block(cb, R_, -300, 300, span + 8, span + 60, 6, 30, walls, (8, 16), roof)
    tops += city_block(cb, R_, -300, 300, span + 60, span + 160, 20, 90, walls, (12, 24), roof)
    tops += city_block(cb, R_, -300, 300, y0 - 80, y0 - 8, 6, 26, walls, (8, 16), roof)
    avi = C.emissive('avi2', '#ff3030', 20.)
    for t in tops:
        if t[2] > 50: cb.ball(t, .6, avi)
    # distant second bridge with string of lights
    for x in range(-400, 401, 6):
        cb.ball((x, span * .5 + (x > 0) * 0, 6.5 + 1.5 * math.cos(x / 40)), .3, C.emissive('dlamp', '#ffd890', 10.))
    cb.cube((0, span * .5, 5.8), (400, 2, .4), conc)
    for o_ in (cb, b): pass
    bridge_o = b.build(.03); city = cb.build()
    city.location.x = 0; bridge_o.location.x = 0
    # shift the far bridge off-axis: put it 260 m downstream (along x it already spans), raise it slightly
    # reflection streaks on water
    rs = Batch('refl')
    for t in R_.sample(tops, min(160, len(tops))):
        if abs(t[0]) < 40: continue
        col = R_.choice(['#ffcf8a', '#8adfff', '#ff8ac0', '#ffffff'])
        yy = span + 1 if t[1] > span else -1
        rs.cube((t[0] + R_.uniform(-3, 3), yy + (-1 if yy > 0 else 1) * R_.uniform(2, 20), -.15),
                (R_.uniform(.06, .3), R_.uniform(2, 10), .005), C.emissive('rs', col, R_.uniform(.5, 1.5)))
    for yy in range(int(y0), int(y1), 10):
        if 0 < yy < span:
            for s in (-1, 1): rs.cube((s * (hw + 1 + R_.uniform(0, 3)), yy + R_.uniform(-2, 2), -.15), (.15, 3, .005), C.emissive('rs2', '#fff0c0', 1.))
    refl = rs.build()
    lamps = [glow((s * (hw - 1.4), yy, deck_z + 5.6), '#ffe8c0', 500, .3, shadow=(abs(yy - 10) < 6)) for s in (-1, 1)
             for yy in range(-10, 50, 10)]
    moon_l = []
    if moon:
        C.prim('sphere', (-120, span + 400, 140), (18, 18, 18), mat=C.emissive('moon', '#eef0ff', 6.), segments=24, ring_count=12)
        moon_l.append(C.sun((.25, -.9, -.35), '#7a90d8', .8))
    anchors = dict(deck_mid=A(-1.5, 10, deck_z, 180), railing=A(hw - .5, 14, deck_z + .16, 90), far=A(0, 28, deck_z, 180),
                   path=A(-(hw - 1), 18, deck_z + .16, 160))
    cams = dict(deck_low=Cm((-2.4, -6, deck_z + .6), (.6, 22, deck_z + 5), 20), river_up=Cm((26, 6, 1.0), (0, 22, deck_z + 6), 20, 2),
                rail_over=Cm((hw - 2, 8, deck_z + 1.7), (60, 40, deck_z + 4), 24))
    return _rig('bridge', '#02030a', anchors, cams, dict(lamps=lamps, moon=moon_l), [bridge_o, city, refl])

# ---------------------------------------------------------------- 5) impossible fortress interior

def fortress(seed=0, levels=7, cells=5, fog=True, **o):
    """Original Escher-like castle interior: a bottomless lattice of lacquered timber platforms, sliding paper
    doors glowing warm on every side (some sideways / upside down), staircases in all directions, beams,
    hanging lanterns, fog swallowing the depth."""
    R_ = random.Random(seed); C.world('#1a0c1a', .8); _eevee(vol_end=120)
    lac = T('lacquer', '#8a1a22', '#2a0614', .55, '#ff9a6a', .2); beam = T('beam', '#2a1a16', '#0a0408', .6)
    plank = T('plank', '#8a6040', '#2a1420', .55); paper = C.emissive('shoji', '#ffd8a0', 1.6)
    paper2 = C.emissive('shoji2', '#ff9a5a', 1.3); gold = T('gold', '#e0b050', '#5a3010', .5, '#fff0b0', .3, .6)
    b = Batch('fortress'); s = 6.  # cell size
    def door(c, axis, flip=False, width=3.6, height=2.6):
        """sliding-door wall at centre c, facing axis 'x'|'y', sideways if flip."""
        n = 4
        for i in range(n):
            u = -width / 2 + width * (i + .5) / n
            if axis == 'y': loc = (c[0] + u, c[1], c[2]); half = (width / n / 2 - .03, .04, height / 2)
            else: loc = (c[0], c[1] + u, c[2]); half = (.04, width / n / 2 - .03, height / 2)
            if flip: half = (half[0], half[2], half[1]) if axis == 'x' else (half[2], half[1], half[0])
            b.cube(loc, half, R_.choice((paper, paper, paper2)))
        fh = (width / 2 + .1, .1, height / 2 + .1) if axis == 'y' else (.1, width / 2 + .1, height / 2 + .1)
        if flip: fh = (fh[0], fh[2], fh[1]) if axis == 'x' else (fh[2], fh[1], fh[0])
        for k in range(3):  # lattice frame
            d = [0, 0, 0]; d['xyz'.index(axis)] = 0
            b.cube((c[0], c[1], c[2] + (k - 1) * height / 2 * (0 if flip else 1)),
                   (fh[0], fh[1], .05) if not flip else (fh[0], .05, fh[2]) if axis == 'x' else (.05, fh[1], fh[2]), beam)
    def stairs(a, b_, w=1.6):
        a, b_ = Vector(a), Vector(b_); d = b_ - a; n = max(4, int(d.length / .35))
        side = d.cross(Vector((0, 0, 1)) if abs(d.normalized().z) < .95 else Vector((1, 0, 0))).normalized()
        up = side.cross(d).normalized()
        rot = Matrix((d.normalized(), side, up)).transposed().to_euler()
        for i in range(n):
            p = a + d * (i / n)
            b.cube(p, (d.length / n / 2 + .02, w / 2, .08), plank, rot)
        for sd in (-1, 1):
            b.rod(a + side * sd * w / 2 + up * .9, b_ + side * sd * w / 2 + up * .9, .04, lac)
            b.rod(a + side * sd * w / 2, b_ + side * sd * w / 2, .07, lac)
    plats = []
    for lv in range(-levels // 2, levels - levels // 2):
        for i in range(-cells // 2, cells - cells // 2):
            for j in range(-1, cells):
                hero = (i, j, lv) == (0, 0, 0)
                if not hero and (R_.random() > .42 or (i == 0 and j <= 1 and lv in (0, 1, 2)) or (i, j) == (0, -1)): continue
                c = Vector((i * s * 1.5, j * s * 1.5, lv * s * .9))
                plats.append(c)
                b.cube(c - Vector((0, 0, .15)), (s / 2, s / 2, .15), plank)
                b.cube(c - Vector((0, 0, .4)), (s / 2 + .1, s / 2 + .1, .1), beam)
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        b.cube(c + Vector((sx * (s / 2 - .2), sy * (s / 2 - .2), 1.6)), (.18, .18, 1.75 + R_.choice((0, 0, 3))), lac)
                b.cube(c + Vector((0, s / 2 - .2, 3.3)), (s / 2, .15, .15), beam); b.cube(c + Vector((0, -s / 2 + .2, 3.3)), (s / 2, .15, .15), beam)
                ax, sg = ('y', 1) if hero else (R_.choice('xy'), R_.choice((-1, 1)))
                off = Vector((0, sg * (s / 2 - .25), 0)) if ax == 'y' else Vector((sg * (s / 2 - .25), 0, 0))
                door(c + off + Vector((0, 0, 1.4)), ax)
                if not hero and R_.random() < .35:  # sideways door on a wall-plane (impossible gravity)
                    door(c + Vector((0, 0, 3.6)), 'x' if ax == 'y' else 'y', flip=True)
                if R_.random() < .5:
                    b.rod(c + Vector((1.5, 1.5, 3.4)), c + Vector((1.5, 1.5, 2.6)), .01, beam)
                    b.ball(c + Vector((1.5, 1.5, 2.4)), .22, C.emissive('flan', '#ffb050', 4.), (1, 1, 1.3), 12)
                if R_.random() < .3:  # roof eaves with gold caps
                    b.cube(c + Vector((0, 0, 3.6)), (s / 2 + .6, s / 2 + .6, .08), beam, (R(4), 0, 0))
                    b.ball(c + Vector((s / 2 + .5, s / 2 + .5, 3.6)), .14, gold)
    # stairs connecting platforms in all directions (some upside down / along walls)
    for k in range(len(plats) * 2):
        p, q = R_.sample(plats, 2)
        if 4 < (p - q).length < 16:
            ex = Vector((R_.uniform(-.4, .4), R_.uniform(-.4, .4), 0))
            stairs(p + Euler((0, 0, R(R_.choice((0, 90, 180, 270))))).to_matrix() @ Vector((s / 2 - 1, 0, 0)), q + ex, R_.uniform(1.2, 2.0))
    # endless stair ladders running up and down from the hero platform
    stairs((0, s / 2, 0), (0, s / 2 + 10, -9), 1.8); stairs((-s / 2, 0, 0), (-s / 2 - 9, 0, 9), 1.8)
    stairs((s / 2, -1, 0), (s / 2 + 12, -1, 18), 1.6); stairs((0, s * 1.3 + 2, 6), (0, s * 1.3 + 2 + 12, -14), 1.6)
    # upside-down platform overhead with doors hanging from it
    c = Vector((2, 4, 14)); b.cube(c, (s / 2, s / 2, .15), plank); door(c - Vector((0, s / 2 - .3, 1.4)), 'y')
    for sx in (-1, 1):
        for sy in (-1, 1): b.cube(c + Vector((sx * (s / 2 - .2), sy * (s / 2 - .2), -1.6)), (.18, .18, 1.6), lac)
    objs = [b.build(.03)]
    if fog:
        objs.append(haze((0, 6, 0), (80, 80, 50), .022, '#c8a0ff', .2))
    lights = [glow((0, 0, 3), '#ffb070', 600, .5, shadow=True),
              glow((-4, 10, -6), '#ff6a3a', 1800, 1., shadow=False), glow((6, 14, 12), '#ffd090', 1500, 1.),
              glow((0, 0, 30), '#9aa0ff', 6000, 2., kind='SPOT', spot=40, target=(0, 0, 0), shadow=True)]
    lights += [glow(p + Vector((0, 0, 2.5)), '#ffb060', 220, .4) for p in R_.sample(plats, min(10, len(plats)))]
    anchors = dict(landing=A(0, -.5, 0, 180), stair_top=A(-s / 2 - 2, 0, 2, -90), door=A(0, 2, 0, 0),
                   upside=dict(loc=(2, 4, 13.85), yaw=0, roll=180), lower=A(0, s / 2 + 5, -4.5, 180))
    cams = dict(up_shaft=Cm((-1.6, -4.5, .9), (1, 3, 12), 16), down_abyss=Cm((3.5, -3, 10), (0, 6, -10), 18, 8),
                level=Cm((0, -9, 1.6), (0, 4, 1.2), 22))
    return _rig('fortress', '#0c0610', anchors, cams, dict(key=lights[:1], fill=lights[1:]), objs)

# ---------------------------------------------------------------- 6) abandoned warehouse / factory

def warehouse(seed=0, length=36, width=22, height=12, time='night', **o):
    """Disused factory hall: steel portal frames + roof trusses, broken clerestory windows and skylights
    with volumetric light shafts, catwalk with stair, gantry crane and chains, crates, drums, pallets, puddles."""
    R_ = random.Random(seed); _eevee(vol_end=80, tile='4')
    night = time == 'night'
    C.world('#060814' if night else '#1a1410', .3)
    hw = width / 2
    conc = T('wfloor', '#6a6a70', '#20202e', .55); wall = T('wwall', '#5a5a62', '#1a1a2a', .55, '#9ab0ff', .1)
    rust = T('rust', '#7a4a30', '#2a1018', .55, '#ffb080', .2); steel = T('wsteel', '#4a4e5a', '#14141e', .55, '#9ab0ff', .25)
    crate = T('wcrate', '#8a6a44', '#2a1a1a', .55); drum = T('drum', '#2a5a8a', '#0a1a3a', .55, '#9ad0ff', .2, .4)
    drum2 = T('drum2', '#a83a2a', '#3a0a14', .55, '#ffb090', .2, .4); yel = T('wyel', '#e0b020', '#5a3a0a', .5)
    b = Batch('warehouse')
    b.cube((0, length / 2, -.1), (hw, length / 2, .1), conc)
    for s in (-1, 1):  # side walls with clerestory window openings
        b.cube((s * hw, length / 2, 3.5), (.2, length / 2, 3.5), wall)
        b.cube((s * hw, length / 2, height - .5), (.2, length / 2, .5), wall)
        for yy in range(2, length, 4):
            b.cube((s * hw, yy - 2, 8.5), (.2, .2, 1.5), wall)
            for k in range(3):  # window mullions
                b.cube((s * hw, yy - 1 + k * .7, 8.5), (.05, .03, 1.5), steel)
            b.cube((s * hw, yy, 8.5), (.05, 2, .03), steel)
            if R_.random() < .5: b.cube((s * hw, yy + R_.uniform(-1, 1), 8.5 + R_.uniform(-1, 1)), (.03, .5, .4), C.pbr('pane', '#30384a', .1))
    b.cube((0, length, height / 2), (hw, .2, height / 2), wall)
    b.cube((0, length - .1, 2.5), (3, .05, 2.5), T('rollup', '#7a7a82', '#22223a', .5))
    for k in range(25): b.cube((0, length - .16, .1 + k * .2), (3, .01, .02), steel)
    for yy in range(0, length + 1, 6):  # portal frames + trusses
        for s in (-1, 1): b.cube((s * (hw - .5), yy, height / 2), (.2, .3, height / 2), steel)
        b.cube((0, yy, height - .2), (hw, .2, .12), steel); b.cube((0, yy, height - 1.6), (hw, .15, .08), steel)
        for k in range(11):
            x0 = -hw + k * width / 11; x1 = x0 + width / 11
            b.rod((x0, yy, height - 1.6), (x1, yy, height - .2), .05, steel) if k % 2 else b.rod((x0, yy, height - .2), (x1, yy, height - 1.6), .05, steel)
    for yy in range(0, length, 6):  # roof with skylight gaps
        for x in range(int(-hw), int(hw), 4):
            if (yy // 6 + x // 4) % 3 == 1: continue
            b.cube((x + 2, yy + 3, height + .1), (2, 3, .1), T('wroof', '#2a2a32', '#0a0a14', .6))
    # catwalk along left wall + stair
    cz = 5.
    b.cube((-hw + 1.2, length / 2, cz), (1., length / 2 - 2, .06), steel)
    b.rod((-hw + 2.2, 2, cz + 1.), (-hw + 2.2, length - 2, cz + 1.), .03, yel)
    for yy in range(2, length - 1, 2):
        b.rod((-hw + 2.2, yy, cz), (-hw + 2.2, yy, cz + 1.), .025, yel); b.rod((-hw + 2.2, yy, cz), (-hw + 2.2, yy, 0), .06, steel)
    for i in range(16): b.cube((-hw + 3.2, 2 + i * .32, cz - (i + 1) * cz / 16), (.6, .16, .04), steel, (0, 0, 0))
    b.rod((-hw + 3.8, 2, cz + 1), (-hw + 3.8, 7.1, 1), .03, yel)
    # gantry crane beam + hanging chains with hook
    b.cube((0, length * .55, height - 2.4), (hw - .7, .35, .3), yel)
    b.cube((2, length * .55, height - 2.9), (.5, .5, .3), steel)
    for k in range(18): b.ball((2, length * .55, height - 3.3 - k * .28), .06, rust, (1, .5, 1.6), 6)
    b.cube((2, length * .55, height - 8.5), (.08, .2, .3), rust)
    for _ in range(4):
        x = R_.uniform(-hw + 3, hw - 2); yy = R_.uniform(4, length - 4)
        for k in range(R_.randint(6, 18)): b.ball((x, yy, height - .5 - k * .28), .05, rust, (1, .5, 1.6), 6)
    # props
    for _ in range(14):
        x, yy = R_.uniform(-hw + 4, hw - 2), R_.uniform(6, length - 3)
        if abs(x) < 2.5 and yy < 20: continue
        n = R_.randint(1, 3)
        for k in range(n):
            sz = R_.uniform(.5, .9); b.cube((x + R_.uniform(-.1, .1), yy, sz + k * 2 * sz * .98), (sz, sz, sz), crate, (0, 0, R_.uniform(-.3, .3)))
    for _ in range(18):
        x, yy = R_.uniform(-hw + 1, hw - 1), R_.uniform(3, length - 2)
        if abs(x) < 2.5 and yy < 20: continue
        if R_.random() < .2: b.cyl((x, yy, .3), .3, .9, R_.choice((drum, drum2)), (R(90), 0, R_.uniform(0, 6)), 14)
        else: b.cyl((x, yy, .45), .3, .9, R_.choice((drum, drum2)), seg=14)
    for _ in range(8):
        x, yy = R_.uniform(-hw + 1, hw - 1), R_.uniform(3, length - 2)
        for k in range(R_.randint(1, 5)): b.cube((x, yy, .07 + k * .15), (.6, .5, .06), crate, (0, 0, R_.uniform(-.2, .2)))
    for _ in range(40):  # debris
        b.cube((R_.uniform(-hw, hw), R_.uniform(0, length), .03), (R_.uniform(.05, .3), R_.uniform(.05, .3), .03), conc, (0, 0, R_.uniform(0, 3)))
    hall = b.build(.025)
    pud = Batch('puddles'); pm = C.pbr('puddle', '#0a0c14', .03)
    for _ in range(9):
        pud.cyl((R_.uniform(-hw + 2, hw - 2), R_.uniform(2, length - 4), .005), R_.uniform(.6, 2.2), .01, pm, seg=20)
    pud = pud.build(); pud.scale = (1, 1, 1)
    sun_dir = (.55, .25, -.55) if night else (.6, .3, -.5)
    key = C.sun(sun_dir, '#9ab8ff' if night else '#ffcf90', 10. if night else 12., .5)
    fill = [glow((0, length / 2, height - 3), '#4a5a8a' if night else '#a08060', 900, 2., kind='AREA', size=12, target=(0, length / 2, 0)),
            glow((hw - 3, length - 4, 3), '#ff9a40', 260, .2, shadow=True)]  # one warm work lamp
    b2 = Batch('worklamp'); b2.cube((hw - 3, length - 4, 1.4), (.04, .04, 1.4), steel); b2.cube((hw - 3, length - 4, 2.9), (.18, .12, .12), C.emissive('wl', '#ffc070', 10))
    objs = [hall, pud, b2.build(.02), haze((0, length / 2, height / 2), (hw, length / 2, height / 2), .035 if night else .03, '#ffffff', .5)]
    anchors = dict(center=A(0, 9, 0, 180), shaft=A(1.5, 14, 0, 200), crates=A(-4, 16, 0, 160), catwalk=A(-hw + 1.2, 12, cz + .06, 120),
                   door=A(0, length - 1.5, 0, 180))
    cams = dict(wide_low=Cm((1.5, -.5, .5), (-1, 16, 4.5), 18), catwalk_high=Cm((-hw + 1.4, 3, cz + 1.7), (2, 16, 0), 20, 6),
                hero_front=Cm((0, 4, 1.2), (0, 12, 1.4), 30))
    return _rig('warehouse', '#060814', anchors, cams, dict(key=[key], fill=fill), objs)

# ---------------------------------------------------------------- 7) school / hospital rooftop at sunset

def rooftop(seed=0, kind='school', **o):
    """Flat rooftop at sunset: tall chain-link fence on parapet, stair house with steel door, water tank on legs,
    AC units, pipes, bench; hospital variant adds a helipad. City, river glint, mountains, clouds, sun disc."""
    R_ = random.Random(seed); _eevee(vol_end=900)
    sky([(-1, '#2a1a3a'), (-.02, '#ff8a4a'), (.06, '#ff6a6a'), (.2, '#a05a9a'), (.45, '#3a3a7a'), (1, '#141a3a')], 1.)
    W, D = 26, 18
    floor = T('rfloor', '#b8a8a0', '#5a3a6a', .55, '#ffb080', .1); par = T('parapet', '#d8d0c8', '#6a4a7a', .5, '#ffc090', .3)
    steel = T('rsteel', '#8a8a98', '#3a2a5a', .5, '#ffc090', .3, .4); green = T('rgreen', '#5a8a6a', '#2a2a4a', .55, '#ffb080', .2)
    wall = T('rwall', '#e8e0d8', '#6a5080', .5, '#ffc090', .25)
    b = Batch('roof')
    b.cube((0, 0, -.15), (W / 2, D / 2, .15), floor)
    for x in range(-W // 2, W // 2, 2): b.cube((x, 0, .005), (.015, D / 2, .005), T('rgrout', '#7a6a6a', '#3a2a4a', .5))
    for y in range(-D // 2, D // 2, 2): b.cube((0, y, .005), (W / 2, .015, .005), T('rgrout', '#7a6a6a', '#3a2a4a', .5))
    b.cube((0, -D / 2 - 6, -10), (W / 2 + .3, 6, 10), wall)  # building below / behind (ground floors)
    for s in (-1, 1):
        b.cube((s * W / 2, 0, .3), (.15, D / 2, .3), par)
        b.cube((0, s * D / 2, .3), (W / 2, .15, .3), par)
    fence = mesh_mat('chainlink', '#4a4a5a', .14, .1, .5)
    fh = 3.2
    for s in (-1, 1):  # fence panels + posts
        C.prim('plane', (s * W / 2, 0, .6 + fh / 2), (D / 2, fh / 2, 1), (R(90), 0, R(90)), mat=fence)
        C.prim('plane', (0, s * D / 2, .6 + fh / 2), (W / 2, fh / 2, 1), (R(90), 0, 0), mat=fence)
        for y in range(-D // 2, D // 2 + 1, 2): b.rod((s * W / 2, y, .6), (s * W / 2, y, .6 + fh), .04, steel)
        for x in range(-W // 2, W // 2 + 1, 2): b.rod((x, s * D / 2, .6), (x, s * D / 2, .6 + fh), .04, steel)
        b.rod((s * W / 2, -D / 2, .6 + fh), (s * W / 2, D / 2, .6 + fh), .03, steel); b.rod((-W / 2, s * D / 2, .6 + fh), (W / 2, s * D / 2, .6 + fh), .03, steel)
        b.rod((s * W / 2, -D / 2, 1.6), (s * W / 2, D / 2, 1.6), .02, steel); b.rod((-W / 2, s * D / 2, 1.6), (W / 2, s * D / 2, 1.6), .02, steel)
    # stair house with door, light and small sign
    sx, sy = -W / 2 + 3, -D / 2 + 2.5
    b.cube((sx, sy, 1.5), (2.5, 2.2, 1.5), wall); b.cube((sx, sy, 3.05), (2.7, 2.4, .08), par)
    b.cube((sx + 1.2, sy + 2.21, 1.05), (.5, .02, 1.05), steel); b.cube((sx + .85, sy + 2.24, 1.0), (.03, .02, .1), T('knob', '#e0e0e0', '#5a5a7a', .4))
    b.cube((sx + 1.2, sy + 2.22, 2.4), (.18, .02, .1), C.emissive('exitsign', '#3aff7a', 3.))
    b.cube((sx - .5, sy + 2.22, 2.6), (.08, .1, .08), C.emissive('slamp', '#fff0d0', 8.))
    # water tank on legs + ladder
    tx, ty = W / 2 - 4, D / 2 - 4
    for ax in (-1, 1):
        for ay in (-1, 1): b.rod((tx + ax * 1.1, ty + ay * 1.1, 0), (tx + ax * 1.1, ty + ay * 1.1, 2.4), .07, steel)
    b.cube((tx, ty, 2.45), (1.3, 1.3, .06), steel); b.cyl((tx, ty, 3.6), 1.2, 2.2, wall, seg=24); b.cyl((tx, ty, 4.8), 1.25, .2, par, seg=24, r2=.4)
    for k in range(10): b.rod((tx - 1.2, ty - .25, .3 + k * .4), (tx - 1.2, ty + .25, .3 + k * .4), .015, steel)
    # AC units, pipes, bench, vents
    for k in range(R_.randint(3, 5)):
        x, y = R_.uniform(-2, W / 2 - 2), -D / 2 + 1.1
        b.cube((x, y, .45), (.5, .35, .45), wall); b.cyl((x, y - .36, .5), .3, .02, steel, (R(90), 0, 0), 16)
    for z in (.2, .45): b.rod((-W / 2 + .6, -D / 2 + .5, z), (W / 2 - .6, -D / 2 + .5, z), .06, green)
    b.rod((W / 2 - .6, -D / 2 + .5, .2), (W / 2 - .6, D / 2 - 5, .2), .06, green)
    b.cube((-2, D / 2 - 1.2, .42), (1.0, .25, .04), T('bench', '#a86a3a', '#4a2a3a', .5)); b.cube((-2, D / 2 - .97, .7), (1., .03, .22), T('bench', '#a86a3a', '#4a2a3a', .5))
    for s in (-.8, .8): b.cube((-2 + s, D / 2 - 1.2, .2), (.04, .22, .2), steel)
    for k in range(3): b.cyl((W / 2 - 2 - k * 1.5, -2, .35), .2, .7, steel, seg=12); b.cyl((W / 2 - 2 - k * 1.5, -2, .78), .3, .1, steel, seg=12, r2=.1)
    if kind == 'hospital':
        hp = C.emissive('helipad', '#f0f0f0', 1.2)
        b.cyl((3, 2, .01), 4.2, .02, T('pad', '#3a5a4a', '#1a1a3a', .55), seg=40); b.cyl((3, 2, .02), 4.0, .02, hp, seg=40); b.cyl((3, 2, .03), 3.8, .02, T('pad', '#3a5a4a', '#1a1a3a', .55), seg=40)
        for c in ((-.7, 0, .1, 1.2), (.7, 0, .1, 1.2), (0, 0, .7, .1)): b.cube((3 + c[0], 2 + c[1], .045), (c[2], c[3], .01), hp)
        for a in range(12): b.ball((3 + 4.4 * math.cos(a * math.pi / 6), 2 + 4.4 * math.sin(a * math.pi / 6), .05), .07, C.emissive('padl', '#3aff6a', 6.))
    roof = b.build(.025)
    # surroundings: city below, river, mountains, clouds, sun
    cb = Batch('rcity'); walls = [T(f'cw{i}', c, '#4a2a6a', .55, '#ffb070', .45) for i, c in enumerate(('#c8b0b8', '#a8a0b8', '#d0b8a8', '#9a9ab0'))]
    for (x0, x1, y0, y1) in ((-300, 300, D / 2 + 10, 300), (-300, -W / 2 - 10, -300, 300), (W / 2 + 10, 300, -300, 300)):
        city_block(cb, R_, x0, x1, y0, y1, 3, 22, walls, (10, 22), base=-25.)
    cb.cube((0, 200, -24), (800, 25, .2), C.emissive('riverglint', '#ffb070', 1.2))
    for k in range(14):
        x = -700 + k * 110 + R_.uniform(-30, 30)
        cb.cyl((x, 900 + R_.uniform(0, 300), -20), R_.uniform(120, 260), R_.uniform(60, 160), T('mtn', '#5a3a6a', '#3a2a5a', .4, '#ff9a6a', .3), seg=7, r2=8)
    cb.cube((0, -D / 2 - 6, -25), (800, 800, .5), T('rground', '#4a3a5a', '#2a1a3a', .5))
    for _ in range(18):
        cb.ball((R_.uniform(-600, 600), R_.uniform(500, 1500), R_.uniform(60, 260)), R_.uniform(30, 80),
                T('cloud', '#ffb8a0', '#8a5a9a', .5, '#fff0d0', .6), (R_.uniform(2, 4), 1, .35), 12)
    city = cb.build()
    C.prim('sphere', (-80, 1400, 95), (70, 70, 70), mat=C.emissive('sundisc', '#fff0c0', 8.), segments=32, ring_count=16)
    key = C.sun((.05, -.98, -.08), '#ff9a50', 5., 1.)
    fill = [C.sun((-.2, .5, -.8), '#6a6ab0', .8, 5.), glow((sx - .5, sy + 2.6, 2.5), '#fff0d0', 60, .1)]
    for f in fill[:1]: f.data.use_shadow = False
    anchors = dict(fence=A(-1.5, D / 2 - 1.5, 0, 0), center=A(1, 3, 0, 160), door=A(sx + 1.2, sy + 3, 0, 0),
                   tank=A(tx - 1.8, ty - 1.5, 0, 30), bench=A(-2, D / 2 - 1.1, .42, 180))
    cams = dict(silhouette=Cm((.5, -2, .55), (-1.2, 12, 2.8), 22), over_fence=Cm((-6, D / 2 - 2.5, 2.2), (-2, 60, -14), 22, -4),
                high=Cm((-7, -6, 6), (1, 6, 0), 20))
    return _rig('rooftop', '#2a1a3a', anchors, cams, dict(sun=[key], fill=fill), [roof, city], kind=kind)

# ---------------------------------------------------------------- 8) arena / tournament stage

def arena(seed=0, radius=9., rows=14, palette=None, **o):
    """Tournament arena: stepped round stage with LED edge, bowl of stands with crowd silhouettes and light sticks,
    giant screens on truss towers, lighting ring with coloured spot beams in haze, banners."""
    R_ = random.Random(seed); C.world('#04040a', .3); _eevee(vol_end=150, tile='8')
    pal = palette or R_.choice([('#3ae0ff', '#ff3aa0', '#ffd040'), ('#ff4a2a', '#ffb03a', '#ffffff'), ('#9a5aff', '#3affc0', '#ff5a9a')])
    stage = T('stage', '#2a2a36', '#0a0a14', .6, pal[0], .25); top = T('stagetop', '#4a4a5a', '#14142a', .55, pal[0], .2)
    steel = T('truss', '#5a5a68', '#14141e', .5, '#ffffff', .2); seat = T('seats', '#1a1a26', '#06060c', .6)
    crowd = T('crowd', '#0e0e16', '#020206', .6, pal[1], .5)
    b = Batch('arena'); sh = .9
    for k, (r, z) in enumerate(((radius + 1.2, .25), (radius + .6, .55), (radius, sh))):
        b.cyl((0, 0, z / 2), r, z, stage if k < 2 else top, seg=48)
    for a in range(48):
        t = a / 48 * math.tau
        b.cube(((radius + .02) * math.cos(t), (radius + .02) * math.sin(t), sh - .06), (.02, radius * math.pi / 48 - .03, .05),
               C.emissive('led', pal[a % 2], 6.), (0, 0, t))
    b.cyl((0, 0, sh + .003), radius * .55, .006, C.emissive('ring', pal[0], 1.5), seg=48); b.cyl((0, 0, sh + .006), radius * .53, .007, top, seg=48)
    b.cube((0, -radius - 3, .4), (1.2, 3, .02), top, (R(-8), 0, 0))  # entrance ramp
    # stands bowl + crowd
    cb = Batch('crowd'); stick = [C.emissive(f'stick{i}', c, 8.) for i, c in enumerate(pal)]
    r0 = radius + 6
    for row in range(rows):
        r = r0 + row * 1.1; z = 1. + row * .65
        b.cube((0, 0, 0), (0, 0, 0), seat) if False else None
        n = int(math.tau * r / .62)
        for i in range(n):
            t = i / n * math.tau
            if abs(math.atan2(math.sin(t + math.pi / 2), math.cos(t + math.pi / 2))) < .25: continue  # tunnel gap behind ramp
            p = Vector((r * math.cos(t), r * math.sin(t), z))
            if i % 3 == 0: b.cube(p - Vector((0, 0, .35)), (.55, .3, .35), seat, (0, 0, t))
            if R_.random() < .82:
                hgt = R_.uniform(.5, .7)
                cb.cube(p + Vector((0, 0, hgt / 2)), (.18, .12, hgt / 2), crowd, (0, 0, t))
                cb.ball(p + Vector((0, 0, hgt + .13)), .11, crowd, (1, 1, 1.1), 6)
                if R_.random() < .3:
                    cb.rod(p + Vector((0, 0, hgt * .8)), p + Vector((R_.uniform(-.1, .1), R_.uniform(-.1, .1), hgt + .55)), .03, R_.choice(stick), 4)
    b.cyl((0, 0, -.05), r0 + rows * 1.1 + 4, .1, T('afloor', '#14141c', '#050508', .6), seg=64)
    rt = r0 + rows * 1.1 + 2
    aw = T('awall', '#0a0a12', '#020206', .6); zt = 1 + rows * .65
    for k in range(64):
        t = k / 64 * math.tau
        b.cube(((rt + 1) * math.cos(t), (rt + 1) * math.sin(t), zt + 7), (.3, (rt + 1) * math.pi / 64 + .05, 7), aw, (0, 0, t))
    b.cyl((0, 0, zt + 14.2), rt + 1.5, .4, aw, seg=64)
    # screens on truss towers + banners
    scr = []
    for k, t in enumerate((math.pi / 2 + .7, math.pi / 2 - .7, math.pi / 2, -math.pi / 2 + .9, -math.pi / 2 - .9)):
        p = Vector(((r0 - 2) * math.cos(t), (r0 - 2) * math.sin(t), 0)); big = k == 2
        w, h = (7, 4) if big else (4, 2.4)
        z = 9. if big else 6.5
        for s in (-1, 1):
            q = p + Vector((-math.sin(t), math.cos(t), 0)) * s * (w / 2 + .2)
            for c in range(4):
                b.rod(q + Vector((math.cos(c * 1.57) * .2, math.sin(c * 1.57) * .2, 0)), q + Vector((math.cos(c * 1.57) * .2, math.sin(c * 1.57) * .2, z + h / 2)), .03, steel)
            for zz in range(0, int(z + h / 2), 1): b.rod(q + Vector((-.2, 0, zz)), q + Vector((.2, 0, zz + 1)), .02, steel)
        b.cube(p + Vector((0, 0, z)), (.15, w / 2 + .1, h / 2 + .1), steel, (0, 0, t))
        sm = proc_mat(f'screen{k}', (pal[0], '#ffffff', pal[1], pal[2]), R_.choice(['magic', 'wave', 'voronoi']), R_.uniform(1, 3), 3.)
        pn = p - Vector((math.cos(t), math.sin(t), 0)) * .17
        b.cube(pn + Vector((0, 0, z)), (.02, w / 2, h / 2), sm, (0, 0, t))
        scr.append(glow(pn - Vector((math.cos(t), math.sin(t), 0)) * 1.5 + Vector((0, 0, z)), pal[k % 3], 600 if big else 250, 1., kind='AREA', size=w,
                        target=(0, 0, 0)))
    for k in range(12):
        t = k / 12 * math.tau + .26; r = rt - .2
        b.cube((r * math.cos(t), r * math.sin(t), 1 + rows * .65 + 4), (.02, .9, 2.5), T(f'ban{k}', pal[k % 3], '#0a0a20', .5, '#ffffff', .2), (0, 0, t))
    # lighting ring + spots
    b.cyl((0, 0, 16), radius + 3, .5, steel, seg=48); b.cyl((0, 0, 16), radius + 2.3, .52, T('void', '#04040a', '#000000', .5), seg=48)
    spots = []
    for k in range(10):
        t = k / 10 * math.tau
        p = Vector(((radius + 2.7) * math.cos(t), (radius + 2.7) * math.sin(t), 15.6))
        b.cyl(p, .25, .5, steel, seg=10)
        tgt = Vector((R_.uniform(-3, 3), R_.uniform(-3, 3), sh)) if k % 2 else p * .2 + Vector((0, 0, -15))
        spots.append(glow(p - Vector((0, 0, .3)), pal[k % 3], 9000, .15, shadow=k < 3, kind='SPOT', spot=R_.uniform(10, 18), target=tgt))
    for k in range(4):  # crowd wash
        t = k / 4 * math.tau + .4
        spots.append(glow((r0 * math.cos(t), r0 * math.sin(t), 14), pal[(k + 1) % 3], 4000, .5, kind='SPOT', spot=60,
                          target=((r0 + 6) * math.cos(t), (r0 + 6) * math.sin(t), 4)))
    key = glow((0, -4, 14), '#ffffff', 5000, .3, shadow=True, kind='SPOT', spot=40, target=(0, 0, sh))
    objs = [b.build(.025), cb.build(), haze((0, 0, 10), (rt, rt, 10), .012, '#ffffff', .4)]
    anchors = dict(center=A(0, 0, sh, 180), corner_A=A(-3, 1.5, sh, -60), corner_B=A(3, 1.5, sh, 60), ramp=A(0, -radius - 4, 0, 0),
                   edge=A(0, -radius + 1, sh, 180))
    cams = dict(low_hero=Cm((1.2, -4.8, sh + .4), (0, 3, 3.4), 17, -3), crowd_wide=Cm((15.2, -22.3, 10.2), (0, 0, 2), 24),
                versus=Cm((-6.5, -2.5, 1.9), (3, 1.5, 1.6), 26))
    return _rig('arena', '#04040a', anchors, cams, dict(key=[key], spots=spots, screens=scr), objs, palette=pal)

PRESETS = dict(subway=subway, train=train, market=market, bridge=bridge, fortress=fortress,
               warehouse=warehouse, rooftop=rooftop, arena=arena)

def _purge_stale():
    """core caches materials across C.reset(); drop entries whose datablocks were freed."""
    def dead(m):
        try: m.name; return False
        except ReferenceError: return True
    for k in [k for k, m in C._MATS.items() if dead(m)]: del C._MATS[k]
    if C.INK is not None and dead(C.INK): C.INK = None

def build(preset='subway', seed=0, **opts):
    _purge_stale()
    return PRESETS[preset](seed=seed, **opts)

def preview(preset, out_dir, W=540, H=960, samples=8, cams=2, seed=0, figures=True, **opts):
    """Render the first `cams` suggested cameras with placeholder figures on the first two anchors."""
    sc = C.reset(W, H, samples)
    rig = build(preset, seed, **opts)
    if figures:
        for k, key in enumerate(list(rig['anchors'])[:2]):
            a = rig['anchors'][key]; f = figure(a['loc'], a['yaw'], col=('#e8e4f0', '#f0c8a8')[k])
            if a.get('roll'): f.rotation_euler.x = R(a['roll'])
    os.makedirs(out_dir, exist_ok=True); paths = []
    for key in list(rig['cams'])[:cams]:
        use_cam(rig, key); p = os.path.join(out_dir, f'{preset}__{key}.png'); C.render(p); paths.append(p)
    return paths

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    which = argv[0] if argv else 'all'; out = argv[1] if len(argv) > 1 else 'out/urban2'
    W, H, S = (int(v) for v in (argv[2:5] if len(argv) >= 5 else (540, 960, 8)))
    for name in (PRESETS if which == 'all' else which.split(',')):
        print('PREVIEW', name, preview(name, out, W, H, S))
