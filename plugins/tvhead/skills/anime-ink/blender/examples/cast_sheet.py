"""Preview renders of the cast library (EEVEE toon, CPU-friendly):
  blender -b -P examples/cast_sheet.py -- cast  out/cast      # every preset: full body + face close-up
  blender -b -P examples/cast_sheet.py -- poses out/poses kaito  # the six fight poses of one preset
Then assemble with examples/cast_contact.py (Pillow) or any image tool."""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, math
from mathutils import Vector
from ak3 import core as C, cast

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
mode = args[0] if args else 'cast'; out = args[1] if len(args) > 1 else 'out/cast'
names = args[2].split(',') if len(args) > 2 else (cast.ROSTER if mode == 'cast' else ['kaito'])
W, H, S = 360, 640, 2
os.makedirs(out, exist_ok=True)

def stage():
    sc = C.reset(W, H, S); C.world('#141a2c', .7)
    g = C.prim('cyl', (0, 0, -.01), (3, 3, .01), mat=C.toon('floor', '#1c2030', '#0a0c16', .6), vertices=48)
    C.sun((-.5, .7, -.55), '#ffe6cc', 3.2)
    C.point((1.2, 1.4, 1.9), '#4ab0ff', 260, .2, shadow=False)
    C.point((-1.4, .9, 1.4), '#ff5a8a', 160, .2, shadow=False)
    return sc

def head_of(a):
    if isinstance(a, cast.Creature):
        return a.J['head'].matrix_world.translation + Vector((0, -.1, .05)) * a.root.scale.x, 1.5 * a.root.scale.x
    hb = a.bone_world('J_Bip_C_Head'); return hb + Vector((0, 0, .07 * a.H / 1.545 * a.scale)), .55 * a.H / 1.545 * a.scale

def shoot(a, tag, face=True):
    bpy.context.view_layer.update()
    cr = isinstance(a, cast.Creature)
    h = 2.3 if cr else a.H * a.scale + .25
    if not face: h += .7   # pose sheets: room for jumps and raised blades
    cam = C.camera((-1.2 * h / 1.8, -3.1 * h / 1.8, h * .5), (0, 0, h * .47), 40)
    C.speed(S); t = time.time(); C.render(f'{out}/{tag}_body.png'); tb = time.time() - t
    if face:
        p, d = head_of(a)
        C.set_cam(cam, p + Vector((-.35 * d, -1. * d, .02)), p, 50)
        bpy.context.scene.render.resolution_y = W
        t = time.time(); C.render(f'{out}/{tag}_face.png'); tf = time.time() - t; bpy.context.scene.render.resolution_y = H
    else: tf = 0.
    print('SHOT', tag, 'body %.1fs face %.1fs' % (tb, tf), 'mats', len(bpy.data.materials), flush=True)

for n in names:
    if mode == 'cast':
        stage(); a = cast.spawn(n, pose='stance'); shoot(a, n)
    else:
        for p in cast.POSES:
            stage(); a = cast.spawn(n, pose=p); shoot(a, f'{n}_{p}', face=False)
