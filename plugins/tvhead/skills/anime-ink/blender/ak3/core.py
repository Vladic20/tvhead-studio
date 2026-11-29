"""Blender toon toolkit: scene, cel materials, ink hull outlines, lights, camera. Run inside Blender 5.2 (bpy)."""
import bpy, math, os
from mathutils import Vector, Euler

def hexc(h, a=1.):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x ** 2.2 for x in c) + (a,)

def _purge_caches():
    import sys
    for name, mod in list(sys.modules.items()):
        if not name.startswith('ak3'):
            continue
        for v in list(vars(mod).values()):
            if isinstance(v, dict) and v:
                v.clear() if any(isinstance(x, bpy.types.ID) for x in v.values()) else None


def reset(W=1080, H=1920, samples=16, fps=24):
    global INK
    _purge_caches(); INK = None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples = samples
    except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.fps = fps
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    sc.render.film_transparent = False
    try:
        sc.eevee.use_shadows = True
        sc.eevee.shadow_ray_count = 1; sc.eevee.shadow_step_count = 4
    except Exception: pass
    w = bpy.data.worlds.new('w'); sc.world = w
    nt = w.node_tree if w.node_tree else None
    if nt is None:
        w.use_nodes = True; nt = w.node_tree
    nt.nodes['Background'].inputs[0].default_value = hexc('#05060c')
    nt.nodes['Background'].inputs[1].default_value = 1.
    return sc

def world(col, strength=1.):
    nt = bpy.context.scene.world.node_tree
    nt.nodes['Background'].inputs[0].default_value = hexc(col) if isinstance(col, str) else col
    nt.nodes['Background'].inputs[1].default_value = strength

_MATS = {}

