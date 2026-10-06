"""Iron Chorus benchmark environment pass (2026-10-03): barrier kit value/material rework.

Background Blender only (writes isolated candidates; prior-pass backups in
build/art-pass/before.tar.gz):
  blender --background --factory-startup --python-exit-code 1 \
      --python tools/blender/benchmark_environment.py
Dimensions, pivots and the 0.5 x 1.5 x 4.5 m barrier envelope are unchanged, so
placement scaling and Bullet wall boxes stay valid. The full asset build re-exports
these scenes and bakes them into metal-circuit.glb.

Art direction: barriers were the brightest large mid-value surface in every shot.
They now recede (graphite body, recessed dark panels), keep a cool steel frame for
form, and carry sparse warm cat-eye reflectors so the road edge reads at night.
"""
from asset_safety import authoring_path,authoring_root
import bpy, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/blender'))
from anime_forms import SURFACE
from metal_kit_geometry import box

BODY=(.052,.056,.074); PANEL=(.078,.084,.11); FRAME=(.29,.33,.41); SLASH=(.12,.135,.18)
CAP=(.10,.108,.135); WARM_WHITE=(.86,.84,.80); SAFETY=(.95,.36,.08); CATEYE=(1,.50,.14)
PLAN={'barrier-body':(BODY,'satin'),'barrier-panel':(PANEL,'matte'),'barrier-rib':(FRAME,'metal'),
      'barrier-slash':(SLASH,'metal'),'barrier-cap':(CAP,'satin'),'barrier-reflector':(WARM_WHITE,'satin')}

def recolor(obj,rgb,surface):
    attr=obj.data.color_attributes['Color']
    for v in attr.data: v.color=(*rgb,SURFACE[surface])
    obj['surface_response']=SURFACE[surface]; obj['surface_emissive']=surface=='emissive'

def barrier(name):
    path=ROOT/f'assets/blender/metal/{name}.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene=next(s for s in bpy.data.scenes if s.get('asset')==name)
    bpy.context.window.scene=scene
    if scene.get('benchmark_barrier')==1:
        print('ALREADY',name); return
    ends=0
    for obj in list(scene.objects):
        key=obj.name[4:].split('.')[0]
        if key in PLAN: recolor(obj,*PLAN[key])
        elif key=='barrier-hot-end':
            # Alternate warm white / safety orange caps: rhythm without flooding orange.
            recolor(obj,WARM_WHITE if ends%2==0 else SAFETY,'satin'); ends+=1
    # Sparse amber cat-eyes on both faces near the top; read as edge markers at night.
    for x in (-.287,.287):
        for z in (-1.15,1.15):
            obj=box('cateye',(x,1.22,z),(.02,.07,.26),CATEYE)
            recolor(obj,CATEYE,'emissive')
            from anime_style import VERSION
            obj['anime_style']=VERSION
    scene['benchmark_barrier']=1
    bpy.data.libraries.write(str(authoring_path('metal',name)),{scene},fake_user=True)
    print('BARRIER',name,len(scene.objects))

for name in ('metal-barrier-a','metal-barrier-b'): barrier(name)
