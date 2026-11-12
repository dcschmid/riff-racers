"""Sprint probe (read-only): summarize a .blend. Usage: blender -b FILE --python inspect_blend.py -- OUT.json"""
import bpy, sys, json
out_path = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
d = bpy.data
dg = bpy.context.evaluated_depsgraph_get()
tris = 0; meshes = []
for ob in bpy.context.scene.objects:
    if ob.type == "MESH":
        try:
            ev = ob.evaluated_get(dg); me = ev.to_mesh()
            t = sum(len(p.vertices) - 2 for p in me.polygons)
            ev.to_mesh_clear()
        except Exception as e:
            t = -1
        tris += max(t, 0); meshes.append((ob.name, t))
info = {
  "file": bpy.data.filepath, "file_version": list(d.version), "blender": bpy.app.version_string,
  "scenes": [s.name for s in d.scenes], "objects": len(d.objects), "meshes": len(d.meshes),
  "materials": [m.name for m in d.materials][:40], "n_materials": len(d.materials),
  "images": [(i.name, list(i.size), i.filepath[:80]) for i in d.images][:20],
  "armatures": [(a.name, len(a.bones)) for a in d.armatures],
  "actions": [(a.name, [round(a.frame_range[0]), round(a.frame_range[1])]) for a in d.actions][:80],
  "n_actions": len(d.actions), "collections": [c.name for c in d.collections][:60],
  "tris_scene_evaluated": tris, "fps": bpy.context.scene.render.fps,
  "frame_range": [bpy.context.scene.frame_start, bpy.context.scene.frame_end],
  "top_meshes": sorted(meshes, key=lambda x: -x[1])[:8],
  "modifiers": sorted({m.type for ob in d.objects for m in ob.modifiers}),
}
txt = json.dumps(info)
if out_path: open(out_path, "w").write(txt)
print("INSPECT " + txt[:3000])
