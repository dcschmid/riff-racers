"""Pulsefire bucket seat and steering wheel fitted to the existing seated driver anchors."""
import math
import bpy
from anime_forms import loft, ellipsoid, sweep
from hero_forms import tube, profile, box
from benchmark_kart import shell_profile

BLACK=(.034,.030,.048);PAD=(.065,.057,.079);ORANGE=(1,.285,.025)
STEEL=(.40,.42,.50);PURPLE=(.38,.045,.82)


def cockpit():
    rings=[]
    for y,w,z in profile([(.585,.165,-.280),(.70,.198,-.295),(.90,.209,-.315),
                           (1.09,.192,-.335),(1.16,.115,-.342)],40):
        ring=[]
        for k in range(64):
            a=math.tau*k/64
            # Thin curved shell: sides wrap forward, centre stays behind the torso.
            x=w*math.cos(a);zz=z+.052*(x/w)**2+.018*math.sin(a)
            ring.append((x,y,zz))
        rings.append(ring)
    shell=loft('seat-shell',rings,BLACK,'matte');shell['clearance_role']='seat'
    for s in (-1,1):
        tube('seat-bolster',[(s*.193,.615,-.19),(s*.207,.755,-.247),(s*.207,.96,-.281),(s*.14,1.14,-.302)],
             [.025,.027,.026,.022],PAD,'matte',steps=36,sides=24)['clearance_role']='seat'
        tube('seat-orange-piping',[(s*.190,.622,-.160),(s*.219,.756,-.239),(s*.218,.98,-.279),(s*.123,1.15,-.321)],
             [.004]*4,ORANGE,'matte',steps=40,sides=12)['clearance_role']='seat'
    cushion=box('seat-base',(0,.553,-.091),(.355,.036,.355),PAD,'matte',bevel=.013)
    cushion['clearance_role']='seat'
    for y,z in ((.740,-.282),(.890,-.300),(1.035,-.317)):
        obj=ellipsoid('seat-pad',(0,y,z),(.147,.066,.014),PAD,'matte',segments=40,rings=24)
        obj['clearance_role']='seat'
    # Match the existing hand targets, not the old unfinished Pulsefire yoke.
    before=set(bpy.context.scene.objects)
    tube('steering-column',[(0,.60,.46),(0,.77,.407),(0,.932,.347)],[.024,.022,.022],STEEL,'metal',steps=24,sides=24)
    # Closed periodic tube with a correct seam, circular arc tilted towards the driver.
    verts=[];faces=[];from metal_kit_geometry import point
    N=80;C=16
    for i in range(N):
        a=math.tau*i/N
        for j in range(C):
            b=math.tau*j/C;r=.169+.021*math.cos(b)
            xx=r*math.cos(a);dy=r*.62*math.sin(a)
            verts.append(point((xx,.932+dy+.021*math.sin(b)*.32,.337-dy*.36+.021*math.sin(b)*.95)))
    for i in range(N):
        for j in range(C):
            faces.append((i*C+j,i*C+(j+1)%C,((i+1)%N)*C+(j+1)%C,((i+1)%N)*C+j))
    from anime_forms import build
    build('steering-rim',verts,faces,BLACK,'matte')['clearance_role']='steering'
    for s in (-1,1):
        tube('yoke-grip',[(s*.168,.895,.350),(s*.168,.965,.325)],[.027,.027],
             BLACK,'matte',steps=18,sides=24)['clearance_role']='steering'
        tube('yoke-spoke',[(0,.932,.345),(s*.133,.932,.338)],[.016,.014],
             STEEL,'metal',steps=12,sides=16)['clearance_role']='steering'
    tube('yoke-hub',[(0,.932,.357),(0,.932,.323)],[.043,.042],
         BLACK,'matte',steps=6,sides=32)['clearance_role']='steering'
    box('steering-orange-mark',(0,1.033,.302),(.044,.027,.025),ORANGE,'matte',bevel=.007)['clearance_role']='steering'
    for obj in set(bpy.context.scene.objects)-before:
        obj['asset_part']='steering_wheel';obj['clearance_role']=obj.get('clearance_role','technical')
