"""Five modular open-cockpit bodykits. Single opaque palette, fixed game anchors."""
import bpy, math, json
from anime_forms import loft, sweep, ellipsoid, project_onto, strip, paint, shade
import benchmark_kart as k
from racer_style import KARTS


def build_kart(index=0):
    style=KARTS[index]; color=style['paint']; trim=style['trim']
    k.WHEELS=json.loads((k.ROOT/'game/content/racers.json').read_text())['karts'][style['name'].replace('-','_')]['wheels']
    k.ORANGE=color; k.ORANGE_DEEP=trim
    width=style['width']; nose=style['nose']; rear=style['rear']; n=style['roundness']
    def ring(z,hb,ht,yb,yt,cx=0): return k.ring(z,hb,ht,yb,yt,.035,.07,cx,n)
    def body_shade(p,normal):
        # The separate floor supplies the graphite band; avoid jagged cage borders.
        return color
    # The shell stops at the footwell; rails leave the cockpit genuinely open.
    rows=[(nose,.10,.07,.13,.23),(nose-.13,.22,.17,.11,.33),(.76,.28,.23,.10,.40),
          (.57,width*.88,width*.74,.10,.45),(.48,width,width*.81,.10,.43)]
    body=loft('nose-shell',[ring(*r) for r in rows],color,'paint',subsurf=1,prepaint=body_shade)
    for s in (-1,1):
        rails=[(.49,.29,.053,.043,.14,.48),(.20,.31,.055,.048,.13,.49),
               (-.23,.32,.063,.052,.14,.51),(-.49,.29,.077,.060,.18,.56)]
        loft('cockpit-side-rail',[ring(z,hb,ht,yb,yt,s*x) for z,x,hb,ht,yb,yt in rails],color,'paint',subsurf=1,prepaint=body_shade)
        # Pods sit in the gap between tyres, including the steering sweep envelope.
        rz=abs(k.WHEELS[2][2]); fz=k.WHEELS[0][2]
        za=fz-.41; zb=-rz+.41; px=abs(k.WHEELS[0][0])-.22
        pod=[(za,px,.07,.055,.15,.35),(za-.045,px,.11,.09,.13,.42),
             (zb+.035,px,.11,.09,.13,.43),(zb,px-.02,.06,.045,.17,.36)]
        loft('speaker-side-pod',[ring(z,hb,ht,yb,yt,s*x) for z,x,hb,ht,yb,yt in pod],color,'paint',subsurf=1,prepaint=body_shade)
        # Broad stage-tech intake and three equalizer ribs: visible, quiet detail.
        for j in range(3):
            z=zb+.05+j*(za-zb-.10)/2
            sweep('equalizer-vent',[(s*(px+.105),.22,z),(s*(px+.109),.32+.024*j,z)],
                  [.014,.014],k.CARBON,'matte',sides=4)
        # Split rear fairings leave the seat and driver's back in view.
        rear_rows=[(-.48,.25,.10,.075,.27,.65),(-.64,.28,.115,.08,.25,.64),
                   (rear+.11,.23,.10,.065,.24,.48),(rear,.16,.065,.045,.24,.37)]
        loft('rear-fairing',[ring(z,hb,ht,yb,yt,s*x) for z,x,hb,ht,yb,yt in rear_rows],color,'paint',subsurf=1,prepaint=body_shade)
    # Existing suspension and footwell anchors; use matte on fixed chassis parts.
    k.suspension(); k.floor_and_diffuser()
    cockpit(color)
    arches(color)
    wing(style,color,trim,index)
    bumper(nose,width,color,trim,index)
    exhausts(rear,index)
    if index==1:
        for s in (-1,1):
            loft('armor-shoulder',[ring(-.40,.09,.065,.47,.65,s*.35),ring(-.65,.09,.065,.40,.60,s*.36)],trim,'matte')
    elif index==2:
        for s in (-1,1):
            loft('pulse-rear-blade',[ring(-.58,.018,.012,.53,.80,s*.30),ring(-.81,.016,.01,.48,.67,s*.30)],trim,'matte')
    elif index==4:
        loft('low-spine',[ring(-.57,.03,.02,.39,.64),ring(-.86,.025,.018,.34,.66),ring(rear+.07,.015,.01,.30,.43)],trim,'matte')
    bpy.context.view_layer.update()
    zs=[nose-.10,nose-.17,.84,.75,.65,.56]
    stripe=project_onto(body,strip([(0,2,z) for z in zs],.045 if index==2 else .06),lift=.008,depth=.002,name='factory-nose-stripe',color=k.CREAM,surface='matte')
    shade(stripe,False)
    for s in (-1,1):
        ellipsoid('nose-light',(s*.16,.277,nose-.11),(.055,.016,.026),k.HEAD,'emissive',segments=10,rings=4)
    # Only primary paint panels retain .75. Fixed seats/grips/trim never repaint.
    fixed=('wishbone','hub-carrier','floor','diffuser','tail-light','steering','yoke','seat','cockpit-rim')
    for obj in bpy.context.scene.objects:
        if any(obj.name.startswith('VIS_'+prefix) for prefix in fixed):
            attr=obj.data.color_attributes.get('Color')
            if attr:
                for v in attr.data:
                    if abs(v.color[3]-.75)<.01: v.color[3]=1


