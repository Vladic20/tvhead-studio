"""Jointed 2-D rig with clothing.  A pose is a dict of joint angles in degrees (0 = limb hangs straight down,
+ = swings toward the facing side).  figure() draws a cel-shaded, inked, dressed character from a pose."""
import math
import numpy as np, cv2
import ak
from .core import Cel, spl, xf, ellipse, rect, noise, eio, lerp, rgb, f32
from . import fx

INK = '#0b0810'
R = math.radians

POSES = dict(
    stand=dict(lean=3, chest=0, head=0, tw=.8, sa=12, ea=18, sb=-8, eb=12, ha=6, ka=-4, hb=-6, kb=-4, fa=0, fb=0, wr=-10, dy=0, flow=.25),
    ready=dict(lean=34, chest=10, head=-28, tw=.6, sa=-65, ea=35, sb=45, eb=70, ha=72, ka=-105, hb=-30, kb=-65, fa=-10, fb=20, wr=-70, dy=28, flow=.5),
    dash=dict(lean=58, chest=6, head=-42, tw=.5, sa=-115, ea=10, sb=65, eb=45, ha=82, ka=-45, hb=-62, kb=-55, fa=-10, fb=40, wr=-20, dy=10, flow=1.),
    leap=dict(lean=18, chest=12, head=-22, tw=.6, sa=165, ea=25, sb=75, eb=75, ha=105, ka=-125, hb=30, kb=-110, fa=0, fb=30, wr=10, dy=-10, flow=.85),
    wind=dict(lean=8, chest=-16, head=-12, tw=.7, sa=205, ea=35, sb=55, eb=85, ha=42, ka=-32, hb=-32, kb=-22, fa=0, fb=10, wr=40, dy=4, flow=.6),
    follow=dict(lean=42, chest=20, head=4, tw=.6, sa=72, ea=0, sb=-72, eb=40, ha=72, ka=-72, hb=-72, kb=-22, fa=0, fb=30, wr=18, dy=22, flow=.95),
    land=dict(lean=48, chest=10, head=-36, tw=.6, sa=-62, ea=22, sb=82, eb=78, ha=102, ka=-150, hb=-82, kb=-100, fa=0, fb=60, wr=-60, dy=52, flow=.45),
    hero=dict(lean=-4, chest=-6, head=-10, tw=.9, sa=-28, ea=22, sb=16, eb=32, ha=16, ka=-6, hb=-16, kb=-6, fa=0, fb=0, wr=-32, dy=0, flow=.95),
    stagger=dict(lean=-32, chest=-22, head=32, tw=.7, sa=62, ea=42, sb=105, eb=32, ha=32, ka=-22, hb=-22, kb=-12, fa=0, fb=0, wr=60, dy=6, flow=.3),
    walk=dict(lean=10, chest=0, head=-5, tw=.7, sa=22, ea=30, sb=-22, eb=22, ha=22, ka=-12, hb=-22, kb=-32, fa=0, fb=10, wr=-20, dy=0, flow=.3),
)


def pose_lerp(p, q, t):
    return {k: p[k] + (q[k] - p[k]) * t for k in p}


def pose_keys(f, ks, e=eio):
    """ks = [(frame, 'name' or dict), ...] -> interpolated pose"""
    P = lambda v: POSES[v] if isinstance(v, str) else v
    if f <= ks[0][0]: return dict(P(ks[0][1]))
    for (a, pa), (b, pb) in zip(ks, ks[1:]):
        if f <= b: return pose_lerp(P(pa), P(pb), e((f - a) / max(1e-6, b - a)))
    return dict(P(ks[-1][1]))


def breathe(p, f, amt=1.):
    q = dict(p); s = math.sin(f * .18) * amt
    q['chest'] += 2 * s; q['head'] += 1.5 * s; q['sa'] += 2 * s; q['sb'] -= 2 * s; q['dy'] += .8 * s
    return q


