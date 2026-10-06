"""Create new kit modules in a separate background Blender, then polish/export them.

  RIFF_BLENDER_MODE=flatpak .agents/skills/riff-racers-blender-asset/scripts/blender-run.sh \
      --background --factory-startup --python-exit-code 1 --python tools/blender/make_kit.py -- circuit_a [name ...]

`create()` refuses to overwrite an approved .blend; delete your own work-in-progress .blend to retry.
Optional names restrict creation to those builders. Afterwards run review_metal_kit.py for validation/export.
"""
import bpy, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/blender'))
assert bpy.app.background, 'Use a separate background Blender; never touch interactive scenes.'
args=sys.argv[sys.argv.index('--')+1:]
group,only=args[0],set(args[1:])
import metal_kit
if only:
    import metal_kit_industrial, importlib
    table={'circuit_a':'metal_kit_circuit_a.CIRCUIT_A','circuit_b':'metal_kit_circuit_b.CIRCUIT_B','circuit_c':'metal_kit_circuit_c.CIRCUIT_C',
           **{g:('metal_kit_w1_shared' if g=='w1_shared' else f'metal_kit_w1_{g}')+'.'+g.upper() for g in ('w1_shared','razorline','machine','cathedral','frostfire')}}[group]
    module,attr=table.split('.')
    builders=getattr(importlib.import_module(module),attr)
    for name in list(builders):
        if name not in only: del builders[name]
metal_kit.create(group)
