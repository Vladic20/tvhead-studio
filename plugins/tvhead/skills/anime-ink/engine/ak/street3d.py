"""Rainy neon street of stream screens (3-D set for g3d).  Buildings line both sides of a wet road; every facade
carries emissive screens with chat bars that can be 'eaten' (go grey) by the demon and relit later."""
import math
import numpy as np
import ak
from . import g3d as G
from .g3d import M, Mesh
from .core import ramp, grid, fbm, over, glow, Cel, mixc, rgb

NEON = ['#ff2e88', '#22e0ff', '#ff8a1a', '#b05aff', '#3aff9a']
MATS = dict(wall=M('#2a2846', '#15142a', '#0a0a18', rim=.6), wall2=M('#34304e', '#1a1830', '#0c0b1a', rim=.6),
            road=M('#1c1c30', '#121224', kind='cel', rim=0, ink=0), curb=M('#3a3a58', '#1e1e34'),
            dead=M('#3a3c48', '#3a3c48', kind='emit'), bar=M('#0a0a16', '#0a0a16', kind='flat'), pole=M('#2a2a3e', '#101018', kind='metal', hi='#8a8aff'),
            lamp=M('#fff0c8', '#fff0c8', kind='emit'))
for i, cc in enumerate(NEON):
    MATS['n%d' % i] = M(cc, cc, kind='emit'); MATS['r%d' % i] = M(mixc(cc, '#141428', .55), mixc(cc, '#141428', .55), kind='emit', ink=0)

_rng = np.random.default_rng(11)
BLD, SCR = [], []
for sd in (-1, 1):
    z = -6.
    while z < 60:
        d = _rng.uniform(3, 6); h = _rng.uniform(7, 20); x = sd * (4.2 + _rng.uniform(0, 1.2))
        BLD.append((x + sd * 3, z + d / 2, 6, d - .2, h, len(BLD) % 2))
        for k in range(_rng.integers(2, 5)):
            sw, sh_ = _rng.uniform(1., 2.4), _rng.uniform(.7, 1.8); sy = _rng.uniform(1.8, min(h - 1, 9)); sz = z + _rng.uniform(.4, d - .4)
            SCR.append((x - sd * .02, sy, sz, sw, sh_, int(_rng.integers(0, 5)), sd, len(SCR)))
        z += d
SIGNS = [(sd * 3.9, 4.5 + _rng.uniform(0, 3), z, int(_rng.integers(0, 5)), sd) for sd in (-1, 1) for z in np.arange(2, 50, 7.5) + _rng.uniform(0, 3)]


def build(alive=lambda i: 1., f=0):
    """-> Mesh of the street.  alive(i) in 0..1 per screen (0 = eaten / grey)."""
    m = Mesh()
    m.add(*G.box((0, -.05, 25), (40, .1, 70)), 'road', 900)
    for sd in (-1, 1):
        m.add(*G.box((sd * 3.6, .06, 25), (.25, .12, 70)), 'curb', 901)
    for k, (x, z, w, d, h, v) in enumerate(BLD):
        m.add(*G.box((x, h / 2, z), (w, h, d)), 'wall' if v else 'wall2', 910 + k % 50)
    for x, y, z, w, h, c, sd, i in SCR:
        al = alive(i)
        mat = 'n%d' % c if al > .5 else 'dead'
        m.add(*G.box((x, y, z), (.06, h, w)), 'bar', 1000 + i)
        m.add(*G.box((x - sd * .04, y, z), (.02, h * .9, w * .94)), mat, 1000 + i)
        for r in range(3):
            yy = y + h * (.25 - .22 * r); ww = w * (.6 - .12 * ((i + r) % 3))
            m.add(*G.box((x - sd * .06, yy, z - w * .4 + ww / 2), (.01, h * .09, ww)), 'bar', 1000 + i)
        if al > .5:
            m.add(*G.box((x - sd * 1.2, .005, z), (1.6, .005, w * .5)), 'r%d' % c, 1600 + i)
    for x, y, z, c, sd in SIGNS:
        m.add(*G.box((x, y, z), (.12, 2.2, .5)), 'n%d' % c, 1700)
        m.add(*G.box((x + sd * .35, y + .8, z), (.7, .06, .06)), 'pole', 1701)
    for z in np.arange(0, 50, 9):
        for sd in (-1, 1):
            m.add(*G.loft((sd * 3.4, 0, z), (sd * 3.4, 4.6, z), [(0, .06), (1, .045)], n=8), 'pole', 1800)
            m.add(*G.loft((sd * 3.4, 4.6, z), (sd * 2.6, 4.75, z), [(0, .04), (1, .035)], n=6), 'pole', 1800)
            m.add(*G.ellipsoid((sd * 2.55, 4.68, z), (.14, .07, .14)), 'lamp', 1801)
    for z in (6, 19, 33):
        P = [(-3.8 + 7.6 * u, 6.5 - 1.1 * math.sin(math.pi * u), z) for u in np.linspace(0, 1, 9)]
        for a, b in zip(P[:-1], P[1:]): m.add(*G.loft(a, b, [(0, .02), (1, .02)], n=5, caps=False), 'pole', 1802)
    return m


def sky(cam, f):
    y = grid()[1] / ak.H
    im = ramp(y, [(0, '#0a0818'), (.45, '#1e1440'), (.62, '#4a1a5a'), (1, '#0a0a18')])
    n = fbm(ak.H // 4, ak.W // 4, (60, 24, 9), seed=3)
    import cv2
    n = cv2.resize(n.astype(np.float32), (ak.W, ak.H))[..., None]
    return im * (.8 + .4 * n)


def render(cam, f, alive=lambda i: 1., light=(.4, .8, .3), extra=(), fog=('#2a1844', 6, 46), lw=2.4):
    """-> backdrop image with the street, plus the street Scene layer/depth (characters rendered separately)."""
    im = sky(cam, f)
    m = build(alive, f)
    L, z = G.Scene().add(m, MATS).render(cam, light, (-.6, .2, .7), kick_col='#ff3a9a', kick_amt=.7, fog=fog, lw=lw, hatch=.3)
    im = over(im, L)
    return over(im, reflections(cam, f, alive, z)), z


def reflections(cam, f, alive, z):
    """wet-asphalt streaks: each lit screen mirrored in the road, depth-tested against the street"""
    c = Cel(); h, w = z.shape
    for x, y, zz, sw, sh_, col, sd, i in SCR:
        if alive(i) < .5: continue
        g = np.array([x - sd * .35, 0., zz])
        if cam.view(g[None])[0, 2] < .8: continue
        gx, gy = cam.px(g)
        if not (0 <= gx < w and 0 <= gy < h): continue
        if z[int(gy), int(gx)] < cam.view(g[None])[0, 2] - .6: continue
        mx, my = cam.px((x - sd * .35, -y, zz)); hw = .5 * sw * cam.scale_at(g) * .5
        ln = min(abs(my - gy), 900)
        for k, a in ((1., .16), (.45, .22)):
            c.fill(np.array([[gx - hw * k, gy], [gx + hw * k, gy], [mx + hw * k * .6, gy + ln], [mx - hw * k * .6, gy + ln]]), NEON[col], a)
    L = c.layer()
    import cv2
    return cv2.GaussianBlur(L, (0, 0), sigmaX=6, sigmaY=22)
