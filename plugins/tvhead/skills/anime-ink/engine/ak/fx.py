"""Light passes on cels, manga marks, camera shock, impact frames, energy and debris."""
import math
import numpy as np, cv2
import ak
from .core import (rgb, f32, grid, lum, smooth, ramp, blur, radial, screen, shifted, Cel, spl, resample, ribbon, h1, noise,
                   ellipse, xf)


# ------------------------------------------------------------------ light on cels (premult RGBA)
def outline(cel, P, w=3., col='#120e14', seed=0, closed=True, press=.35, tremor=.25, corner=.85):
    """pen contour: split at sharp corners so each stroke tapers into its corner"""
    P = resample(np.asarray(P, float), 2.)
    if closed: P = np.vstack([P, P[:1]])
    T = np.diff(P, axis=0); ang = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); k = 4
    turn = np.abs(ang[k:] - ang[:-k]) if len(ang) > k else np.zeros(0)
    cut = [0]; j = 0
    while j < len(turn):
        if turn[j] > corner:
            e = j
            while e + 1 < len(turn) and turn[e + 1] > corner: e += 1
            q = int(j + np.argmax(turn[j:e + 1])) + k // 2 + 1
            if 3 < q < len(P) - 3: cut.append(q)
            j = e + k
        j += 1
    cut.append(len(P) - 1)
    for i, (a, b) in enumerate(zip(cut[:-1], cut[1:])):
        s = P[a:b + 1]
        if len(s) >= 4: cel.line(s, w, col, taper=(.14, .14), press=press, seed=seed * 31 + i, tremor=tremor, tmin=.3)
    return cel


def shape(cel, P, fill, w=3., ink='#120e14', seed=0, **k):
    cel.fill(P, fill)
    if w > 0: outline(cel, P, w, ink, seed, **k)
    return cel


def rim(L, dx, dy, col, amt=1., soft=.7, where=None):
    """hard rim light: band of the layer not covered by itself shifted by (dx,dy); light comes from (-dx,-dy)"""
    a = L[..., 3]; m = np.clip(a - shifted(a, dx, dy), 0, 1)
    if soft > 0: m = cv2.GaussianBlur(m, (0, 0), soft) * (a > .02)
    if where is not None: m = m * where
    out = L.copy(); out[..., :3] = out[..., :3] * (1 - m[..., None] * amt) + rgb(col) * (m * a)[..., None] * amt
    return out


def para(L, p0, p1, stops, mode='mul', amt=1.):
    """gradient pass over a cel (the TV-anime 'para'): multiply / screen / tint along p0->p1"""
    x, y = grid(L.shape[0], L.shape[1]); d = np.array(p1, float) - p0
    t = ((x - p0[0]) * d[0] + (y - p0[1]) * d[1]) / (d @ d + 1e-9)
    g = ramp(np.clip(t, 0, 1), stops); a = L[..., 3:4]; c = L[..., :3]
    n = c * g if mode == 'mul' else (a - (a - c) * (1 - g)) if mode == 'screen' else g * a
    out = L.copy(); out[..., :3] = c + (n - c) * amt; return out


def tint(L, col, amt, mode='mul'):
    out = L.copy(); c = rgb(col)
    if mode == 'mul': out[..., :3] *= 1 + (c - 1) * amt
    else: out[..., :3] = out[..., :3] * (1 - amt) + c * L[..., 3:4] * amt
    return out


def aura(base, L, r, col, amt=1., hard=0):
    """glow behind a cel (composite before the cel)"""
    a = L[..., 3]; g = blur(a, r)
    if hard: g = np.maximum(g, cv2.dilate(a, np.ones((3, 3), np.uint8), iterations=int(hard)) * .9)
    return screen(base, np.clip(g * 1.6, 0, 1)[..., None] * rgb(col) * amt)


def cast(base, L, dx, dy, col='#0c0a14', amt=.5, soft=4):
    a = blur(shifted(L[..., 3], dx, dy), soft) if soft else shifted(L[..., 3], dx, dy)
    return base * (1 - a[..., None] * amt) + rgb(col) * a[..., None] * amt


def mono(img, amt, col='#ffffff', gain=1.):
    """desaturate toward a tinted monochrome"""
    l = lum(img)[..., None] * gain * rgb(col); return img * (1 - amt) + l * amt


# ------------------------------------------------------------------ manga marks
def screentone(mask, pitch=7., ang=.785, dark=.35):
    h, w = mask.shape[:2]; x, y = grid(h, w); c, s = math.cos(ang), math.sin(ang)
    u = (x * c + y * s) / pitch; v = (-x * s + y * c) / pitch
    d = np.sqrt((u - np.round(u)) ** 2 + (v - np.round(v)) ** 2)
    rad = np.sqrt(np.clip(dark, 0, 1) / math.pi)
    return np.clip((rad - d) * pitch + .5, 0, 1) * mask


