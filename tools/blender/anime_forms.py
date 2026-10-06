"""Reusable shape helpers; legacy defaults reconstruct historical assets.
New asset resolution is chosen for silhouette/deformation under docs/art-style.md.

Inputs are game metres, Y-up / +Z-front (converted with metal_kit_geometry.point).
Every object gets the canonical `Surface` material and a CORNER `Color` attribute:
RGB = palette, alpha = surface code (see SURFACE). Codes are constant per face so the
shader never interpolates between surface types; RGB may carry authored gradients.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from metal_kit_geometry import point

# COLOR_0 alpha surface codes (game/render/lowpoly.fp). Never transparency.
SURFACE={'emissive':0.0,'hair':.25,'metal':.5,'skin':.625,'paint':.75,'satin':.75,'matte':1.0}

def _material():
    mat=bpy.data.materials.get('Surface') or bpy.data.materials.new('Surface')
    return mat

def _link(obj):
    scene=bpy.context.scene
    target=scene.collection.children[0] if scene.collection.children else scene.collection
    target.objects.link(obj)

def build(name,verts,faces,color=(.5,.5,.5),surface='matte',smooth=True,subsurf=0,
          sharp_angle=None,crease_edges=None,recalc=True,prepaint=None,face_colors=None):
    """Create a VIS_ mesh from Blender-space verts; optional applied subdivision."""
    data=bpy.data.meshes.new(name); data.from_pydata(verts,[],faces); data.update()
    bm=bmesh.new(); bm.from_mesh(data)
    if recalc: bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if crease_edges:
        layer=bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
        bm.verts.ensure_lookup_table()
        wanted={tuple(sorted(e)) for e in crease_edges}
        for e in bm.edges:
            if tuple(sorted(v.index for v in e.verts)) in wanted: e[layer]=1.0
    bm.to_mesh(data); bm.free()
    obj=bpy.data.objects.new('VIS_'+name,data); _link(obj)
    data.materials.append(_material())
    # Painting the cage before subdivision keeps color-block borders on edge loops.
    paint(obj,prepaint or (lambda p,n: color),surface,per_face=True)
    if face_colors:
        attr=data.color_attributes['Color']; code=SURFACE[surface]
        for poly,rgb in zip(data.polygons,face_colors):
            if rgb is None: continue
            for li in poly.loop_indices: attr.data[li].color=(rgb[0],rgb[1],rgb[2],code)
    if subsurf:
        bpy.context.view_layer.objects.active=obj
        mod=obj.modifiers.new('Sculpted contour','SUBSURF'); mod.levels=subsurf; mod.render_levels=subsurf
        with bpy.context.temp_override(object=obj,active_object=obj):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    shade(obj,smooth,sharp_angle)
    return obj

def shade(obj,smooth=True,sharp_angle=None):
    bm=bmesh.new(); bm.from_mesh(obj.data)
    for f in bm.faces: f.smooth=smooth
    if sharp_angle is not None:
        for e in bm.edges:
            e.smooth=len(e.link_faces)==2 and e.calc_face_angle(0)<sharp_angle
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    return obj

def paint(obj,fn,surface='matte',per_face=False):
    """fn(position_game_space, normal_game_space) -> rgb or (rgb, surface_name).
    per_face=True evaluates RGB at face centres for crisp color-block divisions."""
    data=obj.data
    attr=data.color_attributes.get('Color') or data.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
    data.color_attributes.active_color=attr
    for poly in data.polygons:
        c=poly.center; n=poly.normal
        face_value=fn(Vector((c.x,c.z,-c.y)),Vector((n.x,n.z,-n.y)))
        code=SURFACE[surface]
        if isinstance(face_value,tuple) and len(face_value)==2 and isinstance(face_value[1],str):
            code=SURFACE[face_value[1]]
        for li in poly.loop_indices:
            v=c if per_face else data.vertices[data.loops[li].vertex_index].co
            value=face_value if per_face else fn(Vector((v.x,v.z,-v.y)),Vector((n.x,n.z,-n.y)))
            rgb=value[0] if isinstance(value,tuple) and len(value)==2 and isinstance(value[1],str) else value
            attr.data[li].color=(rgb[0],rgb[1],rgb[2],code)
    obj['surface_response']=code
    return obj

def project_onto(target,polygons,direction=(0,-1,0),lift=.004,name='decal',color=(1,1,1),surface='paint',depth=.004):
    """Cast each game-space point of each polygon along direction onto target and build a
    thin closed (manifold) decal slab that conforms to the surface. Keep polygons small."""
    from mathutils.bvhtree import BVHTree
    deps=bpy.context.evaluated_depsgraph_get(); tree=BVHTree.FromObject(target,deps)
    d=point(direction).normalized(); verts=[]; faces=[]
    for poly in polygons:
        top=[]; normal=Vector(); hits=[]
        for q in poly:
            hit,nrm,_,_=tree.ray_cast(point(q),d)
            if hit is None: raise ValueError('decal point missed target: %r'%(q,))
            hits.append((hit,nrm)); normal+=nrm
        a,b,c=(h for h,_ in hits[:3])
        order=list(range(len(hits)))
        # Wind each decal face to agree with the surface it sits on (culling is on).
        if (b-a).cross(c-a).dot(normal)<0: order.reverse()
        base=len(verts); k=len(order)
        for i in order: verts.append(hits[i][0]+hits[i][1]*lift)
        for i in order: verts.append(hits[i][0]+hits[i][1]*(lift-depth))
        faces.append(tuple(base+i for i in range(k)))
        faces.append(tuple(base+k+i for i in reversed(range(k))))
        faces.extend((base+i,base+k+i,base+k+(i+1)%k,base+(i+1)%k) for i in range(k))
    return build(name,verts,faces,color,surface,True,recalc=False)

def decal_fan(target,outline,direction=(0,0,-1),lift=.002,name='decal',color=(1,1,1),surface='paint',
              depth=.0015,gradient=None):
    """Closed thin decal for curved faces: outline (game-space ray origins) is projected
    with a centre fan so it hugs curvature. gradient(p)->rgb optionally recolors."""
    from mathutils.bvhtree import BVHTree
    deps=bpy.context.evaluated_depsgraph_get(); tree=BVHTree.FromObject(target,deps)
    d=point(direction).normalized()
    centre=tuple(sum(q[i] for q in outline)/len(outline) for i in range(3))
    hits=[]
    for q in [centre]+list(outline):
        hit,nrm,_,_=tree.ray_cast(point(q),d)
        if hit is None: raise ValueError('decal point missed target: %r'%(q,))
        hits.append((hit,nrm))
    k=len(outline); normal=sum((n for _,n in hits),Vector())
    order=list(range(1,k+1))
    a,b,c=hits[0][0],hits[1][0],hits[2][0]
    if (b-a).cross(c-a).dot(normal)<0: order.reverse()
    verts=[h+n*lift for h,n in hits]+[h+n*(lift-depth) for h,n in hits]
    off=k+1; faces=[]
    for i in range(k):
        p0,p1=order[i],order[(i+1)%k]
        faces.append((0,p0,p1)); faces.append((off,off+p1,off+p0))
        faces.append((p0,off+p0,off+p1,p1))
    obj=build(name,verts,faces,color,surface,True,recalc=False)
    if gradient: paint(obj,lambda p,n: gradient(p),surface)
    return obj

def decal_band(target,lower,upper,direction=(0,0,-1),lift=.002,name='decal',color=(1,1,1),surface='matte',depth=.0015):
    """Closed thin band decal (lash lines, brows, mouths): quads between two equal-length
    game-space polylines of ray origins, projected onto target."""
    from mathutils.bvhtree import BVHTree
    deps=bpy.context.evaluated_depsgraph_get(); tree=BVHTree.FromObject(target,deps)
    d=point(direction).normalized(); k=len(lower); hits=[]
    for q in list(lower)+list(upper):
        hit,nrm,_,_=tree.ray_cast(point(q),d)
        if hit is None: raise ValueError('decal point missed target: %r'%(q,))
        hits.append((hit,nrm))
    normal=sum((n for _,n in hits),Vector())
    L=list(range(k)); U=list(range(k,2*k))
    a,b,c=hits[L[0]][0],hits[L[1]][0],hits[U[1]][0]
    if (b-a).cross(c-a).dot(normal)<0: L.reverse(); U.reverse()
    verts=[h+n*lift for h,n in hits]+[h+n*(lift-depth) for h,n in hits]
    o=2*k; faces=[]
    for i in range(k-1):
        faces.append((L[i],L[i+1],U[i+1],U[i]))
        faces.append((o+U[i],o+U[i+1],o+L[i+1],o+L[i]))
        faces.append((L[i+1],L[i],o+L[i],o+L[i+1]))
        faces.append((U[i],U[i+1],o+U[i+1],o+U[i]))
    faces.append((U[0],L[0],o+L[0],o+U[0])); faces.append((L[-1],U[-1],o+U[-1],o+L[-1]))
    return build(name,verts,faces,color,surface,True,recalc=False)

def strip(points,width):
    """Quads along a polyline of game (x,y,z) points, offset sideways in x/z plane."""
    out=[]
    for a,b in zip(points,points[1:]):
        dx,dz=b[0]-a[0],b[2]-a[2]; length=math.hypot(dx,dz) or 1
        ox,oz=-dz/length*width/2,dx/length*width/2
        out.append([(a[0]-ox,a[1],a[2]-oz),(a[0]+ox,a[1],a[2]+oz),(b[0]+ox,b[1],b[2]+oz),(b[0]-ox,b[1],b[2]-oz)])
    return out

def loft(name,sections,color=(.5,.5,.5),surface='matte',caps=True,subsurf=0,smooth=True,
         sharp_angle=None,crease_rows=(),prepaint=None,grid=None):
    """grid(row, column) -> rgb|None colors cage faces by loft indices (exact borders)."""
    """sections: list of rings, each a list of game-space (x,y,z) points, equal counts."""
    count=len(sections[0]); verts=[point(p) for ring in sections for p in ring]
    faces=[(j*count+i,j*count+(i+1)%count,(j+1)*count+(i+1)%count,(j+1)*count+i)
           for j in range(len(sections)-1) for i in range(count)]
    if caps:
        faces.append(tuple(reversed(range(count))))
        last=(len(sections)-1)*count; faces.append(tuple(range(last,last+count)))
    crease=[(j*count+i,j*count+(i+1)%count) for j in crease_rows for i in range(count)]
    colors=None
    if grid:
        colors=[grid(j,i) for j in range(len(sections)-1) for i in range(count)]+[None,None]
    return build(name,verts,faces,color,surface,smooth,subsurf,sharp_angle,crease,prepaint=prepaint,face_colors=colors)

def rounded_rect(cx,cy,hw,hh,r,n=3,taper=0.0):
    """Closed rounded-rectangle ring in a plane (x,y), counter-clockwise from the bottom.
    taper narrows the top edge (0..1). Returns 4*(n+1) points."""
    pts=[]
    corners=[(hw-r,-hh+r,-90),(hw*(1-taper)-r,hh-r,0),(-hw*(1-taper)+r,hh-r,90),(-hw+r,-hh+r,180)]
    for x,y,start in corners:
        for k in range(n+1):
            a=math.radians(start+90*k/n)
            pts.append((cx+x+r*math.cos(a),cy+y+r*math.sin(a)))
    return pts

def section(z,profile):
    return [(x,y,z) for x,y in profile]

def sweep(name,path,radii,color=(.5,.5,.5),surface='matte',sides=8,flatten=1.0,
          twist=0.0,up=(0,1,0),cap_tip=True,smooth=True,colors=None):
    """Tapered tube along a game-space polyline. radii per path point (0 allowed at tip).
    flatten scales the tube's local 'up' axis (ribbon-like hair locks). colors: optional
    per-path-point rgb gradient."""
    path=[Vector(p) for p in path]; n=len(path)
    tangents=[]
    for i in range(n):
        a=path[max(0,i-1)]; b=path[min(n-1,i+1)]; tangents.append((b-a).normalized())
    ref=Vector(up)
    if abs(ref.dot(tangents[0]))>.95: ref=Vector((1,0,0))
    normal=(ref-tangents[0]*ref.dot(tangents[0])).normalized()
    rings=[]
    for i in range(n):
        if i>0:
            # Parallel transport keeps the ribbon orientation smooth along curved paths.
            axis=tangents[i-1].cross(tangents[i])
            if axis.length>1e-6:
                angle=tangents[i-1].angle(tangents[i])
                normal=Matrix.Rotation(angle,3,axis.normalized())@normal
        binormal=tangents[i].cross(normal).normalized()
        rot=twist*i/max(1,n-1)
        u=normal*math.cos(rot)+binormal*math.sin(rot); w=tangents[i].cross(u).normalized()
        ring=[]
        for k in range(sides):
            a=math.tau*k/sides
            ring.append(path[i]+w*(radii[i]*math.cos(a))+u*(radii[i]*flatten*math.sin(a)))
        rings.append(ring)
    verts=[point(p) for ring in rings for p in ring]
    faces=[(j*sides+i,j*sides+(i+1)%sides,(j+1)*sides+(i+1)%sides,(j+1)*sides+i)
           for j in range(n-1) for i in range(sides)]
    faces.append(tuple(reversed(range(sides))))
    last=(n-1)*sides; faces.append(tuple(range(last,last+sides)))
    obj=build(name,verts,faces,color,surface,smooth)
    if colors:
        # Gradient by nearest path parameter (game space).
        def grad(p,nrm):
            best=min(range(n),key=lambda i:(path[i]-p).length_squared)
            return colors[best]
        paint(obj,grad,surface)
    return obj

def bezier(p0,p1,p2,p3,steps):
    out=[]
    for i in range(steps):
        t=i/(steps-1); s=1-t
        out.append(tuple(s*s*s*a+3*s*s*t*b+3*s*t*t*c+t*t*t*d for a,b,c,d in zip(p0,p1,p2,p3)))
    return out

def ellipsoid(name,center,radii,color=(.5,.5,.5),surface='matte',segments=16,rings=10,deform=None):
    verts=[]; faces=[]
    for j in range(1,rings):
        phi=math.pi*j/rings
        for i in range(segments):
            th=math.tau*i/segments
            local=Vector((math.sin(phi)*math.cos(th),math.cos(phi),math.sin(phi)*math.sin(th)))
            if deform: local=deform(local)
            verts.append(point(tuple(c+r*l for c,r,l in zip(center,radii,local))))
    top=Vector((0,1,0)); bottom=Vector((0,-1,0))
    if deform: top=deform(top); bottom=deform(bottom)
    verts.append(point(tuple(c+r*l for c,r,l in zip(center,radii,top))))
    verts.append(point(tuple(c+r*l for c,r,l in zip(center,radii,bottom))))
    t=len(verts)-2; b=len(verts)-1
    for j in range(rings-2):
        for i in range(segments):
            a=j*segments+i; c=j*segments+(i+1)%segments
            faces.append((a,c,c+segments,a+segments))
    for i in range(segments):
        faces.append((t,(i+1)%segments,i))
        last=(rings-2)*segments
        faces.append((b,last+i,last+(i+1)%segments))
    return build(name,verts,faces,color,surface,True)

def triangles(objects):
    total=0
    for o in objects:
        o.data.calc_loop_triangles(); total+=len(o.data.loop_triangles)
    return total
