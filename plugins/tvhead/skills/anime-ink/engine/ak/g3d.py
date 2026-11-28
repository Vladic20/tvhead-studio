"""3-D toon figures and sets.  Meshes (lofts, ellipsoids, boxes, sheets) are z-buffer rasterised (numba) into
material / part / depth / normal buffers and re-drawn as an anime cel: hard terminator, deep tone, hard specular,
kick (rim) light, emissive parts, pressure-varied ink from part, material, depth and crease edges, depth fog.
Original implementation."""
import math
import numpy as np, cv2
from numba import njit
import ak
from .core import rgb, f32, fbm

# ------------------------------------------------------------------ maths
def unit(v):
    v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def Rx(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def Ry(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def Rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


D = math.pi / 180


def frame_of(d, ref=(0, 0, 1)):
    """two unit vectors perpendicular to d"""
    d = unit(d); r = np.asarray(ref, float)
    if abs(np.dot(d, unit(r))) > .95: r = np.array([1., 0, 0]) if abs(d[0]) < .9 else np.array([0, 1., 0])
    p1 = unit(np.cross(d, r)); p2 = np.cross(d, p1)
    return p1, p2


# ------------------------------------------------------------------ camera
class Cam:
    """eye/target in metres, y up.  fov = vertical degrees.  roll = dutch angle (radians)."""

    def __init__(s, eye, target, fov=40., roll=0., w=None, h=None, shift=(0., 0.)):
        s.w, s.h = int(w or ak.W), int(h or ak.H)
        s.e = np.asarray(eye, float); t = np.asarray(target, float)
        f = unit(t - s.e); r = unit(np.cross([0, 1, 0], f)); u = np.cross(f, r)
        if roll: c, sn = math.cos(roll), math.sin(roll); r, u = r * c - u * sn, u * c + r * sn
        s.r, s.u, s.f, s.fov, s.roll = r, u, f, fov, roll
        s.foc = (s.h / 2) / math.tan(fov * D / 2)
        s.cx, s.cy = s.w / 2 + shift[0], s.h / 2 + shift[1]

    def scaled(s, k):
        c = Cam.__new__(Cam); c.__dict__.update(s.__dict__)
        c.w, c.h, c.foc, c.cx, c.cy = int(round(s.w * k)), int(round(s.h * k)), s.foc * k, s.cx * k, s.cy * k
        return c

    def view(s, P):
        d = np.asarray(P, float) - s.e; return np.stack([d @ s.r, d @ s.u, d @ s.f], -1)

    def proj(s, P):
        P = np.asarray(P, float); one = P.ndim == 1; P = np.atleast_2d(P)
        c = s.view(P); z = np.maximum(c[:, 2], 1e-3)
        o = np.stack([s.cx + s.foc * c[:, 0] / z, s.cy - s.foc * c[:, 1] / z, z], -1)
        return o[0] if one else o

    def px(s, p): q = s.proj(p); return float(q[0]), float(q[1])

    def scale_at(s, p):
        """pixels per metre at world point p"""
        return s.foc / max(s.view(np.asarray(p, float)[None])[0, 2], 1e-3)

    def rays(s, step=1):
        y, x = np.mgrid[0:s.h:step, 0:s.w:step].astype(f32)
        d = (((x + .5 - s.cx) / s.foc)[..., None] * s.r + (-(y + .5 - s.cy) / s.foc)[..., None] * s.u + s.f)
        return (d / np.linalg.norm(d, axis=-1, keepdims=True)).astype(f32)


def orbit(target, dist, yaw, pitch, fov=40., roll=0., shift=(0., 0.)):
    """camera on a sphere around target; yaw 0 looks along +z (camera at -z), degrees"""
    t = np.asarray(target, float); y, p = yaw * D, pitch * D
    eye = t + dist * np.array([-math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)])
    return Cam(eye, t, fov, roll, shift=shift)


# ------------------------------------------------------------------ mesh
class Mesh:
    def __init__(s):
        s.V, s.T, s.M, s.P, s.n = [], [], [], [], 0

    def add(s, V, T, mat, part):
        V = np.asarray(V, float).reshape(-1, 3); T = np.asarray(T, np.int64).reshape(-1, 3)
        s.V.append(V); s.T.append(T + s.n); s.M.append([mat] * len(T)); s.P.append(np.full(len(T), part, np.int32)); s.n += len(V)
        return s

    def extend(s, o):
        off = s.n
        for V, T, M, P in zip(o.V, o.T, o.M, o.P):
            s.V.append(V); s.T.append(T + off); s.M.append(M); s.P.append(P)
        s.n += o.n
        return s


def vnormals(V, T):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    fn = np.cross(b - a, c - a); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, T[:, k], fn)
    return unit(N)


