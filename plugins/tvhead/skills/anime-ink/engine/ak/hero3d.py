"""3-D dressed characters for g3d: forward-kinematics skeleton, authored key poses, clothing meshes that follow
the motion (cloak, scarf and sash tails lag behind velocity and wind).  Original designs: the hooded Wanderer
and the horned Warden."""
import math
import numpy as np
from . import g3d as G
from .g3d import Rx, Ry, Rz, D, unit, Mesh, M
from .core import eio, lerp

# ------------------------------------------------------------------ palettes
HERO = dict(
    cloak=M('#25305e', '#121735', '#0a0d22', back='lining'), lining=M('#ff7a1a', '#b03e0a', rim=.4),
    hood_in=M('#0d0a16', '#07050c', rim=0), face=M('#1a1424', '#0d0a14', rim=.3), skin=M('#e9c4a6', '#b27e6c', '#6a4038', kind='skin'),
    sclera=M('#fff8ee', '#d8cfc4', kind='flat'),
    eye=M('#fff2c8', '#fff2c8', kind='emit'), eyeg=M('#ffb347', '#ffb347', kind='emit'),
    tunic=M('#34314d', '#1d1b2e', back='tunic_in'), tunic_in=M('#1d1b2e', '#121120'),
    pants=M('#262437', '#151421'), leather=M('#6a3e24', '#3a2012', '#1e0f08', hi='#c08a5a', kind='skin'),
    gold=M('#ffcf4a', '#b0700e', '#6a3c06', hi='#fff6d0', kind='metal'),
    metal=M('#b4bdd6', '#5e6788', '#2c3250', hi='#ffffff', kind='metal'),
    sash=M('#e02a34', '#8a1020', back='sash'), scarf=M('#e02a34', '#8a1020', back='scarf'),
    steel=M('#eef3ff', '#8a95b8', '#3a4262', hi='#ffffff', kind='metal'), edge=M('#ffcf7a', '#ffcf7a', kind='emit'),
    grip=M('#3a2418', '#1e1009'))
ENEMY = dict(HERO,
    cloak=M('#4a1018', '#240609', '#12030500'[:7], back='lining'), lining=M('#5a141c', '#2e080c'),
    tunic=M('#2e1a1e', '#180c0f', back='tunic_in'), pants=M('#1e1216', '#100a0c'),
    metal=M('#5a5266', '#2c2634', '#141018', hi='#c8bcd8', kind='metal'), bone=M('#e6dcc4', '#9a8c74', '#4a4034', kind='skin'),
    eye=M('#ffe0d0', '#ffe0d0', kind='emit'), eyeg=M('#ff3a2a', '#ff3a2a', kind='emit'),
    sash=M('#3a2e3e', '#1c1620', back='sash'), steel=M('#8a8496', '#45404e', '#1c1a22', hi='#e8e0f0', kind='metal'),
    edge=M('#ff4a30', '#ff4a30', kind='emit'))

HUNTER3 = dict(HERO,
    cloak=M('#ff8a2a', '#c2461a', '#6a1c0c', back='lining'), lining=M('#d0541c', '#7a240c', '#3a0e06', rim=.4),
    tunic=M('#343a5a', '#1a1d30', '#0a0b14', back='tunic_in'), tunic_in=M('#1a1d30', '#0a0b14'), pants=M('#2c3150', '#161a2c', '#0a0b14'),
    hem=M('#2a0e0a', '#14060a', back='hem'), wrap=M('#f2ece0', '#a8a0b8', '#5a5470'),
    leather=M('#2a2430', '#141018', '#08060a', hi='#8a7aa0', kind='skin'), sash=M('#f2ece0', '#a8a0b8', back='sash'),
    scarf=M('#ff3a3a', '#a01020', back='scarf'), metal=M('#3a3c52', '#1c1d2a', '#0a0a12', hi='#c8c8ff', kind='metal'),
    hair=M('#2a2038', '#120c1a', '#06040a', hi='#8a78c8'), hairtip=M('#ff6a1a', '#b8300a', rim=1.2),
    eyeg=M('#ff9a2a', '#ff9a2a', kind='emit'), edge=M('#ffb24a', '#ffb24a', kind='emit'))
DEMON = dict(ENEMY,
    cloak=M('#5a4a8a', '#2c2450', '#120e22', back='lining'), lining=M('#8a2aaa', '#3a0a4a', rim=.6),
    tunic=M('#4a3a66', '#221a34', back='tunic_in'), pants=M('#3a2e50', '#1a1428'),
    metal=M('#6a6290', '#2e2a44', '#0c0a12', hi='#b8a8ff', kind='metal'), bone=M('#e2dcf0', '#8a80a6', '#3a3450', kind='skin'),
    eye=M('#effcff', '#effcff', kind='emit'), eyeg=M('#7af0ff', '#7af0ff', kind='emit'), maw=M('#b44aff', '#b44aff', kind='emit'),
    sash=M('#3a2e4e', '#1c1628', back='sash'), edge=M('#c04aff', '#c04aff', kind='emit'))

