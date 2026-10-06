"""Curved racing streetwear, exposed forearms, utility trousers and articulated hands."""
import math
from anime_forms import loft, paint, project_onto, build
from benchmark_driver import superellipse
from metal_kit_geometry import point
from hero_forms import profile, curve, tube, box
from mika_style import *

# Resolution settings (docs/3d-asset-standard.md section 16). The trouser grid also defines the cargo cutouts and the per-face stripe
# colours, so it cannot go below this without stair-stepped cutout edges (24 x 24 was tried and left comb-like shards).
LEG_ROWS=36
LEG_COLUMNS=32
TORSO_ROWS=[(0,.132,.095),(.07,.125,.088),(.17,.098,.074),(.25,.103,.079),
            (.33,.134,.095),(.395,.15,.098),(.445,.152,.072),(.485,.067,.052)]
JACKET_ROWS=[(.185,.114,.09),(.29,.142,.111),(.405,.172,.112),(.458,.155,.077)]


def cloth_tube(name,path,radii,color,surface,bone,steps=28,sides=28,**kw):
    return tagged(tube(name,path,radii,color,surface,steps=steps,sides=sides,**kw),bone)


def torso():
    rows=profile(TORSO_ROWS,42)
    rings=[[(x,y,z) for x,z in superellipse(0,-.023,w,d,2.3,48,.01 if .3<y<.4 else 0)] for y,w,d in rows]
    tagged(loft('skin-midriff',rings[:15],SKIN,'skin'),'spine')
    top=tagged(loft('crop-top',rings[14:]+[[(x,.492,z) for x,z in superellipse(0,-.023,.058,.05,2.3,48)]],BLACK,'matte'),'chest')
    rows=profile(JACKET_ROWS,25);C=40;R=len(rows);N=C*R
    verts=[];faces=[]
    for inner in (False,True):
        for y,w,d in rows:
            for k in range(C):
                a=math.radians(145+k*250/(C-1));r=.95 if inner else 1
                fold=1+.025*math.sin(y*85)*max(0,1-abs(y-.29)/.12)
                verts.append(point((w*math.cos(a)*r*fold,y,-.025+d*math.sin(a)*r)))
    for j in range(R-1):
        for k in range(C-1):
            a=j*C+k;faces.extend([(a,a+1,a+C+1,a+C),(N+a+1,N+a,N+a+C,N+a+C+1)])
    for j in (0,R-1):
        for k in range(C-1):
            a=j*C+k;faces.append((a,N+a,N+a+1,a+1))
    for k in (0,C-1):
        for j in range(R-1):
            a=j*C+k;faces.append((a,a+C,N+a+C,N+a))
    tagged(build('cropped-jacket',verts,faces,BLACK,'matte',
                 prepaint=lambda p,n: PURPLE if p.y>.30 and p.z>.027 else BLACK),'chest')
    for s in (-1,1):
        p=[(s*.094,.187,.065),(s*.110,.250,.077),(s*.128,.315,.088),(s*.101,.383,.070),(s*.076,.450,.053)]
        cloth_tube('lapel',p,[.010,.011,.013,.019,.025],PURPLE,'matte','chest',steps=32,sides=16,flatten=.35,up=(0,0,1))
        cloth_tube('zip-tape',[(x+s*.007,y,z+.002) for x,y,z in p],[.0023]*5,STEEL,'metal','chest',steps=30,sides=10)
        tagged(box('zip-pull',(s*.102,.198,.080),(.009,.026,.005),ORANGE,'metal',bevel=.002),'chest')
        tagged(box('jacket-pocket',(s*.122,.277,.073),(.016,.068,.008),ORANGE,'matte',bevel=.003),'chest')
    from mika_clothing import build_collar
    build_collar()
    bpy.context.view_layer.update()
    for shape,color in [([(-.037,.36),(.005,.365),(.025,.327),(-.013,.325)],PURPLE),
                        ([(.028,.344),(.056,.366),(.052,.33)],ORANGE)]:
        tagged(project_onto(top,[[(x,y,.6) for x,y in shape]],direction=(0,0,-1),lift=.0015,name='blaze-mark',color=color,surface='matte'),'chest')
    cloth_tube('neck',[(0,.465,-.023),(0,.51,-.017),(0,.56,-.012)],[.037,.036,.04],SKIN,'skin','neck',steps=16,sides=24)
    cloth_tube('headphone-band',[(-.087,.493,.028),(-.083,.526,-.070),(0,.534,-.099),(.083,.526,-.070),(.087,.493,.028)],
               [.009]*5,BLACK,'matte','chest',steps=32,sides=12)
    for s in (-1,1):
        orb('headset-cup',(s*.082,.492,.04),(.022,.032,.030),BLACK,'matte','chest',segments=24,rings=14)
        orb('headset-ring',(s*.102,.492,.04),(.005,.024,.024),ORANGE,'metal','chest',segments=24,rings=12)
        orb('headset-center',(s*.107,.492,.04),(.003,.017,.017),BLACK,'matte','chest',segments=18,rings=10)
    tagged(loft('trouser-seat',[[(x,y,z) for x,z in superellipse(0,-.02,w,d,2.6,40)] for y,w,d in
                               profile([(-.065,.131,.092),(.015,.138,.1),(.067,.125,.09)],16)],PANTS,'matte'),'pelvis')
    tagged(loft('utility-belt',[[(x,y,z) for x,z in superellipse(0,-.02,.132,.096,2.7,40)] for y in (.028,.066)],BLACK,'matte'),'pelvis')
    tagged(box('belt-buckle',(0,.049,.083),(.049,.038,.009),STEEL,'metal',bevel=.004),'pelvis')
    tagged(box('belt-buckle-inset',(0,.049,.090),(.033,.023,.004),BLACK,'matte',bevel=.002),'pelvis')


