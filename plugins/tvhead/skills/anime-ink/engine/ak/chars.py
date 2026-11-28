"""Original cast, drawn as inked cels: Hero (hooded wanderer), Streamer (from behind), Klip (the clipper mascot).
Every function returns a premultiplied RGBA layer (full frame) unless it takes a cel."""
import math
import numpy as np
import ak
from .core import Cel, spl, rgb, xf, ellipse, rect, noise, h1, grid, smooth, f32, radial
from . import fx

INK = '#0b0810'


def _P(pts, cx, cy, u, rot=0., flip=1):
    P = np.asarray(pts, float) * u; P[:, 0] *= flip
    return xf(P, 1., rot) + (cx, cy)


# ------------------------------------------------------------------ HERO
HERO = dict(cloak='#1b2140', cloak_sh='#0e1228', cloak_lt='#2e3866', lining='#ff7a1a', skin='#e9c4a6', skin_sh='#b27e6c',
            face_dark='#120c1c', scarf='#d8242e', scarf_sh='#8a1020', eye='#ffb347', eye_core='#fff6dc', metal='#cfd6e6')


def hero_bust(cx, cy, s, f, eyes=1., wind=1., look=0., pal=HERO, rimcol='#ff9a3c', rimdir=(-1, -.4), mouth=0.):
    """head-and-shoulders, (cx,cy) = centre of the face opening, s = px for 100 units"""
    u = s / 100.; c = Cel(); P = lambda pts, **k: _P(pts, cx, cy, u, **k)
    sway = noise(f / 18., 3) * 3 * wind
    # scarf tail behind
    tail = [(30, 70)]
    for i in range(1, 9):
        t = i / 8.; tail.append((30 + 260 * t, 70 + 40 * t + math.sin(f * .35 - i * .9) * 26 * t * wind))
    top = np.array(tail); bot = top[::-1] + (0, 46) + np.c_[np.zeros(9), np.linspace(0, -26, 9)][::-1]
    Q = spl(np.vstack([top, bot]), True, corners=(0, 8, 9, 17), n=6); Q = P(Q / 1.)
    fx.shape(c, Q, pal['scarf'], 3.2 * u ** .5, INK, 11)
    # cloak shoulders
    cl = P([(-80, 40), (-170, 130), (-330, 260), (-380, 520), (380, 520), (330, 260), (170, 130), (80, 40)])
    cl = spl(cl, True, corners=(3, 4), n=10); fx.shape(c, cl, pal['cloak'], 4 * u ** .5, INK, 3)
    c.clip(cl); c.fill(spl(P([(30, 60), (200, 150), (360, 280), (400, 540), (80, 540)]), True, n=8), pal['cloak_sh'])
    for k, x0 in enumerate((-150, -40, 120)):
        c.line(P([(x0, 160), (x0 * 1.15 - 10, 330), (x0 * 1.3 - 18, 520)]), 3 * u ** .5, INK, taper=(.4, .1), seed=40 + k, a=.8)
    c.unclip()
    # hood
    hood = P([(0, -150 + sway), (-70, -125), (-112, -60), (-120, 20), (-95, 80), (-40, 110), (40, 110), (95, 80), (120, 20), (112, -60), (70, -125)], rot=look * .05)
    hood = spl(hood, True, corners=(0,), n=10); fx.shape(c, hood, pal['cloak'], 4.4 * u ** .5, INK, 5)
    c.clip(hood); c.fill(spl(P([(10, -150), (80, -120), (125, -40), (120, 90), (40, 120), (60, 0)]), True, n=8), pal['cloak_sh'])
    c.fill(spl(P([(-40, -140), (-80, -110), (-100, -60), (-70, -90)]), True, n=6), pal['cloak_lt'], .9); c.unclip()
    # face opening (lining band, dark upper face, lit jaw)
    op = spl(P([(0 + look * 6, -78), (-58, -52), (-72, 10), (-50, 62), (0, 80), (50, 62), (72, 10), (58, -52)]), True, n=10)
    c.fill(op, pal['lining']); inner = xf(op - (cx, cy), .9, 0, cx, cy + 3 * u)
    c.fill(inner, pal['face_dark'])
    jaw = spl(P([(-46 + look * 8, 8), (-36, 44), (0 + look * 10, 70), (36, 44), (46 + look * 8, 8), (0 + look * 8, 18)]), True, n=10)
    c.clip(inner); c.fill(jaw, pal['skin']); c.fill(spl(P([(10 + look * 8, 14), (46, 8), (36, 44), (6 + look * 10, 68), (20, 40)]), True, n=6), pal['skin_sh'])
    m = mouth; mw = 14 + 6 * m
    c.line(P([(-mw + look * 10, 46), (look * 10, 47 + 9 * m), (mw + look * 10, 46)]), 2.6 * u ** .5, INK, taper=(.3, .3), seed=7)
    c.fill(spl(P([(-80, -80), (80, -80), (60, 22), (0, 12), (-60, 22)]), True, n=8), pal['face_dark'], .96)  # hood shadow over the eyes
    c.unclip(); fx.outline(c, op, 3 * u ** .5, INK, 9)
    L = c.layer()
    # eyes: glowing slits in the shadow
    if eyes > 0:
        e = Cel()
        for sx in (-1, 1):
            ex, ey = cx + (sx * 24 + look * 9) * u, cy - 14 * u
            lid = spl(np.array([(ex - 15 * u, ey + 2 * u), (ex, ey - 6 * u * eyes), (ex + 15 * u, ey - 1 * u), (ex, ey + 4 * u * eyes)]), True, corners=(0, 2), n=8)
            e.fill(lid, pal['eye']); e.fill(xf(lid - (ex, ey), .55, 0, ex, ey), pal['eye_core'])
        E = e.layer(); E = E + fx.blur(E, 6 * u) * 1.4 * eyes
        L = L * (1 - np.clip(E[..., 3:4], 0, 1)) + E[..., :3].clip(0, 4).mean(-1, keepdims=True) * 0 + np.dstack([E[..., :3], np.zeros_like(E[..., 3])]) + np.dstack([np.zeros_like(E[..., :3]), E[..., 3:4].clip(0, 1)[..., 0]])
    L = fx.rim(L, rimdir[0] * -9 * u ** .5, rimdir[1] * -9 * u ** .5, rimcol, .95, .8)
    L = fx.para(L, (cx, cy - 180 * u), (cx, cy + 500 * u), [(0, '#ffffff'), (.6, '#c8c6e0'), (1, '#5a5480')], 'mul', .8)
    return L


