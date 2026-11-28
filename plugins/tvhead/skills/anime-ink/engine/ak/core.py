"""Core: colour, noise, splines, tapered ink ribbons, supersampled cairo cels, compositing, camera, easing."""
import math
import numpy as np, cv2, cairo
import ak

f32 = np.float32


def WH():
    return ak.W, ak.H


# ------------------------------------------------------------------ colour
def rgb(c):
    if not isinstance(c, str): return np.asarray(c, f32)
    c = c.lstrip('#')
    return np.array([int(c[i:i + 2], 16) / 255. for i in (0, 2, 4)], f32)


def mixc(a, b, t):
    return rgb(a) * (1 - t) + rgb(b) * t


def lum(img):
    return img[..., 0] * .2126 + img[..., 1] * .7152 + img[..., 2] * .0722


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(t, stops):
    """t array 0..1 -> RGB via [(pos, '#hex'), ...]"""
    t = np.asarray(t, f32)
    ps = np.array([p for p, _ in stops], f32); cs = np.stack([rgb(c) for _, c in stops])
    out = np.empty(t.shape + (3,), f32)
    for k in range(3): out[..., k] = np.interp(t, ps, cs[:, k])
    return out


_grids = {}


def grid(h=None, w=None):
    h = h or ak.H; w = w or ak.W
    if (h, w) not in _grids:
        y, x = np.mgrid[:h, :w].astype(f32); _grids[h, w] = (x, y)
    return _grids[h, w]


def fbm(h, w, scales=(160, 64, 24, 9), weights=None, seed=0):
    """value-noise fBm in [-1,1]-ish, made by upscaling random grids (fast, deterministic)"""
    r = np.random.default_rng(seed); out = np.zeros((h, w), f32)
    weights = weights or [1 / (i + 1) ** .9 for i in range(len(scales))]
    for s, wt in zip(scales, weights):
        gh, gw = max(2, int(h / s) + 2), max(2, int(w / s) + 2)
        g = r.standard_normal((gh, gw)).astype(f32)
        out += cv2.resize(g, (int(gw * s), int(gh * s)), interpolation=cv2.INTER_CUBIC)[:h, :w] * wt
    return out / sum(weights)


def h1(*a):
    """hash -> [0,1)"""
    x = 0
    for v in a: x = (x * 1103515245 + int(v * 1000003) + 12345) & 0x7fffffff
    x ^= x >> 13; x = (x * 2654435761) & 0xffffffff
    return (x & 0xffffff) / float(0x1000000)


def noise(t, seed=0):
    """smooth 1-D noise in [-1,1]"""
    i = math.floor(t); f = t - i; f = f * f * (3 - 2 * f)
    a = h1(i, seed) * 2 - 1; b = h1(i + 1, seed) * 2 - 1
    return a + (b - a) * f


# ------------------------------------------------------------------ easing / keys
def cl(t): return min(max(float(t), 0.), 1.)
def lerp(a, b, t): return a + (b - a) * t
def eo(t, p=3.): t = cl(t); return 1 - (1 - t) ** p
def ei(t, p=3.): return cl(t) ** p
def eio(t): t = cl(t); return t * t * (3 - 2 * t)
def seg(f, a, b): return cl((f - a) / float(b - a))


def back(t, s=1.6):
    t = cl(t) - 1; return 1 + t * t * ((s + 1) * t + s)


def spring(t, k=11., d=5.):
    """critically-ish damped settle 0->1 with one small overshoot"""
    t = max(t, 0.); return 1 - math.exp(-d * t) * math.cos(k * t)


def keys(f, ks, e=eio):
    """eased inbetween of [(frame, value), ...] (value scalar or tuple)"""
    if f <= ks[0][0]: return np.asarray(ks[0][1], float)
    for (a, va), (b, vb) in zip(ks[:-1], ks[1:]):
        if f < b:
            t = e((f - a) / float(b - a))
            return np.asarray(va, float) * (1 - t) + np.asarray(vb, float) * t
    return np.asarray(ks[-1][1], float)


