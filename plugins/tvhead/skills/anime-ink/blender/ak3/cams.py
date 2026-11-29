"""Anime camera grammar for vertical 9:16 shorts: shot presets framed on an Actor (or any point/object),
a keyframed camera rig (pivot -> track-to target, child camera for roll + shake) and TV-anime camera moves.
Characters are usually animated on twos/threes while the camera moves on ones: see step()/on_twos()."""
import bpy, math, random
from mathutils import Vector, noise
from . import core as C

# ---------- subjects ----------
PARTS = {'eye': 'J_Adj_L_FaceEye', 'eye_R': 'J_Adj_R_FaceEye', 'head': 'J_Bip_C_Head', 'neck': 'J_Bip_C_Neck',
         'chest': 'J_Bip_C_UpperChest', 'spine': 'J_Bip_C_Spine', 'hips': 'J_Bip_C_Hips',
         'hand_R': 'J_Bip_R_Hand', 'hand_L': 'J_Bip_L_Hand', 'foot_R': 'J_Bip_R_Foot', 'foot_L': 'J_Bip_L_Foot'}
OFFS = {'face': ('head', (0, -.02, .07)), 'eye': ('head', (.032, -.085, .065)), 'eye_R': ('head', (-.032, -.085, .065)),
        'top': ('head', (0, 0, .2)), 'feet': ('hips', None)}

def focus(subj, part='head'):
    """world point of a subject: Actor part (PARTS/OFFS names), Object (+height via part=float) or xyz tuple."""
    if isinstance(subj, (tuple, list, Vector)): return Vector(subj)
    if hasattr(subj, 'root') and not hasattr(subj, 'arm'): subj = subj.root  # cast.Creature
    if hasattr(subj, 'arm'):
        bpy.context.view_layer.update()
        if part == 'feet':
            p = subj.arm.matrix_world.translation.copy(); return p
        base, off = OFFS.get(part, (part, None))
        bn = PARTS.get(base, base)
        if off is None and bn in subj.pb and part in PARTS and part.startswith('eye'): off = None
        if bn not in subj.pb: bn, off = PARTS['head'], OFFS.get(part, ('', (0, 0, 0)))[1]
        p = subj.bone_world(bn)
        if off: p = p + subj.arm.matrix_world.to_3x3() @ Vector(off)
        return p
    p = subj.matrix_world.translation.copy()
    if isinstance(part, (int, float)): p.z += part
    return p

def facing(subj):
    """unit horizontal forward vector (VRM models face -Y in their own space)."""
    if isinstance(subj, (tuple, list, Vector)): return Vector((0, -1, 0))
    o = subj.arm if hasattr(subj, 'arm') else getattr(subj, 'root', subj)
    bpy.context.view_layer.update()
    f = o.matrix_world.to_3x3() @ Vector((0, -1, 0)); f.z = 0
    return f.normalized() if f.length > 1e-6 else Vector((0, -1, 0))

def _around(c, fwd, yaw, dist, z=None, dz=0.):
    """point at `dist` from c in the direction fwd rotated by yaw degrees (+ = subject's right side seen from front)."""
    a = math.radians(yaw)
    d = Vector((fwd.x * math.cos(a) - fwd.y * math.sin(a), fwd.x * math.sin(a) + fwd.y * math.cos(a), 0))
    p = c + d * dist
    p.z = (c.z + dz) if z is None else z
    return p

# ---------- shot grammar ----------
def _sh(loc, target, lens, roll=0., fstop=8.):
    return dict(loc=tuple(loc), target=tuple(target), lens=lens, roll=roll, fstop=fstop)

def eye_ecu(s, side=1, eye='eye', **k):
    """extreme close-up of one eye, almost frontal, razor DOF."""
    t = focus(s, eye); f = facing(s)
    return _sh(_around(t, f, 6 * side, k.get('dist', .2), dz=.004), t, k.get('lens', 85), k.get('roll', 0), 1.4)

def face_cu(s, side=1, **k):
    """face close-up (head + collar), 3/4 view."""
    t = focus(s, 'face'); f = facing(s)
    return _sh(_around(t, f, 22 * side, k.get('dist', .62), dz=.01), t - Vector((0, 0, .03)), k.get('lens', 50), k.get('roll', 0), 2.)

