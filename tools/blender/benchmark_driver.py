"""Kira Volt — historical driver reconstruction (2026-10-03).

Background Blender only:
  blender --background --factory-startup --python-exit-code 1 \
      --python tools/blender/benchmark_driver.py [-- --preview build/art-pass/driver]
Replaces assets/blender/drivers/kira-volt.blend (backup: build/art-pass/before.tar.gz),
exports assets/processed/drivers/kira-volt.glb. Origin = seat/hip base (kart seat
anchor), Y-up / +Z-front, metres. Hands meet the Riff Runner yoke grips at
(+-.168,.27,.46) driver space. One Surface material; COLOR_0 alpha surface codes.

Design: lead-guitar racer. Silver-lavender layered hair with a wind-swept high
ponytail and an ahoge (strong read from the chase camera), cyan "volt" eyes,
navy satin racing jacket with orange shoulder panels and a cream bolt emblem on
the back, cyan headphones resting on the collar, matte charcoal trousers.
"""
from asset_safety import authoring_path,authoring_root
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/blender'))
from anime_forms import (loft, section, sweep, bezier, ellipsoid, build, paint, decal_fan, decal_band,
                         project_onto, triangles, shade)
from metal_kit_geometry import point

SKIN=(.86,.64,.52); SKIN_SHADE=(.74,.49,.42)
HAIR=(.80,.78,.93); HAIR_ROOT=(.47,.43,.64); HAIR_TIP=(.80,.92,1.0)
JACKET=(.075,.082,.125); ORANGE=(.98,.36,.07); CREAM=(.92,.90,.86)
TROUSER=(.11,.115,.15); GLOVE=(.06,.065,.08); CYAN=(.10,.70,1.0); STEEL=(.40,.44,.52)
IRIS_TOP=(.03,.16,.32); IRIS_LOW=(.20,.80,1.0); PUPIL=(.02,.03,.06); LASH=(.07,.05,.10)
BROW=(.42,.38,.55); MOUTH=(.48,.20,.21); BLUSH=(.93,.62,.58); WHITE=(.97,.97,1.0)
HEAD_C=(0.0,.705,-.005); HEAD_R=(.098,.125,.108)

def superellipse(cx,cz,hw,hd,p=2.6,n=16,chest=0.0):
    pts=[]
    for i in range(n):
        t=math.tau*i/n; c,s=math.cos(t),math.sin(t)
        x=hw*math.copysign(abs(c)**(2/p),c); z=hd*math.copysign(abs(s)**(2/p),s)
        if s>0: z+=chest*s**2
        pts.append((cx+x,cz+z))
    return pts

def torso():
    # Seated, slightly reclined racing posture; chest forward, tapered waist, trapezius slope.
    rows=[(.0,.150,.118,0),(.10,.147,.113,0),(.19,.132,.104,0),(.29,.148,.112,.006),
          (.37,.170,.116,.016),(.43,.184,.106,.012),(.475,.135,.086,0),(.505,.075,.064,0)]
    rings=[[(x,y,z) for x,z in superellipse(0,-.03-.07*y,hw,hd,2.6,16,ch)] for y,hw,hd,ch in rows]
    # Rows: 0 hips .. 7 neck. Columns: 16 around, 0 = +x, 4 = front, 8 = -x, 12 = back.
    def jacket(row,col):
        if row>=4 and col in (14,15,0,1,2,13): return ORANGE
        if row>=5 and col in (6,7,8,9,10): return CREAM
        if row==0: return ORANGE
        return JACKET
    loft('jacket',rings,JACKET,'satin',subsurf=1,grid=jacket)
    # Jacket hem: a slightly flared cloth layer over the hips.
    hem=[[(x,y,z) for x,z in superellipse(0,-.03-.07*y,hw,hd,2.4,16)] for y,hw,hd in ((-.005,.166,.13),(.06,.160,.124),(.10,.152,.116))]
    loft('jacket-hem',hem,JACKET,'satin',prepaint=lambda p,n: ORANGE if p.y<.02 else JACKET)
    # Seated pelvis / trousers.
    pelvis=[[(x,y,z) for x,z in superellipse(0,-.02,hw,hd,2.4,14)] for y,hw,hd in ((-.03,.13,.11),(.03,.155,.125),(.08,.15,.12))]
    loft('trouser-seat',pelvis,TROUSER,'matte')

