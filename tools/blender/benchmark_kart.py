"""Riff Runner + shared wheel — historical kart/wheel reconstruction (2026-10-03).

SUPERSEDED for Riff Runner (2026-10-07): its master is hand-authored through Blender MCP (see
docs/riff-runner-premium-rebuild.md). Do not run this recipe against assets/blender/karts/riff-runner.blend.


Background Blender only:
  blender --background --factory-startup --python-exit-code 1 \
      --python tools/blender/benchmark_kart.py [-- --preview build/art-pass/kart]
Replaces assets/blender/karts/{riff-runner,kart-wheel}.blend (backup in
build/art-pass/before.tar.gz) and exports assets/processed/karts/*.glb.
Runtime anchors are unchanged: seat (0,.66,-.12), wheels (+-.68,.33,+-.61), wheel
radius .33 / width .28, steering yoke (0,.93,.34). Game metres, Y-up / +Z-front;
one Surface material; COLOR_0 alpha surface codes (see anime_forms.SURFACE).
"""
from asset_safety import authoring_path,authoring_root
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/blender'))
from anime_forms import (loft, section, sweep, bezier, ellipsoid, build, paint,
                         project_onto, strip, triangles)
from metal_kit_geometry import point

# Shared component palette; bodykit palettes are in racer_style.py.
ORANGE=(.40,.12,.88); ORANGE_DEEP=(.62,.15,.035); GRAPHITE=(.07,.075,.095)
CARBON=(.035,.04,.052); CREAM=(.90,.89,.86); STEEL=(.36,.40,.47); CHROME=(.68,.72,.80)
AMBER=(1,.55,.12); TAIL=(1,.16,.08); HEAD=(1,.88,.66)
RUBBER=(.032,.034,.042); SIDEWALL=(.06,.062,.072); GUNMETAL=(.30,.33,.39)
WHEELS=[(-.68,.33,.61),(.68,.33,.61),(-.68,.33,-.61),(.68,.33,-.61)]

def shell_profile(hw_b,hw_t,yb,yt,rb,rt,n=3,cx=0.0):
    """Closed ring (x,y): rounded bottom corners at half-width hw_b, rounded top corners
    at hw_t. rb<=hw_b, rt<=hw_t keep it free of self-intersection."""
    rb=min(rb,hw_b*.95,(yt-yb)*.45); rt=min(rt,hw_t*.95,(yt-yb)*.5)
    pts=[]
    for cxr,cyr,r,a0 in ((hw_b-rb,yb+rb,rb,-90),(hw_t-rt,yt-rt,rt,0),(-hw_t+rt,yt-rt,rt,90),(-hw_b+rb,yb+rb,rb,180)):
        for k in range(n+1):
            a=math.radians(a0+90*k/n); pts.append((cx+cxr+r*math.cos(a),cyr+r*math.sin(a)))
    return pts

def ring(z,hw_b,hw_t,yb,yt,rb,rt,cx=0.0,n=3):
    return section(z,shell_profile(hw_b,hw_t,yb,yt,rb,rt,n,cx))

def suspension():
    for x,y,z in WHEELS:
        s=1 if x>0 else -1
        for dy,ry in ((.07,.27),(-.06,.17)):
            for dz in (.10,-.10):
                sweep('wishbone',[(s*.32,ry,z+dz),(x-s*.17,y+dy,z)],[.016,.014],STEEL,'metal',sides=5)
        sweep('hub-carrier',[(x-s*.20,y,z),(x-s*.135,y,z)],[.05,.045],GRAPHITE,'paint',sides=8)

def box(name,c,size,color,surface):
    x,y,z=c; w,h,d=(v/2 for v in size)
    v=[point((x+a*w,y+b*h,z+e*d)) for a,b,e in [(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1),(-1,1,-1),(1,1,-1),(1,1,1),(-1,1,1)]]
    return build(name,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],color,surface,smooth=False)

def floor_and_diffuser():
    rows=[(1.0,.24,.20,.055,.10,.02,.02),(.70,.34,.32,.05,.10,.02,.02),(-.70,.34,.32,.05,.10,.02,.02),(-.96,.30,.28,.07,.12,.02,.02)]
    loft('floor',[ring(*r) for r in rows],CARBON,'matte')
    for x in (-.22,-.075,.075,.22):
        build('diffuser-fin',[point(p) for p in [(x-.011,.09,-.80),(x+.011,.09,-.80),(x+.011,.09,-1.02),(x-.011,.09,-1.02),
              (x-.011,.13,-.80),(x+.011,.13,-.80),(x+.011,.24,-1.02),(x-.011,.24,-1.02)]],
              [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],GRAPHITE,'paint',smooth=False)
    box('tail-light',(0,.33,-.968),(.30,.05,.03),TAIL,'emissive')

