"""Fight choreography on ak3.vrm.Actor: key poses (IK targets + bone rotations + face keys + root motion),
an auto-aimed sword (blade direction/edge solved on the wrist), glowing blade trails and a tiny combo sequencer.
Every move is `move(actor, start_frame, speed=1., **kw) -> end_frame`; timings are TV-anime frames at 24 fps
(snappy anticipation -> 1-2 frame strike -> held follow-through); `speed<1` = slow motion."""
import bpy, math, random
from mathutils import Vector, Matrix, Euler
from . import core as C

H_REF = 1.5454          # head height of the reference VRoid male; poses are authored at this scale
BODY = ('J_Bip_C_Hips', 'J_Bip_C_Spine', 'J_Bip_C_Chest', 'J_Bip_C_UpperChest', 'J_Bip_C_Neck', 'J_Bip_C_Head')
FINGERS = [f'J_Bip_{k}_{f}{j}' for k in 'LR' for f in ('Index', 'Middle', 'Ring', 'Little') for j in (1, 2, 3)] + \
          [f'J_Bip_{k}_Thumb{j}' for k in 'LR' for j in (2, 3)]
VEC = ('hand_L', 'hand_R', 'foot_L', 'foot_R', 'elbow_L', 'elbow_R', 'knee_L', 'knee_R')

# relaxed base: arms down (VRM rest is a T-pose), feet under the hips
BASE = dict(hip_drop=.02, spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0),
            hand_L=(.2, -.02, .84), hand_R=(-.2, -.02, .84), elbow_L=(.7, .5, 1.), elbow_R=(-.7, .5, 1.),
            foot_L=(.11, -.02, .1), foot_R=(-.11, .03, .1), knee_L=(.25, -1., .5), knee_R=(-.25, -1., .5), grip=(.35, 1.))

# ---------- per-actor state (root position / heading carried from move to move) ----------
_ST = {}
def state(a):
    s = _ST.get(a.name)
    if s is None:
        s = _ST[a.name] = dict(pos=Vector(a.arm.location), yaw=math.degrees(a.arm.rotation_euler.z), hits=[], euler={}, last=1, prev=None)
    return s

def place(a, pos=(0, 0, 0), yaw=0.):
    """set the actor's root (world xy + heading in degrees; heading 0 faces -Y like the VRM rest)."""
    s = state(a); s['pos'] = Vector(pos); s['yaw'] = yaw; return a

def fwd(yaw):   return Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0))
def right(yaw): return Vector((-math.cos(math.radians(yaw)), -math.sin(math.radians(yaw)), 0))

def _scale(a): return a.H / H_REF

def _interp(ids, f, interp, easing='AUTO'):
    from .cams import set_interp
    for i in ids: set_interp(i, f, interp, easing)

# ---------- blade solve ----------
def _aim_hand(a, k, d, e=None):
    """rotate hand bone k so the sword (child of the middle finger) points along d (arm space), edge toward e."""
    sw = getattr(a, 'sword_root', None)
    if sw is None or k != getattr(a, 'sword_hand', 'R'): return
    bpy.context.view_layer.update()
    A = a.arm.matrix_world.to_3x3().normalized()
    d = (A @ Vector(d)).normalized()
    R = sw.matrix_world.to_3x3().normalized()
    e = (A @ Vector(e)).normalized() if e is not None else R.col[1].normalized()
    y = (e - d * e.dot(d)); y = y.normalized() if y.length > 1e-4 else R.col[1]
    x = y.cross(d)
    Rd = Matrix((x, y, d)).transposed()
    D = Rd @ R.inverted()
    pb = a.pb[f'J_Bip_{k}_Hand']
    Mw = a.arm.matrix_world @ pb.matrix
    loc = Mw.to_translation()
    Mn = Matrix.Translation(loc) @ (D @ Mw.to_3x3().normalized()).to_4x4()
    pb.matrix = a.arm.matrix_world.inverted() @ Mn
    bpy.context.view_layer.update()

