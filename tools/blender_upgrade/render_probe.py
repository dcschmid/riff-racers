"""Sprint probe (read-only master, in-memory scene edits only): EEVEE still render of the Mika+kart master + animation playback determinism.
blender -b MASTER.blend [--gpu-backend X] --python render_probe.py -- OUT_DIR TAG"""
import bpy, sys, json, time, hashlib, math
from mathutils import Vector
out_dir, tag = sys.argv[sys.argv.index("--") + 1:][:2]
import os; os.makedirs(out_dir, exist_ok=True)
sc = bpy.data.scenes["mika-blaze"]; bpy.context.window.scene = sc
mesh = bpy.data.objects["MIKA_MESH"]; rig = bpy.data.objects["RIG_mika"]; kart = bpy.data.objects["EXP_kart-body"]
for o in (mesh, rig, kart):
    o.hide_set(False); o.hide_viewport = False; o.hide_render = False
    for c in o.users_collection: c.hide_viewport = False; c.hide_render = False
# --- animation determinism: evaluate drive_idle / drive_left / defeat on every frame, hash the pose matrices
res = {"tag": tag, "blender": bpy.app.version_string}
dg_hashes = {}; t0 = time.perf_counter(); nframes = 0
for name in ("drive_idle", "drive_left", "defeat"):
    act = bpy.data.actions[name]; rig.animation_data_create(); rig.animation_data.action = act
    if act.slots: rig.animation_data.action_slot = act.slots[0]
    h = hashlib.sha256()
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    for f in range(f0, f1 + 1):
        sc.frame_set(f); nframes += 1
        for pb in rig.pose.bones:
            h.update(",".join(f"{v:.5f}" for row in pb.matrix for v in row).encode())
    dg_hashes[name] = h.hexdigest()[:16]
res["anim_hashes"] = dg_hashes; res["anim_frames"] = nframes; res["anim_eval_s"] = round(time.perf_counter() - t0, 3)
# seated first frame for the still
rig.animation_data.action = bpy.data.actions["drive_idle"]; sc.frame_set(0)
# --- camera + light + world
objs = [mesh, kart]
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
mn = Vector((min(p[i] for p in pts) for i in range(3))); mx = Vector((max(p[i] for p in pts) for i in range(3)))
ctr = (mn + mx) / 2; size = max((mx - mn).length, 1.0)
cam_d = bpy.data.cameras.new("probe_cam"); cam_d.lens = 70
cam = bpy.data.objects.new("probe_cam", cam_d); sc.collection.objects.link(cam)
cam.location = ctr + Vector((size * 1.0, -size * 1.5, size * 0.45))
cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
sun_d = bpy.data.lights.new("probe_sun", "SUN"); sun_d.energy = 3.0
sun = bpy.data.objects.new("probe_sun", sun_d); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(35))
w = bpy.data.worlds.new("probe_world"); w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs["Color"].default_value = (0.35, 0.4, 0.5, 1); bg.inputs["Strength"].default_value = 1.0
sc.world = w
r = sc.render; r.engine = "BLENDER_EEVEE"; r.resolution_x = r.resolution_y = 720; r.resolution_percentage = 100
r.image_settings.file_format = "PNG"; r.film_transparent = False
try: sc.eevee.taa_render_samples = 32
except Exception as e: res["eevee_err"] = repr(e)
for o in sc.objects:
    if o.type in ("MESH", "ARMATURE", "LIGHT", "CAMERA") and o not in (mesh, rig, kart, cam, sun) and o.type == "MESH":
        o.hide_render = True            # render only driver + kart body
path = f"{out_dir}/render-{tag}.png"; r.filepath = path
times = []
for _i in range(int(os.environ.get("RP_REPEAT", "1"))):
    t = time.perf_counter(); bpy.ops.render.render(write_still=True); times.append(round(time.perf_counter() - t, 3))
res["render_s"] = times[0]; res["render_s_all"] = times
img = bpy.data.images.load(path); px = list(img.pixels); n = len(px) // 4
res["mean_rgb"] = [round(sum(px[i::4]) / n, 5) for i in range(3)]
res["nonblack_pct"] = round(100 * sum(1 for i in range(0, len(px), 4) if px[i] + px[i+1] + px[i+2] > 0.02) / n, 2)
res["png_sha"] = hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]
print("RENDERPROBE " + json.dumps(res))
