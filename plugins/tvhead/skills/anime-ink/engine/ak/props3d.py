"""3-D sets and characters besides the fighters: textured quads with depth occlusion, the streamer in his chair, the
night room, Klip the mascot, phones, film-strip cells, the map table, sea and night sky."""
import math
import numpy as np, cv2
import ak
from .core import rgb, f32, fbm, ramp, smooth, Cel, rect
from . import g3d as G
from .g3d import M, Mesh, Rx, Ry, Rz, unit
from . import hero3d as Hh
from .bg import plate

D = math.pi / 180


# ------------------------------------------------------------------ textured quads
def quad(cam, C, img, lit=1.):
    """C = 4 world corners (tl, tr, br, bl) -> (premult RGBA layer, depth) or None"""
    C = np.asarray(C, float); P = cam.proj(C)
    if (P[:, 2] < .05).any(): return None
    h, w = img.shape[:2]
    a = img[..., 3] if img.shape[2] == 4 else np.ones((h, w), f32)
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]]); Hm = cv2.getPerspectiveTransform(src, np.float32(P[:, :2]))
    L = cv2.warpPerspective(np.dstack([img[..., :3] * a[..., None] * lit, a]).astype(f32), Hm, (cam.w, cam.h), flags=cv2.INTER_LINEAR)
    x0, y0 = np.clip(np.floor(P[:, :2].min(0)).astype(int), 0, [cam.w, cam.h]); x1, y1 = np.clip(np.ceil(P[:, :2].max(0)).astype(int) + 1, 0, [cam.w, cam.h])
    zq = np.full((cam.h, cam.w), 1e5, f32)
    if x1 <= x0 or y1 <= y0: return None
    y, x = np.mgrid[y0:y1, x0:x1].astype(f32)
    d = ((x + .5 - cam.cx) / cam.foc)[..., None] * cam.r + (-(y + .5 - cam.cy) / cam.foc)[..., None] * cam.u + cam.f
    n = unit(np.cross(C[1] - C[0], C[3] - C[0])); dn = d @ n
    t = np.where(np.abs(dn) > 1e-6, ((C[0] - cam.e) @ n) / np.where(np.abs(dn) > 1e-6, dn, 1), 1e5)
    zq[y0:y1, x0:x1] = np.where(t > 0, t, 1e5)
    return L, zq


def rectC(c, right, up, w, h):
    c, r, u = np.asarray(c, float), unit(right) * w / 2, unit(up) * h / 2
    return [c - r + u, c + r + u, c + r - u, c - r - u]


def compose(im, L, z, quads):
    """backdrop im, scene layer L with depth z, quads [(layer, depth)] -> image with mutual occlusion"""
    occ = np.zeros(z.shape, f32)
    for Q, zq in sorted([q for q in quads if q is not None], key=lambda q: -float(np.min(q[1]))):
        vis = (zq < z).astype(f32)[..., None]; a = Q[..., 3:4] * vis
        im = im * (1 - a) + Q[..., :3] * vis
        occ = np.maximum(occ, a[..., 0])
    return im * (1 - L[..., 3:4] * (1 - occ[..., None])) + L[..., :3] * (1 - occ[..., None])


def torus(c, R, r, Rm=None, n=36, m=8):
    Rm = np.eye(3) if Rm is None else Rm
    u = np.linspace(0, 2 * math.pi, n, endpoint=False); v = np.linspace(0, 2 * math.pi, m, endpoint=False)
    U, Vv = np.meshgrid(u, v, indexing='ij')
    P = np.stack([(R + r * np.cos(Vv)) * np.cos(U), r * np.sin(Vv), (R + r * np.cos(Vv)) * np.sin(U)], -1).reshape(-1, 3)
    V = P @ Rm.T + np.asarray(c, float)
    T = []
    for i in range(n):
        for j in range(m):
            a, b, cc, d = i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m
            T += [(a, d, b), (b, d, cc)]
    return V, np.array(T, np.int32)


