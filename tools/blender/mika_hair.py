"""Layered anime hair for Mika Blaze.

Three levels, deliberately unequal: a shaped scalp cap and ponytail root swell (primary mass),
broad cupped locks for bangs, face framing and the ponytail body (secondary), and a few thin
accent locks (tertiary). Locks are flat cupped blades that lie on the skull or flow behind it;
a uniform bundle of tubes is exactly what this module exists to avoid.

Coordinates are pre-HEAD_DROP game metres (Y-up, +Z forward); callers apply the drop.
"""
import math
from bisect import bisect_right
from mathutils import Vector
from anime_forms import build
from hero_forms import profile_at
from metal_kit_geometry import point
from mika_head import HEAD_ROWS, HEAD_ROW_Y, face_depth, face_blend, FACE_POWER
from mika_style import *

HEAD_CENTER=Vector((0,.705,-.012))
HAIR_PINK=(1,.44,.63)   # slightly hotter than PINK: stays pink under the cool race key light instead of bleaching to lilac
# Resolution is spent where the camera sees it: the broad ponytail masses and face-framing locks get smooth
# cross-sections and long samples; thin accents get few. Names follow docs/3d-asset-standard.md section 16.
LOCK_SIDES=12            # default cross-section samples of a flat lock
BANG_SIDES,BANG_STEPS=10,30
FRAME_SIDES,FRAME_STEPS=10,34
BACK_SIDES,BACK_STEPS=10,28
PONY_PRIMARY_SIDES,PONY_PRIMARY_STEPS=12,44
PONY_SECONDARY_SIDES,PONY_SECONDARY_STEPS=10,36
PONY_ACCENT_SIDES,PONY_ACCENT_STEPS=8,32
CAP_COLUMNS=52   # scalp cap: smooth at crown and nape, but the inner shell is never seen
CAP_ROWS=20
TIE=(0,.824,-.124)

SHAPES={  # width multiplier along a lock, root -> tip
    'curtain':[(0,1.0),(.22,.98),(.50,.82),(.78,.48),(.93,.17),(1,.01)],   # bang / frame lock: wide root hidden in the cap
    'sweep':[(0,.80),(.20,.98),(.50,.90),(.78,.50),(.94,.18),(1,.01)],
    'mass':[(0,.72),(.12,.97),(.38,1),(.68,.80),(.88,.40),(1,.012)],
    'pony':[(0,.36),(.10,.62),(.28,1),(.50,.95),(.75,.68),(.92,.30),(1,.01)],  # gathered at the tie, blooming below
    'flow':[(0,.40),(.12,.78),(.30,1),(.55,.90),(.80,.50),(.94,.20),(1,.01)],
    'wisp':[(0,.90),(.30,1),(.70,.55),(1,.02)],
    'bang':[(0,.85),(.25,1.0),(.55,.93),(.80,.60),(.94,.28),(1,.08)],
    'frame':[(0,.55),(.12,.90),(.35,1),(.60,.88),(.82,.58),(.94,.28),(1,.07)],
    'clump':[(0,.30),(.10,.46),(.28,.80),(.46,1),(.66,.92),(.84,.60),(.95,.28),(1,.05)],  # big ponytail clump: gathered at the tie, full body, tapered tip
}


def head_point(theta,y,off=0.0):
    """Point on the head surface at azimuth theta (0 = straight ahead, + toward +x) and height y,
    pushed radially outward by off. Uses the same height field as the head mesh."""
    y=max(HEAD_ROW_Y[0],min(HEAD_ROW_Y[-1],y))
    j=min(len(HEAD_ROWS)-2,max(0,bisect_right(HEAD_ROW_Y,y)-1))
    a,b=HEAD_ROWS[j],HEAD_ROWS[j+1];t=(y-a[0])/(b[0]-a[0])
    w,d=[p+(q-p)*t for p,q in zip(a[1:],b[1:])]
    x=w*math.sin(theta);front=math.cos(theta)
    z=-.012+d*front
    if front>0:z+=(face_depth(x,y)-(-.012+d))*front**FACE_POWER*face_blend(y)
    p=Vector((x,y,z));n=(p-HEAD_CENTER).normalized()
    return p+n*off,n