def hero_eyes(f, open_=1., glint=1., look=0., pal=HERO):
    """extreme close-up: band of the face under the hood, two eyes"""
    W, H = ak.W, ak.H; c = Cel(); cy = H * .5
    c.fill(rect(-10, cy - 520, W + 10, cy + 520), pal['skin_sh'])
    c.fill(spl(np.array([(-10, cy - 520), (W + 10, cy - 520), (W + 10, cy - 120), (W * .5, cy - 200), (-10, cy - 110)]), True, corners=(0, 1, 2, 4), n=10), pal['face_dark'])
    c.fill(spl(np.array([(-10, cy + 160), (W * .5, cy + 120), (W + 10, cy + 170), (W + 10, cy + 520), (-10, cy + 520)]), True, corners=(0, 2, 3, 4), n=10), pal['skin'])
    for k, sx in enumerate((-1, 1)):
        ex = W / 2 + sx * 250 + look * 20; ey = cy + 20
        o = max(.04, open_)
        up = spl(np.array([(ex - 190 * sx, ey + 30), (ex - 60 * sx, ey - 90 * o), (ex + 90 * sx, ey - 80 * o), (ex + 180 * sx, ey - 10)]), n=12)
        lo = spl(np.array([(ex + 180 * sx, ey - 10), (ex + 60 * sx, ey + 60 * o), (ex - 90 * sx, ey + 62 * o), (ex - 190 * sx, ey + 30)]), n=12)
        eye = np.vstack([up, lo]); c.fill(eye, '#f4ece6')
        c.clip(eye)
        ix = ex + look * 30; c.rgrad(ellipse(ix, ey, 92, 110), ix, ey, 110, [(0, pal['eye_core'], 1), (.35, pal['eye'], 1), (.8, '#c2410c', 1), (1, '#3a0a06', 1)])
        c.fill(ellipse(ix, ey, 30, 52), '#170404')
        c.fill(spl(np.array([(ex - 200, ey - 120), (ex + 200, ey - 120), (ex + 200, ey - 20 * o), (ex - 200, ey - 30 * o)]), True, corners=(0, 1), n=6), '#2a1018', .45)
        if glint: c.circle(ix - 34, ey - 38, 22 * glint, '#ffffff'); c.circle(ix + 30, ey + 32, 9 * glint, '#ffffff', .8)
        c.unclip()
        c.line(up, 16, INK, taper=(.15, .3), press=.4, seed=3 + k)
        c.line(lo[2:-2], 5, INK, taper=(.4, .4), seed=6 + k, a=.8)
        for j in range(4):   # lashes at the outer corner
            p = up[-1 - j * 2]; c.line(np.array([p, p + (sx * (40 - j * 6), -18 - j * 10)]), 7, INK, taper=(0, .9), seed=20 + j)
        br = spl(np.array([(ex - 170 * sx, ey - 150 - 20 * (1 - o)), (ex, ey - 210 - 10 * (1 - o)), (ex + 190 * sx, ey - 175)]), n=10)
        c.line(br, 22, INK, taper=(.2, .7), press=.5, seed=9 + k)
    fx.hatch(c, rect(-10, cy - 520, W + 10, cy - 200), -.6, 14, 2.2, '#000000', 4, .5)
    L = c.layer(); L = fx.para(L, (0, cy - 500), (0, cy + 500), [(0, '#ffffff'), (1, '#9d8ab0')], 'mul', .6)
    return L