def _second_hand(a, k='L'):
    """put the free hand on the hilt below the sword hand."""
    sw = getattr(a, 'sword_root', None)
    if sw is None: return   # unarmed actor (e.g. streamer): nothing to hold with two hands
    bpy.context.view_layer.update()
    M = sw.matrix_world; z = M.to_3x3().col[2].normalized()
    wr = a.bone_world('J_Bip_R_Hand'); root = M.to_translation()
    grip = root - z * .11 * _scale(a)
    tgt = grip + (wr - root)
    a.targets['hand' + k].location = a.arm.matrix_world.inverted() @ tgt
    bpy.context.view_layer.update()

# ---------- key a full pose ----------
def key(a, f, p, org=None, interp=None, easing='AUTO'):
    """key pose dict `p` on frame f. Root keys: fwd/side/up (m) and turn (deg) relative to `org`=(pos, yaw),
    tilt=(pitch, roll) of the whole body, blade=dir [, edge=dir], two_hand, expr, grip. Positions are arm-space
    metres for the reference body and are scaled to the actor."""
    s = state(a); org = org or (s['pos'], s['yaw'])
    q = dict(BASE); q.update(p); S = _scale(a)
    yaw = org[1] + q.pop('turn', 0.)
    pos = Vector(org[0]) + fwd(org[1]) * q.pop('fwd', 0.) * S + right(org[1]) * q.pop('side', 0.) * S + Vector((0, 0, q.pop('up', 0.) * S))
    tilt = q.pop('tilt', (0, 0)); blade = q.pop('blade', None); edge = q.pop('edge', None)
    two = q.pop('two_hand', False); ex = q.pop('expr', None); q.pop('hold', None)
    for k in VEC:
        if q.get(k) is not None: q[k] = tuple(v * S for v in q[k])
    q['hip_drop'] = q['hip_drop'] * S
    a.pose(loc=tuple(pos), yaw=yaw, **q)
    # the VRoid hips bone is connected (its location is ignored): drop the root instead and lift every IK target back
    d = q['hip_drop']; a.pb['J_Bip_C_Hips'].location = (0, 0, 0)
    A = a.arm; A.location.z -= d
    for t in a.targets.values():
        if hasattr(t, 'keyframe_insert'): t.location.z += d
    A.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(yaw))
    bpy.context.view_layer.update()
    if blade is not None:
        _aim_hand(a, 'R', blade, edge)
        if two: _second_hand(a, 'L')
    A.keyframe_insert('location', frame=f); A.keyframe_insert('rotation_euler', frame=f)
    a.pb['J_Bip_C_Hips'].keyframe_insert('location', frame=f)
    for t in a.targets.values():
        if hasattr(t, 'keyframe_insert'): t.keyframe_insert('location', frame=f)
    for b in BODY + ('J_Bip_L_Hand', 'J_Bip_R_Hand') + tuple(FINGERS):
        pb = a.pb.get(b)
        if pb is None: continue
        if b in ('J_Bip_L_Hand', 'J_Bip_R_Hand'):
            prev = s['euler'].get(b)
            if prev is not None: pb.rotation_euler = pb.rotation_euler.to_matrix().to_euler('XYZ', prev)
            s['euler'][b] = pb.rotation_euler.copy()
        pb.keyframe_insert('rotation_euler', frame=f)
    if ex is not None and a.face:
        a.expr(ex)
        for kb in a.face.data.shape_keys.key_blocks[1:]: kb.keyframe_insert('value', frame=f)
    if interp:
        from .cams import ids_of
        _interp(ids_of(a), f, interp, easing)
    s['last'] = max(s['last'], f)
    return pos, yaw

def seq(a, f0, speed, keys, commit=True):
    """keys: [(dt_frames, pose, interp?)...] cumulative; returns (end_frame, frames list). Root offsets are
    relative to the state at f0; the final root becomes the new state when commit."""
    from .cams import ids_of
    s = state(a); org = (s['pos'].copy(), s['yaw']); f = f0; frames = []; last = None
    for item in keys:
        dt, p = item[0], item[1]; ip = item[2] if len(item) > 2 else 'BEZIER'
        f = f + (max(1, round(dt / speed)) if dt else 0)
        last = key(a, f, p, org)
        # ip = how the pose is reached: it is the interpolation of the segment that starts at the previous key
        pf = frames[-1] if frames else s['prev']
        if pf is not None and pf < f: _interp(ids_of(a), pf, *(ip if isinstance(ip, tuple) else (ip,)))
        frames.append(f); s['prev'] = f
    if commit and last: s['pos'], s['yaw'] = Vector(last[0]), last[1] % 360 if abs(last[1]) >= 360 else last[1]
    return f, frames

