"""Shaped facial volume, relaxed almond anime eyes, lids, brows, lips and ear anatomy.

All coordinates are pre-HEAD_DROP game metres (Y-up, +Z forward); callers apply the drop.
The head grid keeps its 65 rows x 96 columns, but rows and columns are redistributed so
the vertices sit where the face has features (eyes, nose, mouth) instead of evenly spaced.
"""
import math
from bisect import bisect_right
from anime_forms import loft, paint, build
from metal_kit_geometry import point
from hero_forms import profile, profile_at, tube
from mika_style import *

# (y, half-width, half-depth) of the skull cross-sections. Narrower mouth/jaw rows than the
# earlier pass give a softer heart-shaped chin; cheeks and temples keep their breadth.
HEAD_KEYS=[(.586,.005,.018),(.594,.024,.044),(.606,.040,.064),(.620,.053,.078),
           (.638,.065,.090),(.662,.0780,.100),(.690,.0885,.108),(.722,.0925,.110),
           (.752,.0883,.107),(.780,.0797,.098),(.806,.0633,.078),(.825,.028,.034),(.831,.003,.004)]
HEAD_ROWS_COUNT=65
HEAD_COLUMNS=96
FRONT_COLUMN_BIAS=.42  # 0 = even angular spacing; larger = denser columns across the face


def row_stations(count=HEAD_ROWS_COUNT,lo=HEAD_KEYS[0][0],hi=HEAD_KEYS[-1][0]):
    """Equal-quantile y stations under a density peak at eye/nose/mouth height."""
    n=4000;ys=[lo+(hi-lo)*i/n for i in range(n+1)]
    cumulative=[0.0]
    for y in ys[1:]:cumulative.append(cumulative[-1]+1+1.5*math.exp(-((y-.668)/.050)**2))
    out=[];j=0
    for i in range(count):
        target=cumulative[-1]*i/(count-1)
        while j<n-1 and cumulative[j+1]<target:j+=1
        span=cumulative[j+1]-cumulative[j] or 1
        out.append(ys[j]+(ys[j+1]-ys[j])*(target-cumulative[j])/span)
    out[0],out[-1]=lo,hi
    return out


HEAD_ROWS=profile_at(HEAD_KEYS,row_stations())
HEAD_ROW_Y=[r[0] for r in HEAD_ROWS]


def gauss(x,y,cx,cy,wx,wy):
    return math.exp(-((x-cx)/wx)**2-((y-cy)/wy)**2)


def smooth(t):
    t=max(0,min(1,t));return t*t*(3-2*t)


# Side-view silhouette of the face plane (z at x=0, before nose/mouth/cheek features).
MIDLINE=[(.570,.040),(.588,.077),(.600,.091),(.611,.094),(.622,.091),(.634,.094),(.647,.092),
         (.662,.090),(.682,.090),(.704,.088),(.724,.091),(.748,.093),(.772,.089),(.796,.077),(.818,.052)]
FACE_CURVATURE_RADIUS=.135


def face_depth(x,y):
    """Front surface of the face as a height field: a soft plane curved around the head,
    then eye sockets, brow, nose, cheeks, muzzle, lip dip and chin. Stylized, not anatomical."""
    z=profile_at(MIDLINE,[y])[0][1]-x*x/(2*FACE_CURVATURE_RADIUS)
    for s in (-1,1):
        z+=.0058*gauss(x,y,s*.051,.664,.029,.023)       # cheek volume that lifts with the smile
        z+=.0030*gauss(x,y,s*.068,.684,.020,.015)       # cheekbone
        z-=.0024*gauss(x,y,s*.0505,.694,.035,.0165)      # eye socket
        z+=.0028*gauss(x,y,s*.0475,.7195,.034,.0085)     # brow ridge
        z-=.0035*gauss(x,y,s*.083,.724,.014,.036)       # temple
        z+=.0046*gauss(x,y,s*.0115,.6555,.0066,.0062)    # nostril wing
        z-=.0020*gauss(x,y,s*.0070,.6505,.0030,.0020)    # nostril dimple
        z-=.0012*gauss(x,y,s*.021,.644,.007,.012)       # nasolabial hint
        z-=.0030*gauss(x,y,s*.078,.644,.016,.030)       # jaw hollow in front of the angle
    z+=.0098*gauss(x,y,0,.6595,.0092,.0078)              # nose tip
    z+=.0046*gauss(x,y,0,.678,.0072,.018)                # narrow bridge
    z-=.0026*gauss(x,y,0,.699,.010,.008)                 # nasion dip
    z+=.0024*gauss(x,y,0,.6355,.023,.0100)               # lip muzzle
    z-=.0026*gauss(x,y,0,.6165,.016,.0052)               # chin-lip groove
    z+=.0056*gauss(x,y,0,.6005,.018,.0095)                # rounded chin
    z-=.0012*gauss(x,y,0,.6465,.0045,.0060)              # philtrum
    return z


