"""Sprint probe for Blender 5.3 features (D4 animation tools, D6 asset libraries, G3 stress). Read-only on masters; writes below the given scratch dir.
blender -b MASTER.blend --python feature_probe.py -- MODE OUTDIR     MODE: ops | rotconv | assetlib | stress"""
import bpy, sys, json, time, os, math, hashlib
mode, out = sys.argv[sys.argv.index("--") + 1:][:2]
os.makedirs(out, exist_ok=True)
res = {"blender": bpy.app.version_string, "mode": mode}

def rss_mib():
    for line in open("/proc/self/status"):
        if line.startswith("VmRSS:"): return round(int(line.split()[1]) / 1024, 1)

if mode == "ops":
    names = {}
    for mod in ("anim", "pose", "asset", "action", "armature"):
        m = getattr(bpy.ops, mod, None)
        names[mod] = sorted(n for n in dir(m) if not n.startswith("_")) if m else []
    res["ops"] = names

elif mode == "rotconv":
    rig = bpy.data.objects["RIG_mika"]; sc = bpy.data.scenes["mika-blaze"]; bpy.context.window.scene = sc
    base = bpy.data.actions["drive_left"]; act = base.copy(); act.name = "drive_left_rotconv_test"
    rig.animation_data_create(); rig.animation_data.action = act
    if act.slots: rig.animation_data.action_slot = act.slots[0]
    for o in bpy.context.view_layer.objects: o.select_set(False)
    rig.hide_set(False); rig.hide_viewport = False
    for c in rig.users_collection: c.hide_viewport = False
    rig.select_set(True); bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action='SELECT')
    def pose_hash(frames):
        h = []; 
        for f in frames:
            sc.frame_set(f); h.append([round(v, 5) for pb in rig.pose.bones for row in pb.matrix for v in row])
        return h
    frames = list(range(0, 24, 3)); before = pose_hash(frames)
    rp = bpy.ops.anim.rotation_mode_convert.get_rna_type().properties
    res["op_props"] = {p.identifier: [i.identifier for i in p.enum_items] if p.type == "ENUM" else p.type for p in rp if p.identifier != "rna_type"}
    modes = {}
    def convert(to):
        t = time.perf_counter(); r = bpy.ops.anim.rotation_mode_convert(mode=to); return round(time.perf_counter() - t, 4), sorted(r)
    try:
        res["to_euler"] = convert("XYZ"); mid = pose_hash(frames)
        res["rotation_modes_after"] = sorted({pb.rotation_mode for pb in rig.pose.bones})
        res["to_quat"] = convert("QUATERNION"); after = pose_hash(frames)
        dev = max(abs(a - b) for x, y in zip(before, after) for a, b in zip(x, y))
        dev_mid = max(abs(a - b) for x, y in zip(before, mid) for a, b in zip(x, y))
        res["max_pose_matrix_deviation_after_euler"] = round(dev_mid, 7); res["max_pose_matrix_deviation_roundtrip"] = round(dev, 7)
    except Exception as e:
        res["error"] = repr(e)[:400]

elif mode == "assetlib":
    # build a tiny isolated library: one object marked as asset with catalog metadata, saved to OUTDIR/testlib/helmet.asset.blend
    lib = os.path.join(out, "testlib"); os.makedirs(lib, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("HelmetAsset"); ob = bpy.data.objects.new("HelmetAsset", me)
    bpy.context.scene.collection.objects.link(ob)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.2); bm.to_mesh(me); bm.free()
    ob.asset_mark(); ob.asset_data.description = "sprint test asset"; ob.asset_data.tags.new("helmet"); ob.asset_data.tags.new("driver")
    path = os.path.join(lib, "helmet.asset.blend"); bpy.ops.wm.save_as_mainfile(filepath=path)
    # reload in a fresh file and link assets_only
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(path, link=True, assets_only=True) as (src, dst):
        dst.objects = src.objects
    res["linked"] = [(o.name, o.asset_data.description if o.asset_data else None, [t.name for t in o.asset_data.tags] if o.asset_data else None) for o in bpy.data.objects]
    res["library_file"] = path; res["bytes"] = os.path.getsize(path)

