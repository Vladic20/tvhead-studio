"""3-D sets: neon night street (wet, reflective), burning street, demon creature."""
import bpy, math, random
from mathutils import Vector
from . import core as C

def window_mat(name, wall, lit_cols=('#ffd28a', '#9adfff', '#ff9ad0'), density=.45, strength=3., nx=2.2, nz=1.6, seed=0):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    # horizontal coord = x + y (works for both facing sides)
    add = N.new('ShaderNodeMath'); add.operation = 'ADD'; L.new(sep.outputs[0], add.inputs[0]); L.new(sep.outputs[1], add.inputs[1])
    def mul(a, k):
        n = N.new('ShaderNodeMath'); n.operation = 'MULTIPLY'; L.new(a, n.inputs[0]); n.inputs[1].default_value = k; return n.outputs[0]
    hx, vz = mul(add.outputs[0], nx), mul(sep.outputs[2], nz)
    def frac(a):
        n = N.new('ShaderNodeMath'); n.operation = 'FRACT'; L.new(a, n.inputs[0]); return n.outputs[0]
    def lt(a, k):
        n = N.new('ShaderNodeMath'); n.operation = 'LESS_THAN'; L.new(a, n.inputs[0]); n.inputs[1].default_value = k; return n.outputs[0]
    mx = N.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; L.new(lt(frac(hx), .62), mx.inputs[0]); L.new(lt(frac(vz), .58), mx.inputs[1])
    # random per cell
    cmb = N.new('ShaderNodeCombineXYZ')
    fl1 = N.new('ShaderNodeMath'); fl1.operation = 'FLOOR'; L.new(hx, fl1.inputs[0])
    fl2 = N.new('ShaderNodeMath'); fl2.operation = 'FLOOR'; L.new(vz, fl2.inputs[0])
    L.new(fl1.outputs[0], cmb.inputs[0]); L.new(fl2.outputs[0], cmb.inputs[1]); cmb.inputs[2].default_value = seed
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L.new(cmb.outputs[0], wn.inputs[0])
    on = lt(wn.outputs[0], density)
    mk = N.new('ShaderNodeMath'); mk.operation = 'MULTIPLY'; L.new(mx.outputs[0], mk.inputs[0]); L.new(on, mk.inputs[1])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
    el = cr.color_ramp.elements; el[0].color = C.hexc(lit_cols[0]); el[1].position = .66; el[1].color = C.hexc(lit_cols[-1])
    e2 = el.new(.33); e2.color = C.hexc(lit_cols[1 % len(lit_cols)])
    L.new(wn.outputs[1] if len(wn.outputs) > 1 else wn.outputs[0], cr.inputs[0])
    em = N.new('ShaderNodeEmission'); L.new(cr.outputs[0], em.inputs[0]); em.inputs[1].default_value = strength
    wallsh = C.toon(name + '_w', wall, '#1a1440', .55, '#6a8ad0', .0)
    ws = N.new('ShaderNodeEmission')  # placeholder for wall: use diffuse toon trick
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs[0].default_value = C.hexc(wall)
    mix = N.new('ShaderNodeMixShader'); L.new(mk.outputs[0], mix.inputs[0]); L.new(dif.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs[0])
    return m

def wet_mat(col='#0c0e18', rough=.12):
    return C.pbr('wet', col, rough, 0.)

def street(seed=3, length=70, width=9, warm=False, burning=False):
    R = random.Random(seed); objs = []
    road = C.prim('plane', (0, length / 2 - 8, 0), (width / 2, length / 2 + 8, 1), mat=wet_mat('#14121c' if not burning else '#1a0e0a', .1))
    for sd in (-1, 1):
        sw = C.prim('cube', (sd * (width / 2 + 1.5), length / 2 - 8, .09), (1.5, length / 2 + 8, .09), mat=C.pbr('sw', '#2a2a36', .35))
        y = -6
        while y < length:
            w = R.uniform(4, 8); hgt = R.uniform(9, 26); dpt = R.uniform(6, 10)
            wall = R.choice(['#2a2440', '#30263a', '#222838', '#3a2a30']) if not burning else R.choice(['#2a1a18', '#3a2420', '#201410'])
            m = window_mat(f'b{y:.0f}{sd}', wall, ('#ffcf8a', '#8adfff', '#ff8ac0') if not burning else ('#ff8a2a', '#ffc04a', '#ff5a1a'),
                           density=R.uniform(.25, .55), seed=R.randint(0, 99), strength=3.5)
            b = C.prim('cube', (sd * (width / 2 + 3 + dpt / 2), y + w / 2, hgt / 2), (dpt / 2, w / 2 - .1, hgt / 2), mat=m)
            objs.append(b)
            # neon signs
            if not burning:
                for k in range(R.randint(1, 3)):
                    col = R.choice(['#ff3aa0', '#3ae0ff', '#ffb43a', '#a05aff', '#3aff9a'])
                    sh = R.uniform(1.5, 4.5); sz = R.uniform(2.5, 9)
                    sg = C.prim('cube', (sd * (width / 2 + 2.6), y + R.uniform(.6, w - .6), sz), (.08, .35, sh / 2), mat=C.emissive('neon', col, R.uniform(4, 8)))
                    # sign frame
                    C.prim('cube', (sd * (width / 2 + 2.68), sg.location.y, sz), (.06, .45, sh / 2 + .12), mat=C.pbr('fr', '#101018', .5))
            y += w
        # lamps
        for yy in range(0, length, 12):
            C.prim('cyl', (sd * (width / 2 + .4), yy, 2.6), (.06, .06, 2.6), mat=C.pbr('pole', '#20222c', .4), vertices=8)
            C.prim('cube', (sd * (width / 2 - .3), yy, 5.2), (.7, .12, .06), mat=C.pbr('arm', '#20222c', .4))
            C.prim('cube', (sd * (width / 2 - .9), yy, 5.12), (.25, .14, .04), mat=C.emissive('lamp', '#fff0d0' if not burning else '#ffb070', 10))
            C.point((sd * (width / 2 - .9), yy, 4.8), '#ffe6c0' if not burning else '#ff9a50', 600, .3)
    # road markings
    for yy in range(-6, length, 4):
        C.prim('plane', (0, yy, .005), (.08, 1.0, 1), mat=C.emissive('mark', '#8a8a90', .6))
    return objs

