"""Anime look presets for Blender 5.2: mood light rigs, toon re-mood, sky gradients, compositor post
(bloom / glare, chromatic aberration, vignette, film grain, colour grades, posterize, ink boost) and
outline methods (inverted hull, Grease Pencil Line Art, Freestyle).

Every preset is a function `fn(scene, **opts)`; registries: RIGS, SKIES, POST, GRADES, LOOKS.
    from ak3 import look as K
    K.look(sc, 'moonlit', target=(0, 0, 1.))      # rig + sky + toon mood + grade + post chain
    K.apply(sc, 'bloom', strength=.8)            # any single preset by name
Lights are placed relative to the camera (az 0 = from the camera, 180 = behind the subject), so a rig
works for any shot; call look()/the rig after the camera exists. Re-applying a look replaces the
previous one (lights tagged 'ak3_look', compositor chain rebuilt, toon materials restored first)."""
import bpy, math
from mathutils import Vector
from . import core as C

TAG = 'ak3_look'

def _col(c):
    return C.hexc(c) if isinstance(c, str) else (tuple(c) + (1.,))[:4]

def _tag(o):
    o[TAG] = 1; return o

# ------------------------------------------------------------------ lights
def clear(scene=None):
    """remove rig lights / props / line-art objects added by look presets"""
    for o in [o for o in bpy.data.objects if o.get(TAG)]:
        bpy.data.objects.remove(o, do_unlink=True)

def _frame(scene, target):
    t = Vector(target)
    cam = scene.camera
    c = cam.matrix_world.translation if cam else t + Vector((0, -4, 0))
    d = c - t; d.z = 0
    a0 = math.atan2(d.y, d.x) if d.length > 1e-4 else -math.pi / 2
    return t, a0

def _place(scene, target, az, el, dist):
    t, a0 = _frame(scene, target)
    a, e = a0 + math.radians(az), math.radians(el)
    return t + Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * dist

def light(scene, kind='POINT', az=30., el=30., dist=3., col='#ffffff', level=1., size=.3, spot=60., target=(0, 0, 1.),
          shadow=True, name='key', flicker=0.):
    """camera-relative light. level 1.0 ~ a white cel surface turns fully 'lit' (toon ramp + tint).
    az/el in degrees around `target` (az 0 = camera side, +90 = screen left... depends on camera),
    flicker > 0 adds a noise F-curve on energy (fire, candles, monitors)."""
    t = Vector(target)
    if kind == 'SUN':
        d = bpy.data.lights.new(name, 'SUN'); d.energy = level * math.pi; d.angle = math.radians(size * 10)
    else:
        d = bpy.data.lights.new(name, kind)
        d.energy = level * 4 * math.pi ** 2 * dist ** 2 * (.25 if kind == 'AREA' else 1.)
        if kind == 'AREA': d.size = size * 4; d.shape = 'DISK'
        else: d.shadow_soft_size = size
        if kind == 'SPOT': d.spot_size = math.radians(spot); d.spot_blend = .35
    d.color = _col(col)[:3]
    try: d.use_shadow = shadow
    except Exception: pass
    o = _tag(bpy.data.objects.new(name, d)); C.link(o, scene.collection)
    o.location = _place(scene, target, az, el, dist)
    C.aim(o, t)
    if flicker:
        d.keyframe_insert('energy', frame=scene.frame_start)
        fc = d.animation_data.action.fcurves[0] if hasattr(d.animation_data.action, 'fcurves') else None
        if fc is None:
            try: fc = d.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0]
            except Exception: fc = None
        if fc is not None:
            n = fc.modifiers.new('NOISE'); n.scale = 2.5; n.strength = d.energy * flicker; n.phase = hash(name) % 97
    return o

def _rig(scene, spec, target, mul=1.):
    out = []
    for s in spec:
        s = dict(s); s['level'] = s.get('level', 1.) * mul
        s.setdefault('shadow', not s['name'].startswith('rim'))   # rims never cast shadows (also avoids EEVEE CPU stalls)
        out.append(light(scene, target=target, **s))
    return out

# -------------------------------------------------------- toon re-mood
def _toon_nodes(m):
    """find the named roles inside a core.toon() material: shade multiply, light-tint multiply, rim add"""
    if not m.node_tree: return None
    N = m.node_tree.nodes
    if not any(n.type == 'SHADERTORGB' for n in N): return None
    r = {}
    for n in N:
        if n.bl_idname != 'ShaderNodeMix' or n.data_type != 'RGBA': continue
        i7 = n.inputs[7]
        if n.blend_type == 'MULTIPLY' and i7.is_linked and i7.links[0].from_node.type == 'SHADERTORGB':
            r['tint'] = n
        elif n.blend_type == 'MULTIPLY' and not i7.is_linked and not n.inputs[0].is_linked:
            for lk in n.outputs[2].links:
                tn = lk.to_node
                if tn.bl_idname == 'ShaderNodeMix' and tn.blend_type == 'MIX' and tn.inputs[0].is_linked \
                        and tn.inputs[0].links[0].from_node.type == 'VALTORGB':
                    r['shade'] = n
        elif n.blend_type == 'ADD' and n.inputs[0].is_linked:
            mth = n.inputs[0].links[0].from_node
            if mth.type == 'MATH' and mth.inputs[0].is_linked:
                rr = mth.inputs[0].links[0].from_node
                if rr.type == 'VALTORGB' and rr.inputs[0].is_linked and rr.inputs[0].links[0].from_node.type == 'LAYER_WEIGHT':
                    r['rim'] = (n, mth)
    return r

def _remember(m, key, val):
    if ('o_' + key) not in m: m['o_' + key] = list(val) if hasattr(val, '__len__') else val
    return m['o_' + key]

def toon_reset(scene=None):
    for m in bpy.data.materials:
        r = _toon_nodes(m)
        if not r: continue
        if 'shade' in r and 'o_shade' in m:
            r['shade'].inputs[7].default_value = m['o_shade']; r['shade'].inputs[0].default_value = m['o_shade_amt']
        if 'tint' in r and 'o_tint' in m: r['tint'].inputs[0].default_value = m['o_tint']
        if 'rim' in r and 'o_rim' in m:
            r['rim'][0].inputs[7].default_value = m['o_rim']; r['rim'][1].inputs[1].default_value = m['o_rim_amt']