def cockpit():
    rim=[(.29*math.sin(a),.50,.06+.35*math.cos(a)) for a in [i*math.tau/16 for i in range(16)]]
    sweep('cockpit-rim',rim+[rim[0]],[.03]*17,GRAPHITE,'paint',sides=6)
    cowl=[(.50,.16,.10,.44,.60,.05,.08),(.37,.21,.15,.43,.66,.06,.11),(.24,.19,.14,.45,.60,.05,.10)]
    loft('dash-cowl',[ring(*r) for r in cowl],ORANGE,'paint',subsurf=1,prepaint=lambda p,n: GRAPHITE if p.z<.30 else ORANGE)
    back=[(-.25,.20,.17,.57,.88,.05,.08),(-.32,.21,.18,.57,.90,.05,.09),(-.37,.19,.16,.59,.85,.05,.08)]
    loft('seat-shell',[ring(*r) for r in back],GRAPHITE,'paint')
    loft('seat-base',[ring(.08,.18,.17,.55,.63,.03,.03),ring(-.28,.19,.18,.55,.64,.03,.03)],CARBON,'matte')
    for s in (-1,1):
        loft('seat-bolster',[ring(-.10,.04,.035,.60,.74,.015,.03,cx=s*.20),ring(-.30,.05,.04,.60,.86,.02,.035,cx=s*.205)],GRAPHITE,'paint')
    sweep('steering-column',[(0,.60,.47),(0,.78,.42),(0,.90,.365)],[.028,.026,.024],STEEL,'metal',sides=8)
    yoke=[]
    for i in range(16):
        a=i*math.tau/16; xx=.165*math.cos(a); yy=.095*math.sin(a)
        yoke.append((xx,.93+yy*.94,.34-yy*.34))
    sweep('steering-yoke',yoke+[yoke[0]],[.02]*17,GRAPHITE,'paint',sides=6)
    for s in (-1,1): sweep('yoke-grip',[(s*.168,.875,.358),(s*.168,.985,.318)],[.028,.028],CARBON,'matte',sides=8)
    sweep('yoke-hub',[(0,.928,.355),(0,.94,.335)],[.042,.042],ORANGE,'paint',sides=12)

def build_kart():
    from racer_bodykits import build_kart as build_roster_kart
    build_roster_kart(0)

def revolve(name,profile,segments,color,surface,prepaint=None):
    """Revolve a CLOSED (axial x, radius r) polygon around the x axis -> manifold ring."""
    count=len(profile)
    rings=[[(x,r*math.cos(t),r*math.sin(t)) for x,r in profile] for t in [i*math.tau/segments for i in range(segments)]]
    verts=[point(p) for rg in rings for p in rg]
    faces=[(j*count+i,j*count+(i+1)%count,((j+1)%segments)*count+(i+1)%count,((j+1)%segments)*count+i)
           for j in range(segments) for i in range(count)]
    return build(name,verts,faces,color,surface,True,prepaint=prepaint)

def build_wheel():
    # Rounded performance tyre, one closed revolved section (rotation reads via spokes).
    tyre=[(-.12,.205),(-.14,.232),(-.142,.29),(-.128,.318),(-.098,.33),(.098,.33),(.128,.318),(.142,.29),(.14,.232),(.12,.205)]
    revolve('radiused-tyre',tyre,20,RUBBER,'matte',prepaint=lambda p,n: SIDEWALL if abs(n.x)>.6 else RUBBER)
    for s in (-1,1):
        # Dished gunmetal rim with chrome lip, five spokes, cream hub (both faces; wheels are mirrored).
        revolve('rim-dish',[(s*.07,.03),(s*.07,.15),(s*.112,.196),(s*.126,.214),(s*.104,.214),(s*.054,.15),(s*.054,.03)],14,GUNMETAL,'metal',
                prepaint=lambda p,n: CHROME if math.hypot(p.y,p.z)>.19 else GUNMETAL)
        for k in range(5):
            a=k*math.tau/5; c,sn=math.cos(a),math.sin(a)
            sweep('rim-spoke',[(s*.085,.045*c,.045*sn),(s*.112,.185*c,.185*sn)],[.032,.023],CHROME,'metal',sides=4,flatten=.7,up=(1,0,0))
        revolve('hub-cap',[(s*.075,.006),(s*.075,.048),(s*.108,.04),(s*.114,.006)],10,CREAM,'matte')