def hero_figure(cx, cy, s, pose, f, pal=HERO, blade=1., wind=1.):
    """full figure for action: pose in {'crouch','leap','slash'}.  (cx,cy) = pelvis, s = px per 100 units"""
    u = s / 100.; c = Cel(); P = lambda pts: _P(pts, cx, cy, u)
    fl = math.sin(f * .7) * 12 * wind
    if pose == 'crouch':
        cloak = [(-20, -150), (-70, -120), (-95, -40), (-120, 40), (-160, 90), (60, 110), (140, 80), (110, 10), (70, -110)]
        head = (10, -175); arm = [(60, -90), (150, -40), (230, 0)]; blade_p = [(230, 0), (330, 60)]
        legs = [[(-30, 60), (-60, 100), (-90, 130)], [(40, 60), (90, 90), (130, 130)]]
    elif pose == 'leap':
        cloak = [(-10, -150), (-60, -130), (-110, -60), (-200 + fl, 0), (-300 + fl, 70), (-120, 60), (50, 70), (100, 0), (80, -100)]
        head = (30, -178); arm = [(60, -110), (160, -170), (260, -230)]; blade_p = [(260, -230), (330, -380)]
        legs = [[(-10, 50), (40, 120), (0, 190)], [(30, 50), (110, 80), (150, 150)]]
    else:  # slash: follow-through, low and wide
        cloak = [(-30, -130), (-90, -100), (-150, -30), (-240 + fl, 40), (-330 + fl, 120), (-100, 90), (80, 90), (150, 20), (90, -90)]
        head = (40, -150); arm = [(80, -80), (200, -20), (320, 40)]; blade_p = [(320, 40), (460, 150)]
        legs = [[(-40, 60), (-160, 110), (-250, 150)], [(40, 60), (150, 100), (200, 170)]]
    for k, lg in enumerate(legs):
        c.line(P(spl(np.array(lg), n=8)), 34 * u, pal['cloak_sh'], taper=(0, .3), press=.1, tremor=0, seed=k)
    body = spl(P(cloak), True, n=8); fx.shape(c, body, pal['cloak'], 4.5 * u ** .5, INK, 2)
    c.clip(body); c.fill(spl(P([(0, -150), (120, -60), (160, 120), (-40, 140), (20, 0)]), True, n=6), pal['cloak_sh']); c.unclip()
    hd = ellipse(*P([head])[0], 44 * u, 50 * u, 28); fx.shape(c, spl(hd, True, n=4), pal['cloak'], 4 * u ** .5, INK, 4)
    c.line(P(spl(np.array(arm), n=8)), 26 * u, pal['cloak'], taper=(0, .2), press=.1, tremor=0, seed=8)
    c.line(P(spl(np.array(arm), n=8)), 8 * u, INK, taper=(.3, .3), seed=9, a=.5)
    # scarf streaming back
    sc = [(0, -140)] + [(-40 - 70 * i, -150 - 10 * i + math.sin(f * .5 - i) * 18 * wind) for i in range(1, 6)]
    c.line(P(spl(np.array(sc), n=8)), 30 * u, pal['scarf'], taper=(.0, .7), press=.3, seed=12)
    L = c.layer()
    if blade > 0:
        b = Cel(); bp = P(blade_p); d = bp[1] - bp[0]; nr = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-9)
        b.fill(np.array([bp[0] + nr * 6 * u, bp[1], bp[0] - nr * 6 * u]), pal['eye_core'])
        B = b.layer(); B = B + fx.blur(B, 10 * u) * 2 * blade; L = L * (1 - np.clip(B[..., 3:4], 0, 1)) + np.dstack([B[..., :3], np.clip(B[..., 3], 0, 1)])
    e = Cel(); hx, hy = P([head])[0]
    e.fill(ellipse(hx + 14 * u, hy - 4 * u, 12 * u, 4 * u, 12), pal['eye_core']); E = e.layer(); E = E + fx.blur(E, 8 * u) * 2
    L = L * (1 - np.clip(E[..., 3:4], 0, 1)) + np.dstack([E[..., :3], np.clip(E[..., 3], 0, 1)])
    return L