def _hit(a, f): state(a)['hits'].append(int(f)); return f

# ---------- poses ----------
def P(**k): return k

READY = P(hip_drop=.1, spine=(8, 0, 0), chest=(0, -12, 0), head=(-4, 8, 0),
          hand_R=(-.07, -.36, 1.1), elbow_R=(-.6, .3, 1.), elbow_L=(.6, .3, .9),
          foot_L=(.15, -.32, .1), foot_R=(-.15, .34, .1), knee_L=(.25, -1, .5), knee_R=(-.25, -1, .5),
          blade=(0, -.7, .72), edge=(0, -.7, -.7), two_hand=True, grip=(1, 1), expr='focus')

def ready(a, f0, speed=1., hold=0):
    """two-handed centre guard (the hub pose most moves start and end in)."""
    return seq(a, f0, speed, [(0, READY)] + ([(hold, READY)] if hold else []))[0]

def idle_breathing(a, f0, speed=1., dur=48, depth=1., armed=False):
    """breathing loop: chest/shoulders rise and fall, slight head counter-motion (period 48 frames)."""
    base = dict(READY) if armed else P(expr='calm', grip=(.35, .6))
    keys = []; n = max(2, int(dur / 12))
    for i in range(n + 1):
        u = math.sin(i / n * 2 * math.pi * dur / 48)
        p = dict(base); p['chest'] = (tuple(base.get('chest', (0, 0, 0)))[0] - 2.5 * u * depth,) + tuple(base.get('chest', (0, 0, 0)))[1:]
        p['head'] = (1.5 * u * depth, base.get('head', (0, 0, 0))[1], 0); p['hip_drop'] = base.get('hip_drop', .02) + .006 * u * depth
        if not armed:
            p['hand_L'] = (.2, -.02, .84 + .01 * u); p['hand_R'] = (-.2, -.02, .84 + .01 * u)
            p['blade'] = (-.12, -.6, -.75); p['edge'] = (0, -.75, .6)   # sword (if any) lowered, tip forward
        keys.append((0 if i == 0 else 12, p))
    return seq(a, f0, speed, keys)[0]

def draw_sword(a, f0, speed=1.):
    """iai draw: hand crosses to the left hip (blade sheathed back), rips out in a rising arc, settles in guard."""
    sheath = P(hip_drop=.14, spine=(10, 0, 0), chest=(0, 20, 0), head=(-6, -10, 0), hand_R=(.12, -.12, .96),
               hand_L=(.16, -.04, .92), elbow_R=(-.3, -.4, 1.2), blade=(.05, .85, -.45), edge=(0, 0, 1), grip=(1, .9),
               foot_L=(.16, -.3, .1), foot_R=(-.14, .3, .1), expr='closed')
    rip = P(hip_drop=.16, spine=(6, 0, 0), chest=(0, -30, 0), head=(-4, 12, 0), hand_R=(-.42, -.4, 1.32),
            elbow_R=(-.7, .2, 1.3), hand_L=(.22, -.08, .95), blade=(-.7, -.5, .45), edge=(-.6, .3, -.6), grip=(1, .5),
            foot_L=(.18, -.36, .1), foot_R=(-.16, .36, .1), expr='angry')
    f, fr = seq(a, f0, speed, [(0, sheath), (10, sheath), (3, rip, ('EXPO', 'EASE_OUT')), (6, rip), (6, READY)])
    _hit(a, fr[2]); return f