# ------------------------------------------------------------------ poses
# root (x, y, z) m; pel / sp / hd (yaw, pitch fwd, roll) deg; aR aL (fwd, abd, twist, elbow); lR lL (flex, abd, knee, ankle); wp (pitch, yaw)
BASE = dict(root=(0, 0, 0), pel=(0, 0, 0), sp=(0, 0, 0), hd=(0, 0, 0), aR=(6, 14, 0, 14), aL=(6, 14, 0, 14),
            lR=(2, 5, 4, 0), lL=(2, 5, 4, 0), wp=(-60, 0))
POSES = dict(
    stand=dict(),
    ready=dict(root=(0, -.16, 0), pel=(-20, 10, 0), sp=(-15, 18, 0), hd=(25, -14, 0), aR=(-35, 30, 10, 70), aL=(40, 20, 0, 60),
               lR=(-15, 8, 45, 15), lL=(55, 10, 70, -10), wp=(-150, 10)),
    dash=dict(root=(0, -.2, .1), pel=(0, 28, 0), sp=(0, 22, 0), hd=(0, -40, 0), aR=(-70, 25, 0, 20), aL=(-40, 20, 0, 40),
              lR=(-40, 4, 30, 20), lL=(75, 4, 95, -10), wp=(-175, 0)),
    wind=dict(root=(0, -.12, 0), pel=(-35, 8, 0), sp=(-45, 10, -8), hd=(40, -5, 0), aR=(100, 70, 0, 85), aL=(30, 30, 0, 70),
              lR=(-20, 10, 30, 10), lL=(45, 12, 50, -5), wp=(-120, -20)),
    slash=dict(root=(0, -.18, .05), pel=(40, 18, 0), sp=(45, 15, 6), hd=(-25, -8, 0), aR=(80, -20, 0, 5), aL=(-30, 40, 0, 40),
               lR=(50, 8, 60, -5), lL=(-30, 12, 30, 15), wp=(-90, 10)),
    rise=dict(root=(0, -.05, 0), pel=(25, 0, 0), sp=(20, -10, 0), hd=(-15, -15, 0), aR=(150, 10, 0, 20), aL=(-20, 30, 0, 30),
              lR=(30, 6, 30, -10), lL=(-15, 8, 20, 15), wp=(-80, 0)),
    overhead=dict(root=(0, .05, 0), pel=(0, -10, 0), sp=(0, -15, 0), hd=(0, -10, 0), aR=(170, 5, 0, 30), aL=(165, -5, 0, 35),
                  lR=(70, 8, 110, -10), lL=(30, 8, 100, -10), wp=(-20, 0)),
    chop=dict(root=(0, -.32, .1), pel=(0, 35, 0), sp=(0, 30, 0), hd=(0, -35, 0), aR=(70, 5, 0, 5), aL=(65, -5, 0, 10),
              lR=(85, 8, 100, -15), lL=(-10, 8, 60, 25), wp=(-90, 0)),
    land=dict(root=(0, -.45, 0), pel=(-15, 30, 0), sp=(-10, 15, 0), hd=(10, -35, 0), aR=(20, 75, 0, 10), aL=(40, -10, 0, 80),
              lR=(95, 18, 120, -20), lL=(10, 14, 120, 40), wp=(-150, 20)),
    hero=dict(root=(0, 0, 0), pel=(-15, -2, 0), sp=(-10, -6, 0), hd=(20, -8, 4), aR=(10, 22, 0, 10), aL=(15, 12, 0, 25),
              lR=(-6, 12, 6, 2), lL=(12, 6, 10, 0), wp=(-115, 0)),
    stagger=dict(root=(0, -.06, -.06), pel=(10, -18, 4), sp=(15, -28, 8), hd=(10, -30, 10), aR=(60, 60, 0, 30), aL=(50, 70, 0, 40),
                 lR=(25, 10, 30, 0), lL=(-15, 10, 20, 15), wp=(-40, 30)),
    fall=dict(root=(0, -.55, -.2), pel=(20, -35, 10), sp=(10, -20, 15), hd=(20, -40, 0), aR=(120, 80, 0, 10), aL=(90, 85, 0, 30),
              lR=(80, 20, 120, 0), lL=(40, 15, 140, 20), wp=(0, 60)),
    guard=dict(root=(0, -.08, 0), pel=(-10, 5, 0), sp=(-10, 6, 0), hd=(10, 0, 0), aR=(55, 25, 0, 70), aL=(50, 20, 0, 80),
               lR=(-5, 10, 20, 5), lL=(25, 10, 25, -5), wp=(-150, 0)),
)


