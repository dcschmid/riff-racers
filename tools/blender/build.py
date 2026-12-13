"""Run with Blender background: import immutable Kenney archive; build local concert art."""
import bpy, bmesh, math, json, sys, zipfile, tempfile, hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector, Euler, Matrix
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/asset_import'))
from generate import geometry, route_geometry, route_walls, ground_box, build, signature, landmark_source_hashes, deck_geometry
from track_geometry import deck_gap_parts, deck_gap
import track_paths
sys.path.insert(0,str(ROOT/'tools/blender'))
from metal_props import modular_barriers
import circuit_features, circuit_chunks, circuit_w1, circuit_wear, circuit_masonry
from anime_style import polish_surface
OUT=ROOT/'assets/processed'

def clear():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)

def color_mesh(obj,color):
    attribute=obj.data.color_attributes.get('Color') or obj.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
    attribute.data.foreach_set('color',np.tile((*color[:3],1),len(attribute.data)))

def mesh_object(name,vertices,faces,location,color):
    # Direct data creation avoids a scene-wide operator/depsgraph update for every prop.
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(vertices,[],faces); mesh.update()
    obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj)
    obj.location=location; color_mesh(obj,color); return obj

def cube(name,x,y,z,w,h,d,color,yaw=0,pitch=0):
    vertices=[(-w/2,-d/2,-h/2),(w/2,-d/2,-h/2),(w/2,d/2,-h/2),(-w/2,d/2,-h/2),
              (-w/2,-d/2,h/2),(w/2,-d/2,h/2),(w/2,d/2,h/2),(-w/2,d/2,h/2)]
    faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    obj=mesh_object(name,vertices,faces,(x,-z,y),color)
    if name in ('service-housing','service-roof','stage-canopy','stage-foundation','drum-riser'):
        bm=bmesh.new();bm.from_mesh(obj.data)
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=min(.18,min(w,h,d)*.18),segments=2,affect='EDGES')
        bm.to_mesh(obj.data);bm.free();color_mesh(obj,color)
    obj.rotation_euler=(pitch,0,yaw); return obj

def cylinder(name,x,y,z,r,depth,color,rotation=None,vertices=10):
    ring=[(r*math.cos(i*math.tau/vertices),r*math.sin(i*math.tau/vertices)) for i in range(vertices)]
    coords=[(a,b,height) for height in [-depth/2,depth/2] for a,b in ring]
    faces=[tuple(reversed(range(vertices))),tuple(range(vertices,vertices*2))]
    faces.extend((i,(i+1)%vertices,(i+1)%vertices+vertices,i+vertices) for i in range(vertices))
    obj=mesh_object(name,coords,faces,(x,-z,y),color)
    if rotation: obj.rotation_euler=rotation
    return obj

def beam(name,a,b,r,color):
    a,b=Vector((a[0],-a[2],a[1])),Vector((b[0],-b[2],b[1]))
    direction=b-a; center=(a+b)/2
    obj=cylinder(name,center.x,center.z,-center.y,r,direction.length,color,vertices=6)
    obj.rotation_euler=direction.to_track_quat('Z','Y').to_euler(); return obj

