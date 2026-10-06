"""Mika Blaze's shared palette and authoring coordinate helpers; game metres, Y-up, +Z forward."""
import bpy
from mathutils import Vector
from anime_forms import sweep, ellipsoid, loft, paint

SKIN=(.98,.80,.73); SKIN_SHADE=(.84,.60,.55)
BLACK=(.055,.043,.075); PANTS=(.095,.073,.12)
PURPLE=(.38,.055,.78); ORANGE=(1,.265,.025)
PINK=(1,.58,.68); ROSE=(.56,.16,.29); PEARL=(1,.77,.84)
STEEL=(.36,.38,.45); WHITE=(1,.95,.91)
HEAD_DROP=.04
PONY_SCALE=1-HEAD_DROP/(.824-.075)

def pony_y(y):
    return .075+(y-.075)*PONY_SCALE

def tagged(obj,bone):
    obj['deform_bone']=bone
    return obj

def capsule(name,path,radii,color,surface,bone,**kw):
    return tagged(sweep(name,path,radii,color,surface,**kw),bone)

def orb(name,c,r,color,surface,bone,**kw):
    return tagged(ellipsoid(name,c,r,color,surface,**kw),bone)

def game(v):
    return Vector((v.x,v.z,-v.y))

def mix(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))

def asset_part(obj):
    """Stable reporting groups shared by the production refinement and authoring tools."""
    n=obj.name
    if 'hair-' in n or 'ponytail' in n:return 'hair'
    if any(x in n for x in ('eye-','eyelid','lash-','eyebrow')):return 'eyes'
    if obj.get('deform_bone')=='head':return 'head_face'
    if any(x in n for x in ('glove','finger-','thumb-','wrist-band')):return 'hands'
    if 'boot-' in n:return 'boots_accessories'
    if any(x in n for x in ('trouser-leg','trouser-cuff','skin-thigh','thigh-strap','cargo-','utility-strap','strap-buckle')):return 'legs'
    if any(x in n for x in ('sleeve','cuff','forearm')):return 'arms'
    return 'torso_outfit'


def smoothstep(t):
    t=max(0,min(1,t));return t*t*(3-2*t)

def paint_grid(obj,columns,fn,surface='matte'):
    """Colour a loft by its (row, column) vertex grid: fn(row, column) -> rgb.
    Vertices keep loft order, so gradients can follow a lock's length without sampling by position."""
    from anime_forms import SURFACE
    data=obj.data;attr=data.color_attributes.get('Color') or data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
    data.color_attributes.active_color=attr;code=SURFACE[surface]
    for poly in data.polygons:
        for li in poly.loop_indices:
            index=data.loops[li].vertex_index;rgb=fn(index//columns,index%columns)
            attr.data[li].color=(rgb[0],rgb[1],rgb[2],code)
    obj['surface_response']=code
    return obj
