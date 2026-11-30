#!/bin/bash
cd /home/danielschmid/dev/github/riff-racers
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json; unset WAYLAND_DISPLAY
S=/tmp/claude-1000/-home-danielschmid-dev-github-riff-racers/3947c58a-224d-404d-90dc-c2bcffea4644/scratchpad
s=$(date +%s)
gamescope --backend headless -W 1920 -H 1080 -w 1920 -h 1080 -r 60 -- .cache/ui-qa/bin/python $S/bench_profile.py 1920 1080 HIGH run --display headless --out build/alpha05/r1_1080p_high --arm after=build/default/game.projectc --only AB-01,AB-02,AB-03,AB-04,AB-05 --reps 3 --retries 0 --max-wait-h 1 > $S/c15.log 2>&1
echo "r1 rerun rc=$? secs=$(($(date +%s)-s))" >> $S/chain15.status
echo STREAM-DONE >> $S/chain15.status
