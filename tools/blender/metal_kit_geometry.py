"""Closed, palette-colored low-poly primitives for original Iron Chorus modules.

Inputs use game metres, Y-up / +Z-front. Mesh coordinates are Blender Z-up.
"""
import bpy, bmesh, math
from mathutils import Vector

DARK=(.08,.09,.13)
FACE=(.155,.18,.215)
STEEL=(.33,.38,.45)
LIGHT=(.54,.59,.66)
ORANGE=(1,.22,.035)
AMBER=(1,.38,.055)
WHITE=(.8,.83,.88)
MAGENTA=(1,.12,.65)
CONE=(.025,.03,.045)

def point(v): return Vector((v[0],-v[2],v[1]))

def mesh(name,verts,faces,color,bevel=0):
    data=bpy.data.meshes.new(name); data.from_pydata(verts,[],faces)
    bm=bmesh.new(); bm.from_mesh(data)
    if bevel: bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=1,affect='EDGES')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(data); bm.free()
    obj=bpy.data.objects.new('VIS_'+name,data); bpy.context.scene.collection.children[0].objects.link(obj)
    attr=data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
    for value in attr.data: value.color=(*color,1)
    data.materials.append(bpy.data.materials['Surface'])
    return obj

def box(name,center,size,color=STEEL,bevel=0):
    x,y,z=center; w,h,d=[a/2 for a in size]
    coords=[point((x+a*w,y+b*h,z+c*d)) for a,b,c in
            [(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1),(-1,1,-1),(1,1,-1),(1,1,1),(-1,1,1)]]
    return mesh(name,coords,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],color,bevel)

def beam(name,a,b,radius=.1,color=STEEL,sides=6):
    a,b=point(a),point(b); q=(b-a).to_track_quat('Z','Y')
    verts=[p+q@Vector((radius*math.cos(i*math.tau/sides),radius*math.sin(i*math.tau/sides),0))
           for p in (a,b) for i in range(sides)]
    faces=[tuple(reversed(range(sides))),tuple(range(sides,2*sides))]
    faces += [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
    return mesh(name,verts,faces,color)

def disk(name,x,y,z,radius,depth,color=STEEL):
    return beam(name,(x,y,z-depth/2),(x,y,z+depth/2),radius,color,12)

def ring(name,x,y,z,radius,inner,depth,color=LIGHT):
    verts=[point((x+r*math.cos(i*math.tau/12),y+r*math.sin(i*math.tau/12),z+d))
           for r,d in [(radius,-depth/2),(radius,depth/2),(inner,depth/2),(inner,-depth/2)] for i in range(12)]
    faces=[(j*12+i,j*12+(i+1)%12,((j+1)%4)*12+(i+1)%12,((j+1)%4)*12+i)
           for j in range(4) for i in range(12)]
    return mesh(name,verts,faces,color)

def cabinet(x,y,z,w=2.3,h=1.7):
    box('cabinet',(x,y,z),(w,h,1.2),DARK,.07)
    box('baffle',(x,y,z+.63),(w-.16,h-.16,.08),FACE)
    for sign in [-1,1]:
        box('cabinet-edge',(x+sign*(w/2-.08),y,z+.7),(.12,h-.13,.10),STEEL)
    for height in [-h/2+.08,h/2-.08]: box('cabinet-rail',(x,y+height,z+.7),(w-.08,.11,.10),STEEL)
    r=min(w*.35,h*.37)
    disk('speaker-cone',x,y,z+.72,r,.08,CONE)
    ring('speaker-surround',x,y,z+.77,r,r*.86,.12,STEEL)
    disk('speaker-cap',x,y,z+.80,r*.28,.16,LIGHT)

def girder(width=6,y=0,depth=.7,height=.8):
    for sign in [-1,1]:
        for h in [y+.1,y+height-.1]: beam('truss-chord',(-width/2,h,sign*depth/2),(width/2,h,sign*depth/2),.10,LIGHT)
        for i in range(round(width)):
            x=-width/2+i*width/round(width)
            beam('truss-diagonal',(x,y+.1,sign*depth/2),(x+width/round(width),y+height-.1,sign*depth/2),.065,STEEL)

def upright(x,height,depth=.7):
    box('truss-foot',(x,.16,0),(1.2,.32,1.6),STEEL,.06)
    for dx in [-.24,.24]:
        for z in [-depth/2,depth/2]: beam('truss-post',(x+dx,.32,z),(x+dx,height,z),.105,STEEL)
    for i in range(int(height)):
        beam('truss-brace',(x-.24,.4+i,depth/2),(x+.24,min(height,1.4+i),depth/2),.065,LIGHT)
    for sign in [-1,1]: beam('truss-knee',(x,1.4,0),(x,.25,sign*.65),.13,STEEL)