def held(f, step=2):
    """animate on twos/threes: quantise the drawing clock"""
    return f // step * step


# ------------------------------------------------------------------ splines and ink
def _cr(P, n, closed):
    P = np.asarray(P, float); m = len(P)
    if m < 3 and not closed:
        t = np.linspace(0, 1, max(2, n))[:, None]; return P[0] * (1 - t) + P[-1] * t
    out = []
    for i in range(m if closed else m - 1):
        if closed: p0, p1, p2, p3 = P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]
        else:
            p1, p2 = P[i], P[i + 1]
            p0 = P[i - 1] if i > 0 else 2 * p1 - p2
            p3 = P[i + 2] if i + 2 < m else 2 * p2 - p1
        d1 = max(np.hypot(*(p1 - p0)), 1e-4) ** .5; d2 = max(np.hypot(*(p2 - p1)), 1e-4) ** .5; d3 = max(np.hypot(*(p3 - p2)), 1e-4) ** .5
        m1 = (p2 - p1) + d2 * ((p1 - p0) / d1 - (p2 - p0) / (d1 + d2))
        m2 = (p2 - p1) + d2 * ((p3 - p2) / d3 - (p3 - p1) / (d2 + d3))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append((2 * t ** 3 - 3 * t ** 2 + 1) * p1 + (t ** 3 - 2 * t ** 2 + t) * m1 + (-2 * t ** 3 + 3 * t ** 2) * p2 + (t ** 3 - t ** 2) * m2)
    out = np.concatenate(out)
    return out if closed else np.vstack([out, P[-1]])


def spl(P, closed=False, corners=(), n=10):
    """centripetal Catmull-Rom through P; corners = indices with a hard tangent break"""
    P = np.asarray(P, float)
    c = sorted(set(int(i) % len(P) for i in corners))
    if not c: return _cr(P, n, closed)
    if closed:
        out = []
        for a, b in zip(c, c[1:] + [c[0] + len(P)]):
            out.append(_cr(P[[k % len(P) for k in range(a, b + 1)]], n, False)[:-1])
        return np.concatenate(out)
    cs = [0] + [k for k in c if 0 < k < len(P) - 1] + [len(P) - 1]
    return np.vstack([_cr(P[a:b + 1], n, False)[:-1] for a, b in zip(cs[:-1], cs[1:])] + [P[-1:]])


def resample(P, step=2.):
    P = np.asarray(P, float)
    d = np.hypot(*np.diff(P, axis=0).T); P = P[np.r_[True, d > 1e-6]]
    if len(P) < 2: return P
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    t = np.linspace(0, s[-1], max(3, int(s[-1] / step) + 1))
    return np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]


def noise1(n, scale, r):
    m = max(4, int(n / max(scale, 1)) + 4); g = r.standard_normal(m)
    x = np.linspace(0, m - 3.001, n) + 1; i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f)
    return g[i] * (1 - f) + g[np.minimum(i + 1, m - 1)] * f


def xf(P, s=1., rot=0., tx=0., ty=0., pivot=(0, 0), sy=None):
    P = np.asarray(P, float) - pivot; sy = s if sy is None else sy
    c, sn = math.cos(rot), math.sin(rot); x = P[..., 0] * s; y = P[..., 1] * sy
    return np.stack([x * c - y * sn + tx + pivot[0], x * sn + y * c + ty + pivot[1]], -1)