def toon(name, base, shade=None, shade_amt=.55, rim='#ffffff', rim_amt=0., spec=0., soft=.06, tex=None,
         split=.5, emit_light=.12, ink=False, alpha=False, tint=None):
    """Cel material: Diffuse -> ShaderToRGB -> hard 2-tone ramp (+ narrow soft edge), coloured light tint,
    fresnel rim, optional hard specular, optional image texture multiplied on base."""
    key = (name, base, shade, shade_amt, rim, rim_amt, spec, tex if isinstance(tex, (str, type(None))) else tex.name, split, alpha, tint)
    if key in _MATS: return _MATS[key]
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = N.new('ShaderNodeShaderToRGB'); L.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new('ShaderNodeRGBToBW'); L.new(s2r.outputs[0], bw.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'EASE'
    cr.elements[0].position = max(0, split * .5 - soft); cr.elements[0].color = (0, 0, 0, 1)
    cr.elements[1].position = split * .5 + soft; cr.elements[1].color = (1, 1, 1, 1)
    L.new(bw.outputs[0], ramp.inputs[0])
    if tex:
        img = bpy.data.images.load(tex, check_existing=True) if isinstance(tex, str) else tex
        ti = N.new('ShaderNodeTexImage'); ti.image = img; ti.interpolation = 'Cubic'
        uv = N.new('ShaderNodeTexCoord'); L.new(uv.outputs['UV'], ti.inputs[0])
        basec = ti.outputs[0]; alpha_out = ti.outputs[1]
        # texture painted over base where alpha
        mixb = N.new('ShaderNodeMix'); mixb.data_type = 'RGBA'
        mixb.inputs[6].default_value = hexc(base); L.new(alpha_out, mixb.inputs[0]); L.new(basec, mixb.inputs[7])
        basec = mixb.outputs[2]
        if alpha:
            for lk in list(mixb.inputs[0].links): nt.links.remove(lk)
            mixb.inputs[0].default_value = 1.
        if tint:
            tm = N.new('ShaderNodeMix'); tm.data_type = 'RGBA'; tm.blend_type = 'MULTIPLY'; tm.inputs[0].default_value = 1.
            L.new(basec, tm.inputs[6]); tm.inputs[7].default_value = hexc(tint); basec = tm.outputs[2]
    else:
        rgbn = N.new('ShaderNodeRGB'); rgbn.outputs[0].default_value = hexc(base); basec = rgbn.outputs[0]
    sh = N.new('ShaderNodeMix'); sh.data_type = 'RGBA'; sh.blend_type = 'MULTIPLY'
    sh.inputs[0].default_value = shade_amt; L.new(basec, sh.inputs[6])
    sh.inputs[7].default_value = hexc(shade or '#3a3070')
    lit = N.new('ShaderNodeMix'); lit.data_type = 'RGBA'
    L.new(ramp.outputs[0], lit.inputs[0]); L.new(sh.outputs[2], lit.inputs[6]); L.new(basec, lit.inputs[7])
    # coloured light: multiply by normalised light colour a bit
    tint = N.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = emit_light; L.new(lit.outputs[2], tint.inputs[6]); L.new(s2r.outputs[0], tint.inputs[7])
    cur = tint.outputs[2]
    if rim_amt > 0:
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35
        rr = N.new('ShaderNodeValToRGB'); rr.color_ramp.interpolation = 'CONSTANT'
        rr.color_ramp.elements[1].position = .55
        L.new(lw.outputs['Facing'], rr.inputs[0])
        mr = N.new('ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = rim_amt
        L.new(rr.outputs[0], mr.inputs[0])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'ADD'
        L.new(mr.outputs[0], mx.inputs[0]); L.new(cur, mx.inputs[6]); mx.inputs[7].default_value = hexc(rim)
        cur = mx.outputs[2]
    if spec > 0:
        gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .25
        s2 = N.new('ShaderNodeShaderToRGB'); L.new(gl.outputs[0], s2.inputs[0])
        b2 = N.new('ShaderNodeRGBToBW'); L.new(s2.outputs[0], b2.inputs[0])
        r2 = N.new('ShaderNodeValToRGB'); r2.color_ramp.interpolation = 'CONSTANT'; r2.color_ramp.elements[1].position = .5
        L.new(b2.outputs[0], r2.inputs[0])
        m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = spec
        L.new(r2.outputs[0], m2.inputs[0])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'ADD'
        L.new(m2.outputs[0], mx.inputs[0]); L.new(cur, mx.inputs[6]); mx.inputs[7].default_value = (1, 1, 1, 1)
        cur = mx.outputs[2]
    em = N.new('ShaderNodeEmission'); L.new(cur, em.inputs[0])
    if tex and alpha:
        tr = N.new('ShaderNodeBsdfTransparent'); ms = N.new('ShaderNodeMixShader')
        L.new(alpha_out, ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
        L.new(ms.outputs[0], out.inputs[0])
        try: m.surface_render_method = 'DITHERED'
        except Exception: m.blend_method = 'HASHED'
    else:
        L.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m

def emissive(name, col, strength=4.):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    N = m.node_tree.nodes
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = hexc(col) if isinstance(col, str) else col
    e.inputs[1].default_value = strength
    m.node_tree.links.new(e.outputs[0], out.inputs[0])
    return m

def emissive_tex(name, path, strength=3.):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N = nt.nodes
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    ti = N.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(path, check_existing=True)
    e = N.new('ShaderNodeEmission'); e.inputs[1].default_value = strength
    nt.links.new(ti.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs[0])
    return m

def pbr(name, col, rough=.5, metal=0., emit=None, emit_s=0.):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = hexc(col)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = hexc(emit); b.inputs['Emission Strength'].default_value = emit_s
    return m

INK = None
def ink_mat(col='#0a0710'):
    global INK
    if INK is None:
        INK = emissive('INK', hexc(col), 1.)
        INK.use_backface_culling = True
        try: INK.use_backface_culling_shadow = True
        except Exception: pass
    return INK

def outline(o, thick=.012, col='#0a0710'):
    if o.type != 'MESH': return
    s = o.modifiers.new('ink', 'SOLIDIFY'); s.thickness = -thick; s.use_flip_normals = True
    s.offset = 1.; s.use_rim = False
    s.material_offset = len(o.data.materials)
    o.data.materials.append(ink_mat(col))
    o.visible_shadow = True

def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o

def new_mesh_obj(name, verts, faces, mat=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); link(o)
    if mat: o.data.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o

def prim(kind, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), mat=None, name=None, ink=0., **kw):
    fn = {'cube': bpy.ops.mesh.primitive_cube_add, 'sphere': bpy.ops.mesh.primitive_uv_sphere_add,
          'cyl': bpy.ops.mesh.primitive_cylinder_add, 'cone': bpy.ops.mesh.primitive_cone_add,
          'plane': bpy.ops.mesh.primitive_plane_add, 'torus': bpy.ops.mesh.primitive_torus_add,
          'ico': bpy.ops.mesh.primitive_ico_sphere_add}[kind]
    fn(location=loc, rotation=rot, **kw)
    o = bpy.context.active_object
    if name: o.name = name
    o.scale = scale
    if mat: o.data.materials.append(mat)
    if ink: outline(o, ink)
    return o

def smooth(o, levels=0, bevel=0.):
    if bevel:
        b = o.modifiers.new('bv', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    if levels:
        s = o.modifiers.new('ss', 'SUBSURF'); s.levels = levels; s.render_levels = levels
    for p in o.data.polygons: p.use_smooth = True
    return o

def sun(direction=(-.5, .4, -.8), col='#ffffff', energy=4., angle=2.):
    d = bpy.data.lights.new('sun', 'SUN'); d.energy = energy; d.color = hexc(col)[:3]; d.angle = math.radians(angle)
    o = bpy.data.objects.new('sun', d); link(o)
    o.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
    return o

def point(loc, col='#ffffff', energy=200., radius=.1, kind='POINT', size=1., spot=None):
    d = bpy.data.lights.new('l', kind); d.energy = energy; d.color = hexc(col)[:3]
    if kind == 'AREA': d.size = size
    else: d.shadow_soft_size = radius
    if kind == 'SPOT' and spot: d.spot_size = math.radians(spot)
    o = bpy.data.objects.new('l', d); link(o); o.location = loc
    return o

def aim(o, target, up='Y'):
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat('-Z', up).to_euler()

def camera(loc, target, lens=35., roll=0., dof=None, fstop=2.8):
    cd = bpy.data.cameras.new('cam'); cd.lens = lens; cd.clip_start = .02; cd.clip_end = 400
    c = bpy.data.objects.new('cam', cd); link(c); bpy.context.scene.camera = c
    c.location = loc; aim(c, target)
    c.rotation_euler.rotate_axis('Z', math.radians(roll))
    if dof:
        cd.dof.use_dof = True; cd.dof.focus_distance = dof; cd.dof.aperture_fstop = fstop
    return c

def set_cam(c, loc, target, lens=None, roll=0., dof=None):
    c.location = loc; aim(c, target); c.rotation_euler.rotate_axis('Z', math.radians(roll))
    if lens: c.data.lens = lens
    if dof: c.data.dof.focus_distance = dof

def render(path):
    sc = bpy.context.scene
    sc.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
