"""CC0 VRoid (VRM) characters re-styled as original cast: cel re-shade, ink outline, recolour,
procedural haori/sleeves, sword, IK posing, facial shape keys."""
import bpy, addon_utils, os, math
from mathutils import Vector, Euler
from . import core as C
os.environ["BLENDER_VRM_AUTOMATIC_LICENSE_CONFIRMATION"] = "true"
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'vrm')
_on = False

def _enable():
    global _on
    if not _on:
        addon_utils.enable('bl_ext.user_default.vrm', default_set=True); _on = True

# cast -> base model + recolours (multiply tints per material keyword)
CAST = {
    'hunter':  dict(vrm='hairmale', tint={'Tops': '#2a2c44', 'HAIR': '#7a6a8a', 'Bottoms': '#3a3a50'}, haori=('#e8762a', '#1c1a24'), eye='#ff8a3a'),
    'mentor':  dict(vrm='fumiriya', tint={'HAIR': '#ffffff', 'Tops': '#30344a', 'Bottoms': '#30344a'}, haori=None, visor=True),
    'girl':    dict(vrm='default-character', tint={'HAIR': '#ff9a70'}, haori=None),
    'villain': dict(vrm='vita', tint={'HAIR': '#ffc0d0'}, haori=('#eeeae2', '#a01828')),
    'brute':   dict(vrm='basemale', tint={'Body': '#d0a080'}, haori=None, scale=1.12),
}

def _humanoid(arm):
    return {b.name: b for b in arm.pose.bones}

