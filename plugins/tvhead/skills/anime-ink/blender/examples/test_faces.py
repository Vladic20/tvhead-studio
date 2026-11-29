"""Face close-ups of every expression for one actor.
blender -b -P examples/test_faces.py -- <cast key> <look> <out dir> [size] [render 0/1] [expr,expr] [samples]"""
import sys, os, time
sys.stdout.reconfigure(line_buffering=True)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector
from ak3 import core as C, vrm as V, faces as F
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
cast, look, out = (a + ['hunter', 'hunter', 'out/faces'])[:3]
size = int(a[3]) if len(a) > 3 else 400; do = (a[4] != '0') if len(a) > 4 else True
only = a[5].split(',') if len(a) > 5 else list(F.EXPR)
os.makedirs(out, exist_ok=True)
spp = int(a[6]) if len(a) > 6 else 2
V.CAST.setdefault('spirit', dict(vrm='sendagaya-shino', tint={}, haori=None))
V.CAST.setdefault('ronin', dict(vrm='darkness-shibu', tint={}, haori=None))
C.reset(size, size, spp); C.world('#1a1e34', .6)
if os.environ.get('AK3_HEAD_ONLY'):  # close-up previews: skip the procedural haori / visor (slow on CPU, out of frame)
    V.CAST[cast] = dict(V.CAST[cast], haori=None, visor=False)
act = V.Actor('A', cast, expr='calm')
t = time.time(); dbg = os.environ.get('AK3_DBG', '')
kw = {}
if 'nonorm' in dbg: kw['cel_normals'] = False
if 'nopieces' in dbg: kw['pieces'] = []
f = F.Face(act, look, **kw); print('#face built', round(time.time() - t, 1), 's')
if 'noglow' not in dbg: F.glow_pass(.95, .45, .6)
hc, r = f.hc, f.r
C.sun((-.5, .7, -.45), '#fff0e0', 3.2)
for L in (C.point(hc + Vector((7 * r, 12 * r, 2 * r)), '#4a8aff', 260, .3), C.point(hc + Vector((-6 * r, -6 * r, -2 * r)), '#ff6a3a', 60, .3)):
    L.data.use_shadow = False  # shadowed point lights take minutes per frame on CPU EEVEE
C.camera(hc + Vector((.9 * r, -8.5 * r, .1 * r)), hc + Vector((0, 0, -.3 * r)), 85)
for e in only:
    f.expr(e)
    if do:
        if os.environ.get('AK3_DUMP'):
            for k, (m, ti, em) in f.slots.items(): ti.image.save_render(f'{out}/tex_{e}_{k}.png')
        t = time.time(); C.render(f'{out}/{cast}_{look}_{e}.png'); print('#render', e, round(time.time() - t, 1), 's')
