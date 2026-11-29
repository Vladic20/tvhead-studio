"""Face-skin overlays painted in *face space*: fx, fy measured in half eye-distances from the eye midpoint
(+fx = character's left, +fy = up, eyes at (+-1, 0), mouth around fy = -1.4).
Inputs: F = (H, W, 3) array [fx, fy, front] (front = forward-facing weight, 0 outside the face), px = (H, W)
face units per pixel. Each painter draws onto L (RGBA layer over the original skin) in place."""
import numpy as np
from . import paint as P

def _m(F): return (F[..., 2] > .25).astype(np.float32)

def blush(L, F, px, amt=1., col='#ff7a8a', hatch=True, ink='#d0485a'):
    x, y = F[..., 0], F[..., 1]; m = _m(F)
    for sd in (-1, 1):
        d = np.hypot((x - sd * 1.12) / .62, (y + .78) / .30)
        P.over(L, col, np.clip(1 - d, 0, 1) ** .8 * .55 * amt * m)
        if hatch:
            for k in range(4):
                cx = sd * (.82 + k * .2)
                P.over(L, ink, P.cov(P.sd_stroke(x, y, [(cx - .07, -.92), (cx + .07, -.64)], .05, .03), px) * .9 * amt * m)

def gloom(L, F, px, amt=1., col='#4a3a9a', top=1.9, bottom=.55, n=13):
    """vertical shock / dread lines across the forehead and upper face"""
    x, y = F[..., 0], F[..., 1]; m = _m(F)
    fade = P.sstep(bottom, bottom + .6, y) * (1 - P.sstep(top, top + .3, y))
    P.over(L, col, fade * .35 * amt * m)
    for k in range(n):
        cx = -1.9 + 3.8 * k / (n - 1); ln = .7 + .5 * ((k * 7) % 5) / 4
        d = P.sd_stroke(x, y, [(cx, top + .2), (cx, top + .2 - ln * (top - bottom + .4))], .05, .01)
        P.over(L, col, P.cov(d, px) * amt * m * (y > bottom - .3))

def tears(L, F, px, amt=1., col='#9adcff', line='#3a7ad0', shine='#ffffff', side=(-1, 1)):
    x, y = F[..., 0], F[..., 1]; m = _m(F)
    for sd in side:
        # pooled water on the lower lid + stream down the cheek
        pool = P.sd_ellipse(x, y, sd * 1.0, -.38, .55, .09)
        stream = P.sd_stroke(x, y, P.bez((sd * 1.25, -.4), (sd * 1.4, -1.0), (sd * 1.22, -1.9)), .22 * amt, .08)
        d = P.u_union(pool, stream)
        P.over(L, line, P.cov(d - .035, px) * m)
        P.over(L, col, P.cov(d, px) * .92 * m)
        P.over(L, shine, P.cov(P.sd_stroke(x, y, P.bez((sd * 1.2, -.55), (sd * 1.31, -1.0), (sd * 1.2, -1.6)), .04, .01), px) * m)

def veins(L, F, px, amt=1., col='#b0102a', at=(.95, 1.55), sc=.55):
    """popping anger vein (four curved strokes) on the temple / forehead"""
    x, y = F[..., 0], F[..., 1]; m = _m(F)
    cx, cy = at
    for k in range(4):  # four arcs, one per quadrant, each bowing in toward the centre
        a = np.pi / 4 + k * np.pi / 2; ox, oy = cx + np.cos(a) * .8 * sc, cy + np.sin(a) * .8 * sc
        for sgn in (-1, 1):
            t = a + np.pi + sgn * np.linspace(0, .5, 6)
            pts = [(ox + np.cos(u) * .5 * sc, oy + np.sin(u) * .5 * sc) for u in t]
            P.over(L, col, P.cov(P.sd_stroke(x, y, pts, .11 * sc, .025 * sc), px) * amt * m)

def rage_shadow(L, F, px, amt=1., col='#6a1a3a'):
    """dark hatching above the eyes and under the brow ridge (menacing shade)"""
    x, y = F[..., 0], F[..., 1]; m = _m(F)
    band = P.sstep(.15, .45, y) * (1 - P.sstep(.9, 1.2, y)) * (np.abs(x) < 2.2)
    P.over(L, col, band * .45 * amt * m)
    for k in range(16):
        cx = -2 + 4 * k / 15
        P.over(L, col, P.cov(P.sd_stroke(x, y, [(cx - .12, .35), (cx + .14, 1.0)], .045, .015), px) * .8 * amt * m * (np.abs(x) > .25))

def sweat(L, F, px, amt=1., col='#bfe6ff', line='#3a6ac0', at=((1.75, 1.1), (-1.9, .2))):
    x, y = F[..., 0], F[..., 1]; m = _m(F)
    for (cx, cy) in at:
        d = P.u_union(P.sd_circle(x, y, cx, cy, .16), P.sd_poly(x, y, [(cx - .14, cy + .06), (cx, cy + .42), (cx + .14, cy + .06)]))
        P.over(L, line, P.cov(d - .035, px) * amt * m); P.over(L, col, P.cov(d, px) * amt * m)
        P.over(L, '#ffffff', P.cov(P.sd_circle(x, y, cx - .05, cy + .03, .045), px) * amt * m)

def cel_shadow(L, F, px, amt=1., col='#c9787f', bangs=True, nose=True, seed=2):
    """painted hard shadows: scalloped band under the bangs, nose wedge, under-lip tick"""
    x, y = F[..., 0], F[..., 1]; m = _m(F)
    if bangs:
        R = np.random.default_rng(seed); edge = 1.62 + .0 * x
        for k in range(7):
            c = -2.4 + 4.8 * k / 6 + R.uniform(-.15, .15)
            edge = edge - .28 * np.exp(-((x - c) / .32) ** 2)
        P.over(L, col, P.cov(edge - y, px) * .85 * amt * m)
    if nose:
        P.over(L, col, P.cov(P.sd_poly(x, y, [(-.08, -.25), (-.26, -.82), (-.02, -.86)]), px) * .9 * amt * m)
        P.over(L, col, P.cov(P.sd_ellipse(x, y, 0, -1.72, .2, .045), px) * .6 * amt * m)

