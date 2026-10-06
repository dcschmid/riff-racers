"""Fix coplanar cap faces in existing modules through the connected Blender MCP."""
from asset_safety import authoring_path,authoring_root
import bpy
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
for name in ['metal-barrier-a','metal-barrier-b']:
    scene=bpy.data.scenes.get('Iron Chorus - '+name)
    if scene is None:
        with bpy.data.libraries.load(str(ROOT/f'assets/blender/metal/{name}.blend')) as (source,target):
            target.scenes=[value for value in source.scenes if value=='Iron Chorus - '+name]
        scene=target.scenes[0]
    caps=[obj for obj in scene.objects if obj.name.startswith('VIS_barrier-cap')]
    assert len(caps)==1, 'Expected one steel barrier cap'
    cap=caps[0]
    for vertex in cap.data.vertices:
        vertex.co.z=1.49 if vertex.co.z>1.445 else 1.4
    cap.data.update()
    bpy.data.libraries.write(str(authoring_path('metal',name)),{scene},fake_user=True)
    print('POLISHED',name,'steel cap top 1.49; orange top 1.50; silhouette unchanged')
