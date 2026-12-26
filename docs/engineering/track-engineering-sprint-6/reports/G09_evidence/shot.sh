#!/bin/sh
# g09-shot.sh NAME WAIT_SECONDS [engine --config values...]: one still of a razorline_riot review start on a private display, software Vulkan, empty user folder. Start inside `unshare -rn`.
S=/tmp/claude-1000/s/990409388943/scratchpad
R=~/dev/github/riff-racers
NAME=$1; WAIT=$2; shift 2
ARGS=""
for c in "$@"; do ARGS="$ARGS --config=$c"; done
Xvfb :151 -screen 0 ${SIZE:-1280x720}x24 >$S/g09-xvfb.log 2>&1 &
X=$!
for i in 1 2 3 4 5 6 7 8 9 10; do DISPLAY=:151 xdpyinfo >/dev/null 2>&1 && break; sleep 1; done
cd $R || exit 1
env -u WAYLAND_DISPLAY DISPLAY=:151 HOME=$S/g09-home XDG_CONFIG_HOME=$S/g09-home/.config XDG_DATA_HOME=$S/g09-home/.local XDG_CACHE_HOME=$S/g09-home/.cache \
    VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json ALSOFT_DRIVERS=null DM_SERVICE_PORT=dynamic \
    build/engines/debug/combined/x86_64-linux/dmengine --graphics-adapter=vulkan --config=display.fullscreen=0 --config=racing.menu_window=${SIZE:-1280x720} \
    --config=display.width=1280 --config=display.height=${HEIGHT:-720} --config=display.high_dpi=0 $ARGS build/default/game.projectc >$S/g09-shots/$NAME.log 2>&1 &
E=$!
sleep $WAIT
kill -0 $E 2>/dev/null || echo "engine ended early"
DISPLAY=:151 import -window root $S/g09-shots/$NAME.png
kill $E 2>/dev/null; wait $E 2>/dev/null
kill $X