def P(name_or_dict):
    d = dict(BASE); d.update(POSES[name_or_dict] if isinstance(name_or_dict, str) else name_or_dict); return d


def mix(a, b, t):
    a, b = P(a), P(b); return {k: tuple(lerp(np.array(a[k], float), np.array(b[k], float), t)) for k in BASE}


def seq(f, ks, e=eio):
    """ks = [(frame, pose), ...]"""
    if f <= ks[0][0]: return P(ks[0][1])
    for (f0, a), (f1, b) in zip(ks, ks[1:]):
        if f <= f1: return mix(a, b, e((f - f0) / max(f1 - f0, 1e-6)))
    return P(ks[-1][1])


def walk(u, amp=1.):
    s = math.sin(u * 2 * math.pi); c = math.cos(u * 2 * math.pi)
    return dict(root=(0, -.02 + .025 * abs(c), 0), pel=(6 * s * amp, 4, 0), sp=(-8 * s * amp, 6, 0), hd=(4 * s, -4, 0),
                aR=(-25 * s * amp, 14, 0, 25), aL=(25 * s * amp, 14, 0, 25), lR=(28 * s * amp, 4, 10 + 30 * max(0, -s), 0),
                lL=(-28 * s * amp, 4, 10 + 30 * max(0, s), 0), wp=(-60, 0))


def add(p, **kw):
    p = dict(p)
    for k, v in kw.items(): p[k] = tuple(np.array(p[k], float) + np.array(v, float))
    return p


# ------------------------------------------------------------------ skeleton
def skel(p, pos=(0, 0, 0), heading=0., s=1.):
    """world joints.  heading (deg) turns the character about y; 0 faces +z."""
    p = P(p) if isinstance(p, str) else p
    Rw = Ry(heading * D); o = np.asarray(pos, float)
    W = lambda v: o + Rw @ (np.asarray(v, float) * s)
    rx, ry, rz = p['root']
    pel = np.array([rx, .96 + ry, rz])
    E = lambda a: Ry(a[0] * D) @ Rx(a[1] * D) @ Rz(a[2] * D)
    Rp = E(p['pel']); Rc = Rp @ E(p['sp']); Rh = Rc @ E(p['hd'])
    waist = pel + Rp @ [0, .13, 0]; chest = waist + Rc @ [0, .24, 0]; neck = waist + Rc @ [0, .44, 0]; head = neck + Rh @ [0, .15, .01]
    J = dict(pel=pel, waist=waist, chest=chest, neck=neck, head=head, Rp=Rp, Rc=Rc, Rh=Rh)
    for side, sg in (('R', 1), ('L', -1)):
        fw, ab, tw, el = p['a' + side]
        sh = waist + Rc @ [sg * .2, .41, -.01]
        Ru = Rc @ Rz(sg * ab * D) @ Rx(-fw * D) @ Ry(sg * tw * D)
        elb = sh + Ru @ [0, -.3, 0]; Rf = Ru @ Rx(-el * D); hand = elb + Rf @ [0, -.27, 0]
        fl, abl, kn, an = p['l' + side]
        hip = pel + Rp @ [sg * .1, -.05, 0]
        Rt = Rp @ Rz(sg * abl * D) @ Rx(-fl * D)
        knee = hip + Rt @ [0, -.45, 0]; Rs = Rt @ Rx(kn * D); ank = knee + Rs @ [0, -.44, 0]
        Ra = Rs @ Rx(-(an + 0) * D); toe = ank + Ra @ [0, -.05, .2]
        J.update({'sh' + side: sh, 'elb' + side: elb, 'hand' + side: hand, 'Ru' + side: Ru, 'Rf' + side: Rf,
                  'hip' + side: hip, 'knee' + side: knee, 'ank' + side: ank, 'toe' + side: toe, 'Rt' + side: Rt, 'Rs' + side: Rs})
    wpp, wpy = p['wp']
    Rb = J['RfR'] @ Rx(-wpp * D) @ Ry(wpy * D)
    J['bdir'] = Rb @ [0, 0, 1.]; J['bedge'] = Rb @ [0, -1., 0]
    out = {}
    for k, v in J.items():
        out[k] = (Rw @ v) if k.startswith('R') and np.ndim(v) == 2 else (Rw @ v if k in ('bdir', 'bedge') else W(v))
    out['scale'] = s; out['Rw'] = Rw
    return out


