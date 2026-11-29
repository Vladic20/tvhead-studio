"""Painted anime eye layers. All painters take local coordinates X, Y (Y up) of one eye island
and px (local units per pixel) and return an (H, W, 4) straight-alpha layer.
Iris / highlight: X, Y in disc radii (disc edge = 1). Eye white: island bbox mapped to -1..1."""
import numpy as np
from . import paint as P

IRIS_STYLE = dict(col='#c8602a', light='#ffcf7a', dark='#2a0a08', ring='#7a2010', pupil='round', pupil_size=1.,
                  rings=2, radius=.80, glow=0., striation=.35, lid=.55, seed=1, sclera=None)

def iris(X, Y, px, **kw):
    s = dict(IRIS_STYLE, **kw); R = s['radius']
    x, y = X / R, Y / R; pxr = px / R
    r = np.hypot(x, y); ang = np.arctan2(y, x)
    H, W = X.shape; L = P.canvas(W, H)
    edge = P.cov(r - 1, pxr)
    # vertical body gradient: dark top -> main -> light bottom
    t = np.clip(.5 - y * .55, 0, 1)
    body = P.ramp(t, [(0, s['dark']), (.38, s['col']), (.78, s['col']), (1, s['light'])])
    L[..., :3] = body; L[..., 3] = edge
    # concentric bands (multi-ring)
    for k in range(int(s['rings'])):
        rr = .52 + .38 * (k + 1) / (s['rings'] + 1)
        P.over(L, s['ring'], P.cov(np.abs(r - rr) - .025, pxr) * .55)
        P.over(L, s['light'], P.cov(np.abs(r - rr + .06) - .018, pxr) * .35 * (y < 0))
    # radial striations
    if s['striation'] > 0:
        R0 = np.random.default_rng(s['seed'])
        n = 28; ph = R0.random(n) * .5
        st = np.zeros_like(r)
        for i in range(n):
            a0 = 2 * np.pi * (i + ph[i]) / n
            da = np.angle(np.exp(1j * (ang - a0)))
            st = np.maximum(st, P.cov(np.abs(da) * r - .012, pxr) * P.sstep(.38, .55, r) * (1 - P.sstep(.8, .95, r)))
        P.over(L, s['light'], st * s['striation'] * (.4 + .6 * (y < .1)))
    # bottom reflected-light crescent
    cres = P.u_sub(P.sd_circle(x, y, 0, -.08, .86), P.sd_circle(x, y, 0, .12, .86))
    P.over(L, s['light'], P.cov(cres, pxr) * .85 * (1 - P.sstep(.2, .7, np.abs(x))))
    # limbal ring
    P.over(L, s['dark'], P.cov(np.abs(r - .95) - .06, pxr))
    # glow core
    if s['glow'] > 0:
        g = np.clip(1 - r / .75, 0, 1) ** 1.5
        P.screen(L, s['light'], g * min(1, s['glow']))
    # pupil
    ps = s['pupil_size']; pk = s['pupil']; d = None
    if pk == 'round': d = P.sd_circle(x, y, 0, .02, .36 * ps)
    elif pk == 'dot': d = P.sd_circle(x, y, 0, .02, .16 * ps)
    elif pk == 'slit':
        d = P.sd_ellipse(x, y, 0, 0, .11 * ps, .78, 0.)
    elif pk == 'ring':
        d = P.u_union(P.sd_ring(x, y, 0, 0, .42 * ps, .09), P.sd_circle(x, y, 0, 0, .14 * ps))
    elif pk == 'star':
        a = ang; rr = .16 * ps + .26 * ps * np.abs(np.cos(2 * a)) ** 6
        d = (r - rr) * .7
    elif pk == 'petal':
        rr = .3 * ps * (.55 + .45 * np.abs(np.cos(2.5 * ang)))
        d = P.u_sub((r - rr) * .7, P.sd_circle(x, y, 0, 0, .07 * ps))
    elif pk == 'cross':
        d = P.u_union(P.sd_box(x, y, 0, 0, .06 * ps, .5 * ps), P.sd_box(x, y, 0, 0, .5 * ps, .06 * ps))
    if d is not None:
        if s['glow'] > 0: P.over(L, s['light'], P.cov(d - .08, pxr) * .6)
        P.over(L, s.get('pupil_col', '#07030a'), P.cov(d, pxr))
        if pk == 'slit': P.over(L, s['light'], P.cov(np.abs(d + .0) - .012, pxr) * .5)
    # upper lid shadow (hard cel band)
    if s['lid'] > 0:
        band = y - (.42 - .14 * x * x)
        P.over(L, s['dark'], P.cov(-band, pxr) * 0 + P.cov(-(-band), pxr) * s['lid'])
    L[..., 3] *= edge
    return L

