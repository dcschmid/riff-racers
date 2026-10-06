"""Mika's clips must not push hair or body through the Pulsefire GT-1.

Background Blender, --python-exit-code 1:
  blender -b --factory-startup --python tools/blender/validate_mika_clips.py -- [--input mika.blend] [--output report.json]
Every clip is sampled (every STRIDE-th frame plus both ends) with the driver translated to the kart seat.
Hair against any kart part and the figure against body, wing and engine parts fail; gloves on the steering
wheel and the back against the seat shell are intentional, so the seat contact is reported, not failed.
"""
import bpy,sys,json,argparse
from pathlib import Path
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools/blender'))
from metal_kit_geometry import point
from validate_roster_assembly import meshes,kart_seat
from mika_clips import CLIPS

STRIDE=3
FIGURE=('trouser-leg','trouser-cuff','sleeve','rolled-cuff','bare-forearm','skin-head','boot','cropped-jacket','crop-top',
        'glove','finger','thumb','skin-thigh','skin-midriff','neck')


def tree_of(objects,deps,matrix):
    vertices=[];faces=[]
    for obj in objects:
        ev=obj.evaluated_get(deps);mesh=ev.to_mesh();off=len(vertices)
        vertices.extend(matrix@ev.matrix_world@v.co for v in mesh.vertices)
        faces.extend(tuple(off+i for i in p.vertices) for p in mesh.polygons);ev.to_mesh_clear()
    return BVHTree.FromPolygons(vertices,faces,all_triangles=False) if faces else None


def static_tree(objects):
    vertices=[];faces=[]
    for obj in objects:
        off=len(vertices);vertices.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        faces.extend(tuple(off+i for i in p.vertices) for p in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces,all_triangles=False)


def hits(a,b):
    return len(a.overlap(b)) if a and b else 0


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,default=ROOT/'assets/blender/drivers/mika-blaze.blend')
    parser.add_argument('--output',type=Path,default=ROOT/'build/evidence/mika-golden/clip-clearance.json')
    parser.add_argument('--only',nargs='*',default=None,help='check only these clips')
    parser.add_argument('--kart',default='pulsefire-gt-1')
    parser.add_argument('--seat',nargs=3,type=float,help='authored seat for an unregistered candidate kart')
    options=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    position=kart_seat(options.kart,options.seat)
    kart=meshes('karts',options.kart)
    seat_parts=[o for o in kart if o.get('clearance_role')=='seat']
    steering=[o for o in kart if o.get('clearance_role')=='steering' or o.get('asset_part')=='steering_wheel']
    rest=[o for o in kart if o not in seat_parts and o not in steering]
    every=static_tree(kart);rest_tree=static_tree(rest);seat_tree=static_tree(seat_parts)
    part_trees={o.name:static_tree([o]) for o in kart}   # to name the kart part when hair touches something
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/options.input if not options.input.is_absolute() else options.input))
    scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
    seated=Matrix.Translation(point(position))
    hair=[o for o in scene.objects if o.type=='MESH' and o.get('asset_part')=='hair']
    figure=[o for o in scene.objects if o.type=='MESH' and any(o.name.startswith('VIS_'+p) for p in FIGURE)]
    report={};failures=[]
    rig.animation_data_create()
    for name in (options.only or CLIPS):
        action=bpy.data.actions.get(name)
        if action is None:failures.append((name,'missing action'));continue
        rig.animation_data.action=action
        if action.slots:rig.animation_data.action_slot=action.slots[0]
        first,last=int(action.frame_range[0]),int(action.frame_range[1])
        frames=sorted(set(list(range(first,last+1,STRIDE))+[last]));worst=dict(hair=0,body=0,seat=0)
        for frame in frames:
            scene.frame_set(frame);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
            hair_tree=tree_of(hair,deps,seated);hair_hits=hits(hair_tree,every)
            if hair_hits:report.setdefault('_hair_contacts',{}).setdefault(name,{}).update(
                {n:hits(hair_tree,t) for n,t in part_trees.items() if hits(hair_tree,t)})
            fig_tree=tree_of(figure,deps,seated);body_hits=hits(fig_tree,rest_tree);seat_hits=hits(fig_tree,seat_tree)
            worst['hair']=max(worst['hair'],hair_hits);worst['body']=max(worst['body'],body_hits);worst['seat']=max(worst['seat'],seat_hits)
            if hair_hits:failures.append((name,frame,'hair',hair_hits))
            if body_hits:failures.append((name,frame,'body',body_hits))
        report[name]=dict(frames=len(frames),first=first,last=last,worst_intersecting_triangle_pairs=worst)
    out=(ROOT/options.output).resolve() if not options.output.is_absolute() else options.output
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(kart=options.kart,seat=position,clips=report,failures=failures),indent=2)+'\n')
    print('CLIP_CLEARANCE',json.dumps(report))
    assert not failures,failures[:12]


if __name__=='__main__':main()
