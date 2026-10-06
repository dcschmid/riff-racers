"""Original Iron Chorus landmarks; static meshes, no prop physics."""
import bpy, math
from pathlib import Path
from mathutils import Matrix

def place_landmarks(track, extra=()):
    """Bake approved authored GLBs into the existing static vertex-color circuit."""
    root=Path(__file__).resolve().parents[2]
    templates={}
    for item in [*track.get('landmarks',[]),*extra]:
        if not item.get('asset'): continue
        if item['asset'] not in templates:
            bpy.ops.import_scene.gltf(filepath=str(root/item['asset']))
            imported=list(bpy.context.selected_objects)
            if len(imported)!=1 or imported[0].type!='MESH': raise ValueError('Static module must have one visual mesh')
            template=imported[0]
            from anime_style import VERSION
            template['anime_style']=VERSION  # Preserve authored normals and surface data.
            colors=template.data.color_attributes.active_color
            if colors is None: raise ValueError('Landmark is missing palette vertex colors')
            if colors.domain!='CORNER' or colors.data_type!='FLOAT_COLOR':
                converted=template.data.color_attributes.new(name='LandmarkColor',type='FLOAT_COLOR',domain='CORNER')
                for i,loop in enumerate(template.data.loops):
                    converted.data[i].color=colors.data[loop.vertex_index if colors.domain=='POINT' else i].color
                template.data.color_attributes.remove(colors); colors=converted
            colors.name='Color'
            for collection in list(template.users_collection): collection.objects.unlink(template)
            templates[item['asset']]=template
        p=item['position']
        scale=item.get('scale',[1,1,1])
        placement=Matrix.Translation((p['x'],-p['z'],p['y'])) @ Matrix.Rotation(item['yaw'],4,'Z') @ Matrix.Diagonal((scale[0],scale[2],scale[1],1))
        pitch=item.get('pitch',0)
        if pitch: placement=placement @ Matrix.Rotation(pitch,4,'X')      # sloped barrier on an elevated run
        obj=templates[item['asset']].copy(); bpy.context.collection.objects.link(obj)
        obj.name=item['id']+'-visual'; obj.matrix_world=placement @ obj.matrix_world

def piston_mouths(track):
    """World centres of piston housing fronts: barrier modules there are replaced by the housing."""
    points,out=track['points'],[]
    for h in track.get('timed_hazards',[]):
        p,q=points[h['node']-1],points[h['node']%len(points)]
        yaw=math.atan2(q['x']-p['x'],q['z']-p['z'])
        edge=p.get('width',track['width'])/2+p.get('shoulder',track['shoulder'])
        out.append((p['x']+math.cos(yaw)*h['side']*edge,p['z']-math.sin(yaw)*h['side']*edge))
    return out

def modular_barriers(track,walls):
    """Place 4.5 m barrier modules along wall pieces; long straights use gently stretched modules."""
    kit=track.get('visual_kit',{})
    if not kit: return False
    mouths=piston_mouths(track); pieces=[]; n=0
    for (x,y,z,w,h,d,yaw,pitch) in walls:
        count=max(1,math.ceil(d/6.75)); length=d/count
        for j in range(count):
            along=(j+.5)*length-d/2
            flat=along*math.cos(pitch) if pitch else along
            px,pz=x+math.sin(yaw)*flat,z+math.cos(yaw)*flat
            n+=1
            if any(math.hypot(px-mx,pz-mz)<3.4 for mx,mz in mouths): continue
            asset=kit['metal-barrier-b' if n%8<2 else 'metal-barrier-a']
            piece={'id':f'barrier_{n}','asset':asset,'position':{'x':px,'y':y-h/2-along*math.sin(pitch) if pitch else y-h/2,'z':pz},
                   'yaw':yaw,'scale':[w/.5,h/1.5,length/4.5]}
            if pitch: piece['pitch']=pitch
            pieces.append(piece)
    place_landmarks({},pieces)
    return True

def concert_props(track,cube,cylinder,beam):
    dark=(.08,.09,.13); steel=(.33,.38,.45); light=(.54,.59,.66)
    orange=(1,.22,.035); amber=(1,.38,.055); cream=(.8,.83,.88)
    warm_white=(1,.84,.62); violet=(.46,.24,1.0); led_off=(.055,.06,.10)
    # The Main Stage is the authored main-stage.glb module placed from track.json landmarks.
    # Gate pedestals ground the elevated Solo structures without decorating its deck.
    for item in track.get('landmarks',[]):
        if item.get('asset','').endswith('/solo-route-gate.glb'):
            p=item['position']; yaw=item['yaw']
            for sign in [-1,1]:
                x=p['x']+math.cos(yaw)*sign*3.15; z=p['z']-math.sin(yaw)*sign*3.15
                cube('solo-gate-pedestal',x,(p['y']-.1)/2,z,.88,p['y']+.1,1.28,steel,yaw)
    # Service halls: readable large masses broken by a setback, sawtooth roof with lit
    # clerestories, framed bays, a loading door, pipes, rooftop plant and stacks.
    for n,hall in enumerate(track.get('skyline_compounds',[])):
        service_hall(n,hall,cube,cylinder,beam,steel,light,amber)
    # Finish marking remains authoritative at gate 1; no developer labels in normal play.
    p=track['points'][0]
    for i in range(12):
        cube('finish-check',0,.03,p['z']-5.5+i,.8,.04,1,cream if i%2 else dark)
    place_landmarks(track)

