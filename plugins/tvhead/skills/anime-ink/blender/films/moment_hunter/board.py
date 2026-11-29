"""Storyboard stills for «Охотник за моментами: Забвение» — one key frame per shot from shots.json.
    blender -b -P films/moment_hunter/board.py -- out/board [W H samples] [shot numbers, e.g. 1,5,20]
Then: ffmpeg -i out/board/s%02d.png -vf "scale=270:480,tile=5x5" out/board_sheet.jpg"""
import sys, os, time, math, traceback
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import bpy
from mathutils import Vector
from ak3 import core as C, library as L, cast, cams as K, look as LK, fx as FX

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = a[0] if a else 'out/board'
W, H, S = (int(a[1]), int(a[2]), int(a[3])) if len(a) > 3 else (540, 960, 8)
ONLY = {int(x) for x in a[4].split(',')} if len(a) > 4 else None
os.makedirs(OUT, exist_ok=True)

def anchor(Sx, k, d=((0, 0, 0), 0)):
    v = Sx['anchors'].get(k)
    if v is None: return d
    return (tuple(v.get('pos', v.get('loc'))), v.get('yaw', 0)) if isinstance(v, dict) else (tuple(v), 0)

def put(name, Sx, k, yaw=None, pose='stance', expr=None, s=1., off=(0, 0, 0), weapon=None, look=None):
    p, y = anchor(Sx, k)
    p = tuple(p[i] + off[i] for i in range(3))
    if look is not None: yaw = math.degrees(math.atan2(look[0] - p[0], -(look[1] - p[1])))
    o = cast.spawn(name, loc=p, yaw=y if yaw is None else yaw, pose=pose, expr=expr,
                   weapon=(name not in ('lumi',)) if weapon is None else weapon)
    if s != 1 and isinstance(o, cast.Creature): o.root.scale = (s,) * 3
    bpy.context.view_layer.update(); ACT.append(o); return o

ACT = []; RIG = [None]   # actors / camera rig of the last built shot (used by film.py)

def cam(sh): r = K.Rig(sh); RIG[0] = r; return r

def setcam(Sx, k):
    c = Sx['cams'][k]; RIG[0] = K.Rig(dict(loc=c['loc'], target=c['target'], lens=c['lens'], roll=c.get('roll', 0), fstop=8))

def face_at(o, target):
    """turn an actor/creature (yaw) toward a world point."""
    obj = o.arm if hasattr(o, 'arm') else o.root
    d = Vector(target) - obj.matrix_world.translation
    obj.rotation_euler.z = math.atan2(d.x, -d.y); bpy.context.view_layer.update()

def axcam(t, back=3., up=0., x=.5, lens=28, roll=0, fstop=4):
    """camera on the alley axis (-Y of target) so it never ends up inside the narrow walls"""
    t = Vector(t); RIG[0] = K.Rig(dict(loc=tuple(t + Vector((x, -back, up))), target=tuple(t), lens=lens, roll=roll, fstop=fstop)); return RIG[0]

def head(o): return K.focus(o, 'head') if hasattr(o, 'arm') else o.root.matrix_world.translation + Vector((0, 0, 2.2 * o.root.scale.z))

# ---------------- shots ----------------
def s1():   # eye ECU of Kaito
    Sx = L.location('city.neon_street', seed=2, rain_n=0); k = put('kaito', Sx, 'hero', expr='focus')
    cam(K.eye_ecu(k, dist=.55, lens=70)); RIG[0].cam.data.dof.aperture_fstop = 4.; LK.apply(bpy.context.scene, 'bloom'); return 1
def s2():   # rooftop wide, rain
    Sx = L.location('city.rooftop'); k = put('kaito', Sx, 'hero', expr='focus')
    cam(K.wide(k, dist=4.2, look_up=1.2)); FX.rain(center=tuple(Vector(anchor(Sx, 'hero')[0]) + Vector((0, 3, 0))), end=24); return 12
def s3():   # Lumi in the studio
    Sx = L.location('domain.streamer_room'); l = put('lumi', Sx, 'stand', expr='smile')
    cam(K.medium(l)); return 1
def s4():   # Lumi shocked, crash zoom
    Sx = L.location('domain.streamer_room'); l = put('lumi', Sx, 'stand', expr='wide')
    cam(K.face_cu(l)); FX.sparks(loc=tuple(head(l) + Vector((.3, -.3, 0))), col='#3affd0', end=14); return 6
def s5():   # hand on the hilt
    Sx = L.location('city.rooftop'); k = put('kaito', Sx, 'hero', pose='stance', expr='focus')
    cam(K.hand_insert(k)); return 1