def hand_insert(s, side=1, hand='hand_R', **k):
    """insert on the hand (grip on the hilt, clenched fist), from the outside and a bit above."""
    t = focus(s, hand); f = facing(s)
    return _sh(_around(t, f, -60 * side if hand == 'hand_R' else 60 * side, k.get('dist', .42), dz=.14), t, k.get('lens', 50), 0, 2.)

def ots(s, other, side=1, **k):
    """over-the-shoulder of `s` looking at `other`'s face; s's shoulder blurred in the foreground."""
    a, b = focus(s, 'head'), focus(other, 'face')
    d = (b - a); d.z = 0; d.normalize(); r = Vector((d.y, -d.x, 0)) * side
    loc = a - d * k.get('back', .7) + r * .32 + Vector((0, 0, .02))
    aim = b - Vector((0, 0, .1)); hd = (aim - loc).xy.length
    # a towering `other`: cap the tilt (~15 deg) so the shoulder stays in the bottom of the frame
    aim.z = min(aim.z, loc.z + hd * k.get('tilt', .27))
    return _sh(loc, aim, k.get('lens', 40), k.get('roll', 0), 2.8)

def low_hero(s, side=1, **k):
    """low-angle hero shot: lens near the ground, wide lens, figure towers over the frame."""
    t = focus(s, 'chest'); f = facing(s); g = focus(s, 'feet')
    return _sh(_around(t, f, 28 * side, k.get('dist', 2.0), z=g.z + .22), t + Vector((0, 0, .25)), k.get('lens', 20), k.get('roll', -4 * side), 8.)

def high_angle(s, side=1, **k):
    """high angle looking down: smallness, defeat, overview of a stance."""
    t = focus(s, 'hips'); f = facing(s)
    return _sh(_around(t, f, 32 * side, k.get('dist', 2.0), dz=k.get('up', 2.6)), t, k.get('lens', 26), 0, 8.)

def dutch(s, side=1, **k):
    """Dutch (canted) medium shot: unease, rage, impact frames."""
    t = focus(s, 'chest'); f = facing(s)
    return _sh(_around(t, f, -30 * side, k.get('dist', 1.75), dz=-.12), t + Vector((0, 0, .05)), k.get('lens', 32), k.get('roll', 24 * side), 8.)

def medium(s, side=1, **k):
    """waist-up medium shot."""
    t = focus(s, 'chest'); f = facing(s)
    return _sh(_around(t, f, 25 * side, k.get('dist', 1.5), dz=0), t, k.get('lens', 35), 0, 5.6)

def full(s, side=1, **k):
    """full figure, head to toe, slightly low."""
    t = focus(s, 'hips'); f = facing(s)
    return _sh(_around(t, f, 30 * side, k.get('dist', 3.6), dz=-.25), t + Vector((0, 0, .1)), k.get('lens', 30), 0, 8.)

def wide(s, side=1, **k):
    """wide establishing shot: set first, figure small in the lower third."""
    t = focus(s, 'hips'); f = facing(s)
    return _sh(_around(t, f, 35 * side, k.get('dist', 11), dz=k.get('up', 1.2)), t + Vector((0, 0, k.get('look_up', 2.2))), k.get('lens', 18), 0, 16.)

def monster_wide(s, other, side=1, **k):
    """monster-scale wide: low behind the small hero, looking up at a huge `other` (creature object or Actor)."""
    h = focus(s, 'hips'); m = focus(other, k.get('other_h', 3.)) if not hasattr(other, 'arm') else focus(other, 'head')
    d = m - h; d.z = 0; d.normalize(); r = Vector((d.y, -d.x, 0)) * side
    loc = h - d * k.get('back', 3.2) + r * .9; loc.z = h.z - .6
    return _sh(loc, m, k.get('lens', 16), k.get('roll', 3 * side), 16.)

SHOTS = dict(eye_ecu=eye_ecu, face_cu=face_cu, hand_insert=hand_insert, ots=ots, low_hero=low_hero, high_angle=high_angle,
             dutch=dutch, medium=medium, full=full, wide=wide, monster_wide=monster_wide)

def shot(name, s, other=None, side=1, **k):
    fn = SHOTS[name]
    return fn(s, other, side, **k) if name in ('ots', 'monster_wide') else fn(s, side, **k)

# ---------- fcurves (Blender 4.4+ slotted actions and legacy) ----------
def fcurves(idb):
    ad = getattr(idb, 'animation_data', None)
    if not ad or not ad.action: return []
    try:
        from bpy_extras.anim_utils import action_get_channelbag_for_slot
        cb = action_get_channelbag_for_slot(ad.action, ad.action_slot)
        return list(cb.fcurves) if cb else []
    except ImportError:
        return list(ad.action.fcurves)

