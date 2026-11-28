"""Dusk battlefield set for g3d: painted sky panorama (gradient, sun, cel clouds, three mountain ranges, ruined
spires), painted ground texture (scorched earth, flagstone road, ember cracks), props (broken pillars, rocks, banners)."""
import math
import numpy as np, cv2
from .core import rgb, f32, fbm, ramp, smooth
from . import g3d as G
from .g3d import M, Mesh
from .bg import plate

SUN = (.55, 4.)
EL0, EL1, EL_H = -20., 70., 2048          # azimuth rad, elevation deg


def _fbm1(n, scales, seed):
    return fbm(1, n, scales=scales, seed=seed)[0]


def _pano():
    h, w = EL_H, 8192
    y, x = np.mgrid[0:h, 0:w].astype(f32)
    el = EL1 - y / h * (EL1 - EL0); az = (x / w - .5) * 2 * math.pi
    t = np.clip(el / 60., -1, 1)
    sky = ramp(np.clip(1 - t, 0, 1), [(0, '#140820'), (.35, '#3a0e2a'), (.7, '#8a2430'), (.9, '#ff6a2a'), (1., '#ffb060')])
    da = np.angle(np.exp(1j * (az - SUN[0]))); dist = np.sqrt((da * 57.3 * .9) ** 2 + ((el - SUN[1]) * 1.4) ** 2)
    sky = sky + (np.exp(-dist / 6.)[..., None] * rgb('#fff0c0') * 1.4 + np.exp(-dist / 30.)[..., None] * rgb('#ff8a3a') * .5)
    sky = np.where((dist < 2.6)[..., None], rgb('#fff6e0') * 1.6, sky)
    # cel clouds
    for k, (e0, e1, sc, col_l, col_s) in enumerate(((6, 18, 60, '#ffb070', '#6a1a34'), (14, 40, 120, '#ff8a5a', '#3a0e2c'))):
        n = cv2.resize(fbm(h, w // 6, scales=(sc, sc // 2, sc // 6), seed=11 + k), (w, h), interpolation=cv2.INTER_CUBIC)
        band = smooth(e0 - 2, e0 + 3, el) * (1 - smooth(e1 - 6, e1, el))
        cm = smooth(.22, .3, n * band)
        sh = np.roll(n, -int(sc * .12), 0)
        litm = smooth(.05, .12, n - sh) * cm
        tone = np.where(litm[..., None] > .5, rgb(col_l), rgb(col_s)) * (1 + .5 * np.exp(-dist / 25.))[..., None]
        sky = sky * (1 - cm[..., None] * .92) + tone * cm[..., None] * .92
    # mountain ranges (far -> near)
    for k, (base, amp, sc, col, haze) in enumerate(((2.5, 4.5, 800, '#a8485a', .55), (1.2, 3.5, 460, '#5a1a30', .3), (.2, 2.2, 240, '#22101e', .1))):
        hh = base + amp * (_fbm1(w, (sc, sc // 3, sc // 9), 30 + k) * .6 + .5)
        if k == 2:
            for c in (1800, 2800, 6200, 7000):
                hh = hh + 7 * np.exp(-((np.arange(w) - c) / 28.) ** 2) + 3.5 * np.exp(-((np.arange(w) - c - 80) / 44.) ** 2)
        mk = smooth(-.15, .15, hh[None, :] - el)
        mc = rgb(col) * (1 + .6 * np.exp(-dist / 40.))[..., None]
        sky = sky * (1 - mk[..., None]) + mc * mk[..., None]
    sky = np.where((el < -.2)[..., None], rgb('#3a1418'), sky)
    return sky.astype(f32)


def pano(): return plate('pano_dusk3', _pano)


def _ground():
    n = 2048; ext = 40.
    y, x = np.mgrid[0:n, 0:n].astype(f32)
    X = (x / n - .5) * 2 * ext; Z = (.5 - y / n) * 2 * ext
    a = fbm(n, n, scales=(300, 90, 30, 9), seed=5); b = fbm(n, n, scales=(60, 18, 6), seed=6)
    q = np.clip(a * .9 + b * .4, -1, 1)
    earth = ramp(q * .5 + .5, [(0, '#1a0c0c'), (.4, '#2e1614'), (.7, '#4a2418'), (1, '#6a3420')])
    tones = np.round((q * .5 + .5) * 4) / 4
    earth = earth * (.85 + .3 * tones[..., None])
    # flagstone road along z
    rng = np.random.default_rng(2); pts = rng.uniform(0, n, (2600, 2)).astype(np.int32)
    lab = np.ones((n, n), np.uint8); lab[pts[:, 1], pts[:, 0]] = 0
    d, L = cv2.distanceTransformWithLabels(lab, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    edge = np.zeros((n, n), bool)
    for dy, dx in ((0, 1), (1, 0)): edge |= L != np.roll(np.roll(L, dy, 0), dx, 1)
    edge = cv2.dilate(edge.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    road = smooth(3.4, 2.6, np.abs(X + .4 * np.sin(Z * .15)) + b * .5)
    cellv = (L.astype(np.int64) * 2654435761 % 1000 / 1000.).astype(f32)
    stone = ramp(cellv * .6 + q * .2 + .2, [(0, '#2a2026'), (.5, '#4a3a3c'), (1, '#6a5450')])
    stone = np.where(edge[..., None], rgb('#0e080a'), stone)
    g = earth * (1 - road[..., None]) + stone * road[..., None]
    # ember cracks
    c = fbm(n, n, scales=(50, 16), seed=9); cr = np.abs(c) < .008
    cr &= (fbm(n, n, scales=(400,), seed=10) > .25)
    g = np.where(cr[..., None], rgb('#ff6a1a') * 1.4, g)
    return g.astype(f32)


def ground_tex():
    g = plate('ground_dusk2', _ground)
    gb = plate('ground_dusk2_b', lambda: cv2.GaussianBlur(g, (0, 0), 6))
    return g, gb


PROPS = dict(stone=M('#7a6460', '#3a2a2e', '#1e1418', kind='metal'), rock=M('#5a4440', '#2a1c20', '#140c10', kind='metal'),
             wood=M('#4a2c1c', '#24140c'), banner=M('#c81e2a', '#6a0e18', back='banner2'), banner2=M('#8a1420', '#4a0a12'),
             gold=M('#ffcf4a', '#b0700e', '#6a3c06', hi='#fff6d0', kind='metal'))


def pillar(m, x, z, h, r, seed, part):
    rng = np.random.default_rng(seed)
    m.add(*G.loft((x, -.1, z), (x, h, z), [(0, r * 1.25), (.06, r * 1.25), (.08, r), (.92, r * .95), (1, r * .9)], n=8, caps=True), 'stone', part)
    m.add(*G.box((x, .1, z), (r * 3, .25, r * 3), G.Ry(seed)), 'stone', part)
    for k in range(3):
        a = rng.uniform(0, 6.28); d = rng.uniform(r * 1.5, r * 3)
        m.add(*G.ellipsoid((x + math.cos(a) * d, .08, z + math.sin(a) * d), (r * .7, r * .4, r * .5), G.Ry(a) @ G.Rz(rng.uniform(-.5, .5)), 8, 6), 'rock', part + 1)


def banner(m, x, z, h, f, seed, part, wind=1.):
    m.add(*G.loft((x, 0, z), (x, h, z), [(0, .05), (1, .04)], n=8), 'wood', part)
    m.add(*G.ellipsoid((x, h + .06, z), (.08, .08, .08), None, 8, 6), 'gold', part)
    nu, nv = 9, 8; Gd = np.zeros((nv, nu, 3))
    for j in range(nv):
        for i in range(nu):
            u, v = i / (nu - 1), j / (nv - 1)
            Gd[j, i] = (x + u * 1.1 * wind, h - .15 - v * 1.7, z + .18 * math.sin(f * .3 + u * 4 + seed) * u + .05 * math.sin(f * .5 + v * 3) * u)
    m.add(*G.sheet(Gd), 'banner', part + 1)


def set_pieces(f, layout=None):
    m = Mesh(); layout = layout or LAYOUT
    for i, (k, x, z, *a) in enumerate(layout):
        if k == 'p': pillar(m, x, z, a[0], a[1], i, 200 + 2 * i)
        elif k == 'b': banner(m, x, z, a[0], f, i, 200 + 2 * i)
    return m


LAYOUT = [('p', -4.5, 6, 3.2, .38), ('p', 5, 9, 2.1, .42), ('p', -7, 14, 4.2, .45), ('p', 8, 18, 3.6, .5), ('b', 3.2, 4, 3.4),
          ('b', -3.6, 11, 3.8), ('p', -3, -6, 2.6, .4), ('p', 4.5, -9, 3.8, .45), ('b', -5, -4, 3.5), ('p', 9, 2, 1.4, .4), ('p', -9, 0, 2.9, .45)]


def backdrop(cam, f, light_col='#ffb070', shadow=None, fogc='#7a2a34'):
    """sky + ground for a camera -> float RGB (1x)"""
    sky = G.sample_pano(cam, pano(), step=2, el_range=(EL0, EL1))
    g, gb = ground_tex()
    gr, gm, dist = G.ground(cam, g, extent=40., step=2, blur_tex=gb)
    gr = gr * rgb(light_col) * 1.25
    if shadow is not None: gr = gr * (1 - .62 * shadow[..., None])
    fog = np.clip((dist - 8) / 34, 0, 1)[..., None] ** 1.1
    gr = gr * (1 - fog) + rgb(fogc) * fog
    return sky * (1 - gm[..., None]) + gr * gm[..., None]
