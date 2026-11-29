"""Animated render of «Охотник за моментами: Забвение»: board.py builds each shot, this adds motion and renders.
    blender -b -P films/moment_hunter/film.py -- out/film [W H samples] [shots, e.g. 11,20] [step]
Renders every `step`-th frame (2 = anime "on twos") to out/film/sNN/0001.png... and muxes out/film/sNN.mp4 (24 fps).
Shots whose mp4 already exists are skipped (delete it to re-render)."""
import sys, os, json, time, math, subprocess, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import board as B
from ak3 import core as C, cams as K, anim as A, cast

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
STEP = int(a[5]) if len(a) > 5 else 2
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
def walk(o, f0, f1, d):
    ob = o.arm; p = ob.location.copy(); ob.keyframe_insert('location', frame=f0)
    ob.location = p + Vector(d); ob.keyframe_insert('location', frame=f1)

def motion(n, N):
    R = B.RIG[0]; act = actors(); k = act[0] if act else None; cr = creatures()
    hits = []
    if n == 1: K.push_in(R, 1, N, .35)
    elif n == 2: K.pull_out(R, 1, N, .4, up=.6)
    elif n in (3, 23): combo(k, ('idle', dict(dur=N))); K.handheld(R, 1, N)
    elif n == 4: K.crash_zoom(R, 6)
    elif n in (5, 7, 16, 24): K.push_in(R, 1, N, .25)
    elif n == 6: combo(k, ('idle', dict(dur=N))); K.push_in(R, 1, N, .2)
    elif n == 8: c = combo(k, 'ready', ('dash', dict(dist=3.))); K.handheld(R, 1, N, amp=.02)
    elif n == 9:
        for i, g in enumerate(cr): rise(g, 1 + 3 * i, 14 + 3 * i, -.8)
        K.handheld(R, 1, N)
    elif n == 10: combo(k, ('dash', dict(dist=2.5))); K.handheld(R, 1, N, amp=.03, rot=1.5)
    elif n == 11: c = combo(k, 'ready', 'slash_h'); hits = c.hit_frames()
    elif n == 12: c = combo(k, 'block'); hits = c.hit_frames() or [8]
    elif n == 13: c = combo(k, ('spin', dict(turns=1))); K.orbit(R, 1, N, k, a0=None, a1=None) if False else K.handheld(R, 1, N, amp=.02); hits = c.hit_frames()
    elif n == 14: c = combo(k, 'landing'); hits = [2]
    elif n == 15:
        for g in cr: rise(g, 1, 30, -3.)
        K.handheld(R, 1, N, amp=.015)
    elif n == 17: combo(k, ('shout', dict(dur=N))); K.push_in(R, 1, N, .15)
    elif n == 18: combo(k, 'draw', 'ready'); K.push_in(R, 1, N, .3)
    elif n == 19: combo(k, ('dash', dict(dist=3.))); K.handheld(R, 1, N, amp=.03)
    elif n == 20: c = combo(k, ('jump_strike', dict(speed=.35))); K.slowmo_orbit(R, 1, N, k, arc=90.)
    elif n == 21: hits = [1]
    elif n == 22:
        combo(k, 'hit')
        for g in cr: rise(g, 1, N, 0.); g.root.keyframe_insert('scale', frame=1); g.root.scale *= .2; g.root.keyframe_insert('scale', frame=N)
        hits = [2]
    elif n == 25: walk(k, 1, N, (0, 3.5, 0)); K.pull_out(R, 1, N, .5, up=1.)
    for h in hits: K.impact_shake(R, h, strength=.06)

def render_shot(n):
    out = f'{B.OUT}/s{n:02d}'; mp4 = out + '.mp4'
    if os.path.exists(mp4): print('SKIP', n, flush=True); return
    sp = SPEC[n - 1]; N = max(2, round((sp['end'] - sp['start']) * 24))
    t = time.time(); A._ST.clear()
    sc = C.reset(B.W, B.H, B.S); B.build(n); motion(n, N)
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