# ------------------------------------------------------------------ materials
ROOM = dict(floor=M('#2a2438', '#15121f', '#0b0912'), wall=M('#1e2238', '#10121f', '#090a12'), desk=M('#3a2c2a', '#1c1416', '#0e0a0c'),
            dark=M('#2a2836', '#14121c', '#0a0810', hi='#8a90b0', kind='metal'), bezel=M('#1a1822', '#0c0b10', '#050408', hi='#6a7090', kind='metal'),
            cyan=M('#7ff0ff', '#7ff0ff', kind='emit'), orange=M('#ffa040', '#ffa040', kind='emit'), red=M('#e8343a', '#8a1020', '#4a0a12'),
            key=M('#3a3848', '#1c1a26'), shelf=M('#4a3428', '#241812'), plant=M('#2a6a4a', '#123424'), pot=M('#c8a070', '#6a4a30'),
            book1=M('#c83a3a', '#6a1a1a'), book2=M('#3a6ac8', '#1a326a'), book3=M('#e0b040', '#7a5a14'),
            hood=M('#3a3e58', '#1e2034', '#10111e', back='hood_in'), hood_in=M('#14141e', '#0a0a10'), jeans=M('#2a3450', '#151a2c'),
            skin=M('#e9c4a6', '#b27e6c', '#6a4038', kind='skin'), eye=M('#1a1020', '#1a1020', kind='flat'), white=M('#fff8f0', '#e8ddd0', kind='flat'), hair=M('#2a1a20', '#120a10', '#060306', hi='#6a4a5a', kind='metal'),
            shoe=M('#e8e4f0', '#9a96b0'), phones=M('#1a1a24', '#0b0b10', '#050508', hi='#8088aa', kind='metal'),
            chair=M('#1e1a28', '#0e0c14', '#06050a', hi='#5a5070', kind='metal'), chairred=M('#d8242e', '#7a0e18'))
KLM = dict(body=M('#ff4a4e', '#b01a2a', '#6a0a18', hi='#ffb0a0', kind='skin'), face=M('#ffd24a', '#e09a1c', '#9a5a08', kind='cel'),
           eye=M('#120c14', '#120c14', kind='flat'), glint=M('#ffffff', '#ffffff', kind='emit'), leg=M('#ff8a2a', '#b4500c'),
           shoe=M('#2a2232', '#140f1a'), stripeW=M('#f6ead2', '#a89c88'), stripeK=M('#1a1420', '#0b080e'),
           steel=M('#eef3ff', '#8a95b8', '#3a4262', hi='#ffffff', kind='metal'), grip=M('#ffc23a', '#b0700e'),
           mouth=M('#5a0a14', '#2a0408', kind='flat'), cheek=M('#ff8a8a', '#ff8a8a', kind='flat'))
PH = dict(body=M('#22202c', '#100f16', '#07060a', hi='#9aa0c0', kind='metal'), gold=M('#ffcf4a', '#b0700e', '#6a3c06', hi='#fff6d0', kind='metal'),
          tape=M('#2a2442', '#16122a', '#0b0916'), stone=M('#5a4a58', '#2a2230', '#140f18', kind='metal'), teal=M('#5ff0e6', '#5ff0e6', kind='emit'),
          tealD=M('#2aa8a0', '#145a56'), red=M('#e8343a', '#8a1020', '#4a0a12'), green=M('#4ad36a', '#1e7a34'), base=M('#3a2a24', '#1c1210', '#0c0806', hi='#a07a5a', kind='metal'))


# ------------------------------------------------------------------ streamer
SIT = dict(root=(0, -.44, 0), pel=(0, -8, 0), sp=(0, 14, 0), hd=(0, 8, 0), aR=(55, 18, 0, 70), aL=(55, 18, 0, 70),
           lR=(88, 6, 92, 0), lL=(84, 8, 96, 0), wp=(-60, 0))


