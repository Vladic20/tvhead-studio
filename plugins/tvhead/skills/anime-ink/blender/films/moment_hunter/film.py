"""Animated render of «Охотник за моментами: Забвение»: board.py builds each shot, this adds motion and renders.
    blender -b -P films/moment_hunter/film.py -- out/film [W H samples] [shots, e.g. 11,20] [step]
Renders every `step`-th frame (default 1 = full 24 fps; 2 = "on twos") to out/film/sNN/0001.png... and muxes out/film/sNN.mp4 (24 fps).
Shots whose mp4 already exists are skipped (delete it to re-render)."""
import sys, os, json, time, math, random, subprocess, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import board as B
from ak3 import core as C, cams as K, anim as A, cast

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
STEP = int(a[5]) if len(a) > 5 else 1
SPEC = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots.json')))['shots']

def actors(): return [o for o in B.ACT if hasattr(o, 'arm')]
def creatures(): return [o for o in B.ACT if isinstance(o, cast.Creature)]
def combo(o, *moves, start=1):
    c = A.Combo(o, start=start, trail_col='#ffb03a')
    for m in moves: c.add(*m) if isinstance(m, tuple) and len(m) == 2 and isinstance(m[1], float) else c.add(m) if isinstance(m, str) else c.add(m[0], **m[1])
    return c.build()
def rise(cr, f0, f1, dz):
    r = cr.root; z = r.location.z
    r.location.z = z + dz; r.keyframe_insert('location', frame=f0); r.location.z = z; r.keyframe_insert('location', frame=f1)
def fill(o, f, N, armed=True):
    """keep the body alive after the last move: breathing until the end of the shot (no frozen tails)."""
    if o is not None and f < N - 2: A.idle_breathing(o, f, dur=N - f + 12, depth=1.6, armed=armed)

