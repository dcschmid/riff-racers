"""Chunky lace-up arcade boots for Mika Blaze.

The earlier boot was an egg-shaped dome with a purple blob; this one is a stacked-footprint sole and an upper
that ramps from the toe box to an ankle shaft, with painted toe cap, heel counter, lace panel and padded collar,
wrapping instep/ankle straps with buckles and a toe bumper. The footprint matches the previous boot (about
12 cm wide, 21 cm long) so the seat/footwell clearance and the foot bones are unchanged.
"""
import math
from anime_forms import loft, paint, build
from hero_forms import profile_at, tube, box
from metal_kit_geometry import point
from mika_style import *

BOOT_X=.094
SOLE_Z=(-.062,.150)
SOLE_HALF_WIDTH=.0605
SOLE_LEVELS=[(-.871,.925),(-.8665,.985),(-.858,1.0),(-.846,1.018),(-.8385,.985)]
# (y, front z, back z, half width) of the upper: toe-box ramp rising to the ankle shaft.
UPPER_KEYS=[(-.8385,.144,-.058,.0555),(-.830,.138,-.057,.0545),(-.815,.118,-.056,.0525),
            (-.795,.082,-.054,.0495),(-.775,.056,-.052,.0470),(-.755,.046,-.050,.0455),
            (-.735,.044,-.050,.0460),(-.715,.046,-.052,.0480)]
RING_POINTS=32
UPPER_RING_POINTS=38   # the boots sit in the footwell: fewer samples than the 52 x 32 of the earlier pass
UPPER_ROWS=22
STRAP_RING_POINTS=64
STRAP_SIDES=8
SUPER_EXPONENT=2.6
STRAP_LEVELS=(-.752,-.800)
PANEL=(.15,.13,.22)
SOLE_BLACK=(.075,.065,.095)


def footprint(front,back,half,count=RING_POINTS,taper=.13):
    zc=(front+back)/2;length=(front-back)/2;ring=[]
    for k in range(count):
        t=math.tau*k/count;c,s=math.cos(t),math.sin(t)
        z=zc+length*math.copysign(abs(c)**(2/SUPER_EXPONENT),c)
        x=half*math.copysign(abs(s)**(2/SUPER_EXPONENT),s)*(1-taper*smoothstep((z-zc)/length))
        ring.append((x,z))
    return ring


def upper_rows(count=UPPER_ROWS):
    return profile_at([(y,f,b,w) for y,f,b,w in UPPER_KEYS],
                      [UPPER_KEYS[0][0]+(UPPER_KEYS[-1][0]-UPPER_KEYS[0][0])*i/(count-1) for i in range(count)])


def build_sole(s,side):
    cx=s*BOOT_X;zc=(SOLE_Z[0]+SOLE_Z[1])/2;rings=[]
    for y,scale in SOLE_LEVELS:
        ring=footprint(SOLE_Z[1],SOLE_Z[0],SOLE_HALF_WIDTH)
        rings.append([(cx+x*scale,y,zc+(z-zc)*scale) for x,z in ring])
    obj=tagged(loft('boot-sole-'+side,rings,SOLE_BLACK,'matte'),'foot.'+side)
    def color(p,n):
        if -.8545<p.y<-.8435:return HEM,'satin'                                   # orange midsole stripe
        if p.y<-.8665:return mix((.02,.016,.03),SOLE_BLACK,smoothstep((p.y+.871)/.006)),'matte'
        return SOLE_BLACK,'matte'
    paint(obj,color,'matte',per_face=True)
    return obj


HEM=(1,.265,.025)


