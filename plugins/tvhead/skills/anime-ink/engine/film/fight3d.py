"""S4 battle on the 3-D toon renderer: anticipation, dash, five kills from five cameras, landing.  q = local frame."""
import math
import numpy as np
import ak
from ak import g3d as G, hero3d as Hh, env3d as E, fx
from ak.core import Cel, over, seg, eo, eio, lerp, affine, ramp, grid
from ak.finish import finish

ORG, GOLD, CREAM, INK = '#ff7a1a', '#ffc23a', '#fff4dc', '#07040a'
KILLS = [26, 36, 46, 56, 66]
C0 = np.array([0., 0., 6.])
EPOS = [C0 + 1.7 * np.array([math.sin(a), 0, math.cos(a)]) for a in np.radians([-100, -30, 40, 110, 180])]
LIGHT, KICK = (.7, .45, .5), (-.6, .35, .8)
SLOW = (45, 65)   # output frames of the slow-motion kill (see legend.SLOW)


def hd_to(a, b):
    d = np.asarray(b, float) - np.asarray(a, float); return math.degrees(math.atan2(d[0], d[2]))


def enemy_state(k, q, f):
    """pose, pos, heading of enemy k at local frame q"""
    p = EPOS[k]; h = hd_to(p, C0 if q < 14 else C0 + (0, 0, -6))
    kq = KILLS[k]
    if q < kq - 3:
        pose = Hh.add(Hh.walk((f / 20. + k * .37) % 1, .4), **{}) if q < 24 else Hh.P('guard')
        return pose, p, h
    lq = q - kq + 3
    pose = Hh.seq(lq, [(0, 'guard'), (3, 'stagger'), (10, 'fall')], eo)
    away = G.unit(p - C0) 
    return pose, p + away * .9 * eo(seg(lq, 3, 12)), h