def walk_cycle(a, f0, N, stride=.55, step=7):
    """simple walk: alternating contact / passing poses, root advancing along the heading, arms swinging."""
    keys = []; n = max(2, (N - f0) // step + 1)
    for i in range(n + 1):
        s = 1 if i % 2 else -1; lift = .16 if i % 2 == 0 and i else 0.
        keys.append((0 if i == 0 else step, A.P(expr='calm', grip=(.35, .6), hip_drop=.03 + (.0 if lift else .025),
                     hand_L=(.2, .12 * s, .84), hand_R=(-.2, -.12 * s, .84), blade=(-.12, -.6, -.75), edge=(0, -.75, .6),
                     foot_L=(.12, -.26 * s, .1 + lift * (s < 0)), foot_R=(-.12, .26 * s, .1 + lift * (s > 0)),
                     head=(2 * s, 0, 0), fwd=i * stride * .5)))
    A.seq(a, f0, 1., keys)

def talk(a, f0, f1, seed=0):
    """mouth flaps (VRoid Fcl_MTH_A / _O) while the character speaks."""
    if not getattr(a, 'face', None) or not a.face.data.shape_keys: return
    kb = a.face.data.shape_keys.key_blocks
    ka = next((k for k in kb if k.name.endswith('Fcl_MTH_A')), None); ko = next((k for k in kb if k.name.endswith('Fcl_MTH_O')), None)
    if ka is None: return
    R = random.Random(seed); f = f0
    while f <= f1:
        op = R.uniform(.35, .9) if (f - f0) % 6 < 3 else R.uniform(0, .15)
        ka.value = op; ka.keyframe_insert('value', frame=f)
        if ko is not None: ko.value = R.uniform(0, .4) * op; ko.keyframe_insert('value', frame=f)
        f += R.choice((2, 3, 3, 4))
    ka.value = 0; ka.keyframe_insert('value', frame=f1 + 2)

def crawl(g, f0, f1, amp=12., speed=.5, seed=0):
    """procedural creature life: legs/limbs swing, body bobs and sways (keyed every 2 frames)."""
    R = random.Random(seed); ph = {k: R.uniform(0, 6.3) for k in g.J}
    for f in range(f0, f1 + 1, 2):
        for k, j in g.J.items():
            if k == 'root': continue
            r0 = g.rest.get(k, (0, 0, 0)); w = math.sin(f * speed + ph[k])
            a = amp * (1.6 if k.startswith('leg') else .6)
            j.rotation_euler = (r0[0] + math.radians(a * w), r0[1] + math.radians(a * .4 * math.cos(f * speed * .7 + ph[k])), r0[2])
            j.keyframe_insert('rotation_euler', frame=f)

def soften(n):
    """less 'brick wall': dim the hundreds of lair monitors, deeper fog, shallow focus so the wall becomes bokeh."""
    m = bpy.data.materials.get('wall_screens')
    if m and m.node_tree:
        for nd in m.node_tree.nodes:
            if nd.type == 'EMISSION': nd.inputs['Strength'].default_value *= .2
            if nd.type == 'BSDF_PRINCIPLED' and 'Emission Strength' in nd.inputs: nd.inputs['Emission Strength'].default_value *= .4
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.active_material and 'fog' in o.active_material.name.lower():
            for nd in o.active_material.node_tree.nodes:
                if 'Density' in nd.inputs: nd.inputs['Density'].default_value *= 3.

def motion(n, N):
    R = B.RIG[0]; act = actors(); k = act[0] if act else None; cr = creatures()
    hits = []; end = 1; armed = True
    for i, g in enumerate(cr): crawl(g, 1, N, amp=14. if g.kind == 'spider' else 6., speed=.55 if g.kind == 'spider' else .18, seed=i)
    if n == 1: K.push_in(R, 1, N, .35); K.handheld(R, 1, N, amp=.004)
    elif n == 2: K.push_in(R, 1, N, .25); K.handheld(R, 1, N, amp=.006); end = combo(k, ('idle', dict(dur=N))).end
    elif n == 3: end = combo(k, ('idle', dict(dur=N))).end; talk(k, 4, N - 2); K.push_in(R, 1, N, .12); K.handheld(R, 1, N); armed = False
    elif n == 4: K.crash_zoom(R, 4, mult=1.5); K.handheld(R, 8, N, amp=.012, rot=1.); talk(k, 2, N - 4, 1); armed = False
    elif n == 5: K.push_in(R, 1, N, .25); end = combo(k, ('draw', dict(speed=.6))).end
    elif n == 6: end = combo(k, 'ready', ('shout', dict(dur=N - 10))).end; K.push_in(R, 1, N, .25)
    elif n == 7: K.push_in(R, 1, N, .2); talk(k, 2, N - 2, 2); armed = False
    elif n == 8: c = combo(k, 'ready', ('dash', dict(dist=3.))); end = c.end; K.push_in(R, 1, N, .3); K.handheld(R, 1, N, amp=.02)
    elif n == 9: K.push_in(R, 1, N, .2); K.handheld(R, 1, N); end = combo(k, 'ready').end
    elif n == 10: c = combo(k, ('dash', dict(dist=2.5))); end = c.end; K.handheld(R, 1, N, amp=.03, rot=1.5); K.push_in(R, 1, N, .15)
    elif n == 11: c = combo(k, 'ready', 'slash_h'); end = c.end; hits = c.hit_frames(); K.push_in(R, 1, N, .15)
    elif n == 12: c = combo(k, 'block', 'slash_v'); end = c.end; hits = c.hit_frames() or [8]; K.push_in(R, 1, N, .3)
    elif n == 13: c = combo(k, ('spin', dict(turns=1))); end = c.end; K.orbit(R, 1, N, k.arm.matrix_world.translation + Vector((0, 0, 1.)), a0=None, a1=None) if False else K.handheld(R, 1, N, amp=.02); K.push_in(R, 1, N, .2); hits = c.hit_frames()
    elif n == 14: c = combo(k, 'landing'); end = c.end; hits = [2]; K.push_in(R, 1, N, .2)
    elif n == 15:
        for g in cr: rise(g, 1, 30, -3.)
        K.handheld(R, 1, N, amp=.015); K.push_in(R, 1, N, .15)
    elif n == 16: K.push_in(R, 1, N, .3); K.handheld(R, 1, N, amp=.01)
    elif n == 17: end = combo(k, ('shout', dict(dur=N))).end; talk(k, 2, N - 2, 3); K.push_in(R, 1, N, .15)
    elif n == 18: end = combo(k, 'draw', 'ready').end; K.push_in(R, 1, N, .3)
    elif n == 19: end = combo(k, ('dash', dict(dist=3.))).end; K.handheld(R, 1, N, amp=.03); K.push_in(R, 1, N, .2)
    elif n == 20: c = combo(k, ('jump_strike', dict(speed=.4)), ('landing', dict(speed=.8))); end = c.end; K.push_in(R, 1, N, .3); K.handheld(R, 1, N, amp=.008)
    elif n == 21: hits = [1]; K.push_in(R, 1, N, .1)
    elif n == 22:
        end = combo(k, 'hit').end
        for g in cr: g.root.keyframe_insert('scale', frame=1); g.root.scale *= .2; g.root.keyframe_insert('scale', frame=N)
        hits = [2]; K.pull_out(R, 1, N, .15)
    elif n == 23: end = combo(k, ('shout', dict(dur=N - 8, armed=False))).end; talk(k, 2, N - 6, 4); K.handheld(R, 1, N); K.push_in(R, 1, N, .15); armed = False
    elif n == 24: end = combo(k, ('idle', dict(dur=N))).end; K.push_in(R, 1, N, .25); armed = False
    elif n == 25: walk_cycle(k, 1, N); end = N; K.follow(R, 1, N, k, part='chest'); K.handheld(R, 1, N, amp=.004)
    if n not in (4, 7): fill(k, end, N, armed)
    elif k is not None: A.idle_breathing(k, 1, dur=N + 12, depth=1.6, armed=False)
    for o in act[1:]: A.idle_breathing(o, 1, dur=N + 12, depth=1.4, armed=False)
    for h in hits: K.impact_shake(R, h, strength=.06)

def render_shot(n):
    out = f'{B.OUT}/s{n:02d}'; mp4 = out + '.mp4'
    if os.path.exists(mp4): print('SKIP', n, flush=True); return
    sp = SPEC[n - 1]; N = max(2, round((sp['end'] - sp['start']) * 24))
    t = time.time(); A._ST.clear()
    sc = C.reset(B.W, B.H, B.S); B.build(n); soften(n); motion(n, N)
    if 8 <= n <= 13 and B.RIG[0] is not None:   # lair: the wall of monitors melts into bokeh behind the fighter
        cd = B.RIG[0].cam.data
        act = cd.animation_data.action if cd.animation_data else None
        if act is not None:   # Blender 5 layered actions keep fcurves in channelbags
            bags = [act] if hasattr(act, 'fcurves') else [cb for l in act.layers for s in l.strips for cb in s.channelbags]
            for bag in bags:
                for fc in [fc for fc in bag.fcurves if 'aperture' in fc.data_path]: bag.fcurves.remove(fc)
        cd.dof.aperture_fstop = 1.2
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .5
    sc.frame_start, sc.frame_end = 1, N
    os.makedirs(out, exist_ok=True)
    frames = list(range(1, N + 1, STEP))
    for i, f in enumerate(frames, 1):
        sc.frame_set(f); C.render(f'{out}/{i:04d}.png')
    fr = 24 / STEP
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fr), '-i', f'{out}/%04d.png',
                    '-vf', f'fps=24,trim=end_frame={N}', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', mp4], check=True)
    print('SHOT', n, 'ok', N, 'frames, %.0fs' % (time.time() - t), flush=True)

for n in range(1, 26):
    if B.ONLY and n not in B.ONLY: continue
    try: render_shot(n)
    except Exception: print('SHOT', n, 'FAIL', flush=True); traceback.print_exc()