def build_upper(s,side):
    cx=s*BOOT_X;rings=[]
    for y,front,back,half in upper_rows():
        zc=(front+back)/2;length=(front-back)/2
        rings.append([(cx+x,y,z) for x,z in footprint(front,back,half,count=UPPER_RING_POINTS,taper=.10)])
    obj=tagged(loft('boot-upper-'+side,rings,BLACK,'matte'),'foot.'+side)
    def color(p,n):
        # Per-vertex colour with narrow blends: crisp enough to read as panels, no stair-stepped seams.
        dx=abs(p.x-cx)
        c=mix(BLACK,(.10,.08,.14),.5*smoothstep((p.y+.84)/.10))
        c=mix(c,PANEL,smoothstep((.010-dx)/.003)*smoothstep((p.z-.02)/.01)*smoothstep((p.y+.80)/.004))   # lace panel
        c=mix(c,PURPLE,smoothstep((p.z+.028)/-.005)*smoothstep((-.78-p.y)/.004))                            # heel counter
        c=mix(c,PURPLE,smoothstep((p.z-.074)/.006)*smoothstep((-.80-p.y)/.004))                             # toe cap
        c=mix(c,PURPLE,smoothstep((p.y+.744)/.003))                                                         # padded collar
        return mix(c,HEM,smoothstep((p.y+.722)/.002))                                                       # collar piping
    paint(obj,color,'matte')
    return obj


def strap(s,side,y):
    """Flat strap band wrapping the front of the shaft from the medial to the lateral side."""
    cx=s*BOOT_X;row=min(upper_rows(60),key=lambda r:abs(r[0]-y))
    _,front,back,half=row;zc=(front+back)/2
    ring=footprint(front,back,half,count=STRAP_RING_POINTS,taper=.10)
    points=[(x,z) for x,z in ring if z>zc-.012]
    points.sort(key=lambda q:-math.atan2(q[1]-zc,q[0]*s))
    pts=[(cx+x*1.045,z*1.0+(z-zc)*.045) for x,z in points]
    rings=[]
    for i,(x,z) in enumerate(pts):
        a=pts[max(0,i-1)];b=pts[min(len(pts)-1,i+1)]
        tx,tz=b[0]-a[0],b[1]-a[1];norm=math.hypot(tx,tz) or 1
        rx,rz=tz/norm,-tx/norm                      # outward normal in the xz plane
        if (x-cx)*rx*s+(z-zc)*rz<0:rx,rz=-rx,-rz
        ring_=[]
        for k in range(STRAP_SIDES):
            ang=math.tau*k/STRAP_SIDES;c,sn=math.cos(ang),math.sin(ang)
            hh=.0072*math.copysign(abs(sn)**.5,sn);ht=.0024*math.copysign(abs(c)**.5,c)
            ring_.append((x+rx*ht,y+hh,z+rz*ht))
        rings.append(ring_)
    tagged(loft('boot-strap-'+side,rings,PURPLE,'matte'),'foot.'+side)
    lateral=max(pts,key=lambda q:q[0]*s)
    tagged(box('boot-buckle-'+side,(lateral[0]+s*.004,y,lateral[1]-.003),(.010,.021,.016),STEEL,'metal',bevel=.003),'foot.'+side)


def build_bumper(s,side):
    tagged(tube('boot-bumper-'+side,[(s*.140,-.829,.098),(s*.126,-.829,.126),(s*.065,-.829,.126),(s*.047,-.829,.098)],
                [.0098]*4,HEM,'satin',steps=26,sides=12),'foot.'+side)


def build_cuff(s,side):
    """Elastic ankle cuff: a soft dark ring with an orange edge where the blouse gathers over the boot."""
    major,minor=36,12;R,r=.0405,.0072;verts=[];faces=[]
    for i in range(major):
        a=math.tau*i/major
        for k in range(minor):
            b=math.tau*k/minor;ring=R+r*math.cos(b)
            verts.append(point((s*BOOT_X+ring*math.cos(a),-.7465+r*.9*math.sin(b),-.02+ring*math.sin(a))))
    for i in range(major):
        for k in range(minor):
            a0=i*minor+k;a1=i*minor+(k+1)%minor;b0=((i+1)%major)*minor+k;b1=((i+1)%major)*minor+(k+1)%minor
            faces.append((a0,a1,b1,b0))
    cuff=build('trouser-cuff-'+side,verts,faces,BLACK,'matte')
    paint(cuff,lambda p,n:(HEM,'satin') if p.y<-.7465-.0045 else (mix(BLACK,PURPLE,.25),'matte'),'matte',per_face=True)
    return tagged(cuff,'leg.'+side)


def build_boots():
    for s,side in ((-1,'L'),(1,'R')):
        build_sole(s,side);build_upper(s,side);build_bumper(s,side)
        for y in STRAP_LEVELS:strap(s,side,y)
        build_cuff(s,side)