# ------------------------------------------------------------------ STREAMER (from behind)
def streamer(cx, cy, s, f, nod=0., glow='#59d3ff', glow2='#ff7a1a'):
    """back view in a gaming chair; (cx,cy) = back of the head, s = px per 100 units"""
    u = s / 100.; c = Cel(); P = lambda pts: _P(pts, cx, cy, u)
    hy = nod * 8
    chair = spl(P([(-150, 60), (-170, 300), (-160, 700), (160, 700), (170, 300), (150, 60), (90, -10), (-90, -10)]), True, corners=(2, 3), n=8)
    fx.shape(c, chair, '#17131f', 4 * u ** .5, INK, 1)
    c.clip(chair)
    for sx in (-1, 1): c.fill(spl(P([(sx * 120, 0), (sx * 150, 300), (sx * 140, 700), (sx * 105, 700), (sx * 115, 300), (sx * 90, 10)]), True, n=6), '#c81e2a')
    c.unclip()
    body = spl(P([(-60, 90), (-200, 160), (-250, 340), (-240, 700), (240, 700), (250, 340), (200, 160), (60, 90)]), True, corners=(3, 4), n=8)
    fx.shape(c, body, '#2a2c3e', 4 * u ** .5, INK, 2)
    c.clip(body); c.fill(spl(P([(-60, 100), (-40, 240), (40, 250), (60, 100)]), True, n=6), '#1e2030'); c.unclip()  # hood fold
    head = spl(P([(0, -110 + hy), (-62, -88 + hy), (-80, -20 + hy), (-60, 60 + hy), (60, 60 + hy), (80, -20 + hy), (62, -88 + hy)]), True, n=8)
    fx.shape(c, head, '#1a1220', 4 * u ** .5, INK, 3)
    for i in range(9):   # hair clumps
        a = -2.6 + i * .25; r0 = 70; tip = (math.cos(a) * (r0 + 45), math.sin(a) * (r0 + 45) + hy - 20)
        base1 = (math.cos(a - .14) * r0 * .9, math.sin(a - .14) * r0 * .9 + hy - 20); base2 = (math.cos(a + .14) * r0 * .9, math.sin(a + .14) * r0 * .9 + hy - 20)
        fx.shape(c, spl(P([base1, tip, base2]), True, corners=(1,), n=6), '#1a1220', 2.5 * u ** .5, INK, 30 + i)
    # headphones
    c.line(P(spl(np.array([(-78, -10 + hy), (-60, -110 + hy), (0, -135 + hy), (60, -110 + hy), (78, -10 + hy)]), n=10)), 16 * u, '#0d0d14', taper=(0, 0), tremor=0)
    for sx in (-1, 1):
        cup = ellipse(*P([(sx * 84, 0 + hy)])[0], 22 * u, 40 * u, 24); fx.shape(c, cup, '#232333', 3 * u ** .5, INK, 50 + sx)
        c.fill(ellipse(*P([(sx * 92, 0 + hy)])[0], 6 * u, 26 * u, 16), '#c81e2a')
    L = c.layer()
    L = fx.rim(L, 7 * u ** .5, 5 * u ** .5, glow, 1., .8)
    L = fx.rim(L, -7 * u ** .5, 5 * u ** .5, glow2, .9, .8)
    return L