def dash(a, f0, speed=1., dist=3.5):
    """explosive low dash: crouch-load, 4-frame burst along the heading, blade trailing low behind."""
    load = P(hip_drop=.3, spine=(25, 0, 0), chest=(8, -10, 0), head=(-20, 0, 0), hand_R=(-.2, .1, .78),
             elbow_R=(-.6, .4, 1.), hand_L=(.22, -.1, .85), blade=(-.1, .9, -.35), edge=(0, 0, -1), grip=(1, .6),
             foot_L=(.16, -.35, .1), foot_R=(-.15, .45, .14), knee_L=(.25, -1, .3), expr='angry')
    run = dict(load, spine=(38, 0, 0), head=(-30, 0, 0), hip_drop=.26, foot_L=(.14, .45, .3), foot_R=(-.14, -.4, .12),
               hand_L=(.3, .2, .95))
    run2 = dict(run, foot_L=(.14, -.42, .14), foot_R=(-.14, .48, .32))
    stop = dict(load, spine=(20, 0, 0), head=(-12, 0, 0), hip_drop=.32, foot_L=(.18, -.5, .1), foot_R=(-.15, .5, .12))
    f, fr = seq(a, f0, speed, [(0, dict(load, fwd=0)), (5, dict(load, fwd=-.05)), (2, dict(run, fwd=dist * .35), 'LINEAR'),
                              (2, dict(run2, fwd=dist * .75), 'LINEAR'), (2, dict(stop, fwd=dist)), (5, dict(stop, fwd=dist))])
    return f

def slash_h(a, f0, speed=1., step=.45):
    """horizontal slash right -> left: wind at the right shoulder, 2-frame cut, held follow-through on the left."""
    wind = P(hip_drop=.12, spine=(6, 0, 0), chest=(0, -40, -4), head=(-4, 30, 0), hand_R=(-.36, .02, 1.36),
             hand_L=(-.12, -.08, 1.25), elbow_R=(-.8, .3, 1.), blade=(-.35, .75, .25), edge=(-.3, -.5, 0), two_hand=True,
             grip=(1, 1), foot_L=(.15, -.3, .1), foot_R=(-.15, .34, .1), expr='angry')
    cut = P(hip_drop=.2, spine=(12, 0, 0), chest=(0, 38, 4), head=(-6, -18, 0), hand_R=(.32, -.42, 1.12),
            hand_L=(.4, -.3, 1.0), elbow_R=(-.3, -.6, 1.2), elbow_L=(.9, .4, 1.), blade=(.85, -.35, -.05), edge=(.2, .8, 0),
            two_hand=True, grip=(1, 1), foot_L=(.2, -.48, .1), foot_R=(-.18, .42, .12), fwd=step, expr='shout')
    thru = dict(cut, chest=(0, 50, 6), hand_R=(.42, -.2, 1.06), blade=(.75, .55, -.2), edge=(-.3, .9, 0))
    f, fr = seq(a, f0, speed, [(0, wind), (5, wind), (2, cut, ('EXPO', 'EASE_OUT')), (2, thru), (6, thru), (6, dict(READY, fwd=step))])
    _hit(a, fr[2]); return f

def slash_v(a, f0, speed=1., step=.5):
    """vertical (overhead) cut: raise above the head, drop through the centre line into a deep stance."""
    up = P(hip_drop=.06, spine=(-8, 0, 0), chest=(-6, -8, 0), head=(-12, 0, 0), hand_R=(-.06, -.05, 1.72),
           hand_L=(.04, .02, 1.66), elbow_R=(-.6, -.3, 1.5), elbow_L=(.6, -.3, 1.5), blade=(0, .55, .8), edge=(0, -.8, .5),
           two_hand=True, grip=(1, 1), foot_L=(.14, -.25, .1), foot_R=(-.14, .3, .1), expr='angry')
    down = P(hip_drop=.3, spine=(28, 0, 0), chest=(10, -6, 0), head=(-26, 0, 0), hand_R=(-.04, -.5, .86),
             hand_L=(.04, -.42, .8), elbow_R=(-.6, .2, 1.), elbow_L=(.6, .2, 1.), blade=(0, -.6, -.75), edge=(0, -.4, -.9),
             two_hand=True, grip=(1, 1), foot_L=(.17, -.55, .1), foot_R=(-.16, .5, .14), knee_L=(.25, -1, .3), fwd=step, expr='shout')
    f, fr = seq(a, f0, speed, [(0, up), (6, up), (2, down, ('EXPO', 'EASE_OUT')), (8, down), (6, dict(READY, fwd=step))])
    _hit(a, fr[2]); return f