def s6():   # low hero
    Sx = L.location('city.rooftop'); k = put('kaito', Sx, 'hero', pose='stance', expr='angry')
    cam(K.low_hero(k)); FX.embers(center=tuple(K.focus(k, 'hips')), end=48); return 24
def s7():   # mentor close-up
    Sx = L.location('nature.interior'); o = put('oboro', Sx, 'hero', expr='calm')
    cam(K.face_cu(o)); return 1
def s8():   # dash into the monitor
    Sx = L.location('domain.streamer_room'); k = put('kaito', Sx, 'stand', pose='dash', expr='angry')
    cam(K.full(k, side=-1)); FX.dust(loc=anchor(Sx, 'stand')[0], end=30); return 12
def s9():   # spiders crawl out of the screens
    Sx = L.location('domain.screen_lair'); k = put('kaito', Sx, 'hero', expr='angry')
    sp = [put('glitch', Sx, 'rival', off=(dx, dy, 0)) for dx, dy in ((-1.2, 1.5), (0, 0), (1.4, 1.0))]
    for g in sp: face_at(g, anchor(Sx, 'hero')[0])
    face_at(k, anchor(Sx, 'rival')[0]); cam(K.monster_wide(k, sp[1], other_h=.6, back=2.6, lens=20)); return 1
def s10():  # dash, dutch
    Sx = L.location('domain.screen_lair'); k = put('kaito', Sx, 'hero', pose='dash', expr='angry')
    face_at(k, anchor(Sx, 'rival')[0]); cam(K.dutch(k)); FX.dust(loc=anchor(Sx, 'hero')[0], end=30); return 8
def s11():  # horizontal slash
    Sx = L.location('domain.screen_lair'); k = put('kaito', Sx, 'hero', pose='slash', expr='shout')
    g = put('glitch', Sx, 'hero', off=(0, -1.3, 0)); face_at(k, K.focus(g, .3))
    c = K.focus(k, 'chest'); cam(K.medium(k, side=-1, dist=2.4))
    FX.slash(center=tuple(c), radius=1.1, end=8); FX.impact(loc=tuple(K.focus(g, .4)), end=10); return 4
def s12():  # block, sparks
    Sx = L.location('domain.screen_lair'); k = put('kaito', Sx, 'hero', pose='block', expr='angry')
    g = put('glitch', Sx, 'hero', off=(.3, -1.4, .9)); face_at(k, K.focus(g, 0))
    cam(K.full(k, side=1, dist=3.4))
    FX.sparks(loc=tuple(K.focus(k, 'hand_R') + Vector((0, -.3, .2))), end=14); return 4
def s13():  # spin slash, orbit
    Sx = L.location('domain.screen_lair'); k = put('kaito', Sx, 'hero', pose='slash', expr='shout')
    cam(K.full(k, side=1, dist=3.2)); c = K.focus(k, 'hips')
    FX.fire_trail(path=[tuple(c + Vector((math.cos(t) * 1.1, math.sin(t) * 1.1, .4))) for t in [i * .3 for i in range(16)]], end=24)
    FX.debris(loc=tuple(c), end=30); return 14
def s14():  # landing on the neon street
    Sx = L.location('city.neon_street', seed=2); k = put('kaito', Sx, 'hero', pose='block', expr='angry')
    cam(K.wide(k, dist=8)); FX.shockwave(loc=anchor(Sx, 'hero')[0], end=14); return 6
def _alley(pose='stance', expr='angry', husk=True, koff=(0, 0, 0)):
    Sx = L.location('city.alley'); h = anchor(Sx, 'hero')[0]; mp = (h[0], h[1] + 4.5, h[2])
    k = put('kaito', Sx, 'hero', pose=pose, expr=expr, off=koff, look=mp)
    m = put('husk', Sx, 'hero', off=(0, 4.5, 0), s=2.6, look=h) if husk else None
    return Sx, k, m, Vector(h), Vector(mp)
def s15():  # Oblivion rises in the alley
    Sx, k, m, h, mp = _alley()
    axcam(mp + Vector((0, 0, 3.2)), back=7.5, up=-2.6, x=.6, lens=18, roll=3)
    FX.tendrils(origin=tuple(mp + Vector((0, 0, 1.))), end=36); LK.apply(bpy.context.scene, 'blood', target=tuple(mp + Vector((0, 0, 3)))); return 20
