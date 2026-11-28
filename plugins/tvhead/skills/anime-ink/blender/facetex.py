"""Anime face textures (front-projected decals for 3-D heads). u = x/(2*0.11)+.5, v = z/(2*0.14)+.5 in head space.
Run with the anime venv: python facetex.py -> tex/face_<style>_<expr>.png"""
import cairo, math, os, sys
S = 1024
HW, HH = .11, .14
def px(x, z): return (x / (2 * HW) + .5) * S, (1 - (z / (2 * HH) + .5)) * S
def rgb(h, a=1.):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)

STY = {
 'hunter':  dict(iris='#c8602a', iris2='#ffcf7a', lash='#140a0a', brow='#1a0e10', ew=.037, eh=.031, tilt=4, mouth='#7a2a2a'),
 'mentor':  dict(iris='#2a7ad8', iris2='#bfefff', lash='#e8eef8', brow='#e8eef8', ew=.036, eh=.030, tilt=0, mouth='#6a3030', lashc='#3a4050'),
 'girl':    dict(iris='#b07020', iris2='#ffe2a0', lash='#1a0c08', brow='#7a3a18', ew=.040, eh=.036, tilt=-2, mouth='#a03a3a'),
 'brute':   dict(iris='#5a3a20', iris2='#c89a60', lash='#100a08', brow='#100a08', ew=.030, eh=.020, tilt=6, mouth='#5a2020'),
 'villain': dict(iris='#d01830', iris2='#ff9a6a', lash='#0a0406', brow='#a01828', ew=.035, eh=.024, tilt=12, mouth='#5a1018', marks=1),
 'streamer':dict(iris='#4a8a50', iris2='#c0f0b0', lash='#140c0a', brow='#3a2010', ew=.036, eh=.031, tilt=0, mouth='#8a3030'),
}

