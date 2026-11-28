"""Sword-art FX drawn in screen space: layered flame ribbons with scalloped tongues and curls, ember sparks,
ring/spiral forms, rain streaks and splashes.  Original implementation of the classic TV-anime breath-technique look."""
import math
import numpy as np
from .core import Cel, spl, resample, ellipse, noise
from . import fx

FIRE = ('#b0140a', '#ff5a14', '#ffb232', '#fff4d6')
AZURE = ('#0a3a9a', '#1e8cff', '#8ad8ff', '#f2fdff')
VIOLET = ('#3a0a6a', '#8a2aff', '#d49aff', '#fbf0ff')
INK = '#0a0610'


def _norm(P):
    d = np.gradient(P, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    return np.stack([-d[:, 1], d[:, 0]], 1), d


def flame(c, P, w, t=0., seed=0, cols=FIRE, ink=True, a=1., grow=1., tongues=14, lw=4.):
    """ribbon along screen path P (N,2).  grow 0..1 reveals from the start; t animates the tongues."""
    P = np.asarray(P, float)
    if len(P) < 3: return
    P = resample(spl(P, n=8), 6.)
    if len(P) < 3: return
    n = max(3, int(len(P) * min(1., max(grow, 0.))))
    P = P[:n]; N, _ = _norm(P); s = np.linspace(0, 1, n)
    prof = np.sin(np.pi * np.clip(s * .92 + .08, 0, 1)) ** .55 * (.35 + .65 * s ** .4)
    for li, (col, k, amp) in enumerate(zip(cols, (1., .74, .5, .26), (1., .8, .55, .3))):
        ph = s * tongues * math.pi - t * .55 + seed * 1.7 + li * .6
        tong = np.maximum(0, np.sin(ph)) ** 2.2 * .55 * amp
        jit = np.array([noise(i * .35 + t * .2, seed + li) for i in range(n)]) * .12
        up = P + N * (w * k * prof * (1 + tong + jit))[:, None]
        dn = P - N * (w * k * prof * (.55 + .3 * tong[::-1]))[:, None]
        c.fill(np.vstack([up, dn[::-1]]), col, a * (.92 if li == 0 else 1.))
        if li == 0 and ink:
            c.line(up, lw, INK, (.1, .4), .4, seed, .4, a * .9)
            c.line(dn, lw * .7, INK, (.1, .4), .4, seed + 3, .4, a * .7)
    # curling tongues peeling off the outer edge
    rng = np.random.default_rng(int(seed))
    for k in range(max(2, n // 18)):
        i = int(rng.uniform(.15, .95) * (n - 1)); r = w * prof[i] * rng.uniform(.35, .7)
        o = P[i] + N[i] * w * prof[i] * 1.05
        th = np.linspace(0, rng.uniform(3.5, 5.2), 18) + t * .3 + k
        rr = r * np.linspace(1, .15, 18)
        Q = o + np.stack([np.cos(th) * rr, np.sin(th) * rr], 1) @ np.array([[N[i][0], N[i][1]], [-N[i][1], N[i][0]]])
        c.line(Q, w * .22, cols[1], (.05, .9), .2, seed + k, .2, a * .9)
        c.line(Q, w * .09, cols[3], (.05, .9), .2, seed + k, .2, a)


def ring(c, cx, cy, R, t=0., seed=0, cols=FIRE, w=60., arc=(0., 2 * math.pi), ry=.42, rot=0., grow=1.):
    th = np.linspace(arc[0], arc[1], 120)
    P = np.stack([np.cos(th) * R, np.sin(th) * R * ry], 1)
    cr, sr = math.cos(rot), math.sin(rot)
    P = P @ np.array([[cr, sr], [-sr, cr]]) + (cx, cy)
    flame(c, P, w, t, seed, cols, grow=grow, tongues=22)


def embers(c, cx, cy, t, n=60, spread=500., seed=0, cols=FIRE, rise=260., a=1.):
    rng = np.random.default_rng(int(seed))
    for k in range(n):
        ph = (t * rng.uniform(.6, 1.4) / 40. + rng.uniform()) % 1.
        x = cx + rng.normal(0, spread * .5) + math.sin(ph * 6 + k) * 30
        y = cy + rng.normal(0, spread * .25) - ph * rise * rng.uniform(.5, 1.5)
        r = rng.uniform(2, 7) * (1 - ph)
        if r < .6: continue
        c.circle(x, y, r * 2.2, cols[1], .35 * a * (1 - ph)); c.circle(x, y, r, cols[3], a * (1 - ph * .6))


def rain(c, f, n=220, ang=.16, seed=0, col='#bcd4ff', a=.5, L=(60, 160), w=None, h=None, speed=90.):
    import ak
    w = w or ak.W; h = h or ak.H
    rng = np.random.default_rng(int(seed)); dx, dy = math.sin(ang), math.cos(ang)
    for k in range(n):
        ln = rng.uniform(*L); x0 = rng.uniform(-200, w + 200); y0 = (rng.uniform(0, h + 400) + f * speed * rng.uniform(.8, 1.2)) % (h + 400) - 200
        x0 = x0 + (y0 + 200) * dx
        c.stroke(np.array([[x0, y0], [x0 + dx * ln, y0 + dy * ln]]), rng.uniform(1., 2.6), col, a * rng.uniform(.35, 1.))


def splashes(c, f, cam, n=40, seed=0, col='#cfe0ff', area=(-4, 4, 1, 16)):
    rng = np.random.default_rng(int(seed) + f // 2)
    for k in range(n):
        p = (rng.uniform(area[0], area[1]), 0., rng.uniform(area[2], area[3]))
        try: x, y = cam.px(p)
        except Exception: continue
        sc = cam.scale_at(np.array(p)) if hasattr(cam, 'scale_at') else 100.
        r = .05 * float(np.atleast_1d(sc)[0]) * rng.uniform(.6, 1.4)
        c.fill(ellipse(x, y, r, r * .3, 16), col, .35)