# ---------- marks / scars / tattoos (original designs) ----------
def _scar(L, x, y, px, pts, w, m, col='#b85a64', hi='#f2c2b8', stitches=0):
    d = P.sd_stroke(x, y, pts, w, w * .3)
    P.over(L, col, P.cov(d, px) * m)
    P.over(L, hi, P.cov(P.sd_stroke(x, y, pts, w * .35, w * .1), px) * m * .8)
    pts = np.asarray(pts)
    for k in range(stitches):
        t = (k + .5) / stitches; i = t * (len(pts) - 1); i0 = int(i); f = i - i0
        p = pts[i0] * (1 - f) + pts[min(i0 + 1, len(pts) - 1)] * f
        dv = pts[min(i0 + 1, len(pts) - 1)] - pts[i0]; nv = np.array([-dv[1], dv[0]]) / (np.hypot(*dv) + 1e-9)
        P.over(L, '#5a2a30', P.cov(P.sd_stroke(x, y, [p - nv * w * 1.6, p + nv * w * 1.6], w * .35), px) * m)

def mark(L, F, px, kind, col=None, side=1, amt=1., seed=5):
    x, y = F[..., 0], F[..., 1]; m = _m(F) * amt; s = side
    if kind == 'scar_eye':      # vertical slash through one eye
        _scar(L, x, y, px, P.bez((s * .85, 1.35), (s * 1.0, .2), (s * 1.15, -1.0)), .11, m)
    elif kind == 'scar_cross':  # X on the cheek
        _scar(L, x, y, px, [(s * .95, -.6), (s * 1.6, -1.25)], .09, m)
        _scar(L, x, y, px, [(s * 1.6, -.6), (s * .95, -1.25)], .09, m)
    elif kind == 'stitch':      # stitched scar across the nose bridge
        _scar(L, x, y, px, P.bez((-.9, -.32), (0, -.12), (.95, -.45)), .08, m, stitches=6)
    elif kind == 'tribal':      # two war-paint stripes under each eye + chin bar
        c = col or '#a0182a'
        for sd in (-1, 1):
            for k in range(2):
                d = P.sd_stroke(x, y, [(sd * (.55 + .18 * k), -.5 - .08 * k), (sd * (.95 + .25 * k), -1.25 - .12 * k)], .13, .03)
                P.over(L, c, P.cov(d, px) * m)
        P.over(L, c, P.cov(P.sd_box(x, y, 0, -2.3, .12, .05), px) * m)
    elif kind == 'crest':       # original forehead emblem: split diamond with four rays
        c = col or '#c01828'; cy = 1.55
        dia = np.abs(x) * 1.1 + np.abs(y - cy) - .26
        d = P.u_sub(dia, np.abs(x) - .03)
        for a in (0, np.pi / 2, np.pi, 3 * np.pi / 2):
            d = np.minimum(d, P.sd_stroke(x, y, [(np.cos(a) * .34, cy + np.sin(a) * .34), (np.cos(a) * .52, cy + np.sin(a) * .52)], .06, .0))
        P.over(L, c, P.cov(d, px) * m)
    elif kind == 'demon_veins': # branching dark veins spreading down from both eyes
        c = col or '#3a0a2a'; R = np.random.default_rng(seed)
        for sd in (-1, 1):
            for b in range(4):
                p = np.array([sd * (1.2 + .2 * b), -.3 - .1 * b]); pts = [p.copy()]; ang = -np.pi / 2 + sd * R.uniform(.1, .7)
                for _ in range(6):
                    ang += R.uniform(-.5, .5); p = p + .17 * np.array([np.cos(ang), np.sin(ang)]); pts.append(p.copy())
                P.over(L, c, P.cov(P.sd_stroke(x, y, pts, .07, .01), px) * m)
                q = pts[3]; br = [q, q + .3 * np.array([np.cos(ang + sd * 1.), np.sin(ang + sd * 1.)])]
                P.over(L, c, P.cov(P.sd_stroke(x, y, br, .04, .005), px) * m)
    elif kind == 'dots':        # three-dot tattoo under one eye
        c = col or '#2a1a3a'
        for k in range(3):
            P.over(L, c, P.cov(P.sd_circle(x, y, s * (.75 + .22 * k), -.62 - .1 * k, .06), px) * m)
    elif kind == 'flame_cheek': # original stylised ember curl on one cheek
        c = col or '#d8402a'
        for k, w in enumerate((.16, .1)):
            pts = P.bez((s * (.9 + .25 * k), -1.55), (s * (1.7 + .1 * k), -1.0), (s * (1.05 + .2 * k), -.45))
            P.over(L, c, P.cov(P.sd_stroke(x, y, pts, w, .0), px) * m)
    elif kind == 'stripes':     # beast stripes on both cheeks
        c = col or '#2a1418'
        for sd in (-1, 1):
            for k in range(3):
                P.over(L, c, P.cov(P.sd_stroke(x, y, [(sd * 2.1, -.5 - .3 * k), (sd * 1.45, -.62 - .3 * k)], .12, .0), px) * m)
    else:
        raise KeyError(kind)

MARKS = ('scar_eye', 'scar_cross', 'stitch', 'tribal', 'crest', 'demon_veins', 'dots', 'flame_cheek', 'stripes')
