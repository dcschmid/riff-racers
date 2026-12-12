# Sent through `execute_blender_code` into a live Blender 5.3.0 (default scene), safe mode on. Builds, exports and saves the G08 test module.
import bpy, bmesh
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
# Blender Z-up, -Y forward: (min corner, max corner, linear RGB, response alpha of the Surface shader)
boxes = [
    ((-0.6, -0.6, 0.00), ( 0.6,  0.6, 0.15), (0.05, 0.05, 0.06), 1.00),   # base slab, matte
    ((-0.1, -0.1, 0.15), ( 0.1,  0.1, 2.15), (0.30, 0.32, 0.35), 0.50),   # post, metal
    ((-0.1, -0.9, 1.55), ( 0.1, -0.1, 1.75), (1.00, 0.35, 0.02), 0.00),   # nose pointing forward, emissive
    (( 0.1, -0.05, 1.75), (0.8,  0.05, 2.15), (0.60, 0.02, 0.03), 0.75),  # flag on +X, satin
]
bm = bmesh.new()
col = bm.loops.layers.float_color.new('Color')
for lo, hi, rgb, a in boxes:
    v = [bm.verts.new((x, y, z)) for z in (lo[2], hi[2]) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        for loop in bm.faces.new([v[i] for i in f]).loops:
            loop[col] = (rgb[0], rgb[1], rgb[2], a)
bm.normal_update()
me = bpy.data.meshes.new('g08-test-module')
bm.to_mesh(me); bm.free()
mat = bpy.data.materials.new('Surface')
mat.use_nodes = True
bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
attr = mat.node_tree.nodes.new('ShaderNodeVertexColor'); attr.layer_name = 'Color'
mat.node_tree.links.new(attr.outputs['Color'], bsdf.inputs['Base Color'])
me.materials.append(mat)
ob = bpy.data.objects.new('g08-test-module', me)
bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
root = '~/dev/github/riff-racers/build/scratch/g08/'
bpy.ops.export_scene.gltf(filepath=root + 'g08-test-module.glb', export_format='GLB', use_selection=True,
    export_materials='EXPORT', export_vertex_color='NAME', export_vertex_color_name='Color', export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=root + 'g08-test-module.blend')
