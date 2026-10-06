"""Smooth closed tyre, broad five-spoke rims, and restrained directional tread."""
import math
import bpy
from anime_forms import build, paint, sweep
from benchmark_kart import revolve
from metal_kit_geometry import point
from hero_forms import box

RUBBER=(.026,.025,.033);SIDEWALL=(.043,.039,.052)
STEEL=(.45,.43,.55);PURPLE=(.15,.07,.27);ORANGE=(1,.285,.025)
HERO_WHEEL_SEGMENTS=72


def build_pulsefire_wheel():
    tire=[(-.123,.207),(-.140,.235),(-.144,.276),(-.136,.309),(-.117,.325),(-.090,.330),
          (.090,.330),(.117,.325),(.136,.309),(.144,.276),(.140,.235),(.123,.207)]
    obj=revolve('pulsefire-tire',tire,HERO_WHEEL_SEGMENTS,RUBBER,'matte')
    paint(obj,lambda p,n: SIDEWALL if abs(n.x)>.60 else RUBBER,'matte')
    obj['asset_part']='tires'
    # Fine grooves are closed shallow dark inserts, visibly directional without blocky lugs.
    for k in range(24):
        a=math.tau*k/24
        verts=[];faces=[]
        for side in (0,1):
            for x,r,da in [(-.088,.3305,-.14),(-.027,.3305,-.045),(.027,.3305,.045),(.088,.3305,.14)]:
                for edge in (-1,1):
                    t=a+da+edge*.007
                    verts.append(point((x,r*math.cos(t),r*math.sin(t))) if side==0 else point((x,(r-.001)*math.cos(t),(r-.001)*math.sin(t))))
        for j in range(3):
            n=j*2;faces.extend([(n,n+1,n+3,n+2),(8+n+2,8+n+3,8+n+1,8+n)])
        faces.extend([(0,8,9,1),(6,7,15,14)])
        for j in range(3):
            n=j*2;faces.extend([(n,n+2,8+n+2,8+n),(n+1,8+n+1,8+n+3,n+3)])
        build('tire-groove',verts,faces,(.009,.009,.013),'matte')['asset_part']='tires'
    for s in (-1,1):
        rim=revolve('rim-lip',[(s*.09,.195),(s*.128,.207),(s*.134,.217),(s*.119,.223),(s*.087,.211)],
                    64,STEEL,'metal');rim['asset_part']='rims'
        for k in range(5):
            a=(k+.5)*math.tau/5
            obj=revolve('hub-lug',[(s*.109,.003),(s*.109,.006),(s*.117,.006),(s*.117,.003)],10,STEEL,'metal')
            for v in obj.data.vertices:
                v.co+=point((0,.063*math.cos(a),.063*math.sin(a)))
            obj['asset_part']='rims'
    # One coherent wheel centre across its width. Two disconnected sets of spokes
    # and caps read as duplicate wheels through the open gaps in a three-quarter view.
    for k in range(5):
        a=math.tau*k/5;c,sn=math.cos(a),math.sin(a)
        pts=[]
        for axial in (-.105,.105):
            for r,off in ((.038,-.022),(.207,-.029),(.207,.020),(.038,.025)):
                pts.append(point((axial,r*c-off*sn,r*sn+off*c)))
        obj=build('rim-spoke',pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],STEEL,'metal')
        mod=obj.modifiers.new('Spoke corner radii','BEVEL');mod.width=.003;mod.segments=5
        bpy.context.view_layer.objects.active=obj;bpy.ops.object.modifier_apply(modifier=mod.name)
        obj['asset_part']='rims'
    sweep('hub-centre',[(-.119,0,0),(.119,0,0)],[.051,.051],ORANGE,'matte',sides=48)['asset_part']='rims'
    bpy.context.scene['quality_status']='pending visual approval'
    bpy.context.scene['wheel_radius_m']=.33
