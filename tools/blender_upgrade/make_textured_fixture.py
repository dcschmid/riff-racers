"""Sprint test fixture (NOT a project asset): procedurally textured low-poly crate with PBR maps, exported in texture-format variants.
blender -b --factory-startup --python make_textured_fixture.py -- OUTDIR [--size 512] [--variants png,webp,ktx2_fb,ktx2,ktx2_zstd]"""
import bpy, sys, os, json, time
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[0]; size = int(argv[argv.index("--size") + 1]) if "--size" in argv else 512
variants = (argv[argv.index("--variants") + 1].split(",") if "--variants" in argv else ["png"])
os.makedirs(out, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.5)); ob = bpy.context.active_object; ob.name = "TexCrate"
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.smart_project(); bpy.ops.object.mode_set(mode="OBJECT")
yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
rng = np.random.default_rng(7)
brick = ((np.floor(xx * 8) + np.floor(yy * 16)) % 2).astype(np.float32)
base = np.stack([0.55 + 0.35 * brick, 0.25 + 0.2 * xx, 0.15 + 0.5 * yy, np.ones_like(xx)], axis=-1)
base[..., :3] *= 0.85 + 0.15 * rng.random((size, size, 1)).astype(np.float32)
nx = np.sin(xx * 6.2831 * 8) * 0.25 + 0.04 * rng.standard_normal((size, size)).astype(np.float32); ny = np.cos(yy * 6.2831 * 16) * 0.25 + 0.04 * rng.standard_normal((size, size)).astype(np.float32)
nrm = np.stack([0.5 + nx, 0.5 + ny, np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1)) * 0.5 + 0.5, np.ones_like(xx)], axis=-1)
orm = np.stack([0.85 + 0.15 * brick, 0.35 + 0.4 * (1 - brick) + 0.05 * rng.random((size, size)).astype(np.float32), 0.05 + 0.1 * xx, np.ones_like(xx)], axis=-1)
def mkimg(name, arr, srgb):
    # write a real PNG, then load it again (a generated image packed without update() exports flat colour)
    im = bpy.data.images.new(name + "_gen", size, size, alpha=True, float_buffer=False)
    im.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    im.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32).ravel()); im.update()
    path = f"{out}/src_{name}.png"; im.filepath_raw = path; im.file_format = "PNG"; im.save()
    bpy.data.images.remove(im)
    im2 = bpy.data.images.load(path); im2.name = name; im2.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    return im2
ib, inn, io = mkimg("crate_basecolor", base, True), mkimg("crate_normal", nrm, False), mkimg("crate_orm", orm, False)
m = bpy.data.materials.new("CrateMat"); m.use_nodes = True; nt = m.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
tb = nt.nodes.new("ShaderNodeTexImage"); tb.image = ib
tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = inn
to = nt.nodes.new("ShaderNodeTexImage"); to.image = io
nm = nt.nodes.new("ShaderNodeNormalMap"); sep = nt.nodes.new("ShaderNodeSeparateColor")
nt.links.new(tb.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
nt.links.new(to.outputs["Color"], sep.inputs["Color"]); nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"]); nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
ob.data.materials.append(m)
bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True)
base_opts = dict(export_format="GLB", use_selection=True, export_yup=True, export_materials="EXPORT", export_image_format="AUTO", export_tangents=False)
supported = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
V = {"png": {}, "webp": dict(export_image_add_compressed_images=True, export_compressed_images_type="WEBP", export_compressed_images_fallback=True),
     "ktx2_fb": dict(export_image_add_compressed_images=True, export_compressed_images_type="KTX2", export_compressed_images_fallback=True),
     "ktx2": dict(export_image_add_compressed_images=True, export_compressed_images_type="KTX2", export_compressed_images_fallback=False),
     "ktx2_zstd": dict(export_image_add_compressed_images=True, export_compressed_images_type="KTX2", export_compressed_images_fallback=False, export_use_ktx_compression=True, export_ktx_zstd_level=10)}
res = []
for v in variants:
    kw = dict(base_opts); kw.update(V[v]); miss = [k for k in kw if k not in supported]
    if miss: print("SKIP", v, "unsupported", miss); continue
    kw["filepath"] = f"{out}/crate_{v}.glb"; t = time.perf_counter()
    try:
        r = bpy.ops.export_scene.gltf(**kw); dt = time.perf_counter() - t
        res.append({"variant": v, "blender": bpy.app.version_string, "ok": "FINISHED" in r, "seconds": round(dt, 3), "bytes": os.path.getsize(kw["filepath"])})
    except Exception as e: res.append({"variant": v, "ok": False, "error": repr(e)[:300]})
print("FIXTURE " + json.dumps(res))