def streamer(pos=(0, 0, 0), heading=0., f=0, nod=0., type_=1., part0=300, eyes=None):
    p = dict(Hh.BASE); p.update(SIT)
    p = Hh.add(p, hd=(6 * math.sin(f * .05), 18 * nod, 4 * nod), sp=(0, 4 * nod, 0),
               aR=(0, 0, 0, 4 * math.sin(f * .9) * type_), aL=(0, 0, 0, 4 * math.sin(f * .9 + 2) * type_))
    J = Hh.skel(p, pos, heading)
    m = Mesh(); Rc, Rh = J['Rc'], J['Rh']; fwd = Rc @ [0, 0, 1.]; up = Rc @ [0, 1., 0]; side = Rc @ [1., 0, 0]
    pid = lambda k: part0 + k
    for sd, sg in (('R', 1), ('L', -1)):
        m.add(*G.loft(J['hip' + sd], J['knee' + sd], [(0, .09), (1, .065)], ref=fwd), 'jeans', pid(1))
        m.add(*G.loft(J['knee' + sd], J['ank' + sd], [(0, .062), (1, .048)], ref=fwd), 'jeans', pid(1))
        m.add(*G.loft(J['ank' + sd] + (0, -.03, 0), J['toe' + sd] + (0, -.02, 0), [(0, .06), (.7, .055), (1, .04)], sx=1.2, sy=.75, ref=(0, 1, 0)), 'shoe', pid(2))
        m.add(*G.loft(J['sh' + sd], J['elb' + sd], [(0, .075), (1, .06)], ref=fwd), 'hood', pid(3))
        m.add(*G.loft(J['elb' + sd], J['hand' + sd], [(0, .06), (.8, .052), (1, .045)], ref=fwd), 'hood', pid(3))
        m.add(*G.ellipsoid(J['hand' + sd] + unit(J['hand' + sd] - J['elb' + sd]) * .04, (.045, .05, .03), J['Rf' + sd], 10, 8), 'skin', pid(4))
    m.add(*G.ellipsoid(J['pel'], (.17, .12, .13), J['Rp'], 14, 10), 'jeans', pid(5))
    m.add(*G.loft(J['pel'] + up * .02, J['neck'] - up * .02, [(0, .17), (.4, .19), (.8, .2), (1, .12)], sx=1, sy=.75, ref=fwd), 'hood', pid(6))
    m.add(*torus(J['neck'] - up * .01 - fwd * .02, .1, .05, Rc, 20, 8), 'hood', pid(7))           # bunched hood
    m.add(*G.ellipsoid(J['neck'] - fwd * .11 - up * .06, (.13, .1, .06), Rc, 12, 8), 'hood', pid(7))
    m.add(*G.loft(J['waist'] + fwd * .14 - up * .1, J['waist'] + fwd * .15 + up * .05, [(0, .09), (1, .09)], sx=1, sy=.25, ref=fwd, n=10), 'hood', pid(8))  # pocket
    hd = J['head']; hu = Rh @ [0, 1., 0]; hf = Rh @ [0, 0, 1.]; hs = Rh @ [1., 0, 0]
    m.add(*G.loft(J['neck'], hd - hu * .05, [(0, .055), (1, .05)], ref=fwd), 'skin', pid(9))
    m.add(*G.ellipsoid(hd, (.095, .115, .105), Rh, 16, 12), 'skin', pid(10))
    for sg in (1, -1): m.add(*G.ellipsoid(hd + hs * sg * .095, (.02, .035, .025), Rh, 8, 6), 'skin', pid(10))
    op = (1 - min(1, nod)) if eyes is None else eyes
    m.add(*G.ellipsoid(hd + hf * .098 - hu * .008, (.012, .018, .014), Rh, 8, 6), 'skin', pid(10))
    for sg in (1, -1):
        e = hd + hf * .092 + hs * sg * .04 + hu * .012
        if op > .25:
            m.add(*G.ellipsoid(e, (.02, .017 * op, .008), Rh, 10, 6), 'white', pid(14))
            m.add(*G.ellipsoid(e + hf * .006 - hu * .002 * (1 - op), (.0095, .012 * op, .004), Rh, 8, 6), 'eye', pid(14))
            m.add(*G.ellipsoid(e + hf * .009 + hu * .004 + hs * .004, (.003, .004, .002), Rh, 6, 4), 'white', pid(14))
        else: m.add(*G.box(e - hu * .004, (.04, .005, .01), Rh @ Rz(sg * .12)), 'eye', pid(14))
        m.add(*G.box(e + hu * (.035 - .01 * (1 - op)), (.045, .009, .012), Rh @ Rz(-sg * (.1 + .15 * (1 - op)))), 'hair', pid(14))
    m.add(*G.box(hd + hf * .095 - hu * .055, (.03, .006, .01), Rh), 'eye', pid(14))
    m.add(*G.ellipsoid(hd + hu * .03 - hf * .01, (.108, .11, .118), Rh, 18, 12, cut=lambda L: ~((L[:, 2] > .55) & (L[:, 1] < .45))), 'hair', pid(11))
    rng = np.random.default_rng(5)
    for k in range(9):                                       # spiky tufts
        a = -1.2 + k * .3; d = Rh @ [math.sin(a) * .6, .55 + .3 * math.cos(a * 1.3), -math.cos(a) * .75]
        b0 = hd + hu * .03 + d * .09
        m.add(*G.loft(b0, b0 + unit(d + hu * .3 - hf * .25) * (.07 + .02 * rng.random()), [(0, .035), (1, .002)], n=6, caps=False), 'hair', pid(11))
    band = [hd + Rh @ [math.cos(a) * .135, math.sin(a) * .14 + .01, -.005] for a in np.linspace(0, math.pi, 12)]
    for a0, a1 in zip(band, band[1:]): m.add(*G.loft(a0, a1, [(0, .016), (1, .016)], n=8, caps=False), 'phones', pid(12))
    for sg in (1, -1):
        c0 = hd + hs * sg * .125
        m.add(*G.ellipsoid(c0, (.035, .06, .055), Rh, 12, 10), 'phones', pid(12))
        m.add(*G.ellipsoid(c0 + hs * sg * .03, (.012, .045, .04), Rh, 10, 8), 'chairred', pid(13))
    # chair
    cb = np.asarray(pos, float); Rw = Ry(heading * D); W_ = lambda v: cb + Rw @ np.asarray(v, float)
    m.add(*G.box(W_((0, .47, .02)), (.52, .09, .5), Rw), 'chair', pid(20))
    m.add(*G.box(W_((0, .95, -.25)), (.5, .85, .1), Rw @ Rx(-.12)), 'chair', pid(21))
    for sx in (-1, 1): m.add(*G.box(W_((sx * .17, .95, -.31)), (.07, .8, .02), Rw @ Rx(-.12)), 'chairred', pid(22))
    m.add(*G.box(W_((0, 1.42, -.31)), (.32, .16, .12), Rw @ Rx(-.12)), 'chair', pid(21))
    for sx in (-1, 1):
        m.add(*G.box(W_((sx * .3, .66, .02)), (.06, .05, .36), Rw), 'chair', pid(23)); m.add(*G.box(W_((sx * .3, .56, .1)), (.04, .2, .04), Rw), 'chair', pid(23))
    m.add(*G.loft(W_((0, .1, 0)), W_((0, .43, 0)), [(0, .03), (1, .03)], n=8), 'dark', pid(24))
    for k in range(5):
        a = k / 5 * 2 * math.pi; e = W_((math.sin(a) * .3, .07, math.cos(a) * .3))
        m.add(*G.loft(W_((0, .1, 0)), e, [(0, .03), (1, .022)], n=6), 'chair', pid(24)); m.add(*G.ellipsoid(e - (0, .035, 0), (.03,) * 3, None, 8, 6), 'dark', pid(24))
    return m, J


