"""Split the combined circuit into frustum-cullable chunks and export one GLB per chunk.

Objects are assigned by their world position: the nearest racing node picks a node-range chunk,
objects far from the road go to a far-field quadrant, the ash field goes to 'ground'.
One Surface material and the COLOR_0 contract are unchanged.
"""
import bpy, math
from pathlib import Path
from anime_style import polish_surface

FAR_DISTANCE = 70.0


def chunk_of(track, x, z):
    nodes = track['points']
    best, index = 1e12, 1
    for i, p in enumerate(nodes, 1):
        d = (p['x'] - x) ** 2 + (p['z'] - z) ** 2
        if d < best:
            best, index = d, i
    if math.sqrt(best) > FAR_DISTANCE:
        g = track['ground']
        return 'far_' + ('n' if z >= g['z'] else 's') + ('e' if x >= g['x'] else 'w')
    for c in track['chunks']:
        if c['nodes'] and c['nodes'][0] <= index <= c['nodes'][1]:
            return c['id']
    raise ValueError('node outside every chunk: %d' % index)


def assign(track, objects):
    groups = {c['id']: [] for c in track['chunks']}
    for o in objects:
        if o.name.startswith('ash-field'):
            groups['ground'].append(o)
            continue
        if o.name.startswith('ribbon:'):
            groups[o.name.split(':')[1].split('.')[0]].append(o)
            continue
        loc = o.matrix_world.translation
        groups[chunk_of(track, loc.x, -loc.y)].append(o)
    return groups


def export_chunks(track, out_dir, only=None):
    bpy.context.view_layer.update()
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    groups = assign(track, objects)
    if only:
        groups = {cid: members for cid, members in groups.items() if cid in only}
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {}
    mat = bpy.data.materials.get('Surface') or bpy.data.materials.new('Surface')
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    vertex = nodes.get('Color Attribute') or next((n for n in nodes if n.type in ('VERTEX_COLOR', 'ATTRIBUTE')), None)
    if vertex is None:
        vertex = nodes.new('ShaderNodeVertexColor')
    # Blender 5.3's glTF importer creates a generic Attribute node (attribute_name) where 5.2 created the Color Attribute node (layer_name).
    if vertex.type == 'ATTRIBUTE':
        vertex.attribute_type = 'GEOMETRY'
        vertex.attribute_name = 'Color'
    else:
        vertex.layer_name = 'Color'
    mat.node_tree.links.new(vertex.outputs['Color'], nodes.get('Principled BSDF').inputs['Base Color'])
    for cid, members in groups.items():
        if not members:
            raise ValueError('empty visual chunk: ' + cid)
        bpy.ops.object.select_all(action='DESELECT')
        for o in members:
            polish_surface(o)
            o.select_set(True)
        bpy.context.view_layer.objects.active = members[0]
        if members[0].data.users > 1:      # a landmark copy shares its mesh with copies in other chunks
            members[0].data = members[0].data.copy()
        bpy.ops.object.join()
        obj = bpy.context.object
        obj.name = 'Surface'
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        for poly in obj.data.polygons:
            poly.material_index = 0
        for uv in list(obj.data.uv_layers):
            obj.data.uv_layers.remove(uv)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        obj.data.calc_loop_triangles()
        report[cid] = dict(objects=len(members), triangles=len(obj.data.loop_triangles))
        bpy.ops.export_scene.gltf(filepath=str(out_dir / f'metal-circuit-{cid}.glb'), export_format='GLB', use_selection=True,
                                  export_materials='EXPORT', export_vertex_color='NAME', export_vertex_color_name='Color', export_yup=True)
        bpy.data.objects.remove(obj, do_unlink=True)
    return report