# ------------------------------------------------------------------ KLIP (mascot)
KL = dict(body='#e8343a', body_sh='#a3192a', body_lt='#ff6a5c', face='#ffcf4a', face_sh='#e09a1c', leg='#ff8a2a')


def klip(cx, cy, s, f, mood='ok', look=0., rot=0., squash=0., blink=True, pal=KL, legs=True, arm=0.):
    """the clipper mascot: a red card with a gold screen-face.  (cx,cy) = body centre, s = body height px"""
    u = s / 100.; c = Cel(); sq = 1 + squash
    T = lambda pts: xf((np.asarray(pts, float) * u) * (1 / sq ** .5, sq), 1., rot) + (cx, cy)
    if legs:
        for sx in (-1, 1):
            k = math.sin(f * .5 + sx) * 4
            c.line(T([(sx * 18, 44), (sx * 19 + k, 60), (sx * 20, 70)]), 10 * u, INK, taper=(0, 0), tremor=0)
            c.line(T([(sx * 18, 44), (sx * 19 + k, 60), (sx * 20, 70)]), 5 * u, pal['leg'], taper=(0, 0), tremor=0)
    if arm:
        c.line(T(spl(np.array([(36, 0), (52, -14 * arm), (58, -34 * arm)]), n=6)), 9 * u, INK, taper=(0, 0), tremor=0)
        c.line(T(spl(np.array([(36, 0), (52, -14 * arm), (58, -34 * arm)]), n=6)), 4.5 * u, pal['leg'], taper=(0, 0), tremor=0)
    body = T(rect(-36, -46, 36, 46, 14)); fx.shape(c, body, pal['body'], 4.2 * u ** .5, INK, 1)
    c.clip(body); c.fill(T([(10, -50), (40, -50), (40, 50), (-40, 50), (-40, 30)]), pal['body_sh'])
    c.fill(T(rect(-30, -42, -20, 10, 5)), pal['body_lt'], .9); c.unclip()
    face = T(rect(-28, -38, 28, 10, 8)); c.fill(face, pal['face']); c.clip(face); c.fill(T([(6, -40), (30, -40), (30, 12), (-30, 12)]), pal['face_sh']); c.unclip()
    fx.outline(c, face, 2.6 * u ** .5, INK, 4)
    bl = blink and (f % 70) in (66, 67, 68)
    for sx in (-1, 1):
        ex, ey = sx * 12 + look * 3, -16
        if mood == 'joy': c.line(T(spl(np.array([(ex - 7, ey + 3), (ex, ey - 6), (ex + 7, ey + 3)]), n=6)), 3.6 * u, INK, taper=(.2, .2))
        elif mood == 'sad': c.line(T([(ex - 6, ey - 4), (ex + 6, ey + 4)]), 3.4 * u, INK); c.line(T([(ex + 6, ey - 4), (ex - 6, ey + 4)]), 3.4 * u, INK)
        elif mood == 'fierce':
            c.fill(T(ellipse(ex, ey, 6, 7, 16)), INK); c.circle(*T([(ex - 2, ey - 3)])[0], 1.8 * u, '#ffffff')
            c.line(T([(ex - 8 * sx, ey - 12), (ex + 8 * sx, ey - 8)]), 3.2 * u, INK)
        else:
            c.fill(T(ellipse(ex, ey, 5.5, 1 if bl else 7.5, 16)), INK)
            if not bl: c.circle(*T([(ex - 1.8, ey - 3)])[0], 1.9 * u, '#ffffff')
    mo = spl(np.array([(-7, -1), (0, 4 if mood != 'sad' else -3), (7, -1)]), n=6) if mood != 'joy' else spl(np.array([(-8, -2), (0, 6), (8, -2)]), n=6)
    if mood == 'joy': c.fill(T(np.vstack([mo, [[0, -2]]])), '#7a1020'); fx.outline(c, T(np.vstack([mo, [[0, -2]]])), 2.4 * u ** .5, INK, 6)
    else: c.line(T(mo), 3 * u, INK, taper=(.3, .3))
    for k, w_ in enumerate((34, 22)): c.fill(T(rect(-26, 18 + k * 10, -26 + w_, 24 + k * 10, 3)), '#40070f', .55)
    c.fill(T([(20, 18), (30, 24), (20, 30)]), '#ffffff')
    L = c.layer(); L = fx.rim(L, 4 * u ** .5, 3 * u ** .5, '#ffd9a0', .7, .6)
    return L