def hatch(cel, region, ang, gap=8., w=1.6, col='#120e14', seed=0, a=1., length=None):
    P = np.asarray(region, float); r = np.random.default_rng(int(seed))
    d = np.array([math.cos(ang), math.sin(ang)]); nrm = np.array([-d[1], d[0]]); u = P @ d; v = P @ nrm
    cel.clip(P)
    for vv in np.arange(v.min(), v.max(), gap):
        vv += r.normal(0, gap * .25); u0, u1 = u.min() - 4, u.max() + 4
        spans = [(u0, u1)] if length is None else [(q, q + length * r.uniform(.5, 1.2)) for q in np.arange(u0, u1, length * 1.2)]
        for q0, q1 in spans:
            bow = (q1 - q0) * .04 * r.normal()
            cel.line(spl([q0 * d + vv * nrm, (q0 + q1) / 2 * d + (vv + bow) * nrm, q1 * d + vv * nrm], n=8), w * r.uniform(.7, 1.3), col,
                     taper=(.12, .5), seed=int(r.integers(1 << 30)), a=a)
    cel.unclip(); return cel


def focus_lines(cel, cx, cy, r0, r1=2600, n=160, w=8., col='#07060a', seed=0, ry=1., a=1.):
    """concentration lines: wedges from far r1 in to a ragged inner ellipse r0"""
    r = np.random.default_rng(int(seed))
    for t in np.sort(r.uniform(0, 2 * math.pi, n)):
        q = r0 * r.uniform(.85, 1.6); ww = w * r.random() ** 2 * 2 + .8; c, s = math.cos(t), math.sin(t)
        tip = np.array([cx + c * q, cy + s * q * ry]); far = np.array([cx + c * r1, cy + s * r1 * ry]); nr = np.array([-s, c]) * ww
        cel.fill(np.array([tip, far + nr, far - nr]), col, a)
    return cel


def speed_lines(cel, ang, n=90, w=6., L=(300, 1600), col='#07060a', seed=0, box=None, a=1.):
    r = np.random.default_rng(int(seed)); d = np.array([math.cos(ang), math.sin(ang)]); nr = np.array([-d[1], d[0]])
    x0, y0, x1, y1 = box or (0, 0, ak.W, ak.H)
    for _ in range(n):
        p = np.array([r.uniform(x0, x1), r.uniform(y0, y1)]); ln = r.uniform(*L); ww = w * r.random() ** 2 + .5
        cel.fill(np.array([p - d * ln / 2, p + nr * ww, p + d * ln / 2, p - nr * ww]), col, a)
    return cel


def radial_streaks(cx, cy, n, r0, r1, seed, col, w=.006, amt=.4):
    """thin light streaks out of a point -> premult RGBA"""
    x, y = grid(); ang = np.arctan2(y - cy, x - cx); d = np.hypot(x - cx, y - cy)
    r = np.random.default_rng(int(seed)); m = np.zeros_like(x)
    for t in r.uniform(-math.pi, math.pi, n):
        dd = np.abs(np.angle(np.exp(1j * (ang - t)))); m = np.maximum(m, np.exp(-(dd / (w * r.uniform(.4, 1.6))) ** 2) * r.uniform(.3, 1))
    m = m * smooth(r0, r0 * 1.6, d) * (1 - smooth(r1 * .5, r1, d)) * amt
    c = rgb(col); return np.dstack([m[..., None] * c, m]).astype(f32)


# ------------------------------------------------------------------ camera shock
def shake(f, amp, seed=0, decay=None, t0=0):
    """hand-held / impact shake: new offset each frame; decay (frames) after t0"""
    r = np.random.default_rng(int(seed) * 977 + int(f))
    k = 1. if decay is None else (math.exp(-max(0, f - t0) / decay) if f >= t0 else 0.)
    return r.normal(0, 1, 2) * amp * k


