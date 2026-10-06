\
"""
Run inside Blender:
    blender file.blend --background --python validate_scene.py

Basic scene sanity checker for Riff Racers.
It intentionally avoids changing the scene.
"""

import bpy
import sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools'))
from validation.art_policy import check_modifier

errors = []
warnings = []

mesh_objects = [o for o in bpy.context.scene.objects if o.type == "MESH"]

if not mesh_objects:
    errors.append("Scene contains no mesh objects.")

for obj in mesh_objects:
    dims = obj.dimensions
    if min(dims) < 0:
        errors.append(f"{obj.name}: negative dimension reported.")
    if max(dims) > 500:
        warnings.append(f"{obj.name}: unusually large dimensions {tuple(round(x,3) for x in dims)} m.")
    if max(dims) < 0.001:
        warnings.append(f"{obj.name}: extremely small dimensions {tuple(round(x,6) for x in dims)} m.")
    if abs(obj.scale.x - 1.0) > 1e-4 or abs(obj.scale.y - 1.0) > 1e-4 or abs(obj.scale.z - 1.0) > 1e-4:
        warnings.append(f"{obj.name}: unapplied scale {tuple(round(x,4) for x in obj.scale)}.")
    obj.data.calc_loop_triangles()
    print(f"METRIC: {obj.name}: {len(obj.data.loop_triangles)} base triangles; {len(obj.data.materials)} material slots.")
    for modifier in obj.modifiers:
        try:check_modifier(modifier.type,obj.get('lod_level',0),obj.get('reduction_requested',False))
        except ValueError as exc:errors.append(f"{obj.name}: {exc}")

    # Basic duplicate-like warning by exact mesh datablock reuse is not an error.
    if obj.hide_render:
        warnings.append(f"{obj.name}: hidden from render; confirm whether it should export.")

print("=== RIFF RACERS SCENE VALIDATION ===")
for msg in warnings:
    print("WARN:", msg)
for msg in errors:
    print("ERROR:", msg)

print(f"Meshes: {len(mesh_objects)}")
print(f"Warnings: {len(warnings)}")
print(f"Errors: {len(errors)}")

if errors:
    raise SystemExit(2)
