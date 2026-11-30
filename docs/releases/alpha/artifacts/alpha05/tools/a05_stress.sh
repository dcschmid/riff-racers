#!/bin/bash
cd /home/danielschmid/dev/github/riff-racers
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json; unset WAYLAND_DISPLAY
S=/tmp/claude-1000/-home-danielschmid-dev-github-riff-racers/3947c58a-224d-404d-90dc-c2bcffea4644/scratchpad
s=$(date +%s)
gamescope --backend headless -W 1280 -H 720 -w 1280 -h 720 -r 60 -- .cache/ui-qa/bin/python tools/audio_pipeline/life_journey.py build/engines/debug/combined/x86_64-linux/dmengine tour --cycles 50 --label a05_stress > $S/stress.log 2>&1
echo "stress rc=$? secs=$(($(date +%s)-s))" >> $S/stress.status
