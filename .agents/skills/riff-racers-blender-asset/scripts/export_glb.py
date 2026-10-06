"""Protected project export to a candidate GLB; never overwrites master assets."""
import bpy,sys,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/blender'))
from asset_safety import output_path
from anime_polish import export
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if len(args)!=1:raise SystemExit('Supply one candidate output GLB path after --')
out=output_path(Path(args[0]));out.parent.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene;name=scene.get('asset',out.stem)
result=export(scene,'candidate',name,root=out.parent/'export')
if isinstance(result,dict):
    raise ValueError('Skinned assets require the mesh plus clip directory; use the project skinned exporter')
if result.resolve()!=out:shutil.copyfile(result,out)
print('Candidate exported:',out)
