import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from ak3 import core as C, vrm as V
C.reset(540, 960, 8)
C.world('#303850', 1.)
h = V.Actor('hero', 'hunter', expr='angry')
h.sword('R')
h.pose(hip_drop=.1, spine=(8, 0, 0), chest=(0, -15, 0),
       hand_R=(-.06, -.38, 1.12), hand_L=(.06, -.32, 1.02), elbow_R=(-.6, .3, 1.0), elbow_L=(.6, .3, .9),
       foot_L=(.16, -.35, .12), foot_R=(-.16, .38, .12), knee_L=(.2, -1, .5), knee_R=(-.2, -1, .5), grip=(1, 1))
C.sun((-.4, .6, -.6), '#fff4e8', 3)
C.point((.9, .9, 1.9), '#4ab0ff', 200, .2)
cam = C.camera((-1.6, -3.0, 1.0), (0, 0, .9), 40)
C.render('out/t7_body.png')
C.set_cam(cam, (-.25, -.85, 1.48), (0, 0, 1.45), 50)
C.render('out/t7_face.png')
