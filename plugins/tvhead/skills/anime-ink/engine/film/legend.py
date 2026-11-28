"""«Пять секунд легенды» — 1080x1920, 24 fps.  Each shot: f (global frame) -> float RGB."""
import math, json, os
import numpy as np, cv2
import ak
from ak.core import (Cel, spl, rgb, ramp, grid, radial, smooth, blur, rect, ellipse, f32, h1, noise, over, screen, glow, cam,
                     layer_cam, affine, cl, lerp, eo, ei, eio, seg, back, spring, keys, held, xf)
from ak import fx, chars, bg, rig, text as T
from ak.finish import finish

FPS = 24
DUR = [96, 96, 96, 120, 96, 108, 96, 120]
START = list(np.cumsum([0] + DUR[:-1]))
TOTAL = int(sum(DUR))
LINES = [l['say'] for l in json.load(open(os.path.join(os.path.dirname(__file__), 'lines.json'), encoding='utf-8'))]
RED, ORG, GOLD, CREAM, TEAL, INK = '#e8343a', '#ff7a1a', '#ffc23a', '#f6ead2', '#3fd3c8', '#0b0810'
W, H = ak.W, ak.H


def L_(s, x, y, px, col='#ffffff', face='title', **k):
    return T.text(s, x, y, px, col, face, **k)


def put(im, L, op=1.): return over(im, L, op)


# ------------------------------------------------------------------ captions
def _wrap(s, n=22):
    out, cur = [], ''
    for w_ in s.split():
        if len(cur) + len(w_) + 1 > n and cur: out.append(cur); cur = w_
        else: cur = (cur + ' ' + w_).strip()
    return out + [cur]


def caption(im, i, q):
    """line i, q = local frame: lines pop in one after another"""
    rows = _wrap(LINES[i]); y0 = 1660 - (len(rows) - 1) * 34
    for k, r in enumerate(rows):
        t = seg(q, 3 + k * 5, 9 + k * 5)
        if t <= 0: continue
        s = .85 + .15 * back(t)
        im = put(im, T.text(r, W / 2, y0 + k * 70, 54, '#ffffff', 'ui', wght=850, stroke=7, scol=INK, shadow=(0, 6, '#000000'), scale=(s, s)), min(1, t * 2))
    return im


# ------------------------------------------------------------------ S1  night room, 8:00:00 -> 0:05
_room = None


def room():
    global _room
    if _room is None: _room = bg.plate('room', bg.room)
    return _room


def screen_game(c, box, f, tone='#1c2a3a'):
    """stream picture inside a monitor box: dusk battlefield + HUD"""
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    c.fill(rect(x0, y0, x1, y1), tone)
    c.fill(spl(np.array([(x0, y0 + h * .55), (x0 + w * .3, y0 + h * .45), (x0 + w * .7, y0 + h * .52), (x1, y0 + h * .42), (x1, y1), (x0, y1)]), True, corners=(4, 5), n=8), '#24402c')
    c.fill(spl(np.array([(x0, y0 + h * .7), (x0 + w * .5, y0 + h * .62), (x1, y0 + h * .72), (x1, y1), (x0, y1)]), True, corners=(3, 4), n=8), '#1a3020')
    for k in range(6):
        px = x0 + w * (.2 + .12 * k) + 6 * math.sin(f * .2 + k); py = y0 + h * (.62 + .03 * math.sin(k))
        c.circle(px, py, h * .018, '#c8483a' if k % 2 else '#4ac46a')
    c.fill(rect(x0, y1 - h * .1, x1, y1), '#0c0a12', .9)
    c.fill(rect(x0 + 10, y0 + 10, x0 + 90, y0 + 42, 6), RED)
    return c


