"""«Чёрная вспышка» — original 65 s remake that follows the supplied reference cut-for-cut (55 shots, same timings,
same shot types, palettes and camera grammar) with our own characters: hunter (orange-tipped hair), visor mentor,
hammer girl, brute, marked villain, the screen demon.  Everything is code-drawn."""
import math
import numpy as np
import ak
from ak import g3d as G, hero3d as Hh, breath as B, face2d as F, hand2d as Hd, plates as Pl, fx, text as T
from ak.core import Cel, over, seg, eo, ei, eio, lerp, glow, affine, rect, ellipse, rgb, mixc, blur
from ak.g3d import M
from ak.finish import finish
from film import hunter as Hn

FPS = 24
REF = [0.0, 3.0, 3.75, 4.5, 5.25, 6.0, 6.708, 7.125, 7.5, 8.25, 9.0, 9.375, 11.625, 12.0, 12.5, 12.75, 13.042, 13.292,
       13.5, 15.0, 16.125, 16.5, 16.875, 17.25, 17.625, 18.0, 19.25, 19.5, 20.25, 21.0, 22.125, 22.875, 23.25, 24.875,
       27.125, 28.917, 29.292, 29.708, 30.0, 34.5, 36.0, 39.0, 42.0, 45.0, 55.125, 55.875, 56.25, 56.458, 56.917,
       59.292, 62.125, 63.0, 64.5, 64.75, 64.958, 65.0]
