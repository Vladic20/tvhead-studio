"""Tiny numpy painter: signed-distance shapes with analytic anti-aliasing on float RGBA arrays.
Arrays are (H, W, 4) straight alpha, rows bottom-up (Blender image.pixels order), values 0..1 sRGB."""
import numpy as np

def hexc(h, a=1.):
    if not isinstance(h, str): return tuple(h) + ((a,) if len(h) == 3 else ())
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)

def canvas(W, H, col=(0, 0, 0, 0)):
    c = np.empty((H, W, 4), np.float32); c[:] = hexc(col) if isinstance(col, str) else col; return c

def grid(W, H):
    """pixel-centre coordinates x (0..W), y (0..H), y up"""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32) + .5
    return x, y

def cov(d, px):
    """coverage from signed distance d (<0 inside), px = size of one pixel in d units (scalar or array)"""
    return np.clip(.5 - d / np.maximum(px, 1e-6), 0., 1.)

def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0., 1.); return t * t * (3 - 2 * t)

def over(dst, col, a, mask=None):
    """straight-alpha 'over' of colour col (tuple/str or (H,W,3) array) with coverage a, in place"""
    if mask is not None: a = a * mask
    c = np.asarray(hexc(col) if isinstance(col, str) else col, np.float32)
    if c.ndim == 1:
        a = a * c[3] if c.shape[0] == 4 else a; c = c[:3]
    a = a[..., None]
    da = dst[..., 3:4]; oa = a + da * (1 - a)
    dst[..., :3] = np.where(oa > 1e-6, (c * a + dst[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-6), dst[..., :3])
    dst[..., 3:4] = oa
    return dst

def multiply(dst, col, a):
    c = np.asarray(hexc(col)[:3], np.float32); a = a[..., None]
    dst[..., :3] = dst[..., :3] * (1 - a + a * c); return dst

def screen(dst, col, a):
    c = np.asarray(hexc(col)[:3], np.float32); a = a[..., None]
    dst[..., :3] = 1 - (1 - dst[..., :3]) * (1 - a * c); return dst

def comp(dst, src):
    """composite an RGBA layer over dst"""
    return over(dst, src[..., :3], src[..., 3])

# ---- signed distances (inputs are coordinate arrays X, Y) ----
def rot(X, Y, cx, cy, ang):
    c, s = np.cos(ang), np.sin(ang); dx, dy = X - cx, Y - cy
    return dx * c + dy * s, -dx * s + dy * c

def sd_circle(X, Y, cx, cy, r):
    return np.hypot(X - cx, Y - cy) - r

def sd_ellipse(X, Y, cx, cy, rx, ry, ang=0.):
    x, y = rot(X, Y, cx, cy, ang)
    k = np.hypot(x / rx, y / ry)
    return (k - 1) * np.minimum(rx, ry) * np.clip(k, .35, 1.)

def sd_ring(X, Y, cx, cy, r, w):
    return np.abs(np.hypot(X - cx, Y - cy) - r) - w / 2

def sd_box(X, Y, cx, cy, hx, hy, ang=0., rr=0.):
    x, y = rot(X, Y, cx, cy, ang)
    qx, qy = np.abs(x) - hx + rr, np.abs(y) - hy + rr
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rr

def _seg(X, Y, ax, ay, bx, by):
    """distance to segment and parameter t"""
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy + 1e-12
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1)
    return np.hypot(X - ax - t * dx, Y - ay - t * dy), t

def sd_stroke(X, Y, pts, w0, w1=None, cap=True):
    """variable-width polyline (pressure ribbon): width w0 at start -> w1 at end (radius = w/2)"""
    w1 = w0 if w1 is None else w1
    pts = np.asarray(pts, np.float32); n = len(pts)
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]); L /= max(L[-1], 1e-9)
    d = np.full(X.shape, 1e9, np.float32)
    for i in range(n - 1):
        di, t = _seg(X, Y, pts[i, 0], pts[i, 1], pts[i + 1, 0], pts[i + 1, 1])
        u = L[i] + (L[i + 1] - L[i]) * t
        w = w0 + (w1 - w0) * u
        if callable(w0): w = w0(u)
        d = np.minimum(d, di - w / 2)
    return d