def ribbon(P, w, taper=(.25, .25), press=.25, seed=0, tremor=.3, tmin=.1):
    """pen stroke as a variable-width polygon: tapered ends, pressure noise, hand tremor"""
    P = resample(P, 1.6); n = len(P)
    if n < 3: return None
    r = np.random.default_rng(abs(int(seed)))
    T = np.gradient(P, axis=0); T /= np.hypot(T[:, 0], T[:, 1])[:, None] + 1e-9; N = np.c_[-T[:, 1], T[:, 0]]
    t = np.linspace(0, 1, n); wl = np.ones(n)
    if taper[0] > 0: wl *= tmin + (1 - tmin) * np.clip(t / taper[0], 0, 1) ** .7
    if taper[1] > 0: wl *= tmin + (1 - tmin) * np.clip((1 - t) / taper[1], 0, 1) ** .7
    wl *= 1 + press * np.clip(noise1(n, 24, r), -1.6, 1.6) * .6
    P = P + N * (noise1(n, 20, r) * tremor * .5)[:, None]
    hw = np.maximum(.25, .5 * w * wl)[:, None]
    return np.vstack([P + N * hw, (P - N * hw)[::-1]])


class Cel:
    """A drawing surface (2x supersampled cairo, premultiplied).  Screen-pixel coordinates."""

    def __init__(self, w=None, h=None, ss=2):
        self.w, self.h, self.ss = int(w or ak.W), int(h or ak.H), ss
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.w * ss, self.h * ss)
        self.ctx = cairo.Context(self.surf); self.ctx.scale(ss, ss); self.ctx.set_antialias(cairo.ANTIALIAS_BEST)

    def _path(self, pts):
        c = self.ctx; c.new_path()
        polys = pts if isinstance(pts, (list, tuple)) and len(pts) and np.ndim(pts[0]) == 2 else [pts]
        for p in polys:
            p = np.asarray(p, float)
            if len(p) < 2: continue
            c.move_to(*p[0])
            for q in p[1:]: c.line_to(q[0], q[1])
            c.close_path()

    def _src(self, col, a):
        c = rgb(col); self.ctx.set_source_rgba(float(c[0]), float(c[1]), float(c[2]), float(a))

    def fill(self, pts, col, a=1., evenodd=False):
        self._path(pts); self._src(col, a)
        self.ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD if evenodd else cairo.FILL_RULE_WINDING); self.ctx.fill(); return self

    def clip(self, pts):
        self.ctx.save(); self._path(pts); self.ctx.clip(); return self

    def unclip(self):
        self.ctx.restore(); return self

    def line(self, P, w=3., col='#120e14', taper=(.25, .25), press=.25, seed=0, tremor=.3, a=1., tmin=.1):
        R = ribbon(P, w, taper, press, seed, tremor, tmin)
        if R is not None: self.fill(R, col, a)
        return self

    def stroke(self, P, w, col, a=1., cap='round'):
        """uniform cairo stroke (UI lines, geometry)"""
        c = self.ctx; P = np.asarray(P, float); c.new_path(); c.move_to(*P[0])
        for q in P[1:]: c.line_to(*q)
        c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND if cap == 'round' else cairo.LINE_CAP_BUTT)
        c.set_line_join(cairo.LINE_JOIN_ROUND); self._src(col, a); c.stroke(); return self

    def circle(self, x, y, r, col, a=1.):
        self.ctx.new_path(); self.ctx.arc(x, y, max(r, .01), 0, 2 * math.pi); self._src(col, a); self.ctx.fill(); return self

    def ring(self, x, y, r, w, col, a=1., a0=0., a1=2 * math.pi):
        c = self.ctx; c.new_path(); c.arc(x, y, max(r, .01), a0, a1); c.set_line_width(w); self._src(col, a); c.stroke(); return self

    def lgrad(self, pts, p0, p1, stops):
        g = cairo.LinearGradient(*p0, *p1)
        for t, col, a in stops: c = rgb(col); g.add_color_stop_rgba(t, float(c[0]), float(c[1]), float(c[2]), a)
        self._path(pts); self.ctx.set_source(g); self.ctx.fill(); return self

    def rgrad(self, pts, cx, cy, r, stops):
        g = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
        for t, col, a in stops: c = rgb(col); g.add_color_stop_rgba(t, float(c[0]), float(c[1]), float(c[2]), a)
        self._path(pts); self.ctx.set_source(g); self.ctx.fill(); return self

    def rgba(self):
        """premultiplied float RGBA at 1x"""
        self.surf.flush()
        a = np.ndarray((self.h * self.ss, self.surf.get_stride() // 4, 4), np.uint8, self.surf.get_data())[:, :self.w * self.ss]
        f = cv2.resize(a, (self.w, self.h), interpolation=cv2.INTER_AREA).astype(f32) / 255.
        return f[..., [2, 1, 0, 3]]

    layer = rgba


def rect(x0, y0, x1, y1, r=0.):
    if r <= 0: return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
        for t in np.linspace(a, a + math.pi / 2, 8): out.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return np.array(out)


def ellipse(cx, cy, rx, ry=None, n=48, rot=0.):
    ry = rx if ry is None else ry; t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    x, y = np.cos(t) * rx, np.sin(t) * ry; c, s = math.cos(rot), math.sin(rot)
    return np.c_[cx + x * c - y * s, cy + x * s + y * c]


# ------------------------------------------------------------------ compositing (RGB float base, premult RGBA layers)
def over(base, L, op=1.):
    a = L[..., 3:4] * op; return base * (1 - a) + L[..., :3] * op


def screen(b, s): return 1 - (1 - b) * (1 - np.clip(s, 0, 1))


def blur(img, s):
    if s <= .3: return img
    h, w = img.shape[:2]
    if s > 10:
        q = 2 if s < 24 else 4 if s < 60 else 8
        sm = cv2.GaussianBlur(cv2.resize(img, (w // q, h // q), interpolation=cv2.INTER_AREA), (0, 0), s / q)
        return cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(img, (0, 0), s)


def radial(cx, cy, rx, ry=None, power=2., h=None, w=None):
    ry = rx if ry is None else ry; x, y = grid(h, w)
    return np.clip(1 - np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2), 0, 1) ** power


def glow(img, cx, cy, r, col, amt=1., power=2., ry=None):
    return screen(img, radial(cx, cy, r, ry, power)[..., None] * rgb(col) * amt)


def add_light(img, mask, col, amt=1.):
    return img + np.asarray(mask, f32)[..., None] * rgb(col) * amt


def shifted(a, dx, dy):
    h, w = a.shape[:2]
    return cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


def affine(img, s=1., rot=0., cx=None, cy=None, tx=0., ty=0., border=cv2.BORDER_REFLECT_101):
    """scale/rotate about (cx,cy) then translate"""
    h, w = img.shape[:2]; cx = w / 2 if cx is None else cx; cy = h / 2 if cy is None else cy
    M = cv2.getRotationMatrix2D((cx, cy), -math.degrees(rot), s); M[0, 2] += tx; M[1, 2] += ty
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=border)


def cam(img, cx, cy, zoom=1., rot=0., w=None, h=None):
    """camera over a (possibly larger) painting: painting point (cx,cy) lands at frame centre"""
    w = w or ak.W; h = h or ak.H
    c, s = math.cos(rot) / zoom, math.sin(rot) / zoom
    M = np.float32([[c, -s, cx - c * w / 2 + s * h / 2], [s, c, cy - s * w / 2 - c * h / 2]])
    fl = (cv2.INTER_AREA if zoom < .999 else cv2.INTER_LINEAR) | cv2.WARP_INVERSE_MAP
    return cv2.warpAffine(img, M, (w, h), flags=fl, borderMode=cv2.BORDER_REFLECT_101)


def layer_cam(L, cx, cy, zoom=1., rot=0.):
    """camera move for an RGBA layer (transparent outside)"""
    w, h = ak.W, ak.H; c, s = math.cos(rot) / zoom, math.sin(rot) / zoom
    M = np.float32([[c, -s, cx - c * w / 2 + s * h / 2], [s, c, cy - s * w / 2 - c * h / 2]])
    return cv2.warpAffine(L, M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT)
