"""Original CC0 Iron Chorus landmark; run in Blender or exec through Blender MCP.

Creates a new scene without deleting objects from the currently open scene.
All authored coordinates are Blender metres: Z up, -Y front (= GLB +Z).
"""
from asset_safety import authoring_path,authoring_root
import bpy
import bmesh
import math
from pathlib import Path
from mathutils import Vector

ROOT = Path('/home/daniel/dev/github/racing-game')
DARK = (.08, .09, .13)
FACE = (.13, .15, .18)
STEEL = (.24, .28, .34)
LIGHT = (.54, .59, .66)
CONE = (.025, .03, .045)
ORANGE = (1., .22, .035)


def mesh(name, verts, faces, color, collection, face_colors=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    colors = data.color_attributes.new(name='Color', type='FLOAT_COLOR', domain='CORNER')
    for poly in data.polygons:
        c = face_colors[poly.index] if face_colors else color
        for i in poly.loop_indices:
            colors.data[i].color = (*c, 1.)
    data.materials.append(surface)
    return obj


def box(name, center, size, color=STEEL, collection=None, bevel=0):
    collection = collection or visuals
    x, y, z = center
    w, d, h = [v / 2 for v in size]
    verts = [(x+a*w, y+b*d, z+c*h) for a,b,c in
             [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
              (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    obj = mesh(name, verts, [(3,2,1,0),(4,5,6,7),(0,1,5,4),
                           (1,2,6,5),(2,3,7,6),(3,0,4,7)], color, collection)
    if bevel:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES')
        bm.to_mesh(obj.data)
        bm.free()
        attr = obj.data.color_attributes['Color']
        for value in attr.data:
            value.color = (*color, 1.)
    return obj


def beam(name, a, b, radius=.075, color=STEEL):
    a, b = Vector(a), Vector(b)
    q = (b-a).to_track_quat('Z', 'Y')
    verts = [tuple(p + q @ Vector((radius*math.cos(i*math.tau/6),
                                  radius*math.sin(i*math.tau/6), 0)))
             for p in (a,b) for i in range(6)]
    faces = [tuple(reversed(range(6))), tuple(range(6,12))]
    faces += [(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)]
    return mesh(name, verts, faces, color, visuals)


def driver(name, x, z, radius, front):
    # Recessed cone, thick surround, raised dust cap: one closed faceted solid.
    profile = [(.16,-.16),(.32,-.12),(.70,.05),(.79,.01),(.85,-.075),
               (.93,-.105),(1.,-.04),(1.,.055),(.16,.10)]
    verts = [(x+r*radius*math.cos(i*math.tau/16), front+y*radius,
              z+r*radius*math.sin(i*math.tau/16)) for r,y in profile for i in range(16)]
    faces = [tuple(reversed(range(16)))]
    colors = [LIGHT]
    shades = [STEEL,CONE,CONE,FACE,STEEL,LIGHT,STEEL,CONE]
    for j,c in enumerate(shades):
        for i in range(16):
            faces.append((j*16+i,j*16+(i+1)%16,(j+1)*16+(i+1)%16,(j+1)*16+i))
            colors.append(c)
    faces.append(tuple(range(128,144)))
    colors.append(CONE)
    return mesh(name, verts, faces, CONE, visuals, colors)


def cabinet(name, x, bottom, width, height, radius, pair=False, depth=1.95):
    y = .02
    front = y-depth/2-.08
    box(name+'-shell',(x,y,bottom+height/2),(width,depth,height),DARK,bevel=.065)
    box(name+'-baffle',(x,front+.025,bottom+height/2),(width-.20,.075,height-.20),FACE)
    for h in (bottom+.10,bottom+height-.10):
        box(name+'-rail',(x,front-.035,h),(width-.12,.09,.11),STEEL)
    for s in (-1,1):
        box(name+'-edge',(x+s*(width/2-.10),front-.03,bottom+height/2),(.11,.10,height-.25),STEEL)
    positions = [(x-width*.245,bottom+height/2),(x+width*.245,bottom+height/2)] if pair else [(x,bottom+height/2)]
    for i,(dx,dz) in enumerate(positions):
        driver(name+f'-driver-{i+1:02}',dx,dz,radius,front-.055)
    # Broad rear service plates and handles remain readable; no tiny screws.
    box(name+'-rear-panel',(x,y+depth/2+.02,bottom+height/2),(width*.62,.08,height*.64),STEEL)
    for s in (-1,1):
        box(name+'-lift-handle',(x+s*width*.33,y+depth/2+.09,bottom+height*.5),(.28,.10,.11),CONE)


scene = bpy.data.scenes.new('Iron Chorus - Wall of Sound')
if bpy.context.window:
    bpy.context.window.scene = scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.
visuals = bpy.data.collections.new('VIS_wall-of-sound')
collision = bpy.data.collections.new('COL_wall-of-sound')
scene.collection.children.link(visuals)
scene.collection.children.link(collision)
surface = bpy.data.materials.new('Surface')
surface.use_nodes = True
nodes = surface.node_tree.nodes
bsdf = nodes.get('Principled BSDF')
bsdf.inputs['Metallic'].default_value = 0.
bsdf.inputs['Roughness'].default_value = .5
vertex = nodes.new('ShaderNodeVertexColor')
vertex.layer_name = 'Color'
surface.node_tree.links.new(vertex.outputs['Color'],bsdf.inputs['Base Color'])

# Left: broad bass stack, then an unequal pair of tall full-range cabinets.
cabinet('VIS_bass-left',-6.25,.30,4.25,2.50,.94,True,2.35)
for x,top in [(-7.36,7.05),(-5.14,6.35)]:
    for j in range(2):
        h = (top-2.95-.15)/2
        cabinet(f'VIS_left-column-{abs(x):.2f}-{j}',x,2.95+j*(h+.15),2.03,h,.79)
# Right: three staggered dual-driver cabinets, with a squat outward equipment rack.
for j,(x,w,h) in enumerate([(6.25,4.25,2.1),(6.02,3.80,2.1),(6.36,3.55,1.8)]):
    cabinet(f'VIS_right-array-{j}',x,.30+j*2.25,w,h,.80 if j<2 else .70,True)
for x in (-6.25,6.25):
    box('VIS_foundation',(x,0,.15),(4.5,3.,.30),STEEL,bevel=.055)

# Industrial square trusses: four chords, alternating triangulated faces.
for x in (-8.5,8.5):
    box('VIS_anchor-shoe',(x,0,.13),(1.,2.85,.26),STEEL,bevel=.05)
    for dx in (-.20,.20):
        for y in (-.36,.36):
            beam('VIS_tower-chord',(x+dx,y,.26),(x+dx,y,7.65),.075)
    for j in range(7):
        z=.32+j*1.04
        for y in (-.36,.36):
            beam('VIS_tower-diagonal',(x-.20,y,z),(x+.20,y,z+1.0),.05,LIGHT)
        for dx in (-.20,.20):
            beam('VIS_tower-depth-brace',(x+dx,-.36,z),(x+dx,.36,z+1.0),.045)
    for y in (-1.30,1.30):
        beam('VIS_ground-outrigger',(x,y,.22),(x,0,2.55),.115)
for z in (7.22,7.91):
    for y in (-.36,.36):
        beam('VIS_header-chord',(-8.5,y,z),(8.5,y,z),.09,LIGHT)
for j in range(17):
    x=-8.5+j
    for y in (-.36,.36):
        beam('VIS_header-diagonal',(x,y,7.22),(x+1,y,7.91),.06)
    beam('VIS_header-cross-member',(x,-.36,7.22),(x,.36,7.22),.055)

# Hanging line array: a shallow serrated concert crown above the clear opening.
for i,x in enumerate((-2.7,-1.35,0,1.35,2.7)):
    bottom=6.14+abs(i-2)*.16
    cabinet(f'VIS_flown-array-{i}',x,bottom,1.20,.72,.27,True,1.0)
    beam('VIS_array-hanger',(x,0,bottom+.72),(x,0,7.26),.055)
for x in (-3.94,3.94):
    box('VIS_amber-portal-strip',(x,-1.12,3.55),(.09,.08,4.15),ORANGE)
    for z in (1.44,5.66):
        box('VIS_strip-endguard',(x,-1.13,z),(.21,.13,.19),STEEL)
for x in (-6.25,6.25):
    box('VIS_bass-hot-stripe',(x,-1.23,.43),(3.65,.08,.08),ORANGE)

# Original touring flight cases, off the central opening, with reinforced corners.
for i,(x,z) in enumerate([(-4.83,.64),(7.03,.64),(7.03,1.63)]):
    y=.91
    box(f'VIS_case-{i}',(x,y,z),(1.22,1.12,.84),DARK,bevel=.06)
    for h in (z-.38,z+.38):
        box('VIS_case-rim',(x,y,h),(1.25,1.16,.085),LIGHT)
    for dx in (-.56,.56):
        box('VIS_case-corner',(x+dx,y-.57,z),(.085,.085,.73),STEEL)
    box('VIS_case-latch',(x,y-.60,z),(.14,.055,.21),LIGHT)

# Broad convex collision volumes only. Never include these in the visual GLB.
for x in (-6.55,6.55):
    obj=box('COL_stack-left' if x<0 else 'COL_stack-right',(x,0,3.56),(4.9,3.,7.12),
            STEEL,collision)
    obj.display_type='WIRE'
    obj.hide_render=True
    obj['purpose']='Placement reference: simple reachable solid; do not collide speaker cones.'
scene['asset']='wall-of-sound'
scene['front']='Blender -Y; glTF +Z. Z-up authoring -> Y-up export.'
scene['collision']='Two placement-reference boxes; excluded from GLB. No track changes.'
scene['provenance']='Original project-authored geometry; CC0-1.0. No external assets.'
scene['opening']='8.0 m nominal clear width, >6 m overhead clearance.'
scene['palette']='Surface / Color vertex attribute; orange uses existing concert shader emissive classification.'
scene.world = bpy.data.worlds.new('Wall of Sound studio')
scene.world.color=(.17,.17,.17)
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO'
scene.display.shading.color_type='VERTEX'
scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True
scene.display.shading.cavity_type='BOTH'
scene.display.shading.background_type='WORLD'
bpy.context.view_layer.update()
(ROOT/'assets/blender/metal').mkdir(parents=True,exist_ok=True)
# Save only this clean scene into the deliverable; preserve the original open scene.
bpy.data.libraries.write(str(authoring_path('metal','wall-of-sound')),{scene},fake_user=True)
result={'scene':scene.name,'visual_meshes':len(visuals.objects),'collision_boxes':len(collision.objects)}
print(result)
