"""Mika's ponytail and hair must not intersect the Pulsefire GT-1 seat in the baked seated pose.

Background Blender, --python-exit-code 1. Reads the published sources only.
"""
import bpy,sys,json,argparse
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools/blender'))
from validate_roster_assembly import meshes,tree,kart_seat
from validate_mika_clips import tree_of
from metal_kit_geometry import point


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=ROOT/'build/evidence/mika-refinement-v2/hair-clearance.json')
    parser.add_argument('--kart',default='pulsefire-gt-1')
    parser.add_argument('--seat',nargs=3,type=float,help='authored seat for an unregistered candidate kart')
    options=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    position=kart_seat(options.kart,options.seat)
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/blender/drivers/mika-blaze.blend'))
    scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
    action=bpy.data.actions[scene.get('export_action','Drive_Seated')]
    rig.animation_data_create();rig.animation_data.action=action
    if action.slots:rig.animation_data.action_slot=action.slots[0]
    scene.frame_set(scene.get('export_frame',1));bpy.context.view_layer.update()
    driver=list(scene.objects);kart=meshes('karts',options.kart)
    deps=bpy.context.evaluated_depsgraph_get()
    hair=[o for o in driver if o.get('asset_part')=='hair'];seat=[o for o in kart if 'seat' in o.name]
    seated=Matrix.Translation(point(position))
    hits=[]
    for lock in hair:
        for part in seat:
            count=len(tree_of([lock],deps,seated).overlap(tree([part])))
            if count:hits.append(dict(hair=lock.name,seat=part.name,intersections=count))
    out=(ROOT/options.output).resolve();out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(kart=options.kart,seat=position,hair_objects=len(hair),intersections=hits,seat_parts=[o.name for o in seat]),indent=2)+'\n')
    print('HAIR_SEAT_CLEARANCE',json.dumps(hits));assert not hits


if __name__=='__main__':main()