def spin_slash(a, f0, speed=1., turns=1, lift=.25):
    """spinning slash: coil, a full body turn with the blade extended at shoulder height, small hop, land in guard."""
    coil = P(hip_drop=.22, spine=(12, 0, 0), chest=(0, 40, 0), head=(-4, -20, 0), hand_R=(.18, -.2, 1.08),
             hand_L=(.2, .05, .95), elbow_R=(-.2, -.6, 1.2), blade=(.6, .6, .1), edge=(1, -.4, 0), grip=(1, .6),
             foot_L=(.15, -.3, .1), foot_R=(-.15, .34, .1), expr='angry')
    out = P(hip_drop=.08, spine=(4, 0, -6), chest=(0, -20, 0), head=(-4, 10, 0), hand_R=(-.62, -.22, 1.28),
            elbow_R=(-.8, .4, 1.4), hand_L=(.5, .1, 1.2), blade=(-.95, -.25, 0), edge=(.1, -.95, 0), grip=(1, .3),
            foot_L=(.13, -.1, .34), foot_R=(-.12, .1, .18), knee_L=(.3, -1, .7), expr='shout')
    keys = [(0, coil), (6, coil)]
    n = 4 * turns
    for i in range(1, n + 1):
        keys.append((2, dict(out, turn=-360 * i / n, up=lift * math.sin(math.pi * i / n)), 'LINEAR'))
    keys += [(3, dict(coil, chest=(0, -20, 0), hip_drop=.28, turn=-360 * turns)), (6, dict(READY, turn=-360 * turns))]
    f, fr = seq(a, f0, speed, keys)
    _hit(a, fr[2 + n // 2]); return f

def thrust(a, f0, speed=1., reach=.7):
    """straight thrust: chamber at the right hip, lunge with full arm extension, recover."""
    cham = P(hip_drop=.22, spine=(8, 0, 0), chest=(0, -30, 0), head=(-6, 20, 0), hand_R=(-.18, .12, 1.0),
             hand_L=(.3, -.3, 1.2), elbow_L=(.6, .2, 1.4), elbow_R=(-.6, .6, 1.), blade=(0, -1, .08), edge=(0, 0, -1),
             grip=(1, .1), foot_L=(.15, -.32, .1), foot_R=(-.15, .36, .1), expr='focus')
    lunge = P(hip_drop=.34, spine=(22, 0, 0), chest=(0, -10, 0), head=(-20, 6, 0), hand_R=(-.04, -.62, 1.22),
              hand_L=(.35, .35, 1.0), elbow_R=(-.6, .3, 1.2), blade=(0, -1, .02), edge=(0, 0, -1), grip=(1, .1),
              foot_L=(.18, -.62, .1), foot_R=(-.15, .55, .14), knee_L=(.25, -1, .35), fwd=reach, expr='shout')
    f, fr = seq(a, f0, speed, [(0, cham), (6, cham), (2, lunge, ('EXPO', 'EASE_OUT')), (7, lunge), (7, dict(READY, fwd=reach * .6))])
    _hit(a, fr[2]); return f

def block(a, f0, speed=1., push=.25):
    """high horizontal guard against an overhead blow; recoil on impact, slide back."""
    guard = P(hip_drop=.18, spine=(4, 0, 0), chest=(-4, 0, 0), head=(-8, 0, 0), hand_R=(-.24, -.26, 1.56),
              hand_L=(.18, -.26, 1.54), elbow_R=(-.7, .1, 1.3), elbow_L=(.7, .1, 1.3), blade=(.98, -.05, .15), edge=(0, 0, 1),
              grip=(1, 0), foot_L=(.17, -.3, .1), foot_R=(-.17, .32, .1), expr='angry')
    rec = dict(guard, hip_drop=.28, spine=(-6, 0, 0), head=(-2, 0, 0), hand_R=(-.24, -.2, 1.44), hand_L=(.18, -.2, 1.42), fwd=-push)
    f, fr = seq(a, f0, speed, [(0, READY), (4, guard, ('EXPO', 'EASE_OUT')), (3, guard), (2, rec, 'LINEAR'), (6, rec), (6, dict(READY, fwd=-push))])
    _hit(a, fr[2]); return f

def dodge(a, f0, speed=1., side=1., dist=.9):
    """side-step dodge: drop and lean away, skid sideways (side=+1 to the actor's right), recover."""
    lean = P(hip_drop=.3, spine=(14, 0, 18 * side), chest=(0, 0, 10 * side), head=(-6, 0, -10 * side),
             hand_R=(-.26, .05, .86), hand_L=(.34, -.2, 1.05), elbow_L=(.7, .1, 1.3), blade=(-.2, .8, -.4), edge=(0, 0, -1),
             grip=(1, .2), foot_L=(.3 * side if side > 0 else .1, .05, .12), foot_R=(-.1 if side > 0 else -.3, .1, .1), expr='wide')
    f, fr = seq(a, f0, speed, [(0, READY), (2, dict(lean, side=dist * .7), ('EXPO', 'EASE_OUT')), (3, dict(lean, side=dist)),
                              (5, dict(lean, side=dist)), (6, dict(READY, side=dist))])
    return f

def jump_strike(a, f0, speed=1., height=1.1, dist=1.2):
    """crouch, leap with the blade raised, tuck at the apex, drive down into the target."""
    crouch = P(hip_drop=.36, spine=(26, 0, 0), chest=(6, 0, 0), head=(-20, 0, 0), hand_R=(-.16, .05, .8),
               hand_L=(.18, -.05, .8), blade=(-.1, .85, -.4), edge=(0, 0, -1), grip=(1, .5), foot_L=(.15, -.2, .1),
               foot_R=(-.15, .3, .1), knee_L=(.25, -1, .3), knee_R=(-.25, -1, .3), expr='angry')
    air = P(hip_drop=0, spine=(-10, 0, 0), chest=(-8, 0, 0), head=(-14, 0, 0), hand_R=(-.06, .0, 1.74),
            hand_L=(.05, .05, 1.68), elbow_R=(-.6, -.3, 1.5), elbow_L=(.6, -.3, 1.5), blade=(0, .6, .75), edge=(0, -.8, .5),
            two_hand=True, grip=(1, 1), foot_L=(.13, -.2, .5), foot_R=(-.13, .25, .4), knee_L=(.3, -1, .8), knee_R=(-.3, -1, .8),
            expr='shout')
    strike = P(hip_drop=.05, spine=(30, 0, 0), chest=(10, 0, 0), head=(-24, 0, 0), hand_R=(-.04, -.55, .95),
               hand_L=(.04, -.48, .9), blade=(0, -.55, -.8), edge=(0, -.4, -.9), two_hand=True, grip=(1, 1),
               foot_L=(.14, -.3, .45), foot_R=(-.14, .35, .35), knee_L=(.3, -1, .8), expr='shout')
    f, fr = seq(a, f0, speed, [(0, crouch), (5, crouch), (3, dict(air, up=height * .8, fwd=dist * .4), ('QUAD', 'EASE_OUT')),
                              (4, dict(air, up=height, fwd=dist * .6), 'LINEAR'), (3, dict(strike, up=height * .4, fwd=dist * .9), ('EXPO', 'EASE_IN')),
                              (1, dict(strike, up=0, fwd=dist), 'LINEAR')])
    _hit(a, fr[-1]); return f

def landing(a, f0, speed=1., hold=10):
    """three-point hero landing: knee and fist (left) on the ground, blade swept out behind, slow rise."""
    land = P(hip_drop=.58, spine=(32, 0, 0), chest=(6, 10, 0), head=(-34, 0, 0), hand_L=(.2, -.36, .14),
             elbow_L=(.6, -.4, .6), hand_R=(-.48, .1, .66), elbow_R=(-.8, .2, 1.), blade=(-.7, .65, -.15), edge=(0, 0, -1),
             grip=(1, 1), foot_L=(.17, -.42, .1), foot_R=(-.15, .28, .14), knee_L=(.25, -1, .4), knee_R=(-.25, -1, .1),
             tilt=(4, 0), expr='focus')
    f, fr = seq(a, f0, speed, [(0, dict(land, hip_drop=.4)), (2, land, ('BACK', 'EASE_OUT')), (hold, dict(land, head=(-10, 0, 0))),
                              (8, READY)])
    _hit(a, fr[0]); return f

def hit_react(a, f0, speed=1., power=1.):
    """taking a hit to the torso: 1-frame snap back (head whips), stagger two steps back, sag."""
    snap = P(hip_drop=.12, spine=(-18 * power, 0, 4), chest=(-14 * power, 10, 0), head=(-26 * power, 12, 0),
             hand_R=(-.42, .25, 1.2), hand_L=(.45, .25, 1.24), elbow_R=(-.6, .5, 1.5), elbow_L=(.6, .5, 1.5), grip=(.6, .6),
             foot_L=(.14, -.25, .14), foot_R=(-.14, .3, .1), fwd=-.25 * power, expr='wide', blade=(-.5, .6, .6))
    stag = dict(snap, hip_drop=.2, spine=(16, 0, -4), chest=(8, -8, 0), head=(14, -6, 0), hand_R=(-.3, -.1, .9),
                hand_L=(.3, -.2, .95), fwd=-.55 * power, expr='sad', blade=(-.3, -.5, -.8))
    f, fr = seq(a, f0, speed, [(0, READY), (1, snap, 'LINEAR'), (4, snap), (5, stag), (8, dict(stag, hip_drop=.24))])
    _hit(a, fr[1]); return f

def fall(a, f0, speed=1., back=True):
    """knocked down: impact snap, body topples backwards (pivot at the feet), bounce, lies still."""
    snap = P(hip_drop=.1, spine=(-22, 0, 0), chest=(-16, 0, 0), head=(-30, 0, 0), hand_R=(-.5, .2, 1.3),
             hand_L=(.5, .2, 1.32), elbow_R=(-.6, .5, 1.5), elbow_L=(.6, .5, 1.5), grip=(.4, .4), expr='wide')
    s = -1 if back else 1
    mid = dict(snap, tilt=(s * 45, 0), hip_drop=.18, foot_L=(.13, -.25, .25), foot_R=(-.13, -.1, .18), fwd=-.4 * -s * -1)
    down = P(hip_drop=0, spine=(-4, 0, 0), head=(-10, 20, 0), hand_R=(-.52, .1, 1.2), hand_L=(.55, -.1, 1.35),
             elbow_R=(-.6, .3, 1.5), elbow_L=(.6, .3, 1.5), grip=(.3, .3), tilt=(s * 86, 0), up=.08, fwd=-.6 * -s * -1,
             foot_L=(.15, -.05, .12), foot_R=(-.1, .05, .1), expr='closed')
    f, fr = seq(a, f0, speed, [(0, READY), (1, snap, 'LINEAR'), (4, mid, ('QUAD', 'EASE_IN')), (4, dict(down, tilt=(s * 92, 0)), 'LINEAR'),
                              (3, dict(down, up=.14)), (3, down), (10, down)])
    _hit(a, fr[1]); return f

def kneel(a, f0, speed=1., bow=True):
    """drop to one knee (right knee down), head bowed - exhaustion or respect; sword planted at the side."""
    k = P(hip_drop=.46, spine=(14, 0, 0), chest=(6, 0, 0), head=(30 if bow else -6, 0, 0), hand_R=(-.3, -.32, .7),
          elbow_R=(-.7, .3, 1.), hand_L=(.18, -.38, .62), elbow_L=(.6, -.2, 1.), blade=(0, -.2, -1), edge=(0, -1, 0),
          grip=(1, .4), foot_L=(.15, -.4, .1), foot_R=(-.15, .3, .08), knee_L=(.25, -1, .5), knee_R=(-.25, -1, .06),
          expr='closed' if bow else 'focus')
    f, fr = seq(a, f0, speed, [(0, READY), (6, dict(k, hip_drop=.4, head=(10, 0, 0))), (4, k), (12, dict(k, spine=(16, 0, 0)))])
    return f

def shout(a, f0, speed=1., dur=24, armed=True):
    """battle cry: chest opens, head tilts up, fists/blade low and wide, trembling hold (keyed noise)."""
    base = P(hip_drop=.16, spine=(-6, 0, 0), chest=(-10, 0, 0), head=(-18, 0, 0), hand_R=(-.42, -.15, .9),
             hand_L=(.42, -.15, .9), elbow_R=(-.6, .6, 1.2), elbow_L=(.6, .6, 1.2), grip=(1, 1),
             foot_L=(.22, -.15, .1), foot_R=(-.22, .15, .1), knee_L=(.4, -1, .5), knee_R=(-.4, -1, .5), expr='shout',
             blade=(-.75, -.3, -.55) if armed else None, edge=(0, -1, 0))
    keys = [(0, READY), (4, dict(base, spine=(10, 0, 0), head=(8, 0, 0), expr='angry')), (4, base, ('BACK', 'EASE_OUT'))]
    R = random.Random(7)
    for i in range(max(1, dur // 3)):
        keys.append((3, dict(base, chest=(-10 + R.uniform(-2, 2), R.uniform(-2, 2), 0), head=(-18 + R.uniform(-3, 3), R.uniform(-3, 3), 0)), 'LINEAR'))
    f, fr = seq(a, f0, speed, keys); _hit(a, fr[2]); return f

MOVES = dict(idle=idle_breathing, ready=ready, draw=draw_sword, dash=dash, slash_h=slash_h, slash_v=slash_v, spin=spin_slash,
             thrust=thrust, block=block, dodge=dodge, jump_strike=jump_strike, landing=landing, hit=hit_react, fall=fall,
             kneel=kneel, shout=shout)

# ---------- glowing blade trail ----------
def trail(a, f0, f1, col='#8ad8ff', strength=3., life=4, inner=.45, name=None):
    """emissive ribbon swept by the blade between f0 and f1 (sampled from the solved animation, sub-frame);
    visible f0+1 .. f1+life. Returns the ribbon object."""
    sw = a.sword_root; sc = bpy.context.scene; L = .98 * _scale(a)
    pts = []; n = (f1 - f0) * 3 + 1
    for i in range(n):
        sc.frame_set(f0 + i // 3, subframe=(i % 3) / 3)
        M = sw.matrix_world; z = M.to_3x3().col[2].normalized(); o = M.to_translation()
        t = (i / (n - 1)) ** .6 if n > 1 else 1.   # taper: thin tail -> full width at the blade
        pts.append((o + z * (L + .05 - (L + .05 - L * inner) * t), o + z * (L + .05)))
    V, F = [], []
    for i, (p, q) in enumerate(pts):
        V += [tuple(p), tuple(q)]
        if i: F.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    m = C.emissive((name or a.name) + '_trailm', col, strength)
    o = C.new_mesh_obj((name or a.name) + '_trail', V, F, m, smooth=False)
    o.visible_shadow = False
    for f, hide in ((f0, True), (f0 + 1, False), (f1 + life, False), (f1 + life + 1, True)):
        o.hide_render = hide; o.hide_viewport = hide
        o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    sc.frame_set(f0)
    return o

TRAILS = {'draw': (11, 15), 'slash_h': (5, 9), 'slash_v': (6, 9), 'spin': (6, 14), 'thrust': (6, 8), 'jump_strike': (15, 16)}

# ---------- sequencer ----------
class Combo:
    """chain moves: Combo(actor, start).add('draw').add('dash', dist=3).add('slash_h', speed=.4)...build().
    Each entry records (name, f0, f1, hits) in .marks; scene timeline markers are added; trails optional."""
    def __init__(self, actor, start=1, gap=0, trails=True, trail_col='#8ad8ff'):
        self.a = actor; self.start = start; self.gap = gap; self.items = []; self.marks = []
        self.trails = trails and getattr(actor, 'sword_root', None) is not None; self.col = trail_col

    def add(self, move, speed=1., gap=None, **kw):
        self.items.append((move, speed, self.gap if gap is None else gap, kw)); return self

    def build(self):
        f = self.start; s = state(self.a); sc = bpy.context.scene
        for name, speed, gap, kw in self.items:
            fn = MOVES[name] if isinstance(name, str) else name
            nm = name if isinstance(name, str) else fn.__name__
            n0 = len(s['hits']); f1 = fn(self.a, f, speed, **kw)
            hits = s['hits'][n0:]
            self.marks.append(dict(name=nm, f0=f, f1=f1, hits=hits, speed=speed))
            sc.timeline_markers.new(nm, frame=int(f))
            if self.trails and nm in TRAILS:
                t0, t1 = TRAILS[nm]
                trail(self.a, f + max(1, round(t0 / speed)), f + max(2, round(t1 / speed)), self.col, life=max(3, round(3 / speed)),
                      name=f'{self.a.name}_{nm}{len(self.marks)}')
            f = f1 + gap
        sc.frame_start = self.start; sc.frame_end = max(sc.frame_end if sc.frame_end > self.start else 0, f)
        self.end = f
        return self

    def hit_frames(self): return [h for m in self.marks for h in m['hits']]
