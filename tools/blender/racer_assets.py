"""Original compact arcade bodies and seated drivers, metre Y-up inputs; MCP creation."""
from asset_safety import authoring_path,authoring_root
import bpy
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]

def driver(index):
    from benchmark_driver import build_driver
    return build_driver(index)

def kart(index):
    from racer_bodykits import build_kart
    return build_kart(index)

def wheel():
    from benchmark_kart import build_wheel
    return build_wheel()

DRIVERS=['kira-volt','jax-riot','nova-pulse','miles-groove','ella-rune']
KARTS=['riff-runner','ironclad','static-spark','groove-machine','road-howler']
def create(selected=None):
    if not selected: raise ValueError('Supply explicit category/name assets; no implicit roster reconstruction')
    mat=bpy.data.materials.get('Surface') or bpy.data.materials.new('Surface'); mat.use_nodes=True
    color=next((n for n in mat.node_tree.nodes if n.type=='VERTEX_COLOR'),None) or mat.node_tree.nodes.new('ShaderNodeVertexColor')
    color.layer_name='Color'; mat.node_tree.links.new(color.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    for category,names,builder in [('drivers',DRIVERS,driver),('karts',KARTS+['kart-wheel'],lambda i: kart(i) if i<5 else wheel())]:
        for i,name in enumerate(names):
            if category+'/'+name not in selected:continue
            path=ROOT/f'assets/blender/{category}/{name}.blend'; path.parent.mkdir(parents=True,exist_ok=True)
            assert not path.exists(),f'Preserve approved source {path}'
            scene=bpy.data.scenes.new('Riff Racers - '+name); bpy.context.window.scene=scene
            scene.collection.children.link(bpy.data.collections.new('VIS_'+name))
            scene['asset']=name; scene['origin_mode']='pivot' if name=='kart-wheel' else 'ground'
            scene['provenance']='Original project geometry; CC0-1.0'; scene['collision']='Existing gameplay sphere; driver and wheels visual only'
            scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1
            scene.world=bpy.data.worlds.new(name+' world'); scene.render.engine='BLENDER_WORKBENCH'
            builder(i)
            from anime_style import VERSION
            for obj in scene.objects:obj['anime_style']=VERSION
            scene['anime_style']=VERSION;scene['anime_geometry']=6
            bpy.context.view_layer.update(); bpy.data.libraries.write(str(authoring_path(category,name)),{scene},fake_user=True)
            print('CREATED',name,len(scene.objects))