# ------------------------------------------------------------------ room (streamer faces +z, desk/monitors ahead)
def room(f, monitor_tilt=0.):
    m = Mesh()
    m.add(*G.box((0, -.05, .5), (6, .1, 6)), 'floor', 400)
    m.add(*G.box((0, 1.6, 1.55), (6, 3.2, .1)), 'wall', 401)
    m.add(*G.box((-2.2, 1.6, .2), (.1, 3.2, 4)), 'wall', 402)
    m.add(*G.box((0, .74, .7), (1.9, .05, .75)), 'desk', 403)
    m.add(*G.box((-1.6, .37, 1.2), (.5, .74, .4)), 'desk', 403)
    for sx in (-1, 1):
        for sz in (.38, 1.02): m.add(*G.box((sx * .9, .37, sz), (.05, .72, .05)), 'dark', 404)
    m.add(*G.box((0, .78, .5), (.46, .025, .15)), 'key', 405)
    for i in range(14):
        for j in range(4): m.add(*G.box((-.2 + i * .03, .795, .45 + j * .03), (.024, .012, .024)), 'dark', 405)
    m.add(*G.ellipsoid((.33, .785, .52), (.032, .018, .05), None, 10, 6), 'dark', 406)
    for k, (cx, yaw) in enumerate(((-.0, 0), (.62, -28))):    # monitors: bezel + stand (screen = textured quad)
        R = Ry(yaw * D) @ Rx(monitor_tilt); c = np.array([cx, 1.12, .92])
        w, h = (.86, .5) if k == 0 else (.42, .62)
        m.add(*G.box(c + R @ [0, 0, .03], (w + .04, h + .04, .03), R), 'bezel', 407 + k)
        m.add(*G.box(c + R @ [0, -h / 2 - .14, .06], (.05, .3, .04), R), 'bezel', 407 + k)
        m.add(*G.box(np.array([cx, .775, .98]), (.25, .02, .16), R), 'bezel', 407 + k)
    m.add(*G.box((0, 2.35, 1.49), (5.5, .035, .02)), 'cyan', 410)
    m.add(*G.box((-2.14, .3, .2), (.02, .035, 3.6)), 'orange', 411)
    for k in range(3):                                         # shelf with books + plant
        m.add(*G.box((-2.05, 1.2 + k * .45, .9), (.25, .03, .9)), 'shelf', 412)
        for b in range(7):
            m.add(*G.box((-2.05, 1.32 + k * .45, .55 + b * .1), (.18, .2 + .04 * math.sin(b * 3 + k), .07)), ('book1', 'book2', 'book3')[(b + k) % 3], 413)
    m.add(*G.loft((-.8, .765, 1.15), (-.8, 1.25, 1.15), [(0, .015), (1, .015)], n=8), 'dark', 414)
    m.add(*G.loft((-.8, 1.32, 1.12), (-.8, 1.2, 1.05), [(0, .03), (1, .09)], n=12, caps=False), 'dark', 414)
    m.add(*G.ellipsoid((-.8, 1.2, 1.05), (.07, .02, .07), None, 12, 6), 'orange', 415)
    m.add(*G.ellipsoid((-.8, .77, 1.15), (.09, .02, .09), None, 12, 6), 'dark', 414)
    return m


