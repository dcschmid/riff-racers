"""Non-destructive approved-source exporter, invoked through MCP or background Blender.

Loads copies from approved working files; leaves existing interactive scenes intact.
Outputs keep existing names, dimensions/pivots and the Surface/COLOR_0 contract.
"""
import bpy, sys, json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/blender'))
from anime_style import polish_surface, ellipsoid, color_surface, VERSION


def polish(category,name):
    """Compatibility entry: load the authored master without reconstruction or saving."""
    source=ROOT/f'assets/blender/{category}/{name}.blend'
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):dst.scenes=list(src.scenes)
    scene=next(s for s in dst.scenes if s.get('asset')==name)
    bpy.context.window.scene=scene
    return scene


def export(scene,category,name,root=ROOT):
    """Export evaluated copies, preserving the authored master and rig/UV data."""
    from asset_safety import validate_export_objects, runtime_path
    runtime_path(Path(root)/f'assets/processed/{category}/{name}.glb',scene.get('lod_level',0))
    if any(o.type=='ARMATURE' for o in scene.objects) and ('skinned' in scene.get('runtime_export','') or scene.get('clips')):
        import mika_export
        return mika_export.export(scene,root,mesh_path=f'assets/processed/{category}/{name}.glb',
                                  clip_dir=f'assets/processed/{category}/{name}-animations')
    validate_export_objects(scene.objects,posed=bool(scene.get('export_action')))
    from posed_meshes import copies,discard
    original=bpy.context.window.scene; temp=bpy.data.scenes.new('Runtime export '+name)
    objects=[]
    out=Path(root)/f'assets/processed/{category}/{name}.glb'
    try:
        objects=copies(scene);bpy.context.window.scene=temp
        for obj in objects:temp.collection.objects.link(obj)
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objects:obj.select_set(True)
        bpy.context.view_layer.objects.active=objects[0];bpy.ops.object.join()
        obj=bpy.context.object;obj.name='Surface'
        # Surface is an explicit palette binding, not an implicit material bake.
        obj.data.materials.clear()
        mat=bpy.data.materials.get('Surface') or bpy.data.materials.new('Surface')
        obj.data.materials.append(mat)
        for p in obj.data.polygons:p.material_index=0
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
        out.parent.mkdir(parents=True,exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,use_active_scene=True,
            export_materials='EXPORT',export_vertex_color='NAME',export_vertex_color_name='Color',export_yup=True,
            export_animations=False,export_skins=False,export_apply=False,export_draco_mesh_compression_enable=False)
    finally:
        bpy.context.window.scene=original
        discard(list(temp.objects));bpy.data.scenes.remove(temp)
    from validation.art_quality import inspect
    print('EXPORTED',json.dumps(inspect(out,'wheels' if 'wheel' in name else category,scene.get('lod_level',0))))
    return out


def run(items):
    for category,name in items:
        scene=polish(category,name);export(scene,category,name)


def export_approved():
    """Re-export annotated working files during the existing full asset build."""
    assert bpy.app.background, 'Full rebuild belongs in isolated background Blender'
    original=bpy.context.scene
    for category in ('metal','drivers','karts'):
        for source in sorted((ROOT/f'assets/blender/{category}').glob('*.blend')):
            with bpy.data.libraries.load(str(source),link=False) as (src,dst):
                dst.scenes=list(src.scenes)
            for scene in dst.scenes:
                if scene.get('asset')==source.stem or scene.get('anime_style')==VERSION:
                    from asset_safety import unchanged_files
                    with unchanged_files([source]): export(scene,category,source.stem)
                bpy.context.window.scene=original
                bpy.data.scenes.remove(scene)
    bpy.data.orphans_purge(do_recursive=True)

if __name__=='__main__':
    names=sys.argv[sys.argv.index('--')+1:]
    run([tuple(n.split('/',1)) for n in names])
