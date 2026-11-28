import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from ak3 import core as C, char as Ch, env as E
shot = sys.argv[sys.argv.index('--') + 1]
W, H = (1080, 1920)
sc = C.reset(W, H, 16)
try:
    sc.eevee.use_raytracing = True
except Exception as e: print('NO RT', e)
if shot in ('street', 'face', 'hand'):
    C.world('#0a1028', 1.)
    E.street(seed=4)
    C.sun((-.3, .6, -.6), '#6a80c0', 1.2)
if shot == 'street':
    h = Ch.Char('hero', 'hunter', expr='angry', hand_pose=('open', 'grip'))
    h.sword('R')
    h.pose(loc=(-.6, 1.5, 0), yaw=-20, hip_drop=.18, spine=(10, 0, 0), chest=(5, -25, 0),
           hand_R=(-.45, -.55, 1.35), hand_L=(.45, -.3, 1.1), foot_L=(.25, -.45, .09), foot_R=(-.2, .45, .12),
           knee_L=(.3, -.8, .5), knee_R=(-.2, -.6, .5))
    E.demon((1.0, 5.2, 0), 2.3, 160)
    C.point((-.5, .5, 2.2), '#5ab0ff', 400, .2)
    cam = C.camera((-2.4, -4.2, .55), (0.3, 3.2, 1.9), 22)
elif shot == 'face':
    h = Ch.Char('hero', 'hunter', expr='calm')
    h.pose(head=(0, 0, 0))
    C.point((-.9, -.8, 2.0), '#ffe0c0', 120, .1)
    C.point((.8, .6, 1.9), '#4ab0ff', 160, .1)
    cam = C.camera((.18, -.72, 1.66), (0, 0, 1.63), 55, dof=.74, fstop=1.4)
elif shot == 'hand':
    h = Ch.Char('hero', 'hunter', expr='calm', hand_pose=('relax', 'open'))
    h.pose(hand_R=(-.18, -.42, 1.45), elbow_R=(-.6, .2, 1.2), wrist_R=(0, 0, 0))
    C.point((-.6, -1.0, 2.0), '#bfe8ff', 160, .1)
    C.point((.5, .4, 1.8), '#2ad0c0', 220, .1)
    cam = C.camera((-.05, -1.25, 1.5), (-.15, -.4, 1.45), 45, dof=.85, fstop=1.8)
elif shot == 'burn':
    C.world('#1a0804', 1.)
    E.street(seed=9, burning=True)
    C.sun((.4, .5, -.5), '#ff9a50', 1.5)
    h = Ch.Char('hero', 'hunter', expr='shout', hand_pose=('fist', 'fist'))
    h.pose(loc=(-.5, 2.0, 0), yaw=-70, hip_drop=.25, spine=(15, 0, 0), chest=(0, -30, 0),
           hand_R=(-.1, -.75, 1.3), hand_L=(.3, .1, 1.15), foot_L=(.25, -.55, .09), foot_R=(-.15, .55, .2),
           knee_L=(.3, -.9, .5), knee_R=(-.15, -.4, .5))
    v = Ch.Char('vil', 'villain', expr='grin', hand_pose=('open', 'claw'))
    v.pose(loc=(.6, 2.3, 0), yaw=110, spine=(-12, 0, 0), chest=(0, 20, 0), hand_L=(.45, -.2, 1.5), hand_R=(-.3, -.4, 1.2),
           foot_L=(.2, -.2, .09), foot_R=(-.2, .35, .09))
    for k, (x, y) in enumerate(((-3.5, 6), (3.2, 9), (-2.5, 14), (2.8, 3))):
        C.point((x, y, .8), '#ff7a2a', 900, .6)
    cam = C.camera((-.6, -2.2, .7), (0, 2.2, 1.2), 26)
C.render(f'out/t3_{shot}.png')
