"""One restrained edit of the existing Wall of Sound, executable through MCP.

Does not run the construction script or replace the scene. Writes an isolated
working library; review_wall_of_sound.py finalizes/export-checks in background.
"""
from asset_safety import authoring_path,authoring_root
import bpy
import bmesh
import json
import math
from pathlib import Path
from mathutils import Matrix, Vector

ROOT = Path('/home/daniel/dev/github/racing-game')
scene = bpy.context.scene
assert scene.get('asset') == 'wall-of-sound', 'Inspect/select the existing landmark scene first.'
assert not scene.get('production_polish'), 'This one-pass polish has already been applied.'
visuals = scene.collection.children['VIS_wall-of-sound']
surface = next(iter(visuals.objects)).data.materials[0]
STEEL = (.24,.28,.34)
LIGHT = (.54,.59,.66)
ORANGE = (1.,.22,.035)


def bounds():
    points = [o.matrix_world @ Vector(v) for o in visuals.objects for v in o.bound_box]
    return [[min(v[i] for v in points) for i in range(3)],
            [max(v[i] for v in points) for i in range(3)]]


def mesh(name, verts, faces, color, existing=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    data.update()
    attribute = data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
    for value in attribute.data:
        value.color = (*color,1.)
    data.materials.append(surface)
    if existing:
        old = existing.data
        existing.data = data
        existing.name = name
        if old.users == 0:
            bpy.data.meshes.remove(old)
        return existing
    obj = bpy.data.objects.new(name,data)
    visuals.objects.link(obj)
    return obj


def box(name, center, size, color=STEEL, existing=None):
    x,y,z = center
    w,d,h = [v/2 for v in size]
    verts = [(x+a*w,y+b*d,z+c*h) for a,b,c in
             [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
              (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    return mesh(name,verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),
                           (1,2,6,5),(2,3,7,6),(3,0,4,7)],color,existing)


def beam(name, a, b, radius=.13):
    a,b = Vector(a),Vector(b)
    q = (b-a).to_track_quat('Z','Y')
    verts = [tuple(p+q @ Vector((radius*math.cos(i*math.tau/6),
                                radius*math.sin(i*math.tau/6),0)))
             for p in (a,b) for i in range(6)]
    faces = [tuple(reversed(range(6))),tuple(range(6,12))]
    faces += [(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)]
    return mesh(name,verts,faces,LIGHT)


before = bounds()
for obj in list(visuals.objects):
    if obj.name.startswith('VIS_right-array-1-'):
        for v in obj.data.vertices:
            v.co.x += .12
        obj.data.update()
    if obj.name.startswith('VIS_right-array-2-'):
        pivot = Vector((6.36,.02,5.70))
        turn = Matrix.Rotation(math.radians(-3),3,'Y')
        for v in obj.data.vertices:
            v.co = pivot + turn @ (v.co-pivot) + Vector((-.18,0,0))
        obj.data.update()
    if obj.name.startswith('VIS_foundation'):
        # Add visible weight while preserving the original ground-level underside.
        for v in obj.data.vertices:
            v.co.z *= 1.4
        obj.data.update()
    if obj.name.startswith('VIS_anchor-shoe'):
        for v in obj.data.vertices:
            v.co.z *= 1.35
        obj.data.update()

# Four broad gussets and four knee braces, wholly outside the racing opening.
for side in (-1,1):
    for y in (-1.18,1.18):
        xz = [(side*8.02,.26),(side*8.75,.26),(side*8.50,1.28)]
        verts = [(x,y+dy,z) for dy in (-.13,.13) for x,z in xz]
        mesh(f'VIS_foot-gusset-{side}-{y}',verts,
             [(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],STEEL)
    for y in (-.36,.36):
        beam(f'VIS_header-knee-{side}-{y}',(side*8.50,y,6.58),(side*7.12,y,7.22))
    box(f'VIS_weighted-base-fascia-{side}',(side*6.25,-1.40,.27),(4.30,.16,.30),STEEL)

# Iron Chorus motif: three progressively longer, separated strikes.
# Keep the same narrow vertical light footprint so the opening stays clear.
strips = sorted([o for o in visuals.objects if o.name.startswith('VIS_amber-portal-strip')],
                key=lambda o: min(v.co.x for v in o.data.vertices))
for side,obj in zip((-1,1),strips):
    bottom = 1.51
    for i,height in enumerate((.90,1.25,1.55)):
        box(f'VIS_iron-chorus-portal-pulse-{side}-{i}',
            (side*3.94,-1.12,bottom+height/2),(.09,.08,height),ORANGE,
            obj if i==0 else None)
        bottom += height+.20

# Broad slash-cut base strikes repeat the motif; no additional material or lights.
stripes = sorted([o for o in visuals.objects if o.name.startswith('VIS_bass-hot-stripe')],
                 key=lambda o: min(v.co.x for v in o.data.vertices))
for side,obj in zip((-1,1),stripes):
    left = side*6.25-1.80
    for i,width in enumerate((.75,1.05,1.40)):
        # Parallelogram prism, chunky enough to read at speed.
        corners=[(left,.365),(left+width,.365),(left+width+.07,.505),(left+.07,.505)]
        verts=[(x,y,z) for y in (-1.51,-1.43) for x,z in corners]
        # Inset 0.01 m so the total asset depth remains exactly 3 m.
        verts=[(x,max(y,-1.49),z) for x,y,z in verts]
        mesh(f'VIS_iron-chorus-base-pulse-{side}-{i}',verts,
             [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],
             ORANGE,obj if i==0 else None)
        left += width+.20

bpy.context.view_layer.update()
after = bounds()
assert all(abs(a-b)<.001 for old,new in zip(before,after) for a,b in zip(old,new)), (before,after)
assert {m.name for o in visuals.objects for m in o.data.materials} == {'Surface'}
scene['production_polish'] = 'Offset/canted right upper stack; weighted feet, broad gussets/knees; three-strike orange motif.'
scene['palette'] = 'Surface/Color; existing concert shader emissive classification. Three rising strikes are original Iron Chorus motif.'
bpy.data.libraries.write(str(authoring_path('metal','wall-of-sound')),{scene},fake_user=True)
triangles = 0
for obj in visuals.objects:
    obj.data.calc_loop_triangles()
    triangles += len(obj.data.loop_triangles)
print(json.dumps({'polished_existing_scene':scene.name,'bounds_before':before,'bounds_after':after,
                  'visual_triangles':triangles,'materials':1,'collision_boxes':2,
                  'original_scene_objects_preserved':len(bpy.data.scenes['Scene'].objects)
                  if bpy.data.scenes.get('Scene') else 0}))
