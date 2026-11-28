"""Hand-drawn TV-anime heads for close-ups: a turning head (yaw/pitch/roll) projected from a few 3-D landmarks,
raster cel shading with a hard terminator from a key light (the half-face shadow), cast shadow of the bangs, nose
and chin, layered eyes (sclera shade, gradient iris, rings, pupil, two catch-lights, heavy tapered upper lid with lash
flick), tapered brows, mouth shapes, spiky hair with gradient tips and a jagged sheen, and a bust with a patterned
haori.  Everything is vector + numpy: no image generation.  Original designs."""
import math
import numpy as np, cv2
import ak
from .core import Cel, rgb, f32, grid, smooth, spl, xf, ellipse, lerp, mixc, noise
from . import fx

INK = '#22101a'
HUNTER = dict(skin='#f6d8c4', skin_sh='#c98e8c', skin_deep='#94606e', blush='#ff8f8a',
              hair='#1c1422', hair_sh='#0d0a12', hair_tip='#ff6a1a', hair_tip_sh='#a8300e', sheen='#8c7aa8',
              iris_t='#4a0a0a', iris_m='#c2341a', iris_b='#ffb446', pupil='#1a0406', sclera='#fff8f2', sclera_sh='#c9c3dc',
              uni='#16141e', uni_sh='#0a0910', button='#ffc23a', haori='#ff7a1a', haori_sh='#b0420e', haori_pat='#140c10',
              lips='#b0605c', mouth='#4a0e16', teeth='#fffaf4', tongue='#d0505a', brow='#1c1422')
STREAMER = dict(HUNTER, hair='#3a2418', hair_sh='#1e120c', hair_tip='#5a3a24', hair_tip_sh='#2e1c10', sheen='#a08060',
                iris_t='#1a2a4a', iris_m='#3a6ab0', iris_b='#9ad0ff', uni='#2a2a3a', uni_sh='#15151f', haori='#3a3a52',
                haori_sh='#22223a', haori_pat='#ff7a1a', brow='#3a2418')


def _rot(yaw, pitch):
    a, p = yaw * 1.05, pitch * .45
    Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    return Rx @ Ry


class Head:
    """projection of head-local units (x right, y down, z toward viewer; ~100 units = half head height)"""

    def __init__(s, cx, cy, sc, yaw=0., pitch=0., roll=0.):
        s.c = np.array([cx, cy], float); s.u = sc / 100.; s.R = _rot(yaw, pitch); s.roll = roll; s.yaw = yaw
        s.cr, s.sr = math.cos(roll), math.sin(roll)

    def v(s, P):                                  # local 3-D -> view 3-D (still in units)
        return np.asarray(P, float) @ s.R.T

    def p(s, P):                                  # local 3-D -> screen px
        V = s.v(P); x, y = V[..., 0] * s.u, V[..., 1] * s.u
        return np.stack([s.c[0] + x * s.cr - y * s.sr, s.c[1] + x * s.sr + y * s.cr], -1)

    def p2(s, origin3, P2, sx=1.):                # 2-D shape (units) placed at a projected 3-D point, squashed in x
        o = s.p(origin3); P2 = np.asarray(P2, float) * (sx, 1.) * s.u
        return np.stack([o[0] + P2[:, 0] * s.cr - P2[:, 1] * s.sr, o[1] + P2[:, 0] * s.sr + P2[:, 1] * s.cr], -1)

    def fore(s, x):                               # horizontal foreshortening of a feature at local x
        a = s.yaw * 1.05 + math.atan2(x, 80)
        return max(.18, math.cos(a)) / math.cos(math.atan2(x, 80))

    def screen_to_view(s, X, Y):
        dx, dy = (X - s.c[0]) / s.u, (Y - s.c[1]) / s.u
        return dx * s.cr + dy * s.sr, -dx * s.sr + dy * s.cr


def _mask(polys, w, h, evenodd=False):
    c = Cel(w, h)
    for P in polys: c.fill(P, '#ffffff', 1., evenodd)
    return c.layer()[..., 3]