SCREEN = dict(main=(np.array([0., 1.12, .9]), 0, (.86, .5)), side=(np.array([.62, 1.12, .9]), -28, (.42, .62)))


def screen_quad(cam, which, img, lit=1.):
    c, yaw, (w, h) = SCREEN[which]; R = Ry(yaw * D)
    return quad(cam, rectC(c + R @ [0, 0, -.012], R @ [1., 0, 0], [0, 1., 0], w, h), img, lit)


# ------------------------------------------------------------------ Klip
def klip(pos=(0, 0, 0), heading=0., f=0, s=1., mood='ok', tilt=0., roll=0., squash=0., arm=0., legs=True, open_=0., walk=0., part0=500, scissors=0.):
    """mascot ~ .62 m tall card body; pos = feet centre (legs) or body centre (no legs)"""
    m = Mesh(); R = Ry(heading * D) @ Rz(roll) @ Rx(tilt); o = np.asarray(pos, float)
    sq = 1 + squash; sx, sy = s / sq ** .5, s * sq
    W_ = lambda v: o + R @ (np.asarray(v, float) * [sx, sy, s])
    by = .55 if legs else 0.
    m.add(*G.box(W_((0, by, 0)), (.46 * sx, .5 * sy, .13 * s), R), 'body', part0)
    for ex in (-1, 1):
        for ey in (-1, 1): m.add(*G.loft(W_((ex * .21, by + ey * .23, -.06)), W_((ex * .21, by + ey * .23, .06)), [(0, .025 * s), (1, .025 * s)], n=10), 'body', part0)
    m.add(*G.box(W_((0, by - .02, .066)), (.36 * sx, .3 * sy, .01 * s), R), 'face', part0 + 1)
    blink = (f % 70) < 3 and mood != 'fierce'
    for ex in (-1, 1):
        e = W_((ex * .085, by + .01, .075))
        if blink: m.add(*G.box(e, (.06 * s, .01 * s, .01 * s), R), 'eye', part0 + 2)
        else:
            m.add(*G.ellipsoid(e, (.032 * s, (.05 if mood != 'fierce' else .036) * s, .012 * s), R @ Rz(ex * (.35 if mood == 'fierce' else 0)), 10, 8), 'eye', part0 + 2)
            m.add(*G.ellipsoid(W_((ex * .085 - .01, by + .03, .086)), (.011 * s, .014 * s, .005 * s), R, 8, 6), 'glint', part0 + 3)
        m.add(*G.ellipsoid(W_((ex * .14, by - .07, .074)), (.03 * s, .016 * s, .004 * s), R, 8, 6), 'cheek', part0 + 3)
    mw = .07 if mood in ('joy', 'fierce') else .045
    m.add(*G.ellipsoid(W_((0, by - .085, .074)), (mw * s, (.03 if mood in ('joy', 'fierce') else .012) * s, .006 * s), R, 12, 6, cut=lambda L: L[:, 1] < .2), 'mouth', part0 + 2)
    # clapper bar
    hinge = np.array([-.23, by + .27, 0]); Rb = R @ Rz(.5 * open_ + .06 * math.sin(f * .3))
    for k in range(6):
        c = hinge + [.04 + k * .075, .04, 0]; c = o + Rb @ ((c - hinge) * [sx, sy, s]) + R @ (hinge * [sx, sy, s])
        m.add(*G.box(c, (.075 * sx, .07 * sy, .13 * s), Rb @ Rz(-.0)), 'stripeW' if k % 2 else 'stripeK', part0 + 4)
    # arms
    for sg in (1, -1):
        sh = W_((sg * .24, by + .02, 0))
        wave = arm if sg > 0 else .15 * arm
        a = (-.9 + 2.6 * wave) * sg
        hand = sh + R @ np.array([sg * math.cos(-.9 + 2.4 * wave) * .2, math.sin(-.9 + 2.4 * wave) * .2 + .03 * math.sin(f * .6) * wave, .04]) * s
        m.add(*G.loft(sh, hand, [(0, .026 * s), (1, .022 * s)], n=8, bend=(R @ [0, 1., 0], .03 * s)), 'leg', part0 + 5)
        m.add(*G.ellipsoid(hand, (.042 * s,) * 3, None, 10, 8), 'body', part0 + 5)
        if sg > 0 and scissors > 0:
            for k, ang in enumerate((-.25 * scissors, .25 * scissors)):
                Rs_ = R @ Rz(.6 + ang) @ Rx(.0)
                m.add(*torus(hand + Rs_ @ [-.05 * s, -.02 * s * (1 - 2 * k), 0], .03 * s, .009 * s, Rs_ @ Rx(math.pi / 2), 16, 6), 'grip', part0 + 6)
                m.add(*G.loft(hand, hand + Rs_ @ [.32 * s, .0, .01 * (1 - 2 * k)], [(0, .022 * s), (.8, .016 * s), (1, .002 * s)], sx=1, sy=.25, n=8), 'steel', part0 + 7)
    if legs:
        for sg in (1, -1):
            sw = .25 * math.sin(walk * 2 * math.pi + (0 if sg > 0 else math.pi))
            hip = W_((sg * .1, by - .25, 0)); ft = hip + R @ np.array([0, -.27, .12 * sw]) * s
            m.add(*G.loft(hip, ft, [(0, .03 * s), (1, .026 * s)], n=8), 'leg', part0 + 8)
            m.add(*G.ellipsoid(ft + R @ [0, -.01, .035] * s, (.05 * s, .035 * s, .075 * s), R, 10, 8), 'shoe', part0 + 9)
    return m