def collar_and_neck():
    sweep('neck',[(0,.46,-.055),(0,.54,-.04),(0,.615,-.02)],[.048,.046,.044],SKIN,'skin',sides=12)
    rows=[(.462,.09,.08),(.515,.077,.07),(.568,.068,.064)]
    rings=[[(x,y,z) for x,z in superellipse(0,-.045,hw,hd,2.2,16)] for y,hw,hd in rows]
    loft('racing-collar',rings,JACKET,'satin',subsurf=1,prepaint=lambda p,n: ORANGE if p.y>.535 else JACKET)
    # Headphones resting around the neck: graphite band behind, cyan cups at the collarbones.
    band=[(.092*math.cos(a),.53+.012*math.sin(a),-.045+.088*math.sin(a)) for a in [math.radians(d) for d in range(-10,-171,-20)]]
    sweep('headphone-band',band,[.011]*len(band),STEEL,'metal',sides=6)
    for s in (-1,1):
        ellipsoid('headphone-cup',(s*.098,.515,.02),(.022,.036,.036),CYAN,'paint',segments=12,rings=7)
        ellipsoid('headphone-cushion',(s*.08,.515,.02),(.012,.032,.032),GLOVE,'matte',segments=10,rings=6)

def arms():
    for s in (-1,1):
        path=[(s*.12,.44,-.065),(s*.175,.43,-.06),(s*.215,.37,.045),(s*.245,.31,.17),(s*.222,.285,.29),(s*.178,.263,.405)]
        sleeve=sweep('sleeve',path,[.056,.059,.055,.05,.045,.04],JACKET,'satin',sides=10)
        # Cream racing stripe along the outer sleeve, orange upper panel matching the shoulders.
        def stripe(p,n,s=s):
            if p.z<.0 and p.y>.40: return ORANGE
            if n.x*s>.55 and n.y>-.2: return CREAM
            return JACKET
        paint(sleeve,stripe,'satin',per_face=True)
        ellipsoid('shoulder-pad',(s*.172,.446,-.06),(.056,.044,.058),ORANGE if s>0 else CREAM,'satin',segments=14,rings=8)
        # Large elbow fold: a soft cloth bunch where the sleeve bends.
        ellipsoid('elbow-fold',(s*.243,.312,.165),(.05,.044,.034),JACKET,'satin',segments=10,rings=6)
        sweep('cuff',[(s*.185,.266,.385),(s*.176,.262,.418)],[.046,.046],ORANGE,'satin',sides=10)
        # Gloved fist closing on the yoke grip, thumb over the top.
        ellipsoid('glove',(s*.168,.272,.455),(.040,.047,.052),GLOVE,'satin',segments=12,rings=8)
        ellipsoid('glove-knuckle',(s*.172,.294,.478),(.034,.016,.022),ORANGE,'satin',segments=10,rings=5)
        ellipsoid('glove-thumb',(s*.148,.312,.462),(.016,.024,.017),GLOVE,'satin',segments=8,rings=5)

def legs():
    for s in (-1,1):
        path=[(s*.085,.05,-.02),(s*.10,.07,.14),(s*.115,.085,.30),(s*.12,.07,.38),(s*.12,-.05,.45),(s*.122,-.24,.52)]
        sweep('trouser-leg',path,[.078,.074,.064,.058,.052,.046],TROUSER,'matte',sides=10)
        ellipsoid('knee-guard',(s*.12,.125,.37),(.042,.026,.04),ORANGE,'satin',segments=10,rings=6)

def head_deform(v):
    """Unit-sphere local (x up=y, z front) -> anime head: tapered V jaw, forward chin,
    slightly flattened face plane, fuller cranium, tiny nose bump."""
    x,y,z=v.x,v.y,v.z
    jaw=min(1,max(0,(.12-y)/1.12))
    x*=1-.46*jaw**1.3
    z*=1-.18*jaw*(1 if z<0 else .25)
    if y<-.55: z+=.20*(-.55-y)*max(0,z)
    if z>.2: z=.2+(z-.2)*.86
    if z<-.1: z*=1.06
    if y>.2: x*=1.02
    # Nose: a soft ridge low on the face centre line.
    nose=max(0,1-((x/.10)**2+((y+.40)/.13)**2))*max(0,z)
    z+=.075*nose
    return Vector((x,y,z))

