"""Small editable deformation rig; two authored poses, no runtime skeleton needed."""
import bpy, math
from mathutils import Vector, Matrix
from metal_kit_geometry import point
from mika_style import game,HEAD_DROP,PONY_SCALE,pony_y
from mika_hands import scaled

def chain_joint(a,b,l1,l2,pole):
    a,b,pole=Vector(a),Vector(b),Vector(pole);axis=(b-a).normalized();d=(b-a).length
    assert abs(l1-l2)<d<l1+l2,(d,l1,l2)
    x=(l1*l1-l2*l2+d*d)/(2*d);h=math.sqrt(max(0,l1*l1-x*x))
    perpendicular=(pole-axis*pole.dot(axis)).normalized()
    return a+axis*x+perpendicular*h

def make_rig():
    data=bpy.data.armatures.new('Mika deformation skeleton');rig=bpy.data.objects.new('RIG_mika-blaze',data)
    bpy.context.scene.collection.objects.link(rig);rig.show_in_front=True;data.display_type='OCTAHEDRAL'
    bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
    specs=[('root',(0,-.025,-.02),(0,.045,-.02),None),('pelvis',(0,0,-.02),(0,.1,-.02),'root'),
           ('spine',(0,.1,-.02),(0,.25,-.023),'pelvis'),('chest',(0,.25,-.023),(0,.465,-.023),'spine'),
           ('neck',(0,.465,-.023),(0,.595-HEAD_DROP,-.005),'chest'),('head',(0,.595-HEAD_DROP,-.005),(0,.83-HEAD_DROP,-.005),'neck')]
    for s,side in ((-1,'L'),(1,'R')):
        sh=(s*.175,.423,-.023);el=(s*.303,.175,-.023);wr=(s*.375,-.035,-.023);ha=scaled((s*.385,-.066,-.023),s)
        hip=(s*.079,-.017,-.02);knee=(s*.09,-.412,-.02);ankle=(s*.094,-.75,-.02)
        specs.extend([('clavicle.'+side,(0,.423,-.023),sh,'chest'),('upper_arm.'+side,sh,el,'clavicle.'+side),
                      ('forearm.'+side,el,wr,'upper_arm.'+side),('hand.'+side,wr,ha,'forearm.'+side),
                      ('thigh.'+side,hip,knee,'pelvis'),('shin.'+side,knee,ankle,'thigh.'+side),
                      ('foot.'+side,ankle,(s*.094,-.83,.085),'shin.'+side)])
    specs.extend([('pony.01',(0,pony_y(.818),-.13),(-.013,pony_y(.58),-.188),'head'),
                  ('pony.02',(-.013,pony_y(.58),-.188),(-.030,pony_y(.30),-.219),'pony.01'),
                  ('pony.03',(-.030,pony_y(.30),-.219),(-.046,pony_y(-.05),-.232),'pony.02'),
                  ('pony.04',(-.046,pony_y(-.05),-.232),(-.055,pony_y(-.45),-.225),'pony.03')])
    for s,side in ((-1,'L'),(1,'R')):
        for label,dx,length in [('index',-.017,.043),('middle',-.006,.049),('ring',.006,.046),('little',.017,.037)]:
            joints=[scaled((s*(.385+dx),-.094-length*t,-.019+.008*t*t),s) for t in (0,.38,.72,1)]
            for j in range(3):
                name=label+'.'+str(j+1).zfill(2)+'.'+side
                parent='hand.'+side if j==0 else label+'.'+str(j).zfill(2)+'.'+side
                specs.append((name,joints[j],joints[j+1],parent))
        joints=[scaled(j,s) for j in ((s*.362,-.058,-.002),(s*.351,-.074,.007),(s*.344,-.091,.016))]
        for j in range(2):
            specs.append(('thumb.'+str(j+1).zfill(2)+'.'+side,joints[j],joints[j+1],
                          'hand.'+side if j==0 else 'thumb.01.'+side))
    for name,a,b,parent in specs:
        bone=data.edit_bones.new(name);bone.head=point(a);bone.tail=point(b)
        if parent:bone.parent=data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    for obj in list(bpy.context.scene.objects):
        if obj.type!='MESH':continue
        bind(obj,rig)
    rig['instructions']='Select Stand_Confident or Drive_Seated in the Action editor, frame 1. Named mesh parts remain editable.'
    rig['runtime']='Drive_Seated is baked by anime_polish; rig is authoring-only.'
    return rig

