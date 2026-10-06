"""Detach the existing decorative rotor for the reusable ambient motion system."""
from asset_safety import authoring_path,authoring_root
import bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
scene=bpy.data.scenes.get('Iron Chorus - furnace-module')
if scene is None:
    with bpy.data.libraries.load(str(ROOT/'assets/blender/metal/furnace-module.blend')) as (source,target):
        target.scenes=[s for s in source.scenes if s=='Iron Chorus - furnace-module']
    scene=target.scenes[0]
for obj in list(scene.objects):
    if obj.name.startswith(('VIS_fan-blade','VIS_fan-hub')): bpy.data.objects.remove(obj,do_unlink=True)
bpy.data.libraries.write(str(authoring_path('metal','furnace-module')),{scene},fake_user=True)
sparks=next(s for s in bpy.data.scenes if s.get('asset')=='ambient-sparks')
sparks['origin_mode']='pivot'
bpy.data.libraries.write(str(authoring_path('metal','ambient-sparks')),{sparks},fake_user=True)
print('Furnace rotor separated; housing and support geometry preserved')