def set_interp(idb, frame, interp='BEZIER', easing='AUTO', path=None):
    for fc in fcurves(idb):
        if path and not fc.data_path.endswith(path): continue
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < .01:
                kp.interpolation = interp
                if easing: kp.easing = easing
    # editing keys re-tags the action: flush now, or the next depsgraph update re-evaluates the curves and
    # overwrites values that were set but not keyed yet
    bpy.context.view_layer.update()

def hold_before(idb, frame, path=None):
    """turn the last key before `frame` into CONSTANT -> a hard cut at `frame`."""
    for fc in fcurves(idb):
        if path and not fc.data_path.endswith(path): continue
        prev = [kp for kp in fc.keyframe_points if kp.co.x < frame - .01]
        if prev: max(prev, key=lambda k: k.co.x).interpolation = 'CONSTANT'

# ---------- rig ----------
class Rig:
    """pivot empty (location) tracks a target empty; the camera is a child of the pivot so roll and
    shake live on the child and never fight the framing keys. DOF auto-focuses on the target."""
    def __init__(self, sh=None, loc=(0, -6, 1.5), target=(0, 0, 1.2), lens=35., roll=0., fstop=8., name='cam'):
        sc = bpy.context.scene
        self.tgt = bpy.data.objects.new(name + '_tgt', None); C.link(self.tgt)
        self.piv = bpy.data.objects.new(name + '_piv', None); C.link(self.piv)
        tc = self.piv.constraints.new('TRACK_TO'); tc.target = self.tgt
        tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
        cd = bpy.data.cameras.new(name); cd.clip_start = .01; cd.clip_end = 500; cd.sensor_fit = 'AUTO'
        cd.dof.use_dof = True; cd.dof.focus_object = self.tgt
        self.cam = bpy.data.objects.new(name, cd); C.link(self.cam); self.cam.parent = self.piv
        self.cam.rotation_mode = 'XYZ'
        sc.camera = self.cam
        self.set(**(sh or dict(loc=loc, target=target, lens=lens, roll=roll, fstop=fstop)))

    @property
    def ids(self): return [self.piv, self.tgt, self.cam, self.cam.data]

    def state(self):
        return dict(loc=tuple(self.piv.location), target=tuple(self.tgt.location), lens=self.cam.data.lens,
                    roll=math.degrees(self.cam.rotation_euler.z), fstop=self.cam.data.dof.aperture_fstop)

    def set(self, loc=None, target=None, lens=None, roll=None, fstop=None, frame=None, interp=None, easing='AUTO'):
        if loc is not None: self.piv.location = loc
        if target is not None: self.tgt.location = target
        if lens is not None: self.cam.data.lens = lens
        if roll is not None: self.cam.rotation_euler.z = math.radians(roll)
        if fstop is not None: self.cam.data.dof.aperture_fstop = fstop
        if frame is not None:
            self.piv.keyframe_insert('location', frame=frame); self.tgt.keyframe_insert('location', frame=frame)
            self.cam.data.keyframe_insert('lens', frame=frame); self.cam.data.keyframe_insert('dof.aperture_fstop', frame=frame)
            self.cam.keyframe_insert('rotation_euler', index=2, frame=frame)
            if interp:
                for i in self.ids: set_interp(i, frame, interp, easing)
        return self

    def at(self, frame):
        bpy.context.scene.frame_set(int(frame)); return self.state()

    def cut(self, frame, sh):
        """hard cut to a new shot at `frame` (holds the previous framing up to frame-1)."""
        for i in (self.piv, self.tgt, self.cam.data): hold_before(i, frame)
        hold_before(self.cam, frame, 'rotation_euler')
        return self.set(frame=frame, **sh)

    def hold(self, frame):
        """re-key the current evaluated framing at `frame` (start point for a move)."""
        st = self.at(frame); return self.set(frame=frame, **st)

# ---------- moves (all return the end frame) ----------
def _lerp(a, b, t): return Vector(a).lerp(Vector(b), t)

def push_in(rig, f0, f1, amount=.45, lens=None, interp='BEZIER'):
    """dolly toward the target by `amount` (fraction of the distance)."""
    s = rig.hold(f0) and rig.state(); p = _lerp(s['loc'], s['target'], amount)
    rig.set(loc=p, lens=lens or s['lens'], frame=f1); set_interp(rig.piv, f0, interp); return f1