HERO = dict(cloak='#1d2446', cloak_sh='#10142c', lining='#ff7a1a', lining_sh='#b4440c', tunic='#2a2840', tunic_sh='#191828',
            pants='#1f1d2e', pants_sh='#131220', leather='#4a2c1c', leather_sh='#2c180e', gold='#ffc23a', gold_sh='#b87a10',
            metal='#9aa2bc', metal_sh='#5a6280', sash='#d8242e', sash_sh='#86101e', skin='#e9c4a6', skin_sh='#b27e6c',
            face='#120c1c', eye='#ffb347', eye_core='#fff6dc', steel='#e4ebf8', steel_sh='#8f9ab8', edge='#ffb347', hood=True, horns=False)
ENEMY = dict(HERO, cloak='#3a0c14', cloak_sh='#1e050a', lining='#6a121c', lining_sh='#3a0a10', tunic='#2a1418', tunic_sh='#160a0c',
             pants='#1c1014', pants_sh='#0e080a', metal='#4a4050', metal_sh='#2a2430', sash='#2a2430', sash_sh='#141018',
             eye='#ff3a2a', eye_core='#ffd0c0', steel='#6a6070', steel_sh='#3a3440', edge='#ff3a2a', hood=False, horns=True)


def _v(a, d): return np.array([d * math.sin(R(a)), math.cos(R(a))])


def joints(p, d=1):
    """joint positions in units (pelvis at 0,0; y down)"""
    J = {}; up = lambda a: np.array([d * math.sin(R(a)), -math.cos(R(a))])
    pel = np.array([0., p['dy']]); J['pel'] = pel
    a1 = p['lean']; J['waist'] = pel + up(a1) * 16; J['chest'] = pel + up(a1) * 34
    a2 = a1 + p['chest']; J['neck'] = J['chest'] + up(a2) * 26
    a3 = a2 + p['head']; J['head'] = J['neck'] + up(a3) * 16; J['ang_head'] = a3; J['ang_chest'] = a2; J['ang_lean'] = a1
    perp = np.array([math.cos(R(a2)), d * math.sin(R(a2)) * 0]) ; perp = np.array([1., 0.]) if abs(perp[0]) < 1e-3 else perp
    tw = p['tw']; ps = np.array([math.cos(R(a2)) * d, math.sin(R(a2))])
    J['sha'] = J['neck'] + ps * 15 * tw * -1 + up(a2) * -2; J['shb'] = J['neck'] + ps * 15 * tw + up(a2) * -2
    ph = np.array([math.cos(R(a1)) * d, math.sin(R(a1))])
    J['hipa'] = pel + ph * -9 * tw; J['hipb'] = pel + ph * 9 * tw
    for s_ in 'ab':
        sa, ea = p['s' + s_] + a2 * 0 + 0, p['e' + s_]
        J['elb' + s_] = J['sh' + s_] + _v(sa, d) * 29; J['hand' + s_] = J['elb' + s_] + _v(sa + ea, d) * 27
        J['ang_fore' + s_] = sa + ea
        ha, ka = p['h' + s_], p['k' + s_]
        J['knee' + s_] = J['hip' + s_] + _v(ha, d) * 42; J['ank' + s_] = J['knee' + s_] + _v(ha + ka, d) * 40
        fa = p['f' + s_]; J['toe' + s_] = J['ank' + s_] + np.array([d * math.cos(R(fa)), math.sin(R(fa)) * -1]) * 16
    J['blade_ang'] = J['ang_forea'] + p['wr']
    return J


def _limb(c, A, B, wA, wB, col, sh, light, ink_w, seed, bulge=.15, a=1.):
    A, B = np.asarray(A, float), np.asarray(B, float); D = B - A; L = np.hypot(*D) + 1e-6; t = D / L; n = np.array([-t[1], t[0]])
    M = (A + B) / 2; wm = (wA + wB) / 2 * (1 + bulge)
    P = spl(np.array([A - t * wA * .6, A + n * wA, M + n * wm, B + n * wB, B + t * wB * .6, B - n * wB, M - n * wm * .95, A - n * wA]), True, n=5)
    c.fill(P, col, a)
    side = 1 if np.dot(n, light) < 0 else -1
    c.clip(P); c.fill(np.array([A + t * 0, M + n * side * wm * .15, B, B + n * side * wB * 1.6, M + n * side * wm * 1.6, A + n * side * wA * 1.6]), sh, a); c.unclip()
    fx.outline(c, P, ink_w, INK, seed)
    return P


