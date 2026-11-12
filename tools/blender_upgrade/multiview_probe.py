"""Sprint probe: render driver and kart masters from the review views (front/side/back/top/threequarter) and RECORD the real cameras.
blender -b assets/blender/drivers/mika-blaze.blend [--gpu-backend X] --python multiview_probe.py -- OUTDIR TAG
Writes OUTDIR/<set>_<view>_<TAG>.png and OUTDIR/cameras_<TAG>.json (matrix_world per render camera). In-memory scene edits only; the master is never saved."""
import bpy, sys, json, os, math, time
from mathutils import Vector
out, tag = sys.argv[sys.argv.index("--") + 1:][:2]
os.makedirs(out, exist_ok=True)
sc = bpy.data.scenes["mika-blaze"]; bpy.context.window.scene = sc
sets = {"driver": ["MIKA_MESH"], "kart": ["EXP_kart-body"]}
rig = bpy.data.objects["RIG_mika"]; rig.animation_data_create(); rig.animation_data.action = None; rig.data.pose_position = "REST"
for names in sets.values():
    for n in names:
        o = bpy.data.objects[n]; o.hide_set(False); o.hide_viewport = False; o.hide_render = False
        for c in o.users_collection: c.hide_viewport = False; c.hide_render = False
for o in sc.objects:
    if o.type == "MESH" and o.name not in sum(sets.values(), []): o.hide_render = True
sun_d = bpy.data.lights.new("mv_sun", "SUN"); sun_d.energy = 3.0
sun = bpy.data.objects.new("mv_sun", sun_d); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(35))
w = bpy.data.worlds.new("mv_world"); w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs["Color"].default_value = (0.35, 0.4, 0.5, 1); sc.world = w
r = sc.render; r.engine = "BLENDER_EEVEE"; r.resolution_x = r.resolution_y = 480; r.image_settings.file_format = "PNG"
try: sc.eevee.taa_render_samples = 16
except Exception: pass
VIEWS = {"front": ((0, -1, 0), True), "side": ((1, 0, 0), True), "back": ((0, 1, 0), True), "top": ((0, 0, 1), True), "threequarter": ((-0.55, -0.75, 0.38), False)}
cams = {}
for setname, names in sets.items():
    objs = [bpy.data.objects[n] for n in names]
    dg = bpy.context.evaluated_depsgraph_get(); evs = [o.evaluated_get(dg) for o in objs]      # evaluated (posed) bounds, not the bind-frame mesh data
    pts = [e.matrix_world @ Vector(c) for e in evs for c in e.bound_box]
    mn = Vector((min(p[i] for p in pts) for i in range(3))); mx = Vector((max(p[i] for p in pts) for i in range(3))); ctr = (mn + mx) / 2; size = max(mx - mn)
    for o in sc.objects:
        if o.type == "MESH" and o.name not in sum(sets.values(), []): continue
    for o in objs: o.hide_render = False
    for other, onames in sets.items():
        if other != setname:
            for n in onames: bpy.data.objects[n].hide_render = True
    for view, (d, ortho) in VIEWS.items():
        cd = bpy.data.cameras.new(f"mv_{setname}_{view}"); cd.type = "ORTHO" if ortho else "PERSP"; cd.ortho_scale = size * 1.25; cd.lens = 70
        cam = bpy.data.objects.new(f"mv_{setname}_{view}", cd); sc.collection.objects.link(cam)
        dv = Vector(d).normalized(); cam.location = ctr + dv * (size * 4 if not ortho else 12)
        cam.rotation_euler = (0, 0, 0) if view == "top" else (-dv).to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam; bpy.context.view_layer.update()
        m = cam.matrix_world
        cams[f"{setname}_{view}"] = {"type": cd.type, "matrix_world": [[round(m[i][j], 6) for j in range(4)] for i in range(4)]}
        r.filepath = os.path.join(out, f"{setname}_{view}_{tag}.png"); bpy.ops.render.render(write_still=True)
json.dump(cams, open(os.path.join(out, f"cameras_{tag}.json"), "w"), indent=1)
print("MULTIVIEW done", tag, len(cams))
