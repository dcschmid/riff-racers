#!/usr/bin/env bash
# Start an isolated Blender GUI test instance with the MCP add-on on a private port.
#   launch_test_instance.sh BLENDER_BIN ADDON_FILE PORT PROFILE_DIR [extra blender args...]
# Prints the PID. Stop it with `kill <PID>` (exact PID, never by name).
set -euo pipefail
BIN="$1"; ADDON="$2"; PORT="$3"; PROF="$4"; shift 4
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$PROF/scr/addons" "$PROF/cfg" "$PROF/ext"
cp -f "$ADDON" "$PROF/scr/addons/blender_mcp.py"
export BLENDER_USER_CONFIG="$PROF/cfg" BLENDER_USER_SCRIPTS="$PROF/scr" BLENDER_USER_EXTENSIONS="$PROF/ext"
export BLENDERMCP_NO_UPDATE_CHECK=1 MCP_TEST_PORT="$PORT"
nohup "$HOME/.local/bin/$BIN" --factory-startup --window-geometry 60 60 1100 700 "$@" --python "$HERE/startup_mcp.py" \
  > "$PROF/blender.log" 2>&1 &
echo $!
