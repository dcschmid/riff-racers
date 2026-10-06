"""Opt-in, non-destructive evaluated pose copies shared by export and validation."""
import bpy
from contextlib import contextmanager

@contextmanager
def export_pose(scene):
    original=bpy.context.window.scene;frame=scene.frame_current;states=[]
    bpy.context.window.scene=scene
    try:
        if scene.get('export_action'):
            for obj in scene.objects:
                if obj.type!='ARMATURE':continue
                obj.animation_data_create()
                states.append((obj,obj.animation_data.action,obj.animation_data.action_slot))
                action=next((a for a in bpy.data.actions if a.name.split('.')[0]==scene['export_action']),None)
                assert action,'Missing export action '+scene['export_action']
                obj.animation_data.action=action
                if action.slots:obj.animation_data.action_slot=action.slots[0]
            assert states,'Export pose requires an armature'
            scene.frame_set(scene.get('export_frame',1))
        bpy.context.view_layer.update()
        yield bpy.context.evaluated_depsgraph_get()
    finally:
        for obj,action,slot in states:
            obj.animation_data.action=action
            if slot:obj.animation_data.action_slot=slot
        scene.frame_set(frame);bpy.context.window.scene=original

def copies(scene):
    """Detached static meshes. Caller owns and removes objects and their mesh data."""
    result=[]
    with export_pose(scene) as deps:
        for obj in scene.objects:
            if obj.type!='MESH' or obj.name.startswith('COL_') or obj.hide_render:continue
            # Evaluate bevels/subdivision/normals on copies, without applying any
            # modifier to the master or reducing export subdivision quality.
            for modifier in obj.modifiers:
                if modifier.type=='SUBSURF' and modifier.levels!=modifier.render_levels:
                    raise ValueError('Match viewport/export and render subdivision explicitly: '+obj.name)
            evaluated=obj.evaluated_get(deps)
            mesh=bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=deps)
            copy=bpy.data.objects.new(obj.name,mesh);copy.matrix_world=evaluated.matrix_world.copy()
            for key in obj.keys():copy[key]=obj[key]
            result.append(copy)
    return result

def discard(objects):
    for obj in objects:
        mesh=obj.data;bpy.data.objects.remove(obj,do_unlink=True)
        if mesh.users==0:bpy.data.meshes.remove(mesh)