HL_KINDS = ('tv', 'sparkle', 'sharp', 'soft', 'glint', 'none', 'ring')

def highlight(X, Y, px, kind='tv', col='#ffffff', R=.80, scale=1.):
    H, W = X.shape; L = P.canvas(W, H); x, y = X / R, Y / R; p = px / R
    c = lambda d, a=1.: P.over(L, col, P.cov(d, p) * a)
    k = scale
    if kind in ('tv', 'sparkle'):
        c(P.sd_ellipse(x, y, -.34, .38, .27 * k, .19 * k, .5))
        c(P.sd_circle(x, y, .36, -.36, .10 * k))
    if kind == 'sparkle':
        for (cx, cy, rr) in ((.18, .5, .07), (-.5, -.2, .06), (.52, .12, .045), (-.1, -.55, .05)):
            c(P.sd_circle(x, y, cx, cy, rr * k))
        r = np.hypot(x - .2, y + .1); a = np.arctan2(y + .1, x - .2)
        c((r - (.04 + .16 * np.abs(np.cos(2 * a)) ** 12) * k) * .6, .9)
        arc = P.u_inter(np.abs(np.hypot(x, y + .05) - .72) - .035, -(y + .25))
        c(arc, .8)
    if kind == 'sharp':
        c(P.sd_box(x, y, -.32, .36, .30 * k, .07 * k, .65, .02))
        c(P.sd_box(x, y, .36, -.34, .07 * k, .07 * k, .78))
    if kind == 'soft':
        c(P.sd_ellipse(x, y, -.3, .34, .22 * k, .15 * k, .4), .85)
        c(P.u_inter(np.abs(np.hypot(x, y) - .7) - .05, -(y + .35)), .55)
    if kind == 'glint':
        r = np.hypot(x + .3, y - .35); a = np.arctan2(y - .35, x + .3)
        c((r - (.05 + .22 * np.abs(np.cos(2 * a)) ** 14) * k) * .6)
        c(P.sd_circle(x, y, .35, -.35, .06 * k))
    if kind == 'ring':
        c(np.abs(np.hypot(x, y) - .62) - .03, .7)
        c(P.sd_circle(x, y, -.32, .36, .12 * k))
    return L

def eye_white(X, Y, px, col='#fbfaff', shadow='#b4b0dc', lid=.30, veins=0., seed=3, side=1):
    """X, Y island-local (-1..1, Y up). lid: depth of the upper-lid shadow band; veins: bloodshot amount"""
    H, W = X.shape; L = P.canvas(W, H, P.hexc(col))
    band = Y - (1 - lid * 2.2 + .25 * X * X)
    P.over(L, shadow, P.cov(-band, px) * 0 + P.cov(band, px) * 0 + (band > 0) * 1.)
    P.over(L, shadow, P.cov(np.abs(Y + .78 - .15 * X * X) - .05, px) * .5)
    if veins > 0:
        R0 = np.random.default_rng(seed); red = '#c8202a'
        for i in range(9):
            sx = R0.choice([-1, 1]) * .95; sy = R0.uniform(-.5, .5)
            pts = [(sx, sy)]
            for _ in range(5):
                lx, ly = pts[-1]; pts.append((lx - sx * R0.uniform(.08, .16), ly + R0.uniform(-.1, .1)))
            P.over(L, red, P.cov(P.sd_stroke(X, Y, pts, .045, .008), px) * veins)
    return L

def inkify(a, weight=1.5, lo=.3, hi=.6):
    """thicken + harden an existing line alpha mask (eyeline / eyelash / brow); weight in px"""
    a = P.dilate(a, weight)
    return P.sstep(lo, hi, P.blur(a, 1))