def hair_color(t,v,tone):
    """Root shadow, a layer tone, faint pale tips and a soft crest highlight on the upper face.
    Kept saturated on purpose: under the cool race lighting a paler palette bleaches to lilac, and the pink
    ponytail is Mika's identity read at gameplay distance."""
    c=mix(ROSE,HAIR_PINK,.40+.38*tone)
    c=mix(mix(ROSE,HAIR_PINK,.16+.20*tone),c,smoothstep(t/.26))
    c=mix(c,PEARL,.14*smoothstep((t-.55)/.45))
    c=mix(c,PEARL,.08*max(0,v)*smoothstep(t/.3))
    return mix(c,ROSE,.22*max(0,-v))


def blade(name,path,normals,width,thick,shape,tone,bone,cup=.28,sides=LOCK_SIDES):
    """Flat cupped lock along path (list of Vectors) facing normals. Closed, manifold, tapering to a tip."""
    n=len(path);ts=[i/(n-1) for i in range(n)]
    ws=[width*r[1]+.00025 for r in profile_at(SHAPES[shape],ts)]
    rings=[]
    for i in range(n):
        tangent=(path[min(n-1,i+1)]-path[max(0,i-1)]).normalized()
        normal=normals[i]-tangent*normals[i].dot(tangent);normal.normalize()
        side=tangent.cross(normal).normalized()
        w=ws[i];h=thick*(ws[i]/width)**.7+.0002
        ring=[]
        for k in range(sides):
            a=math.tau*k/sides;u=math.cos(a);v=math.sin(a)
            q=path[i]+side*(w*u)+normal*(h*v-cup*w*u*u)
            ring.append((q.x,q.y,q.z))
        rings.append(ring)
    from anime_forms import loft
    obj=tagged(loft(name,rings,PINK,'hair'),bone)
    paint_grid(obj,sides,lambda j,k:hair_color(j/(n-1),math.sin(math.tau*k/sides),tone),'hair')
    return obj


def stroke(keys,steps):
    """Keys (theta, y, offset) -> samples lying on the head; returns points and outward normals."""
    ts=[i/(len(keys)-1) for i in range(len(keys))]
    rows=profile_at([(t,*k) for t,k in zip(ts,keys)],[i/(steps-1) for i in range(steps)])
    pts,nrm=[],[]
    for _,theta,y,off in rows:
        p,n=head_point(theta,y,off);pts.append(p);nrm.append(n)
    return pts,nrm


def head_lock(name,keys,width,thick,shape='bang',tone=.8,steps=40,cup=.30,bone='head',sides=LOCK_SIDES):
    pts,nrm=stroke(keys,steps)
    return blade(name,pts,nrm,width,thick,shape,tone,bone,cup,sides)


def hairline(abs_theta):
    # Dips over and behind the ear (the ear stays visible below it) instead of leaving a bare skin oval.
    return profile_at([(0,.766),(.30,.762),(.65,.752),(1.0,.724),(1.25,.708),(1.45,.700),(1.65,.699),
                       (1.85,.692),(2.15,.664),(2.65,.636),(math.pi,.616)],[abs_theta])[0][1]


def build_crown():
    """Scalp cap: closed shell with a designed hairline, volume at crown/back, and full nape coverage."""
    C,R=CAP_COLUMNS,CAP_ROWS;top=.834
    outer,inner=[],[]
    for j in range(R):
        v=j/(R-1)
        orow,irow=[],[]
        for k in range(C):
            theta=-math.pi+math.tau*k/C;at=abs(theta)
            y=top+(hairline(at)-top)*v**.92
            back=smoothstep((at-1.6)/1.2)
            t=.0066+.0105*(1-v)**.9+.0100*back*(1-v)**.55+.0030*smoothstep((at-.9)/.5)*smoothstep((1.9-at)/.5)*(1-v)
            # Shallow ridges radiating from the crown whorl: flow shading that matches the painted streaks.
            t+=.0021*max(0,math.sin(theta*9+2.1*math.sin(theta*2.3)))**2*smoothstep((1-v)/.35)*smoothstep(v/.12)
            orow.append(point(head_point(theta,y,t)[0]));irow.append(point(head_point(theta,y,.0016)[0]))
        outer.append(orow);inner.append(irow)
    verts=[p for row in outer for p in row]+[p for row in inner for p in row];N=C*R;faces=[]
    for j in range(R-1):
        for k in range(C):
            a=j*C+k;b=j*C+(k+1)%C
            faces.extend([(a,b,b+C,a+C),(N+b,N+a,N+a+C,N+b+C)])
    for j in (0,R-1):
        for k in range(C):
            a=j*C+k;b=j*C+(k+1)%C;faces.append((a,N+a,N+b,b))
    crown=tagged(build('hair-crown',verts,faces,PINK,'hair'),'head')
    def cap_color(p,n):
        # Flow streaks radiate from the crown: broad value changes, not strands, so the cap reads as hair.
        theta=math.atan2(p.x,p.z+.012)
        streak=max(0,math.sin(theta*9+2.1*math.sin(theta*2.3)))**2*smoothstep((.83-p.y)/.07)
        c=mix(ROSE,HAIR_PINK,.56+.32*max(0,n.y)+.10*max(0,n.z)-.10*smoothstep((.70-p.y)/.08))
        return mix(c,mix(ROSE,HAIR_PINK,.3),.34*streak)
    paint(crown,cap_color,'hair')
    return crown


