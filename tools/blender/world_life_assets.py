"""Original lightweight ambient meshes; create in isolated scenes through Blender MCP."""
from asset_safety import authoring_path,authoring_root
import bpy, math
from pathlib import Path
from metal_kit_geometry import *
ROOT=Path(__file__).resolve().parents[2]


def worker():
    from roster_figures import worker as build_worker
    build_worker()

def crowd(pose):
    from roster_figures import crowd as build_crowd
    build_crowd(pose)

def fan():
    for i in range(4):
        a=i*math.pi/2
        beam('rotor-blade',(.18*math.cos(a),.18*math.sin(a),0),
             (1.12*math.cos(a),1.12*math.sin(a),0),.18,STEEL)
    disk('rotor-hub',0,0,.03,.35,.2,AMBER)

def panel():
    box('screen-frame',(0,2,0),(6.4,4.4,.35),DARK,.12)
    for row in range(3):
        for col in range(6):
            lit=(col+row)%3==0
            box('waveform-cell',((col-2.5)*.92,1+row*.95,.23),(.65,.65,.09),AMBER if lit else (.38,.11,.035))

def sweep():
    box('sweep-head',(0,0,0),(.75,.6,.65),DARK,.06)
    beam('light-baton',(0,0,.4),(0,4.5,1.2),.16,(.9,.7,.4))

def cloud():
    from anime_style import ellipsoid
    for i,(x,y,z) in enumerate([(-.7,0,0),(.5,.5,.1),(0,1.4,-.1)]):
        ellipsoid('smoke-lobe',(x,y,z),1,(.25+i*.018,.29+i*.018,.37+i*.018),
                  (1.1,.65,.85),segments=16,rings=8)

def sparks():
    for i in range(3):
        beam('ambient-spark',((i-1)*.3,0,0),((i-1)*.3+.12,.45+i*.18,0),.045,AMBER,4)

def rig():
    for x in [-6,6]: upright(x,16,1.2)
    girder(12,14.5,1.2,1.3)
    for x in [-4,-2,0,2,4]: box('distant-rig-light',(x,14.8,.8),(.8,.45,.12),AMBER)
    for x in [-6,6]:
        for y in [5,8,11]: cabinet(x,y,0,2,2.1)

def sky():
    # Closed thin screen quad, mapped directly to clip space by the sky shader.
    box('sky-screen',(0,0,0),(2,2,.01),(.1,.13,.2))

BUILDERS={'ambient-worker':worker,'crowd-row-a':lambda:crowd(0),'crowd-row-b':lambda:crowd(1),
 'fan-rotor':fan,'stage-panel':panel,'light-sweep':sweep,'smoke-plume':cloud,
 'ambient-sparks':sparks,'distant-rig':rig,'night-sky':sky}

def create():
    mat=bpy.data.materials.get('Surface') or bpy.data.materials.new('Surface'); mat.use_nodes=True
    nodes=mat.node_tree.nodes
    color=next((n for n in nodes if n.type=='VERTEX_COLOR'),None) or nodes.new('ShaderNodeVertexColor')
    color.layer_name='Color'; mat.node_tree.links.new(color.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
    for name,builder in BUILDERS.items():
        path=ROOT/f'assets/blender/metal/{name}.blend'
        assert not path.exists(),f'Approved source already exists: {name}'
        scene=bpy.data.scenes.new('Iron Chorus Life - '+name); bpy.context.window.scene=scene
        scene.collection.children.link(bpy.data.collections.new('VIS_'+name))
        scene['asset']=name; scene['origin_mode']='ground' if name in ('ambient-worker','crowd-row-a','crowd-row-b','distant-rig') else 'pivot'
        scene['provenance']='Original project geometry; CC0-1.0'; scene['collision']='None; ambient visual only'
        scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1
        scene.world=bpy.data.worlds.new(name+' world'); scene.render.engine='BLENDER_WORKBENCH'
        builder()
        from anime_style import polish_surface, VERSION
        for obj in scene.objects:polish_surface(obj)
        scene['anime_style']=VERSION
        bpy.context.view_layer.update()
        bpy.data.libraries.write(str(authoring_path('metal',name)),{scene},fake_user=True)
        print('CREATED',name,len(scene.objects))