def _hull(P):
    P = np.asarray(P, np.float32); return cv2.convexHull(P).reshape(-1, 2).astype(float)


# ------------------------------------------------------------------ geometry of the head
def _skull(n=220, r=(82, 88, 84), c=(0, -22, -4)):
    r_ = np.random.default_rng(0); v = r_.standard_normal((n, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True)
    return v * r + c


JAW = np.array([(sg * x, y, z) for sg in (1, -1) for x, y, z in ((74, 8, 14), (68, 30, 16), (56, 54, 20), (36, 80, 32), (16, 97, 44))] + [(0, 104, 50)], float)
EYE_Y, EYE_X = 6., 34.


def _surf_z(x, y):
    """approximate surface depth of the face (for placing features)"""
    return 70 * math.sqrt(max(0., 1 - (x / 88.) ** 2)) * (1 - max(0., (y - 40) / 160.)) + 10


def face_hull(H):
    return _hull(H.p(np.vstack([_skull(), JAW])))


# ------------------------------------------------------------------ hair
STY = dict(hunter=dict(seed=5, span=(1.08, .84), crown=(46, 22), side=74, nb=8, bang=1.),
           streamer=dict(seed=8, span=(1.08, .84), crown=(16, 8), side=44, nb=7, bang=.75),
           mentor=dict(seed=12, span=(1.04, .92), crown=(64, 34), up=True, side=34, nb=6, bang=.5, flick=2.),
           girl=dict(seed=14, span=(1.0, 1.0), crown=(5, 4), side=128, sidew=30, nb=10, bang=.62, flick=.2),
           brute=dict(seed=16, span=(1.1, .8), crown=(7, 4), side=24, nb=5, bang=.28),
           villain=dict(seed=18, span=(1.06, .88), crown=(36, 18), side=52, nb=8, bang=.8))
MENTOR = dict(HUNTER, hair='#e6eaf6', hair_sh='#8e98c0', hair_tip='#cfe0ff', hair_tip_sh='#7a8ac8', sheen='#ffffff', brow='#c8d0e8',
              iris_t='#0a2a6a', iris_m='#2a7aff', iris_b='#bff0ff', uni='#141826', uni_sh='#0a0c14', haori='#1c2234', haori_sh='#10141f', haori_pat='#2a7aff')
GIRL = dict(HUNTER, hair='#4a2470', hair_sh='#220e38', hair_tip='#ff5a9a', hair_tip_sh='#a0285a', sheen='#c08aff', brow='#3a1a58',
            iris_t='#3a1a0a', iris_m='#c0701a', iris_b='#ffd27a', uni='#18141e', haori='#2a2236', haori_sh='#17121f', haori_pat='#ff5a9a', lips='#c0606a')
BRUTE = dict(HUNTER, skin='#e2b294', skin_sh='#a8706a', skin_deep='#6e4048', hair='#20140e', hair_sh='#0e0806', hair_tip='#3a2416', hair_tip_sh='#1a0e08',
             iris_t='#1a0e06', iris_m='#5a3a1a', iris_b='#a8804a', uni='#2a2e3a', haori='#3a3e52', haori_sh='#22253a', haori_pat='#ffc23a')
VILLAIN = dict(HUNTER, skin='#efd2c4', hair='#16080e', hair_sh='#080306', hair_tip='#c0182a', hair_tip_sh='#5a0812', sheen='#ff4a5a',
               iris_t='#3a0006', iris_m='#e0102a', iris_b='#ff8a6a', uni='#0c080c', uni_sh='#050305', haori='#1a0a10', haori_sh='#0c0408', haori_pat='#c0182a', brow='#16080e')


def _hair_polys(H, f, wind, style):
    """back mass (behind face) and bangs (over the face) in screen px"""
    S = STY.get(style, STY['hunter'])
    r = np.random.default_rng(S['seed'])
    yaw = H.yaw; back = []
    # back silhouette: spiky crown, sides down to the jaw
    pts = []; n = 15
    for i in range(n + 1):
        a = math.pi * (S['span'][0] + S['span'][1] * i / n) - yaw * .25
        R0 = 92 + 6 * math.sin(i * 1.7); L = S['crown'][0] + S['crown'][1] * r.random()
        if S.get('up'): L *= .4 + .9 * max(0., -math.sin(a)) ** 2
        tw = (wind * 18 + 6 * math.sin(f * .3 + i)) * (i / n)
        root = np.array([math.cos(a) * R0, -22 + math.sin(a) * R0 * 1.02])
        tip = np.array([math.cos(a - .14) * (R0 + L) + tw, -22 + math.sin(a - .14) * (R0 + L) * 1.02])
        pts += [root, tip]
    for sg in (1, -1):                                            # side locks over the ears to the cheek
        x0 = sg * (78 - 10 * sg * yaw)
        sw = S.get('sidew', 18); sl = S['side']
        pts_s = [(x0 - sg * 14, -50), (x0 + sg * sw, -40), (x0 + sg * (sw - 2), 20), (x0 + sg * 4, sl), (x0 - sg * 10, min(30, sl - 10))]
        back.append(spl(np.array(pts_s), True, corners=(3,), n=6))
    crown = np.array(pts)
    back.insert(0, crown)
    back = [H.p2((0, 0, 0), P, 1.) for P in back]
    # bangs: pointed clumps from the hairline
    bangs = []
    xs = np.linspace(-78, 78, S['nb'])
    for k, x in enumerate(xs):
        xx = x + yaw * 26 * (1 - abs(x) / 160.)
        w = 15 + 5 * r.random(); L = 62 + 26 * r.random() - 18 * (abs(x) / 78.) ** 2
        L *= S['bang']
        sway = wind * 6 * math.sin(f * .25 + k) + 8 * (x / 78.)
        top = -80 - 10 * math.cos(x / 78 * 1.3)
        tip = (xx + sway + S.get('flick', 1.) * (6 if x > 0 else -6), top + L)
        P = np.array([(xx - w, top - 10), (xx - w * .55, top + L * .5), tip, (xx + w * .4, top + L * .55), (xx + w, top - 10)])
        bangs.append(H.p2((0, 0, 0), spl(P, False, corners=(2,), n=8), 1.))
    top_cap = H.p2((0, 0, 0), np.array([(math.cos(a) * 90, -22 + math.sin(a) * 92) for a in np.linspace(math.pi * 1.02, math.pi * 1.98, 24)] + [(70, -62), (-70, -62)]), 1.)
    bangs.insert(0, top_cap)
    return back, bangs


def _hair_paint(H, Mk, pal, light2, w, h, seed, tips=True):
    X, Y = grid(h, w); vx, vy = H.screen_to_view(X, Y)
    rad = np.sqrt(vx ** 2 + ((vy + 22) * .98) ** 2)
    t = smooth(96, 128, rad) if tips else np.zeros_like(rad)
    base = rgb(pal['hair'])[None, None] * (1 - t[..., None]) + rgb(pal['hair_tip']) * t[..., None]
    sh = rgb(pal['hair_sh'])[None, None] * (1 - t[..., None]) + rgb(pal['hair_tip_sh']) * t[..., None]
    nd = (vx * light2[0] + (vy + 22) * light2[1]) / (rad + 1e-3)
    jag = .18 * np.sin(vx * .21 + vy * .05) + .1 * np.sin(vx * .53)
    dark = smooth(-.08, .02, -(nd + jag + .15))
    col = base * (1 - dark[..., None]) + sh * dark[..., None]
    # sheen ring: jagged band on the lit side
    ring = np.exp(-((rad - 66 - 6 * np.sin(vx * .33)) / 4.) ** 2) * (np.sin(vx * .45) > -.2) * smooth(.1, .5, nd)
    col = col + ring[..., None] * (rgb(pal['sheen']) - col) * .9
    return col


# ------------------------------------------------------------------ eyes
def eye(c, H, side, pal, open_=1., look=(0, 0), angry=0., glow=0., lw=1., closed_smile=False, slit=False):
    """side +1 = character's left eye (screen right when facing viewer)"""
    x = side * EYE_X; o3 = (x, EYE_Y, _surf_z(x, EYE_Y)); fsx = H.fore(x)
    W_, Hh = 25., 16.
    o = H.p(o3); u = H.u
    T = lambda P: H.p2(o3, P, fsx)
    inner, outer = -side, side                                   # local x direction of inner/outer corner
    ang = angry * 5
    if open_ < .12 or closed_smile:                              # closed lid line with lashes
        bend = -6 if closed_smile else 5
        P = spl(np.array([(inner * W_, 1 + ang * .2), (0, bend), (outer * W_ * 1.05, 0)]), n=10)
        c.line(T(P), 4.2 * lw * u * .5, INK, taper=(.35, .2), seed=3 + side)
        for k in range(3):
            q = P[-1 - k * 3]; c.line(T(np.array([q, q + (outer * (6 + 2 * k), 5 + k)])), 2.2 * lw * u * .5, INK, taper=(0., .9), seed=k)
        return c
    op = open_
    top = spl(np.array([(inner * W_, 1 + ang), (inner * W_ * .4, -Hh * op - ang * .6), (outer * W_ * .45, -Hh * op * 1.05), (outer * W_, -3 * op)]), n=10)
    bot = spl(np.array([(outer * W_, -3 * op), (outer * W_ * .3, Hh * .62 * op), (inner * W_ * .6, Hh * .5 * op), (inner * W_, 1 + ang)]), n=10)
    scl = np.vstack([top, bot])
    c.fill(T(scl), pal['sclera'])
    c.clip(T(scl))
    c.fill(T(np.vstack([top, top[::-1] + (0, 7)])), pal['sclera_sh'])        # lid shadow on the white
    ix, iy = look[0] * 6, look[1] * 3 + 1
    ir = (11.2, 14.6)
    I = ellipse(ix, iy, *ir, n=40)
    c.lgrad(T(I), tuple(T(np.array([(ix, iy - ir[1])]))[0]), tuple(T(np.array([(ix, iy + ir[1])]))[0]),
            [(0, pal['iris_t'], 1), (.45, pal['iris_m'], 1), (1, pal['iris_b'], 1)])
    for k in range(10):                                           # iris striations
        a = k / 10 * 2 * math.pi
        c.line(T(np.array([(ix + math.cos(a) * 4, iy + math.sin(a) * 5), (ix + math.cos(a) * 8.6, iy + math.sin(a) * 11)])), .9 * u * .5 * lw, pal['iris_t'], taper=(.2, .6), a=.5)
    c.line(T(ellipse(ix, iy, ir[0] * .7, ir[1] * .7, 30)), .8 * u * .5 * lw, pal['iris_b'], taper=(0, 0), a=.5)
    if slit: c.fill(T(spl(np.array([(ix, iy - 11), (ix + 2.2, iy), (ix, iy + 11), (ix - 2.2, iy)]), True, corners=(0, 2), n=6)), pal['pupil'])
    else: c.fill(T(ellipse(ix, iy + .5, 4.6, 6.2, 24)), pal['pupil'])
    c.fill(T(np.vstack([top, top[::-1] + (0, 4.5)])), pal['iris_t'], .55)  # upper lid shade over the iris
    c.ring(*T(np.array([(ix, iy)]))[0], ir[0] * u * fsx, 1.3 * u * lw, pal['pupil'], .8)
    c.fill(T(ellipse(ix - 4 * outer * -1 - 3, iy - 5, 3.4, 4.2, 18)), '#ffffff')                       # catch-lights
    c.fill(T(ellipse(ix + 4, iy + 6, 1.5, 1.8, 12)), '#ffffff', .9)
    if glow > 0: c.fill(T(I), pal['iris_b'], .35 * glow)
    c.unclip()
    # heavy upper lid with an outer lash flick, thin lower lid on the outer two thirds, crease
    c.line(T(top), 5.2 * lw * u * .5, INK, taper=(.45, .1), seed=11 + side, tmin=.2)
    e = top[-1]; c.line(T(np.array([top[-6], e + (outer * 3, -1), e + (outer * 8, -5 - 2 * op)])), 3.4 * lw * u * .5, INK, taper=(.1, .9))
    c.line(T(np.array([e + (outer * -2, 1), e + (outer * 6, 2.5)])), 2. * lw * u * .5, INK, taper=(.1, .9))
    c.line(T(bot[2:16]), 1.6 * lw * u * .5, INK, taper=(.6, .5), seed=13 + side, a=.85)
    c.line(T(top[3:-2] + (0, -6 - 2 * op)), 1.2 * lw * u * .5, INK, taper=(.5, .5), a=.6)
    return c


def brow(c, H, side, pal, angry=0., raise_=0., lw=1.):
    x = side * EYE_X; o3 = (x, -22 - raise_ * 6, _surf_z(x, -22)); fsx = H.fore(x)
    inner, outer = -side, side; a = angry
    P = spl(np.array([(inner * 20, 3 + 4 * a), (inner * 4, -3 - 1 * a), (outer * 14, -3 + 2 * a), (outer * 24, 3 + 3 * a)]), n=8)
    c.line(H.p2(o3, P, fsx), 5.6 * lw * H.u * .5, pal['brow'], taper=(.15, .7), seed=21 + side, tmin=.25)
    return c


def mouth(c, H, pal, kind='set', open_=0., lw=1.):
    o3 = (0, 62, _surf_z(0, 62) - 4); fsx = H.fore(0) * .9 + .1
    T = lambda P: H.p2(o3, P, fsx); u = H.u
    if kind == 'shout' or open_ > .15:
        o = max(open_, .3); w = 15 + 5 * o
        P = spl(np.array([(-w, -2), (0, -5), (w, -2), (w * .55, 14 * o), (0, 22 * o), (-w * .55, 14 * o)]), True, corners=(0, 2), n=8)
        c.fill(T(P), pal['mouth']); c.clip(T(P))
        c.fill(T(np.array([(-w, -8), (w, -8), (w, 1), (-w, 1)])), pal['teeth'])
        c.fill(T(ellipse(0, 22 * o, w * .6, 9 * o, 24)), pal['tongue'])
        c.unclip(); fx.outline(c, T(P), 2.8 * lw * u * .5, INK, 4)
    elif kind == 'smile':
        c.line(T(spl(np.array([(-13, -1), (0, 4), (13, -1)]), n=8)), 2.6 * lw * u * .5, INK, taper=(.3, .3))
    else:
        c.line(T(spl(np.array([(-11, 0), (0, 1.2), (11, -.5)]), n=8)), 2.4 * lw * u * .5, INK, taper=(.35, .35))
        c.line(T(np.array([(-5, 9), (5, 9)])), 1.4 * lw * u * .5, INK, taper=(.5, .5), a=.5)
    return c


# ------------------------------------------------------------------ bust
def _haori_pattern(vx, vy):
    """waveform bars in rows: an original stream-audio motif"""
    row = np.floor((vy + 400) / 34.); yc = (row + .5) * 34. - 400
    bar = np.floor(vx / 7.); ph = np.sin(bar * 1.7 + row * 2.3) * .6 + np.sin(bar * .53 + row) * .4
    hgt = (np.abs(ph) * .85 + .1) * 12.
    return ((np.abs(vy - yc) < hgt) & (np.mod(vx, 7.) < 3.6)).astype(f32)


def bust(cx, cy, sc, f=0, pal=HUNTER, yaw=0., pitch=0., roll=0., light=(-.7, -.35, .62), eyes=1., look=(0, 0), angry=0.,
         mouth_kind='set', mouth_open=0., wind=0., glow=0., style='hunter', key='#ffffff', key_amt=0., shade='#2a2050', shade_amt=0.,
         rim='#ffffff', rim_amt=.0, rim_dir=(1, 0), sweat=0., w=None, h=None, closed_smile=False, slit=False, show_body=True, tear=0., visor=0., marks=0.):
    """-> premultiplied RGBA layer.  (cx, cy) = face centre (between the eyes), sc = px per 100 head units."""
    w = w or ak.W; h = h or ak.H
    H = Head(cx, cy, sc, yaw, pitch, roll); u = H.u; lw = max(.55, min(1.6, (sc / 420.) ** .35))
    Lv = np.asarray(light, float); Lv /= np.linalg.norm(Lv); light2 = Lv[:2] / (np.linalg.norm(Lv[:2]) + 1e-6)
    X, Y = grid(h, w); vx, vy = H.screen_to_view(X, Y)
    out = np.zeros((h, w, 3), f32); A = np.zeros((h, w), f32)

    def put(col, m):
        nonlocal out, A
        m = np.clip(m, 0, 1)[..., None]; out = out * (1 - m) + col * m; A = A + (1 - A) * m[..., 0]

    def tone(c_):                                  # key light + shade recolour
        return c_
    sk_l = mixc(pal['skin'], key, key_amt); sk_s = mixc(pal['skin_sh'], shade, shade_amt); sk_d = mixc(pal['skin_deep'], shade, shade_amt)
    back, bangs = _hair_polys(H, f, wind, style)
    # back hair
    Mb = _mask(back, w, h)
    put(_hair_paint(H, Mb, pal, light2, w, h, 1) * (1 - .2 * shade_amt) + 0, Mb)
    c = Cel(w, h)
    for b in back: fx.outline(c, b, 4.4 * lw * u * .5, INK, 51)
    L = c.layer(); put(L[..., :3] / np.maximum(L[..., 3:4], 1e-4), L[..., 3])
    # body: neck, collar, shoulders with the haori
    if show_body:
        nk = H.p(np.array([(-30, 60, 10), (30, 60, 10), (34, 170, 0), (-34, 170, 0)]))
        Mn = _mask([nk], w, h)
        nshade = smooth(-.2, .2, -(vx * light2[0]) / 30.) * .5 + .5
        put(sk_s[None, None] * np.ones((h, w, 1), f32), Mn)
        sx = 1 - .25 * abs(yaw)
        sh_poly = H.p2((0, 0, 0), np.array([(-44 * sx, 118), (-120 * sx, 150), (-300 * sx, 230), (-330 * sx, 900), (330 * sx, 900), (300 * sx, 230), (120 * sx, 150), (44 * sx, 118)]) + (yaw * -30, 0))
        Mu = _mask([spl(sh_poly, True, corners=(3, 4), n=8)], w, h)
        ucol = rgb(pal['uni']) * (1 - .4 * smooth(-.1, .1, -(vx - yaw * -30) * light2[0] / 100.))[..., None]
        put(ucol, Mu)
        col_ = H.p2((0, 0, 0), np.array([(-50 * sx, 96), (50 * sx, 96), (56 * sx, 148), (0, 170), (-56 * sx, 148)]) + (yaw * -22, 0))
        put(rgb(pal['uni']) * np.ones((h, w, 1), f32), _mask([col_], w, h))
        for sg in (1, -1):   # haori panels from the shoulders, lapel line toward the centre
            hp = H.p2((0, 0, 0), np.array([(sg * 60 * sx, 130), (sg * 320 * sx, 210), (sg * 360 * sx, 900), (sg * 110 * sx, 900), (sg * 74 * sx, 300)]) + (yaw * -30, 0))
            Mh = _mask([spl(hp, True, corners=(1, 2, 3), n=8)], w, h)
            lit = smooth(-.1, .1, (sg * light2[0] * -1 + .0)) if True else 1
            base = rgb(pal['haori']) if sg * light2[0] < 0 else rgb(pal['haori_sh'])
            pat = _haori_pattern(vx - yaw * -30, vy)
            col = base[None, None] * (1 - pat[..., None]) + rgb(pal['haori_pat']) * pat[..., None]
            put(col, Mh); c = Cel(w, h); fx.outline(c, spl(hp, True, corners=(1, 2, 3), n=8), 4.5 * lw * u * .5, INK, 30 + sg)
            L = c.layer(); put(L[..., :3] / np.maximum(L[..., 3:4], 1e-4), L[..., 3])
        cb = Cel(w, h)
        for k in range(2): cb.circle(*H.p2((0, 0, 0), np.array([(yaw * -26, 190 + k * 70)]))[0], 7 * u, pal['button'])
        fx.outline(cb, col_, 3.4 * lw * u * .5, INK, 41); fx.outline(cb, nk[[0, 3]], 3 * lw * u * .5, INK, 42, closed=False); fx.outline(cb, nk[[1, 2]], 3 * lw * u * .5, INK, 43, closed=False)
        L = cb.layer(); put(L[..., :3] / np.maximum(L[..., 3:4], 1e-4), L[..., 3])
    # face
    hull = face_hull(H); Mf = _mask([hull], w, h)
    # ellipsoid normals for the terminator
    Rt = H.R; rads = np.array([80., 104., 82.]); cen = np.array([0., -4., -6.])
    p0 = np.stack([vx, vy, np.zeros_like(vx)], -1) @ Rt - cen; d = np.array([0, 0, 1.]) @ Rt
    a_ = np.sum((d / rads) ** 2); b_ = 2 * np.sum(p0 * d / rads ** 2, -1); c_ = np.sum((p0 / rads) ** 2, -1) - 1
    disc = np.maximum(b_ * b_ - 4 * a_ * c_, 0); tt = (-b_ + np.sqrt(disc)) / (2 * a_)
    Pp = p0 + tt[..., None] * d; Nl = Pp / rads ** 2; Nv = Nl @ Rt.T; Nv /= np.linalg.norm(Nv, axis=-1, keepdims=True) + 1e-9
    nd = Nv @ Lv
    # nose cast shadow and under-chin are added as polygons below
    shm = smooth(.12, .16, -nd + .18)
    col = sk_l[None, None] * (1 - shm[..., None]) + sk_s * shm[..., None]
    nz = _surf_z(0, 30) + 16
    nose_sh = H.p(np.array([(0, -6, nz - 14), (-light2[0] * 4, 30, nz), (-light2[0] * 9, 33, nz - 6), (-light2[0] * 6, 22, nz - 10)]))
    Mns = _mask([nose_sh], w, h)
    col = col * (1 - Mns[..., None]) + sk_s * Mns[..., None]
    # bangs cast shadow on the forehead
    Mbs = _mask([b + (light2[0] * -6 * u * 0, 12 * u) for b in bangs[1:]] + [bangs[0] + (0, 10 * u)], w, h)
    col = col * (1 - Mbs[..., None]) + sk_s * Mbs[..., None]
    deep = smooth(.5, .6, -nd + .1) * shm
    col = col * (1 - deep[..., None] * .6) + sk_d * deep[..., None] * .6
    bl = np.exp(-(((vx - 44) / 16.) ** 2 + ((vy - 34) / 7.) ** 2)) + np.exp(-(((vx + 44) / 16.) ** 2 + ((vy - 34) / 7.) ** 2))
    col = col + bl[..., None] * (rgb(pal['blush']) - col) * .35
    put(col, Mf)
    # features
    c = Cel(w, h)
    fx.outline(c, hull, 4.8 * lw * u * .5, INK, 7, tremor=.2)
    for sd in (1, -1):
        if H.fore(sd * EYE_X) > .25 and visor < .5:
            eye(c, H, sd, pal, eyes, look, angry, glow, lw, closed_smile, slit)
            brow(c, H, sd, pal, angry, lw=lw)
    nzp = H.p(np.array([(0, 30, nz)]))[0]
    side = -1 if light2[0] > 0 else 1
    c.line(H.p(np.array([(side * 1, 12, nz - 6), (side * -1, 30, nz), (side * -6, 33, nz - 4)])), 2.4 * lw * u * .5, INK, taper=(.6, .3))
    mouth(c, H, pal, mouth_kind, mouth_open, lw)
    if marks > 0:
        for sd in (1, -1):
            for k in range(2):
                P = H.p(np.array([(sd * (24 + 12 * k), 24 + 6 * k, 70), (sd * (40 + 14 * k), 40 + 5 * k, 62), (sd * (60 + 6 * k), 42 + 8 * k, 50)]))
                c.line(spl(P, n=6), 3.4 * u * .5 * lw, '#c0182a', taper=(.1, .8), a=marks)
        g = H.p(np.array([(0, -58, 84), (-9, -44, 86), (0, -30, 88), (9, -44, 86)])); c.fill(g, '#c0182a', marks)
    if visor > 0:
        band = H.p(np.array([(-104, -14, 40), (-40, -18, 86), (40, -18, 86), (104, -14, 40), (104, 22, 40), (40, 26, 86), (-40, 26, 86), (-104, 22, 40)]))
        c.fill(spl(band, True, corners=(0, 3, 4, 7), n=6), '#0c0e18', visor); fx.outline(c, band, 3.6 * lw * u * .5, INK, 77)
        led = H.p(np.array([(-80, 4, 64), (-30, 4, 88), (30, 4, 88), (80, 4, 64)]))
        c.line(spl(led, n=10), 3. * u * .5 * lw, '#7ad8ff', taper=(.3, .3), a=visor)
        c.line(spl(H.p(np.array([(-60, -6, 76), (0, -9, 90), (60, -6, 76)])), n=8), 2. * u * .5 * lw, '#3a4460', taper=(.3, .3), a=visor)
    if sweat > 0:
        sp = H.p(np.array([(-62, -8, 50)]))[0]
        dr = spl(np.array([(0, -14), (6, 0), (0, 6), (-6, 0)]), True, corners=(0,), n=6) * u * 1.4 * sweat + sp
        c.fill(dr, '#dff2ff', .95); fx.outline(c, dr, 2 * lw * u * .5, INK, 3)
    if tear > 0:
        for sd in (1, -1):
            tp = H.p(np.array([(sd * 30, 16, 66), (sd * 34, 40, 64), (sd * 30, 70, 58)]))
            c.line(spl(tp, n=8), 4 * u * .5 * tear, '#cfe8ff', taper=(.2, .6), a=.8)
    L = c.layer(); put(L[..., :3] / np.maximum(L[..., 3:4], 1e-4), L[..., 3])
    # bangs over the face
    Mg = _mask(bangs, w, h)
    put(_hair_paint(H, Mg, pal, light2, w, h, 2, tips=True), Mg)
    c = Cel(w, h)
    for i, b in enumerate(bangs[1:]): fx.outline(c, b, 3.8 * lw * u * .5, INK, 60 + i, closed=False)
    L = c.layer(); put(L[..., :3] / np.maximum(L[..., 3:4], 1e-4), L[..., 3] * (1 - Mg + Mg))
    # rim light on the silhouette
    if rim_amt > 0:
        a = A.copy(); dx, dy = rim_dir; s_ = max(3, int(5 * u * .5))
        sh_ = cv2.warpAffine(a, np.float32([[1, 0, -dx * s_], [0, 1, -dy * s_]]), (w, h))
        m = np.clip(a - sh_, 0, 1) * rim_amt; out = out * (1 - m[..., None]) + rgb(rim) * m[..., None]
    return np.dstack([out * A[..., None], A]).astype(f32)


def eye_ecu(cx, cy, sc, f=0, pal=HUNTER, open_=1., look=(0, 0), angry=0., glow=0., w=None, h=None, slit=False, side=1,
            skin_tone=None):
    """extreme close-up of one eye: the face patch around it (skin with terminator band), brow, and the eye"""
    w = w or ak.W; h = h or ak.H
    H = Head(cx - side * EYE_X * sc / 100., cy - EYE_Y * sc / 100., sc)
    X, Y = grid(h, w); vx, vy = H.screen_to_view(X, Y)
    sk = rgb(skin_tone or pal['skin']); shc = rgb(pal['skin_sh'])
    t = smooth(-.03, .03, (vx * .8 + vy * .3) / 100. - .55 * side)
    col = sk * (1 - t[..., None]) + shc * t[..., None]
    c = Cel(w, h); eye(c, H, side, pal, open_, look, angry, glow, 1.4); brow(c, H, side, pal, angry, lw=1.4)
    L = c.layer(); col = col * (1 - L[..., 3:4]) + L[..., :3]
    return np.dstack([col, np.ones((h, w), f32)]).astype(f32)