def face_blend(y):
    # Close the lower jaw into a real chin volume and fade the face back into the skull
    # above the brow, so neither the cap nor the chin underside gets a projected spear.
    return smooth((y-.5835)/.0215)*smooth((.812-y)/.030)


FACE_POWER=3.4


def face_surface(x,y):
    j=min(len(HEAD_ROWS)-2,max(0,bisect_right(HEAD_ROW_Y,y)-1))
    a,b=HEAD_ROWS[j],HEAD_ROWS[j+1];t=max(0,min(1,(y-a[0])/(b[0]-a[0])))
    w,d=[p+(q-p)*t for p,q in zip(a[1:],b[1:])]
    front=math.sqrt(max(0,1-(x/w)**2))
    return -.012+d*front+(face_depth(x,y)-(-.012+d))*front**FACE_POWER*face_blend(y)


def column_angle(k,count=HEAD_COLUMNS):
    """Original column k at angle tau*k/count, redistributed so columns crowd the face."""
    theta=(math.tau*k/count-math.pi/2+math.pi)%math.tau-math.pi
    return math.pi/2+theta-FRONT_COLUMN_BIAS*math.sin(theta)


def head_rings():
    rings=[]
    for y,w,d in HEAD_ROWS:
        ring=[]
        for k in range(HEAD_COLUMNS):
            a=column_angle(k);x=w*math.cos(a);front=math.sin(a)
            z=-.012+d*front
            if front>0:z+=(face_depth(x,y)-(-.012+d))*front**FACE_POWER*face_blend(y)
            ring.append((x,y,z))
        rings.append(ring)
    return rings


EYE_HALF_WIDTH=.0340
EYE_CENTER_X=.0478
EYE_CENTER_Y=.693
EYE_TILT=.0042      # outer corner sits this much above the inner corner's mid-line
UPPER_LID=.0152
LOWER_LID=.0128


def lid_profile(n):
    """Opening half-heights at n in [0,1] from inner to outer corner (lower, upper).
    Peak of the upper lid sits slightly inside centre, inner corner is rounded and the
    outer corner is sharper with a lifted tip: relaxed, confident rather than startled."""
    n=max(0,min(1,n))
    upper=UPPER_LID*math.sin(math.pi*n**.86)**(.62+.34*n)
    lower=LOWER_LID*math.sin(math.pi*n**1.08)**.92
    return lower,upper


def aperture(x,cx,cy):
    """(lower y, upper y) of the visible eye opening at world x."""
    s=1 if cx>0 else -1
    n=(x-cx)*s/(2*EYE_HALF_WIDTH)+.5
    lower,upper=lid_profile(n)
    tilt=EYE_TILT*(n-.5)*2
    return cy+tilt-lower,cy+tilt+upper


def eye_depth(x,y,cx,cy):
    r2=((x-cx)/EYE_HALF_WIDTH)**2+((y-cy)/.0145)**2
    return face_surface(x,y)+.0013+.0021*max(0,1-r2)


EYE_ANGULAR=30            # samples around an eye layer; the lid opening shapes the visible eye
LID_SIDES=8


def eye_disc(name,cx,cy,rx,ry,color,surface,lift,radial=5,angular=EYE_ANGULAR,almond=False,eye_cx=None,eye_cy=None):
    # Every layer follows the same eye surface, including its slope towards the temple,
    # so lids sit in the face instead of floating on it. Non-almond layers (iris, pupil)
    # are clipped by the lid opening so the eyelids, not a circle, shape the visible eye.
    ex,ey=(cx if eye_cx is None else eye_cx),(cy if eye_cy is None else eye_cy)
    def depth(x,y):
        return eye_depth(x,y,ex,ey)+lift
    verts=[point((cx,cy,depth(cx,cy)))];faces=[]
    def xy(a,r=1):
        x=cx+rx*r*math.cos(a)
        if almond:
            low,high=aperture(cx+rx*math.cos(a),ex,ey)
            yy=((high if math.sin(a)>=0 else low)-cy)*r
            return x,cy+yy
        low,high=aperture(cx+rx*math.cos(a),ex,ey)
        outer_y=max(low+.00012,min(high-.00012,cy+ry*math.sin(a)))
        return x,cy+(outer_y-cy)*r
    for j in range(1,radial+1):
        r=j/radial
        for k in range(angular):
            a=math.tau*k/angular;x,y=xy(a,r)
            verts.append(point((x,y,depth(x,y))))
    for k in range(angular):faces.append((0,1+k,1+(k+1)%angular))
    for j in range(radial-1):
        for k in range(angular):
            a=1+j*angular+k;b=1+j*angular+(k+1)%angular
            faces.append((a,b,b+angular,a+angular))
    last=1+(radial-1)*angular;off=len(verts)
    verts.extend(point((*xy(math.tau*k/angular),depth(*xy(math.tau*k/angular))-.003)) for k in range(angular))
    faces.append(tuple(off+k for k in reversed(range(angular))))
    faces.extend((last+k,off+k,off+(k+1)%angular,last+(k+1)%angular) for k in range(angular))
    return tagged(build(name,verts,faces,color,surface),'head')


