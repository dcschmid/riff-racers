#!/bin/bash
cd /home/danielschmid/dev/github/riff-racers
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json; unset WAYLAND_DISPLAY
prof(){ name=$1; w=$2; h=$3; q=$4; reps=$5; s=$(date +%s)
  nice -n 0 gamescope --backend headless -W $w -H $h -w $w -h $h -r 60 -- .cache/ui-qa/bin/python /tmp/claude-1000/-home-danielschmid-dev-github-riff-racers/3947c58a-224d-404d-90dc-c2bcffea4644/scratchpad/bench_profile.py $w $h $q run --display headless --out build/alpha05/$name --arm after=build/default/game.projectc --only AB-01,AB-02,AB-03,AB-04,AB-05 --reps $reps --retries 0 --max-wait-h 1 > /tmp/claude-1000/-home-danielschmid-dev-github-riff-racers/3947c58a-224d-404d-90dc-c2bcffea4644/scratchpad/c13-$name.log 2>&1
  echo "$name rc=$? secs=$(($(date +%s)-s))" >> /tmp/claude-1000/-home-danielschmid-dev-github-riff-racers/3947c58a-224d-404d-90dc-c2bcffea4644/scratchpad/chain13.status; }
prof r1_1080p_high 1920 1080 HIGH 3
prof r2_720p_low 1280 720 LOW 3
prof r3_1080p_auto 1920 1080 AUTO 1
echo STREAM-DONE >> /tmp/claude-1000/-home-danielschmid-dev-github-riff-racers/3947c58a-224d-404d-90dc-c2bcffea4644/scratchpad/chain13.status
