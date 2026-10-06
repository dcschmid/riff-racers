"""Color-only chase-camera polish of the existing landmark; run through Blender MCP.

Preserves every vertex, face, transform, object, material and collision reference.
No construction script, shader changes, lights or additional geometry.
"""
from asset_safety import authoring_path,authoring_root
import bpy
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] if '__file__' in globals() else Path('/home/daniel/dev/github/racing-game')
scene = bpy.context.scene
assert scene.get('asset') == 'wall-of-sound', 'Select the existing landmark first.'
assert scene.get('production_polish'), 'Requires the approved production-polished asset.'
assert not scene.get('gameplay_readability_polish'), 'Readability polish already applied.'
visuals = scene.collection.children['VIS_wall-of-sound']
collision = scene.collection.children['COL_wall-of-sound']


def geometry_hash():
    digest = hashlib.sha256()
    for obj in sorted(scene.objects, key=lambda o: o.name):
        digest.update(obj.name.encode())
        for row in obj.matrix_world:
            digest.update(struct.pack('<4f', *row))
        for vertex in obj.data.vertices:
            digest.update(struct.pack('<3f', *vertex.co))
        for polygon in obj.data.polygons:
            digest.update(struct.pack('<I', len(polygon.vertices)))
            digest.update(struct.pack('<'+'I'*len(polygon.vertices), *polygon.vertices))
    return digest.hexdigest()


def paint(obj, rgb):
    for value in obj.data.color_attributes['Color'].data:
        value.color = (*rgb, 1.)


before = geometry_hash()
collision_colors = {o.name: [tuple(v.color) for v in o.data.color_attributes['Color'].data]
                    for o in collision.objects}
changes = {}
upper_strikes = []
for obj in visuals.objects:
    name = obj.name
    color = None
    if name.endswith('-baffle'):
        color = (.155, .18, .215)
    elif '-rail' in name or '-edge' in name:
        color = (.33, .38, .45)
    elif name.startswith(('VIS_weighted-base-fascia', 'VIS_foot-gusset')):
        color = (.32, .365, .425)
    elif name.startswith(('VIS_tower-chord', 'VIS_header-diagonal', 'VIS_ground-outrigger')):
        # Front steel separates from the black cabinets; rear steel stays subdued.
        center = sum((v.co for v in obj.data.vertices), obj.location.copy()) / len(obj.data.vertices)
        if center.y < -.1:
            color = (.34, .39, .46)
        # Three metre-sized existing diagonals echo the rising-strike motif.
        if name.startswith('VIS_header-diagonal') and center.y < -.1:
            if any(abs(center.x-x) < .02 for x in (-2., 0., 2.)):
                color = (1., .32, .045)
                upper_strikes.append(name)
    if color:
        paint(obj, color)
        changes[name] = color

assert len(upper_strikes) == 3, upper_strikes
assert geometry_hash() == before, 'Geometry or placement changed.'
assert collision_colors == {o.name: [tuple(v.color) for v in o.data.color_attributes['Color'].data]
                            for o in collision.objects}
assert {m.name for o in visuals.objects for m in o.data.materials} == {'Surface'}
scene['gameplay_readability_polish'] = 'Color only: cabinet borders/baffles, front steel and existing weighted bases; three amber upper braces.'
scene['readability_geometry_sha256'] = before
scene['readability_changes'] = json.dumps(changes, sort_keys=True)
bpy.data.libraries.write(str(authoring_path('metal','wall-of-sound')), {scene}, fake_user=True)
print(json.dumps({'mcp_scene': scene.name, 'color_only': True, 'geometry_sha256': before,
                  'recolored_objects': len(changes), 'upper_amber_braces': upper_strikes,
                  'visual_objects': len(visuals.objects), 'materials': 1, 'collision_unchanged': True}))