def ground_offset(J):
    """lift so the lowest foot point touches y=0"""
    lo = min(J['ankR'][1] - .06, J['ankL'][1] - .06, J['toeR'][1] - .03, J['toeL'][1] - .03)
    return -lo


# ------------------------------------------------------------------ build
def body(J, kind='hero', f=0, vel=(0, 0, 0), wind=(0, 0, 0), blade=1., part0=0, cloak_len=1.18, glow=1.):
    """-> Mesh.  kind 'hero' | 'enemy'."""
    m = Mesh(); s = J['scale']; Rc, Rp, Rh = J['Rc'], J['Rp'], J['Rh']
    fwd = Rc @ [0, 0, 1.]; up = Rc @ [0, 1., 0]; side = Rc @ [1., 0, 0]
    pid = lambda k: part0 + k
    bulk = {'enemy': 1.12, 'demon': 1.3}.get(kind, 1.)
    r_ = lambda v: v * s * bulk
    # legs
    for sd, sg in (('R', 1), ('L', -1)):
        hip, knee, ank, toe = J['hip' + sd], J['knee' + sd], J['ank' + sd], J['toe' + sd]
        fdir = unit(toe - ank)
        m.add(*G.loft(hip, knee, [(0, r_(.085)), (.5, r_(.07)), (1, r_(.055))], ref=fwd), 'pants', pid(1 if sg > 0 else 2))
        m.add(*G.loft(knee, ank, [(0, r_(.055)), (.3, r_(.058)), (1, r_(.04))], ref=fwd), 'pants', pid(1 if sg > 0 else 2))
        bt = knee + (ank - knee) * .38
        m.add(*G.loft(bt, ank, [(0, r_(.066)), (.15, r_(.062)), (1, r_(.052))], ref=fwd), 'sash' if kind == 'hunter' else 'leather', pid(3 if sg > 0 else 4))
        m.add(*G.loft(bt - (ank - knee) * .02, bt + (ank - knee) * .05, [(0, r_(.071)), (1, r_(.071))], ref=fwd, n=16), 'gold', pid(3 if sg > 0 else 4))
        m.add(*G.loft(ank - fdir * .03 * s, toe, [(0, r_(.05)), (.6, r_(.045)), (1, r_(.03))], sx=1.15, sy=.7, ref=(0, 1, 0)), 'leather', pid(3 if sg > 0 else 4))
        kd = unit(np.cross(unit(knee - hip), side * sg)) if False else unit((J['Rt' + sd] @ [0, 0, 1.]))
        m.add(*G.ellipsoid(knee + kd * .045 * s, (r_(.05), r_(.06), r_(.035)), J['Rt' + sd], 10, 8), 'metal', pid(5 if sg > 0 else 6))
    # pelvis + torso
    pel, waist, chest, neck = J['pel'], J['waist'], J['chest'], J['neck']
    m.add(*G.ellipsoid(pel, (r_(.16), r_(.12), r_(.11)), Rp, 14, 10), 'pants', pid(7))
    m.add(*G.loft(pel, chest, [(0, r_(.15)), (.5, r_(.14)), (1, r_(.17))], sx=1, sy=.72, ref=fwd), 'tunic', pid(8))
    m.add(*G.loft(waist, neck, [(0, r_(.15)), (.5, r_(.185)), (.85, r_(.17)), (1, r_(.08))], sx=1, sy=.68, ref=fwd), 'tunic', pid(8))
    # chest plate
    m.add(*G.ellipsoid(chest + fwd * .085 * s + up * .06 * s, (r_(.14), r_(.09), r_(.05)), Rc, 16, 10), {'hero': 'leather', 'hunter': 'tunic'}.get(kind, 'metal'), pid(9))
    # sash band + buckle
    m.add(*G.loft(waist - up * .06 * s, waist + up * .03 * s, [(0, r_(.163)), (1, r_(.158))], sx=1, sy=.74, ref=fwd, n=18, caps=False), 'sash', pid(10))
    m.add(*G.box(waist + fwd * .115 * s * bulk - up * .015 * s, (r_(.07), r_(.06), r_(.02)), Rc), 'gold', pid(11))
    # tunic flaps (front, back)
    sp = unit(J['kneeR'] + J['kneeL'] - 2 * pel)
    for zf, k in ((1, 12), (-1, 13)):
        top = waist - up * .07 * s + fwd * zf * .1 * s
        bot = (J['kneeR'] + J['kneeL']) / 2 * .55 + top * .45 + fwd * zf * .06 * s + np.array([0, -.05, 0]) * s
        bot = bot - np.asarray(vel, float) * .025 + np.asarray(wind, float) * .02
        uu = np.linspace(-1, 1, 7); vv = np.linspace(0, 1, 6)
        Gd = np.array([[top + (bot - top) * v + side * u * (.12 + .05 * v) * s * bulk + fwd * zf * .03 * math.sin(u * 3 + f * .3) * v * s for u in uu] for v in vv])
        m.add(*G.sheet(Gd), 'tunic', pid(k))
    # arms
    for sd, sg in (('R', 1), ('L', -1)):
        sh, el, hd = J['sh' + sd], J['elb' + sd], J['hand' + sd]
        m.add(*G.loft(sh, el, [(0, r_(.062)), (.4, r_(.058)), (1, r_(.046))], ref=fwd), 'tunic', pid(14 if sg > 0 else 15))
        m.add(*G.loft(el, hd, [(0, r_(.046)), (.6, r_(.04)), (1, r_(.033))], ref=fwd), 'tunic', pid(14 if sg > 0 else 15))
        bA = el + (hd - el) * .3
        m.add(*G.loft(bA, hd, [(0, r_(.05)), (1, r_(.043))], ref=fwd), 'leather', pid(16 if sg > 0 else 17))
        m.add(*G.loft(hd - (hd - el) * .12, hd - (hd - el) * .04, [(0, r_(.047)), (1, r_(.047))], ref=fwd, n=16), 'gold', pid(16 if sg > 0 else 17))
        Rf_ = J['Rf' + sd]; hdir = unit(hd - el); hn = Rf_ @ [0, 0, 1.]; hs_ = Rf_ @ [1., 0, 0]
        palm = hd + hdir * .035 * s
        m.add(*G.ellipsoid(palm, (r_(.042), r_(.04), r_(.03)), Rf_, 10, 8), 'leather', pid(18 if sg > 0 else 19))
        for i in range(4):
            b0 = palm + hdir * .03 * s + hs_ * (i - 1.5) * .02 * s
            m.add(*G.loft(b0, b0 + (hdir * .035 + hn * .035) * s, [(0, .011 * s), (1, .009 * s)], n=6, bend=(hdir, .012 * s)), 'leather', pid(18 if sg > 0 else 19))
        m.add(*G.loft(palm + hs_ * sg * .03 * s, palm + (hs_ * sg * .03 + hn * .04 + hdir * .02) * s, [(0, .012 * s), (1, .009 * s)], n=6), 'leather', pid(18 if sg > 0 else 19))
        # pauldron: layered plates
        Rpa = J['Ru' + sd]
        if kind == 'hunter': continue
        o = sh + up * .03 * s + side * sg * .02 * s
        big = {'enemy': 1.3, 'demon': 1.5, 'hunter': .8}.get(kind, 1.)
        m.add(*G.ellipsoid(o, (r_(.11) * big, r_(.07) * big, r_(.11) * big), Rpa @ Rz(-sg * .5), 14, 9,
                           cut=lambda L: L[:, 1] > -.25), 'metal', pid(20 if sg > 0 else 21))
        m.add(*G.ellipsoid(o - (Rpa @ [0, .045, 0]) * s, (r_(.118) * big, r_(.05) * big, r_(.118) * big), Rpa @ Rz(-sg * .5), 14, 8,
                           cut=lambda L: L[:, 1] > -.1), 'gold', pid(22 if sg > 0 else 23))
        if kind in ('enemy', 'demon'):
            for k in range(3 if kind == 'enemy' else 5):
                b0 = o + (Rpa @ Rz(-sg * .5) @ [sg * (.02 + .04 * k), .06, -.04 + .04 * k]) * s
                m.add(*G.loft(b0, b0 + (up * .12 + side * sg * .05) * s, [(0, r_(.025)), (1, r_(.002))], n=8, caps=False), 'bone', pid(24))
    # neck, head
    hd = J['head']; hf = Rh @ [0, 0, 1.]; hu = Rh @ [0, 1., 0]; hs = Rh @ [1., 0, 0]
    m.add(*G.loft(neck - up * .02 * s, hd - hu * .05 * s, [(0, r_(.055)), (1, r_(.05))], ref=fwd), 'face', pid(25))
    if kind == 'hero':
        m.add(*G.ellipsoid(hd, (.1 * s, .12 * s, .11 * s), Rh, 16, 12), 'skin', pid(26))
        m.add(*G.ellipsoid(hd + hf * .085 * s - hu * .005 * s, (.022 * s, .03 * s, .03 * s), Rh, 8, 6), 'skin', pid(26))   # nose bridge
        for sg in (1, -1):
            b = hd + hf * .098 * s + hs * sg * .04 * s + hu * .045 * s
            m.add(*G.box(b, (.05 * s, .011 * s, .012 * s), Rh @ Rz(sg * .3)), 'face', pid(30))                     # brows
        # scarf mask over the lower face
        m.add(*G.loft(neck - up * .03 * s, hd - hu * .055 * s + hf * .01 * s, [(0, r_(.1)), (.6, r_(.108)), (1, r_(.104))], sx=1, sy=1.05, ref=hf, n=18, caps=False), 'scarf', pid(27))
        # hood: open shell + peak
        ho = hd + hu * .02 * s - hf * .015 * s
        m.add(*G.ellipsoid(ho, (.142 * s, .16 * s, .152 * s), Rh, 22, 16,
                           cut=lambda L: ~((L[:, 2] > .3) & (L[:, 1] < .62) & (L[:, 1] > -.75))), 'cloak', pid(28))
        tip = ho + (hu * .1 - hf * .2) * s + np.asarray(wind, float) * .03 - np.asarray(vel, float) * .02
        m.add(*G.loft(ho + hu * .08 * s - hf * .07 * s, tip, [(0, .09 * s), (1, .004)], sx=1, sy=.7, ref=hs, n=12), 'cloak', pid(28))
        # eyes
        for sg in (1, -1):
            e = hd + hf * .102 * s + hs * sg * .038 * s + hu * .012 * s
            Re = Rh @ Rz(-sg * .25)
            m.add(*G.ellipsoid(e, (.026 * s, .0105 * s, .005 * s), Re, 10, 6), 'sclera', pid(29))
            m.add(*G.ellipsoid(e + hf * .004 * s, (.0085 * s * (1 + .2 * glow), .0092 * s, .003 * s), Re, 10, 6), 'eyeg', pid(29))
            m.add(*G.ellipsoid(e + hf * .006 * s, (.003 * s, .0045 * s, .002 * s), Re, 6, 4), 'eye', pid(29))
    elif kind == 'hunter':
        m.add(*G.ellipsoid(hd, (.098 * s, .118 * s, .105 * s), Rh, 16, 12), 'skin', pid(26))
        m.add(*G.ellipsoid(hd + hf * .082 * s - hu * .01 * s, (.018 * s, .026 * s, .026 * s), Rh, 8, 6), 'skin', pid(26))
        for sg in (1, -1):
            b = hd + hf * .095 * s + hs * sg * .04 * s + hu * .05 * s
            m.add(*G.box(b, (.048 * s, .01 * s, .012 * s), Rh @ Rz(sg * .22)), 'hair', pid(30))
            e = hd + hf * .097 * s + hs * sg * .038 * s + hu * .012 * s; Re = Rh @ Rz(-sg * .12)
            m.add(*G.ellipsoid(e, (.028 * s, .016 * s, .006 * s), Re, 10, 6), 'sclera', pid(29))
            m.add(*G.ellipsoid(e + hf * .004 * s, (.012 * s * (1 + .15 * glow), .014 * s, .003 * s), Re, 10, 6), 'eyeg', pid(29))
            m.add(*G.ellipsoid(e + hf * .006 * s + hu * .004 * s, (.004 * s, .005 * s, .002 * s), Re, 6, 4), 'eye', pid(29))
            m.add(*G.box(e + hu * .016 * s + hf * .003 * s, (.062 * s, .007 * s, .01 * s), Re), 'face', pid(30))
        m.add(*G.ellipsoid(hd + hu * .025 * s - hf * .012 * s, (.112 * s, .128 * s, .118 * s), Rh, 18, 12,
                           cut=lambda L: ~((L[:, 2] > .15) & (L[:, 1] < .5))), 'hair', pid(32))
        Wv = np.asarray(wind, float); Vv = np.asarray(vel, float)
        rng = np.random.default_rng(5)
        nh = 64 if kind == 'hunter' else 40
        for k in range(nh):
            az = (k / nh) * 2 * math.pi + rng.uniform(-.1, .1); el = rng.uniform(-.1, .9)
            if math.cos(az) > .55 and el < .6: continue
            d = unit(hs * math.sin(az) * math.cos(el) + hf * math.cos(az) * math.cos(el) * .9 + hu * math.sin(el))
            b0 = hd + hu * .02 * s + d * .1 * s
            ln = rng.uniform(.07, .14) * s
            tip = b0 + unit(d * 1. - hf * .7 + hu * .1 - hu * .3 * (el < .3)) * ln + (Wv * .04 - Vv * .015)
            mid = b0 + (tip - b0) * .62
            m.add(*G.loft(b0, mid, [(0, .034 * s), (1, .02 * s)], sx=1, sy=.45, ref=d, n=7), 'hair', pid(33))
            m.add(*G.loft(mid, tip, [(0, .021 * s), (1, .002 * s)], sx=1, sy=.5, ref=d, n=7, caps=False), 'hairtip', pid(33))
        for k in range(6):
            x = (k - 2.5) / 2.5
            b0 = hd + hu * .095 * s + hf * .07 * s + hs * x * .07 * s
            tip = b0 + (hf * .045 - hu * (.1 + .03 * (k % 2)) + hs * x * .02) * s
            m.add(*G.loft(b0, tip, [(0, .028 * s), (1, .002 * s)], sx=1, sy=.45, ref=hf, n=7, caps=False), 'hair', pid(34))
    else:
        m.add(*G.ellipsoid(hd, (.12 * s, .13 * s, .125 * s), Rh, 18, 12), 'metal', pid(26))
        m.add(*G.ellipsoid(hd + hf * .03 * s - hu * .05 * s, (.1 * s, .07 * s, .11 * s), Rh, 14, 8), 'metal', pid(27))
        for sg in (1, -1):
            b0 = hd + hs * sg * .1 * s + hu * .05 * s
            m.add(*G.loft(b0, b0 + (hs * sg * .16 + hu * .2 + hf * .08) * s, [(0, .04 * s), (.5, .028 * s), (1, .003 * s)],
                          n=10, bend=(hs * sg * -.6 + hu * .3, .07 * s)), 'bone', pid(28))
            e = hd + hf * .118 * s + hs * sg * .042 * s
            m.add(*G.ellipsoid(e, (.03 * s, .007 * s, .006 * s), Rh @ Rz(sg * .3), 10, 6), 'eye', pid(29))
            if kind == 'demon':
                for r in range(2):
                    e2 = hd + hf * (.11 - .02 * r) * s + hs * sg * (.07 + .025 * r) * s + hu * (.045 + .04 * r) * s
                    m.add(*G.ellipsoid(e2, (.017 * s, .008 * s, .006 * s), Rh @ Rz(sg * (.5 + .2 * r)), 8, 5), 'eyeg', pid(29))
        if kind == 'demon':
            m.add(*G.box(hd + hf * .12 * s - hu * .06 * s, (.11 * s, .012 * s, .02 * s), Rh), 'maw', pid(29))
    # cloak (sheet from the shoulders, lagging)
    nu, nv = 13, 12; uu = np.linspace(-1, 1, nu); vv = np.linspace(0, 1, nv)
    V = np.asarray(vel, float); Wv = np.asarray(wind, float)
    drag = -V * .09 + Wv * .25
    Gd = np.zeros((nv, nu, 3))
    rng = np.random.default_rng(3 if kind == 'hero' else 9)
    tatter = 1 + (rng.uniform(-.12, .06, nu) if kind == 'enemy' else np.zeros(nu))
    for j, v in enumerate(vv):
        for i, u in enumerate(uu):
            a = u * 1.35
            top = neck - up * .06 * s + (side * math.sin(a) * .23 - fwd * math.cos(a) * .13) * s * bulk
            L = cloak_len * s * v * tatter[i]
            dn = unit(-up * (1 - v * .6) + np.array([0, -1., 0]) * (v * .6 + .2))
            p = top + dn * L + (side * math.sin(a) * .2 - fwd * (.12 + .12 * abs(math.cos(a)))) * v * s * bulk
            p = p + drag * (v ** 1.4) * s
            ph = f * .35 + u * 2.2 + v * 4.5
            p = p + (Wv * .05 + np.array([0, 0, 0])) * math.sin(ph) * v + side * .05 * math.sin(ph * 1.3) * v * s
            Gd[j, i] = p
    if kind == 'hunter':
        m.add(*G.sheet(Gd[:nv - 3]), 'cloak', pid(30))
        for j in range(nv - 4, nv - 1):
            for i in range(nu - 1):
                m.add(*G.sheet(Gd[j:j + 2, i:i + 2]), 'hem' if (j == nv - 2 or (j == nv - 3 and i % 2 == 0)) else 'cloak', pid(30))
        for sd, sg in (('R', 1), ('L', -1)):          # haori sleeves + front panels
            sh, el, hd_ = J['sh' + sd], J['elb' + sd], J['hand' + sd]
            m.add(*G.loft(sh - (el - sh) * .05, el, [(0, r_(.072)), (1, r_(.082))], ref=fwd, n=12), 'cloak', pid(35 if sg > 0 else 36))
            dr = -V * .02 + Wv * .03
            m.add(*G.loft(el, el + (hd_ - el) * .55 + dr - up * .03 * s, [(0, r_(.082)), (1, r_(.098))], ref=fwd, n=12, caps=False), 'cloak', pid(35 if sg > 0 else 36))
            top = neck + side * sg * .07 * s + fwd * .06 * s; bot = waist + side * sg * .15 * s + fwd * .1 * s - up * .25 * s
            Gp = np.array([[top + (bot - top) * v + side * sg * u * .06 * s + fwd * .02 * s for u in (-1, 1)] for v in np.linspace(0, 1, 5)])
            m.add(*G.sheet(Gp), 'cloak', pid(37 if sg > 0 else 38))
    else:
        m.add(*G.sheet(Gd), 'cloak', pid(30))
    # scarf / sash tails
    if kind in ('hero', 'hunter'):
        for k, (base, ln, wd) in enumerate(((neck - fwd * .09 * s - up * .02 * s, .75, .055), (waist + side * .13 * s - fwd * .05 * s - up * .04 * s, .5, .05))):
            n = 10; rows = []
            for j in range(n):
                v = j / (n - 1)
                c = base + (np.array([0, -1., 0]) * .5 * (1 - v * .3) * v - fwd * .25 * v) * ln * s + drag * 1.3 * v ** 1.2 * s * ln
                c = c + side * .06 * math.sin(f * .45 + v * 6 + k) * v * s + up * .04 * math.sin(f * .5 + v * 5) * v * s
                w = side * wd * s * (1 - .3 * v)
                rows.append([c - w, c + w])
            m.add(*G.sheet(np.array(rows)), 'scarf' if k == 0 else 'sash', pid(31 + k))
    if kind == 'demon':
        for sd in ('R', 'L'):
            h = J['hand' + sd]; hdir = unit(J['hand' + sd] - J['elb' + sd]); Rf_ = J['Rf' + sd]; hs_ = Rf_ @ [1., 0, 0]; hn = Rf_ @ [0, 0, 1.]
            for i in range(4):
                b0 = h + hdir * .06 * s + hs_ * (i - 1.5) * .028 * s
                m.add(*G.loft(b0, b0 + (hdir * .2 + hn * .1) * s, [(0, .016 * s), (1, .001 * s)], n=6, caps=False, bend=(hn, .03 * s)), 'bone', pid(44))
    # weapon
    if blade > 0 and kind != 'demon':
        h = J['handR']; bd = unit(J['bdir']); be = unit(J['bedge'] - bd * np.dot(J['bedge'], bd))
        g0 = h - bd * .1 * s; g1 = h + bd * .07 * s
        m.add(*G.loft(g0, g1, [(0, .02 * s), (1, .02 * s)], ref=be, n=10), 'grip', pid(40))
        m.add(*G.ellipsoid(g0 - bd * .015 * s, (.028 * s,) * 3, None, 10, 8), 'gold', pid(41))
        Rg = np.stack([be, bd, np.cross(be, bd)], 1)
        m.add(*G.box(g1 + bd * .012 * s, (.17 * s if kind == 'hero' else .2 * s, .025 * s, .05 * s), Rg), 'gold', pid(41))
        ln = (1.0 if kind == 'hero' else .85) * blade * s
        wd = .042 if kind == 'hero' else .075
        b0 = g1 + bd * .025 * s; b1 = b0 + bd * ln
        m.add(*G.loft(b0, b1, [(0, wd * s), (.8, wd * .9 * s), (1, .003 * s)], sx=1, sy=.16, ref=np.cross(bd, be), n=10,
                      caps=False, bend=(be, .05 * s)), 'steel', pid(42))
        e0 = b0 + be * wd * .95 * s; e1 = b1 + be * .002
        m.add(*G.loft(e0, e1, [(0, .009 * s * glow), (1, .002 * s)], n=6, caps=False, bend=(be, .05 * s)), 'edge', pid(43))
    return m


def blade_tip(J):
    s = J['scale']; bd = unit(J['bdir']); return J['handR'] + bd * (1.1 * s)


def char(pose, pos=(0, 0, 0), heading=0., s=1., kind='hero', f=0, vel=(0, 0, 0), wind=(0, 0, 0), blade=1., part0=0, glow=1., grounded=True, cloak_len=None):
    J = skel(pose, pos, heading, s)
    if grounded:
        dy = ground_offset(J) + float(np.asarray(pos, float)[1])
        J = skel(add(P(pose) if isinstance(pose, str) else pose, root=(0, dy / s, 0)), pos, heading, s)
    cl_ = cloak_len or {'hunter': .95, 'demon': 1.35}.get(kind, 1.18)
    return body(J, kind, f, vel, wind, blade, part0, cloak_len=cl_, glow=glow), J
