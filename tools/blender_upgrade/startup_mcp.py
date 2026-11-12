"""Startup script for ISOLATED MCP test instances (never used for the live session).
Enables the add-on from this instance's own BLENDER_USER_SCRIPTS and moves its server to MCP_TEST_PORT
so it can never collide with the live Blender on 9876. Telemetry stays off (add-on default + DISABLE_TELEMETRY on the server)."""
import os, bpy, addon_utils
port = int(os.environ.get("MCP_TEST_PORT", "9877"))
assert port != 9876, "refusing to use the live session port"
addon_utils.enable("blender_mcp", default_set=False, persistent=False)
bpy.context.scene.blendermcp_port = port
print(f"MCP_TEST_STARTUP blender={bpy.app.version_string} port={port} addon={bpy.context.preferences.addons.keys() and 'blender_mcp' in bpy.context.preferences.addons.keys()}", flush=True)
