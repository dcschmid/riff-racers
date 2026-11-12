"""Sprint qualification export (NOT a modelling script, never saves the master).

Runs inside Blender, opened with a master .blend:
  blender -b MASTER.blend --python export_matrix.py -- --asset ASSET --out DIR [--opts JSON] [--tag TAG]

Re-exports an existing, approved asset with the project's current exporter option set so the
same recipe can be run under Blender 5.2.2 / 5.2.4 / 5.3 and diffed with glbinfo.py.
Option base = tools/blender/mika_export.py::_export (+ the vertex-colour contract of the project).

ASSET:
  mika_mesh        MIKA_MESH + RIG_mika, rig at rest (the seated bind pose), no animation   (assets/blender/drivers/mika-blaze.blend)
  kart_body        EXP_kart-body                                                           (assets/blender/karts/hard-rock-kart.blend)
  clip:<action>    RIG_mika with the named action, baked ACTIVE_ACTIONS clip, no mesh
  chief_mesh       PitChiefMesh + PitChief rig at rest                                      (assets/blender/pit-crew-chief.blend)
  chief_clip:<a>   PitChief rig with the named action
  tech_mesh        PitTechnicianMesh + PitTechnician (rig object) at rest
  tech_clip:<a>    PitTechnicianRig with the named action
"""
import json
import sys
import time

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


asset = arg("--asset")
out_dir = arg("--out")
tag = arg("--tag", "run")
extra = json.loads(arg("--opts", "{}"))

BASE = dict(export_format="GLB", use_selection=True, use_active_scene=True, export_yup=True,
            export_apply=False, export_def_bones=False, export_draco_mesh_compression_enable=False,
            export_materials="EXPORT", export_vertex_color="NAME", export_vertex_color_name="Color")

SPEC = {
    "mika_mesh": ("MIKA_MESH", "RIG_mika"),
    "kart_body": ("EXP_kart-body", None),
    "chief_mesh": ("PitChiefMesh", "PitChief"),
    "tech_mesh": ("PitTechnicianMesh", "PitTechnician"),
}
RIGS = {"clip": "RIG_mika", "chief_clip": "PitChief", "tech_clip": "PitTechnician"}

sc = bpy.context.scene
if asset.startswith(tuple(RIGS)) and ":" in asset:
    kind, action_name = asset.split(":", 1)
    rig = bpy.data.objects[RIGS[kind]]
    mesh = None
    action = bpy.data.actions[action_name]
    # Playbook clip recipe (docs/reference_driver_replacement_playbook): ACTIVE_ACTIONS, baked, no skin, scene frame range.
    opts = dict(export_skins=False, export_animations=True, export_animation_mode="ACTIVE_ACTIONS",
                export_force_sampling=True, export_frame_range=True, export_optimize_animation_size=False)
    fname = f"{action_name}.glb"
else:
    mesh_name, rig_name = SPEC[asset]
    mesh = bpy.data.objects[mesh_name]
    rig = bpy.data.objects[rig_name] if rig_name else None
    action = None
    opts = dict(export_skins=bool(rig), export_animations=False)
    fname = {"mika_mesh": "mika-blaze.glb", "kart_body": "hard-rock-kart.glb",
             "chief_mesh": "pit-chief.glb", "tech_mesh": "pit-technician.glb"}[asset]

# make the right scene active (the masters hold several scratch scenes)
for s in bpy.data.scenes:
    if (mesh or rig).name in s.objects:
        bpy.context.window.scene = s
        sc = s
        break

if rig is not None:
    if rig.animation_data is None:
        rig.animation_data_create()
    if action is None:
        rig.animation_data.action = None
        rig.data.pose_position = "REST"
    else:
        rig.data.pose_position = "POSE"
        rig.animation_data.action = action
        if getattr(action, "slots", None):
            rig.animation_data.action_slot = action.slots[0]
        # clip length = the action's own range (scene range would truncate longer clips); in-memory only
        sc.frame_start = int(round(action.frame_range[0]))
        sc.frame_end = int(round(action.frame_range[1]))
for o in (mesh, rig):
    if o is not None:
        o.hide_set(False)          # view-layer hide silently blocks selection
        o.hide_viewport = False
        for c in o.users_collection:   # a hidden collection also blocks selection (in-memory only, never saved)
            c.hide_viewport = False
for o in bpy.context.view_layer.objects:
    o.select_set(False)
if mesh is not None:
    mesh.select_set(True)
if rig is not None:
    rig.select_set(True)
bpy.context.view_layer.objects.active = mesh or rig

supported = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
kw = dict(BASE)
kw.update(opts)
kw.update(extra)
missing = sorted(k for k in kw if k not in supported)
if missing:
    print("EXPORT_FAIL unsupported options:", missing)
    sys.exit(3)
import os
os.makedirs(out_dir, exist_ok=True)
path = os.path.join(out_dir, fname)
kw["filepath"] = path
t0 = time.perf_counter()
res = bpy.ops.export_scene.gltf(**kw)
dt = time.perf_counter() - t0
print("EXPORT_RESULT " + json.dumps({"tag": tag, "asset": asset, "blender": bpy.app.version_string, "result": sorted(res),
                                    "seconds": round(dt, 3), "path": path,
                                    "bytes": os.path.getsize(path) if os.path.exists(path) else None, "opts": extra}))