def skin_color(p,n):
    """Painted soft form: cheek warmth, brow/socket shade, nose and mouth warmth, chin and
    hairline falloff. Baked into COLOR_0 because the runtime shader flattens skin lighting."""
    x,y=p.x,p.y
    c=SKIN
    sides=(-1,1)
    c=mix(c,(1,.55,.55),.42*sum(gauss(x,y,s*.056,.664,.026,.014) for s in sides)*max(0,n.z+.2))
    c=mix(c,(.88,.62,.60),.50*sum(gauss(x,y,s*.0475,.711,.034,.0090) for s in sides))       # lid/brow shade
    c=mix(c,(.93,.70,.67),.26*sum(gauss(x,y,s*.0165,.646,.0075,.012) for s in sides))      # beside the nose
    c=mix(c,(1,.60,.58),.38*gauss(x,y,0,.6585,.0078,.0066))                                 # warm nose tip
    c=mix(c,(.80,.50,.50),.80*gauss(x,y,0,.651,.0058,.0028))                               # under the nose tip
    c=mix(c,(.84,.58,.56),.62*gauss(x,y,0,.6145,.0170,.0054))                               # chin-lip groove shade
    c=mix(c,SKIN_SHADE,.70*smooth((.608-y)/.028))                                          # under the jaw
    c=mix(c,(.90,.68,.64),.55*smooth((y-.756)/.032))                                       # hair shadow on the forehead
    c=mix(c,(.90,.68,.64),.30*smooth((abs(x)-.071)/.020)*max(0,n.z))                        # temple falloff
    c=mix(c,(.86,.60,.57),.45*sum(gauss(x,y,s*.083,.688,.020,.034) for s in sides))          # shade where the ear joins the head
    return c


def color_face(face):
    paint(face,skin_color,'skin')


def eye_white_color(cx,cy,s):
    def color(p,n):
        low,high=aperture(p.x,cx,cy);span=max(high-low,.0001);t=(high-p.y)/span
        n_=(p.x-cx)*s/(2*EYE_HALF_WIDTH)+.5
        c=mix(WHITE,(.97,.88,.88),.8*smooth((.18-n_)/.18))               # warm inner corner
        c=mix(c,(.78,.70,.74),.55*smooth((.42-t)/.42))                  # upper-lid shadow
        return mix(c,(.85,.77,.80),.40*smooth((n_-.84)/.16))
    return color


def iris_color(icx,icy,rx,ry,top,cy):
    def color(p,n):
        radial=math.hypot((p.x-icx)/rx,(p.y-icy)/ry)
        height=max(0,min(1,(top-p.y)/(2*ry*.9)))
        # Golden, not orange: the engine grade pushes warm hues, so the mid tone sits toward yellow.
        c=mix((.36,.14,.03),(.96,.70,.10),smooth(height*1.25))
        c=mix(c,(1,.88,.42),.65*smooth((height-.52)/.48))
        c=mix(c,(.40,.16,.04),.75*smooth((radial-.80)/.20))             # limbal ring
        return c
    return color