def toon_mood(scene=None, shade=None, shade_mix=.65, shade_amt=None, light_tint=None, rim=None, rim_amt=None, rim_all=False):
    """re-colour every core.toon material for a mood: shadow colour (blended `shade_mix` toward `shade`),
    how strongly the coloured lights tint the cel colours (`light_tint` 0..1; core default .12),
    fresnel rim colour/amount (rim_all=True also gives rims to materials that had none, e.g. faces stay off)."""
    for m in bpy.data.materials:
        r = _toon_nodes(m)
        if not r: continue
        if 'shade' in r:
            n = r['shade']; o = _remember(m, 'shade', n.inputs[7].default_value); oa = _remember(m, 'shade_amt', n.inputs[0].default_value)
            if shade:
                s = _col(shade); n.inputs[7].default_value = tuple(o[i] * (1 - shade_mix) + s[i] * shade_mix for i in range(3)) + (1,)
            if shade_amt is not None and oa > 0: n.inputs[0].default_value = min(1., oa * shade_amt / .55)
        if 'tint' in r:
            _remember(m, 'tint', r['tint'].inputs[0].default_value)
            if light_tint is not None: r['tint'].inputs[0].default_value = light_tint
        if 'rim' in r:
            n, mth = r['rim']; _remember(m, 'rim', n.inputs[7].default_value); oa = _remember(m, 'rim_amt', mth.inputs[1].default_value)
            if rim: n.inputs[7].default_value = _col(rim)
            if rim_amt is not None and (oa > 0 or rim_all): mth.inputs[1].default_value = rim_amt

# ------------------------------------------------------------------ skies
def _world_nodes(scene):
    w = scene.world or bpy.data.worlds.new('w'); scene.world = w
    nt = w.node_tree
    if nt is None:
        w.use_nodes = True; nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_WORLD': nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
    return nt, out

