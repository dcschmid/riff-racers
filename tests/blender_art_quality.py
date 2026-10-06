"""Actual Blender regression: high-detail export, separate LODs and reducer refusal."""
import bpy,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools/blender'))
from anime_polish import export
from asset_safety import unchanged_files
from lods import create_lod,write_variants
from validation.art_quality import inspect,check_lods

assert bpy.app.background
bpy.context.preferences.filepaths.temporary_directory=str(ROOT/'build/evidence/art-migration')
scene=bpy.context.scene
for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7)
obj=bpy.context.object;obj.name='Hero silhouette';obj.data.calc_loop_triangles()
triangles=len(obj.data.loop_triangles);assert triangles>40000
mat=bpy.data.materials.new('Surface');obj.data.materials.append(mat)
attr=obj.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
for c in attr.data:c.color=(.6,.2,.8,.75)
out=ROOT/'build/evidence/art-migration/regression';out.mkdir(parents=True,exist_ok=True)
source=out/'master.blend';bpy.ops.wm.save_as_mainfile(filepath=str(source))
with unchanged_files([source]):
    for category in ('drivers','karts','wheels'):
        path=export(scene,category,'hero',root=out)
        assert inspect(path,category)['triangles']==triangles
    candidate=create_lod(scene,1)
    copied=next(o for o in candidate.objects if o.type=='MESH')
    assert copied.data is not obj.data and not copied.modifiers
    reduced=create_lod(scene,2,.45)
    assert next(o for o in reduced.objects if o.type=='MESH').modifiers[-1].type=='DECIMATE'
    assert not obj.modifiers and len(obj.data.loop_triangles)==triangles
    try:create_lod(scene,0,.5)
    except ValueError:pass
    else:raise AssertionError('LOD0 reduction accepted')
    manifest=write_variants(scene,source,[(1,.5),(2,.25)],out/'lods')
    assert all(r['triangles']<triangles for r in check_lods(manifest))
    modifier=obj.modifiers.new('Accidental optimizer','DECIMATE');modifier.ratio=.1
    try:export(scene,'drivers','forbidden',root=out)
    except ValueError:pass
    else:raise AssertionError('Destructive LOD0 export accepted')
    obj.modifiers.remove(modifier)
    import refine_roster
    try:refine_roster.main([])
    except ValueError:pass
    else:raise AssertionError('Implicit roster reconstruction accepted')
    # Exercise the real authoring acceptance path with geometry above every old
    # cap and both new driver/kart preferred ranges, without touching sources.
    def hero_fixture(index=None):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7)
        mesh=bpy.context.object;mesh.data.materials.append(bpy.data.materials['Surface'])
        colors=mesh.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
        for c in colors.data:c.color=(.6,.2,.8,.75)
    refine_roster.driver=hero_fixture;refine_roster.kart=hero_fixture;refine_roster.wheel=hero_fixture
    refine_roster.main(['drivers/'+refine_roster.DRIVERS[0],'karts/'+refine_roster.KARTS[0],'karts/kart-wheel'])
print('BLENDER ART REGRESSION PASS: high-detail exports, master preservation, explicit independent LODs, no default reduction')