def build_features(ears=True):
    for s in (-1,1):
        if ears:
            orb('ear',(s*.0870,.690,-.019),(.0105,.0300,.0160),SKIN,'skin','head',segments=24,rings=14)   # hair covers most of the ear
            orb('ear-lobe',(s*.0880,.664,-.0165),(.0085,.0085,.0100),SKIN,'skin','head',segments=16,rings=10)
            orb('ear-concha',(s*.0955,.692,-.0125),(.0042,.0155,.0075),SKIN_SHADE,'skin','head',segments=18,rings=12)
            path=[(s*.0915,.690+.0270*math.cos(a),-.019-.0143*math.sin(a)) for a in
                  [math.pi*.10+i*math.pi*1.55/30 for i in range(31)]]
            tagged(tube('ear-helix',path,[.0021]*31,SKIN,'skin',steps=24,sides=8),'head')
        cx,cy=s*EYE_CENTER_X,EYE_CENTER_Y
        white=eye_disc('eye-white',cx,cy,EYE_HALF_WIDTH,.0125,WHITE,'skin',0,almond=True)
        paint(white,eye_white_color(cx,cy,s),'skin')
        irx,iry=.0178,.0196;icx,icy=cx-s*.0006,cy-.0016
        iris=eye_disc('eye-iris',icx,icy,irx,iry,(1,.65,.08),'satin',.0005,radial=6,eye_cx=cx,eye_cy=cy)
        paint(iris,iris_color(icx,icy,irx,iry,icy+iry,cy),'satin')
        eye_disc('eye-pupil',icx,icy-.0003,.0058,.0080,(.07,.016,.028),'matte',.0010,radial=3,angular=32,eye_cx=cx,eye_cy=cy)
        for dx,dy,r in ((-s*.0058,.0072,.0040),(s*.0068,-.0056,.0017)):
            eye_disc('eye-catchlight',icx+dx,icy+dy,r,r,WHITE,'emissive',.0017,radial=2,angular=20,eye_cx=cx,eye_cy=cy)
        # Upper lid: skin-coloured thickness with a dark lash line that thickens toward the
        # outer third and ends in a tapering wing. The lower line is deliberately lighter.
        for upper in (False,True):
            count=36
            ns=[i/(count-1) for i in range(count)]
            xs=[cx+s*(n-.5)*2*EYE_HALF_WIDTH for n in ns]
            ys=[aperture(x,cx,cy)[1 if upper else 0] for x in xs]
            path=[(x,y,eye_depth(x,y,cx,cy)+.0002) for x,y in zip(xs,ys)]
            if upper:
                wing=[(cx+s*(EYE_HALF_WIDTH+.0022),ys[-1]+.0014),(cx+s*(EYE_HALF_WIDTH+.0040),ys[-1]+.0030)]
                path+= [(x,y,eye_depth(x,y,cx,cy)+.0004) for x,y in wing]
                ns=ns+[1.12,1.26]
                radii=[.0006+.0019*math.sin(math.pi*min(1,n*.92+.08))**.7 for n in ns[:count]]+[.0013,.0004]
                tagged(tube('eyelid-upper',[(x,y+.0014,z+.0002) for x,y,z in path[:count]],
                            [.0013*(.4+.6*math.sin(math.pi*n)**.5) for n in ns[:count]],SKIN_SHADE,'skin',steps=32,sides=LID_SIDES),'head')
                tagged(tube('eye-lash',[(x,y+.0004,z+.0007) for x,y,z in path],radii,
                            (.08,.017,.04),'matte',steps=36,sides=LID_SIDES),'head')
            else:
                radii=[(.0004+.0004*math.sin(math.pi*n)**.6)*(.35+.65*n) for n in ns]
                tagged(tube('eyelid-lower',[(x,y,z+.0004) for x,y,z in path],radii,
                            (.55,.27,.30),'matte',steps=30,sides=LID_SIDES),'head')
        # Brow: closer to the lid than before, rising to a confident arch and tapering at the tail.
        brow=[(cx-s*.0280,.7170),(cx-s*.0130,.7222),(cx+s*.0020,.7258),(cx+s*.0190,.7250),(cx+s*.0350,.7195)]
        tagged(tube('eyebrow',[(x,y,face_surface(x,y)+.0013) for x,y in brow],
                    [.00050,.0022,.0027,.0018,.00040],(.38,.09,.20),'matte',steps=28,sides=LID_SIDES,flatten=.42),'head')
        tipy=.651
        orb('nostril',(s*.0070,tipy,face_surface(s*.0070,tipy)-.0001),(.0017,.0010,.0006),(.50,.27,.29),'matte','head',segments=16,rings=8)
    build_lips()


def smile_y(x):
    # Closed smile with lifted corners and a slight confident asymmetry.
    return .6385+.0050*(abs(x)/.0210)**1.7+.0010*x/.0210


def build_lips():
    half=.0210
    for upper in (True,False):
        rings=[]
        for i in range(31):
            u=-1+2*i/30;x=half*u;t=max(0,1-u*u)**.6
            bow=1+.22*math.cos(math.pi*u*2)**2*max(0,1-abs(u)) if upper else 1
            height=((.0023 if upper else .0033)*t*bow)+.00012
            y=smile_y(x)+(height if upper else -height)
            lift=.0003+(.0006 if upper else .0009)*t
            rings.append([(x,y+height*math.cos(a),face_surface(x,y)+lift*(.55+.45*math.sin(a))+.0004) for a in [math.tau*k/12 for k in range(12)]])
        tagged(loft('lip-upper' if upper else 'lip-lower',rings,(.86,.34,.40) if upper else (.96,.50,.52),'skin'),'head')
    xs=[-half+2*half*i/30 for i in range(31)]
    path=[(x,smile_y(x),face_surface(x,smile_y(x))+.0021) for x in xs]
    tagged(tube('smile',path,[.00022+.00046*math.sin(math.pi*i/30)**.8 for i in range(31)],(.44,.13,.19),'matte',steps=36,sides=8),'head')


def build_head():
    face=tagged(loft('skin-head',head_rings(),SKIN,'skin'),'head')
    color_face(face);build_features()
    return face
