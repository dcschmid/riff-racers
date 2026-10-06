"""Pulsefire GT-1 Golden Sample: designed shells, open cockpit and broad fenders."""
import math
import bpy
from anime_forms import loft, paint, sweep, project_onto
from benchmark_kart import shell_profile
from hero_forms import profile, box, tube
from pulsefire_cockpit import cockpit
from pulsefire_wheel import build_pulsefire_wheel

PURPLE=(.38,.045,.82);ORANGE=(1,.285,.025)
CARBON=(.028,.026,.042);STEEL=(.36,.39,.46);WHITE=(.94,.93,.98)
WHEELS=[(-.68,.33,.61),(.68,.33,.61),(-.68,.33,-.61),(.68,.33,-.61)]
HERO_SHELL_CORNER_SEGMENTS=14


def dense_loft(name,keys,count,color=PURPLE,surface='paint',corners=HERO_SHELL_CORNER_SEGMENTS):
    rings=[]
    for row in profile(keys,count):
        z,wb,wt,yb,yt,rb,rt,*center=row
        rings.append([(x,y,z) for x,y in shell_profile(wb,wt,yb,yt,rb,rt,corners,center[0] if center else 0)])
    obj=loft(name,rings,color,surface)
    if surface=='paint':
        paint(obj,lambda p,n: tuple(c*(.90+.10*max(0,n.y)) for c in color),surface)
    return obj


def body():
    dense_loft('pulsefire-rear-shell',[(-.42,.32,.30,.14,.49,.055,.085),(-.62,.38,.36,.13,.54,.06,.10),
               (-.85,.36,.33,.14,.48,.06,.10),(-1.00,.28,.25,.16,.40,.045,.08)],56)
    nose=dense_loft('pulsefire-nose',[(1.08,.13,.08,.12,.22,.045,.05),(.95,.21,.16,.13,.28,.06,.065),
                    (.78,.28,.23,.16,.39,.06,.075),(.59,.31,.26,.21,.53,.065,.075),
                    (.46,.27,.23,.29,.61,.06,.08)],76)
    dense_loft('pulsefire-floor',[(.94,.22,.20,.075,.11,.018,.018),(.48,.31,.30,.065,.105,.018,.018),
               (-.65,.33,.31,.075,.12,.018,.018),(-1.0,.27,.25,.10,.15,.018,.018)],28,CARBON,'matte',corners=5)
    for s in (-1,1):
        dense_loft('pulsefire-sidepod',[(.245,.080,.065,.15,.38,.035,.045,s*.40),
                   (.10,.12,.10,.14,.45,.05,.065,s*.41),(-.15,.12,.10,.14,.45,.05,.065,s*.41),
                   (-.40,.085,.07,.16,.40,.04,.05,s*.40)],54)
        for j in range(3):
            obj=box('sidepod-vent',(s*.527,.277,-.03-j*.060),(.012,.153,.030),CARBON,bevel=.009)
            obj['clearance_role']='technical'
        box('sidepod-orange-block',(s*.500,.254,-.30),(.015,.20,.068),ORANGE,bevel=.010)
        # Fixed angular white/orange flank graphics, kept outside primary paint.
        for label,color,dy in [('sidepod-flash',WHITE,0),('sidepod-mark',ORANGE,-.050)]:
            x=s*(.538 if label=='sidepod-mark' else .533)
            ring=[(x,.33+dy,.17),(x,.34+dy,.08),(x,.23+dy,-.03),(x,.24+dy,.055)]
            loft(label,[ring,[(x+s*.003,y,z) for x,y,z in ring]],color,'matte')
    bpy.context.view_layer.update()
    project_onto(nose,[[(-.12,1,.92),(-.08,1,.80),(-.10,1,.58),(-.20,1,.73)],
                       [(.12,1,.92),(.08,1,.80),(.10,1,.58),(.20,1,.73)]],
                 direction=(0,-1,0),lift=.0015,name='nose-white-flash',color=WHITE,surface='matte')
    project_onto(nose,[[(-.045,1,.82),(.075,1,.60),(.055,1,.49),(-.10,1,.67)]],
                 direction=(0,-1,0),lift=.002,name='nose-carbon-panel',color=CARBON,surface='matte')


def fenders():
    # Broad shell section with curved transverse crown and a closed return underneath.
    for x,y,z in WHEELS:
        sections=[]
        for j in range(65):
            a=-1.02+2.04*j/64;ring=[]
            for k in range(32):
                b=math.tau*k/32
                xx=x+.192*math.cos(b)
                rr=.369+.010*math.sin(b)+.011*abs(math.sin(b))
                ring.append((xx,y+rr*math.cos(a),z+rr*math.sin(a)))
            sections.append(ring)
        obj=loft('pulsefire-fender-shell',sections,PURPLE,'paint')
        obj['clearance_role']='body'
        for sign in (-1,1):
            tube('fender-mount',[(x+sign*.115,.54,z-.13),(x+sign*.115,.61,z-.07)],
                 [.009,.010],STEEL,'metal',steps=8,sides=16)['clearance_role']='technical'