CUTS = [int(round(t * FPS)) for t in REF]
TOTAL = CUTS[-1]
START, DUR = CUTS[:-1], list(np.diff(CUTS))
SHEET = [c + d // 2 for c, d in zip(START, DUR)]
INK, CYAN, BLUE, RED, ORG, VIO, GOLD = '#07040a', '#7ad8ff', '#2a8aff', '#ff1a2a', '#ff7a1a', '#a04aff', '#ffc23a'
LIGHT, KICK = (.4, .8, .3), (-.6, .3, .7)
NIGHT = ('#0a1a3a', 6, 46)

VIL3 = dict(Hh.HUNTER3, cloak=M('#f4eee8', '#b4a8b4', '#5a4e5e', back='lining'), lining=M('#c0182a', '#5a0812', '#2a0408', rim=.4),
            hair=M('#f0a0b0', '#a05068', '#4a2030', hi='#ffd0dc'), hairtip=M('#ff3a5a', '#a01030', rim=1.2),
            tunic=M('#1a1218', '#0c080c', '#050305', back='tunic_in'), scarf=M('#1a0a10', '#0c0408', back='scarf'),
            eyeg=M('#ff2a3a', '#ff2a3a', kind='emit'), edge=M('#ff2a3a', '#ff2a3a', kind='emit'))
MEN3 = dict(Hh.HUNTER3, cloak=M('#1c2234', '#10141f', '#06080c', back='lining'), lining=M('#2a7aff', '#0a2a6a', rim=.6),
            hair=M('#eef2fa', '#9aa4c8', '#5a6490', hi='#ffffff'), hairtip=M('#cfe0ff', '#7a8ac8', rim=1.2),
            scarf=M('#141826', '#0a0c14', back='scarf'), eyeg=M('#7ad8ff', '#7ad8ff', kind='emit'), edge=M('#7ad8ff', '#7ad8ff', kind='emit'))
WHT3 = dict(Hh.HUNTER3, cloak=M('#f6f4ee', '#c4c8d4', '#7a8098', back='lining'), lining=M('#e8e4dc', '#a8a4a0'),
            hair=M('#f2d27a', '#b8903a', '#6a4a1a', hi='#fff2c0'), hairtip=M('#f2d27a', '#b8903a'),
            tunic=M('#f0eee8', '#b8bcc8', back='tunic_in'), pants=M('#3a3e4e', '#1e2030'), scarf=M('#f0eee8', '#b8bcc8', back='scarf'))
BRU3 = dict(Hh.HUNTER3, cloak=M('#3a3e52', '#22253a', '#10121c', back='lining'), lining=M('#ffc23a', '#a06a10'),
            hair=M('#20140e', '#0e0806', '#050302'), hairtip=M('#3a2416', '#1a0e08'), scarf=M('#2a2e3a', '#14161e', back='scarf'))
SIL3 = dict((k, M('#120c10', '#0a0608', '#050304', back=getattr(v, 'back', None)) if hasattr(v, 'back') else v) for k, v in Hh.HUNTER3.items()) if False else None


# ------------------------------------------------------------------ helpers
def L(f, n=None): return f                                       # readability alias


def char(pose, pos=(0, 0, 0), hh=0., f=0, kind='hunter', s=1., vel=(0, 0, 0), wind=(.5, 0, -.5), glow_=1., grounded=True):
    return Hh.char(pose, pos, hh, s=s, kind=kind, f=f, vel=vel, wind=wind, glow=glow_, part0=0 if kind != 'demon' else 200, grounded=grounded)


def figs(bg, items, cam, kick=CYAN, lw=3.4, shadow=.45):
    """items: (mesh, palette) -> 3-D figures over a painted plate with a contact shadow"""
    if shadow:
        sh = G.shadow_mask([m for m, _ in items], cam, LIGHT); bg = bg * (1 - shadow * sh[..., None])
    sc = G.Scene()
    for m, p in items: sc.add(m, p)
    Lr, _ = sc.render(cam, LIGHT, KICK, kick_col=kick, lw=lw); return over(bg, Lr)


def hand_on(bg, *a, **k):
    c = Cel(); Hd.hand(c, *a, **k); return over(bg, c.layer())


def lines(im, kind, f, cx=540, cy=960, r0=400, col=INK, a=.6, ang=0., n=150, w=7):
    c = Cel()
    if kind == 'focus': fx.focus_lines(c, cx, cy, r0, n=n, col=col, seed=f // 2, a=a, w=w)
    else: fx.speed_lines(c, ang, n, w, (500, 2200), col, f, a=a)
    return over(im, c.layer())


def flat(c1, c2=None, mot=0.):
    y = np.linspace(0, 1, ak.H, dtype=np.float32)[:, None, None]
    a, b = rgb(c1), rgb(c2 or c1); return np.broadcast_to(a + (b - a) * y, (ak.H, ak.W, 3)).copy()


def sunburst(f, c1='#ffe08a', c2='#ff9a3a', cx=540, cy=820):
    im = flat(c1, c2); im = over(im, fx.radial_streaks(cx, cy, 70, 80, 2400, 3 + f // 3, '#ffffff', .012, .7))
    im = glow(im, cx, cy, 700, '#ffffff', .6)
    c = Cel(); r = np.random.default_rng(f // 2)
    for k in range(18):
        x, y, s = r.uniform(0, ak.W), r.uniform(0, ak.H), r.uniform(10, 34)
        c.fill(np.array([(x, y - s), (x + s * .25, y), (x, y + s), (x - s * .25, y)]), '#ffffff', .9); c.fill(np.array([(x - s, y), (x, y + s * .25), (x + s, y), (x, y - s * .25)]), '#ffffff', .9)
    return over(im, c.layer())


def push(im, u, s0=1., s1=1.08, cx=540, cy=960, rot=0.):
    return affine(im, lerp(s0, s1, u), rot, cx, cy)


def shake(im, f, amp):
    if amp <= 0: return im
    r = np.random.default_rng(f); return affine(im, 1. + amp / 900, 0, tx=r.uniform(-amp, amp), ty=r.uniform(-amp, amp))


# ------------------------------------------------------------------ 0-10: wake, hands, eyes
def s00(lf, n, f):                     # sweating close-up, eyes watching from the dark
    u = lf / n; im = Pl.alley_eyes(f, 9)
    Lb = F.bust(540, 900, lerp(560, 640, eio(u)), f, F.HUNTER, yaw=lerp(.22, .05, u), look=(lerp(-.4, .35, eio(seg(lf, 20, 50))), 0), sweat=1., angry=.2,
                key='#9adfff', key_amt=.15, shade='#101830', shade_amt=.6, rim=CYAN, rim_amt=.9, rim_dir=(-1, 0), mouth_kind='set')
    return Hn.rain_layer(over(im, Lb), f, 90, .18)


def s01(lf, n, f):                     # hand reaching forward in the teal corridor
    u = eo(lf / n); im = Pl.corridor(f)
    return hand_on(im, 560, lerp(1700, 1180, u), lerp(620, 760, u), Hd.pose('open', 'reach', u), yaw=.35, pitch=.35, rim=CYAN)


def s02(lf, n, f):                     # pinch holds a glowing clip card, warm street lamp
    u = lf / n; im = Hn.bokeh(f, ('#ffb46a', '#ff7a3a', '#ffd08a'), 5, ('#2a1408', '#0c0604'))
    c = Cel(); x, y = 560 + 30 * u, 760
    c.fill(rect(x - 70, y - 120, x + 70, y + 110), '#0c0a14'); c.fill(rect(x - 60, y - 110, x + 60, y + 100), '#ff6a3a'); c.fill(rect(x - 50, y - 100, x + 50, y + 20), '#ffd08a')
    fx.outline(c, rect(x - 70, y - 120, x + 70, y + 110), 4)
    im = glow(over(im, c.layer()), x, y, 260, '#ffb46a', .4)
    return hand_on(im, x + 40, y + 520, 640, 'pinch', yaw=.7, roll=-.2, rim='#ffd08a', side=-1)


def s03(lf, n, f):                     # clenched fist, red light behind
    u = lf / n; im = Hn.bokeh(f, ('#ff2a3a', '#2a3a5a', '#5a1a2a'), 6, ('#0a0c14', '#020306'))
    im = glow(im, 760, 520, 120, RED, .9)
    return hand_on(im, 540, 1180 - 40 * eo(u), 760, Hd.pose('claw', 'fist', eo(min(1, u * 2))), yaw=.15, pitch=-.25, rim='#ff6a6a')


def s04(lf, n, f):                     # two-finger sign against a blinding blue door
    u = lf / n; im = flat('#020610', '#0a1a3a'); im = glow(im, 540, 700, 700, BLUE, .7); im = glow(im, 540, 640, 260, '#ffffff', .95)
    im = over(im, fx.radial_streaks(540, 640, 50, 120, 1800, 2, '#cfe8ff', .01, .6))
    return hand_on(im, 540, 1500 - 60 * u, 820, 'sign', yaw=-.15, pitch=.1, rim='#ffffff', pal=dict(Hd.SKIN, skin='#9ab0d8', skin_sh='#4a5a88', skin_deep='#2a3460'))


def s05(lf, n, f):                     # fist in darkness
    u = lf / n; im = flat('#030406', '#08090c')
    return hand_on(im, 540, 1100, 700, 'fist', yaw=-.2, pitch=-.3, pal=dict(Hd.SKIN, skin='#4a4a58', skin_sh='#24242e', skin_deep='#141418'), rim='#9aa0b8', rim_a=.5)


def s06(lf, n, f):                     # glass orb rushes at camera
    u = lf / n; im = flat('#040a1e', '#0a1640')
    im = lines(im, 'focus', f, 540, 900, 300, '#cfe0ff', .6)
    R = lerp(220, 420, ei(u)); im = Pl.orb(im, 540, 900, R, f, '#5a8aff', '#cfd8ff', 2)
    c = Cel(); c.fill(ellipse(540 - R * .35, 900 - R * .4, R * .25, R * .12, 30), '#ffffff', .8); fx.outline(c, ellipse(540, 900, R, R, 80), 6)
    return over(im, c.layer())


def s07(lf, n, f):                     # slit eye opens in the black
    u = lf / n; im = F.eye_ecu(540, 960, 2400, f, F.MENTOR, open_=eo(min(1, u * 2)), glow=1., slit=True)[..., :3]
    im = im * .55; return lines(im, 'speed', f, a=.35, col='#9adfff', ang=.2)


def s08(lf, n, f):                     # visor mentor, finger hooks the visor
    u = lf / n; im = flat('#060c1c', '#02040a'); im = glow(im, 800, 500, 600, BLUE, .25)
    im = over(im, F.bust(560, 860, 560, f, F.MENTOR, style='mentor', visor=1. - .6 * eo(u), yaw=-.15, pitch=-.05, wind=.4, rim=CYAN, rim_amt=1., shade='#0a1430', shade_amt=.6))
    return hand_on(im, 250, 1060 - 60 * eo(u), 250, 'point', yaw=.4, roll=-.9, pal=dict(Hd.SKIN, sleeve='#141826'), rim=CYAN)


def s09(lf, n, f):                     # extreme blue eye
    u = lf / n; im = F.eye_ecu(540, 960, lerp(2600, 2900, u), f, F.MENTOR, open_=1., glow=1., look=(0, -.05))[..., :3]
    return lines(glow(im, 540, 960, 300, CYAN, .3), 'focus', f, 540, 960, 600, '#ffffff', .25)


def s10(lf, n, f):                     # sign in front of the mouth
    im = flat('#081024', '#030610')
    im = over(im, F.bust(540, 760, 620, f, F.MENTOR, style='mentor', yaw=.1, glow=1., look=(0, .1), rim=CYAN, rim_amt=1., shade='#0a1430', shade_amt=.7))
    return hand_on(im, 640, 1560, 360, 'sign', yaw=-.6, roll=.3, pal=dict(Hd.SKIN, sleeve='#141826'), rim=CYAN)


# ------------------------------------------------------------------ 11-19: monster, girl, brute
DP = np.array([0., 0., 8.])


def s11(lf, n, f):                     # giant screen demon in the rainy night street
    u = lf / n; dm, Jd = char(Hh.seq(lf, [(0, 'guard'), (34, 'wind'), (54, 'wind')], eio), DP, 180., f, 'demon', s=2.3)
    cam = G.orbit(DP + (0, 2.4, 0), lerp(8., 6.6, eio(u)), -12 + 14 * u, -8, fov=52, roll=.04)
    im = Hn.street(cam, f, lambda i: .35, [(dm, Hh.DEMON)], kick_col=BLUE, fog=NIGHT)
    x, y = cam.px(Jd['head']); im = glow(im, x, y, 260, VIO, .3)
    im = Hn.smoke(im, f, x, y + 700, 520, 3, .5)
    return Hn.rain_layer(im, f, 300, .5)


def s12(lf, n, f): return Pl.alley_eyes(f, 1, BLUE) * .7


def nails(c, x, y, ang, k=3, L=150, col='#e8eef8'):
    for i in range(k):
        dx, dy = math.cos(ang), math.sin(ang); px, py = x + i * 40 * -dy, y + i * 40 * dx
        c.fill(np.array([(px, py), (px + dx * L, py + dy * L)]) + 0, col) if False else c.line(np.array([(px, py), (px + dx * L, py + dy * L)]), 9, col, taper=(.0, .9))
        c.fill(ellipse(px, py, 12, 12, 12), '#a0a8b8')


def hammer(c, x, y, ang, s=1.):
    d = np.array([math.cos(ang), math.sin(ang)]); nrm = np.array([-d[1], d[0]])
    P0 = np.array((x, y)); P1 = P0 + d * 340 * s
    c.line(np.array([P0, P1]), 26 * s, '#5a3a22'); fx.outline(c, np.array([P0 + nrm * 13 * s, P1 + nrm * 13 * s, P1 - nrm * 13 * s, P0 - nrm * 13 * s]), 4)
    hd = np.array([P1 + nrm * 70 * s - d * 30 * s, P1 + nrm * 70 * s + d * 40 * s, P1 - nrm * 110 * s + d * 40 * s, P1 - nrm * 110 * s - d * 30 * s])
    c.fill(hd, '#8a92a8'); c.fill(hd[:2].tolist() + [hd[2] * .5 + hd[1] * .5, hd[3] * .5 + hd[0] * .5], '#c8d0e0'); fx.outline(c, hd, 5)


def girl(f, lf, n, yaw, x=640, sc=440, bg=None):
    im = bg if bg is not None else flat('#0a1a5a', '#020a2a')
    c = Cel(); B.flame(c, np.array([(x - 500, 1900), (x - 300, 1500), (x - 520, 1100)]), 160, f, 2, B.AZURE, lw=4); B.flame(c, np.array([(x + 380, 1950), (x + 300, 1500), (x + 420, 1200)]), 140, f, 5, B.AZURE, lw=4)
    im = over(im, c.layer())
    return over(im, F.bust(x, 900, sc, f, F.GIRL, style='girl', yaw=yaw, angry=.5, look=(-.4, 0), rim=CYAN, rim_amt=1, rim_dir=(-1, 0), shade='#0a1440', shade_amt=.5, key=BLUE, key_amt=.2))


def s13(lf, n, f):
    u = lf / n; im = girl(f, lf, n, .25)
    c = Cel(); nails(c, 260, 520 - 40 * u, -.9, 3); hammer(c, 300, 820, -1.2 - .3 * u, .9); im = over(im, c.layer())
    return hand_on(im, 320, 860, 300, 'fist', yaw=.3, roll=.6, pal=dict(Hd.SKIN, sleeve='#18141e'))


def s14(lf, n, f):
    u = lf / n; im = girl(f, lf, n, .4, 680, 420)
    c = Cel(); hammer(c, 420, 860, lerp(-1.9, -.4, eo(u)), .9); nails(c, 120, 900, 0., 3, 200); im = over(im, c.layer())
    return lines(im, 'speed', f, a=.4, col='#ffffff', ang=math.pi)


def s15(lf, n, f):
    u = lf / n; im = girl(f, lf, n, .5, 720, 400)
    c = Cel(); hammer(c, 440, 980, .2, .9)
    for k in range(3): B.flame(c, np.array([(420 - 300 * u - 600, 900 + k * 70), (420, 900 + k * 70)]), 40, f, k, B.AZURE, lw=3)
    return lines(over(im, c.layer()), 'speed', f, a=.55, col='#cfe8ff', ang=math.pi)


def s16(lf, n, f):
    u = lf / n; im = flat('#1a2a8a', '#0a1240'); im = lines(im, 'speed', f, a=.8, col='#6a8aff', ang=0., n=200)
    c = Cel()
    for k in range(4):
        y = 520 + k * 300; x = lerp(-200, 1300, u) - k * 140
        B.flame(c, np.array([(x - 900, y + 20), (x - 400, y), (x, y)]), 70, f, k, B.AZURE, lw=3); nails(c, x - 40, y, 0., 1, 220)
    return over(im, c.layer())


def s17(lf, n, f):                     # many-mouthed demon pinned by nails, violet smash
    u = lf / n; bg = flat('#3a1a8a', '#120a3a'); bg = lines(bg, 'focus', f, 540, 900, 380, '#cfa8ff', .5)
    dm, Jd = char('stagger', DP, 180., f, 'demon', s=2.)
    cam = G.orbit(DP + (0, 2, 0), 5.2, 180, 4, fov=54, roll=.1)
    im = figs(bg, [(dm, Hh.DEMON)], cam, VIO, 4.2, shadow=0)
    x, y = cam.px(Jd['head']); c = Cel()
    for k in range(5): fx.slash(c, (x - 400 + k * 180, y - 500), (x - 100 + k * 60, y + 200), 26, 1., '#ffffff')
    return over(im, c.layer())


def s18(lf, n, f):                     # violet-white burst over the rooftops
    u = lf / n; im = flat('#b088ff', '#6a3ad0'); im = glow(im, 540, 820, 900, '#ffffff', .95); im = glow(im, 540, 820, 300, '#ffffff', 1.)
    im = over(im, fx.radial_streaks(540, 820, 60, 150, 2200, 7, '#ffffff', .01, .6))
    c = Cel(); fx.shards(c, 540, 820, .2 + u * .8, 40, 900, 46, seed=4, col='#2a1050', edge='#ffffff', grav=200.)
    r = np.random.default_rng(1)
    for k in range(14): x = k * 80 - 20; c.fill(rect(x, 1500 - r.uniform(100, 400), x + 70, 1920), '#5a3aa0', .9)
    return shake(over(im, c.layer()), f, 10 * (1 - u))


def s19(lf, n, f):                     # brute, arms wide, golden sunburst
    u = lf / n; im = sunburst(f)
    im = over(im, F.bust(540, 860, 520, f, F.BRUTE, style='brute', yaw=.05, mouth_kind='smile', mouth_open=.5, closed_smile=True,
                         key='#ffe08a', key_amt=.4, shade='#8a3a1a', shade_amt=.35, rim='#ffffff', rim_amt=.8))
    for sd in (-1, 1): im = hand_on(im, 540 + sd * 400, 520 - 30 * eio(u), 420, 'open', yaw=.2 * sd, roll=sd * -.4, side=sd, pal=dict(Hd.SKIN, skin='#e2b294', skin_sh='#a8706a', skin_deep='#6e4048', sleeve='#e2b294'))
    return im


# ------------------------------------------------------------------ 20-28: street brawl
HP = np.array([0., 0., 3.])


def brawl(lf, f, cam, hpose, dpose, bpos=None, bpose='guard', kick=CYAN, aura=False, hpos=HP, alive=.6):
    hm, J = char(hpose, hpos, 0., f, glow_=2.); dm, Jd = char(dpose, DP, 180., f, 'demon', s=1.9)
    it = [(hm, Hh.HUNTER3), (dm, Hh.DEMON)]
    if bpos is not None: bm, Jb = char(bpose, bpos, -30., f, s=1.15); it.append((bm, BRU3))
    im = Hn.street(cam, f, lambda i: alive, it, kick_col=kick, fog=NIGHT)
    return im, J, Jd


def s20(lf, n, f):
    u = lf / n; cam = G.orbit((0, 1.4, 6.5), 6., -78 + 8 * u, 2, fov=52, roll=.03)
    im, J, Jd = brawl(lf, f, cam, Hh.seq(lf, [(0, 'wind'), (4, 'slash')], eo), 'stagger', hpos=HP + (0, 0, 2.5 * eo(u)))
    x, y = cam.px(J['handR']); im = Hn.hit_fx(im, x, y, lf, 3, (CYAN, '#ffffff')); return Hn.rain_layer(im, f, 200, .4)


def s21(lf, n, f):
    u = lf / n; cam = G.orbit((0, 1.8, 6), 11., -20 + 10 * u, 4, fov=54)
    im, J, Jd = brawl(lf, f, cam, 'dash', 'guard', hpos=HP + (0, 0, -1 + 2 * u)); return Hn.rain_layer(im, f, 200, .4)


def s22(lf, n, f):
    u = lf / n; cam = G.orbit((0, 1.6, 6), 9.5, 20 - 6 * u, 3, fov=52)
    im, J, Jd = brawl(lf, f, cam, 'ready', 'guard', bpos=(1.8, 0, 4.), bpose='guard'); return Hn.rain_layer(im, f, 200, .4)


def s23(lf, n, f):
    u = lf / n; cam = G.orbit((0, 1.8, 6.5), 9., -6 + 6 * u, 6, fov=52, roll=-.03)
    im, J, Jd = brawl(lf, f, cam, 'slash', 'stagger', bpos=(1.4, 0, 6.2), bpose=Hh.seq(lf, [(0, 'wind'), (5, 'slash')], eo), hpos=HP + (-.8, 0, 3.5))
    x, y = cam.px(Jd['head']); c = Cel(); B.flame(c, np.array([(x - 300, y + 200), (x - 100, y - 160), (x + 200, y - 120)]), 40, f, 2, B.AZURE, lw=3)
    return Hn.rain_layer(over(im, c.layer()), f, 200, .4)


def s24(lf, n, f):                     # buddies pose, sunburst
    im = sunburst(f, '#ffd27a', '#ff8a4a', 540, 900)
    im = over(im, F.bust(330, 980, 380, f, F.BRUTE, style='brute', yaw=.3, mouth_kind='smile', closed_smile=True, key='#ffe08a', key_amt=.4, shade='#8a3a1a', shade_amt=.3))
    return over(im, F.bust(760, 900, 380, f, F.HUNTER, yaw=-.3, mouth_kind='smile', mouth_open=.3, key='#ffe08a', key_amt=.4, shade='#8a3a1a', shade_amt=.3, look=(-.3, 0)))


def s25(lf, n, f):                     # hunter charges blue lightning, road cracks
    u = lf / n; hm, J = char(Hh.seq(lf, [(0, 'stand'), (12, 'ready')], eo), HP, 0., f, glow_=3.)
    cam = G.orbit(HP + (0, 1., 0), lerp(4.6, 3.6, eio(u)), 200 + 20 * u, -8, fov=50, roll=.06)
    im = Hn.street(cam, f, lambda i: .5, [(hm, Hh.HUNTER3)], kick_col=BLUE, fog=NIGHT)
    g = cam.px(HP); c = Cel(); fx.crack_web(c, g[0], g[1], 420, 10, eo(min(1, u * 2)), 3, '#07060a'); im = over(im, c.layer())
    im = Pl.aura_bolts(im, [cam.px(J['handR']), cam.px(J['handL'])], f, BLUE, 5, 3, 240)
    return Hn.rain_layer(im, f, 200, .4)


def s26(lf, n, f):                     # both eyes, furious
    im = flat('#0a1020', '#04060c')
    im = over(im, F.bust(540, 1080, 1250, f, F.HUNTER, yaw=.05, angry=1., glow=.6, look=(.05, 0), shade='#101830', shade_amt=.6, rim=CYAN, rim_amt=.6))
    return lines(im, 'focus', f, 540, 900, 700, INK, .4)


def s27(lf, n, f):                     # fist into the demon's face
    u = lf / n; dm, Jd = char('stagger', DP, 180., f, 'demon', s=1.9)
    cam = G.orbit(Jd['head'] - (0, .2, 0), 3.0, 200, 0, fov=48, roll=-.08)
    bg = flat('#1a2236', '#0a0e18'); im = figs(bg, [(dm, Hh.DEMON)], cam, CYAN, 4.2, shadow=0)
    x, y = cam.px(Jd['head']); im = hand_on(im, lerp(-100, x - 160, eo(min(1, u * 1.6))), y + 120, 560, 'fist', yaw=-1.2, pitch=-.1, side=-1, rim=CYAN)
    return lines(im, 'speed', f, a=.35, col='#ffffff', ang=0.)


def s28(lf, n, f):                     # black flash
    u = lf / n; bg = flat('#d01020', '#5a0408'); bg = lines(bg, 'focus', f, 600, 900, 300, INK, .5)
    hm, J = char('slash', HP + (0, 0, 5.6), 0., f, glow_=2.); dm, Jd = char('fall', DP + (0, 0, .6 * u), 180., f, 'demon', s=1.9)
    cam = G.orbit((0, 1.2, 7), 6.5, -84, 2, fov=52, roll=.08)
    im = figs(bg, [(hm, Hh.HUNTER3), (dm, Hh.DEMON)], cam, RED, 4.4, shadow=0)
    x, y = cam.px(J['handR']); return shake(Pl.black_flash(im, x, y, f, lf, 7), f, 18 * (1 - u))


# ------------------------------------------------------------------ 29-33: the mentor's domain
def s29(lf, n, f):                     # mentor floats over the night city with blue and red orbs
    u = lf / n; im = Pl.city_night(f)
    mm, J = char('rise', (0, 0, 0), 20., f, glow_=1.5, grounded=False, wind=(.2, .4, 0))
    cam = G.orbit((0, 1.1, 0), lerp(5.4, 4.8, u), 160, 12, fov=50, roll=.05, shift=(.15, -.05))
    im = figs(im, [(mm, MEN3)], cam, CYAN, 3.2, shadow=0)
    im = Pl.orb(im, *cam.px(J['handR']), 46, f, BLUE, seed=1); return Pl.orb(im, *cam.px(J['handL']), 46, f, RED, seed=2)


def s30(lf, n, f):
    im = flat('#0a1430', '#04060c'); im = glow(im, 200, 1300, 600, BLUE, .4); im = glow(im, 880, 1300, 600, RED, .4)
    im = over(im, F.bust(540, 860, 560, f, F.MENTOR, style='mentor', yaw=-.1, glow=1., wind=.6, rim=CYAN, rim_amt=1., rim_dir=(-1, 0), shade='#0a1430', shade_amt=.6, key=RED, key_amt=.2))
    return Pl.orb(Pl.orb(im, 230, 1360, 70, f, BLUE, seed=1), 860, 1380, 70, f, RED, seed=2)


def s31(lf, n, f):
    u = lf / n; im = flat('#1a0a3a', '#06020e'); im = glow(im, 540, 1300, 700, VIO, .6)
    im = over(im, F.bust(540, 760, 520, f, F.MENTOR, style='mentor', yaw=0., glow=1., rim='#c08aff', rim_amt=1., shade='#140a30', shade_amt=.7, key=VIO, key_amt=.4))
    im = Pl.orb(im, 540, 1320, lerp(80, 140, u), f, VIO, '#000000', 4, 3)
    return lines(im, 'focus', f, 540, 1320, 260, '#d0a8ff', .4)


def s32(lf, n, f):
    im = flat('#081024', '#020408')
    im = over(im, F.bust(600, 820, 600, f, F.MENTOR, style='mentor', yaw=-.2, glow=1., angry=.4, rim=CYAN, rim_amt=.7, shade='#06102a', shade_amt=.8))
    return hand_on(im, 250, 1560, 420, 'sign', yaw=.2, roll=-.15, pal=dict(Hd.SKIN, skin='#b0bcd8', skin_sh='#5a6890', skin_deep='#2a3460', sleeve='#141826'), rim=CYAN)


def s33(lf, n, f):
    u = lf / n; return push(Pl.blackhole(f, R=lerp(120, 190, eio(u))), u, 1., 1.1, rot=.05 * u)


# ------------------------------------------------------------------ 34-42: sealed, beach, glasses, grief
def s34(lf, n, f):
    u = lf / n; im = Pl.box_room(f) * .7
    c = Cel()
    for k in range(7): c.line(np.array([(0, 700 + k * 90), (1080, 760 + k * 70 - 40 * (k % 2))]), 5, '#2a2a30', a=.9)
    im = over(im, c.layer())
    return over(im, F.bust(540, 900, 470, f, F.VILLAIN, style='villain', yaw=.05, pitch=.12, eyes=seg(lf, 20, 38) * .7, marks=1., look=(0, .2),
                           shade='#202024', shade_amt=.6, key='#d8d8e0', key_amt=.3, rim='#ffffff', rim_amt=.4))


def cube(c, x, y, s, rot, eye_open=0.):
    ca, sa = math.cos(rot), math.sin(rot)
    P = lambda a, b, h: (x + (a * ca - b * sa) * s, y + (a * sa + b * ca) * s * .5 - h * s)
    top = [P(-1, -1, 1.4), P(1, -1, 1.4), P(1, 1, 1.4), P(-1, 1, 1.4)]
    fl = [P(-1, 1, 1.4), P(1, 1, 1.4), P(1, 1, 0), P(-1, 1, 0)]; fr_ = [P(1, 1, 1.4), P(1, -1, 1.4), P(1, -1, 0), P(1, 1, 0)]
    for poly, col in ((fl, '#3a3a40'), (fr_, '#22222a'), (top, '#6a6a74')):
        A = np.array(poly); c.fill(A, col); fx.outline(c, A, 4); fx.hatch(c, A, .7, 14, 1.2, '#101014', a=.5)
    cx_, cy_ = np.mean(fl, 0)
    c.fill(ellipse(cx_, cy_, s * .45, s * .25 * max(eye_open, .05), 24), '#e8e0d0'); c.fill(ellipse(cx_, cy_, s * .14, s * .14 * max(eye_open, .05), 16), '#ff2a3a')


def s35(lf, n, f): return Pl.box_room(f) * .8


def s36(lf, n, f):
    u = lf / n; im = Pl.box_room(f) * .75; c = Cel(); cube(c, 420, lerp(500, 900, ei(u)), 70, 2 * u); return over(im, c.layer())


def s37(lf, n, f):
    u = lf / n; im = Pl.box_room(f) * .75; c = Cel(); cube(c, 640, 1300, 110, .4, eo(u))
    return glow(over(im, c.layer()), 640, 1240, 200, '#ffffff', .2)


def s38(lf, n, f):                     # man in white looks at the sea
    u = lf / n; im = Pl.beach(f)
    wm, J = char('stand', (0, 0, 0), 180. - 8 * u, f, wind=(.6, 0, 0))
    cam = G.orbit((0, 1.15, 0), lerp(3.6, 3.1, eio(u)), 180 + 14, 2, fov=48, shift=(-.12, .05))
    im = figs(im, [(wm, WHT3)], cam, '#ffffff', 2.6, shadow=0)
    c = Cel(); c.fill(rect(160, 1680, 420, 1760), '#c8a070'); c.fill(rect(180, 1600, 400, 1680), '#5a7ac0'); c.fill(rect(200, 1540, 380, 1600), '#e86a5a')
    return over(im, c.layer())


def s39(lf, n, f):                     # cracked glasses, reflection of the hunter
    u = lf / n; im = flat('#0a2a2a', '#041414'); c = Cel()
    for sd in (-1, 1):
        cx_ = 540 + sd * 250; P = ellipse(cx_, 960, 220, 150, 60)
        c.fill(P, '#2a5a5a', .6)
        L2 = F.bust(cx_, 1000, 200, f, F.HUNTER, yaw=-.2 * sd, sweat=1., shade='#0a2a2a', shade_amt=.6, show_body=False)
    im = over(im, c.layer())
    for sd in (-1, 1): im = over(im, F.bust(540 + sd * 250, 1010, 190, f, F.HUNTER, yaw=-.15 * sd, sweat=1., shade='#0a2a2a', shade_amt=.6, show_body=False), .45)
    c = Cel()
    for sd in (-1, 1):
        cx_ = 540 + sd * 250; fx.outline(c, ellipse(cx_, 960, 220, 150, 60), 16, '#0a0a0c')
        c.fill(ellipse(cx_ - 90, 880, 50, 18, 20), '#ffffff', .5)
    c.line(np.array([(430, 940), (650, 930)]), 18, '#0a0a0c')
    for k in range(9): fx.crack(c, 700, 920, k * .7, 120 + 40 * (k % 3), 3, 2, k, '#e8f4f4')
    return over(im, c.layer())


def s40(lf, n, f):                     # four pairs of legs, long warm shadows
    u = lf / n; im = Pl.warm_floor(f, 4, 260, 190)
    it = []
    for k, pal in enumerate((Hh.HUNTER3, MEN3, VIL3, BRU3)):
        m, _ = char('stand', (-1.4 + k * .95, 0, 0), 180., f); it.append((m, pal))
    cam = G.orbit((0, .45, 0), lerp(5.2, 4.8, u), 180, 2, fov=50, shift=(0, .18))
    return figs(im, it, cam, '#ffd08a', 3., shadow=.3) * np.array([.7, .65, .6], np.float32)


def s41(lf, n, f):                     # kneeling alone in the rain
    u = lf / n; im = Pl.rain_floor(f)
    hm, J = char('land', (0, 0, 0), 30., f)
    cam = G.orbit((0, .5, 0), lerp(8., 7.2, u), 200, 28, fov=44)
    return figs(im, [(hm, Hh.HUNTER3)], cam, '#c8d8ff', 2.4, .3)


def s42(lf, n, f):                     # screaming grief, snow
    u = lf / n; im = flat('#1a1e2a', '#05060a')
    im = over(im, F.bust(540, 960, lerp(560, 600, u), f, F.HUNTER, yaw=.08, pitch=-.15, mouth_kind='shout', mouth_open=1., tear=1., angry=.3, eyes=.25,
                         shade='#1a1e2a', shade_amt=.55, rim='#ffffff', rim_amt=.5))
    c = Cel(); fx.motes(c, f, 160, 4, '#ffffff', size=(2, 7), drift=(10, 60), a=(.4, 1.)); return over(im, c.layer())


# ------------------------------------------------------------------ 43-54: domain, villain, burning city
def s43(lf, n, f):                     # 10 s: the crimson shrine of dead screens, slow creeping push + pulses
    u = lf / n; im = push(Pl.red_domain(f), eio(u), 1., 1.32, 540, 1100)
    p = max(0, math.sin(lf / 24 * math.pi * .8)) ** 8
    im = glow(im, 540, 1150, 500, RED, .25 * p)
    if lf > n - 30: im = lines(im, 'focus', f, 540, 1150, lerp(900, 300, seg(lf, n - 30, n)), INK, .6)
    return im


VP = np.array([0., 0., 6.])


def red_fight(lf, f, cam, hpose, vpose, hpos=HP + (0, 0, 1.5), vpos=VP, bg=None, kick=RED, lw=4.):
    hm, J = char(hpose, hpos, 0., f, glow_=2.); vm, Jv = char(vpose, vpos, 180., f, s=1.02)
    im = figs(bg if bg is not None else Pl.red_domain(f, False), [(hm, Hh.HUNTER3), (vm, VIL3)], cam, kick, lw, .3)
    return im, J, Jv


def s44(lf, n, f):
    u = lf / n; cam = G.orbit((0, 1., 5), 6.2, -70 + 10 * u, 6, fov=52, roll=.06)
    im, J, Jv = red_fight(lf, f, cam, 'fall', 'slash', hpos=HP + (0, .6 * math.sin(math.pi * u), 1.5 - .8 * u))
    c = Cel(); fx.shards(c, *cam.px(J['spine'] if 'spine' in J else J['head']), .1 + u * .3, 40, 1500, 34, seed=3, col='#2a0406', edge='#ff8a8a'); return over(im, c.layer())


def s45(lf, n, f):
    im = flat('#8a0a12', '#2a0204'); im = lines(im, 'speed', f, a=.25, col='#ff6a6a', ang=.3)
    return over(im, F.bust(540, 880, 560, f, F.VILLAIN, style='villain', yaw=.15, marks=1., slit=True, angry=.7, look=(-.3, 0), shade='#3a0408', shade_amt=.5, rim='#ffffff', rim_amt=.6, key=RED, key_amt=.3))


def s46(lf, n, f):                     # white wheel relic turns
    u = lf / n; im = flat('#a00a14', '#3a0204'); c = Cel(); x, y, R = 540, 820, 300
    c.ring(x, y, R, 40, '#e8e2dc'); c.ring(x, y, R * .55, 20, '#e8e2dc')
    for k in range(8):
        a = k * math.pi / 4 + u * .6; c.line(np.array([(x + math.cos(a) * R * .55, y + math.sin(a) * R * .55), (x + math.cos(a) * R, y + math.sin(a) * R)]), 22, '#e8e2dc')
    c.fill(ellipse(x, y, R * .22, R * .22, 30), '#e8e2dc')
    c.line(spl(np.array([(x, y + R), (x - 200, y + 700), (x + 160, y + 1100), (x - 60, y + 1500)]), n=40) if False else np.array([(x, y + R), (x - 160, y + 700), (x + 120, y + 1100)]), 120, '#d8d0c8', taper=(.1, .8))
    im = over(im, c.layer()); return glow(im, x, y, 400, '#ffffff', .25)


def s47(lf, n, f):
    u = lf / n; bg = lines(flat('#c8101c', '#5a0408'), 'speed', f, a=.6, col='#ffffff', n=120)
    cam = G.orbit((0, 1., 4.8), 5.6, -90, 2, fov=50, roll=-.05)
    im, J, Jv = red_fight(lf, f, cam, 'dash', 'slash', hpos=HP + (0, 0, lerp(-.5, 1.4, eo(u))), vpos=VP - (0, 0, .2), bg=bg)
    return im


def s48(lf, n, f):                     # villain, gold underlight, flame in the sign
    u = lf / n; im = flat('#1a0c04', '#050200'); im = glow(im, 380, 1300, 500, '#ffb04a', .6)
    im = over(im, F.bust(600, 820, 600, f, F.VILLAIN, style='villain', yaw=-.25, marks=1., slit=True, angry=.5, eyes=.6, look=(-.2, .2),
                         key='#ffb04a', key_amt=.7, shade='#2a1206', shade_amt=.6, rim='#ffd08a', rim_amt=.5, rim_dir=(-1, 0)))
    im = hand_on(im, 380, 1460, 520, 'sign', yaw=.3, pal=dict(Hd.SKIN, skin='#f0c890', skin_sh='#a0603a', skin_deep='#5a2a14', sleeve='#1a0a10'), rim='#ffd08a')
    c = Cel(); B.flame(c, np.array([(380, 1180), (400, 1000), (360, 760 - 80 * u)]), 70, f, 3, lw=3); B.embers(c, 380, 1000, f, 40, 400, 5)
    return over(im, c.layer())


def s49(lf, n, f):                     # beaten hunter on one knee, the city burns
    u = lf / n; hm, J = char('land', (0, 0, 0), -30., f)
    cam = G.orbit((0, .7, 0), lerp(4.4, 3.8, u), 230, 4, fov=48, roll=.04)
    im = figs(Pl.burning(f), [(hm, Hh.HUNTER3)], cam, ORG, 3.4, .4)
    return Hn.smoke(im, f, 300, 1500, 300, 5, .4)


def s50(lf, n, f):                     # he gets up in a blue blaze, rocks lift
    u = lf / n; hm, J = char(Hh.seq(lf, [(0, 'land'), (14, 'ready')], eo), (0, 0, 0), 0., f, glow_=3.)
    cam = G.orbit((0, 1., 0), 3.8, 180 + 10 * u, -10, fov=50, roll=-.06)
    bg = flat('#06081a', '#020308'); bg = over(bg, fx.radial_streaks(540, 900, 40, 200, 1800, f // 2, BLUE, .02, .8))
    im = figs(bg, [(hm, Hh.HUNTER3)], cam, BLUE, 3.8, 0)
    c = Cel(); r = np.random.default_rng(3)
    for k in range(7):
        x, y, s = r.uniform(100, 980), 1500 - r.uniform(0, 500) * eo(u), r.uniform(60, 140)
        P = ellipse(x, y, s, s * .7, 7); c.fill(P, '#5a5a64'); fx.outline(c, P, 5); fx.hatch(c, P, .8, 12, 1.4)
    im = over(im, c.layer()); return Pl.aura_bolts(im, [cam.px(J['head']), cam.px(J['handR'])], f, BLUE, 6, 5, 320)


def s51(lf, n, f):
    u = lf / n; hm, J = char('dash', (0, 0, lerp(-1.5, 1.5, u)), 0., f, vel=(0, 0, 9))
    cam = G.orbit((0, .6, 0), 4.2, -100, 0, fov=50, roll=.05)
    im = figs(Pl.burning(f, 1200), [(hm, Hh.HUNTER3)], cam, ORG, 3.6, .4)
    g = cam.px(J['toeL']); im = Hn.smoke(im, f, g[0] - 200, g[1], 260, 7, .6)
    return lines(im, 'speed', f, a=.4, col='#ffd08a', ang=math.pi)


def s52(lf, n, f):
    cam = G.orbit((0, 1.2, 4.8), 4.4, -60, 4, fov=50, roll=.1)
    im, J, Jv = red_fight(lf, f, cam, 'slash', 'stagger', bg=Pl.burning(f, 1200), kick=ORG)
    x, y = cam.px(J['handR']); return shake(Hn.hit_fx(im, x, y, lf, 5, (INK, '#ffffff')), f, 14)


def s53(lf, n, f):
    cam = G.orbit((0, 1.2, 4.8), 4.6, -120, 2, fov=50, roll=-.08)
    im, J, Jv = red_fight(lf, f, cam, 'wind', 'slash', bg=Pl.burning(f, 1200), kick=ORG); return im


def s54(lf, n, f):
    cam = G.orbit((0, 1.2, 4.8), 4.0, -80, 6, fov=52, roll=.14)
    im, J, Jv = red_fight(lf, f, cam, 'slash', 'fall', bg=Pl.burning(f, 1200), kick=ORG)
    return fx.impact(lines(im, 'focus', f, *cam.px(J['handR']), 200, INK, .9), 'bw')


SHOTS = [s00, s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13, s14, s15, s16, s17, s18, s19, s20, s21, s22, s23,
         s24, s25, s26, s27, s28, s29, s30, s31, s32, s33, s34, s35, s36, s37, s38, s39, s40, s41, s42, s43, s44, s45, s46, s47,
         s48, s49, s50, s51, s52, s53, s54]
assert len(SHOTS) == len(START)
GRADE = {i: g for g, ids in ((('#04102a', '#e0ecff', .4), (0, 1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 20, 21, 22, 23, 25, 26, 29, 30, 32, 33)),
                             (('#1a0206', '#ffe0c8', .35), (28, 43, 44, 45, 46, 47)), (('#1a0a04', '#ffe0a0', .35), (2, 19, 24, 40, 48, 49, 51, 52, 53)))
         for i in ids}
from ak.core import spl  # noqa: E402  (used in s46)


def frame(f):
    i = max(k for k, s0 in enumerate(START) if s0 <= f); lf, n = f - START[i], max(DUR[i], 1)
    im = np.clip(SHOTS[i](lf, n, f), 0, 1)
    if lf == 0 and i: im = im * .7
    return finish(im, f, grade=GRADE.get(i, ('#120a2a', '#ffe0c8', .3)), bloom=.4 if i in (18, 28, 33, 50, 54) else .3)