def bang_keys(theta0,y0,theta1,y1,bend,layer):
    """One bang stroke: an S-curve from the crown whorl to a tip above the brow. The root is sunk
    into the cap so each lock emerges from the hair mass instead of sitting on it."""
    keys=[]
    for k,(u,off) in enumerate(((0,.0040),(.33,.0105),(.66,.0125),(1,.0105))):
        keys.append((theta0+(theta1-theta0)*u+bend*math.sin(math.pi*u),y0+(y1-y0)*u**1.12,off+.0022*(layer%4)))
    return keys


# (theta0, y0, theta1, y1, bend, half width, tone). Two big curtain locks, four medium locks and
# three thin accent strands, parted just left of centre.
BANGS=[(-.30,.832,-.92,.750,.08,.036,.92),(.30,.830,.86,.754,-.08,.038,.96),             # primary curtain sweeps
       (-.12,.834,-.52,.758,.06,.030,.80),(.14,.834,.48,.762,-.05,.030,.84),               # secondary
       (-.52,.822,-1.08,.750,.07,.026,.62),(.52,.822,1.08,.756,-.07,.026,.70),
       (.02,.836,-.14,.764,.03,.026,.88),
       (.10,.835,.15,.774,0,.0085,.70),(-.24,.836,-.29,.748,.02,.0075,.96)]


def build_front():
    for i,(t0,y0,t1,y1,bend,width,tone) in enumerate(BANGS):
        head_lock('hair-bang',bang_keys(t0,y0,t1,y1,bend,i),width,width*.38,
                  'bang' if width>.012 else 'wisp',tone,steps=BANG_STEPS,cup=.22,sides=BANG_SIDES)
    for s in (-1,1):
        # Face-framing locks start inside the cap at the temple: broad curtain, long taper past the jaw.
        head_lock('hair-face-frame',[(s*.96,.790,.0040),(s*1.12,.752,.0115),(s*1.24,.698,.0140),
                                     (s*1.27,.640,.0150),(s*1.20,.580 if s>0 else .548,.0140),(s*1.06,.540 if s>0 else .470,.0105)],
                  .025 if s<0 else .022,.0085,'frame',.92,steps=FRAME_STEPS,cup=.18,sides=FRAME_SIDES)
        head_lock('hair-face-frame',[(s*.92,.786,.0050),(s*1.04,.752,.0140),(s*1.12,.708,.0165),
                                     (s*1.12,.664,.0170),(s*1.05,.620,.0150)],.017,.0070,'frame',.80,steps=FRAME_STEPS-6,cup=.15,sides=FRAME_SIDES)
        # Hair swept back behind the ear into the ponytail: fills the rear silhouette without a flap.
        head_lock('hair-side-back',[(s*1.72,.782,.0100),(s*1.86,.742,.0160),(s*1.96,.696,.0170),
                                    (s*2.06,.648,.0150),(s*2.20,.606,.0125)],.024,.0085,'mass',.62,steps=BACK_STEPS,sides=BACK_SIDES)
        head_lock('hair-nape',[(s*2.62,.720,.0150),(s*2.78,.668,.0170),(s*2.96,.620,.0140),(s*3.06,.578,.0110)],
                  .028,.0090,'mass',.50,steps=BACK_STEPS-2,sides=BACK_SIDES)
    # One thin curl at the crown: the only tertiary strand on top of the head.
    head_lock('hair-flyaway',[(.18,.836,.0160),(.46,.862,.0220),(.78,.846,.0250),(.74,.822,.0220)],.0045,.0042,'wisp',.9,steps=24,cup=0,sides=PONY_ACCENT_SIDES)