def figure(cx, cy, s, p, f, d=1, pal=HERO, blade=1., glow=1., light=(-.55, -.85), wind=1., rimcol='#ff9a3c', rimamt=.55, scarf=True):
    """draw the dressed figure. (cx,cy) = pelvis on screen, s = px per 100 units. Returns premultiplied RGBA layer."""
    u = s / 100.; J = joints(p, d); lt = np.array([light[0] * d, light[1]])
    T = lambda P: np.asarray(P, float) * u + (cx, cy)
    c = Cel(); iw = max(1.6, 3.2 * u ** .5)
    flow = p['flow'] * wind; back = np.array([-d, 0.])
    # ---- cloak (behind everything)
    top = (J['sha'] + J['shb']) / 2
    hang = np.array([-d * .25, 1.]); stream = np.array([-d, .25])
    dirv = hang * (1 - flow) + stream * flow; dirv /= np.hypot(*dirv)
    nv = np.array([-dirv[1], dirv[0]])
    Lc = 112 - 15 * flow; hem = []
    for i in range(11):
        k = i / 10.; w_ = (k - .5) * (58 + 30 * flow)
        wav = math.sin(f * (.35 + .25 * flow) + i * .9) * (6 + 16 * flow) * wind
        jag = (8 if i % 2 else -4)
        hem.append(top + dirv * (Lc + jag + wav * .4) + nv * (w_ + wav))
    left = [top + nv * -16, top + dirv * 40 + nv * (-30 - 6 * flow + 4 * math.sin(f * .3))]
    right = [top + dirv * 40 + nv * (30 + 6 * flow + 4 * math.sin(f * .3 + 1)), top + nv * 16]
    cl = np.array(left + hem + right); Pc = T(spl(cl, True, corners=tuple(range(2, 13, 2)), n=5))
    lin = T(spl(np.array(left + [h + dirv * 4 + nv * 3 for h in hem] + right), True, n=5))
    c.fill(lin, pal['lining']); fx.outline(c, lin, iw, INK, 2)
    c.fill(Pc, pal['cloak'])
    c.clip(Pc)
    c.fill(T(np.array([top, top + dirv * 30 + nv * 40, hem[-1] + dirv * 10, hem[6]])), pal['cloak_sh'])
    for k in (.25, .5, .75):   # folds
        h = hem[int(k * 10)]; c.line(T(spl(np.array([top + nv * (k - .5) * 20, top + dirv * 50 + nv * (k - .5) * 40, h]), n=8)), iw * 1.1, INK, taper=(.6, .1), seed=int(k * 40), a=.75)
    c.unclip(); fx.outline(c, Pc, iw * 1.3, INK, 3)
    # ---- far side limbs (darker)
    dk = lambda k: pal[k + '_sh']
    _limb(c, T(J['hipb']), T(J['kneeb']), 12.5 * u, 10 * u, dk('pants'), INK, lt, iw, 11)
    _limb(c, T(J['kneeb']), T(J['ankb']), 10 * u, 7.5 * u, dk('leather'), INK, lt, iw, 12)
    _limb(c, T(J['ankb']), T(J['toeb']), 6.5 * u, 4.5 * u, dk('leather'), INK, lt, iw, 13, 0)
    _limb(c, T(J['shb']), T(J['elbb']), 8.5 * u, 7 * u, dk('tunic'), INK, lt, iw, 14)
    _limb(c, T(J['elbb']), T(J['handb']), 7 * u, 6 * u, dk('leather'), INK, lt, iw, 15)
    c.fill(T(ellipse(*J['handb'], 6, 6, 12)), dk('leather')); fx.outline(c, T(ellipse(*J['handb'], 6, 6, 12)), iw, INK, 16)
    # ---- scarf tail
    if scarf:
        ch = [J['neck'] + np.array([-d * 4, 2])]
        for i in range(1, 8):
            k = i / 7.; wv = math.sin(f * .5 - i * .8) * (4 + 12 * k) * (.4 + flow) * wind
            ch.append(ch[-1] + (np.array([-d, .55 - .5 * flow]) / 1.1) * (10 + 3 * flow) + np.array([0, wv * .5]) + np.array([-d * abs(wv) * .1, 0]))
        sc = T(spl(np.array(ch), n=6)); c.line(sc, 11 * u, pal['sash'], taper=(.05, .7), press=.2, tremor=0, seed=17)
        c.line(sc + (0, 3 * u), 4 * u, pal['sash_sh'], taper=(.1, .8), press=.1, tremor=0, seed=18, a=.8)
    # ---- torso (tunic), sash, straps
    perp_c = np.array([math.cos(R(J['ang_chest'])) * d, math.sin(R(J['ang_chest']))])
    perp_l = np.array([math.cos(R(J['ang_lean'])) * d, math.sin(R(J['ang_lean']))])
    tw = p['tw']
    tor = np.array([J['sha'], J['neck'] + perp_c * 0, J['shb'], J['chest'] + perp_c * 13 * tw, J['waist'] + perp_l * 11 * tw,
                    J['hipb'] + perp_l * 3, J['pel'] + np.array([0, 6]), J['hipa'] - perp_l * 3, J['waist'] - perp_l * 11 * tw, J['chest'] - perp_c * 14 * tw])
    Pt = T(spl(tor, True, n=5)); c.fill(Pt, pal['tunic']); c.clip(Pt)
    c.fill(T(np.array([J['neck'], J['shb'] + perp_c * 6, J['hipb'] + perp_l * 8, J['pel'] + np.array([0, 8])])) if lt[0] * d > 0 else
           T(np.array([J['neck'], J['sha'] - perp_c * 6, J['hipa'] - perp_l * 8, J['pel'] + np.array([0, 8])])), pal['tunic_sh'])
    c.line(T(np.array([J['sha'], J['waist'] + perp_l * 10])), 6 * u, pal['leather'], taper=(0, 0), tremor=0)
    c.line(T(np.array([J['sha'], J['waist'] + perp_l * 10])), 1.6 * u, INK, taper=(0, 0), tremor=0, a=.6)
    c.unclip(); fx.outline(c, Pt, iw * 1.2, INK, 20)
    bm = (J['sha'] * .55 + J['waist'] * .45 + perp_l * 4); c.circle(*T([bm])[0], 4 * u, pal['gold']); fx.outline(c, T(ellipse(*bm, 4, 4, 12)), iw * .7, INK, 21)
    sash = np.array([J['waist'] - perp_l * 12 * tw + np.array([0, 2]), J['waist'] + perp_l * 12 * tw + np.array([0, 2]),
                     J['waist'] + perp_l * 12 * tw + np.array([0, 11]), J['waist'] - perp_l * 12 * tw + np.array([0, 11])])
    Ps = T(sash); c.fill(Ps, pal['sash']); c.fill(T(sash[2:].tolist() + [sash[3] + np.array([0, -3]), sash[2] + np.array([0, -3])]), pal['sash_sh']); fx.outline(c, Ps, iw, INK, 22)
    knot = J['waist'] - perp_l * 6 * tw + np.array([0, 7])
    tails = [knot]
    for i in range(1, 5): tails.append(tails[-1] + np.array([-d * (3 + 5 * flow), 7 - 4 * flow]) + np.array([0, math.sin(f * .55 - i) * 3 * wind]))
    c.line(T(spl(np.array(tails), n=6)), 6 * u, pal['sash'], taper=(.1, .5), press=.2, tremor=0, seed=23)
    # ---- near leg
    _limb(c, T(J['hipa']), T(J['kneea']), 13 * u, 10.5 * u, pal['pants'], pal['pants_sh'], lt, iw, 31)
    bt = J['kneea'] + (J['anka'] - J['kneea']) * .15
    _limb(c, T(bt), T(J['anka']), 10.5 * u, 8 * u, pal['leather'], pal['leather_sh'], lt, iw, 32)
    c.line(T(np.array([bt + (J['anka'] - bt) * .05 + np.array([-8, 0]), bt + (J['anka'] - bt) * .05 + np.array([8, 0])])), 3 * u, pal['gold'], taper=(0, 0), tremor=0)
    _limb(c, T(J['anka']), T(J['toea']), 7 * u, 5 * u, pal['leather'], pal['leather_sh'], lt, iw, 33, 0)
    # ---- head (hood or horned helm)
    H_ = J['head']; ah = J['ang_head']; rot = R(ah) * d; HS = 1.25
    if pal['hood']:
        hood = np.array([(0, -22), (-d * 13, -20), (-d * 21, -10), (-d * 26, -26), (-d * 22, 2), (-d * 18, 18), (0, 22), (d * 14, 18), (d * 19, 2), (d * 17, -12), (d * 9, -20)])
        Ph = T(xf(spl(hood, True, corners=(3,), n=6), HS, rot) + H_)
        fx.shape(c, Ph, pal['cloak'], iw * 1.2, INK, 40)
        c.clip(Ph); c.fill(T(xf(np.array([(-d * 30, -30), (-d * 2, -24), (-d * 4, 24), (-d * 30, 24)]), HS, rot) + H_), pal['cloak_sh']); c.unclip()
        op = T(xf(spl(np.array([(d * 4, -13), (d * 15, -8), (d * 17, 6), (d * 10, 16), (d * 1, 12), (-d * 1, 0)]), True, n=6), HS, rot) + H_)
        c.fill(op, pal['lining']); inner = T(xf(spl(np.array([(d * 6, -10), (d * 14, -6), (d * 15, 6), (d * 9, 13), (d * 3, 10), (d * 2, 0)]), True, n=6), HS, rot) + H_)
        c.fill(inner, pal['face']); c.clip(inner)
        c.fill(T(xf(np.array([(d * 2, 4), (d * 16, 3), (d * 14, 12), (d * 8, 16), (d * 2, 12)]), HS, rot) + H_), pal['skin'])
        c.fill(T(xf(np.array([(d * 2, 4), (d * 7, 4), (d * 5, 16), (d * 2, 12)]), HS, rot) + H_), pal['skin_sh'])
        c.unclip(); fx.outline(c, op, iw * .9, INK, 41)
        eyes = [(d * 12, -2, 4.2), (d * 6.5, -2.5, 2.6)]
    else:
        hm = np.array([(0, -18), (-d * 14, -14), (-d * 18, 2), (-d * 12, 18), (d * 8, 18), (d * 17, 6), (d * 15, -10)])
        Ph = T(xf(spl(hm, True, n=6), HS, rot) + H_); fx.shape(c, Ph, pal['metal'], iw * 1.2, INK, 40)
        for sx in (-1, 1):
            hn = np.array([(sx * 6, -14), (sx * 18, -28), (sx * 14, -44), (sx * 22, -26), (sx * 12, -10)])
            fx.shape(c, T(xf(spl(hn, True, corners=(2,), n=5), HS, rot) + H_), '#d8d0c0', iw, INK, 42 + sx)
        c.fill(T(xf(np.array([(d * 2, -4), (d * 17, -4), (d * 16, 2), (d * 2, 2)]), HS, rot) + H_), '#07040a')
        eyes = [(d * 12, -1, 3.6), (d * 6, -1, 2.6)]
    # ---- near arm, pauldron
    _limb(c, T(J['sha']), T(J['elba']), 9 * u, 7.5 * u, pal['tunic'], pal['tunic_sh'], lt, iw, 51)
    _limb(c, T(J['elba']), T(J['handa']), 7.5 * u, 6.5 * u, pal['leather'], pal['leather_sh'], lt, iw, 52)
    gb = J['elba'] + (J['handa'] - J['elba']) * .2
    _limb(c, T(gb - (J['handa'] - J['elba']) * .04), T(gb + (J['handa'] - J['elba']) * .04), 7.2 * u, 7.2 * u, pal['gold'], pal['gold_sh'], lt, iw * .8, 53, 0)
    pa = J['sha'] + (J['elba'] - J['sha']) * .12; av = (J['elba'] - J['sha']); av = av / (np.hypot(*av) + 1e-6); an = np.array([-av[1], av[0]])
    for k, (r0, col) in enumerate(((13, pal['metal']), (10, pal['metal']))):
        o = pa + av * k * 6
        pl = np.array([o - an * r0 - av * 3, o - av * (r0 * .8), o + an * r0 - av * 3, o + an * r0 * .9 + av * 5, o + av * 2, o - an * r0 * .9 + av * 5])
        Pp = T(spl(pl, True, corners=(0, 2), n=5)); c.fill(Pp, col); c.clip(Pp); c.fill(T(pl[[3, 4, 5]].tolist() + [o]), pal['metal_sh']); c.unclip()
        fx.outline(c, Pp, iw, INK, 54 + k); c.line(T(pl[[3, 4, 5]]), 2.2 * u, pal['gold'], taper=(.2, .2), tremor=0)
    # mantle clasp
    c.circle(*T([J['neck'] + np.array([d * 2, 6])])[0], 4.5 * u, pal['gold']); fx.outline(c, T(ellipse(*(J['neck'] + np.array([d * 2, 6])), 4.5, 4.5, 12)), iw * .8, INK, 57)
    fist = T(ellipse(*J['handa'], 6.5, 6, 12)); c.fill(fist, pal['leather']); fx.outline(c, fist, iw, INK, 58)
    L = c.layer()
    # ---- blade
    if blade > 0:
        b = Cel(); ba = J['blade_ang']; bv = _v(ba, d); bn = np.array([-bv[1], bv[0]]); h0 = J['handa']
        hilt = T(np.array([h0 - bv * 9 + bn * 2, h0 + bv * 4 + bn * 2, h0 + bv * 4 - bn * 2, h0 - bv * 9 - bn * 2])); b.fill(hilt, '#140e10')
        gd = T(np.array([h0 + bv * 4 + bn * 7, h0 + bv * 7 + bn * 7, h0 + bv * 7 - bn * 7, h0 + bv * 4 - bn * 7])); b.fill(gd, pal['gold']); fx.outline(b, gd, iw * .7, INK, 60)
        bl = np.array([h0 + bv * 7 + bn * 3, h0 + bv * 50 + bn * 5.5, h0 + bv * 92 + bn * 1, h0 + bv * 50 - bn * 1, h0 + bv * 7 - bn * 2.5])
        Pb = T(spl(bl, True, corners=(0, 2, 4), n=6)); b.fill(Pb, pal['steel']); b.clip(Pb); b.fill(T(bl[[2, 3, 4]].tolist() + [h0 + bv * 7]), pal['steel_sh']); b.unclip()
        fx.outline(b, Pb, iw * .8, INK, 61)
        B = b.layer(); L = L * (1 - B[..., 3:4]) + B
        if glow > 0:
            g = Cel(); g.line(T(spl(bl[[0, 1, 2]], n=8)), 2.2 * u, pal['edge'], taper=(.3, .1), tremor=0); G = g.layer()
            G = G + fx.blur(G, 7 * u) * 2.2 * glow * blade; G = np.clip(G, 0, 1.5); L = L * (1 - np.clip(G[..., 3:4], 0, 1)) + G
    # ---- eyes
    e = Cel()
    for (ex, ey, er) in eyes:
        P0 = T(xf(np.array([(ex, ey)]), HS, rot) + H_)[0]
        e.fill(xf(ellipse(0, 0, er * u * HS, er * .38 * u * HS, 16), 1, rot, *P0), pal['eye_core'])
    E = e.layer(); E = E + fx.blur(E, 4 * u) * 2.4 * glow + fx.blur(E, 14 * u) * 1.2 * glow; E = np.clip(E, 0, 2)
    L = L * (1 - np.clip(E[..., 3:4], 0, 1)) + E
    L = fx.rim(L, lt[0] * 7 * u ** .5, lt[1] * 7 * u ** .5, rimcol, rimamt, .8)
    return L


def lowangle(L, k=.18, cy=None):
    """perspective of a camera looking up: top of the layer gets narrower and farther"""
    h, w = L.shape[:2]; k = float(k)
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]]); dst = np.float32([[w * k, h * k * .3], [w * (1 - k), h * k * .3], [w * (1 + k * .4), h], [-w * k * .4, h]])
    M = cv2.getPerspectiveTransform(src, dst)
    return cv2.warpPerspective(L, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
