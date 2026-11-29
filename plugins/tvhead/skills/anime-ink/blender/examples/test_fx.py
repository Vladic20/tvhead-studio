"""ak3.fx preview: blender -b -P examples/test_fx.py -- <preset> [frame] [--anim]   (writes out/fx_<preset>.png|_####.png)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, math
from mathutils import Vector
from ak3 import core as C, fx as F

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['water']
preset = argv[0]; anim = '--anim' in argv
nums = [a for a in argv[1:] if a.lstrip('-').isdigit()]
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')

def stage(sky='#070a1c', ground='#141626', moon=True):
    sc = C.reset(540, 960, 8, 24); sc.frame_start, sc.frame_end = 1, 72
    C.world(sky, 1.)
    C.prim('plane', (0, 4, 0), (30, 30, 1), mat=C.toon('ground', ground, '#05060e', .6))
    C.sun((-.3, .7, -.6), '#8aa0e0', 1.4)
    if moon: C.prim('sphere', (-4.5, 40, 31), (3, 3, 3), mat=C.emissive('moon', '#fff4d8', 3.), segments=24, ring_count=12)
    for x, y, h in ((-5, 14, 7), (-2.5, 18, 11), (3, 15, 8), (6, 20, 13), (0, 24, 9)):
        C.prim('cube', (x, y, h / 2), (1.2, 1.2, h / 2), mat=C.toon('silo', '#0e1024', '#05060e', .5, '#3a4a8a', .3))
    cam = C.camera((0, -6.2, 1.5), (0, 0, 1.45), 32)
    F.glow(.85, .8)
    return sc, cam

def swing():
    """big S-shaped sword swing in front of the camera (tail first)."""
    return [(-1.4, .3, .5), (-1.1, 0, 2.2), (.1, -.3, 2.8), (1.2, -.1, 1.9), (.3, .2, .9), (-.8, -.1, 1.3), (-.2, -.4, 2.2), (1.3, -.2, 2.5)]

def actor(kind='hunter'):
    from ak3 import vrm as Vr
    h = Vr.Actor('hero', kind, expr='angry'); h.sword('R')
    return h

S0, S1 = 4, 64          # trail timing for the 3 s animations (rendered on twos -> 12 fps)
still = {}
sc, cam = stage()
if preset in F.TRAILS:
    kw = dict(water=dict(width=.6), fire=dict(width=.62), thunder=dict(width=.5), wind=dict(width=.7),
              flower=dict(width=.6), ice=dict(width=.55), void=dict(width=.62))[preset]
    if preset == 'thunder': C.world('#0a0a20', 1.); F.glow(.95, .35, 5)   # white-hot bolts: softer bloom
    F.trail(preset, swing(), S0, S1, **kw)
    still[preset] = 30
elif preset == 'lightning':
    C.world('#0a0c26', 1.)
    F.lightning([(-.6, 8, 9), (.2, 6, 5), (-.3, 4, 2.2), (.4, 3, 0)], 2, 20, jag=.14, branches=6, thick=.03, up=(0, -1, 0))
    F.cracks((.4, 3, 0), 6, 40, 1.5, 7, '#ffe23a', 3)
    still[preset] = 8
elif preset == 'wind_spiral':
    F.wind_spiral((0, 1, 0), (0, 1, 3.4), 1, 60, .3, 1.5, 6, 2.6); F.dust((0, 1, 0), 1, 40, 14, 1.8)
    still[preset] = 30
elif preset == 'petal_storm':
    F.petal_storm((0, 1, 0), 1, 60, 220, 1.8, 3.2); still[preset] = 36
elif preset == 'ice_shards':
    F.ice_shards([(-1.8, 4, 0), (-.5, 2, 0), (.6, .5, 0), (1.2, -1, 0)], 2, 60, 22, .9, spread=.6)
    F.cracks((-1.8, 4, 0), 2, 40, 1., 5, '#9adfff', 2, .04)
    still[preset] = 24
elif preset == 'tendrils':
    C.world('#0a0414', 1.)
    F.tendrils((0, 1, 0), 1, 60, 9, 2.4, (0, 0, 1), .8, thick=.07)
    F.cracks((0, 1, 0), 1, 50, 1.6, 9, '#9a3aff', 5)
    F.embers((0, 1, 1), (2.5, 1.5, 2), 1, 60, 40, '#b06aff', seed=3)
    still[preset] = 26
elif preset in ('slash', 'slash_ink'):
    if preset == 'slash_ink':   # ink rim reads on a bright manga backdrop
        for o in bpy.data.objects:
            if o.active_material and o.active_material.name.startswith(('silo', 'ground')): o.hide_render = True
        F.speed_lines(cam, 1, 72, 'radial', '#ffffff', bg='#c8202a', bg2='#ffd8a0', thresh=.6, density=70)
    F.slash((0, 0, 1.6), 1.25, 215, -35, 2, 14, .3, '#7ad8ff', ink=preset == 'slash_ink', ax=(1, 0, .25), ay=(0, .3, 1))
    F.slash((0, 0, 1.4), 1.0, 160, 20, 4, 16, .16, '#ffffff', ink=preset == 'slash_ink', ax=(1, 0, -.4), ay=(0, .2, 1))
    still[preset] = 7
elif preset == 'impact':
    F.impact((0, 0, 1.5), 2, 14, 1.4, '#ffc23a'); F.sparks((0, 0, 1.5), 2, 18, 50, 6, direction=(0, -1, .5), spread=1.2)
    still[preset] = 5
elif preset == 'shockwave':
    F.shockwave((0, 1, .03), 2, 24, 3.2, '#9adfff'); F.dust((0, 1, 0), 2, 30, 18, 2.2); F.debris((0, 1, .1), 2, 30, 18, 4.5)
    still[preset] = 10
elif preset == 'cracks':
    cam.location = (0, -4.5, 3.2); C.aim(cam, (0, 1, 0))
    F.cracks((0, 1, 0), 2, 40, 2.4, 10, '#ff6a1a', 1); F.debris((0, 1, .1), 2, 30, 14, 3.5); still[preset] = 14
elif preset == 'debris':
    F.debris((0, 1, .1), 2, 40, 40, 5.5, spread=.8); F.dust((0, 1, 0), 2, 36, 14, 1.6); still[preset] = 9
elif preset == 'sparks':
    C.world('#05060e', 1.)
    F.sparks((0, 0, 1.5), 2, 24, 120, 7, spread=1.3); F.flash_light((0, -.3, 1.5), 2, 12, '#ffb03a', 800)
    still[preset] = 6
elif preset == 'embers':
    C.world('#140608', 1.); F.embers((0, 1, 1.2), (4, 2, 2.6), 1, 72, 140, '#ff9a3a', rise=.6); still[preset] = 40
elif preset == 'smoke':
    F.smoke((0, 1, .2), 1, 50, 18, .8, rise=.5); still[preset] = 20
elif preset == 'dust':
    F.dust((0, .5, 0), 1, 36, 20, 2.); still[preset] = 14
elif preset == 'rain':
    C.world('#0a1022', 1.); F.rain((0, 4, 0), (10, 14, 8), 1, 72, 320, 14., splashes=120); still[preset] = 30
elif preset in ('speed_radial', 'speed_parallel'):
    m = 'radial' if preset == 'speed_radial' else 'parallel'
    for o in bpy.data.objects:
        if o.active_material and o.active_material.name.startswith(('silo', 'ground')): o.hide_render = True
    F.speed_lines(cam, 1, 72, m, '#ffffff', bg='#c8202a' if m == 'radial' else '#1a2a8a', bg2='#ffd8a0' if m == 'radial' else '#3a6ad8',
                  angle=-12., thresh=.6 if m == 'radial' else .58, density=70 if m == 'radial' else 40)
    still[preset] = 10
elif preset in ('aura', 'afterimage', 'sword_trail'):
    C.world('#0a0c22', 1.)
    C.point((.9, -.6, 2.), '#6ab0ff', 220, .2).data.use_shadow = False   # point shadows on a VRM are very slow on CPU
    if preset == 'aura':   # procedural Char: an aura over a full VRM takes >15 min/frame on a CPU-only box
        from ak3 import char as Ch
        h = Ch.Char('hero', 'hunter', expr='angry', hand_pose=('fist', 'fist'))
        h.pose(hip_drop=.12, spine=(8, 0, 0), chest=(0, -15, 0), hand_R=(-.3, -.3, 1.05), hand_L=(.3, -.3, 1.05),
               elbow_R=(-.6, .3, 1.0), elbow_L=(.6, .3, 1.0))
        F.aura(h.parts, 1, 60, '#ff5a1a', '#ffe07a', .05, strength=1.4)
        F.embers((0, 0, 1), (1.4, 1, 2), 1, 60, 50, '#ffa04a')
        C.set_cam(cam, (-.6, -3.6, 1.3), (0, 0, 1.0), 34)
        still[preset] = 24
    else:
        h = actor()
    if preset == 'afterimage':
        for f, x in ((1, -1.6), (16, 1.4)):
            h.pose(loc=(x, 0, 0), yaw=-90, hip_drop=.18, spine=(15, 0, 0), chest=(0, -20, 0), hand_R=(-.06, -.5, 1.0),
                   hand_L=(.06, -.42, .95), foot_L=(.2, -.45, .12), foot_R=(-.2, .5, .2), knee_L=(.2, -1, .5), knee_R=(-.2, -1, .5),
                   grip=(1, 1), frame=f)
        F.afterimage(h.meshes, 2, 14, 2, 6, '#6ad0ff')
        F.speed_lines(cam, 1, 30, 'parallel', '#ffffff', angle=0., thresh=.7, density=30)
        C.set_cam(cam, (0, -4.6, 1.1), (0, 0, 1.), 32)
        still[preset] = 15
    elif preset == 'sword_trail':
        poses = [(1, (-.25, -.25, 1.65), (-.3, -.2, 1.5)), (6, (-.1, -.55, 1.5), (-.1, -.45, 1.35)),
                 (10, (.25, -.5, 1.0), (.2, -.4, .95)), (14, (.35, -.25, .8), (.3, -.2, .8))]
        for f, hr, hl in poses:
            h.pose(hip_drop=.15, spine=(10, 0, 0), chest=(0, -20, 0), hand_R=hr, hand_L=hl, elbow_R=(-.6, .3, 1.0),
                   elbow_L=(.6, .3, .9), foot_L=(.18, -.35, .12), foot_R=(-.18, .38, .12), knee_L=(.2, -1, .5),
                   knee_R=(-.2, -1, .5), grip=(1, 1), frame=f)
        rails = F.sword_rails(h.sword_root, 1, 14, .15, 1.0)
        F.fire_trail(rails=rails, start=1, end=22, grow=.6, lag=.35)
        C.set_cam(cam, (-.6, -3.6, 1.3), (0, 0, 1.15), 34)
        still[preset] = 12
else:
    raise SystemExit('unknown preset ' + preset)

os.makedirs(OUT, exist_ok=True)
if anim:
    sc.frame_start, sc.frame_end, sc.frame_step = 1, 72, 2
    sc.render.filepath = os.path.join(OUT, f'fx_{preset}_'); sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(animation=True)
else:
    f = int(nums[0]) if nums else still[preset]
    sc.frame_set(f); C.render(os.path.join(OUT, f'fx_{preset}.png'))