def pull_out(rig, f0, f1, amount=.8, lens=None, up=0.):
    """dolly back (amount = extra fraction of the distance), optional crane up."""
    s = rig.hold(f0) and rig.state(); a, t = Vector(s['loc']), Vector(s['target'])
    p = a + (a - t) * amount + Vector((0, 0, up)); rig.set(loc=p, lens=lens or s['lens'], frame=f1); return f1

def whip_pan(rig, f0, f1, target, loc=None, roll=8.):
    """fast pan to a new target with expo ease and a roll swing in the middle (blur-like smear)."""
    s = rig.hold(f0) and rig.state(); set_interp(rig.tgt, f0, 'EXPO', 'EASE_IN_OUT')
    fm = (f0 + f1) // 2
    rig.cam.rotation_euler.z = math.radians(s['roll'] + roll); rig.cam.keyframe_insert('rotation_euler', index=2, frame=fm)
    rig.set(target=target, loc=loc, frame=f1, roll=s['roll']); return f1

def orbit(rig, f0, f1, center, radius=None, a0=None, a1=None, z=None, lens=None, step=2, ease=True, push=0.):
    """orbit around `center` (point/Actor chest) from angle a0 to a1 (deg, world); keys every `step` frames."""
    c = focus(center, 'chest') if not isinstance(center, (tuple, list, Vector)) else Vector(center)
    s = rig.at(f0); p = Vector(s['loc']); d = p - c
    r = radius or Vector((d.x, d.y)).length; z = p.z if z is None else z
    a0 = math.degrees(math.atan2(d.y, d.x)) if a0 is None else a0
    a1 = a0 + 90 if a1 is None else a1
    n = max(1, int((f1 - f0) / step))
    for i in range(n + 1):
        t = i / n; u = (3 * t * t - 2 * t ** 3) if ease else t
        a = math.radians(a0 + (a1 - a0) * u); rr = r * (1 - push * u)
        rig.set(loc=(c.x + math.cos(a) * rr, c.y + math.sin(a) * rr, z), target=tuple(c),
                lens=(s['lens'] + ((lens or s['lens']) - s['lens']) * u), frame=f0 + (f1 - f0) * t, interp='LINEAR')
    return f1

def slowmo_orbit(rig, f0, f1, center, arc=140., radius=None, z=None, lens=50, push=.15):
    """the bullet-time orbit: long ease-in-out arc around a slowed-down action (use speed<=.3 on the move)."""
    s = rig.at(f0); c = focus(center, 'chest') if not isinstance(center, (tuple, list, Vector)) else Vector(center)
    d = Vector(s['loc']) - c; a0 = math.degrees(math.atan2(d.y, d.x))
    return orbit(rig, f0, f1, c, radius, a0, a0 + arc, z, lens, 1, True, push)

def crash_zoom(rig, f0, frames=3, lens=None, mult=2.6, settle=4, overshoot=.12):
    """snap zoom: lens jumps in `frames`, overshoots and settles (anime impact punch-in)."""
    s = rig.hold(f0) and rig.state(); L = lens or s['lens'] * mult
    rig.cam.data.lens = L * (1 + overshoot); rig.cam.data.keyframe_insert('lens', frame=f0 + frames)
    set_interp(rig.cam.data, f0, 'EXPO', 'EASE_IN', 'lens')
    rig.cam.data.lens = L; rig.cam.data.keyframe_insert('lens', frame=f0 + frames + settle)
    return f0 + frames + settle

def _shake_keys(rig, f, dx, dy, rx, ry, rz=None):
    c = rig.cam; c.location = (dx, dy, 0)
    c.keyframe_insert('location', frame=f)
    c.rotation_euler.x, c.rotation_euler.y = math.radians(rx), math.radians(ry)
    c.keyframe_insert('rotation_euler', index=0, frame=f); c.keyframe_insert('rotation_euler', index=1, frame=f)

def handheld(rig, f0, f1, amp=.01, rot=.5, freq=.07, seed=0, step=2):
    """slow organic drift (perlin noise) on the child camera - documentary / tense dialogue feel."""
    o = Vector((seed * 7.1, seed * 3.3, seed * 1.7))
    for f in range(int(f0), int(f1) + 1, step):
        t = f * freq
        n = [noise.noise(o + Vector((t, k * 11.3, 0))) for k in range(4)]
        _shake_keys(rig, f, n[0] * amp, n[1] * amp, n[2] * rot, n[3] * rot)
    return f1