def hand(s,side):
    from mika_hands import build_hand
    build_hand(s,side)


def trousers(s,side):
    path=[(s*.079,-.017,-.02),(s*.084,-.12,-.02),(s*.087,-.27,-.02),(s*.09,-.39,-.02),
          (s*.091,-.445,-.02),(s*.092,-.58,-.02),(s*.094,-.70,-.02),(s*.094,-.75,-.02)]
    p,r=curve(path,[.073,.077,.069,.061,.064,.065,.051,.037],LEG_ROWS)
    C=LEG_COLUMNS;R=len(p);N=C*R;verts=[];faces=[]
    for inner in (False,True):
        for j,((cx,y,cz),radius) in enumerate(zip(p,r)):
            fold=1+.05*math.sin(j*1.5)*max(0,min(1,(-y-.25)/.25))
            for k in range(C):
                a=math.tau*k/C;rr=(radius-.003 if inner else radius)*fold
                verts.append(point((cx+rr*math.cos(a),y,cz+rr*math.sin(a))))
    removed=set()
    for j in range(R-1):
        for k in range(C):
            y=(p[j][1]+p[j+1][1])/2;a=math.tau*(k+.5)/C
            if -.245<y<-.105 and math.cos(a)*s>.30 and math.sin(a)>.50:removed.add((j,k))
    for j in range(R-1):
        for k in range(C):
            if (j,k) in removed:continue
            a=j*C+k;b=j*C+(k+1)%C
            faces.extend([(a,b,b+C,a+C),(N+b,N+a,N+a+C,N+b+C)])
    # Close every cutout boundary with a fabric thickness wall.
    edges={}
    for face in faces[::2]:
        for a,b in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((a,b)));edges[key]=edges.get(key,0)+1
    for (a,b),count in edges.items():
        if count==1:faces.append((a,b,N+b,N+a))
    pants=tagged(build('trouser-leg-'+side,verts,faces,PANTS,'matte'),'leg.'+side)
    paint(pants,lambda p,n: (ORANGE if p.y<-.49 else PURPLE) if n.x*s>.70 else PANTS,'matte',per_face=True)
    cloth_tube('skin-thigh-'+side,path[:3],[.070,.072,.063],SKIN,'skin','thigh.'+side,steps=24,sides=28)
    for y in (-.10,-.25):
        cloth_tube('thigh-strap-'+side,[(s*.147,y,-.064),(s*.163,y,-.012),(s*.146,y,.041)],[.011]*3,
                   BLACK,'matte','thigh.'+side,steps=20,sides=12,flatten=.35,up=(0,1,0))
    tagged(box('cargo-pocket-'+side,(s*.149,-.300,-.015),(.033,.108,.092),BLACK,'matte',bevel=.015),'thigh.'+side)
    cloth_tube('utility-strap-'+side,[(s*.146,.023,.055),(s*.159,-.08,.055),(s*.174,-.23,.043)],
               [.008]*3,PURPLE,'matte','thigh.'+side,steps=24,sides=12,flatten=.25,up=(0,0,1))
    tagged(box('strap-buckle-'+side,(s*.167,-.172,.054),(.018,.027,.006),STEEL,'metal',bevel=.002),'thigh.'+side)


def limbs():
    for s,side in ((-1,'L'),(1,'R')):
        arm=[(s*.15,.433,-.023),(s*.201,.389,-.023),(s*.26,.28,-.023),(s*.303,.175,-.023),(s*.320,.128,-.023)]
        sleeve=cloth_tube('sleeve-'+side,arm,[.063,.070,.062,.064,.050],BLACK,'matte','arm.'+side,steps=34,sides=32)
        # Place stripes on longitudinal loops. A face-normal threshold changes
        # columns around the curved shoulder and makes a visible stair-step edge.
        colors=sleeve.data.color_attributes['Color']
        for polygon in sleeve.data.polygons:
            k=polygon.index%32
            color=(ORANGE if 5<=k<=11 else WHITE if k in (3,4,12,13) else
                   PURPLE if (13<=k<=20 if s>0 else k>=28 or k<=2) else BLACK) if len(polygon.vertices)==4 else BLACK
            for li in polygon.loop_indices:colors.data[li].color=(*color,1.0)
        cloth_tube('rolled-cuff-'+side,[(s*.305,.160,-.023),(s*.315,.137,-.023),(s*.327,.110,-.023)],
                   [.056,.058,.047],PURPLE,'matte','forearm.'+side,steps=14,sides=28)
        cloth_tube('bare-forearm-'+side,[(s*.323,.137,-.023),(s*.350,.050,-.023),(s*.375,-.035,-.023)],
                   [.041,.037,.028],SKIN,'skin','forearm.'+side,steps=28,sides=28)
        cloth_tube('wrist-band-'+side,[(s*.373,-.031,-.023),(s*.379,-.049,-.023)],[.030,.032],ORANGE,'matte','hand.'+side,steps=8,sides=28)
        hand(s,side);trousers(s,side)
    from mika_boots import build_boots
    build_boots()