def service_hall(n,hall,cube,cylinder,beam,steel,light,amber):
    """Service compound; local frame u along the facade, v toward the track (hall['yaw'] faces it)."""
    x,z=hall['x'],hall['z']; span,h,depth=hall['width'],hall['height'],hall['depth']
    yaw=hall.get('yaw',0.0); sn,cs=math.sin(yaw),math.cos(yaw)
    body=(.10,.12,.19); upper=(.125,.145,.225); bay=(.065,.075,.12); door=(.24,.27,.34)
    warm=(1,.70,.38); off=(.07,.08,.13)
    def at(u,v): return x+cs*u+sn*v, z-sn*u+cs*v
    def fbox(name,u,v,y,su,sv,sy,color):
        cx,cz=at(u,v); cube(name,cx,y,cz,su,sy,sv,color,yaw)
    fbox('service-foundation',0,0,.3,span+2,depth+2,.6,steel)
    fbox('service-housing',0,0,h/2,span,depth,h,body)
    fbox('service-upper',span*.12,-depth*.18,h+h*.17,span*.52,depth*.5,h*.34,upper)
    fbox('service-roof',0,0,h+.2,span+.4,depth+.4,.4,(.20,.23,.30))
    for i in range(3):
        u=-span*.36+i*span*.17
        fbox('service-monitor',u,depth*.18,h+.8,span*.14,1.6,.9,(.18,.21,.28))
        lit=(n+i)%3!=1
        fbox('hall-clerestory' if lit else 'hall-roof-glass-off',u,depth*.18+.82,h+.82,span*.12,.06,.55,warm if lit else off)
    bays=4
    for i in range(bays+1):
        fbox('service-frame',-span/2+span*i/bays,depth/2+.15,h/2,.35,.3,h,steel)
    for i in range(bays):
        u=-span/2+span*(i+.5)/bays
        fbox('service-bay',u,depth/2+.06,h*.42,span/bays-.6,.1,h*.62,bay)
        lit=(n*3+i)%4 in (0,2)
        fbox('hall-window-lit' if lit else 'hall-window-off',u,depth/2+.14,h*.82,span/bays*.55,.06,.55,warm if lit else off)
    fbox('service-door',0,depth/2+.12,h*.22,span*.22,.1,h*.44,door)
    for k in range(4):
        fbox('service-door-rib',0,depth/2+.18,h*.06+k*h*.1,span*.22,.05,.08,(.15,.17,.22))
    fbox('service-amber-slot',0,depth/2+.2,h*.48,span*.18,.08,.22,amber)
    for dy in (.55,1.05):
        a=at(-span/2,depth/2+.3); b=at(span/2,depth/2+.3)
        beam('service-catwalk',(a[0],h+dy,a[1]),(b[0],h+dy,b[1]),.05,light)
    for k in range(5):
        a=at(-span/2+span*k/4,depth/2+.3)
        beam('service-catwalk-post',(a[0],h+.4,a[1]),(a[0],h+1.1,a[1]),.04,steel)
    for k in (-.8,.8):
        px,pz=at(span/2+.35,depth*.1+k)
        beam('service-pipe',(px,.6,pz),(px,h+.8,pz),.22,light)
    a=at(span/2+.35,depth*.1-.8); b=at(span/2*.4,depth*.1-.8)
    beam('service-pipe',(a[0],h+.8,a[1]),(b[0],h+.8,b[1]),.22,light)
    ux,uz=at(-span*.25,-depth*.18)
    cube('service-plant',ux,h+h*.34+.7,uz,2.4,1.4,2.0,(.16,.19,.26),yaw)
    cylinder('service-fan',ux,h+h*.34+1.44,uz,.8,.08,(.05,.055,.08),vertices=12)
    for du in [-span*.3,span*.3]:
        sx,sz=at(du,-depth*.15)
        cylinder('service-stack',sx,h+2.4,sz,.85,4.8,steel,vertices=8)
        for band in (.6,2.2):
            cylinder('service-stack-rim',sx,h+band+.9,sz,.95,.18,(.20,.23,.30),vertices=8)
        cylinder('service-stack-rim',sx,h+4.8,sz,1.05,.25,light,vertices=8)
    ax,az=at(-span*.3,-depth*.15)
    cube('aviation-light',ax,h+4.98,az,.28,.14,.28,(1,.16,.08))
