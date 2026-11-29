"""python examples/cast_contact.py out/cast out/cast_contact.jpg [names]  |  ... poses out/poses out/poses.jpg kaito"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
mode = 'poses' if sys.argv[1] == 'poses' else 'cast'; a = sys.argv[2:] if mode == 'poses' else sys.argv[1:]
src, dst = a[0], a[1]
POSES = ('stance', 'dash', 'slash', 'block', 'jump-strike', 'hit-reaction')
if mode == 'cast':
    names = a[2].split(',') if len(a) > 2 else sorted({f.rsplit('_', 1)[0] for f in os.listdir(src) if f.endswith('_body.png')})
    tiles = [(n, [f'{src}/{n}_body.png', f'{src}/{n}_face.png']) for n in names]; cols = 7
else:
    n = a[2] if len(a) > 2 else 'kaito'; tiles = [(f'{n}: {p}', [f'{src}/{n}_{p}_body.png']) for p in POSES]; cols = 6
ims = [(lab, [Image.open(p).convert('RGB') for p in ps]) for lab, ps in tiles]
tw = ims[0][1][0].width; th = sum(i.height for i in ims[0][1]) + 28
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (tw * cols, th * rows), (8, 8, 14)); d = ImageDraw.Draw(sheet)
try: font = ImageFont.load_default(20)
except TypeError: font = ImageFont.load_default()
for k, (lab, st) in enumerate(ims):
    x, y = (k % cols) * tw, (k // cols) * th
    for im in st: sheet.paste(im, (x, y)); y += im.height
    d.text((x + 8, y + 2), lab, fill=(230, 230, 240), font=font)
sheet.save(dst, quality=90); print(dst, sheet.size)
