"""Read-only multi-angle Mika review, matching the Round 2 source captures."""
import bpy,sys,argparse,json,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/blender'))
from posed_meshes import copies,discard


def studio(scene):
    """EEVEE key/fill review lighting. Standard view transform keeps palette colors honest;
    the earlier Workbench studio light made skin and hair read grey. This is an authoring
    preview only: shipped shading is owned by game/render/riff_stylized.fp and mika.material."""
    scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=900;scene.render.resolution_y=600;scene.render.resolution_percentage=100
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    mat=bpy.data.materials['Surface'];mat.use_nodes=True
    bsdf=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bsdf.inputs['Roughness'].default_value=.78
    world=bpy.data.worlds.new('Mika review world');world.use_nodes=True;scene.world=world
    background=world.node_tree.nodes['Background'];background.inputs['Color'].default_value=(.52,.47,.50,1);background.inputs['Strength'].default_value=.45
    for name,loc,energy,color in (('key',(-2.2,-4,4.6),2.1,(1,.96,.92)),('fill',(4,-2,1.2),.5,(.80,.84,1)),('rim',(1.5,4,3),1.1,(1,.8,.9))):
        data=bpy.data.lights.new('Mika review '+name,'SUN');data.energy=energy;data.color=color
        light=bpy.data.objects.new('Mika review '+name,data);scene.collection.objects.link(light);light.location=loc
        light.rotation_euler=(Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler()


def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=ROOT/'build/evidence/mika-refinement/candidate.blend')
    p.add_argument('--output',type=Path,default=ROOT/'build/evidence/mika-refinement/after')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    source=(ROOT/args.input).resolve();checksum=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    rig.animation_data.action=bpy.data.actions['Drive_Seated'];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(1)
    objects=copies(scene);bounds=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box];discard(objects)
    lo=[min(v[i] for v in bounds) for i in range(3)];hi=[max(v[i] for v in bounds) for i in range(3)]
    dimensions=[b-a for a,b in zip(lo,hi)];center=Vector([(a+b)/2 for a,b in zip(lo,hi)]);span=max(dimensions)
    studio(scene)
    camera=bpy.data.objects.new('Mika review camera',bpy.data.cameras.new('Mika review camera'));scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO'
    out=(ROOT/args.output).resolve();out.mkdir(parents=True,exist_ok=True)
    def shot(name,position,target,scale):
        camera.location=position;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale
        scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
    for name,offset in [('front',(0,-2,.1)),('side',(2,0,.1)),('rear',(0,2,.1)),('three-quarter',(1.5,-2,1)),('gameplay-distance',(.4,3,.6))]:
        shot(name,center+Vector(offset)*span,center,max(span,dimensions[2]/.667)*(2 if name=='gameplay-distance' else 1.25))
    rig.animation_data.action=bpy.data.actions['Stand_Confident'];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(1)
    shot('standing',Vector((1.3,-3,.9)),(0,0,0),2.65)
    shot('upper-body',Vector((1.1,-3,.32)),(0,0,.30),.95)
    shot('lower-body',Vector((1.6,-3,-.45)),(0,0,-.46),1.30)
    shot('boots',Vector((1.5,-2.2,-.75)),(0,0,-.77),.50)
    shot('face',Vector((0,-3,.705)),(0,-.015,.705),.39)
    for name,loc in [('face-full',(0,-3,.664)),('face-three-quarter',(.6,-2,.664)),('face-profile',(2,-.25,.664))]:
        shot(name,Vector(loc),(0,-.015,.664),.39)
    rig.animation_data.action=bpy.data.actions['Drive_Seated'];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(1)
    shot('hands',Vector((.8,-2,.35)),(0,-.435,.275),.60)
    assert checksum==hashlib.sha256(source.read_bytes()).hexdigest()
    (out/'camera.json').write_text(json.dumps(dict(dimensions=dimensions,read_only_source_sha256=checksum),indent=2)+'\n')
    print('MIKA_REVIEW',out)


if __name__=='__main__':main()
