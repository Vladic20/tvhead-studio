"""Painted backdrops and energy FX for the reference-matched remake: teal corridor, night city from above, black-hole
swirl, grey ban-box room, beach, crimson domain of dead screens, burning street, dark alley with eyes, rain floor,
warm floor with long shadows; orbs, black-flash shards, lightning aura.  All code-drawn, original."""
import math
import numpy as np, cv2
import ak
from .core import Cel, ramp, grid, fbm, glow, over, rgb, mixc, ellipse, rect, spl, screen, blur
from . import fx
from . import breath as B

_cache = {}


def _c(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]


def vgrad(stops, seed=0, mottle=.03):
    h, w = ak.H, ak.W; x, y = grid(h, w)
    return ramp(np.clip(y / h + fbm(h, w, (300, 120, 40), seed=seed) * mottle, 0, 1), stops)


def corridor(f, col='#2ad0c0', base='#06100f', vp=(540, 860), drift=0., wet=True):
    """one-point tiled corridor with ceiling light strips and a wet floor"""
    def mk():
        im = np.ones((ak.H, ak.W, 3), np.float32) * rgb(base)
        c = Cel(); vx, vy = vp; W2, H2 = 1500, 1500
        for (a, b), sh in (((-1, -1), .55), ((1, -1), .45), ((1, 1), .35), ((-1, 1), .6)):
            pass
        walls = [([(-W2, -H2), (W2, -H2), (vx + 90, vy - 120), (vx - 90, vy - 120)], .22),
                 ([(-W2, ak.H + H2), (W2, ak.H + H2), (vx + 90, vy + 120), (vx - 90, vy + 120)], .16),
                 ([(-W2, -H2), (vx - 90, vy - 120), (vx - 90, vy + 120), (-W2, ak.H + H2)], .3),
                 ([(W2 + ak.W, -H2), (vx + 90, vy - 120), (vx + 90, vy + 120), (W2 + ak.W, ak.H + H2)], .26)]
        for P, k in walls: c.fill(np.array(P, float), mixc(base, col, k))
        for i in range(1, 22):                                  # tile seams converging to the vanishing point
            t = (i / 22.) ** 1.8
            for P in walls:
                q = np.array(P[0], float); a, b = np.array(P[0][0], float), np.array(P[0][1], float)
            x0 = vx + (np.array([-W2, ak.W + W2]) - vx) * t; y0 = vy + (np.array([-H2, ak.H + H2]) - vy) * t
            c.stroke(np.array([(x0[0], y0[0]), (x0[1], y0[0]), (x0[1], y0[1]), (x0[0], y0[1]), (x0[0], y0[0])]), 2 + 4 * t, mixc(base, col, .08), .9)
        for k in range(-8, 9):
            for yy in (-H2, ak.H + H2):
                c.stroke(np.array([(vx + k * 10, vy + (np.sign(yy - vy)) * 120), (vx + k * 260, yy)]), 3, mixc(base, col, .1), .8)
            for xx in (-W2, ak.W + W2):
                c.stroke(np.array([(vx + np.sign(xx - vx) * 90, vy + k * 14), (xx, vy + k * 340)]), 3, mixc(base, col, .1), .8)
        for i in range(2, 14):                                  # ceiling light strips
            t = (i / 14.) ** 1.8; y = vy + (-H2 - vy) * t * .62; hw = 40 + 300 * t
            c.fill(np.array([(vx - hw, y), (vx + hw, y), (vx + hw * 1.05, y - 18 * t - 4), (vx - hw * 1.05, y - 18 * t - 4)]), mixc(col, '#ffffff', .6), .9)
        im = over(im, c.layer())
        im = glow(im, vx, vy, 700, col, .25); im = glow(im, vx, vy, 160, '#ffffff', .25)
        if wet:
            fl = im[: int(vy)][::-1]; n = min(len(fl), ak.H - int(vy) - 120); refl = cv2.GaussianBlur(fl[:n], (0, 0), 3, 14)
            im[int(vy) + 120:int(vy) + 120 + n] = im[int(vy) + 120:int(vy) + 120 + n] * .7 + refl * .3
        return im
    im = _c(('cor', col, base, vp, wet), mk).copy()
    c = Cel(); fx.motes(c, f, 50, 3, mixc(col, '#ffffff', .5), size=(1.5, 4), a=(.2, .6)); return over(im, c.layer())


