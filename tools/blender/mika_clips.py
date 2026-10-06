"""Procedural Golden Sample clips for Mika Blaze, baked onto the existing rig at 24 fps.

Each clip is a function of normalised time returning a `Pose`. `solve()` turns a Pose into bone matrices
(torso as armature-space rotations about each bone head, arms and legs by two-bone IK to the steering
wheel and pedals, ponytail as a four-stage chain with per-stage time lag). All frames are solved before any
key is written, because an assigned action would overwrite hand-posed bones on every dependency update.
Nothing here depends on Blender physics or constraints: Defold only needs baked bone transforms.

Axes (armature space, Blender): +X her left, -Y forward, +Z up. Rotation triples are
(pitch forward, yaw to her left, roll toward her left) in radians.
"""
import math
from dataclasses import dataclass,field
import bpy
from mathutils import Vector,Matrix,Euler
from metal_kit_geometry import point
from mika_style import pony_y
from mika_rig import chain_joint,orient,PONY_SEATED

FPS=24
CLIPS=['drive_idle','drive_left','drive_right','drive_accel','drive_brake','drive_hit','garage_idle','victory','defeat']
HUB=Vector((0,.272,.465))                       # steering hub relative to the driver origin (game metres)
AXIS=Vector((0,.502,.865)).normalized()         # wheel normal, pointing away from the driver
GRIP_WRIST={1:Vector((.177,.271,.407)),-1:Vector((-.177,.271,.407))}
GRIP_TIP={1:Vector((.168,.272,.455)),-1:Vector((-.168,.272,.455))}
ANKLE={1:Vector((.115,-.285,.36)),-1:Vector((-.115,-.285,.36))}
SIDE={1:'R',-1:'L'}
GARAGE_PONY=[(12,-.04),(16,-.06),(26,-.10),(70,-.14)]
PONY_GAIN=[1.0,1.7,2.5,3.4]                       # degrees of tail swing per degree of head/torso motion
PONY_LAG=2.0                                      # frames of delay per stage
DROOP_CAP=[2.0,2.5,3.5,18.0]                      # degrees a lagged swing may lower each stage below its base slope
Z3=(0.0,0.0,0.0)


@dataclass
class Pose:
    pelvis:tuple=Z3;spine:tuple=Z3;chest:tuple=Z3;neck:tuple=Z3;head:tuple=Z3
    shrug:tuple=(0.0,0.0)             # clavicle lift, radians: (side -1 / L, side +1 / R)
    wheel:float=0.0                   # steering angle, + is left
    grip:float=.55                    # 0 relaxed .. 1 tight .. 1.5 fist
    hand_off:dict=field(default_factory=lambda:{1:Z3,-1:Z3})     # wrist target offset, game metres
    hand_free:dict=field(default_factory=lambda:{1:None,-1:None})  # side -> (wrist target, hand tip, weight): free hand blended with the wheel grip
    pony:list=field(default_factory=lambda:list(PONY_SEATED))    # base (slope deg, drift) per stage
    signal:tuple=(0.0,0.0)            # (pitch, yaw) that the tail lags behind, radians
    flutter:float=1.0                 # gentle wind flutter amplitude multiplier


def bump(u,power=1.6):
    u=max(0.0,min(1.0,u));return math.sin(math.pi*u)**power


def damped(t,rate,freq):
    return math.exp(-rate*t)*math.sin(math.tau*freq*t)


def ease(u):
    u=max(0.0,min(1.0,u));return u*u*(3-2*u)


# ---- clip definitions: (frames, loops, pose function of u in [0,1]) ---------------------------------
def drive_idle(u):
    breath=math.sin(math.tau*u)
    return Pose(chest=(.014*breath,0,0),spine=(.006*breath,0,0),shrug=(.012*breath,.012*breath),
                head=(.020*math.sin(math.tau*u+.8),.035*math.sin(math.tau*u+2.0),.012*math.sin(math.tau*u*2+.4)),
                neck=(-.008*breath,0,0),wheel=.045*math.sin(math.tau*u+.5),grip=.55,
                signal=(.020*math.sin(math.tau*u+.8),.035*math.sin(math.tau*u+2.0)))


