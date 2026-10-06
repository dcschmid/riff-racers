"""Low-cost standing figures using the same tapered clothing and sculpted heads."""
import math
from anime_forms import loft, sweep, ellipsoid, paint
from benchmark_kart import ring
from racer_style import DRIVERS


def person(x=0,z=0,pose=0,index=0,worker=False):
    style=DRIVERS[index%5]; coat=style['coat']; accent=style['accent']
    dark=(.065,.075,.105); skin=style['skin']
    for s in (-1,1):
        loft('crew-boot',[ring(z+.14,.105,.095,.035,.20,x+s*.14,1),
                          ring(z-.12,.105,.080,.035,.21,x+s*.14,1)],dark,'matte')
        sweep('crew-trousers',[(x+s*.14,.18,z),(x+s*.14,.45,z),(x+s*.11,.76,z)],
              [.085,.090,.102],dark,'matte',sides=6)
    # Eight-sided tailored jacket: waist, chest, sloping shoulder/neck line.
    sections=[]
    for y,w,d in ((.70,.23,.145),(1.15,.275,.155),(1.30,.16,.105)):
        sections.append([(x+w*math.cos(i*math.tau/8),y,z+d*math.sin(i*math.tau/8)) for i in range(8)])
    loft('crew-jacket',sections,coat,'matte',prepaint=lambda p,n:accent if p.y>1.10 and p.x>x else coat)
    sweep('crew-neck',[(x,1.26,z),(x,1.43,z)],[.074,.070],skin,'skin',sides=6)
    def jaw(v):
        if v.y<0: v.x*=1+.3*v.y
        if v.z>.2: v.z=.2+(v.z-.2)*.88
        return v
    ellipsoid('crew-head',(x,1.57,z),(.175,.215,.155),skin,'skin',segments=8,rings=6,deform=jaw)
    if worker:
        ellipsoid('crew-helmet',(x,1.69,z-.015),(.225,.125,.19),accent,'matte',segments=10,rings=5)
        loft('helmet-brim',[ring(z+.21,.24,.24,1.655,1.68,x,1),ring(z-.20,.24,.24,1.655,1.68,x,1)],(.88,.86,.79),'matte')
    else:
        ellipsoid('crowd-hair',(x,1.66,z-.035),(.185,.15,.165),style['hair'],'hair',segments=8,rings=5,
                  deform=lambda v:v*.75 if v.z>.4 and v.y<0 else v)
        if index%3==0:
            sweep('crowd-quiff',[(x-.08,1.73,z+.06),(x+.02,1.84,z-.01),(x+.10,1.76,z-.11)],
                  [.065,.075,.008],style['highlight'],'hair',sides=5)
        elif index%3==1:
            ellipsoid('crowd-bob',(x,1.53,z-.12),(.20,.20,.065),style['hair'],'hair',segments=8,rings=4)
    for s in (-1,1):
        raised=pose and (pose==1 or s==1)
        hand=(x+s*(.43 if not raised else .38),1.70 if raised else .86,z+.16)
        elbow=(x+s*.39,1.32 if raised else 1.03,z+.035)
        sweep('crew-sleeve',[(x+s*.22,1.20,z),elbow,hand],[.092,.082,.063],coat,'matte',sides=6)
        ellipsoid('crew-mitten',hand,(.080,.095,.075),skin if not worker else dark,
                  'skin' if not worker else 'matte',segments=6,rings=4)


def worker():
    person(worker=True)
    sweep('service-tool',[(-.43,.86,.24),(.43,.86,.24)],[.028,.028],(.72,.77,.83),'metal',sides=6)


def crowd(pose):
    for i in range(5): person((i-2)*.85,(i%2)*.20,(i+pose)%3,i)


def crowd_head(name,x,z,bottom,top,color,hair=False):
    # Six broad facets avoid box heads on the heavily instanced static grandstand.
    sections=[]
    for y,w,d in ((bottom,.10 if not hair else .15,.105 if not hair else .15),
                  (top,.14 if not hair else .14,.135 if not hair else .14)):
        sections.append([(x+w*math.cos(i*math.tau/6),y,z+d*math.sin(i*math.tau/6)) for i in range(6)])
    return loft(name,sections,color,'hair' if hair else 'skin',smooth=True)
