"""Golden Sample Mika Blaze: from-scratch build, nine baked clips, skinned Defold export.

The refinement passes edited a source in place, and the superseded contour tool rejected an already refined input, so
this entry builds the whole character from the `mika_*.py` modules instead (the same builder reproduced the
pass-2 source exactly: 140 meshes, 130,504 triangles, identical per-group counts). Default output is an
isolated candidate; --publish replaces only Mika's source .blend and her exported files.

  blender-run.sh --background --factory-startup --python-exit-code 1 --python tools/blender/golden_mika.py \
      -- [--output build/scratch/golden/mika-blaze.blend] [--export-dir build/scratch/golden/export] [--publish]
"""
import bpy,sys,json,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/blender'))
from mika_driver import build_driver
from benchmark_kart import new_scene
from anime_forms import triangles
from anime_style import VERSION
import mika_clips,mika_export


def build():
    for obj in list(bpy.data.objects):bpy.data.objects.remove(obj,do_unlink=True)
    for action in list(bpy.data.actions):bpy.data.actions.remove(action)
    scene=new_scene('mika-blaze','ground')
    for other in list(bpy.data.scenes):
        if other!=scene:bpy.data.scenes.remove(other)
    assert bpy.app.background, 'Use isolated background Blender'
    build_driver();bpy.context.view_layer.update()
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    mika_clips.author(rig)
    for obj in scene.objects:
        if obj.type=='MESH':obj['anime_style']=VERSION
    scene['anime_style']=VERSION;scene['anime_geometry']=10
    scene['provenance']='Original project geometry (tools/blender/golden_mika.py and mika_*.py); CC0-1.0'
    scene['collision']='Visual only; existing gameplay collision authoritative'
    scene['paint_contract']='Opaque Surface; COLOR_0 alpha encodes surface response, never opacity'
    scene['style']='Mika Blaze Golden Sample; skinned rig, nine baked clips'
    scene['quality_status']='pending explicit visual approval; do not propagate'
    scene['runtime_export']='skinned mesh GLB + one animation-only GLB per clip (Defold animation ids = file names)'
    scene['clips']=json.dumps(mika_clips.CLIPS)
    scene.frame_start,scene.frame_end=1,max(a['frames'] for a in bpy.data.actions if 'frames' in a)
    return scene,rig


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'build/scratch/golden/mika-blaze.blend')
    parser.add_argument('--export-dir',type=Path,default=None,help='candidate export root (mirrors assets/processed/drivers)')
    parser.add_argument('--publish',action='store_true')
    options=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    scene,rig=build()
    count=triangles([o for o in scene.objects if o.type=='MESH'])
    if options.publish:
        out=ROOT/'assets/blender/drivers/mika-blaze.blend';root=ROOT
    else:
        out=(ROOT/options.output).resolve();root=(ROOT/(options.export_dir or out.parent/'export')).resolve()
    from asset_safety import output_path
    out=output_path(out,options.publish);output_path(root/'assets/processed/drivers/mika-blaze.glb',options.publish)
    out.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out),check_existing=False)
    written=mika_export.export(scene,root)
    print('GOLDEN_MIKA',json.dumps(dict(source=str(out),triangles=count,mesh=str(written['mesh']),clips=sorted(written['clips']))))


if __name__=='__main__':main()
