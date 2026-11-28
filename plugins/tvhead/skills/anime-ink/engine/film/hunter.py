"""«Охотник за моментами» — 30 s vertical TV-anime short.  A clip hunter fights Забвение, the demon that eats the best
moments of live streams, on a rainy neon street of stream screens.  3-D toon figures + set, 2-D face close-ups,
flame-ribbon sword forms, impact frames, slow-motion spin.  frame(f) -> float RGB."""
import math
import numpy as np
import ak
from ak import g3d as G, hero3d as Hh, street3d as S, breath as B, face2d as F, fx, text as T
from ak.core import Cel, over, seg, eo, ei, eio, lerp, ramp, grid, glow, affine, rect
from ak.finish import finish

FPS = 24
CUTS = [0, 30, 60, 96, 108, 168, 204, 240, 270, 300, 324, 360, 396, 420, 480, 528, 552, 588, 624, 672, 720]
TOTAL = CUTS[-1]
START, DUR = CUTS[:-1], list(np.diff(CUTS))
SHEET = [12, 45, 70, 88, 100, 140, 160, 186, 220, 255, 285, 312, 334, 338, 372, 405, 440, 465, 492, 501, 512, 540, 570, 600, 645, 700]
INK, CREAM, ORG, CYAN, PINK, VIO = '#07040a', '#fff4dc', '#ff7a1a', '#22e0ff', '#ff2e88', '#b05aff'
LIGHT, KICK = (.4, .8, .3), (-.6, .3, .7)
DPOS = np.array([0., 0., 8.])
HPOS = np.array([0., 0., 2.])
FOG = ('#2a1844', 6, 46)


# ------------------------------------------------------------------ helpers
def caption(im, s, t, y=1660, px=58, col='#ffffff'):
    if t <= 0: return im
    return T.put(im, T.text(s, ak.W / 2, y, px, col, 'ui', wght=850, stroke=8, scol=INK, shadow=(0, 6, '#000000')), min(1., t * 3))


def form_title(im, n, name, t):
    if t <= 0: return im
    a = min(1., t * 4); sl = (1 - eo(min(1, t * 3))) * 120
    c = Cel(); c.fill(rect(0, 1430, ak.W, 1600), INK, .78 * a); im = over(im, c.layer())
    im = T.put(im, T.text(n, ak.W / 2 - sl, 1470, 44, ORG, 'title', stroke=5, scol=INK), a)
    return T.put(im, T.text(name, ak.W / 2 + sl, 1545, 74, CREAM, 'title', stroke=8, scol=INK, shadow=(0, 8, '#000000')), a)


def bokeh(f, cols=(PINK, CYAN, VIO, ORG), seed=0, base=('#140c2a', '#05040c')):
    im = ramp(grid()[1] / ak.H, [(0, base[0]), (1, base[1])])
    rng = np.random.default_rng(seed)
    for k in range(16):
        x = rng.uniform(-100, ak.W + 100) + math.sin(f * .03 + k) * 20; y = rng.uniform(0, ak.H)
        im = glow(im, x, y, rng.uniform(60, 220), cols[k % len(cols)], rng.uniform(.25, .6))
    return im


def rain_layer(im, f, n=220, a=.45, seed=0, ang=.16):
    c = Cel(); B.rain(c, f, n, ang, seed, a=a); return over(im, c.layer())


def J_of(pose, pos, hh, s=1.):
    J = Hh.skel(pose, pos, hh, s); return Hh.skel(Hh.add(Hh.P(pose) if isinstance(pose, str) else pose, root=(0, Hh.ground_offset(J) / s, 0)), pos, hh, s)


def tip_path(fn, q0, q1, cam, n=14, near=.35, far=1.12):
    P, Q = [], []
    for t in np.linspace(q0, q1, n):
        pose, pos, hh = fn(t)[:3]; J = J_of(pose, pos, hh); bd = G.unit(J['bdir'])
        P.append(cam.px(J['handR'] + bd * far)); Q.append(cam.px(J['handR'] + bd * near))
    return np.array(P), np.array(Q)