def klip_face_px(cam, pos, heading=0., s=1., legs=True):
    R = Ry(heading * D); by = .55 if legs else 0.
    return cam.px(np.asarray(pos, float) + R @ (np.array([0, by, 0]) * s))


# ------------------------------------------------------------------ phone
def phone(c, R, w=.36, h=.64, part=600):
    m = Mesh(); c = np.asarray(c, float)
    m.add(*G.box(c, (w + .03, h + .03, .03), R), 'body', part)
    m.add(*G.box(c + R @ [w / 2 + .018, .1, 0], (.008, .08, .012), R), 'gold', part)
    m.add(*G.ellipsoid(c + R @ [0, h / 2 - .02, .016], (.03, .008, .003), R, 8, 6), 'body', part)
    return m


def phone_screen(cam, c, R, img, w=.36, h=.64, lit=1.):
    c = np.asarray(c, float)
    return quad(cam, rectC(c + R @ [0, 0, .0165], R @ [-1., 0, 0], R @ [0, 1., 0], w, h), img, lit)


# ------------------------------------------------------------------ textures / plates
def night_pano():
    def mk():
        h, w = 1024, 4096; y, x = np.mgrid[0:h, 0:w].astype(f32); el = 70 - y / h * 90
        g = ramp(np.clip((el + 20) / 90, 0, 1), [(0, '#0a0f24'), (.25, '#1a2450'), (.4, '#141a3a'), (1, '#05060f')])
        r = np.random.default_rng(1); sx, sy = r.integers(0, w, 1600), r.integers(0, h * 2 // 3, 1600)
        st = np.zeros((h, w), f32); st[sy, sx] = r.uniform(.3, 1., 1600); st = cv2.GaussianBlur(st, (0, 0), .8) * 4
        return g + st[..., None] * rgb('#cfe0ff')
    return plate('night_pano', mk)


def sea_tex():
    def mk():
        n = 2048; a = fbm(n, n, scales=(200, 60, 18), seed=21); b = fbm(n, n // 6, scales=(40, 12), seed=22)
        b = cv2.resize(b, (n, n))
        g = ramp(np.clip(a * .5 + .5, 0, 1), [(0, '#08102a'), (.5, '#122050'), (1, '#1e3470')])
        crest = (np.abs(b) < .03).astype(f32) * smooth(.0, .3, a)
        return g + crest[..., None] * rgb('#9cc4ff') * .9
    t = plate('sea_tex', mk); tb = plate('sea_tex_b', lambda: cv2.GaussianBlur(t, (0, 0), 5))
    return t, tb


def sea_backdrop(cam, f, fogc='#0d1534'):
    sky = G.sample_pano(cam, night_pano(), step=2, el_range=(-20., 70.))
    t, tb = sea_tex()
    off = np.roll(t, int(f * 3) % t.shape[1], 1); offb = np.roll(tb, int(f * 3) % t.shape[1], 1)
    gr, gm, dist = G.ground(cam, off, extent=40., step=2, blur_tex=offb)
    fog = np.clip((dist - 6) / 30, 0, 1)[..., None]
    gr = gr * (1 - fog) + rgb(fogc) * fog
    return sky * (1 - gm[..., None]) + gr * gm[..., None]


def cell_img(label, gold=False, w=360, h=300):
    c = Cel(w, h); c.fill(rect(0, 0, w, h), '#16122a')
    for j in range(8):
        c.fill(rect(j * 45 + 8, 10, j * 45 + 30, 26, 4), '#05040a'); c.fill(rect(j * 45 + 8, h - 26, j * 45 + 30, h - 10, 4), '#05040a')
    c.fill(rect(14, 40, w - 14, h - 40, 10), '#ffc23a' if gold else '#2a2442')
    L = c.layer(); img = L[..., :3] + (1 - L[..., 3:4]) * 0
    from . import text as T
    from .core import over
    img = over(img, T.text(label, w / 2, h / 2, 46 if not gold else 90, '#0b0810' if gold else '#8b86a8', 'mono', w=w, h=h))
    return img.astype(f32)