def road_edges(track,orange,cream,first=1,last=None,tag='ribbon:all'):
    """Continuous mitered shoulders for segments first..last; chunks share boundary vertices."""
    points=track['points']; count=len(points); last=last or count
    normals=[]
    for p,q in zip(points,points[1:]+points[:1]):
        dx,dz=q['x']-p['x'],q['z']-p['z']; length=math.hypot(dx,dz)
        normals.append(Vector((dz/length,-dx/length)))
    indices=list(range(first-1,last+1))     # ring i belongs to node i (0-based), wraps at the loop end
    for sign in [-1,1]:
        vertices=[]; faces=[]
        for i in indices:
            i%=count; p=points[i]
            normal=(normals[i-1]+normals[i]).normalized()
            miter=1/max(.7,normal.dot(normals[i]))
            width=(p.get('width',track['width'])+points[i-1].get('width',track['width']))/2
            base=p.get('y',0)
            for offset,y in [(width/2+.075,.0075),(width/2+.525,.0075),
                             (width/2+.525,.0425),(width/2+.075,.0425)]:
                delta=normal*(sign*offset*miter)
                vertices.append((p['x']+delta.x,-p['z']-delta.y,y+base if base else y))
        segment_of=[]
        for k in range(len(indices)-1):
            gap=deck_gap(track,indices[k]%count+1)
            if gap and gap['side']==sign: continue      # no kerb over the pit of a deck gap (circuit_masonry.deck_gaps draws its edges)
            a=k*4; b=(k+1)*4
            faces.extend([(a,b,b+1,a+1),(a+3,a+2,b+2,b+3),
                          (a,a+3,b+3,b),(a+1,b+1,b+2,a+2)])
            segment_of.extend([k]*4)
        obj=mesh_object(tag,vertices,faces,(0,0,0),orange)
        bm=bmesh.new(); bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(obj.data); bm.free()
        colors=obj.data.color_attributes['Color']
        for polygon in obj.data.polygons:
            color=orange if (segment_of[polygon.index]+first)%4<2 else cream
            for index in polygon.loop_indices: colors.data[index].color=(*color,1)