def drive_steer(direction):
    def pose(u):
        w=math.sin(math.tau*u+.4);lean=.045*direction
        head=(.01*w,.11*direction,-.5*lean)         # head stabilises against the lean and looks into the turn
        return Pose(wheel=.75*direction+.03*w,grip=.75,chest=(.0,.03*direction,lean),spine=(0,0,.6*lean),pelvis=(0,0,.3*lean),
                    head=head,shrug=(.02*(direction>0)+.012*w,.02*(direction<0)+.012*w),
                    pony=[(s,d-.05*direction) for s,d in PONY_SEATED],signal=(.0,.11*direction+.04*w),flutter=1.3)
    return pose


def drive_accel(u):
    b=bump(u,1.4)
    return Pose(chest=(-.12*b,0,0),spine=(-.05*b,0,0),neck=(.03*b,0,0),head=(-.085*b,0,0),shrug=(.045*b,.045*b),
                grip=.55+.35*b,hand_off={1:(0,0,-.012*b),-1:(0,0,-.012*b)},
                pony=[(s-4*b*(i+1)/4,d) for i,(s,d) in enumerate(PONY_SEATED)],signal=(-.12*b,0),flutter=1.4)


def drive_brake(u):
    b=bump(u,1.3);lag=bump(u-.06,1.3)
    return Pose(chest=(.15*b,0,0),spine=(.06*b,0,0),neck=(.04*b,0,0),head=(.105*lag,0,0),shrug=(.03*b,.03*b),
                grip=.55+.45*b,hand_off={1:(0,.004*b,.014*b),-1:(0,.004*b,.014*b)},
                pony=[(max(2,s-7*b*(i+1)/2),d) for i,(s,d) in enumerate(PONY_SEATED)],signal=(.18*b,0),flutter=.8)


def drive_hit(u):
    t=u*.75
    j=bump(u*2.6,1.2) if u<.38 else 0.0              # fast jolt in the first third
    s=damped(t,5.0,2.6)
    return Pose(chest=(-.11*j+.02*s,.05*s,.08*s),spine=(-.05*j,0,.045*s),pelvis=(0,0,.025*s),
                head=(-.20*j+.08*damped(t-.05,4.0,2.2),.11*s,.09*damped(t-.04,4.5,2.4)),
                neck=(.03*j,0,0),shrug=(.06*j,.06*j),wheel=.09*s,grip=1.0,
                signal=(-.30*j,.18*s),flutter=1.2)


def garage_idle(u):
    breath=math.sin(math.tau*u);shift=math.sin(math.tau*u+.9)
    return Pose(spine=(-.03+.006*breath,0,.012*shift),chest=(-.02+.018*breath,.03*shift,.01*shift),pelvis=(0,0,.025*shift),
                shrug=(.010*breath,.010*breath),neck=(.006*breath,0,0),
                head=(-.02+.015*math.sin(math.tau*u+.3),.14*math.sin(math.tau*u+.3),.04*math.sin(math.tau*u+.9)),
                grip=.45,wheel=.0,hand_off={1:(0,0,0),-1:(0,-.014,0)},   # both hands stay on the rim, the far one a little lower
                pony=list(GARAGE_PONY),signal=(.015*math.sin(math.tau*u+.3),.14*math.sin(math.tau*u+.3)),flutter=.6)


def victory(u):
    dip=bump(u/.18,1.0) if u<.18 else 0.0                           # anticipation: a small dip before the pump
    up=ease((u-.14)/.22)+.07*bump((u-.30)/.26,1.0)                  # pump with a slight overshoot, then hold
    weight=ease((u-.10)/.20)
    sway=.012*damped(max(0.0,u-.42),2.2,3.0)*weight
    fist=Vector((.30,.70+.05*up+sway*2,.16));tip=fist+Vector((.006,.08,.02))   # beside and above the head, never in front of the face
    return Pose(chest=(-.05*up+.02*dip,.10*up,-.02*up),spine=(-.02*up+.02*dip,.04*up,0),shrug=(.0,.09*weight),
                head=(-.10*up+.04*dip,.13*up,.07*up+sway*2),neck=(-.02*up,0,0),grip=.55+.95*weight,
                hand_free={1:(fist,tip,weight),-1:None},hand_off={1:Z3,-1:(0,.012*up,0)},
                pony=[(max(2,s-6*up*(i+1)/2),d) for i,(s,d) in enumerate(PONY_SEATED)],
                signal=(-.10*up+.05*dip,.13*up),flutter=1.5)


