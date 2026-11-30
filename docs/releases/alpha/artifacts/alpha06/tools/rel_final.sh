#!/bin/bash
# Final-bundle smoke: fresh save profile, 1920x1080 on the Radeon (gamescope headless), real key presses, screenshots, process samples, clean quit.
S=<scratch>
label=$1
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json; unset WAYLAND_DISPLAY MANGOHUD
HOMEDIR="$S/home final $label"; rm -rf "$HOMEDIR" "$S/rel/$label"; mkdir -p "$HOMEDIR" "$S/rel/$label"
PLAN="sleep:12;shot:01-title;Escape:2;Return:2.5;Return:3;Return:3;Return:3;Return:5;sleep:8;Return:3;shot:02-grid;Return:3;sleep:14;F1:1;shot:03-after-f1;End:1;Delete:1;shot:04-after-end-delete;hold:Up:20;shot:g1;hold:Up:20;shot:g2;hold:Up:20;shot:g3;hold:Up:20;shot:g4;Escape:2.5;shot:05-pause;Down:.6;Down:.6;Down:.6;Down:.6;Down:.6;Return:2.5;shot:06-leave-confirm;Right:.8;Return:4;shot:07-mainmenu;Down:.6;Down:.6;Down:.6;Down:.6;Down:.6;Down:.6;Return:2.5;Right:.8;shot:08-quit-confirm;Return:5;sleep:3"
RIFF_SAMPLE=1 timeout 420 gamescope --backend headless -W 1920 -H 1080 -w 1920 -h 1080 -r 60 -- python3 "$S/release_play.py" "$S/fresh dir/Linux Test/RiffRacers" "$S/rel/$label" "$HOMEDIR" "$PLAN" > "$S/rel/$label.out" 2>&1
echo "$label rc=$?" >> "$S/rel/final.status"