def export(name):
    bpy.context.view_layer.update()
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        polish_surface(o)
        o.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]; bpy.ops.object.join()
    obj=bpy.context.object; obj.name='Surface'
    mat=bpy.data.materials.get('Surface') or bpy.data.materials.new('Surface')
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    vertex=nodes.new('ShaderNodeVertexColor'); vertex.layer_name='Color'
    mat.node_tree.links.new(vertex.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for poly in obj.data.polygons: poly.material_index=0
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.ops.export_scene.gltf(filepath=str(OUT/(name+'.glb')),export_format='GLB',use_selection=True,
        export_materials='EXPORT',export_vertex_color='NAME',export_vertex_color_name='Color',export_yup=True)

def kart():
    clear()
    with tempfile.TemporaryDirectory(prefix='kart-source-') as directory:
        archive=zipfile.ZipFile(ROOT/'assets/source/kenney/car-kit.zip')
        source=Path(directory)/'kart.glb'
        source.write_bytes(archive.read('Models/GLB format/kart-oobi.glb'))
        texture=Path(directory)/'Textures/colormap.png'
        texture.parent.mkdir()
        texture.write_bytes(archive.read('Models/GLB format/Textures/colormap.png'))
        bpy.ops.import_scene.gltf(filepath=str(source))
        for image in bpy.data.images:
            if image.source=='FILE': image.pack()
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
    bounds=[o.matrix_world@Vector(c) for o in objects for c in o.bound_box]
    low=Vector(tuple(min(v[i] for v in bounds) for i in range(3)))
    high=Vector(tuple(max(v[i] for v in bounds) for i in range(3)))
    scale=1.7/(high.x-low.x)
    center=Vector(((low.x+high.x)/2,(low.y+high.y)/2,low.z))
    pixel_cache={}
    for obj in objects:
        attribute=obj.data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
        uv=obj.data.uv_layers.active
        for polygon in obj.data.polygons:
            mat=obj.data.materials[polygon.material_index]
            texture=next((n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image),None)
            base=mat.diffuse_color
            pixels=None
            if texture:
                if texture.name not in pixel_cache:
                    buffer=np.empty(len(texture.pixels),dtype=np.float32)
                    texture.pixels.foreach_get(buffer)
                    pixel_cache[texture.name]=buffer
                pixels=pixel_cache[texture.name]
            for index in polygon.loop_indices:
                color=base
                if texture and uv:
                    u,v=uv.data[index].uv
                    px=min(texture.size[0]-1,max(0,int(u*texture.size[0])))
                    py=min(texture.size[1]-1,max(0,int(v*texture.size[1])))
                    offset=(py*texture.size[0]+px)*4
                    color=tuple(pixels[offset:offset+4])
                attribute.data[index].color=color
        for vertex in obj.data.vertices:
            vertex.co=(obj.matrix_world@vertex.co-center)*scale
        obj.matrix_world.identity()
        if obj.name=='character':
            # Smaller driver, original charcoal helmet and hot visor; source stays intact.
            for vertex in obj.data.vertices:
                vertex.co.x*=.78; vertex.co.y*=.78
                vertex.co.z=.4+(vertex.co.z-.4)*.72
            for polygon in obj.data.polygons:
                for index in polygon.loop_indices:
                    v=obj.data.vertices[obj.data.loops[index].vertex_index].co
                    if v.z>.9:
                        attribute.data[index].color=(.07,.085,.13,1)
                        if v.y<-.2 and 1.02<v.z<1.22:
                            attribute.data[index].color=(1,.3,.045,1)
    # Compact original exhausts and rear wing sharpen the existing CC0 silhouette.
    for x in [-.46,.46]:
        cylinder('exhaust-stack',x,.42,-.7,.12,.5,(.18,.22,.29))
        cylinder('exhaust-rim',x,.69,-.7,.15,.07,(1,.22,.035))
    cube('rear-wing',0,.63,-.84,1.45,.1,.28,(.08,.09,.13))
    cube('wing-riff',0,.69,-.84,1.25,.035,.14,(1,.22,.035))
    export('kart')

def circuit(paths):
    clear(); track=json.loads((ROOT/paths.track_json).read_text())
    pal=track.get('palette',{})      # per-track colours; absent for Iron Chorus => legacy values
    def col(name,default): return tuple(pal[name]) if name in pal else default
    masonry=circuit_masonry.enabled(track)        # a stone track (the Cathedral Circuit): routes, ramps and corridors are built by circuit_masonry instead of the neon / steel versions
    dark=(.08,.09,.13); steel=(.24,.28,.34); orange=col('curb_a',(.95,.30,.06)); cream=col('curb_b',(.82,.82,.84))
    gx,gz,gw,gd=ground_box(track)
    cube('ash-field',gx,-.6,gz,gw,1,gd,col('ground',(.052,.055,.07)))
    road,walls,ramps=geometry(track)
    walls=walls+route_walls(track)+deck_gap_parts(track)['funnel']      # the funnel of a deck gap is a barrier like the others (last: the modules before it keep their numbers)
    for i,piece in enumerate(road):
        cube('asphalt',*piece[:6],col('asphalt',(.108,.112,.13)),*piece[6:])
        x,y,z,w,h,d,yaw,pitch=piece
        for k in range(max(1,int(d//12))):
            along=-d/2+(k+.5)*12 if d>12 else 0
            if pitch or y!=-.16:     # elevated/sloped run: dashes follow the surface
                top=y+h/2; flat=along*math.cos(pitch)
                cube('center-dash',x+math.sin(yaw)*flat,top+.025-along*math.sin(pitch),z+math.cos(yaw)*flat,.16,.035,min(4.8,d*.4),col('dash',(.34,.35,.39)),yaw,pitch)
            else:
                cube('center-dash',x+math.sin(yaw)*along,.025,z+math.cos(yaw)*along,.16,.035,min(4.8,d*.4),col('dash',(.34,.35,.39)),yaw)
    for piece in deck_geometry(track):
        cube('shoulder-deck',*piece[:6],col('deck',(.045,.05,.065)),*piece[6:])
    for chunk in track['chunks']:
        if chunk['nodes']:
            road_edges(track,orange,cream,chunk['nodes'][0],chunk['nodes'][1],'ribbon:'+chunk['id'])
    circuit_wear.wear(track,cube)            # tyre marks, patches, cracks and dirt on the asphalt (visual only)
    for i,piece in enumerate([] if modular_barriers(track,walls) else walls):
        cube('barrier',*piece[:6],steel if i%4<2 else dark,*piece[6:])
        x,y,z,w,h,d,yaw,pitch=piece
        cube('barrier-top',x,y+h/2+.03,z,w+.08,.08,d,orange,yaw)
    bridges=[r for r in track['shortcuts'] if r.get('kind','bridge') in ('bridge','drop')]
    for piece in [q for r in ([] if masonry else bridges) for q in route_geometry({'shortcuts':[r]})]:       # a masonry track builds its route decks in circuit_masonry.gallery
        cube('solo-deck',*piece[:6],col('bridge_deck',(.28,.12,.32)),*piece[6:])
        x,y,z,w,h,d,yaw,pitch=piece
        for sign in [-1,1]:
            offset=sign*(w/2-.15)
            cube('solo-neon',x+math.cos(yaw)*offset,y+h/2+.04,z-math.sin(yaw)*offset,.16,.05,d,col('bridge_edge',(1,.12,.65)),yaw,pitch)
        cube('solo-center',x,y+h/2+.04,z,.2,.05,d*.6,col('bridge_center',(1,.55,.08)),yaw,pitch)
        # Elevated deck supports, purely visual: falling costs speed on terrain below.
        for sign in [-1,1]:
            offset=sign*w*.4
            beam('solo-support',(x+math.cos(yaw)*offset,0,z-math.sin(yaw)*offset),
                (x+math.cos(yaw)*offset,max(.1,y),z-math.sin(yaw)*offset),.13,col('bridge_post',steel))
    for route in ([] if masonry else bridges):
        for n,p in enumerate(route['points']):
            if n==len(route['points'])-1: continue
            q=route['points'][n+1]; yaw=math.atan2(q['x']-p['x'],q['z']-p['z'])
            for sign in [-1,1]:
                x,z=p['x']+math.cos(yaw)*sign*3,p['z']-math.sin(yaw)*sign*3
                beam('solo-light-post',(x,p['y'],z),(x,p['y']+4.2,z),.13,col('bridge_post',steel))
                for h in [1,2,3,4]: cube('solo-light',x,p['y']+h,z,.24,.38,.24,col('bridge_edge',(1,.12,.65)))
    for ramp_index,piece in enumerate(ramps):
        variant=track['ramps'][ramp_index].get('variant')       # a palette may colour the edge of a ramp by its variant (ramp_edge_normal, ramp_edge_risk): the colour code of the safe and the risky ramp
        cube('launch-deck',*piece[:6],col('ramp_deck',(.17,.075,.05)),*piece[6:])
        x,y,z,w,h,d,yaw,pitch=piece
        rotation=Euler((pitch,0,yaw)).to_matrix()
        for side in [-1,1]:
            offset=rotation@Vector((side*(w/2-.18),0,h/2+.035))
            cube('ramp-edge',x+offset.x,y+offset.z,z-offset.y,.12,.04,d*.94,col('ramp_edge_'+str(variant),col('ramp_edge',(1,.38,.055))),yaw,pitch)
        # Broad white chevrons lie on the ramp plane and communicate its launch direction.
        for forward in [-d*.24,0,d*.24]:
            for side in [-1,1]:
                offset=rotation@Vector((side*min(.72,w*.16),-forward,h/2+.04))
                mark=cube('launch-chevron',x+offset.x,y+offset.z,z-offset.y,min(1.9,w*.4),.035,.18,col('ramp_mark',cream))
                mark.rotation_euler=(rotation@Matrix.Rotation(side*.45,3,'Z')).to_euler()
    for pad in track['boost_pads']:
        p=track['points'][pad['node']-1]; q=track['points'][pad['node']%len(track['points'])]
        yaw=math.atan2(q['x']-p['x'],q['z']-p['z'])
        if pad.get('kind') or pad.get('length'):
            circuit_w1.pad_decal(track,pad,cube); continue
        cube('boost-platform',p['x'],.04,p['z'],7,.06,3,(.1,.7,.88),yaw)
        for offset in [-.8,0,.8]:
            for sign in [-1,1]:
                # Two diagonal strips form a readable chevron.
                dx,dz=sign*.9,offset
                cube('boost-chevron',p['x']+math.cos(yaw)*dx+math.sin(yaw)*dz,.08,p['z']-math.sin(yaw)*dx+math.cos(yaw)*dz,2,.035,.2,cream,yaw+sign*.45)
    circuit_features.landing_strips(track,cube)
    circuit_features.pulse_lanes(track,cube)
    if masonry:
        circuit_masonry.corridor_floor(track,cube,col); circuit_masonry.gallery(track,cube,col); circuit_masonry.ramp_bodies(track,cube,mesh_object,col)
        circuit_masonry.approach(track,cube,col); circuit_masonry.hazard_marks(track,cube,col); circuit_masonry.deck_gaps(track,cube,col)
        if circuit_masonry.steel(track): circuit_masonry.fork_marks(track,cube,col); circuit_masonry.terminals(track,cube,col)       # the industrial variant: painted lanes at the mouths and striped barrier terminals
    else:
        circuit_features.corridors(track,cube)
    circuit_features.pit_lane(track,cube)
    circuit_features.mosh_arena(track,cube,cylinder)
    circuit_features.tunnel_floor(track,cube)
    circuit_w1.track_extras(track,cube,cylinder,beam,col)
    report=circuit_chunks.export_chunks(track,ROOT/paths.glb_dir,CHUNK_FILTER)
    print('CIRCUIT CHUNKS',paths.id,json.dumps(report))
    if not CHUNK_FILTER: (ROOT/paths.report).write_text(json.dumps(report,indent=2)+'\n')
    return report

def spark():
    clear()
    # A tiny opaque low-poly shard, reused by a fixed-size runtime pool.
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.1)
    obj=bpy.context.object; obj.scale=(.55,.55,2.7)
    color_mesh(obj,(1,1,1)); export('spark')

OUT.mkdir(parents=True,exist_ok=True)
MODULES={'circuit_features':'tools/blender/circuit_features.py','circuit_chunks':'tools/blender/circuit_chunks.py',
    'circuit_wear':'tools/blender/circuit_wear.py','circuit_masonry':'tools/blender/circuit_masonry.py','track_geometry':'tools/asset_import/track_geometry.py'}

def write_manifest(paths,chunk_report):
    track=json.loads((ROOT/paths.track_json).read_text())
    manifest={'track_geometry_sha256':signature(track),
        'landmark_sources_sha256':landmark_source_hashes(track),
        'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'props_sha256':hashlib.sha256((ROOT/'tools/blender/metal_props.py').read_bytes()).hexdigest(),
        'generator_sha256':hashlib.sha256((ROOT/'tools/asset_import/generate.py').read_bytes()).hexdigest(),
        'modules_sha256':{k:hashlib.sha256((ROOT/v).read_bytes()).hexdigest() for k,v in MODULES.items()},
        'chunk_triangles':{k:v['triangles'] for k,v in chunk_report.items()},
        'blender_version':bpy.app.version_string}
    (ROOT/paths.manifest).parent.mkdir(parents=True,exist_ok=True)
    (ROOT/paths.manifest).write_text(json.dumps(manifest,indent=2)+'\n')

# Usage (after `--`): no arguments rebuilds everything; `--track <id>` rebuilds only that circuit
# (repeatable); `--kit` also re-exports approved kit .blend files (needed after authoring a module).
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
only=[args[i+1] for i,a in enumerate(args) if a=='--track']
# Review aid: `--chunks c08_cloister,c09_ruined_gallery` exports only those chunks (the others, the report and the manifest stay as they are, so ./tools/validate flags the track as stale until a full build)
CHUNK_FILTER=args[args.index('--chunks')+1].split(',') if '--chunks' in args else None
from anime_polish import export_approved
selected=[t for t in track_paths.tracks(ROOT) if not only or t.id in only]
if only:
    if '--kit' in args: export_approved()
    build()
else:
    export_approved(); build(); kart(); spark()
for paths in selected:
    report=circuit(paths)
    if not CHUNK_FILTER: write_manifest(paths,report)
print('ASSET BUILD COMPLETE:','tracks '+', '.join(t.id for t in selected) if only else 'kart.glb, circuit chunks, track.lua, circuit.collection')