def street(cam, f, alive, chars, kick_col=CYAN, lw=3.2, fog=FOG):
    im, _ = S.render(cam, f, alive, fog=fog)
    if chars:
        sh = G.shadow_mask([m for m, _ in chars], cam, LIGHT); im = im * (1 - .45 * sh[..., None])
        sc = G.Scene()
        for m, p in chars: sc.add(m, p)
        L, _ = sc.render(cam, LIGHT, KICK, kick_col=kick_col, kick_amt=1., fog=fog, lw=lw); im = over(im, L)
    return im


def hunter(pose, pos, hh, f, vel=(0, 0, 0), wind=(.5, 0, -.5), glow=1.):
    return Hh.char(pose, pos, hh, kind='hunter', f=f, vel=vel, wind=wind, glow=glow)


def demon(pose, pos, hh, f, s=1.85, wind=(.3, 0, .3)):
    return Hh.char(pose, pos, hh, s=s, kind='demon', f=f, wind=wind, part0=200)


EAT0, EAT1 = 0, 60          # screens die from far to near during the opening
def alive_open(f):
    zf = lerp(60, -6, eio(seg(f, EAT0, EAT1)))
    return lambda i: 1. if S.SCR[i][2] < zf else 0.


def alive_relight(f, f0=552, f1=600):
    zf = lerp(-6, 62, eo(seg(f, f0, f1)))
    return lambda i: 1. if S.SCR[i][2] < zf else 0.


DEAD = lambda i: 0.


def smoke(im, f, cx, cy, R, seed=0, a=1.):
    c = Cel(); fx.smoke(c, f, cx, cy, R, seed, ('#1a0f2e', '#3a1a5a', '#6a2a8a')); return over(im, c.layer(), a)


# ------------------------------------------------------------------ hero / demon choreography in the fight (local q = f)
def hstate(q):
    if q < 324:
        u = eio(seg(q, 300, 322)); return 'dash', lerp(HPOS, DPOS - (0, 0, 1.6), u), 0., (0, 0, 9)
    if q < 360:
        lq = q - 324; return Hh.seq(lq, [(0, 'wind'), (8, 'wind'), (12, 'slash'), (30, 'slash')], eo), DPOS - (0, 0, 1.6) + (lerp(-.4, .5, eo(seg(lq, 8, 14))), 0, 0), 0., (6, 0, 0)
    if q < 396:
        lq = q - 360; return Hh.seq(lq, [(0, 'guard'), (14, 'guard'), (20, 'stagger'), (34, 'ready')], eo), DPOS - (0, 0, 1.6 + .8 * eo(seg(lq, 14, 22))), 0., (0, 0, -6 * (14 <= lq < 22))
    if q < 480:
        a = 420 + (q - 420) * .45 if q >= 420 else q
        lq = a - 420; ang = math.radians(-90 + 360 * eio(seg(lq, 0, 26)))
        pos = DPOS + 1.6 * np.array([math.sin(ang), 0, -math.cos(ang)]) + (0, 1.3 * math.sin(math.pi * seg(lq, -4, 27)), 0)
        hh = math.degrees(ang) + 90
        return Hh.seq(lq, [(0, 'rise'), (8, 'wind'), (16, 'slash'), (27, 'slash')], eo), pos, hh, (0, 4, 0)
    if q < 528:
        lq = q - 480; pos = DPOS - (0, 0, 1.4) + (0, 1.6 * math.sin(math.pi * seg(lq, 0, 22)), 0)
        return Hh.seq(lq, [(0, 'ready'), (6, 'overhead'), (18, 'overhead'), (22, 'chop'), (48, 'land')], eo), pos, 0., (0, -8 * (lq > 18), 0)
    return Hh.seq(q - 528, [(0, 'land'), (16, 'hero')], eio), DPOS - (0, 0, 1.4), 0., (0, 0, 0)


def dstate(q):
    if q < 336: return 'guard', DPOS, 180.
    if q < 360: return Hh.seq(q - 336, [(0, 'stagger'), (16, 'guard')], eo), DPOS + (0, 0, .4 * eo(seg(q, 336, 344))), 180.
    if q < 396: return Hh.seq(q - 360, [(0, 'guard'), (6, 'wind'), (14, 'slash'), (30, 'guard')], eo), DPOS + (0, 0, .4), 180.
    if q < 480: return Hh.seq(q - 396, [(0, 'guard'), (60, 'stagger')], eo), DPOS + (0, 0, .4), 180.
    if q < 503: return 'stagger', DPOS + (0, 0, .4), 180.
    return Hh.seq(q - 503, [(0, 'stagger'), (10, 'fall')], eo), DPOS + (0, 0, .4 + .6 * eo(seg(q, 503, 515))), 180.


