"""Sprint probe: dump glTF import/export operator properties (name, type, default, enum items, description) to JSON.
blender -b --factory-startup --python dump_gltf_ops.py -- OUT.json"""
import bpy, sys, json
out = sys.argv[sys.argv.index("--") + 1]
def dump(op):
    res = {}
    for p in op.get_rna_type().properties:
        if p.identifier == "rna_type": continue
        e = {"type": p.type, "desc": p.description[:200]}
        try:
            if p.type == "ENUM":
                e["items"] = [i.identifier for i in p.enum_items]
                e["default"] = p.default
            elif p.type in ("INT", "FLOAT", "BOOLEAN", "STRING"):
                e["default"] = p.default if not getattr(p, "is_array", False) and getattr(p, "array_length", 0) == 0 else list(p.default_array)
        except Exception as ex:
            e["default_err"] = repr(ex)
        res[p.identifier] = e
    return res
import io_scene_gltf2
data = {"blender": bpy.app.version_string, "gltf_addon": list(io_scene_gltf2.bl_info["version"]),
        "export": dump(bpy.ops.export_scene.gltf), "import": dump(bpy.ops.import_scene.gltf)}
json.dump(data, open(out, "w"), indent=1, sort_keys=True)
print("DUMPED", out, len(data["export"]), len(data["import"]))
