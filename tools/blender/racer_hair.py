"""Broad sculpted locks and back graphics, shared by the five seated drivers."""
import math
from anime_forms import ellipsoid, paint, project_onto, shade


def hairstyle(index):
    import benchmark_driver as d
    if index==0:
        d.hair(None)
        # Lift and splay the tail: it clears the lower wing and reads in the chase view.
        for obj in __import__('bpy').context.scene.objects:
            if 'ponytail' in obj.name:
                for v in obj.data.vertices:
                    v.co.x+=.045*max(0,(v.co.y-.13)/.20)
                    v.co.z+=.065*max(0,(v.co.y-.13)/.20)
        return
    def deform(v):
        if v.z>.18 and v.y<.38: return v*.78
        return v
    crown=ellipsoid('hair-crown',(0,.735,-.018),(.110,.122,.119),d.HAIR,'hair',segments=18,rings=12,deform=deform)
    paint(crown,lambda p,n: d.HAIR_ROOT if p.y<.72 else d.HAIR,'hair')
    # Forelock shapes vary rather than just changing the same helmet's color.
    for k in range(4):
        x=(k-1.5)*.042
        d.lock('fringe',(x*.7,.84,.02),(x,.86,.09),(x+.018,.77,.136),(x+.025,.705+.012*(k%2),.109),.035,.45)
    if index==1:
        for k in range(5):
            z=.075-k*.044
            d.lock('swept-mohawk',(-.025,.823,z),(.00,.97,z-.04),(.075,.99,z-.07),(.11,.89,z-.11),.035,.70,up=(1,0,0))
        for s in (-1,1):
            d.lock('temple', (s*.083,.78,.01),(s*.116,.76,.05),(s*.11,.70,.06),(s*.097,.65,.025),.025,.45)
    elif index==2:
        for k in range(7):
            a=math.radians(80+k*33)
            x,z=math.sin(a),math.cos(a)
            tipy=.535 if x<0 else .61
            d.lock('asymmetric-bob',(x*.065,.83,z*.07),(x*.14,.79,z*.14),
                   (x*.15,.64,z*.145),(x*.14,tipy,z*.13),.054,.5)
        for s in (-1,1):
            ellipsoid('pulse-headphone',(s*.118,.724,-.02),(.023,.047,.04),d.CYAN,'satin',segments=12,rings=8)
            ellipsoid('pulse-speaker',(s*.135,.724,-.02),(.012,.026,.025),d.GLOVE,'matte',segments=10,rings=6)
    elif index==3:
        for k in range(5):
            x=(k-2)*.034
            d.lock('wave-quiff',(x,.81,.075),(x-.055,.95,.025),(x-.025,.94,-.12),(x+.025,.79,-.17),.049,.75)
        for k in range(5):
            x=(k-2)*.035
            d.lock('tapered-nape',(x,.80,-.08),(x,.76,-.15),(x,.68,-.145),(x,.62,-.10),.031,.45)
    else:
        for k in range(5):
            x=(k-2)*.036
            d.lock('braid-crown',(x,.83,.02),(x+.035,.82,-.12),(x+.09,.73,-.14),(.116,.695,-.12),.033,.50)
        for k in range(5):
            y=.685-k*.031; x=.115+.018*math.sin(k*1.8)
            d.lock('side-braid',(x,y,-.115),(x+.032,y-.015,-.14),
                   (x-.02,y-.030,-.17),(x-.008,y-.043,-.16),.033-k*.003,.80,up=(1,0,0))
        ellipsoid('braid-cuff',(.115,.55,-.155),(.026,.016,.026),d.ORANGE,'metal',segments=10,rings=6)


def emblem(jacket,index,cream,accent):
    if index==0:
        from benchmark_driver import back_emblem
        back_emblem(jacket); return
    # Deliberate, large motifs on the most visible side of the racer.
    polygons=[
        [(-.09,.43),(-.04,.46),(.08,.29),(.04,.265)],
        [(-.09,.31),(-.06,.31),(-.025,.43),(.005,.28),(.04,.40),(.085,.40),(.085,.37),(.055,.37),(.0,.24),(-.03,.36),(-.04,.28),(-.09,.28)],
        [(-.085,.30),(-.085,.43),(-.025,.46),(.085,.40),(.085,.27),(.025,.24)],
        [(-.08,.43),(0,.47),(.08,.43),(.08,.33),(0,.26),(-.08,.33)],
    ]
    pts=[(x,y,-1) for x,y in polygons[index-1]]
    mark=project_onto(jacket,[pts],direction=(0,0,1),lift=.014,name='roster-back-mark',color=cream,surface='matte')
    shade(mark,False)
    if index>=3:
        inset=[(-.026,.32),(-.026,.415),(.026,.415),(.026,.32)]
        mark=project_onto(jacket,[[(x,y,-1) for x,y in inset]],direction=(0,0,1),lift=.022,name='back-mark-inset',color=accent,surface='matte')
        shade(mark,False)