def alley_eyes(f, n=7, col='#9adfff'):
    im = vgrad([(0, '#03060a'), (.6, '#08121a'), (1, '#020305')], 2, .08)
    im = _c('alley', lambda: corridor(0, '#1a4a5a', '#020406', (620, 820), wet=False) * .55 + 0).copy() * 0 + im if False else im
    r = np.random.default_rng(4)
    for k in range(n):
        x, y, s = r.uniform(80, 1000), r.uniform(300, 1300), r.uniform(.5, 1.2)
        bl = 1. if (int(f / 3) + k * 7) % 23 else .1
        c = Cel()
        for sd in (-1, 1): c.fill(ellipse(x + sd * 26 * s, y, 14 * s, 6 * s * bl, 20), col)
        im = over(glow(im, x, y, 90 * s, col, .25), c.layer())
    return im


def city_night(f, horizon=760, tilt=0., seed=7, warm='#ffb46a', cool='#4ab0ff'):
    def mk():
        im = vgrad([(0, '#0a0a24'), (horizon / ak.H, '#3a2050'), (horizon / ak.H + .02, '#140c22'), (1, '#05040a')], seed)
        c = Cel(); r = np.random.default_rng(seed)
        for k in range(900):                                     # city blocks below the horizon, in perspective rows
            d = r.uniform(0, 1) ** 1.6; y = horizon + 20 + d * 1200; s = .15 + d * 1.6
            x = r.uniform(-200, ak.W + 200); bw, bh = r.uniform(30, 90) * s, r.uniform(40, 220) * s
            c.fill(rect(x, y - bh, x + bw, y), mixc('#0c0a18', '#1e1a34', r.random()), .95)
            for j in range(int(3 * s) + 1):
                wx, wy = x + r.uniform(.1, .9) * bw, y - r.uniform(.1, .9) * bh
                c.fill(rect(wx, wy, wx + 3 * s + 1, wy + 3 * s + 1), warm if r.random() < .6 else cool, .9)
        tx = ak.W * .62; c.fill(np.array([(tx - 14, horizon + 40), (tx + 14, horizon + 40), (tx + 3, horizon - 320), (tx - 3, horizon - 320)]), '#2a1430')
        im = over(im, c.layer()); im = glow(im, tx, horizon - 320, 60, '#ff3a3a', .8)
        im = glow(im, 540, horizon + 80, 900, '#ff7a3a', .18, ry=260)
        return im
    im = _c(('city', horizon, seed), mk).copy()
    return im


