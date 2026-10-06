"""Fingerless-glove hands that follow Mika's existing wrist, finger and thumb bones.

Rest pose: the hand hangs with the palm toward -Z (fingers curl that way in Drive_Seated), the back of the
hand and the thumb toward +Z. A lofted palm carries a painted back-of-hand panel (no floating disc);
each finger is one continuous loft with knuckle bulges, a glove hem and a nail; the thumb has a thenar base.
"""
import math
from anime_forms import loft, paint
from hero_forms import profile
from mika_style import BLACK, SKIN, PURPLE, ORANGE, mix, smoothstep, tagged

HAND_CENTER_X=.385
HAND_CENTER_Z=-.023
NAIL=(1,.84,.80)
FINGER_ROWS,FINGER_SIDES=22,12      # finger resolution: enough for knuckle bulges and a round tip
PALM_ROWS_RES,PALM_COLUMNS=18,24
FINGER_REACH=1.12   # mesh runs this much past the last bone tail so the fingertip has a real pad
# The Round 2 hands measured about 30 % short of a 1.66 m figure's (wrist to fingertip ~12 cm). One anisotropic scale about the
# wrist (lateral, along the hand, thickness) is applied to mesh, rig joints and weights alike, so they stay consistent.
HAND_PIVOT=(.375,-.035,-.023)
HAND_SCALE=(1.12,1.30,1.12)
FINGER_ROOT=HAND_PIVOT[1]+(-.094-HAND_PIVOT[1])*HAND_SCALE[1]      # y where the finger bones start, after scaling
THUMB_SPLIT=HAND_PIVOT[1]+(-.072-HAND_PIVOT[1])*HAND_SCALE[1]      # y where the thumb's two bones hand over, after scaling

PALM_ROWS=[(-.044,.0290,.0185),(-.058,.0335,.0200),(-.074,.0372,.0202),(-.090,.0384,.0176),
           (-.101,.0366,.0132),(-.108,.0300,.0092),(-.1115,.0185,.0058)]
FINGERS=[('index',-.017,.043,.0066),('middle',-.006,.049,.0070),('ring',.006,.046,.0066),('little',.017,.037,.0058)]


def superellipse(cx,cz,w,d,exponent=2.5,count=PALM_COLUMNS):
    ring=[]
    for k in range(count):
        a=math.tau*k/count;c,s=math.cos(a),math.sin(a)
        ring.append((cx+w*math.copysign(abs(c)**(2/exponent),c),cz+d*math.copysign(abs(s)**(2/exponent),s)))
    return ring


def build_palm(s,side):
    cx=s*HAND_CENTER_X
    rings=[[(x,y,z) for x,z in superellipse(cx,HAND_CENTER_Z,w,d)] for y,w,d in profile(PALM_ROWS,PALM_ROWS_RES)]
    obj=tagged(loft('glove-'+side,rings,BLACK,'matte'),'hand.'+side)
    def glove(p,n):
        lateral=(p.x-cx)*s;back=p.z-HAND_CENTER_Z
        inside=abs(p.x-cx)<.0235 and -.097<p.y<-.056 and back>.0072 and n.z>.25
        border=inside and (abs(p.x-cx)>.0200 or p.y>-.060 or p.y<-.093)
        if border:return ORANGE
        if inside:return PURPLE
        return mix(BLACK,(.17,.14,.22),.5*smoothstep((-p.y-.085)/.02))     # knuckle hem lightens slightly
    paint(obj,glove,'matte',per_face=True)
    return obj


