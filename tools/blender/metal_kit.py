"""Original reusable Iron Chorus festival kit. Create through connected Blender MCP."""
from asset_safety import authoring_path,authoring_root
import bpy
from pathlib import Path
from metal_kit_geometry import *

ROOT=Path(__file__).resolve().parents[2]

def barrier(alternate=False):
    # Fits the existing Bullet wall envelope: 0.5 x 1.5 x segment length.
    box('barrier-body',(0,.7,0),(.5,1.4,4.5),DARK,.045)
    for x in [-.27,.27]:
        box('barrier-panel',(x,.73,0),(.07,.84,3.5),STEEL if alternate else FACE,.025)
        for z in [-1.92,1.92]: box('barrier-rib',(x,.72,z),(.08,1.28,.18),LIGHT)
        for z in [-1.32,-.45,.45,1.32]:
            # Large diagonal inlays, neutral steel; orange reserved for cap ends.
            beam('barrier-slash',(x,.4,z-.22),(x,1.08,z+.22),.055,LIGHT)
    box('barrier-cap',(0,1.445,0),(.56,.09,4.5),STEEL)
    for z in [-1.84,1.84]: box('barrier-hot-end',(0,1.49,z),(.58,.02,.68),ORANGE)
    if alternate:
        for x in [-.31,.31]: box('barrier-reflector',(x,1.05,0),(.035,.16,1.0),WHITE)

def speaker_tower():
    box('tower-plinth',(0,.25,0),(2.8,.5,2.4),STEEL,.08)
    for x in [-.85,.85]: beam('tower-frame',(x,.5,-.3),(x,6.4,-.3),.17,STEEL)
    for i in range(3):
        cabinet(0,1.65+i*1.75,0,2.35,1.5)
        box('tower-strike',(0,2.27+i*1.75,.7),(1.65,.11,.09),ORANGE)
    for x in [-1.05,1.05]: beam('tower-gusset',(x,.3,-.8),(x,1.5,-.3),.12,LIGHT)

def case_stack():
    for i,(x,y,z) in enumerate([(-.7,.58,0),(.7,.58,.12),(.5,1.70,.12)]):
        box('flight-case',(x,y,z),(1.25,1.1,1.05),DARK,.06)
        for h in [-.46,.46]: box('case-rim',(x,y+h,z),(1.28,.12,1.08),LIGHT)
        for sign in [-1,1]: box('case-corner',(x+sign*.56,y,z+.54),(.12,.85,.10),STEEL)
        box('case-latch',(x,y,z+.59),(.25,.23,.08),LIGHT)
    box('case-skid',(0,.04,0),(2.8,.08,1.5),STEEL)

def track_light():
    box('light-foot',(0,.13,0),(1.1,.26,1.15),STEEL,.06)
    beam('light-post',(0,.26,0),(0,5.4,0),.15,STEEL)
    box('light-head',(0,5.2,.22),(.85,1.1,.58),DARK,.07)
    box('amber-lens',(0,5.2,.54),(.62,.82,.08),AMBER)
    beam('light-brace',(0,3.2,-.2),(0,.25,-.45),.08,LIGHT)

def final_arch():
    for x in [-11.2,11.2]:
        upright(x,8.6)
        cabinet(x,2.2,0,1.8,2.1)
        cabinet(x,4.5,0,1.8,2.1)
    girder(22.4,8.2,.8,1.25)
    for x in [-7.5,-3.75,0,3.75,7.5]:
        box('finish-light-housing',(x,8.1,.05),(.95,.65,.85),DARK,.06)
        box('finish-amber-lens',(x,8.1,.51),(.62,.38,.10),AMBER)
    # Three bold rising strikes, original identity rather than lettering/branding.
    for i,x in enumerate([-1.45,0,1.45]):
        beam('iron-chorus-crown',(x-.35,9.1,.48),(x+.35,9.6+i*.25,.48),.13,ORANGE)

FESTIVAL={'metal-barrier-a':lambda:barrier(False),'metal-barrier-b':lambda:barrier(True),
          'speaker-tower':speaker_tower,'equipment-case-stack':case_stack,
          'track-light':track_light,'final-riff-arch':final_arch}

def create(group='festival'):
    builders=FESTIVAL
    if group=='industrial':
        from metal_kit_industrial import INDUSTRIAL
        builders=INDUSTRIAL
    elif group=='circuit_a':
        from metal_kit_circuit_a import CIRCUIT_A
        builders=CIRCUIT_A
    elif group=='circuit_c':
        from metal_kit_circuit_c import CIRCUIT_C
        builders=CIRCUIT_C
    elif group=='circuit_b':
        from metal_kit_circuit_b import CIRCUIT_B
        builders=CIRCUIT_B
    elif group in ('w1_shared','razorline','machine','cathedral','frostfire'):
        import importlib
        builders=getattr(importlib.import_module('metal_kit_'+(group if group=='w1_shared' else 'w1_'+group)),group.upper())
    mat=bpy.data.materials.get('Surface') or bpy.data.materials.new('Surface')
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    vertex=next((n for n in nodes if n.type=='VERTEX_COLOR'),None) or nodes.new('ShaderNodeVertexColor')
    vertex.layer_name='Color'; mat.node_tree.links.new(vertex.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
    (ROOT/'assets/blender/metal').mkdir(parents=True,exist_ok=True)
    made=[]
    for name,builder in builders.items():
        assert not (ROOT/f'assets/blender/metal/{name}.blend').exists(), f'Existing approved asset: {name}'
        scene=bpy.data.scenes.new('Iron Chorus - '+name)
        bpy.context.window.scene=scene
        collection=bpy.data.collections.new('VIS_'+name); scene.collection.children.link(collection)
        scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1
        scene['asset']=name; scene['provenance']='Original project geometry; CC0-1.0'
        scene['front']='Blender -Y; GLB +Z. Metres, ground-centre origin.'
        scene['collision']='Decoration; use existing track wall boxes. Solo gate uses two simple authored boxes.'
        scene.world=bpy.data.worlds.new(name+' world'); scene.world.color=(.075,.085,.12)
        scene.render.engine='BLENDER_WORKBENCH'; scene.display.shading.color_type='VERTEX'
        scene.display.shading.show_cavity=True; scene.display.shading.cavity_type='BOTH'
        builder()
        from anime_style import polish_surface, VERSION
        for obj in scene.objects:polish_surface(obj)
        scene['anime_style']=VERSION
        bpy.context.view_layer.update()
        bpy.data.libraries.write(str(authoring_path('metal',name)),{scene},fake_user=True)
        made.append({'asset':name,'objects':len(scene.objects)})
    print(made)