def head():
    obj=ellipsoid('skin-head',HEAD_C,HEAD_R,SKIN,'skin',segments=26,rings=18,deform=head_deform)
    # Faint warm shading under the jaw keeps the face clean at distance.
    paint(obj,lambda p,n: SKIN_SHADE if p.y<.60 and n.y<-.3 else SKIN,'skin')
    for s in (-1,1):
        ellipsoid('ear',(s*.094,.698,-.018),(.016,.026,.018),SKIN,'skin',segments=8,rings=6)
    return obj

def eyes(face):
    for s in (-1,1):
        cx,cy=s*.041,.694; hw,hh=.0195,.0215
        sclera=[(cx+hw*math.cos(t),cy+(hh*.80 if math.sin(t)>0 else hh)*math.sin(t),.5) for t in [i*math.tau/14 for i in range(14)]]
        decal_fan(face,sclera,lift=.0016,name='eye-white',color=WHITE,surface='skin')
        iris=[(cx-s*.0015+.0128*math.cos(t),cy-.0015+.0172*math.sin(t),.5) for t in [i*math.tau/14 for i in range(14)]]
        decal_fan(face,iris,lift=.0030,name='eye-iris',color=IRIS_LOW,surface='satin',
                  gradient=lambda p,cy=cy: tuple(a+(b-a)*min(1,max(0,(cy+.012-p.y)/.026)) for a,b in zip(IRIS_TOP,IRIS_LOW)))
        pupil=[(cx-s*.0015+.0058*math.cos(t),cy+.0005+.0088*math.sin(t),.5) for t in [i*math.tau/10 for i in range(10)]]
        decal_fan(face,pupil,lift=.0042,name='eye-pupil',color=PUPIL,surface='matte')
        for (dx,dy,r) in ((.0055,.0075,.0042),(-.0045,-.0085,.0022)):
            dot=[(cx+dx+r*math.cos(t),cy+dy+r*math.sin(t),.5) for t in [i*math.tau/8 for i in range(8)]]
            decal_fan(face,dot,lift=.0054,name='eye-catchlight',color=WHITE,surface='emissive')
        # Upper lash line: thick, sweeping to an outer flick; thin lower outer lash.
        ts=[math.pi*(1-i/8) if s>0 else math.pi*i/8 for i in range(9)]
        edge=[(cx+hw*math.cos(a),cy+hh*.80*math.sin(a)) for a in ts]
        lower_edge=[(x,y+.0008,.5) for x,y in edge]+[(cx+s*(hw+.0068),cy+.0028,.5)]
        upper_edge=[(x,y+.0052+.0030*max(0,s*(x-cx)/hw),.5) for x,y in edge]+[(cx+s*(hw+.0074),cy+.0048,.5)]
        decal_band(face,lower_edge,upper_edge,lift=.0048,name='eye-lash',color=LASH)
        lo=[(cx+s*hw*f,cy-hh*math.sqrt(max(0,1-f*f))-.0004,.5) for f in (.25,.55,.85,1.0)]
        hi=[(x,y+.0016,.5) for x,y,_ in lo]
        decal_band(face,lo,hi,lift=.0036,name='eye-lash-lower',color=LASH)
        bl=[(cx-s*.017,cy+.0305,.5),(cx+s*.003,cy+.0352,.5),(cx+s*.022,cy+.0318,.5)]
        bu=[(x,y+.0034-.0012*(i==2),.5) for i,(x,y,_) in enumerate(bl)]
        decal_band(face,bl,bu,lift=.002,name='eyebrow',color=BROW)
        blush=[(s*.055+.0105*math.cos(t),.664+.0052*math.sin(t),.5) for t in [i*math.tau/12 for i in range(12)]]
        decal_fan(face,blush,lift=.0012,name='blush',color=BLUSH,surface='skin')
    ml=[(-.011,.6292,.5),(-.005,.6268,.5),(.005,.6268,.5),(.011,.6292,.5)]
    mu=[(x,y+.0016+.0004*(abs(x)<.006),.5) for x,y,_ in ml]
    decal_band(face,ml,mu,lift=.0015,name='expression-mouth',color=MOUTH)