def blackhole(f, cx=560, cy=820, R=150, col='#7aa8ff'):
    im = vgrad([(0, '#03040e'), (.5, '#0a1236'), (1, '#03040e')], 9, .06)
    c = Cel(); r = np.random.default_rng(11); t = f / 24.
    for k in range(420):                                         # accretion streaks on tilted ellipses, spinning in
        rr = R * (1.15 + r.uniform(0, 1) ** 1.5 * 6); a0 = r.uniform(0, 2 * math.pi) + t * (2.2 * R / rr)
        L = r.uniform(.15, .6); a = np.linspace(a0, a0 + L, 12)
        P = np.c_[cx + np.cos(a) * rr, cy + np.sin(a) * rr * .34]; P = (P - (cx, cy)) @ np.array([[math.cos(-.32), -math.sin(-.32)], [math.sin(-.32), math.cos(-.32)]]) + (cx, cy)
        c.line(P, 1.2 + 2.6 * (R * 2 / rr), mixc(col, '#ffffff', r.random() * .6), taper=(.8, .8), a=.35 + .5 * r.random())
    fx.speed_lines(c, 0., 0, 0) if False else None
    im = over(im, c.layer())
    c = Cel(); fx.focus_lines(c, cx, cy, R * 2.2, n=200, w=3, col=mixc(col, '#ffffff', .5), seed=int(f) // 2, a=.35); im = over(im, c.layer())
    im = glow(im, cx, cy, R * 2.4, col, .5); im = glow(im, cx, cy, R * 1.25, '#ffffff', .6, power=6)
    c = Cel(); c.fill(ellipse(cx, cy, R, R, 64), '#000000'); c.ring(cx, cy, R * 1.02, 6, '#e8f0ff', .9)
    return over(im, c.layer())


def box_room(f, col='#8a8a90'):
    def mk():
        im = corridor(0, '#b0b0b8', '#1a1a1e', (540, 900), wet=False)
        g = fbm(ak.H, ak.W, (90, 30, 9), seed=5)[..., None]; im = np.clip(im * (1 + .12 * g), 0, 1)
        return np.clip(im * .9 + (lambda x: x)(0) , 0, 1)
    return _c('box', mk).copy()


def beach(f):
    def mk():
        im = vgrad([(0, '#7ac0f0'), (.36, '#cfe8f6'), (.42, '#f2f6f2'), (.43, '#4aa8c8'), (.52, '#8ad8e0'), (.56, '#f6e8c8'), (1, '#e8d4a8')], 3, .01)
        c = Cel(); r = np.random.default_rng(2)
        for k in range(14):
            x, y, s = r.uniform(-100, 1100), r.uniform(120, 560), r.uniform(.6, 1.5)
            for j in range(5): c.fill(ellipse(x + j * 60 * s, y - 20 * s * math.sin(j), 80 * s, 46 * s, 30), '#ffffff', .85)
        for k in range(8): c.stroke(np.array([(r.uniform(0, 1080), 830 + 30 * k), (r.uniform(0, 1080), 830 + 30 * k)]), 3, '#ffffff', .5)
        for k in range(7):                                       # palm frond silhouette top-right
            a = .6 + k * .32; P = [(1200, -60)]; P += [(1200 - math.cos(a) * L, -60 + math.sin(a) * L * .7 + L * L / 2400) for L in (200, 400, 600)]
            c.line(spl(np.array(P), n=10), 70, '#3a8a5a', taper=(.1, .9), a=.95)
        return over(im, c.layer())
    im = _c('beach', mk).copy(); return glow(im, 860, 300, 700, '#ffffff', .35)


def red_domain(f, shrine=True):
    def mk():
        im = vgrad([(0, '#2a0204'), (.45, '#8a0a12'), (.7, '#3a0406'), (1, '#120102')], 13, .1)
        c = Cel(); r = np.random.default_rng(13)
        if shrine:
            cx, by = 540, 1180
            for k, (w, hgt) in enumerate(((900, 120), (760, 110), (600, 120), (440, 110))):     # tiered roofs of dead screens
                y = by - 240 - k * 200
                c.fill(np.array([(cx - w / 2 - 60, y + 30), (cx, y - hgt), (cx + w / 2 + 60, y + 30)]), '#120204')
                for i in range(int(w / 40)):
                    x = cx - w / 2 + i * 40; c.fill(rect(x, y + 30, x + 34, y + 110), mixc('#1a0306', '#4a0a10', r.random()), .95)
            c.fill(rect(cx - 380, by - 240, cx + 380, by + 120), '#0c0103')
            for i in range(16):                                   # teeth along the gate
                x = cx - 360 + i * 48; c.fill(np.array([(x, by - 20), (x + 24, by + 90), (x + 48, by - 20)]), '#f2e6e0')
                c.fill(np.array([(x, by + 200), (x + 24, by + 110), (x + 48, by + 200)]), '#f2e6e0')
            c.fill(rect(cx - 360, by + 200, cx + 360, by + 420), '#0c0103')
        for k in range(40):
            x = r.uniform(0, ak.W); c.fill(np.array([(x, ak.H), (x + r.uniform(-40, 40), ak.H - r.uniform(200, 700)), (x + 30, ak.H)]), '#1a0204', .9)
        return over(im, c.layer())
    im = _c(('red', shrine), mk).copy()
    c = Cel(); fx.motes(c, f, 80, 6, '#ff5a4a', size=(2, 6), drift=(4, -40), a=(.3, .9)); return glow(over(im, c.layer()), 540, 700, 800, '#ff2a2a', .15)


def burning(f, horizon=1100, seed=21):
    def mk():
        im = vgrad([(0, '#1a0604'), (.45, '#7a2a0a'), (horizon / ak.H, '#c8561a'), (horizon / ak.H + .01, '#2a0e06'), (1, '#120604')], seed, .08)
        c = Cel(); r = np.random.default_rng(seed)
        for k in range(30):
            x = r.uniform(-100, ak.W); bw, bh = r.uniform(100, 260), r.uniform(200, 800)
            c.fill(rect(x, horizon - bh, x + bw, horizon + 4), mixc('#1a0806', '#3a160c', r.random()))
            for j in range(10):
                wx, wy = x + r.uniform(.1, .8) * bw, horizon - r.uniform(.1, .9) * bh
                c.fill(rect(wx, wy, wx + 14, wy + 20), '#ffb04a' if r.random() < .4 else '#120604', .9)
        for k in range(4): c.stroke(np.array([(r.uniform(0, ak.W), horizon - 900), (r.uniform(0, ak.W), horizon + 10)]), 8, '#120604')
        return over(im, c.layer())
    im = _c(('burn', horizon, seed), mk).copy()
    c = Cel(); r = np.random.default_rng(seed + 1)
    for k in range(9):
        x = r.uniform(0, ak.W); y = horizon + r.uniform(-20, 500); s = r.uniform(.6, 1.6)
        P = np.array([(x, y), (x + 30 * math.sin(f * .3 + k), y - 260 * s), (x - 20 * math.sin(f * .25 + k), y - 560 * s)])
        B.flame(c, P, 150 * s, f, k, ink=False, a=.9, tongues=20)
    B.embers(c, 540, horizon, f, 120, 1200, seed); im = over(im, c.layer())
    return glow(im, 540, horizon, 900, '#ff8a2a', .3, ry=400)


def rain_floor(f, col='#8aa0c0'):
    im = vgrad([(0, '#141a26'), (.5, '#3a4660'), (1, '#1a2030')], 17, .08)
    c = Cel(); r = np.random.default_rng(17)
    for k in range(40):
        x, y = r.uniform(0, ak.W), r.uniform(900, ak.H); ph = ((f + k * 7) % 24) / 24.
        c.ring(x, y, 10 + 90 * ph, 2, '#c8d8ff', .5 * (1 - ph)) if False else c.fill(ellipse(x, y, 10 + 90 * ph, (10 + 90 * ph) * .3, 30), '#c8d8ff', .12 * (1 - ph))
    B.rain(c, f, 360, .05, 3, '#dfe8ff', .55); return over(im, c.layer())


def warm_floor(f, n=4, x0=300, gap=150):
    im = vgrad([(0, '#2a1a10'), (.4, '#8a5a2a'), (1, '#3a2410')], 19, .1)
    im = glow(im, 540, 300, 900, '#ffd08a', .45)
    c = Cel()
    for k in range(n):                                           # long shadows of standing figures
        x = x0 + k * gap; c.fill(np.array([(x - 30, 820), (x + 30, 820), (x + 220 - k * 40, 1900), (x - 120 - k * 40, 1900)]), '#140a06', .8)
    return over(im, c.layer())


# ------------------------------------------------------------------ FX
def orb(im, x, y, r, f, col='#3a8aff', core='#ffffff', rings=3, seed=0):
    im = glow(im, x, y, r * 4, col, .7); im = glow(im, x, y, r * 1.6, core, .9, power=3)
    c = Cel(); rr = np.random.default_rng(seed)
    for k in range(rings):
        a0 = f * .2 * (1 + k * .4) + k * 2; c.ring(x, y, r * (1.2 + .3 * k), 3, mixc(col, '#ffffff', .6), .8, a0, a0 + 4.2)
    for k in range(14):
        a = rr.uniform(0, 6.3) + f * .1; d = r * rr.uniform(1.4, 3.)
        fx.bolt(c, np.array((x + math.cos(a) * r, y + math.sin(a) * r)), np.array((x + math.cos(a) * d, y + math.sin(a) * d)), 2.4, mixc(col, '#ffffff', .5), seed=int(f) + k, branch=.2, depth=1, a=.7)
    c.fill(ellipse(x, y, r, r, 40), core, .95)
    return over(im, c.layer())


def black_flash(im, cx, cy, f, lq, seed=0, col='#ff1a2a'):
    """red-and-black lightning shards around a hit (lq = frames since contact)"""
    if lq < 0 or lq > 10: return im
    c = Cel(); r = np.random.default_rng(seed + int(lq))
    for k in range(14):
        a = r.uniform(0, 2 * math.pi); d0 = r.uniform(40, 200); d1 = d0 + r.uniform(200, 900)
        fx.bolt(c, np.array((cx + math.cos(a) * d0, cy + math.sin(a) * d0)), np.array((cx + math.cos(a) * d1, cy + math.sin(a) * d1)), r.uniform(8, 22), '#07060a' if k % 3 else col, seed=k + int(lq) * 31, jag=.5, branch=.6, depth=2)
    fx.shards(c, cx, cy, lq / 24., 50, 1800, 40, seed=seed, col='#07060a', edge=col)
    out = over(im, c.layer())
    if lq < 2: out = fx.impact(out, 'red', lo=.15, hi=.45)
    return out


def aura_bolts(im, pts, f, col='#5ab0ff', n=6, seed=0, R=260):
    c = Cel(); r = np.random.default_rng(seed + int(f) // 2)
    for x, y in pts:
        for k in range(n):
            a = r.uniform(0, 6.3); fx.bolt(c, np.array((x, y), float), np.array((x + math.cos(a) * R * r.uniform(.5, 1.2), y + math.sin(a) * R * r.uniform(.5, 1.2))), 4, mixc(col, '#ffffff', .4), seed=k + int(f), branch=.5, depth=2)
    out = over(im, c.layer())
    for x, y in pts: out = glow(out, x, y, R * 1.3, col, .3)
    return out
