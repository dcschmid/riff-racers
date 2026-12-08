#!/bin/sh
# Runs the probe project in the pinned engine on a private display and takes one screenshot. Start inside `unshare -rn`.
S=/tmp/claude-1000/s/990409388943/scratchpad
R=~/dev/github/riff-racers
Xvfb :148 -screen 0 1280x720x24 >$S/g08-xvfb148.log 2>&1 &
X=$!
sleep 1
cd $R/build/scratch/g08/defold/build/default || exit 1
env -u WAYLAND_DISPLAY DISPLAY=:148 VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json LIBGL_ALWAYS_SOFTWARE=1 __GLX_VENDOR_LIBRARY_NAME=mesa ALSOFT_DRIVERS=null \
    $R/build/engines/debug/combined/x86_64-linux/dmengine ./game.projectc >$S/g08-engine.log 2>&1 &
E=$!
sleep 12
DISPLAY=:148 import -window root $R/build/scratch/g08/g08-defold.png
kill $E; wait $E 2>/dev/null
kill $X
