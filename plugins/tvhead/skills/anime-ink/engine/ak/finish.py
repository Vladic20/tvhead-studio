"""TV-anime compositing finish: diffusion, bloom/halation, lens split, vignette, split-tone grade, film grain."""
import numpy as np, cv2
from .core import rgb, f32, lum, grid

_gr = {}
_vg = {}


def _grain(h, w, seed):
    k = (h, w, seed)
    if k not in _gr:
        r = np.random.default_rng(1000 + seed); n = r.standard_normal((h + 64, w + 64)).astype(f32)
        n = cv2.GaussianBlur(n, (0, 0), .8); _gr[k] = n / n.std()
    return _gr[k]


def finish(img, f=0, bloom=.32, thr=.74, hal='#ffd2b8', soft=.14, ca=1.0, vig=.22, grade=None, sat=1.0, lift=.012, grain=.014):
    """img float RGB (may exceed 1) -> display-ready float RGB.
    grade = (shadow_hex, highlight_hex, amt): shadows pulled to one hue, highlights to another."""
    img = np.maximum(img.astype(f32), 0); h, w = img.shape[:2]
    q = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    if soft > 0:
        d = cv2.resize(cv2.GaussianBlur(q, (0, 0), 10), (w, h), interpolation=cv2.INTER_LINEAR)
        img = img + (np.maximum(img, 1 - (1 - np.clip(img, 0, 1)) * (1 - np.clip(d, 0, 1) * .5)) - img) * soft
    L = lum(img); hi = np.clip((L - thr) / (1 - thr), 0, 2)[..., None] * np.clip(img, 0, 1.6)
    q = cv2.resize(hi, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    b = .4 * cv2.GaussianBlur(q, (0, 0), 2.2) + .34 * cv2.GaussianBlur(q, (0, 0), 7) + .3 * cv2.GaussianBlur(q, (0, 0), 24)
    b = cv2.resize(b, (w, h), interpolation=cv2.INTER_LINEAR) * rgb(hal) * bloom
    img = 1 - (1 - np.minimum(img, 1.3)) * (1 - np.clip(b, 0, .95))
    if ca > 0:
        for c, s in ((0, 1 + ca / 1900.), (2, 1 - ca / 1900.)):
            img[..., c] = cv2.warpAffine(img[..., c], np.float32([[s, 0, (1 - s) * w / 2], [0, s, (1 - s) * h / 2]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    if (h, w) not in _vg:
        x, y = grid(h, w); d = np.sqrt(((x - w / 2) / (w * .62)) ** 2 + ((y - h / 2) / (h * .66)) ** 2)
        _vg[h, w] = (np.clip(d - .5, 0, 1) ** 1.5)[..., None]
    img = img * (1 - vig * 1.5 * _vg[h, w])
    if grade is not None:
        sh, hg, amt = grade; l = lum(np.clip(img, 0, 1))[..., None]
        img = img + amt * ((1 - l) ** 2 * (rgb(sh) - .5) * .5 + l ** 2 * (rgb(hg) - .5) * .35)
    if sat != 1: l = lum(img)[..., None]; img = l + (img - l) * sat
    img = lift + img * (1 - lift)
    kn, ce = .84, .985; img = np.where(img > kn, kn + (ce - kn) * np.tanh((img - kn) / (ce - kn)), img)
    r = np.random.default_rng(9000 + f); n = _grain(h, w, f % 6); ox, oy = int(r.integers(0, 64)), int(r.integers(0, 64))
    env = np.clip(1.1 - .9 * lum(np.clip(img, 0, 1)) ** 1.4, .18, 1.1)
    img = img + (n[oy:oy + h, ox:ox + w] * env * grain)[..., None]
    return np.clip(img, 0, 1)


def to8(img, f=0):
    d = np.random.default_rng(77 + f).random(img.shape[:2], dtype=f32)[..., None] - .5
    return np.clip(img * 255 + d + .5, 0, 255).astype(np.uint8)