def lock(name,root,c1,c2,tip,width,thick=.4,steps=8,up=None,root_color=HAIR_ROOT):
    path=bezier(root,c1,c2,tip,steps)
    radii=[width*f for f in (.75,.95,1.0,.92,.78,.58,.34,.06)][:steps]
    if up is None:
        up=tuple(a-b for a,b in zip(root,(HEAD_C[0],HEAD_C[1]+.02,HEAD_C[2])))
    n=len(path)
    def shade(i):
        f=i/(n-1)
        if f<.3: return tuple(a+(b-a)*f/.3 for a,b in zip(root_color,HAIR))
        if f<.6: return HAIR
        return tuple(a+(b-a)*(f-.6)/.4 for a,b in zip(HAIR,HAIR_TIP))
    colors=[shade(i) for i in range(n)]
    return sweep(name,path,radii,HAIR,'hair',sides=6,flatten=thick,up=up,colors=colors)

def hair(face):
    cap_c=(0,.728,-.016); cap_r=(.110,.128,.120)
    def cap_deform(v):
        # Pull the face region inside the skull so only the hair mass remains.
        if v.z>.18 and v.y<.42: return v*.80
        if abs(v.x)>.80 and -.25<v.y<.18 and v.z>-.2: return v*.88
        return v
    cap=ellipsoid('hair-crown',cap_c,cap_r,HAIR,'hair',segments=22,rings=14,deform=cap_deform)
    paint(cap,lambda p,n: tuple(a+(b-a)*min(1,max(0,(p.y-.62)/.20)) for a,b in zip(HAIR_ROOT,HAIR)),'hair')
    # Bangs: layered, alternating lengths, centre lock dips between the eyes.
    for x,tipy,curl in ((-.078,.735,-.012),(-.05,.712,-.006),(-.022,.724,.004),(.006,.700,.0),(.032,.722,.006),(.058,.710,.01),(.082,.738,.014)):
        lock('bang',(x*.55,.842,.03),(x*.9,.84,.12),(x*1.05+curl,.78,.128),(x*1.12+curl,tipy,.112),.030,.38)
    # Face-framing side locks reaching the jaw line.
    for s in (-1,1):
        lock('side-lock',(s*.08,.80,.02),(s*.112,.75,.07),(s*.108,.66,.07),(s*.088,.592,.052),.027,.45)
        lock('side-lock',(s*.095,.79,-.02),(s*.122,.72,.01),(s*.118,.64,.0),(s*.105,.585,-.01),.025,.45)
    # Back layer: locks fan down to the nape and flick outward.
    for i in range(8):
        a=math.radians(116+i*18.3); sa,ca=math.sin(a),math.cos(a)
        root=(sa*.06,.845,-.016+ca*.06); c1=(sa*.13,.80,-.016+ca*.136)
        c2=(sa*.14,.68,-.016+ca*.142); tip=(sa*.158,.592-.022*(i%2),-.016+ca*.152)
        lock('back-lock',root,c1,c2,tip,.046,.40)
    # Wind-swept high ponytail: the chase-camera signature.
    tie=(0,.80,-.128)
    for dx,dy,w in ((-.012,.0,.05),(-.004,-.03,.056),(.007,.012,.05),(.014,-.045,.044),(.0,-.068,.04)):
        lock('ponytail',tie,(dx*.5,.83+dy*.3,-.21),(dx*1.6,.78+dy,-.29),(dx*2.4,.66+dy*1.4,-.335),w,.6,steps=8,up=(dx*4,1,0))
    ellipsoid('hair-tie',(0,.80,-.126),(.026,.026,.02),CYAN,'paint',segments=10,rings=6)
    # Ahoge: one defiant standing lock, readable in silhouette.
    lock('ahoge',(0,.85,.0),(.005,.93,.03),(.02,.965,-.03),(.008,.94,-.07),.016,.5,up=(1,0,0))

def back_emblem(jacket):
    # Original "volt pick" bolt: orange outline under a cream bolt, readable from behind.
    bolt=[(-.020,.465),(.048,.465),(.010,.395),(.050,.395),(-.040,.262),(-.004,.358),(-.044,.358)]
    def scaled(f,dz):
        cx,cy=0,.37
        return [(cx+(x-cx)*f,cy+(y-cy)*f,-1.0) for x,y in bolt]
    edge=project_onto(jacket,[scaled(1.22,0)],direction=(0,0,1),lift=.014,name='back-emblem-edge',color=ORANGE,surface='matte')
    mark=project_onto(jacket,[scaled(1.0,0)],direction=(0,0,1),lift=.020,name='back-emblem',color=CREAM,surface='matte')
    shade(edge,False);shade(mark,False)