def taper(a=1., b=0., p=1.):
    """width profile helper for sd_stroke: lambda u -> width"""
    return lambda u: a + (b - a) * u ** p

def sd_poly(X, Y, pts):
    pts = np.asarray(pts, np.float32); n = len(pts)
    d = np.full(X.shape, 1e9, np.float32); inside = np.zeros(X.shape, bool)
    for i in range(n):
        ax, ay = pts[i]; bx, by = pts[(i + 1) % n]
        di, _ = _seg(X, Y, ax, ay, bx, by); d = np.minimum(d, di)
        c = ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay + 1e-12) + ax)
        inside ^= c
    return np.where(inside, -d, d)

def bez(p0, p1, p2, p3=None, n=16):
    """quadratic/cubic bezier sample points"""
    t = np.linspace(0, 1, n)[:, None]; p0, p1, p2 = map(np.asarray, (p0, p1, p2))
    if p3 is None: return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
    p3 = np.asarray(p3); return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3

def u_union(*d): return np.minimum.reduce(d)
def u_sub(a, b): return np.maximum(a, -b)
def u_inter(a, b): return np.maximum(a, b)

def noise(shape, seed=0, scale=8):
    """smooth value noise 0..1 (bilinear upsampled random grid)"""
    R = np.random.default_rng(seed); H, W = shape
    gh, gw = max(2, H // scale + 2), max(2, W // scale + 2)
    g = R.random((gh, gw)).astype(np.float32)
    y = np.linspace(0, gh - 1.001, H); x = np.linspace(0, gw - 1.001, W)
    y0 = y.astype(int); x0 = x.astype(int); fy = (y - y0)[:, None]; fx = (x - x0)[None]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def dilate(a, r):
    """max filter with a disc of radius r px"""
    if r <= 0: return a
    out = a.copy(); ri = int(np.ceil(r))
    for dy in range(-ri, ri + 1):
        for dx in range(-ri, ri + 1):
            if dx * dx + dy * dy <= r * r + .5:
                out = np.maximum(out, np.roll(np.roll(a, dy, 0), dx, 1))
    return out

def blur(a, r=1):
    out = a.copy()
    for _ in range(int(r)):
        out = (out + np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 5
    return out

def lerp(a, b, t):
    a = np.asarray(hexc(a)[:3] if isinstance(a, str) else a, np.float32)
    b = np.asarray(hexc(b)[:3] if isinstance(b, str) else b, np.float32)
    t = np.asarray(t, np.float32)[..., None]
    return a + (b - a) * t

def ramp(t, stops):
    """t array -> (H,W,3) colour through [(pos, '#hex'), ...]"""
    t = np.clip(np.asarray(t, np.float32), 0, 1); out = np.zeros(t.shape + (3,), np.float32)
    ps = [p for p, _ in stops]; cs = [np.asarray(hexc(c)[:3], np.float32) for _, c in stops]
    out[:] = cs[0]
    for i in range(len(stops) - 1):
        k = np.clip((t - ps[i]) / max(ps[i + 1] - ps[i], 1e-6), 0, 1)[..., None]
        sel = (t >= ps[i])[..., None]
        out = np.where(sel, cs[i] + (cs[i + 1] - cs[i]) * k, out)
    return out

def save_png(arr, path):
    """write via Blender if available (rows bottom-up), else PIL"""
    try:
        import bpy
        H, W = arr.shape[:2]; im = bpy.data.images.new('tmp_save', W, H, alpha=True)
        im.pixels.foreach_set(np.ascontiguousarray(arr, np.float32).ravel()); im.filepath_raw = path; im.file_format = 'PNG'; im.save()
        bpy.data.images.remove(im)
    except ImportError:
        from PIL import Image
        Image.fromarray((np.clip(arr[::-1], 0, 1) * 255).astype(np.uint8), 'RGBA').save(path)