def timer_close(f, q, hrs):
    im = ramp(grid()[1] / H, [(0, '#0a1020'), (1, '#05070e')]); c = Cel()
    c.fill(rect(60, 380, 1020, 1300, 30), '#101a2c'); fx.outline(c, rect(60, 380, 1020, 1300, 30), 10, '#05040a', 1)
    for k in range(0, 900, 6): c.fill(rect(60, 380 + k, 1020, 382 + k), '#000000', .25)
    im = put(im, c.layer())
    im = put(im, T.text('LIVE', 200, 470, 46, '#ffffff', 'ui', wght=850, stroke=0))
    c = Cel(); c.fill(rect(110, 440, 290, 500, 12), RED); im = over(im, c.layer(), .9); im = put(im, T.text('LIVE', 200, 470, 42, '#ffffff', 'ui', wght=850))
    im = put(im, T.text('%d:%02d:%02d' % (hrs // 3600, hrs % 3600 // 60, hrs % 60), 540, 800, 120, '#bfe0ff', 'mono', stroke=6, scol='#05040a'))
    im = im + glow(np.zeros_like(im), 540, 840, 500, '#4a90ff', .35)
    im = put(im, chars.streamer(-300, 1350, 520, f, nod=.2))   # ear/headphone edge in the foreground
    return cam(im, 540, 860, 1.05 + .12 * eio(seg(q, 26, 46)), -.07)


def S1(f):
    q = f - START[0]
    hrs = int(8 * 3600 * eo(min(1, q / 46.), 2))
    if q < 26:
        R = room().copy(); sx0, sy0, sx1, sy1 = bg.ROOM['screen']
        c = Cel(R.shape[1], R.shape[0]); screen_game(c, (sx0, sy0, sx1, sy1), f); R = over(R, c.layer())
        R = over(R, T.text('LIVE', sx0 + 50, sy0 + 26, 22, '#ffffff', 'ui', wght=800, w=R.shape[1], h=R.shape[0]))
        R = R + (radial((sx0 + sx1) / 2, (sy0 + sy1) / 2, 900, 700, 1.6, R.shape[0], R.shape[1]) * .55)[..., None] * rgb('#5a9cff') * .5
        z = lerp(.62, 1.1, eio(q / 26.)); im = cam(R, 720, lerp(1350, 1300, q / 26.), z, .03 * math.sin(q * .05))
        im = put(im, chars.streamer(W / 2 - 60, H * .5 + 330 * z, 150 * z, f, nod=.3 * math.sin(q * .08)))
        c = Cel(); fx.motes(c, f, 40, 3, '#9fc0ff', a=(.1, .4)); im = put(im, c.layer())
    else:
        im = timer_close(f, q, hrs)
    if q >= 46:
        t = seg(q, 46, 54); sh = fx.shake(q, 14, 2, 3, 70) if q >= 70 else np.zeros(2)
        if q < 70:
            im = im * (1 - .55 * t)
            im = put(im, T.text('8:00:00', W / 2 + sh[0], 820, 150 * (.9 + .1 * back(t)), CREAM, 'mono', stroke=10, scol=INK, shadow=(0, 14, '#000000')), t)
            im = put(im, T.text('ЧАСОВ ЭФИРА', W / 2, 990, 64, ORG, 'title', stroke=6, scol=INK), t)
        else:
            u = seg(q, 70, 78); im = im * .4
            if q < 73: im = fx.impact(im + put(np.zeros_like(im), T.text('0:05', W / 2, 820, 260, '#ffffff', 'mono', stroke=10, scol=INK)), 'red' if q == 71 else 'bw')
            else:
                c = Cel(); fx.focus_lines(c, W / 2, 840, 420, n=120, col=GOLD, seed=q // 2, a=.35); im = put(im, c.layer())
                im = put(im, T.text('0:05', W / 2 + sh[0], 840 + sh[1], 260 * (1 + .25 * (1 - spring(u * 1.4))), GOLD, 'mono', stroke=12, scol=INK, shadow=(0, 16, '#000000')))
                im = put(im, T.text('ЗАПОМНЯТ', W / 2, 1040, 70, CREAM, 'title', stroke=6, scol=INK))
    return caption(im, 0, q)


# ------------------------------------------------------------------ S2  farming, chat asleep, 12 viewers
def S2_base(f, q):
    c = Cel(); box = (-20, 140, W + 20, 1380); screen_game(c, box, f, '#1b2438'); L = c.layer()
    im = ramp(grid()[1] / H, [(0, '#0d0b18'), (1, '#05040a')]); im = put(im, L)
    im = put(im, T.text('%d' % (412 + q // 6 * 3), 160, 1330, 46, GOLD, 'mono', stroke=5, scol=INK))
    c = Cel(); c.fill(rect(600, 200, 1060, 1180, 26), '#0d0b16', .88); fx.outline(c, rect(600, 200, 1060, 1180, 26), 4, '#2a2442', 2); im = put(im, c.layer())
    msgs = ['zzz', '...', 'zzz', 'го спать', 'zzz', '...', 'когда ульта?', 'zzz', 'zzz']
    for k in range(7):
        yy = 1120 - k * 120 + (q % 16) * -7.5
        if 240 < yy < 1150:
            c = Cel(); c.fill(rect(630, yy - 40, 1030, yy + 40, 18), '#1d1930'); im = put(im, c.layer())
            im = put(im, T.text(msgs[(q // 16 + k) % len(msgs)], 660, yy, 36, '#8b86a8', 'ui', wght=600, anchor='lm'))
    im = put(im, T.text('ЧАТ', 830, 245, 34, '#6c6690', 'ui', wght=800))
    t = seg(q, 20, 28); s = .6 + .4 * back(t)
    c = Cel(); c.fill(rect(70, 210, 470, 340, 30), RED); fx.outline(c, rect(70, 210, 470, 340, 30), 6, INK, 4); Lc = affine(c.layer(), s, 0, 270, 275, border=cv2.BORDER_CONSTANT); im = put(im, Lc, t)
    im = put(im, T.text('12 зрителей', 270, 275, 54 * s, '#ffffff', 'ui', wght=850, stroke=4, scol=INK), t)
    return im


def S2(f):
    q = f - START[1]
    if q < 40:     # wide: monitor + streamer nodding
        im = S2_base(f, q); nod = .6 + .6 * math.sin(q * .07); im = put(im, chars.streamer(250, 1500 + 20 * nod, 230, f, nod=nod))
        im = cam(im, W / 2, H / 2, 1.0 + .06 * eio(q / 40.))
    elif q < 68:   # dutch close-up on the counter and the sleeping chat
        im = S2_base(f, q); im = cam(im, lerp(420, 520, seg(q, 40, 68)), 520, 1.45, .1)
        c = Cel(); fx.focus_lines(c, 540, 700, 560, n=90, col='#000000', seed=q // 3, a=.35); im = put(im, c.layer())
    else:          # big back of the head, the "zzz" floats up
        u = q - 68; im = ramp(grid()[1] / H, [(0, '#16203a'), (1, '#06070e')]); im = im + glow(np.zeros_like(im), 540, 500, 700, '#5a9cff', .4)
        nod = seg(u, 0, 18); im = put(im, chars.streamer(560, 1050 + 60 * eio(nod), 560, f, nod=1.5 * nod))
        for k in range(3):
            t = seg(u, 2 + k * 6, 22 + k * 6)
            if t > 0: im = put(im, T.text('z', 740 + 90 * k + 30 * math.sin(u * .2 + k), 640 - 260 * t - 80 * k, 70 + 30 * k, '#cfe0ff', 'title', stroke=5, scol=INK, rot=.2), min(1, 3 * (1 - t)))
        im = cam(im, 540, 960, 1.0 + .08 * u / 28., -.04)
    c = Cel(); fx.motes(c, f, 30, 9, '#8fb0ff', a=(.1, .35)); im = put(im, c.layer())
    return caption(im, 1, q)


# ------------------------------------------------------------------ S3  five enemies converge -> eyes open
_map = None


def sky(top='#3a0a14', bot='#ff7a3a'):
    x, y = grid(); g = ramp(np.clip(y / H, 0, 1), [(0, '#07040a'), (.45, top), (.78, bot), (1, '#1a0606')])
    return g


def ridge(c, y0, col, seed, amp=60):
    r = np.random.default_rng(seed); xs = np.linspace(-40, W + 40, 14); ys = y0 + r.uniform(-amp, amp, 14)
    c.fill(spl(np.vstack([np.c_[xs, ys], [[W + 40, H + 40], [-40, H + 40]]]), True, corners=(13, 14, 15), n=6), col)


def S3(f):
    global _map
    q = f - START[2]
    if q < 32:
        if _map is None: _map = bg.plate('minimap', bg.minimap)
        n = 1200; M = _map.copy(); c = Cel(n, n); t = eio(q / 28.); tx, ty = 610, 560
        c.circle(tx, ty, 26, '#3fd36b'); fx.outline(c, ellipse(tx, ty, 26), 5, INK, 1)
        for k in range(5):
            a = k / 5 * 6.283 + .5; r0 = 430
            x = lerp(tx + math.cos(a) * r0, tx + math.cos(a) * 70, t); y = lerp(ty + math.sin(a) * r0, ty + math.sin(a) * 70, t)
            c.circle(x, y, 24, RED); fx.outline(c, ellipse(x, y, 24), 5, INK, k); c.stroke(np.array([[x, y], [lerp(x, tx, .35), lerp(y, ty, .35)]]), 4, RED, .5)
        pr = (q % 12) / 12.; c.ring(tx, ty, 40 + 220 * pr, 8, RED, 1 - pr); M = over(M, c.layer())
        im = cam(M, tx, ty, lerp(.95, 2.0, ei(q / 32., 2)), .08 * math.sin(q * .05))
        if (q // 4) % 2 == 0 and q > 18: im = im + rgb(RED) * .18
        im = put(im, T.text('5', 850, 420, 260, RED, 'title', stroke=10, scol=INK, shadow=(0, 12, '#000000'), scale=(1 + .3 * (1 - eo(seg(q, 12, 20))),) * 2), seg(q, 12, 16))
        im = put(im, T.text('ВРАГОВ', 850, 590, 64, CREAM, 'title', stroke=6, scol=INK), seg(q, 14, 18))
    elif q < 60:   # wide, low and tilted: the hero on the ridge, five silhouettes walking in
        u = q - 32; im = sky(); c = Cel(); ridge(c, 1180, '#1a0a12', 3, 40); ridge(c, 1380, '#0d0509', 5, 30); im = put(im, c.layer())
        for k in range(5):
            dep = .45 + .14 * k; ex = 1150 - 70 * k - u * (5 + 3 * k); ey = 1180 + 150 * dep
            p = rig.pose_keys((u + k * 7) % 16, [(0, 'walk'), (8, rig.POSES['walk'] | dict(ha=-22, hb=22, sa=-22, sb=22)), (16, 'walk')])
            im = put(im, rig.figure(ex, ey, 170 * dep, p, f + k * 9, d=-1, pal=rig.ENEMY, glow=.8, rimcol='#ff4a2a', wind=.5))
        hp = rig.breathe(rig.POSES['stand'], f); im = put(im, rig.figure(260, 1340, 300, hp, f, d=1, glow=.9, wind=1.))
        c = Cel(); fx.motes(c, f, 50, 21, '#ffb070', drift=(-30, -10), a=(.2, .6)); im = put(im, c.layer())
        im = cam(im, 540, 1150, 1.08 + .1 * eio(u / 28.), -.09)
    else:
        u = q - 60; op = 0.08 if u < 6 else min(1, .08 + (u - 6) / 3.)
        im = ramp(grid()[1] / H, [(0, '#0b0712'), (1, '#1a0f14')]); E = chars.hero_eyes(f, op, 1. if u > 9 else 0, look=-.2 if u < 18 else .1)
        E = layer_cam(E, W / 2, H / 2, 1.0 + .15 * eo(seg(u, 6, 36))); im = put(im, E)
        if u >= 8:
            c = Cel(); fx.focus_lines(c, W / 2, H / 2, 520, n=170, col='#ffffff', seed=u // 2, a=.55 * (1 - seg(u, 8, 36) * .6)); im = put(im, c.layer())
            sh = fx.shake(u, 22, 4, 4, 8); im = affine(im, 1, 0, tx=sh[0], ty=sh[1])
        if u in (8, 9): im = fx.impact(im, 'bw' if u == 8 else 'inv')
        im = im + glow(np.zeros_like(im), W / 2, H / 2, 600, ORG, .25 * seg(u, 8, 14))
    return caption(im, 2, q)


# ------------------------------------------------------------------ S4  ULT x5, RAMPAGE
KILLS = [26, 36, 46, 56, 66]


def kill_feed(im, q):
    for k, kq in enumerate(KILLS):
        if q < kq: break
        t = seg(q, kq, kq + 5); x = lerp(1300, 760, eo(t)); y = 300 + k * 108
        c = Cel(); c.fill(rect(x - 230, y - 44, x + 280, y + 44, 14), '#120c14', .92); c.fill(rect(x - 230, y - 44, x - 214, y + 44), ORG)
        fx.outline(c, rect(x - 230, y - 44, x + 280, y + 44, 14), 4, RED, k); im = put(im, c.layer())
        im = put(im, T.text('×%d' % (k + 1), x - 150, y, 52, GOLD, 'mono', stroke=4, scol=INK))
        im = put(im, T.text(['УБИЙСТВО', 'ДВОЙНОЕ', 'ТРОЙНОЕ', 'УЛЬТРА', 'РАМПАГА'][k], x + 60, y, 38, CREAM, 'title', stroke=3, scol=INK))
    return im


def fight_bg(q, tone=1.):
    x, y = grid()
    return ramp(np.clip(np.hypot(x - W / 2, y - H * .45) / 1300, 0, 1), [(0, '#6a1a10'), (.5, '#2a080c'), (1, '#07040a')]) * tone


# per kill: (camera zoom, rotation, hero side, framing)
KCAM = [(1.0, -.08, 1, 'side'), (1.7, .14, -1, 'blade'), (.9, .05, 1, 'behind'), (1.5, -.16, -1, 'low'), (1.2, .0, 1, 'side')]


def S4(f):
    q = f - START[3]
    if q < 14:        # anticipation, low angle, huge
        im = fight_bg(q, 1 + .3 * seg(q, 0, 14)); c = Cel(); fx.focus_lines(c, W / 2, 900, 380 - 12 * q, n=160, col='#07040a', seed=q // 2); im = put(im, c.layer())
        p = rig.pose_keys(q, [(0, 'stand'), (8, 'ready')], eo); F = rig.figure(W / 2 + 40, 1250, 560, p, f, d=1, glow=seg(q, 0, 14) + .3)
        F = rig.lowangle(F, .12); im = fx.aura(im, F, 22, ORG, .9 * seg(q, 2, 14)); im = put(im, F)
        im = cam(im, W / 2, 1000, 1 + .05 * q / 14., .04)
    elif q < 24:      # dash across, side view
        u = q - 14; im = fight_bg(q); c = Cel(); fx.speed_lines(c, 0., 140, 8, (600, 2000), '#07040a', q, a=.9); im = put(im, c.layer())
        F = rig.figure(lerp(-200, 1250, eio(u / 10.)), 1150, 360, rig.POSES['dash'], f, d=1, wind=1.4)
        im = put(im, fx.smear(F, -180, 0, 9))
    elif q < 76:      # five strikes, a new angle on each
        k = min(4, (q - 24) // 10); lq = q - KILLS[k] + 2; z, rot, side, kind = KCAM[k]
        im = fight_bg(q); c = Cel(); fx.speed_lines(c, .9 * side, 120, 8, (500, 1800), '#07040a', q, a=.85); im = put(im, c.layer())
        hp = rig.pose_keys(lq, [(0, 'wind'), (3, 'follow'), (9, 'follow')], eo)
        ep = rig.pose_keys(lq, [(0, 'walk'), (3, 'stagger'), (9, 'stagger')], eo)
        hx = W / 2 - side * 240; ex = W / 2 + side * (250 + 40 * seg(lq, 3, 10))
        E_ = rig.figure(ex, 1160 + 20 * seg(lq, 3, 9), 330, ep, f, d=-side, pal=rig.ENEMY, glow=.7, rimcol='#ff4a2a')
        if lq >= 3: E_ = fx.tint(E_, '#ffffff', .5 * (1 - seg(lq, 3, 8)), 'add') if hasattr(fx, 'tint') else E_
        im = put(im, E_)
        Hf = rig.figure(hx, 1180, 360, hp, f, d=side, wind=1.2)
        if lq < 3: Hf = fx.smear(Hf, 90 * side, -30, 7)
        im = fx.aura(im, Hf, 16, ORG, .7); im = put(im, Hf)
        c = Cel(); a0 = (k * 1.7) % 3
        fx.slash(c, (W / 2 - 520 * math.cos(a0), 900 - 600 * math.sin(a0)), (W / 2 + 520 * math.cos(a0), 1100 + 500 * math.sin(a0)), 70, seg(lq, 2, 8), '#fff4dc', ORG); im = put(im, c.layer())
        if lq >= 3:
            c = Cel(); fx.crack_web(c, ex, 1050, 500, 8, eo(seg(lq, 3, 9)), seed=k); im = put(im, c.layer(), .7)
            c = Cel(); fx.shards(c, ex, 1050, (lq - 3) / 24., 26, 1700, 30, seed=k, col='#07040a'); fx.shards(c, ex, 1050, (lq - 3) / 24., 16, 1400, 20, seed=k + 9, col=GOLD); im = put(im, c.layer())
        fy = 1000 if kind != 'blade' else 900
        if kind == 'behind': im = im[:, ::-1].copy()
        im = cam(im, W / 2 + (side * 60 if kind == 'blade' else 0), fy, z * (1 + .04 * lq / 10.), rot)
        if kind == 'low': im = rig.lowangle(np.dstack([im, np.ones(im.shape[:2], f32)]), .1)[..., :3] + fight_bg(q) * 0
        sh = fx.shake(q, 30, 6, 3, KILLS[k] + 1); im = affine(im, 1, 0, tx=sh[0], ty=sh[1])
        if lq in (3, 4): im = fx.impact(im, 'bw' if (lq + k) % 2 == 1 else 'red')
        im = kill_feed(im, q)
    else:             # landing -> rise to the final pose, RAMPAGE
        u = q - 76; im = fight_bg(q, 1.2); c = Cel(); fx.focus_lines(c, W / 2, 860, 380, n=200, col='#07040a', seed=u // 2); im = put(im, c.layer())
        c = Cel(); ridge(c, 1460, '#0d0509', 9, 20); fx.crack_web(c, W / 2, 1470, 700, 10, eo(seg(u, 0, 8)), seed=31, w=8); im = put(im, c.layer())
        p = rig.pose_keys(u, [(0, 'land'), (12, 'land'), (24, 'hero')], eio); p = rig.breathe(p, f, seg(u, 24, 30))
        F = rig.figure(W / 2 - 30, 1330, 430, p, f, d=1, wind=1.3); F = rig.lowangle(F, .1)
        im = fx.aura(im, F, 26, ORG, 1.); im = put(im, F)
        if u < 2: im = fx.impact(im, 'bw')
        t = seg(u, 14, 22); s = 1 + 1.6 * (1 - spring(t * 1.2, 9, 4.5))
        if u >= 14:
            sh = fx.shake(u, 26, 8, 4, 16)
            im = put(im, T.text('RAMPAGE', W / 2 + sh[0], 560 + sh[1], 135 * s, GOLD, 'title', stroke=12, scol=INK, shadow=(0, 18, '#3a0606'), rot=-.06))
            im = put(im, T.text('РАМПАГА!', W / 2, 720, 84, CREAM, 'title', stroke=7, scol=INK, rot=-.06), seg(u, 20, 24))
            c = Cel(); fx.shards(c, W / 2, 560, max(0, u - 16) / 24., 40, 2200, 30, seed=5, col=GOLD); im = put(im, c.layer())
            im = fx.shock_ring(im, W / 2, 560, 90 * max(0, u - 16), 60, 26 * (1 - seg(u, 16, 40)))
        if u in (16, 17): im = fx.impact(im, 'red' if u == 16 else 'bw')
        im = fx.chroma_split(im, 8 * (1 - seg(u, 16, 30)), W / 2, 700)
        im = cam(im, W / 2, 960, 1.0 + .06 * seg(u, 0, 44), .02)
        if u < 14: im = kill_feed(im, 75)
    return caption(im, 3, q)


# ------------------------------------------------------------------ S5  the moment sinks into the recording
def S5(f):
    q = f - START[4]; im = ramp(grid()[1] / H, [(0, '#0d0a1c'), (1, '#05040a')])
    off = q * 9; top = lerp(1500, 860, eio(seg(q, 6, 60)))
    c = Cel(); y0 = 520; bg.tape_strip(c, y0, 300, off, hl=2); im = put(im, c.layer())
    for k in range(-1, 5):
        xx = k * 360 - off % 360 + 180; hr = int(off // 360) + k + 1
        im = put(im, T.text('%d:00:00' % max(1, hr), xx, y0 + 150, 40, '#8b86a8', 'mono'))
    # the gold moment drops out of the strip and sinks
    t = seg(q, 14, 70); gx = 2 * 360 - off % 360 + 180 - (off // 360 - 0) * 0; gx = lerp(560, 540, t); gy = lerp(y0 + 150, 1500, ei(t, 1.7)); rot = .5 * t
    c = Cel(); card = xf(rect(-150, -100, 150, 100, 14), 1 - .3 * t, rot, gx, gy); fx.shape(c, card, GOLD, 5, INK, 3); Lg = c.layer()
    Lg = over(np.zeros((H, W, 3), f32), Lg) * 0 + 0 if False else Lg
    im = fx.aura(im, Lg, 20, GOLD, .7 * (1 - t)); im = put(im, Lg)
    im = put(im, T.text('×5', gx, gy, 90 * (1 - .3 * t), INK, 'mono', rot=rot))
    deep, m, lip = bg.sea(f, top=top); im = im * (1 - m[..., None]) + (deep * (1 - .0)) * m[..., None] + lip * (1 - m[..., None])
    # rings where it went under
    if gy > top:
        rq = q - (14 + 56 * ((top - y0 - 150) / (1500 - y0 - 150)) ** (1 / 1.7))
        c = Cel()
        for k in range(3):
            rr = 40 + 16 * (q % 40) + k * 70; c.ring(gx, top + 4, rr, 4, '#9cc4ff', max(0, .7 - rr / 900), ); 
        im = put(im, c.layer())
    im = put(im, T.text('ЧЕРЕЗ ЧАС', W / 2, 300, 96, CREAM, 'title', stroke=7, scol=INK), seg(q, 2, 8))
    return caption(im, 4, q)


# ------------------------------------------------------------------ S6  Klip dives after it
def S6(f):
    q = f - START[5]; x, y = grid()
    top = 520 if q < 24 else -400
    if q < 24:   # dive from above into the sea
        im = ramp(y / H, [(0, '#0d0a1c'), (1, '#05040a')]); deep, m, lip = bg.sea(f, top=top); im = im * (1 - m[..., None]) + deep * m[..., None] + lip
        t = seg(q, 0, 16); kx, ky = lerp(820, 540, t), lerp(-150, 700, ei(t, 1.6))
        K = chars.klip(kx, ky, 260, f, 'fierce', rot=lerp(.6, 3.0, t), squash=-.15); im = fx.aura(im, K, 14, '#ffffff', .4); im = put(im, K)
        if q >= 15:
            c = Cel(); r = np.random.default_rng(3)
            for k in range(14):
                a = -math.pi / 2 + r.normal(0, .7); v = r.uniform(300, 900); tt = (q - 15) / 24.
                px, py = 540 + math.cos(a) * v * tt, top + math.sin(a) * v * tt + 1200 * tt * tt
                c.fill(xf(ellipse(0, 0, 18, 40, 14), 1, a + math.pi / 2, px, py), '#e8f2ff')
            fx.outline(c, ellipse(540, top + 10, 120 + 30 * (q - 15), 26), 6, '#e8f2ff', 2); im = put(im, c.layer())
    else:        # underwater: the waveform of the stream, three marks
        u = q - 24; im = ramp(y / H, [(0, '#16295a'), (.5, '#0b1434'), (1, '#03050d')])
        sh_ = np.zeros((H, W), f32)
        for k in range(5): sh_ += np.exp(-((x - (200 + k * 200 + 40 * math.sin(f * .03 + k)) - (y * .25)) / 30) ** 2) * (1 - y / H)
        im = im + sh_[..., None] * rgb('#4a78d0') * .18
        wy = 1050; c = Cel(); xs = np.linspace(-20, W + 20, 220); off = u * 14
        amp = 50 + 30 * np.sin(xs / 37 + off * .02) * np.sin(xs / 91)
        for (px, a) in ((300, 1.), (560, 1.6), (820, 2.)):
            amp = amp + 340 * a * np.exp(-((xs - px + 0) / 45) ** 2) * seg(u, 6 + px / 40 - 7, 14 + px / 40 - 7)
        top_ = np.c_[xs, wy - amp]; bot = np.c_[xs[::-1], wy + amp[::-1]]
        c.fill(np.vstack([top_, bot]), '#3fd3c8', .85); c.line(top_, 4, '#bff6f0'); im = fx.aura(im, c.layer(), 18, TEAL, .6); im = put(im, c.layer())
        for k, (px, lab) in enumerate(((300, 'ПИК ЧАТА'), (560, 'КРИК'), (820, '×5'))):
            t = seg(u, 10 + k * 14, 16 + k * 14)
            if t <= 0: continue
            c = Cel(); c.ring(px, wy - 400, 60 + 40 * eo(t), 8, GOLD, t); c.circle(px, wy - 400, 46 * back(t), GOLD)
            fx.outline(c, ellipse(px, wy - 400, 46 * back(t)), 5, INK, k); im = put(im, c.layer())
            im = put(im, T.text(lab, px, wy - 520, 46 if k < 2 else 70, CREAM, 'title', stroke=5, scol=INK), t)
            pr = ((u - 10 - k * 14) % 16) / 16.; c = Cel(); c.ring(px, wy - 400, 70 + 150 * pr, 5, GOLD, (1 - pr) * .8); im = put(im, c.layer())
        kx = lerp(-100, 940, eio(u / 84.)); ky = 1380 + 60 * math.sin(u * .2)
        im = put(im, chars.klip(kx, ky, 220, f, 'fierce', rot=.25 + .1 * math.sin(u * .3)))
        c = Cel(); r = np.random.default_rng(f // 2)
        for k in range(22): bx = kx - 60 - r.uniform(0, 300); by = ky - r.uniform(-60, 120) - (u % 10) * 6; c.ring(bx, by, r.uniform(4, 14), 3, '#cfe6ff', .7)
        fx.motes(c, f, 60, 11, '#9cc4ff', drift=(0, -40), a=(.1, .4)); im = put(im, c.layer())
    return caption(im, 5, q)


# ------------------------------------------------------------------ S7  cut -> vertical clip with subtitles
def phone(im, cx, cy, w, h, f, t_cap=1., r=40):
    c = Cel(); body = rect(cx - w / 2 - 18, cy - h / 2 - 18, cx + w / 2 + 18, cy + h / 2 + 18, r + 14); fx.shape(c, body, '#121018', 6, INK, 2)
    scr = rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, r); im = put(im, c.layer())
    m = Cel(); m.fill(scr, '#ffffff'); M = m.layer()[..., 3:4]
    inner = ramp(grid()[1] / H, [(0, '#5a140e'), (1, '#140608')])
    hb = chars.hero_bust(cx, cy - h * .12, h * .2, f, wind=.6); inner = put(inner, hb)
    inner = put(inner, T.text('РАМПАГА!', cx, cy + h * .26, w * .13, GOLD, 'title', stroke=6, scol=INK), t_cap)
    inner = put(inner, T.text('5 убийств за 5 секунд', cx, cy + h * .36, w * .07, '#ffffff', 'ui', wght=800, stroke=4, scol=INK), t_cap)
    return im * (1 - M) + inner * M


def S7(f):
    q = f - START[6]; x, y = grid(); im = ramp(y / H, [(0, '#1a0f24'), (1, '#07040c')])
    if q < 26:   # scissors slash through the strip
        c = Cel(); bg.tape_strip(c, 820, 300, 200 + q * 4, hl=1); L = c.layer(); im = put(im, L)
        t = seg(q, 4, 16); c = Cel(); fx.slash(c, (180, 300), (420, 1700), 60, t, '#ffffff', None, .05); fx.slash(c, (900, 300), (660, 1700), 60, seg(q, 10, 22), '#ffffff', None, -.05); im = put(im, c.layer())
        K = chars.klip(lerp(200, 880, eo(seg(q, 4, 22))), lerp(700, 640, t), 230, f, 'fierce', rot=-.3); im = put(im, fx.smear(K, 120, 0, 7) if q < 18 else K)
        if q in (8, 15): im = fx.impact(im, 'bw')
        sh = fx.shake(q, 16, 3, 3, 8 if q < 15 else 15); im = affine(im, 1, 0, tx=sh[0], ty=sh[1])
    else:        # the cut piece rotates up into a vertical phone
        u = q - 26; t = eio(seg(u, 0, 20)); w_ = lerp(320, 600, t); h_ = lerp(220, 1066, t)
        c = Cel(); fx.focus_lines(c, W / 2, 900, 640, n=120, col=GOLD, seed=u // 3, a=.25); im = put(im, c.layer())
        im = phone(im, W / 2, 880, w_, h_, f, seg(u, 18, 26))
        im = put(im, chars.klip(900, 1430, 220, f, 'joy', arm=1., rot=.1 * math.sin(u * .3)))
        im = put(im, T.text('9:16', 210, 400, 90, CREAM, 'mono', stroke=6, scol=INK), seg(u, 20, 26))
    return caption(im, 6, q)


# ------------------------------------------------------------------ S8  bot CTA
def S8(f):
    q = f - START[7]; x, y = grid(); im = ramp(np.clip(np.hypot(x - W / 2, y - 800) / 1400, 0, 1), [(0, '#2a1a10'), (1, '#07040a')])
    c = Cel(); fx.focus_lines(c, W / 2, 800, 700, n=140, col=ORG, seed=q // 3, a=.18); im = put(im, c.layer())
    t = eo(seg(q, 0, 10)); yy = lerp(-400, 0, t)
    c = Cel(); card = rect(90, 170 + yy, 990, 560 + yy, 40); fx.shape(c, card, '#16121f', 5, INK, 1); c.circle(200, 290 + yy, 58, RED); im = put(im, c.layer())
    im = put(im, chars.klip(200, 296 + yy, 90, f, 'ok', legs=False))
    im = put(im, T.text('@sclipper_bot', 290, 270 + yy, 58, '#ffffff', 'ui', wght=850, anchor='lm'))
    im = put(im, T.text('бот-клипер', 290, 335 + yy, 36, '#9a94b8', 'ui', wght=600, anchor='lm'))
    tt = seg(q, 10, 18); n = int(len('twitch.tv/твой_стрим') * tt)
    c = Cel(); c.fill(rect(160, 410 + yy, 920, 510 + yy, 30), '#2a2442'); im = put(im, c.layer())
    im = put(im, T.text('twitch.tv/твой_стрим'[:n] + ('|' if q % 12 < 6 and tt < 1 else ''), 200, 460 + yy, 40, '#d8d2f0', 'ui', wght=600, anchor='lm'))
    for k in range(2):   # two clip previews
        s_ = seg(q, 22 + k * 6, 32 + k * 6)
        if s_ > 0: im = phone(im, lerp(W + 300, 330 + k * 420, eo(s_)), 980, 300, 533, f + k * 7, 1., 26)
    tc = seg(q, 44, 52); sc = 1 + .5 * (1 - spring(tc * 1.3, 10, 5))
    if tc > 0:
        c = Cel(); c.fill(xf(rect(-470, -80, 470, 80, 30), sc, -.03, W / 2, 1320), GOLD); fx.outline(c, xf(rect(-470, -80, 470, 80, 30), sc, -.03, W / 2, 1320), 7, INK, 3)
        im = fx.aura(im, c.layer(), 24, GOLD, .6); im = put(im, c.layer())
        im = put(im, T.text('ПЕРВЫЙ СТРИМ — БЕСПЛАТНО', W / 2, 1320, 42 * sc, INK, 'title', rot=-.03))
    im = put(im, T.text('ССЫЛКА В ПРОФИЛЕ', W / 2, 1455, 50, CREAM, 'title', stroke=5, scol=INK), seg(q, 56, 62))
    im = put(im, chars.klip(975, 1470 + 10 * math.sin(q * .2), 120, f, 'joy', arm=.7 + .3 * math.sin(q * .5), rot=.1))
    c = Cel(); r = np.random.default_rng(4)
    for k in range(26):
        ph = (q * .05 + r.random()) % 1; px = r.uniform(60, 1020); py = 1480 - ph * 1300; s_ = 10 * math.sin(ph * math.pi)
        c.fill(np.array([[px, py - s_ * 2], [px + s_ * .5, py], [px, py + s_ * 2], [px - s_ * .5, py]]), GOLD, .8)
    im = put(im, c.layer())
    return caption(im, 7, q)


SHOTS = [S1, S2, S3, S4, S5, S6, S7, S8]
GRADE = [('#1a2a6a', '#ffd9b0', .5), ('#1a2a6a', '#c8d8ff', .5), ('#2a0a1a', '#ffd0a0', .4), ('#3a0606', '#ffe0a0', .5),
         ('#0a1a4a', '#c8d8ff', .5), ('#0a2a4a', '#c8fff6', .4), ('#2a0a2a', '#ffe0b0', .4), ('#3a1a06', '#fff0c0', .4)]


def frame(f):
    i = max(k for k in range(8) if START[k] <= f)
    im = SHOTS[i](f)
    q = f - START[i]
    if q < 2 and i > 0: im = im * (.4 + .3 * q)   # hard cut with a 2-frame dip
    return finish(im, f, grade=GRADE[i], bloom=.36 if i in (3, 7) else .28)
