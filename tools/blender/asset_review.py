"""Read-only source review and scratch export/import checks; no master cleanup."""
import bpy
import bmesh
import json
from pathlib import Path
from mathutils import Vector
from asset_safety import ROOT, unchanged_files
from validation.art_quality import inspect, check_lods, check_driver_clips


def stats(objects):
    objects=list(objects)
    bone_helpers={b.custom_shape for o in objects if o.type=='ARMATURE' for b in o.pose.bones if b.custom_shape}
    meshes=[o for o in objects if o.type=='MESH' and o not in bone_helpers and not o.name.startswith('COL_') and not o.hide_render]
    bounds=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
    if not bounds: raise ValueError('No visible meshes')
    lo=[min(v[i] for v in bounds) for i in range(3)]; hi=[max(v[i] for v in bounds) for i in range(3)]
    triangles=bad=0
    for obj in meshes:
        obj.data.calc_loop_triangles(); triangles+=len(obj.data.loop_triangles)
        bm=bmesh.new(); bm.from_mesh(obj.data); bad+=sum(not e.is_manifold for e in bm.edges); bm.free()
    return dict(triangles=triangles, bounds=[lo,hi], dimensions=[b-a for a,b in zip(lo,hi)],
                non_manifold_edges=bad, objects=len(meshes),
                materials=sorted({m.name for o in meshes for m in o.data.materials if m}),
                modifiers=[dict(object=o.name,type=m.type) for o in meshes for m in o.modifiers])


def review(item, render=False):
    category,name=item.split('/',1); source=ROOT/f'assets/blender/{item}.blend'
    runtime=ROOT/f'assets/processed/{item}.glb'
    evidence=ROOT/'build/evidence/art-quality'/category/name; evidence.mkdir(parents=True,exist_ok=True)
    protected=[source,runtime]+list(runtime.with_name(name+'-animations').glob('*.glb'))
    with unchanged_files(protected):
        bpy.ops.wm.open_mainfile(filepath=str(source))
        scene=next((s for s in bpy.data.scenes if s.get('asset')==name),bpy.context.scene)
        bpy.context.window.scene=scene; report=stats(scene.objects)
        skinned=any(o.type=='ARMATURE' for o in scene.objects) and bool(scene.get('clips') or 'skinned' in scene.get('runtime_export',''))
        metric_category='wheels' if 'wheel' in name else category
        report['runtime']=inspect(runtime,metric_category,require_rig=skinned)
        from anime_polish import export
        result=export(scene,category,name,root=evidence/'scratch')
        candidate=result['mesh'] if isinstance(result,dict) else result
        report['candidate']=inspect(candidate,metric_category,require_rig=skinned)
        if isinstance(result,dict):
            from mika_export import scene_clips
            required=scene_clips(scene)
            report['clips']={n:inspect(p) for n,p in result['clips'].items()}
            check_driver_clips(candidate,result['clips'],required)
            current={p.stem:p for p in runtime.with_name(name+'-animations').glob('*.glb')}
            check_driver_clips(runtime,current,required)
        expected=report['candidate']['triangles']
        # Compare export with evaluated static geometry / rest skinned geometry.
        from posed_meshes import copies,discard
        detached=copies(scene)
        try:
            evaluated=stats(detached)
            if evaluated['triangles']!=expected: raise ValueError('Export changed evaluated geometry')
            report['evaluated']=evaluated
        finally:discard(detached)
        temp=bpy.data.scenes.new('Read-only round trip');bpy.context.window.scene=temp
        try:
            bpy.ops.import_scene.gltf(filepath=str(candidate))
            rt=stats(temp.objects)
            if rt['triangles']!=expected: raise ValueError('Round trip lost geometry: '+str((rt['triangles'],expected,[(o.name,o.type,o.hide_render) for o in temp.objects])))
            if not skinned:
                for a,b in zip(rt['dimensions'],evaluated['dimensions']):
                    if abs(a-b)>.001: raise ValueError('Round trip changed dimensions')
            report['roundtrip']=rt
        finally:
            bpy.context.window.scene=scene
            for o in list(temp.objects):bpy.data.objects.remove(o,do_unlink=True)
            bpy.data.scenes.remove(temp)
        manifest=source.with_suffix('.lods.json')
        if manifest.exists():report['lods']=check_lods(json.loads(manifest.read_text()))
        if render: render_views(scene,report,evidence)
        (evidence/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('ART_SOURCE_VERIFIED',item,report['candidate']['triangles'],'triangles; master and runtime unchanged')
    return report


def render_views(scene,report,evidence):
    # The process is isolated and never saves the scene.
    scene.render.engine='BLENDER_WORKBENCH';scene.render.resolution_x=900;scene.render.resolution_y=600
    scene.render.resolution_percentage=100;scene.display.shading.color_type='VERTEX'
    camera=bpy.data.objects.new('Review camera',bpy.data.cameras.new('Review camera'))
    scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO'
    lo,hi=report['bounds'];center=Vector([(a+b)/2 for a,b in zip(lo,hi)]);span=max(report['dimensions'])
    for view,offset in [('front',(0,-2,.1)),('side',(2,0,.1)),('rear',(0,2,.1)),('three-quarter',(1.5,-2,1)),('gameplay-distance',(.4,3,.6))]:
        camera.location=center+Vector(offset)*span
        camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale=span*(2 if view=='gameplay-distance' else 1.5)
        scene.render.filepath=str(evidence/(view+'.png'));bpy.ops.render.render(write_still=True)