# --- ponytail -------------------------------------------------------------------------------------
CHAIN_Z=[(-.20,-.225),(0,-.232),(.22,-.226),(.45,-.205),(.60,-.185),(.72,-.150),(.83,-.124)]
CHAIN_X=[(-.20,-.052),(0,-.045),(.35,-.026),(.60,-.012),(.83,0)]


def chain(keys,y):
    return profile_at(keys,[y])[0][1]


def pony_path(dx,end,dz,ax,az,phase,tipx,steps=56,freq=1.45):
    pts=[]
    for i in range(steps):
        t=i/(steps-1);y=.826+(end-.826)*t
        fan=dx*(.2+.8*smoothstep((t-.02)/.30))*(1+.5*t)
        sway=ax*math.sin(math.tau*(freq*t+phase))*smoothstep(t/.25)*(.4+.6*t)
        x=chain(CHAIN_X,y)+fan+sway+tipx*max(0,(t-.78)/.22)**2
        z=chain(CHAIN_Z,y)+dz*smoothstep(t/.15)+az*math.sin(math.tau*(freq*t+phase+.25))*smoothstep(t/.25)*(.4+.6*t)
        pts.append(Vector((x,y,z)))
    return pts


def pony_lock(name,spec,shape,steps=56,cup=.30,bone='pony',sides=LOCK_SIDES):
    dx,end,width,thick,yaw,ax,az,phase,tipx,dz,tone=spec
    path=pony_path(dx,end,dz,ax,az,phase,tipx,steps)
    normal=Vector((math.sin(yaw),0,-math.cos(yaw)))
    return blade(name,path,[normal]*len(path),width,thick,shape,tone,bone,cup,sides)


# (dx, end y, half width, half thickness, yaw, wave x, wave z, wave phase, tip x, dz, tone)
PRIMARY=[(-.058,-.300,.070,.0240,-.55,.060,.034,.00,-.080,-.010,.74),
         (.062,-.205,.066,.0230,.60,.056,.030,.30,.070,-.004,.86),
         (-.014,-.390,.076,.0260,-.10,.066,.036,.55,-.050,.012,.96),
         (.030,-.120,.062,.0220,.30,.050,.028,.80,.055,-.020,.66),
         (-.040,-.140,.058,.0210,-.35,.046,.026,.15,-.060,-.026,.52)]
SECONDARY=[(-.096,-.185,.044,.0160,-.9,.022,.014,.40,-.060,-.004,.84),
           (.098,-.265,.042,.0150,.95,.024,.015,.10,.070,-.002,.90)]
ACCENT=[(-.104,-.330,.0100,.0070,-1.1,.026,.016,.20,-.070,.000,.96),
        (.106,-.150,.0090,.0065,1.1,.022,.014,.65,.050,.000,.94),
        (.020,-.430,.0105,.0072,0.0,.030,.018,.90,-.070,.012,1.0)]


def build_pony():
    for spec in PRIMARY:pony_lock('hair-pony-primary',spec,'clump',steps=PONY_PRIMARY_STEPS,sides=PONY_PRIMARY_SIDES)
    for spec in SECONDARY:pony_lock('hair-pony-secondary',spec,'flow',steps=PONY_SECONDARY_STEPS,cup=.25,sides=PONY_SECONDARY_SIDES)
    for spec in ACCENT:pony_lock('hair-pony-accent',spec,'wisp',steps=PONY_ACCENT_STEPS,cup=0,sides=PONY_ACCENT_SIDES)


def resample(points,steps):
    rows=profile_at([(i,p.x,p.y,p.z) for i,p in enumerate(points)],[(len(points)-1)*i/(steps-1) for i in range(steps)])
    return [Vector(r[1:]) for r in rows]


def build_tie():
    """Hair bobble: a dark bead the ponytail gathers into. Unlike a ring it reads from every angle, so it stays
    attached to the hair root in the baked seated pose instead of floating above it like a clip."""
    tie=orb('ponytail-tie',(TIE[0],TIE[1]+.002,TIE[2]),(.030,.024,.030),BLACK,'matte','head',segments=28,rings=16)
    paint(tie,lambda p,n:mix(BLACK,PURPLE,.45*max(0,n.y)+.2*max(0,n.z)),'matte')
    return tie


def build_hair():
    build_crown()
    build_tie()
    build_front()
    build_pony()
