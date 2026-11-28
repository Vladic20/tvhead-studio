"""Anime cel hands for inserts (hand signs, reaching, fists, pinches): a small 3-D finger skeleton (flex/spread per
joint) projected orthographically, drawn as inked tubes with a hard cel shade on the side away from the key light,
palm plate, knuckle creases, nails on the back side, and a sleeve cuff.  Original, code-drawn."""
import math
import numpy as np
from .core import Cel, spl, mixc
from . import fx

INK = '#22101a'
SKIN = dict(skin='#f6d8c4', skin_sh='#c98e8c', skin_deep='#94606e', nail='#ffe6dc', sleeve='#16141e', sleeve_sh='#0a0910')
KN = np.array([(33, -100, 0), (11, -106, 0), (-11, -102, 0), (-33, -92, 0)], float)      # index, middle, ring, pinky
LEN = [(44, 28, 22), (48, 30, 24), (44, 28, 22), (34, 22, 18), (36, 30, 26)]
WID = [22, 23, 21, 18, 25]
P_ = dict(
    open=dict(fl=[(8, 8, 4)] * 4 + [(10, 6, 4)], sp=[10, 2, -6, -14, 46]),
    reach=dict(fl=[(16, 22, 12), (20, 24, 14), (24, 28, 16), (28, 30, 18), (20, 10, 6)], sp=[8, 2, -4, -10, 36]),
    sign=dict(fl=[(0, 0, 0), (0, 0, 0), (88, 104, 70), (88, 104, 70), (60, 30, 20)], sp=[3, -3, -4, -8, 12]),
    fist=dict(fl=[(86, 100, 66)] * 4 + [(70, 30, 20)], sp=[3, 0, -3, -6, 6]),
    point=dict(fl=[(0, 0, 0), (86, 100, 66), (86, 100, 66), (86, 100, 66), (60, 30, 20)], sp=[2, 0, -3, -6, 10]),
    pinch=dict(fl=[(34, 46, 26), (40, 50, 30), (50, 60, 34), (56, 64, 36), (34, 20, 10)], sp=[6, 0, -6, -12, 30]),
    claw=dict(fl=[(30, 64, 56)] * 4 + [(26, 30, 30)], sp=[14, 4, -6, -18, 50]),
    flat=dict(fl=[(0, 0, 0)] * 4 + [(6, 0, 0)], sp=[1, 0, -1, -2, 14]))


def pose(a, b=None, t=0.):
    A = P_[a] if isinstance(a, str) else a
    if b is None: return A
    B = P_[b] if isinstance(b, str) else b
    return dict(fl=[tuple(x + (y - x) * t for x, y in zip(p, q)) for p, q in zip(A['fl'], B['fl'])],
                sp=[x + (y - x) * t for x, y in zip(A['sp'], B['sp'])])


def _R(yaw, pitch, roll):
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry


def skeleton(ps):
    """-> list of 5 chains (index..pinky, thumb) of 4 joints in hand-local units (wrist at 0, fingers up = -y, palm +z)"""
    ch = []
    for k in range(4):
        phi = math.radians(ps['sp'][k]); u0 = np.array([math.sin(phi), -math.cos(phi), 0.]); P = [KN[k]]; th = 0.
        for j in range(3):
            th += math.radians(ps['fl'][k][j]); d = u0 * math.cos(th) + np.array([0, 0, 1.]) * math.sin(th)
            P.append(P[-1] + d * LEN[k][j])
        ch.append(np.array(P))
    ab = math.radians(ps['sp'][4]); d0 = np.array([math.sin(ab), -math.cos(ab), .25]); d0 /= np.linalg.norm(d0)
    P = [np.array([34., -22, 8])]; th = 0.
    for j in range(3):
        th += math.radians(ps['fl'][4][j]); d = d0 * math.cos(th) + np.array([-.6, -.1, .8]) * math.sin(th); d /= np.linalg.norm(d)
        P.append(P[-1] + d * LEN[4][j])
    ch.append(np.array(P))
    return ch