def bind(obj,rig):
    from mika_weights import weights as skin_weights
    known={b.name for b in rig.data.bones}
    for v in obj.data.vertices:
        p=game(v.co)
        if obj.get('finger_chain'):
            from mika_hands import joint_weights
            w=joint_weights(obj,p)
        else:w=skin_weights(obj,p,known)
        for bone,weight in w.items():
            if weight>0:
                group=obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone);group.add([v.index],weight,'REPLACE')
    modifier=obj.modifiers.new('Mika deformation','ARMATURE');modifier.object=rig

def orient(rig,name,a,b):
    pb=rig.pose.bones[name];rest=pb.bone.matrix_local.copy()
    q=(pb.bone.tail_local-pb.bone.head_local).rotation_difference(point(b)-point(a))
    basis=rest.to_3x3().to_4x4();pb.matrix=Matrix.Translation(point(a))@q.to_matrix().to_4x4()@basis
    bpy.context.view_layer.update()

# (slope below horizontal in degrees, lateral drift): flat enough to stay above the Pulsefire rear wing
# (top y 1.12, endplates 1.22 in kart space) over its first 0.9 m, then drooping once behind the kart.
PONY_SEATED=[(12,-.04),(14,-.06),(20,-.10),(55,-.14)]


def seated_pony(rig,slopes=None):
    a=Vector((0,pony_y(.818),-.13))
    for i,(slope,drift) in enumerate(slopes or PONY_SEATED):
        name='pony.0'+str(i+1);r=math.radians(slope)
        direction=Vector((drift,-math.sin(r),-math.cos(r))).normalized()
        b=a+direction*rig.data.bones[name].length;orient(rig,name,a,b);a=b


def save_pose(rig,name):
    rig.animation_data_create();rig.animation_data.action=None
    action=bpy.data.actions.new(name);action.use_fake_user=True;rig.animation_data.action=action
    for pb in rig.pose.bones:
        rotation=pb.matrix_basis.to_quaternion()
        pb.rotation_mode='QUATERNION'
        pb.rotation_quaternion=rotation
        for path in ('location','rotation_quaternion','scale'):pb.keyframe_insert(data_path=path,frame=1,group=pb.name)
    return action

def poses(rig):
    # Standing presentation: one hand at the hip, the other beside the temple.
    for s,side in ((-1,'L'),(1,'R')):
        shoulder=Vector((s*.175,.423,-.023))
        wrist=Vector((s*.166,.071,.065) if s<0 else (s*.163,.682-HEAD_DROP,.02))
        end=Vector((s*.135,.056,.08) if s<0 else (s*.143,.712-HEAD_DROP,.033))
        elbow=chain_joint(shoulder,wrist,rig.data.bones['upper_arm.'+side].length,
                          rig.data.bones['forearm.'+side].length,(s,0,-.1))
        orient(rig,'upper_arm.'+side,shoulder,elbow);orient(rig,'forearm.'+side,elbow,wrist)
        orient(rig,'hand.'+side,wrist,wrist+(end-wrist).normalized()*rig.data.bones['hand.'+side].length)
    save_pose(rig,'Stand_Confident')
    rig.animation_data.action=None
    for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    for s,side in ((-1,'L'),(1,'R')):
        shoulder=Vector((s*.175,.423,-.023));wrist=Vector((s*.177,.271,.407));hand=(s*.168,.272,.455)
        upper=rig.data.bones['upper_arm.'+side].length;lower=rig.data.bones['forearm.'+side].length
        elbow=chain_joint(shoulder,wrist,upper,lower,(s,0,-.4))
        orient(rig,'upper_arm.'+side,shoulder,elbow);orient(rig,'forearm.'+side,elbow,wrist)
        # Hand bone needs the same length as its source, while the mesh centre meets the grip.
        hand_dir=(Vector(hand)-wrist).normalized()*rig.data.bones['hand.'+side].length
        orient(rig,'hand.'+side,wrist,wrist+hand_dir)
        for label in ('index','middle','ring','little'):
            for joint in (1,2,3):
                pb=rig.pose.bones[label+'.'+str(joint).zfill(2)+'.'+side]
                pb.rotation_mode='XYZ';pb.rotation_euler.x=.38 if joint==1 else .55
        hip=Vector((s*.079,-.017,-.02));ankle=Vector((s*.115,-.285,.36))
        knee=chain_joint(hip,ankle,rig.data.bones['thigh.'+side].length,rig.data.bones['shin.'+side].length,(0,1,1))
        orient(rig,'thigh.'+side,hip,knee);orient(rig,'shin.'+side,knee,ankle)
        foot_dir=Vector((0,-.035,.12)).normalized()*rig.data.bones['foot.'+side].length
        orient(rig,'foot.'+side,ankle,ankle+foot_dir)
    seated_pony(rig)
    save_pose(rig,'Drive_Seated')
    bpy.context.scene['export_action']='Drive_Seated';bpy.context.scene['export_frame']=1