def impact_shake(rig, f, strength=.05, dur=8, rot=2.5, seed=1):
    """violent decaying shake on hit frames; every frame a new random offset (reads as an anime impact)."""
    R = random.Random(seed)
    _shake_keys(rig, f - 1, 0, 0, 0, 0)
    for i in range(dur):
        k = (1 - i / dur) ** 2
        _shake_keys(rig, f + i, R.uniform(-1, 1) * strength * k, R.uniform(-1, 1) * strength * k,
                    R.uniform(-1, 1) * rot * k, R.uniform(-1, 1) * rot * k)
        set_interp(rig.cam, f + i, 'CONSTANT', None, 'location'); set_interp(rig.cam, f + i, 'CONSTANT', None, 'rotation_euler')
    _shake_keys(rig, f + dur, 0, 0, 0, 0)
    return f + dur

def tracking(rig, f0, f1, subj, offset=(1.6, -1.2, -.3), lead=.6, part='hips', step=1, lens=None, lag=0.):
    """camera travels with a moving subject: offset is (right, back, up) in the subject's frame at f0."""
    bpy.context.scene.frame_set(int(f0)); fw = facing(subj); rt = Vector((-fw.y, fw.x, 0))
    off = rt * offset[0] - fw * offset[1] + Vector((0, 0, offset[2]))
    prev = None
    for f in range(int(f0), int(f1) + 1, step):
        bpy.context.scene.frame_set(f); p = focus(subj, part)
        cam = p + off
        if prev is not None and lag: cam = prev.lerp(cam, 1 - lag)
        rig.set(loc=cam, target=p + fw * lead, lens=lens, frame=f, interp='LINEAR'); prev = cam
    return f1

def tracking_dash(rig, f0, f1, subj, side=1, lens=22):
    """low side-tracking on a dash: camera runs beside the fighter at knee height and lags a little
    (lead stays inside the ~25 deg half-width of a 9:16 frame at 22 mm)."""
    return tracking(rig, f0, f1, subj, (2.1 * side, -.3, -.45), .45, 'chest', 1, lens, .15)

def follow(rig, f0, f1, subj, part='chest', step=1):
    """pan/tilt only: the camera body stays, its aim follows the subject (keeps jumps and lunges in frame).
    Call it after the other moves of the same span: it re-keys the target that they keyed in place."""
    for f in range(int(f0), int(f1) + 1, step):
        bpy.context.scene.frame_set(f); rig.tgt.location = focus(subj, part)
        rig.tgt.keyframe_insert('location', frame=f)
    return f1

MOVES = dict(push_in=push_in, pull_out=pull_out, whip_pan=whip_pan, orbit=orbit, crash_zoom=crash_zoom, handheld=handheld,
             impact_shake=impact_shake, tracking_dash=tracking_dash, slowmo_orbit=slowmo_orbit, tracking=tracking, follow=follow)

# ---------- limited animation ----------
def ids_of(x):
    """animatable datablocks of an Actor / Rig / Object (incl. shape keys and camera data)."""
    if isinstance(x, Rig): return x.ids
    if hasattr(x, 'arm'):
        out = [x.arm] + [t for t in x.targets.values() if hasattr(t, 'keyframe_insert')]
        if x.face and x.face.data.shape_keys: out.append(x.face.data.shape_keys)
        return out
    out = [x]
    if getattr(x, 'data', None) is not None and hasattr(x.data, 'animation_data'): out.append(x.data)
    return out

def step(things, n=2, f0=None, f1=None, offset=None):
    """animate on `n`s: Stepped F-modifier on every curve (non-destructive, optionally limited to f0..f1)."""
    if not isinstance(things, (list, tuple)): things = [things]
    for th in things:
        for idb in ids_of(th):
            for fc in fcurves(idb):
                for m in [m for m in fc.modifiers if m.type == 'STEPPED']: fc.modifiers.remove(m)
                m = fc.modifiers.new('STEPPED'); m.frame_step = n
                m.frame_offset = offset if offset is not None else (f0 or 0)
                if f0 is not None: m.use_frame_start = True; m.frame_start = f0
                if f1 is not None: m.use_frame_end = True; m.frame_end = f1
    return things

def on_twos(things, f0=None, f1=None): return step(things, 2, f0, f1)
def on_threes(things, f0=None, f1=None): return step(things, 3, f0, f1)