def s16():  # demon screen-face push-in
    Sx, k, m, h, mp = _alley(); axcam(mp + Vector((0, 0, 4.4)), back=5.5, up=-1.2, x=.3, lens=35, roll=4); return 1
def s17():  # Kaito: "I will remember"
    Sx, k, m, h, mp = _alley(husk=False); hd = K.focus(k, 'head')
    axcam(hd, back=-1.1, up=.05, x=-.25, lens=50, fstop=2)
    FX.embers(center=tuple(hd + Vector((0, -.5, -.4))), size=(1.4, 1, 1.4), end=48); return 20
def s18():  # draw, wind spiral
    Sx, k, m, h, mp = _alley(expr='shout', husk=False)
    axcam(K.focus(k, 'chest'), back=-2.6, up=-.9, x=.5, lens=24, roll=-5)
    FX.wind_spiral(p0=tuple(h), p1=(h.x, h.y, h.z + 2.6), r1=1.0, end=36); return 18
def s19():  # dash through tendrils
    Sx, k, m, h, mp = _alley(pose='dash', expr='shout', koff=(0, 1.5, 0))
    axcam(K.focus(k, 'chest'), back=3.2, up=.3, x=.6, lens=24)
    FX.tendrils(origin=tuple(mp + Vector((0, 0, .5))), direction=(0, -1, .2), end=36); return 18
def s20():  # jump strike, slow-mo orbit
    Sx, k, m, h, mp = _alley(pose='jump-strike', expr='shout', koff=(0, 2.6, 1.4)); c = K.focus(k, 'chest')
    axcam(c, back=3.8, up=-.9, x=1.1, lens=24, roll=-6)
    FX.fire_trail(path=[tuple(c + Vector((0, .6 + .3 * math.sin(t), 1.4 * math.cos(t)))) for t in [i * .2 for i in range(16)]], width=.8, end=24)
    LK.apply(bpy.context.scene, 'grade_hero'); return 18
def s21():  # impact frame
    Sx, k, m, h, mp = _alley(pose='slash', expr='shout', koff=(0, 3., 0)); c = K.focus(k, 'chest')
    axcam(c, back=3.6, up=.6, x=.9, lens=22)
    FX.impact(loc=tuple(c + Vector((0, .9, .2))), size=2.4, end=10); FX.flash_light(tuple(c + Vector((0, 1, 0))), end=8); return 2
def s22():  # demon splits, clips fly out
    Sx, k, m, h, mp = _alley(pose='hit-reaction')
    axcam(mp + Vector((0, 0, 2.4)), back=8.5, up=-1.6, x=.5, lens=18)
    FX.cracks(loc=tuple(mp), radius=2.6, end=30); FX.shockwave(loc=tuple(mp + Vector((0, 0, .1))), radius=4, end=14)
    FX.embers(center=tuple(mp + Vector((0, 0, 2))), size=(3, 2, 3), end=48); return 10
def s23():  # clip returns, Lumi cheers
    Sx = L.location('domain.streamer_room'); l = put('lumi', Sx, 'stand', expr='smile')
    cam(K.medium(l, side=-1)); FX.petal_storm(center=tuple(K.focus(l, 'chest')), radius=1.2, end=48); return 24
def s24():  # OTS behind Lumi to the screen
    Sx = L.location('domain.streamer_room'); l = put('lumi', Sx, 'stand', expr='smile')
    cam(K.full(l, side=-1, dist=3.6)); return 1
def s25():  # Kaito walks away in the rain
    Sx = L.location('city.neon_street', seed=2); k = put('kaito', Sx, 'hero', expr='calm', yaw=180)
    axcam(Vector(anchor(Sx, 'hero')[0]) + Vector((0, 0, 1.2)), back=3.2, up=.5, x=.9, lens=35, fstop=2.8); FX.rain(center=tuple(Vector(anchor(Sx, 'hero')[0]) + Vector((0, 2, 0))), end=24); return 12

SHOTS = [s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13, s14, s15, s16, s17, s18, s19, s20, s21, s22, s23, s24, s25]

def build(n):
    ACT.clear(); RIG[0] = None
    return SHOTS[n - 1]() or 1

if __name__ == '__main__':
  for n, fn in enumerate(SHOTS, 1):
      if ONLY and n not in ONLY: continue
      t = time.time()
      try:
          sc = C.reset(W, H, S)
          f = fn() or 1
          sc.frame_set(f); C.render(f'{OUT}/s{n:02d}.png')
          print('SHOT', n, 'ok %.1fs' % (time.time() - t), flush=True)
      except Exception:
          print('SHOT', n, 'FAIL', flush=True); traceback.print_exc()