elif mode == "stress":
    from importlib import import_module
    mesh = bpy.data.objects["MIKA_MESH"]; rig = bpy.data.objects["RIG_mika"]; sc = bpy.data.scenes["mika-blaze"]; bpy.context.window.scene = sc
    for o in (mesh, rig):
        o.hide_set(False); o.hide_viewport = False
        for c in o.users_collection: c.hide_viewport = False
    rig.animation_data_create(); rig.animation_data.action = None; rig.data.pose_position = "REST"
    samples = []; t0 = time.perf_counter(); n = 40; sizes = set()
    for i in range(n):
        for o in bpy.context.view_layer.objects: o.select_set(False)
        mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = mesh
        p = os.path.join(out, "stress.glb")
        bpy.ops.export_scene.gltf(filepath=p, export_format="GLB", use_selection=True, export_apply=False, export_skins=True, export_animations=False, export_materials="EXPORT",
                                  export_vertex_color="NAME", export_vertex_color_name="Color", export_draco_mesh_compression_enable=(i % 2 == 1))
        sizes.add(os.path.getsize(p) // 1000)
        if i % 4 == 3:       # round-trip import into a scratch collection, then purge
            before = set(bpy.data.objects.keys()); bpy.ops.import_scene.gltf(filepath=p)
            for name in set(bpy.data.objects.keys()) - before: bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
            bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
        if i % 5 == 4: samples.append(rss_mib())
    res.update(exports=n, seconds=round(time.perf_counter() - t0, 2), rss_mib_samples=samples, glb_kb_distinct=sorted(sizes), rss_growth_mib=round(samples[-1] - samples[0], 1))
if mode in ("stress_export", "stress_import"):
    mesh = bpy.data.objects["MIKA_MESH"]; rig = bpy.data.objects["RIG_mika"]; sc = bpy.data.scenes["mika-blaze"]; bpy.context.window.scene = sc
    for o in (mesh, rig):
        o.hide_set(False); o.hide_viewport = False
        for c in o.users_collection: c.hide_viewport = False
    rig.animation_data_create(); rig.animation_data.action = None; rig.data.pose_position = "REST"
    def counts(): return {k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "armatures", "actions", "images", "materials")}
    p = os.path.join(out, mode + ".glb"); n = 30; samples = []; sizes = []; c0 = counts(); t0 = time.perf_counter()
    for o in bpy.context.view_layer.objects: o.select_set(False)
    mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = mesh
    bpy.ops.export_scene.gltf(filepath=p, export_format="GLB", use_selection=True, export_skins=True, export_animations=False, export_materials="EXPORT", export_vertex_color="NAME", export_vertex_color_name="Color")
    base_glb = os.path.join(out, "base.glb"); import shutil; shutil.copy(p, base_glb)
    for i in range(n):
        if mode == "stress_export":
            for o in bpy.context.view_layer.objects: o.select_set(False)
            mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = mesh
            bpy.ops.export_scene.gltf(filepath=p, export_format="GLB", use_selection=True, export_skins=True, export_animations=False, export_materials="EXPORT", export_vertex_color="NAME", export_vertex_color_name="Color", export_draco_mesh_compression_enable=(i % 2 == 1))
            sizes.append(os.path.getsize(p) // 1000)
        else:
            before = set(bpy.data.objects.keys()); bpy.ops.import_scene.gltf(filepath=base_glb)
            for name in set(bpy.data.objects.keys()) - before: bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
            bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
        if i % 5 == 4: samples.append(rss_mib())
    res.update(cycles=n, seconds=round(time.perf_counter() - t0, 2), rss_mib_samples=samples, datablocks_before=c0, datablocks_after=counts(), glb_kb_distinct=sorted(set(sizes)) or None)
    res["rss_growth_mib"] = round(samples[-1] - samples[0], 1)
print("PROBE " + json.dumps(res))
