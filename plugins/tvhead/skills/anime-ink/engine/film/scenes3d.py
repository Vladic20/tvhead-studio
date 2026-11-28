"""3-D versions of shots 1-3 and 5-8 (shot 4 lives in fight3d).  Each S#(f) -> float RGB, captions included."""
import math
import numpy as np, cv2
import ak
from ak import g3d as G, hero3d as Hh, env3d as E, props3d as P, fx, chars, bg, text as T
from ak.core import Cel, over, seg, eo, ei, eio, lerp, back, spring, affine, ramp, grid, glow, rect, ellipse, xf, rgb, f32
import fight3d as F3

W, H = ak.W, ak.H
RED, ORG, GOLD, CREAM, TEAL, INK = '#e8343a', '#ff7a1a', '#ffc23a', '#f6ead2', '#3fd3c8', '#0b0810'
RL, RK = (.1, .35, 1.), (-.5, .5, -.8)


def Lg():
    import legend; return legend


def put(im, L, op=1.): return over(im, L, op)


def dark_bg(top='#0b0d1c', bot='#04040a'): return ramp(grid()[1] / H, [(0, top), (1, bot)])


# ------------------------------------------------------------------ screen textures
def tex_game(f, live=True):
    w, h = 960, 540; c = Cel(w, h); Lg().screen_game(c, (0, 0, w, h), f); im = c.layer()[..., :3]
    if live: im = put(im, T.text('LIVE', 50, 26, 22, '#ffffff', 'ui', wght=800, w=w, h=h))
    return im


