"""Typography as drawn layers: heavy outlined anime titles, captions, UI labels (Pillow -> premult RGBA)."""
import os, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import ak
from .core import rgb, f32

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
FACE = dict(title='DelaGothicOne-Regular.ttf', mono='RubikMonoOne-Regular.ttf', ui='Inter.ttf', cond='Oswald.ttf', wide='Unbounded.ttf', russo='RussoOne-Regular.ttf')
_fc = {}


def font(face, px, wght=None):
    k = (face, int(px), wght)
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(FONTS, FACE.get(face, face)), int(px))
        if wght is not None:
            try: f.set_variation_by_axes([wght] if face != 'ui' else [14, wght])
            except Exception: pass
        _fc[k] = f
    return _fc[k]


def measure(s, face, px, wght=None, track=0):
    f = font(face, px, wght); b = f.getbbox(s)
    return b[2] - b[0] + track * max(0, len(s) - 1), b[3] - b[1]


def text(s, x, y, px, col='#ffffff', face='title', wght=None, stroke=0, scol='#07060a', anchor='mm', shadow=None,
         track=0, rot=0., scale=(1., 1.), alpha=1., w=None, h=None):
    """one line -> premult RGBA full frame.  shadow=(dx, dy, '#hex') hard offset shadow.  rot radians, scale (sx, sy) about (x,y)"""
    w = w or ak.W; h = h or ak.H; f = font(face, px, wght)
    pad = int(px * .6 + stroke * 2 + (abs(shadow[0]) + abs(shadow[1]) if shadow else 0))
    tw, th = measure(s, face, px, wght, track); W2, H2 = int(tw + pad * 2), int(px * 1.5 + pad * 2)
    im = Image.new('RGBA', (W2, H2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def draw(ox, oy, fill, sw, sc):
        if track == 0:
            d.text((W2 / 2 + ox, H2 / 2 + oy), s, font=f, fill=fill, anchor='mm', stroke_width=sw, stroke_fill=sc); return
        cx = W2 / 2 - tw / 2 + ox
        for ch in s:
            cw = f.getlength(ch); d.text((cx + cw / 2, H2 / 2 + oy), ch, font=f, fill=fill, anchor='mm', stroke_width=sw, stroke_fill=sc); cx += cw + track
    hexa = lambda c: tuple(int(v * 255) for v in rgb(c)) + (255,)
    if shadow: draw(shadow[0], shadow[1], hexa(shadow[2]), stroke, hexa(shadow[2]))
    draw(0, 0, hexa(col), stroke, hexa(scol))
    a = np.asarray(im, np.uint8).astype(f32) / 255.; a[..., :3] *= a[..., 3:4]; a *= alpha
    ax = {'l': 0, 'm': .5, 'r': 1}[anchor[0]]; ay = {'t': 0, 'm': .5, 'b': 1}[anchor[1]]
    cx, cy = x + (.5 - ax) * tw, y + (.5 - ay) * th
    M = cv2.getRotationMatrix2D((W2 / 2, H2 / 2), -math.degrees(rot), 1.); M[0, :2] *= scale[0]; M[1, :2] *= scale[1]
    M[0, 2] = cx - (M[0, 0] * W2 / 2 + M[0, 1] * H2 / 2); M[1, 2] = cy - (M[1, 0] * W2 / 2 + M[1, 1] * H2 / 2)
    return cv2.warpAffine(a, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


def put(base, L, op=1.):
    a = L[..., 3:4] * op; return base * (1 - a) + L[..., :3] * op