def _grid_tris(nu, nv, wrap_u=False):
    T = []
    uu = nu if wrap_u else nu - 1
    for j in range(nv - 1):
        for i in range(uu):
            a = j * nu + i; b = j * nu + (i + 1) % nu; c = a + nu; d = b + nu
            T += [(a, c, b), (b, c, d)]
    return np.array(T, np.int64)


def loft(a, b, prof, n=14, sx=1., sy=1., ref=(0, 0, 1), caps=True, twist=0., bend=None):
    """tube a->b, prof = [(t, r), ...] radius table (metres); elliptical section sx, sy; bend=(vec, amount) bows the axis"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); dh = d / (L + 1e-12)
    p1, p2 = frame_of(dh, ref)
    pt = np.array([p[0] for p in prof], float); pr = np.array([p[1] for p in prof], float)
    rows = []
    nc = 4 if caps else 0
    r0, r1 = pr[0], pr[-1]
    for j in range(nc): th = j / nc * math.pi / 2; rows.append((-r0 * math.cos(th) / max(L, 1e-6), r0 * math.sin(th)))
    ts = np.unique(np.r_[np.linspace(0, 1, max(4, int(len(prof) * 2.5))), pt])
    for t in ts: rows.append((t, float(np.interp(t, pt, pr))))
    for j in range(1, nc + 1): th = j / nc * math.pi / 2; rows.append((1 + r1 * math.sin(th) / max(L, 1e-6), r1 * math.cos(th)))
    ph = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = []
    for t, r in rows:
        c = a + d * t
        if bend is not None: c = c + np.asarray(bend[0], float) * bend[1] * 4 * min(max(t, 0), 1) * (1 - min(max(t, 0), 1))
        q = ph + twist * t
        V.append(c + r * (np.cos(q)[:, None] * p1 * sx + np.sin(q)[:, None] * p2 * sy))
    V = np.concatenate(V)
    return V, _grid_tris(n, len(rows), True)


def ellipsoid(c, r, R=None, nu=18, nv=12, cut=None):
    """r = (rx, ry, rz); R rotation; cut = function(local unit xyz) -> keep bool (opens holes, e.g. a hood)"""
    u = np.linspace(0, 2 * math.pi, nu, endpoint=False); v = np.linspace(0, math.pi, nv)
    U, Vv = np.meshgrid(u, v)
    L = np.stack([np.sin(Vv) * np.cos(U), np.cos(Vv), np.sin(Vv) * np.sin(U)], -1).reshape(-1, 3)
    P = L * np.asarray(r, float)
    if R is not None: P = P @ np.asarray(R).T
    V = P + np.asarray(c, float); T = _grid_tris(nu, nv, True)
    if cut is not None:
        keep = cut(L); T = T[keep[T].all(1)]
    return V, T


def box(c, size, R=None):
    sx, sy, sz = np.asarray(size, float) / 2
    P = np.array([[x, y, z] for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)])
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    V, T = [], []
    for q in F:
        k = len(V); V += [P[i] for i in q]; T += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    V = np.array(V)
    if R is not None: V = V @ np.asarray(R).T
    return V + np.asarray(c, float), np.array(T)


def sheet(G):
    """G (nv, nu, 3) grid -> two-sided sheet"""
    nv, nu = G.shape[:2]; return G.reshape(-1, 3), _grid_tris(nu, nv, False)


# ------------------------------------------------------------------ raster
@njit(cache=True, fastmath=True)
def _raster(S, N, T, TM, TP, zb, mb, pb, nb):
    H, W = zb.shape
    for i in range(T.shape[0]):
        a, b, c = T[i, 0], T[i, 1], T[i, 2]
        x0, y0, z0 = S[a, 0], S[a, 1], S[a, 2]
        x1, y1, z1 = S[b, 0], S[b, 1], S[b, 2]
        x2, y2, z2 = S[c, 0], S[c, 1], S[c, 2]
        if z0 < .05 or z1 < .05 or z2 < .05: continue
        mnx = int(max(min(x0, x1, x2), 0.)); mxx = int(min(max(x0, x1, x2) + 1, W - 1.))
        mny = int(max(min(y0, y1, y2), 0.)); mxy = int(min(max(y0, y1, y2) + 1, H - 1.))
        if mnx > mxx or mny > mxy: continue
        area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
        if abs(area) < 1e-9: continue
        ia = 1. / area; iz0, iz1, iz2 = 1. / z0, 1. / z1, 1. / z2
        for y in range(mny, mxy + 1):
            py = y + .5
            for x in range(mnx, mxx + 1):
                px = x + .5
                w0 = ((x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)) * ia
                w1 = ((x0 - x2) * (py - y2) - (y0 - y2) * (px - x2)) * ia
                w2 = 1. - w0 - w1
                if w0 < 0 or w1 < 0 or w2 < 0: continue
                iz = w0 * iz0 + w1 * iz1 + w2 * iz2
                z = 1. / iz
                if z < zb[y, x]:
                    zb[y, x] = z; mb[y, x] = TM[i]; pb[y, x] = TP[i]
                    for k in range(3):
                        nb[y, x, k] = (w0 * N[a, k] * iz0 + w1 * N[b, k] * iz1 + w2 * N[c, k] * iz2) * z


# ------------------------------------------------------------------ materials
def M(lit, sh, deep=None, hi=None, kind='cel', back=None, thr=0., rim=1., ink=1.):
    return dict(lit=lit, sh=sh, deep=deep or sh, hi=hi, kind=kind, back=back, thr=thr, rim=rim, ink=ink)


class Scene:
    """add(mesh, mats) any number of times, then render(cam) -> premultiplied RGBA layer (1x), depth (1x)."""

    def __init__(s):
        s.items = []

    def add(s, mesh, mats):
        s.items.append((mesh, mats)); return s

    def render(s, cam, light=(-.5, .7, -.5), kick=(.8, .3, .6), kick_col='#ff9a3c', kick_amt=.9, ss=1.5, ink='#120c18',
               lw=3.2, fog=None, crop=True, amb=None, zref=None, line_light=True, hatch=.42):
        s.hatch = hatch
        cs = cam.scaled(ss); Hh, Ww = cs.h, cs.w
        names, table = [], []
        Vs, Ns, Ts, TMs, TPs = [], [], [], [], []
        off = 0
        for mesh, mats in s.items:
            if not mesh.V: continue
            V = np.concatenate(mesh.V); T = np.concatenate(mesh.T)
            Mn = sum(mesh.M, []); idx = []
            for m in Mn:
                key = (id(mats), m)
                if key not in names:
                    names.append(key); table.append(mats[m])
                idx.append(names.index(key))
            for key, mm in list(zip(names, table)):
                if mm.get('back') and (id(mats), mm['back']) not in names and key[0] == id(mats):
                    names.append((id(mats), mm['back'])); table.append(mats[mm['back']])
            Vs.append(V); Ns.append(vnormals(V, T)); Ts.append(T + off); TMs.append(np.array(idx, np.int32)); TPs.append(np.concatenate(mesh.P))
            off += len(V)
        zb = np.full((Hh, Ww), np.inf, np.float64); mb = np.full((Hh, Ww), -1, np.int32); pb = np.full((Hh, Ww), -1, np.int32)
        nb = np.zeros((Hh, Ww, 3), np.float64)
        if not Vs:
            return np.zeros((cam.h, cam.w, 4), f32), np.full((cam.h, cam.w), np.inf, f32)
        V = np.concatenate(Vs); S = cs.proj(V)
        _raster(S, np.concatenate(Ns), np.concatenate(Ts), np.concatenate(TMs), np.concatenate(TPs), zb, mb, pb, nb)
        valid = pb >= 0
        if not valid.any():
            return np.zeros((cam.h, cam.w, 4), f32), np.full((cam.h, cam.w), np.inf, f32)
        # crop to content
        y0, y1, x0, x1 = 0, Hh, 0, Ww
        if crop:
            ys, xs = np.where(valid); m = int(lw * ss * 4) + 4
            y0, y1 = max(ys.min() - m, 0), min(ys.max() + m + 1, Hh); x0, x1 = max(xs.min() - m, 0), min(xs.max() + m + 1, Ww)
        zc, mc, pc, nc_, vc = zb[y0:y1, x0:x1], mb[y0:y1, x0:x1], pb[y0:y1, x0:x1], nb[y0:y1, x0:x1], valid[y0:y1, x0:x1]
        col, la, alpha = s._shade(cs, zc, mc, pc, nc_, vc, table, names, light, kick, kick_col, kick_amt, ss, ink, lw, fog, amb, zref, line_light, (y0, x0))
        out = np.zeros((Hh, Ww, 4), f32)
        out[y0:y1, x0:x1, :3] = col * alpha[..., None]; out[y0:y1, x0:x1, 3] = alpha
        L = cv2.resize(out, (cam.w, cam.h), interpolation=cv2.INTER_AREA)
        z1 = np.full((Hh, Ww), np.inf, f32); z1[y0:y1, x0:x1] = zc
        z1 = cv2.resize(np.where(np.isfinite(z1), z1, 1e4).astype(f32), (cam.w, cam.h), interpolation=cv2.INTER_NEAREST)
        s.last = dict(mb=mb, pb=pb, ss=ss, names=names, table=table)
        return L, z1

    def _shade(s, cs, z, mb, pb, nb, valid, table, names, light, kick, kick_col, kick_amt, ss, ink, lw, fog, amb, zref, line_light, org):
        n = len(table)
        LIT = np.array([rgb(t['lit']) for t in table], f32); SH = np.array([rgb(t['sh']) for t in table], f32)
        DEEP = np.array([rgb(t['deep']) for t in table], f32)
        HI = np.array([rgb(t['hi']) if t['hi'] else rgb(t['lit']) for t in table], f32)
        HAS_HI = np.array([1. if t['hi'] else 0. for t in table], f32)
        KIND = np.array([{'cel': 0, 'metal': 1, 'emit': 2, 'skin': 3, 'flat': 4}[t['kind']] for t in table])
        THR = np.array([t['thr'] for t in table], f32); RIMK = np.array([t['rim'] for t in table], f32)
        INKK = np.array([t['ink'] for t in table], f32)
        BACK = np.array([names.index((names[i][0], t['back'])) if t['back'] else i for i, t in enumerate(table)])
        m = np.where(valid, mb, 0)
        N = nb / (np.linalg.norm(nb, axis=-1, keepdims=True) + 1e-9)
        Vd = -cs.f
        facing = (N @ Vd) < 0
        m = np.where(facing, m, BACK[m])
        N = np.where(facing[..., None], N, -N).astype(f32)
        Ld = unit(light).astype(f32); Kd = unit(kick).astype(f32)
        ndl = N @ Ld
        lit = (ndl > THR[m]).astype(f32)
        k = max(1.2 * ss, .8)
        lit = (cv2.GaussianBlur(lit, (0, 0), k) > .5).astype(f32)
        lit = cv2.GaussianBlur(lit, (0, 0), .6 * ss)
        deep = (cv2.GaussianBlur((ndl < -.45).astype(f32), (0, 0), k) > .5).astype(f32)
        kind = KIND[m]
        usedeep = ((kind == 1) | (kind == 3)).astype(f32)
        col = SH[m] * (1 - lit[..., None]) + LIT[m] * lit[..., None]
        col = col * (1 - (deep * usedeep * (1 - lit))[..., None]) + DEEP[m] * (deep * usedeep * (1 - lit))[..., None]
        col = col * (1 + .07 * np.clip(ndl, -1, 1))[..., None]
        col = col * (1 + .1 * (ndl > .78) * lit * (kind != 2))[..., None]
        hk = getattr(s, 'hatch', 0.)
        if hk > 0:
            yy, xx = np.mgrid[0:z.shape[0], 0:z.shape[1]].astype(f32); xx += org[1]; yy += org[0]
            sp = 7. * ss; ht = np.clip((.15 - ndl) / .75, 0, 1) * (1 - lit) * ((kind != 2) & (kind != 4) & valid)
            h1 = (((xx + yy) / sp) % 1 < .1 + .32 * ht) & (ht > .08)
            h2 = (((xx - yy * .6) / sp) % 1 < .08 + .25 * ht) & (ht > .55)
            hm = cv2.GaussianBlur((h1 | h2).astype(f32) * np.clip(ht * 2.2, 0, 1), (0, 0), .45 * ss) * hk
            col = col * (1 - .62 * hm[..., None])
        Hv = unit(Ld + Vd).astype(f32); spec = N @ Hv
        hi = (cv2.GaussianBlur((spec > .965).astype(f32), (0, 0), k) > .5).astype(f32) * HAS_HI[m] * lit
        col = col * (1 - hi[..., None]) + HI[m] * hi[..., None]
        fres = 1 - np.abs(N @ Vd)
        rim = ((N @ Kd) > .25) & (fres > .42)
        rim = (cv2.GaussianBlur(rim.astype(f32), (0, 0), k) > .5).astype(f32) * RIMK[m] * kick_amt
        col = col * (1 - rim[..., None]) + (col * .25 + rgb(kick_col) * .95)[...] * rim[..., None]
        em = kind == 2
        col = np.where(em[..., None], LIT[m], col)
        if amb is not None: col = col * (1 - amb[1]) + rgb(amb[0]) * amb[1] * np.where(em[..., None], 0, 1)
        if fog is not None:
            fc, d0, d1 = fog; t = np.clip((z - d0) / (d1 - d0), 0, 1).astype(f32)[..., None] ** 1.2
            col = col * (1 - t) + rgb(fc) * t
        # ---- ink
        key = np.where(valid, pb * 64 + m, -1)
        E = np.zeros(valid.shape, bool); Es = np.zeros(valid.shape, bool)
        zz = np.where(valid, z, 1e5)
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            k2 = np.roll(np.roll(key, -dy, 0), -dx, 1); z2 = np.roll(np.roll(zz, -dy, 0), -dx, 1)
            v2 = np.roll(np.roll(valid, -dy, 0), -dx, 1)
            n2 = np.roll(np.roll(N, -dy, 0), -dx, 1)
            sil = valid != v2
            e = sil | (key != k2) | (np.abs(zz - z2) > .035 * np.minimum(zz, z2)) | (valid & v2 & ((N * n2).sum(-1) < .45))
            E |= e; E |= np.roll(np.roll(e, dy, 0), dx, 1)
            Es |= sil; Es |= np.roll(np.roll(sil, dy, 0), dx, 1)
        # no ink inside emissive areas
        E &= ~(em & valid & ~Es)
        zr = zref or float(np.median(z[valid]))
        zf = cv2.erode(np.where(valid, z, 1e5).astype(f32), np.ones((5, 5), np.uint8))
        wz = np.clip(zr / np.maximum(zf, 1e-3), .45, 1.6)
        sw = 1 - (lit if line_light else 0) * .45
        noi = _noise_tile(ss)[org[0]:org[0] + valid.shape[0], org[1]:org[1] + valid.shape[1]]
        wmap = lw * ss * wz * (.75 + .5 * sw) * (.8 + .4 * noi) * np.where(Es, 1.35, .62 * INKK[m])
        wmap = np.where(E, wmap, 0).astype(f32)
        r = int(max(3, lw * ss * 1.4))
        wd = cv2.dilate(wmap, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
        dist = cv2.distanceTransform((~E).astype(np.uint8), cv2.DIST_L2, 3)
        la = np.clip(wd * .5 - dist + .5, 0, 1).astype(f32)
        col = col * (1 - la[..., None]) + rgb(ink) * la[..., None]
        alpha = np.maximum(valid.astype(f32), la * (cv2.dilate(valid.astype(np.uint8), np.ones((2 * r + 1, 2 * r + 1), np.uint8)) > 0))
        return col.astype(f32), la, alpha.astype(f32)


_NT = {}


def _noise_tile(ss):
    k = round(ss, 3)
    if k not in _NT:
        h, w = int(ak.H * ss) + 8, int(ak.W * ss) + 8
        _NT[k] = fbm(h, w, scales=(int(90 * ss), int(30 * ss)), seed=7).astype(f32)
    return _NT[k]


def shadow_mask(meshes, cam, light=(-.5, .7, -.5), ground=0., soft=3., ss=1.):
    """contact + cast shadows on the plane y=ground: meshes flattened along the light."""
    Ld = unit(light); cs = cam.scaled(ss)
    zb = np.full((cs.h, cs.w), np.inf); mb = np.full((cs.h, cs.w), -1, np.int32); pb = mb.copy(); nb = np.zeros((cs.h, cs.w, 3))
    for mesh in meshes:
        if not mesh.V: continue
        V = np.concatenate(mesh.V).copy(); T = np.concatenate(mesh.T)
        hgt = V[:, 1] - ground; V = V - Ld[None] * (hgt / max(Ld[1], .15))[:, None]; V[:, 1] = ground + .003
        S = cs.proj(V); _raster(S, np.zeros_like(V), T, np.zeros(len(T), np.int32), np.zeros(len(T), np.int32), zb, mb, pb, nb)
    m = (pb >= 0).astype(f32)
    if ss != 1: m = cv2.resize(m, (cam.w, cam.h), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(m, (0, 0), soft)


# ------------------------------------------------------------------ environment: sky panorama + ground plane
def sample_pano(cam, pano, step=2, el_range=(-90., 90.)):
    """equirect pano (H, W, 3): x = azimuth -pi..pi (0 = +z), y = elevation +pi/2..-pi/2"""
    d = cam.rays(step); az = np.arctan2(d[..., 0], d[..., 2]); el = np.arcsin(np.clip(d[..., 1], -1, 1))
    ph, pw = pano.shape[:2]
    mx = ((az / (2 * math.pi) + .5) * pw).astype(f32)
    e0, e1 = el_range; my = ((e1 - el * 180 / math.pi) / (e1 - e0) * ph).astype(f32)
    o = cv2.remap(pano, mx, np.clip(my, 0, ph - 1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return cv2.resize(o, (cam.w, cam.h), interpolation=cv2.INTER_LINEAR) if step != 1 else o


def ground(cam, tex, extent=60., step=2, y0=0., blur_tex=None):
    """texture (h, w, 3) laid on y=y0 over [-extent, extent]^2 (x right, z forward).  -> rgb, mask, dist (1x)"""
    d = cam.rays(step); e = cam.e
    dy = np.minimum(d[..., 1], -1e-4); t = (y0 - e[1]) / dy; hit = (d[..., 1] < -1e-4) & (t > 0)
    X = e[0] + t * d[..., 0]; Z = e[2] + t * d[..., 2]
    th, tw = tex.shape[:2]
    mx = ((X / extent * .5 + .5) * tw).astype(f32); my = ((.5 - Z / extent * .5) * th).astype(f32)
    a = cv2.remap(tex, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    if blur_tex is not None:
        b = cv2.remap(blur_tex, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        k = np.clip((t - 6) / 22, 0, 1)[..., None]; a = a * (1 - k) + b * k
    dist = np.where(hit, t, 1e4).astype(f32)
    if step != 1:
        a = cv2.resize(a, (cam.w, cam.h), interpolation=cv2.INTER_LINEAR)
        dist = cv2.resize(dist, (cam.w, cam.h), interpolation=cv2.INTER_LINEAR)
    m = (dist < 9e3).astype(f32)
    return a, m, dist