def hero_state(q, f):
    if q < 14: return Hh.seq(q, [(0, 'stand'), (10, 'ready')], eo), np.array([0., 0, 0]), 0., (0, 0, 0)
    if q < 24:
        u = eio(seg(q, 14, 24)); a = EPOS[0] - G.unit(EPOS[0] - (0, 0, 0)) * 1.25
        pos = lerp(np.zeros(3), a, u); return Hh.P('dash'), pos, hd_to((0, 0, 0), EPOS[0]), (0, 0, 9)
    if q < 76:
        k = int(min(4, (q - 24) // 10)); lq = q - KILLS[k] + 2
        ep = EPOS[k]; d = (ep - C0) / np.linalg.norm(ep - C0)
        start = ep + np.cross(d, (0, 1, 0)) * 1.2 + d * .4; end = ep - d * .3 + np.cross(d, (0, 1, 0)) * -1.1
        pos = lerp(start, end, eo(seg(lq, 0, 4)))
        key = [('wind', 'slash'), ('rise', 'slash'), ('overhead', 'chop'), ('wind', 'slash'), ('dash', 'rise')][k]
        pose = Hh.seq(lq, [(0, key[0]), (3, key[1]), (10, key[1])], eo)
        if k == 2: pos = pos + np.array([0, 1.1 * math.sin(math.pi * seg(lq, -2, 4)), 0])
        return pose, pos, hd_to(pos, ep), tuple((end - start) * 3)
    u = q - 76
    pose = Hh.seq(u, [(0, 'land'), (12, 'land'), (24, 'hero')], eio)
    return pose, C0 + np.array([0, 0, -.5]), 180., (0, -6 if u < 3 else 0, 0)


def camera(q, hp, hh, qo=None):
    """hp hero pos, hh heading -> Cam"""
    tgt = hp + np.array([0, 1.05, 0])
    if qo is not None and SLOW[0] <= qo < SLOW[1]:
        ep = EPOS[2] + np.array([0, 1., 0]); t = (qo - SLOW[0]) / (SLOW[1] - SLOW[0])
        return G.orbit((tgt + ep) / 2 + np.array([0, .1, 0]), lerp(4.6, 3.8, eio(t)), hh + 70 + 70 * eio(t), lerp(6, -6, t), fov=40, roll=.06 - .1 * t)
    if q < 7:
        t = q / 7.; return G.orbit(tgt + (0, .1, 2.), lerp(4.6, 4.0, t), 25 - 10 * t, -6, fov=46, roll=.06)
    if q < 14:
        t = seg(q, 7, 14); return G.orbit(tgt + (0, .45, 0), lerp(1.9, 1.4, eo(t)), 195 - 15 * t, -12, fov=40, roll=.08 - .05 * t)
    if q < 19:
        t = seg(q, 14, 19); return G.orbit(hp + np.array([0, .35, 0]), 1.9, hh - 50 + 10 * t, -3, fov=40, roll=.09)
    if q < 24:
        t = seg(q, 19, 24); return G.orbit(tgt, 4.2, hh - 90, -4, fov=46, roll=-.05)
    if q < 76:
        k = int(min(4, (q - 24) // 10)); lq = q - KILLS[k] + 2; ep = EPOS[k] + np.array([0, 1., 0]); mid = (tgt + ep) / 2
        if lq < 3: return G.orbit(tgt + np.array([0, .5, 0]), 1.55, hh + 180 + (38 if k % 2 else -38), -7 + 4 * k % 3, fov=36, roll=(.12 if k % 2 else -.12))
        if k == 0: return G.orbit(mid, 3.6, hh + 20 + 2 * lq, 8, fov=44, roll=.06)           # over the shoulder
        if k == 1: return G.orbit(mid, 3.0, hh + 90 - 6 * lq, -6, fov=42, roll=-.1)          # orbiting side
        if k == 2: return G.orbit(mid, 5.0, hh + 150, 48 - lq, fov=40, roll=.0)              # high, looking down
        if k == 3: return G.orbit(ep + (0, .15, 0), 2.7, hh + 150 + 3 * lq, -16, fov=38, roll=.12)  # extreme low close
        return G.orbit(mid, 5.4, hh + 125 - 2 * lq, -6, fov=50, roll=-.04)                  # wide frontal
    u = q - 76; t = seg(u, 0, 44)
    if 12 <= u < 24: return G.orbit(tgt + np.array([0, .45, 0]), lerp(1.5, 1.25, seg(u, 12, 24)), hh + 180 + 28, -9, fov=34, roll=.06)
    return G.orbit(tgt + (0, -.1 + .2 * t, 0), lerp(5.6, 4.0, eo(t)), -25 + 50 * eio(t), lerp(-2, -16, eo(t)), fov=44, roll=.04)


def blade_pts(q0, q1, n=10):
    """world (hilt, tip) samples of the hero's blade between local frames"""
    out = []
    for t in np.linspace(q0, q1, n):
        pose, pos, hh, _ = hero_state(t, 0)
        J = Hh.skel(pose, pos, hh)
        J = Hh.skel(Hh.add(pose, root=(0, Hh.ground_offset(J), 0)), pos, hh)
        bd = G.unit(J['bdir'])
        out.append((J['handR'] + bd * .4, J['handR'] + bd * 1.15))
    return out


def trail(c, cam, q, lq):
    if not (1 <= lq <= 7): return
    a = max(0., q - lq + 1 - 0.); pts = blade_pts(q - lq + 1, min(q, q - lq + 4), 12)
    P = np.array([cam.px(t) for _, t in pts]); Q = np.array([cam.px(h) for h, _ in pts])
    fade = 1 - seg(lq, 4, 7)
    c.fill(np.vstack([P, Q[::-1]]), ORG, .55 * fade)
    mid = (P * .7 + Q * .3)
    c.fill(np.vstack([P, mid[::-1]]), CREAM, .95 * fade)
    for i in range(0, len(P) - 1, 2): c.stroke(np.array([P[i], P[i + 1]]), 5, '#ffffff', .9 * fade)


def shot(q, f, qo=None):
    slow = qo is not None and SLOW[0] <= qo < SLOW[1]
    hpose, hp, hh, vel = hero_state(q, f)
    cam = camera(q, hp, hh, qo)
    wind = (-math.sin(math.radians(hh)) * .8, 0, -math.cos(math.radians(hh)) * .8)
    hm, J = Hh.char(hpose, hp, hh, f=f, vel=vel, wind=wind, glow=1 + .8 * seg(q, 4, 12))
    ems = []; eye = cam.e
    for k in range(5):
        ep, epos, eh = enemy_state(k, q, f)
        if np.hypot(epos[0] - eye[0], epos[2] - eye[2]) < 2.4: continue
        ems.append(Hh.char(ep, epos, eh, kind='enemy', f=f + 7 * k, wind=wind, part0=60 + 50 * k)[0])
    kq = int(min(4, (q - 24) // 10)); lqq = q - KILLS[kq] + 2
    smash = ((24 <= q < 76 and 3 <= lqq <= 5) or 19 <= q < 24) and not slow
    if smash:
        c = Cel(); im = ramp(grid()[1] / ak.H, [(0, '#3a0a0e'), (.5, '#120408'), (1, '#3a0a0e')]) if 19 <= q < 24 or kq % 2 else ramp(grid()[1] / ak.H, [(0, '#fff2dc'), (1, '#e8c8a0')])
        if 19 <= q < 24: fx.speed_lines(c, 0., 160, 11, (500, 2200), '#ff7a1a', q, a=.8)
        else:
            hx, hy = cam.px(EPOS[kq] + (0, 1.2, 0)); fx.focus_lines(c, hx, hy, 160, n=220, col=INK if kq % 2 == 0 else '#ff7a1a', seed=q, a=.95)
        im = over(im, c.layer())
    else:
        props = E.set_pieces(f, [it for it in E.LAYOUT if math.hypot(it[1] - eye[0], it[2] - eye[2]) > 3.])
        sh = G.shadow_mask([hm] + ems + [props], cam, LIGHT)
        im = E.backdrop(cam, f, shadow=sh)
        c = Cel(); fx.motes(c, f, 60, 4, '#ffb070', size=(1.5, 4.5), drift=(30, -40)); im = over(im, c.layer())
        L, _ = G.Scene().add(props, E.PROPS).render(cam, LIGHT, KICK, fog=('#7a2a34', 6, 40), lw=2.6); im = over(im, L)
    if slow:                                                     # after-images of the hero
        for d, op in ((1.1, .22), (.55, .35)):
            gp, gpos, gh, _ = hero_state(q - d, f); gm, _ = Hh.char(gp, gpos, gh, f=f, wind=wind)
            L, _ = G.Scene().add(gm, Hh.HERO).render(cam, LIGHT, KICK, hatch=0., lw=2.)
            im = over(im, L * np.array([.55, .8, 1.3, 1.], np.float32), op)
    sc = G.Scene().add(hm, Hh.HERO)
    for e in ems: sc.add(e, Hh.ENEMY)
    L, _ = sc.render(cam, LIGHT, KICK, fog=None if smash else ('#7a2a34', 6, 34), lw=4.2 if smash else 3.2); im = over(im, L)
    # FX
    c = Cel()
    if q < 14:
        ex, ey = cam.px(J['head']); fx.focus_lines(c, ex, ey, 520 - 14 * q, n=150, col=INK, seed=q // 2, a=.5 * seg(q, 6, 14))
        if q >= 9:
            for sgn in (1, -1):
                e = cam.px(J['head'] + (G.unit(J['Rh'] @ [1., 0, 0]) * .04 * sgn + J['Rh'] @ [0, 0, .11]))
                c.circle(e[0], e[1], 26 * seg(q, 9, 13), '#ffd27a', .35)
    elif q < 24:
        fx.speed_lines(c, 0., 120, 7, (600, 2000), INK, q, a=.7)
    elif q < 76:
        k = int(min(4, (q - 24) // 10)); lq = q - KILLS[k] + 2
        trail(c, cam, q, lq)
        hit = cam.px(EPOS[k] + (0, 1.2, 0))
        if lq >= 3:
            tt = (lq - 3) / 24.
            fx.shards(c, hit[0], hit[1], tt, 30, 1900, 22, seed=k, col=INK)
            fx.shards(c, hit[0], hit[1], tt, 24, 2300, 12, seed=k + 9, col=GOLD)
            if lq < 6 and not slow: fx.focus_lines(c, hit[0], hit[1], 260, n=120, col=INK, seed=lq, a=.8)
    else:
        u = q - 76
        if u < 10:
            g = cam.px(hp); fx.crack_web(c, g[0], g[1] + 10, 520, 10, eo(seg(u, 0, 8)), seed=31, w=7)
            fx.shards(c, g[0], g[1], u / 24., 40, 1500, 26, seed=3, col='#2a1612', grav=2400, spread=1.2)
    im = over(im, c.layer())
    if 24 <= q < 76:
        k = int(min(4, (q - 24) // 10)); lq = q - KILLS[k] + 2; hit = cam.px(EPOS[k] + (0, 1.2, 0))
        if lq >= 3: im = fx.shock_ring(im, hit[0], hit[1], 140 * (lq - 2), 70, 30 * (1 - seg(lq, 3, 9)))
        s2 = fx.shake(q, 30, 6, 3, KILLS[k] + 1); im = affine(im, 1, 0, tx=s2[0], ty=s2[1])
        if lq == 3: im = fx.impact(im, 'bw' if k % 2 else 'red', lo=.12, hi=.4)
    if q >= 76 and q - 76 < 2: im = fx.impact(im, 'bw')
    if slow:
        t = (qo - SLOW[0]) / (SLOW[1] - SLOW[0]); g = im.mean(-1, keepdims=True)
        im = im * .55 + g * np.array([.8, .9, 1.12], np.float32) * .5
        c = Cel(); fx.motes(c, f // 4, 90, 17, '#e8f0ff', size=(1.5, 5), drift=(4, -6), a=(.3, .8)); im = over(im, c.layer())
        b = int(170 * eo(seg(qo, SLOW[0], SLOW[0] + 3)) * (1 - seg(qo, SLOW[1] - 3, SLOW[1])))
        if b: im[:b] = 0; im[-b:] = 0
    if 76 <= q < 86:
        s2 = fx.shake(q, 34, 8, 4, 76); im = affine(im, 1, 0, tx=s2[0], ty=s2[1])
    return im