def eye(c, st, side, ex):
    ew, eh = st['ew'] * 1.3, st['eh'] * 1.35
    cx, cz = side * .044, -.010
    X, Y = px(cx, cz); w = ew / (2 * HW) * S; h = eh / (2 * HH) * S
    tilt = math.radians(st['tilt'] + (14 if ex in ('angry', 'shout') else 0)) * side
    c.save(); c.translate(X, Y); c.rotate(-tilt if side > 0 else -tilt)
    s = side
    if ex == 'closed' or ex == 'smile':
        c.set_source_rgba(*rgb(st.get('lashc', st['lash'])))
        c.set_line_width(h * .16); c.set_line_cap(cairo.LINE_CAP_ROUND)
        bend = -1 if ex == 'smile' else 1
        c.move_to(-w * .55, 0); c.curve_to(-w * .2, h * .35 * bend, w * .2, h * .35 * bend, w * .55, -h * .05)
        c.stroke(); c.restore(); return
    top = .5 if ex != 'angry' else .32
    if ex == 'shout': top = .42
    if ex == 'wide': top = .6
    # sclera
    def lid():
        c.move_to(-w * .55 * s, h * .05)
        c.curve_to(-w * .35 * s, -h * top * 1.1, w * .3 * s, -h * top * 1.15, w * .58 * s, -h * top * .55)
        c.curve_to(w * .6 * s, h * .1, w * .45 * s, h * .45, w * .05 * s, h * .48)
        c.curve_to(-w * .3 * s, h * .48, -w * .5 * s, h * .3, -w * .55 * s, h * .05)
        c.close_path()
    lid(); c.set_source_rgba(*rgb('#fbf8ff')); c.fill_preserve(); c.save(); c.clip()
    # lid shadow band
    c.set_source_rgba(*rgb('#9a90c0', .75)); c.rectangle(-w, -h, 2 * w, h * (1 - top) * .55 + h * .02); c.fill()
    # iris
    ir_x, ir_y = w * .30, h * .50
    ox = {'look_l': -w * .12, 'look_r': w * .12}.get(ex, 0)
    small = .62 if ex in ('shout', 'wide', 'scared') else 1.
    c.save(); c.translate(ox, h * .06); c.scale(ir_x * small, ir_y * small)
    g = cairo.LinearGradient(0, -1, 0, 1)
    g.add_color_stop_rgba(0, *rgb('#140814')); g.add_color_stop_rgba(.45, *rgb(st['iris'])); g.add_color_stop_rgba(1, *rgb(st['iris2']))
    c.arc(0, 0, 1, 0, 2 * math.pi); c.set_source(g); c.fill()
    # striations
    c.set_source_rgba(*rgb(st['iris2'], .45)); c.set_line_width(.04)
    for k in range(14):
        a = k / 14 * 2 * math.pi
        c.move_to(.35 * math.cos(a), .35 * math.sin(a)); c.line_to(.85 * math.cos(a), .85 * math.sin(a)); c.stroke()
    c.arc(0, 0, 1, 0, 2 * math.pi); c.set_source_rgba(*rgb('#0a0410')); c.set_line_width(.11); c.stroke()
    c.arc(0, .05, .40, 0, 2 * math.pi); c.set_source_rgba(*rgb('#07030a')); c.fill()
    c.restore()
    # highlights
    c.set_source_rgba(1, 1, 1, .97)
    c.save(); c.translate(ox - ir_x * .35 * s, -h * .16); c.scale(ir_x * .38, ir_y * .30); c.arc(0, 0, 1, 0, 2 * math.pi); c.fill(); c.restore()
    c.save(); c.translate(ox + ir_x * .45 * s, h * .30); c.scale(ir_x * .16, ir_y * .12); c.arc(0, 0, 1, 0, 2 * math.pi); c.fill(); c.restore()
    c.restore()
    # upper lash: thick tapered stroke + outer flick
    c.set_source_rgba(*rgb(st['lash']))
    c.move_to(-w * .60 * s, h * .12)
    c.curve_to(-w * .35 * s, -h * top * 1.22, w * .3 * s, -h * top * 1.3, w * .66 * s, -h * top * .62)
    c.line_to(w * .80 * s, -h * top * .40)
    c.line_to(w * .62 * s, -h * top * .36)
    c.curve_to(w * .3 * s, -h * top * 1.0, -w * .35 * s, -h * top * .95, -w * .58 * s, h * .14)
    c.close_path(); c.fill()
    # crease
    c.set_line_width(h * .035); c.set_source_rgba(*rgb(st['lash'], .7))
    c.move_to(-w * .25 * s, -h * top * 1.38); c.curve_to(0, -h * top * 1.55, w * .3 * s, -h * top * 1.45, w * .5 * s, -h * top * 1.1); c.stroke()
    # lower lash
    c.set_line_width(h * .045); c.set_source_rgba(*rgb(st['lash'], .8))
    c.move_to(w * .5 * s, h * .28); c.curve_to(w * .3 * s, h * .5, -w * .05 * s, h * .52, -w * .2 * s, h * .48); c.stroke()
    c.restore()

def brow(c, st, side, ex):
    a = {'angry': 22, 'shout': 26, 'scared': -18, 'sad': -14}.get(ex, 4)
    X, Y = px(side * .043, .040 + (.004 if ex in ('wide', 'scared') else 0) - (.006 if ex in ('angry', 'shout') else 0))
    c.save(); c.translate(X, Y); c.rotate(math.radians(a) * side)
    L = st['ew'] / (2 * HW) * S * 1.15
    c.set_source_rgba(*rgb(st['brow']))
    c.move_to(-L * .5 * side, L * .04); c.curve_to(-L * .1 * side, -L * .14, L * .3 * side, -L * .14, L * .55 * side, -L * .02)
    c.line_to(L * .5 * side, L * .04); c.curve_to(L * .2 * side, -L * .04, -L * .1 * side, -L * .02, -L * .5 * side, L * .12)
    c.close_path(); c.fill(); c.restore()