def build_fingers(s,side):
    for label,dx,length,r in FINGERS:
        reach=length*FINGER_REACH
        rows=profile([(0,1.0),(.14,.96),(.30,1.0),(.38,1.07),(.46,.93),(.62,.92),(.72,1.0),(.80,.90),
                      (.93,.80),(.975,.63),(.995,.32),(1,.03)],FINGER_ROWS)
        rings=[]
        for t,w in rows:
            tt=t*FINGER_REACH
            x=s*(HAND_CENTER_X+dx+.001*math.sin(math.pi*t));y=-.094-length*tt;z=-.019+.008*tt*tt
            rings.append([(x+r*w*math.cos(a),y,z+r*w*.9*math.sin(a)) for a in [math.tau*k/FINGER_SIDES for k in range(FINGER_SIDES)]])
        obj=tagged(loft('finger-'+label+'-'+side,rings,SKIN,'skin'),label+'.01.'+side)
        def color(p,n,length=length):
            t=(-p.y-.094)/length
            if t<.285:return BLACK,'matte'
            if t<.315:return (.17,.14,.22),'matte'                                   # glove hem
            if .80<t<1.07 and n.z>.30:return mix(SKIN,NAIL,.85),'skin'               # nail
            return mix(SKIN,(1,.72,.68),.25*smoothstep((t-.9)/.2)),'skin'             # warm pad
        paint(obj,color)
        obj['finger_chain']=label;obj['finger_length']=length;obj['finger_side']=side
    # Thumb: thenar base blending into the palm, joint bulge at the bone junction, extended pad.
    joints=[(s*.362,-.058,-.002),(s*.351,-.074,.007),(s*.344,-.091,.016),(s*.3395,-.1015,.0215)]
    rows=profile([(0,.0128),(.14,.0120),(.33,.0098),(.40,.0106),(.50,.0090),(.70,.0086),(.88,.0079),
                  (.965,.0056),(.995,.0026),(1,.0006)],FINGER_ROWS)
    rings=[]
    for u,r in rows:
        f=u*(len(joints)-1);i=min(len(joints)-2,int(f));q=f-i
        x,y,z=[a+(b-a)*q for a,b in zip(joints[i],joints[i+1])]
        rings.append([(x+r*math.cos(a),y+r*.46*math.sin(a),z+r*.80*math.sin(a)) for a in [math.tau*k/FINGER_SIDES for k in range(FINGER_SIDES)]])
    obj=tagged(loft('thumb-'+side,rings,SKIN,'skin'),'thumb.01.'+side)
    obj['finger_chain']='thumb';obj['finger_side']=side
    def thumb_color(p,n):
        if p.y>-.074:return BLACK,'matte'
        if p.y<-.0895 and n.z>.25:return mix(SKIN,NAIL,.85),'skin'
        return SKIN,'skin'
    paint(obj,thumb_color)


def build_hand(s,side):
    build_palm(s,side);build_fingers(s,side)


def scaled(p,s):
    """A point of the authored hand (game metres, side sign s) moved by HAND_SCALE about that side's wrist."""
    px=HAND_PIVOT[0]*s
    return (px+(p[0]-px)*HAND_SCALE[0],HAND_PIVOT[1]+(p[1]-HAND_PIVOT[1])*HAND_SCALE[1],HAND_PIVOT[2]+(p[2]-HAND_PIVOT[2])*HAND_SCALE[2])


def scale_hands(scene):
    """Scale every hand mesh (palm, glove, wrist band, fingers, thumb) before the rig is bound."""
    from mika_style import game
    from metal_kit_geometry import point
    for obj in scene.objects:
        if obj.type!='MESH':continue
        bone=obj.get('deform_bone','')
        if not (bone.startswith('hand.') or obj.get('finger_chain')):continue
        s=-1 if obj.name.rstrip('0123456789.').endswith('L') else 1
        for v in obj.data.vertices:v.co=point(scaled(tuple(game(v.co)),s))
        obj.data.update()
        if 'finger_length' in obj:obj['finger_length']=obj['finger_length']*HAND_SCALE[1]


def joint_weights(obj,p):
    label=obj['finger_chain'];side=obj['finger_side']
    if label=='thumb':
        t=max(0,min(1,(THUMB_SPLIT-p.y)/(.007*HAND_SCALE[1])));t=t*t*(3-2*t)
        return {'thumb.01.'+side:1-t,'thumb.02.'+side:t}
    t=(FINGER_ROOT-p.y)/obj['finger_length']
    if t<.55:a,b,u=1,2,max(0,min(1,(t-.30)/.16))
    else:a,b,u=2,3,max(0,min(1,(t-.65)/.14))
    u=u*u*(3-2*u)
    return {label+'.'+str(a).zfill(2)+'.'+side:1-u,label+'.'+str(b).zfill(2)+'.'+side:u}