def demon(loc=(0, 6, 0), s=2.4, yaw=180., mouth=.6):
    """hulking screen-demon: skin-modifier body, long arms with claws, maw with teeth, glowing eyes."""
    from . import char as Ch
    pts, ed, rr = [], [], []
    ch = Ch.chain
    i0 = ch(None, (0, 0, .55), (0, .05, 1.0), 3, (.32, .28), (.42, .36), pts, ed, rr)
    i1 = ch(None, (0, .05, 1.0), (0, -.15, 1.35), 2, (.42, .36), (.32, .3), pts, ed, rr, i0)
    hd = ch(None, (0, -.15, 1.35), (0, -.42, 1.4), 2, (.3, .28), (.26, .22), pts, ed, rr, i1)
    for sd in (1, -1):
        a = ch(None, (0, .05, 1.15), (sd * .45, 0, 1.2), 2, (.3, .26), (.16, .16), pts, ed, rr, i0 + 2)
        e = ch(None, (sd * .45, 0, 1.2), (sd * .7, -.2, .75), 3, (.16, .16), (.12, .12), pts, ed, rr, a)
        ch(None, (sd * .7, -.2, .75), (sd * .78, -.4, .35), 3, (.12, .12), (.13, .1), pts, ed, rr, e)
        k = ch(None, (0, 0, .55), (sd * .22, -.05, .35), 2, (.3, .26), (.16, .16), pts, ed, rr, 0)
        ch(None, (sd * .22, -.05, .35), (sd * .26, -.12, .02), 2, (.16, .16), (.12, .14), pts, ed, rr, k)
    mb = C.toon('demon', '#3a3050', '#140a28', .6, '#b080ff', .55)
    body = Ch.skin_obj('demon', pts, ed, rr, mb, 2)
    C.outline(body, .012)
    parts = [body]
    # claws
    mc = C.toon('claw', '#e8e0d0', '#5a5070', .5, spec=.6)
    for sd in (1, -1):
        for k in range(4):
            cl = C.prim('cone', (sd * (.78 + (k - 1.5) * .04), -.48 - k * .0, .2), (.025, .025, .18), (math.radians(160), 0, 0), mat=mc, vertices=6)
            C.outline(cl, .004); parts.append(cl)
    # maw: dark disc + two teeth rows
    mm = C.emissive('maw', '#14020a', 1.)
    maw = C.prim('sphere', (0, -.6, 1.33), (.2, .06, .1 + .08 * mouth), mat=mm, segments=16, ring_count=8); parts.append(maw)
    mt = C.toon('teeth', '#f4f0e8', '#8a7a90', .5)
    for row, z in ((1, 1.33 + .06 + .06 * mouth), (-1, 1.33 - .06 - .06 * mouth)):
        for k in range(9):
            x = -.17 + k * .0425
            t = C.prim('cone', (x, -.64 + abs(x) * .4, z), (.02, .02, .06), (0 if row < 0 else math.pi, 0, 0), mat=mt, vertices=5)
            C.outline(t, .002); parts.append(t)
    me = C.emissive('deye', '#ff3a6a', 8.)
    for (x, z, r) in ((-.12, 1.56, .035), (.12, 1.56, .035), (-.2, 1.5, .025), (.2, 1.5, .025), (0, 1.62, .03), (-.06, 1.47, .02), (.06, 1.47, .02)):
        e = C.prim('sphere', (x, -.52 + abs(x) * .3, z), (r, r * .6, r * .8), mat=me, segments=10, ring_count=6); parts.append(e)
    # horns / spikes on back
    for k in range(6):
        sp = C.prim('cone', ((k % 2 * 2 - 1) * .15, .25 + k * .02, 1.1 + k * .08), (.05, .05, .25), (math.radians(-35), 0, 0), mat=mc, vertices=6)
        C.outline(sp, .004); parts.append(sp)
    root = bpy.data.objects.new('demon_root', None); C.link(root)
    for p in parts: p.parent = root
    root.location = loc; root.scale = (s, s, s); root.rotation_euler = (0, 0, math.radians(yaw - 180))
    return root