def mouth(c, st, ex):
    X, Y = px(0, -.074)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    if ex in ('shout', 'scared'):
        w, h = 46, 62 if ex == 'shout' else 40
        c.save(); c.translate(X, Y + 8); c.scale(w, h)
        c.move_to(-1, -.4); c.curve_to(-.6, -.75, .6, -.75, 1, -.4); c.curve_to(.8, .7, -.8, .7, -1, -.4); c.close_path(); c.restore()
        c.set_source_rgba(*rgb('#3a0a10')); c.fill_preserve(); c.save(); c.clip()
        c.set_source_rgba(*rgb('#c84a5a')); c.arc(X, Y + 50, 34, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(1, 1, 1, 1); c.rectangle(X - 50, Y - 40, 100, 20); c.fill()
        c.restore()
        c.save(); c.translate(X, Y + 8); c.scale(w, h)
        c.move_to(-1, -.4); c.curve_to(-.6, -.75, .6, -.75, 1, -.4); c.curve_to(.8, .7, -.8, .7, -1, -.4); c.close_path(); c.restore()
        c.set_source_rgba(*rgb('#1a0608')); c.set_line_width(5); c.stroke()
    elif ex == 'grin':
        c.move_to(X - 40, Y - 6); c.curve_to(X - 15, Y + 22, X + 15, Y + 22, X + 40, Y - 6); c.close_path()
        c.set_source_rgba(*rgb('#2a0a10')); c.fill_preserve(); c.set_line_width(4); c.stroke()
        c.set_source_rgba(1, 1, 1, 1); c.move_to(X - 34, Y - 3); c.line_to(X + 34, Y - 3); c.line_to(X + 28, Y + 5); c.line_to(X - 28, Y + 5); c.fill()
    elif ex == 'smile':
        c.set_source_rgba(*rgb('#3a1418')); c.set_line_width(5)
        c.move_to(X - 26, Y - 4); c.curve_to(X - 8, Y + 10, X + 8, Y + 10, X + 26, Y - 4); c.stroke()
    else:
        c.set_source_rgba(*rgb('#3a1418', .9)); c.set_line_width(5)
        k = -6 if ex in ('angry',) else 2
        c.move_to(X - 22, Y + k * .3); c.curve_to(X - 6, Y + k, X + 6, Y + k, X + 22, Y + k * .3); c.stroke()

def nose(c):
    X, Y = px(.006, -.040)
    c.set_source_rgba(*rgb('#b06a6a', .8)); c.set_line_width(4)
    c.move_to(X, Y - 26); c.line_to(X - 6, Y); c.line_to(X + 4, Y + 3); c.stroke()

def extras(c, st, ex):
    for s in (-1, 1):
        X, Y = px(s * .056, -.036)
        g = cairo.RadialGradient(X, Y, 2, X, Y, 46); g.add_color_stop_rgba(0, 1, .45, .5, .35); g.add_color_stop_rgba(1, 1, .45, .5, 0)
        c.set_source(g); c.arc(X, Y, 46, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(.85, .3, .35, .5); c.set_line_width(3)
        for k in range(3):
            c.move_to(X - 18 + k * 12, Y + 8); c.line_to(X - 10 + k * 12, Y - 8); c.stroke()
    if st.get('marks'):
        c.set_source_rgba(*rgb('#1a0608'))
        for s in (-1, 1):
            for k in range(2):
                X, Y = px(s * .055, -.026 - k * .012)
                c.move_to(X - 30 * s, Y); c.line_to(X + 34 * s, Y - 4); c.line_to(X + 30 * s, Y + 5); c.close_path(); c.fill()
        X, Y = px(0, .062)
        c.move_to(X, Y - 24); c.line_to(X + 16, Y); c.line_to(X, Y + 24); c.line_to(X - 16, Y); c.close_path(); c.fill()
    if ex in ('shout', 'angry'):
        c.set_source_rgba(*rgb('#6a3040', .55)); c.set_line_width(3)
        X, Y = px(0, .044)
        for d in (-12, 0, 12):
            c.move_to(X + d, Y - 20); c.line_to(X + d * .6, Y + 10); c.stroke()

def make(style, ex, out):
    st = STY[style]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(surf)
    if style != 'mentor' or ex == 'eyes':
        for s in (-1, 1): eye(c, st, s, ex)
    for s in (-1, 1): brow(c, st, s, ex)
    nose(c); mouth(c, st, ex); extras(c, st, ex)
    surf.write_to_png(out)

if __name__ == '__main__':
    os.makedirs('tex', exist_ok=True)
    for st in STY:
        for ex in ('calm', 'angry', 'shout', 'closed', 'smile', 'wide', 'grin', 'eyes'):
            make(st, ex, f'tex/face_{st}_{ex}.png')
    print('ok')
