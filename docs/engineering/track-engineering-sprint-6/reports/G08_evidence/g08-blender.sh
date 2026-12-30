#!/bin/sh
# Blender on a private virtual display with software GL; the MCP add-on of the normal profile starts on 127.0.0.1:9876.
S=/tmp/claude-1000/s/990409388943/scratchpad
Xvfb :147 -screen 0 1280x800x24 >$S/g08-xvfb.log 2>&1 &
echo $! > $S/g08-xvfb.pid
env -u WAYLAND_DISPLAY DISPLAY=:147 XDG_SESSION_TYPE=x11 LIBGL_ALWAYS_SOFTWARE=1 __GLX_VENDOR_LIBRARY_NAME=mesa BLENDERMCP_NO_UPDATE_CHECK=1 \
    "$HOME/.local/opt/blender-5.3.0-linux-x64/blender" --gpu-backend opengl >$S/g08-blender.log 2>&1 &
echo $! > $S/g08-blender.pid
wait $!
kill "$(cat $S/g08-xvfb.pid)"
echo "blender ended"
