"""Closed sculpted forms for the original anime roster; Y-up metre inputs."""
import bpy, math
from metal_kit_geometry import mesh, point, beam
from anime_style import smooth, ellipsoid

def loft(name, sections, color, sides=12, axis='y'):
    """Sections are (centre XYZ, radius A, radius B); no open tips or doubled faces."""
    verts=[]
    for center,a,b in sections:
        for i in range(sides):
            t=math.tau*i/sides
            delta=(a*math.cos(t),0,b*math.sin(t)) if axis=='y' else (a*math.cos(t),b*math.sin(t),0)
            verts.append(point(tuple(center[j]+delta[j] for j in range(3))))
    faces=[tuple(reversed(range(sides))),tuple(range((len(sections)-1)*sides,len(sections)*sides))]
    faces.extend((j*sides+i,j*sides+(i+1)%sides,(j+1)*sides+(i+1)%sides,(j+1)*sides+i)
                 for j in range(len(sections)-1) for i in range(sides))
    obj=mesh(name,verts,faces,color);smooth(obj,angle=math.pi)
    obj['surface_response']=.75;obj['smooth_volume']=True
    return obj

def face(skin,accent,index):
    # Defined jaw/cheek/forehead rather than a sphere; enlarged anime eye region.
    loft('skin-head',[((0,y,.025),w,d) for y,w,d in
        [(.62,.07,.07),(.68,.12,.13),(.755,.195,.171),(.855,.216,.184),
         (.95,.205,.172),(1.015,.12,.108),(1.035,.035,.033)]],skin,sides=20)
    for side in [-1,1]:
        ellipsoid('ear',(side*.205,.813,.014),.045,skin,(.45,1,.7),segments=12,rings=6)
        profile=[(.034,-.012),(.041,.012),(.065,.029),(.101,.030),
                 (.126,.011),(.121,-.011),(.092,-.026),(.057,-.025)]
        verts=[]
        for depth in [-.002,.004]:
            verts.extend(point((side*x,.857+y,.025+.184*math.sqrt(1-(x/.216)**2)+depth)) for x,y in profile)
        faces=[tuple(reversed(range(8))),tuple(range(8,16))]
        faces.extend((i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8))
        mesh('eye-white',verts,faces,(.91,.92,.92))
        iris=[(.21,.30,.42),(.43,.20,.15),(.14,.36,.48),(.27,.32,.17),(.34,.26,.12)][index]
        ellipsoid('eye-iris',(side*.079,.856,.203),.027,iris,(.7,1,.04),segments=12,rings=5)
        ellipsoid('eye-pupil',(side*.079,.857,.205),.019,(.018,.024,.042),(.6,1,.04),segments=8,rings=4)
        ellipsoid('eye-catchlight',(side*.079-.006,.866,.206),.006,(.97,.98,1),(1,1,.06),segments=8,rings=4)
        beam('eyebrow',(side*.042,.903,.195),(side*.115,.91,.176),.011,(.055,.045,.075),6)
    ellipsoid('skin-nose',(0,.799,.205),.029,skin,(.65,1,1),segments=8,rings=4)
    beam('expression-mouth',(-.027,.737,.182),(.027,.74,.182),.007,(.32,.16,.14),6)

def lock(name,root,tip,width,color):
    sections=[]
    for t,factor in [(0,.48),(.25,1),(.62,.82),(.9,.35),(1,.045)]:
        center=tuple(a+(b-a)*t for a,b in zip(root,tip))
        sections.append((center,width*factor,width*.55*factor))
    return loft(name,sections,color,sides=8)

def hair(index,color,accent):
    ellipsoid('hair-crown',(0,.972,-.022),.248,color,(1,.50,.93),segments=20,rings=8)
    if index==0:
        for x in [-.145,-.05,.055,.15]:
            lock('swept-hair', (x*.6,1.054,.07),(x+.05,.898+abs(x)*.15,.198),.076,color)
        for s in [-1,1]:lock('side-hair',(s*.18,1.01,-.045),(s*.204,.80,-.025),.083,color)
    elif index==1:
        for i in range(3):
            lock('riot-hair',((i-1)*.105,1.02,-.01),((i-1)*.18,1.185-abs(i-1)*.045,-.11),.105,color)
        lock('riot-fringe',(-.05,1.05,.13),(-.14,.895,.205),.092,color)
    elif index==2:
        for s in [-1,1]:
            lock('bob-side',(s*.18,1.025,-.06),(s*.20,.735,-.045),.132,color)
            ellipsoid('headset',(s*.222,.82,.04),.077,accent,(.45,1.15,1),segments=12,rings=6)
        for x in [-.12,0,.12]:lock('geometric-fringe',(x,1.042,.14),(x,.916,.208),.072,color)
    elif index==3:
        for x in [-.16,0,.16]:
            ellipsoid('rounded-hair-volume',(x*.75,1.01,.065),.14,color,(1,.8,.93),segments=16,rings=6)
        for s in [-1,1]:lock('temple-hair',(s*.18,1.025,0),(s*.20,.83,.10),.078,color)
    else:
        for s in [-1,1]:lock('tied-fringe',(s*.08,1.06,.12),(s*.19,.865,.16),.081,color)
        ellipsoid('hair-tie',(0,.98,-.24),.067,accent,segments=12,rings=6)
        loft('braid',[((.025*math.sin(i*2),.98-i*.083,-.25-i*.025),.072-i*.005,.063-i*.004)
                      for i in range(6)],color,sides=10)

def shell(obj):
    bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new('Sculpted body contours','SUBSURF');mod.levels=1
    bpy.ops.object.modifier_apply(modifier=mod.name)
    from anime_style import color_surface
    rgb=tuple(obj.data.color_attributes['Color'].data[0].color[:3])
    color_surface(obj,rgb,response=.75);smooth(obj,angle=math.pi);obj['smooth_volume']=True
    return obj

def fender(x,z,color):
    # Protective eyebrow follows the wheel's upper arc without enclosing it.
    sections=[]
    for t in [-1,-.6,0,.6,1]:
        sections.append(((x,.33+math.sqrt(.38**2-(t*.31)**2),z+t*.31),.12,.038))
    return loft('fender',sections,color,sides=8,axis='z')

def tyre(color):
    verts=[];sides=20
    for x,r in [(-.14,.286),(-.10,.33),(.10,.33),(.14,.286)]:
        verts.extend(point((x,r*math.cos(i*math.tau/sides),r*math.sin(i*math.tau/sides))) for i in range(sides))
    faces=[tuple(reversed(range(sides))),tuple(range(3*sides,4*sides))]
    faces.extend((j*sides+i,j*sides+(i+1)%sides,(j+1)*sides+(i+1)%sides,(j+1)*sides+i)
                 for j in range(3) for i in range(sides))
    obj=mesh('radiused-tyre',verts,faces,color);smooth(obj,angle=math.pi);obj['smooth_volume']=True
    return obj