# ------------------------------------------------------------------ shots
def sh_street(f):
    if f < 30:
        t = f / 30.; cam = G.orbit((0, 2.6, 12 + 4 * t), lerp(10, 8, eo(t)), 8 - 10 * t, 4, fov=52, roll=.03)
    else:
        t = seg(f, 30, 60); cam = G.orbit((0, 2., 16.), lerp(13, 11.5, t), 25 - 8 * t, 24 - 4 * t, fov=50, roll=-.04)
    im = street(cam, f, alive_open(f), [])
    zf = lerp(60, -6, eio(seg(f, EAT0, EAT1)))
    try:
        x, y = cam.px((0, 3, max(zf, 1.)))
        im = smoke(im, f, x, y, 260 + 6 * f, 3, .85)
    except Exception: pass
    im = rain_layer(im, f, 260, .5)
    im = caption(im, 'Каждую ночь Забвение', seg(f, 6, 14), 1580)
    return caption(im, 'съедает лучшие моменты стримов', seg(f, 14, 22), 1660, 50, CREAM)


def sh_eye(f):
    if f < 96:
        t = seg(f, 60, 96); op = eo(seg(f, 64, 76))
        im = F.eye_ecu(540, 960 + 20 * t, 2100 + 300 * t, f, F.HUNTER, open_=op, glow=.4 + .6 * seg(f, 76, 92), angry=.3 * t, look=(.15 * t, 0))[..., :3]
        im = im * (.35 + .65 * seg(f, 60, 68))
        im = rain_layer(im, f, 120, .25)
        c = Cel(); fx.focus_lines(c, 540, 960, 700 - 200 * t, n=140, col=INK, seed=f // 2, a=.35 * seg(f, 80, 96)); return over(im, c.layer())
    im = bokeh(f, seed=2)
    L = F.bust(540, 760, 1450, f, F.HUNTER, yaw=.15, angry=1., look=(.4, 0), glow=.8, key=PINK, key_amt=.35, shade='#20184a', shade_amt=.5, rim=CYAN, rim_amt=1, rim_dir=(1, 0))
    im = over(im, L)
    c = Cel(); fx.speed_lines(c, .0, 70, 6, (400, 1600), '#ffffff', f, a=.25); return over(rain_layer(im, f, 160, .35), c.layer())


def sh_title(f):
    t = seg(f, 108, 168)
    im = bokeh(f, seed=4)
    L = F.bust(540 + 30 * t, 820, 470 + 40 * eo(t), f, F.HUNTER, yaw=lerp(.42, .12, eio(t)), pitch=-.05, wind=1., glow=.4,
               key=PINK, key_amt=.3, shade='#24184e', shade_amt=.55, rim=CYAN, rim_amt=1, look=(-.2, .05))
    im = over(im, L)
    im = rain_layer(im, f, 240, .45, 1)
    a = seg(f, 128, 136)
    if a > 0:
        c = Cel(); c.fill(rect(0, 1300, ak.W, 1720), INK, .55 * a); im = over(im, c.layer())
        sc = 1 + .5 * (1 - eo(seg(f, 128, 136)))
        im = T.put(im, T.text('ОХОТНИК', ak.W / 2, 1420, 128, CREAM, 'title', stroke=10, scol=INK, shadow=(0, 10, '#c81e0a'), scale=(sc, sc)), a)
        im = T.put(im, T.text('ЗА МОМЕНТАМИ', ak.W / 2, 1580, 96, ORG, 'title', stroke=9, scol=INK, shadow=(0, 8, '#000000'), scale=(sc, sc)), seg(f, 132, 140))
    return im


def sh_stance(f):
    if f < 204:
        t = seg(f, 168, 204); pose = Hh.seq(f - 168, [(0, 'stand'), (20, 'ready')], eo)
        hm, J = hunter(pose, HPOS, 0., f, glow=1 + seg(f, 186, 200))
        cam = G.orbit(HPOS + (0, 1.0, 0), lerp(3.6, 2.8, eo(t)), 150 + 40 * t, -14 + 6 * t, fov=44, roll=.08)
        im = street(cam, f, DEAD, [(hm, Hh.HUNTER3)])
        return rain_layer(im, f, 200, .4)
    t = seg(f, 204, 240)
    hm, J = hunter('ready', HPOS, 0., f, glow=2.)
    mid = J['handR'] + G.unit(J['bdir']) * .6
    cam = G.orbit(mid, lerp(1.6, 1.3, t), 120 + 20 * t, -6, fov=40, roll=-.1)
    im = street(cam, f, DEAD, [(hm, Hh.HUNTER3)], kick_col=ORG, lw=4.)
    c = Cel(); bd = G.unit(J['bdir'])
    P = np.array([cam.px(J['handR'] + bd * (.15 + .95 * u)) for u in np.linspace(0, 1, 12)])
    B.flame(c, P, 70, f, 3, grow=eo(seg(f, 208, 222)), lw=5)
    B.embers(c, P[-1][0], P[-1][1], f, 70, 700, 4)
    im = over(im, c.layer())
    im = rain_layer(im, f, 160, .35)
    return form_title(im, 'ДЫХАНИЕ КЛИПА', 'ПЕРВАЯ ФОРМА', seg(f, 214, 240))


def sh_demon(f):
    if f < 270:
        t = seg(f, 240, 270)
        dm, Jd = demon('guard', DPOS, 180., f)
        cam = G.orbit(DPOS + (0, 2.0, 0), lerp(8.0, 6.8, eo(t)), 18 - 10 * t, -18 + 4 * t, fov=50, roll=-.05)
        im = street(cam, f, DEAD, [(dm, Hh.DEMON)], kick_col=VIO)
        x, y = cam.px(DPOS + (0, .4, 0)); im = smoke(im, f, x, y + 260, 420, 8, .55 - .4 * t)
        im = rain_layer(im, f, 240, .45)
        return caption(im, 'ЗАБВЕНИЕ', seg(f, 248, 256), 1620, 96, '#d49aff')
    t = seg(f, 270, 300)
    im = bokeh(f, (VIO, PINK, '#3a1a6a'), 7, ('#1a0828', '#05020a'))
    L = F.bust(560, 800, 520, f, F.HUNTER, yaw=-.38 + .1 * t, angry=1., look=(-.5, 0), sweat=1., glow=.6, mouth_kind='set',
               key=VIO, key_amt=.4, shade='#1a1040', shade_amt=.6, rim=PINK, rim_amt=1, rim_dir=(-1, 0))
    im = over(im, L)
    c = Cel(); fx.focus_lines(c, 560, 800, 520, n=160, col=INK, seed=f // 2, a=.6); im = over(im, c.layer())
    return rain_layer(im, f, 200, .4, 3)


def fight_frame(q, f, cam, kick_col=CYAN, smash=None, lw=3.4):
    hp, hpos, hh, vel = hstate(q); dp, dpos, dh = dstate(q)
    hm, J = hunter(hp, hpos, hh, f, vel=vel, glow=2.)
    dm, Jd = demon(dp, dpos, dh, f)
    if smash is not None:
        im = smash; sc = G.Scene().add(hm, Hh.HUNTER3).add(dm, Hh.DEMON)
        L, _ = sc.render(cam, LIGHT, KICK, kick_col=kick_col, lw=lw + 1.); im = over(im, L)
    else:
        im = street(cam, f, DEAD, [(hm, Hh.HUNTER3), (dm, Hh.DEMON)], kick_col=kick_col, lw=lw)
    return im, J, Jd


def red_bg(dark=True):
    y = grid()[1] / ak.H
    return ramp(y, [(0, '#4a0a0e'), (.5, '#14040a'), (1, '#4a0a0e')]) if dark else ramp(y, [(0, '#fff2dc'), (1, '#f0c890')])


def sh_dash(f):
    q = f; t = seg(f, 300, 324)
    hp, hpos, hh, vel = hstate(q)
    if 312 <= f < 318:
        cam = G.orbit(hpos + (0, .9, 0), 2.2, -90, -4, fov=40, roll=.1)
        bg = red_bg(); c = Cel(); fx.speed_lines(c, 0., 170, 12, (500, 2300), ORG, f, a=.85); bg = over(bg, c.layer())
        im, J, _ = fight_frame(q, f, cam, ORG, smash=bg, lw=4.2)
    else:
        cam = G.orbit(hpos + (0, .7, .3), lerp(2.6, 2.2, t), -100 + 20 * t, -6, fov=46, roll=.08)
        im, J, _ = fight_frame(q, f, cam)
        c = Cel(); fx.speed_lines(c, 0., 120, 7, (600, 2000), '#ffffff', f, a=.5); im = over(im, c.layer())
        g = cam.px(J['toeL']); c = Cel(); fx.smoke(c, f, g[0], g[1], 120, 2, ('#3a2a5a', '#5a4a7a', '#8a7aa0')); im = over(im, c.layer(), .7)
    return rain_layer(im, f, 160, .35)


def slash_fx(im, cam, q, q0, q1, f, cols=B.FIRE, w=90, seed=0):
    c = Cel(); P, Q = tip_path(hstate, q0, q1, cam)
    B.flame(c, P * .75 + Q * .25, w, f, seed, cols, lw=5)
    B.embers(c, P[-1][0], P[-1][1], f, 50, 500, seed + 1, cols)
    return over(im, c.layer())


def hit_fx(im, x, y, lq, seed=0, cols=(INK, '#ffc23a')):
    c = Cel(); tt = lq / 24.
    fx.shards(c, x, y, tt, 32, 1900, 22, seed=seed, col=cols[0]); fx.shards(c, x, y, tt, 26, 2300, 12, seed=seed + 9, col=cols[1])
    if lq < 4: fx.focus_lines(c, x, y, 240, n=140, col=INK, seed=lq, a=.85)
    im = over(im, c.layer())
    return fx.shock_ring(im, x, y, 140 * (lq + 1), 70, 30 * (1 - seg(lq, 0, 7)))


def sh_form1(f):
    q = f; lq = f - 324
    if lq < 8:
        im = bokeh(f, (ORG, PINK), 9, ('#2a0a10', '#06020a'))
        L = F.bust(540, 860, 600, f, F.HUNTER, yaw=.3, angry=1., look=(.3, 0), glow=1., mouth_kind='set', key=ORG, key_amt=.4, shade='#2a0a20', shade_amt=.55, rim=ORG, rim_amt=1)
        im = over(im, L); c = Cel(); B.embers(c, 540, 1300, f, 90, 1000, 5); fx.focus_lines(c, 540, 860, 600, n=150, col=INK, seed=f, a=.5)
        return over(im, c.layer())
    hpos = hstate(q)[1]
    cam = G.orbit((hpos + DPOS) / 2 + (0, 1.5, 0), 7.0, 78 + 1.2 * lq, 2, fov=46, roll=.07)
    if 12 <= lq < 15:
        bg = red_bg(lq % 2 == 0)
        im, J, Jd = fight_frame(q, f, cam, ORG, smash=bg)
    else:
        im, J, Jd = fight_frame(q, f, cam, ORG)
    if 9 <= lq < 22: im = slash_fx(im, cam, q, max(332, q - 6), q, f, w=110 * (1 - seg(lq, 16, 22)) + 20, seed=1)
    x, y = cam.px(Jd['chest'])
    if lq >= 12: im = hit_fx(im, x, y, lq - 12, 2)
    if lq == 12: im = fx.impact(im, 'red', lo=.12, hi=.4)
    if lq == 13: im = fx.impact(im, 'bw', lo=.15, hi=.45)
    s2 = fx.shake(f, 30, 6, 3, 336); im = affine(im, 1, 0, tx=s2[0], ty=s2[1])
    im = rain_layer(im, f, 140, .3)
    return form_title(im, 'ПЕРВАЯ ФОРМА', 'ОГНЕННАЯ НАРЕЗКА', seg(f, 340, 360) * (f < 358))


def sh_counter(f):
    q = f; lq = f - 360
    hpos = hstate(q)[1]
    cam = G.orbit((hpos + DPOS) / 2 + (0, 1.6, 0), lerp(5.4, 4.6, seg(lq, 0, 36)), 95 + lq * .8, -8, fov=48, roll=-.08)
    im, J, Jd = fight_frame(q, f, cam, VIO)
    if 8 <= lq < 20:
        c = Cel(); h0 = np.array(cam.px(Jd['handR'])); hs = np.array(cam.px(J['head']))
        for k in range(3):
            o = np.array([0, (k - 1) * 40.])
            fx.slash(c, h0 + o + (-260, -260), hs + o + (120, 160), 26 - 6 * k, seg(lq, 8, 15), '#e8d0ff', INK)
        im = over(im, c.layer())
    if 14 <= lq < 26:
        x, y = cam.px(J['handR'] + G.unit(J['bdir']) * .5)
        im = hit_fx(im, x, y, lq - 14, 7, ('#ffffff', '#d49aff'))
        c = Cel(); B.embers(c, x, y, f, 60, 260, 6, B.VIOLET, 120); im = over(im, c.layer())
    if lq == 14: im = fx.impact(im, 'bw', lo=.18, hi=.5)
    s2 = fx.shake(f, 26, 9, 3, 374); im = affine(im, 1, 0, tx=s2[0], ty=s2[1])
    return rain_layer(im, f, 180, .35)


def sh_shout(f):
    t = seg(f, 396, 420)
    im = red_bg()
    c = Cel(); fx.focus_lines(c, 540, 900, 380, n=220, col=INK, seed=f // 2, a=.9); B.embers(c, 540, 1500, f, 140, 1200, 11); im = over(im, c.layer())
    L = F.bust(540, 880, lerp(560, 640, eo(t)), f, F.HUNTER, yaw=.05, pitch=-.08, angry=1., mouth_kind='shout', mouth_open=1., sweat=1., glow=1.,
               wind=1., key=ORG, key_amt=.45, shade='#3a0a14', shade_amt=.6, rim='#ffd27a', rim_amt=1.)
    im = over(im, L)
    s2 = fx.shake(f, 18, 4, 4, 396); im = affine(im, 1, 0, tx=s2[0], ty=s2[1])
    return form_title(im, 'ВТОРАЯ ФОРМА', 'ВИХРЬ МОМЕНТОВ', seg(f, 404, 420))


def sh_spin(f):
    q = f; t = seg(f, 420, 480)
    hpos = hstate(q)[1]
    cam = G.orbit(DPOS + (0, 2.0, 0), lerp(9.0, 8.0, eio(t)), 120 + 80 * eio(t), lerp(14, 0, t), fov=46, roll=.06 - .1 * t)
    im, J, Jd = fight_frame(q, f, cam, ORG)
    g = im.mean(-1, keepdims=True); im = im * .5 + g * np.array([.75, .85, 1.15], np.float32) * .55
    c = Cel(); a = 420 + (q - 420) * .45
    for d, op in ((2.2, .2), (1.1, .35)):
        pass
    cx, cy = cam.px(DPOS + (0, 1.6, 0)); R = cam.px(DPOS + (1.6, 1.6, 0))[0] - cx
    B.ring(c, cx, cy + 40, abs(R) * 1.05, f, 3, w=80, arc=(-math.pi / 2, -math.pi / 2 + 2 * math.pi * eio(seg(a - 420, 0, 26))), ry=.38, rot=.1)
    B.embers(c, cx, cy, f // 2, 120, 1100, 9)
    fx.motes(c, f // 4, 80, 17, '#e8f0ff', size=(1.5, 5), drift=(4, -6), a=(.3, .8))
    im = over(im, c.layer())
    b = int(170 * eo(seg(f, 420, 424)) * (1 - seg(f, 476, 480)))
    if b: im[:b] = 0; im[-b:] = 0
    return rain_layer(im, f // 3, 200, .3, 5, .05)


def sh_final(f):
    q = f; lq = f - 480
    hpos = hstate(q)[1]
    if lq < 14:
        cam = G.orbit(hpos + (0, 1.2, 0), 2.4, 160, -30 + lq, fov=44, roll=.1)            # low, looking up at the leap
        im, J, Jd = fight_frame(q, f, cam, ORG)
        c = Cel(); bd = G.unit(J['bdir']); P = np.array([cam.px(J['handR'] + bd * (.15 + .95 * u)) for u in np.linspace(0, 1, 12)])
        B.flame(c, P, 80, f, 4, lw=5); B.embers(c, P[-1][0], P[-1][1], f, 80, 600, 8); fx.speed_lines(c, math.pi / 2, 110, 6, (500, 1800), '#ffffff', f, a=.4)
        return rain_layer(over(im, c.layer()), f, 160, .3)
    cam = G.orbit(DPOS + (0, 1.9, -.6), lerp(7.6, 8.4, seg(lq, 14, 48)), 245, 4, fov=50, roll=-.05)
    if 20 <= lq < 26:
        im, J, Jd = fight_frame(q, f, cam, ORG, smash=red_bg(lq % 2 == 1))
    else:
        im, J, Jd = fight_frame(q, f, cam, ORG)
    if 16 <= lq < 34:
        c = Cel(); P, Q = tip_path(hstate, max(496, q - 8), q, cam)
        B.flame(c, P * .8 + Q * .2, 150 * (1 - seg(lq, 28, 34)) + 30, f, 6, lw=6); im = over(im, c.layer())
    x, y = cam.px(Jd['chest'])
    if lq >= 22:
        im = hit_fx(im, x, y, lq - 22, 12)
        c = Cel(); g = cam.px(DPOS); fx.crack_web(c, g[0], g[1], 600, 11, eo(seg(lq, 22, 30)), seed=31, w=8); im = over(im, c.layer())
    if lq in (22, 24): im = fx.impact(im, 'bw', lo=.15, hi=.45)
    if lq == 23: im = fx.impact(im, 'red', lo=.12, hi=.4)
    s2 = fx.shake(f, 40, 8, 4, 502); im = affine(im, 1, 0, tx=s2[0], ty=s2[1])
    im = rain_layer(im, f, 160, .3)
    return form_title(im, 'ТРЕТЬЯ ФОРМА', 'ФИНАЛЬНЫЙ КЛИП', seg(f, 484, 498) * (f < 500))


def cards(c, f, f0, src, n=40, seed=0, spread=1.):
    rng = np.random.default_rng(seed); t = (f - f0) / 24.
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi); v = rng.uniform(500, 1500) * spread
        x = src[0] + math.cos(a) * v * t; y = src[1] + math.sin(a) * v * t - 200 * t + 300 * t * t
        r = rng.uniform(.6, 1.4); w, h = 70 * r, 44 * r; rot = rng.uniform(-1, 1) + t * 3
        P = np.array([[-w, -h], [w, -h], [w, h], [-w, h]]); cr, sr = math.cos(rot), math.sin(rot)
        P = P @ np.array([[cr, sr], [-sr, cr]]) + (x, y)
        col = S.NEON[k % 5]; c.fill(P, col, .95); c.line(np.vstack([P, P[:1]]), 3, INK, (.0, .0), .1, k, .1)
        c.fill(np.array([[x - w * .2, y - h * .35], [x + w * .3, y], [x - w * .2, y + h * .35]]) , '#ffffff', .9)


def sh_shatter(f):
    q = f; lq = f - 528
    cam = G.orbit(DPOS + (0, 1.4, -1), 8.0, 210 + lq, -4, fov=50, roll=.04)
    hp, hpos, hh, vel = hstate(q); hm, J = hunter(hp, hpos, hh, f)
    chars = [(hm, Hh.HUNTER3)]
    if lq < 6:
        dm, Jd = demon('fall', DPOS + (0, 0, 1.), 180, f); chars.append((dm, Hh.DEMON))
    im = street(cam, f, DEAD, chars, ORG)
    c = Cel(); src = cam.px(DPOS + (0, 1.2, 1.))
    fx.shards(c, src[0], src[1], lq / 24., 50, 1500, 26, seed=4, col='#2a1840'); cards(c, f, 528, src, 46, 3)
    im = over(im, c.layer()); im = smoke(im, f, src[0], src[1], 400 + 10 * lq, 12, .8 * (1 - seg(lq, 0, 24)))
    return rain_layer(im, f, 160, .3)


def sh_relight(f):
    if f < 588:
        t = seg(f, 552, 588)
        cam = G.orbit(HPOS + (0, 2.2, 6), lerp(8, 9.5, t), 10 - 8 * t, 2, fov=52, roll=.02)
        hm, _ = hunter('hero', DPOS - (0, 0, 1.4), 0., f)
        im = street(cam, f, alive_relight(f), [(hm, Hh.HUNTER3)], ORG)
        c = Cel(); cards(c, f, 548, cam.px(DPOS + (0, 2, 0)), 40, 5, 1.4); im = over(im, c.layer(), 1 - seg(f, 570, 588))
        im = rain_layer(im, f, 140, .3, 2)
        return caption(im, 'Моменты вернулись в эфир', seg(f, 562, 572), 1640)
    t = seg(f, 588, 624)
    im = bokeh(f, (CYAN, '#3a8aff', PINK), 13, ('#0c1a2e', '#04060c'))
    L = F.bust(520, 860, 500, f, F.STREAMER, style='streamer', yaw=-.25 + .1 * t, closed_smile=f > 600, mouth_kind='smile', mouth_open=.4,
               key=CYAN, key_amt=.1, shade='#3a2050', shade_amt=.35, rim=PINK, rim_amt=.9, rim_dir=(-1, 0), look=(.3, 0))
    im = over(im, L)
    c = Cel(); c.fill(rect(160, 1380, 920, 1500, 24), '#e02a34', .95); im = over(im, c.layer())
    im = T.put(im, T.text('LIVE · клип сохранён', 540, 1440, 50, '#ffffff', 'ui', wght=850))
    return rain_layer(im, f, 80, .2)


def sh_cta(f):
    if f < 672:
        t = seg(f, 624, 672)
        hm, J = hunter('hero', HPOS, 180., f, glow=1.5)
        cam = G.orbit(HPOS + (0, 1.3, 0), lerp(4.4, 3.8, eo(t)), 140 + 30 * t, -4, fov=44, roll=.05)
        im = street(cam, f, lambda i: 1., [(hm, Hh.HUNTER3)], ORG)
        c = Cel(); B.embers(c, 540, 1100, f, 70, 900, 21); im = over(im, c.layer())
        im = rain_layer(im, f, 120, .25)
        return caption(im, 'Охотник найдёт твой лучший момент', seg(f, 630, 640), 1620, 50)
    t = seg(f, 672, 720)
    im = bokeh(f, (ORG, PINK, VIO), 17, ('#1a0a14', '#05030a'))
    L = F.bust(540, 760, 430, f, F.HUNTER, yaw=-.2, glow=.5, closed_smile=False, mouth_kind='smile', mouth_open=.15, look=(0, .1),
               key=ORG, key_amt=.3, shade='#24184e', shade_amt=.5, rim=CYAN, rim_amt=1., wind=.6)
    im = over(im, L)
    c = Cel(); c.fill(rect(0, 1240, ak.W, 1800), INK, .7 * seg(f, 676, 684)); im = over(im, c.layer())
    sc = 1 + .4 * (1 - eo(seg(f, 678, 688)))
    im = T.put(im, T.text('КЛИП ГОТОВ', ak.W / 2, 1390, 120, CREAM, 'title', stroke=10, scol=INK, shadow=(0, 10, '#c81e0a'), scale=(sc, sc)), seg(f, 678, 686))
    im = T.put(im, T.text('лучшие моменты — в одном клипе', ak.W / 2, 1530, 46, ORG, 'ui', wght=800, stroke=6, scol=INK), seg(f, 688, 696))
    return T.put(im, T.text('подпишись', ak.W / 2, 1650, 54, '#ffffff', 'ui', wght=850, stroke=6, scol=INK), seg(f, 696, 704))


SHOTS = [(0, sh_street), (60, sh_eye), (108, sh_title), (168, sh_stance), (240, sh_demon), (300, sh_dash), (324, sh_form1),
         (360, sh_counter), (396, sh_shout), (420, sh_spin), (480, sh_final), (528, sh_shatter), (552, sh_relight), (624, sh_cta)]
GRADE = dict(sh_street=('#140a2a', '#ffd0e8', .4), sh_spin=('#0a1030', '#e0ecff', .4), sh_shout=('#2a0606', '#ffe0a0', .4))


def frame(f):
    fn = [s for s0, s in SHOTS if s0 <= f][-1]
    im = fn(f)
    if f in CUTS[1:] or any(f == s0 for s0, _ in SHOTS[1:]): im = im * .55
    return finish(im, f, grade=GRADE.get(fn.__name__, ('#120a2a', '#ffe0c8', .35)), bloom=.4 if fn in (sh_form1, sh_final, sh_spin) else .3)
