"""Painted backgrounds (cached plates): night streamer room, Dota-like minimap, stream tape, ink sea, bot UI."""
import math, os
import numpy as np, cv2
import ak
from .core import Cel, spl, rgb, ramp, fbm, grid, radial, smooth, blur, rect, ellipse, f32, h1, screen
from . import fx, text as T

CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache')
INK = '#0b0810'


def plate(name, fn):
    """compute once, keep as float16 .npy"""
    os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, name + '.npy')
    if os.path.exists(p): return np.load(p).astype(f32)
    a = fn().astype(f32); np.save(p, a.astype(np.float16)); return a


def sky_grad(h, w, stops, seed=0, mottle=.03):
    x, y = grid(h, w); t = y / h + fbm(h, w, (300, 120, 40), seed=seed) * mottle
    return ramp(np.clip(t, 0, 1), stops)


# ------------------------------------------------------------------ room at night
def room(w=1400, h=2400, seed=1):
    """night room plate: wall, window with city bokeh, desk, monitor (screen left empty: x,y returned in ROOM)"""
    img = sky_grad(h, w, [(0, '#0d0b1c'), (.5, '#16132a'), (1, '#0a0812')], seed)
    # window with city
    wx0, wy0, wx1, wy1 = 80, 260, 620, 1060
    x, y = grid(h, w); win = ((x > wx0) & (x < wx1) & (y > wy0) & (y < wy1)).astype(f32)
    city = ramp(np.clip((y - wy0) / (wy1 - wy0), 0, 1), [(0, '#1b1840'), (.6, '#3a2550'), (1, '#6a2e48')])
    c = Cel(w, h); r = np.random.default_rng(seed)
    for i in range(18):
        bx = wx0 + r.uniform(-40, wx1 - wx0); bw = r.uniform(40, 120); bt = wy0 + r.uniform(250, 600)
        c.fill(rect(bx, bt, bx + bw, wy1), '#0f0c22')
        for j in range(int((wy1 - bt) / 34)):
            for k in range(int(bw / 26)):
                if r.random() < .3: c.fill(rect(bx + 6 + k * 26, bt + 10 + j * 34, bx + 18 + k * 26, bt + 24 + j * 34), r.choice(['#ffb35a', '#ff8a3c', '#9fd8ff']), .8)
    C = c.layer(); city = city * (1 - C[..., 3:4]) + C[..., :3]
    bok = np.zeros((h, w, 3), f32)
    for i in range(26):
        bok = screen(bok, radial(r.uniform(wx0, wx1), r.uniform(wy0 + 200, wy1), r.uniform(14, 40), power=1.2, h=h, w=w)[..., None] * rgb(r.choice(['#ff9a4a', '#ffd27a', '#7ac8ff'])) * .6)
    city = blur(city, 2.5) + bok
    img = img * (1 - win[..., None]) + city * win[..., None]
    c = Cel(w, h)   # window frame + blinds
    for yy in range(wy0, wy1, 70): c.fill(rect(wx0, yy, wx1, yy + 10), '#0a0816', .85)
    fx.outline(c, rect(wx0, wy0, wx1, wy1), 14, '#07060c', 2); c.fill(rect(wx0 + 262, wy0, wx0 + 276, wy1), '#07060c')
    # shelf, poster, desk
    c.fill(rect(760, 380, 1300, 1000, 12), '#1c1832'); fx.outline(c, rect(760, 380, 1300, 1000, 12), 5, INK, 3)
    c.fill(rect(-20, 1640, w + 20, 1720), '#241d34'); c.fill(rect(-20, 1720, w + 20, h), '#110e1c'); fx.outline(c, rect(-20, 1640, w + 20, 1720), 5, INK, 5)
    # monitor body (screen area is ROOM['screen'])
    sx0, sy0, sx1, sy1 = ROOM['screen']
    c.fill(rect(sx0 - 26, sy0 - 26, sx1 + 26, sy1 + 26, 18), '#0c0a12'); c.fill(rect((sx0 + sx1) / 2 - 40, sy1 + 26, (sx0 + sx1) / 2 + 40, 1650), '#0c0a12')
    c.fill(ellipse((sx0 + sx1) / 2, 1655, 200, 22), '#0c0a12')
    # LED strip under shelf
    L = c.layer(); img = img * (1 - L[..., 3:4]) + L[..., :3]
    img = img + (np.exp(-((y - 1004) / 14) ** 2) * smooth(760, 820, x) * (1 - smooth(1240, 1300, x)))[..., None] * rgb('#ff2a5a') * .9
    img = img + blur(np.exp(-((y - 1004) / 60) ** 2) * smooth(760, 820, x) * (1 - smooth(1240, 1300, x)), 30)[..., None] * rgb('#ff2a5a') * .35
    # poster on shelf wall: our own emblem
    P = T.text('VII', 1030, 690, 230, '#ff7a1a', 'title', stroke=6, scol=INK, w=w, h=h); img = img * (1 - P[..., 3:4]) + P[..., :3] * .8
    img = img * (1 + fbm(h, w, (90, 30, 9), seed=seed + 4)[..., None] * .05)
    return img