def hand(c, cx, cy, sc, ps='open', yaw=0., pitch=0., roll=0., side=1, pal=SKIN, sleeve=True, light=(-.6, -.5, .6), lw=1.,
         rim=None, rim_a=.9):
    """draw onto Cel c.  (cx, cy) = wrist, sc = px per 100 units (palm ~ 100 tall).  side=-1 mirrors (left hand)."""
    ps = pose(ps) if isinstance(ps, str) else ps
    R = _R(yaw, pitch, roll); k = sc / 100.; Lv = np.asarray(light, float); Lv /= np.linalg.norm(Lv)
    M = np.diag([side, 1, 1.])
    def pr(P):
        Q = (np.atleast_2d(P) @ M.T) @ R.T
        return np.c_[cx + Q[:, 0] * k, cy + Q[:, 1] * k], Q[:, 2]
    ink = 3.2 * lw * max(1., k * .9)
    nrm = R @ (M @ np.array([0, 0, 1.])) * (1 if side > 0 else -1)
    palm_front = nrm[2] > 0
    items = []
    palm3 = np.array([(-36, 6, -4), (-42, -88, 0), (-14, -104, 0), (12, -108, 0), (36, -102, 0), (46, -60, 4), (52, -24, 8), (38, 6, -4)])
    p2, z = pr(palm3); items.append((z.mean() - (3 if not palm_front else 0), 'palm', p2))
    for i, C in enumerate(skeleton(ps)):
        p2, z = pr(C); items.append((z[1:].mean() + (2 if i == 4 else 0), i, p2))
    if sleeve:
        sl3 = np.array([(-50, 4, -6), (52, 4, -6), (62, 260, -6), (-62, 260, -6)]); p2, z = pr(sl3)
        c.fill(p2, pal['sleeve']); fx.outline(c, p2, ink, INK, 9)
        cuff = np.array([(-48, 2, -4), (50, 2, -4), (52, 26, -4), (-50, 26, -4)]); q2, _ = pr(cuff)
        c.fill(q2, pal['sleeve_sh'], .6)
    l2 = np.array([Lv[0], Lv[1]]); l2 /= np.linalg.norm(l2) + 1e-6
    for _, kind, p2 in sorted(items, key=lambda t: t[0]):
        if kind == 'palm':
            lit = float(nrm @ Lv)
            col = pal['skin'] if lit > -.15 else pal['skin_sh']
            P = spl(p2, True, n=6); c.fill(P, col)
            if lit > -.15:                                   # cel shade band on the far side of the palm
                mid = P.mean(0); sh = P[((P - mid) @ -l2) > 8]
                if len(sh) > 3: c.fill(np.vstack([sh, mid - l2 * 6 * k]), pal['skin_sh'], .9)
            fx.outline(c, P, ink, INK, 3)
            if palm_front:
                for a, b in ((.25, .7), (.4, .85)):
                    q = p2[1] + (p2[5] - p2[1]) * a; r_ = p2[1] + (p2[6] - p2[1]) * b
                    c.line(spl(np.array([q, (q + r_) / 2 + (0, 6 * k), r_]), n=6), 1.6 * lw * k ** .5, INK, taper=(.6, .6), a=.55)
            continue
        i = kind; wd = [WID[i] * k * s for s in (1., .92, .84)]
        for j in range(3): c.stroke(p2[j:j + 2], wd[j] + 2 * ink, INK)
        for j in range(3): c.stroke(p2[j:j + 2], wd[j], pal['skin'])
        for j in range(3):                                   # shade along the side away from the light
            d = p2[j + 1] - p2[j]; n_ = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-6)
            if n_ @ l2 > 0: n_ = -n_
            off = n_ * wd[j] * .26
            c.stroke(p2[j:j + 2] + off, wd[j] * .46, pal['skin_sh'])
        for j in (1, 2):                                     # knuckle creases
            d = p2[j + 1] - p2[j - 1]; n_ = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-6)
            c.line(np.array([p2[j] - n_ * wd[j] * .3, p2[j] + n_ * wd[j] * .22]), 1.5 * lw * k ** .5, INK, taper=(.4, .4), a=.7)
        if not palm_front:
            d = p2[3] - p2[2]; dl = np.linalg.norm(d) + 1e-6; u = d / dl; n_ = np.array([-u[1], u[0]])
            tip = p2[3] - u * wd[2] * .1
            nail = np.array([tip - n_ * wd[2] * .3, tip + n_ * wd[2] * .3, tip - u * wd[2] * .7 + n_ * wd[2] * .28, tip - u * wd[2] * .7 - n_ * wd[2] * .28])
            c.fill(nail, pal['nail'], .9); fx.outline(c, nail, 1.2 * lw, INK, 4)
        if rim:
            for j in range(3):
                d = p2[j + 1] - p2[j]; n_ = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-6)
                if n_ @ l2 < 0: n_ = -n_
                c.stroke(p2[j:j + 2] + n_ * wd[j] * .36, max(2., wd[j] * .14), rim, rim_a)
    return c
