"""Sprint probe (not a modelling script): report GPU backend/device of a GUI Blender session, then quit.
Run: blender-X --gpu-backend vulkan|opengl --python gui_gpu_probe.py   (isolated profile via BLENDER_USER_* env)."""
import bpy, gpu, json, sys

def report():
    out = {"blender": bpy.app.version_string, "backend": gpu.platform.backend_type_get(),
           "renderer": gpu.platform.renderer_get(), "vendor": gpu.platform.vendor_get(),
           "version": gpu.platform.version_get(), "device_type": gpu.platform.device_type_get()}
    try:
        out["pref_backend"] = bpy.context.preferences.system.gpu_backend
    except Exception as e:
        out["pref_backend_err"] = repr(e)
    for name in ("gpu_preferred_device", "gpu_preferred_device_vulkan", "vulkan_device"):
        if hasattr(bpy.context.preferences.system, name):
            out[name] = str(getattr(bpy.context.preferences.system, name))
    out["screens"] = [w.screen.name for w in bpy.context.window_manager.windows]
    # EEVEE material-preview capable? set one 3D view to material preview and redraw once
    print("GPUPROBE " + json.dumps(out), flush=True)
    bpy.ops.wm.quit_blender()
    return None

bpy.app.timers.register(report, first_interval=4.0)