ROOM = dict(screen=(340, 1060, 1100, 1490))


# ------------------------------------------------------------------ minimap
def minimap(n=1200, seed=3):
    """square stylised MOBA map: two bases, a diagonal river, three lanes, forest tone"""
    x, y = grid(n, n); r = np.random.default_rng(seed)
    g = fbm(n, n, (120, 50, 18), seed=seed)
    img = ramp(np.clip(.5 + g * .35, 0, 1), [(0, '#14301c'), (.5, '#1f4a26'), (1, '#36602e')])
    d = (x - y) / math.sqrt(2)  # river along the anti-diagonal
    riv = np.exp(-(((x + y) - n) / (60 + 20 * g)) ** 2)
    img = img * (1 - riv[..., None]) + ramp(np.clip(.4 + g * .4, 0, 1), [(0, '#1a3c6a'), (1, '#3a72b0')]) * riv[..., None]
    lanes = np.zeros((n, n), f32); m = 90
    lanes = np.maximum(lanes, np.exp(-((x - m) / 18) ** 2) * (y < n - m)); lanes = np.maximum(lanes, np.exp(-((y - m) / 18) ** 2) * (x > m))
    lanes = np.maximum(lanes, np.exp(-((x - (n - m)) / 18) ** 2)); lanes = np.maximum(lanes, np.exp(-((y - (n - m)) / 18) ** 2))
    lanes = np.maximum(lanes, np.exp(-((x - y) / (18 * 1.41)) ** 2))
    img = img * (1 - lanes[..., None] * .8) + rgb('#a08a5a') * lanes[..., None] * .8
    c = Cel(n, n)
    for i in range(240):   # trees as inked blobs
        px, py = r.uniform(0, n, 2)
        if abs(px - py) < 80 or abs(px + py - n) < 110 or min(px, py, n - px, n - py) < 130: continue
        c.circle(px, py, r.uniform(10, 26), '#0f2614', .9); c.circle(px - 4, py - 5, r.uniform(5, 12), '#3e6e34', .8)
    for bx, by, col in ((150, n - 150, '#3fd36b'), (n - 150, 150, '#e8343a')):
        c.fill(rect(bx - 80, by - 80, bx + 80, by + 80, 20), col, .55); fx.outline(c, rect(bx - 80, by - 80, bx + 80, by + 80, 20), 6, INK, 1)
    L = c.layer(); img = img * (1 - L[..., 3:4]) + L[..., :3]
    img = img * (1 - .35 * fx.screentone(np.ones((n, n), f32), 9, .6, .12)[..., None])
    return img


# ------------------------------------------------------------------ stream tape (film strip of hours)
def tape_strip(cel, y, h, off, n=9, cell=360, hours=True, hl=None, col='#16122a', frame='#2a2442'):
    """horizontal film strip; off scrolls it; hl = index of the highlighted (gold) cell"""
    cel.fill(rect(-40, y, ak.W + 40, y + h), col)
    for k in range(-1, n + 1):
        x = k * cell - off % cell
        for j in range(8): cel.fill(rect(x + j * 45 + 8, y + 10, x + j * 45 + 30, y + 26, 4), '#05040a')
        for j in range(8): cel.fill(rect(x + j * 45 + 8, y + h - 26, x + j * 45 + 30, y + h - 10, 4), '#05040a')
        idx = int((off // cell) + k); gold = hl is not None and idx == hl
        cel.fill(rect(x + 14, y + 40, x + cell - 14, y + h - 40, 10), '#ffc23a' if gold else frame)
        fx.outline(cel, rect(x + 14, y + 40, x + cell - 14, y + h - 40, 10), 4, INK, idx)
    return cel


# ------------------------------------------------------------------ ink sea (the recording swallowing moments)
def sea(f, h=None, w=None, top=900, seed=5):
    h = h or ak.H; w = w or ak.W; x, y = grid(h, w)
    wave = top + 26 * np.sin(x / 120 + f * .12) + 14 * np.sin(x / 47 - f * .2)
    m = smooth(-2, 2, y - wave)
    deep = ramp(np.clip((y - top) / (h - top), 0, 1), [(0, '#1a2a5a'), (.4, '#0d1534'), (1, '#04060f')])
    caus = (np.sin(x / 33 + np.sin(y / 51 + f * .08) * 2 + f * .05) * np.sin(y / 41 - f * .06)) ** 8 * smooth(top, top + 600, y) * (1 - smooth(top + 600, h, y))
    deep = deep + caus[..., None] * rgb('#3a6cd0') * .35
    lip = np.exp(-((y - wave) / 4) ** 2)[..., None] * rgb('#9cc4ff') * .8
    return deep, m, lip
