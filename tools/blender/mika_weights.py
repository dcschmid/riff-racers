"""Position-based skin weights for Mika Blaze.

Every joint that the driving, Garage and result clips articulate gets a smooth gradient instead of a rigid
single-bone binding: waist (pelvis/spine/chest), shoulder cap (chest/clavicle/upper arm), elbow, wrist, neck,
hip, knee, ankle and the four-stage ponytail. Weights come from rest-pose game metres (x right, y up,
z forward), so they follow any later change of a part's shape. At most four influences per vertex, the
limit of Defold's GPU skinning (`bone_weights`/`bone_indices` are vec4).
"""
from mathutils import Vector
from mika_style import PONY_SCALE

MAX_INFLUENCES=4
SHOULDER=(.175,.423,-.023);ELBOW=(.303,.175,-.023);WRIST=(.375,-.035,-.023);HAND=(.385,-.066,-.023)
PONY_NODES=[(.80,'head'),(.70,'pony.01'),(.44,'pony.02'),(.125,'pony.03'),(-.25,'pony.04')]   # (rest y, bone): gradient control points


def sm(t):
    t=max(0.0,min(1.0,t));return t*t*(3-2*t)


def ramp(v,v0,v1):
    """0 at v0 rising smoothly to 1 at v1 (v1 < v0 gives a falling ramp)."""
    return sm((v-v0)/(v1-v0))


def side_of(x):
    return 'L' if x<0 else 'R'


def arm_joints(side):
    s=-1 if side=='L' else 1
    return [Vector((s*SHOULDER[0],)+SHOULDER[1:]),Vector((s*ELBOW[0],)+ELBOW[1:]),
            Vector((s*WRIST[0],)+WRIST[1:]),Vector((s*HAND[0],)+HAND[1:])]


def along(p,joints):
    """Distance along the joint polyline of the point nearest to p."""
    best=None;acc=0.0
    for a,b in zip(joints,joints[1:]):
        ab=b-a;length=ab.length;t=max(0.0,min(1.0,(p-a).dot(ab)/(length*length)));d=(p-(a+ab*t)).length
        if best is None or d<best[1]:best=(acc+t*length,d)
        acc+=length
    return best[0]


def normalise(weights,known):
    """Drop negligible influences, keep the strongest four, scale to a sum of one."""
    items=sorted(((b,w) for b,w in weights.items() if w>.01 and b in known),key=lambda kv:-kv[1])[:MAX_INFLUENCES]
    total=sum(w for _,w in items) or 1.0
    return {b:w/total for b,w in items}


def arm_weights(p,side,part):
    """Sleeve, cuff, forearm skin, glove and wrist band: shoulder cap, elbow and wrist blends along the arm."""
    joints=arm_joints(side);s=along(p,joints)
    l1=(joints[1]-joints[0]).length;l2=(joints[2]-joints[1]).length
    w={}
    if part=='sleeve':
        fore=ramp(s,l1-.06,l1+.06);cap=1-ramp(s,.02,.12)
        w={'upper_arm.'+side:(1-fore)*(1-.58*cap),'forearm.'+side:fore*(1-.58*cap),
           'clavicle.'+side:.30*cap,'chest':.28*cap}
    elif part=='forearm':
        top=1-ramp(s,l1-.04,l1+.05);wrist=ramp(s,l1+l2-.08,l1+l2+.005)
        w={'upper_arm.'+side:.5*top,'hand.'+side:.7*wrist,'forearm.'+side:max(0,1-.5*top-.7*wrist)}
    else:   # glove palm and wrist band: the wrist end follows the forearm
        k=1-ramp(s,l1+l2-.02,l1+l2+.04)
        w={'forearm.'+side:.55*k,'hand.'+side:1-.55*k}
    return w


def torso_weights(name,bone,p):
    y=p.y;ax=abs(p.x);side=side_of(p.x)
    if bone=='spine':
        pelvis=1-ramp(y,.02,.13);chest=ramp(y,.20,.33)
        return {'pelvis':pelvis,'chest':chest,'spine':max(0,1-pelvis-chest)}
    if bone=='neck':
        chest=1-ramp(y,.465,.505);head=ramp(y,.525,.56)
        return {'chest':chest,'head':head,'neck':max(0,1-chest-head)}
    if bone=='pelvis':
        left=ramp(p.x,.03,-.03);up_=ramp(y,.035,.075)*(.55 if 'trouser' not in name else .45)
        if 'trouser-seat' in name:
            thigh=1-ramp(y,-.065,-.005)
            return {'thigh.L':thigh*left*.9,'thigh.R':thigh*(1-left)*.9,'spine':up_,'pelvis':max(0,1-thigh*.9-up_)}
        return {'spine':up_,'pelvis':1-up_}
    # chest: crop top, jacket shell, lapels, zips, collar tech, headset
    hem=1-ramp(y,.17,.30);shoulder=ramp(ax,.10,.18)*ramp(y,.30,.38)
    collar=ramp(y,.47,.52)*(.40 if 'collar' in name else 0.0)
    w={'spine':hem*.8,'clavicle.'+side:.45*shoulder,'upper_arm.'+side:.30*shoulder,'neck':collar}
    w['chest']=max(0,1-sum(w.values()))
    return w


def leg_weights(p,side,part):
    y=p.y
    if part=='trouser':
        hip=1-ramp(y,-.02,-.16);knee=ramp(y,-.352,-.472);ankle=ramp(y,-.70,-.76)
        shin=knee*(1-ankle)
        return {'pelvis':.55*hip,'thigh.'+side:max(0,(1-.55*hip)*(1-knee)),'shin.'+side:(1-.55*hip)*shin,
                'foot.'+side:(1-.55*hip)*ankle*knee}
    if part=='thigh':
        hip=1-ramp(y,-.02,-.15)
        return {'pelvis':.5*hip,'thigh.'+side:1-.5*hip}
    shin=.7*(1-ramp(y,-.745,-.64))   # boot shaft follows the shin so the ankle can flex
    return {'shin.'+side:shin,'foot.'+side:1-shin}


def pony_weights(p):
    y=.075+(p.y-.075)/PONY_SCALE      # back to the pre-drop authoring height used by PONY_NODES
    if y>=PONY_NODES[0][0]:return {'head':1.0}
    if y<=PONY_NODES[-1][0]:return {PONY_NODES[-1][1]:1.0}
    for (y0,b0),(y1,b1) in zip(PONY_NODES,PONY_NODES[1:]):
        if y1<=y<=y0:
            t=sm((y0-y)/(y0-y1));return {b0:1-t,b1:t}
    return {'head':1.0}


def weights(obj,p,known):
    """Weights for a vertex at rest position p (game metres) of a non-finger part."""
    bone=obj['deform_bone'];name=obj.name
    if bone.startswith('arm.'):w=arm_weights(p,bone[-1],'sleeve')
    elif bone.startswith('forearm.'):w=arm_weights(p,bone[-1],'forearm')
    elif bone.startswith('hand.'):w=arm_weights(p,bone[-1],'hand')
    elif bone.startswith('leg.'):w=leg_weights(p,bone[-1],'trouser')
    elif bone.startswith('thigh.'):w=leg_weights(p,bone[-1],'thigh')
    elif bone.startswith('foot.'):w=leg_weights(p,bone[-1],'boot')
    elif bone in ('spine','neck','pelvis','chest'):w=torso_weights(name,bone,p)
    elif bone=='pony':w=pony_weights(p)
    else:w={bone:1.0}
    return normalise(w,known)