def new_scene(asset,origin):
    mat=bpy.data.materials.get('Surface') or bpy.data.materials.new('Surface');mat.use_nodes=True
    nodes=mat.node_tree.nodes
    vc=next((n for n in nodes if n.type=='VERTEX_COLOR'),None) or nodes.new('ShaderNodeVertexColor')
    vc.layer_name='Color';mat.node_tree.links.new(vc.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
    scene=bpy.data.scenes.new('Riff Racers - '+asset); bpy.context.window.scene=scene
    scene.collection.children.link(bpy.data.collections.new('VIS_'+asset))
    scene['asset']=asset; scene['origin_mode']=origin
    scene['provenance']='Original project geometry (tools/blender/benchmark_kart.py); CC0-1.0'
    scene['collision']='Existing kinematic sphere in game/core/kart/kart.collisionobject; visual only'
    scene['benchmark']='Historical 2026-10-03 benchmark; superseded by docs/art-style.md'
    scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1
    scene.world=bpy.data.worlds.new(asset+' world'); scene.render.engine='BLENDER_WORKBENCH'
    return scene

def finish(scene,category,asset):
    from anime_style import VERSION
    from anime_polish import export
    for o in scene.objects: o['anime_style']=VERSION
    scene['anime_style']=VERSION; scene['anime_geometry']=6
    objects=list(scene.objects)
    print('BENCHMARK_ASSET',asset,json.dumps({'objects':len(objects),'triangles':triangles(objects)}))
    bpy.data.libraries.write(str(authoring_path(category,asset)),{scene},fake_user=True)
    export(scene,category,asset,root=authoring_root())

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    preview=Path(args[args.index('--preview')+1]) if '--preview' in args else None
    for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
    mat=bpy.data.materials.get('Surface') or bpy.data.materials.new('Surface'); mat.use_nodes=True
    nodes=mat.node_tree.nodes
    vc=next((n for n in nodes if n.type=='VERTEX_COLOR'),None) or nodes.new('ShaderNodeVertexColor')
    vc.layer_name='Color'; mat.node_tree.links.new(vc.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
    wheel_scene=new_scene('kart-wheel','pivot'); build_wheel(); finish(wheel_scene,'karts','kart-wheel')
    kart_scene=new_scene('riff-runner','ground'); build_kart(); finish(kart_scene,'karts','riff-runner')
    for other in list(bpy.data.scenes):
        if other not in (wheel_scene,kart_scene): bpy.data.scenes.remove(other)
    if preview: render_views(kart_scene,wheel_scene,preview)

def render_views(scene,wheel_scene,out):
    """Review only (not saved): wheels attached, Workbench vertex color + silhouettes."""
    bpy.context.window.scene=scene
    wheel_objs=list(wheel_scene.objects)
    for x,y,z in WHEELS:
        for o in wheel_objs:
            c=o.copy(); scene.collection.objects.link(c); c.location=point((x,y,z))
    out.mkdir(parents=True,exist_ok=True)
    scene.render.resolution_x=900; scene.render.resolution_y=620
    shading=scene.display.shading
    shading.light='STUDIO'; shading.color_type='VERTEX'; shading.show_cavity=True
    shading.background_type='WORLD'; scene.world.color=(.05,.055,.09)
    cam=bpy.data.objects.new('ReviewCamera',bpy.data.cameras.new('ReviewCamera')); scene.collection.objects.link(cam)
    scene.camera=cam
    target=Vector((0,0,.45))
    # Blender coordinates: game +Z (front) is Blender -Y.
    views={'front34':(2.6,-3.4,1.5),'rear34':(-2.4,3.6,2.0),'side':(4.4,0,.7),'rear':(0,5.2,1.6),
           'chase':(0,7.2,3.9)}
    for name,eye in views.items():
        cam.location=Vector(eye); cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=95 if name=='chase' else 60
        scene.render.filepath=str(out/(name+'.png')); bpy.ops.render.render(write_still=True)
    shading.light='FLAT'; shading.color_type='SINGLE'; shading.single_color=(0,0,0); shading.show_cavity=False
    scene.world.color=(1,1,1)
    for name in ('side','rear','front34'):
        eye=views[name]; cam.location=Vector(eye); cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=60; scene.render.filepath=str(out/('silhouette-'+name+'.png')); bpy.ops.render.render(write_still=True)

if __name__=='__main__': main()
