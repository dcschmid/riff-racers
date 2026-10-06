\
"""
Run inside Blender:
    blender file.blend --background --python quick_asset_report.py

Prints a compact report an agent can use for handoff.
"""

import bpy

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
tri_total = 0
materials = set()

for obj in meshes:
    mesh = obj.data
    # loop_triangles calculation does not modify topology
    mesh.calc_loop_triangles()
    tri_total += len(mesh.loop_triangles)
    for slot in obj.material_slots:
        if slot.material:
            materials.add(slot.material.name)

print("=== RIFF RACERS ASSET REPORT ===")
print("Mesh objects:", len(meshes))
print("Triangles:", tri_total)
print("Materials:", len(materials))
for obj in meshes:
    d = tuple(round(v, 3) for v in obj.dimensions)
    print(f"- {obj.name}: dims={d} materials={len(obj.material_slots)}")
