"""Skinned Defold export for Mika Blaze.

Defold (1.13.2) wants the mesh and every clip in separate files: one animation id per animation file, taken
from the file name, and a clip with a single key or zero duration is ignored (the model falls back to its rest
pose). So this writes
  assets/processed/drivers/mika-blaze.glb                      skinned mesh in the rig's rest pose, no animation
  assets/processed/drivers/mika-blaze-animations/<clip>.glb    armature plus one baked action each
The mesh keeps the project's `Surface` / `COLOR_0` contract (alpha = surface response, never opacity).
"""
import bpy
import json
import re
from contextlib import contextmanager
from asset_safety import validate_export_objects, runtime_path
from pathlib import Path
from mika_clips import CLIPS

ROOT=Path(__file__).resolve().parents[2]
MESH_PATH='assets/processed/drivers/mika-blaze.glb'
CLIP_DIR='assets/processed/drivers/mika-blaze-animations'


def scene_clips(scene):
    """The asset declares its animation states; the Mika list is a legacy default."""
    names=scene.get('clips',CLIPS)
    if isinstance(names,str):names=json.loads(names)
    if not names or len(set(names))!=len(names) or any(not isinstance(n,str) or not re.fullmatch(r'[A-Za-z0-9_-]+',n) for n in names):
        raise ValueError('Declare unique, filename-safe animation clip names')
    return list(names)


@contextmanager
def rig_state(scene,rig):
    original=bpy.context.window.scene;frame=scene.frame_current
    had_animation=rig.animation_data is not None
    action=rig.animation_data.action if had_animation else None
    slot=rig.animation_data.action_slot if had_animation else None
    pose=rig.data.pose_position
    try:
        yield
    finally:
        if had_animation:
            rig.animation_data.action=action
            if slot:rig.animation_data.action_slot=slot
        else:rig.animation_data_clear()
        rig.data.pose_position=pose
        bpy.context.window.scene=scene;scene.frame_set(frame)
        bpy.context.window.scene=original


def _export(path,**options):
    supported=set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    base=dict(filepath=str(path),export_format='GLB',use_selection=True,use_active_scene=True,export_yup=True,
              export_apply=False,export_def_bones=False,export_draco_mesh_compression_enable=False)
    base.update(options)
    missing=sorted(k for k in base if k not in supported)
    assert not missing,('glTF exporter options unavailable in this Blender',missing)
    bpy.ops.export_scene.gltf(**base)


def export_mesh(scene,out):
    """One joined skinned mesh (vertex groups and armature modifier kept) plus the skeleton, no actions."""
    original=bpy.context.window.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
    validate_export_objects(scene.objects,skinned=True)
    temp=bpy.data.scenes.new('Mika skinned export')
    copies=[]
    state=rig_state(scene,rig);state.__enter__()
    try:
        bpy.context.window.scene=temp
        rig.animation_data_create();rig.animation_data.action=None;rig.data.pose_position='REST'
        for obj in scene.objects:
            if obj.type!='MESH' or obj.name.startswith('COL_') or obj.hide_render:continue
            copy=obj.copy();copy.data=obj.data.copy();temp.collection.objects.link(copy);copies.append(copy)
        temp.collection.objects.link(rig)
        # Bake intentional contour/LOD modifiers on independent weighted copies.
        # Disable deformation while applying them, retaining the armature binding.
        for copy in copies:
            bpy.ops.object.select_all(action='DESELECT');copy.select_set(True)
            bpy.context.view_layer.objects.active=copy
            armatures=[m for m in copy.modifiers if m.type=='ARMATURE']
            for m in armatures:m.show_viewport=False
            for m in list(copy.modifiers):
                if m.type=='SUBSURF' and m.levels!=m.render_levels:
                    raise ValueError('Subdivision quality differs between export and render')
                if m.type!='ARMATURE':bpy.ops.object.modifier_apply(modifier=m.name)
            for m in armatures:m.show_viewport=True
        bpy.ops.object.select_all(action='DESELECT')
        for copy in copies:copy.select_set(True)
        bpy.context.view_layer.objects.active=copies[0];bpy.ops.object.join()
        body=bpy.context.object;body.name='Surface';body.data.materials.clear()
        mat=bpy.data.materials.get('Surface') or bpy.data.materials.new('Surface')
        body.data.materials.append(mat)
        for polygon in body.data.polygons:polygon.material_index=0
        rig.animation_data_create();rig.animation_data.action=None
        bpy.ops.object.select_all(action='DESELECT');body.select_set(True);rig.select_set(True)
        bpy.context.view_layer.objects.active=body
        out.parent.mkdir(parents=True,exist_ok=True)
        _export(out,export_materials='EXPORT',export_vertex_color='NAME',export_vertex_color_name='Color',
                export_skins=True,export_animations=False)
    finally:
        bpy.context.window.scene=original
        for obj in list(temp.objects):
            if obj is rig:temp.collection.objects.unlink(rig);continue
            mesh=obj.data;bpy.data.objects.remove(obj,do_unlink=True)
            if mesh.users==0:bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(temp)
        state.__exit__(None,None,None)


def export_clips(scene,out_dir):
    """Armature-only GLB per clip with every frame baked (the action's own range, scene fps)."""
    original=bpy.context.window.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
    out_dir.mkdir(parents=True,exist_ok=True);written={}
    state=rig_state(scene,rig);state.__enter__()
    try:
        bpy.context.window.scene=scene
        for name in scene_clips(scene):
            action=bpy.data.actions[name]
            assert len(set(int(k.co[0]) for layer in action.layers for strip in layer.strips for bag in strip.channelbags
                           for f in bag.fcurves for k in f.keyframe_points))>=2,(name,'Defold ignores clips with fewer than two keys')
            rig.animation_data_create();rig.animation_data.action=action
            if action.slots:rig.animation_data.action_slot=action.slots[0]
            bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
            path=out_dir/(name+'.glb')
            _export(path,export_skins=True,export_animations=True,export_animation_mode='ACTIVE_ACTIONS',
                    export_force_sampling=True,export_frame_range=False,export_optimize_animation_size=False)
            written[name]=path
    finally:
        state.__exit__(None,None,None)
    return written


def export(scene,root=ROOT,mesh_path=MESH_PATH,clip_dir=CLIP_DIR):
    mesh=runtime_path(root/mesh_path,scene.get('lod_level',0))
    # Clip paths are separate from mesh LOD identity, but can never enter masters.
    for name in scene_clips(scene):runtime_path(root/clip_dir/(name+'.glb'))
    export_mesh(scene,mesh)
    clips=export_clips(scene,root/clip_dir)
    return dict(mesh=mesh,clips=clips)