def defeat(u):
    sag=ease(u/.35);sigh=bump((u-.45)/.30,1.0)
    return Pose(chest=(.10*sag+.02*sigh,0,0),spine=(.05*sag,0,0),pelvis=(-.015*sag,0,0),shrug=(-.045*sag,-.045*sag),
                neck=(.05*sag,0,0),head=(.20*sag,.24*sag,-.06*sag),grip=.55-.35*sag,
                hand_off={1:(0,-.05*sag,.012*sag),-1:(0,-.05*sag,.012*sag)},
                pony=list(GARAGE_PONY),signal=(.20*sag,.24*sag),flutter=.5)


DEFS={'drive_idle':(60,True,drive_idle),'drive_left':(36,True,drive_steer(1)),'drive_right':(36,True,drive_steer(-1)),
      'drive_accel':(20,False,drive_accel),'drive_brake':(20,False,drive_brake),'drive_hit':(18,False,drive_hit),
      'garage_idle':(72,True,garage_idle),'victory':(60,False,victory),'defeat':(60,False,defeat)}


# ---- solver --------------------------------------------------------------------------------------
def rotate_about_head(rig,name,rotation):
    pitch,yaw,roll=rotation
    if not (pitch or yaw or roll):return
    pb=rig.pose.bones[name];h=pb.head.copy()
    r=(Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(roll,4,'Y')@Matrix.Rotation(pitch,4,'X'))
    pb.matrix=Matrix.Translation(h)@r@Matrix.Translation(-h)@pb.matrix
    bpy.context.view_layer.update()


def ik_arm(rig,s,target,tip,reach_margin=.004):
    side=SIDE[s];upper=rig.pose.bones['upper_arm.'+side];shoulder=Vector(upper.head)
    shoulder=Vector((shoulder.x,shoulder.z,-shoulder.y))             # armature -> game metres
    l1=rig.data.bones['upper_arm.'+side].length;l2=rig.data.bones['forearm.'+side].length
    d=(target-shoulder).length;limit=l1+l2-reach_margin
    if d>limit:target=shoulder+(target-shoulder).normalized()*limit
    elbow=chain_joint(shoulder,target,l1,l2,(s,0,-.4))
    orient(rig,'upper_arm.'+side,shoulder,elbow);orient(rig,'forearm.'+side,elbow,target)
    hand_dir=(tip-target).normalized()*rig.data.bones['hand.'+side].length
    orient(rig,'hand.'+side,target,target+hand_dir)


def set_fingers(rig,grip):
    for s in (1,-1):
        for label in ('index','middle','ring','little'):
            for joint in (1,2,3):
                pb=rig.pose.bones[f'{label}.{joint:02d}.{SIDE[s]}'];pb.rotation_mode='QUATERNION'
                angle=(.10+.55*grip) if joint==1 else (.15+.72*grip)
                pb.rotation_quaternion=Euler((angle,0,0)).to_quaternion()
    bpy.context.view_layer.update()


def tie_point(rig):
    head=rig.pose.bones['head'];rest=rig.data.bones['head'].matrix_local
    return Vector(head.matrix@rest.inverted()@point((0,pony_y(.818),-.13)))


def pony_state(poses,frame_index,count,loops):
    """Per-stage (slope, drift) for one frame: base + lagged head/torso signal + gentle flutter."""
    base=poses[frame_index];out=[]
    for i,(slope,drift) in enumerate(base.pony):
        k=frame_index-PONY_LAG*(i+1)
        if loops:k%=count
        else:k=max(0,k)
        sig=poses[int(k)].signal if not loops else poses[int(k)%count].signal
        base_slope=slope;slope=slope-math.degrees(sig[0])*PONY_GAIN[i]
        drift=drift-math.sin(sig[1])*.09*PONY_GAIN[i]
        phase=math.tau*(frame_index/count)
        slope+=base.flutter*(.8+.8*i)*math.sin(phase*(1+i%2)+i*1.1)
        drift+=base.flutter*.012*(1+i)*math.sin(phase+i*.9)
        out.append((max(2.0,min(slope,base_slope+DROOP_CAP[i])),drift))   # upward swing is free; drooping below the base is capped
    return out