def front():
    # Full-width bumper ahead of the front tyre envelope.
    dense_loft('pulsefire-front-bumper',[(1.09,.80,.78,.075,.15,.022,.025),
               (1.04,.82,.80,.07,.16,.025,.026),(.96,.75,.73,.07,.145,.020,.024)],36,CARBON,'matte',corners=8)
    for s in (-1,1):
        dense_loft('bumper-orange-endcap',[(1.13,.10,.085,.075,.25,.020,.025,s*.745),
                    (1.06,.10,.082,.075,.26,.020,.025,s*.745),
                    (1.005,.09,.065,.075,.19,.02,.02,s*.745)],24,ORANGE,'matte',corners=8)
        box('headlight-housing',(s*.376,.214,1.01),(.18,.14,.11),ORANGE,'matte',bevel=.019)
        box('headlight',(s*.376,.236,1.070),(.129,.049,.008),WHITE,'emissive',bevel=.007)
        for dz in (-.09,.09):
            tube('wishbone',[(s*.29,.25,.61+dz),(s*.51,.33,.61)],[.013,.013],STEEL,'metal',steps=12,sides=20)['clearance_role']='technical'
        tube('orange-damper',[(s*.41,.34,.64),(s*.49,.52,.58)],[.021,.020],ORANGE,'metal',steps=12,sides=24)['clearance_role']='technical'
    box('nose-grille',(0,.148,1.077),(.21,.052,.009),CARBON,'matte',bevel=.009)
    for i in range(7):
        box('grille-rib',(-.075+i*.025,.148,1.083),(.004,.035,.003),STEEL,'metal',bevel=.001)


def rear():
    for s in (-1,1):
        tube('wing-strut',[(s*.28,.43,-.67),(s*.39,.99,-.83)],[.022,.020],STEEL,'metal',steps=26,sides=24)['clearance_role']='technical'
        tube('rear-axle',[(s*.31,.33,-.61),(s*.52,.33,-.61)],[.025,.023],STEEL,'metal',steps=10,sides=24)['clearance_role']='technical'
        tube('exhaust',[(s*.20,.31,-.80),(s*.23,.31,-1.01)],[.039,.035],CARBON,'matte',steps=18,sides=28)
        tube('exhaust-core',[(s*.23,.31,-1.012),(s*.23,.31,-1.016)],[.025,.024],ORANGE,'emissive',steps=2,sides=28)
    for x in (-.19,-.06,.06,.19):
        box('engine-fin',(x,.50,-.70),(.035,.075,.25),CARBON,'matte',bevel=.008)
    box('tail-light',(0,.30,-1.014),(.22,.04,.008),ORANGE,'emissive',bevel=.007)


def wing():
    dense_loft('wing-plane',[(-.67,.66,.66,.968,1.0,.012,.012),(-.82,.70,.70,.992,1.030,.014,.014),
               (-.94,.70,.70,1.005,1.033,.011,.011)],40,PURPLE,'paint',corners=10)
    dense_loft('wing-flap',[(-.85,.64,.64,1.060,1.088,.010,.010),(-.97,.67,.67,1.09,1.12,.010,.010)],
               24,CARBON,'matte',corners=8)
    for s in (-1,1):
        dense_loft('wing-endplate',[(-.64,.025,.025,.99,1.16,.012,.02,s*.70),
                   (-.82,.029,.029,.98,1.22,.012,.02,s*.70),(-1.02,.022,.022,1.0,1.16,.01,.02,s*.70)],32)
        box('wing-orange-end',(s*.728,1.091,-.936),(.012,.16,.15),ORANGE,'matte',bevel=.008)


def build_pulsefire():
    for label,fn in [('body_shell',body),('front_assembly',front),('body_shell',fenders),
                     ('body_shell',rear),('rear_wing',wing),('cockpit_seat',cockpit)]:
        before=set(bpy.context.scene.objects);fn()
        for obj in set(bpy.context.scene.objects)-before:
            obj['asset_part']=obj.get('asset_part',label)
            obj['clearance_role']=obj.get('clearance_role','body')
    scene=bpy.context.scene
    scene['quality_status']='pending visual approval'
    scene['reference']='assets/blender/references/pulsefire-gt-1.png; user-provided visual guidance'
    scene['style']='Pulsefire GT-1 Golden Sample Round 2; curved purple/orange arcade bodywork'
