"""Anime face / eye / hair upgrade for ak3.vrm.Actor (VRoid models share one face UV layout).
    from ak3 import vrm as V, faces as F
    a = V.Actor('hero', 'hunter'); f = F.Face(a, 'hunter')      # look preset or dict(iris=..., marks=[...], hair=...)
    f.expr('rage')                                              # shape keys + iris / highlight / skin texture swaps
    f.hair('#2a1e3a', tip='#d8402a'); f.piece('ponytail')       # procedural recolour + extra pieces on the head bone
Textures are painted with numpy (blender/tex) at runtime from the model's own UVs and packed into the .blend."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector
from . import core as C
_BL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BL not in sys.path: sys.path.insert(0, _BL)
from tex import paint as P, eyes as TE, skin as TS

IRIS = {
    'ember':   dict(col='#d8642a', light='#ffd27a', dark='#3a0c06', ring='#8a2a10'),
    'crimson': dict(col='#c8102a', light='#ff8a6a', dark='#2a0408', ring='#6a0818'),
    'ice':     dict(col='#3a8ad8', light='#c8f4ff', dark='#0a1a3a', ring='#1a4a8a'),
    'jade':    dict(col='#2a9a6a', light='#c8ffd0', dark='#06281a', ring='#145a3a'),
    'violet':  dict(col='#8a4ad8', light='#f0c8ff', dark='#1a0a3a', ring='#4a1a8a'),
    'gold':    dict(col='#d8a020', light='#fff0a0', dark='#3a2006', ring='#8a5a10'),
    'demon':   dict(col='#d0102a', light='#ffb070', dark='#1a0206', ring='#5a0010', pupil='slit', glow=.8, sclera='#2a0a14'),
    'spirit':  dict(col='#2ac8e8', light='#e8ffff', dark='#06243a', ring='#0a6a8a', pupil='ring', glow=1.),
    'void':    dict(col='#5a5a6a', light='#d0d0e0', dark='#101018', ring='#2a2a3a', pupil='ring', striation=0., rings=0),
    'bloom':   dict(col='#e86aa8', light='#ffe0f0', dark='#3a0a24', ring='#8a2a5a', pupil='petal', glow=.5),
    'storm':   dict(col='#4ac0c8', light='#e0ffff', dark='#0a2a3a', ring='#1a6a7a', pupil='star', glow=.6),
}

# look = the character's resting face; expressions modify it
LOOKS = {
    'hunter':  dict(iris='ember', ink='#1a0c10', line=2., brow=1.5, marks=[('scar_eye', 1)], hl='tv',
                    hair=dict(base='#2a1e30', tip='#c8402a'), pieces=[('spiky', {})]),
    'mentor':  dict(iris='ice', ink='#2a3040', line=1.5, brow=1., marks=[], hl='soft',
                    hair=dict(base='#e8ecf4', tip='#7ab0e8'), pieces=[('ponytail', {})]),
    'girl':    dict(iris='gold', ink='#2a1008', line=2., brow=1., marks=[('dots', -1)], hl='sparkle', blush=.5,
                    hair=dict(base='#ff8a5a', tip='#ffe08a'), pieces=[('side', {})]),
    'villain': dict(iris='demon', ink='#14040a', line=2.5, brow=1.5, marks=[('demon_veins', 1), ('crest', 1)], hl='ring',
                    hair=dict(base='#f0c8d8', tip='#a01838'), pieces=[('spiky', dict(n=7, front=False))]),
    'brute':   dict(iris='jade', ink='#100a08', line=2.5, brow=2.5, bangs=False, marks=[('scar_cross', 1), ('stripes', 1)], hl='sharp',
                    hair=dict(base='#1a1a20', tip='#3ac08a'), pieces=[]),
    'spirit':  dict(iris='spirit', ink='#0a1a2a', line=2., brow=1., marks=[('tribal', 1)], hl='ring',
                    hair=dict(base='#1a2a4a', tip='#3ae0ff'), pieces=[('side', dict(sd=-1))]),
}

# expression = shape keys (Fcl_* suffix -> weight) + texture swaps
EXPR = {
    'calm':       dict(keys={}),
    'rage':       dict(keys={'BRW_Angry': 1, 'EYE_Angry': .9, 'MTH_Angry': .8, 'HA_Fung1': .8, 'MTH_A': .25}, pupil=.55, glow=.8, hl='none',
                       line=1., veins=.9, skin=['veins', 'rage_shadow']),
    'shock':      dict(keys={'EYE_Surprised': 1, 'BRW_Surprised': 1, 'MTH_Surprised': .7}, pupil=.35, iris_r=.62, hl='glint',
                       skin=['gloom', 'sweat'], drops=2),
    'crying':     dict(keys={'BRW_Sorrow': 1, 'EYE_Sorrow': .55, 'MTH_Sorrow': .8}, hl='sparkle', skin=['tears', 'blush']),
    'smirk':      dict(keys={'MTH_Fun': .7, 'BRW_Angry': .4, 'EYE_Angry': .25, 'EYE_Close_R': .35}, hl='sharp', skin=['blush_soft']),
    'determined': dict(keys={'BRW_Angry': .75, 'EYE_Angry': .45, 'MTH_Angry': .35}, hl='sharp', line=.5, skin=['rage_soft']),
    'focus':      dict(keys={'EYE_Close': 1, 'BRW_Angry': .45, 'MTH_Close': .6}, hl='none', skin=['rage_soft']),
}

def _arr(img):
    W, H = img.size; a = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(H, W, 4)

def _img(name, arr):
    H, W = arr.shape[:2]
    im = bpy.data.images.get(name)
    if im is None or tuple(im.size) != (W, H): im = bpy.data.images.new(name, W, H, alpha=True)
    im.pixels.foreach_set(np.ascontiguousarray(np.clip(arr, 0, 1), np.float32).ravel())
    im.pack(); return im

def _tube(path, radii, sides=6, flat=1., lobes=0, lobe_amp=0., up=None, ref=None):
    """swept tube with parallel-ish frames; ref(point)->reference 'normal' vector; returns V, F, UV"""
    path = [Vector(p) for p in path]; n = len(path); V, F, UV = [], [], []
    for i, p in enumerate(path):
        T = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        R = (ref(p) if ref else Vector(up or (0, 0, 1)))
        N = (R - T * R.dot(T)); N = N.normalized() if N.length > 1e-6 else T.orthogonal().normalized()
        B = T.cross(N); r = radii[i]
        for k in range(sides):
            th = 2 * math.pi * k / sides; m = 1 + lobe_amp * math.cos(lobes * th) if lobes else 1
            V.append(p + N * math.cos(th) * r * flat * m + B * math.sin(th) * r * m)
            UV.append((k / sides, i / (n - 1)))
    for i in range(n - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            F.append((a, b, b + sides, a + sides))
    F.append(tuple(range(sides))[::-1])
    return V, F, UV

class Face:
    def __init__(self, actor, look='hunter', **kw):
        self.a = actor; self.o = actor.face; self.L = dict(LOOKS[look] if isinstance(look, str) else look, **kw)
        I = self.L['iris']; self.iris_style = dict(IRIS[I] if isinstance(I, str) else I)
        self.cache = {}; self.extras = []; self.slots = {}; self.cur = None
        bpy.context.view_layer.update()  # Actor scale is not in matrix_world until the depsgraph runs
        self._geo(); self._materials()
        if self.L.get('hair'): self.hair(**self.L['hair'])
        for kind, opt in self.L.get('pieces', []): self.piece(kind, **opt)
        if self.L.get('cel_normals', True): self.cel_normals()
        self.expr('calm')

    # ---------- geometry ----------
    def _slot(self, key):
        for i, m in enumerate(self.o.data.materials):
            if m and key in m.name: return i
        return None

    def _geo(self):
        o = self.o; me = o.data; mw = o.matrix_world; uv = me.uv_layers.active.data
        W = [mw @ v.co for v in me.vertices]
        def polys(idx): return [p for p in me.polygons if p.material_index == idx]
        ew = self._slot('EyeWhite'); ps = polys(ew)
        sides = {}
        for p in ps:
            for li in p.loop_indices:
                u = uv[li].uv; sd = 0 if u.x < .5 else 1; sides.setdefault(sd, []).append(W[me.loops[li].vertex_index])
        cen = [sum(v, Vector()) / len(v) for v in sides.values()]
        cen.sort(key=lambda c: c.x)
        self.eyeR, self.eyeL = cen[0], cen[-1]; mid = (self.eyeL + self.eyeR) / 2; self.s = (self.eyeL.x - self.eyeR.x) / 2
        self.mid = mid
        xs = [w.x for w in W]; zs = [w.z for w in W]; ys = [w.y for w in W]
        self.r = (max(xs) - min(xs)) / 2
        self.hc = Vector((mid.x, mid.y + .85 * self.r, mid.z + .3 * self.r))
        self.crown = self.hc + Vector((0, 0, 1.12 * self.r))
        # skin position map (face space)
        sk = self._slot('_Face_'); im = self._tex(sk)
        Wt, Ht = im.size; Fm = np.zeros((Ht, Wt, 3), np.float32); Fm[..., :2] = 99.
        nrm = mw.to_3x3()
        for p in polys(sk):
            lis = list(p.loop_indices)
            q = [(uv[li].uv.x * Wt, uv[li].uv.y * Ht) for li in lis]
            a = [((W[me.loops[li].vertex_index].x - mid.x) / self.s, (W[me.loops[li].vertex_index].z - mid.z) / self.s,
                  max(0., -(nrm @ me.vertices[me.loops[li].vertex_index].normal).normalized().y)) for li in lis]
            for t in range(1, len(lis) - 1):
                self._raster(Fm, (q[0], q[t], q[t + 1]), (a[0], a[t], a[t + 1]))
        gx = np.abs(np.gradient(Fm[..., 0], axis=1)) + np.abs(np.gradient(Fm[..., 1], axis=1))
        gy = np.abs(np.gradient(Fm[..., 0], axis=0)) + np.abs(np.gradient(Fm[..., 1], axis=0))
        # keep marks off folded / rotated UV patches: face-space x must follow u and y follow v
        ok = Fm[..., 0] < 50
        du, dv = np.gradient(Fm[..., 0], axis=1), np.gradient(Fm[..., 1], axis=0)
        su, sv = np.sign(np.median(du[ok])), np.sign(np.median(dv[ok]))
        good = (su * du > .5 * gx) & (sv * dv > .5 * gy)
        Fm[..., 2] *= P.blur(good.astype(np.float32), 2) > .5
        self.F = Fm; self.Fpx = np.clip(np.maximum(gx, gy), .002, .05)
        # eye islands (pixel bbox, side +1 = character's left, u-direction sign)
        self.isl = {}
        for key in ('EyeIris', 'EyeHighlight', 'EyeWhite'):
            idx = self._slot(key); im = self._tex(idx); Wt, Ht = im.size; d = {}
            for p in polys(idx):
                for li in p.loop_indices:
                    u = uv[li].uv; d.setdefault(0 if u.x < .5 else 1, []).append((u.x * Wt, u.y * Ht, W[me.loops[li].vertex_index].x))
            out = []
            for pts in d.values():
                A = np.array(pts); x0, x1 = A[:, 0].min(), A[:, 0].max(); y0, y1 = A[:, 1].min(), A[:, 1].max()
                sgn = 1. if np.corrcoef(A[:, 0], A[:, 2])[0, 1] >= 0 else -1.
                out.append(dict(cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, rx=(x1 - x0) / 2, ry=(y1 - y0) / 2, side=1 if A[:, 2].mean() > mid.x else -1, sgn=sgn))
            self.isl[key] = out

    @staticmethod
    def _raster(Fm, q, a):
        (x0, y0), (x1, y1), (x2, y2) = q
        H, W = Fm.shape[:2]
        xa, xb = int(max(0, math.floor(min(x0, x1, x2)) - 1)), int(min(W, math.ceil(max(x0, x1, x2)) + 1))
        ya, yb = int(max(0, math.floor(min(y0, y1, y2)) - 1)), int(min(H, math.ceil(max(y0, y1, y2)) + 1))
        if xb <= xa or yb <= ya: return
        Y, X = np.mgrid[ya:yb, xa:xb].astype(np.float32) + .5
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9: return
        l0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / den
        l1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / den; l2 = 1 - l0 - l1
        ins = (l0 >= -.02) & (l1 >= -.02) & (l2 >= -.02)
        A = np.array(a, np.float32)
        val = l0[..., None] * A[0] + l1[..., None] * A[1] + l2[..., None] * A[2]
        sub = Fm[ya:yb, xa:xb]; sub[ins] = val[ins]

    def _tex(self, idx):
        m = self.o.data.materials[idx]
        return next(n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)

    # ---------- materials ----------
    def _materials(self):
        A = self.a.name; L = self.L
        spec = {  # key: (shade, amt, alpha)
            'EyeIris': (None, 0., True), 'EyeHighlight': (None, 0., True), 'EyeWhite': ('#b0a8d8', 0., False),
            '_Face_': (L.get('skin_shade', '#d2808a'), .42, False), 'Eyeline': (None, 0., True), 'Eyelash': (None, 0., True),
            'FaceBrow': (None, 0., True)}
        self.orig = {}
        for key, (sh, amt, al) in spec.items():
            idx = self._slot(key)
            if idx is None: continue
            img = self._tex(idx); self.orig[key] = _arr(img).copy()
            nimg = _img(f'{A}_{key}_tex', self.orig[key]); nimg.use_fake_user = True
            m = C.toon(f'{A}_{key}_anime', '#ffffff', sh or '#3a3070', amt, tex=nimg, alpha=al, split=.5, soft=.004)
            self.o.data.materials[idx] = m
            self.slots[key] = (m, next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'), next(n for n in m.node_tree.nodes if n.type == 'EMISSION'))
        ink = P.hexc(L.get('ink', '#1a0c10'))
        for key, w in (('Eyeline', L.get('line', 2.)), ('Eyelash', L.get('line', 2.) * .75), ('FaceBrow', L.get('brow', 1.5))):
            if key in self.orig: self._ink(key, w, ink)

    def _ink(self, key, w, ink):
        if key not in self.slots or self.slots[key][1].image.get('ak3_tag') == f'ink{w:.1f}': return
        o = self.orig[key]; a = TE.inkify(o[..., 3], w)
        arr = np.zeros_like(o); arr[..., :3] = ink[:3]; arr[..., 3] = a
        self._set(key, arr, f'ink{w:.1f}')

    def _set(self, key, arr, tag):
        """write into the slot's own image (no node-tree edit -> EEVEE keeps its compiled shader)"""
        if key not in self.slots or arr is None: return
        im = self.slots[key][1].image
        if im.get('ak3_tag') == tag: return
        im.pixels.foreach_set(np.ascontiguousarray(np.clip(arr, 0, 1), np.float32).ravel()); im.update(); im['ak3_tag'] = tag

    def _glow(self, key, k):
        if key in self.slots: self.slots[key][2].inputs[1].default_value = k

    def paint_eyes(self, pupil=1., iris_r=None, glow=None, hl=None, veins=0.):
        st = dict(self.iris_style); st['pupil_size'] = st.get('pupil_size', 1.) * pupil
        if iris_r: st['radius'] = iris_r
        if glow is not None: st['glow'] = max(st.get('glow', 0.), glow)
        hl = hl or self.L.get('hl', 'tv')
        tag = f'p{pupil:.2f}r{st.get("radius", .8):.2f}g{st.get("glow", 0):.2f}'
        def paint_isl(key, fn):
            base = self.orig[key]; H, W = base.shape[:2]; X, Y = P.grid(W, H); out = P.canvas(W, H)
            for I in self.isl[key]:
                lx = (X - I['cx']) / I['rx'] * I['sgn']; ly = (Y - I['cy']) / I['ry']
                sel = (np.abs(lx) <= 1.2) & (np.abs(ly) <= 1.2)
                ys, xs = np.where(sel.any(1))[0], np.where(sel.any(0))[0]
                sl = (slice(ys[0], ys[-1] + 1), slice(xs[0], xs[-1] + 1))
                out[sl] = fn(lx[sl], ly[sl], 1. / I['rx'], I)
            return out
        if 'EyeIris' in self.slots and (tag not in self.cache):
            self.cache[tag] = paint_isl('EyeIris', lambda x, y, p, I: TE.iris(x, y, p, **st))
        self._set('EyeIris', self.cache.get(tag), tag)
        self._glow('EyeIris', 1. + 3.5 * st.get('glow', 0.))
        htag = f'hl_{hl}_{st.get("radius", .8):.2f}'
        if htag not in self.cache:
            self.cache[htag] = paint_isl('EyeHighlight', lambda x, y, p, I: TE.highlight(x, y, p, hl, R=st.get('radius', .8)))
        self._set('EyeHighlight', self.cache[htag], htag)
        self._glow('EyeHighlight', 1.6)
        wtag = f'ew_{veins:.1f}'
        if wtag not in self.cache:
            self.cache[wtag] = paint_isl('EyeWhite', lambda x, y, p, I: TE.eye_white(x, y, p, col=st.get('sclera') or '#fbfaff',
                                         shadow='#4a1020' if st.get('sclera') else '#b4b0dc', veins=veins))
        self._set('EyeWhite', self.cache[wtag], wtag)

    def paint_skin(self, layers=(), tag='base'):
        if '_Face_' not in self.slots: return
        key = 'sk_' + tag
        if key not in self.cache:
            arr = self.orig['_Face_'].copy(); F, px = self.F, self.Fpx
            if self.L.get('clean', True): self._clean(arr)
            Lr = P.canvas(arr.shape[1], arr.shape[0])
            TS.cel_shadow(Lr, F, px, col=self.L.get('skin_shade', '#d2808a'), bangs=self.L.get('bangs', True))
            if self.L.get('blush'): TS.blush(Lr, F, px, self.L['blush'], hatch=False)
            for mk, sd in self.L.get('marks', []): TS.mark(Lr, F, px, mk, side=sd)
            for ly in layers:
                {'veins': lambda: (TS.veins(Lr, F, px), TS.veins(Lr, F, px, at=(-1.75, .7), sc=.45)), 'rage_shadow': lambda: TS.rage_shadow(Lr, F, px),
                 'rage_soft': lambda: TS.rage_shadow(Lr, F, px, .45), 'gloom': lambda: TS.gloom(Lr, F, px),
                 'sweat': lambda: TS.sweat(Lr, F, px), 'tears': lambda: TS.tears(Lr, F, px),
                 'blush': lambda: TS.blush(Lr, F, px, 1.), 'blush_soft': lambda: TS.blush(Lr, F, px, .45, hatch=False)}[ly]()
            P.comp(arr, Lr); arr[..., 3] = self.orig['_Face_'][..., 3]
            self.cache[key] = arr
        self._set('_Face_', self.cache[key], key)

    def _clean(self, arr):
        """remove the model's own coloured face decals (skin is red-dominant; tattoos/paint are not)"""
        c = arr[..., :3]; skin = (self.F[..., 0] < 50)
        dec = skin & ((c[..., 2] > c[..., 0] + .02) | (c[..., 1] > c[..., 0] + .02)) & (c.max(-1) > .25)
        if not dec.any(): return
        dec = P.dilate(dec.astype(np.float32), 3) > .5
        ref = np.median(c[skin & ~dec & (c.max(-1) > .6)], 0)
        c[dec] = ref

    # ---------- expressions ----------
    def keys(self, w):
        kb = self.o.data.shape_keys.key_blocks
        for k in kb[1:]:
            k.value = 0
            for suf, v in w.items():
                if k.name.endswith('Fcl_' + suf): k.value = v

    def expr(self, name, frame=None):
        E = EXPR[name] if isinstance(name, str) else name; self.cur = name
        self.keys(E.get('keys', {}))
        self.paint_eyes(E.get('pupil', 1.), E.get('iris_r'), E.get('glow'), E.get('hl'), E.get('veins', 0.))
        sk = E.get('skin', []); self.paint_skin(sk, '_'.join(sk) or 'base')
        ink = P.hexc(self.L.get('ink', '#1a0c10')); dl = E.get('line', 0.)
        self._ink('Eyeline', self.L.get('line', 2.) + dl, ink); self._ink('FaceBrow', self.L.get('brow', 1.5) + dl, ink)
        for o in self.extras:
            if o.get('ak3_drop'): o.hide_render = o.hide_viewport = True
        for i in range(E.get('drops', 0)): self.sweat(i)
        if frame is not None:
            for k in self.o.data.shape_keys.key_blocks[1:]: k.keyframe_insert('value', frame=frame)

    # ---------- head-bone attachments ----------
    def _attach(self, ob):
        A = self.a.arm; mw = ob.matrix_world.copy()
        ob.parent = A; ob.parent_type = 'BONE'; ob.parent_bone = 'J_Bip_C_Head'
        bpy.context.view_layer.update(); ob.matrix_world = mw; self.extras.append(ob); return ob

    def sweat(self, i=0):
        name = f'{self.a.name}_sweat{i}'
        ob = bpy.data.objects.get(name)
        if ob: ob.hide_render = ob.hide_viewport = False; return ob
        r = self.r; sd = 1 if i % 2 == 0 else -1
        p = self.hc + Vector((sd * (.86 + .05 * i) * r, -.92 * r, (-.2 + .25 * (i // 2)) * r))
        V, Fc, UV = _tube([p + Vector((0, 0, .16 * r)), p + Vector((0, 0, .05 * r)), p, p - Vector((0, 0, .06 * r)), p - Vector((0, 0, .1 * r))],
                          [0, .045 * r, .07 * r, .055 * r, 0.001], 10, up=(0, -1, 0))
        ob = C.new_mesh_obj(name, V, Fc, C.toon('sweat', '#cfeeff', '#5a8ad8', .5, '#ffffff', .6, spec=.8))
        C.outline(ob, .0012); ob['ak3_drop'] = 1
        return self._attach(ob)

    def piece(self, kind, col=None, tip=None, **kw):
        H = self.L.get('hair', {}); col = col or H.get('base', '#2a1e30'); tip = tip or H.get('tip', col)
        mat = self._grad_mat(f'{self.a.name}_{kind}', col, tip, kw.pop('tip_start', .45))
        r = self.r; hc = self.hc; parts = []
        ref = lambda p: (p - hc)
        if kind == 'spiky':
            n = kw.get('n', 13); R = np.random.default_rng(kw.get('seed', 4))
            for i in range(n):
                az = math.radians(-85 + 170 * i / max(n - 1, 1)) + R.uniform(-.08, .08); el = math.radians(R.uniform(0, 42))
                d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))  # az=0 -> back (+y)
                root = hc + Vector((d.x * .72, d.y * .75, d.z * .8)) * r
                tipp = hc + d * r * R.uniform(1.55, 1.9) + Vector((0, .6 * r, -.6 * r))
                pts = [root.lerp(tipp, t) + d * .3 * r * math.sin(math.pi * t) for t in np.linspace(0, 1, 7)]
                parts.append(_tube(pts, [.42 * r * (1 - t) ** 1.3 + .002 for t in np.linspace(0, 1, 7)], 6, .5, ref=ref))
            if kw.get('front', True):
                for i in range(4):
                    x = (-.55 + .37 * i) * r
                    root = hc + Vector((x * .8, -.35 * r, 1.0 * r)); tipp = hc + Vector((x * 1.25, -1.12 * r, .05 * r - abs(x) * .3))
                    pts = [root.lerp(tipp, t) + (root - hc).normalized() * .12 * r * math.sin(math.pi * t) for t in np.linspace(0, 1, 7)]
                    parts.append(_tube(pts, [.28 * r * (1 - t) + .002 for t in np.linspace(0, 1, 7)], 6, .4, ref=ref))
        elif kind == 'ponytail':
            L = kw.get('length', 4.2)
            tie = hc + Vector((0, .92 * r, .62 * r))
            ctrl = [tie, tie + Vector((0, .35 * r, .1 * r)), hc + Vector((0, 1.6 * r, -.3 * r)), hc + Vector((0, 1.7 * r, -L * .45 * r)), hc + Vector((0, 1.45 * r, -L * r))]
            pts = [Vector(p) for p in P.bez(*[np.array(c) for c in ctrl[:3]], n=6)] + [Vector(p) for p in P.bez(ctrl[2], ctrl[3], ctrl[4], n=10)[1:]]
            n = len(pts); rad = [.3 * r * (1 + .5 * math.sin(math.pi * min(1, i / n * 2.5))) * (1 - (i / (n - 1)) ** 2.2) + .003 for i in range(n)]
            parts.append(_tube(pts, rad, 15, 1., lobes=5, lobe_amp=.22, ref=lambda p: Vector((0, 1, 0))))
            band = [tie + Vector((math.cos(a) * .34 * r, .05 * r, math.sin(a) * .34 * r)) for a in np.linspace(0, 2 * math.pi, 17)]
            bo = C.new_mesh_obj(f'{self.a.name}_tie', *_tube(band, [.07 * r] * 17, 6)[:2], C.toon('tie', kw.get('tie', '#c02030'), '#3a0810', .5))
            C.outline(bo, .0015); self._attach(bo)
        elif kind == 'side':
            sd = kw.get('sd', 1); n = kw.get('n', 6)
            for i in range(n):
                t0 = i / (n - 1)
                pts = []
                for t in np.linspace(0, 1, 9):
                    az = sd * (-.5 + .5 * t0 + (1.25 + .35 * t0) * t); el = 1.15 - (1.05 + .3 * t0) * t ** 1.1
                    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
                    pts.append(hc + Vector((d.x * 1.06, d.y * 1.2, d.z * 1.1)) * r * (1.06 + .1 * t))
                parts.append(_tube(pts, [.34 * r * (1 - t) ** .9 + .002 for t in np.linspace(0, 1, 9)], 6, .3, ref=ref))
        else: raise KeyError(kind)
        V, Fc, UV = [], [], []
        for v, f, u in parts:
            o = len(V); V += v; Fc += [tuple(i + o for i in q) for q in f]; UV += u
        ob = C.new_mesh_obj(f'{self.a.name}_hair_{kind}', V, Fc, mat)
        uvl = ob.data.uv_layers.new(name='UV')
        for p in ob.data.polygons:
            for li in p.loop_indices: uvl.data[li].uv = UV[ob.data.loops[li].vertex_index]
        C.smooth(ob, 1); C.outline(ob, .0025)
        return self._attach(ob)

    def _grad_mat(self, name, col, tip, start=.45):
        t = np.linspace(0, 1, 256)[:, None, None] * np.ones((1, 4, 1))
        g = P.sstep(start, 1., t[..., 0])
        arr = np.ones((256, 4, 4), np.float32); arr[..., :3] = P.lerp(col, tip, g)
        return C.toon(name, col, '#3a2a60', .5, '#bcd4ff', .35, spec=.25, tex=_img(name + '_grad', arr), split=.5, soft=.004)

    # ---------- hair recolour ----------
    def hair(self, base, tip=None, light=None, shadow=None, tip_start=.6, tip_end=1.1):
        """luminance -> 3-colour ramp keeps strand detail; tip colour fades in with distance from the crown (head radii)"""
        light = light or tuple(min(1, c * 1.35 + .12) for c in P.hexc(base)[:3]); shadow = shadow or tuple(c * .45 for c in P.hexc(base)[:3])
        for o in self.a.meshes:
            if not any(m and 'HAIR' in m.name for m in o.data.materials): continue
            mw = o.matrix_world; at = o.data.attributes.get('ak3_tip') or o.data.attributes.new('ak3_tip', 'FLOAT', 'POINT')
            at.data.foreach_set('value', [(mw @ v.co - self.crown).length / (2 * self.r) for v in o.data.vertices])
            for m in o.data.materials:
                if not m or 'HAIR' not in m.name or not m.node_tree: continue
                nt = m.node_tree; N = nt.nodes; Lk = nt.links
                ti = next((n for n in N if n.type == 'TEX_IMAGE'), None)
                if ti is None or N.get('ak3_hair'): continue
                users = [l.to_socket for l in ti.outputs[0].links]
                bw = N.new('ShaderNodeRGBToBW'); bw.name = 'ak3_hair'; Lk.new(ti.outputs[0], bw.inputs[0])
                cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
                e[0].position, e[0].color = .15, P.hexc(shadow) if isinstance(shadow, str) else tuple(shadow) + (1,)
                e[1].position, e[1].color = .9, P.hexc(light) if isinstance(light, str) else tuple(light) + (1,)
                mid = e.new(.5); mid.color = P.hexc(base)
                for el in e: el.color = tuple(x ** 2.2 for x in el.color[:3]) + (1,)
                Lk.new(bw.outputs[0], cr.inputs[0]); out = cr.outputs[0]
                if tip:
                    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'ak3_tip'
                    mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; Lk.new(at.outputs['Fac'], mr.inputs[0])
                    mr.inputs[1].default_value, mr.inputs[2].default_value = tip_start, tip_end
                    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; Lk.new(mr.outputs[0], mx.inputs[0])
                    Lk.new(out, mx.inputs[6]); mx.inputs[7].default_value = C.hexc(tip); out = mx.outputs[2]
                for s in users: Lk.new(out, s)
                for n in N:  # drop CAST multiply tint, the ramp already sets the colour
                    if n.type == 'MIX' and n.blend_type == 'MULTIPLY' and n.inputs[0].default_value == 1. and n.inputs[6].is_linked \
                            and n.inputs[6].links[0].from_node.type == 'MIX' and n.inputs[6].links[0].from_node.blend_type == 'MIX':
                        n.inputs[0].default_value = 0.

    # ---------- cel face shading ----------
    def cel_normals(self, mix=.85):
        """transfer normals from a head ellipsoid onto the skin -> clean anime shadow shapes (no nose/cheek noise)"""
        o = self.o; sk = self._slot('_Face_'); r = self.r
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=self.hc + Vector((0, -.15 * r, -.25 * r)))
        sp = bpy.context.active_object; sp.name = f'{self.a.name}_facenorm'; sp.scale = (1.0 * r, 1.05 * r, 1.25 * r)
        sp.hide_render = True; sp.display_type = 'WIRE'; self._attach(sp)
        vg = o.vertex_groups.get('ak3_skin') or o.vertex_groups.new(name='ak3_skin')
        ids = {v for p in o.data.polygons if p.material_index == sk for v in p.vertices}
        vg.add(list(ids), 1., 'REPLACE')
        dt = o.modifiers.new('ak3_facenorm', 'DATA_TRANSFER'); dt.object = sp
        dt.use_loop_data = True; dt.data_types_loops = {'CUSTOM_NORMAL'}; dt.loop_mapping = 'POLYINTERP_NEAREST'
        dt.vertex_group = 'ak3_skin'; dt.mix_factor = mix
        names = [m.name for m in o.modifiers]; ink = next((i for i, m in enumerate(o.modifiers) if m.type == 'SOLIDIFY'), None)
        if ink is not None:
            try: o.modifiers.move(len(names) - 1, ink)
            except Exception:
                with bpy.context.temp_override(object=o): bpy.ops.object.modifier_move_to_index(modifier=dt.name, index=ink)

    def pack(self):
        """pack the repainted images before saving the .blend"""
        for m, ti, em in self.slots.values(): ti.image.pack()

def glow_pass(threshold=.9, size=.5, strength=1.):
    """compositor bloom so glowing irises / marks bleed light (EEVEE Next has no built-in bloom)"""
    sc = bpy.context.scene
    try:
        ng = bpy.data.node_groups.new('ak3_comp', 'CompositorNodeTree'); sc.compositing_node_group = ng
        N = ng.nodes; rl = N.new('CompositorNodeRLayers'); gl = N.new('CompositorNodeGlare')
        out = N.new('NodeGroupOutput'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        for k, v in (('Type', 'Bloom'), ('Threshold', threshold), ('Size', size), ('Strength', strength)):
            if k in gl.inputs: gl.inputs[k].default_value = v
        ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs['Image'], out.inputs[0])
    except Exception as e:
        print('glow_pass skipped:', e)