def cockpit(color):
    # Shared seat/yoke = all 25 driver/kart combinations fit without retargeting.
    k.cockpit()
    cowl=next(o for o in bpy.context.scene.objects if o.name.startswith('VIS_dash-cowl'))
    # Lift the dash bridge above the boots and move it ahead of the footwell.
    for v in cowl.data.vertices: v.co.y-=.19; v.co.z+=.13
    paint(cowl,lambda p,n:(k.GRAPHITE,'matte') if n.y<0 else (color,'paint'),'paint',per_face=True)


def arches(color):
    for x,y,z in k.WHEELS:
        path=[]
        # Crown-only fenders clear the full +/- .32 rad front steering range.
        for i in range(8):
            a=math.radians(66+i*48/7)
            path.append((x,y+.40*math.sin(a),z+.40*math.cos(a)))
        sweep('fender-crown',path,[.012]*8,color,'paint',sides=6,flatten=10,up=(1,0,0))
        s=1 if x>0 else -1
        sweep('fender-mount',[(x-s*.27,.37,z),(x-s*.27,.69,z),(x-s*.10,.72,z)],
              [.014]*3,k.STEEL,'metal',sides=5)


def wing(style,color,trim,index):
    y=style['wing']; z=style['rear']+.14; span=style['span']
    foil=[(0,0),(-.06,.025),(-.18,.02),(-.22,.003),(-.18,-.016),(-.04,-.012)]
    loft('low-rear-wing',[[(x,y+fy,z+fz) for fz,fy in foil] for x in (-span,-span*.55,0,span*.55,span)],k.GRAPHITE,'matte',
         prepaint=lambda p,n: trim if p.z>z-.055 else k.GRAPHITE)
    for s in (-1,1):
        sweep('wing-support',[(s*.18,.45,z+.08),(s*.20,y-.04,z-.07)],[.027,.021],k.STEEL,'metal',sides=6)
        loft('wing-cheek',[k.ring(z+.02,.035,.028,y-.05,y+.07,.014,.025,s*span,2),
                           k.ring(z-.20,.028,.025,y-.05,y+.04,.013,.02,s*span,2)],color,'paint')
    k.box('rear-performance-light',(0,y-.025,z-.224),(span*1.4,.022,.019),k.TAIL,'emissive')


def bumper(nose,width,color,trim,index):
    span=min(.57,width+.18)
    path=[(-span,.21,nose-.02),(-span*.55,.16,nose+.035),(span*.55,.16,nose+.035),(span,.21,nose-.02)]
    sweep('front-bumper',path,[.043,.035,.035,.043],k.GRAPHITE,'matte',sides=6)
    for s in (-1,1):
        loft('bumper-tip',[k.ring(nose,.047,.035,.17,.29,.018,.03,s*span,2),
                           k.ring(nose-.15,.047,.035,.17,.26,.018,.03,s*span,2)],trim,'matte')


def exhausts(rear,index):
    for s in (-1,1):
        x=s*(.24 if index!=1 else .27)
        sweep('exhaust',[(x,.34,rear+.25),(x,.38,rear+.12),(x,.43,rear+.015)],
              [.055,.060,.070],k.STEEL,'metal',sides=10)
        ellipsoid('exhaust-ring',(x,.43,rear),(.08,.08,.028),k.CHROME,'metal',segments=12,rings=6)
        ellipsoid('exhaust-throat',(x,.43,rear-.028),(.059,.059,.010),k.CARBON,'matte',segments=12,rings=4)
        ellipsoid('boost-core',(x,.43,rear-.040),(.038,.038,.008),k.AMBER,'emissive',segments=10,rings=4)