def sky(scene, stops=(('#05060c', 0.), ('#141c3c', .5), ('#2a3a6a', 1.)), ground='#06070c', ambient=None, amb=.25,
        stars=0., moon=None, moon_dir=(.3, 1, .5), moon_size=4., sun_glow=None, glow_size=25., strength=1.,
        clouds=0., cloud_col='#ffffff'):
    """gradient sky (stops: (colour, height 0=horizon..1=zenith)), optional stars, moon/sun disc + glow,
    soft painted cloud bands. Camera rays see the sky; scene lighting gets only `ambient` x `amb`
    (keeps cel shadows readable)."""
    nt, out = _world_nodes(scene); N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord'); nrm = N.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'
    L.new(tc.outputs['Generated'], nrm.inputs[0])
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(nrm.outputs[0], sep.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'B_SPLINE'
    st = sorted(stops, key=lambda s: s[1])
    cr.elements[0].position = st[0][1]; cr.elements[0].color = _col(st[0][0])
    cr.elements[1].position = st[-1][1]; cr.elements[1].color = _col(st[-1][0])
    for c, p in st[1:-1]: cr.elements.new(p).color = _col(c)
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.use_clamp = True; pw.inputs[1].default_value = .7
    L.new(sep.outputs[2], pw.inputs[0]); L.new(pw.outputs[0], ramp.inputs[0])
    gnd = N.new('ShaderNodeMix'); gnd.data_type = 'RGBA'
    lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = -.02; L.new(sep.outputs[2], lt.inputs[0])
    L.new(lt.outputs[0], gnd.inputs[0]); L.new(ramp.outputs[0], gnd.inputs[6]); gnd.inputs[7].default_value = _col(ground)
    cur = gnd.outputs[2]
    def add(col_sock_or_val, fac):
        nonlocal cur
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'ADD'; mx.clamp_result = False
        L.new(fac, mx.inputs[0]); L.new(cur, mx.inputs[6])
        if isinstance(col_sock_or_val, bpy.types.NodeSocket): L.new(col_sock_or_val, mx.inputs[7])
        else: mx.inputs[7].default_value = col_sock_or_val
        cur = mx.outputs[2]
    if clouds:
        ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 2.2; ns.inputs['Detail'].default_value = 3
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 5)
        L.new(nrm.outputs[0], mp.inputs[0]); L.new(mp.outputs[0], ns.inputs[0])
        cc = N.new('ShaderNodeValToRGB'); cc.color_ramp.interpolation = 'CONSTANT'
        cc.color_ramp.elements[0].color = (0, 0, 0, 1); cc.color_ramp.elements[1].position = .6; cc.color_ramp.elements[1].color = (1, 1, 1, 1)
        L.new(ns.outputs[0], cc.inputs[0])
        band = N.new('ShaderNodeMath'); band.operation = 'MULTIPLY'; L.new(cc.outputs[0], band.inputs[0])
        hz = N.new('ShaderNodeMapRange'); hz.inputs[1].default_value = 0.; hz.inputs[2].default_value = .25
        hz.inputs[3].default_value = 0.; hz.inputs[4].default_value = clouds; L.new(sep.outputs[2], hz.inputs[0])
        L.new(hz.outputs[0], band.inputs[1])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(band.outputs[0], mx.inputs[0]); L.new(cur, mx.inputs[6])
        mx.inputs[7].default_value = _col(cloud_col); cur = mx.outputs[2]
    if stars:
        vm = N.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs['Scale'].default_value = 260.
        L.new(nrm.outputs[0], vm.inputs[0])
        fl = N.new('ShaderNodeVectorMath'); fl.operation = 'FLOOR'; L.new(vm.outputs[0], fl.inputs[0])
        wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L.new(fl.outputs[0], wn.inputs[0])
        g = N.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = 1 - .004 * stars
        L.new(wn.outputs[0], g.inputs[0])
        up = N.new('ShaderNodeMath'); up.operation = 'MULTIPLY'; L.new(g.outputs[0], up.inputs[0]); L.new(pw.outputs[0], up.inputs[1])
        add((1.5, 1.6, 2., 1), up.outputs[0])
    for disc, dcol, dsz, gsz, gk in ((moon, moon, moon_size, moon_size * 2.5, .45), (sun_glow, sun_glow, 1.5, glow_size, 1.2)):
        if not disc: continue
        dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'
        L.new(nrm.outputs[0], dt.inputs[0]); dt.inputs[1].default_value = Vector(moon_dir).normalized()
        g = N.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = math.cos(math.radians(dsz))
        L.new(dt.outputs['Value'], g.inputs[0])
        c = _col(dcol); add((c[0] * 6, c[1] * 6, c[2] * 6, 1), g.outputs[0])
        hl = N.new('ShaderNodeMapRange'); hl.inputs[1].default_value = math.cos(math.radians(gsz)); hl.inputs[2].default_value = 1.
        L.new(dt.outputs['Value'], hl.inputs[0])
        sq = N.new('ShaderNodeMath'); sq.operation = 'POWER'; sq.inputs[1].default_value = 3.; L.new(hl.outputs[0], sq.inputs[0])
        add((c[0] * gk, c[1] * gk, c[2] * gk, 1), sq.outputs[0])
    bgc = N.new('ShaderNodeBackground'); L.new(cur, bgc.inputs[0]); bgc.inputs[1].default_value = strength
    bga = N.new('ShaderNodeBackground'); bga.inputs[0].default_value = _col(ambient or st[len(st) // 2][0]); bga.inputs[1].default_value = amb
    lp = N.new('ShaderNodeLightPath'); ms = N.new('ShaderNodeMixShader')
    L.new(lp.outputs['Is Camera Ray'], ms.inputs[0]); L.new(bga.outputs[0], ms.inputs[1]); L.new(bgc.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs[0])
    return nt

SKIES = {
    'night':    dict(stops=(('#0d1430', 0.), ('#0a0f26', .35), ('#04060f', 1.)), ground='#05060c', ambient='#1c2a5a', stars=1., moon='#e8f0ff'),
    'dusk':     dict(stops=(('#ff9a4a', 0.), ('#e8607a', .2), ('#5a3a8a', .55), ('#1a1838', 1.)), ground='#1a1020', ambient='#7a5a9a', sun_glow='#ffb070', moon_dir=(.25, 1, .16), clouds=.5, cloud_col='#ff8a8a'),
    'dawn':     dict(stops=(('#ffe0b8', 0.), ('#f4c4c0', .2), ('#a8c0e8', .55), ('#5a80c0', 1.)), ground='#3a3a50', ambient='#a8b0d0', amb=.35, sun_glow='#fff0d0', moon_dir=(.32, 1, .14), clouds=.35, cloud_col='#ffe8e0'),
    'blood':    dict(stops=(('#a00818', 0.), ('#4a0010', .3), ('#0a0004', 1.)), ground='#080002', ambient='#6a0010', moon='#ff2a1a', moon_size=9., moon_dir=(.15, 1, .45)),
    'neon_city': dict(stops=(('#ff3aa0', 0.), ('#6a2a9a', .18), ('#1a1040', .5), ('#06040e', 1.)), ground='#08060c', ambient='#4a2a7a'),
    'smoke':    dict(stops=(('#ff7a2a', 0.), ('#8a2a10', .25), ('#2a0e08', .6), ('#0a0504', 1.)), ground='#100604', ambient='#7a2a10', clouds=.4, cloud_col='#3a1a10'),
    'day':      dict(stops=(('#d8f0ff', 0.), ('#7ac0ff', .3), ('#2a74e0', 1.)), ground='#4a5a6a', ambient='#c0d8ff', amb=.45, clouds=.8, cloud_col='#ffffff'),
    'void':     dict(stops=(('#020203', 0.), ('#000000', 1.)), ground='#000000', ambient='#0a0a10', amb=.05),
    'interior_warm': dict(stops=(('#1a0e08', 0.), ('#0c0604', 1.)), ground='#0a0604', ambient='#3a2010', amb=.15),
    'interior_cold': dict(stops=(('#060a14', 0.), ('#020306', 1.)), ground='#020306', ambient='#0a1430', amb=.15),
}
def _sky_preset(name):
    def f(scene, **o): return sky(scene, **{**SKIES[name], **o})
    f.__name__ = 'sky_' + name; f.__doc__ = f'sky preset {name}'; return f

# --------------------------------------------------------- compositor chain
def post_reset(scene):
    """fresh compositor: Render Layers -> Group Output; post presets insert nodes before the output."""
    ng = bpy.data.node_groups.new('ak3_post', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers'); rl.scene = scene; rl.location = (-600, 0)
    go = ng.nodes.new('NodeGroupOutput'); go.location = (600, 0)
    ng.links.new(rl.outputs['Image'], go.inputs[0])
    old = scene.compositing_node_group
    scene.compositing_node_group = ng; scene.render.use_compositing = True
    if old and old.name.startswith('ak3_post') and old.users == 0: bpy.data.node_groups.remove(old)
    return ng

def _ng(scene):
    ng = scene.compositing_node_group
    if ng is None or not ng.name.startswith('ak3_post'): ng = post_reset(scene)
    return ng

def _tail(scene):
    ng = _ng(scene); go = next(n for n in ng.nodes if n.bl_idname == 'NodeGroupOutput')
    return ng, go.inputs[0].links[0].from_socket, go

def _push(ng, go, sock):
    ng.links.new(sock, go.inputs[0]); go.location.x += 200

def _rl(ng): return next(n for n in ng.nodes if n.bl_idname == 'CompositorNodeRLayers')

def _mix(ng, a, b, fac, blend='MIX'):
    mx = ng.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = blend; mx.clamp_result = False
    if isinstance(fac, bpy.types.NodeSocket): ng.links.new(fac, mx.inputs[0])
    else: mx.inputs[0].default_value = fac
    for sk, v in ((mx.inputs[6], a), (mx.inputs[7], b)):
        if isinstance(v, bpy.types.NodeSocket): ng.links.new(v, sk)
        else: sk.default_value = _col(v)
    return mx.outputs[2]

def _display(ng, cur, inv=False):
    """linear <-> display-ish (gamma 2.2) so contrast / posterize act on perceived values; negatives clamped to 0."""
    mx = ng.nodes.new('ShaderNodeVectorMath'); mx.operation = 'MAXIMUM'; ng.links.new(cur, mx.inputs[0])
    g = ng.nodes.new('ShaderNodeVectorMath'); g.operation = 'POWER'; ng.links.new(mx.outputs[0], g.inputs[0])
    g.inputs[1].default_value = (2.2,) * 3 if inv else (1 / 2.2,) * 3; return g.outputs[0]

def glare(scene, mode='Bloom', threshold=.85, strength=.6, size=.6, smooth=.2, saturation=1., tint='#ffffff',
          quality='High', streaks=4, angle=0., fade=.9, sun=(.5, .7), iterations=3):
    """glow from bright pixels. mode: 'Bloom' (soft anime glow), 'Fog Glow' (halation), 'Streaks'
    (star/anamorphic, streaks=2 angle=0 -> horizontal lens flare), 'Simple Star', 'Ghosts', 'Sun Beams' (god rays from `sun`)."""
    ng, src, go = _tail(scene)
    g = ng.nodes.new('CompositorNodeGlare'); I = g.inputs
    I['Type'].default_value = mode; I['Quality'].default_value = quality
    I['Threshold'].default_value = threshold; I['Smoothness'].default_value = smooth
    I['Strength'].default_value = strength; I['Saturation'].default_value = saturation; I['Tint'].default_value = _col(tint)
    if mode in ('Bloom', 'Fog Glow'): I['Size'].default_value = size
    if mode == 'Streaks':
        I['Streaks'].default_value = streaks; I['Streaks Angle'].default_value = math.radians(angle); I['Fade'].default_value = fade
    if mode in ('Streaks', 'Simple Star', 'Ghosts'): I['Iterations'].default_value = iterations
    if mode == 'Sun Beams': I['Sun Position'].default_value = sun; I['Size'].default_value = size
    ng.links.new(src, I['Image']); _push(ng, go, g.outputs['Image']); return g

def bloom(scene, **o):      return glare(scene, **{'mode': 'Bloom', 'threshold': .8, 'strength': .7, 'size': .65, **o})
def fog_glow(scene, **o):   return glare(scene, **{'mode': 'Fog Glow', 'threshold': .6, 'strength': .45, 'size': .8, **o})
def streaks(scene, **o):    return glare(scene, **{'mode': 'Streaks', 'threshold': .9, 'strength': .5, 'streaks': 2, 'angle': 0, 'fade': .93, **o})
def star(scene, **o):       return glare(scene, **{'mode': 'Streaks', 'threshold': .95, 'strength': .6, 'streaks': 6, 'angle': 15, 'fade': .88, **o})
def sun_beams(scene, **o):  return glare(scene, **{'mode': 'Sun Beams', 'threshold': .7, 'strength': .6, 'size': .5, **o})

def chroma(scene, amount=.025, distortion=0.):
    """chromatic aberration (lens dispersion, stronger at frame edges); amount .01 subtle .06 hard."""
    ng, src, go = _tail(scene)
    n = ng.nodes.new('CompositorNodeLensdist'); n.inputs['Type'].default_value = 'Radial'
    n.inputs['Distortion'].default_value = distortion; n.inputs['Dispersion'].default_value = amount
    n.inputs['Fit'].default_value = distortion > 0
    ng.links.new(src, n.inputs['Image']); _push(ng, go, n.outputs['Image']); return n

def vignette(scene, amount=.55, size=(1.05, .95), soft=.35, col='#000000'):
    """dark (or coloured) frame edges: smooth elliptical falloff (size = ellipse radii in frame units)."""
    ng, src, go = _tail(scene)
    ic = ng.nodes.new('CompositorNodeImageCoordinates'); ng.links.new(src, ic.inputs[0])
    sub = ng.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (.5, .5, 0)
    ng.links.new(ic.outputs['Normalized'], sub.inputs[0])
    dv = ng.nodes.new('ShaderNodeVectorMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = (size[0] * .5, size[1] * .5, 1)
    ng.links.new(sub.outputs[0], dv.inputs[0])
    ln = ng.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; ng.links.new(dv.outputs[0], ln.inputs[0])
    mr = ng.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs[1].default_value = 1 - 2 * soft; mr.inputs[2].default_value = 1.1 + soft
    mr.inputs[3].default_value = 0.; mr.inputs[4].default_value = amount
    ng.links.new(ln.outputs['Value'], mr.inputs[0])
    _push(ng, go, _mix(ng, src, col, mr.outputs[0])); return mr

def grain(scene, amount=.08, size=1.2, mono=True):
    """animated film grain (per-frame white noise, soft-light blended)."""
    ng, src, go = _tail(scene)
    ic = ng.nodes.new('CompositorNodeImageCoordinates'); ng.links.new(src, ic.inputs[0])
    sc = ng.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 1. / size
    ng.links.new(ic.outputs['Pixel'], sc.inputs[0])
    fl = ng.nodes.new('ShaderNodeVectorMath'); fl.operation = 'FLOOR'; ng.links.new(sc.outputs[0], fl.inputs[0])
    wn = ng.nodes.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '4D'; ng.links.new(fl.outputs[0], wn.inputs['Vector'])
    try:
        d = wn.inputs['W'].driver_add('default_value').driver; d.expression = 'frame * 1.37'
    except Exception: pass
    _push(ng, go, _mix(ng, src, wn.outputs['Value'] if mono else wn.outputs['Color'], amount * 2.5, 'SOFT_LIGHT')); return wn

def posterize(scene, steps=8, mix=.6):
    """toon posterization: quantise colours to `steps` levels (mix<1 keeps soft gradients from banding)."""
    ng, src, go = _tail(scene)
    p = ng.nodes.new('CompositorNodePosterize'); p.inputs['Steps'].default_value = steps
    ng.links.new(_display(ng, src), p.inputs['Image']); _push(ng, go, _mix(ng, src, _display(ng, p.outputs[0], True), mix)); return p

def kuwahara(scene, size=4, mix=.7):
    """painterly cel flattening (anisotropic Kuwahara) — gives backgrounds a painted-anime look."""
    ng, src, go = _tail(scene)
    k = ng.nodes.new('CompositorNodeKuwahara'); k.inputs['Type'].default_value = 'Anisotropic'; k.inputs['Size'].default_value = size
    ng.links.new(src, k.inputs['Image']); _push(ng, go, _mix(ng, src, k.outputs[0], mix)); return k

def ink_post(scene, strength=1., threshold=.08, col='#0a0710', normals=False, width=1, normal_threshold=.9):
    """screen-space ink boost: Sobel edges on inverse depth (+ optional normals) darkened into the image.
    Cheap (~0.1 s) extra silhouette lines on top of any outline method (props/sets that have no hull).
    normals=True adds crease lines but floods dense VRM meshes / faceted cylinders unless normal_threshold is high."""
    ng, src, go = _tail(scene)
    vl = bpy.context.view_layer; vl.use_pass_z = True
    if normals: vl.use_pass_normal = True
    rl = _rl(ng)
    inv = ng.nodes.new('ShaderNodeMath'); inv.operation = 'DIVIDE'; inv.inputs[0].default_value = 1.
    ng.links.new(rl.outputs['Depth'], inv.inputs[1])
    edges = []
    so = ng.nodes.new('CompositorNodeFilter'); so.inputs['Type'].default_value = 'Sobel'
    ng.links.new(inv.outputs[0], so.inputs['Image']); edges.append(so)
    if normals:
        sn = ng.nodes.new('CompositorNodeFilter'); sn.inputs['Type'].default_value = 'Sobel'
        ng.links.new(rl.outputs['Normal'], sn.inputs['Image']); edges.append(sn)
    acc = None
    for e, th in zip(edges, (threshold, normal_threshold)):
        sp = ng.nodes.new('CompositorNodeSeparateColor'); ng.links.new(e.outputs[0], sp.inputs[0])
        g = ng.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = th
        ng.links.new(sp.outputs[0], g.inputs[0])
        if acc is None: acc = g.outputs[0]
        else:
            mx = ng.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; ng.links.new(acc, mx.inputs[0]); ng.links.new(g.outputs[0], mx.inputs[1]); acc = mx.outputs[0]
    if width > 1:
        de = ng.nodes.new('CompositorNodeDilateErode'); de.inputs['Size'].default_value = width - 1
        ng.links.new(acc, de.inputs['Mask']); acc = de.outputs[0]
    k = ng.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.use_clamp = True; k.inputs[1].default_value = strength
    ng.links.new(acc, k.inputs[0])
    _push(ng, go, _mix(ng, src, col, k.outputs[0])); return so

def grade(scene, lift=(1, 1, 1), gamma=(1, 1, 1), gain=(1, 1, 1), sat=1., contrast=0., bright=0., exposure=0., hue=.5,
          split=None, split_amt=.0):
    """colour grade: lift/gamma/gain (multipliers, 1 = neutral, lift clamped to >= 1; or hex), saturation, contrast (-100..100),
    exposure (stops), optional `split`=(shadow_hex, highlight_hex) split-toning by luminance."""
    ng, src, go = _tail(scene); cur = src
    if exposure:
        ex = ng.nodes.new('CompositorNodeExposure'); ex.inputs['Exposure'].default_value = exposure
        ng.links.new(cur, ex.inputs['Image']); cur = ex.outputs[0]
    cb = ng.nodes.new('CompositorNodeColorBalance'); cb.inputs['Type'].default_value = 'Lift/Gamma/Gain'
    ins = [i for i in cb.inputs]
    for nm, v in (('Lift', lift), ('Gamma', gamma), ('Gain', gain)):
        sock = next(i for i in ins if i.name == nm and i.type == 'RGBA')
        v = _col(v) if isinstance(v, str) else (v[0], v[1], v[2], 1)
        if nm == 'Lift': v = tuple(max(1., c) for c in v[:3]) + (1,)   # lift < 1 pushes blacks negative -> NaN
        sock.default_value = v
    ng.links.new(cur, cb.inputs['Image']); cur = cb.outputs[0]
    if split:
        sp = ng.nodes.new('CompositorNodeSeparateColor'); sp.mode = 'HSV'; ng.links.new(cur, sp.inputs[0])
        tone = _mix(ng, split[0], split[1], sp.outputs[2])
        cur = _mix(ng, cur, tone, split_amt, 'SOFT_LIGHT')
    if sat != 1. or hue != .5:
        hs = ng.nodes.new('CompositorNodeHueSat'); hs.inputs['Saturation'].default_value = sat; hs.inputs['Hue'].default_value = hue
        ng.links.new(cur, hs.inputs['Image']); cur = hs.outputs[0]
    if contrast or bright:
        bc = ng.nodes.new('CompositorNodeBrightContrast'); bc.inputs['Contrast'].default_value = contrast; bc.inputs['Brightness'].default_value = bright
        ng.links.new(_display(ng, cur), bc.inputs['Image']); cur = _display(ng, bc.outputs[0], True)
    _push(ng, go, cur); return cb

def mono_red(scene, keep=.85, red='#ff1a2a'):
    """'domain' grade: desaturate everything except reds, then push reds harder."""
    ng, src, go = _tail(scene)
    sp = ng.nodes.new('CompositorNodeSeparateColor'); ng.links.new(src, sp.inputs[0])
    hs = ng.nodes.new('CompositorNodeHueSat'); hs.inputs['Saturation'].default_value = 0.; ng.links.new(src, hs.inputs['Image'])
    sg = ng.nodes.new('ShaderNodeMath'); sg.operation = 'SUBTRACT'; ng.links.new(sp.outputs['Red'], sg.inputs[0]); ng.links.new(sp.outputs['Green'], sg.inputs[1])
    mr = ng.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .05; mr.inputs[2].default_value = .35
    mr.inputs[3].default_value = 0.; mr.inputs[4].default_value = keep; ng.links.new(sg.outputs[0], mr.inputs[0])
    _push(ng, go, _mix(ng, hs.outputs[0], src, mr.outputs[0])); return hs

GRADES = {   # per-mood colour grades for grade(**GRADES[name]); lift only raises (>= 1) the blacks
    'neutral':  dict(),
    'moonlit':  dict(lift=(1., 1.01, 1.05), gamma=(.97, 1., 1.05), gain=(.95, 1., 1.06), sat=.9, contrast=8),
    'neon':     dict(lift=(1.04, 1., 1.06), gamma=(1.02, .97, 1.04), gain=(1.03, 1., 1.03), sat=1.15, contrast=12),
    'fire':     dict(lift=(1.04, 1.01, 1.), gamma=(1.05, .99, .92), gain=(1.06, 1., .9), sat=1.1, contrast=10),
    'sunset':   dict(lift=(1.02, 1., 1.05), gamma=(1.04, .99, .96), gain=(1.07, 1., .92), sat=1.1, contrast=6, split=('#3a2a7a', '#ffb070'), split_amt=.3),
    'blood':    dict(lift=(1.05, 1., 1.), gamma=(1.06, .94, .94), gain=(1.08, .95, .95), sat=1.1, contrast=18),
    'dawn':     dict(lift=(1.04, 1.04, 1.06), gamma=(1.03, 1.02, 1.), gain=(1.03, 1.02, .98), sat=.9, contrast=-6, bright=4),
    'candle':   dict(lift=(1.03, 1.01, 1.), gamma=(1.06, 1., .9), gain=(1.08, 1., .86), sat=1.05, contrast=10),
    'monitor':  dict(lift=(1., 1.02, 1.06), gamma=(.96, 1.01, 1.06), gain=(.96, 1.03, 1.08), sat=.85, contrast=10),
    'hero':     dict(lift=(1., 1., 1.03), gamma=(1., 1., 1.02), gain=(1.06, 1.03, 1.), sat=1.1, contrast=14),
    'horror':   dict(lift=(1., 1.03, 1.), gamma=(.96, 1.03, .96), gain=(.94, 1.04, .96), sat=.6, contrast=18),
    'bleach':   dict(sat=.45, contrast=25),
    'teal_orange': dict(split=('#0a5a6a', '#ffa050'), split_amt=.4, sat=1.1, contrast=8),
}
def _grade_preset(name):
    def f(scene, **o): return grade(scene, **{**GRADES[name], **o})
    f.__name__ = 'grade_' + name; f.__doc__ = f'colour grade {name}'; return f

# ---------------------------------------------------------------- outlines
def _hulls(on=True, boost=1., col=None):
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        md = o.modifiers.get('ink')
        if not md or md.type != 'SOLIDIFY': continue
        if 'ink_t' not in o: o['ink_t'] = md.thickness
        md.thickness = o['ink_t'] * boost; md.show_render = on; md.show_viewport = on
    if col and C.INK is not None:
        e = next(n for n in C.INK.node_tree.nodes if n.type == 'EMISSION'); e.inputs[0].default_value = _col(col)

def _lineart(scene, thickness, col, crease=40., intersect=True, name='ak3_lineart'):
    gp = bpy.data.grease_pencils.new(name)
    o = _tag(bpy.data.objects.new(name, gp)); C.link(o, scene.collection)
    L = gp.layers.new('Lines')
    if not len(L.frames): L.frames.new(scene.frame_start)
    m = bpy.data.materials.new(name + '_ink'); bpy.data.materials.create_gpencil_data(m)
    m.grease_pencil.color = _col(col); gp.materials.append(m)
    md = o.modifiers.new('lineart', 'LINEART'); md.source_type = 'SCENE'
    md.target_layer = 'Lines'; md.target_material = m; md.radius = thickness
    md.use_contour = md.use_crease = md.use_material = True; md.use_intersection = intersect
    md.use_loose = False; md.crease_threshold = math.radians(180 - crease); md.use_crease_on_smooth = False
    try: md.smooth_tolerance = .02
    except Exception: pass
    return o

def _freestyle(scene, thickness, col, crease=134., taper=True):
    scene.render.use_freestyle = True; scene.render.line_thickness_mode = 'ABSOLUTE'; scene.render.line_thickness = 1.
    vl = bpy.context.view_layer; vl.use_freestyle = True
    fs = vl.freestyle_settings; fs.crease_angle = math.radians(crease); fs.use_smoothness = True
    for l in list(fs.linesets): fs.linesets.remove(l)
    ls = fs.linesets.new('ak3_ink'); ls.select_by_visibility = True; ls.select_by_edge_types = True
    ls.select_silhouette = ls.select_border = ls.select_crease = ls.select_external_contour = True
    st = ls.linestyle; st.color = _col(col)[:3]; st.thickness = thickness; st.thickness_position = 'CENTER'
    st.use_chaining = True; st.chaining = 'PLAIN'
    if taper:
        tm = st.thickness_modifiers.new('taper', 'ALONG_STROKE'); tm.mapping = 'CURVE'; tm.value_min = .25; tm.value_max = 1.
        cv = tm.curve.curves[0]; pts = cv.points
        pts[0].location = (0, 0); pts[1].location = (1, 0); pts.new(.5, 1.); tm.curve.update()
    return ls

def ink(scene, method='hull', thickness=None, col='#0a0710', boost=1., hull=None):
    """select the outline method for the whole scene.
    'hull'      inverted-hull solidify from core.outline (DEFAULT). Thick, even, camera-independent silhouette
                lines, no extra render pass, works with EEVEE on GPU and per-object width; misses inner creases
                and flat set pieces (ground stones) and can poke through at thin parts (sword, hair tips).
    'lineart'   Grease Pencil Line Art. Clean contours + creases + intersections on everything incl. props;
                re-computed every frame (scene size dependent), heavier with dense VRM meshes; use for sets.
    'freestyle' Freestyle. Tapered brush strokes, nicest 'hand-inked' feel, CPU-only post pass that scales
                with resolution; slowest at 1080x1920, use for hero stills.
    Measured on the preview VM (CPU EEVEE, 540x960, 4 samples, same scene): hull 58 s, lineart 131 s,
    freestyle 132 s, none 128 s - times are dominated by software-GL EEVEE noise, so compare on the GPU box.
    Recommended: hull on characters (+ ink_post for depth edges), lineart for sets / wide shots.
    'none'      no lines.  hull=True keeps hulls together with lineart/freestyle; boost scales hull width."""
    for o in [o for o in bpy.data.objects if o.get(TAG) and o.type == 'GREASEPENCIL']: bpy.data.objects.remove(o, do_unlink=True)
    scene.render.use_freestyle = False
    keep = (method == 'hull') if hull is None else hull
    _hulls(keep, boost, col)
    if method == 'lineart': return _lineart(scene, thickness or .006, col)
    if method == 'freestyle': return _freestyle(scene, thickness or 2.5, col)

# ------------------------------------------------------------------ rigs
# each rig: (lights spec, toon mood, default sky); spec entries go to light().
# Lights closer than ~2 m to the actor (fire, candle, monitor) have shadow=False: EEVEE virtual shadow maps of a
# VRM mesh lit from that close took 10-25 min/frame on software GL (CPU VM); on a GPU they are cheap ->
# set light.data.use_shadow = True if wanted.
RIG_SPECS = {
    'moonlit': dict(lights=[dict(kind='SUN', az=115, el=45, col='#9cb8ff', level=1.3, name='moon'),
                            dict(kind='SPOT', az=-160, el=25, dist=4, col='#cfe2ff', level=2.2, size=.2, spot=40, name='rim'),
                            dict(kind='AREA', az=-30, el=10, dist=3, col='#3a4a9a', level=.18, size=1, shadow=False, name='fill')],
                    mood=dict(shade='#283070', light_tint=.3, rim='#a8c8ff', rim_amt=.45), sky='night'),
    'neon':    dict(lights=[dict(kind='AREA', az=70, el=15, dist=2.5, col='#ff2aa0', level=1.4, size=.6, name='pink'),
                            dict(kind='AREA', az=-80, el=20, dist=2.5, col='#2ae0ff', level=1.3, size=.6, shadow=False, name='cyan'),
                            dict(kind='SPOT', az=180, el=35, dist=4, col='#a05aff', level=1.5, size=.2, spot=45, name='rim')],
                    mood=dict(shade='#3a1860', light_tint=.45, rim='#4af0ff', rim_amt=.55), sky='neon_city'),
    'firelight': dict(lights=[dict(kind='POINT', az=40, el=-5, dist=1.8, col='#ff7a1a', level=1.8, size=.5, flicker=.35, shadow=False, name='fire1'),
                              dict(kind='POINT', az=-120, el=0, dist=2.5, col='#ff5a1a', level=1.2, size=.6, flicker=.4, shadow=False, name='fire2'),
                              dict(kind='SPOT', az=175, el=30, dist=4, col='#ffb050', level=2., size=.3, spot=50, name='rim')],
                      mood=dict(shade='#4a1a28', light_tint=.45, rim='#ffb060', rim_amt=.5), sky='smoke'),
    'sunset':  dict(lights=[dict(kind='SUN', az=100, el=8, col='#ff9a50', level=1.3, size=.5, name='sun'),
                            dict(kind='AREA', az=-60, el=30, dist=3, col='#6a5ab0', level=.18, size=1.2, shadow=False, name='sky'),
                            dict(kind='SPOT', az=160, el=12, dist=4, col='#ffc080', level=1.8, spot=45, name='rim')],
                    mood=dict(shade='#5a3a80', light_tint=.4, rim='#ffc090', rim_amt=.45), sky='dusk'),
    'blood':   dict(lights=[dict(kind='SPOT', az=20, el=70, dist=4, col='#ff2030', level=1.6, size=.3, spot=55, name='crimson'),
                            dict(kind='SPOT', az=-170, el=20, dist=4, col='#ff4a3a', level=2.4, size=.2, spot=40, name='rim'),
                            dict(kind='AREA', az=-40, el=-10, dist=3, col='#400010', level=.12, size=1, shadow=False, name='bounce')],
                    mood=dict(shade='#1a0008', shade_amt=.8, light_tint=.55, rim='#ff2040', rim_amt=.6), sky='blood'),
    'dawn':    dict(lights=[dict(kind='SUN', az=165, el=12, col='#ffe0c0', level=1.2, size=.8, name='sun'),
                            dict(kind='AREA', az=10, el=25, dist=3, col='#b8c8f0', level=.2, size=1.5, shadow=False, name='sky'),
                            dict(kind='AREA', az=60, el=40, dist=3, col='#fff4e8', level=.75, size=1.2, name='key')],
                    mood=dict(shade='#6a6aa8', shade_amt=.4, light_tint=.3, rim='#fff0d8', rim_amt=.5), sky='dawn'),
    'candle':  dict(lights=[dict(kind='POINT', az=35, el=-12, dist=.9, col='#ffa040', level=1.3, size=.05, flicker=.15, shadow=False, name='candle'),
                            dict(kind='POINT', az=-150, el=30, dist=3, col='#5a2a10', level=.25, size=.5, shadow=False, name='bounce')],
                    mood=dict(shade='#2a1008', shade_amt=.75, light_tint=.5, rim='#ffb060', rim_amt=.2), sky='interior_warm', prop='candle'),
    'monitor': dict(lights=[dict(kind='AREA', az=60, el=-10, dist=.8, col='#b8d8ff', level=1.3, size=.25, flicker=.05, shadow=False, name='screen'),
                            dict(kind='SPOT', az=-150, el=30, dist=3, col='#6a3aff', level=1., spot=40, name='rim')],
                    mood=dict(shade='#0a1430', shade_amt=.8, light_tint=.45, rim='#8a6aff', rim_amt=.35), sky='interior_cold', prop='monitor'),
    'rim_hero': dict(lights=[dict(kind='SPOT', az=150, el=25, dist=4, col='#ffe0a0', level=3., size=.15, spot=40, name='rimL'),
                             dict(kind='SPOT', az=-150, el=25, dist=4, col='#5ad0ff', level=3., size=.15, spot=40, name='rimR'),
                             dict(kind='AREA', az=0, el=20, dist=3, col='#8a90c0', level=.2, size=1, shadow=False, name='fill')],
                     mood=dict(shade='#1a1a40', shade_amt=.75, light_tint=.4, rim='#fff0c0', rim_amt=.7), sky='void'),
    'horror':  dict(lights=[dict(kind='SPOT', az=0, el=-35, dist=1.3, col='#c8ffb0', level=2., size=.1, spot=70, name='under'),
                            dict(kind='SPOT', az=-175, el=10, dist=4, col='#2a6a3a', level=.8, spot=40, name='rim')],
                    mood=dict(shade='#04120a', shade_amt=.85, light_tint=.5, rim='#6aff8a', rim_amt=.25), sky='void'),
}

def _prop(scene, kind, target):
    t = Vector(target); objs = []
    if kind == 'candle':
        p = _place(scene, target, 35, -12, .9)
        for z, mat, sc in ((p.z - .12, C.toon('wax', '#f0e8d8', '#a08060', .4), (.03, .03, .1)),):
            objs.append(C.prim('cyl', (p.x, p.y, z), sc, mat=mat, ink=.004, vertices=16))
        objs.append(C.prim('sphere', (p.x, p.y, p.z + .01), (.012, .012, .03), mat=C.emissive('flame', '#ffc060', 25.), segments=12, ring_count=8))
    if kind == 'monitor':
        p = _place(scene, target, 60, -10, .8)
        o = C.prim('plane', p, (.2, .13, 1), mat=C.emissive('screen', '#b8d8ff', 2.5)); C.aim(o, t); objs.append(o)
        back = p + (p - t).normalized() * .03
        case = C.prim('cube', back, (.22, .15, .015), mat=C.toon('monitor_case', '#202330', '#08080c', .5), ink=.004)
        case.rotation_euler = o.rotation_euler.copy(); objs.append(case)
    for o in objs: _tag(o)
    return objs

def rig(scene, name='moonlit', target=(0, 0, 1.), level=1., mood=True, props=True, **mood_over):
    """light rig only (+ toon mood, + practical prop if any). target = point the rig is built around."""
    clear(scene); S = RIG_SPECS[name]
    ls = _rig(scene, S['lights'], target, level)
    if mood: toon_reset(); toon_mood(scene, **{**S['mood'], **mood_over})
    if props and S.get('prop'): _prop(scene, S['prop'], target)
    return ls

def _rig_preset(name):
    def f(scene, **o): return rig(scene, name, **o)
    f.__name__ = 'rig_' + name; f.__doc__ = f'light rig {name}: ' + ', '.join(l['name'] for l in RIG_SPECS[name]['lights']); return f

# ------------------------------------------------------------------ looks
# full mood = rig + sky + post chain (ordered: grade -> glow -> lens -> vignette -> grain)
LOOKS = {
    'moonlit':  dict(rig='moonlit', grade='moonlit', post=[('bloom', dict(threshold=.75, strength=.6)), ('vignette', dict(amount=.45))]),
    'neon':     dict(rig='neon', grade='neon', post=[('bloom', dict(threshold=.7, strength=.8)), ('streaks', dict(strength=.35)), ('chroma', dict(amount=.02)), ('vignette', dict(amount=.4))]),
    'firelight': dict(rig='firelight', grade='fire', post=[('fog_glow', dict(threshold=.55, strength=.5)), ('vignette', dict(amount=.5)), ('grain', dict(amount=.05))]),
    'sunset':   dict(rig='sunset', grade='sunset', post=[('bloom', dict(threshold=.75, strength=.6, size=.8)), ('vignette', dict(amount=.3))]),
    'blood':    dict(rig='blood', grade='blood', post=[('mono_red', {}), ('bloom', dict(threshold=.6, strength=.8, tint='#ff4040')), ('chroma', dict(amount=.035)), ('vignette', dict(amount=.7, col='#100000'))]),
    'dawn':     dict(rig='dawn', grade='dawn', post=[('sun_beams', dict(sun=(.5, .55), strength=.35, size=.4)), ('bloom', dict(threshold=.85, strength=.4, size=.8)), ('vignette', dict(amount=.2))]),
    'candle':   dict(rig='candle', grade='candle', post=[('bloom', dict(threshold=.7, strength=.9, size=.7)), ('vignette', dict(amount=.75, size=(.9, .8))), ('grain', dict(amount=.07))]),
    'monitor':  dict(rig='monitor', grade='monitor', post=[('bloom', dict(threshold=.8, strength=.5)), ('chroma', dict(amount=.015)), ('vignette', dict(amount=.6)), ('grain', dict(amount=.08))]),
    'rim_hero': dict(rig='rim_hero', grade='hero', post=[('bloom', dict(threshold=.75, strength=.9, size=.7)), ('star', dict(strength=.3)), ('vignette', dict(amount=.45))]),
    'horror':   dict(rig='horror', grade='horror', post=[('ink_post', dict(strength=.8)), ('chroma', dict(amount=.04)), ('vignette', dict(amount=.8, size=(.85, .7))), ('grain', dict(amount=.12))]),
}

def look(scene, name='moonlit', target=(0, 0, 1.), sky_name=None, post=True, outline=None, **rig_over):
    """full mood preset: rig + toon mood + sky + compositor chain. outline=('hull'|'lineart'|'freestyle', opts)."""
    L = LOOKS[name]; S = RIG_SPECS[L['rig']]
    rig(scene, L['rig'], target, **rig_over)
    SKY_FN[sky_name or S['sky']](scene)
    post_reset(scene)
    if post:
        grade(scene, **GRADES[L['grade']])
        for fn, o in L['post']: POST[fn](scene, **o)
    if outline: ink(scene, outline[0], **(outline[1] if len(outline) > 1 else {}))
    return L

def neutral(scene, target=(0, 0, 1.)):
    """plain readable key/fill/rim (used as the base when previewing single post presets)."""
    clear(scene); toon_reset()
    _rig(scene, [dict(kind='SUN', az=45, el=45, col='#fff4e8', level=1.1, name='key'),
                 dict(kind='SPOT', az=-160, el=25, dist=4, col='#cfe0ff', level=1.6, spot=40, name='rim')], target)
    sky(scene, **SKIES['day']); post_reset(scene)

SKY_FN = {k: _sky_preset(k) for k in SKIES}
POST = dict(glare=glare, bloom=bloom, fog_glow=fog_glow, streaks=streaks, star=star, sun_beams=sun_beams, chroma=chroma,
            vignette=vignette, grain=grain, posterize=posterize, kuwahara=kuwahara, ink_post=ink_post, grade=grade, mono_red=mono_red)
POST.update({'grade_' + k: _grade_preset(k) for k in GRADES})
RIGS = {k: _rig_preset(k) for k in RIG_SPECS}

def apply(scene, name, **opts):
    """apply any preset by name: look / rig_<name> / sky_<name> / post name / grade_<name> / ink_<method>."""
    if name in LOOKS: return look(scene, name, **opts)
    if name.startswith('rig_') and name[4:] in RIGS: return RIGS[name[4:]](scene, **opts)
    if name.startswith('sky_') and name[4:] in SKY_FN: return SKY_FN[name[4:]](scene, **opts)
    if name.startswith('ink_'): return ink(scene, name[4:], **opts)
    if name in POST: return POST[name](scene, **opts)
    raise KeyError(name)

def names():
    return dict(looks=list(LOOKS), rigs=['rig_' + k for k in RIGS], skies=['sky_' + k for k in SKY_FN],
                post=list(POST), ink=['ink_hull', 'ink_lineart', 'ink_freestyle', 'ink_none'])

# ---------------------------------------------------------------- preview
def _test_set():
    stone = C.toon('stone', '#6a6a78', '#2a2a40', .55); wood = C.toon('wood', '#6a4030', '#2a1420', .55)
    plaster = C.toon('plaster', '#c8c0b0', '#5a5070', .5); roof = C.toon('roof', '#2a2c3a', '#0a0a14', .5)
    C.prim('plane', (0, 2, 0), (14, 14, 1), mat=stone)
    for x in range(-6, 7, 2):
        C.prim('cube', (x, 4.2, .9), (.98, .18, .9), mat=plaster, ink=.02)
        C.prim('cube', (x, 4.0, 1.86), (1.0, .4, .06), mat=roof, ink=.015)
    for x in (-1.9, 1.9):
        C.prim('cyl', (x, 1.6, 1.6), (.16, .16, 1.6), mat=wood, ink=.015, vertices=16)
    C.prim('cube', (0, 1.6, 3.15), (2.4, .2, .12), mat=wood, ink=.015)
    C.prim('cube', (0, 1.6, 2.75), (2.1, .14, .08), mat=wood, ink=.012)
    for x in (-3.2, 3.4):
        C.prim('cube', (x, .4, .5), (.22, .22, .5), mat=stone, ink=.012)
        C.prim('cube', (x, .4, 1.12), (.18, .18, .12), mat=C.emissive('lantern', '#ffd08a', 4.), ink=.01)
    for x, y, h in ((-9, 14, 6), (-4, 16, 9), (3, 15, 7), (8, 13, 5)):
        C.prim('cube', (x, y, h / 2), (1.8, 1.8, h / 2), mat=roof, ink=.03)
    for k in range(5):
        C.prim('cube', (-1.2 + k * .55, -1.1 + (k % 2) * .3, .03), (.22, .22, .03), mat=stone, ink=.006)

def preview(argv=None):
    """render one test shot (CC0 VRM actor + small yard set) with every preset -> <out>/<preset>.png + times json.
    blender -b --python-expr "import sys; sys.path.insert(0, '.'); from ak3 import look; look.preview()" -- \\
        [--only look_,post_bloom] [--res 540x960] [--samples 4] [--out out/look]      (run from blender/, no --factory-startup)"""
    import sys, os, time, json
    from . import vrm as V
    a = argv if argv is not None else (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    W, H = map(int, opt('--res', '540x960').split('x')); out = opt('--out', 'out/look'); only = opt('--only', '')
    os.makedirs(out, exist_ok=True)
    sc = C.reset(W, H, int(opt('--samples', '4'))); _test_set()
    h = V.Actor('hero', 'hunter', expr='angry'); h.sword('R')
    h.pose(hip_drop=.1, spine=(8, 0, 0), chest=(0, -15, 0),
           hand_R=(-.06, -.38, 1.12), hand_L=(.06, -.32, 1.02), elbow_R=(-.6, .3, 1.0), elbow_L=(.6, .3, .9),
           foot_L=(.16, -.35, .12), foot_R=(-.16, .38, .12), knee_L=(.2, -1, .5), knee_R=(-.2, -1, .5), grip=(1, 1))
    C.camera((-1.25, -3.1, .55), (0, .2, 1.15), 30)
    T = (0, 0, 1.)

    def base(fn):   # post presets are shown on top of the plain moonlit rig + night sky
        return lambda: (rig(sc, 'moonlit', T), SKY_FN['night'](sc), post_reset(sc), ink(sc, 'hull'), fn())
    jobs = [('look_' + n, lambda n=n: (ink(sc, 'hull'), look(sc, n, T))) for n in LOOKS]
    jobs += [('rig_' + n, lambda n=n: (ink(sc, 'hull'), rig(sc, n, T), SKY_FN[RIG_SPECS[n]['sky']](sc), post_reset(sc))) for n in RIGS]
    jobs += [('grade_' + n, base(lambda n=n: POST['grade_' + n](sc))) for n in GRADES]
    jobs += [('sky_' + n, lambda n=n: (neutral(sc, T), ink(sc, 'hull'), SKY_FN[n](sc))) for n in SKIES]
    for n, f in (('none', lambda: None), ('bloom', lambda: bloom(sc, threshold=.6, strength=1.)), ('fog_glow', lambda: fog_glow(sc)),
                 ('streaks', lambda: streaks(sc, threshold=.6, strength=.8)), ('star', lambda: star(sc, threshold=.6, strength=.8)),
                 ('sun_beams', lambda: sun_beams(sc, sun=(.5, .62), threshold=.6, strength=.8)), ('chroma', lambda: chroma(sc, .06)),
                 ('vignette', lambda: vignette(sc, .8)), ('grain', lambda: grain(sc, .18)), ('posterize', lambda: posterize(sc, 5, 1.)),
                 ('kuwahara', lambda: kuwahara(sc, 6, 1.)), ('ink_post', lambda: ink_post(sc, 1., width=2)),
                 ('grade_teal_orange', lambda: POST['grade_teal_orange'](sc)), ('grade_bleach', lambda: POST['grade_bleach'](sc))):
        jobs.append(('post_' + n, base(f)))
    jobs += [('ink_' + m, lambda m=m: (neutral(sc, T), ink(sc, m))) for m in ('hull', 'lineart', 'freestyle', 'none')]
    jobs.append(('ink_hull+post', lambda: (neutral(sc, T), ink(sc, 'hull', boost=1.4), ink_post(sc, 1.))))

    tf = os.path.join(out, 'times_%s.json' % (only.replace(',', '_')[:40] or 'all'))
    times = json.load(open(tf)) if os.path.exists(tf) else {}
    for name, fn in [j for j in jobs if not only or any(j[0].startswith(o) for o in only.split(','))]:
        fn(); p = os.path.join(out, name + '.png')
        if name.startswith('ink_'): C.render(p)   # warm-up: timings exclude shader compiles
        t = time.time(); C.render(p); times[name] = round(time.time() - t, 1)
        print('RENDERED', name, times[name], flush=True); json.dump(times, open(tf, 'w'), indent=1)
    return times