class Actor:
    def __init__(self, name, kind='hunter', expr=None):
        _enable()
        P = CAST[kind]; self.kind = kind; self.name = name
        before = set(bpy.data.objects)
        r = bpy.ops.import_scene.vrm(filepath=os.path.join(ROOT, P['vrm'] + '.vrm'))
        assert r == {'FINISHED'}, r
        new = [o for o in bpy.data.objects if o not in before]
        self.objs = new
        self.arm = next(o for o in new if o.type == 'ARMATURE'); self.arm.name = name + '_arm'
        self.meshes = [o for o in new if o.type == 'MESH']
        self.face = next((o for o in self.meshes if o.data.shape_keys and any('Fcl_' in k.name for k in o.data.shape_keys.key_blocks)), None)
        self.pb = _humanoid(self.arm)
        self.H = (self.arm.data.bones['J_Bip_C_Head'].head_local).z
        sc = P.get('scale', 1.)
        self.arm.scale = (sc, sc, sc)
        self._retoon(P)
        for o in self.meshes:
            isface = o is self.face
            C.outline(o, .0018 if isface else .0045)
        # disable MToon outline geometry modifiers if any
        for o in self.meshes:
            for m in list(o.modifiers):
                if m.type == 'NODES': m.show_render = False
        self.targets = {}
        self._ik()
        if P.get('haori'): self.haori(*P['haori'])
        if expr: self.expr(expr)

    def _retoon(self, P):
        for o in self.meshes:
            for i, m in enumerate(o.data.materials):
                if m is None or m.node_tree is None: continue
                img = None
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE' and 'BaseColor' in n.name and n.image: img = n.image
                if img is None:
                    for n in m.node_tree.nodes:
                        if n.type == 'TEX_IMAGE' and n.image and 'nml' not in n.image.name and 'Matcap' not in n.image.name and 'None' not in n.image.name:
                            img = n.image; break
                if img is None: continue
                nm = m.name
                tint = next((v for k, v in P['tint'].items() if k in nm), None)
                is_face = 'FACE' in nm or 'EYE' in nm or 'Face' in nm
                is_hair = 'HAIR' in nm
                alpha = any(k in nm for k in ('Eyeline', 'Eyelash', 'Brow', 'EyeHighlight', 'EyeExtra', 'Mouth', 'HAIR', 'Iris', 'EyeWhite', 'Accessory'))
                shade = '#c87a90' if ('SKIN' in nm or 'Face' in nm) else ('#4a3a80' if is_hair else '#3a3070')
                amt = .32 if ('SKIN' in nm) else (.5 if is_hair else .55)
                if any(k in nm for k in ('EyeHighlight', 'EyeIris', 'EyeWhite', 'Eyeline', 'Eyelash', 'Brow', 'Mouth', 'EyeExtra')): amt = 0.
                nmat = C.toon(f'{self.name}_{nm}', '#ffffff', shade, amt, '#bcd4ff', .35 if not is_face else 0.,
                              spec=.25 if is_hair else 0., tex=img, split=.48, alpha=alpha, tint=tint, soft=.03)
                o.data.materials[i] = nmat

    def _ik(self):
        A = self.arm
        for k in 'LR':
            sd = 1 if k == 'L' else -1
            for limb, bone, pole in (('hand', f'J_Bip_{k}_LowerArm', (sd * .35, .6, 1.2)), ('foot', f'J_Bip_{k}_LowerLeg', (sd * .1, -.8, .55))):
                b = A.data.bones[bone]
                t = bpy.data.objects.new(f'{self.name}_ik_{limb}{k}', None); C.link(t)
                t.parent = A; t.location = b.tail_local
                p = bpy.data.objects.new(f'{self.name}_pole_{limb}{k}', None); C.link(p)
                p.parent = A; p.location = pole
                c = self.pb[bone].constraints.new('IK'); c.target = t; c.pole_target = p; c.chain_count = 2
                c.pole_angle = math.radians(0 if limb == 'foot' else (180 if k == 'L' else 0))
                c.use_tail = True
                self.targets[limb + k] = t; self.targets['pole_' + limb + k] = p
                self.targets['rest_' + limb + k] = b.tail_local.copy()

    def expr(self, e):
        """e: preset name or dict of shape-key suffix -> weight"""
        pre = {'calm': {}, 'angry': {'BRW_Angry': 1, 'EYE_Angry': .7, 'MTH_Angry': .5},
               'shout': {'BRW_Angry': 1, 'EYE_Angry': .6, 'MTH_A': 1, 'HA_Fung1': .6},
               'closed': {'EYE_Close': 1}, 'smile': {'ALL_Fun': .8}, 'wide': {'EYE_Surprised': 1, 'BRW_Surprised': 1, 'MTH_O': .4},
               'grin': {'BRW_Angry': .6, 'MTH_Joy': .8, 'EYE_Fun': .3, 'HA_Fung2': .6}, 'sad': {'ALL_Sorrow': .8},
               'focus': {'BRW_Angry': .7, 'EYE_Angry': .35}}
        w = pre.get(e, e) if isinstance(e, str) else e
        if not self.face: return
        for kb in self.face.data.shape_keys.key_blocks[1:]:
            kb.value = 0
            for suf, v in w.items():
                if kb.name.endswith('Fcl_' + suf): kb.value = v

    def rot(self, bone, deg, frame=None):
        pb = self.pb[bone]; pb.rotation_mode = 'XYZ'
        pb.rotation_euler = Euler([math.radians(d) for d in deg])
        if frame is not None: pb.keyframe_insert('rotation_euler', frame=frame)

    def fingers(self, k, curl=1., thumb=None):
        for f in ('Index', 'Middle', 'Ring', 'Little'):
            for j in (1, 2, 3):
                self.rot(f'J_Bip_{k}_{f}{j}', (0, 0, (-1 if k == 'L' else 1) * -75 * curl))
        th = curl * .6 if thumb is None else thumb
        for j in (2, 3):
            self.rot(f'J_Bip_{k}_Thumb{j}', (0, (-1 if k == 'L' else 1) * 40 * th, 0))

    def pose(self, loc=(0, 0, 0), yaw=0., hips=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0),
             hand_L=None, hand_R=None, foot_L=None, foot_R=None, elbow_L=None, elbow_R=None, knee_L=None, knee_R=None,
             hip_drop=0., wrist_L=(0, 0, 0), wrist_R=(0, 0, 0), grip=None, frame=None):
        A = self.arm
        A.location = loc; A.rotation_euler = (0, 0, math.radians(yaw))
        self.rot('J_Bip_C_Hips', hips); self.rot('J_Bip_C_Spine', spine); self.rot('J_Bip_C_Chest', chest)
        self.rot('J_Bip_C_UpperChest', (0, 0, 0)); self.rot('J_Bip_C_Neck', neck); self.rot('J_Bip_C_Head', head)
        hp = self.pb['J_Bip_C_Hips']; hp.location = (0, -hip_drop, 0)
        for k, h, e, w in (('L', hand_L, elbow_L, wrist_L), ('R', hand_R, elbow_R, wrist_R)):
            self.targets['hand' + k].location = Vector(h) if h else self.targets['rest_hand' + k]
            if e: self.targets['pole_hand' + k].location = e
            self.rot(f'J_Bip_{k}_Hand', w)
        for k, f, kn in (('L', foot_L, knee_L), ('R', foot_R, knee_R)):
            self.targets['foot' + k].location = Vector(f) if f else self.targets['rest_foot' + k]
            if kn: self.targets['pole_foot' + k].location = kn
        if grip:
            for k, g in zip('LR', grip):
                if g is not None: self.fingers(k, g)
        if frame is not None:
            A.keyframe_insert('location', frame=frame); A.keyframe_insert('rotation_euler', frame=frame)
            hp.keyframe_insert('location', frame=frame)
            for t in self.targets.values():
                if hasattr(t, 'keyframe_insert'): t.keyframe_insert('location', frame=frame)
        bpy.context.view_layer.update()

    def bone_world(self, bone, tail=False):
        bpy.context.view_layer.update()
        pb = self.pb[bone]; return self.arm.matrix_world @ (pb.tail if tail else pb.head)

    def sword(self, k='R', length=.98, col='#d8e2f0', guard='#d8b04a', glow=None):
        hb = self.arm.data.bones[f'J_Bip_{k}_Middle1']
        root = bpy.data.objects.new(self.name + '_sword', None); C.link(root)
        mb = C.toon('blade', col, '#4a5a80', .5, '#ffffff', .6, spec=.9) if not glow else C.emissive('bladeg', glow, 6)
        mh = C.toon('hilt', '#1a1420', '#000000', .4, '#8a7aa0', .3)
        mg = C.toon('guard', guard, '#5a3a10', .5, spec=.6)
        parts = [C.prim('cube', (0, 0, length / 2 + .03), (.011, .022, length / 2), mat=mb),
                 C.prim('cyl', (0, 0, -.06), (.016, .016, .11), mat=mh, vertices=10),
                 C.prim('cyl', (0, 0, .025), (.05, .05, .008), mat=mg, vertices=24)]
        for p in parts: p.parent = root; C.outline(p, .003)
        root.parent = self.arm; root.parent_type = 'BONE'; root.parent_bone = hb.name
        # bone space: Y along finger; blade axis must be perpendicular to fingers (through fist)
        root.location = (0, -hb.length, 0)
        root.rotation_euler = (0, 0, 0)
        self.sword_root = root
        return root

    def haori(self, col, col2):
        """open knee-length coat + wide sleeves, manually weighted to VRM bones"""
        from . import char as Ch
        A = self.arm; B = A.data.bones
        g = lambda n: Vector(B[n].head_local)
        mc = C.toon(self.name + '_haori', col, '#5a3060', .5, '#ffe0b0', .3)
        sh_z = g('J_Bip_L_UpperArm').z; hip_z = g('J_Bip_C_Hips').z; kn_z = g('J_Bip_L_LowerLeg').z
        V, F = [], []; rings = 10; seg = 32
        for i in range(rings):
            t = i / (rings - 1); z = sh_z + .01 - t * (sh_z - kn_z + .04)
            rx = .17 + .08 * t; ry = .13 + .07 * t
            if t < .25: rx = .15 + .08 * t; ry = .115 + .06 * t
            for k in range(seg + 1):
                a = -math.pi / 2 + .38 + (2 * math.pi - .76) * k / seg
                V.append((math.cos(a) * rx, math.sin(a) * ry + .005, z))
        for i in range(rings - 1):
            for k in range(seg):
                a = i * (seg + 1) + k; F.append((a, a + 1, a + seg + 2, a + seg + 1))
        coat = C.new_mesh_obj(self.name + '_coat', V, F, mc)
        sol = coat.modifiers.new('th', 'SOLIDIFY'); sol.thickness = .008
        bpy.context.view_layer.objects.active = coat; bpy.ops.object.modifier_apply(modifier='th')
        C.smooth(coat, 1)
        def cw(co):
            z = co.z
            if z > hip_z + .25: return {'J_Bip_C_UpperChest': 1.}
            if z > hip_z + .08: t = (z - hip_z - .08) / .17; return {'J_Bip_C_UpperChest': t, 'J_Bip_C_Spine': 1 - t}
            if z > hip_z - .05: return {'J_Bip_C_Hips': 1.}
            side = 'L' if co.x > 0 else 'R'
            t = min(1, (hip_z - .05 - z) / .25) * min(1, abs(co.x) / .06) * (.85 if co.y < 0 else .5)
            return {'J_Bip_C_Hips': 1 - t, f'J_Bip_{side}_UpperLeg': t}
        Ch.weights(coat, A, cw); C.outline(coat, .005)
        # sleeves: wide tubes along upper/lower arm
        for k in 'LR':
            sd = 1 if k == 'L' else -1
            a, e, w = g(f'J_Bip_{k}_UpperArm'), g(f'J_Bip_{k}_LowerArm'), g(f'J_Bip_{k}_Hand')
            Vs, Fs = [], []; n = 12; segs = 18
            path = [a + (e - a) * (i / 5) for i in range(5)] + [e + (w - e) * (i / 6) for i in range(7)]
            for i, p in enumerate(path):
                t = i / (len(path) - 1)
                r = .07 + .03 * t; drop = .05 * t * t   # widening, hanging sleeve
                for j in range(segs):
                    th = 2 * math.pi * j / segs
                    Vs.append((p.x, p.y + math.cos(th) * r, p.z + math.sin(th) * r * 1.1 - (drop if math.sin(th) < 0 else 0) * 2))
            for i in range(len(path) - 1):
                for j in range(segs):
                    a0 = i * segs + j; a1 = i * segs + (j + 1) % segs
                    Fs.append((a0, a1, a1 + segs, a0 + segs))
            sl = C.new_mesh_obj(f'{self.name}_sleeve{k}', Vs, Fs, mc)
            sol = sl.modifiers.new('th', 'SOLIDIFY'); sol.thickness = .006
            bpy.context.view_layer.objects.active = sl; bpy.ops.object.modifier_apply(modifier='th')
            C.smooth(sl, 1)
            el_x = e.x
            def sw(co, el_x=el_x, sd=sd, k=k):
                d = (co.x - el_x) * sd
                if d < -.04: return {f'J_Bip_{k}_UpperArm': 1.}
                if d > .04: return {f'J_Bip_{k}_LowerArm': 1.}
                t = (d + .04) / .08; return {f'J_Bip_{k}_UpperArm': 1 - t, f'J_Bip_{k}_LowerArm': t}
            Ch.weights(sl, A, sw); C.outline(sl, .004)
        self.coat = coat