def tex_timer(hrs):
    w, h = 960, 540; im = ramp(grid(h, w)[1] / h, [(0, '#0e1a30'), (1, '#060a14')])
    c = Cel(w, h)
    for k in range(0, h, 6): c.fill(rect(0, k, w, k + 2), '#000000', .25)
    c.fill(rect(40, 30, 200, 84, 12), RED); im = put(im, c.layer())
    im = put(im, T.text('LIVE', 120, 57, 38, '#ffffff', 'ui', wght=850, w=w, h=h))
    im = put(im, T.text('%d:%02d:%02d' % (hrs // 3600, hrs % 3600 // 60, hrs % 60), w / 2, h / 2 + 20, 112, '#bfe0ff', 'mono', stroke=6, scol='#05040a', w=w, h=h))
    return im


def tex_chat(q, n=12):
    w, h = 420, 620; im = np.zeros((h, w, 3), f32) + rgb('#0d0b16')
    msgs = ['zzz', '...', 'zzz', 'го спать', 'zzz', '...', 'когда ульта?', 'zzz', 'zzz']
    im = put(im, T.text('ЧАТ · %d' % n, w / 2, 34, 30, '#8a84b0', 'ui', wght=800, w=w, h=h))
    for k in range(7):
        yy = 580 - k * 84 + (q % 16) * -5.2
        if 70 < yy < 600:
            c = Cel(w, h); c.fill(rect(20, yy - 32, w - 20, yy + 32, 16), '#1d1930'); im = put(im, c.layer())
            im = put(im, T.text(msgs[(q // 16 + k) % len(msgs)], 44, yy, 30, '#8b86a8', 'ui', wght=600, anchor='lm', w=w, h=h))
    return im


def room_frame(cam, f, nod=0., main=None, side=None, extra=None, lw=2.6):
    sm, J = P.streamer((0, 0, 0), 0, f, nod=nod)
    sc = G.Scene().add(P.room(f), P.ROOM).add(sm, P.ROOM)
    if extra is not None: sc.add(*extra)
    L, z = sc.render(cam, RL, RK, kick_col='#ff7a1a', kick_amt=.7, lw=lw)
    qs = [P.screen_quad(cam, 'main', main) if main is not None else None, P.screen_quad(cam, 'side', side) if side is not None else None]
    im = P.compose(dark_bg(), L, z, qs)
    sx, sy = cam.px(P.SCREEN['main'][0]); im = im + glow(np.zeros_like(im), sx, sy, 900, '#4a8cff', .22)
    return im, J


# ------------------------------------------------------------------ S1  room -> timer
def S1(f):
    lg = Lg(); q = f - lg.START[0]
    hrs = int(8 * 3600 * eo(min(1, q / 46.), 2))
    if q < 14:
        t = eio(q / 14.)
        cam = G.orbit((0, 1.02, .5), lerp(3.2, 2.6, t), lerp(30, 18, t), lerp(24, 16, t), fov=46, roll=.05 - .02 * t)
        im, _ = room_frame(cam, f, .3 * math.sin(q * .08), tex_game(f), tex_chat(q))
        c = Cel(); fx.motes(c, f, 40, 3, '#9fc0ff', a=(.1, .4)); im = put(im, c.layer())
    elif q < 26:
        t = seg(q, 14, 26)
        cam = G.orbit((0, 1.25, .1), lerp(.95, .8, t), 180 + lerp(-28, -16, t), -4, fov=38, roll=.05)
        im, _ = room_frame(cam, f, .1, tex_game(f), tex_chat(q))
        c = Cel(); fx.motes(c, f, 40, 3, '#9fc0ff', a=(.1, .4)); im = put(im, c.layer())
    else:
        t = eio(seg(q, 26, 50))
        cam = G.orbit((0, 1.12, .9), lerp(2.8, 2.25, t), lerp(-28, -20, t), lerp(10, 13, t), fov=40, roll=-.07 + .03 * t)
        im, _ = room_frame(cam, f, .2, tex_timer(hrs), tex_chat(q))
    if q >= 46:
        t = seg(q, 46, 54); sh = fx.shake(q, 14, 2, 3, 70) if q >= 70 else np.zeros(2)
        if q < 70:
            im = im * (1 - .55 * t)
            im = put(im, T.text('8:00:00', W / 2 + sh[0], 820, 150 * (.9 + .1 * back(t)), CREAM, 'mono', stroke=10, scol=INK, shadow=(0, 14, '#000000')), t)
            im = put(im, T.text('ЧАСОВ ЭФИРА', W / 2, 990, 64, ORG, 'title', stroke=6, scol=INK), t)
        else:
            u = seg(q, 70, 78); im = im * .4
            if q < 73: im = fx.impact(im + put(np.zeros_like(im), T.text('0:05', W / 2, 820, 260, '#ffffff', 'mono', stroke=10, scol=INK)), 'red' if q == 71 else 'bw')
            else:
                c = Cel(); fx.focus_lines(c, W / 2, 840, 420, n=120, col=GOLD, seed=q // 2, a=.35); im = put(im, c.layer())
                im = put(im, T.text('0:05', W / 2 + sh[0], 840 + sh[1], 260 * (1 + .25 * (1 - spring(u * 1.4))), GOLD, 'mono', stroke=12, scol=INK, shadow=(0, 16, '#000000')))
                im = put(im, T.text('ЗАПОМНЯТ', W / 2, 1040, 70, CREAM, 'title', stroke=6, scol=INK))
    return lg.caption(im, 0, q)


# ------------------------------------------------------------------ S2  chat asleep
def S2(f):
    lg = Lg(); q = f - lg.START[1]
    if q < 20:
        t = eio(q / 20.); nod = .5 + .5 * math.sin(q * .07)
        cam = G.orbit((.15, 1.0, .55), lerp(2.3, 2.1, t), lerp(-62, -52, t), 8, fov=44, roll=.04)
        im, _ = room_frame(cam, f, nod, tex_game(f), tex_chat(q))
    elif q < 40:
        t = seg(q, 20, 40); nod = .45 + .35 * math.sin(q * .15)
        cam = G.orbit((0, 1.27, .05), lerp(.75, .62, t), 180 + 14 * math.sin(q * .05) + 10, -3, fov=38, roll=-.05)
        im, _ = room_frame(cam, f, nod, tex_game(f), tex_chat(q))
        im = im + glow(np.zeros_like(im), W / 2, H * .45, 700, '#4a8cff', .18)
    elif q < 68:
        t = seg(q, 40, 68); c0 = P.SCREEN['side'][0]
        cam = G.orbit(c0 + (0, .02, 0), lerp(.95, .8, t), -28 + lerp(-26, -14, t), -10, fov=40, roll=.1)
        im, _ = room_frame(cam, f, .8, tex_game(f), tex_chat(q))
        c = Cel(); fx.focus_lines(c, 540, 820, 640, n=90, col='#000000', seed=q // 3, a=.35); im = put(im, c.layer())
    else:
        u = q - 68; nod = .8 + .9 * eio(seg(u, 0, 18))
        cam = G.orbit((0, 1.3, .1), lerp(1.05, .9, u / 28.), 38, 10, fov=38, roll=-.04)
        im, J = room_frame(cam, f, nod, tex_game(f), tex_chat(q))
        hx, hy = cam.px(J['head'])
        for k in range(3):
            tt = seg(u, 2 + k * 6, 22 + k * 6)
            if tt > 0: im = put(im, T.text('z', hx + 120 + 90 * k + 30 * math.sin(u * .2 + k), hy - 120 - 260 * tt - 80 * k, 70 + 30 * k, '#cfe0ff', 'title', stroke=5, scol=INK, rot=.2), min(1, 3 * (1 - tt)))
    t = seg(q, 20, 28); s = .6 + .4 * back(t)
    if t > 0:
        c = Cel(); c.fill(rect(70, 210, 470, 340, 30), RED); fx.outline(c, rect(70, 210, 470, 340, 30), 6, INK, 4)
        im = put(im, affine(c.layer(), s, 0, 270, 275, border=cv2.BORDER_CONSTANT), t)
        im = put(im, T.text('12 зрителей', 270, 275, 54 * s, '#ffffff', 'ui', wght=850, stroke=4, scol=INK), t)
    c = Cel(); fx.motes(c, f, 30, 9, '#8fb0ff', a=(.1, .35)); im = put(im, c.layer())
    return lg.caption(im, 1, q)


# ------------------------------------------------------------------ S3  map table -> march -> eyes
_map = None
TOK = np.array([(610 / 1200 - .5) * 3, .82, (.5 - 560 / 1200) * 3])


def S3(f):
    global _map
    lg = Lg(); q = f - lg.START[2]
    if q < 32:
        if _map is None: _map = bg.plate('minimap', bg.minimap)
        t = eio(q / 28.)
        if q < 16: cam = G.orbit(TOK + (0, .05, 0), lerp(2.6, 1.8, eo(q / 16.)), 30 + 20 * q / 16., lerp(55, 42, q / 16.), fov=44, roll=.06)
        else: cam = G.orbit(TOK + (0, .12, 0), lerp(1.25, .95, seg(q, 16, 32)), 70 + 25 * seg(q, 16, 32), 16, fov=40, roll=-.08)
        m = G.Mesh(); m.add(*G.box((0, .4, 0), (3.2, .8, 3.2)), 'base', 700)
        sc = G.Scene().add(m, P.PH)
        hm, _ = Hh.char('stand', TOK - (0, .82, 0) + (0, .82, 0), 180, s=.2, f=f, part0=0); sc.add(hm, Hh.HERO)
        rings = G.Mesh(); rings.add(*P.torus(TOK + (0, .005, 0), .09, .012), 'green', 720)
        pr = (q % 12) / 12.; rings.add(*P.torus(TOK + (0, .004, 0), .12 + .6 * pr, .008), 'red', 721)
        for k in range(5):
            a = k / 5 * 6.283 + .5; r = lerp(1.05, .2, t); p = TOK + (math.cos(a) * r, 0, math.sin(a) * r)
            em, _ = Hh.char(Hh.walk((f / 14 + k * .3) % 1, .9), p, math.degrees(math.atan2(-math.cos(a), -math.sin(a))), s=.2, kind='enemy', f=f, part0=60 + 50 * k)
            sc.add(em, Hh.ENEMY); rings.add(*P.torus(p + (0, .004, 0), .08, .01), 'red', 722 + k)
        sc.add(rings, P.PH)
        L, z = sc.render(cam, (.4, .8, .3), (-.6, .4, -.6), kick_col='#ff4a2a', lw=2.4)
        quad = P.quad(cam, [(-1.5, .801, 1.5), (1.5, .801, 1.5), (1.5, .801, -1.5), (-1.5, .801, -1.5)], _map, .95)
        im = P.compose(dark_bg('#120a12', '#05040a'), L, z, [quad])
        if (q // 4) % 2 == 0 and q > 18: im = im + rgb(RED) * .15
        im = put(im, T.text('5', 850, 420, 260, RED, 'title', stroke=10, scol=INK, shadow=(0, 12, '#000000'), scale=(1 + .3 * (1 - eo(seg(q, 12, 20))),) * 2), seg(q, 12, 16))
        im = put(im, T.text('ВРАГОВ', 850, 590, 64, CREAM, 'title', stroke=6, scol=INK), seg(q, 14, 18))
    elif q < 60:
        u = q - 32; ens = []
        for k in range(5):
            p = np.array([-2.4 + 1.2 * k, 0, -11 + u * .14 + .8 * abs(k - 2)])
            ens.append(Hh.char(Hh.walk((f / 16 + k * .37) % 1, 1.), p, 0, kind='enemy', f=f + 9 * k, wind=(0, 0, .8), part0=60 + 50 * k)[0])
        hm, J = Hh.char(Hh.add(Hh.P('stand'), hd=(0, 4 * math.sin(f * .1), 0)), (0, 0, 0), 180, f=f, wind=(0, 0, 1.), glow=.6)
        if u < 15: cam = G.orbit((0, 1.35, -2.5), lerp(4.2, 3.6, u / 15.), 165 + 8 * u / 15., -4, fov=46, roll=-.06)
        else: cam = G.orbit((0, 1.2, -9 + u * .14), lerp(3.6, 3.0, seg(u, 15, 28)), 205 - 20 * seg(u, 15, 28), -12, fov=44, roll=.07)
        props = E.set_pieces(f, [it for it in E.LAYOUT if math.hypot(it[1] - cam.e[0], it[2] - cam.e[2]) > 3.])
        sh = G.shadow_mask([hm] + ens + [props], cam, F3.LIGHT)
        im = E.backdrop(cam, f, shadow=sh)
        L, _ = G.Scene().add(props, E.PROPS).render(cam, F3.LIGHT, F3.KICK, fog=('#7a2a34', 6, 40), lw=2.6); im = over(im, L)
        sc = G.Scene().add(hm, Hh.HERO)
        for e in ens: sc.add(e, Hh.ENEMY)
        L, _ = sc.render(cam, F3.LIGHT, F3.KICK, fog=('#7a2a34', 6, 34)); im = over(im, L)
        c = Cel(); fx.motes(c, f, 60, 21, '#ffb070', drift=(-30, -10), a=(.2, .6)); im = put(im, c.layer())
    else:
        u = q - 60; gl = .05 if u < 14 else min(2., .05 + (u - 14) / 3.)
        hm, J = Hh.char('ready', (0, 0, 0), 180, f=f, wind=(0, 0, 1.), glow=gl)
        if u < 14: cam = G.orbit(J['head'] + (0, -.1, 0), lerp(1.7, 1.45, u / 14.), 28, -12, fov=36, roll=.07)
        else: cam = G.orbit(J['head'] + (0, .01, 0), lerp(.72, .48, eo(seg(u, 14, 36))), 4 * math.sin(u * .1), 2, fov=34, roll=-.04)
        im = E.backdrop(cam, f) * .35
        L, _ = G.Scene().add(hm, Hh.HERO).render(cam, F3.LIGHT, F3.KICK, lw=3.4); im = over(im, L)
        if u < 14: im = im * (.45 + .03 * u)
        for sg in (1, -1):
            e = cam.px(J['head'] + J['Rh'] @ np.array([sg * .038, .012, .102]))
            im = im + glow(np.zeros_like(im), e[0], e[1], 70 + 50 * min(gl, 1.5), ORG, .5 * min(gl, 1.5))
        if u >= 14:
            c = Cel(); fx.focus_lines(c, W / 2, H / 2, 520, n=170, col='#ffffff', seed=u // 2, a=.5 * (1 - seg(u, 14, 36) * .6)); im = put(im, c.layer())
            sh = fx.shake(u, 22, 4, 4, 14); im = affine(im, 1, 0, tx=sh[0], ty=sh[1])
        if u in (14, 15): im = fx.impact(im, 'bw' if u == 14 else 'inv')
    return lg.caption(im, 2, q)


# ------------------------------------------------------------------ S5  the moment sinks
def strip_quads(cam, off, y=2.2, n=9, gold_k=None, gold_alive=True):
    qs = []
    for k in range(-4, n):
        x = k * .78 - off % .78; hr = int(off // .78) + k + 3
        if gold_k is not None and hr == gold_k and not gold_alive: continue
        zc = -.06 * x * x
        qs.append(P.quad(cam, P.rectC((x, y, zc), (-1, 0, -.12 * x), (0, 1, 0), .76, .63), P.cell_img('%d:00:00' % max(1, hr), hr == gold_k), .95))
    return qs


def gold_card(p, rot, s=1.):
    m = G.Mesh(); R = G.Rz(rot) @ G.Rx(rot * .6)
    m.add(*G.box(p, (.6 * s, .45 * s, .06 * s), R), 'gold', 730); return m, R


def S5(f):
    lg = Lg(); q = f - lg.START[4]; off = q * .02
    t = seg(q, 14, 70); gy = lerp(2.2, -1.6, ei(t, 1.7)); gx = lerp(.1, -.1, t); rot = 1.4 * t
    if q < 20: cam = G.orbit((0, 1.8, 0), 4.2, 185 + 10 * q / 20., -8 + 6 * q / 20., fov=48, roll=.05)
    elif q < 40: cam = G.orbit((gx, gy, 0), 1.7, 150 + 20 * seg(q, 20, 40), 8, fov=40, roll=-.1)
    elif q < 70: cam = G.orbit((gx, max(gy, -.3) + .2, 0), lerp(3.6, 3.0, seg(q, 40, 70)), 200 + 20 * seg(q, 40, 70), 34, fov=44, roll=-.04)
    else: cam = G.orbit((gx, 0, 0), lerp(2.0, 1.6, seg(q, 70, 96)), 240 + 15 * seg(q, 70, 96), 62, fov=40, roll=.03)
    im = P.sea_backdrop(cam, f)
    m, R = gold_card((gx, gy, 0), rot)
    L, z = G.Scene().add(m, P.PH).render(cam, (.3, .8, .6), (-.6, .3, -.6), kick_col='#9cc4ff')
    if gy < 0: L = L * np.clip(1 + gy / 1.4, 0, 1) * np.array([.6, .75, 1, 1], f32)
    qs = strip_quads(cam, off, gold_k=None)
    card_face = P.quad(cam, P.rectC(np.array((gx, gy, 0)) + R @ [0, 0, .032], R @ [-1, 0, 0], R @ [0, 1, 0], .5, .36), P.cell_img('×5', True, 360, 260), 1.) if gy > 0 else None
    im = P.compose(im, L, z, qs + [card_face])
    if gy < .3:
        c = Cel(); g = np.array([gx, 0, 0])
        for k in range(3):
            rr = .2 + .03 * (q % 40) + .25 * k
            pts = np.array([cam.px(g + (math.cos(a) * rr, 0, math.sin(a) * rr)) for a in np.linspace(0, 2 * math.pi, 40)])
            c.stroke(pts, 4, '#9cc4ff', max(0, .8 - rr / 2.))
        im = put(im, c.layer())
    c = Cel(); fx.motes(c, f, 40, 5, '#9cc4ff', a=(.1, .4)); im = put(im, c.layer())
    im = put(im, T.text('ЧЕРЕЗ ЧАС', W / 2, 300, 96, CREAM, 'title', stroke=7, scol=INK), seg(q, 2, 8))
    return lg.caption(im, 4, q)


# ------------------------------------------------------------------ S6  Klip dives, the waveform
PEAKS = ((-1.6, 1., 'ПИК ЧАТА'), (0., 1.5, 'КРИК'), (1.6, 2., '×5'))


def wave_mesh(u):
    m = G.Mesh()
    for i, x in enumerate(np.linspace(-5, 5, 90)):
        a = .25 + .15 * math.sin(x * 2.7 + u * .05) * math.sin(x * 1.1)
        for k, (px, amp, _) in enumerate(PEAKS):
            a += 1.4 * amp * math.exp(-((x - px) / .35) ** 2) * seg(u, 6 + 8 * k, 14 + 8 * k)
        m.add(*G.box((x, a / 2, 0), (.075, a, .12)), 'teal' if i % 2 else 'tealD', 740)
    return m


def S6(f):
    lg = Lg(); q = f - lg.START[5]
    if q < 24:
        t = seg(q, 0, 16); ky = lerp(4.5, -.6, ei(t, 1.6))
        cam = G.orbit((0, 2.0, 0), 6.0, 160, 18, fov=50, roll=-.05) if q < 12 else G.orbit((0, .5, 0), 3.0, 205, -3, fov=48, roll=.08)
        im = P.sea_backdrop(cam, f)
        km = P.klip((lerp(1.4, 0, t), ky, 0), 200, f, mood='fierce', tilt=lerp(.3, 2.6, t), legs=False, arm=.2)
        L, z = G.Scene().add(km, P.KLM).render(cam, (.3, .8, .6), (-.6, .3, -.6), kick_col='#9cc4ff')
        if ky < 0: L = L * .35
        im = over(im, L)
        if q >= 15:
            c = Cel(); r = np.random.default_rng(3); tt = (q - 15) / 24.
            for k in range(16):
                a = r.uniform(0, 6.28); v = r.uniform(1.5, 3.5)
                p = (math.cos(a) * v * tt * .6, max(0, v * tt * 2.2 - 6 * tt * tt), math.sin(a) * v * tt * .6)
                x_, y_ = cam.px(p); c.fill(xf(ellipse(0, 0, 14, 30, 12), 1, a, x_, y_), '#e8f2ff')
            rr = .3 + 1.6 * tt; pts = np.array([cam.px((math.cos(a) * rr, 0, math.sin(a) * rr)) for a in np.linspace(0, 6.3, 48)])
            c.stroke(pts, 6, '#e8f2ff', 1 - seg(q, 15, 24) * .6); im = put(im, c.layer())
    else:
        u = q - 24; x, y = grid(); im = ramp(y / H, [(0, '#16295a'), (.5, '#0b1434'), (1, '#03050d')])
        sh_ = np.zeros((H, W), f32)
        for k in range(5): sh_ += np.exp(-((x - (200 + k * 200 + 40 * math.sin(f * .03 + k)) - (y * .25)) / 30) ** 2) * (1 - y / H)
        im = im + sh_[..., None] * rgb('#4a78d0') * .18
        kx = lerp(-3.2, 2.6, eio(u / 84.))
        if u < 36: cam = G.orbit((kx * .7, 1.1, 0), lerp(4.8, 4.2, u / 36.), 180 + 18 * math.sin(u * .03), 4 + 6 * math.sin(u * .04), fov=46, roll=.04 * math.sin(u * .05))
        elif u < 60: cam = G.orbit((kx, .85, .9), 1.35, 245 + 10 * seg(u, 36, 60), 2, fov=38, roll=.08)
        else: cam = G.orbit((0, 1.3, 0), lerp(5.6, 6.4, seg(u, 60, 84)), 180, 6, fov=50)
        km = P.klip((kx, .55 + .1 * math.sin(u * .2), .9), 90, f, mood='fierce', tilt=.0, roll=-.25, walk=(u / 10) % 1, arm=.3 + .2 * math.sin(u * .4))
        sc = G.Scene().add(wave_mesh(u), P.PH).add(km, P.KLM)
        mk = G.Mesh()
        for k, (px, amp, lab) in enumerate(PEAKS):
            tt = seg(u, 10 + k * 14, 16 + k * 14)
            if tt > 0:
                top = .25 + 1.4 * amp + .45; mk.add(*G.ellipsoid((px, top, 0), (.13 * back(tt),) * 3, None, 14, 10), 'gold', 750 + k)
                mk.add(*P.torus((px, top, 0), .22 + .05 * math.sin(u * .3), .02, G.Rx(math.pi / 2)), 'gold', 760 + k)
        if mk.n: sc.add(mk, P.PH)
        L, z = sc.render(cam, (0, 1, .5), (-.5, .3, -.8), kick_col='#5ff0e6', fog=('#0b1434', 5, 14))
        im = fx.aura(im, L, 18, TEAL, .35); im = over(im, L)
        for k, (px, amp, lab) in enumerate(PEAKS):
            tt = seg(u, 10 + k * 14, 16 + k * 14)
            if tt <= 0: continue
            top = .25 + 1.4 * amp + .45; sx, sy = cam.px((px, top, 0))
            im = put(im, T.text(lab, sx, sy - 120, 46 if k < 2 else 70, CREAM, 'title', stroke=5, scol=INK), tt)
            pr = ((u - 10 - k * 14) % 16) / 16.; c = Cel(); c.ring(sx, sy, 70 + 150 * pr, 5, GOLD, (1 - pr) * .8); im = put(im, c.layer())
        bx, by = cam.px((kx, .8, .9)); c = Cel(); r = np.random.default_rng(f // 2)
        for k in range(22): c.ring(bx - 60 - r.uniform(0, 300), by - r.uniform(-60, 120) - (u % 10) * 6, r.uniform(4, 14), 3, '#cfe6ff', .7)
        fx.motes(c, f, 60, 11, '#9cc4ff', drift=(0, -40), a=(.1, .4)); im = put(im, c.layer())
    return lg.caption(im, 5, q)


# ------------------------------------------------------------------ S7  cut -> phone
def tex_phone(f, t_cap=1.):
    im = ramp(grid()[1] / H, [(0, '#5a140e'), (1, '#140608')])
    im = put(im, chars.hero_bust(W / 2, H / 2 - H * .12, H * .2, f, wind=.6))
    im = put(im, T.text('РАМПАГА!', W / 2, H / 2 + H * .26, W * .13, GOLD, 'title', stroke=6, scol=INK), t_cap)
    im = put(im, T.text('5 убийств за 5 секунд', W / 2, H / 2 + H * .36, W * .07, '#ffffff', 'ui', wght=800, stroke=4, scol=INK), t_cap)
    return cv2.resize(im, (540, 960), interpolation=cv2.INTER_AREA)


def S7(f):
    lg = Lg(); q = f - lg.START[6]; im0 = ramp(grid()[1] / H, [(0, '#1a0f24'), (1, '#07040c')])
    if q < 26:
        cam = G.orbit((lerp(.7, -.6, eo(seg(q, 4, 22))), .95, .5), 1.5, 240, -6, fov=38, roll=.1) if q < 13 else G.orbit((0, 1.05, 0), 2.6, 168 + (q - 13) * .8, -8, fov=46, roll=-.06)
        t = seg(q, 4, 16); kxp = lerp(.7, -.6, eo(seg(q, 4, 22)))
        km = P.klip((kxp, .35 + .4 * math.sin(math.pi * seg(q, 4, 22)), .5), 90 + 20 * math.sin(q * .3), f, mood='fierce', scissors=abs(math.sin(q * .6)), arm=.5, roll=-.2)
        L, z = G.Scene().add(km, P.KLM).render(cam, (.4, .7, .6), (-.6, .3, -.6), kick_col='#ff7a1a')
        qs = []
        for k in range(-4, 5):
            xx = k * .78 - (q * .02) % .78
            if abs(xx) < .4 and q >= 16: continue
            qs.append(P.quad(cam, P.rectC((xx, 1.2, 0), (-1, 0, 0), (0, 1, 0), .76, .63), P.cell_img('%d:00:00' % (k + 6), k == 0), .95))
        im = P.compose(im0, L, z, qs)
        c = Cel(); fx.slash(c, (180, 300), (420, 1700), 60, t, '#ffffff', None, .05); fx.slash(c, (900, 300), (660, 1700), 60, seg(q, 10, 22), '#ffffff', None, -.05); im = put(im, c.layer())
        if q in (8, 15): im = fx.impact(im, 'bw')
        sh = fx.shake(q, 16, 3, 3, 8 if q < 15 else 15); im = affine(im, 1, 0, tx=sh[0], ty=sh[1])
    else:
        u = q - 26; t = eio(seg(u, 0, 20))
        if u < 24: cam = G.orbit((0, 1.3, 0), lerp(2.0, 2.3, t), 180 + 25 * math.sin(u * .04) - 10, lerp(30, 4, t), fov=44, roll=.03)
        elif u < 46: cam = G.orbit((0, 1.3, 0), lerp(1.25, 1.05, seg(u, 24, 46)), 172, 2, fov=38, roll=-.03)
        else: cam = G.orbit((.35, 1.0, 0), 2.9, 195 + 6 * seg(u, 46, 70), 4, fov=46)
        R = G.Rz(lerp(math.pi / 2, 0, t)) @ G.Rx(lerp(-1.2, 0, t)); s = lerp(.55, 1., t)
        c0 = np.array([0, 1.3, 0]); pm = P.phone(c0, R, .36 * s, .64 * s)
        km = P.klip((.75, 0, .3), 20, f, mood='joy', arm=.9)
        L, z = G.Scene().add(pm, P.PH).add(km, P.KLM).render(cam, (.4, .7, .6), (-.6, .3, -.6), kick_col='#ffc23a')
        c = Cel(); fx.focus_lines(c, W / 2, 900, 640, n=120, col=GOLD, seed=u // 3, a=.25); im0 = put(im0, c.layer())
        im = P.compose(im0, L, z, [P.phone_screen(cam, c0, R, tex_phone(f, seg(u, 18, 26)), .36 * s, .64 * s)])
        im = put(im, T.text('9:16', 210, 400, 90, CREAM, 'mono', stroke=6, scol=INK), seg(u, 20, 26))
    return lg.caption(im, 6, q)


# ------------------------------------------------------------------ S8  bot CTA
def tex_bot(q):
    im = np.zeros((H, W, 3), f32); c = Cel(); card = rect(90, 170, 990, 560, 40); fx.shape(c, card, '#16121f', 5, INK, 1); c.circle(200, 290, 58, RED); im = put(im, c.layer())
    im = put(im, chars.klip(200, 296, 90, q, 'ok', legs=False))
    im = put(im, T.text('@sclipper_bot', 290, 270, 58, '#ffffff', 'ui', wght=850, anchor='lm'))
    im = put(im, T.text('бот-клипер', 290, 335, 36, '#9a94b8', 'ui', wght=600, anchor='lm'))
    tt = seg(q, 10, 18); n = int(len('twitch.tv/твой_стрим') * tt)
    c = Cel(); c.fill(rect(160, 410, 920, 510, 30), '#2a2442'); im = put(im, c.layer())
    im = put(im, T.text('twitch.tv/твой_стрим'[:n] + ('|' if q % 12 < 6 and tt < 1 else ''), 200, 460, 40, '#d8d2f0', 'ui', wght=600, anchor='lm'))
    a = c.layer()[..., 3:4] * 0
    out = np.dstack([im[160:570, 80:1000], np.ones((410, 920), f32)])
    return out


def S8(f):
    lg = Lg(); q = f - lg.START[7]; x, y = grid()
    im0 = ramp(np.clip(np.hypot(x - W / 2, y - 800) / 1400, 0, 1), [(0, '#2a1a10'), (1, '#07040a')])
    c = Cel(); fx.focus_lines(c, W / 2, 800, 700, n=140, col=ORG, seed=q // 3, a=.18); im0 = put(im0, c.layer())
    if q < 30: cam = G.orbit((0, 2.1, 0), lerp(3.0, 2.6, q / 30.), 192 - 10 * q / 30., 6, fov=42, roll=.04)
    elif q < 60: cam = G.orbit((0, 1.15, 0), 3.0, 180 + 8 * math.sin(q * .03), 2 + 3 * math.sin(q * .02), fov=46)
    elif q < 85: cam = G.orbit((1.05, .42, .6), 1.4, 195, 4, fov=38, roll=-.05)
    else: cam = G.orbit((0, 1.1, 0), lerp(3.4, 3.8, seg(q, 85, 120)), 180, 4, fov=48)
    t = eo(seg(q, 0, 10)); cy = lerp(4., 2.15, t)
    Rc = G.Ry(math.pi + .12 * math.sin(q * .05)) @ G.Rx(.05)
    card = P.quad(cam, P.rectC((0, cy, -.1), Rc @ [1, 0, 0], Rc @ [0, 1, 0], 1.84, .82), tex_bot(q), 1.)
    sc = G.Scene(); qs = [card]
    for k in range(2):
        s_ = eo(seg(q, 22 + k * 6, 32 + k * 6))
        if s_ <= 0: continue
        c0 = np.array([lerp(-4 + 8 * k, -.45 + .9 * k, s_), 1.05, .1 * k]); R = G.Ry((.25 - .5 * k) * (1 - s_ * .6)) @ G.Rz((1 - s_) * (1 - 2 * k))
        sc.add(P.phone(c0, R, .6, 1.07, 600 + k), P.PH); qs.append(P.phone_screen(cam, c0, R, tex_phone(f + 7 * k), .6, 1.07))
    sc.add(P.klip((1.05, -.05 + .04 * math.sin(q * .2), .6), 15, f, mood='joy', arm=.7 + .3 * math.sin(q * .5), s=.75), P.KLM)
    L, z = sc.render(cam, (.4, .7, .8), (-.6, .3, -.6), kick_col='#ff7a1a')
    im = P.compose(im0, L, z, qs)
    tc = seg(q, 44, 52); sc_ = 1 + .5 * (1 - spring(tc * 1.3, 10, 5))
    if tc > 0:
        c = Cel(); c.fill(xf(rect(-470, -80, 470, 80, 30), sc_, -.03, W / 2, 1360), GOLD); fx.outline(c, xf(rect(-470, -80, 470, 80, 30), sc_, -.03, W / 2, 1360), 7, INK, 3)
        im = fx.aura(im, c.layer(), 24, GOLD, .6); im = put(im, c.layer())
        im = put(im, T.text('ПЕРВЫЙ СТРИМ — БЕСПЛАТНО', W / 2, 1360, 42 * sc_, INK, 'title', rot=-.03))
    im = put(im, T.text('ССЫЛКА В ПРОФИЛЕ', W / 2, 1490, 50, CREAM, 'title', stroke=5, scol=INK), seg(q, 56, 62))
    c = Cel(); r = np.random.default_rng(4)
    for k in range(26):
        ph = (q * .05 + r.random()) % 1; px = r.uniform(60, 1020); py = 1480 - ph * 1300; s_ = 10 * math.sin(ph * math.pi)
        c.fill(np.array([[px, py - s_ * 2], [px + s_ * .5, py], [px, py + s_ * 2], [px - s_ * .5, py]]), GOLD, .8)
    im = put(im, c.layer())
    return lg.caption(im, 7, q)