def solve(rig,base,pose,pony):
    """Pose the rig from the seated base for one frame; returns {bone: matrix_basis}."""
    for pb in rig.pose.bones:pb.rotation_mode='QUATERNION';pb.matrix_basis=base[pb.name].copy()
    bpy.context.view_layer.update()
    for name,rotation in (('pelvis',pose.pelvis),('spine',pose.spine),('chest',pose.chest),('neck',pose.neck),('head',pose.head)):
        rotate_about_head(rig,name,rotation)
    for s in (1,-1):
        lift=pose.shrug[0 if s<0 else 1]
        rotate_about_head(rig,'clavicle.'+SIDE[s],(0,0,-s*lift))
    # Arms: wrists ride the wheel rim (rotated about the wheel axis) unless a free target is given.
    spin=Matrix.Rotation(-pose.wheel,3,AXIS)
    for s in (1,-1):
        free=pose.hand_free[s];off=Vector(pose.hand_off[s])
        target=HUB+spin@(GRIP_WRIST[s]-HUB)+off;tip=HUB+spin@(GRIP_TIP[s]-HUB)+off
        if free is not None:
            target=target.lerp(Vector(free[0]),free[2]);tip=tip.lerp(Vector(free[1]),free[2])
        ik_arm(rig,s,target,tip);bpy.context.view_layer.update()
    set_fingers(rig,pose.grip)
    # Legs stay on the pedals; hips follow the pelvis so the IK is solved from the posed hip.
    for s in (1,-1):
        side=SIDE[s];thigh=rig.pose.bones['thigh.'+side];hip=Vector(thigh.head);hip=Vector((hip.x,hip.z,-hip.y))
        l1=rig.data.bones['thigh.'+side].length;l2=rig.data.bones['shin.'+side].length
        ankle=ANKLE[s];d=(ankle-hip).length;limit=l1+l2-.004
        if d>limit:ankle=hip+(ankle-hip).normalized()*limit
        knee=chain_joint(hip,ankle,l1,l2,(0,1,1))
        orient(rig,'thigh.'+side,hip,knee);orient(rig,'shin.'+side,knee,ankle)
        foot_dir=Vector((0,-.035,.12)).normalized()*rig.data.bones['foot.'+side].length
        orient(rig,'foot.'+side,ankle,ankle+foot_dir)
    bpy.context.view_layer.update()
    tie=tie_point(rig);a=Vector((tie.x,tie.z,-tie.y))
    for i,(slope,drift) in enumerate(pony):
        name='pony.0'+str(i+1);r=math.radians(slope)
        # Stage directions are absolute (kart space); head motion reaches the tail through the lagged signal.
        direction=Vector((drift,-math.sin(r),-math.cos(r))).normalized()
        b=a+direction*rig.data.bones[name].length;orient(rig,name,a,b);a=b
    bpy.context.view_layer.update()
    return {pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones}


def capture_base(rig):
    action=bpy.data.actions['Drive_Seated'];rig.animation_data_create();rig.animation_data.action=action
    if action.slots:rig.animation_data.action_slot=action.slots[0]
    bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    base={pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones}
    rig.animation_data.action=None
    return base


def write_action(rig,name,frames,loops):
    action=bpy.data.actions.new(name);action.use_fake_user=True
    rig.animation_data.action=action
    for index,matrices in enumerate(frames):
        frame=1+index
        for pb in rig.pose.bones:
            m=matrices[pb.name];pb.rotation_mode='QUATERNION'
            pb.location=m.to_translation();pb.rotation_quaternion=m.to_quaternion();pb.scale=m.to_scale()
            for path in ('location','rotation_quaternion','scale'):pb.keyframe_insert(data_path=path,frame=frame,group=pb.name)
    action['loops']=loops;action['frames']=len(frames);action['fps']=FPS
    rig.animation_data.action=None
    return action


def author(rig,names=None):
    """Create every clip action on the rig (meshes hidden meanwhile: only the armature is evaluated)."""
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];hidden=[(o,o.hide_viewport) for o in meshes]
    for o in meshes:o.hide_viewport=True
    created={}
    try:
        base=capture_base(rig)
        for name in names or CLIPS:
            count,loops,fn=DEFS[name]
            total=count+1 if loops else count
            poses=[fn((i%count)/count if loops else i/(count-1)) for i in range(total)]
            if loops:poses[-1]=poses[0]
            frames=[]
            for i in range(total):
                pony=pony_state(poses,i if not loops or i<count else 0,count if loops else total,loops)
                frames.append(solve(rig,base,poses[i],pony))
            created[name]=write_action(rig,name,frames,loops)
    finally:
        for o,state in hidden:o.hide_viewport=state
        # Leave the neutral seated pose active: validators append only the scene, and Blender then brings in just the
        # action the rig references, which the static assembly checks (posed_meshes) need to be Drive_Seated.
        seated=bpy.data.actions['Drive_Seated'];rig.animation_data.action=seated
        if seated.slots:rig.animation_data.action_slot=seated.slots[0]
        bpy.context.scene.frame_set(1)
    return created