def smear(img, dx, dy, n=11):
    out = np.zeros_like(img); h, w = img.shape[:2]
    for t in np.linspace(-.5, .5, n):
        out += cv2.warpAffine(img, np.float32([[1, 0, dx * t], [0, 1, dy * t]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    return out / n


def zoomblur(img, cx, cy, amt=.08, n=11):
    out = np.zeros_like(img); h, w = img.shape[:2]
    for t in np.linspace(0, 1, n):
        s = 1 + amt * t
        out += cv2.warpAffine(img, np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    return out / n


def impact(img, mode='bw', lo=.22, hi=.55, ink='#07060a', paper='#f4efe6', accent='#e0262a'):
    """impact frame from a finished picture: bw | inv | red (3-tone)"""
    L = cv2.GaussianBlur(lum(np.clip(img, 0, 1)), (0, 0), 1.2); mid = (lo + hi) / 2
    t = smooth(mid - .03, mid + .03, L)[..., None]; a, b = rgb(ink), rgb(paper)
    if mode == 'inv': a, b = b, a
    o = a * (1 - t) + b * t
    if mode == 'red':
        m = (smooth(lo - .03, lo + .03, L) * (1 - smooth(hi - .03, hi + .03, L)))[..., None]; o = o * (1 - m) + rgb(accent) * m
    return o


def chroma_split(img, amt=6., cx=None, cy=None):
    """radial RGB split (lens shock)"""
    h, w = img.shape[:2]; cx = w / 2 if cx is None else cx; cy = h / 2 if cy is None else cy; out = img.copy()
    for c, s in ((0, 1 + amt / 1000.), (2, 1 - amt / 1000.)):
        out[..., c] = cv2.warpAffine(img[..., c], np.float32([[s, 0, (1 - s) * cx], [0, s, (1 - s) * cy]]), (w, h), borderMode=cv2.BORDER_REFLECT_101)
    return out


def shock_ring(img, cx, cy, rad, width, amp):
    """refractive distortion ring passing through the frame"""
    x, y = grid(*img.shape[:2]); dx, dy = x - cx, y - cy; d = np.hypot(dx, dy) + 1e-6
    k = np.exp(-((d - rad) / width) ** 2) * amp
    return cv2.remap(img, (x - dx / d * k).astype(f32), (y - dy / d * k).astype(f32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


# ------------------------------------------------------------------ bolts, cracks, shards, slashes
def bolt_line(p0, p1, seed, jag=.3, n=None):
    r = np.random.default_rng(int(seed)); p0, p1 = np.asarray(p0, float), np.asarray(p1, float); d = p1 - p0; L = np.hypot(*d)
    n = n or max(5, int(L / 40)); t = np.linspace(0, 1, n); nr = np.array([-d[1], d[0]]) / (L + 1e-9)
    off = r.normal(0, 1, n) * L * jag / n ** .5; off[0] = off[-1] = 0
    return p0 + d * t[:, None] + nr * off[:, None]


def bolt(cel, p0, p1, w, col, seed=0, jag=.3, branch=.5, depth=2, a=1.):
    """lightning tree: kite-shaped segments that taper toward the end"""
    P = bolt_line(p0, p1, seed, jag); n = len(P); r = np.random.default_rng(int(seed) + 1)
    for i in range(n - 1):
        ww = w * (1 - i / n) ** .8 + .6; d = P[i + 1] - P[i]; L = np.hypot(*d) + 1e-9; nr = np.array([-d[1], d[0]]) / L
        cel.fill(np.array([P[i] - d * .15, P[i] + nr * ww, P[i + 1] + d * .1, P[i] - nr * ww]), col, a)
        if depth > 0 and r.random() < branch * .35:
            ang = math.atan2(d[1], d[0]) + r.choice([-1, 1]) * r.uniform(.4, 1.); ln = np.hypot(*(p1 - p0)) * r.uniform(.15, .35) * (1 - i / n)
            bolt(cel, P[i], P[i] + ln * np.array([math.cos(ang), math.sin(ang)]), ww * .55, col, int(r.integers(1 << 30)), jag, branch, depth - 1, a)
    return cel


def crack(cel, x, y, ang, L, w=6., depth=3, seed=0, col='#07060a', a=1.):
    r = np.random.default_rng(int(seed))
    P = [np.array([x, y], float)]
    for i in range(max(3, int(L / 34))):
        ang += r.normal(0, .35); P.append(P[-1] + (L / max(3, int(L / 34))) * np.array([math.cos(ang), math.sin(ang)]))
    P = np.array(P); cel.line(P, w, col, taper=(.02, .9), press=.5, seed=seed, tremor=.6, a=a)
    if depth > 0:
        for k in range(r.integers(1, 3)):
            i = int(r.integers(1, len(P) - 1)); crack(cel, *P[i], ang + r.choice([-1, 1]) * r.uniform(.5, 1.1), L * r.uniform(.3, .55), w * .6, depth - 1, seed * 7 + k + 1, col, a)
    return cel


def crack_web(cel, cx, cy, R, n=9, t=1., seed=0, col='#07060a', ring=True, w=7.):
    """radial crack web opening with t in 0..1"""
    r = np.random.default_rng(int(seed))
    for i in range(n):
        ang = i / n * 2 * math.pi + r.normal(0, .25); crack(cel, cx, cy, ang, R * t * r.uniform(.6, 1.1), w, 2, seed * 100 + i, col)
    if ring and t > .4:
        for k in (1, 2):
            rr = R * k * .33 * t; pts = ellipse(cx, cy, rr, rr * .9, 36)
            pts += np.random.default_rng(int(seed) + k).normal(0, rr * .05, pts.shape)
            for j in range(0, 36, 4): cel.line(pts[j:j + 3], w * .5, col, taper=(.3, .3), seed=seed + j)
    return cel


def shards(cel, cx, cy, t, n=40, speed=1400., size=30., seed=0, col='#07060a', edge=None, grav=900., dirn=None, spread=math.pi):
    """flat polygon debris flying out from (cx,cy); t seconds"""
    r = np.random.default_rng(int(seed))
    for i in range(n):
        ang = (r.uniform(-math.pi, math.pi) if dirn is None else dirn + r.normal(0, spread / 3)); v = speed * r.uniform(.3, 1.)
        d = 1 - math.exp(-2.2 * t); x = cx + math.cos(ang) * v * d / 2.2; y = cy + math.sin(ang) * v * d / 2.2 + grav * t * t * .5
        s = size * r.uniform(.3, 1.2) * max(0, 1 - t * .5); k = r.integers(3, 6); rot = r.uniform(0, 6) + t * r.normal(0, 8)
        P = np.array([[math.cos(rot + j / k * 6.283) * s * r.uniform(.5, 1.2), math.sin(rot + j / k * 6.283) * s * r.uniform(.3, 1)] for j in range(k)]) + (x, y)
        cel.fill(P, col)
        if edge is not None: cel.line(np.vstack([P[:2]]), 2, edge, taper=(0, 0))
    return cel


def slash(cel, p0, p1, w, t, col='#ffffff', edge='#07060a', bow=.12):
    """sword-slash crescent drawn on with t in 0..1 then thinning"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); d = p1 - p0; nr = np.array([-d[1], d[0]])
    u = np.linspace(0, 1, 60); c = p0 + d * u[:, None] + nr * (np.sin(u * math.pi) * bow)[:, None]
    head = min(1., t * 1.8); tail = max(0., t * 1.8 - .8); k0, k1 = int(tail * 59), max(int(head * 59), int(tail * 59) + 3)
    P = c[k0:k1 + 1]
    if len(P) < 3: return cel
    thin = max(.05, 1 - max(0, t - .55) * 2.2)
    R = ribbon(P, w * thin, (.6, .4), .1, 3, 0, .02)
    if edge: cel.fill(ribbon(P, w * thin + 10, (.6, .4), .1, 3, 0, .02), edge)
    cel.fill(R, col); return cel


# ------------------------------------------------------------------ atmosphere
def motes(cel, f, n, seed, col, box=None, size=(1.5, 5), drift=(8, -20), a=(.2, .8)):
    r = np.random.default_rng(int(seed)); x0, y0, x1, y1 = box or (0, 0, ak.W, ak.H)
    for i in range(n):
        x = x0 + (r.uniform(0, 1) * (x1 - x0) + drift[0] * f / 24 * r.uniform(.5, 1.5) + 30 * noise(f / 40 + i, i)) % (x1 - x0)
        y = y0 + (r.uniform(0, 1) * (y1 - y0) + drift[1] * f / 24 * r.uniform(.5, 1.5)) % (y1 - y0)
        cel.circle(x, y, r.uniform(*size), col, r.uniform(*a) * (.6 + .4 * math.sin(f * .2 + i)))
    return cel


def smoke(cel, f, cx, cy, R, seed, pal, n=9, rise=60.):
    """flat cel smoke puffs: lit / mid / dark tiers with ink edges"""
    r = np.random.default_rng(int(seed))
    for i in range(n):
        a = r.uniform(0, 6.283); d = R * r.uniform(.2, 1.) * (1 + f / 40); x = cx + math.cos(a) * d; y = cy + math.sin(a) * d * .5 - rise * f / 24
        rr = R * r.uniform(.25, .5) * (1 + f / 30)
        for k, (col, dx, dy) in enumerate(((pal[2], 0, 0), (pal[1], -.12, -.12), (pal[0], -.25, -.25))):
            P = ellipse(x + dx * rr, y + dy * rr, rr * (1 - .2 * k), rr * (.85 - .2 * k), 20) + r.normal(0, rr * .06, (20, 2))
            cel.fill(spl(P, True, n=4), col)
    return cel