def build_driver(index=0):
    from racer_style import DRIVERS
    style=DRIVERS[index]
    global SKIN,SKIN_SHADE,HAIR,HAIR_ROOT,HAIR_TIP,JACKET,ORANGE,BROW
    SKIN=style['skin']; SKIN_SHADE=tuple(v*.8 for v in SKIN)
    HAIR=style['hair']; HAIR_ROOT=tuple(v*.55 for v in HAIR)
    HAIR_TIP=style['highlight']; BROW=HAIR_ROOT
    JACKET=style['coat']; ORANGE=style['accent']
    torso(); collar_and_neck(); arms(); legs()
    face=head(); bpy.context.view_layer.update(); eyes(face)
    from racer_hair import hairstyle, emblem
    hairstyle(index)
    jacket=next(o for o in bpy.context.scene.objects if o.name.startswith('VIS_jacket') and not o.name.startswith('VIS_jacket-hem'))
    bpy.context.view_layer.update(); emblem(jacket,index,CREAM,ORANGE)

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    preview=Path(args[args.index('--preview')+1]) if '--preview' in args else None
    for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
    mat=bpy.data.materials.get('Surface') or bpy.data.materials.new('Surface'); mat.use_nodes=True
    nodes=mat.node_tree.nodes
    vc=next((n for n in nodes if n.type=='VERTEX_COLOR'),None) or nodes.new('ShaderNodeVertexColor')
    vc.layer_name='Color'; mat.node_tree.links.new(vc.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
    scene=bpy.data.scenes.new('Riff Racers - kira-volt'); bpy.context.window.scene=scene
    for other in list(bpy.data.scenes):
        if other!=scene: bpy.data.scenes.remove(other)
    scene.collection.children.link(bpy.data.collections.new('VIS_kira-volt'))
    scene['asset']='kira-volt'; scene['origin_mode']='ground'
    scene['provenance']='Original project geometry (tools/blender/benchmark_driver.py); CC0-1.0'
    scene['collision']='None; visual driver parented to the kart'
    scene['benchmark']='Historical 2026-10-03 benchmark; superseded by docs/art-style.md'
    scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1
    scene.world=bpy.data.worlds.new('kira-volt world'); scene.render.engine='BLENDER_WORKBENCH'
    build_driver()
    from anime_style import VERSION
    from anime_polish import export
    for o in scene.objects: o['anime_style']=VERSION
    scene['anime_style']=VERSION; scene['anime_geometry']=6
    objects=list(scene.objects)
    print('BENCHMARK_ASSET kira-volt',json.dumps({'objects':len(objects),'triangles':triangles(objects)}))
    bpy.data.libraries.write(str(authoring_path('drivers','kira-volt')),{scene},fake_user=True)
    export(scene,'drivers','kira-volt',root=authoring_root())
    if preview: render_views(scene,preview)

def render_views(scene,out):
    out.mkdir(parents=True,exist_ok=True)
    # Seat the driver in the benchmark kart for review (not saved).
    with bpy.data.libraries.load(str(ROOT/'assets/blender/karts/riff-runner.blend'),link=False) as (src,dst):
        dst.objects=list(src.objects)
    seat=Vector(point((0,.66,-.12)))
    for o in scene.objects: o.location=seat
    for o in dst.objects:
        if o: scene.collection.objects.link(o)
    scene.render.resolution_x=900; scene.render.resolution_y=900
    sh=scene.display.shading; sh.light='STUDIO'; sh.color_type='VERTEX'; sh.show_cavity=False
    sh.background_type='WORLD'; scene.world.color=(.05,.055,.09)
    cam=bpy.data.objects.new('ReviewCamera',bpy.data.cameras.new('ReviewCamera')); scene.collection.objects.link(cam)
    scene.camera=cam
    views={'portrait':((.42,-.95,1.42),(0,.1,1.34),70),'front34':((1.4,-1.9,1.5),(0,0,1.0),55),
           'back34':((-1.2,1.9,1.7),(0,0,1.05),55),'chase':((0,7.2,3.9),(0,0,.8),110),'side':((2.3,0,1.1),(0,0,1.0),55)}
    for name,(eye,target,lens) in views.items():
        cam.location=Vector(eye); cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens; scene.render.filepath=str(out/(name+'.png')); bpy.ops.render.render(write_still=True)

if __name__=='__main__': main()
